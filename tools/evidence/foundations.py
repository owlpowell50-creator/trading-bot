"""Quant foundations: the 25 building blocks of "Quantitative Finance From Scratch" (QuantFinanceToGo, free eBook),
written once, small and testable, so the rest of the Financial Brain can be checked against them.

Standard library only. Pure functions: no files, no network, no orders. Every function is checked against a worked
example from the book in tests/test_quant_foundations.py. Study notes: vault "Learning/Quant Foundations/".

  Area 1  money and time      simple_return, log_return, compound, log_total, future_value, present_value
  Area 2  chance              expected_value, sqrt_time_spread, normal_pdf, normal_share_within, normal_cdf
  Area 3  risk and reward     daily_vol, annualise_vol, sharpe, mix_with_cash, drag_growth, swing_left
  Area 4  mixing investments  covariance, correlation, two_asset_vol, equal_weight_vol, min_variance_weight,
                              beta, capm_expected
  Area 5  bets and bad days   kelly_binary, kelly_growth, monte_carlo_terminal, mc_standard_error, paths_for_error,
                              kurtosis, excess_kurtosis, normal_var, normal_es, historical_var, historical_es
  Area 6  evidence from data  mean_ci, years_for_ci, t_stat, p_two_sided, t_critical, ols, half_life,
                              expected_best_sharpe, net_return_after_costs
  Area 7  pricing             tools/pricing (bond_price, modified_duration, forward_price, binomial trees)

Conventions: returns are fractions (0.01 = 1%); "periods" is the number of periods in a year (252 trading days).
Volatility divides by N (the book's choice, and the population figure bot.learn.evaluate.sharpe uses) unless `ddof=1`.
"""
from __future__ import annotations

import math
import random
from statistics import NormalDist
from typing import Dict, List, Optional, Sequence, Tuple

N01 = NormalDist()
PERIODS = 252


def _clean(x) -> List[float]:
    return [float(v) for v in x if v is not None]


def mean(x: Sequence[float]) -> float:
    x = _clean(x)
    return math.fsum(x) / len(x)


def stdev(x: Sequence[float], ddof: int = 0) -> float:
    x = _clean(x)
    m = mean(x)
    return math.sqrt(math.fsum((v - m) ** 2 for v in x) / (len(x) - ddof))


# ------------------------------------------------------------------------------------------- area 1: money and time
def simple_return(p0: float, p1: float) -> float:
    """R = S1 / S0 - 1 (chapter 1)."""
    return p1 / p0 - 1.0


def log_return(p0: float, p1: float) -> float:
    """r = ln(S1 / S0) (chapter 1). Log returns ADD across periods; simple returns compound."""
    return math.log(p1 / p0)


def compound(simple_returns: Sequence[float]) -> float:
    """Total simple return of a sequence: (1 + R1)(1 + R2)... - 1. Never the plain sum."""
    out = 1.0
    for r in _clean(simple_returns):
        out *= 1.0 + r
    return out - 1.0


def log_total(simple_returns: Sequence[float]) -> float:
    """The same total as a log return: the sum of ln(1 + R)."""
    return math.fsum(math.log1p(r) for r in _clean(simple_returns))


def to_log(simple_returns: Sequence[float]) -> List[float]:
    return [math.log1p(r) for r in _clean(simple_returns)]


def future_value(pv: float, rate: float, years: float) -> float:
    """FV = PV (1 + i)^T (chapter 2)."""
    return pv * (1.0 + rate) ** years


def present_value(fv: float, rate: float, years: float) -> float:
    """PV = FV / (1 + i)^T (chapter 2)."""
    return fv / (1.0 + rate) ** years


# ------------------------------------------------------------------------------------------- area 2: chance
def expected_value(outcomes: Sequence[Tuple[float, float]]) -> float:
    """E[X] = sum p_k x_k over (probability, value) pairs (chapter 3)."""
    return math.fsum(p * x for p, x in outcomes)


def sqrt_time_spread(step_sd: float, steps: float) -> float:
    """Spread of a sum of independent steps: sigma * sqrt(n) (chapter 5). Breaks when steps are autocorrelated:
    see tools.evidence.errorbars.variance_ratio."""
    return step_sd * math.sqrt(steps)


def normal_pdf(x: float, mu: float = 0.0, sd: float = 1.0) -> float:
    """The bell curve's height (chapter 6)."""
    return math.exp(-((x - mu) ** 2) / (2 * sd * sd)) / (sd * math.sqrt(2 * math.pi))


