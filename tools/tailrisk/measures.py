"""Risk measures for the out-of-sample tracks. The risk scorecard's module (tools/risk/metrics.py, PR 61) is used
when it is importable, so both report the same numbers; until it is merged the same definitions run here (simple
daily returns in; VaR and CVaR from log returns, historical, as positive loss fractions; max drawdown from the equity
curve). `SOURCE` says which one produced a run's numbers.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence

try:  # pragma: no cover - depends on whether PR 61 is merged
    from tools.risk import metrics as _X
    SOURCE = "tools/risk/metrics.py"
except ImportError:
    _X = None
    SOURCE = "tools/tailrisk/measures.py (same definitions as tools/risk/metrics.py, which is not merged yet)"

TRADING_DAYS = 252


def _logs(r):
    return [math.log1p(x) for x in r if x is not None and x > -1.0]


def _q(s, q):
    s = sorted(s)
    h = (len(s) - 1) * q
    lo = math.floor(h)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (h - lo) * (s[hi] - s[lo])


def var_hist(r: Sequence[float], c: float = 0.95) -> Optional[float]:
    if _X:
        return _X.var_hist(r, c)
    lr = _logs(r)
    return None if len(lr) < 2 else -math.expm1(_q(lr, 1 - c))


def cvar_hist(r: Sequence[float], c: float = 0.95) -> Optional[float]:
    if _X:
        return _X.cvar_hist(r, c)
    lr = _logs(r)
    if len(lr) < 2:
        return None
    cut = _q(lr, 1 - c)
    tail = [x for x in lr if x <= cut]
    return -math.expm1(sum(tail) / len(tail))


def vol_annual(r: Sequence[float]) -> Optional[float]:
    if _X:
        return _X.volatility(r)["annual"]
    lr = _logs(r)
    if len(lr) < 2:
        return None
    m = sum(lr) / len(lr)
    return math.sqrt(sum((x - m) ** 2 for x in lr) / (len(lr) - 1)) * math.sqrt(TRADING_DAYS)


def max_dd(r: Sequence[float]) -> float:
    if _X:
        return _X.max_dd(r)
    e, p, dd = 1.0, 1.0, 0.0
    for x in r:
        e *= 1 + x
        p = max(p, e)
        dd = min(dd, e / p - 1)
    return -dd


def cagr(r: Sequence[float]) -> Optional[float]:
    if not r:
        return None
    e = 1.0
    for x in r:
        e *= 1 + x
    return e ** (TRADING_DAYS / len(r)) - 1


def sharpe(r: Sequence[float], rf: Sequence[float]) -> Optional[float]:
    ex = [a - b for a, b in zip(r, rf)]
    if len(ex) < 2:
        return None
    m = sum(ex) / len(ex)
    sd = math.sqrt(sum((x - m) ** 2 for x in ex) / (len(ex) - 1))
    return None if sd == 0 else m / sd * math.sqrt(TRADING_DAYS)


def table(r: Sequence[float], rf: Sequence[float]) -> dict:
    return {"days": len(r), "cagr": cagr(r), "vol": vol_annual(r), "var95": var_hist(r, 0.95),
            "cvar95": cvar_hist(r, 0.95), "cvar99": cvar_hist(r, 0.99), "max_dd": max_dd(r), "sharpe": sharpe(r, rf)}
