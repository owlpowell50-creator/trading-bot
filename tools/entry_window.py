"""entry_window.py - what do the hours a day trade may open in change? (owner's question, 21 Dec 2026)

His father's advice: no trading in the first or the last hour. The day trader's opening-range rules are replayed with
different entry hours and nothing else changed. Exits, stops and targets always work until the 15:55 flatten.
Four versions, all given by the owner's question before any result was seen, none tuned:
  start  as today (09:45 New York, after the 15-minute range)   or  10:30 (9:30 Chicago)
  stop   no new trades from 15:00 (2 PM Chicago: today's rule)  or  no cut-off (until 15:50)
A 10:30 start works like the live bot does: a breakout before 10:30 is gone, not chased (signals older than 8 minutes
are ignored), so only a breakout confirmed from then on is traded. The rule was chosen on this same history, so the
last 30% shown separately is a robustness check, not an untouched test.

Run: python -m tools.entry_window   (GitHub Actions: bars come from the research jobs' cache; never trades)
"""
from __future__ import annotations

import gzip
import json
import random
import statistics as st
from datetime import datetime, timezone

from bot.data import ROOT
from tools import orb_research as O

OUT = ROOT / "state" / "entry_window.json"
FIRST_HOUR_END = "10:30"
VERSIONS = {"today's rules (open to 15:00)": ("09:45", "15:00"), "no cut-off (open to 15:50)": ("09:45", "15:50"),
            "10:30 start, no cut-off": ("10:30", "15:50"), "10:30 start and 15:00 cut-off": ("10:30", "15:00")}
MEASURED = 0.000317       # state/costs.json, 14 Dec 2026: 3.17 bp a round trip on 7 paper trades


def half_days() -> dict:
    """{day: close} for sessions that ended early (exchange calendar): later bars are after-hours trades and are dropped."""
    c = json.loads((ROOT / "state/reality/calendar.json").read_text())["sessions"]
    return {x["date"]: x["close"] for x in c if x["close"] < "16:00"}


def session_only(days: dict, half: dict) -> dict:
    return {d: [b for b in bars if b[0] < half[d]] if d in half else bars for d, bars in days.items()}


def orb_trades(cache) -> list:
    """Every trade of the live pair rule (SPY and QQQ confirm, 20-day trend, 3x target), entries up to 15:50."""
    ctx, out = O.features(cache), []
    for s, o in (("SPY", "QQQ"), ("QQQ", "SPY")):
        for d, bars in cache[s].items():
            f, other = ctx.get((s, d)), cache[o].get(d)
            t = O.confirmed_trade(bars, s, other, 3.0, last_entry="15:50") if f and other else None
            if t and (t["entry"] > f["sma20"]) == (t["side"] == 1):
                out.append({"date": d, "sym": s, "at": t["bar"], "r": t["r"], "per_bp": t["entry"] / t["risk"] / 1e4})
    return sorted(out, key=lambda t: (t["date"], t["at"], t["sym"]))


def net(t, cost) -> float:
    """R after `cost`, a function of the entry time giving basis points a round trip (the replay already took 2)."""
    return t["r"] - (cost(t["at"]) - O.COST * 1e4) * t["per_bp"]


COSTS = {"2 bp (the research's cost)": lambda at: 2.0, "3.17 bp (measured on paper)": lambda at: MEASURED * 1e4,
         "2 bp, double before 10:30": lambda at: 4.0 if at < FIRST_HOUR_END else 2.0}


def window(trades, a, b) -> list:
    return [t for t in trades if a <= t["at"] < b]


def summary(trades, cost, cut) -> dict:
    rs = [net(t, cost) for t in trades]
    return {"all": O.stats(rs), "2016-20": O.stats([net(t, cost) for t in trades if t["date"] < O.SPLIT]),
            "2021-now": O.stats([net(t, cost) for t in trades if t["date"] >= O.SPLIT]),
            "last 30%": O.stats([net(t, cost) for t in trades if t["date"] >= cut])}


def difference(a, b, cost, days, n=4000, seed=7) -> dict:
    """Total R of `b` minus `a`, with a 95% range from redrawing whole days."""
    d = dict.fromkeys(days, 0.0)
    for sign, tr in ((-1, a), (1, b)):
        for t in tr:
            d[t["date"]] += sign * net(t, cost)
    v = [round(x, 9) for x in d.values()]; rng = random.Random(seed)
    nz = [x for x in v if x]
    # days without a difference add nothing: redraw how many differing days fall in the sample, then the days
    p, N, tot = len(nz) / len(v), len(v), []
    for _ in range(n):
        k = min(N, max(0, round(rng.gauss(N * p, (N * p * (1 - p)) ** 0.5))))
        tot.append(sum(rng.choices(nz, k=k)) if nz and k else 0.0)
    tot.sort()
    sd = st.pstdev(v)
    return {"total_r": sum(v), "low": tot[int(0.025 * n)], "high": tot[int(0.975 * n)], "t": sum(v) / (sd * N ** 0.5) if sd else 0.0,
            "days_that_differ": len(nz)}


