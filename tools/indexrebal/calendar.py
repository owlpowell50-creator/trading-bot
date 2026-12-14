"""Scheduled index events, from the published rules (no price is used to place them). Standard library.

Russell US indexes, annual reconstitution (FTSE Russell, "Russell US equity indexes: history of ground rule updates"):
  - to 2006: after the close of the last Friday of June
  - 2007 to 2022: last Friday of June, or the Friday before when that Friday is the 29th or 30th (the 2007 entry of
    the rule history also names the 28th, but the 2013 reconstitution was completed on Friday 28 June 2013 (Russell
    press release of that day), so the 29th/30th wording restated in 2017 is used for every year)
  - from 2023: the fourth Friday of June
  - from December 2026 a second, semi-annual reconstitution (11 Dec 2026); after LAST_USABLE, so never tested here
  Rank day: 31 May to 2016, then the last business day of May / April (2023 on); preliminary lists about five weeks
  before the reconstitution.
S&P 500 quarterly rebalance: changes take effect before the open on the Monday after the third Friday of March, June,
  September and December, so index funds trade in the closing auction of that third Friday (S&P U.S. Indices
  Methodology, "Index maintenance").
If a computed date is not a trading day, the trading day before it is used.
"""
from __future__ import annotations

from bisect import bisect_right
from datetime import date, timedelta
from typing import List, Optional


def fridays(year: int, month: int) -> List[date]:
    d = date(year, month, 1)
    d += timedelta(days=(4 - d.weekday()) % 7)
    out = []
    while d.month == month:
        out.append(d)
        d += timedelta(days=7)
    return out


def russell_recon(year: int) -> date:
    fr = fridays(year, 6)
    last = fr[-1]
    if year >= 2023:
        return fr[3]
    if 2007 <= year <= 2022 and last.day >= 29:
        return fr[-2]
    return last


def sp_quarterly(year: int, month: int) -> date:
    """The third Friday of a quarter-end month (the funds' trade day for the quarterly rebalance)."""
    if month not in (3, 6, 9, 12):
        raise ValueError("quarterly rebalances are in March, June, September and December")
    return fridays(year, month)[2]


def on_or_before(days: List[str], d: date) -> Optional[int]:
    """Index of the last trading day on or before d (None if d is before the calendar)."""
    i = bisect_right(days, d.isoformat()) - 1
    return i if i >= 0 else None


def first_on_or_after(days: List[str], d: str) -> Optional[int]:
    from bisect import bisect_left
    i = bisect_left(days, d)
    return i if i < len(days) else None


def russell_days(days: List[str]) -> List[int]:
    """Indexes (into `days`) of every annual Russell reconstitution day inside the calendar."""
    out = []
    for y in range(int(days[0][:4]), int(days[-1][:4]) + 1):
        i = on_or_before(days, russell_recon(y))
        if i is not None and days[i] >= days[0] and days[i][:4] == str(y):
            out.append(i)
    return out


def quarterly_days(days: List[str]) -> List[int]:
    out = []
    for y in range(int(days[0][:4]), int(days[-1][:4]) + 1):
        for m in (3, 6, 9, 12):
            i = on_or_before(days, sp_quarterly(y, m))
            if i is not None and days[i][:7] == f"{y}-{m:02d}":
                out.append(i)
    return out


def is_quarterly_friday(d: str) -> bool:
    """True when d is the third Friday of March, June, September or December (the quarterly trade day)."""
    y, m = int(d[:4]), int(d[5:7])
    return m in (3, 6, 9, 12) and sp_quarterly(y, m).isoformat() == d


def is_quarterly_effective(effective: str, days: List[str]) -> bool:
    """True when an S&P change's effective date is the first trading day after a quarterly rebalance's third Friday
    (so it was part of the scheduled quarterly rebalance, not an ad hoc change)."""
    y, m = int(effective[:4]), int(effective[5:7])
    cands = []
    for yy, mm in ((y, m), (y, m - 1) if m > 1 else (y - 1, 12)):
        if mm in (3, 6, 9, 12):
            cands.append(sp_quarterly(yy, mm))
    for f in cands:
        i = on_or_before(days, f)
        if i is not None and i + 1 < len(days) and days[i + 1] == effective:
            return True
    return False


def month_end_flags(days: List[str]) -> List[bool]:
    return [i + 1 < len(days) and days[i + 1][:7] != d[:7] for i, d in enumerate(days)]
