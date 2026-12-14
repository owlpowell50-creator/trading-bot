"""Russell reconstitution run-up: small caps (IWM) in place of the S&P 500 (SPY) in the days before the annual
Russell reconstitution, SPY the rest of the year.

Source idea: index funds tracking the Russell 2000 must trade at the reconstitution close, and the preliminary lists
are public about five weeks before (Madhavan 2003, "The Russell reconstitution effect", Financial Analysts Journal
59(4); Chang, Hong & Liskovich 2015, "Regression discontinuity and the price effects of stock market indexing",
Review of Financial Studies 28(1)). Members joining the Russell 2000 rise into the reconstitution and give part of it
back afterwards. The ETF-level version asks whether the index as a whole outruns large caps in the run-up window.
Dates: tools/indexrebal/calendar.py (published ground rules; no price used to place them)."""
from __future__ import annotations

from tools.loop.strategies.base import apply_filters

from .. import calendar as CAL

ID = "russell_runup"
LIBRARY_ID = "IR-RUSSELL-RUNUP"
NAME = "Russell reconstitution run-up (IWM before recon day)"
HYPOTHESIS = ("Front-running of the Russell reconstitution lifts small caps (IWM) relative to large caps (SPY) in the "
              "trading days before the reconstitution close.")
UNIVERSE = ("SPY", "IWM")
PARAMS = {"days_before": 15}
GRID = {"days_before": [5, 10, 15, 20, 25]}
RULES = ("Hold SPY. At the close {days_before} trading days before the annual Russell reconstitution day (computed "
         "from the published rule: last Friday of June, the Friday before when that is the 29th or 30th, and the "
         "fourth Friday of June from 2023), switch SPY to IWM; at the reconstitution day's close switch back to SPY. "
         "Positions pass through the locked limits (at most 80% in one ETF, the rest in BIL).")


def targets(closes, days, p, filters=()):
    rec = set(CAL.russell_days(days))
    n = int(p["days_before"])
    start = {i - n for i in rec}
    out, inside = [], False
    for i in range(len(days)):
        if i in start:
            inside = True
        if i in rec:
            inside = False
        w = {"IWM": 1.0} if inside else {"SPY": 1.0}
        out.append(apply_filters(w, closes, days, i, filters))
    return out
