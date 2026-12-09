"""H-051 rule on buyable funds: monthly signal, backtest with daily marks, metrics. Pure functions, no network.

Rule (PREREG.md): at month end t, if VTI's adjusted close is above the mean of its last 10 month-end closes
(including t), hold the vehicle in month t+1, else BIL. Volatility-scaled version: weight = min(1, target / vol63)
while the signal is on, vol63 = annualised stdev of the vehicle's last 63 daily returns at month end t."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PRICES = ROOT / "data" / "h051" / "prices.csv"
SIGNAL, CASH = "VTI", "BIL"
LOOKBACK = 10
VOL_DAYS = 63
COST = 0.001  # 10 bp per side


def load(path: Path = PRICES) -> pd.DataFrame:
    """Daily adjusted closes, one column per symbol, business dates as index."""
    d = pd.read_csv(path, parse_dates=["date"])
    return d.pivot_table(index="date", columns="symbol", values="adjclose").sort_index()


def month_ends(daily: pd.DataFrame) -> pd.DataFrame:
    """Last available adjusted close in each calendar month, indexed by month period."""
    m = daily.groupby(daily.index.to_period("M")).last()
    return m


def signal(monthly: pd.DataFrame) -> pd.Series:
    """True/False at each month end t (NaN until 10 month-ends exist): decision for month t+1."""
    p = monthly[SIGNAL]
    avg = p.rolling(LOOKBACK, min_periods=LOOKBACK).mean()
    return (p > avg).where(avg.notna())


def vol63(daily: pd.DataFrame, vehicle: str) -> pd.Series:
    """Annualised stdev of the last 63 daily returns, sampled at each month end."""
    r = daily[vehicle].dropna().pct_change()
    v = r.rolling(VOL_DAYS, min_periods=VOL_DAYS).std() * math.sqrt(252)
    return v.groupby(v.index.to_period("M")).last()


def weights(daily: pd.DataFrame, vehicle: str, target: float | None = None) -> pd.Series:
    """Weight in the vehicle decided at month end t (index = t). Rest in BIL."""
    s = signal(month_ends(daily))
    w = s.astype(float)
    if target is not None:
        v = vol63(daily, vehicle).reindex(w.index)
        w = w * np.minimum(1.0, target / v)
    return w


def backtest(daily: pd.DataFrame, vehicle: str, start: str, end: str, w_decided: pd.Series | None = None,
             cost: float = COST) -> dict:
    """Hold w(t) in the vehicle during month t+1, rest in BIL; buy and hold within the month (daily marks).
    Cost: cost x (|change in vehicle weight| + |change in BIL weight|) at each month start.
    w_decided=None means buy and hold the vehicle (weight 1 throughout, no costs after entry)."""
    px = daily[[vehicle, CASH]].dropna()
    months = pd.period_range(start, end, freq="M")
    if w_decided is None:
        w_hold = pd.Series(1.0, index=months)
    else:
        w_hold = w_decided.shift(1, freq="M").reindex(months)  # decided at t, held in t+1
        if w_hold.isna().any():
            raise ValueError(f"no signal for months {list(w_hold[w_hold.isna()].index.astype(str))}")
    # previous close before the window starts
    prev_close = px[px.index.to_period("M") < months[0]].iloc[-1]
    eq_daily, monthly_net, turnover = [], [], []
    eq = 1.0
    prev_w = None  # first month's entry is not charged, as for the buy-and-hold benchmarks
    for m in months:
        day = px[px.index.to_period("M") == m]
        if day.empty:
            raise ValueError(f"no prices for {vehicle} in {m}")
        w = float(w_hold[m])
        tc = 0.0 if prev_w is None or w_decided is None else abs(w - prev_w) * 2
        start_eq = eq * (1 - cost * tc)
        rel = day / prev_close
        path = start_eq * (w * rel[vehicle] + (1 - w) * rel[CASH])
        eq_daily.append(path)
        monthly_net.append(path.iloc[-1] / eq - 1)
        turnover.append(tc)
        eq = float(path.iloc[-1])
        # drifted weight at month end
        tot = w * rel[vehicle].iloc[-1] + (1 - w) * rel[CASH].iloc[-1]
        prev_w = w * rel[vehicle].iloc[-1] / tot if tot > 0 else w
        prev_close = day.iloc[-1]
    return {"daily": pd.concat(eq_daily), "monthly": pd.Series(monthly_net, index=months),
            "turnover": pd.Series(turnover, index=months), "weight": w_hold}


def cash_monthly(daily: pd.DataFrame, start: str, end: str) -> pd.Series:
    m = month_ends(daily[[CASH]].dropna())[CASH]
    r = m.pct_change()
    return r.reindex(pd.period_range(start, end, freq="M"))


def drawdown_episodes(eq: pd.Series, limit: float = 0.08) -> list[dict]:
    """Each time the daily equity falls `limit` or more below its running high (one per high-to-recovery cycle)."""
    peak = eq.cummax()
    dd = eq / peak - 1
    out, in_ep = [], False
    for t, v in dd.items():
        if not in_ep and v <= -limit:
            in_ep = True
            out.append({"tripped": str(t.date()), "peak_date": str(eq[:t].idxmax().date()), "worst": float(v)})
        elif in_ep:
            out[-1]["worst"] = min(out[-1]["worst"], float(v))
            if v >= 0:
                out[-1]["recovered"] = str(t.date())
                in_ep = False
    return out


def days_down(eq: pd.Series, limit: float = 0.02) -> int:
    """Trading days on which the daily equity fell `limit` or more (the bots' 2% daily-loss stop)."""
    return int((eq.pct_change() <= -limit).sum())


def metrics(monthly: pd.Series, cash: pd.Series, daily_eq: pd.Series | None = None,
            bench: pd.Series | None = None) -> dict:
    r = monthly.dropna()
    c = cash.reindex(r.index).fillna(0.0)
    eq = (1 + r).cumprod()
    yrs = len(r) / 12
    ex = r - c
    sd = ex.std(ddof=1)
    out = {"months": len(r), "cagr": float(eq.iloc[-1] ** (1 / yrs) - 1), "vol": float(r.std(ddof=1) * math.sqrt(12)),
           "sharpe": float(ex.mean() / sd * math.sqrt(12)) if sd > 0 else float("nan"),
           "max_dd_month_end": float((eq / eq.cummax() - 1).min())}
    yearly = (1 + r).groupby(r.index.year).prod() - 1
    out["worst_year"] = float(yearly.min())
    out["worst_year_at"] = int(yearly.idxmin())
    if daily_eq is not None:
        out["max_dd_daily"] = float((daily_eq / daily_eq.cummax() - 1).min())
    if bench is not None:
        b = bench.reindex(r.index) - c
        cov = np.cov(ex, b, ddof=1)
        out["beta"] = float(cov[0, 1] / cov[1, 1])
    return out
