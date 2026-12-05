"""
simulate.py - Financial Brain 63.0 execution, accounting and outcome, AFTER the decision is frozen.

Event-sourced ledger: every change of cash or shares is one event with its source record. The account value on any day
is rebuilt from the events, and the reconciliation checks that the ledger, the position and the cash agree.

Prices: the outcome download (Yahoo) is split-adjusted inside its window; this module converts it back to as-traded
prices and volumes with the window's split events, so share counts and dividends per share are those of the day.
"""
from __future__ import annotations

import json
import math
import statistics as st
from datetime import date, timedelta

from .common import (ACCOUNT, COST_BPS, D, DEC, HORIZON_END, OUTC, PREREG, RES, ROOT, SNAP, read_csv, read_json, write_csv, write_json)

MAX_WAIT_SESSIONS = 5
VOLUME_CAP = 0.01


# ------------------------------------------------------------------------------------------------ inputs
def as_traded(rows: list, splits: list) -> list:
    """Undo in-window split adjustment: before a split's ex date, multiply prices (divide volumes) by its ratio."""
    sp = sorted(splits, key=lambda s: s["date"])
    out = []
    for r in rows:
        k = 1.0
        for s in sp:
            if s["date"] > r["date"]:
                k *= s["ratio"]
        out.append({**r, "open": r["open"] * k if r["open"] is not None else None, "high": r["high"] * k if r["high"] is not None else None,
                    "low": r["low"] * k if r["low"] is not None else None, "close": r["close"] * k,
                    "volume": r["volume"] / k if r.get("volume") is not None else None, "split_factor_undone": k})
    return out


def dividends(ca: dict, splits: list) -> list:
    """Cash dividends with ex and pay dates, in as-traded dollars per share. Alpaca first (it has pay dates); Yahoo's
    amounts (split-adjusted in its window) cross-check them."""
    sp = sorted(splits, key=lambda s: s["date"])
    yh = {}
    for x in ca.get("yahoo_dividends") or []:
        k = 1.0
        for s in sp:
            if s["date"] > x["date"]:
                k *= s["ratio"]
        yh[x["date"]] = x["amount"] * k
    out = []
    al = (ca.get("alpaca") or {}).get("cash_dividends") or []
    seen = set()
    for x in al:
        ex = x.get("ex_date")
        if not ex:
            continue
        seen.add(ex)
        out.append({"ex_date": ex, "pay_date": x.get("payable_date") or ex, "amount": float(x.get("rate") or 0), "source": "Alpaca corporate actions",
                    "yahoo_amount": yh.get(ex), "agree": (abs(float(x.get("rate") or 0) - yh[ex]) < 0.005) if ex in yh else None})
    for ex, amt in yh.items():
        if ex not in seen:
            out.append({"ex_date": ex, "pay_date": None, "amount": amt, "source": "Yahoo only (no pay date: credited on the ex date)",
                        "yahoo_amount": amt, "agree": None})
    return sorted(out, key=lambda x: x["ex_date"])


def cash_mergers(ca: dict) -> list:
    al = ca.get("alpaca") or {}
    out = []
    for x in al.get("cash_mergers") or []:
        out.append({"effective_date": x.get("effective_date") or x.get("payable_date"), "rate": float(x.get("rate") or 0), "raw": x})
    return out


def sessions(rows, a, b):
    return [r for r in rows if a <= r["date"] <= b]


# ------------------------------------------------------------------------------------------------ the simulator
class Ledger:
    def __init__(self, cash: float, note: str):
        self.events, self.cash, self.shares, self.receivable = [], 0.0, 0.0, 0.0
        self.add(date_=D.isoformat(), kind="opening cash", amount=cash, detail=note, source="pre-registration: $100,000 research account")

    def add(self, date_, kind, amount=0.0, shares=0.0, price=None, detail="", source="", receivable=0.0):
        self.cash += amount
        self.shares += shares
        self.receivable += receivable
        self.events.append({"seq": len(self.events) + 1, "date": date_, "event": kind, "shares_change": shares, "price": price,
                            "cash_change": round(amount, 6), "receivable_change": round(receivable, 6), "cash_after": round(self.cash, 6),
                            "shares_after": self.shares, "receivable_after": round(self.receivable, 6), "detail": detail, "source": source})


