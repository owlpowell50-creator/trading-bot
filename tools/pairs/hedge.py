"""Hedge ratios and the spread's z-score, point in time (each value uses data up to and including its own day only).
Standard library; research only.

    rolling_ols(y, x, n)          beta and alpha of y on x over the last n days (running sums, O(1) a day)
    kalman(y, x, delta, ve)       time-varying beta and alpha by a Kalman filter (random-walk state; Chan 2013, ch. 3)
    zscore(y, x, beta, n)         z-score of today's spread y - beta_t x against the same spread over the last n days,
                                  computed with TODAY's hedge ratio (running sums, so it is exact and O(1) a day)

Inputs are log prices on a common calendar (None where a series has no price yet). A value is None until its window
is full.
"""
from __future__ import annotations

import math
from typing import List, Optional, Sequence, Tuple

Col = Sequence[Optional[float]]


def rolling_ols(y: Col, x: Col, n: int) -> Tuple[List[Optional[float]], List[Optional[float]]]:
    """(beta, alpha): y_k = alpha + beta x_k over k in (t-n, t]. None until n days with both prices."""
    B: List[Optional[float]] = [None] * len(y)
    A: List[Optional[float]] = [None] * len(y)
    sx = sy = sxx = sxy = 0.0
    q: List[Tuple[float, float]] = []
    for t in range(len(y)):
        if y[t] is None or x[t] is None:
            q, sx, sy, sxx, sxy = [], 0.0, 0.0, 0.0, 0.0        # a gap restarts the window (never bridged)
            continue
        a, b = y[t], x[t]
        q.append((a, b))
        sx += b
        sy += a
        sxx += b * b
        sxy += a * b
        if len(q) > n:
            a0, b0 = q.pop(0)
            sx -= b0
            sy -= a0
            sxx -= b0 * b0
            sxy -= a0 * b0
        if len(q) == n:
            vx = sxx - sx * sx / n
            if vx > 1e-12:
                beta = (sxy - sx * sy / n) / vx
                B[t], A[t] = beta, (sy - beta * sx) / n
    return B, A


def kalman(y: Col, x: Col, delta: float = 1e-4, ve: float = 1e-3, warmup: int = 60):
    """(beta, alpha, innovation, innovation_sd), each filtered through day t (posterior after seeing day t).
    State (beta, alpha) follows a random walk with covariance delta/(1-delta) I; the observation y = beta x + alpha
    has noise variance ve. Values before `warmup` observations are None (the filter is still settling)."""
    n = len(y)
    B: List[Optional[float]] = [None] * n
    A: List[Optional[float]] = [None] * n
    E: List[Optional[float]] = [None] * n
    Q: List[Optional[float]] = [None] * n
    vw = delta / (1.0 - delta)
    th = [0.0, 0.0]
    P = [[0.0, 0.0], [0.0, 0.0]]
    seen = 0
    for t in range(n):
        if y[t] is None or x[t] is None:
            continue
        h = (x[t], 1.0)
        R = [[P[0][0] + vw, P[0][1]], [P[1][0], P[1][1] + vw]]
        yhat = h[0] * th[0] + h[1] * th[1]
        Rh = [R[0][0] * h[0] + R[0][1] * h[1], R[1][0] * h[0] + R[1][1] * h[1]]
        q = h[0] * Rh[0] + h[1] * Rh[1] + ve
        e = y[t] - yhat
        K = [Rh[0] / q, Rh[1] / q]
        th = [th[0] + K[0] * e, th[1] + K[1] * e]
        hR = [h[0] * R[0][0] + h[1] * R[1][0], h[0] * R[0][1] + h[1] * R[1][1]]
        P = [[R[0][0] - K[0] * hR[0], R[0][1] - K[0] * hR[1]], [R[1][0] - K[1] * hR[0], R[1][1] - K[1] * hR[1]]]
        seen += 1
        if seen >= warmup:
            B[t], A[t], E[t], Q[t] = th[0], th[1], e, math.sqrt(q)
    return B, A, E, Q


def zscore(y: Col, x: Col, beta: Sequence[Optional[float]], n: int) -> List[Optional[float]]:
    """z_t = (s_t - mean) / sd where s_k = y_k - beta_t x_k for k in (t-n, t] (today's beta for the whole window).
    mean and variance come from running sums of y, x, y^2, x^2, xy, so the result is exact."""
    out: List[Optional[float]] = [None] * len(y)
    sx = sy = sxx = syy = sxy = 0.0
    q: List[Tuple[float, float]] = []
    for t in range(len(y)):
        if y[t] is None or x[t] is None:
            q, sx, sy, sxx, syy, sxy = [], 0.0, 0.0, 0.0, 0.0, 0.0
            continue
        a, b = y[t], x[t]
        q.append((a, b))
        sx += b
        sy += a
        sxx += b * b
        syy += a * a
        sxy += a * b
        if len(q) > n:
            a0, b0 = q.pop(0)
            sx -= b0
            sy -= a0
            sxx -= b0 * b0
            syy -= a0 * a0
            sxy -= a0 * b0
        bt = beta[t]
        if len(q) == n and bt is not None:
            mean = (sy - bt * sx) / n
            ss = (syy - 2 * bt * sxy + bt * bt * sxx) - n * mean * mean        # sum of squared deviations
            var = ss / (n - 1)
            if var > 1e-14:
                out[t] = ((a - bt * b) - mean) / math.sqrt(var)
    return out
