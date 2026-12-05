"""
strategy.py - the CIO strategy as executable rules, for any stock and any decision date (Financial Brain 63.1).

The strategy is the whole decision the CIO made in Financial Brain 63.0, run with the SAME code:

  views        fundamental  fundamental_view (tools/fb46/cio.py) on the annual table
               technical    bot/technical agent.stance (FB45, ta-signal@1) on daily bars to the decision, now = 16:30 New York
               news         tools/fb63/research.news_view: NEGATIVE on an 8-K item 1.03/2.04/2.06/3.01/4.02 in the 90 days
                            before the decision, else NEUTRAL (headlines are counted, not classified)
               quant        does this approach have a validated edge (data before the decision only)
               exposure     NEUTRAL (beta and correlation are reported, never a vote)
  risk         tools/fb46/cro.py gate (fb46-cro-2) on the candidate order for a hypothetical $100,000 research account
  CIO          decide() (fb46-cio-1), then any HIGH-severity challenge (tools/fb63/research.challenges) turns an approval
               into ADDITIONAL EVIDENCE REQUIRED
  order        min($10,000, $500 / 15%) = $3,333.33, whole shares, stop 15% under the decision close, market buy at the
               next session's open

Two versions; both are fixed here before any Financial Brain 63.1 case is selected:

  cio-630   exactly 63.0. The CIO engine is the frozen copy of tools/fb46/cio.py that decided 63.0 (tools/fb631/frozen,
            SHA-256 3a1bd53b..., the hash in the 63.0 decision record). Fundamentals: FIRST-FILED annual values filed
            before the decision day. Data report: tools/fb63/decide.snapshot_data_report (bar checks, gaps, every
            one-day move above 25% in 260 sessions is a fault). Next report: the filing-rhythm estimate.
  cio-631   the three repairs found by 63.0, nothing tuned on any outcome:
            fundamentals  tools/fb46/cio.py as of 63.1 = tools/fb631/pitfund.py: the latest 10-K presentation public
                          before the decision (EDGAR acceptance times), registrant filings only (SPAC continuity)
            fact sheet    the same 63.0 fact_sheet, fed only values accepted before the decision and filed by the
                          registrant (no shell values)
            data report   the same bar checks and gaps; a large move is a fault only if tools/fb631/pricecheck.py says
                          LIKELY DATA ERROR or UNRESOLVED
            next report   tools/fb631/events.py (confirmed dates vs estimates); the 30-day challenge is unchanged
            quant         the validated-edge test runs on the exact strategy's own backtest trades closed before the
                          decision (63.0 used a monthly two-line proxy: its documented limitation)
"""
from __future__ import annotations

import contextlib
import gzip
import hashlib
import importlib.util
import json
import math
import sys
import tempfile
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
NY = ZoneInfo("America/New_York")
UTC = timezone.utc
VERSIONS = ("cio-630", "cio-631")
ACCOUNT, RISK_USD, STOP, MAX_NOTIONAL, COST = 100_000.0, 500.0, 0.85, 10_000.0, 0.0010
FROZEN_CIO = Path(__file__).with_name("frozen") / "cio_630.py"
FROZEN_CIO_SHA = "3a1bd53b5e7da4381704753dc1a33049a710ea9778f542cbbc2ea973bc8292d9"
APPROVED = "RESEARCH CANDIDATE APPROVED"
ASSUMED_EDGE = {"stance": "SUPPORTIVE", "validated_edge": True, "verdict": "assumed (the backtest asks whether the approach has an edge)",
                "evidence": ["assumed for the approach test"]}


# ------------------------------------------------------------------------------------------------ engines
_MOD = {}


def cio(version: str):
    """The CIO engine of a version: the frozen 63.0 module, or tools/fb46/cio.py as of 63.1."""
    if version == "cio-631":
        from tools.fb46 import cio as m
        return m
    if "630" not in _MOD:
        h = hashlib.sha256(FROZEN_CIO.read_bytes()).hexdigest()
        if h != FROZEN_CIO_SHA:
            raise RuntimeError(f"frozen 63.0 CIO changed: {h}")
        spec = importlib.util.spec_from_file_location("tools.fb46.cio_630", FROZEN_CIO)
        m = importlib.util.module_from_spec(spec)
        m.__package__ = "tools.fb46"
        sys.modules["tools.fb46.cio_630"] = m
        spec.loader.exec_module(m)
        _MOD["630"] = m
    return _MOD["630"]


