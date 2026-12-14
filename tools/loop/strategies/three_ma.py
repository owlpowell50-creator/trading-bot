"""Three moving averages on SPY: invested only while the short, medium and long averages line up (KS 151 3.13)."""
from __future__ import annotations

from .base import apply_filters, cap_gross, sma

ID = "three_ma"
LIBRARY_ID = "KS2018-3.13-3MA"
UNIVERSE = ("SPY",)
PARAMS = {"short": 10, "pair": 1}
PAIRS = {0: (50, 150), 1: (50, 200), 2: (100, 200), 3: (100, 250)}
GRID = {"short": [5, 10, 20], "pair": [0, 1, 2, 3]}
RULES = ("Every day at the close: hold SPY while its {short}-day average is above the medium average and the medium "
         "is above the long one (pair 0: 50/150, 1: 50/200, 2: 100/200, 3: 100/250 days); otherwise cash (BIL). "
         "Weights change only when the alignment changes.")


def targets(closes, days, p, filters=()):
    m, l = PAIRS[int(p["pair"])]
    a, b, c = sma(closes["SPY"], int(p["short"])), sma(closes["SPY"], m), sma(closes["SPY"], l)
    held, out = None, []
    for i in range(len(days)):
        if None in (a[i], b[i], c[i]):
            out.append(None)
            continue
        now = a[i] > b[i] > c[i]
        if now == held:
            out.append(None)
            continue
        held = now
        out.append(cap_gross(apply_filters({"SPY": 1.0} if now else {}, closes, days, i, filters)))
    return out
