"""market.py - your only door to the market. Everything it returns is in the past; there is no way back.

    from market import Market
    m = Market()
    m.status()                      where you are: day, year, equity, death line, room before death
    m.assets()                      {id: {kind, label, sector}} on the market today
    m.review("text")                your written review, needed at least every 21 trading days
    m.lessons("text")               only once dead, or when the market is over: advice for the next bot

LONG and THEME bots (daily closes)
    m.prices()                      DataFrame of closes, days x ids, up to and including today (about a year of past
                                    prices before your first day comes with it)
    m.weekdays()                    weekday of each day in prices()
    LONG:   m.target({"S012": 0.1, "F03": -0.05})        the whole portfolio you want; anything left out is sold
    THEME:  m.target({"name": {"weight": 0.3, "why": "...", "stocks": {"S012": 1, "S044": 1, "S101": 1, "S200": 1}}},
                     bills=0.2)     weight = share of the account, inside a basket the numbers are proportions
                                    (at least 4 stocks a basket, none above 40% of it; negative = short)
    m.step(n=1)                     next day(s). An order fills at the NEXT close. No order = holdings simply drift.

DAY bot (5-minute bars)
    m.bars()                        dict of arrays O,H,L,C,V [day, bar, stock] for all FINISHED days (NaN past a short
                                    day's end), plus "days", "weekday", "nbars", "ids"
    m.step(targets=None, stops=None, takes=None)          next 5-minute bar. targets {"ST03": 0.3} = share of the account
                                    (negative = short, 0 = close, left out = unchanged) filled at that bar's OPEN;
                                    stops/takes {"ST03": price}. Returns bar_index, day, bars {id: [O,H,L,C,V]}, fills,
                                    positions, equity, and day_done after the day's last bar (all sold there).
    m.skip_day()                    let the rest of today pass (open positions keep their stops, sold at the last bar)
"""
import http.client
import json
import os
import pickle

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


class Refused(Exception):
    pass


class Market:
    def __init__(self):
        cfg = json.load(open(os.path.join(HERE, "market.json")))
        self._bot, self._port = cfg["bot"], cfg["port"]
        self._c = http.client.HTTPConnection("127.0.0.1", self._port, timeout=600)

    def _call(self, name, **body):
        self._c.request("POST", f"/{self._bot}/{name}", json.dumps(body))
        r = self._c.getresponse()
        d = json.loads(r.read())
        if r.status != 200:
            raise Refused(d["refused"])
        return d

    def status(self):
        return self._call("status")

    def assets(self):
        return self._call("assets")

    def review(self, text):
        return self._call("review", text=text)

    def lessons(self, text):
        return self._call("lessons", text=text)

    def prices(self):
        import pandas as pd
        d = self._call("history", frm=0)
        self._wd = d["weekday"]
        return pd.DataFrame(d["px"], index=d["days"], dtype=float)

    def weekdays(self):
        self.prices()
        return self._wd

    def target(self, weights, bills=0.0):
        if self._bot == "theme":
            b = next(i for i, a in self.assets().items() if a["label"] == "Treasury bill fund")
            return self._call("target", weights={b: bills} if bills else {}, themes=weights)
        return self._call("target", weights=weights)

    def step(self, n=1, targets=None, stops=None, takes=None):
        if self._bot == "day":
            if isinstance(n, dict):
                targets = n
            return self._call("step", targets=targets, stops=stops, takes=takes)
        return self._call("step", n=n)

    def skip_day(self):
        return self._call("step", skip_day=True)

    def bars(self):
        f = os.path.join(HERE, ".bars.pkl")
        have = pickle.load(open(f, "rb")) if os.path.exists(f) else {"days": [], "weekday": [], "nbars": [], "a": None, "ids": None}
        while True:
            d = self._call("history", frm=len(have["days"]))
            if d["days"]:
                ids = sorted(d["bars"])
                a = np.full((5, len(d["days"]), 78, len(ids)), np.nan)
                for j, s in enumerate(ids):
                    for k, rows in enumerate(d["bars"][s]):
                        a[:, k, :len(rows), j] = np.array(rows, dtype=float).T
                have["a"] = a if have["a"] is None else np.concatenate([have["a"], a], axis=1)
                have["ids"] = ids
                for k in ("days", "weekday", "nbars"):
                    have[k] += d[k]
            if not d["more"]:
                break
        pickle.dump(have, open(f, "wb"))
        return dict(zip("OHLCV", have["a"]), days=have["days"], weekday=have["weekday"], nbars=have["nbars"], ids=have["ids"])
