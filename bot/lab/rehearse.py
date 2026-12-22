"""A dress rehearsal of the day book on real past prices. It reads market data only: GetOnly refuses everything but GET on
the data host, so no account is read and no order can exist. Fills are simulated: in at the next bar's open, a stop is
hit before a target inside one bar, and COST is charged on each side.

What it is for: does the machine trade on most days, does it learn, and what do its lessons do. It is not evidence that
an idea works, and nothing it learns is carried into the real records (the ideas were written down before it first ran).
"""
from __future__ import annotations

import json
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

from . import MAX_ENTRIES
from . import day as D
from . import ideas as I
from . import learn as LN

COST = 0.0002                       # 2 basis points a side


class GetOnly:
    def __init__(self, key, secret):
        from ..daytrade_live import Alpaca
        self._a = Alpaca(key, secret)

    def call(self, method, path, body=None, data=False):
        if method != "GET" or not data or body is not None:
            raise PermissionError("the rehearsal only reads market prices")
        return self._a.call("GET", path, data=True)


def simulate(p: dict, bars: list, i: int) -> dict | None:
    """Trade plan p, decided when bars[i] had closed, on that stock's own bars of the day."""
    after = [b for b in bars[i + 1:] if b["hm"] < "15:55"]
    if not after:
        return None
    sg, per = 1 if p["side"] == "buy" else -1, abs(p["ref"] - p["stop"])
    px = after[0]["o"] * (1 + sg * COST)
    how, out, at, best = "close", after[-1]["c"], after[-1]["hm"], 0.0
    for b in after:
        bad, good = (b["l"], b["h"]) if sg > 0 else (b["h"], b["l"])
        if (bad - p["stop"]) * sg <= 0:
            how, out, at = "stop", p["stop"] if (b["o"] - p["stop"]) * sg > 0 else b["o"], b["hm"]
            break
        best = max(best, (good - px) * sg / per)
        if (good - p["target"]) * sg >= 0:
            how, out, at = "target", p["target"], b["hm"]
            break
    pnl = (out * (1 - sg * COST) - px) * p["qty"] * sg
    o = {"entry": round(px, 4), "exit": round(out, 4), "exit_hm": at, "how": how, "what_if": I.what_if(p["side"], px, p["atr"], after), "pnl": round(pnl, 2), "r": round(pnl / p["risk"], 3), "best_r": round(best, 2)}
    return o


def replay(sessions: list, bars: dict, daily: dict, logs: dict, log=print) -> dict:
    """sessions = [date str]; bars[day][symbol] = that day's 5-minute bars with "hm"; daily[symbol] = daily bars, oldest first."""
    per_day, eq = {}, 0.0
    for d in sessions:
        ds = {s: x for s, x in ((s, I.daily_stats([b for b in bs if b["t"][:10] < d])) for s, bs in daily.items()) if x}
        lessons = {k: v for k, v in LN.in_force(logs["lessons"]).items() if v["book"] == "day"}
        past, taken, sent, results = LN.closed(logs["day"]), set(), 0, []
        for session, (a, z) in (("morning", D.MORNING), ("afternoon", D.AFTERNOON)):
            tried = {}
            for m in range(int(a[:2]) * 60 + int(a[3:]), int(z[:2]) * 60 + int(z[3:]), 5):
                hm = f"{(m - 5) // 60:02d}:{(m - 5) % 60:02d}"                                        # the newest finished bar
                cut = {s: [b for b in bs if b["hm"] <= hm] for s, bs in bars[d].items()}
                looks = {s: x for s, x in ((s, I.look(bs, ds.get(s))) for s, bs in cut.items() if bs and bs[-1]["hm"] == hm) if x}
                spy = looks.pop("SPY", None)
                if not spy:
                    continue
                plans, passed = D.choose(d, session, looks, spy, taken, tried, past, lessons, MAX_ENTRIES - sent)
                for x in passed:
                    tried[x["idea"]] = tried.get(x["idea"], 0) + 1
                for p in plans:
                    o = simulate(p, bars[d][p["symbol"]], len(cut[p["symbol"]]) - 1)
                    tried[p["idea"]] = tried.get(p["idea"], 0) + 1
                    if not o:
                        continue
                    taken.add(p["symbol"])
                    sent += 1
                    results.append((p, o))
        for p, o in results:
            rid = f"LD-{d}-{p['idea']}-{p['symbol']}"
            e = {**{k: p[k] for k in ("idea", "symbol", "side", "qty", "ref", "stop", "target", "risk", "tags", "size", "lessons", "atr", "exit_rule", "session", "bar", "why")}, "expect": p["expect"], "date": d}
            logs["day"].append("entry", rid, e, "rehearsal")
            logs["day"].append("outcome", f"{rid}~OUT", {**o, "text": D.outcome_text(e, o)}, "rehearsal", ref=rid)
        eq += sum(o["pnl"] for _, o in results)
        per_day[d] = {"trades": len(results), "pnl": round(sum(o["pnl"] for _, o in results), 2), "total": round(eq, 2)}
        for r in LN.update("day", LN.closed(logs["day"]), d, logs["lessons"]):
            log(f"{d}: lesson {r['kind']}: {r['data']['text']}")
    return per_day


