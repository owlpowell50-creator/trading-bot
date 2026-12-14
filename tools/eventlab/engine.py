"""The event-driven backtester. Research only: there is no broker, no order route and no account here; every fill is
simulated. Standard library only.

    from tools.eventlab import engine as E
    res = E.run(MyStrategy(), bars, cost=E.CostModel(), cash=100_000)

One loop pops events in time order (events.py): MARKET (a bar's open or close becomes known) -> FILL (orders that
were waiting for that price) -> DECISION (the strategy runs: on_open or on_close, and sees only a guarded View) ->
SIGNAL / ORDER (what it decided; orders pass the risk check and wait for a LATER price). So a decision can never use a
price that was not yet known, and an order can never fill at a price printed before it was sent: the engine checks
both and raises if either is ever broken.

Strategy protocol (all optional): on_start(ctx), on_open(ctx), on_close(ctx), on_end(ctx). ctx is a Context:
ctx.data (the View), ctx.submit(...), ctx.cancel(id), ctx.target_weights({...}), ctx.signal(name, value),
ctx.position(sym), ctx.positions(), ctx.cash, ctx.equity(), ctx.open_orders().

Risk limits. limits="accounts" (default) applies the paper accounts' locked limits from bot.risk_lock (long only, the
per-asset cap, no leverage) to every order: an order that would break one is REJECTED, never resized. limits="research"
allows shorts and gross exposure up to max_gross (default 2.0) for research on hedged trades such as merger arbitrage;
its result says account_compliant: False whenever a short or leverage was used, because the accounts cannot hold it.
The kill switch's daily-loss and drawdown limits are measured on every run and reported (halt_on_limits=True also
stops the strategy at the first breach and sells everything at the next open, as the bots' kill switch would).

Corporate actions: actions=[{"date", "symbol", "cash": per share, "into": symbol, "ratio": shares per share}] turn a
holding into cash and/or another stock at that day's open (a completed merger), so a delisted position does not sit at
its last price. A held symbol whose prices stop without an action is reported under stale_positions.
"""
from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional

from bot import risk_lock as _RL

from .costs import CostModel
from .data import Bars, View, check_side
from .events import (CLOSE_TIME, DECISION, FILL, MARKET, MOC_CUTOFF, OPEN_TIME, ORDER, ORDER_TYPES, SIGNAL, EventQueue,
                     Fill, LookAheadError, Order, ts)

__all__ = ["run", "Context", "CostModel", "LookAheadError", "EngineError", "evidence_inputs"]


class EngineError(Exception):
    """An internal rule of the engine was broken (a fill before its order, a price not yet known). Never caught."""


def _vol20(closes: List[float]) -> Optional[float]:
    if len(closes) < 21:
        return None
    r = [closes[i] / closes[i - 1] - 1 for i in range(len(closes) - 20, len(closes))]
    m = sum(r) / len(r)
    return math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1))


