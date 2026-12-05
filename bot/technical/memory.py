"""
memory.py - the signal memory of the Technical Market Analyst (Financial Brain 45.0), connected to the Financial Brain
39.0 learning machinery (bot.learn.core.Log: append-only, SHA-256 hash chain, amendments instead of edits).

  state/learn/technical_signals.jsonl        (demonstrations: state/learn/demo/technical_signals.jsonl)
  kinds: protocol (written before a replay), analysis (one signal, exactly as issued), observation (what happened
         afterwards), amendment (a correction; the signal itself is never rewritten)

Three kinds of outcome are kept apart:
  simulated trade   a BUY CANDIDATE whose entry triggered: stop / targets / time exit from later daily bars (ledger.evaluate
                    of Financial Brain 41.0: gaps fill at the open, same-bar touches are AMBIGUOUS)
  unfilled          a BUY CANDIDATE whose entry never triggered before expiry
  hypothetical      the price path after ANY assessment (HOLD, SELL, NO TRADE included): returns 5, 20 and 60 sessions after
                    the reference close, and whether a SELL/REDUCE call was followed by a fall, a HOLD by no invalidation
"""
from __future__ import annotations

import hashlib
import json

from ..learn.core import Log, STATE, DEMO, now_utc
from ..opportunity import ledger as OL

LOG = STATE / "technical_signals.jsonl"
DEMO_LOG = DEMO / "technical_signals.jsonl"
HORIZONS = (5, 20, 60)


def log(demo=False) -> Log:
    return Log(DEMO_LOG if demo else LOG)


def signal_id(sym, when, as_of, assessment):
    h = hashlib.sha1(json.dumps([sym, as_of, assessment, when]).encode()).hexdigest()[:6]
    return f"TA-{when.replace('-', '').replace(':', '').replace('T', '-')[:13]}-{sym}-{h}"


def observe(sig: dict, later: list) -> dict:
    """What happened after a signal, from the daily bars after its as_of date (oldest first)."""
    ref = sig["reference_price"]
    out = {"evaluated_at": now_utc(), "bars_after": len(later), "kind": "hypothetical", "forward": {}}
    for n in HORIZONS:
        if len(later) >= n:
            out["forward"][f"{n}"] = round(later[n - 1]["c"] / ref - 1, 4)
    a = sig["assessment"]
    if a.startswith("SELL") and "20" in out["forward"]:
        out["sell_followed_by_fall_20"] = out["forward"]["20"] < 0
    if a.startswith("HOLD") and sig.get("invalidation_price"):
        out["hold_invalidated_within_20"] = any(b["c"] < sig["invalidation_price"] for b in later[:20])
    lv = sig.get("levels")
    if a.startswith("BUY") and lv:
        o = OL.evaluate(lv["setup"], later, lv["cost_bp_round_trip"])
        out["trade"] = o
        out["kind"] = "simulated trade" if o["triggered"] else ("unfilled" if o["status"] == "EXPIRED" else "pending")
        if o.get("status", "").startswith("STOPPED") and lv["setup"]["setup_type"] == "ta_breakout":
            out["false_breakout"] = o.get("sessions_held") is not None and o["sessions_held"] <= 3
    out["complete"] = len(later) >= max(HORIZONS) and out["kind"] != "pending"
    return out
