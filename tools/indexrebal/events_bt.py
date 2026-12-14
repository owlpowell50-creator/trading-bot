"""Daily return tracks of the two single-stock index-event rules, with costs and closing-auction slippage.
Standard library; no orders, no broker.

Account frame (the long-term paper account's locked limits, bot.risk_lock): the money not in an event position sits
in SPY up to the 80% single-ETF cap, the rest in the cash ETF BIL; each event position is at most POSITION_CAP of
equity and all event positions together at most EVENT_GROSS_CAP, funded first from cash, then from SPY. So the
track's return over SPY is the event trades' abnormal return net of costs, and a rule that has no edge earns about
SPY's return (less the cash drag of the 80% cap).

Timing (no look-ahead): an announcement after the close of day t is first tradable at the open of t+1. The index
funds trade in the closing auction of the last trading day before the effective date. A decision on day i uses
prices up to day i only; an "open" fill uses day i's open and is decided on information from day i-1's close.

Costs, each side, on the traded weight: STOCK_BPS (half-spread, fees and impact for an S&P 500 stock) on every stock
trade; AUCTION_BPS more on a trade in a closing auction on an index-event day (the auction is where the index funds'
imbalance is, so the fill is assumed worse than the printed close); SPY_BPS on the SPY leg (the loop's 10 bp). The
evidence harness re-prices the whole cost series at 0x, 2x and 3x.
"""
from __future__ import annotations

from typing import Dict, List, Optional

POSITION_CAP = 0.10
EVENT_GROSS_CAP = 0.50
SPY_CAP = 0.80
STOCK_BPS = 10.0
AUCTION_BPS = 10.0
SPY_BPS = 10.0
SPY_BAND = 0.05
MIN_DOLLAR_VOLUME = 20e6        # a position must be under 1% of the stock's 20-day average dollar volume at $2m equity

ADD_GRID = {"entry": ["open", "close"], "which": ["all", "quarterly", "adhoc"]}
ADD_PARAMS = {"entry": "open", "which": "all"}
DEL_GRID = {"hold": [5, 10, 20], "which": ["all", "quarterly", "adhoc"]}
DEL_PARAMS = {"hold": 10, "which": "all"}

ADD_RULES = ("S&P 500 additions, announcement to effective date. Qualifying event: a company added to the S&P 500 "
             "(Wikipedia's change table) whose S&P press release has a date, and at least one trading day between "
             "the first tradable day after the release and the index funds' trade day; {which} = all additions, only "
             "those of the scheduled quarterly rebalance (effective the Monday after the third Friday of Mar/Jun/Sep/Dec) "
             "or only ad hoc ones. Liquidity: 20-day average dollar volume before entry at least $20m. Entry: buy at "
             "the {entry} of the first trading day after the release (released after the close). Exit: sell in the "
             "closing auction of the last trading day before the effective date. Size: 10% of equity per event, at "
             "most 50% in events, funded from cash then SPY. Costs: 10 bp a side plus 10 bp auction slippage on the "
             "exit; SPY legs 10 bp.")
DEL_RULES = ("S&P 500 deletions for market capitalisation (moved down to the MidCap or SmallCap, not acquired), "
             "post-deletion rebound. Qualifying event: a company removed for 'market capitalization changes' whose "
             "S&P press release has a date and whose stock still trades after the effective date (survivors only, "
             "which is what the rule could buy); {which} as for additions. Liquidity as for additions. Entry: buy in "
             "the closing auction of the last trading day before the effective date (when index funds sell). Exit: "
             "sell at the close {hold} trading days later. Size, caps and costs as for additions (the auction "
             "slippage is charged on the entry).")


def _ok_which(e: dict, which: str) -> bool:
    return which == "all" or (which == "quarterly") == bool(e.get("quarterly"))


def _liquid(px: dict, i: int) -> bool:
    dv = [x for x in px["dollar_volume"][max(0, i - 20):i] if x]
    return len(dv) >= 10 and sum(dv) / len(dv) >= MIN_DOLLAR_VOLUME


def trades_add(events: List[dict], px: Dict[str, dict], p: dict) -> List[dict]:
    """[{symbol, id, enter_i, enter_at ('open'|'close'), exit_i, exit_at ('close'), auction_exit}]"""
    out = []
    for e in events:
        if e["side"] != "added" or e.get("ann_i") is None or not _ok_which(e, p["which"]):
            continue
        i0, i1 = e["ann_i"], e["last_i"]
        if i1 is None or i1 - i0 < 1 or i0 < 21:
            continue
        s = px.get(e["symbol"])
        if not s or s["open"][i0] is None or s["close"][i1] is None or not _liquid(s, i0):
            continue
        out.append({"symbol": e["symbol"], "id": e["id"], "enter_i": i0, "enter_at": p["entry"], "exit_i": i1,
                    "auction_entry": False, "auction_exit": True})
    return out


def trades_del(events: List[dict], px: Dict[str, dict], p: dict, n_days: int) -> List[dict]:
    out = []
    for e in events:
        if (e["side"] != "removed" or e.get("ann_i") is None or e["kind"] != "market cap"
                or not _ok_which(e, p["which"])):
            continue
        i0 = e["last_i"]
        i1 = i0 + int(p["hold"])
        if i0 is None or i0 < 21 or i1 >= n_days:
            continue
        s = px.get(e["symbol"])
        if not s or s["close"][i0] is None or s["close"][i1] is None or not _liquid(s, i0):
            continue
        out.append({"symbol": e["symbol"], "id": e["id"], "enter_i": i0, "enter_at": "close", "exit_i": i1,
                    "auction_entry": True, "auction_exit": False})
    return out


