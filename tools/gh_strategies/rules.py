"""The six pre-registered GitHub rules (PREREG.md), rewritten from their sources. Research only, never trades.

Every rule returns a daily *target weight* series indexed by trading date: the share of the account held in the
risky asset from that day's OPEN to the next day's open. A weight on day t may only use information known before
day t's open (closes up to t-1, or calendar facts known in advance). The engine applies costs and cash interest.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- G1 Parabolic SAR (je-suis-tm, Apache-2.0)


def parabolic_sar(high: np.ndarray, low: np.ndarray, close: np.ndarray,
                  initial_af: float = 0.02, step_af: float = 0.02, end_af: float = 0.2) -> np.ndarray:
    """The source's own recursion (vendor/je-suis-tm/parabolic_sar_backtest.py.txt, parabolic_sar), quirks included:
    the next SAR is built from the previous raw 'sar' column, and 'real sar' is what the signal compares."""
    n = len(close)
    trend = np.zeros(n, dtype=np.int64)
    sar = np.zeros(n)
    real = np.zeros(n)
    ep = np.zeros(n)
    af = np.zeros(n)
    if n < 2:
        return real
    trend[1] = 1 if close[1] > close[0] else -1
    sar[1] = high[0] if trend[1] > 0 else low[0]
    real[1] = sar[1]
    ep[1] = high[1] if trend[1] > 0 else low[1]
    af[1] = initial_af
    for i in range(2, n):
        temp = sar[i - 1] + af[i - 1] * (ep[i - 1] - sar[i - 1])
        if trend[i - 1] < 0:
            sar[i] = max(temp, high[i - 1], high[i - 2])
            trend[i] = 1 if sar[i] < high[i] else trend[i - 1] - 1
        else:
            sar[i] = min(temp, low[i - 1], low[i - 2])
            trend[i] = -1 if sar[i] > low[i] else trend[i - 1] + 1
        if trend[i] < 0:
            ep[i] = min(low[i], ep[i - 1]) if trend[i] != -1 else low[i]
        else:
            ep[i] = max(high[i], ep[i - 1]) if trend[i] != 1 else high[i]
        if abs(trend[i]) == 1:
            real[i] = ep[i - 1]
            af[i] = initial_af
        else:
            real[i] = sar[i]
            af[i] = af[i - 1] if ep[i] == ep[i - 1] else min(end_af, af[i - 1] + step_af)
    return real


def sar_positions(high, low, close) -> np.ndarray:
    """Source's signal_generation: position 1 when 'real sar' is below the close, else 0 (decided at bar t's close)."""
    real = parabolic_sar(np.asarray(high, float), np.asarray(low, float), np.asarray(close, float))
    return np.where(real < np.asarray(close, float), 1.0, 0.0)


# ---------------------------------------------------------------- G2 Heikin-Ashi (je-suis-tm, Apache-2.0)


def heikin_ashi(o, h, lo, c):
    o, h, lo, c = (np.asarray(x, float) for x in (o, h, lo, c))
    ha_c = (o + c + h + lo) / 4
    ha_o = np.zeros(len(c))
    if len(c):
        ha_o[0] = o[0]
    for n in range(1, len(c)):
        ha_o[n] = (ha_o[n - 1] + ha_c[n - 1]) / 2
    ha_h = np.maximum.reduce([ha_o, ha_c, lo, h])
    ha_l = np.minimum.reduce([ha_o, ha_c, lo, h])
    return ha_o, ha_h, ha_l, ha_c


def ha_signals(o, h, lo, c, stls: int = 3) -> np.ndarray:
    """Source's signal_generation(df, heikin_ashi, stls=3): +1 = buy one unit, -k = sell k units."""
    ha_o, ha_h, ha_l, ha_c = heikin_ashi(o, h, lo, c)
    n = len(ha_c)
    sig = np.zeros(n, dtype=np.int64)
    units = 0  # running cumsum of the final signals up to the previous bar
    for i in range(1, n):
        if (ha_o[i] > ha_c[i] and ha_o[i] == ha_h[i]
                and abs(ha_o[i] - ha_c[i]) > abs(ha_o[i - 1] - ha_c[i - 1])
                and ha_o[i - 1] > ha_c[i - 1]):
            sig[i] = 1 if units + 1 <= stls else 0
        elif ha_o[i] < ha_c[i] and ha_o[i] == ha_l[i] and ha_o[i - 1] < ha_c[i - 1]:
            after = units - 1
            if after > 0:
                sig[i] = -units          # sell every unit
            elif after < 0:
                sig[i] = 0               # nothing to sell
            else:
                sig[i] = -1
        units += sig[i]
    return sig