class Context:
    def __init__(self, eng: "_Engine"):
        self._e = eng
        self.data: View = eng.view

    # --- portfolio, read only -------------------------------------------------------------------------------------
    @property
    def cash(self) -> float:
        return self._e.cash

    def position(self, sym: str) -> float:
        return self._e.pos.get(sym, 0.0)

    def positions(self) -> Dict[str, float]:
        return {s: q for s, q in self._e.pos.items() if abs(q) > 1e-12}

    def equity(self) -> float:
        """Cash plus holdings at the latest prices known now."""
        return self._e.equity_now()

    def open_orders(self) -> List[Order]:
        return [o for o in self._e.book if o.status in ("ACCEPTED", "PARTIAL")]

    # --- decisions ------------------------------------------------------------------------------------------------
    def signal(self, name: str, value) -> None:
        self._e.q.push(self._e.q.clock, SIGNAL, {"name": name, "value": value})

    def submit(self, symbol: str, qty: float, type: str = "MOO", limit: Optional[float] = None,
               stop: Optional[float] = None, tif: str = "DAY", tag: str = "") -> int:
        if type not in ORDER_TYPES:
            raise ValueError(f"order type {type!r} not in {ORDER_TYPES}")
        if type == "LMT" and not limit or type == "STP" and not stop:
            raise ValueError(f"{type} order needs its price")
        if not self._e.fractional:
            qty = float(int(qty))
        if abs(qty) < 1e-9:
            return -1
        self._e.next_id += 1
        o = Order(self._e.next_id, symbol, float(qty), type, limit, stop, tif, self._e.q.clock, tag)
        self._e.q.push(self._e.q.clock, ORDER, o)
        return o.id

    def cancel(self, order_id: int) -> None:
        for o in self._e.book:
            if o.id == order_id and o.status in ("ACCEPTED", "PARTIAL", "SUBMITTED"):
                o.status, o.reason = "CANCELLED", f"cancelled by the strategy at {self._e.q.clock}"

    def target_weights(self, weights: Dict[str, float], type: str = "MOO", band: float = 0.0, tag: str = "") -> List[int]:
        """Orders that move each holding to weight x equity at the latest known prices (the fill will differ: it is a
        later price). Symbols not named go to 0. A holding within `band` of its target is left alone (the long-term
        bot's no-trade band is 10%). Pending orders count as done. If the band leaves holdings in place and the rest would
        take gross exposure above the limit, the traded names are scaled down to fit; reductions are sent first."""
        eq = self.equity()
        ids = []
        held = {s: self.position(s) + sum(o.open_qty for o in self.open_orders() if o.symbol == s)
                for s in set(self._e.pos) | set(weights)}
        if eq <= 0:
            return ids
        now, keep, move, px = {}, {}, {}, {}
        for s in sorted(held):
            p = self.data.price(s)
            if not p:
                continue
            px[s] = p
            now[s] = held[s] * p / eq
            w_tgt = float(weights.get(s, 0.0))
            if w_tgt != 0.0 and now[s] != 0.0 and abs(w_tgt - now[s]) <= band:
                keep[s] = now[s]
            else:
                move[s] = w_tgt
        # a holding left alone by the band keeps its drifted weight, so the targets can add up to more than the gross
        # limit: the names being traded are scaled down to fit (the limit is never exceeded by the helper itself)
        room = self._e.gross_cap - sum(abs(x) for x in keep.values())
        want = sum(abs(x) for x in move.values())
        k = 1.0 if want <= max(room, 0.0) + 1e-12 else max(room, 0.0) / want
        todo = []
        for s, w_tgt in move.items():
            dq = (w_tgt * k * eq / px[s]) - held[s]
            if abs(dq * px[s]) > 1e-6 * max(eq, 1.0):
                todo.append((abs(w_tgt * k) >= abs(now[s]), s, dq))
        # reductions first: the risk check counts pending orders, so a rotation's buys see the sells already sent
        for _, s, dq in sorted(todo):
            ids.append(self.submit(s, dq, type, tag=tag))
        return ids


