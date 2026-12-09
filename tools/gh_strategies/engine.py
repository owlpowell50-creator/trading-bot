"""Backtest engine and statistics for the GitHub strategies check (PREREG.md). Research only, never trades."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PRICES = ROOT / "data" / "gh_strategies" / "prices.csv"

PRE = ("1990-01-01", "2018-08-31")
POST = ("2018-09-01", "2025-11-28")
HALVES = (("2018-09-01", "2022-03-31"), ("2022-04-01", "2025-11-28"))
COST = 0.0010       # 10 bp per side, per unit of weight changed
COST2 = 0.0020      # breaker: double costs
N_TESTS = 6
ALPHA = 0.05


def load(path: Path = PRICES) -> dict[str, pd.DataFrame]:
    d = pd.read_csv(path, parse_dates=["date"])
    out = {}
    for sym, g in d.groupby("symbol"):
        g = g.set_index("date").sort_index()
        f = g["adjclose"] / g["close"]
        out[sym] = pd.DataFrame({"o": g["open"] * f, "h": g["high"] * f, "l": g["low"] * f,
                                 "c": g["adjclose"], "raw_c": g["close"]})
    return out


def open_returns(px: pd.DataFrame) -> pd.Series:
    """Return held from day t's open to day t+1's open, stamped on day t."""
    return (px["o"].shift(-1) / px["o"] - 1).dropna()


def close_returns(px: pd.DataFrame) -> pd.Series:
    """Return held from day t's close to day t+1's close, stamped on day t (the sources' timing)."""
    return (px["c"].shift(-1) / px["c"] - 1).dropna()


def cash_daily(irx: pd.DataFrame, index: pd.DatetimeIndex) -> pd.Series:
    """T-bill accrual per trading day from the previous day's 13-week yield (percent)."""
    y = irx["raw_c"].reindex(index.union(irx.index)).ffill().shift(1).reindex(index)
    return (y.fillna(0.0) / 100.0 / 252.0).clip(lower=0.0)


def run(weights: pd.Series, asset_ret: pd.Series, cash: pd.Series, cost: float) -> pd.Series:
    """Daily account return: w * asset + (1 - w) * cash - cost * |change of w|."""
    idx = asset_ret.index
    w = weights.reindex(idx).ffill().fillna(0.0).clip(0.0, 1.0)
    turn = w.diff().abs().fillna(w.abs())
    return w * asset_ret + (1 - w) * cash.reindex(idx).fillna(0.0) - cost * turn


def window(s: pd.Series, a: str, b: str) -> pd.Series:
    """Days t whose holding period ends on or before b (t+1 <= b): drop the last stamped day if it reaches past b."""
    s = s[(s.index >= pd.Timestamp(a)) & (s.index <= pd.Timestamp(b))]
    return s.iloc[:-1] if len(s) else s


def stats(r: pd.Series, cash: pd.Series, bench: pd.Series | None = None, w: pd.Series | None = None) -> dict:
    r = r.dropna()
    n = len(r)
    if n < 20:
        return {"days": n}
    eq = (1 + r).cumprod()
    cagr = float(eq.iloc[-1] ** (252.0 / n) - 1)
    ex = r - cash.reindex(r.index).fillna(0.0)
    vol = float(r.std(ddof=1) * np.sqrt(252))
    sharpe = float(ex.mean() / ex.std(ddof=1) * np.sqrt(252)) if ex.std(ddof=1) > 0 else 0.0
    dd = float((eq / eq.cummax() - 1).min())
    yearly = (1 + r).groupby(r.index.year).prod() - 1
    out = {"start": str(r.index[0].date()), "end": str(r.index[-1].date()), "days": n, "cagr": cagr, "vol": vol,
           "sharpe": sharpe, "max_dd": dd, "worst_year": [int(yearly.idxmin()), float(yearly.min())],
           "years": {int(k): float(v) for k, v in yearly.items()}}
    if w is not None:
        ww = w.reindex(r.index).ffill().fillna(0.0)
        out["exposure"] = float(ww.mean())
        out["turnover_per_year"] = float(ww.diff().abs().sum() / n * 252)
    if bench is not None:
        b = bench.reindex(r.index).fillna(0.0)
        cb = cash.reindex(r.index).fillna(0.0)
        x, y = b - cb, r - cb
        beta = float(np.cov(x, y, ddof=1)[0, 1] / np.var(x, ddof=1)) if np.var(x) > 0 else 0.0
        out["beta"] = beta
        out["alpha_per_year"] = float((y.mean() - beta * x.mean()) * 252)
    return out


def _sharpe_cols(x: np.ndarray) -> np.ndarray:
    sd = x.std(axis=0, ddof=1)
    return np.where(sd > 0, x.mean(axis=0) / np.where(sd > 0, sd, 1), 0.0) * np.sqrt(252)


def stationary_indices(n: int, mean_block: int, rng: np.random.Generator) -> np.ndarray:
    idx = np.empty(n, dtype=np.int64)
    p = 1.0 / mean_block
    starts = rng.integers(0, n, n)
    new = rng.random(n) < p
    idx[0] = starts[0]
    for t in range(1, n):
        idx[t] = starts[t] if new[t] else (idx[t - 1] + 1) % n
    return idx


def sharpe_diff_pvalue(r: pd.Series, bench: pd.Series, cash: pd.Series, draws: int = 5000, mean_block: int = 20,
                       seed: int = 20261209) -> tuple[float, float]:
    """One-sided p-value that the strategy's Sharpe is NOT above the benchmark's (stationary block bootstrap,
    centred: p = share of draws with diff* - diff >= diff)."""
    idx = r.index
    c = cash.reindex(idx).fillna(0.0).values
    X = np.column_stack([r.values - c, bench.reindex(idx).fillna(0.0).values - c])
    obs = _sharpe_cols(X)
    d_obs = float(obs[0] - obs[1])
    rng = np.random.default_rng(seed)
    n = len(X)
    diffs = np.empty(draws)
    for k in range(draws):
        s = _sharpe_cols(X[stationary_indices(n, mean_block, rng)])
        diffs[k] = s[0] - s[1]
    p = float(np.mean(diffs - d_obs >= d_obs))
    return d_obs, p


def holm(pvals: dict[str, float], alpha: float = ALPHA) -> dict[str, bool]:
    """Holm step-down: which hypotheses are rejected (i.e. the edge survives) at family-wise level alpha."""
    order = sorted(pvals, key=pvals.get)
    m = len(order)
    out = {k: False for k in pvals}
    for i, k in enumerate(order):
        if pvals[k] <= alpha / (m - i):
            out[k] = True
        else:
            break
    return out
