"""Month-end pension rebalancing: step out of stocks into Treasuries in the last days of a month in which stocks
have beaten bonds (balanced funds must sell stocks and buy bonds to get back to their target mix).

Source: C. R. Harvey, M. Mazzoleni, A. Melone (2025), "The unintended consequences of rebalancing", NBER working paper
w33554: when stocks are overweight after a strong month, rebalancing sells stocks and equity returns are lower by
about 17 bp the next day. Coded from that description; the paper's exact signal (weights of the threshold and
calendar rebalancers) was not reproduced."""
from __future__ import annotations

from tools.loop.strategies.base import apply_filters

from .. import calendar as CAL

ID = "month_end_flows"
LIBRARY_ID = "IR-MONTH-END-FLOWS"
NAME = "Month-end pension rebalancing (stocks vs bonds)"
HYPOTHESIS = ("When stocks have beaten bonds over the month, balanced funds sell stocks and buy bonds near month-end, "
              "so stocks lag Treasuries over the last days of the month.")
UNIVERSE = ("SPY", "IEF")
PARAMS = {"days_left": 3, "gap": 0.02}
GRID = {"days_left": [1, 2, 3, 5], "gap": [0.0, 0.02, 0.04]}
RULES = ("Hold SPY. At the close {days_left} trading days before the month's last trading day, compare SPY's and "
         "IEF's total returns since the previous month's last close. If SPY is ahead by more than {gap}, switch SPY "
         "to IEF; switch back to SPY at the close of the month's last trading day. Otherwise stay in SPY. Positions "
         "pass through the locked limits (at most 80% in one ETF, the rest in BIL).")


def targets(closes, days, p, filters=()):
    me = CAL.month_end_flags(days)
    ends = [i for i, f in enumerate(me) if f]
    k, gap = int(p["days_left"]), float(p["gap"])
    switch = {}
    prev_end = None
    for e in ends:
        s = e - k
        if prev_end is not None and s > prev_end:
            a, b = closes["SPY"], closes["IEF"]
            if None not in (a[prev_end], a[s], b[prev_end], b[s]):
                if (a[s] / a[prev_end]) - (b[s] / b[prev_end]) > gap:
                    switch[s] = e
        prev_end = e
    out, until = [], None
    for i in range(len(days)):
        if i in switch:
            until = switch[i]
        if until is not None and i >= until:
            until = None
        w = {"IEF": 1.0} if until is not None else {"SPY": 1.0}
        out.append(apply_filters(w, closes, days, i, filters))
    return out
