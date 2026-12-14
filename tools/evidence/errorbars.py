"""Error bars, autocorrelation and volatility drag for a daily return track: the "could this be luck?" layer of the
evidence pipeline. Standard library only; seeded, so a rerun gives the same numbers. Reporting only: nothing here is a
pass criterion (the bar in tools/evidence/bar.py is unchanged), and nothing here trades.

  bootstrap_ci(r, rf)      moving-block bootstrap intervals (95%) for the annualised Sharpe over cash, the compound
                           annual growth (CAGR) and the average annual return. Blocks of 20 days keep the clustering
                           of bad days and any autocorrelation; the draws, block and seed are those of the harness
                           (tools.evidence.bar.BOOTSTRAP: 2,000 draws, 20 days, seed 7).
  acf(r, lags), ljung_box  autocorrelation of daily returns at lags 1..10 and the Ljung-Box test that they are all zero.
  lo_sharpe(r, rf)         Lo (2002): the annualised Sharpe ratio when returns are autocorrelated. sqrt(252) assumes
                           independent days; with positive autocorrelation it overstates the yearly figure, with
                           negative it understates it. Annual SR = daily SR * q / sqrt(q + 2 sum_{k<q} (q - k) rho_k),
                           q = 252, rho_k estimated to lag 10 and taken as 0 beyond (estimates past lag 10 are mostly
                           noise and would swamp the sum). It is the HEADLINE figure when Ljung-Box rejects (p < 0.05).
  variance_ratio(r, q)     Var(q-day returns) / (q Var(1-day returns)) with Lo-MacKinlay's z: 1 when the square-root
                           -of-time rule holds; above 1 = trending (annualising by sqrt(t) understates risk).
                           Caveat: Ljung-Box assumes constant variance; daily returns cluster in volatility, which
                           makes it reject more often than 5% even without a real pattern. Read a rejection as "check
                           Lo's figure", not as proof of momentum or reversal.
  summary(r, rf)           all of the above plus tools.evidence.foundations.volatility_drag, in one dict.

Sources: Lo, A. (2002) "The Statistics of Sharpe Ratios", Financial Analysts Journal 58(4); Ljung and Box (1978);
Lo and MacKinlay (1988); Kunsch (1989) for the moving-block bootstrap. Book chapters 18, 21 and 9.
"""
from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Sequence

from . import bar
from . import foundations as F

PERIODS = 252
LAGS = 10
LEVEL = 0.95
LB_ALPHA = 0.05


def _clean_pairs(r, rf) -> tuple:
    if rf is None:
        x = [float(v) for v in r if v is not None]
        return x, [0.0] * len(x)
    if isinstance(rf, (int, float)):
        x = [float(v) for v in r if v is not None]
        return x, [float(rf)] * len(x)
    pairs = [(float(a), float(b)) for a, b in zip(r, rf) if a is not None and b is not None]
    return [p[0] for p in pairs], [p[1] for p in pairs]


def _stats(r: List[float], c: List[float]) -> tuple:
    """(annualised Sharpe over cash, CAGR, arithmetic annual mean) of a sample."""
    n = len(r)
    ex = [a - b for a, b in zip(r, c)]
    m = math.fsum(ex) / n
    v = math.fsum((x - m) ** 2 for x in ex) / n
    sh = m / math.sqrt(v) * math.sqrt(PERIODS) if v > 1e-18 else 0.0
    lg = math.fsum(math.log1p(x) for x in r) if all(x > -1 for x in r) else -math.inf
    cagr = math.exp(lg * PERIODS / n) - 1 if lg > -math.inf else -1.0
    return sh, cagr, math.fsum(r) / n * PERIODS


def bootstrap_ci(r: Sequence[float], rf=None, n: Optional[int] = None, block: Optional[int] = None,
                 seed: Optional[int] = None, level: float = LEVEL) -> Optional[dict]:
    """Percentile intervals from a moving-block bootstrap of the days (the strategy and cash drawn together)."""
    n = bar.BOOTSTRAP["n"] if n is None else n
    block = bar.BOOTSTRAP["block"] if block is None else block
    seed = bar.BOOTSTRAP["seed"] if seed is None else seed
    x, c = _clean_pairs(r, rf)
    m = len(x)
    if m < 3 * block:
        return None
    obs = _stats(x, c)
    rng = random.Random(seed)
    draws = {"sharpe": [], "cagr": [], "mean_annual": []}
    for _ in range(n):
        bx, bc = [], []
        while len(bx) < m:
            st = rng.randrange(0, m - block + 1)
            take = min(block, m - len(bx))
            bx.extend(x[st:st + take])
            bc.extend(c[st:st + take])
        s = _stats(bx, bc)
        draws["sharpe"].append(s[0])
        draws["cagr"].append(s[1])
        draws["mean_annual"].append(s[2])
    lo_q, hi_q = (1 - level) / 2, (1 + level) / 2
    out = {"level": level, "draws": n, "block": block, "seed": seed, "days": m}
    for k, o in zip(("sharpe", "cagr", "mean_annual"), obs):
        d = sorted(draws[k])
        out[k] = {"value": o, "lo": F.percentile(d, lo_q), "hi": F.percentile(d, hi_q),
                  "share_at_or_below_zero": sum(1 for v in d if v <= 0) / n}
        out[k]["includes_zero"] = out[k]["lo"] <= 0 <= out[k]["hi"]
    return out