def track(trades: List[dict], px: Dict[str, dict], spy: List[Optional[float]], spy_open: List[Optional[float]],
          bil: List[Optional[float]], days: List[str]) -> dict:
    """{"dates", "returns", "costs", "weights", "trades"} for days[1:], the loop backtest's format."""
    n = len(days)
    by_enter: Dict[int, List[dict]] = {}
    for t in sorted(trades, key=lambda t: (t["enter_i"], t["symbol"])):
        by_enter.setdefault(t["enter_i"], []).append(t)
    pos: Dict[str, dict] = {}            # id -> {"w": weight now, "t": trade}
    w_spy = SPY_CAP
    dates, rets, costs, held, done = [], [], [], [], []

    def r(col, i):
        a, b = col[i - 1], col[i]
        return 0.0 if a is None or b is None or a <= 0 else b / a - 1.0

    for i in range(1, n):
        cost = 0.0
        ret = 0.0
        # 1. entries at today's open: they earn open -> close today
        for t in by_enter.get(i, []):
            if t["enter_at"] != "open" or t["id"] in pos:
                continue
            gross = sum(x["w"] for x in pos.values())
            w = min(POSITION_CAP, EVENT_GROSS_CAP - gross)
            if w <= 1e-9:
                continue
            o, c = px[t["symbol"]]["open"][i], px[t["symbol"]]["close"][i]
            from_cash = min(w, max(0.0, 1.0 - w_spy - gross))
            from_spy = w - from_cash
            # the SPY part is sold at today's open: it earns SPY's prior close -> open gap, then the stock's open -> close
            gap = (spy_open[i] / spy[i - 1] - 1.0) if spy_open[i] and spy[i - 1] else 0.0
            cost += w * STOCK_BPS / 1e4 + from_spy * SPY_BPS / 1e4
            ret += w * (c / o - 1.0) + from_spy * gap
            w_spy -= from_spy
            pos[t["id"]] = {"w": w, "t": t, "since": i}
        # 2. holdings (entered before today) earn close-to-close; SPY and cash too
        gross = sum(x["w"] for k, x in pos.items() if x["since"] < i)
        for k, x in pos.items():
            if x["since"] < i:
                ret += x["w"] * r(px[x["t"]["symbol"]]["close"], i)
        cash_w = max(0.0, 1.0 - w_spy - sum(x["w"] for x in pos.values()))
        ret += w_spy * r(spy, i) + cash_w * r(bil, i)
        # 3. drift the weights to today's close
        tot = 1.0 + ret
        for k, x in pos.items():
            if x["since"] < i:
                x["w"] *= (1 + r(px[x["t"]["symbol"]]["close"], i)) / tot
            else:
                o, c = px[x["t"]["symbol"]]["open"][i], px[x["t"]["symbol"]]["close"][i]
                x["w"] *= (c / o) / tot
        w_spy *= (1 + r(spy, i)) / tot
        # 4. exits and close-entries at today's close (decided with today's close: an index-event day is known in
        # advance from the release; the trade is in the closing auction)
        for k in [k for k, x in pos.items() if x["t"]["exit_i"] == i]:
            x = pos.pop(k)
            cost += x["w"] * (STOCK_BPS + (AUCTION_BPS if x["t"]["auction_exit"] else 0.0)) / 1e4
            room = max(0.0, SPY_CAP - w_spy)
            back = min(room, x["w"])
            cost += back * SPY_BPS / 1e4
            w_spy += back
            done.append({"id": x["t"]["id"], "symbol": x["t"]["symbol"], "entry": days[x["t"]["enter_i"]],
                         "exit": days[i], "weight": x["w"]})
        for t in by_enter.get(i, []):
            if t["enter_at"] != "close" or t["id"] in pos:
                continue
            gross = sum(x["w"] for x in pos.values())
            w = min(POSITION_CAP, EVENT_GROSS_CAP - gross)
            if w <= 1e-9:
                continue
            cash_w = max(0.0, 1.0 - w_spy - gross)
            from_spy = max(0.0, w - cash_w)
            w_spy -= from_spy
            cost += w * (STOCK_BPS + (AUCTION_BPS if t["auction_entry"] else 0.0)) / 1e4 + from_spy * SPY_BPS / 1e4
            pos[t["id"]] = {"w": w, "t": t, "since": i}
        # 5. keep SPY inside its band around the cap (the bots' 5-point drift allowance), funded by or into cash
        ev_w = sum(x["w"] for x in pos.values())
        tgt = min(SPY_CAP, max(0.0, 1.0 - ev_w))
        if abs(w_spy - tgt) > SPY_BAND:
            cost += abs(w_spy - tgt) * SPY_BPS / 1e4
            w_spy = tgt
        dates.append(days[i])
        rets.append(ret - cost)
        costs.append(cost)
        w_now = {"SPY": w_spy}
        for x in pos.values():
            w_now[x["t"]["symbol"]] = w_now.get(x["t"]["symbol"], 0.0) + x["w"]
        held.append(w_now)
    return {"dates": dates, "returns": rets, "costs": costs, "weights": held, "trades": done}
