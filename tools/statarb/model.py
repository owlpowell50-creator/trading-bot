"""Residual returns and their mean reversion: the signal half of the statistical-arbitrage research (research only).

Coded from Avellaneda and Lee (2010), "Statistical arbitrage in the US equities market", Quantitative Finance 10(7),
761-782 (our reading; no text copied). On each day t, using ONLY returns up to and including day t:

  1. Sector (point in time). On the first trading day of each month every stock is assigned to the one of the nine
     original sector SPDRs whose market-removed daily returns correlate best with the stock's market-removed returns
     over the previous 252 days. No later sector label (GICS today) is used to trade; it is used only to check.
  2. Residual returns, two ways:
       etf : regress the stock's last W daily returns on [1, SPY, its sector ETF made orthogonal to SPY]
       pca : regress them on [1, the top K eigenportfolios] of the universe's 252-day correlation matrix
             (eigenvectors refreshed every PCA_EVERY days; eigenportfolio weights = eigenvector / stock volatility)
     The residuals' running sum X_k is the stock's idiosyncratic price.
  3. Ornstein-Uhlenbeck fit by the AR(1) regression X_{k+1} = a + b X_k + e: speed kappa = -ln(b) x 252, half-life =
     ln 2 / -ln(b) days, mean m = a / (1 - b), equilibrium sd = sqrt(var(e) / (1 - b^2)). Fits with b outside (0, 1)
     are not mean-reverting and give no score.
  4. s-score = (X_W - m) / sd_eq = -(m - mean m) / sd_eq (X_W is 0 because the regression has an intercept; the
     cross-sectional mean of m is removed, the paper's adjustment).

Every stock's hedge betas (SPY and its sector ETF) come from the etf regression whichever method makes the signal, so
the book is market- and sector-hedged with tradable ETFs in both cases.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import numpy as np

from . import data as D

W = 60                 # regression and OU window, trading days (the paper's 60)
CORR_WIN = 252         # sector assignment and PCA correlation window
K_PCA = 15             # eigenportfolios (the paper's 15)
PCA_EVERY = 5          # refresh the eigenvectors every 5 trading days
MIN_DAYS_SECTOR = 200


@dataclass
class Scores:
    s: np.ndarray          # (T, N) s-score, NaN when no valid fit
    half_life: np.ndarray  # (T, N) OU half-life in trading days
    kappa: np.ndarray      # (T, N) annualised speed
    beta_m: np.ndarray     # (T, N) hedge beta on SPY (net of the sector leg's own SPY beta)
    beta_s: np.ndarray     # (T, N) hedge beta on the sector ETF
    sector: np.ndarray     # (T, N) int index into data.SECTOR_ETFS, -1 unknown
    resid_var: np.ndarray  # (T, N) variance of the residual returns over the window


def assign_sectors(R: np.ndarray, RE: Dict[str, np.ndarray], t: int) -> np.ndarray:
    """Sector index per stock from the CORR_WIN returns ending at day t (inclusive)."""
    lo = t - CORR_WIN + 1
    N = R.shape[1]
    out = np.full(N, -1)
    if lo < 1:
        return out
    m = RE[D.MARKET][lo:t + 1]
    if np.isnan(m).any():
        return out
    mc = m - m.mean()
    vm = (mc ** 2).sum()

    def demkt(y):
        yc = y - np.nanmean(y, axis=0)
        b = np.nansum(yc * mc[:, None], axis=0) / vm
        return y - b * m[:, None]

    Y = R[lo:t + 1]
    import warnings
    warnings.filterwarnings("ignore", "Mean of empty slice", RuntimeWarning)
    ok = (~np.isnan(Y)).sum(0) >= MIN_DAYS_SECTOR
    Yd = demkt(Y)
    Ed = np.stack([RE[e][lo:t + 1] for e in D.SECTOR_ETFS], 1)
    Ed = demkt(Ed)
    C = np.full((len(D.SECTOR_ETFS), N), -np.inf)
    for k in range(len(D.SECTOR_ETFS)):
        x = Ed[:, k]
        for_valid = ~np.isnan(Yd)
        xm = np.where(for_valid, x[:, None], np.nan)
        xc = xm - np.nanmean(xm, 0)
        yc = Yd - np.nanmean(Yd, 0)
        num = np.nansum(xc * yc, 0)
        den = np.sqrt(np.nansum(xc ** 2, 0) * np.nansum(yc ** 2, 0))
        with np.errstate(invalid="ignore", divide="ignore"):
            C[k] = np.where(den > 0, num / den, -np.inf)
    out = np.where(ok, C.argmax(0), -1)
    return out


def ou_fit(eps: np.ndarray):
    """eps (W, n) residual returns -> (s_raw_m_over_sd, m, sd_eq, b, ok). X = cumulative residuals."""
    X = np.cumsum(eps, 0)
    x, y = X[:-1], X[1:]
    xm, ym = x.mean(0), y.mean(0)
    vx = ((x - xm) ** 2).sum(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        b = ((x - xm) * (y - ym)).sum(0) / vx
        a = ym - b * xm
        z = y - (a + b * x)
        ve = (z ** 2).sum(0) / (x.shape[0] - 2)
        ok = (b > 0) & (b < 1) & (vx > 0)
        m = np.where(ok, a / (1 - b), np.nan)
        sd = np.where(ok, np.sqrt(ve / (1 - b ** 2)), np.nan)
    return m, sd, b, ok


def half_life_days(b):
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where((b > 0) & (b < 1), np.log(2) / -np.log(b), np.nan)


def _lstsq_resid(X: np.ndarray, Y: np.ndarray):
    B, *_ = np.linalg.lstsq(X, Y, rcond=None)
    return B, Y - X @ B


def compute(panel: D.Panel, method: str, t_from: int = 0, t_to: Optional[int] = None) -> Scores:
    """s-scores for every day in [t_from, t_to] (inclusive), each from data up to that day only."""
    if method not in ("etf", "pca"):
        raise ValueError(method)
    R = D.returns(panel.P)
    RE = {e: D.returns(v) for e, v in panel.E.items()}
    T, N = R.shape
    t_to = T - 1 if t_to is None else t_to
    nan = lambda: np.full((T, N), np.nan)  # noqa: E731
    S, HL, KA, BM, BS, RV = nan(), nan(), nan(), nan(), nan(), nan()
    SEC = np.full((T, N), -1)
    sec = np.full(N, -1)
    month = None
    q = None
    pca_day = -10 ** 9
    pca_cols = None
    for t in range(max(t_from, W), t_to + 1):
        if panel.dates[t][:7] != month:                 # first trading day of a month: re-assign sectors
            month = panel.dates[t][:7]
            sec = assign_sectors(R, RE, t - 1) if t - 1 >= CORR_WIN else np.full(N, -1)
        SEC[t] = sec
        lo = t - W + 1
        win = R[lo:t + 1]
        elig = panel.member[t] & ~np.isnan(win).any(0) & (sec >= 0)
        if elig.sum() < 30:
            continue
        rm = RE[D.MARKET][lo:t + 1]
        if np.isnan(rm).any():
            continue
        # etf regression (gives the hedge betas in both methods)
        eps_etf = np.full((W, N), np.nan)
        for k, e in enumerate(D.SECTOR_ETFS):
            cols = np.where(elig & (sec == k))[0]
            if not len(cols):
                continue
            re = RE[e][lo:t + 1]
            if np.isnan(re).any():
                continue
            G = np.column_stack([np.ones(W), rm])
            g, re_perp = _lstsq_resid(G, re)              # sector ETF made orthogonal to SPY
            X = np.column_stack([np.ones(W), rm, re_perp])
            B, E_ = _lstsq_resid(X, win[:, cols])
            eps_etf[:, cols] = E_
            # stock = c + bm*rm + bs*(re - g0 - g1*rm) -> hedge: SPY (bm - bs*g1), sector ETF bs
            BM[t, cols] = B[1] - B[2] * g[1]
            BS[t, cols] = B[2]
        if method == "etf":
            eps = eps_etf
        else:
            if t - pca_day >= PCA_EVERY or pca_cols is None:
                lo2 = t - CORR_WIN + 1
                if lo2 < 1:
                    continue
                big = R[lo2:t + 1]
                pc = np.where(panel.member[t] & ~np.isnan(big).any(0))[0]
                if len(pc) < K_PCA * 3:
                    continue
                Z = big[:, pc]
                mu, sd = Z.mean(0), Z.std(0, ddof=1)
                Zs = (Z - mu) / sd
                C = Zs.T @ Zs / (Zs.shape[0] - 1)
                vals, vecs = np.linalg.eigh(C)
                top = vecs[:, ::-1][:, :K_PCA]
                q = top / sd[:, None]
                pca_cols, pca_day = pc, t
            F = np.nan_to_num(win[:, pca_cols]) @ q            # (W, K) eigenportfolio returns
            X = np.column_stack([np.ones(W), F])
            cols = np.where(elig)[0]
            _, E_ = _lstsq_resid(X, win[:, cols])
            eps = np.full((W, N), np.nan)
            eps[:, cols] = E_
        cols = np.where(elig & ~np.isnan(eps).any(0))[0]
        if not len(cols):
            continue
        m, sd_eq, b, ok = ou_fit(eps[:, cols])
        good = ok & (sd_eq > 0)
        if good.sum() < 10:
            continue
        mbar = np.nanmean(m[good])
        s = np.where(good, -(m - mbar) / sd_eq, np.nan)
        S[t, cols] = s
        HL[t, cols] = np.where(good, half_life_days(b), np.nan)
        with np.errstate(invalid="ignore", divide="ignore"):
            KA[t, cols] = np.where(good, -np.log(b) * 252, np.nan)
        RV[t, cols] = eps[:, cols].var(0, ddof=1)
    return Scores(S, HL, KA, BM, BS, SEC, RV)
