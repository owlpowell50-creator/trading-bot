"""
Leaderboard metrics, the composite survival score and the false-intelligence statistics.

All metrics use monthly equity (after every trading cost and expense). The score rewards steady, risk-controlled
gains and penalises leverage, concentration and results that come from a few lucky months.
"""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

N = NormalDist()
GAMMA = 0.5772156649


def bot_metrics(M, cash_m, extra=None):
    """M: months x bots equity (nan outside life). Returns dict of arrays over bots."""
    with np.errstate(all="ignore"):
        R = M[1:] / M[:-1] - 1
        c = cash_m[1:len(M)] if len(cash_m) >= len(M) else np.zeros(len(R))
        X = R - c[:, None]
        n = np.isfinite(R).sum(0)
        mu, sd = np.nanmean(R, 0), np.nanstd(R, 0, ddof=1)
        xm, xs = np.nanmean(X, 0), np.nanstd(X, 0, ddof=1)
        down = np.sqrt(np.nanmean(np.where(X < 0, X, 0) ** 2, 0))
        sharpe = xm / xs * np.sqrt(12)
        sortino = xm / down * np.sqrt(12)
        first = np.array([M[np.flatnonzero(np.isfinite(M[:, j]))[0], j] if np.isfinite(M[:, j]).any() else np.nan for j in range(M.shape[1])])
        last = np.array([M[np.flatnonzero(np.isfinite(M[:, j]))[-1], j] if np.isfinite(M[:, j]).any() else np.nan for j in range(M.shape[1])])
        yrs = np.maximum(n / 12, 1e-9)
        cagr = (last / first) ** (1 / yrs) - 1
        peak = np.fmax.accumulate(np.where(np.isfinite(M), M, -np.inf), 0)
        dd = np.nanmin(np.where(np.isfinite(M), M / peak - 1, np.nan), 0)
        calmar = cagr / np.maximum(-dd, 0.01)
        win = np.nansum(R > 0, 0) / np.maximum(n, 1)
        gains, losses = np.nansum(np.where(R > 0, R, 0), 0), -np.nansum(np.where(R < 0, R, 0), 0)
        pf = gains / np.maximum(losses, 1e-9)
        top3 = -np.sort(-np.where(np.isfinite(R), R, -np.inf), 0)[:3]
        top3 = np.where(np.isfinite(top3), top3, 0).sum(0)
        luck = np.clip(top3 / np.maximum(gains - losses, 1e-9), 0, 9) * (gains > losses) + (gains <= losses) * 1.0
        # consistency: share of rolling 12-month windows with a positive excess return
        cons = np.full(M.shape[1], np.nan)
        if len(X) >= 12:
            lx = np.log1p(np.where(np.isfinite(X), X, 0))
            cs = np.cumsum(lx, 0)
            roll = cs[11:] - np.vstack([np.zeros((1, X.shape[1])), cs[:-12]])
            okw = np.isfinite(R).astype(int)
            okc = np.cumsum(okw, 0)
            full = (okc[11:] - np.vstack([np.zeros((1, X.shape[1])), okc[:-12]])) == 12
            cons = np.where(full.sum(0) > 0, (roll > 0).astype(float).__mul__(full).sum(0) / np.maximum(full.sum(0), 1), np.nan)
        t = xm / (xs / np.sqrt(np.maximum(n, 1)))
        p = np.array([1 - N.cdf(x) if np.isfinite(x) else 1.0 for x in t])
    out = dict(months=n, total_return=last / first - 1, cagr=cagr, vol=sd * np.sqrt(12), sharpe=sharpe, sortino=sortino, maxdd=dd, calmar=calmar,
               winrate=win, profit_factor=pf, luck=luck, consistency=cons, excess=xm * 12, t=t, p=p, final=last)
    if extra:
        out.update(extra)
    for k, v in out.items():
        out[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    return out


def _rank(x):
    """Percentile rank 0..1, ties share their average rank."""
    x = np.asarray(x, float)
    o = np.argsort(x, kind="mergesort")
    r = np.empty(len(x)); r[o] = np.arange(len(x))
    _, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    sums = np.bincount(inv, weights=r)
    return (sums / cnt)[inv] / max(len(x) - 1, 1)


def score_bots(m):
    """Composite 0..1: steady risk-adjusted gains first, raw profit last; penalties for leverage, concentration, luck."""
    s = (0.30 * _rank(m["sharpe"]) + 0.15 * _rank(m["sortino"]) + 0.15 * _rank(m["calmar"]) + 0.15 * _rank(m["consistency"])
         + 0.15 * _rank(m["excess"]) + 0.10 * _rank(np.minimum(m["profit_factor"], 5)))
    s -= 0.10 * np.clip(m.get("gross", 0) - 1.5, 0, None)
    s -= 0.15 * np.clip((m.get("hhi", 0) - 0.6) / 0.4, 0, 1)
    s -= 0.20 * (m["luck"] > 0.5)
    s -= 0.20 * (m["maxdd"] < -0.5)
    return s


def bh_fdr(p, q=0.10):
    """Benjamini-Hochberg: which p-values survive a false discovery rate of q."""
    p = np.asarray(p, float)
    n = len(p)
    if n == 0:
        return np.zeros(0, bool)
    o = np.argsort(p)
    thr = q * (np.arange(1, n + 1) / n)
    passed = p[o] <= thr
    k = np.flatnonzero(passed).max() + 1 if passed.any() else 0
    out = np.zeros(n, bool)
    out[o[:k]] = True
    return out


def deflated_sharpe(sr_ann, months, n_trials):
    """Probability the true Sharpe is above zero after testing n_trials strategies (Bailey & Lopez de Prado)."""
    sr = np.asarray(sr_ann, float) / math.sqrt(12)
    T = np.maximum(np.asarray(months, float), 2)
    sd = np.sqrt((1 + sr ** 2 / 2) / T)
    z = N.inv_cdf
    sr0 = sd * ((1 - GAMMA) * z(1 - 1 / n_trials) + GAMMA * z(1 - 1 / (n_trials * math.e)))
    return np.array([N.cdf(x) for x in (sr - sr0) / sd])