def run_position(order: dict, rows: list, divs: list, splits: list, mergers: list, end: str, stop=True, label="") -> dict:
    """One market-on-open buy, held to `end` (or the stop). Returns the ledger, fills and the daily value path."""
    cost = COST_BPS / 1e4
    L = Ledger(ACCOUNT, f"{label}: hypothetical research account")
    first = (D + timedelta(days=1)).isoformat()
    after = [r for r in rows if r["date"] >= first]
    fill, waited, problems = None, 0, []
    for r in after[:MAX_WAIT_SESSIONS]:
        if r.get("open") is None or r.get("volume") in (None, 0):
            waited += 1
            problems.append(f"{r['date']}: no tradable open")
            continue
        qty_want = order["qty"]
        cap = math.floor(VOLUME_CAP * r["volume"])
        qty = min(qty_want, cap)
        if qty <= 0:
            waited += 1
            problems.append(f"{r['date']}: volume cap allows 0 shares")
            continue
        px = r["open"] * (1 + cost)
        fill = {"date": r["date"], "open": r["open"], "fill_price": px, "qty": qty, "requested": qty_want, "partial": qty < qty_want,
                "cost_usd": qty * r["open"] * cost, "session_volume": r["volume"], "waited_sessions": waited,
                "rule": "open of the first session after the decision + 10 bp; at most 1% of the session's volume"}
        L.add(r["date"], "buy (market on open)", amount=-qty * px, shares=qty, price=px,
              detail=f"{qty} shares at the {r['date']} open {r['open']:.4f} + 10 bp", source=f"outcome prices {r['date']} open")
        break
    if fill is None:
        return {"filled": False, "why": "no fill within 5 sessions: order cancelled", "problems": problems, "ledger": L.events,
                "path": [], "end_value": ACCOUNT}
    stop_px = order["stop"]
    sp = {s["date"]: s["ratio"] for s in splits}
    dv_ex = {}
    for x in divs:
        dv_ex.setdefault(x["ex_date"], []).append(x)
    pays = []
    exit_ = None
    path = []
    held = [r for r in rows if fill["date"] <= r["date"] <= end]
    for r in held:
        d = r["date"]
        if d in sp and L.shares:                                  # split on its ex date: more shares, lower stop
            ratio = sp[d]
            L.add(d, "split", shares=L.shares * (ratio - 1), detail=f"{ratio:g}-for-1 split: shares x {ratio:g}", source="corporate action (split)")
            stop_px = stop_px / ratio
        for x in dv_ex.get(d, []):                                # dividend: entitlement on the ex date
            if L.shares:
                amt = L.shares * x["amount"]
                if x["pay_date"] and x["pay_date"] > d:
                    L.add(d, "dividend declared (receivable)", receivable=amt, detail=f"{L.shares:g} shares x {x['amount']:.4f} ex {d}, paid {x['pay_date']}",
                          source=x["source"])
                    pays.append((x["pay_date"], amt, x))
                else:
                    L.add(d, "dividend received", amount=amt, detail=f"{L.shares:g} shares x {x['amount']:.4f} ex {d}", source=x["source"])
        for p in [p for p in pays if p[0] <= d]:
            L.add(d, "dividend paid (receivable settled)", amount=p[1], receivable=-p[1], detail=f"paid {p[0]}", source=p[2]["source"])
            pays.remove(p)
        for m in mergers:
            if L.shares and m["effective_date"] and m["effective_date"] <= d:
                L.add(d, "cash acquisition", amount=L.shares * m["rate"], shares=-L.shares, price=m["rate"], detail="cash merger", source="Alpaca cash_mergers")
                exit_ = {"date": d, "reason": "cash acquisition", "price": m["rate"]}
        if L.shares and stop and r["low"] is not None and r["low"] <= stop_px and not exit_:
            base = min(r["open"], stop_px)               # a gap below the stop fills at the open, never at the stop
            px = base * (1 - cost)
            q = L.shares
            L.add(d, "sell (stop)", amount=q * px, shares=-q, price=px,
                  detail=f"low {r['low']:.4f} <= stop {stop_px:.4f}; fill min(open, stop) - 10 bp", source=f"outcome prices {d}")
            exit_ = {"date": d, "reason": "stop", "price": px, "cost_usd": q * base * cost}
        if L.shares and d == held[-1]["date"] and not exit_:
            q = L.shares
            px = r["close"] * (1 - cost)
            L.add(d, "sell (horizon end)", amount=q * px, shares=-q, price=px, detail=f"close {r['close']:.4f} - 10 bp", source=f"outcome prices {d}")
            exit_ = {"date": d, "reason": "horizon end", "price": px, "cost_usd": q * r["close"] * cost}
        path.append({"date": d, "close": r["close"], "shares": L.shares, "cash": L.cash, "receivable": L.receivable,
                     "value": L.cash + L.receivable + L.shares * r["close"]})
    end_value = path[-1]["value"] if path else L.cash
    return {"filled": True, "fill": fill, "exit": exit_, "ledger": L.events, "path": path, "end_value": end_value,
            "open_receivables": [{"pay_date": p[0], "amount": p[1]} for p in pays], "problems": problems,
            "dividends_received": sum(e["cash_change"] for e in L.events if e["event"].startswith("dividend") and e["cash_change"] > 0),
            "dividends_receivable_at_end": L.receivable,
            "costs_usd": fill["cost_usd"] + (exit_ or {}).get("cost_usd", 0.0)}


