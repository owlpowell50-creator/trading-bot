"""synthetic.py - labelled SYNTHETIC daily series for the tests and the demonstration (never shown as a live analysis)."""
from __future__ import annotations

import math
import random

from ..opportunity import synthetic as SY


def _bars(closes, end="2026-12-04", seed=1, vol=4e6):
    rng = random.Random(seed)
    days = SY.sessions(end, len(closes))
    out, prev = [], closes[0]
    for d, c in zip(days, closes):
        o = prev * (1 + rng.gauss(0, 0.002))
        h = max(o, c) * (1 + abs(rng.gauss(0, 0.006)))
        l = min(o, c) * (1 - abs(rng.gauss(0, 0.006)))
        out.append({"d": d, "o": round(o, 2), "h": round(h, 2), "l": round(l, 2), "c": round(c, 2), "v": int(vol * (1 + 0.3 * rng.random()))})
        prev = c
    return out


def uptrend_with_pullback(n=700, seed=2):
    """A wavy uptrend (rising swing highs and lows), ending with a pullback that holds and turns up."""
    rng = random.Random(seed)
    c = []
    for t in range(n):
        base = 50 * math.exp(0.0012 * t)
        c.append(base * (1 + 0.04 * math.sin(t / 9.0)) * (1 + rng.gauss(0, 0.004)))
    return _bars(c, seed=seed)


def downtrend(n=700, seed=4):
    rng = random.Random(seed)
    c = [200 * math.exp(-0.0012 * t) * (1 + 0.04 * math.sin(t / 9.0)) * (1 + rng.gauss(0, 0.004)) for t in range(n)]
    return _bars(c, seed=seed)