def summary(per_day: dict, logs: dict) -> dict:
    ts = LN.closed(logs["day"])
    n = [x["trades"] for x in per_day.values()]
    worst = min((x["pnl"] for x in per_day.values()), default=0)
    ideas = {i: LN.stats([t["r"] for t in ts if t["idea"] == i]) for i in dict.fromkeys(I.MORNING + I.AFTERNOON)}
    ls = logs["lessons"].load()
    from . import EXITS
    w = [t["what_if"] for t in ts]
    return {"what_if": {n: round(sum(x[n] for x in w) / len(w), 3) for n in EXITS} if w else {}, "sessions": len(per_day), "days_with_trades": sum(1 for x in n if x), "trades": len(ts), "trades_a_day": round(sum(n) / max(1, len(n)), 1), "most_in_a_day": max(n, default=0),
            "pnl": round(sum(t["pnl"] for t in ts), 2), "worst_day": worst, "ideas": ideas, "learned": sum(1 for r in ls if r["kind"] == "learned"),
            "dropped": sum(1 for r in ls if r["kind"] == "dropped"),
            "ways": {h: sum(1 for t in ts if t["how"] == h) for h in ("target", "stop", "close")}}


def fetch(api, sessions: int) -> tuple:
    from ..daytrade_live import NY, at
    from ..skill_trader import WATCH, fetch_bars
    today = datetime.now(NY).date()
    syms = ["SPY", "QQQ"] + [s for s in WATCH if s not in ("SPY", "QQQ")]
    start = today - timedelta(days=int(sessions * 1.5) + 50)
    daily, token = {}, None
    import urllib.parse
    while True:
        q = {"symbols": ",".join(syms), "timeframe": "1Day", "feed": "sip", "adjustment": "raw", "limit": 10000, "start": start.isoformat(),
             "end": (today - timedelta(days=1)).isoformat()}
        if token:
            q["page_token"] = token
        r = api.call("GET", "/v2/stocks/bars?" + urllib.parse.urlencode(q), data=True)
        for s, bs in (r.get("bars") or {}).items():
            daily.setdefault(s, []).extend(bs)
        token = r.get("next_page_token")
        if not token:
            break
    days = sorted({b["t"][:10] for b in daily["SPY"]})[-sessions:]
    bars = {d: {} for d in days}
    for i in range(0, len(syms), 8):
        got = fetch_bars(api, syms[i:i + 8], at(date.fromisoformat(days[0]), "09:30"), at(date.fromisoformat(days[-1]), "16:00"), "sip")
        for s, bs in got.items():
            for b in bs:
                t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
                d, hm = t.date().isoformat(), t.strftime("%H:%M")
                if d in bars and "09:30" <= hm < "16:00":
                    bars[d].setdefault(s, []).append(dict(b, hm=hm))
    full = [d for d in days if len(bars[d].get("SPY", [])) >= 70]                # half days are sat out, as the day trader does
    return full, bars, daily


def orb_days(days: list, bars: dict, daily: dict) -> int:
    """On how many of these days the SPY/QQQ rule had a trade, had it been running from the open."""
    from ..daytrade_live import plan_pair
    n = 0
    for d in days:
        sma = {s: sum(b["c"] for b in [x for x in daily[s] if x["t"][:10] < d][-20:]) / 20 for s in ("SPY", "QQQ")}
        two = {s: bars[d].get(s, []) for s in ("SPY", "QQQ")}
        hit = False
        for k in range(4, min(66, *(len(v) for v in two.values()))):
            for s in two:
                p = plan_pair({x: v[:k] for x, v in two.items()}, s, 100_000.0, None, sma)
                hit = hit or bool(p and "qty" in p)
        n += hit
    return n


def main(argv) -> int:
    import os
    from ..learn.core import Log
    k = int(argv[0]) if argv else 120
    api = GetOnly(os.environ.get("APCA_DT_KEY_ID"), os.environ.get("APCA_DT_SECRET_KEY"))
    days, bars, daily = fetch(api, k)
    with tempfile.TemporaryDirectory() as t:
        logs = {n: Log(Path(t) / f"{n}.jsonl") for n in ("day", "swing", "lessons")}
        per = replay(days, bars, daily, logs)
        s = summary(per, logs)
        print("SUMMARY " + json.dumps(s))
        print(f"SPY/QQQ rule: a trade on {orb_days(days, bars, daily)} of {len(days)} days")
        for i, v in s["ideas"].items():
            print(f"  {i:12s} {v['n']:4d} trades, {v['wins']:4d} won, average {v['avg']:+.3f}R")
        for x in LN.closed(logs["day"])[-6:]:
            print(f"EXAMPLE {x['date']} {x['side']} {x['symbol']}: {x['why']} | expected: {x['expect']['text']} | happened: {x['text']}")
    return 0
