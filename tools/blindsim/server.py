"""
server.py - the blind market the three simulated bots trade in (training on past prices only; never places an order).

It holds the real 2019-2024 prices in memory and lets each bot see only what has already happened: no dates, no names,
every price series rescaled by its own random factor, no rewind. Rules:
  - each bot starts with $150,000; no borrowed money (long + short positions together at most 100% of the account);
  - daily bots (long, theme): an order given after today's close fills at the NEXT day's close. Costs per side: funds
    2 bp, stocks 5 bp; short positions pay 0.5% a year;
  - day trader: an order fills at the OPEN of the next 5-minute bar, 1 bp (funds) or 2 bp (stocks) worse; a stop fills at
    the stop or at the bar's open if that is worse, plus the same slippage; everything is sold at the day's last bar;
  - the 10% rule: a close more than 10% below the value the account started that year with is death. A daily bot's
    holdings are then sold at the next close (the gap counts). A new life starts the next day with a fresh $150,000 and
    is measured against that until the year ends;
  - at most 21 trading days between written reviews.

    python -m tools.blindsim.server DATA.pkl STATE_DIR PORT
"""
from __future__ import annotations

import json
import pickle
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

START, LIMIT, REVIEW_EVERY = 150_000.0, 0.10, 21
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


class Refused(Exception):
    pass


class Account:
    """What every bot shares: lives, the yearly 10% rule, reviews and the log."""
    flat_at_close = False

    def __init__(self, name, data):
        self.name, self.M = name, data
        self.t = data["first"]                       # daily bots: index of the last finished day
        self.life, self.alive, self.over = 1, True, False
        self.cash, self.pos = START, {}              # pos: id -> units (negative = short)
        self.base, self.life_start = START, self.t
        self.since_review = 0
        self.curve, self.lives, self.reviews, self.trades, self.days_log = [], [], [], [], []
        self.costs = 0.0

    # ---- the yearly rule
    def year(self, t):
        return self.M["year"][t]

    def close_day(self, t, equity):
        """Record the close of day t; returns 'dead' when the 10% rule is broken."""
        self.curve.append([t, self.life, round(equity, 2)])
        self.since_review += 1
        dead = equity < self.base * (1 - LIMIT)
        if not dead and (t + 1 >= len(self.M["year"]) or self.year(t + 1) != self.year(t)):
            self.base = equity
        return dead

    def end_life(self, t, equity, why):
        self.alive = False
        self.lives.append(dict(life=self.life, first_day=self.life_start, last_day=t, year=self.year(t) + 1,
                               final=round(equity, 2), why=why, base=round(self.base, 2), lessons=None))

    def new_life(self):
        if self.alive or self.over:
            raise Refused("the current bot is still alive, or the market is over")
        self.life += 1
        self.alive, self.cash, self.pos, self.base = True, START, {}, START
        self.life_start, self.since_review = self.t, 0
        self.fresh()
        return self.status()

    def fresh(self):
        pass

    def need_active(self):
        if self.over:
            raise Refused("THE MARKET IS OVER: the last day has passed. Write your final lessons with lessons(text).")
        if not self.alive:
            raise Refused("YOU ARE DEAD: the account closed more than 10% below its value at the start of the year. "
                          "Write lessons(text) for the bot that comes after you.")
        if self.since_review >= REVIEW_EVERY:
            raise Refused("REVIEW DUE: 21 trading days since your last review. Look at your results, then call review(text).")

    def review(self, text):
        if len(text.strip()) < 250:
            raise Refused("a review needs at least 250 characters: what happened, why, what you learned, what you change")
        self.reviews.append(dict(day=self.t, life=self.life, text=text, at=time.time()))
        self.since_review = 0
        return {"ok": True}

    def lessons(self, text):
        if self.alive and not self.over:
            raise Refused("lessons() is for a dead bot or the end of the market; use review(text) now")
        if len(text.strip()) < 400:
            raise Refused("at least 400 characters, please: the next bot has only this")
        self.lives[-1]["lessons"] = text
        return {"ok": True}


