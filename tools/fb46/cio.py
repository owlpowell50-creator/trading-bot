"""Chief Investment Officer: one research decision from several independent evidence lines, with a risk veto.

Deterministic: no language model is needed for any step. Each specialist returns a record (tools/fb46/common.py)
with its stance. The CIO compares the stances, investigates contradictions instead of averaging them, requires
quantitative evidence of an edge before approving anything, and cannot overrule the CRO. Point in time: every
input is filtered to what was known at `as_of`.
"""
from __future__ import annotations

import json
import math
import re
import statistics as st
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional

from .common import OUT, ROOT, STATE, chain_append, now, record, write_json
from . import cro, dataq as Q

DECISIONS = ("RESEARCH CANDIDATE APPROVED", "ADDITIONAL EVIDENCE REQUIRED", "REJECTED", "NO TRADE", "INSUFFICIENT EVIDENCE")
JOURNAL = OUT / "cio_decisions.jsonl"
CORE_UNIVERSE = ["VOO", "SPY", "IEFA", "EFA", "IEF", "TLT", "VNQ", "GLD", "GLDM", "PDBC", "DBC", "SGOV", "BIL"]   # bot/config.py assets


# ---------------------------------------------------------------- evidence collection

def identity(sym: str) -> Optional[dict]:
    for p in (ROOT / "Company" / "Market Intelligence" / "Companies").glob(f"*({sym}).md"):
        fm = p.read_text().split("---")[1]
        g = lambda k: (re.search(rf"^{k}:\s*(.+)$", fm, re.M) or [None, None])[1]
        return {"ticker": sym, "cik": int(g("cik")) if g("cik") else None, "exchange": g("exchange"), "sic": g("sic"),
                "sector": g("sector"), "note": p.stem, "source": f"{p.relative_to(ROOT)} (FB43: SEC ticker file + EDGAR)"}
    return None