def normal_cdf(x: float, mu: float = 0.0, sd: float = 1.0) -> float:
    return NormalDist(mu, sd).cdf(x)


def normal_share_within(k: float) -> float:
    """Share of a bell curve within k standard deviations of the mean: erf(k / sqrt 2) (chapter 6)."""
    return math.erf(k / math.sqrt(2))


# ------------------------------------------------------------------------------------------- area 3: risk and reward
def daily_vol(returns: Sequence[float], ddof: int = 0) -> float:
    """Standard deviation of daily returns (chapter 7; the book divides by N, ddof=1 divides by N - 1)."""
    return stdev(returns, ddof)


def annualise_vol(period_vol: float, periods: float = PERIODS) -> float:
    """sigma_year = sigma_day * sqrt(252): the square-root-of-time rule (chapters 5 and 7). Valid only for
    independent returns; tools.evidence.errorbars.variance_ratio shows how far a track is from that."""
    return period_vol * math.sqrt(periods)


def sharpe(mu: float, sd: float, rf: float = 0.0) -> Optional[float]:
    """(mu - rf) / sigma, all in the same units (chapter 8)."""
    return None if sd <= 0 else (mu - rf) / sd


def sharpe_from_returns(returns: Sequence[float], rf_per_period: float | Sequence[float] = 0.0,
                        periods: int = PERIODS) -> Optional[float]:
    """Annualised Sharpe ratio of a return series over the risk-free rate: mean excess / sd excess * sqrt(periods).
    rf_per_period is a number or a series the same length (a T-bill or cash-ETF return for each day)."""
    r = _clean(returns)
    if isinstance(rf_per_period, (int, float)):
        ex = [x - rf_per_period for x in r]
    else:
        ex = [x - y for x, y in zip(r, rf_per_period)]
    if len(ex) < 2:
        return None
    s = stdev(ex)
    return None if s == 0 else mean(ex) / s * math.sqrt(periods)


def mix_with_cash(mu: float, sd: float, rf: float, w: float) -> Dict[str, float]:
    """Holding w in the risky asset and 1 - w in the safe account: the Sharpe ratio does not change (chapter 8)."""
    m, s = w * mu + (1 - w) * rf, abs(w) * sd
    return {"mean": m, "vol": s, "sharpe": (m - rf) / s if s else float("nan")}


def annualise_sharpe(period_sharpe: float, periods: float = PERIODS) -> float:
    """SR_year = SR_period * sqrt(periods), for independent returns only (see errorbars.lo_sharpe otherwise)."""
    return period_sharpe * math.sqrt(periods)


def swing_left(s: float) -> float:
    """An up move of s followed by a down move of s leaves 1 - s^2 (chapter 9)."""
    return (1 + s) * (1 - s)


def drag_growth(mu: float, sd: float) -> float:
    """Growth rate kept: g ~ mu - sigma^2 / 2 (chapter 9; continuous-time / log approximation)."""
    return mu - sd * sd / 2


def volatility_drag(returns: Sequence[float], periods: int = PERIODS) -> Optional[dict]:
    """Average return against compound growth for a simple-return series (chapter 9):
      arithmetic  mean daily return x periods                        (what an average-of-returns reports)
      geometric   (1 + total)^(periods / n) - 1                      (what you actually compounded, the CAGR)
      drag        arithmetic - geometric                             (measured)
      formula     sigma^2 / 2 with sigma the annualised volatility   (the book's estimate of the drag, log terms)"""
    r = _clean(returns)
    n = len(r)
    if n < 2 or any(x <= -1 for x in r):
        return None
    arith = mean(r) * periods
    geo = (1 + compound(r)) ** (periods / n) - 1
    vol = stdev(r) * math.sqrt(periods)
    lr = to_log(r)
    log_growth = mean(lr) * periods
    return {"days": n, "arithmetic_annual": arith, "geometric_annual": geo, "drag": arith - geo,
            "vol_annual": vol, "formula_drag": vol * vol / 2, "log_growth_annual": log_growth,
            "formula_log_growth": arith - vol * vol / 2}


# ------------------------------------------------------------------------------------------- area 4: mixing investments
def covariance(x: Sequence[float], y: Sequence[float], ddof: int = 0) -> float:
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    mx = math.fsum(a for a, _ in pairs) / len(pairs)
    my = math.fsum(b for _, b in pairs) / len(pairs)
    return math.fsum((a - mx) * (b - my) for a, b in pairs) / (len(pairs) - ddof)