class Daily(Account):
    """The long-term bot and the theme bot: daily closes, orders fill at the next close."""

    def __init__(self, name, data):
        super().__init__(name, data)
        self.pending, self.themes = None, {}

    def fresh(self):
        self.pending, self.themes = None, {}

    def px(self, t, i):
        return self.M["px"][i][t]

    def equity(self, t=None):
        t = self.t if t is None else t
        return self.cash + sum(u * self.px(t, i) for i, u in self.pos.items())

    def fee(self, i):
        return 0.0002 if self.M["assets"][i]["kind"] != "stock" else 0.0005

    def listed(self, i, t):
        a = self.M["assets"].get(i)
        return a is not None and a["from"] <= t <= a["to"]

    def assets(self):
        out = {}
        for i, a in self.M["assets"].items():
            if self.listed(i, self.t) and (self.name == "long" or a["kind"] == "stock" or a["label"] in
                                           ("Treasury bill fund", "broad stock fund (whole market)")):
                out[i] = {"kind": a["kind"], "label": a["label"], "sector": a["sector"]}
        return out

    def history(self, frm):
        frm = max(0, int(frm))
        ids = list(self.assets())
        return {"days": list(range(frm, self.t + 1)), "first_trading_day": self.M["first"],
                "weekday": [WEEKDAYS[self.M["wd"][d]] for d in range(frm, self.t + 1)],
                "px": {i: [None if v is None else round(v, 5) for v in self.M["px"][i][frm:self.t + 1]] for i in ids}}

    def target(self, weights, themes=None):
        self.need_active()
        if self.name == "theme":
            total = {}
            for nm, b in (themes or {}).items():
                w = b["stocks"]
                if len(w) < 4:
                    raise Refused(f"theme '{nm}' has {len(w)} stocks; a theme basket needs at least 4")
                g = sum(abs(x) for x in w.values())
                if g <= 0 or max(abs(x) for x in w.values()) / g > 0.4001:
                    raise Refused(f"theme '{nm}': no stock may be more than 40% of its basket")
                for i, x in w.items():
                    if self.M["assets"].get(i, {}).get("kind") != "stock":
                        raise Refused(f"theme '{nm}': {i} is not a stock")
                    total[i] = total.get(i, 0.0) + float(b["weight"]) * x / g
            for i, x in (weights or {}).items():
                if self.M["assets"].get(i, {}).get("label") != "Treasury bill fund":
                    raise Refused("outside its themes this bot may hold only cash or the Treasury bill fund")
                total[i] = total.get(i, 0.0) + float(x)
            self.themes = {n: {"weight": b["weight"], "why": b.get("why", ""), "stocks": b["stocks"]} for n, b in themes.items()}
            weights = total
        weights = {i: float(w) for i, w in weights.items() if abs(float(w)) > 1e-9}
        for i in weights:
            if not self.listed(i, self.t):
                raise Refused(f"{i} is not on the market today")
        g = sum(abs(w) for w in weights.values())
        if g > 1.0 + 1e-6:
            raise Refused(f"long + short positions add up to {g:.3f} of the account; the most is 1.0 (no borrowed money)")
        self.pending = weights
        return {"ok": True, "fills": "at the next day's close"}

    def trade_to(self, t, weights):
        eq = self.equity(t)
        for i in sorted(set(self.pos) | set(weights)):
            if i in weights and not self.listed(i, t):
                continue
            p = self.px(t, i)
            want, have = weights.get(i, 0.0) * eq / p, self.pos.get(i, 0.0)
            d = want - have
            if abs(d * p) < 1.0:
                continue
            c = abs(d * p) * self.fee(i)
            self.cash -= d * p + c
            self.costs += c
            self.trades.append([t, self.life, i, round(d * p, 2), round(c, 4)])
            if abs(want) < 1e-12:
                self.pos.pop(i, None)
            else:
                self.pos[i] = want

    def step(self, n=1):
        """Move forward up to n days. Stops early when something needs the bot."""
        events, done = [], 0
        for _ in range(int(n)):
            try:
                self.need_active()
            except Refused as e:
                if not done:
                    raise
                events.append(str(e))
                break
            if self.t + 1 >= len(self.M["year"]):
                break
            self.t += 1
            t = self.t
            done += 1
            for i, u in self.pos.items():
                if u < 0:
                    c = -u * self.px(t, i) * 0.005 / 252
                    self.cash -= c
                    self.costs += c
            for i in [i for i in self.pos if self.M["assets"][i]["to"] <= t]:       # leaves the list: paid out in cash
                p = self.px(t, i) * self.M["assets"][i]["payout"]
                self.cash += self.pos.pop(i) * p
                note = f"day {t}: {i} left the market list; your position was paid out in cash"
                if self.M["assets"][i]["payout"] < 0.5:
                    note += " at almost nothing (the company failed)"
                events.append(note)
            if self.pending is not None:
                self.trade_to(t, self.pending)
                self.pending = None
            eq = self.equity()
            if self.close_day(t, eq):
                if self.t + 1 < len(self.M["year"]):                                # sold at the next close
                    self.t += 1
                    self.trade_to(self.t, {})
                    self.curve.append([self.t, self.life, round(self.cash, 2)])
                self.end_life(self.t, self.cash, "10% rule")
                events.append(f"DEAD: the account closed day {t} at ${eq:,.0f}, more than 10% below ${self.base:,.0f}. "
                              f"Sold out the next day: ${self.cash:,.0f} left.")
                if self.t + 1 >= len(self.M["year"]):
                    self.over = True
                break
            if t + 1 >= len(self.M["year"]):
                self.over = True
                self.end_life(t, eq, "end of the market")
                events.append("THE MARKET IS OVER. You survived to the last day.")
                break
        return dict(self.status(), events=events)

    def status(self):
        eq = self.equity()
        t0 = next(k for k in range(self.t + 1) if self.year(k) == self.year(self.t))
        return {"day": self.t, "weekday": WEEKDAYS[self.M["wd"][self.t]], "year": self.year(self.t) + 1,
                "day_of_year": self.t - t0 + 1, "life": self.life, "alive": self.alive, "over": self.over,
                "equity": round(eq, 2), "year_start_value": round(self.base, 2),
                "death_line": round(self.base * (1 - LIMIT), 2),
                "room_before_death_pct": round((eq / (self.base * (1 - LIMIT)) - 1) * 100, 2),
                "cash_pct": round(self.cash / eq * 100, 2),
                "weights": {i: round(u * self.px(self.t, i) / eq, 4) for i, u in sorted(self.pos.items())},
                "order_waiting": self.pending is not None, "days_until_review": REVIEW_EVERY - self.since_review,
                "costs_paid_all_lives": round(self.costs, 2)}


