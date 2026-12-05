"""
bot/reality/replay.py - Financial Brain 60.0: why a decision was taken, whether today's rules would take it again
with only what was known then, and what pre-registered alternatives would have done.

A decision's dossier joins what the bots already recorded (the learning journal's decision record: thesis, plan,
regime, portfolio context; the trade and the broker's fills) with what this project can now establish point in
time: the bars that were complete at the decision (and their content hash), the catalysts that were already on the
calendar, and what was NOT stored (named, not guessed).

Replay re-runs the CURRENT rule code (bot/daytrade_live.plan_pair for the ORB pair; the mechanical core of the skill
pack) on the bars that had closed by the decision, bar by bar as the live loop saw them, and compares its answer with
the original decision. A leak check proves no later bar was used.

Counterfactuals are a FIXED list written before any was run (COUNTERFACTUALS below): each is computed with the same
execution model on the same bars and recorded as a new record that refers to the original decision; the original is
never touched. A counterfactual is a hypothesis, not a result: every one is INCONCLUSIVE until a pre-registered test on
other days confirms it, and none is ever read as a profit the bot could have made.
"""
from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from ..data import ROOT
from . import execution as X
from . import pit as P

NY = ZoneInfo("America/New_York")
UTC = timezone.utc
LOG_FILE = ROOT / "state" / "reality" / "replays.jsonl"
COUNTERFACTUALS = {   # written before any replay was run (5 Dec 2026); never changed after seeing results
    "CF1 half size": "the same trade with half the shares",
    "CF2 stay in cash": "no trade: the account stays in cash that day",
    "CF3 original $500 risk rule": "shares cut so the planned loss at the stop is at most $500 (TRADE_RISK_USD)",
    "CF4 catalyst restriction": "no entry on a day with an FOMC statement or a CPI / jobs / GDP / PCE release in the "
                                "session, or the company's own results release within one session",
    "CF5 liquidity filter": "no entry when the order is above 1% of the signal bar's consolidated (SIP) volume",
    "CF6 current rule": "only if today's rule code (ORB pair: both SPY and QQQ confirm, with the 20-day trend) takes it",
}


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def with_hm(bars: list[dict]) -> list[dict]:
    return [dict(b, hm=ts(b["t"]).astimezone(NY).strftime("%H:%M")) for b in bars]


# ---------------------------------------------------------------------------------------------------- decisions
def decisions(kind: str = "enter", bot: str = "day-trader", path: Path | None = None) -> list[dict]:
    p = path or ROOT / "state" / "learn" / "journal.jsonl"
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["kind"] == "decision" and r["data"].get("bot") == bot and r["data"].get("action") == kind:
            out.append(dict(r["data"], id=r["id"], recorded_at=r["recorded_at"]))
    return out


def pit_bars(bars: list[dict], decided_at: str, minutes: int = 5) -> tuple[list[dict], dict]:
    """The bars complete by the decision, and a leak check over them."""
    recs = P.bar_records("x", bars, minutes, "replay")
    known = [r for r in recs if r["available_at"] <= decided_at]
    chk = P.leak_check(decided_at, known)
    return [r["bar"] for r in known], chk


# ---------------------------------------------------------------------------------------------------- replay
def replay_orb_pair(sym: str, day_bars: dict, decided_at: str, sma: dict | None, equity: float = 100_000.0,
                    max_risk: float | None = None) -> dict:
    """Run today's ORB-pair rule (bot/daytrade_live.plan_pair) bar by bar on the bars complete by the decision,
    exactly as the live loop sees them; returns its first plan or skip, and the leak check."""
    from ..daytrade_live import plan_pair
    seen = {}
    leaks = []
    for s, bs in day_bars.items():
        known, chk = pit_bars(bs, decided_at)
        seen[s] = with_hm(known)
        leaks += chk["violations"]
    mine = seen.get(sym) or []
    result, steps = None, 0
    for i in range(len(mine)):
        cut = mine[i]["hm"]
        prefix = {s: [b for b in bs if b["hm"] <= cut] for s, bs in seen.items()}
        steps += 1
        r = plan_pair(prefix, sym, equity, max_risk=max_risk, sma=sma)
        if r and ("side" in r or "skip" in r):
            result = dict(r, at_bar=cut)
            break
    return {"rule": "bot/daytrade_live.plan_pair (current code)", "result": result, "bars_used": {s: len(b) for s, b in seen.items()},
            "last_bar_used": max((b[-1]["t"] for b in seen.values() if b), default=None), "leak_check": {"ok": not leaks, "violations": leaks},
            "steps": steps}


