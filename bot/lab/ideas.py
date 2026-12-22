"""The ideas the lab tries. Pure functions: what was known at that moment in, candidates out. Nothing here trades.

A candidate is {symbol, side, score, why}; `why` is the sentence the owner reads. Stop, target and size are the same for
every idea (plan()), so the only thing that differs between two ideas is which stock they pick, which way and when.
"""
from __future__ import annotations

import math
import random

from . import EXITS, MAX_NOTIONAL

NAMES = {"gap-fade": "Bet against the opening gap", "gap-go": "Follow the opening gap", "range-break": "Follow a break of the opening range",
         "leader": "Follow the strongest mover against the market", "snapback": "Bet on a stretched price coming back",
         "late-trend": "Follow the day's big move into the close", "late-fade": "Bet against the day's big move into the close",
         "coin-flip": "Coin flip (the yardstick)",
         "dip-buy": "Buy yesterday's hardest fall", "momentum": "Buy the month's strongest"}
MORNING = ("gap-fade", "gap-go", "range-break", "leader", "snapback", "coin-flip")
AFTERNOON = ("late-trend", "late-fade", "coin-flip")
SWING = ("dip-buy", "momentum", "coin-flip")
CONTROL = "coin-flip"
MAX_GAP = 0.25                     # a bigger "gap" is a split or a data fault, not a price


def daily_stats(bars: list, n: int = 20) -> dict | None:
    """From completed daily bars, oldest first: last close, usual daily range as a share of price, 20-day average."""
    if len(bars) < n + 1:
        return None
    tr = [max(b["h"], a["c"]) - min(b["l"], a["c"]) for a, b in zip(bars[-n - 1:], bars[-n:])]
    c = bars[-1]["c"]
    if c <= 0 or not sum(tr):
        return None
    return {"prev": c, "atr": sum(tr) / n / c, "sma": sum(b["c"] for b in bars[-n:]) / n, "back": bars[-n - 1]["c"], "prev2": bars[-2]["c"]}


def look(bars: list, d: dict) -> dict | None:
    """One stock today, from its completed 5-minute bars and its daily figures. None when something is missing."""
    if not bars or not d or bars[0]["hm"] != "09:30" or len(bars) < 6:
        return None
    vol = sum(b.get("v") or 0 for b in bars)
    vwap = sum((b["h"] + b["l"] + b["c"]) / 3 * (b.get("v") or 0) for b in bars) / vol if vol else sum(b["c"] for b in bars) / len(bars)
    o, last = bars[0]["o"], bars[-1]["c"]
    if min(o, last) <= 0 or abs(o / d["prev"] - 1) > MAX_GAP:
        return None
    rng = [b for b in bars if b["hm"] < "09:45"]
    return {"open": o, "last": last, "bar": bars[-1]["hm"], "vwap": vwap, "gap": o / d["prev"] - 1, "day": last / d["prev"] - 1, "since": last / o - 1,
            "hi": max(b["h"] for b in rng), "lo": min(b["l"] for b in rng), "bars": bars, **d}


def candidates(idea: str, looks: dict, spy: dict, day: str, session: str) -> list:
    """Best first. `looks` = {symbol: look()} without SPY; `spy` = look() of SPY."""
    out = []

    def add(s, up, score, why):
        out.append({"symbol": s, "side": "buy" if up else "sell", "score": score, "why": why})

    if idea == CONTROL:
        rnd = random.Random(f"{day}-{session}")             # the same day always gives the same flip: it can be checked
        for s in rnd.sample(sorted(looks), len(looks)):
            up = rnd.random() < 0.5
            add(s, up, 0, f"No reason, on purpose: a random pick of {s} and a coin flip for {'up' if up else 'down'}")
        return out
    for s, x in sorted(looks.items()):
        a, p = x["atr"], lambda v: f"{abs(v):.1%}"  # noqa: E731
        if idea == "gap-fade" and abs(x["gap"]) >= 0.4 * a and x["gap"] * x["day"] > 0 and abs(x["day"]) >= 0.5 * abs(x["gap"]):
            add(s, x["gap"] < 0, abs(x["gap"]) / a, f"{s} opened {p(x['gap'])} {'above' if x['gap'] > 0 else 'below'} yesterday's close and most of "
                "that gap is still open. The idea: it gives part of it back today")
        elif idea == "gap-go" and abs(x["gap"]) >= 0.4 * a and (x["last"] > x["hi"] if x["gap"] > 0 else x["last"] < x["lo"]):
            add(s, x["gap"] > 0, abs(x["gap"]) / a, f"{s} opened {p(x['gap'])} {'higher' if x['gap'] > 0 else 'lower'} and has kept going past its first "
                "15 minutes. The idea: news that strong takes all day to be priced")
        elif idea == "range-break":
            out_ = [b["hm"] for b in x["bars"] if b["hm"] >= "09:45" and not x["lo"] <= b["c"] <= x["hi"]]
            if out_ and out_[0] >= x["bars"][-2]["hm"] and not x["lo"] <= x["last"] <= x["hi"]:             # the first break, just now
                up = x["last"] > x["hi"]
                add(s, up, abs(x["last"] - (x["hi"] if up else x["lo"])) / x["last"] / a, f"{s} just closed {'above' if up else 'below'} its first 15 "
                    "minutes' range for the first time today. The idea: a first break keeps going")
        elif idea == "leader":
            rel = x["since"] - spy["since"]
            add(s, rel > 0, abs(rel) / a, f"{s} is {p(rel)} {'ahead of' if rel > 0 else 'behind'} the market since the open, the biggest difference of the "
                "stocks watched. The idea: today's strength or weakness lasts")
        elif idea == "snapback":
            d = x["last"] / x["vwap"] - 1
            add(s, d < 0, abs(d) / a, f"{s} is {p(d)} {'above' if d > 0 else 'below'} the average price paid today, the most stretched of the stocks watched. "
                "The idea: it comes back towards that average")
        elif idea in ("late-trend", "late-fade"):
            up = (x["day"] > 0) == (idea == "late-trend")
            add(s, up, abs(x["day"]) / a, f"{s} is {'up' if x['day'] > 0 else 'down'} {p(x['day'])} today, a big day for it. The idea: "
                + ("the move carries on into the close" if idea == "late-trend" else "some of it is given back before the close"))
    return sorted(out, key=lambda c: (-c["score"], c["symbol"]))


