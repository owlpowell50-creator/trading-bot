"""The real test: does a recognised pattern predict the next 1, 5 or 20 days, against random candles from the same
period and regime, after costs?

Timing: the pattern is known at the close of day t. Entry at the open of t+1, exit at the close of t+h.
Baseline: for each event, the same ETF's mean forward return over every day of its cell (calendar year x market
regime label of day t). Excess = return - baseline.
Statistic: mean over pattern dates of the date's average excess (events on one date share the news of that day).
Tradable excess: direction x excess - round-trip cost (a bearish pattern read long-only: step aside, buy back).
Significance (the larger p counts):
  random-date test: for every pattern date a random date from the same cell, the same ETFs (keeps the cross-section)
  HAC t: Newey-West with Bartlett weights on the trading-day distance between pattern dates, h lags
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence

import warnings
from contextlib import contextmanager

import numpy as np

HORIZONS = (1, 5, 20)
COST_RT = 0.0020           # 10 bp per unit of turnover (the repository's cost_bps), 20 bp a round trip
MEASURED_RT = 0.000317     # paper fills, state/costs.json (7 fills, 11 Dec 2026): information only
DRAWS = 2000
SEED = 29


@contextmanager
def _quiet():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        yield


class Panel:
    """Forward returns of every ETF on one calendar (the market's trading days that carry a regime label)."""

    def __init__(self, series: Dict[str, object], calendar: Sequence[str], regime: Dict[str, str],
                 horizons: Sequence[int] = HORIZONS):
        self.symbols = sorted(series)
        self.sidx = {s: i for i, s in enumerate(self.symbols)}
        self.days = [d for d in calendar if d in regime]
        self.didx = {d: i for i, d in enumerate(self.days)}
        self.horizons = tuple(horizons)
        nd, ns = len(self.days), len(self.symbols)
        self.year = np.array([int(d[:4]) for d in self.days])
        words = sorted(set(regime[d] for d in self.days))
        self.regime_words = words
        self.reg = np.array([words.index(regime[d]) for d in self.days])
        self.cell = self.year * 10 + self.reg
        self.fwd = {h: np.full((ns, nd), np.nan) for h in self.horizons}
        for s, ser in series.items():
            i = self.sidx[s]
            n = len(ser.dates)
            for h in self.horizons:
                f = np.full(n, np.nan)
                if n > h:
                    f[:n - h] = ser.c[h:] / ser.o[1:n - h + 1] - 1.0
                for t, d in enumerate(ser.dates):
                    j = self.didx.get(d)
                    if j is not None:
                        self.fwd[h][i, j] = f[t]
        # the baseline: each ETF's mean forward return over its cell
        self.base = {}
        self.excess = {}
        cells = np.unique(self.cell)
        for h in self.horizons:
            b = np.full((ns, nd), np.nan)
            F = self.fwd[h]
            for c in cells:
                cols = self.cell == c
                with np.errstate(invalid="ignore"), _quiet():
                    m = np.nanmean(F[:, cols], 1)            # all-NaN row (no data that year) -> NaN
                b[:, cols] = m[:, None]
            self.base[h] = b
            self.excess[h] = F - b
        self.cell_days = {int(c): np.flatnonzero(self.cell == c) for c in cells}

    def events(self, flags: Dict[str, np.ndarray], dates: Dict[str, List[str]]) -> Dict[str, np.ndarray]:
        """flags: {symbol: bool array over that symbol's own dates} -> {"s": symbol index, "d": day index}."""
        S, Dd = [], []
        for s, f in flags.items():
            if s not in self.sidx:
                continue
            ds = dates[s]
            for t in np.flatnonzero(f):
                j = self.didx.get(ds[t])
                if j is not None:
                    S.append(self.sidx[s]); Dd.append(j)
        return {"s": np.array(S, dtype=int), "d": np.array(Dd, dtype=int)}


def _date_means(vals: np.ndarray, groups: np.ndarray, n_groups: int) -> np.ndarray:
    """Mean of finite vals per group (NaN for a group with none). vals may be 2-D (draws x events)."""
    fin = np.isfinite(vals)
    v = np.where(fin, vals, 0.0)
    if vals.ndim == 1:
        s = np.bincount(groups, v, n_groups)
        c = np.bincount(groups, fin.astype(float), n_groups)
    else:
        B = vals.shape[0]
        idx = (np.arange(B)[:, None] * n_groups + groups[None, :]).ravel()
        s = np.bincount(idx, v.ravel(), B * n_groups).reshape(B, n_groups)
        c = np.bincount(idx, fin.ravel().astype(float), B * n_groups).reshape(B, n_groups)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(c > 0, s / np.maximum(c, 1), np.nan)


def hac_t(x: np.ndarray, pos: np.ndarray, lags: int) -> Optional[float]:
    """t of the mean of x (one value per pattern date, at trading-day positions pos, sorted), Newey-West with Bartlett
    weights on the distance in trading days: pairs closer than lags+1 days are allowed to be correlated."""
    n = len(x)
    if n < 3:
        return None
    u = x - x.mean()
    var = float(u @ u)
    for k in range(1, n):
        gap = pos[k:] - pos[:-k]
        near = gap <= lags
        if not near.any():
            break
        w = 1 - gap[near] / (lags + 1.0)
        var += 2 * float((w * u[k:][near] * u[:-k][near]).sum())
    var = max(var, 1e-300) / n / n
    return float(x.mean() / math.sqrt(var))


def _p_norm_upper(z: Optional[float]) -> Optional[float]:
    return None if z is None else 0.5 * math.erfc(z / math.sqrt(2))


def test(panel: Panel, ev: Dict[str, np.ndarray], h: int, direction: int, *, cost: float = COST_RT,
         draws: int = DRAWS, seed: int = SEED, day_mask: Optional[np.ndarray] = None) -> dict:
    """One pattern, one horizon, one window (day_mask over the panel's days)."""
    s, d = ev["s"], ev["d"]
    if day_mask is not None:
        keep = day_mask[d]
        s, d = s[keep], d[keep]
    X = panel.excess[h]
    x = X[s, d]
    fin = np.isfinite(x)
    s, d, x = s[fin], d[fin], x[fin]
    out = {"h": h, "direction": direction, "events": int(len(x))}
    if len(x) < 10:
        out.update({"dates": 0, "verdict_note": "too few events"})
        return out
    udays, g = np.unique(d, return_inverse=True)
    em = _date_means(x, g, len(udays))
    mean_ex = float(np.mean(em))
    fwd = panel.fwd[h][s, d]
    base = panel.base[h][s, d]
    sgn = direction if direction else 1
    out.update({
        "dates": int(len(udays)), "mean_return": float(np.mean(_date_means(fwd, g, len(udays)))),
        "mean_baseline": float(np.mean(_date_means(base, g, len(udays)))), "mean_excess": mean_ex,
        "hit_rate": float(np.mean(sgn * x > 0)),
        "signal": sgn * mean_ex,
        "tradable_1x": sgn * mean_ex - cost if direction else None,
        "tradable_2x": sgn * mean_ex - 2 * cost if direction else None,
        "tradable_measured_cost": sgn * mean_ex - MEASURED_RT if direction else None,
    })
    # random-date null: same ETFs, a random day from the same cell for each pattern date
    rng = np.random.default_rng(seed)
    cells = panel.cell[udays]
    null = np.empty(draws)
    chunk = max(1, min(draws, int(4e6 // max(len(x), 1))))
    done = 0
    while done < draws:
        b = min(chunk, draws - done)
        pick = np.empty((b, len(udays)), dtype=int)
        for c in np.unique(cells):
            pool = panel.cell_days[int(c)]
            cols = np.flatnonzero(cells == c)
            pick[:, cols] = pool[rng.integers(0, len(pool), (b, len(cols)))]
        dd = pick[:, g]                                    # draws x events: the replacement day of each event
        vals = X[s[None, :], dd]
        dm = _date_means(vals, g, len(udays))
        with _quiet():
            null[done:done + b] = np.nanmean(dm, 1)
        done += b
    null = null[np.isfinite(null)]
    out["null_sd"] = float(np.std(null)) if len(null) else None
    out["p_signal_random"] = float((1 + np.sum(np.abs(null) >= abs(mean_ex))) / (len(null) + 1))
    t = hac_t(em, udays.astype(float), h)
    out["t_hac"] = t
    out["p_signal_hac"] = None if t is None else min(1.0, 2 * _p_norm_upper(abs(t)))
    out["p_signal"] = max(out["p_signal_random"], out["p_signal_hac"] or 1.0)
    if direction:
        out["p_tradable_random"] = float((1 + np.sum(sgn * null >= sgn * mean_ex - cost)) / (len(null) + 1))
        tt = hac_t(sgn * em - cost, udays.astype(float), h)
        out["t_tradable_hac"] = tt
        out["p_tradable_hac"] = _p_norm_upper(tt)
        out["p_tradable"] = max(out["p_tradable_random"], out["p_tradable_hac"] if tt is not None else 1.0)
    else:
        out["p_tradable"] = None
    return out


def holm(ps: List[Optional[float]]) -> List[Optional[float]]:
    """Holm-adjusted p values (None stays None; m counts every test, tested or not)."""
    m = len(ps)
    have = sorted((p, i) for i, p in enumerate(ps) if p is not None)
    adj: List[Optional[float]] = [None] * m
    prev = 0.0
    for k, (p, i) in enumerate(have):
        a = min(1.0, max(prev, (m - k) * p))
        adj[i] = a
        prev = a
    return adj