def replay_skill_core(bars: list[dict], decided_at: str) -> dict:
    """The skill pack's MECHANICAL CORE only (its news filter and look-alike check are not replayed): the first
    5-minute close above the 09:30-09:45 high, stop at the middle of that range, target 2R."""
    known, chk = pit_bars(bars, decided_at)
    b = with_hm(known)
    rng = [x for x in b if x["hm"] < "09:45"]
    if len(rng) < 3:
        return {"rule": "skill-pack mechanical core", "result": {"skip": "opening range incomplete"}, "leak_check": chk}
    hi, lo = max(x["h"] for x in rng), min(x["l"] for x in rng)
    mid = (hi + lo) / 2
    for x in b:
        if x["hm"] >= "09:45" and x["c"] > hi:
            per = x["c"] - mid
            return {"rule": "skill-pack mechanical core", "leak_check": chk,
                    "result": {"side": "buy", "ref": x["c"], "stop": round(mid, 2), "target": round(x["c"] + 2 * per, 2), "at_bar": x["hm"]}}
    return {"rule": "skill-pack mechanical core", "result": None, "leak_check": chk}


def same_decision(original: dict, replayed: dict | None) -> dict:
    if not replayed or "side" not in replayed:
        return {"same": False, "why": f"today's rule would not enter: {(replayed or {}).get('skip') or 'no signal by the decision time'}"}
    side_o = "buy" if original["side"] == "LONG" else "sell"
    diffs = []
    if replayed["side"] != side_o:
        diffs.append(f"side {replayed['side']} vs {side_o}")
    for k in ("stop", "target"):
        o = (original.get("planned") or {}).get(k)
        if o is not None and abs(float(o) - float(replayed[k])) > 0.011:
            diffs.append(f"{k} {replayed[k]} vs {o}")
    if original.get("qty") and replayed.get("qty") and int(original["qty"]) != int(replayed["qty"]):
        diffs.append(f"qty {replayed['qty']} vs {int(original['qty'])}")
    return {"same": not diffs, "differences": diffs}


