"""
weekly.py - weekly bars from completed daily bars (Financial Brain 45.0, Technical Market Analyst).

Convention (documented, reproducible):
  * a week is the ISO calendar week, Monday to Sunday, in New York time; its bar covers the sessions that week
  * open = first session's open, high = highest high, low = lowest low, close = last session's close,
    volume = sum of volumes, date = the last session's date, sessions = how many sessions it holds
  * prices are the same adjusted daily series (splits and dividends, Alpaca adjustment=all), so daily and weekly levels
    are on one scale and never mixed with unadjusted prices
  * a week is COMPLETE when a later week already has a session, or when its last session is the last NYSE trading
    day of that week (the vendored NYSE calendar knows 2026-2027 holidays; for other years a week counts as complete
    only once the next week has started). Confirmed weekly signals use complete weeks only.
"""
from __future__ import annotations

from datetime import date, timedelta


def _scan():
    from ..skill_trader import pack
    return pack()[0]


def last_trading_day_of_week(d: date) -> date:
    """The last NYSE trading day of d's ISO week (Friday when the calendar does not know the year)."""
    sc = _scan()
    fri = d + timedelta(days=4 - d.weekday())
    if fri.year not in getattr(sc, "CALENDAR_YEARS", (2026, 2027)):
        return fri
    x = fri
    while x >= d - timedelta(days=d.weekday()):
        if sc.trading_day(x)[0]:
            return x
        x -= timedelta(days=1)
    return fri


def aggregate(daily: list) -> list:
    """Daily bars ({'d','o','h','l','c','v'}, oldest first, completed sessions only) -> weekly bars."""
    weeks, cur, key = [], None, None
    for b in daily:
        d = date.fromisoformat(b["d"])
        k = d.isocalendar()[:2]
        if k != key:
            if cur:
                weeks.append(cur)
            key = k
            cur = {"d": b["d"], "start": b["d"], "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"], "sessions": 1,
                   "week": f"{k[0]}-W{k[1]:02d}"}
        else:
            cur["d"] = b["d"]
            cur["h"] = max(cur["h"], b["h"])
            cur["l"] = min(cur["l"], b["l"])
            cur["c"] = b["c"]
            cur["v"] += b["v"]
            cur["sessions"] += 1
    if cur:
        weeks.append(cur)
    for n, w in enumerate(weeks):
        if n < len(weeks) - 1:
            w["complete"] = True
        else:
            d = date.fromisoformat(w["d"])
            w["complete"] = d >= last_trading_day_of_week(d)
    return weeks


def completed(weeks: list) -> list:
    return [w for w in weeks if w["complete"]]


def as_of(daily: list, i: int) -> list:
    """Complete weeks known at the close of daily bar i (point in time: the week of bar i counts only if bar i is its last
    trading day)."""
    return completed(aggregate(daily[:i + 1]))