def engine_hashes() -> dict:
    """Each engine file's SHA-256 now vs in the 63.0 decision record (the 63.0 CIO is checked through its frozen copy)."""
    rec = json.loads((ROOT / "data/fb63/decision/decision.json").read_text())["integrity"]["engine_source_sha256"]
    out = {}
    for f, h in rec.items():
        p = FROZEN_CIO if f == "tools/fb46/cio.py" else ROOT / f
        cur = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
        out[f] = {"in_63_0": h, "now": cur, "same": cur == h, "checked_file": str(p.relative_to(ROOT))}
    return out


@contextlib.contextmanager
def decision_day(d: date):
    """tools/fb63/research reads the decision day from its module global D: set it for one call, then restore."""
    from tools.fb63 import research as R
    old = R.D
    R.D = d
    try:
        yield R
    finally:
        R.D = old


# ------------------------------------------------------------------------------------------------ times
_CAL = {}


def sessions() -> List[str]:
    if "s" not in _CAL:
        _CAL["s"] = [r["date"] for r in json.loads((ROOT / "state/reality/calendar.json").read_text())["sessions"]]
    return _CAL["s"]


def decision_time(d: date) -> datetime:
    """16:30 New York on the decision day (after the close), in UTC."""
    return datetime.combine(d, time(16, 30), NY).astimezone(UTC)


def next_session(d: date) -> date:
    """The next NYSE session after d (Alpaca's calendar, published in advance: not future market data)."""
    s = d.isoformat()
    return date.fromisoformat(next(x for x in sessions() if x > s))


# ------------------------------------------------------------------------------------------------ inputs
def facts_filed_before(cf: dict, day: str) -> dict:
    """companyfacts with only the values filed before `day` (63.0's rule: the filing date itself is excluded)."""
    out = {k: v for k, v in cf.items() if k != "facts"}
    out["facts"] = {}
    for tax, concepts in (cf.get("facts") or {}).items():
        for c, body in concepts.items():
            units = {u: [x for x in vals if (x.get("filed") or "9999") < day] for u, vals in (body.get("units") or {}).items()}
            units = {u: v for u, v in units.items() if v}
            if units:
                out["facts"].setdefault(tax, {})[c] = {**{k: v for k, v in body.items() if k != "units"}, "units": units}
    return out


def submissions_doc(filings: list, former: list, name: str) -> dict:
    keys = ("accessionNumber", "acceptanceDateTime", "form", "filingDate", "reportDate", "items", "primaryDocument")
    return {"name": name, "formerNames": former or [], "filings": {"recent": {k: [f.get(k) for f in filings] for k in keys}}}


def facts_pit_registrant(cf: dict, filings: list, former: list, name: str, at: datetime) -> dict:
    """companyfacts with only values whose filing was accepted before `at` and that the registrant itself presents
    (tools/fb631/continuity: a SPAC shell's own filings are left out)."""
    from bot.reality import pit as P
    from tools.fb631 import continuity as CT
    sub = submissions_doc(filings, former, name)
    acc = P.accession_times(sub)
    rows = [{"accessionNumber": a, "acceptanceDateTime": v["accepted_raw"], "form": v["form"], "items": v.get("items")} for a, v in acc.items()]
    cont = CT.classify(rows, former, name, at)
    out = {k: v for k, v in cf.items() if k != "facts"}
    out["facts"] = {}
    for tax, concepts in (cf.get("facts") or {}).items():
        for c, body in concepts.items():
            units = {}
            for u, vals in (body.get("units") or {}).items():
                keep = []
                for x in vals:
                    a = acc.get(x.get("accn"))
                    if not a or not a.get("accepted_raw"):
                        if (x.get("filed") or "9999") < at.astimezone(NY).date().isoformat():
                            keep.append(x)                      # no acceptance time: the filing date must be before the day
                        continue
                    t = datetime.fromisoformat(a["accepted_raw"].replace("Z", "+00:00"))
                    if t < at and CT.usable(CT.value_class(a["accepted_raw"], x.get("end") or "", cont)):
                        keep.append(x)
                if keep:
                    units[u] = keep
            if units:
                out["facts"].setdefault(tax, {})[c] = {**{k: v for k, v in body.items() if k != "units"}, "units": units}
    return out