# ---------------------------------------------------------------------------------------------------- execution
def simulate_trade(side: str, qty: float, decided_at: str, stop: float, target: float | None, bars: list[dict],
                   level: int = 3, flatten_hm: str = "15:55", costs: dict | None = None) -> dict:
    """Entry by a market order accepted at the decision (it fills at the next bar's open, with costs), then the
    bracket: the stop and the target are checked bar by bar (a bar that reaches both counts as the stop, AMBIGUOUS),
    gaps fill at the open, anything still open is closed at the open of the flatten bar."""
    sim = X.Simulator(level=level, costs=costs)
    o = sim.submit({"client_order_id": f"cf-{decided_at}-{side}-{qty}", "symbol": "S", "side": side, "qty": qty, "type": "market",
                    "tif": "day"}, decided_at)
    hb = with_hm(bars)
    entry = None
    for b in hb:
        f = sim.on_bar("S", {**b, "end": (ts(b["t"]) + timedelta(minutes=5)).isoformat()})
        if f:
            entry = entry or f[0]
            if o["state"] == "FILLED":
                last_fill = f[-1]
                break
    if not entry:
        return {"filled": False, "why": "no bar after the decision to fill the entry"}
    qty_f = o["filled_qty"]
    avg_in = o["avg_fill"]
    pos_side = "long" if side == "buy" else "short"
    exit_px, why, amb = None, "flatten", False
    c = {**X.DEFAULT_COSTS, **(costs or {})}
    start = ts(o["fills"][-1]["at"])
    for b in hb:
        if ts(b["t"]) <= start:
            continue
        if b["hm"] >= flatten_hm:
            exit_px, why = float(b["o"]), "flattened at 15:55"
            break
        r = X.bracket_exit(pos_side, stop, target if target else (1e12 if pos_side == "long" else -1e12), {"o": b["o"], "h": b["h"], "l": b["l"]})
        if r:
            exit_px, why, amb = r["exit"], r["reason"] + (" (gap)" if r.get("gap") else ""), r["ambiguous"]
            break
    if exit_px is None:
        exit_px, why = float(hb[-1]["c"]), "last bar of the day"
    sgn = 1 if pos_side == "long" else -1
    exit_side = "sell" if pos_side == "long" else "buy"
    if level >= 2 and not why.startswith("target"):
        exit_px = exit_px - sgn * exit_px * (c["half_spread_bps"] + c["slippage_bps"]) / 1e4     # market exits pay the spread
    fee = 0.0
    if level >= 2:
        sell_px = exit_px if exit_side == "sell" else avg_in
        fee = sell_px * qty_f * c["sec_fee_rate"] + min(qty_f * c["taf_per_share"], c["taf_cap"]) + sum(x["fee"] for x in o["fills"])
    pnl = sgn * (exit_px - avg_in) * qty_f - fee
    return {"filled": True, "entry": avg_in, "entry_at": entry["at"], "exit": exit_px, "exit_why": why, "ambiguous": amb,
            "qty": qty_f, "fees": fee, "pnl": pnl, "level": level}


def idealized_trade(side: str, qty: float, ref: float, stop: float, target: float | None, bars_after: list[dict],
                    flatten_hm: str = "15:55") -> dict:
    """What a naive backtest assumes: in at the signal close, out exactly at the stop or target (target first if
    both), or at the 15:55 bar's open; no costs."""
    pos = "long" if side == "buy" else "short"
    sgn = 1 if pos == "long" else -1
    for b in with_hm(bars_after):
        if b["hm"] >= flatten_hm:
            return {"entry": ref, "exit": float(b["o"]), "exit_why": "flatten", "pnl": sgn * (float(b["o"]) - ref) * qty}
        hit_t = target is not None and ((b["h"] >= target) if pos == "long" else (b["l"] <= target))
        hit_s = (b["l"] <= stop) if pos == "long" else (b["h"] >= stop)
        if hit_t:
            return {"entry": ref, "exit": target, "exit_why": "target", "pnl": sgn * (target - ref) * qty}
        if hit_s:
            return {"entry": ref, "exit": stop, "exit_why": "stop", "pnl": sgn * (stop - ref) * qty}
    return {"entry": ref, "exit": None, "exit_why": "no exit bar", "pnl": 0.0}


# ---------------------------------------------------------------------------------------------------- counterfactuals
MAJOR_RELEASES = ("FOMC", "Consumer Price Index", "Employment Situation", "Gross Domestic Product", "Personal Income and Outlays")


def catalyst_day(cal: dict, day: str, symbol: str) -> list[str]:
    """Catalysts that were on the calendar for that session (all of them were published days before)."""
    out = []
    for e in cal.get("events", []):
        d = ts(e["at"]).astimezone(NY).date().isoformat()
        if d == day and (any(m in e["name"] for m in MAJOR_RELEASES)):
            out.append(e["name"])
        if e.get("symbol") == symbol and e.get("kind") == "earnings announcement":
            ed = ts(e["at"]).astimezone(NY)
            if abs((ed.date() - date.fromisoformat(day)).days) <= 1:
                out.append(e["name"])
    return out