def by_hour(trades, cost) -> list:
    edges = ["09:45", "10:30", "11:30", "12:30", "13:30", "14:30", "15:00", "15:50"]
    return [dict(hours=f"{a}-{b}", **O.stats([net(t, cost) for t in window(trades, a, b)])) for a, b in zip(edges, edges[1:])]


def report(name, trades, days, versions, base) -> dict:
    cut = days[int(len(days) * 0.7)]
    out = {"strategy": name, "from": days[0], "to": days[-1], "days": len(days), "last_30_from": cut, "costs": {}}
    for cn, c in COSTS.items():
        sets = {v: window(trades, *w) for v, w in versions.items()}
        out["costs"][cn] = {"versions": {v: summary(t, c, cut) for v, t in sets.items()},
                            "against " + base: {v: difference(sets[base], t, c, days) for v, t in sets.items() if v != base}}
        if cn.startswith("2 bp (") and "10:30 start and 15:00 cut-off" in sets:
            out["cut_off_effect"] = difference(sets["no cut-off (open to 15:50)"], sets[base], c, days)
    out["by_hour"] = by_hour(trades, COSTS["2 bp (the research's cost)"])
    return out


def skill_trades(cache) -> tuple:
    """Every breakout of the skill pack's mechanical core (30 stocks, long only, stop at the range middle, 2R), entries
    up to 15:50. The three-a-day limit depends on the hours, so it is applied per version in skill_window."""
    out, days = [], set()
    for s, dd in cache.items():
        for d, bars in dd.items():
            days.add(d)
            fb = None
            if len(bars) < 20 or bars[0][0] != "09:30":
                continue
            rng = [b for b in bars if b[0] < "09:45"]
            hi, lo = max(b[2] for b in rng), min(b[3] for b in rng)
            fb = next((i for i, b in enumerate(bars) if b[0] >= "09:45" and b[4] > hi), None)
            if fb is None or fb + 1 >= len(bars) or bars[fb + 1][0] >= "15:50":
                continue
            e, mid = bars[fb + 1][1], (hi + lo) / 2
            per = e - mid
            if per <= 0.01:
                continue
            tgt, x = e + 2 * per, None
            for b in bars[fb + 1:]:
                if b[0] >= "15:55": x = b[1]; break  # noqa: E702
                if b[1] <= mid: x = b[1]; break  # noqa: E702
                if b[3] <= mid: x = mid; break  # noqa: E702
                if b[1] >= tgt: x = b[1]; break  # noqa: E702
                if b[2] >= tgt: x = tgt; break  # noqa: E702
            x = bars[-1][4] if x is None else x
            out.append({"date": d, "sym": s, "at": bars[fb + 1][0], "r": (x - e - O.COST * e) / per, "per_bp": e / per / 1e4})
    return sorted(out, key=lambda t: (t["date"], t["at"], t["sym"])), sorted(days)


def first_three(trades) -> list:
    n, out = {}, []
    for t in trades:
        if n.get(t["date"], 0) < 3:
            n[t["date"]] = n.get(t["date"], 0) + 1
            out.append(t)
    return out


def main() -> int:
    cache = json.loads(gzip.open(O.CACHE, "rt").read())
    half = half_days()
    cache = {s: session_only(v, half) for s, v in cache.items()}
    trades = orb_trades(cache)
    days = sorted(set(cache["SPY"]) & set(cache["QQQ"]))
    res = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           "orb": report("SPY/QQQ opening-range pair", trades, days, VERSIONS, "today's rules (open to 15:00)")}
    try:
        from tools import daytrade_kernels as K
        raw = K.load_cache()
        hm = [f"{(570 + 5 * k) // 60:02d}:{(570 + 5 * k) % 60:02d}" for k in range(K.NB)]
        bars = {}
        for s in K.STOCKS:
            ds, X = raw[s]
            bars[s] = session_only({str(d): [[hm[k], *map(float, row[:4])] for k, row in enumerate(X[i]) if row[3] == row[3]]
                                    for i, d in enumerate(ds)}, half)
        sk, sdays = skill_trades(bars)
        w = {"today's rules (09:50-10:45)": ("09:50", "10:46"), "10:30-10:45": ("10:30", "10:46"), "10:30-15:00": ("10:30", "15:00"),
             "09:50-15:00": ("09:50", "15:00")}
        c = COSTS["2 bp (the research's cost)"]; cut = sdays[int(len(sdays) * 0.7)]
        sets = {v: first_three(window(sk, *x)) for v, x in w.items()}
        res["skill"] = {"from": sdays[0], "to": sdays[-1], "last_30_from": cut, "versions": {v: summary(t, c, cut) for v, t in sets.items()},
                        "against today": {v: difference(sets["today's rules (09:50-10:45)"], t, c, sdays) for v, t in sets.items() if "today" not in v}}
    except Exception as e:  # noqa: BLE001
        res["skill"] = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