class Day(Account):
    """The day trader: 5-minute bars, flat every night."""

    def __init__(self, name, data):
        super().__init__(name, data)
        self.d, self.b = data["first"], -1           # b = last finished bar of day d
        self.stops, self.takes = {}, {}
        self.fills_today = []

    def fresh(self):
        self.stops, self.takes, self.b = {}, {}, -1

    def slip(self, s):
        return 0.0001 if self.M["assets"][s]["kind"] == "fund" else 0.0002

    def bar(self, d, b):
        return {s: [self.M["bars"][s][d][b][k] for k in range(5)] for s in self.M["assets"]}

    def eq_at(self, d, b, k):
        return self.cash + sum(u * self.M["bars"][s][d][b][k] for s, u in self.pos.items())

    def fill(self, s, units, px, why):
        """Trade `units` (signed) at px made worse by the slippage."""
        p = px * (1 + self.slip(s) * (1 if units > 0 else -1))
        self.cash -= units * p
        c = abs(units) * abs(p - px)
        self.costs += c
        left = self.pos.get(s, 0.0) + units
        if abs(left * px) < 0.01:
            self.pos.pop(s, None)
            self.stops.pop(s, None)
            self.takes.pop(s, None)
        else:
            self.pos[s] = left
        row = [self.d, self.b, self.life, s, round(units * px, 2), round(p, 5), why]
        self.trades.append(row)
        self.fills_today.append({"bar": self.b, "stock": s, "dollars": row[4], "price": row[5], "why": why})

    def step(self, targets=None, stops=None, takes=None, skip_day=False):
        self.need_active()
        n = self.M["nbars"][self.d]
        if self.b == -1:
            self.fills_today = []
        first = len(self.fills_today)
        note = None
        while True:
            self.b += 1
            d, b = self.d, self.b
            if targets:
                eq = self.eq_at(d, b, 0)
                want = {s: u * self.M["bars"][s][d][b][0] / eq for s, u in self.pos.items()}
                for s, w in targets.items():
                    if s not in self.M["assets"]:
                        raise Refused(f"unknown stock {s}")
                    want[s] = float(w)
                g = sum(abs(w) for w in want.values())
                if g > 1.0:
                    want = {s: w / g for s, w in want.items()}
                    note = f"positions added up to {g:.2f} of the account and were scaled down to 1.0"
                for s, w in want.items():
                    if s in targets or g > 1.0:
                        px = self.M["bars"][s][d][b][0]
                        du = w * eq / px - self.pos.get(s, 0.0)
                        if abs(du * px) >= 1.0 or (w == 0 and s in self.pos):
                            self.fill(s, du, px, "order")
            targets = None
            for book, new in ((self.stops, stops), (self.takes, takes)):
                for s, p in (new or {}).items():
                    if p is None:
                        book.pop(s, None)
                    elif s in self.pos:
                        book[s] = float(p)
            stops = takes = None
            for s in list(self.pos):
                o, h, l, _, _ = self.M["bars"][s][d][b]
                u, st, tk = self.pos[s], self.stops.get(s), self.takes.get(s)
                if st is not None and (l <= st if u > 0 else h >= st):
                    self.fill(s, -u, min(o, st) if u > 0 else max(o, st), "stop")
                elif tk is not None and (h > tk if u > 0 else l < tk):
                    self.fill(s, -u, tk, "take profit")
            if b == n - 1:
                for s in list(self.pos):
                    self.fill(s, -self.pos[s], self.M["bars"][s][d][b][3], "end of day")
                break
            if not skip_day:
                break
        out = {"bar_index": b, "day": d, "bars": self.bar(d, b), "fills": self.fills_today[first:], "note": note}
        if b == n - 1:
            eq = self.cash
            self.stops, self.takes = {}, {}
            dead = self.close_day(d, eq)
            out["day_done"] = {"equity": round(eq, 2), "trades": len(self.fills_today)}
            if d + 1 >= len(self.M["nbars"]):
                self.over = True
            if dead:
                self.end_life(d, eq, "10% rule")
                out["event"] = f"DEAD: the account closed day {d} at ${eq:,.0f}, more than 10% below ${self.base:,.0f}."
            elif self.over:
                self.end_life(d, eq, "end of the market")
                out["event"] = "THE MARKET IS OVER. You survived to the last day."
            if not self.over:
                self.d, self.b = d + 1, -1
                self.t = self.d
        eq = self.eq_at(self.d, self.b, 3) if self.b >= 0 and not self.over else self.cash
        out["equity"] = round(eq, 2)
        out["positions"] = {s: round(u * self.M["bars"][s][self.d][self.b][3] / eq, 4) for s, u in self.pos.items()} if self.b >= 0 else {}
        return out

    def history(self, frm):
        """Finished days only, from day frm, at most 60 at a time."""
        frm = max(0, int(frm))
        to = min(self.d + (1 if self.over else 0), frm + 60)
        return {"first_trading_day": self.M["first"], "days": list(range(frm, to)), "more": to < self.d,
                "weekday": [WEEKDAYS[self.M["wd"][k]] for k in range(frm, to)], "nbars": self.M["nbars"][frm:to],
                "bars": {s: self.M["bars"][s][frm:to] for s in self.M["assets"]}}

    def assets(self):
        return {s: {"kind": a["kind"], "label": a["label"]} for s, a in self.M["assets"].items()}

    def status(self):
        d = min(self.d, len(self.M["nbars"]) - 1)
        eq = self.eq_at(d, self.b, 3) if self.b >= 0 and self.pos else self.cash
        t0 = next(k for k in range(d + 1) if self.year(k) == self.year(d))
        return {"day": d, "weekday": WEEKDAYS[self.M["wd"][d]], "next_bar": self.b + 1, "bars_today": self.M["nbars"][d],
                "year": self.year(d) + 1, "day_of_year": d - t0 + 1, "life": self.life, "alive": self.alive, "over": self.over,
                "equity": round(eq, 2), "year_start_value": round(self.base, 2), "death_line": round(self.base * (1 - LIMIT), 2),
                "room_before_death_pct": round((eq / (self.base * (1 - LIMIT)) - 1) * 100, 2),
                "days_until_review": REVIEW_EVERY - self.since_review, "costs_paid_all_lives": round(self.costs, 2)}


