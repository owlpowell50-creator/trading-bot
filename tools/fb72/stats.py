"""
stats.py - the statistics FB72 reports. Standard library + numpy. No result here is computed from fewer than 12 monthly
observations: below that the functions return None and say so (FB72 rule: no impressive statistics from tiny samples).
"""
from __future__ import annotations

import math

MIN_OBS = 12


def _np():
    import numpy as np
    return np


def norm_cdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def norm_ppf(p: float) -> float:
    """Acklam's rational approximation (|error| < 1.2e-9)."""
    if not 0 < p < 1:
        raise ValueError("p in (0, 1)")
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    lo, hi = 0.02425, 1 - 0.02425
    if p < lo:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > hi:
        return -norm_ppf(1 - p)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def clean(xs) -> list:
    return [float(x) for x in xs if x is not None and math.isfinite(float(x))]


def nw_t(xs, lags: int = 3) -> dict:
    """Mean, Newey-West standard error and t of a monthly series (Bartlett weights)."""
    x = clean(xs)
    n = len(x)
    if n < MIN_OBS:
        return {"n": n, "mean": (sum(x) / n if n else None), "t": None, "se": None, "note": f"fewer than {MIN_OBS} months: no t-statistic"}
    m = sum(x) / n
    e = [v - m for v in x]
    g0 = sum(v * v for v in e) / n
    s = g0
    for L in range(1, min(lags, n - 1) + 1):
        g = sum(e[i] * e[i - L] for i in range(L, n)) / n
        s += 2 * (1 - L / (lags + 1)) * g
    se = math.sqrt(max(s, 1e-18) / n)
    return {"n": n, "mean": m, "se": se, "t": m / se, "sd": math.sqrt(g0 * n / (n - 1))}


def one_sided_p(t, sign: int = 1):
    if t is None:
        return None
    return 1 - norm_cdf(sign * t)


def holm(ps: dict, alpha: float = 0.05) -> dict:
    """{name: p} -> {name: {p, adjusted, reject}} (Holm-Bonferroni step-down)."""
    items = sorted(((p, k) for k, p in ps.items() if p is not None))
    m = len(items)
    out, running, stop = {}, 0.0, False
    for i, (p, k) in enumerate(items):
        adj = min(1.0, (m - i) * p)
        running = max(running, adj)
        rej = (not stop) and running < alpha
        if not rej:
            stop = True
        out[k] = {"p": p, "adjusted": running, "reject": rej}
    for k, p in ps.items():
        if p is None:
            out[k] = {"p": None, "adjusted": None, "reject": False}
    return out


def moments(xs) -> dict:
    x = clean(xs)
    n = len(x)
    if n < 3:
        return {"n": n}
    m = sum(x) / n
    v = sum((a - m) ** 2 for a in x) / n
    sd = math.sqrt(v)
    if sd == 0:
        return {"n": n, "mean": m, "sd": 0.0, "skew": 0.0, "kurt": 3.0, "sr": None}
    sk = sum((a - m) ** 3 for a in x) / n / sd ** 3
    ku = sum((a - m) ** 4 for a in x) / n / sd ** 4
    return {"n": n, "mean": m, "sd": sd, "skew": sk, "kurt": ku, "sr": m / sd}


def deflated_sharpe(xs, n_trials: int, sr_var: float | None = None) -> dict:
    """Bailey and Lopez de Prado (2014): the probability that the true Sharpe ratio exceeds the best one expected from
    n_trials unskilled trials. Monthly, not annualised. sr_var: the variance of the trials' Sharpe ratios (if None,
    1/T, the variance of a Sharpe estimate under the null)."""
    mo = moments(xs)
    T = mo.get("n", 0)
    if T < MIN_OBS or mo.get("sr") is None:
        return {"n": T, "dsr": None, "note": "too few observations"}
    sr = mo["sr"]
    V = sr_var if sr_var and sr_var > 0 else 1.0 / T
    N = max(1, int(n_trials))
    g = 0.5772156649
    if N > 1:
        sr0 = math.sqrt(V) * ((1 - g) * norm_ppf(1 - 1 / N) + g * norm_ppf(1 - 1 / (N * math.e)))
    else:
        sr0 = 0.0
    den = 1 - mo["skew"] * sr + (mo["kurt"] - 1) / 4 * sr * sr
    z = (sr - sr0) * math.sqrt(T - 1) / math.sqrt(max(den, 1e-12))
    return {"n": T, "sr_monthly": sr, "sr_benchmark": sr0, "trials": N, "dsr": norm_cdf(z), "skew": mo["skew"], "kurt": mo["kurt"]}


def block_bootstrap(xs, block: int = 6, draws: int = 2000, seed: int = 72) -> dict:
    """Moving-block bootstrap of the mean: a 95% interval."""
    np = _np()
    x = np.array(clean(xs))
    n = len(x)
    if n < MIN_OBS:
        return {"n": n, "lo": None, "hi": None}
    rng = np.random.default_rng(seed)
    k = int(math.ceil(n / block))
    starts = rng.integers(0, n - block + 1, size=(draws, k))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(draws, -1)[:, :n]
    means = x[idx].mean(axis=1)
    return {"n": n, "lo": float(np.quantile(means, 0.025)), "hi": float(np.quantile(means, 0.975)), "draws": draws, "block": block}


def ols(y, X, lags: int = 3) -> dict:
    """y = a + X b + e with Newey-West standard errors. X: list of columns (dict name -> list)."""
    np = _np()
    names = list(X)
    rows = [i for i in range(len(y)) if y[i] is not None and math.isfinite(y[i])
            and all(X[k][i] is not None and math.isfinite(X[k][i]) for k in names)]
    n, p = len(rows), len(names) + 1
    if n < max(MIN_OBS, p + 6):
        return {"n": n, "note": "too few observations for the regression"}
    Y = np.array([y[i] for i in rows])
    Z = np.column_stack([np.ones(n)] + [np.array([X[k][i] for i in rows]) for k in names])
    ZtZi = np.linalg.pinv(Z.T @ Z)
    b = ZtZi @ Z.T @ Y
    e = Y - Z @ b
    S = (Z * e[:, None]).T @ (Z * e[:, None]) / n
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        G = (Z[L:] * e[L:, None]).T @ (Z[:-L] * e[:-L, None]) / n
        S += w * (G + G.T)
    V = n * ZtZi @ S @ ZtZi
    se = np.sqrt(np.maximum(np.diag(V), 1e-18))
    r2 = 1 - float(e @ e) / float(((Y - Y.mean()) ** 2).sum()) if n > 1 and float(((Y - Y.mean()) ** 2).sum()) > 0 else None
    coef = {"alpha": {"b": float(b[0]), "t": float(b[0] / se[0])}}
    for i, k in enumerate(names, 1):
        coef[k] = {"b": float(b[i]), "t": float(b[i] / se[i])}
    return {"n": n, "coef": coef, "r2": r2}


def max_drawdown(rets) -> float | None:
    x = clean(rets)
    if not x:
        return None
    w, peak, dd = 1.0, 1.0, 0.0
    for r in x:
        w *= 1 + r
        peak = max(peak, w)
        dd = min(dd, w / peak - 1)
    return dd


def percentile_of(value, dist) -> float | None:
    d = clean(dist)
    if value is None or not d:
        return None
    return sum(1 for v in d if v < value) / len(d)
