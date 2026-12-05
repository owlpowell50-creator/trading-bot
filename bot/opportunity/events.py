"""
events.py - scheduled market-wide events the risk gate checks against a setup's holding window.

Dates copied on 5 Dec 2026 from the official schedules:
  FOMC     https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (decision at 14:00 New York on the second day;
           the Fed calls every 2027 date tentative until the meeting before it)
  CPI      https://www.bls.gov/schedule/news_release/cpi.htm (08:30 New York)
  Jobs     https://www.bls.gov/schedule/news_release/empsit.htm (Employment Situation, 08:30 New York)
After the last listed date the calendar is reported as UNKNOWN, never assumed empty.
"""
from __future__ import annotations

RETRIEVED = "2026-12-05"
SOURCES = {"FOMC": "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm",
           "CPI": "https://www.bls.gov/schedule/news_release/cpi.htm",
           "Jobs report": "https://www.bls.gov/schedule/news_release/empsit.htm"}

FOMC_DECISIONS = ["2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09",
                  "2027-01-27", "2027-03-17", "2027-04-28", "2027-06-09", "2027-07-28", "2027-09-15", "2027-10-27", "2027-11-17"]
CPI = ["2026-11-10", "2026-12-10", "2027-01-13", "2027-02-11", "2027-03-10", "2027-04-13", "2027-05-12", "2027-06-10",
       "2027-07-14", "2027-08-11", "2027-09-14", "2027-10-14", "2027-11-10", "2027-12-10"]
JOBS = ["2026-11-06", "2026-12-04", "2027-01-08", "2027-02-05", "2027-03-05", "2027-04-02", "2027-05-07", "2027-06-04",
        "2027-07-02", "2027-08-06", "2027-09-03", "2027-10-08", "2027-11-05", "2027-12-03"]
KNOWN_UNTIL = "2027-11-17"          # the last date for which all three calendars are listed


def between(start: str, end: str) -> dict:
    """Scheduled events with start <= date <= end; 'complete' False when the window runs past the known calendar."""
    ev = [{"date": d, "event": "FOMC decision (14:00 New York)", "source": SOURCES["FOMC"]} for d in FOMC_DECISIONS if start <= d <= end]
    ev += [{"date": d, "event": "CPI release (08:30 New York)", "source": SOURCES["CPI"]} for d in CPI if start <= d <= end]
    ev += [{"date": d, "event": "Jobs report (08:30 New York)", "source": SOURCES["Jobs report"]} for d in JOBS if start <= d <= end]
    return {"events": sorted(ev, key=lambda x: x["date"]), "complete": end <= KNOWN_UNTIL, "retrieved": RETRIEVED}