def reconcile(res: dict) -> dict:
    """Cash = opening + every cash event; shares = every share event; value = cash + receivable + shares x price."""
    ev = res["ledger"]
    cash = sum(e["cash_change"] for e in ev)
    shares = sum(e["shares_change"] for e in ev)
    rec = sum(e["receivable_change"] for e in ev)
    last = ev[-1] if ev else {}
    ok_cash = abs(cash - last.get("cash_after", 0)) < 1e-6
    ok_sh = abs(shares - last.get("shares_after", 0)) < 1e-9
    ok_val = (not res.get("path")) or abs(res["path"][-1]["value"] - (res["path"][-1]["cash"] + res["path"][-1]["receivable"]
                                                                     + res["path"][-1]["shares"] * res["path"][-1]["close"])) < 1e-6
    chained = all(abs(ev[i]["cash_after"] - (ev[i - 1]["cash_after"] + ev[i]["cash_change"])) < 1e-5 for i in range(1, len(ev)))
    return {"ok": ok_cash and ok_sh and ok_val and chained, "cash_from_events": cash, "cash_in_ledger": last.get("cash_after"),
            "shares_from_events": shares, "receivable_from_events": rec, "running_balances_consistent": chained,
            "end_value": res.get("end_value")}


def metrics(path: list, start_value: float) -> dict:
    v = [p["value"] for p in path]
    if len(v) < 2:
        return {}
    r = [b / a - 1 for a, b in zip(v, v[1:])]
    peak, mdd = v[0], 0.0
    for x in v:
        peak = max(peak, x)
        mdd = min(mdd, x / peak - 1)
    return {"total_return": v[-1] / start_value - 1, "pnl": v[-1] - start_value, "max_drawdown": mdd,
            "vol_annual": st.pstdev(r) * math.sqrt(252) if len(r) > 2 else None, "days": len(v)}


def position_path(res: dict) -> list:
    """The position's own value (shares x close + its dividends + the cash it released), from the ledger."""
    out = []
    invested = None
    for p in res["path"]:
        if invested is None:
            invested = ACCOUNT - p["cash"] if p["shares"] else None
        out.append({"date": p["date"], "value": p["value"] - (ACCOUNT - invested) if invested else p["value"]})
    return out