def ha_positions(o, h, lo, c, stls: int = 3) -> np.ndarray:
    """Units held after bar t's signal, as a share of the account (units / stls)."""
    return np.cumsum(ha_signals(o, h, lo, c, stls)) / stls


# ---------------------------------------------------------------- helpers


def next_open(pos_at_close: pd.Series) -> pd.Series:
    """A position decided at bar t's close is held from bar t+1's open (no look-ahead)."""
    return pos_at_close.shift(1).fillna(0.0)


# ---------------------------------------------------------------- G3 option expiration week (QuantConnect)


def third_friday(year: int, month: int) -> pd.Timestamp:
    first = pd.Timestamp(year, month, 1)
    return first + pd.Timedelta(days=(4 - first.weekday()) % 7 + 14)


def opex_week_weights(dates: pd.DatetimeIndex) -> pd.Series:
    """Long from the open of the first trading day of the expiration week to the open of the expiration day
    (the source liquidates on the expiry date at the first minute). If the third Friday is a holiday the expiry is
    the trading day before it, and the position is closed at that day's open."""
    dates = pd.DatetimeIndex(dates)
    w = pd.Series(0.0, index=dates)
    for (y, m) in sorted({(d.year, d.month) for d in dates}):
        tf = third_friday(y, m)
        monday = tf - pd.Timedelta(days=4)
        week = dates[(dates >= monday) & (dates <= tf)]
        if len(week) == 0:
            continue
        expiry = week[-1]  # the third Friday, or the last trading day before it in that week
        w.loc[week[week < expiry]] = 1.0
    return w


# ---------------------------------------------------------------- G4 January Barometer (QuantConnect)


def january_barometer_weights(dates: pd.DatetimeIndex, adj_close: pd.Series) -> pd.Series:
    """Hold SPY through January (from the open of January's first trading day to February's first open). From
    February's first open to the next January: SPY if January's close-to-close return was positive, else cash."""
    dates = pd.DatetimeIndex(dates)
    w = pd.Series(np.nan, index=dates)
    px = adj_close.reindex(dates)
    for y in sorted(set(dates.year)):
        jan = dates[(dates.year == y) & (dates.month == 1)]
        if len(jan) == 0:
            continue
        w.loc[jan] = 1.0
        prev = dates[dates < jan[0]]
        if len(prev) == 0:
            continue  # need December's close to measure January
        jan_ret = px.loc[jan[-1]] / px.loc[prev[-1]] - 1
        rest = dates[(dates > jan[-1]) & (dates.year == y)]
        w.loc[rest] = 1.0 if jan_ret > 0 else 0.0
    return w.fillna(0.0)


# ---------------------------------------------------------------- G5 VIX predicts returns (QuantConnect)


def vix_positions(vix_close: pd.Series, window: int = 504, hi: float = 90, lo: float = 10) -> pd.Series:
    """Decided at the VIX close of day t: long when the VIX is above the 90th percentile of the last `window` closes
    (today included, as in the source's rolling window), flat below the 10th, else keep the previous position."""
    v = vix_close.astype(float).values
    pos = np.zeros(len(v))
    cur = 0.0
    for i in range(len(v)):
        if i + 1 >= window:
            hist = v[i + 1 - window:i + 1]
            if v[i] > np.percentile(hist, hi):
                cur = 1.0
            elif v[i] < np.percentile(hist, lo):
                cur = 0.0
        pos[i] = cur
    return pd.Series(pos, index=vix_close.index)


# ---------------------------------------------------------------- G6 lunar cycle (QuantConnect)

SYNODIC = 29.530588853
NEW_MOON_EPOCH = pd.Timestamp("2000-01-06 18:14", tz="UTC")


def moon_age_days(ts: pd.Timestamp) -> float:
    ts = pd.Timestamp(ts)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts
    return ((ts - NEW_MOON_EPOCH).total_seconds() / 86400.0) % SYNODIC


def lunar_weights(dates: pd.DatetimeIndex) -> pd.Series:
    """Long from the last quarter (age 3/4 cycle) to the first quarter (age 1/4 cycle), i.e. the week before and
    the week after the new moon; cash otherwise. Phase dates are known years ahead, so the day's weight uses the
    moon's age at that day's open (14:30 UTC)."""
    dates = pd.DatetimeIndex(dates)
    ages = np.array([moon_age_days(d + pd.Timedelta(hours=14, minutes=30)) for d in dates])
    q = SYNODIC / 4
    return pd.Series(np.where((ages >= 3 * q) | (ages < q), 1.0, 0.0), index=dates)
