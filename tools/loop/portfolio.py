"""Portfolio of surviving strategies: correlations, sizing inside the locked limits, and the benchmarks.

Built only from strategies whose latest version PASSED the pipeline (memory status "survivor"). With fewer than
MIN_STRATEGIES survivors there is no portfolio, and the report says so; the correlation table of every tested
strategy is still shown, as information for choosing what to research next (it proposes nothing).

Rules, fixed in advance:
  - prefer uncorrelated: strategies are taken best Sharpe first, and one whose daily returns correlate above
    MAX_CORR with a strategy already taken is left out (more of the same adds risk, not diversification)
  - weights: inverse volatility of each strategy's track, no strategy above MAX_WEIGHT
  - the combined ETF holdings are cut to the locked limits (bot.risk_lock.clip_weights) every day
  - reported against SPY and a 60/40 SPY/IEF mix rebalanced monthly, over the same days, with costs
"""
from __future__ import annotations

import math
from typing import Dict, List

from bot import risk_lock as RL

from . import backtest as B
from . import data as D

MIN_STRATEGIES = 2
MAX_CORR = 0.70
MAX_WEIGHT = 0.50


def corr(a: List[float], b: List[float]) -> float:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else 0.0


def matrix(tracks: Dict[str, Dict[str, float]]) -> dict:
    names = sorted(tracks)
    common = sorted(set.intersection(*(set(t) for t in tracks.values()))) if tracks else []
    cols = {k: [tracks[k][d] for d in common] for k in names}
    return {"names": names, "days": len(common),
            "corr": {a: {b: round(corr(cols[a], cols[b]), 3) for b in names} for a in names}}


def build(tracks: Dict[str, Dict[str, float]], weights_by_day: Dict[str, Dict[str, Dict[str, float]]], sharpe: Dict[str, float]) -> dict:
    """tracks: strategy -> date -> daily net return; weights_by_day: strategy -> date -> ETF weights held."""
    if len(tracks) < MIN_STRATEGIES:
        return {"built": False, "why": f"{len(tracks)} surviving strateg{'y' if len(tracks) == 1 else 'ies'}; "
                                       f"a portfolio needs at least {MIN_STRATEGIES}", "members": []}
    order = sorted(tracks, key=lambda k: -(sharpe.get(k) or -9))
    cm = matrix(tracks)["corr"]
    take: List[str] = []
    left_out = {}
    for k in order:
        hit = [t for t in take if cm[k][t] > MAX_CORR]
        if hit:
            left_out[k] = f"correlation {cm[k][hit[0]]:.2f} with {hit[0]}"
        else:
            take.append(k)
    if len(take) < MIN_STRATEGIES:
        return {"built": False, "why": "the survivors are too alike: " + "; ".join(f"{k}: {v}" for k, v in left_out.items()),
                "members": take}
    common = sorted(set.intersection(*(set(tracks[k]) for k in take)))
    vol = {k: B.stats([tracks[k][d] for d in common]) for k in take}
    inv = {k: 1.0 / max(1e-9, _sd([tracks[k][d] for d in common])) for k in take}
    tot = sum(inv.values())
    w = {k: min(MAX_WEIGHT, v / tot) for k, v in inv.items()}
    s = sum(w.values())
    w = {k: v / s for k, v in w.items()}
    r, cut_days = [], 0
    for d in common:
        etf: Dict[str, float] = {}
        for k in take:
            for sym, x in (weights_by_day.get(k, {}).get(d) or {}).items():
                etf[sym] = etf.get(sym, 0.0) + w[k] * x
        _, cut = RL.clip_weights(etf)
        cut_days += bool(cut)
        r.append(sum(w[k] * tracks[k][d] for k in take))
    return {"built": True, "members": take, "weights": w, "left_out": left_out, "days": len(common),
            "first": common[0], "last": common[-1], "stats": B.stats(r), "member_stats": vol,
            "days_over_limits": cut_days, "returns": dict(zip(common, r))}


def _sd(x: List[float]) -> float:
    m = sum(x) / len(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def benchmarks(start: str, end: str) -> dict:
    px = D.prices(["SPY", "IEF", "BIL"], start, end)
    days = D.calendar(px)
    cl = D.aligned(px, days)
    spy, ief = D.returns(cl["SPY"])[1:], D.returns(cl["IEF"])[1:]
    me = [i + 1 < len(days) and days[i + 1][:7] != days[i][:7] for i in range(len(days))]
    w, r6040 = 0.6, []
    for i in range(1, len(days)):
        x = w * (spy[i - 1] or 0) + (1 - w) * (ief[i - 1] or 0)
        r6040.append(x)
        g = w * (1 + (spy[i - 1] or 0))
        w = 0.6 if me[i] else g / (g + (1 - w) * (1 + (ief[i - 1] or 0)))
    return {"SPY": B.stats([x or 0 for x in spy]), "60/40 SPY/IEF": B.stats(r6040), "first": days[1], "last": days[-1]}