class _Engine:
    def __init__(self, bars: Bars, side, cost: CostModel, cash: float, limits: str, max_gross: float, fractional: bool,
                 cash_returns: Optional[Dict[str, float]], actions: List[dict], halt_on_limits: bool):
        self.bars, self.cost, self.cash, self.limits = bars, cost, float(cash), limits
        self.max_gross, self.fractional, self.cash_returns = max_gross, fractional, cash_returns or {}
        self.halt_on_limits = halt_on_limits
        self.actions: Dict[str, List[dict]] = {}
        for a in actions:
            self.actions.setdefault(a["date"], []).append(a)
        self.q = EventQueue()
        self.view = View(bars, side, lambda: self.q.clock)
        self.pos: Dict[str, float] = {}
        self.book: List[Order] = []
        self.fills: List[Fill] = []
        self.signals: List[dict] = []
        self.decisions: List[tuple] = []       # what the strategy decided, for the look-ahead audit
        self.rejected: List[dict] = []
        self.next_id = 0
        self.day_cost: Dict[str, float] = {}
        self.cost_tot: Dict[str, float] = {}
        self.equity: List[tuple] = []          # (date, equity at the close)
        self.borrow_paid = 0.0
        self.interest = 0.0
        self.used_short = False
        self.max_gross_seen = 0.0
        self.breaches: List[dict] = []
        self.halted: Optional[str] = None
        self.no_volume: set = set()
        self.last_close: Dict[str, tuple] = {}
        self.actions_done: List[dict] = []
        if limits == "accounts":
            L = _RL.LIMITS
            self.long_only = bool(L["LONG_ONLY"])
            self.cap = float(L["MAX_SINGLE_ASSET"] if L["MAX_SINGLE_ASSET"] is not None else 0.6)
            self.gross_cap = float(L["MAX_GROSS_EXPOSURE"])
        elif limits == "research":
            self.long_only, self.cap, self.gross_cap = False, 1.0, float(max_gross)
        else:
            raise ValueError("limits must be 'accounts' or 'research'")

    # --- prices -----------------------------------------------------------------------------------------------------
    def mark(self, sym: str) -> Optional[float]:
        """Latest price known at the clock (engine side: the same rule as View.price)."""
        try:
            return self.view.price(sym)
        except LookAheadError:   # pragma: no cover - View.price never asks for the future
            raise EngineError("mark asked for a future price")

    def equity_now(self) -> float:
        eq = self.cash
        for s, q in self.pos.items():
            if q:
                p = self.mark(s)
                if p is None:
                    p = self.last_close.get(s, (None, 0.0))[1]
                eq += q * p
        return eq

    # --- the risk check ---------------------------------------------------------------------------------------------
    def check(self, o: Order) -> Optional[str]:
        pending = {}
        for x in self.book:
            if x.status in ("ACCEPTED", "PARTIAL"):
                pending[x.symbol] = pending.get(x.symbol, 0.0) + x.open_qty
        proj = {s: self.pos.get(s, 0.0) + pending.get(s, 0.0) for s in set(self.pos) | set(pending) | {o.symbol}}
        before = proj[o.symbol]
        proj[o.symbol] = before + o.qty
        if self._reduces(o, before):
            return None
        if self.halted:
            return f"halted after the kill-switch breach of {self.halted}"
        p = self.mark(o.symbol)
        if p is None:
            return f"no price known for {o.symbol} at {self.q.clock}"
        eq = self.equity_now()
        if eq <= 0:
            return "equity is not positive"
        if self.long_only and proj[o.symbol] < -1e-9:
            return f"would leave {o.symbol} short ({proj[o.symbol]:.4g} shares): the accounts are long only"
        w = abs(proj[o.symbol]) * p / eq
        if w > self.cap + 1e-9:
            return f"{o.symbol} would be {w:.1%} of equity, above the per-asset limit {self.cap:.0%}"
        gross = sum(abs(q) * (self.mark(s) or 0.0) for s, q in proj.items()) / eq
        if gross > self.gross_cap + 1e-9:
            return f"gross exposure would be {gross:.1%}, above {self.gross_cap:.0%}"
        return None

    @staticmethod
    def _reduces(o: Order, before: float) -> bool:
        return abs(before + o.qty) < abs(before) - 1e-12 and (before + o.qty) * before >= 0

    # --- fills ------------------------------------------------------------------------------------------------------
    def _fill(self, o: Order, day: str, ref: float, at: str, venue: str) -> None:
        if not o.submitted < at:
            raise EngineError(f"order {o.id} sent at {o.submitted} would fill at a price printed at {at}")
        b = self.bars.get(o.symbol, day)
        vol = b.get("volume") if b else None
        if not vol:
            self.no_volume.add(o.symbol)
        qty = o.open_qty
        cap = self.cost.capacity(venue, vol)
        if cap is not None and abs(qty) > cap:
            qty = math.copysign(cap, qty)
        if not self.fractional:
            qty = float(int(qty))
        if abs(qty) < 1e-12:
            return
        # volatility from the closes known at the fill (at the open: up to yesterday)
        hist = [x for x in self.view.history(o.symbol, "close", 21) if x is not None]
        dv = _vol20(hist) if hist else None
        px, costs = self.cost.execute(day, qty, ref, venue, vol, dv)
        f = Fill(o.id, o.symbol, qty, ref, px, at, venue, costs)
        self.q.push(at, FILL, (o, f))

    def market_open(self, day: str) -> None:
        t = ts(day, OPEN_TIME)
        self._actions(day)
        for o in list(self.book):
            if o.status not in ("ACCEPTED", "PARTIAL") or not o.submitted < t:
                continue
            b = self.bars.get(o.symbol, day)
            if b is None:
                continue
            op = b["open"]
            if o.type in ("MOO", "MKT"):
                self._fill(o, day, op, t, "open auction")
                o._auction_done = t                     # the remainder of an auction order is cancelled
            elif o.type == "LMT" and ((o.qty > 0 and op <= o.limit) or (o.qty < 0 and op >= o.limit)):
                self._fill(o, day, op, t, "open auction")
            elif o.type == "STP" and ((o.qty > 0 and op >= o.stop) or (o.qty < 0 and op <= o.stop)):
                self._fill(o, day, op, t, "open auction")
        self.q.push(t, DECISION, "open")

    def market_close(self, day: str) -> None:
        t = ts(day, CLOSE_TIME)
        for o in list(self.book):
            if o.status not in ("ACCEPTED", "PARTIAL"):
                continue
            b = self.bars.get(o.symbol, day)
            if b is None:
                continue
            if o.type == "MOC" and o.submitted <= ts(day, MOC_CUTOFF):
                self._fill(o, day, b["close"], t, "close auction")
                o._auction_done = t
            elif o.type == "MKT" and ts(day, OPEN_TIME) <= o.submitted < t:
                self._fill(o, day, b["close"], t, "close auction")
                o._auction_done = t
            elif o.type in ("LMT", "STP") and o.submitted < ts(day, OPEN_TIME) and getattr(o, "_filled_at", "")[:10] != day:
                if o.type == "LMT" and ((o.qty > 0 and b["low"] < o.limit) or (o.qty < 0 and b["high"] > o.limit)):
                    self._fill(o, day, o.limit, t, "continuous")
                elif o.type == "STP" and ((o.qty > 0 and b["high"] >= o.stop) or (o.qty < 0 and b["low"] <= o.stop)):
                    self._fill(o, day, o.stop, t, "continuous")
                elif o.tif == "DAY":
                    o._expire_at = t
        self.q.push(t, DECISION, "close")

    def apply_fill(self, o: Order, f: Fill) -> None:
        if o.status not in ("ACCEPTED", "PARTIAL"):
            return
        fees = f.costs["commission"] + f.costs["sec_fee"] + f.costs["taf"]
        self.cash -= f.qty * f.price + fees
        self.pos[f.symbol] = self.pos.get(f.symbol, 0.0) + f.qty
        if self.pos[f.symbol] < -1e-9:
            self.used_short = True
        o.filled += f.qty
        o._filled_at = f.at
        o.status = "FILLED" if abs(o.open_qty) < 1e-9 else "PARTIAL"
        self.fills.append(f)
        day = f.at[:10]
        tot = sum(f.costs.values())
        self.day_cost[day] = self.day_cost.get(day, 0.0) + tot
        for k, v in f.costs.items():
            self.cost_tot[k] = self.cost_tot.get(k, 0.0) + v

    def _actions(self, day: str) -> None:
        for a in self.actions.get(day, []):
            q = self.pos.get(a["symbol"], 0.0)
            if not q:
                continue
            self.cash += q * float(a.get("cash", 0.0))
            if a.get("into"):
                self.pos[a["into"]] = self.pos.get(a["into"], 0.0) + q * float(a.get("ratio", 0.0))
            self.pos[a["symbol"]] = 0.0
            for o in self.book:
                if o.symbol == a["symbol"] and o.status in ("ACCEPTED", "PARTIAL"):
                    o.status, o.reason = "CANCELLED", f"{a['symbol']} converted by a corporate action on {day}"
            self.actions_done.append({**a, "shares": q})

    def end_of_day(self, day: str) -> None:
        """At the close, before the strategy runs: expire orders, charge borrow, credit interest, record equity."""
        t = ts(day, CLOSE_TIME)
        for o in self.book:
            if o.status in ("ACCEPTED", "PARTIAL"):
                if getattr(o, "_auction_done", None) or getattr(o, "_expire_at", None) == t:
                    o.status = "EXPIRED"
                    o.reason = ("not filled" if o.filled == 0 else
                                f"{o.filled:.6g} of {o.qty:.6g} filled; the rest expired (participation cap)")
        for s in self.pos:
            b = self.bars.get(s, day)
            if b is not None:
                self.last_close[s] = (day, b["close"])
        short_val = sum(-q * self.last_close.get(s, (None, 0.0))[1] for s, q in self.pos.items() if q < 0)
        if short_val > 0:
            fee = short_val * self.cost.borrow_bps_year / 1e4 / 252
            self.cash -= fee
            self.borrow_paid += fee
            self.day_cost[day] = self.day_cost.get(day, 0.0) + fee
            self.cost_tot["borrow"] = self.cost_tot.get("borrow", 0.0) + fee
        r = self.cash_returns.get(day)
        if r is not None:
            base = self.cash - (0.0 if self.cost.short_rebate else short_val)
            if base > 0:
                self.cash += base * r
                self.interest += base * r
        eq = self.equity_now()
        gross = sum(abs(q) * self.last_close.get(s, (None, 0.0))[1] for s, q in self.pos.items())
        if eq > 0:
            self.max_gross_seen = max(self.max_gross_seen, gross / eq)
        self.equity.append((day, eq))
        self._kill_check(day)

    def _kill_check(self, day: str) -> None:
        if len(self.equity) < 2:
            prev = self.start_cash
        else:
            prev = self.equity[-2][1]
        eq = self.equity[-1][1]
        peak = max([self.start_cash] + [e for _, e in self.equity])
        L = _RL.LIMITS
        if prev > 0 and eq / prev - 1 < -L["MAX_DAILY_LOSS"]:
            self.breaches.append({"date": day, "limit": "daily loss", "value": eq / prev - 1, "limit_value": -L["MAX_DAILY_LOSS"]})
        if peak > 0 and eq / peak - 1 < -L["MAX_DRAWDOWN"] and not any(b["limit"] == "drawdown" for b in self.breaches):
            self.breaches.append({"date": day, "limit": "drawdown", "value": eq / peak - 1, "limit_value": -L["MAX_DRAWDOWN"]})
        if self.halt_on_limits and self.breaches and not self.halted:
            self.halted = self.breaches[0]["date"]


