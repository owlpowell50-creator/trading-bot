"""Out-of-sample walk-forward: every month-end the optimisers see only the trailing LOOKBACK days of returns that
have already closed, choose weights, and are judged on the days after, until the next month-end.

Rules, fixed in the protocol (registry.PROTOCOL) before the first run and never tuned:
  - rebalance at the close of the last trading day of each month; weights drift with prices in between
  - window: the trailing 756 trading days (3 years) of daily simple returns, ending on the rebalance day
  - CVaR level 95%; per-ETF cap, long only and no leverage from bot.risk_lock
  - costs: tools.loop.backtest.COST_BPS (10 bp) per unit of turnover, charged on the first day after the trade
  - policies: minimum CVaR, minimum variance, and each at the equal-weight portfolio's trailing mean return
    ("matched return"), against equal weight, 60/40 SPY/IEF (both rebalanced monthly) and SPY held
Reported separately for the windows of the research loop: development (to 2020), validation (2021-22), holdout
(2023 to 28 Nov 2025, looked at once per protocol, logged) and replay (Dec 2025 on: nothing is chosen on it).
"""
from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

from tools.loop import data as D

from . import measures as M
from . import optimize as O

LOOKBACK = 756
SEGMENTS = (("development", "0000-00-00", "2020-12-31"), ("validation", "2021-01-01", "2022-12-31"),
            ("holdout", "2023-01-01", D.LAST_USABLE), ("replay", "2025-12-01", "9999-12-31"))
OOS_JUDGED = ("development", "validation", "holdout")           # replay is shown, never used to compare or choose


def _cost_bps() -> float:
    from tools.loop import backtest as B
    return float(B.COST_BPS)


# ----------------------------------------------------------------------------------------------------------- data
def asset_returns(symbols, end: str) -> Tuple[List[str], np.ndarray, List[float]]:
    """(days, T x N simple returns, BIL returns) from the repository's price files, read-only. Day 0 is dropped
    (it has no return). A symbol with no price yet on a day would be a hole: the start is the first common day."""
    px = D.prices(list(symbols) + [D.CASH, D.BENCHMARK], D.START, end)
    days = D.calendar(px)
    cl = D.aligned(px, days)
    first = max(next(i for i, v in enumerate(cl[s]) if v is not None) for s in list(symbols) + [D.CASH])
    days = days[first:]
    cols = []
    for s in list(symbols) + [D.CASH]:
        c = cl[s][first:]
        cols.append([b / a - 1.0 for a, b in zip(c, c[1:])])
    R = np.array(cols[:-1]).T
    return days[1:], R, cols[-1]


def core_sleeve() -> Dict[str, float]:
    """The long-term bot's live rule (core@v1, grandfathered GRANT-0002) as a daily return track, from bot/backtest
    with the bot's own settings. Its rule was chosen with hindsight on 1997-2020 data, so its walk-forward weights
    before Dec 2025 are not clean out of sample: the sleeve variant is information only and never proposed."""
    from bot import backtest as bt, config as cfgmod, data, strategies as st
    cfg = cfgmod.load()
    strat = st.by_name(cfg["strategy"], cfg["vol_cap"], cfg["max_single_asset"])
    res = bt.run(data.build_series(), strat, start="1997-06-01", cost_bps=cfg["cost_bps"], band=cfg["no_trade_band"])
    return {d1: e1 / e0 - 1.0 for d1, e0, e1 in zip(res.dates[1:], res.equity, res.equity[1:])}


def add_sleeve(days: List[str], R: np.ndarray, track: Dict[str, float]) -> Tuple[List[str], np.ndarray, int]:
    """Append a strategy's daily returns as one more column, keeping only days the track covers."""
    keep = [i for i, d in enumerate(days) if d in track]
    first = keep[0]
    idx = [i for i in range(first, len(days)) if days[i] in track]
    return [days[i] for i in idx], np.column_stack([R[idx], [track[days[i]] for i in idx]]), first


def month_ends(days: List[str]) -> List[int]:
    return [i for i in range(len(days) - 1) if days[i][:7] != days[i + 1][:7]]


# ------------------------------------------------------------------------------------------------------- policies
Policy = Callable[[np.ndarray, List[str]], np.ndarray]