def fd_630(cf: dict, d: date) -> dict:
    """63.0's annual table, through the frozen engine itself (first-filed, filed before the decision day)."""
    body = json.dumps(cf).encode()
    return cio("cio-630").fundamentals(0, d - timedelta(days=1), fetch=lambda url: (200, body))


def fd_631(cf: dict, filings: list, former: list, name: str, at: datetime) -> dict:
    """63.1's annual table, through tools/fb46/cio.py itself (point in time, registrant filings only)."""
    sub = submissions_doc(filings, former, name)
    docs = {"companyfacts": json.dumps(cf).encode(), "submissions": json.dumps(sub).encode()}
    return cio("cio-631").fundamentals(0, at, fetch=lambda url: (200, docs["companyfacts" if "companyfacts" in url else "submissions"]))


# ------------------------------------------------------------------------------------------------ views
def technical(sym: str, rows: list, at: datetime) -> dict:
    from bot.technical import agent as TA, history as HI
    from tools.fb63.research import bars_fb45
    HI.record_summary = lambda path=None: {"replay": None, "note": "not used in historical decisions"}
    s = TA.stance(sym, bars_fb45(rows), now=at)
    return {"stance": s["stance"], "evidence": s.get("evidence", []), "fb45": {k: v for k, v in s.items() if k != "rule_history"}}


def data_report(version: str, sym: str, rows: list, ctx: dict) -> dict:
    """The CRO's data report for the symbol. ctx: second {date: index}, second_label, filings, market, sector."""
    if version == "cio-630":
        from tools.fb63.decide import snapshot_data_report
        return snapshot_data_report(sym, rows)
    from bot.opportunity import indicators as I, agent as OA
    from tools.fb63.research import bars_fb45
    from tools.fb631 import pricecheck as PC
    b = bars_fb45(rows)
    issues = I.check_bars(b[-260:]) + OA._gaps(b)
    tail = rows[-261:]
    f = PC.classify(tail, sym, adjusted=False, second=ctx.get("second"), second_label=ctx.get("second_label", ""),
                    filings=ctx.get("filings") or [], market=ctx.get("market"), sector=ctx.get("sector"))
    bad = PC.blocks_buy(f, tail[0]["date"]) if tail else []
    issues += [f"one-day move {x['move']:+.1%} on {x['date']}: {x['classification']} ({'; '.join(x['cause'])})" for x in bad]
    return {"series": [{"symbol": sym, "status": "FAIL" if issues else "PASS", "issues": issues}], "price_moves": f,
            "source": "FB63.1 data report: FB41 bar checks and gaps over 260 sessions; one-day moves of 25% or more classified by "
                      f"tools/fb631/pricecheck.py ({PC.VERSION}); only LIKELY DATA ERROR or UNRESOLVED is a fault"}


def order_for(sym: str, close: float, d: date) -> dict:
    notional = min(MAX_NOTIONAL, RISK_USD / (1 - STOP))
    qty = math.floor(notional / close) if close > 0 else 0
    ns = next_session(d)
    return {"bot": "research-account", "symbol": sym, "side": "buy", "qty": qty, "price": close, "stop": round(close * STOP, 2),
            "strategy": "cio-research-candidate", "equity": ACCOUNT, "mode": "paper",
            "time": datetime.combine(ns, time(9, 30), NY).astimezone(UTC).isoformat(), "data_as_of": d.isoformat(), "notional": qty * close,
            "sizing_rule": f"min(${MAX_NOTIONAL:,.0f}, ${RISK_USD:,.0f} / 15%) = ${notional:,.2f}, whole shares"}


