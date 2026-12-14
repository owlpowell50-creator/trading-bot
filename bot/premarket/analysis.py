"""Pure functions: trend across timeframes, sector moves and a flow proxy, breadth, support and resistance.

All inputs are daily bars dated before the briefing day (nothing from today's session), so nothing looks ahead.
Rules are fixed here, written once, and never fitted to returns:
  trend over N days  up if the N-day return is above half a typical N-day move (0.5 x daily vol x sqrt N) AND the close
                     is above its N-day average; down for the mirror image; sideways otherwise. N = 20, 50, 200.
  levels             swing highs and lows (a bar's high or low is the extreme of the 3 bars each side) over the last
                     120 sessions, merged when closer than 0.5 x ATR(14); strength = how many swings formed the level.
"""
from __future__ import annotations

import math
from statistics import mean, pstdev

TIMEFRAMES = {"short": 20, "medium": 50, "long": 200}
ARROW = {"up": "▲ up", "down": "▼ down", "sideways": "▶ sideways", None: "NO DATA"}


def _closes(bars):
    return [b["c"] for b in bars if b.get("c") is not None]


def daily_vol(closes, n=60):
    r = [math.log(closes[i] / closes[i - 1]) for i in range(max(1, len(closes) - n), len(closes)) if closes[i - 1] > 0]
    return pstdev(r) if len(r) >= 10 else None


def trend(closes, n):
    """'up' | 'down' | 'sideways' | None (not enough history), with the numbers behind it."""
    if len(closes) < n + 1:
        return {"label": None, "why": f"needs {n + 1} closes, has {len(closes)}"}
    ret = closes[-1] / closes[-1 - n] - 1
    vol = daily_vol(closes)
    if vol is None:
        return {"label": None, "why": "not enough returns for a volatility"}
    thr = 0.5 * vol * math.sqrt(n)
    sma = mean(closes[-n:])
    above = closes[-1] > sma
    if ret > thr and above:
        lab = "up"
    elif ret < -thr and not above:
        lab = "down"
    else:
        lab = "sideways"
    return {"label": lab, "ret": round(ret, 4), "band": round(thr, 4), "sma": round(sma, 4), "above_sma": above}


def trends(bars):
    c = _closes(bars)
    return {k: trend(c, n) for k, n in TIMEFRAMES.items()}


def pct(a, b):
    return None if a is None or b in (None, 0) else a / b - 1


def change(closes, n):
    return None if len(closes) < n + 1 else round(closes[-1] / closes[-1 - n] - 1, 4)


def flow_proxy(bars, short=5, base=50):
    """Price-and-volume proxy for money moving in or out of an ETF (NOT fund-flow data): over the last `short` sessions,
    the sum of (sign of the day's move x that day's dollar volume), divided by the average daily dollar volume of the
    last `base` sessions. +5 = every one of 5 days up on average volume; above 0 = up days carried more volume."""
    if len(bars) < base + 1 or any(b.get("v") is None for b in bars[-base:]):
        return None
    dv = [b["c"] * b["v"] for b in bars[-base:]]
    avg = mean(dv)
    if avg <= 0:
        return None
    s = 0.0
    for i in range(len(bars) - short, len(bars)):
        d = bars[i]["c"] - bars[i - 1]["c"]
        s += (1 if d > 0 else -1 if d < 0 else 0) * bars[i]["c"] * bars[i]["v"]
    return round(s / avg, 2)


def volume_ratio(bars, short=5, base=50):
    if len(bars) < base or any(b.get("v") is None for b in bars[-base:]):
        return None
    b = mean(x["v"] for x in bars[-base:])
    return None if b <= 0 else round(mean(x["v"] for x in bars[-short:]) / b, 2)


def sectors(bars_by: dict, names: dict, bench="SPY"):
    """Sector ETF table ranked by 20-day return relative to the benchmark."""
    bc = _closes(bars_by.get(bench, []))
    rows = []
    for s, name in names.items():
        c = _closes(bars_by.get(s, []))
        if len(c) < 21:
            rows.append({"symbol": s, "name": name, "d1": None, "d5": None, "d20": None, "rel20": None,
                         "flow": None, "vol_ratio": None, "trend": None})
            continue
        d20 = change(c, 20)
        b20 = change(bc, 20)
        rows.append({"symbol": s, "name": name, "d1": change(c, 1), "d5": change(c, 5), "d20": d20,
                     "rel20": None if b20 is None else round(d20 - b20, 4), "flow": flow_proxy(bars_by[s]),
                     "vol_ratio": volume_ratio(bars_by[s]), "trend": trend(c, 20)["label"]})
    rows.sort(key=lambda r: (r["rel20"] is None, -(r["rel20"] or 0)))
    return rows