def fundamentals(cik: int, as_of, fetch=None) -> dict:
    """Annual values as investors knew them at `as_of` (Financial Brain 63.1, tools/fb631/pitfund.py): for each fiscal
    year the latest 10-K presentation public before that moment (EDGAR acceptance times, bot/reality/pit.py), from the
    registrant's own filings only (a SPAC shell's pre-combination figures are never used for the operating company).
    `as_of` may be a datetime, or a date meaning the start of that day in New York (filings made that day are excluded).
    Replaces 63.0's first-filed values and its 25% entity-break filter, which is kept only as a diagnostic below."""
    if fetch is None:
        from bot.news.sources import http_get
        fetch = lambda url: http_get(url, "application/json")
    st_, body = fetch(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    if st_ != 200 or not body:
        return {"available": False, "why": f"SEC companyfacts HTTP {st_}"}
    doc = json.loads(body)
    st2, body2 = fetch(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    sub = json.loads(body2) if st2 == 200 and body2 else {}
    if not isinstance(as_of, datetime):
        from zoneinfo import ZoneInfo
        as_of = datetime.combine(as_of, datetime.min.time(), ZoneInfo("America/New_York"))
    from tools.fb631 import pitfund
    t = pitfund.fundamentals(doc, sub if sub.get("filings") else {}, as_of, ingested_at=now())
    years = [{k: y.get(k) for k in ("fiscal_year_end", "filed", "revenue", "net_income", "ocf", "gross_profit", "capex")} for y in t["years"]]
    return {"available": bool(years), "as_of": t["as_of"], "years": years, "provenance": [y["provenance"] for y in t["years"]],
            "excluded_shell_values": t["excluded_shell_values"], "unresolved_periods": t["unresolved_periods"],
            "continuity": t["continuity"], "leak_check": t["leak_check"], "method": t["method"],
            "diagnostic_63_0_entity_breaks": entity_breaks(doc, {k: v for k, v in _first_filed_pit(doc, t["as_of"][:10]).items()}, t["as_of"][:10]),
            "source": f"SEC companyfacts + submissions CIK {cik}: latest 10-K presentation public before {t['as_of']} ({t['method']})"}


def _first_filed_pit(doc: dict, cut: str) -> dict:
    from tools.factor_data import extract
    return {k: [v for v in vals if v[2] < cut] for k, vals in extract(doc).items()}


def entity_breaks(doc: dict, pit: dict, cut: str, tol: float = 0.25) -> Dict[str, str]:
    """DIAGNOSTIC ONLY since Financial Brain 63.1 (it no longer removes anything from the CIO's inputs).
    Fiscal years whose FIRST-filed net income or operating cash flow differs by more than 25% from the company's own
    latest presentation of that year filed by `cut` (a restatement, or the figures of a different reporting entity:
    a SPAC shell's pre-merger years are first filed by the shell). Found by Financial Brain 63.0 on NuScale Power:
    FY2021 net income first filed +3.2 million (the shell) vs -102.5 million in the company's 10-K of 2024."""
    from tools.factor_data import FLOW
    g = (doc.get("facts") or {}).get("us-gaap") or {}
    out = {}
    for label in ("net_income", "ocf"):
        latest = {}
        for ci, c in enumerate(FLOW[label]):
            for v in ((g.get(c) or {}).get("units") or {}).get("USD") or []:
                if not str(v.get("form", "")).startswith("10-K") or not v.get("start") or not v.get("filed") or v["filed"] > cut:
                    continue
                try:
                    d = (date.fromisoformat(v["end"]) - date.fromisoformat(v["start"])).days
                except ValueError:
                    continue
                if 330 <= d <= 400 and (v["end"] not in latest or (v["filed"], -ci) > latest[v["end"]][0]):
                    latest[v["end"]] = ((v["filed"], -ci), float(v["val"]), v["filed"])
        for end, val, filed in pit.get(label, []):
            if end in latest and latest[end][2] != filed:
                lv = latest[end][1]
                if abs(val - lv) > tol * max(abs(val), abs(lv), 1.0):
                    out[end] = (f"{label} first filed {val:,.0f} ({filed}) vs {lv:,.0f} in the company's 10-K of {latest[end][2]}: "
                                "restated or a different reporting entity, year not used")
    return out


def bars(sym: str, start: str, fetch=None) -> Dict[str, list]:
    if fetch is None:
        from bot.news import sources as S
        return S.alpaca_bars(S.alpaca(), [sym, "SPY"], start)
    return fetch([sym, "SPY"], start)


def news_for(sym: str, as_of: datetime, days: int = 45) -> List[dict]:
    p = STATE / "news" / "assessments.jsonl"
    out = []
    try:
        from .audit import identity_audit
        suspect = {x["event"] for x in identity_audit(json.loads((STATE / "news" / "events.json").read_text()).get("events", {}))}
    except Exception:  # noqa: BLE001
        suspect = set()
    if p.exists():
        for l in p.read_text().splitlines():
            d = json.loads(l).get("data") or {}
            made = d.get("made_at")
            if d.get("event_id") in suspect:
                continue                                    # the company tag failed the identity audit: not evidence
            if d.get("instrument") == sym and made and (as_of - timedelta(days=days)).isoformat() <= made <= as_of.isoformat():
                out.append({"event_id": d.get("event_id"), "category": d.get("category"), "materiality": d.get("materiality"),
                            "classification": d.get("classification"), "direction_hint": d.get("direction_hint"), "made_at": made})
    return out


# ---------------------------------------------------------------- specialists (deterministic)

def fundamental_view(fd: dict) -> dict:
    if not fd.get("available"):
        return {"stance": "INSUFFICIENT", "evidence": [fd.get("why", "no statements")]}
    ys = [y for y in fd["years"] if y["revenue"]]
    if len(ys) < 3:
        return {"stance": "INSUFFICIENT", "evidence": [f"only {len(ys)} annual reports with revenue"]}
    g = [(b["revenue"] / a["revenue"] - 1) for a, b in zip(ys, ys[1:])]
    nm = [y["net_income"] / y["revenue"] for y in ys if y["net_income"]]
    conv = [y["ocf"] / y["net_income"] for y in ys if y["ocf"] and y["net_income"]]
    fcf = [(y["ocf"] - (y["capex"] or 0)) for y in ys if y["ocf"]]
    ev = [f"revenue growth {', '.join(f'{x:+.1%}' for x in g)} (fiscal years to {ys[-1]['fiscal_year_end']}, filed {ys[-1]['filed']})"
          + (f"; {len(fd['excluded_shell_values'])} value(s) filed by a SPAC shell before its business combination not used"
             if fd.get("excluded_shell_values") else "")
          + (f"; unresolved years left out: {', '.join(fd['unresolved_periods'])}" if fd.get("unresolved_periods") else ""),
          f"net margin {', '.join(f'{x:.2%}' for x in nm)}", f"operating cash flow / net income {', '.join(f'{x:.2f}' for x in conv)}",
          f"free cash flow latest {fcf[-1] / 1e9:,.2f} bn USD" if fcf else "free cash flow n/a"]
    deteriorating = len(g) >= 2 and g[-1] < g[-2] - 0.03 and len(nm) >= 2 and nm[-1] < nm[-2]
    improving = g[-1] > 0 and len(nm) >= 2 and nm[-1] >= nm[-2] and (not conv or conv[-1] >= 1)
    return {"stance": "NEGATIVE" if deteriorating or g[-1] < 0 else "SUPPORTIVE" if improving else "NEUTRAL", "evidence": ev,
            "metrics": {"rev_growth": g, "net_margin": nm, "cash_conversion": conv}}


def technical_view(series: List[tuple]) -> dict:
    """Minimal deterministic checks (FB45's technical analyst should replace this when it is merged)."""
    if len(series) < 260:
        return {"stance": "INSUFFICIENT", "evidence": [f"only {len(series)} daily bars"]}
    c = [x[1] for x in series]
    sma50, sma200 = st.mean(c[-50:]), st.mean(c[-200:])
    mom = c[-22] / c[-253] - 1
    hi = max(c[-252:])
    r = [b / a - 1 for a, b in zip(c[-21:], c[-20:])]
    vol = st.pstdev(r) * math.sqrt(252)
    up = c[-1] > sma200 and sma50 > sma200
    down = c[-1] < sma200 and sma50 < sma200
    ev = [f"close {c[-1]:.2f} on {series[-1][0]}; 50-day avg {sma50:.2f}, 200-day avg {sma200:.2f}",
          f"12-1 month momentum {mom:+.1%}; {c[-1] / hi - 1:+.1%} from the 52-week high; 20-day volatility {vol:.0%}"]
    return {"stance": "SUPPORTIVE" if up and mom > 0 else "NEGATIVE" if down and mom < 0 else "NEUTRAL", "evidence": ev,
            "metrics": {"close": c[-1], "sma50": sma50, "sma200": sma200, "momentum_12_1": mom, "vol20": vol, "asof": series[-1][0]}}


def news_view(items: List[dict]) -> dict:
    if not items:
        return {"stance": "NEUTRAL", "evidence": ["no assessed news event in the window"]}
    ev = [f"{i['made_at'][:10]} {i['category']} ({i['materiality']}): {i['classification']}" for i in items]
    hints = [i["direction_hint"] for i in items if i.get("direction_hint")]
    pos = sum(1 for h in hints if "up" in str(h).lower() or "positive" in str(h).lower())
    neg = sum(1 for h in hints if "down" in str(h).lower() or "negative" in str(h).lower())
    return {"stance": "SUPPORTIVE" if pos > neg else "NEGATIVE" if neg > pos else "NEUTRAL", "evidence": ev}


def quant_view(sym: str) -> dict:
    """Is there a strategy with validated evidence that would trade this instrument? Reads the ledger and FB40."""
    led = json.loads((STATE / "hypotheses.json").read_text()).get("entries", [])
    cfg = json.loads((STATE / "strategy_config.json").read_text()).get("bots", {})
    active = {s for b in cfg.values() for s in b.get("active", [])}
    alive = [e for e in led if e.get("status") == "alive"]
    universes = {"H-006": {"SPY", "QQQ"}, "H-008": set(CORE_UNIVERSE)}
    usable = [e for e in alive if sym in universes.get(e["id"], set())]
    fb40 = [json.loads((STATE / f).read_text()).get("eligible", []) for f in ("fb40_daytrade.json", "fb40_longterm.json")]
    journal = STATE / "learn" / "journal.jsonl"
    past = []
    if journal.exists():
        for l in journal.read_text().splitlines():
            j = json.loads(l)
            if j["kind"] == "review" and j["data"].get("symbol") == sym:
                past.append(f"{j['data']['date']} {j['data']['version']} {j['data']['r']:+.2f}R ({j['data']['grid']})")
    ev = [f"ledger ideas marked alive: {', '.join(e['id'] for e in alive) or 'none'}; of those, trading {sym}: "
          f"{', '.join(e['id'] for e in usable) or 'none'}",
          f"strategies active on paper now: {', '.join(sorted(active)) or 'none (no-trade / cash policy)'}",
          f"FB40 eligible strategies: day {len(fb40[0])}, long-term {len(fb40[1])}",
          f"past paper trades in {sym}: " + ("; ".join(past) if past else "none")]
    edge = bool(usable and active) or any(sym in str(x) for x in fb40[0] + fb40[1])
    return {"stance": "SUPPORTIVE" if edge else "NEGATIVE", "evidence": ev, "validated_edge": edge}


def exposure_view(series: List[tuple], spy: List[tuple]) -> dict:
    """Correlation and beta with the S&P 500 and with the long-term paper holdings (repo price files)."""
    d = {x[0]: x[1] for x in series}
    s = {x[0]: x[1] for x in spy}
    common = sorted(set(d) & set(s))[-252:]
    ra = [d[b] / d[a] - 1 for a, b in zip(common, common[1:])]
    rb = [s[b] / s[a] - 1 for a, b in zip(common, common[1:])]
    if len(ra) < 120:
        return {"stance": "INSUFFICIENT", "evidence": ["not enough overlapping days with SPY"]}
    beta = st.covariance(ra, rb) / st.variance(rb)
    corr = st.correlation(ra, rb)
    held = json.loads((STATE / "alpaca_snapshot.json").read_text()).get("positions", [])
    ev = [f"one-year daily beta to the S&P 500 {beta:.2f}, correlation {corr:.2f}",
          f"long-term paper account holds {', '.join(p['symbol'] for p in held) or 'nothing'}; the day-trading account is flat",
          "a new position would be the only single stock in either account: concentration is a sizing question, not a correlation one"]
    return {"stance": "NEUTRAL", "evidence": ev, "metrics": {"beta": beta, "corr_spy": corr}}


# ---------------------------------------------------------------- the decision

def decide(views: Dict[str, dict], risk: dict) -> dict:
    stances = {k: v["stance"] for k, v in views.items()}
    contradictions = []
    f, t, n = stances.get("fundamental"), stances.get("technical"), stances.get("news")
    if {f, t} == {"SUPPORTIVE", "NEGATIVE"}:
        contradictions.append({"between": "fundamental vs technical", "detail": f"fundamentals {f}, price trend {t}",
                               "investigation": "the price trend and the reported business disagree; the latest annual report may "
                                                "be stale for the market (it covers the past year) or the market prices something "
                                                "not yet in the statements. Needs the next quarterly filing or an explained catalyst.",
                               "resolved": False})
    if n in ("SUPPORTIVE", "NEGATIVE") and t in ("SUPPORTIVE", "NEGATIVE") and n != t:
        contradictions.append({"between": "news vs technical", "detail": f"news {n}, trend {t}", "resolved": False,
                               "investigation": "one event against a year of price action: weight is not decidable from these records"})
    vetoed = risk["payload"]["decision"].startswith("REJECT")
    missing = [k for k, s in stances.items() if s == "INSUFFICIENT" and k in ("fundamental", "technical")]
    supportive = [k for k, s in stances.items() if s == "SUPPORTIVE" and k != "quant"]
    negatives = [k for k, s in stances.items() if s == "NEGATIVE" and k != "quant"]
    if missing:
        d, why = "INSUFFICIENT EVIDENCE", f"missing evidence: {', '.join(missing)}"
    elif len(negatives) >= 2:
        d, why = "REJECTED", f"two or more independent lines are negative ({', '.join(negatives)})"
    elif not views["quant"].get("validated_edge"):
        d, why = "NO TRADE", ("no active strategy with validated evidence trades this instrument (quant); "
                              "agreement among the other analysts is not proof of an edge")
    elif contradictions:
        d, why = "ADDITIONAL EVIDENCE REQUIRED", "unresolved contradictions: " + "; ".join(c["between"] for c in contradictions)
    elif vetoed:
        d, why = "NO TRADE", "the CRO vetoed the paper order: " + ", ".join(risk["payload"]["failed"])
    elif len(supportive) >= 2:
        d, why = "RESEARCH CANDIDATE APPROVED", "independent support, a validated edge and the CRO's approval"
    else:
        d, why = "ADDITIONAL EVIDENCE REQUIRED", "too few independent supportive lines"
    dissent = [f"{k}: {v['stance']}" for k, v in views.items() if (d in ("NO TRADE", "REJECTED") and v["stance"] == "SUPPORTIVE")
               or (d == "RESEARCH CANDIDATE APPROVED" and v["stance"] == "NEGATIVE")]
    return {"decision": d, "why": why, "stances": stances, "contradictions": contradictions, "risk_veto": vetoed,
            "risk_failed": risk["payload"]["failed"], "dissent": dissent}


def run(sym: str, as_of: Optional[datetime] = None, fetch_sec=None, fetch_bars=None, notional: float = 10_000.0) -> dict:
    as_of = as_of or datetime.now(timezone.utc)
    sym = sym.upper()
    ident = identity(sym)
    q = {"instrument": sym, "horizon": "3 months (63 trading days)", "objective": "is this a research candidate for a paper strategy?",
         "as_of": as_of.isoformat(timespec="seconds")}
    req = record("research_request", "CIO", q, ["owner request (Financial Brain 46.0)"], [], "fb46-cio-1", "VERIFIED FACT", [], ["CIO"])
    fd = fundamentals(ident["cik"], as_of, fetch_sec) if ident and ident.get("cik") else {"available": False, "why": "no SEC identity"}
    b = bars(sym, (as_of.date() - timedelta(days=760)).isoformat(), fetch_bars)
    ser = [(x[0], x[1]) for x in b.get(sym, []) if x[0] <= as_of.date().isoformat()]
    spy = [(x[0], x[1]) for x in b.get("SPY", []) if x[0] <= as_of.date().isoformat()]
    views = {"fundamental": fundamental_view(fd), "technical": technical_view(ser), "news": news_view(news_for(sym, as_of)),
             "quant": quant_view(sym), "exposure": exposure_view(ser, spy) if ser and spy else {"stance": "INSUFFICIENT", "evidence": ["no bars"]}}
    findings = {k: record("analytical_finding", f"{k} specialist (tools/fb46/cio.py)", v,
                          {"fundamental": [fd.get("source", "SEC")], "technical": ["Alpaca SIP daily bars, adjusted"],
                           "news": ["state/news/assessments.jsonl (FB43)"], "quant": ["state/hypotheses.json", "state/fb40_*.json", "learning journal"],
                           "exposure": ["Alpaca bars", "state/alpaca_snapshot.json"]}[k],
                          v["evidence"], "fb46-cio-1", "VALIDATED CALCULATION" if v["stance"] != "INSUFFICIENT" else "UNRESOLVED ISSUE",
                          ["deterministic rules; not an investment opinion"], ["CIO"]) for k, v in views.items()}
    px = views["technical"].get("metrics", {}).get("close")
    size = min(notional, cro.TRADE_RISK_USD / 0.15)            # a 15% stop sized to the $500 risk budget
    order = {"bot": "long-term", "symbol": sym, "side": "buy", "qty": math.floor(size / px) if px else 0, "price": px or 0,
             "stop": round(px * 0.85, 2) if px else None, "strategy": "cio-research-candidate", "equity": 98000.0,
             "time": as_of.isoformat(), "data_as_of": views["technical"].get("metrics", {}).get("asof"), "mode": "paper"}
    risk = cro.gate(order, data_report=Q.run(as_of.date()))
    dec = decide(views, risk)
    evaluation = {"rule": "pre-registered: after 63 trading days compare the stock's total return with SPY's over the same days; "
                          "a NO TRADE / REJECTED decision is 'costly' if the stock beats SPY by more than 10 points, an APPROVED one "
                          "'wrong' if it trails by more than 10 points", "due": (as_of.date() + timedelta(days=92)).isoformat(),
                  "baseline_close": px, "spy_close": spy[-1][1] if spy else None, "status": "pending"}
    out = {"request": req, "identity": ident, "findings": findings, "risk_review": risk, "decision": dec,
           "assumptions": ["daily bars and annual first-filed statements are enough for a 3-month research view",
                           f"hypothetical paper order of about {min(notional, cro.TRADE_RISK_USD / 0.15):,.0f} USD with a 15% stop (risk at the $500 budget), used only to exercise the CRO gate"],
           "uncertainty": "each line of evidence is a rule on a small set of numbers; the decision is a research triage, not a forecast",
           "evaluation": evaluation, "timestamps": {"as_of": q["as_of"], "decided": now()}}
    rec = record("investment_decision", "CIO (tools/fb46/cio.py)", {"symbol": sym, **dec, "evaluation": evaluation},
                 sources=[ident["source"] if ident else "none"] + [s for f in findings.values() for s in f["sources"]],
                 evidence=[f"{k}: {v['stance']}" for k, v in views.items()] + [f"CRO: {risk['payload']['decision']}"],
                 version="fb46-cio-1", validation="VALIDATED CALCULATION", limitations=["deterministic triage rules", "paper only"],
                 consumers=["owner", "leaderboard", "strategy lab"])
    out["record"] = rec
    out["journal_entry"] = chain_append(JOURNAL, {"decision": rec, "detail": {k: out[k] for k in ("identity", "assumptions", "evaluation", "timestamps")},
                                                  "stances": dec["stances"], "risk_failed": dec["risk_failed"]})
    write_json(OUT / "cio" / f"{sym}-{as_of.date().isoformat()}.json", out)
    return out


def note(out: dict) -> str:
    """Obsidian note for one decision (written to the vault by a chat, not by GitHub)."""
    d, f, ident = out["decision"], out["findings"], out["identity"] or {}
    sym = out["request"]["payload"]["instrument"]
    L = ["---", "categories:", '  - "[[Decisions]]"', "tags:", "  - cio-decision", "  - financial-brain-46", f"ticker: {sym}",
         f"decision: {d['decision']}", f"as_of: {out['timestamps']['as_of']}", f"journal_hash: {out['journal_entry']['hash'][:16]}", "---",
         f"# CIO decision: {sym} — {d['decision']}", "",
         f"**Why:** {d['why']}. Company: [[{ident.get('note', sym)}]]. Risk review by the CRO: **{out['risk_review']['payload']['decision']}**"
         + (f" (failed: {', '.join(d['risk_failed'])})" if d["risk_failed"] else "") + ".", "",
         "| Evidence line | Stance | Evidence |", "|---|---|---|"]
    for k, v in f.items():
        L.append(f"| {k} | {v['payload']['stance']} | {'; '.join(v['evidence'])[:600]} |")
    L += ["", "**Contradictions investigated:** " + ("; ".join(f"{c['between']}: {c['detail']}. {c['investigation']}" for c in d["contradictions"]) or "none"),
          "", "**Dissent recorded:** " + ("; ".join(d["dissent"]) or "none"), "",
          "**CRO checks:** " + "; ".join(f"{c['n']}. {c['check']} {c['result']}" for c in out["risk_review"]["payload"]["checks"]), "",
          f"**Assumptions:** {'; '.join(out['assumptions'])}. **Uncertainty:** {out['uncertainty']}.", "",
          f"**How it will be judged:** {out['evaluation']['rule']}. Due {out['evaluation']['due']}.", "",
          f"Recorded in `state/fb46/cio_decisions.jsonl` (entry {out['journal_entry']['seq']}, hash {out['journal_entry']['hash'][:16]}…). "
          "See [[00 - Financial Brain 46.0 Master Command Center]].", ""]
    return "\n".join(L)
