"""Industries lead the market: a regression of next month's SPY excess return on this month's sector returns,
estimated only on past months (Hong, Torous & Valkanov 2007)."""
from __future__ import annotations

from ..data import SECTORS
from .base import apply_filters, cap_gross, month_ends

ID = "industry_lead"
LIBRARY_ID = "HTV2007-INDUSTRY-LEAD"
UNIVERSE = ("SPY",)
SIGNALS = SECTORS
PARAMS = {"window_months": 60, "ridge": 1.0}
GRID = {"window_months": [36, 60, 96], "ridge": [0.1, 1.0, 10.0]}
RULES = ("At each month's last close: fit a ridge regression (penalty {ridge} on standardised inputs) of SPY's "
         "next-month return minus the cash ETF's on the nine sector SPDRs' returns of the month before, over the last "
         "{window_months} completed months only. Hold SPY next month if the prediction is positive, else cash (BIL). "
         "Deviation from the source: the paper regresses on each industry one at a time with Fama-French controls; a "
         "ridge on all nine keeps the trial count fixed.")


def _solve(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[piv] = M[piv], M[c]
        if abs(M[c][c]) < 1e-12:
            return None
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


def targets(closes, days, p, filters=()):
    me = month_ends(days)
    ends = [i for i in range(len(days)) if me[i]]
    syms = list(SECTORS)

    def mret(col, a, b):
        return None if col[a] is None or col[b] is None else col[b] / col[a] - 1.0

    X, Y = {}, {}
    for a, b in zip(ends, ends[1:]):
        X[b] = [mret(closes[s], a, b) for s in syms]
        sp, c = mret(closes["SPY"], a, b), mret(closes["BIL"], a, b)
        Y[b] = None if sp is None or c is None else sp - c
    out = []
    pos = {e: k for k, e in enumerate(ends)}
    for i in range(len(days)):
        if not me[i] or i not in X or None in X[i]:
            out.append(None)
            continue
        k = pos[i]
        pairs = []                       # (sector returns of month j, SPY excess return of month j+1), both known by i
        for j in range(max(1, k - int(p["window_months"])), k):
            xj, yj = X.get(ends[j]), Y.get(ends[j + 1])
            if xj and None not in xj and yj is not None:
                pairs.append((xj, yj))
        if len(pairs) < 24:
            out.append(None)
            continue
        n, d = len(pairs), len(syms)
        mu = [sum(x[q] for x, _ in pairs) / n for q in range(d)]
        sd = [max(1e-9, (sum((x[q] - mu[q]) ** 2 for x, _ in pairs) / n) ** 0.5) for q in range(d)]
        Z = [[(x[q] - mu[q]) / sd[q] for q in range(d)] for x, _ in pairs]
        ym = sum(y for _, y in pairs) / n
        A = [[sum(Z[t][a] * Z[t][b] for t in range(n)) + (float(p["ridge"]) if a == b else 0.0) for b in range(d)] for a in range(d)]
        bb = [sum(Z[t][a] * (pairs[t][1] - ym) for t in range(n)) for a in range(d)]
        beta = _solve(A, bb)
        if beta is None:
            out.append(None)
            continue
        z = [(X[i][q] - mu[q]) / sd[q] for q in range(d)]
        pred = ym + sum(bq * zq for bq, zq in zip(beta, z))
        out.append(cap_gross(apply_filters({"SPY": 1.0} if pred > 0 else {}, closes, days, i, filters)))
    return out