_ENV = {}


def env_dir() -> Path:
    """The hypothetical research account the risk gate sees (as in 63.0)."""
    if "d" not in _ENV:
        p = Path(tempfile.mkdtemp(prefix="fb631env"))
        (p / "strategy_config.json").write_text(json.dumps({"paper_only": True, "bots": {"research-account": {
            "mode": "paper", "active": ["cio-research-candidate"], "shadow": [],
            "why": "FB63.1 hypothetical $100,000 historical research account"}}}))
        (p / "02 - Risk Limits.md").write_text((ROOT / "02 - Risk Limits.md").read_text())
        _ENV["d"] = p
    return _ENV["d"]


def gate(order: dict, report: dict, log_path: Optional[Path] = None) -> dict:
    from tools.fb46 import cro
    e = env_dir()
    return cro.gate(order, state=e, root=e, data_report=report, open_positions=[], clock_open=None, log_path=log_path,
                    paths={"config": e / "strategy_config.json", "halt": e / "halt.json", "off": e / "off_switch.json", "kill": e / "kill.json"})


def quant_line(rec: Optional[dict]) -> dict:
    rec = rec or {}
    return {"stance": "SUPPORTIVE" if rec.get("validated_edge") else "NEGATIVE", "validated_edge": bool(rec.get("validated_edge")),
            "verdict": rec.get("verdict", "no record"), "evidence": rec.get("evidence") or [rec.get("verdict", "no record")]}


