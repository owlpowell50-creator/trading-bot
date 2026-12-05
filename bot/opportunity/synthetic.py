"""synthetic.py - labelled SYNTHETIC market data for tests and the demonstration (never presented as a live scan)."""
from __future__ import annotations

import random
from datetime import date, datetime, timedelta


def sessions(end: str, n: int) -> list:
    d, out = date.fromisoformat(end), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= timedelta(days=1)
    return out[::-1]


def daily(symbols, end="2026-12-04", n=320, seed=7, drift=None):
    """{SYM: bars}: geometric random walks with a per-symbol drift; volumes large enough to pass liquidity checks."""
    rng = random.Random(seed)
    days = sessions(end, n)
    out = {}
    for j, s in enumerate(symbols):
        mu = (drift or {}).get(s, rng.uniform(-0.0006, 0.0012))
        sig = rng.uniform(0.012, 0.025)
        px = rng.uniform(40, 400)
        bars = []
        for d in days:
            o = px * (1 + rng.gauss(0, sig * 0.3))
            c = o * (1 + rng.gauss(mu, sig))
            h = max(o, c) * (1 + abs(rng.gauss(0, sig * 0.4)))
            l = min(o, c) * (1 - abs(rng.gauss(0, sig * 0.4)))
            bars.append({"d": d, "o": round(o, 2), "h": round(h, 2), "l": round(l, 2), "c": round(c, 2), "v": int(rng.uniform(2e6, 9e6))})
            px = c
        out[s] = bars
    return out


def assets(symbols):
    return {s: {"id": f"synthetic-{s.lower()}-0000", "symbol": s, "exchange": "NASDAQ", "status": "active", "tradable": True,
                "shortable": True, "easy_to_borrow": True, "class": "us_equity"} for s in symbols}


def intraday(day: str, start_px=100.0, breakout=True, seed=3):
    """One session of 5-minute bars ('hm', 'start', o/h/l/c/v) with an opening range and, optionally, a breakout at 09:55."""
    rng = random.Random(seed)
    bars, px = [], start_px
    t = datetime.fromisoformat(day + "T09:30:00")
    for k in range(78):
        o = px
        c = o * (1 + rng.gauss(0, 0.0015))
        if breakout and k == 5:
            c = o * 1.012
        h, l = max(o, c) * 1.0008, min(o, c) * 0.9992
        bars.append({"hm": t.strftime("%H:%M"), "start": t, "o": round(o, 2), "h": round(h, 2), "l": round(l, 2), "c": round(c, 2),
                     "v": int(rng.uniform(4e5, 1.2e6) * (3 if k < 6 else 1))})
        px = c
        t += timedelta(minutes=5)
    return bars
