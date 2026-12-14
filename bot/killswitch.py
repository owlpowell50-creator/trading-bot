"""
killswitch.py - hard limits for the day-trading account, checked in code before EVERY order.

A limit written in a prompt or a note is a suggestion; these are not. guard() runs immediately
before each POST /v2/orders. A breach of the daily-loss or drawdown limit writes state/halt.json,
and from then on every order is refused - today and on later days - until a person deletes that
file (or sets "halted": false). Nothing here can be overridden by a message, a note or a model.

  MAX_DAILY_LOSS  2% of the day's starting equity  (realised + open P&L)
  MAX_DRAWDOWN    8% below the account's peak equity
  MAX_TRADE_RISK  1% of equity at risk between entry and stop, per order
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

MAX_DAILY_LOSS = 0.02
MAX_DRAWDOWN = 0.08
MAX_TRADE_RISK = 0.01

ROOT = Path(__file__).resolve().parent.parent
HALT_FILE = ROOT / "state" / "halt.json"
STATE = ROOT / "state" / "daytrade_live.json"


def halted(path: Path = HALT_FILE):
    """The halt record if trading is halted, else None. No file means not halted. A file that exists but cannot be
    read as a record counts as halted (fail closed; owner's decision 8 Dec 2026): damage must never lift a halt."""
    if not path.exists():
        return None
    try:
        h = json.loads(path.read_text())
    except Exception:  # noqa: BLE001
        h = None
    if not isinstance(h, dict):
        return {"halted": True, "unreadable": True, "at": "unknown",
                "reason": f"state/{path.name} exists but cannot be read - treated as halted",
                "how_to_resume": "a person repairs or deletes state/halt.json after reviewing the account"}
    return h if h.get("halted") else None


def halt(reason: str, path: Path = HALT_FILE, **detail):
    rec = {"halted": True, "reason": reason, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "how_to_resume": "a person deletes state/halt.json after reviewing the account", **detail}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1))
    return rec


def peak_equity(current: float, state_path: Path = STATE) -> float:
    pk = current
    try:
        st = json.loads(state_path.read_text())
        vals = [d.get("equity") for d in st.get("days", []) if d.get("equity")]
        if st.get("start_equity"):
            vals.append(st["start_equity"])
        pk = max([current] + vals)
    except Exception:  # noqa: BLE001
        pass
    return pk


def status(equity: float, start_eq: float, peak: float) -> dict:
    day = (equity - start_eq) / start_eq if start_eq else 0.0
    dd = (equity - peak) / peak if peak else 0.0
    return {"daily_pnl_pct": day, "drawdown_pct": dd, "daily_limit": -MAX_DAILY_LOSS, "drawdown_limit": -MAX_DRAWDOWN}


def guard(risk: float, equity: float, start_eq: float, peak: float, path: Path = HALT_FILE):
    """(True, '') if the order may go; otherwise (False, reason). Breaching an account limit halts trading."""
    h = halted(path)
    if h:
        return False, f"TRADING HALTED since {h.get('at')}: {h.get('reason')}"
    s = status(equity, start_eq, peak)
    if s["drawdown_pct"] <= -MAX_DRAWDOWN:
        h = halt(f"drawdown limit hit: {s['drawdown_pct']:.2%} below the peak ${peak:,.0f} (limit -{MAX_DRAWDOWN:.0%})", path,
                 equity=equity, peak=peak)
        return False, "TRADING HALTED - " + h["reason"]
    if s["daily_pnl_pct"] <= -MAX_DAILY_LOSS:
        h = halt(f"daily loss limit hit: {s['daily_pnl_pct']:.2%} today (limit -{MAX_DAILY_LOSS:.0%})", path,
                 equity=equity, start_equity=start_eq)
        return False, "TRADING HALTED - " + h["reason"]
    if risk > MAX_TRADE_RISK * equity + 1e-9:
        return False, f"order risks ${risk:,.0f}, above the {MAX_TRADE_RISK:.0%}-of-equity limit (${MAX_TRADE_RISK * equity:,.0f})"
    return True, ""