# ------------------------------------------------------------------------------------------------ one decision
def decide(version: str, C: dict, quant: Optional[dict] = None, stop_early: bool = False, log_path: Optional[Path] = None) -> dict:
    """One historical decision. C (a case snapshot):
        symbol, cik, name, sic, date (decision day, ISO), rows (63.0 price rows to the decision day: date, open, high, low,
        close, volume, adjclose_pit), spy_rows, cf (companyfacts, values filed on or before the decision day),
        filings (accepted before the decision time), former_names, news {"items": [...]}, macro (optional),
        second / second_label / sector (optional, for the 63.1 data report).
    quant: the quant record for this version (None: ASSUMED_EDGE, the approach test).
    stop_early: return as soon as an approval is impossible (fundamental or technical not SUPPORTIVE): the backtest's
    shortcut, exact because news is never SUPPORTIVE and exposure is always NEUTRAL, so an approval needs both."""
    from tools.fb63 import research as R
    d = date.fromisoformat(C["date"])
    at = decision_time(d)
    sym, rows = C["symbol"], C["rows"]
    E = cio(version)
    if version == "cio-630":
        fd = fd_630(C["cf"], d)
    else:
        fd = fd_631(C["cf"], C["filings"], C.get("former_names") or [], C.get("name") or "", at)
    fund = E.fundamental_view(fd)
    out = {"version": version, "symbol": sym, "date": C["date"], "fundamental_table": fd}
    if stop_early and fund["stance"] != "SUPPORTIVE":
        return {**out, "final": "NOT A CANDIDATE", "stopped_at": "fundamental", "stances": {"fundamental": fund["stance"]}}
    tech = technical(sym, rows, at)
    if stop_early and tech["stance"] != "SUPPORTIVE":
        return {**out, "final": "NOT A CANDIDATE", "stopped_at": "technical", "stances": {"fundamental": fund["stance"], "technical": tech["stance"]}}
    with decision_day(d):
        newsv = R.news_view(C.get("news") or {"items": []}, {"filings": C["filings"]}, d)
        q = quant_line(quant) if quant is not None else dict(ASSUMED_EDGE)
        ind = R.indicators(rows)
        bc = R.beta_corr(rows, C["spy_rows"]) if C.get("spy_rows") else {"available": False}
        expo = {"stance": "NEUTRAL", "evidence": [f"one-year daily beta to SPY {bc['beta']:.2f}" if bc.get("available") else "no beta"]}
        if version == "cio-630":
            fs = R.fact_sheet(facts_filed_before(C["cf"], C["date"]))
            nxt = R.next_report_estimate(newsv["periodic"])
        else:
            fs = R.fact_sheet(facts_pit_registrant(C["cf"], C["filings"], C.get("former_names") or [], C.get("name") or "", at))
            from tools.fb631 import events as EV
            nxt = EV.next_report(C["filings"], d)
        rf = ((C.get("macro") or {}).get("DGS10", {}).get("observations") or [[None, 4.0]])[-1][1]
        val = R.valuation(fs, rows[-1]["close"], rf)
        ident = {"symbol_at_decision": sym, "cik": C.get("cik"), "name_at_decision": C.get("name")}
        idc = R.identity_check(ident, C.get("news") or {"items": []}, {sym: rows})
        chal = R.challenges(fs, val, ind, newsv, idc, q, nxt)
    order = order_for(sym, rows[-1]["close"], d)
    dq = data_report(version, sym, rows, {"second": C.get("second"), "second_label": C.get("second_label", ""),
                                          "filings": C["filings"], "market": {r["date"]: r["close"] for r in C.get("spy_rows") or []},
                                          "sector": {r["date"]: r["close"] for r in C.get("sector_rows") or []} or None})
    risk = gate(order, dq, log_path)
    views = {"fundamental": fund, "technical": tech, "news": newsv, "quant": q, "exposure": expo}
    dec = E.decide(views, risk)
    high = [c for c in chal if c["result"] == "FLAG" and c["severity"] == "HIGH"]
    final, veto = dec["decision"], None
    if final == APPROVED and high:
        final, veto = "ADDITIONAL EVIDENCE REQUIRED", "open HIGH-severity challenge: " + "; ".join(c["check"] for c in high)
    from tools.fb63.decide import SPEC_DECISION          # 63.0's own labels
    spec = SPEC_DECISION.get(final, final)
    if final == "NO TRADE" and dec["risk_veto"] and dec["why"].startswith("the CRO vetoed"):
        spec = "REJECTED BY RISK"
    return {**out, "final": final, "spec_decision": spec, "cio_engine_decision": dec["decision"], "why": veto or dec["why"],
            "stances": dec["stances"], "contradictions": dec["contradictions"], "dissent": dec["dissent"],
            "risk": {"decision": risk["payload"]["decision"], "failed": risk["payload"]["failed"], "checks": risk["payload"]["checks"], "data_report": dq},
            "challenges": chal, "challenge_veto": veto, "next_report": nxt, "identity_check": idc, "valuation": val, "fact_sheet": fs,
            "indicators": ind, "views": views, "order": order}


# ------------------------------------------------------------------------------------------------ the trade
def trade(rows_after: List[dict], order: dict, horizon_end: str, divs: Optional[Dict[str, float]] = None) -> Optional[dict]:
    """63.0's execution rule on bars after the decision day (split-adjusted on the decision day's basis):
    market buy at the first session's open + 10 bp (no bar: wait up to 5 sessions, else no fill); at most 1% of that
    session's volume (partial fill); stop when a session's low reaches it, filled at the lower of that open and the
    stop - 10 bp; otherwise sold at the horizon close - 10 bp (the last session on or before horizon_end). Cash
    dividends (per share, by ex date) are credited to the shares held. Returns None when there is no fill."""
    if not rows_after or order["qty"] <= 0:
        return None
    k = next((i for i, b in enumerate(rows_after[:5]) if b.get("open")), None)
    if k is None:
        return None
    b0 = rows_after[k]
    qty = order["qty"]
    if b0.get("volume") and qty > 0.01 * b0["volume"]:
        qty = math.floor(0.01 * b0["volume"])
    if qty <= 0:
        return None
    fill = b0["open"] * (1 + COST)
    cash_in, dv = 0.0, 0.0
    last = b0
    for b in rows_after[k:]:
        if b["date"] > horizon_end:
            break
        if divs and b["date"] in divs and b["date"] > b0["date"]:
            dv += divs[b["date"]] * qty
        if b["low"] <= order["stop"]:
            px = min(b["open"], order["stop"]) * (1 - COST)
            return {"entry": b0["date"], "fill": fill, "qty": qty, "exit": b["date"], "exit_price": px, "reason": "stop",
                    "dividends": dv, "return": (px * qty + dv) / (fill * qty) - 1}
        last = b
    px = last["close"] * (1 - COST)
    return {"entry": b0["date"], "fill": fill, "qty": qty, "exit": last["date"], "exit_price": px,
            "reason": "horizon" if last["date"] <= horizon_end and rows_after[-1]["date"] >= horizon_end else "data ended",
            "dividends": dv, "return": (px * qty + dv) / (fill * qty) - 1}


