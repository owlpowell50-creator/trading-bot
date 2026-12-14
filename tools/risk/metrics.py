"""Risk measures on a daily return track. Standard library only; pure functions, no files, no network, no orders.

Inputs are simple daily returns r_t (0.01 = +1%). Where a measure is defined on log returns, ln(1 + r_t) is used.
Losses (VaR, CVaR, drawdown) are reported as positive fractions of equity (0.02 = a 2% loss).

  volatility(r)                  standard deviation of log returns, daily and x sqrt(252)
  rolling_vol(r, 60)             the same over each trailing 60 days (annualised)
  var_all(r)                     one-day VaR at 95% and 99%: historical, parametric (normal), Monte Carlo
  cvar_all(r)                    expected shortfall beyond each VaR, same three ways
  drawdown(dates, r)             max drawdown with its peak, low and recovery dates, and the current drawdown
  beta_alpha(r, m)               OLS of R = alpha + beta * Rm + e: beta = cov(R, Rm) / var(Rm), alpha (daily and x 252)
  rolling_beta(r, m, 126)        beta over each trailing window

Monte Carlo: 20,000 one-day draws from a Student-t whose degrees of freedom come from the track's excess kurtosis
(method of moments, nu = 4 + 6 / kurtosis, kept within 3..30; normal-like tracks get 30) and whose mean and variance
equal the track's. So it differs from the parametric (normal) figure exactly when the track has fat tails. The seed is
fixed per track, so a rerun gives the same numbers.
"""
from __future__ import annotations

import math
import random
from statistics import NormalDist
from typing import Dict, List, Optional, Sequence

TRADING_DAYS = 252
LEVELS = (0.95, 0.99)
MC_DRAWS = 20000
_N = NormalDist()


def logs(r: Sequence[float]) -> List[float]:
    return [math.log1p(x) for x in r if x is not None and x > -1.0]


def _mean(x: Sequence[float]) -> float:
    return sum(x) / len(x)


