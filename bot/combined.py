"""
combined.py - one risk budget across BOTH paper bots (owner's request, 2 Dec 2026).

The long-term bot and the day trader run in separate paper accounts with their own limits. Seen together:

  COMBINED_MAX_DRAWDOWN  10% below the two accounts' combined peak -> the day trader takes no new trades
                         (the long-term bot keeps its own 25% halt; it only trades monthly)
  SAME-DIRECTION RULE    when the long-term bot already holds US stocks (VOO and the like) worth more than
                         US_STOCK_SHARE of its equity, a LONG day trade in SPY/QQQ (or any US stock) adds to
                         the same bet, so its risk is halved. Shorts hedge it and are left alone.

Inputs come from committed state: state/alpaca_snapshot.json (the long-term account's positions and equity,
written every weekday; positions change only at the monthly rebalance), state/equity.csv (long-term equity
history) state/runs.json (long-term equity after every daily run) and state/daytrade_live.json (day-trader equity history). Read-only; never trades, never writes.
"""
from __future__ import annotations

import json
from pathlib import Path

COMBINED_MAX_DRAWDOWN = 0.10
US_STOCK_SHARE = 0.20
SAME_DIRECTION_FACTOR = 0.5
US_STOCK_ETFS = {"VOO", "SPY", "IVV", "VTI", "QQQ", "DIA", "IWM"}

ROOT = Path(__file__).resolve().parent.parent
SNAP = ROOT / "state" / "alpaca_snapshot.json"
LT_RUNS = ROOT / "state" / "runs.json"
DT_STATE = ROOT / "state" / "daytrade_live.json"


def _json(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return {}


def long_term(snap_path: Path = SNAP) -> dict:
    """{'equity', 'us_stock_value', 'us_stock_share'} for the long-term account, from the latest snapshot."""
    s = _json(snap_path)
    eq = float((s.get("account") or {}).get("equity") or 0)
    us = sum(float(p.get("market_value") or 0) for p in s.get("positions", []) if p.get("symbol") in US_STOCK_ETFS)
    return {"equity": eq, "us_stock_value": us, "us_stock_share": us / eq if eq else 0.0}


def combined_history(lt_path: Path = LT_RUNS, dt_path: Path = DT_STATE) -> list:
    """[(date, combined equity)] for days where both accounts have a value (each carried forward)."""
    lt = {r["date"]: float(r["equity"]) for r in _json(lt_path).get("runs", []) if r.get("equity")}
    dt = {d["date"]: float(d["equity"]) for d in _json(dt_path).get("days", []) if d.get("equity")}
    out, a, b = [], None, None
    for d in sorted(set(lt) | set(dt)):
        a = lt.get(d, a); b = dt.get(d, b)
        if a is not None and b is not None:
            out.append((d, a + b))
    return out


def status(dt_equity: float, lt: dict | None = None, hist: list | None = None) -> dict:
    lt = lt if lt is not None else long_term()
    hist = hist if hist is not None else combined_history()
    now = dt_equity + lt["equity"] if lt["equity"] else None
    peak = max([v for _, v in hist] + ([now] if now else [])) if (hist or now) else None
    dd = (now - peak) / peak if now and peak else 0.0
    return {"combined_equity": now, "combined_peak": peak, "drawdown": dd, "limit": -COMBINED_MAX_DRAWDOWN,
            "lt_us_stock_share": lt["us_stock_share"], "same_direction_halving": lt["us_stock_share"] > US_STOCK_SHARE}


def check(side: str, dt_equity: float, lt: dict | None = None, hist: list | None = None):
    """Before a day-trading order: (ok, risk_factor, why). side is 'buy' or 'sell'."""
    st = status(dt_equity, lt, hist)
    if not st["combined_equity"]:             # fail closed: the shared limit cannot be checked, so no new risk
        return False, 0.0, ("the long-term account's value cannot be read (state/alpaca_snapshot.json), so the limit on both "
                            "bots together cannot be checked - no new day trades")
    if st["combined_equity"] and st["drawdown"] <= -COMBINED_MAX_DRAWDOWN:
        return False, 0.0, (f"both bots together are {st['drawdown']:.1%} below their combined peak "
                            f"(limit -{COMBINED_MAX_DRAWDOWN:.0%}) - no new day trades")
    if side == "buy" and st["same_direction_halving"]:
        return True, SAME_DIRECTION_FACTOR, (f"the long-term bot already holds {st['lt_us_stock_share']:.0%} in US stocks - "
                                              "a long day trade adds to the same bet, risk halved")
    return True, 1.0, ""