def benchmark(spy_after: List[dict], entry: str, exit_: str, divs: Optional[Dict[str, float]] = None) -> Optional[float]:
    """SPY with the same notional (fractional), the same dates, costs and dividend rule."""
    a = next((b for b in spy_after if b["date"] >= entry), None)
    z = [b for b in spy_after if b["date"] <= exit_]
    if not a or not z:
        return None
    z = z[-1]
    fill, px = a["open"] * (1 + COST), z["close"] * (1 - COST)
    dv = sum(v for k, v in (divs or {}).items() if a["date"] < k <= z["date"])
    return (px + dv) / fill - 1


def horizon_end(d: date) -> str:
    """The last session on or before the same calendar day one year later (63.0: 2025-09-30 -> 2026-09-30)."""
    try:
        e = d.replace(year=d.year + 1)
    except ValueError:
        e = d.replace(year=d.year + 1, day=28)
    s = e.isoformat()
    return max(x for x in sessions() if x <= s)


# ------------------------------------------------------------------------------------------------ the quant line
T_BAR = 2.0
MIN_MONTHS = 24


def validated_edge(trades: List[dict], version: str, d: date, first_formation: str = "2016-12") -> dict:
    """63.1's quant line at decision day d: the exact strategy's backtest trades of this version that were CLOSED before
    d (chronologically valid). Each formation month's trades are averaged (excess return over SPY with the same
    dates and notional); PASS (as 63.0's bar): mean > 0, t >= 2 over the months, and a positive mean in both halves
    of the closed history, with at least 24 formation months. Anything else: no validated edge."""
    ds = d.isoformat()
    closed = [t for t in trades if t["version"] == version and t["exit"] < ds and t.get("excess") is not None and t["formed"] >= first_formation]
    by_m: Dict[str, list] = {}
    for t in closed:
        by_m.setdefault(t["formed"], []).append(t["excess"])
    months = sorted(by_m)
    xs = [sum(by_m[m]) / len(by_m[m]) for m in months]
    base = {"version": version, "as_of": ds, "closed_trades": len(closed), "formation_months": len(xs),
            "first_month": months[0] if months else None, "last_month": months[-1] if months else None, "rule": validated_edge.__doc__.split("\n\n")[0]}
    if len(xs) < MIN_MONTHS:
        return {**base, "validated_edge": False, "verdict": f"NO VALIDATED EDGE: {len(xs)} formation months with closed trades before {ds} (minimum {MIN_MONTHS})",
                "mean": None, "t": None, "halves": None}
    m = sum(xs) / len(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
    t = m / (sd / math.sqrt(len(xs))) if sd > 0 else 0.0
    h = len(xs) // 2
    halves = [sum(xs[:h]) / h, sum(xs[h:]) / (len(xs) - h)]
    ok = m > 0 and t >= T_BAR and all(x > 0 for x in halves)
    ev = (f"{len(closed)} {version} backtest trades closed before {ds} in {len(xs)} formation months ({months[0]}..{months[-1]}): "
          f"mean excess over SPY {m:+.2%} per trade, t = {t:.2f}, halves {halves[0]:+.2%} / {halves[1]:+.2%}")
    return {**base, "validated_edge": ok, "mean": m, "t": t, "halves": halves,
            "verdict": ("PASS: validated edge: " if ok else "NO VALIDATED EDGE under the pre-registered bar: ") + ev, "evidence": [ev]}