def swing_candidates(idea: str, daily: dict, day: str) -> list:
    """Long only. `daily` = {symbol: daily_stats()}."""
    if idea == CONTROL:
        rnd = random.Random(f"{day}-swing")
        return [{"symbol": s, "side": "buy", "score": 0, "why": f"No reason, on purpose: a random pick of {s}"} for s in rnd.sample(sorted(daily), len(daily))]
    out = []
    for s, d in sorted(daily.items()):
        if idea == "dip-buy" and d["prev"] < d["prev2"]:
            f = 1 - d["prev"] / d["prev2"]
            out.append({"symbol": s, "side": "buy", "score": f / d["atr"], "why": f"{s} fell {f:.1%} yesterday, the hardest fall for its usual size among the "
                        "basket names. The idea: part of it comes back within three days"})
        elif idea == "momentum" and d["prev"] > d["back"]:
            g = d["prev"] / d["back"] - 1
            out.append({"symbol": s, "side": "buy", "score": g / d["atr"], "why": f"{s} rose {g:.0%} in 20 sessions, the biggest climb for its usual size among the basket names. "
                        "The idea: it carries on for three more days"})
    return sorted(out, key=lambda c: (-c["score"], c["symbol"]))


def tags(side: str, x: dict, spy: dict) -> dict:
    """The conditions a trade was made in: the only things lessons may be drawn about."""
    up = side == "buy"
    return {"side": "buying" if up else "shorting",
            "market": "when the market is above its 20-day average" if spy["prev"] > spy["sma"] else "when the market is below its 20-day average",
            "today": "with the market's move that day" if (spy["day"] > 0) == up else "against the market's move that day",
            "stock": "with the stock's own 20-day trend" if (x["last"] > x["sma"]) == up else "against the stock's own 20-day trend"}


def plan(c: dict, x: dict, risk_usd: float, exit_: str = "normal") -> dict | None:
    """Stop, target and whole-share size; the same rule for every idea."""
    stop_atr, target_x = EXITS[exit_]
    ref, per = x["last"], stop_atr * x["atr"] * x["last"]
    sg = 1 if c["side"] == "buy" else -1
    stop, target = round(ref - sg * per, 2), round(ref + sg * target_x * per, 2)
    per = abs(ref - stop)
    if per < 0.02 or stop <= 0:
        return None
    qty = min(math.floor(risk_usd / per), math.floor(MAX_NOTIONAL / ref))
    if qty < 1:
        return None
    return {**c, "qty": qty, "ref": ref, "stop": stop, "target": target, "risk": round(per * qty, 2), "bar": x["bar"], "atr": round(x["atr"], 5), "exit_rule": exit_}


def what_if(side: str, px: float, atr: float, after: list, cost: float = 0.0002) -> dict:
    """{exit rule: result in R} of one entry at `px`, had it ended by each rule, on the bars that followed it that day.
    A stop is counted before a target inside one bar; `cost` is charged on each side."""
    out, sg = {}, 1 if side == "buy" else -1
    for name, (stop_atr, target_x) in EXITS.items():
        per = stop_atr * atr * px
        stop, target, end = px - sg * per, px + sg * target_x * per, after[-1]["c"]
        for b in after:
            bad, good = (b["l"], b["h"]) if sg > 0 else (b["h"], b["l"])
            if (bad - stop) * sg <= 0:
                end = stop if (b["o"] - stop) * sg > 0 else b["o"]
                break
            if (good - target) * sg >= 0:
                end = target
                break
        out[name] = round(((end - px) * sg - 2 * cost * px) / per, 3)
    return out