def counterfactuals(dec: dict, base: dict, sip_bars: list[dict], cal: dict, replay: dict | None) -> dict:
    """The pre-registered alternatives, each against the realistic base result of the trade as taken."""
    out = {}
    q = float(base.get("qty") or dec.get("qty") or 0)
    side = "buy" if dec["side"] == "LONG" else "sell"
    plan = dec.get("planned") or {}
    out["CF1 half size"] = {"pnl": base["pnl"] / 2 if base.get("filled") else 0.0, "note": "linear in size at this order size"}
    out["CF2 stay in cash"] = {"pnl": 0.0}
    risk = plan.get("risk_usd")
    out["CF3 original $500 risk rule"] = {"pnl": base["pnl"], "note": "the trade already respected the $500 cap"} if (risk or 0) <= 500.0 else \
        {"pnl": base["pnl"] * 500.0 / risk, "note": f"planned risk {risk} cut to 500"}
    day = ts(dec["decision_ts"]).astimezone(NY).date().isoformat()
    cats = catalyst_day(cal, day, dec["instrument"]["ticker"])
    out["CF4 catalyst restriction"] = {"pnl": 0.0 if cats else base["pnl"], "skipped": bool(cats), "catalysts": cats}
    sig = [b for b in sip_bars if b["t"] < dec["decision_ts"]]
    vol = float(sig[-1]["v"]) if sig else None
    big = vol is not None and q > 0.01 * vol
    out["CF5 liquidity filter"] = {"pnl": 0.0 if big else base["pnl"], "skipped": big, "signal_bar_volume": vol,
                                   "order_share_of_volume": (q / vol) if vol else None}
    if replay is not None:
        takes = bool(replay.get("result") and "side" in replay["result"])
        out["CF6 current rule"] = {"pnl": base["pnl"] if takes else 0.0, "skipped": not takes,
                                   "why": None if takes else (replay.get("result") or {}).get("skip")}
    return out


