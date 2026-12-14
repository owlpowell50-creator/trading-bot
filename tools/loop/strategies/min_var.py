"""Volatility timing: a long-only minimum-variance mix of stocks, Treasuries and gold rebuilt on recent covariances
(Fleming, Kirby & Ostdiek 2001)."""
from __future__ import annotations

from .base import apply_filters, cap_gross, month_ends

ID = "min_var"
LIBRARY_ID = "FKO2001-VOLTIMING"
UNIVERSE = ("SPY", "IEF", "GLD")
PARAMS = {"cov_days": 63, "min_stock": 0.0}
GRID = {"cov_days": [21, 63, 126, 252], "min_stock": [0.0, 0.2, 0.4]}
RULES = ("At each month's last close, estimate the covariance of SPY, IEF and GLD daily returns over the last "
         "{cov_days} days and hold the long-only minimum-variance weights (found by a fine grid search over weights "
         "in 5% steps, with at least {min_stock} in SPY). Deviation from the source: the paper targets a return level "
         "with daily rebalancing and can lever; here monthly, long only, fully invested.")


def _rets(col, i, n):
    xs = []
    for k in range(i - n + 1, i + 1):
        if k < 1 or col[k] is None or col[k - 1] is None:
            return None
        xs.append(col[k] / col[k - 1] - 1.0)
    return xs


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    n = int(p["cov_days"])
    out = []
    steps = [k / 20 for k in range(21)]
    for i in range(len(days)):
        if not me[i]:
            out.append(None)
            continue
        R = [_rets(closes[s], i, n) for s in UNIVERSE]
        if any(r is None for r in R):
            out.append(None)
            continue
        m = [sum(r) / n for r in R]
        cov = [[sum((R[a][k] - m[a]) * (R[b][k] - m[b]) for k in range(n)) / (n - 1) for b in range(3)] for a in range(3)]
        best, bw = None, None
        for w0 in steps:
            if w0 < float(p["min_stock"]) - 1e-9:
                continue
            for w1 in steps:
                w2 = 1.0 - w0 - w1
                if w2 < -1e-9:
                    continue
                w = (w0, w1, max(0.0, w2))
                v = sum(w[a] * w[b] * cov[a][b] for a in range(3) for b in range(3))
                if best is None or v < best:
                    best, bw = v, w
        out.append(cap_gross(apply_filters({s: x for s, x in zip(UNIVERSE, bw) if x > 0}, closes, days, i, filters)))
    return out
