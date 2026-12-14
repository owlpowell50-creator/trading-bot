"""Cointegration tests for a pair of price series, standard library only (the owner's Mac has no numpy). Research only.

    ols(Y, X)                      least squares with the columns of X; coefficients, residuals, t statistics
    adf(e, lags, trend)            augmented Dickey-Fuller t statistic; lags chosen by AIC like statsmodels' adfuller
    engle_granger(y, x)            Engle-Granger: regress y on x with a constant, ADF on the residual (no constant),
                                   MacKinnon (1994) p value and MacKinnon (2010) critical values for 2 variables
    johansen_trace(y, x)           Johansen's trace and maximum-eigenvalue statistics for two series, constant in the
                                   data (statsmodels det_order=0), one lagged difference, Osterwald-Lenum critical values
    half_life(s)                   days for half of a gap to close: AR(1) on the spread's changes

The numbers (MacKinnon's response-surface coefficients and the Johansen critical values) are the published tables,
as statsmodels 0.15 carries them (tsa/adfvalues.py, tsa/coint_tables.py, BSD licence); tests/test_pairs.py checks
these functions against statsmodels where it is installed. Inputs are log prices; nothing here looks at a date.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence

# MacKinnon (1994) p-value surfaces, regression "c", N = 2 series (statsmodels _tau_*['c'][1])
_TAU_MAX, _TAU_MIN, _TAU_STAR = 0.92, -18.86, -2.62
_SMALLP = (2.92, 1.5012, 0.039796)
_LARGEP = (2.1945, 0.64695, -0.29198, -0.042377)
# MacKinnon (2010) critical values, "c", N = 2: crit = b0 + b1/T + b2/T^2 (+ b3/T^3)
_CRIT = {"1%": (-3.89644, -10.9519, -33.527), "5%": (-3.33613, -6.1101, -6.823), "10%": (-3.04445, -4.2412, -2.72)}
# Johansen (Osterwald-Lenum 1992) trace and max-eigen critical values, det_order 0; rows n-r = 2 and 1; 90/95/99%
_TRACE = {2: (13.4294, 15.4943, 19.9349), 1: (2.7055, 3.8415, 6.6349)}
_MAXEIG = {2: (12.2971, 14.2639, 18.52), 1: (2.7055, 3.8415, 6.6349)}


def _solve(A: List[List[float]], b: List[float]) -> List[float]:
    """Gaussian elimination with partial pivoting (small systems only)."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-300:
            raise ZeroDivisionError("singular matrix")
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                if f:
                    for k in range(c, n + 1):
                        M[r][k] -= f * M[c][k]
    return [M[i][n] / M[i][i] for i in range(n)]


def _inv(A: List[List[float]]) -> List[List[float]]:
    n = len(A)
    cols = [_solve(A, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)]
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def ols(Y: Sequence[float], X: Sequence[Sequence[float]]) -> dict:
    """Y on the columns of X (X is a list of rows). {"b", "resid", "se", "t", "ssr", "n", "k"}."""
    n, k = len(Y), len(X[0])
    XtX = [[0.0] * k for _ in range(k)]
    XtY = [0.0] * k
    for row, y in zip(X, Y):
        for i in range(k):
            xi = row[i]
            XtY[i] += xi * y
            for j in range(i, k):
                XtX[i][j] += xi * row[j]
    for i in range(k):
        for j in range(i):
            XtX[i][j] = XtX[j][i]
    b = _solve(XtX, XtY)
    resid = [y - sum(bi * xi for bi, xi in zip(b, row)) for row, y in zip(X, Y)]
    ssr = sum(e * e for e in resid)
    s2 = ssr / (n - k) if n > k else float("nan")
    inv = _inv(XtX)
    se = [math.sqrt(max(inv[i][i] * s2, 0.0)) for i in range(k)]
    return {"b": b, "resid": resid, "se": se, "t": [bi / s if s > 0 else float("nan") for bi, s in zip(b, se)],
            "ssr": ssr, "n": n, "k": k}


def _adf_design(e: Sequence[float], lags: int, start: int, trend: str):
    d = [e[i] - e[i - 1] for i in range(1, len(e))]          # d[i-1] = e[i] - e[i-1]
    Y, X = [], []
    for t in range(start, len(e)):                             # e index t, needs d up to lag
        row = [e[t - 1]] + [d[t - 1 - j] for j in range(1, lags + 1)]
        if trend == "c":
            row.append(1.0)
        Y.append(d[t - 1])
        X.append(row)
    return Y, X


