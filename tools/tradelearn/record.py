"""One complete record per trade, from the bots' own records (the learning journal). Research only.

Every trade the paper bots made, every shadow entry (the rule fired while a bot was on its cash / no-trade policy)
and every skipped day-trade candidate whose outcome was replayed becomes one record in the hash-chained
state/tradelearn/trades.jsonl, in one of three classes that are never mixed:

    paper           a real fill on a paper account (day trader or long-term)
    shadow          the strategy's own rule fired but no order was sent; the outcome is the learning job's replay
    counterfactual  a candidate the rule skipped, with the outcome its bracket would have had (replay)

Fields: signal (what fired, when, what the rule saw), reason (the thesis and the deciding evidence), entry, exit,
size, slippage (measured against the research cost model), the market regime at entry, the outcome, rule checks
(rule breaks, the review's grid), entry-time features (the only ones a rule could use) and outcome-only features
(reported, never used for a filter), and `missing`: what the bots did not store, named, never filled in afterwards.

The record id is the journal's trade id, so a re-run adds only what is new. When a source record changes (a journal
amendment corrects a P&L), the change is written as an amendment pointing at the original; nothing is rewritten.
The recorder works from the first trade: as soon as the bots' close job puts a trade in the journal, the next run
records it in full.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo

from bot.learn import core as LC

from . import SOURCE
from . import regime as RG

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "tradelearn"
TRADES = STATE / "trades.jsonl"
NY = ZoneInfo("America/New_York")
CLASSES = ("paper", "shadow", "counterfactual")

RULE_BREAK_KINDS = {"position carried overnight", "exit against the rules", "risk-limit violation", "excessive position size",
                    "order outside allowed conditions", "ignored invalidation condition", "chasing price", "overtrading",
                    "invalid order sizing", "parameter change after a loss without evidence"}
SLIPPAGE_KINDS = {"slippage", "high spread", "illiquidity", "delayed execution", "unfavourable execution assumption"}


def trades_log(path: Path = TRADES) -> LC.Log:
    return LC.Log(path)


def _model_bp() -> float:
    from tools import costs
    return float(costs.ASSUMED_BP)


def _max_trade_risk() -> float:
    from bot import killswitch
    return float(killswitch.MAX_TRADE_RISK)


def _ny(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(NY)
    except ValueError:
        return None


def session_bucket(ts: Optional[str]) -> Optional[str]:
    t = _ny(ts)
    if t is None:
        return None
    m = t.hour * 60 + t.minute
    if m < 10 * 60 + 30:
        return "09:30-10:30 NY"
    if m < 12 * 60:
        return "10:30-12:00 NY"
    if m < 14 * 60:
        return "12:00-14:00 NY"
    return "14:00-16:00 NY"


def _p_bucket(p) -> Optional[str]:
    if p is None:
        return None
    p = float(p)
    return "time machine p(target) < 30%" if p < 0.30 else "time machine p(target) 30-40%" if p < 0.40 else "time machine p(target) >= 40%"


def _result(x) -> Optional[str]:
    if x is None:
        return None
    return "win" if x > 0 else "loss" if x < 0 else "flat"


def _hold_bucket(mins) -> Optional[str]:
    if mins is None:
        return None
    return "held < 30 min" if mins < 30 else "held 30-120 min" if mins <= 120 else "held > 120 min"


def entry_features(dec: dict, regime: dict) -> Dict[str, str]:
    """Things known at the moment of entry. A proposed filter may only use these."""
    f = {"strategy": dec.get("strategy"), "symbol": (dec.get("instrument") or {}).get("ticker"), "side": dec.get("side"),
         "session": session_bucket(dec.get("decision_ts"))}
    for k, v in (regime.get("parts") or {}).items():
        f[f"regime {k}"] = v
    ev = dec.get("evidence") or {}
    tm = ev.get("time_machine") or {}
    if tm.get("p_target") is not None:
        f["time machine"] = _p_bucket(tm.get("p_target"))
    if "news" in ev:
        f["news"] = "news flagged" if ev.get("news") else "no news flagged"
    pf = dec.get("portfolio") or {}
    if pf.get("same_direction_before") is not None:
        f["same-way trade earlier that day"] = "yes" if pf["same_direction_before"] > 0 else "no"
    return {k: v for k, v in f.items() if v is not None}


def _signal(dec: dict, check: Optional[dict]) -> dict:
    ev = dec.get("evidence") or {}
    s = {"strategy_version": dec.get("version"), "signal_ts": dec.get("decision_ts"),
         "timestamp_quality": dec.get("decision_ts_quality"), "planned": dec.get("planned")}
    orb = (ev.get("orb") or {}).get("evidence") or (check or {}).get("evidence")
    if orb:
        mine = orb.get("mine") or {}
        s["what_fired"] = (f"{mine.get('symbol')} broke its opening range {mine.get('range')} to the "
                           f"{(mine.get('break') or {}).get('side')} at the {(mine.get('break') or {}).get('bar')} bar"
                           + (f"; 20-day average {orb.get('sma20')}" if orb.get("sma20") else ""))
        s["seen"] = orb
    elif ev.get("or_high") is not None:
        s["what_fired"] = f"5-minute close above the 15-minute opening high {ev.get('or_high')} (low {ev.get('or_low')})"
        s["seen"] = {k: ev.get(k) for k in ("or_high", "or_low", "news", "time_machine")}
    else:
        s["what_fired"] = None
    if check:
        s["entry_check"] = {"verdict": check.get("verdict"), "checks": check.get("checks"), "reconstructed": check.get("reconstructed")}
    return s


def _reason(dec: dict) -> dict:
    ev = dec.get("evidence") or {}
    tm = ev.get("time_machine") or {}
    return {"thesis": dec.get("thesis"), "expected": dec.get("expected"), "invalidation": dec.get("invalidation"),
            "deciding_evidence": tm.get("verdict"), "skip_reason": dec.get("skip_reason")}


def _rules(dec: dict, review: Optional[dict], check: Optional[dict], risk_pct, carried) -> dict:
    breaks, slips = [], []
    for m in (review or {}).get("mistakes") or []:
        line = f"{m.get('kind')}: {m.get('evidence') or ''}".strip(": ")
        if m.get("kind") in SLIPPAGE_KINDS:
            slips.append(line)
        elif m.get("kind") in RULE_BREAK_KINDS or m.get("category") in ("process", "risk"):
            breaks.append(line)
    if check and str(check.get("verdict", "")).startswith("does not follow"):
        breaks.append(f"entry: {check['verdict']}")
    if risk_pct is not None and risk_pct > _max_trade_risk() + 1e-9:
        breaks.append(f"risk {risk_pct:.2%} of equity is above the {_max_trade_risk():.0%} per-order limit")
    if carried and not any("overnight" in b for b in breaks):
        breaks.append("position carried overnight (the day trader is flat by 15:55)")
    return {"rule_breaks": breaks, "review_slippage": slips, "review_grid": (review or {}).get("grid"),
            "decision_quality": (review or {}).get("decision_quality"), "execution_quality": (review or {}).get("execution_quality")}


def _day_trade(J: LC.Log, dec_rec: dict) -> Optional[dict]:
    did = dec_rec["id"]
    dec = J.view(did)["data"]
    action = dec.get("action")
    out = J.view(f"{did}~OUT")
    shadow = J.view(f"{did}~SHADOW")
    fco = J.view(f"FC-{did}~OUT")
    if action == "enter" and out and out["data"].get("status") == "closed":
        klass, o = "paper", out["data"]
    elif action == "shadow-enter" and (shadow or fco):
        klass, o = "shadow", (shadow or fco)["data"]
    elif action == "skip" and fco and fco["data"].get("r") is not None:
        klass, o = "counterfactual", fco["data"]
    else:
        return None                       # an open trade, or a skip with no replayed outcome: nothing to learn yet
    rv = next((J.view(r["id"]) for r in J.by_ref(did) if r["kind"] == "review"), None)
    review = rv["data"] if rv else None
    ck = J.view(f"{did}~ENTRY")
    check = ck["data"] if ck else None
    day = did[3:13] if did.startswith("DT-2") else (dec.get("decision_ts") or "")[:10]
    if did.startswith("DT-SHADOW-") or did.startswith("DT-SKIP-"):
        day = did.split("-", 2)[2][:10]
    reg = RG.regime_at(day, dec.get("regime"))
    planned = dec.get("planned") or {}
    qty = dec.get("qty") if klass == "paper" else planned.get("qty")
    entry_px = o.get("entry_price") if klass == "paper" else (o.get("entry") or planned.get("entry"))
    risk = planned.get("risk_usd")
    eq = (dec.get("portfolio") or {}).get("equity_prev_close")
    risk_pct = round(risk / eq, 5) if (risk and eq) else None
    r = o.get("r")
    costs = o.get("costs") if klass == "paper" else None
    model = _model_bp()
    slip = None
    if costs:
        rt = (costs.get("entry_bp") or 0) + (costs.get("exit_bp") or 0)
        slip = {"entry_bp": costs.get("entry_bp"), "exit_bp": costs.get("exit_bp"), "round_trip_bp": round(rt, 2),
                "model_round_trip_bp": model, "excess_bp": round(rt - model, 2), "cost_r": costs.get("cost_r"),
                "source": "state/costs.json (fills against the signal price), via the journal"}
    carried = bool(o.get("carried_overnight"))
    rules = _rules(dec, review, check, risk_pct, carried)
    mins = o.get("holding_minutes")
    feats = entry_features(dec, reg)
    after = {"exit": o.get("how") or o.get("outcome"), "holding": _hold_bucket(mins)}
    if slip:
        after["slippage"] = ("round trip within the model" if slip["round_trip_bp"] <= model else
                             "round trip 1-2x the model" if slip["round_trip_bp"] <= 2 * model else "round trip above 2x the model")
    missing = []
    if klass == "paper":
        if not (dec.get("evidence") or {}).get("orb") and not check and (dec.get("evidence") or {}).get("or_high") is None:
            missing.append("signal bar and what the rule saw (not stored before 4 Dec 2026)")
        if dec.get("backfilled"):
            missing.append("signal time (the fill time is used; backfilled record)")
        if not slip:
            missing.append("slippage (no fill-versus-signal measurement in state/costs.json)")
        if planned.get("stop") is None:
            missing.append("stop level")
        if not o.get("how"):
            missing.append("exit reason (stop, target or close-out was not stored)")
    else:
        missing.append("fills: a replay at the next bar's open, not an order (slippage not measurable)")
    return {
        "trade": did, "class": klass, "bot": dec.get("bot"), "strategy": dec.get("strategy"), "version": dec.get("version"),
        "symbol": (dec.get("instrument") or {}).get("ticker"), "side": dec.get("side"), "day": day,
        "signal": _signal(dec, check), "reason": _reason(dec),
        "entry": {"ts": o.get("entry_ts") or dec.get("decision_ts"), "price": entry_px, "planned_price": planned.get("entry")},
        "exit": {"ts": o.get("exit_ts"), "price": o.get("exit_price") or o.get("exit"), "how": o.get("how") or o.get("outcome"),
                 "date": o.get("exit_date") or day, "carried_overnight": carried},
        "size": {"qty": qty, "notional_usd": round(qty * entry_px, 2) if (qty and entry_px) else None, "risk_usd": risk,
                 "equity_before": eq, "risk_pct_equity": risk_pct},
        "slippage": slip, "regime": reg,
        "outcome": {"metric": "R", "value": r, "pnl_usd": o.get("pnl_usd"), "result": _result(r), "holding_minutes": mins,
                    "method": o.get("method") or o.get("source")},
        "rules": rules, "features": feats, "after_entry": {k: v for k, v in after.items() if v}, "missing": missing,
        "sources": sorted({did, f"{did}~OUT" if out else None, f"{did}~SHADOW" if shadow else None, f"FC-{did}~OUT" if fco else None,
                           (rv or {}).get("id"), f"{did}~ENTRY" if ck else None} - {None}),
    }


def _long_term(J: LC.Log) -> List[dict]:
    """Round trips of the long-term account from its own fills: a buy closed by a later sell of the same fund."""
    fills = sorted([r for r in J.load() if r["kind"] == "fill" and r["data"].get("bot") == "long-term"],
                   key=lambda r: r["data"].get("filled_at") or "")
    openb: Dict[str, List[dict]] = {}
    out = []
    for r in fills:
        f = r["data"]
        if f["side"] == "buy":
            openb.setdefault(f["symbol"], []).append(r)
        elif f["side"] == "sell" and openb.get(f["symbol"]):
            b = openb[f["symbol"]].pop(0)
            bf = b["data"]
            day = (bf.get("filled_at") or "")[:10]
            dec = J.view(f"LT-{day}")
            d = dec["data"] if dec else {}
            reg = RG.regime_at(day, None)
            qty = min(bf["qty"], f["qty"])
            exit_day = (f.get("filled_at") or "")[:10]
            pays = [c["data"] for c in J.load() if c["kind"] == "corporate_action" and c["data"].get("symbol") == f["symbol"]
                    and day <= str(c["data"].get("ex_date")) <= exit_day]
            per_share = sum(float(c.get("rate") or 0) for c in pays)
            price_ret = (f["price"] / bf["price"] - 1) if bf["price"] else None
            ret = ((f["price"] + per_share) / bf["price"] - 1) if bf["price"] else None   # total return: payouts count
            th = next((h for h in d.get("holdings_thesis") or [] if h.get("asset") == f["symbol"]), None)
            feats = {"strategy": "core", "symbol": f["symbol"], "side": "LONG"}
            feats.update({f"regime {k}": v for k, v in (reg.get("parts") or {}).items()})
            out.append({
                "trade": f"LT-RT-{f['symbol']}-{day}", "class": "paper", "bot": "long-term", "strategy": "core",
                "version": d.get("version") or "core@v1", "symbol": f["symbol"], "side": "LONG", "day": day,
                "signal": {"strategy_version": d.get("version"), "signal_ts": d.get("decision_ts"), "what_fired":
                           (f"{f['symbol']} ranked {th['rank']} on 3/6/12-month momentum (score {th['score']})" if th else None),
                           "seen": d.get("signal")},
                "reason": {"thesis": d.get("thesis"), "expected": d.get("expected"), "invalidation":
                           [th["invalidation"]] if th else None, "deciding_evidence": d.get("headline")},
                "entry": {"ts": bf.get("filled_at"), "price": bf["price"], "planned_price": None},
                "exit": {"ts": f.get("filled_at"), "price": f["price"], "how": "sold at the rebalance",
                         "date": (f.get("filled_at") or "")[:10], "carried_overnight": None},
                "size": {"qty": round(qty, 6), "notional_usd": round(qty * bf["price"], 2), "risk_usd": None,
                         "equity_before": d.get("equity"), "risk_pct_equity": None},
                "slippage": None, "regime": reg,
                "outcome": {"metric": "return", "value": round(ret, 5) if ret is not None else None,
                            "price_return": round(price_ret, 5) if price_ret is not None else None,
                            "payouts_per_share": per_share or None,
                            "pnl_usd": round(qty * (f["price"] + per_share - bf["price"]), 2), "result": _result(ret), "holding_minutes": None,
                            "method": "the account's own fills" + (" plus the fund payout the paper broker never credited "
                                                                    "(state/distributions.json)" if pays else "")},
                "rules": {"rule_breaks": [], "review_slippage": [], "review_grid": None},
                "features": feats, "after_entry": {}, "missing": ["slippage (market orders; the reference price was not stored)",
                                                                   "per-trade risk (the long-term bot sizes by weight, not by stop)"]
                + ([] if th else ["the signal of the buy day (only status and equity were stored)"]),
                "sources": [b["id"], r["id"]] + ([f"LT-{day}"] if dec else []),
            })
    return out


def build(J: Optional[LC.Log] = None) -> List[dict]:
    """Every learnable trade in the journal, as full records (not written)."""
    J = J or LC.journal()
    out = []
    for r in J.load():
        if r["kind"] == "decision" and r["id"].startswith(("DT-", "SK-")) and r["data"].get("bot") == "day-trader":
            x = _day_trade(J, r)
            if x:
                out.append(x)
    out += _long_term(J)
    return out


def _diff(old: dict, new: dict) -> dict:
    return {k: new[k] for k in new if LC.canon(old.get(k)) != LC.canon(new[k])}


def run(J: Optional[LC.Log] = None, T: Optional[LC.Log] = None) -> dict:
    """Write new trades; write an amendment where a source changed. Returns counts."""
    T = T or trades_log()
    if T.load() is not None and T.torn:
        T.repair()
    added = amended = 0
    for x in build(J):
        cur = T.view(x["trade"])
        if cur is None:
            T.append("trade", x["trade"], x, SOURCE)
            added += 1
        else:
            ch = _diff(cur["data"], x)
            ch.pop("regime", None)           # a regime provider arriving later does not rewrite what was recorded at the time
            if ch:
                T.amend(x["trade"], ch, "a source record changed (journal amendment or later data)", SOURCE, by="tradelearn")
                amended += 1
    return {"added": added, "amended": amended, "total": len(all_trades(T))}


def all_trades(T: Optional[LC.Log] = None) -> List[dict]:
    T = T or trades_log()
    return [T.view(r["id"])["data"] for r in T.load() if r["kind"] == "trade"]


def verify(T: Optional[LC.Log] = None) -> tuple:
    return (T or trades_log()).verify()
