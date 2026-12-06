"""
bot/reality/execution.py - Financial Brain 58.0: the paper order state machine and execution simulator.

Pipeline: approved paper candidate -> independent risk gate -> paper order -> this simulator -> fill events ->
ledger (bot/reality/ledger.py) -> trade journal -> performance evaluation. There is no route to a broker here: the
only venues are SIMULATED and the bots' own ALPACA-PAPER accounts (and those are reached only by the bots' code).

Order states: CREATED -> RISK CHECKED -> ACCEPTED -> PENDING -> PARTIALLY FILLED -> FILLED, or CANCELLED / EXPIRED /
REJECTED. Every transition is kept in the order's history with its time and reason.

Realism levels (the level actually used is reported with every result):
  1  bar-based: fills at bar prices, no costs
  2  level 1 plus half-spread, slippage, regulatory fees and a participation cap (partial fills), as stated assumptions
  3  level 2 on intraday bars (5 minutes or shorter) inside the real session; asking for level 3 with daily bars
     gives level 2 and says so
  4  quote-aware: QuoteSimulator below, on SIP top-of-book quotes (NBBO) and trade prints for the order's window.
     The bar Simulator refuses level 4: bars cannot give it. There is no order-book DEPTH for US stocks in this system
     (Alpaca has none), so an order larger than the displayed NBBO size walks forward in time through later quotes;
     that walk is the one assumption and every fill says when it was used
Conservative rules that bars force on us:
  - an order fills only on bars that start at or after it was accepted (never inside the bar that produced the signal)
  - a limit order needs the price to trade THROUGH the limit; a bar that only touches it does not fill it
  - a stop that the market gaps through fills at the open, not at the stop
  - a stop-limit whose trigger and limit both fall inside one bar is not filled on that bar: bars do not show the order
  - when a bar reaches both the stop and the target of a bracket, the stop is assumed first and the fill is marked
    AMBIGUOUS
Nothing here invents an order book: spreads and slippage are labelled assumptions, not observations.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
PAPER_VENUES = ("SIMULATED", "ALPACA-PAPER")
STATES = ("CREATED", "RISK CHECKED", "ACCEPTED", "PENDING", "PARTIALLY FILLED", "FILLED", "CANCELLED", "EXPIRED", "REJECTED")
OPEN_STATES = ("PENDING", "PARTIALLY FILLED")
TYPES = ("market", "limit", "stop", "stop_limit")


class NotSupported(Exception):
    pass


DEFAULT_COSTS = {
    "half_spread_bps": 1.0,          # assumption for liquid US ETFs and large caps; no quote history to measure it
    "slippage_bps": 1.0,             # assumption: extra adverse move between decision and execution
    "impact_coef": 0.1,              # x bar volatility x sqrt(participation): a square-root impact assumption
    "participation_cap": 0.10,       # at most 10% of a bar's volume per fill (the rest stays pending)
    "commission_per_share": 0.0,     # the bots' broker charges no commission on US stocks and ETFs
    "sec_fee_rate": 27.80e-6,        # regulatory fee on sales, per dollar sold: an assumption to check against the
    "taf_per_share": 0.000166,       # broker's current fee schedule before relying on it
    "taf_cap": 8.30,
    "tick": 0.01,
}


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def session(day, early_closes=(), holidays=()) -> tuple[datetime, datetime] | None:
    """Regular session in UTC for a New York date: 09:30-16:00 (13:00 on early closes); None on weekends and holidays."""
    if day.weekday() >= 5 or day.isoformat() in holidays:
        return None
    close = time(13, 0) if day.isoformat() in early_closes else time(16, 0)
    return (datetime.combine(day, time(9, 30), NY).astimezone(timezone.utc),
            datetime.combine(day, close, NY).astimezone(timezone.utc))


class Simulator:
    def __init__(self, level: int = 2, costs: dict | None = None, venue: str = "SIMULATED", risk_gate=None, ledger=None,
                 early_closes=(), holidays=(), touch_fill: bool = False, strategy: str | None = None):
        if level >= 4:
            raise NotSupported("level 4 is quote-aware: bars cannot give it. Use QuoteSimulator with the order window's "
                               "SIP quotes and trades (bot/reality/level4.py fetches them in GitHub)")
        if venue not in PAPER_VENUES:
            raise PermissionError(f"venue {venue!r} refused: paper venues only ({', '.join(PAPER_VENUES)}); real-money routing does not exist here")
        self.level, self.venue = level, venue
        self.costs = {**DEFAULT_COSTS, **(costs or {})}
        self.risk_gate, self.ledger = risk_gate, ledger
        self.early_closes, self.holidays = set(early_closes), set(holidays)
        self.touch_fill = touch_fill
        self.strategy = strategy
        self.orders = {}
        self.by_client = {}
        self.events = []
        self.notes = []

    # ------------------------------------------------------------------------------------------------ orders
    def _move(self, o, state, at, why=""):
        o["state"] = state
        o["history"].append({"state": state, "at": at, "why": why})
        self.events.append({"order_id": o["order_id"], "state": state, "at": at, "why": why})

    def submit(self, spec: dict, at: str) -> dict:
        """spec: client_order_id, symbol, side (buy/sell), qty, type, limit, stop, tif (day/gtc/ioc), expires_at, venue."""
        cid = spec.get("client_order_id")
        if not cid:
            raise ValueError("an order needs a client_order_id: it is what makes a resubmission harmless")
        if cid in self.by_client:                         # a duplicate submission returns the original order
            o = self.orders[self.by_client[cid]]
            o.setdefault("duplicates", []).append(at)
            return o
        o = {"order_id": f"SIM-{cid}", "client_order_id": cid, "symbol": spec["symbol"],
             "side": spec.get("side"), "qty": float(spec.get("qty") or 0), "type": spec.get("type", "market"),
             "limit": spec.get("limit"), "stop": spec.get("stop"), "tif": spec.get("tif", "day"),
             "expires_at": spec.get("expires_at"), "venue": spec.get("venue", self.venue), "created_at": at,
             "filled_qty": 0.0, "avg_fill": None, "fills": [], "history": [], "triggered": False,
             "strategy": spec.get("strategy") or self.strategy, "level": self.level}
        self.orders[o["order_id"]] = o
        self.by_client[cid] = o["order_id"]
        self._move(o, "CREATED", at)
        why = self._invalid(o)
        if why:
            self._move(o, "REJECTED", at, why)
            return o
        ok, rwhy = (True, "no risk gate attached") if self.risk_gate is None else self.risk_gate(o)
        self._move(o, "RISK CHECKED", at, rwhy)
        if not ok:
            self._move(o, "REJECTED", at, f"risk gate: {rwhy}")
            return o
        if o["venue"] not in PAPER_VENUES:
            self._move(o, "REJECTED", at, f"venue {o['venue']} is not a paper venue")
            return o
        self._move(o, "ACCEPTED", at)
        if o["tif"] == "ioc" and not self._in_session(_ts(at)):
            self._move(o, "REJECTED", at, "immediate-or-cancel outside the regular session")
            return o
        self._move(o, "PENDING", at, "waiting for a bar that starts at or after acceptance")
        return o

    def _invalid(self, o) -> str | None:
        if o["side"] not in ("buy", "sell"):
            return f"side {o['side']!r}"
        if not o["qty"] > 0:
            return f"quantity {o['qty']}"
        if o["type"] not in TYPES:
            return f"order type {o['type']!r}"
        if o["type"] in ("limit", "stop_limit") and not (o["limit"] and float(o["limit"]) > 0):
            return "a limit order needs a positive limit price"
        if o["type"] in ("stop", "stop_limit") and not (o["stop"] and float(o["stop"]) > 0):
            return "a stop order needs a positive stop price"
        return None

    def cancel(self, order_id: str, at: str, why: str = "cancelled") -> dict:
        o = self.orders[order_id]
        if o["state"] in OPEN_STATES:
            self._move(o, "CANCELLED", at, f"{why}; {o['qty'] - o['filled_qty']:g} of {o['qty']:g} unfilled")
        return o

    def _in_session(self, dt: datetime) -> bool:
        s = session(dt.astimezone(NY).date(), self.early_closes, self.holidays)
        return bool(s and s[0] <= dt < s[1])

    # ------------------------------------------------------------------------------------------------ bars
    def on_bar(self, symbol: str, bar: dict) -> list[dict]:
        """bar: {t (start, UTC ISO), end, o, h, l, c, v}. Returns the fills it produced."""
        t0, t1 = _ts(bar["t"]), _ts(bar["end"])
        minutes = (t1 - t0).total_seconds() / 60
        level = self.level
        if level == 3 and minutes > 5:
            level = 2
            msg = f"level 3 asked for with {minutes:.0f}-minute bars: level 2 used"
            if msg not in self.notes:
                self.notes.append(msg)
        out = []
        for o in list(self.orders.values()):
            if o["symbol"] != symbol or o["state"] not in OPEN_STATES:
                continue
            acc = next(h["at"] for h in o["history"] if h["state"] == "ACCEPTED")
            if t0 < _ts(acc):
                continue                                   # never inside the bar the order was placed in
            if self._expired(o, t0):
                self._move(o, "EXPIRED", bar["t"], f"{o['tif']} order not filled before it expired")
                continue
            if minutes <= 60 * 8 and not self._in_session(t0):
                continue                                   # intraday bars outside the session do not fill
            f = self._try_fill(o, bar, level, minutes)
            if f:
                out.append(f)
        return out

    def _expired(self, o, t0: datetime) -> bool:
        if o.get("expires_at") and t0 >= _ts(o["expires_at"]):
            return True
        if o["tif"] == "day":
            created = _ts(o["created_at"])
            d = created.astimezone(NY).date()
            s = session(d, self.early_closes, self.holidays)
            if s is None or created >= s[1]:               # placed after the close: it is for the next session
                nd = d + timedelta(days=1)
                for _ in range(10):
                    s = session(nd, self.early_closes, self.holidays)
                    if s:
                        break
                    nd += timedelta(days=1)
            return bool(s) and t0 >= s[1]
        return False

    def _try_fill(self, o, bar, level, minutes) -> dict | None:
        O, H, L, C = (float(bar[k]) for k in ("o", "h", "l", "c"))
        side, typ = o["side"], o["type"]
        lim = float(o["limit"]) if o["limit"] is not None else None
        stp = float(o["stop"]) if o["stop"] is not None else None
        tick = self.costs["tick"]
        ref, why = None, ""
        if typ == "market":
            ref, why = O, "market order at the bar's open"
        elif typ == "limit":
            ref, why = self._limit(side, lim, O, H, L, tick)
        elif typ == "stop":
            if (side == "buy" and H >= stp) or (side == "sell" and L <= stp):
                gap = (side == "buy" and O >= stp) or (side == "sell" and O <= stp)
                ref = O if gap else stp
                why = "stop gapped through: filled at the open" if gap else "stop triggered: filled at the stop before costs"
        elif typ == "stop_limit":
            if not o["triggered"]:
                if (side == "buy" and H >= stp) or (side == "sell" and L <= stp):
                    o["triggered"] = True
                    gap = (side == "buy" and O >= stp) or (side == "sell" and O <= stp)
                    if gap and ((side == "buy" and O <= lim) or (side == "sell" and O >= lim)):
                        ref, why = O, "stop-limit gapped through its stop and the open was within the limit"
                    else:
                        o["history"].append({"state": o["state"], "at": bar["t"], "why": "triggered inside the bar; bars do not show "
                                             "whether the limit was reachable after the trigger: no fill on this bar"})
                        return None
            else:
                ref, why = self._limit(side, lim, O, H, L, tick)
        if ref is None:
            if why:
                o["history"].append({"state": o["state"], "at": bar["t"], "why": why})
            return None
        # ---- size: participation cap (level >= 2)
        remaining = o["qty"] - o["filled_qty"]
        qty = remaining
        if level >= 2 and bar.get("v") is not None:
            cap = self.costs["participation_cap"] * float(bar["v"])
            qty = min(remaining, math.floor(cap * 1e6) / 1e6) if cap > 0 else 0.0
            if qty <= 0:
                return None
        # ---- price: costs (level >= 2)
        px, cost = ref, {"half_spread": 0.0, "slippage": 0.0, "impact": 0.0}
        if level >= 2:
            sgn = 1 if side == "buy" else -1
            hs = ref * self.costs["half_spread_bps"] / 1e4
            sl = ref * self.costs["slippage_bps"] / 1e4
            part = qty / float(bar["v"]) if bar.get("v") else 0.0
            vol = (H - L) / ref / 2 if ref else 0.0
            im = ref * self.costs["impact_coef"] * vol * math.sqrt(part)
            if typ in ("limit",) or (typ == "stop_limit" and lim is not None):
                # a limit caps the price: costs can only make it worse up to the limit
                px = min(ref + hs + sl + im, lim) if side == "buy" else max(ref - hs - sl - im, lim)
            else:
                px = ref + sgn * (hs + sl + im)
            cost = {"half_spread": hs * qty, "slippage": sl * qty, "impact": im * qty}
        fee = qty * self.costs["commission_per_share"]
        if level >= 2 and side == "sell":
            fee += px * qty * self.costs["sec_fee_rate"] + min(qty * self.costs["taf_per_share"], self.costs["taf_cap"])
        n = len(o["fills"]) + 1
        fill = {"order_id": o["order_id"], "fill_id": f"{o['order_id']}-F{n}", "at": bar["t"], "symbol": o["symbol"],
                "side": side, "qty": qty, "price": px, "reference_price": ref, "fee": round(fee, 6), "costs": cost,
                "level": level, "why": why, "bar_minutes": minutes}
        o["fills"].append(fill)
        tot = o["filled_qty"] + qty
        o["avg_fill"] = ((o["avg_fill"] or 0) * o["filled_qty"] + px * qty) / tot
        o["filled_qty"] = tot
        self._move(o, "FILLED" if o["qty"] - tot <= 1e-9 else "PARTIALLY FILLED", bar["t"], why)
        if self.ledger is not None:
            self.ledger.record({"type": "FILL", "at": bar["t"], "symbol": o["symbol"], "side": side, "qty": qty, "price": px,
                                "fee": fill["fee"], "source_id": fill["fill_id"], "broker_fill_id": fill["fill_id"],
                                "meta": {"strategy": o.get("strategy"), "order_id": o["order_id"],
                                         "client_order_id": o["client_order_id"], "level": level, "costs": cost}},
                               source="bot/reality/execution.py")
        return fill

    def _limit(self, side, lim, O, H, L, tick):
        if side == "buy":
            if O <= lim:
                return O, "limit buy: the bar opened at or below the limit"
            if L <= lim - tick or (self.touch_fill and L <= lim):
                return lim, "limit buy: traded through the limit"
            if L <= lim:
                return None, "limit buy: the bar only touched the limit (not filled: a touch does not prove a fill)"
        else:
            if O >= lim:
                return O, "limit sell: the bar opened at or above the limit"
            if H >= lim + tick or (self.touch_fill and H >= lim):
                return lim, "limit sell: traded through the limit"
            if H >= lim:
                return None, "limit sell: the bar only touched the limit (not filled: a touch does not prove a fill)"
        return None, ""


def bracket_exit(side: str, stop: float, target: float, bar: dict) -> dict | None:
    """Exit of an open bracket on one bar. side = the position's side ('long'/'short'). Returns
    {'exit': price, 'reason': 'stop'|'target', 'ambiguous': bool} or None. When the bar reaches both and its open does
    not settle the order, the stop is assumed first (conservative) and the result is marked ambiguous."""
    O, H, L = float(bar["o"]), float(bar["h"]), float(bar["l"])
    if side == "long":
        hit_s, hit_t = L <= stop, H >= target
        if O <= stop:
            return {"exit": O, "reason": "stop", "ambiguous": False, "gap": True}
        if O >= target:
            return {"exit": O, "reason": "target", "ambiguous": False, "gap": True}
    else:
        hit_s, hit_t = H >= stop, L <= target
        if O >= stop:
            return {"exit": O, "reason": "stop", "ambiguous": False, "gap": True}
        if O <= target:
            return {"exit": O, "reason": "target", "ambiguous": False, "gap": True}
    if hit_s and hit_t:
        return {"exit": stop, "reason": "stop", "ambiguous": True, "gap": False}
    if hit_s:
        return {"exit": stop, "reason": "stop", "ambiguous": False, "gap": False}
    if hit_t:
        return {"exit": target, "reason": "target", "ambiguous": False, "gap": False}
    return None


def idealized(side: str, qty: float, signal_price: float) -> dict:
    """What a naive backtest assumes: the whole order at the signal price, no costs."""
    return {"side": side, "qty": qty, "price": signal_price, "fee": 0.0, "level": 0, "why": "idealized: signal price, no costs"}


# ==================================================================================================== level 4
LEVEL4_LABEL = "LEVEL 4 (quote-aware: SIP NBBO quotes + trade prints; no order-book depth)"
# Trade conditions that do not set the consolidated high/low/last price (CTS/UTP guidance as Alpaca summarises it):
# average price, cash, bunched, price variation, odd lot, official open/close, next day, prior reference price, seller,
# extended hours, out of sequence, contingent, derivatively priced, qualified contingent, corrected close. A stop is
# triggered only by a print that could set the last sale price. An assumption list, stated, to be checked.
EXCLUDED_CONDITIONS = frozenset({"B", "C", "G", "H", "I", "M", "N", "P", "Q", "R", "T", "U", "V", "W", "Z", "4", "7", "9"})
SIZE_IN_SHARES_FROM = "2025-11-03"   # SIP quote sizes are shares from this date (Reg NMS round-lot amendments); round lots before


def ts_ns(s) -> datetime:
    """RFC 3339 with nanoseconds -> aware datetime (microseconds kept)."""
    if isinstance(s, datetime):
        return s
    s = s.replace("Z", "+00:00")
    m = re.match(r"(.*T\d\d:\d\d:\d\d)(\.\d+)?(.*)", s)
    if m and m.group(2):
        s = m.group(1) + m.group(2)[:7] + m.group(3)
    return datetime.fromisoformat(s)


class QuoteSimulator:
    """Level 4 fills for one symbol over one window. quotes: [{t, bp, bs, ap, as}], trades: [{t, p, s, c}], each in
    time order. latency_ms: decision-to-venue delay (for the broker's own submit time, 0). Every result says which
    quote or print it used, so it can be checked by hand."""

    def __init__(self, quotes: list[dict], trades: list[dict] | None = None, latency_ms: float = 0.0, tick: float = 0.01,
                 touch_fill: bool = False, max_walk_ms: float = 2000.0, excluded=EXCLUDED_CONDITIONS):
        self.q = [dict(x, _t=ts_ns(x["t"])) for x in quotes if self._valid(x)]
        self.q.sort(key=lambda x: x["_t"])
        self.tr = [dict(x, _t=ts_ns(x["t"])) for x in (trades or [])]
        self.tr.sort(key=lambda x: x["_t"])
        self.qt = [x["_t"] for x in self.q]
        self.latency = timedelta(milliseconds=latency_ms)
        self.tick, self.touch_fill, self.max_walk = tick, touch_fill, timedelta(milliseconds=max_walk_ms)
        self.excluded = excluded
        self.dropped_quotes = len(quotes) - len(self.q)

    @staticmethod
    def _valid(x) -> bool:
        try:
            bp, ap = float(x.get("bp") or 0), float(x.get("ap") or 0)
        except (TypeError, ValueError):
            return False
        return bp > 0 and ap > 0 and ap >= bp                  # crossed or one-sided quotes cannot be traded against

    @staticmethod
    def shares(size, at: datetime) -> float:
        return float(size or 0) * (1 if at.date().isoformat() >= SIZE_IN_SHARES_FROM else 100)

    def eligible(self, tr: dict) -> bool:
        return not (set(tr.get("c") or []) & self.excluded)

    def nbbo_at(self, at: datetime) -> dict | None:
        import bisect
        i = bisect.bisect_right(self.qt, at) - 1
        return self.q[i] if i >= 0 else None

    def market(self, side: str, qty: float, at, why: str = "market order") -> dict:
        """Takes the displayed NBBO size at arrival; more than that walks forward through later quotes (at most
        max_walk_ms). Whatever is left after the walk fills at the last price used, flagged."""
        import bisect
        arr = ts_ns(at) + self.latency
        q0 = self.nbbo_at(arr)
        if q0 is None:
            return {"filled": False, "why": "no valid quote at or before arrival", "level": 4}
        i = bisect.bisect_right(self.qt, arr) - 1
        left, cost, used, last_px = float(qty), 0.0, [], None
        taken = {}                                        # price -> shares this order already took there
        end = arr + self.max_walk
        while left > 1e-9 and i < len(self.q) and self.q[i]["_t"] <= end:
            x = self.q[i]
            px = float(x["ap"]) if side == "buy" else float(x["bp"])
            sz = self.shares(x["as"] if side == "buy" else x["bs"], x["_t"])
            avail = max(0.0, sz - taken.get(px, 0.0))     # our own take depletes what is displayed at that price
            if avail > 0:
                take = min(left, avail)
                cost += take * px
                left -= take
                taken[px] = taken.get(px, 0.0) + take
                used.append({"t": x["_t"].isoformat(), "price": px, "size": sz, "took": take})
                last_px = px
            i += 1
        assumed = 0.0
        if left > 1e-9:
            assumed = left
            cost += left * (last_px if last_px is not None else (float(q0["ap"]) if side == "buy" else float(q0["bp"])))
        px = cost / float(qty)
        mid = (float(q0["ap"]) + float(q0["bp"])) / 2
        return {"filled": True, "price": px, "qty": float(qty), "at": used[0]["t"] if used else arr.isoformat(), "arrival": arr.isoformat(),
                "nbbo": {"bid": float(q0["bp"]), "ask": float(q0["ap"]), "bid_size": self.shares(q0["bs"], q0["_t"]),
                         "ask_size": self.shares(q0["as"], q0["_t"]), "quote_time": q0["_t"].isoformat()},
                "spread": float(q0["ap"]) - float(q0["bp"]), "vs_mid_bps": (px / mid - 1) * 1e4 * (1 if side == "buy" else -1),
                "quotes_walked": len(used), "beyond_displayed_size": assumed,
                "why": why + (f"; {assumed:g} shares beyond the displayed size in the walk window filled at the last price "
                              "(assumption: no depth data)" if assumed else ""), "level": 4, "label": LEVEL4_LABEL}

    def _through(self, side: str, kind: str, price: float, px: float, touch: bool) -> bool:
        """Does print/quote price px reach a resting order? kind 'limit': a buy limit needs px below it (a touch only
        with touch_fill); 'stop': a sell stop triggers at or below, a buy stop at or above."""
        if kind == "stop":
            return px <= price if side == "sell" else px >= price
        if side == "buy":
            return px < price or (touch and px == price)
        return px > price or (touch and px == price)

    def first_trigger(self, side: str, kind: str, price: float, start, end) -> dict | None:
        """The first eligible trade print (stop) or the first print/quote through the limit (limit) in (start, end]."""
        a, b = ts_ns(start), ts_ns(end)
        hit = None
        for x in self.tr:
            if x["_t"] <= a:
                continue
            if x["_t"] > b:
                break
            if not self.eligible(x):
                continue
            if self._through(side, kind, price, float(x["p"]), self.touch_fill):
                hit = {"t": x["_t"], "by": "trade print", "price": float(x["p"]), "size": float(x.get("s") or 0),
                       "conditions": x.get("c") or []}
                break
        if kind == "limit":                                   # a quote on the other side through a resting limit fills it too
            for x in self.q:
                if x["_t"] <= a:
                    continue
                if x["_t"] > b or (hit and x["_t"] >= hit["t"]):
                    break
                opp = float(x["ap"]) if side == "buy" else float(x["bp"])
                if self._through(side, "limit", price, opp, False):
                    hit = {"t": x["_t"], "by": "quote through the limit", "price": opp,
                           "size": self.shares(x["as"] if side == "buy" else x["bs"], x["_t"])}
                    break
        return hit

    def limit(self, side: str, qty: float, price: float, at, until) -> dict:
        """Marketable on arrival: takes the NBBO up to the limit. Otherwise rests and fills at the limit when a print
        or the opposite quote goes THROUGH it (a touch proves nothing about queue position)."""
        arr = ts_ns(at) + self.latency
        q0 = self.nbbo_at(arr)
        if q0 is not None:
            opp = float(q0["ap"]) if side == "buy" else float(q0["bp"])
            if (side == "buy" and opp <= price) or (side == "sell" and opp >= price):
                f = self.market(side, qty, at, "limit order marketable on arrival")
                if f.get("filled"):
                    f["price"] = min(f["price"], price) if side == "buy" else max(f["price"], price)
                return f
        hit = self.first_trigger(side, "limit", price, arr, until)
        if not hit:
            return {"filled": False, "why": "no print or quote went through the limit in the window", "level": 4}
        return {"filled": True, "price": price, "qty": float(qty), "at": hit["t"].isoformat(), "trigger": {**hit, "t": hit["t"].isoformat()},
                "why": f"resting limit filled at its price: {hit['by']} at {hit['price']}", "level": 4, "label": LEVEL4_LABEL}

    def stop(self, side: str, qty: float, price: float, at, until) -> dict:
        """Triggered by the first eligible print at or through the stop; then a market order (latency applies)."""
        arr = ts_ns(at) + self.latency
        hit = self.first_trigger(side, "stop", price, arr, until)
        if not hit:
            return {"filled": False, "why": "no eligible print reached the stop in the window", "level": 4}
        f = self.market(side, qty, hit["t"], f"stop triggered by a print at {hit['price']} ({','.join(hit['conditions']) or 'regular'})")
        f["trigger"] = {**hit, "t": hit["t"].isoformat()}
        f["gap_vs_stop"] = (f["price"] - price) if f.get("filled") else None
        return f

    def bracket(self, position_side: str, qty: float, stop: float, target: float | None, start, until) -> dict:
        """Exit of a bracket in event order: whichever of the stop's trigger and the target's fill comes first. Bars
        cannot tell which came first inside one bar; prints and quotes can."""
        side = "sell" if position_side == "long" else "buy"
        s = self.first_trigger(side, "stop", stop, start, until)
        t = self.first_trigger(side, "limit", target, start, until) if target else None
        if not s and not t:
            return {"exit": None, "why": "neither leg reached in the window", "level": 4}
        if s and (not t or s["t"] <= t["t"]):
            f = self.market(side, qty, s["t"], f"stop leg triggered by a print at {s['price']}")
            return {"exit": "stop", "fill": f, "trigger_at": s["t"].isoformat(), "other_leg_at": t["t"].isoformat() if t else None, "level": 4}
        return {"exit": "target", "fill": {"filled": True, "price": target, "qty": qty, "at": t["t"].isoformat(), "level": 4,
                                           "why": f"take-profit filled at its limit: {t['by']} at {t['price']}"},
                "trigger_at": t["t"].isoformat(), "other_leg_at": s["t"].isoformat() if s else None, "level": 4}
