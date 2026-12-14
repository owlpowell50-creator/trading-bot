"""Backtest engine and statistics for the strategy search (research only)."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy.stats import norm

BORROW_SPREAD = 0.01  # leverage pays T-bill + 1% a year
LS_DRAG = 0.01        # long-short factor sleeves: extra 1% a year


def run(w_decided: pd.DataFrame, ret: pd.DataFrame, drag: dict, cost: float, factors: pd.DataFrame | None = None) -> pd.DataFrame:
    """w_decided: target weights fixed at the end of month t (data up to t), held during month t+1.
    Columns may include 'LS_<factor>' overlays (zero-capital long-short sleeves). Missing weight = 0; the rest is cash."""
    w = w_decided.reindex(ret.index).shift(1).fillna(0.0)
    risky = [c for c in w.columns if c != "CASH" and not c.startswith("LS_")]
    ls = [c for c in w.columns if c.startswith("LS_")]
    Rraw = ret.reindex(columns=risky)
    rf = ret["CASH"].to_numpy()
    W = w[risky].to_numpy()
    # money placed in a fund that has no price yet earns cash; such months are flagged as 'missing'
    missing = ((Rraw.isna().to_numpy()) & (np.abs(W) > 1e-9)).any(axis=1)
    R = Rraw.to_numpy()
    R = np.where(np.isnan(R), rf[:, None], R)
    LSW = w[ls].to_numpy() if ls else None
    LSR = factors.reindex(ret.index)[[c[3:] for c in ls]].fillna(0.0).to_numpy() if ls else None
    dr = np.array([drag.get(c, 0.0) for c in risky]) / 12.0
    n = len(w)
    gross = np.zeros(n)
    turn = np.zeros(n)
    net = np.zeros(n)
    prev = np.zeros(len(risky))
    prev_ls = np.zeros(len(ls))
    for t in range(n):
        wt = W[t]
        cash = 1.0 - wt.sum()
        g = float(wt @ R[t]) + cash * rf[t] - (max(-cash, 0.0) * BORROW_SPREAD / 12.0)
        tc = np.abs(wt - prev).sum()
        d = float(np.abs(wt) @ dr)
        if ls:
            g += float(LSW[t] @ LSR[t])
            tc += np.abs(LSW[t] - prev_ls).sum()
            d += float(np.abs(LSW[t]).sum()) * LS_DRAG / 12.0
            prev_ls = LSW[t]
        gross[t] = g
        turn[t] = tc
        net[t] = g - cost * tc - d
        prev = wt * (1.0 + R[t]) / (1.0 + g) if (1.0 + g) > 0 else wt
    return pd.DataFrame({"net": net, "gross": gross, "turnover": turn, "cash": rf, "missing": missing}, index=ret.index)


# ------------------------------------------------------------------ metrics
def metrics(r: pd.Series, cash: pd.Series, bench: pd.Series | None = None) -> dict:
    r = r.dropna()
    if len(r) < 12:
        return {}
    cash = cash.reindex(r.index)
    eq = (1 + r).cumprod()
    yrs = len(r) / 12
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    ex = r - cash
    sd = ex.std(ddof=1)
    sharpe = ex.mean() / sd * math.sqrt(12) if sd > 0 else float("nan")
    peak = eq.cummax()
    dd = eq / peak - 1
    mdd = dd.min()
    # months to recover from the worst fall (NaN if never)
    trough = dd.idxmin()
    after = eq[eq.index > trough]
    rec = after[after >= peak[trough]]
    months_rec = (rec.index[0] - trough).n if len(rec) else None
    yearly = (1 + r).groupby(r.index.year).prod() - 1
    out = {"months": len(r), "cagr": cagr, "vol": r.std(ddof=1) * math.sqrt(12), "sharpe": sharpe, "max_dd": mdd,
           "worst_year": yearly.min(), "worst_year_at": int(yearly.idxmin()), "recover_months": months_rec,
           "sr_monthly": ex.mean() / sd if sd > 0 else float("nan"), "skew": float(ex.skew()), "kurt": float(ex.kurt() + 3)}
    if bench is not None:
        b = bench.reindex(r.index)
        bx = b - cash
        cov = np.cov(ex, bx, ddof=1)
        beta = cov[0, 1] / cov[1, 1]
        out["beta"] = beta
        out["alpha_yr"] = (ex.mean() - beta * bx.mean()) * 12
        out["excess_vs_bench_mean_m"] = (r - b).mean()
    return out


# ------------------------------------------------------------------ multiple testing
def deflated_sharpe(sr: float, n_trials: int, var_trials: float, T: int, skew: float, kurt: float) -> dict:
    """Bailey and Lopez de Prado (2014). sr, var in per-period (monthly) units."""
    g = 0.5772156649
    if n_trials < 2:
        sr0 = 0.0
    else:
        sr0 = math.sqrt(var_trials) * ((1 - g) * norm.ppf(1 - 1 / n_trials) + g * norm.ppf(1 - 1 / (n_trials * math.e)))
    den = math.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr ** 2, 1e-12))
    z = (sr - sr0) * math.sqrt(T - 1) / den
    return {"dsr": float(norm.cdf(z)), "sr0_monthly": sr0, "sr0_annual": sr0 * math.sqrt(12)}


def _stationary_idx(T: int, block: float, rng: np.random.Generator) -> np.ndarray:
    idx = np.empty(T, dtype=int)
    idx[0] = rng.integers(T)
    p = 1.0 / block
    jumps = rng.random(T) < p
    starts = rng.integers(T, size=T)
    for t in range(1, T):
        idx[t] = starts[t] if jumps[t] else (idx[t - 1] + 1) % T
    return idx


def reality_check(X: np.ndarray, draws: int = 2000, block: float = 6.0, seed: int = 7) -> dict:
    """White's reality check. X: T x N excess returns over the benchmark. H0: no trial beats the benchmark.
    Returns the p-value of the best trial's mean."""
    T, N = X.shape
    mu = np.nanmean(X, axis=0)
    stat = math.sqrt(T) * np.nanmax(mu)
    rng = np.random.default_rng(seed)
    Xc = np.nan_to_num(X - mu)
    hits = 0
    for _ in range(draws):
        i = _stationary_idx(T, block, rng)
        m = Xc[i].mean(axis=0)
        if math.sqrt(T) * m.max() >= stat:
            hits += 1
    return {"p": (hits + 1) / (draws + 1), "best_trial_index": int(np.nanargmax(mu)), "n": N, "T": T}


def bootstrap_mean_p(x: np.ndarray, draws: int = 5000, block: float = 6.0, seed: int = 11) -> float:
    """One-sided p that the mean of x is <= 0, stationary block bootstrap."""
    x = x[~np.isnan(x)]
    T = len(x)
    mu = x.mean()
    rng = np.random.default_rng(seed)
    xc = x - mu
    hits = sum(1 for _ in range(draws) if xc[_stationary_idx(T, block, rng)].mean() >= mu)
    return (hits + 1) / (draws + 1)