def horizon_last_session(rows) -> str:
    return max(r["date"] for r in rows if r["date"] <= HORIZON_END.isoformat())


def main() -> int:
    from .decide import verify_decision
    ok, why = verify_decision()
    if not ok:
        raise SystemExit(f"simulation refused: {why}")
    if not (OUTC / "MANIFEST.json").exists():
        raise SystemExit("no outcome data yet")
    dec = read_json(DEC / "decision.json")
    sym = dec["company"]["symbol"]
    order = dec["order"] or dec["counterfactual_order"]
    bought = dec["order"] is not None
    out = {"case": dec["case"], "decision": dec["spec_decision"], "symbol": sym, "decision_sha256": (DEC / "DECISION.sha256").read_text().split()[0]}
    data = {}
    for s in (sym, "SPY"):
        ca = read_json(OUTC / f"corporate_actions_{s}.json")
        splits = [x for x in ca.get("yahoo_splits") or [] if x["date"] > D.isoformat()]
        rows = as_traded(read_csv(OUTC / f"prices_{s}.csv"), ca.get("yahoo_splits") or [])
        data[s] = {"rows": rows, "splits": splits, "divs": [x for x in dividends(ca, ca.get("yahoo_splits") or []) if x["ex_date"] > D.isoformat()],
                   "mergers": cash_mergers(ca) if s == sym else []}
    end = horizon_last_session(data["SPY"]["rows"])
    out["horizon"] = {"from": D.isoformat(), "last_session": end, "rule": dec["horizon"]["rule"]}
    stock = run_position(order, data[sym]["rows"], data[sym]["divs"], data[sym]["splits"], data[sym]["mergers"], end, stop=True,
                         label=f"{sym} {'position' if bought else 'counterfactual (not placed)'}")
    bench_order = {"qty": None, "stop": 0.0}
    spy_rows = data["SPY"]["rows"]
    if stock.get("filled"):
        f = stock["fill"]
        spy_open = next(r for r in spy_rows if r["date"] == f["date"])
        # same notional as the stock (pre-registered): fractional SPY shares, which Alpaca supports; whole shares of a $660
        # fund would leave a fifth of a $3,300 position in cash
        bench_order = {"qty": round(f["qty"] * f["fill_price"] / (spy_open["open"] * (1 + COST_BPS / 1e4)), 6), "stop": 0.0}
    if bench_order["qty"] is None:
        raise SystemExit("benchmark blocked: the stock order never filled, so there is no matching SPY notional")
    spy = run_position(bench_order, spy_rows, data["SPY"]["divs"], data["SPY"]["splits"], [], end, stop=False, label="SPY benchmark")
    hold = run_position(order, data[sym]["rows"], data[sym]["divs"], data[sym]["splits"], data[sym]["mergers"], end, stop=False,
                        label=f"{sym} held to the horizon without the stop (reported only: the pre-registered order had the stop)")
    out["stock_without_stop"] = {"end_value": hold["end_value"], "exit": hold.get("exit"), "reconciled": reconcile(hold)["ok"],
                                 "note": "what the same buy would have done without the stop; reported, never used to choose an exit"}
    out["account"] = {"actual": "cash only: the decision was not to buy" if not bought else f"{sym} position + cash",
                      "start": ACCOUNT, "end": stock["end_value"] if bought else ACCOUNT,
                      "return": (stock["end_value"] / ACCOUNT - 1) if bought else 0.0}
    out["stock_position"] = {k: v for k, v in stock.items() if k not in ("path",)}
    out["stock_position"]["counterfactual"] = not bought
    out["stock_position"]["reconciliation"] = reconcile(stock)
    out["benchmark_spy"] = {k: v for k, v in spy.items() if k not in ("path",)}
    out["benchmark_spy"]["reconciliation"] = reconcile(spy)
    ps, pb = position_path(stock), position_path(spy)
    inv_s = stock["fill"]["qty"] * stock["fill"]["fill_price"] if stock.get("filled") else None
    inv_b = spy["fill"]["qty"] * spy["fill"]["fill_price"] if spy.get("filled") else None
    out["performance"] = {
        "stock_position": metrics([{"value": p["value"]} for p in ps], inv_s) if inv_s else {},
        "spy_position": metrics([{"value": p["value"]} for p in pb], inv_b) if inv_b else {},
        "account_with_position": metrics(stock["path"], ACCOUNT) if stock.get("path") else {},
        "cash_baseline": {"total_return": 0.0, "pnl": 0.0, "note": "cash earns 0 by the pre-registered rule"}}
    sp, bp = out["performance"]["stock_position"], out["performance"]["spy_position"]
    if sp and bp:
        out["performance"]["stock_minus_spy"] = sp["total_return"] - bp["total_return"]
    if inv_s and hold.get("filled"):
        out["performance"]["stock_without_stop"] = metrics([{"value": p["value"]} for p in position_path(hold)], inv_s)
    # CIO's own 63-session checkpoint (total return, close to close from the decision date)
    def tr_between(rows, divs, a_date, n):
        seq = [r for r in rows if r["date"] >= a_date]
        if len(seq) <= n:
            return None, None
        dv = {x["ex_date"]: x["amount"] for x in divs}
        g = 1.0
        for a, b in zip(seq[:n], seq[1:n + 1]):
            g *= (b["close"] + dv.get(b["date"], 0.0)) / a["close"]
        return g - 1, seq[n]["date"]
    s63, d63 = tr_between(data[sym]["rows"], data[sym]["divs"], D.isoformat(), 63)
    b63, _ = tr_between(spy_rows, data["SPY"]["divs"], D.isoformat(), 63)
    if s63 is not None:
        diff = s63 - b63
        dec_kind = dec["final_engine_decision"]
        verdict = (("costly: the stock beat SPY by more than 10 points" if diff > 0.10 else "not costly") if dec_kind in ("NO TRADE", "REJECTED", "INSUFFICIENT EVIDENCE", "ADDITIONAL EVIDENCE REQUIRED")
                   else ("wrong: the stock trailed SPY by more than 10 points" if diff < -0.10 else "not wrong"))
        out["cio_63_session_checkpoint"] = {"date": d63, "stock_total_return": s63, "spy_total_return": b63, "difference": diff, "verdict": verdict}
    # stop and thesis follow-up facts for the post-mortem
    out["data_checks"] = {s: {"dividends": data[s]["divs"], "splits_after_decision": data[s]["splits"], "mergers": data[s]["mergers"],
                              "crosscheck": read_json(OUTC / "crosscheck.json").get(s)} for s in (sym, "SPY")}
    RES.mkdir(parents=True, exist_ok=True)
    write_json(RES / "simulation.json", out)
    cols = ["seq", "date", "event", "shares_change", "price", "cash_change", "receivable_change", "cash_after", "shares_after",
            "receivable_after", "detail", "source"]
    write_csv(RES / f"ledger_{sym}.csv", stock["ledger"], cols)
    write_csv(RES / "ledger_SPY.csv", spy["ledger"], cols)
    write_csv(RES / f"path_{sym}.csv", stock["path"], ["date", "close", "shares", "cash", "receivable", "value"])
    write_csv(RES / "path_SPY.csv", spy["path"], ["date", "close", "shares", "cash", "receivable", "value"])
    print(json.dumps({"decision": out["decision"], "account": out["account"], "fill": stock.get("fill"), "exit": stock.get("exit"),
                      "stock": sp, "spy": bp, "checkpoint_63": out.get("cio_63_session_checkpoint"),
                      "reconciled": out["stock_position"]["reconciliation"]["ok"] and out["benchmark_spy"]["reconciliation"]["ok"]}, indent=1, default=str))
    return 0