def correlation(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    """rho = Cov(X, Y) / (sigma_X sigma_Y) (chapter 10). Only straight-line links: rho = 0 is not independence."""
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    a, b = [p[0] for p in pairs], [p[1] for p in pairs]
    sa, sb = stdev(a), stdev(b)
    return None if sa == 0 or sb == 0 else covariance(a, b) / (sa * sb)


def two_asset_vol(w1: float, s1: float, s2: float, rho: float, w2: Optional[float] = None) -> float:
    """sigma_p^2 = w1^2 s1^2 + w2^2 s2^2 + 2 w1 w2 rho s1 s2 (chapter 11)."""
    w2 = 1 - w1 if w2 is None else w2
    return math.sqrt(max(0.0, w1 * w1 * s1 * s1 + w2 * w2 * s2 * s2 + 2 * w1 * w2 * rho * s1 * s2))


def equal_weight_vol(sd: float, n: int, rho: float) -> float:
    """N assets, equal weights, the same volatility and pairwise correlation: sigma sqrt(1/N + (1 - 1/N) rho)
    (chapter 11). As N grows it falls to the floor sigma sqrt(rho): shared market moves never diversify away."""
    return sd * math.sqrt(1 / n + (1 - 1 / n) * rho)


def portfolio_vol(weights: Sequence[float], cov: Sequence[Sequence[float]]) -> float:
    k = len(weights)
    return math.sqrt(max(0.0, math.fsum(weights[i] * weights[j] * cov[i][j] for i in range(k) for j in range(k))))


def min_variance_weight(s1: float, s2: float, rho: float) -> float:
    """Weight in asset 1 of the two-asset minimum-variance mix (chapter 12):
    (s2^2 - rho s1 s2) / (s1^2 + s2^2 - 2 rho s1 s2). Outside 0..1 means a short position."""
    return (s2 * s2 - rho * s1 * s2) / (s1 * s1 + s2 * s2 - 2 * rho * s1 * s2)


def frontier(mu: Sequence[float], cov: Sequence[Sequence[float]], points: int = 41, long_only: bool = True,
             step: float = 0.05) -> List[dict]:
    """The efficient frontier by grid search over weights (sum 1, long only by default): for each target volatility
    band the mix with the highest mean (chapter 12). Small universes only (the loop's ETF sleeves): steps**(k-1)."""
    k = len(mu)
    grid = [round(i * step, 10) for i in range(int(round(1 / step)) + 1)]
    mixes = []

    def rec(prefix):
        if len(prefix) == k - 1:
            last = round(1 - sum(prefix), 10)
            if last >= -1e-9:
                mixes.append(prefix + [max(0.0, last)])
            return
        for g in grid:
            if sum(prefix) + g <= 1 + 1e-9:
                rec(prefix + [g])
    rec([])
    pts = [(portfolio_vol(w, cov), math.fsum(a * b for a, b in zip(w, mu)), w) for w in mixes]
    pts.sort()
    out, best = [], -math.inf
    for v, m, w in pts:                     # keep only mixes that beat every calmer mix: the upper edge
        if m > best + 1e-12:
            best = m
            out.append({"vol": v, "mean": m, "weights": w})
    if len(out) > points:
        idx = sorted({round(i * (len(out) - 1) / (points - 1)) for i in range(points)})
        out = [out[i] for i in idx]
    return out


def beta(asset: Sequence[float], market: Sequence[float]) -> Optional[float]:
    """beta = Cov(R_i, R_m) / Var(R_m) (chapter 13)."""
    pairs = [(a, b) for a, b in zip(asset, market) if a is not None and b is not None]
    a, m = [p[0] for p in pairs], [p[1] for p in pairs]
    vm = stdev(m) ** 2
    return None if vm == 0 else covariance(a, m) / vm


def beta_from_corr(rho: float, s_asset: float, s_market: float) -> float:
    return rho * s_asset / s_market


def capm_expected(rf: float, b: float, market: float) -> float:
    """E[R_i] = rf + beta (E[R_m] - rf) (chapter 13)."""
    return rf + b * (market - rf)


# ------------------------------------------------------------------------------------------- area 5: bets, simulation, bad days
def kelly_binary(p: float, b: float) -> float:
    """Kelly share for a bet that wins b per 1 staked with probability p: f* = p - (1 - p) / b (chapter 14)."""
    return p - (1 - p) / b


def kelly_growth(f: float, p: float, b: float) -> float:
    """Average log growth per bet at fraction f: p ln(1 + b f) + (1 - p) ln(1 - f) (chapter 14)."""
    if f >= 1 or 1 + b * f <= 0:
        return -math.inf
    return p * math.log1p(b * f) + (1 - p) * math.log1p(-f)


def monte_carlo_terminal(start: float, mu_log: float, sd_log: float, years: int, paths: int, seed: int) -> List[float]:
    """Terminal wealth of `paths` paths with yearly log returns ~ Normal(mu_log, sd_log) (chapter 15).
    A fixed seed makes the run repeatable: same seed, same numbers."""
    rng = random.Random(seed)
    out = []
    for _ in range(paths):
        out.append(start * math.exp(math.fsum(rng.gauss(mu_log, sd_log) for _ in range(years))))
    return out


def mc_standard_error(results: Sequence[float]) -> float:
    """SE = sigma / sqrt(M) of a Monte Carlo average (chapter 15)."""
    x = _clean(results)
    return stdev(x, 1) / math.sqrt(len(x))


def paths_for_error(paths_now: int, se_now: float, se_target: float) -> int:
    """Four times the paths halves the error: M_new = M (se / target)^2."""
    return int(math.ceil(paths_now * (se_now / se_target) ** 2))


def percentile(x: Sequence[float], q: float) -> float:
    """Linear interpolation between order statistics (numpy's default)."""
    s = sorted(_clean(x))
    h = (len(s) - 1) * q
    lo = math.floor(h)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (h - lo) * (s[hi] - s[lo])


def kurtosis(x: Sequence[float]) -> float:
    """kappa = E[(X - mu)^4] / sigma^4, population moments throughout (chapter 16). 3 for a bell curve."""
    x = _clean(x)
    m, s = mean(x), stdev(x)
    return math.fsum((v - m) ** 4 for v in x) / len(x) / s ** 4


def excess_kurtosis(x: Sequence[float]) -> float:
    return kurtosis(x) - 3.0


def tail_probability(k_sd: float) -> float:
    """P(X < -k sd) on a bell curve: a 5-sd day is a 'once in 13,800 years' event at 252 days a year (chapter 16)."""
    return N01.cdf(-k_sd)


def normal_var(sd: float, c: float, value: float = 1.0, mu: float = 0.0) -> float:
    """VaR_c = z_c sigma V (chapter 17), as a positive loss; mu shifts it (the book uses mu = 0)."""
    return (N01.inv_cdf(c) * sd - mu) * value


def normal_es(sd: float, c: float, value: float = 1.0, mu: float = 0.0) -> float:
    """ES_c = phi(z_c) / (1 - c) sigma V (chapter 17): the average loss on the days beyond VaR."""
    z = N01.inv_cdf(c)
    return (N01.pdf(z) / (1 - c) * sd - mu) * value


def historical_var(returns: Sequence[float], c: float) -> float:
    """The loss at the (1 - c) quantile of the returns, as a positive number (historical simulation)."""
    return -percentile(returns, 1 - c)


def historical_es(returns: Sequence[float], c: float) -> float:
    """The average of the returns at or below the (1 - c) quantile, as a positive loss."""
    r = _clean(returns)
    cut = percentile(r, 1 - c)
    tail = [x for x in r if x <= cut]
    return -mean(tail)


def var_comparison(returns: Sequence[float], levels=(0.95, 0.99)) -> dict:
    """Normal-curve VaR / ES against historical VaR / ES on the same daily returns (chapters 16-17). With fat tails
    the historical figures are larger at 99%, and the normal VaR is crossed more often than 1 - c of the days."""
    r = _clean(returns)
    m, s = mean(r), stdev(r)
    out = {"days": len(r), "excess_kurtosis": excess_kurtosis(r), "levels": {}}
    for c in levels:
        nv = normal_var(s, c, mu=m)
        out["levels"][f"{round(c * 100)}"] = {
            "normal_var": nv, "historical_var": historical_var(r, c), "normal_es": normal_es(s, c, mu=m),
            "historical_es": historical_es(r, c), "days_beyond_normal_var": sum(1 for x in r if -x > nv),
            "expected_days_beyond": (1 - c) * len(r)}
    return out


# ------------------------------------------------------------------------------------------- area 6: evidence from data
from bot.learn.tdist import t_cdf, t_critical  # noqa: E402  (exact Student-t, standard library)


def mean_ci(avg: float, sd: float, n: int, level: float = 0.95, use_t: bool = False) -> Tuple[float, float]:
    """avg +- z * sd / sqrt(n) (chapter 18; z = 1.96 at 95%). use_t swaps z for the Student-t value with n - 1
    degrees of freedom, the right choice for small samples."""
    q = t_critical(n - 1, level) if use_t else N01.inv_cdf(0.5 + level / 2)
    se = sd / math.sqrt(n)
    return avg - q * se, avg + q * se


def years_for_ci(sd: float, half_width: float, level: float = 0.95) -> float:
    """Years of data before the interval of an average return is +- half_width: (z sd / half_width)^2 (chapter 18)."""
    return (N01.inv_cdf(0.5 + level / 2) * sd / half_width) ** 2


def t_stat(avg: float, sd: float, n: int) -> float:
    """t = average / (sd / sqrt(n)) (chapter 19); equivalently SR * sqrt(years) with yearly figures."""
    return avg / (sd / math.sqrt(n))


def p_two_sided(t: float, df: Optional[float] = None) -> float:
    """Two-sided p value: erfc(|t| / sqrt 2) on the bell curve (the book's), or Student-t with df degrees of freedom."""
    if df is None:
        return math.erfc(abs(t) / math.sqrt(2))
    return 2 * (1 - t_cdf(abs(t), df))


def chance_of_a_false_pass(tests: int, alpha: float = 0.05) -> float:
    """At least one of `tests` edgeless strategies passes at alpha: 1 - (1 - alpha)^m (chapter 19)."""
    return 1 - (1 - alpha) ** tests


def ols(y: Sequence[float], x: Sequence[float]) -> dict:
    """Least squares line y = alpha + beta x + e (chapter 20): alpha, beta, R^2, residual sd, and t statistics
    (classical, independent residuals)."""
    pairs = [(a, b) for a, b in zip(y, x) if a is not None and b is not None]
    n = len(pairs)
    ys, xs = [p[0] for p in pairs], [p[1] for p in pairs]
    mx, my = mean(xs), mean(ys)
    sxx = math.fsum((v - mx) ** 2 for v in xs)
    sxy = math.fsum((u - mx) * (v - my) for u, v in zip(xs, ys))
    syy = math.fsum((v - my) ** 2 for v in ys)
    b = sxy / sxx
    a = my - b * mx
    sse = math.fsum((v - a - b * u) ** 2 for u, v in zip(xs, ys))
    r2 = 1 - sse / syy if syy > 0 else None
    s2 = sse / (n - 2) if n > 2 else float("nan")
    se_b = math.sqrt(s2 / sxx) if n > 2 else float("nan")
    se_a = math.sqrt(s2 * (1 / n + mx * mx / sxx)) if n > 2 else float("nan")
    return {"alpha": a, "beta": b, "r2": r2, "n": n, "resid_sd": math.sqrt(s2) if n > 2 else None,
            "t_beta": b / se_b if se_b else None, "t_alpha": a / se_a if se_a else None}


def r_squared(sse: float, sst: float) -> float:
    return 1 - sse / sst


def half_life(phi: float) -> Optional[float]:
    """Days for a gap to halve when each day keeps phi of it: ln 0.5 / ln phi (chapter 21). None unless 0 < phi < 1."""
    return math.log(0.5) / math.log(phi) if 0 < phi < 1 else None


def ar1(x: Sequence[float]) -> Optional[float]:
    """phi of x_t = c + phi x_(t-1) + e_t by least squares on consecutive pairs."""
    x = _clean(x)
    if len(x) < 3:
        return None
    return ols(x[1:], x[:-1])["beta"]


def expected_best_sharpe(m: int, years: float, exact: bool = True) -> float:
    """Best in-sample Sharpe of m edgeless rules on `years` of data: about z_m / sqrt(years) (chapter 22).
    exact=False uses the book's z_m = the (1 - 1/m) normal quantile; exact=True the expected maximum of m normals
    (bot.learn.evaluate.expected_max_sharpe, Bailey and Lopez de Prado)."""
    if exact:
        g = 0.5772156649
        z = 0.0 if m <= 1 else (1 - g) * N01.inv_cdf(1 - 1 / m) + g * N01.inv_cdf(1 - 1 / (m * math.e))
    else:
        z = N01.inv_cdf(1 - 1 / m)
    return z / math.sqrt(years)


def net_return_after_costs(weights: Sequence[float], returns: Sequence[float], cost: float) -> List[float]:
    """R_t = w_t r_t - c |w_t - w_(t-1)| (chapter 22). w_t must be fixed with data up to t - 1 (no look-ahead)."""
    out, prev = [], 0.0
    for w, r in zip(weights, returns):
        out.append(w * r - cost * abs(w - prev))
        prev = w
    return out
