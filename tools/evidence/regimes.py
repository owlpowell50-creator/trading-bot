"""Results by market regime. Every label for a day is computed from values up to the previous trading day.

  benchmark above / below its 200-day average   the rule of bot.learn.regime.classify (method R1): the last close before
                                                the day against the average of the last 200 closes. Rewritten here on the
                                                benchmark's own returns (classify reads the repository's price file and
                                                takes about a millisecond a day); the test checks both give the same label.
  high / low VIX (when a series is supplied)    yesterday's value against the median of the 252 values before it: the
                                                above-its-own-median rule of tools/fb40_daytrade.py vol_regime_mask
  rising / falling 10-year yield (when given)   yesterday's value against the value 63 sessions earlier (R1's lookback
                                                for rates); the sign only, no size threshold
  yield-curve shape (when 10y and 3m are given) yesterday's 10-year minus 3-month yield (^TNX - ^IRX, percentage
                                                points): inverted below 0, flat 0 to 0.5, normal above 0.5
                                                (tools.pricing.bonds.curve_shape; cut fixed in advance, 14 Dec 2026)
  fixed windows                                 2000-03 to 2002-10, 2007-10 to 2009-03, 2020-02 to 2020-03, 2022-01 to 2022-10

These are descriptions of the past, not pass criteria.
"""
from __future__ import annotations

from statistics import median
from typing import Dict, List, Optional

from . import stats as S

MA_DAYS = 200
VIX_WINDOW = 252
YIELD_LOOKBACK = 63
WINDOWS = (("2000-03", "2002-10"), ("2007-10", "2009-03"), ("2020-02", "2020-03"), ("2022-01", "2022-10"))


def trend_labels(benchmark: List[float]) -> List[Optional[str]]:
    """'above' / 'below' for each day, None until 200 closes exist before it."""
    levels, lv = [], 1.0
    for x in benchmark:
        lv *= 1 + x
        levels.append(lv)
    out: List[Optional[str]] = []
    run = 0.0
    for t in range(len(levels)):
        if t >= MA_DAYS:
            out.append("above" if levels[t - 1] >= run / MA_DAYS else "below")
        else:
            out.append(None)
        run += levels[t]                                             # after the label: today's close is not in today's average
        if t >= MA_DAYS:
            run -= levels[t - MA_DAYS]
    return out


def _filled(dates: List[str], series: Dict[str, float]) -> List[Optional[float]]:
    """The series on the strategy's days; a missing day takes the last earlier value (never a later one)."""
    out, last = [], None
    for d in dates:
        v = series.get(d)
        if v is not None:
            last = v
        out.append(last)
    return out


def vix_labels(dates: List[str], vix: Dict[str, float]) -> List[Optional[str]]:
    v = _filled(dates, vix)
    out: List[Optional[str]] = []
    for t in range(len(dates)):
        win = v[t - 1 - VIX_WINDOW:t - 1] if t - 1 - VIX_WINDOW >= 0 else []
        if len(win) < VIX_WINDOW or any(x is None for x in win):
            out.append(None)
        else:
            out.append("high" if v[t - 1] > median(win) else "low")
    return out


def yield_labels(dates: List[str], y: Dict[str, float]) -> List[Optional[str]]:
    v = _filled(dates, y)
    out: List[Optional[str]] = []
    for t in range(len(dates)):
        if t - 1 - YIELD_LOOKBACK < 0 or v[t - 1 - YIELD_LOOKBACK] is None:
            out.append(None)
        else:
            a, b = v[t - 1], v[t - 1 - YIELD_LOOKBACK]
            out.append("rising" if a > b else "falling" if a < b else "unchanged")
    return out


def curve_labels(dates: List[str], y10: Dict[str, float], y3m: Dict[str, float]) -> List[Optional[str]]:
    """'inverted' / 'flat' / 'normal' from the previous day's 10-year minus 3-month yield (no later value is used)."""
    from tools.pricing.bonds import curve_shape, curve_slope
    a, b = _filled(dates, y10), _filled(dates, y3m)
    return [None if t == 0 else curve_shape(curve_slope(a[t - 1], b[t - 1])) for t in range(len(dates))]


def _bucket(r: List[float], b: List[float]) -> dict:
    if not r:
        return {"days": 0, "strategy_return": None, "benchmark_return": None, "excess_return": None,
                "strategy_sharpe": None, "benchmark_sharpe": None, "mean_daily_excess": None}
    sr, br = S.total_return(r), S.total_return(b)
    return {"days": len(r), "strategy_return": sr, "benchmark_return": br, "excess_return": sr - br,
            "strategy_sharpe": S.sharpe(r), "benchmark_sharpe": S.sharpe(b),
            "mean_daily_excess": sum(x - y for x, y in zip(r, b)) / len(r)}


def _split(labels, names, r, b) -> dict:
    out = {n: _bucket([x for x, lab in zip(r, labels) if lab == n], [y for y, lab in zip(b, labels) if lab == n]) for n in names}
    out["unlabelled_days"] = sum(1 for lab in labels if lab is None)
    return out


def by_regime(dates: List[str], strategy: List[float], benchmark: List[float], vix: Optional[Dict[str, float]] = None,
              yield_10y: Optional[Dict[str, float]] = None, yield_3m: Optional[Dict[str, float]] = None) -> dict:
    """Days, compounded return of the strategy and the benchmark, their difference and Sharpe ratios in each regime
    (a Sharpe needs 20 days, else None)."""
    out = {"benchmark_vs_200_day_average": _split(trend_labels(benchmark), ("above", "below"), strategy, benchmark),
           "vix": {"supplied": False}, "ten_year_yield": {"supplied": False}, "windows": {}}
    if vix is not None:
        out["vix"] = dict(_split(vix_labels(dates, vix), ("high", "low"), strategy, benchmark), supplied=True)
    if yield_10y is not None:
        out["ten_year_yield"] = dict(_split(yield_labels(dates, yield_10y), ("rising", "falling", "unchanged"), strategy, benchmark),
                                     supplied=True)
    if yield_10y is not None and yield_3m is not None:
        out["yield_curve"] = dict(_split(curve_labels(dates, yield_10y, yield_3m), ("inverted", "flat", "normal"), strategy,
                                         benchmark), supplied=True)
    else:
        out["yield_curve"] = {"supplied": False}
    for a, z in WINDOWS:
        idx = [i for i, d in enumerate(dates) if a <= d[:7] <= z]
        out["windows"][f"{a} to {z}"] = _bucket([strategy[i] for i in idx], [benchmark[i] for i in idx])
    return out