def acf(r: Sequence[float], lags: int = LAGS) -> List[float]:
    """Sample autocorrelations rho_1..rho_lags (the standard estimator: sums over n - k pairs, divided by the full
    sum of squares, as Ljung-Box uses)."""
    x = [float(v) for v in r if v is not None]
    n = len(x)
    m = math.fsum(x) / n
    d = [v - m for v in x]
    den = math.fsum(v * v for v in d)
    if den == 0:
        return [0.0] * lags
    return [math.fsum(d[t] * d[t - k] for t in range(k, n)) / den for k in range(1, lags + 1)]


def _gammq(a: float, x: float) -> float:
    """Regularised upper incomplete gamma Q(a, x) (Numerical Recipes gser / gcf)."""
    if x <= 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1:
        ap, s, de = a, 1.0 / a, 1.0 / a
        for _ in range(1000):
            ap += 1
            de *= x / ap
            s += de
            if abs(de) < abs(s) * 1e-15:
                break
        return 1.0 - s * math.exp(-x + a * math.log(x) - gln)
    tiny = 1e-300
    b = x + 1 - a
    c, d = 1 / tiny, 1 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        de = d * c
        h *= de
        if abs(de - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def chi2_sf(x: float, df: int) -> float:
    return _gammq(df / 2, x / 2)


def ljung_box(r: Sequence[float], lags: int = LAGS) -> dict:
    """Q = n (n + 2) sum rho_k^2 / (n - k), chi-square with `lags` degrees of freedom under no autocorrelation."""
    x = [float(v) for v in r if v is not None]
    n = len(x)
    rho = acf(x, lags)
    q = n * (n + 2) * math.fsum(rho[k - 1] ** 2 / (n - k) for k in range(1, lags + 1))
    return {"q": q, "lags": lags, "p": chi2_sf(q, lags), "acf": rho, "band_95": 1.96 / math.sqrt(n)}


def lo_factor(rho: Sequence[float], q: int = PERIODS) -> float:
    """eta(q) = q / sqrt(q + 2 sum_{k=1}^{q-1} (q - k) rho_k), rho_k = 0 past the lags supplied. sqrt(q) when rho = 0."""
    s = q + 2 * math.fsum((q - k) * rho[k - 1] for k in range(1, min(len(rho), q - 1) + 1))
    return q / math.sqrt(s) if s > 0 else math.nan


def lo_sharpe(r: Sequence[float], rf=None, lags: int = LAGS, q: int = PERIODS) -> Optional[dict]:
    """The annualised Sharpe ratio both ways: x sqrt(252) (independence) and Lo's eta(q) (autocorrelation-aware)."""
    x, c = _clean_pairs(r, rf)
    if len(x) < max(60, 3 * lags):
        return None
    ex = [a - b for a, b in zip(x, c)]
    s = F.stdev(ex)
    if s == 0:
        return None
    sr_d = F.mean(ex) / s
    rho = acf(ex, lags)
    eta = lo_factor(rho, q)
    return {"daily_sharpe": sr_d, "sharpe_sqrt_time": sr_d * math.sqrt(q), "sharpe_lo": sr_d * eta,
            "factor_lo": eta, "factor_sqrt_time": math.sqrt(q), "lags_used": lags}


def variance_ratio(r: Sequence[float], q: int) -> Optional[dict]:
    """VR(q) on overlapping q-day sums of log returns, with the homoskedastic Lo-MacKinlay z statistic."""
    lr = F.to_log(r)
    n = len(lr)
    if n < 4 * q:
        return None
    m = F.mean(lr)
    v1 = math.fsum((x - m) ** 2 for x in lr) / (n - 1)
    sums, s = [], math.fsum(lr[:q])
    sums.append(s)
    for t in range(q, n):
        s += lr[t] - lr[t - q]
        sums.append(s)
    vq = math.fsum((x - q * m) ** 2 for x in sums) / (len(sums) - 1)
    vr = vq / (q * v1) if v1 > 0 else math.nan
    se = math.sqrt(2 * (2 * q - 1) * (q - 1) / (3 * q * n))
    z = (vr - 1) / se
    return {"q": q, "ratio": vr, "z": z, "p": math.erfc(abs(z) / math.sqrt(2))}


def summary(r: Sequence[float], rf=None, *, n: Optional[int] = None, seed: Optional[int] = None) -> dict:
    """Everything for one track. `autocorrelated` is the Ljung-Box decision at 5%; `headline_sharpe` is Lo's figure
    when it is true and the sqrt(252) figure otherwise."""
    x, c = _clean_pairs(r, rf)
    ex = [a - b for a, b in zip(x, c)]
    lb = ljung_box(ex) if len(ex) > 3 * LAGS else None
    lo = lo_sharpe(x, c)
    auto = bool(lb and lb["p"] < LB_ALPHA)
    return {"days": len(x), "bootstrap": bootstrap_ci(x, c, n=n, seed=seed), "ljung_box": lb, "autocorrelated": auto,
            "lo": lo, "headline_sharpe": None if lo is None else (lo["sharpe_lo"] if auto else lo["sharpe_sqrt_time"]),
            "variance_ratio": {str(q): variance_ratio(x, q) for q in (5, 21)},
            "volatility_drag": F.volatility_drag(x)}