# ---------------------------------------------------------------------------------------------------- the run
def broker_round_trip(dec: dict, root: Path | None = None) -> dict | None:
    """The trade's actual round trip from the broker-fill reconciliation (state/daytrade_reconcile.json)."""
    try:
        rec = json.loads(((root or ROOT) / "state" / "daytrade_reconcile.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    sym = dec["instrument"]["ticker"]
    d = ts(dec["decision_ts"])
    best = None
    for rt in rec.get("round_trips", []):
        if rt["symbol"] != sym or rt["side"] != dec["side"]:
            continue
        gap = abs((ts(rt["entry_time"]) - d).total_seconds())
        if gap <= 20 * 60 and (best is None or gap < best[0]):
            best = (gap, rt)
    return best[1] if best else None


def run_day_trades(api, cal: dict, fetch_bars, root: Path | None = None) -> dict:
    """GitHub job: every day-trader entry, replayed and simulated on that day's bars (IEX as the bot saw them for the
    replay, SIP for execution and volume). Bars are used in the run and only their hashes are kept."""
    from ..daytrade_live import TREND_DAYS
    decs = decisions("enter")
    days = sorted({ts(d["decision_ts"]).astimezone(NY).date().isoformat() for d in decs})
    cache, hashes = {}, {}
    for day in days:
        d0 = date.fromisoformat(day)
        a = datetime.combine(d0, datetime.min.time().replace(hour=9, minute=30), NY).astimezone(UTC).isoformat()
        b = datetime.combine(d0, datetime.min.time().replace(hour=16, minute=0), NY).astimezone(UTC).isoformat()
        syms = sorted({"SPY", "QQQ"} | {x["instrument"]["ticker"] for x in decs if ts(x["decision_ts"]).astimezone(NY).date().isoformat() == day})
        for s in syms:
            for feed in ("iex", "sip"):
                bars, h = fetch_bars(api, s, a, b, timeframe="5Min", adjustment="raw", feed=feed)
                cache[(day, s, feed)] = bars
                hashes[f"{day} {s} 5Min {feed}"] = h
        sma = {}
        for s in ("SPY", "QQQ"):
            daily, h = fetch_bars(api, s, (d0 - timedelta(days=TREND_DAYS * 2 + 15)).isoformat(), (d0 - timedelta(days=1)).isoformat(),
                                  timeframe="1Day", adjustment="all", feed="sip")
            hashes[f"{day} {s} 1Day sip"] = h
            closes = [x["c"] for x in daily if x["t"][:10] < day]
            if len(closes) >= TREND_DAYS:
                sma[s] = sum(closes[-TREND_DAYS:]) / TREND_DAYS
        cache[(day, "sma")] = sma
    rows = []
    for dec in decs:
        day = ts(dec["decision_ts"]).astimezone(NY).date().isoformat()
        sym = dec["instrument"]["ticker"]
        iex = {s: cache.get((day, s, "iex")) or [] for s in ("SPY", "QQQ")}
        sip = cache.get((day, sym, "sip")) or []
        if dec["strategy"].startswith("orb"):
            from ..daytrade_live import CORRELATED_RISK_FACTOR, TRADE_RISK_USD
            pf = dec.get("portfolio") or {}
            mr = TRADE_RISK_USD * CORRELATED_RISK_FACTOR if (pf.get("same_direction_before") or 0) > 0 else None
            rp = replay_orb_pair(sym, iex, dec["decision_ts"], cache.get((day, "sma")), equity=float(pf.get("equity_prev_close") or 100_000.0),
                                 max_risk=mr)
        else:
            rp = replay_skill_core(cache.get((day, sym, "iex")) or [], dec["decision_ts"])
        same = same_decision(dec, rp.get("result"))
        rt = broker_round_trip(dec, root)
        plan = dec.get("planned") or {}
        stop, target = plan.get("stop"), plan.get("target")
        res = (rp.get("result") or {})
        if stop is None and "stop" in res:                 # records before 30 Nov did not store the plan
            stop, target = res["stop"], res.get("target")
        side = "buy" if dec["side"] == "LONG" else "sell"
        qty = float(dec.get("qty") or (rt or {}).get("qty") or 0)
        real = simulate_trade(side, qty, dec["decision_ts"], stop, target, sip) if (stop and qty and sip) else {"filled": False, "why": "no plan stored and none replayed"}
        ref = res.get("ref") or (rt or {}).get("entry")
        after = [b for b in sip if b["t"] >= dec["decision_ts"]]
        ideal = idealized_trade(side, qty, float(ref), stop, target, after) if (stop and qty and ref and after) else None
        actual = {"entry": rt["entry"], "exit": rt["exit"], "pnl": rt["pnl"], "exit_time": rt["exit_time"]} if rt else None
        cf = counterfactuals(dec, real, sip, cal, rp) if real.get("filled") else {}
        rows.append({"plan_recorded": (dec.get("planned") or {}).get("stop") is not None,
                     "planned_risk": (dec.get("planned") or {}).get("risk_usd"),
                     "catalyst_day": bool(catalyst_day(cal, day, sym)),
                     "decision": dec["id"], "strategy": dec["version"], "symbol": sym, "side": dec["side"], "qty": qty,
                     "decided_at": dec["decision_ts"], "decision_time_quality": dec.get("decision_ts_quality"),
                     "replay": rp, "same_decision": same, "idealized": ideal, "realistic": real, "actual": actual,
                     "counterfactuals": cf, "status": "INCONCLUSIVE (one trade; a hypothesis to pre-register and test on other days)"})
    return {"rows": rows, "bars_sha256": hashes, "counterfactuals_defined": COUNTERFACTUALS,
            "data": "Alpaca 5-minute bars: IEX feed for the replay (what the bot read), SIP for execution and volume; prices not saved"}


def dedupe(rows: list[dict]) -> tuple[list[dict], list[str]]:
    """The learning journal holds some trades twice (the skill trader's own log and the trade backfill): one decision
    per symbol, side and decision time; the duplicates are named."""
    seen, out, dup = {}, [], []
    for r in rows:
        k = (r["symbol"], r["side"], r["decided_at"])
        if k in seen:
            dup.append(f"{r['decision']} duplicates {seen[k]}")
            continue
        seen[k] = r["decision"]
        out.append(r)
    return out, dup


def summarize(res: dict) -> dict:
    """Totals that keep like with like. Execution is compared only on trades whose stop and target were RECORDED at
    the decision (30 Nov onwards); counterfactuals are measured against the ACTUAL broker result of every trade, and
    all of them are in-sample and inconclusive."""
    rows, dup = dedupe(res["rows"])
    clean = [r for r in rows if (r.get("planned_recorded") if "planned_recorded" in r else True) and r.get("idealized")
             and r["realistic"].get("filled") and r.get("actual") and r.get("plan_recorded")]
    tot = lambda rs, k: round(sum(r[k]["pnl"] for r in rs), 2)
    act = [r for r in rows if r.get("actual")]
    cf = {k: 0.0 for k in COUNTERFACTUALS}
    unknown = {k: 0 for k in COUNTERFACTUALS}
    for r in act:
        a = r["actual"]["pnl"]
        c = r.get("counterfactuals") or {}
        cf["CF1 half size"] += a / 2
        cf["CF2 stay in cash"] += 0.0
        risk = r.get("planned_risk")
        cf["CF3 original $500 risk rule"] += a if not risk or risk <= 500 else a * 500 / risk
        if "CF4 catalyst restriction" in c:
            cf["CF4 catalyst restriction"] += 0.0 if c["CF4 catalyst restriction"]["skipped"] else a
        else:
            unknown["CF4 catalyst restriction"] += 1
            cf["CF4 catalyst restriction"] += 0.0 if r.get("catalyst_day") else a
        if "CF5 liquidity filter" in c:
            cf["CF5 liquidity filter"] += 0.0 if c["CF5 liquidity filter"]["skipped"] else a
        else:
            unknown["CF5 liquidity filter"] += 1
            cf["CF5 liquidity filter"] += a
        res_ = (r["replay"].get("result") or {})
        takes = "side" in res_ and res_["side"] == ("buy" if r["side"] == "LONG" else "sell")
        cf["CF6 current rule"] += a if takes else 0.0
    return {"decisions_in_journal": len(res["rows"]), "duplicates_in_journal": dup, "decisions": len(rows),
            "replayed_same_as_original": sum(1 for r in rows if r["same_decision"]["same"]),
            "same_side_stop_target": sum(1 for r in rows if r["same_decision"]["same"] or
                                         all(d.startswith("qty") for d in r["same_decision"].get("differences") or ["x"])),
            "leaks": sum(1 for r in rows if not r["replay"]["leak_check"]["ok"]),
            "execution_compared_on": [r["decision"] for r in clean], "compared_trades": len(clean),
            "on_compared_trades": {"idealized": tot(clean, "idealized"), "realistic": tot(clean, "realistic"), "actual": tot(clean, "actual")},
            "ambiguous_bars": sum(1 for r in clean if r["realistic"].get("ambiguous")),
            "actual_total": round(sum(r["actual"]["pnl"] for r in act), 2), "with_actual": len(act),
            "counterfactual_totals_vs_actual": {k: round(v, 2) for k, v in cf.items()}, "counterfactual_unknowns": unknown,
            "status": "INCONCLUSIVE: in-sample, 2-3 weeks of trades; the 20-day trend filter in today's rule was adopted on 27 Nov AFTER "
                      "the 17-25 Nov trades, so CF6 cannot validate it; any of these is a hypothesis to pre-register and test on new days"}


def record(res: dict, path: Path | None = None) -> int:
    """Each replay is a new record referring to its decision; the journal's decision record is never touched."""
    from ..learn.core import Log
    L = Log(path or LOG_FILE)
    L.repair()
    n = 0
    for r in res["rows"]:
        rid = f"REPLAY-{r['decision']}-{res.get('code_version', 'v1')}"
        _, added = L.append("replay", rid, r, "bot/reality/replay.py", ref=r["decision"])
        n += added
    return n