FIELDS = {"M"}


def save(acc, folder):
    st = {k: v for k, v in acc.__dict__.items() if k not in FIELDS}
    tmp = folder / f"{acc.name}.tmp"
    tmp.write_bytes(pickle.dumps(st))
    tmp.replace(folder / f"{acc.name}.pkl")


def make(data, folder):
    out = {}
    for name in ("long", "theme", "day"):
        acc = (Day if name == "day" else Daily)(name, data["day" if name == "day" else "daily"])
        f = folder / f"{name}.pkl"
        if f.exists():
            acc.__dict__.update(pickle.loads(f.read_bytes()))
        out[name] = acc
    return out


CALLS = {"status", "assets", "history", "target", "step", "review", "lessons"}


def serve(data_file, folder, port):
    folder.mkdir(parents=True, exist_ok=True)
    accounts = make(pickle.loads(Path(data_file).read_bytes()), folder)
    locks = {n: threading.Lock() for n in accounts}

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        disable_nagle_algorithm = True

        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            _, name, call = (self.path + "//").split("/")[:3]
            code, out = 200, None
            try:
                if name not in accounts or (call not in CALLS and call != "new_life"):
                    raise Refused("unknown call")
                acc = accounts[name]
                with locks[name]:
                    out = getattr(acc, call)(**body)
                    if call in ("review", "lessons", "new_life", "target") or (call == "step" and (name != "day" or acc.b == -1)):
                        save(acc, folder)
            except Refused as e:
                code, out = 409, {"refused": str(e)}
            except Exception as e:
                code, out = 400, {"refused": f"bad request: {type(e).__name__}: {e}"}
            raw = json.dumps(out).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    serve(sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]))