def run(strategy, bars, side: Optional[Dict[str, Iterable[dict]]] = None, cost: Optional[CostModel] = None,
        cash: float = 100_000.0, limits: str = "accounts", max_gross: float = 2.0, start: Optional[str] = None,
        end: Optional[str] = None, fractional: bool = True, cash_returns: Optional[Dict[str, float]] = None,
        actions: Optional[List[dict]] = None, halt_on_limits: bool = False, liquidate_at_end: bool = False) -> dict:
    """Run `strategy` over `bars` (a Bars or {symbol: {date: bar}}). Returns the result dict described in __init__."""
    bars = bars if isinstance(bars, Bars) else Bars(bars)
    side = check_side(side or {})
    cost = cost or CostModel()
    e = _Engine(bars, side, cost, cash, limits, max_gross, fractional, cash_returns, list(actions or []), halt_on_limits)
    e.start_cash = float(cash)
    days = [d for d in bars.calendar if (start is None or d >= start) and (end is None or d <= end)]
    ctx = Context(e)
    for d in days:
        e.q.push(ts(d, OPEN_TIME), MARKET, ("open", d))
        e.q.push(ts(d, CLOSE_TIME), MARKET, ("close", d))
    if hasattr(strategy, "on_start"):
        strategy.on_start(ctx)
    while len(e.q):
        ev = e.q.pop()
        if ev.kind == MARKET:
            phase, d = ev.payload
            (e.market_open if phase == "open" else e.market_close)(d)
        elif ev.kind == FILL:
            o, f = ev.payload
            e.apply_fill(o, f)
        elif ev.kind == DECISION:
            d = ev.ts[:10]
            if ev.payload == "close":
                e.end_of_day(d)
            if e.halted and ev.payload == "close" and not getattr(e, "_flattened", False):
                for o in e.book:
                    if o.status in ("ACCEPTED", "PARTIAL"):
                        o.status, o.reason = "CANCELLED", f"kill-switch halt {e.halted}"
                for s, q in list(e.pos.items()):
                    if abs(q) > 1e-12:
                        ctx.submit(s, -q, "MOO", tag="halt: sell everything")
                e._flattened = True
            elif not e.halted:
                fn = getattr(strategy, "on_open" if ev.payload == "open" else "on_close", None)
                if fn:
                    fn(ctx)
        elif ev.kind == SIGNAL:
            e.signals.append({"at": ev.ts, **ev.payload})
            e.decisions.append((ev.ts, "signal", ev.payload["name"], _rnd(ev.payload["value"])))
        elif ev.kind == ORDER:
            o = ev.payload
            e.decisions.append((ev.ts, "order", o.symbol, round(o.qty, 6), o.type, o.limit, o.stop, o.tif))
            why = e.check(o)
            if why:
                o.status, o.reason = "REJECTED", why
                e.rejected.append({"at": ev.ts, "id": o.id, "symbol": o.symbol, "qty": o.qty, "why": why})
            else:
                o.status = "ACCEPTED"
            e.book.append(o)
    if hasattr(strategy, "on_end"):
        strategy.on_end(ctx)
    return _result(e, days, liquidate_at_end)