def policies(cap: float, alpha: float = O.ALPHA) -> Dict[str, Policy]:
    def ew_target(R):
        return float(R.mean(axis=1).mean())
    return {
        "min-CVaR": lambda R, n: O.min_cvar(R, alpha, cap)["w"],
        "min-variance": lambda R, n: O.min_variance(R, cap)["w"],
        "min-CVaR @ EW return": lambda R, n: O.min_cvar(R, alpha, cap, ew_target(R))["w"],
        "mean-variance @ EW return": lambda R, n: O.min_variance(R, cap, ew_target(R))["w"],
    }


def benchmarks(names: List[str]) -> Dict[str, Policy]:
    out: Dict[str, Policy] = {"equal weight": lambda R, n: np.full(len(n), 1.0 / len(n))}
    if "SPY" in names and "IEF" in names:
        def sixty(R, n):
            w = np.zeros(len(n))
            w[n.index("SPY")], w[n.index("IEF")] = 0.6, 0.4
            return w
        out["60/40 SPY/IEF"] = sixty
    return out


# --------------------------------------------------------------------------------------------------------- engine
def run_policy(days: List[str], R: np.ndarray, names: List[str], pol: Policy, cost_bps: float,
               lookback: int = LOOKBACK, hold: bool = False) -> dict:
    """Daily out-of-sample returns of one policy. The weights chosen at month-end i use rows <= i only; they earn
    from row i + 1 on. hold=True buys once at the first rebalance and never trades again (SPY buy-and-hold)."""
    ends = [i for i in month_ends(days) if i >= lookback - 1]
    if not ends:
        raise ValueError("not enough history for one look-back window")
    out_d, out_r, rebal = [], [], []
    w = np.zeros(R.shape[1])
    turn_total = 0.0
    ends_set = set(ends)
    start = ends[0]
    for i in range(start, len(days)):
        if i > start:
            g = R[i] @ w
            r = g - pending
            w = w * (1 + R[i]) / (1 + g) if (1 + g) != 0 else w
            out_d.append(days[i])
            out_r.append(float(r))
        pending = 0.0
        if i in ends_set and (not hold or i == start):
            new = np.asarray(pol(R[i - lookback + 1:i + 1], names), float)
            t = float(np.abs(new - w).sum())
            turn_total += t
            pending = t * cost_bps / 1e4
            rebal.append({"date": days[i], "w": O.as_dict(names, new), "turnover": round(t, 4)})
            w = new
    years = len(out_r) / M.TRADING_DAYS
    return {"dates": out_d, "returns": out_r, "rebalances": rebal,
            "turnover_per_year": round((turn_total - 1.0) / years, 3) if years else None}


def segment(dates, r, rf_by_day, lo, hi) -> dict:
    idx = [k for k, d in enumerate(dates) if lo <= d <= hi]
    if len(idx) < 20:
        return {"days": len(idx)}
    rr = [r[k] for k in idx]
    out = M.table(rr, [rf_by_day.get(dates[k], 0.0) for k in idx])
    out.update({"first": dates[idx[0]], "last": dates[idx[-1]]})
    return out


def bootstrap_cvar_gap(a: List[float], b: List[float], draws: int = 1000, block: int = 21, seed: int = 11) -> dict:
    """Paired moving-block bootstrap of CVaR95(a) - CVaR95(b) (negative = a lost less in its worst 5% of days)."""
    a, b = np.asarray(a), np.asarray(b)
    n = len(a)
    rng = np.random.default_rng(seed)

    def cv(x):
        q = np.quantile(np.log1p(x), 0.05)
        return -np.expm1(np.log1p(x)[np.log1p(x) <= q].mean())
    point = float(cv(a) - cv(b))
    nb = int(np.ceil(n / block))
    gaps = []
    for _ in range(draws):
        starts = rng.integers(0, n - block + 1, nb)
        ix = (starts[:, None] + np.arange(block)).ravel()[:n]
        gaps.append(cv(a[ix]) - cv(b[ix]))
    lo, hi = np.quantile(gaps, [0.025, 0.975])
    return {"gap": point, "ci95": [float(lo), float(hi)], "share_below_zero": float(np.mean(np.array(gaps) < 0)),
            "draws": draws, "block": block, "seed": seed}
