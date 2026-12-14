"""US market hours (NYSE regular session) without a network call.

Used when no Alpaca paper key is configured (with a key the updater asks Alpaca's /v2/clock instead, and this is the
fallback when that call fails). Holidays and 1 pm early closes are NYSE's published 2026-2027 calendar; outside those
years only weekends are known, which the status says (calendar_known = False)."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
CT = ZoneInfo("America/Chicago")

HOLIDAYS = {
    # 2026
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03",
    "2026-09-07", "2026-11-26", "2026-12-25",
    # 2027
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05",
    "2027-09-06", "2027-11-25", "2027-12-24",
}
EARLY_CLOSE = {"2026-11-27", "2026-12-24", "2027-11-26"}
KNOWN_YEARS = {2026, 2027}
OPEN, CLOSE, EARLY = time(9, 30), time(16, 0), time(13, 0)


def session(d: date):
    """(open, close) as aware datetimes in New York for a trading day, or None when the market is shut all day."""
    if d.weekday() >= 5 or d.isoformat() in HOLIDAYS:
        return None
    close = EARLY if d.isoformat() in EARLY_CLOSE else CLOSE
    return datetime.combine(d, OPEN, ET), datetime.combine(d, close, ET)


def clock(now: datetime) -> dict:
    """{'open': bool, 'next_change': aware datetime, 'calendar_known': bool} for an aware `now`."""
    t = now.astimezone(ET)
    s = session(t.date())
    if s and s[0] <= t < s[1]:
        return {"open": True, "next_change": s[1], "calendar_known": t.year in KNOWN_YEARS}
    d = t.date()
    if s and t < s[0]:
        return {"open": False, "next_change": s[0], "calendar_known": t.year in KNOWN_YEARS}
    for _ in range(14):
        d += timedelta(days=1)
        s = session(d)
        if s:
            return {"open": False, "next_change": s[0], "calendar_known": t.year in KNOWN_YEARS}
    return {"open": False, "next_change": None, "calendar_known": False}