def breadth(bars_by: dict, symbols):
    """Share of the basket above its 20/50/200-day averages, advancers vs decliners on the last session, 52-week highs
    and lows, and equal-weight vs cap-weight S&P 500 (RSP vs SPY) over 20 days. Scope: the briefing's basket."""
    above = {20: [0, 0], 50: [0, 0], 200: [0, 0]}
    adv = dec = hi = lo = n = 0
    for s in symbols:
        c = _closes(bars_by.get(s, []))
        if len(c) < 2:
            continue
        n += 1
        adv += c[-1] > c[-2]
        dec += c[-1] < c[-2]
        for k in above:
            if len(c) >= k:
                above[k][1] += 1
                above[k][0] += c[-1] > mean(c[-k:])
        if len(c) >= 252:
            w = c[-252:]
            hi += c[-1] >= max(w)
            lo += c[-1] <= min(w)
    rsp, spy = _closes(bars_by.get("RSP", [])), _closes(bars_by.get("SPY", []))
    r20 = None if change(rsp, 20) is None or change(spy, 20) is None else round(change(rsp, 20) - change(spy, 20), 4)
    out = {"basket": n, "advancers": adv, "decliners": dec, "new_52w_highs": hi, "new_52w_lows": lo,
           "rsp_minus_spy_20d": r20}
    for k, (a, t) in above.items():
        out[f"above_{k}d"] = None if not t else round(a / t, 3)
    out["read"] = breadth_read(out)
    return out


def breadth_read(b):
    a50 = b.get("above_50d")
    if a50 is None:
        return "NO DATA"
    if a50 >= 0.65:
        s = "broad: most of the basket is above its 50-day average"
    elif a50 <= 0.35:
        s = "weak: most of the basket is below its 50-day average"
    else:
        s = "mixed: the basket is split around its 50-day averages"
    r = b.get("rsp_minus_spy_20d")
    if r is not None:
        s += "; equal-weight S&P " + ("leading" if r > 0.005 else "lagging" if r < -0.005 else "level with") + " cap-weight over 20 days"
    return s


# ------------------------------------------------------------------------------------------------ levels
def atr(bars, n=14):
    if len(bars) < n + 1:
        return None
    tr = [max(bars[i]["h"] - bars[i]["l"], abs(bars[i]["h"] - bars[i - 1]["c"]), abs(bars[i]["l"] - bars[i - 1]["c"]))
          for i in range(len(bars) - n, len(bars))]
    return mean(tr)


def swings(bars, k=3, lookback=120):
    b = bars[-lookback:]
    hs, ls = [], []
    for i in range(k, len(b) - k):
        win = b[i - k:i + k + 1]
        if b[i]["h"] >= max(x["h"] for x in win):
            hs.append((b[i]["date"], b[i]["h"]))
        if b[i]["l"] <= min(x["l"] for x in win):
            ls.append((b[i]["date"], b[i]["l"]))
    return hs, ls


def cluster(points, tol):
    """Merge prices within tol of a zone's lowest price: [{price, touches, last}] (price = average of the merged swings)."""
    out = []
    for d, p in sorted(points, key=lambda x: x[1]):
        if out and p - out[-1]["_lo"] <= tol:          # complete linkage: a zone is never wider than tol
            g = out[-1]
            g["_ps"].append(p); g["last"] = max(g["last"], d)
        else:
            out.append({"_ps": [p], "_lo": p, "last": d})
    return [{"price": round(mean(g["_ps"]), 2), "touches": len(g["_ps"]), "last": g["last"]} for g in out]


def levels(bars, n_each=2):
    """Nearest swing resistance above and support below the last close, plus reference levels."""
    if len(bars) < 30:
        return None
    last = bars[-1]
    a = atr(bars) or 0.0
    hs, ls = swings(bars)
    zones = cluster(hs + ls, 0.5 * a) if a else []
    c = last["c"]
    res = sorted([z for z in zones if z["price"] > c], key=lambda z: z["price"])[:n_each]
    sup = sorted([z for z in zones if z["price"] < c], key=lambda z: -z["price"])[:n_each]
    cl = _closes(bars)
    yr = bars[-252:]
    return {"close": round(c, 2), "date": last["date"], "atr14": round(a, 2) if a else None,
            "resistance": res, "support": sup,
            "prior_high": round(last["h"], 2), "prior_low": round(last["l"], 2),
            "high_20d": round(max(b["h"] for b in bars[-20:]), 2), "low_20d": round(min(b["l"] for b in bars[-20:]), 2),
            "high_52w": round(max(b["h"] for b in yr), 2), "low_52w": round(min(b["l"] for b in yr), 2),
            "sma50": round(mean(cl[-50:]), 2) if len(cl) >= 50 else None,
            "sma200": round(mean(cl[-200:]), 2) if len(cl) >= 200 else None}


def watch_levels(lv):
    """The two prices to watch: nearest resistance above and nearest support below (swing level, else 20-day range)."""
    if not lv:
        return None
    up = lv["resistance"][0]["price"] if lv["resistance"] else lv["high_20d"]
    dn = lv["support"][0]["price"] if lv["support"] else lv["low_20d"]
    c = lv["close"]
    return {"above": up, "above_pct": round(up / c - 1, 4), "below": dn, "below_pct": round(dn / c - 1, 4),
            "above_kind": "swing resistance" if lv["resistance"] else "20-day high",
            "below_kind": "swing support" if lv["support"] else "20-day low"}