def _rnd(v):
    return round(v, 10) if isinstance(v, float) else v


def _result(e: _Engine, days: List[str], liquidate: bool) -> dict:
    dates, rets, costs = [], [], []
    prev = e.start_cash
    for d, eq in e.equity:
        dates.append(d)
        rets.append(eq / prev - 1 if prev > 0 else 0.0)
        costs.append(e.day_cost.get(d, 0.0) / prev if prev > 0 else 0.0)
        prev = eq
    final = e.equity[-1][1] if e.equity else e.start_cash
    stale = []
    last_day = days[-1] if days else None
    for s, q in e.pos.items():
        if abs(q) > 1e-9 and e.last_close.get(s, (None,))[0] != last_day:
            stale.append({"symbol": s, "shares": q, "last_price_date": e.last_close.get(s, (None,))[0]})
    if liquidate and e.equity:
        # selling at the last close, at the stated auction cost (reported separately; the track above is unchanged)
        cost = sum(abs(q) * e.last_close.get(s, (None, 0.0))[1] * e.cost.auction_slippage_bps / 1e4 for s, q in e.pos.items())
        final -= cost
    eq_path = [eq for _, eq in e.equity]
    peak, worst = e.start_cash, 0.0
    for x in eq_path:
        peak = max(peak, x)
        worst = min(worst, x / peak - 1)
    return {
        "dates": dates, "returns": rets, "costs": costs,
        "equity": dict(e.equity), "start_cash": e.start_cash, "final_equity": final,
        "total_return": final / e.start_cash - 1, "worst_fall": worst,
        "fills": [vars(f) for f in e.fills],
        "orders": [{k: v for k, v in vars(o).items() if not k.startswith("_")} for o in e.book],
        "rejected": e.rejected, "signals": e.signals, "decisions": e.decisions,
        "positions": {s: q for s, q in e.pos.items() if abs(q) > 1e-12}, "cash": e.cash,
        "cost_totals": e.cost_tot, "borrow_paid": e.borrow_paid, "interest": e.interest,
        "limits": {"mode": e.limits, "long_only": e.long_only, "per_asset_cap": e.cap, "gross_cap": e.gross_cap,
                   "max_gross_seen": e.max_gross_seen, "used_short": e.used_short,
                   "account_compliant": not e.used_short and e.max_gross_seen <= 1.0 + 1e-6 and e.limits == "accounts",
                   "kill_switch_breaches": e.breaches, "halted": e.halted},
        "corporate_actions": e.actions_done, "stale_positions": stale,
        "events_processed": e.q.processed,
        "assumptions": {**e.cost.as_dict(),
                        "no_volume_symbols": sorted(e.no_volume),
                        "volume_note": ("no volume for these symbols: no participation cap and no impact on their fills"
                                        if e.no_volume else "volume known for every fill"),
                        "timing": "decisions at 09:30 (after the opening print) and 16:00 (after the closing print); "
                                  "MOO/MKT after a close fill at the next open, MKT after an open at that day's close "
                                  "auction, MOC before 15:50 at the close, LMT/STP from the next session",
                        "price_basis": "dividend-adjusted OHLC (shares and per-share fees on that basis)"},
    }


def evidence_inputs(res: dict, benchmark: Dict[str, float]) -> dict:
    """The inputs tools.evidence.evaluate / run take: daily net returns, the benchmark on the same dates, and the
    daily cost charged (so the harness can re-price the track at 0x, 2x and 3x the cost)."""
    strat = dict(zip(res["dates"], res["returns"]))
    costs = dict(zip(res["dates"], res["costs"]))
    common = [d for d in res["dates"] if d in benchmark]
    return {"strategy_returns": {d: strat[d] for d in common}, "benchmark_returns": {d: benchmark[d] for d in common},
            "costs": {d: costs[d] for d in common}}
