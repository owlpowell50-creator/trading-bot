"""From target weights to a daily return track, net of costs. Standard library; no orders, no broker.

Timing: weights decided at day i's close are held from day i's close, so they earn day i+1's return onward; prices of
day i+1 are never used for a decision at day i. Between rebalances the weights drift with prices (no free rebalancing), and a holding is left alone unless it is
off target by more than the long-term bot's no-trade band (bot.config no_trade_band, 10%).
Anything not invested is in the cash ETF (BIL), which earns its own return.

Risk limits: every target passes through bot.risk_lock.clip_weights first (long only, no ETF above the per-ETF limit,
no leverage), so no strategy can hold more than the accounts may; each cut is listed in the result.

Costs: COST_BPS per unit of turnover (sum of |trade| / equity), charged on the day of the trade. The default is the
long-term bot's own assumption, bot.config.DEFAULTS["cost_bps"] = 10 bp, which covers the half-spread, slippage and
fees of liquid ETFs with a margin (the order-level simulator, bot.reality.execution.DEFAULT_COSTS, charges about 2 bp a
side on these funds). The evidence harness then re-prices the track at 0x, 2x and 3x that cost.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from bot import config as _config
from bot import risk_lock as _RL

from . import data as D

COST_BPS = float(_config.DEFAULTS["cost_bps"])
BAND = float(_config.DEFAULTS["no_trade_band"])     # the long-term bot's no-trade band (bot/backtest.py apply_band)


def apply_band(cur: Dict[str, float], tgt: Dict[str, float], band: float = BAND) -> Dict[str, float]:
    """The bot's rule: leave a holding alone unless it is off target by more than `band`, or must be fully sold or
    bought. Same semantics as bot.backtest.apply_band (which needs numpy, so it is not imported here)."""
    out = {}
    for s in set(cur) | set(tgt):
        c, t = cur.get(s, 0.0), tgt.get(s, 0.0)
        out[s] = t if (t == 0.0 or c == 0.0 or abs(t - c) > band) else c
    return {s: x for s, x in out.items() if x > 1e-9}


def run(module, p: dict, days: List[str], closes: Dict[str, list], filters=(), cost_bps: float = COST_BPS,
        band: float = BAND, delay: int = 0) -> dict:
    """delay = trading days between the close that gives the signal and the close that trades it (the bots: 1).
    {"dates", "returns" (net), "costs" (daily cost charged), "weights" (held after each day), "trades"} for days[1:]."""
    tg = module.targets(closes, days, p, filters)
    if delay:
        tg = [None] * delay + list(tg[:-delay])
    rets = {s: D.returns(closes[s]) for s in closes}
    syms = sorted(set(module.UNIVERSE))
    w: Dict[str, float] = {}
    out_d, out_r, out_c, held, turns, clipped = [], [], [], [], [], []
    for i in range(len(days) - 1):
        # 1. rebalance at day i's close if the strategy says so
        cost = 0.0
        t = tg[i]
        if t is not None:
            t, cut = _RL.clip_weights(t)                 # the locked limits: no short, per-ETF cap, no leverage
            if cut:
                clipped.append({"date": days[i], "cut": cut})
            t = apply_band(w, {s: x for s, x in t.items() if x > 1e-9}, band)
            gross = sum(t.values())
            if gross > 1.0:                              # holdings the band left alone plus new ones: no money for more than 100%
                t = {s: x / gross for s, x in t.items()}
            turnover = sum(abs(t.get(s, 0.0) - w.get(s, 0.0)) for s in set(t) | set(w))
            if turnover > 1e-9:
                cost = turnover * cost_bps / 1e4
                turns.append({"date": days[i], "turnover": turnover, "from": dict(w), "to": dict(t)})
            w = dict(t)
        # 2. earn day i+1
        cash_w = max(0.0, 1.0 - sum(w.values()))
        rc = rets[D.CASH][i + 1] or 0.0
        r = cash_w * rc
        grown = {}
        for s, x in w.items():
            rs = rets[s][i + 1]
            rs = 0.0 if rs is None else rs
            r += x * rs
            grown[s] = x * (1 + rs)
        tot = cash_w * (1 + rc) + sum(grown.values())
        w = {s: x / tot for s, x in grown.items()} if tot > 0 else {}
        out_d.append(days[i + 1])
        out_r.append(r - cost)
        out_c.append(cost)
        held.append(dict(w))
    return {"dates": out_d, "returns": out_r, "costs": out_c, "weights": held, "trades": turns, "symbols": syms,
            "clipped": clipped}


def as_dict(dates: List[str], vals: List[float]) -> Dict[str, float]:
    return dict(zip(dates, vals))


def episodes(bt: dict, closes: Dict[str, list], days: List[str]) -> List[dict]:
    """The critic's 'trades': each holding of a symbol from one trade day to the next (a rebalance that changes the
    holdings, or the sale), with that symbol's price return over the stretch. An always-invested strategy (risk
    parity) therefore has one trade per symbol per rebalance; an in-or-out rule has one per round trip."""
    idx = {d: i for i, d in enumerate(days)}
    bounds = [idx[t["date"]] for t in bt["trades"]] + [len(days) - 1]
    out = []
    for k in range(len(bounds) - 1):
        i0, i1 = bounds[k], bounds[k + 1]
        held = bt["trades"][k]["to"]
        for s, w in held.items():
            p0, p1 = closes[s][i0], closes[s][i1]
            if w > 1e-6 and p0 and p1:
                out.append({"symbol": s, "entry": days[i0], "exit": days[i1], "entry_i": i0, "exit_i": i1,
                            "weight": w, "return": p1 / p0 - 1.0})
    return out


def stats(r: List[float]) -> dict:
    import math
    n = len(r)
    if n < 2:
        return {"cagr": None, "sharpe": None, "worst_fall": None}
    eq, peak, dd = 1.0, 1.0, 0.0
    for x in r:
        eq *= 1 + x
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
    m = sum(r) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in r) / (n - 1))
    return {"cagr": eq ** (252 / n) - 1, "sharpe": (m / sd * math.sqrt(252)) if sd > 0 else None, "worst_fall": dd}