def _sd(x: Sequence[float]) -> float:
    if len(x) < 2:
        return float("nan")
    m = _mean(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def quantile(x: Sequence[float], q: float) -> float:
    """Linear interpolation between order statistics (numpy's default 'linear' method)."""
    s = sorted(x)
    if not s:
        return float("nan")
    h = (len(s) - 1) * q
    lo = math.floor(h)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (h - lo) * (s[hi] - s[lo])


# ------------------------------------------------------------------------------------------------------ volatility
def volatility(r: Sequence[float]) -> Dict[str, Optional[float]]:
    lr = logs(r)
    if len(lr) < 2:
        return {"daily": None, "annual": None, "n": len(lr)}
    d = _sd(lr)
    return {"daily": d, "annual": d * math.sqrt(TRADING_DAYS), "n": len(lr)}


def rolling_vol(r: Sequence[float], window: int = 60) -> List[Optional[float]]:
    """Annualised volatility of log returns over each trailing `window` days (None until the window is full).
    Running sums, so a 20-year track costs one pass."""
    lr = [math.log1p(x) for x in r]
    out: List[Optional[float]] = []
    s = s2 = 0.0
    for i, x in enumerate(lr):
        s += x
        s2 += x * x
        if i >= window:
            y = lr[i - window]
            s -= y
            s2 -= y * y
        if i + 1 >= window:
            var = max(0.0, (s2 - s * s / window) / (window - 1))
            out.append(math.sqrt(var) * math.sqrt(TRADING_DAYS))
        else:
            out.append(None)
    return out


# ------------------------------------------------------------------------------------------------------ VaR / CVaR
def _moments(x: Sequence[float]):
    n = len(x)
    m = _mean(x)
    sd = _sd(x)
    if not sd or sd != sd or sd == 0:
        return m, sd, 0.0
    k = sum((v - m) ** 4 for v in x) / n / (sd ** 4) - 3.0
    return m, sd, k


def t_dof(excess_kurtosis: float) -> float:
    if excess_kurtosis <= 0.2:
        return 30.0
    return max(3.0, min(30.0, 4.0 + 6.0 / excess_kurtosis))


def mc_draws(r: Sequence[float], n: int = MC_DRAWS, seed: int = 7) -> List[float]:
    """Simulated one-day log returns: Student-t with the track's mean, variance and (via nu) fat tails."""
    lr = logs(r)
    m, sd, k = _moments(lr)
    if sd != sd or not sd:
        return [m] * n
    nu = t_dof(k)
    scale = sd * math.sqrt((nu - 2.0) / nu)          # a t with nu dof has variance nu / (nu - 2)
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        z = rng.gauss(0.0, 1.0)
        chi = rng.gammavariate(nu / 2.0, 2.0)
        out.append(m + scale * z / math.sqrt(chi / nu))
    return out


def _loss(lr: float) -> float:
    """A log return as a loss fraction of equity (positive = money lost)."""
    return -math.expm1(lr)


def var_hist(r: Sequence[float], c: float) -> Optional[float]:
    lr = logs(r)
    return None if len(lr) < 2 else _loss(quantile(lr, 1 - c))


def cvar_hist(r: Sequence[float], c: float) -> Optional[float]:
    lr = logs(r)
    if len(lr) < 2:
        return None
    cut = quantile(lr, 1 - c)
    tail = [x for x in lr if x <= cut]
    return _loss(_mean(tail)) if tail else None


def var_param(r: Sequence[float], c: float) -> Optional[float]:
    lr = logs(r)
    if len(lr) < 2:
        return None
    m, sd = _mean(lr), _sd(lr)
    return _loss(m + sd * _N.inv_cdf(1 - c))


def cvar_param(r: Sequence[float], c: float) -> Optional[float]:
    """Normal expected shortfall: E[X | X <= q] = mu - sd * pdf(z) / (1 - c)."""
    lr = logs(r)
    if len(lr) < 2:
        return None
    m, sd = _mean(lr), _sd(lr)
    z = _N.inv_cdf(1 - c)
    return _loss(m - sd * _N.pdf(z) / (1 - c))


def var_all(r: Sequence[float], seed: int = 7, draws: Optional[List[float]] = None) -> Dict[str, Dict[str, Optional[float]]]:
    sim = draws if draws is not None else (mc_draws(r, seed=seed) if len(logs(r)) >= 2 else [])
    out = {}
    for c in LEVELS:
        k = f"{round(c * 100)}"
        out[k] = {"historical": var_hist(r, c), "parametric": var_param(r, c),
                  "monte_carlo": _loss(quantile(sim, 1 - c)) if sim else None}
    return out


def cvar_all(r: Sequence[float], seed: int = 7, draws: Optional[List[float]] = None) -> Dict[str, Dict[str, Optional[float]]]:
    sim = draws if draws is not None else (mc_draws(r, seed=seed) if len(logs(r)) >= 2 else [])
    out = {}
    for c in LEVELS:
        k = f"{round(c * 100)}"
        mc = None
        if sim:
            cut = quantile(sim, 1 - c)
            tail = [x for x in sim if x <= cut]
            mc = _loss(_mean(tail)) if tail else None
        out[k] = {"historical": cvar_hist(r, c), "parametric": cvar_param(r, c), "monte_carlo": mc}
    return out


# ------------------------------------------------------------------------------------------------------ drawdown
def equity(r: Sequence[float], start: float = 1.0) -> List[float]:
    out, e = [], start
    for x in r:
        e *= 1 + x
        out.append(e)
    return out


def drawdown(dates: Sequence[str], r: Sequence[float]) -> dict:
    """Largest peak-to-later-low fall of the equity curve built from r (the curve starts at 1.0 the day before
    dates[0]). Recovery = first day equity is back at the old peak; None while it has not recovered."""
    if not r:
        return {"max": None, "peak": None, "low": None, "recovered": None, "recovery_days": None,
                "peak_to_recovery_days": None, "current": None, "current_peak": None, "days_under": None, "n": 0}
    eq = equity(r)
    peak_v, peak_i = 1.0, -1                        # -1 = the starting level, before dates[0]
    best = (0.0, -1, -1)                             # (dd, peak index, low index)
    for i, e in enumerate(eq):
        if e > peak_v:
            peak_v, peak_i = e, i
        dd = e / peak_v - 1.0
        if dd < best[0]:
            best = (dd, peak_i, i)
    dd, pi, li = best
    day = lambda i: "start of the record" if i < 0 else dates[i]  # noqa: E731
    rec_i = None
    if dd < 0:
        pv = 1.0 if pi < 0 else eq[pi]
        rec_i = next((j for j in range(li + 1, len(eq)) if eq[j] >= pv - 1e-12), None)
    cur_peak_v, cur_peak_i = 1.0, -1
    for i, e in enumerate(eq):
        if e >= cur_peak_v:
            cur_peak_v, cur_peak_i = e, i
    cur = eq[-1] / cur_peak_v - 1.0
    return {"max": -dd if dd < 0 else 0.0, "peak": day(pi) if dd < 0 else None, "low": dates[li] if dd < 0 else None,
            "recovered": dates[rec_i] if rec_i is not None else None,
            "recovery_days": (rec_i - li) if rec_i is not None else None,
            "peak_to_recovery_days": (rec_i - pi) if rec_i is not None else None,
            "current": -cur if cur < 0 else 0.0, "current_peak": day(cur_peak_i) if cur < 0 else None,
            "days_under": (len(eq) - 1 - cur_peak_i) if cur < 0 else 0, "n": len(r)}


def max_dd(r: Sequence[float]) -> float:
    e, p, dd = 1.0, 1.0, 0.0
    for x in r:
        e *= 1 + x
        p = max(p, e)
        dd = min(dd, e / p - 1)
    return -dd


# ------------------------------------------------------------------------------------------------------ beta / alpha
def beta_alpha(r: Sequence[float], m: Sequence[float]) -> dict:
    """OLS on paired days: beta = cov(R, Rm) / var(Rm); alpha = mean(R) - beta * mean(Rm) (daily; x 252 annual)."""
    pairs = [(a, b) for a, b in zip(r, m) if a is not None and b is not None]
    n = len(pairs)
    if n < 3:
        return {"beta": None, "alpha_daily": None, "alpha_annual": None, "alpha_t": None, "r2": None, "corr": None, "n": n}
    x = [b for _, b in pairs]
    y = [a for a, _ in pairs]
    mx, my = _mean(x), _mean(y)
    sxx = sum((v - mx) ** 2 for v in x)
    syy = sum((v - my) ** 2 for v in y)
    sxy = sum((u - mx) * (v - my) for u, v in zip(x, y))
    if sxx <= 0:
        return {"beta": None, "alpha_daily": None, "alpha_annual": None, "alpha_t": None, "r2": None, "corr": None, "n": n}
    beta = sxy / sxx
    alpha = my - beta * mx
    resid = [v - alpha - beta * u for u, v in zip(x, y)]
    s2 = sum(e * e for e in resid) / (n - 2)
    se_a = math.sqrt(s2 * (1.0 / n + mx * mx / sxx)) if s2 > 0 else 0.0
    corr = sxy / math.sqrt(sxx * syy) if syy > 0 else None
    return {"beta": beta, "alpha_daily": alpha, "alpha_annual": alpha * TRADING_DAYS,
            "alpha_t": (alpha / se_a) if se_a > 0 else None, "r2": (corr * corr) if corr is not None else None,
            "corr": corr, "n": n}


def rolling_beta(r: Sequence[float], m: Sequence[float], window: int = 126) -> List[Optional[float]]:
    """Beta over each trailing `window` days (running sums; None until full or where the market has no variance)."""
    out: List[Optional[float]] = []
    sx = sy = sxx = sxy = 0.0
    for i in range(len(r)):
        a, b = r[i], m[i]
        sx += b
        sy += a
        sxx += b * b
        sxy += a * b
        if i >= window:
            a0, b0 = r[i - window], m[i - window]
            sx -= b0
            sy -= a0
            sxx -= b0 * b0
            sxy -= a0 * b0
        if i + 1 >= window:
            vx = sxx - sx * sx / window
            out.append((sxy - sx * sy / window) / vx if vx > 1e-14 else None)
        else:
            out.append(None)
    return out
