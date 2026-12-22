"""
daytrade_reconcile.py - does the day trader's trade ledger add up to its paper account? (read-only; never trades)

Pulls every FILL in the day-trading paper account since it started, rebuilds the round trips first-in-first-out per
symbol (positions that were carried overnight included), and compares them with the ledger in state/daytrade_live.json
and with the account's equity. Writes state/daytrade_reconcile.json (fills and P&L only: no account number, no keys).

  python -m tools.daytrade_reconcile          (GitHub: needs APCA_DT_KEY_ID / APCA_DT_SECRET_KEY)
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
STATE = ROOT / "state" / "daytrade_live.json"
OUT = ROOT / "state" / "daytrade_reconcile.json"


def fills(call, after):
    out, token = [], None
    while True:
        q = f"/v2/account/activities/FILL?after={after}T00:00:00Z&direction=asc&page_size=100"
        if token:
            q += f"&page_token={token}"
        page = call("GET", q) or []
        out += page
        if len(page) < 100:
            return out
        token = page[-1]["id"]


def orders(call, after, lab=None):
    """Every order since `after` with its bracket legs; returns {order id: parent order id} for the legs. With `lab`
    (a set) it also collects the entry orders of the learning lab (bot/lab), which has its own record."""
    parent, seen, frm = {}, set(), f"{after}T00:00:00Z"
    while True:
        page = call("GET", f"/v2/orders?status=all&nested=true&direction=asc&limit=500&after={frm}") or []
        new = [o for o in page if o["id"] not in seen]
        for o in new:
            seen.add(o["id"])
            if lab is not None and (o.get("client_order_id") or "").startswith("lab-"):
                lab.add(o["id"])
            for leg in o.get("legs") or []:
                parent[leg["id"]] = o["id"]
        if len(page) < 500 or not new:
            return parent
        frm = page[-1]["submitted_at"]


def round_trips(fs, parent=None):
    """Per symbol, an exit fill closes the lot opened by its own bracket order when it is one of that order's legs
    (stop or target); any other exit (the 15:55 close-out, a manual close) closes the oldest lot first.
    Returns closed round trips and the open lots."""
    parent = parent or {}
    lots = defaultdict(deque)            # symbol -> deque of [qty (+long / -short), price, time, order_id]
    trips = []
    for f in sorted(fs, key=lambda x: (x["transaction_time"], x["id"])):
        s, q, px = f["symbol"], float(f["qty"]), float(f["price"])
        sq = q if f["side"] == "buy" else -q
        book = lots[s]
        own = parent.get(f.get("order_id"))
        if own and book:                 # a bracket leg: its own entry lot first
            k = next((i for i, l in enumerate(book) if l[3] == own and (l[0] > 0) != (sq > 0)), None)
            if k:
                book.rotate(-k)
                lot = book.popleft()
                book.rotate(k)
                book.appendleft(lot)
        while sq and book and (book[0][0] > 0) != (sq > 0):
            lot = book[0]
            m = min(abs(sq), abs(lot[0]))
            side = "LONG" if lot[0] > 0 else "SHORT"
            pnl = (px - lot[1]) * m if side == "LONG" else (lot[1] - px) * m
            trips.append({"symbol": s, "side": side, "qty": m, "entry": lot[1], "entry_time": lot[2], "entry_order": lot[3],
                          "exit": px, "exit_time": f["transaction_time"], "exit_order": f.get("order_id"), "pnl": round(pnl, 2)})
            lot[0] += m if lot[0] < 0 else -m
            sq += m if sq < 0 else -m
            if abs(lot[0]) < 1e-9:
                book.popleft()
        if abs(sq) > 1e-9:
            book.append([sq, px, f["transaction_time"], f.get("order_id")])
    return trips, {s: [list(l) for l in b] for s, b in lots.items() if b}


def group(trips):
    """Merge partial fills of the same entry order and exit day into one trade per (entry order, exit day)."""
    g = {}
    for t in trips:
        k = (t["entry_order"], t["exit_time"][:10])
        x = g.setdefault(k, {"symbol": t["symbol"], "side": t["side"], "qty": 0.0, "pnl": 0.0, "entry_cost": 0.0, "exit_cost": 0.0,
                             "entry_time": t["entry_time"], "exit_time": t["exit_time"]})
        x["qty"] += t["qty"]
        x["pnl"] += t["pnl"]
        x["entry_cost"] += t["qty"] * t["entry"]
        x["exit_cost"] += t["qty"] * t["exit"]
        x["exit_time"] = max(x["exit_time"], t["exit_time"])
    out = []
    for x in g.values():
        out.append({"symbol": x["symbol"], "side": x["side"], "qty": round(x["qty"], 4),
                    "entry": round(x["entry_cost"] / x["qty"], 4), "entry_time": x["entry_time"],
                    "exit": round(x["exit_cost"] / x["qty"], 4), "exit_time": x["exit_time"], "pnl": round(x["pnl"], 2)})
    return sorted(out, key=lambda x: x["entry_time"])


def compare(trades, ledger):
    """Pair each broker round trip with a ledger trade (same entry day, symbol, side, quantity)."""
    used, rows = set(), []
    for t in trades:
        k = None
        for i, l in enumerate(ledger):
            if i in used:
                continue
            if (l["date"] == t["entry_time"][:10] and l["symbol"] == t["symbol"] and l["side"] == t["side"]
                    and abs(float(l["qty"]) - t["qty"]) < 1e-6):
                k = i
                break
        if k is None:
            rows.append({**t, "ledger": None, "diff": t["pnl"]})
        else:
            used.add(k)
            rows.append({**t, "ledger": {x: ledger[k].get(x) for x in ("date", "entry", "exit", "exit_time", "exit_date", "pnl")},
                         "diff": round(t["pnl"] - ledger[k]["pnl"], 2)})
    missing_in_broker = [l for i, l in enumerate(ledger) if i not in used]
    return rows, missing_in_broker


def run(call):
    st = json.loads(STATE.read_text())
    start = st.get("start") or "2026-11-17"
    fs = fills(call, start)
    lab = set()
    try:
        parent = orders(call, start, lab)
    except Exception as e:  # noqa: BLE001 - without the order links fall back to first-in-first-out
        print("orders not read:", str(e)[:120])
        parent = {}
    trips, open_lots = round_trips(fs, parent)
    lab_pnl = round(sum(t["pnl"] for t in trips if t["entry_order"] in lab), 2)      # the learning lab's trades share the
    trips = [t for t in trips if t["entry_order"] not in lab]                        # account, not this ledger
    trades = group(trips)
    rows, ghost = compare(trades, st["trades"])
    acct = call("GET", "/v2/account")
    equity = float(acct["equity"])                     # only the equity is kept: never the account number
    s0 = float(st.get("start_equity") or 100000.0)
    broker_pnl = round(sum(t["pnl"] for t in trades), 2)
    ledger_pnl = round(sum(t["pnl"] for t in st["trades"]), 2)
    res = {"generated_from": f"{len(fs)} fills since {start}", "bracket_legs_linked": len(parent),
           "matching": "an exit that is a leg of a bracket order closes that order's own entry; other exits first in, first out",
           "start_equity": s0, "equity_now": equity,
           "account_change": round(equity - s0, 2), "broker_round_trip_pnl": broker_pnl, "ledger_pnl": ledger_pnl,
           "ledger_minus_broker": round(ledger_pnl - broker_pnl, 2),
           "learning_lab_pnl": lab_pnl,
           "account_minus_round_trips": round(equity - s0 - broker_pnl - lab_pnl, 2),
           "not_in_ledger": [r for r in rows if r["ledger"] is None],
           "different": [r for r in rows if r["ledger"] is not None and abs(r["diff"]) >= 0.5],
           "ledger_not_at_broker": ghost, "open_lots": open_lots, "round_trips": rows}
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("generated_from", "account_change", "broker_round_trip_pnl", "ledger_pnl",
                                         "ledger_minus_broker", "account_minus_round_trips")}))
    for r in res["not_in_ledger"]:
        print("NOT IN LEDGER:", json.dumps(r))
    for r in res["different"]:
        print("DIFFERENT:", json.dumps(r))
    for g in ghost:
        print("LEDGER ONLY:", json.dumps(g))
    return res


def selftest():
    fs = [{"id": "1", "symbol": "SPY", "side": "sell_short", "qty": "27", "price": "728.94", "transaction_time": "2026-11-18T14:50:00Z", "order_id": "a"},
          {"id": "2", "symbol": "SPY", "side": "sell_short", "qty": "27", "price": "733.67", "transaction_time": "2026-11-19T15:15:00Z", "order_id": "b"},
          {"id": "3", "symbol": "SPY", "side": "buy", "qty": "54", "price": "727.64", "transaction_time": "2026-11-19T15:36:00Z", "order_id": "c"},
          {"id": "4", "symbol": "QQQ", "side": "buy", "qty": "10", "price": "600", "transaction_time": "2026-11-20T15:00:00Z", "order_id": "d"},
          {"id": "5", "symbol": "QQQ", "side": "sell", "qty": "4", "price": "610", "transaction_time": "2026-11-20T16:00:00Z", "order_id": "e"},
          {"id": "6", "symbol": "QQQ", "side": "sell", "qty": "6", "price": "590", "transaction_time": "2026-11-21T14:31:00Z", "order_id": "f"}]
    trips, open_lots = round_trips(fs)
    tr = group(trips)
    assert [round(t["pnl"], 2) for t in tr] == [35.1, 162.81, 40.0, -60.0], tr
    fs2 = fs[:2] + [{"id": "3a", "symbol": "SPY", "side": "buy", "qty": "27", "price": "727.64", "transaction_time": "2026-11-19T15:36:00Z", "order_id": "b-tp"},
                    {"id": "3b", "symbol": "SPY", "side": "buy", "qty": "27", "price": "717.21", "transaction_time": "2026-11-19T20:55:00Z", "order_id": "flat"}]
    tr2 = group(round_trips(fs2, {"b-tp": "b"})[0])
    assert [(t["entry"], t["exit"], round(t["pnl"], 2)) for t in tr2] == [(728.94, 717.21, 316.71), (733.67, 727.64, 162.81)], tr2
    tr3 = group(round_trips(fs2)[0])                                  # without the links: oldest lot first
    assert [round(t["pnl"], 2) for t in tr3] == [35.1, 444.42], tr3
    assert not open_lots
    ledger = [{"date": "2026-11-18", "symbol": "SPY", "side": "SHORT", "qty": 27, "pnl": 35.1},
              {"date": "2026-11-19", "symbol": "SPY", "side": "SHORT", "qty": 27, "pnl": 162.81}]
    rows, ghost = compare(tr, ledger)
    assert [r["ledger"] is None for r in rows] == [False, False, True, True] and not ghost
    print("selftest OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
    else:
        from bot.daytrade_live import Alpaca
        api = Alpaca()
        run(lambda m, p: api.call(m, p))