def adf(e: Sequence[float], maxlag: Optional[int] = None, trend: str = "n", autolag: Optional[str] = "aic") -> dict:
    """Augmented Dickey-Fuller on e. Lags by AIC over 0..maxlag on a common sample, then the chosen lag refitted on all
    the data it can use (statsmodels' adfuller does the same). {"stat", "lags", "nobs"}."""
    n = len(e)
    if maxlag is None:
        maxlag = int(math.ceil(12.0 * (n / 100.0) ** 0.25))
        maxlag = min(n // 2 - (2 if trend == "c" else 1) - 1, maxlag)
    maxlag = max(0, maxlag)
    if autolag:
        best, best_aic = 0, float("inf")
        for p in range(0, maxlag + 1):
            Y, X = _adf_design(e, p, maxlag + 1, trend)
            r = ols(Y, X)
            nobs = r["n"]
            llf = -nobs / 2.0 * (math.log(2 * math.pi) + math.log(r["ssr"] / nobs) + 1)
            aic = -2 * llf + 2 * r["k"]
            if aic < best_aic - 1e-12:
                best, best_aic = p, aic
        lags = best
    else:
        lags = maxlag
    Y, X = _adf_design(e, lags, lags + 1, trend)
    r = ols(Y, X)
    return {"stat": r["t"][0], "lags": lags, "nobs": r["n"], "gamma": r["b"][0]}


def _norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def mackinnon_p(stat: float) -> float:
    """MacKinnon (1994) approximate p value of the Engle-Granger statistic for two series with a constant."""
    if stat > _TAU_MAX:
        return 1.0
    if stat < _TAU_MIN:
        return 0.0
    coef = _SMALLP if stat <= _TAU_STAR else _LARGEP
    return _norm_cdf(sum(c * stat ** i for i, c in enumerate(coef)))


def mackinnon_crit(nobs: int) -> Dict[str, float]:
    return {k: b0 + b1 / nobs + b2 / nobs ** 2 for k, (b0, b1, b2) in _CRIT.items()}


def engle_granger(y: Sequence[float], x: Sequence[float], maxlag: Optional[int] = None) -> dict:
    """y = a + b x + e; ADF (no constant) on e. {"stat", "p", "crit", "beta", "alpha", "lags", "half_life", "n"}."""
    r = ols(list(y), [[xi, 1.0] for xi in x])
    a = adf(r["resid"], maxlag=maxlag, trend="n")
    return {"stat": a["stat"], "p": mackinnon_p(a["stat"]), "crit": mackinnon_crit(len(y) - 1), "beta": r["b"][0],
            "alpha": r["b"][1], "lags": a["lags"], "half_life": half_life(r["resid"]), "n": len(y)}


def _eig2(M: List[List[float]]) -> List[float]:
    """Eigenvalues of a 2x2 matrix with real eigenvalues (largest first)."""
    tr = M[0][0] + M[1][1]
    det = M[0][0] * M[1][1] - M[0][1] * M[1][0]
    disc = max(tr * tr / 4.0 - det, 0.0)
    s = math.sqrt(disc)
    return [tr / 2.0 + s, tr / 2.0 - s]


def _mm(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]


def johansen_trace(y: Sequence[float], x: Sequence[float]) -> dict:
    """Johansen's test for two series, det_order 0 (constant), one lagged difference (k_ar_diff = 1), the way
    statsmodels' coint_johansen computes it. {"trace": [r=0, r<=1], "max_eig": [...], "crit_trace": {...},
    "crit_max_eig": {...}, "rank_95": number of cointegrating relations at 95% by the trace test, "eig": [...]}."""
    n = len(y)
    my, mx = sum(y) / n, sum(x) / n
    L = [[a - my, b - mx] for a, b in zip(y, x)]                     # demeaned levels
    dX = [[L[t][0] - L[t - 1][0], L[t][1] - L[t - 1][1]] for t in range(1, n)]
    # regressors: the lagged difference, demeaned (statsmodels detrends the lag matrix with det_order 0)
    Z = [dX[t - 1] for t in range(1, len(dX))]
    mz = [sum(r[0] for r in Z) / len(Z), sum(r[1] for r in Z) / len(Z)]
    Z = [[r[0] - mz[0], r[1] - mz[1]] for r in Z]
    D0 = [dX[t] for t in range(1, len(dX))]
    L1 = [L[t] for t in range(1, n - 1)]                                 # levels lagged one day, aligned with D0

    def resid(V):
        out = [[0.0, 0.0] for _ in V]
        for c in range(2):
            m = sum(v[c] for v in V) / len(V)                          # demeaned, as statsmodels does
            r = ols([v[c] - m for v in V], Z)
            for i, e in enumerate(r["resid"]):
                out[i][c] = e
        return out
    R0, R1 = resid(D0), resid(L1)
    T = len(R0)

    def S(A, B):
        return [[sum(a[i] * b[j] for a, b in zip(A, B)) / T for j in range(2)] for i in range(2)]
    S00, S01, S11 = S(R0, R0), S(R0, R1), S(R1, R1)
    S10 = [[S01[j][i] for j in range(2)] for i in range(2)]
    M = _mm(_mm(_inv(S11), S10), _mm(_inv(S00), S01))
    lam = [min(max(v, 0.0), 1 - 1e-15) for v in _eig2(M)]
    trace = [-T * (math.log(1 - lam[0]) + math.log(1 - lam[1])), -T * math.log(1 - lam[1])]
    max_eig = [-T * math.log(1 - lam[0]), -T * math.log(1 - lam[1])]
    ct = {"r=0": dict(zip(("90%", "95%", "99%"), _TRACE[2])), "r<=1": dict(zip(("90%", "95%", "99%"), _TRACE[1]))}
    cm = {"r=0": dict(zip(("90%", "95%", "99%"), _MAXEIG[2])), "r<=1": dict(zip(("90%", "95%", "99%"), _MAXEIG[1]))}
    rank = 0
    if trace[0] > ct["r=0"]["95%"]:
        rank = 2 if trace[1] > ct["r<=1"]["95%"] else 1
    return {"trace": trace, "max_eig": max_eig, "crit_trace": ct, "crit_max_eig": cm, "rank_95": rank, "eig": lam, "n": T}


def half_life(s: Sequence[float]) -> Optional[float]:
    """ds_t = a + b s_{t-1}: half-life = -ln 2 / ln(1 + b), None if the spread does not revert (b >= 0)."""
    if len(s) < 3:
        return None
    r = ols([s[t] - s[t - 1] for t in range(1, len(s))], [[s[t - 1], 1.0] for t in range(1, len(s))])
    b = r["b"][0]
    if b >= 0 or b <= -1:
        return None
    return -math.log(2.0) / math.log(1.0 + b)
