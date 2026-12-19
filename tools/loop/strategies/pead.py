"""Post-earnings-announcement drift on S&P 500 stocks: buy after a large positive earnings surprise and hold for
weeks (Bernard & Thomas 1989). Long only."""
from __future__ import annotations

from .. import data as D, sec
from .base import apply_filters, cap_gross

ID = "pead"
LIBRARY_ID = "BT1989-PEAD"
UNIVERSE = D.stocks()
PARAMS = {"sue_min": 2.0, "hold_days": 60}
GRID = {"sue_min": [1.0, 2.0, 3.0], "hold_days": [20, 40, 60]}
MAX_SLOTS = 40
RULES = ("Every day at the close: a stock in the S&P 500 whose quarterly report was filed on an EARLIER day (from the "
         "SEC's filing date) with a standardised unexpected earnings (diluted EPS minus EPS four quarters before, over "
         "the standard deviation of the previous 4-8 such changes) of at least {sue_min} is bought, and held for "
         "{hold_days} trading days. Each holding gets 1/40 of the account (at most 40 at once; the rest is cash, BIL). "
         "Deviation from the source: long only, S&P 500 only, filing date instead of the announcement date (the 10-Q "
         "often follows the press release by days, so this enters later than the paper).")


def targets(closes, days, p, filters=()):
    k = float(p["sue_min"])
    hold = int(p["hold_days"])
    events: dict = {}
    for t in UNIVERSE:
        for filed, s in sec.surprises(t):
            if s >= k:
                events.setdefault(filed, []).append(t)
    keys = sorted(events)
    live: dict = {}
    out, j = [], 0
    for i in range(len(days)):
        d = days[i]
        changed = False
        for t in [t for t, n in live.items() if n <= 0]:
            del live[t]
            changed = True
        for t in live:
            live[t] -= 1
        while j < len(keys) and keys[j] < d:          # filed before today: known at today's close
            fresh = i > 0 and keys[j] >= days[i - 1]  # filed since the last session: older news is not traded
            for t in events[keys[j]] if fresh else ():
                if t not in live and len(live) < MAX_SLOTS and closes.get(t) is not None and closes[t][i] is not None \
                        and D.member(t, d):
                    live[t] = hold
                    changed = True
            j += 1
        if not changed:
            out.append(None)
            continue
        w = {t: 1.0 / MAX_SLOTS for t in live}
        out.append(cap_gross(apply_filters(w, closes, days, i, filters)))
    return out
