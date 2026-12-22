"""
bot/reality/books.py - the two paper accounts' ledgers, built from the bots' own records and checked against the
broker (Financial Brain 59.0 on real data).

Two sources, kept apart:
  records   the files the bots already keep in the repository: state/broker_fills.json and state/alpaca_snapshot.json
            (long-term), state/daytrade_reconcile.json (day trader, built from the broker's fills), state/distributions.json
  broker    the broker's own activity history (fills, fees, dividends, deposits), fetched read-only in GitHub by
            `python -m bot.reality fetch` into state/reality/broker_<account>.json

The ledger built from the records is reconciled with the broker's account report. A difference that nothing in the
records explains is an error, and an error withholds every performance figure; the broker's activity history is what
explains it (or proves the records wrong). The accounts are kept separate: there is no combined portfolio.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..config import US_INSTRUMENTS
from ..data import ROOT
from . import ledger as L

ACCOUNTS = ("long-term", "day-trader")
ASSET_CLASS = {"US": "US equity", "INTL": "international equity", "BONDS": "Treasury bonds", "LONGBONDS": "long Treasury bonds",
               "REIT": "real estate", "GOLD": "gold", "COMMOD": "commodities", "CASH": "T-bills (cash fund)"}
SYMBOL_OF = {k: v["symbol"] for k, v in US_INSTRUMENTS.items()}
CLASS_OF_SYMBOL = {v["symbol"]: ASSET_CLASS[k] for k, v in US_INSTRUMENTS.items()}
CLASS_OF_SYMBOL.update({"SPY": "US equity", "QQQ": "US equity", "COST": "US single stocks", "V": "US single stocks",
                        "account": "broker fees (REG, CAT)"})


def _load(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def long_term_records(root: Path | None = None) -> dict:
    """Transactions and the broker's report for the long-term paper account, from the repository's records."""
    root = root or ROOT
    snap = _load(root / "state" / "alpaca_snapshot.json", {}) or {}
    fills = _load(root / "state" / "broker_fills.json", []) or []
    dist = _load(root / "state" / "distributions.json", {}) or {}
    trial = _load(root / "state" / "trial.json", {}) or {}
    acct = snap.get("account") or {}
    txs, notes = [], []
    start = float(trial.get("start_equity") or 0)
    if start and acct.get("created_at"):
        txs.append({"type": "DEPOSIT", "at": acct["created_at"], "amount": start, "source_id": "paper-opening-balance",
                    "meta": {"evidence": "state/trial.json start_equity; time = the account's created_at (Alpaca)"}})
    else:
        notes.append("opening balance or account creation time missing")
    for f in fills:
        if f.get("status") != "filled":
            continue
        sym = SYMBOL_OF.get(f.get("asset"), f.get("asset"))
        txs.append({"type": "FILL", "at": f["at"], "symbol": sym, "side": f["side"].lower(), "qty": float(f["units"]),
                    "price": float(f["price"]), "fee": 0.0, "source_id": f"order-{f['order_id']}",
                    "meta": {"strategy": "core@v1", "order_id": f["order_id"], "asset_class": ASSET_CLASS.get(f.get("asset")),
                             "evidence": "state/broker_fills.json (the broker's order fill, one per order; fees not itemised)"}})
    for d in _dist_list(dist):
        if not isinstance(d, dict) or not d.get("symbol"):
            continue
        credited = bool(d.get("credited") or d.get("broker_credited"))     # the file holds payouts the paper broker does NOT credit
        pay = d.get("payable_date") or d.get("ex_date")
        txs.append({"type": "DIVIDEND", "at": f"{pay}T21:00:00Z", "symbol": d["symbol"], "amount": float(d["amount"]),
                    "source_id": f"ca-{d.get('id') or d['symbol'] + '-' + d['ex_date']}", "broker_credited": credited,
                    "ca": {"rate": float(d["rate"]), "ex_date": d["ex_date"], "pay_date": pay, "kind": d.get("kind")},
                    "meta": {"evidence": "state/distributions.json (Alpaca corporate actions); Alpaca paper does not credit fund distributions"}})
    broker = None
    if acct:
        pos = {p["symbol"]: {"qty": float(p["qty"]), "avg": float(p["avg_entry_price"])} for p in snap.get("positions") or []}
        marks = {p["symbol"]: float(p["current_price"]) for p in snap.get("positions") or []}
        broker = {"cash": float(acct["cash"]), "equity": float(acct["equity"]), "positions": pos, "marks": marks,
                  "as_of": snap.get("taken_at"), "source": "state/alpaca_snapshot.json"}
        txs.append({"type": "VALUATION", "at": snap["taken_at"], "source_id": f"snapshot-{snap['taken_at']}", "marks": marks,
                    "meta": {"equity_reported": float(acct["equity"]), "source": "Alpaca account and positions"}})
    return {"account": "long-term", "transactions": txs, "broker": broker, "notes": notes}


def _dist_list(dist) -> list:
    if isinstance(dist, list):
        return dist
    for k in ("entries", "distributions", "items", "payouts", "records"):
        if isinstance(dist.get(k), list):
            return dist[k]
    return [v for v in dist.values() if isinstance(v, dict) and v.get("symbol")]


def day_trader_records(root: Path | None = None) -> dict:
    """Transactions and the broker's report for the day-trading paper account, from the broker-fill reconciliation
    the 'Day trader fill check' workflow writes (state/daytrade_reconcile.json). No fill ids are kept in that file, so
    each fill's id is the symbol and its broker timestamp (unique for these round trips)."""
    root = root or ROOT
    rec = _load(root / "state" / "daytrade_reconcile.json", {}) or {}
    live = _load(root / "state" / "daytrade_live.json", {}) or {}
    txs, notes = [], []
    start = float(rec.get("start_equity") or live.get("start_equity") or 0)
    first = min((rt["entry_time"] for rt in rec.get("round_trips") or []), default=None)
    if start and first:
        txs.append({"type": "DEPOSIT", "at": f"{(live.get('start') or first[:10])}T00:00:00Z", "amount": start,
                    "source_id": "paper-opening-balance",
                    "meta": {"evidence": "state/daytrade_reconcile.json start_equity (time: the day the bot started; not recorded more exactly)"}})
    strat = {}
    for t in live.get("trades") or []:
        strat[(t.get("symbol"), t.get("date"))] = t.get("strategy")
    for rt in rec.get("round_trips") or []:
        side_in = "buy" if rt["side"] == "LONG" else "sell"
        side_out = "sell" if side_in == "buy" else "buy"
        s = strat.get((rt["symbol"], rt["entry_time"][:10]))
        for leg, side, px, at in (("entry", side_in, rt["entry"], rt["entry_time"]), ("exit", side_out, rt["exit"], rt["exit_time"])):
            txs.append({"type": "FILL", "at": at, "symbol": rt["symbol"], "side": side, "qty": float(rt["qty"]), "price": float(px),
                        "fee": 0.0, "source_id": f"{rt['symbol']}-{at}-{leg}",
                        "meta": {"strategy": s, "leg": leg, "evidence": "state/daytrade_reconcile.json (from the broker's fills)"}})
    broker = None
    if rec.get("equity_now") is not None:
        broker = {"cash": float(rec["equity_now"]) if not rec.get("open_lots") else None, "equity": float(rec["equity_now"]),
                  "positions": {}, "marks": {"_flat": 0.0}, "as_of": "the last 'Day trader fill check' run",
                  "source": "state/daytrade_reconcile.json", "round_trip_pnl": rec.get("broker_round_trip_pnl")}
        if rec.get("open_lots"):
            notes.append("open lots at the broker: cash cannot be compared")
    return {"account": "day-trader", "transactions": txs, "broker": broker, "notes": notes}


def records(account: str, root: Path | None = None) -> dict:
    return long_term_records(root) if account == "long-term" else day_trader_records(root)


def broker_history(account: str, root: Path | None = None) -> dict | None:
    """The broker's own activity history, if `python -m bot.reality fetch` has run (GitHub)."""
    return _load((root or ROOT) / "state" / "reality" / f"broker_{account}.json")


def explained_by_broker(account: str, root: Path | None = None) -> dict:
    """Differences the bots' records cannot show but the broker's history itemises: regulatory and CAT fees.
    Each is documented with its activity count and total, so 'explained' is evidence, not a plug."""
    lab = float((_load((root or ROOT) / "state" / "daytrade_reconcile.json", {}) or {}).get("learning_lab_pnl") or 0) if account == "day-trader" else 0.0
    own = {"the learning lab's trades (their own record: state/lab/day_trades.jsonl)": lab} if lab else {}
    h = broker_history(account, root)
    if not h:
        return own
    fees = [t for t in h["transactions"] if t["type"] == "FEE"]
    if not fees:
        return own
    kinds = sorted({(t.get("meta") or {}).get("description", "fee").split(" for ")[0] for t in fees})
    return {f"{len(fees)} broker fee activities ({', '.join(kinds)}) not itemised in the bots' fill records": -round(sum(t["amount"] for t in fees), 2), **own}


def build(account: str, root: Path | None = None, path: Path | None = None, source: str = "records") -> dict:
    """Write the account's transactions into its ledger (idempotent) and return the verification."""
    root = root or ROOT
    data = records(account, root) if source == "records" else _from_broker(account, root)
    if data is None:
        return {"account": account, "status": "BLOCKED", "why": "no broker activity history yet (python -m bot.reality fetch runs in GitHub)"}
    if source == "records":
        data["explained"] = explained_by_broker(account, root)
    led = L.Ledger(account, path=path or (root / "state" / "reality" / f"ledger_{account}{'' if source == 'records' else '_broker'}.jsonl"))
    led.recover()
    added = sum(1 for t in data["transactions"] if led.record(t, f"bot/reality/books.py ({source})"))
    return verify(account, led, data, added)


def _from_broker(account: str, root: Path) -> dict | None:
    """The broker's own history, plus the fund distributions the paper broker never credits (economic view only)."""
    h = broker_history(account, root)
    if not h:
        return None
    txs = list(h["transactions"])
    if account == "long-term":
        txs += [t for t in long_term_records(root)["transactions"] if t["type"] == "DIVIDEND" and not t.get("broker_credited", True)]
    return {"account": account, "transactions": txs, "notes": h.get("unmapped", []),
            "broker": {"cash": float(h["account"]["cash"]), "equity": float(h["account"]["equity"]),
                       "positions": {s: {"qty": p["qty"], "avg": p["avg"]} for s, p in h["positions"].items()},
                       "marks": {s: p["price"] for s, p in h["positions"].items() if p.get("price")} or {"_flat": 0.0},
                       "as_of": h["fetched_at"], "source": f"state/reality/broker_{account}.json"}}


def dividend_audit(book: L.Book, txs: list[dict], root: Path | None = None) -> dict:
    """Every cash dividend the security master knows for a symbol the account held on its ex-date must be in the
    ledger (credited by the broker, or recorded as owed); a recorded dividend nobody was entitled to is an error too."""
    try:
        acts = json.loads(((root or ROOT) / "state" / "reality" / "corporate_actions.json").read_text(encoding="utf-8"))["actions"]
    except (OSError, ValueError, KeyError):
        return {"status": "BLOCKED", "why": "no corporate actions fetched yet", "missing": [], "checked": 0}
    recorded = {}
    for t in txs:
        if t["type"] == "DIVIDEND":
            recorded.setdefault(t["symbol"], []).append(t)
    missing, checked = [], 0
    held_syms = set(book.history)
    for d in acts.get("cash_dividends", []):
        s = d["symbol"]
        if s not in held_syms:
            continue
        q = book.held_at(s, L.ex_cutoff(d["ex_date"]))
        if q <= L.QTY_TOL:
            continue
        checked += 1
        due = round(q * float(d["rate"]), 2)
        got = [t for t in recorded.get(s, []) if abs(float(t["amount"]) - due) <= max(0.02, 1e-6 * due)]
        if not got:
            missing.append({"symbol": s, "ex_date": d["ex_date"], "rate": d["rate"], "shares": q, "due": due,
                            "source_id": d.get("id")})
    return {"status": "OK" if not missing else "MISSING DIVIDENDS", "checked": checked, "missing": missing}


def annotate(account: str, txs: list[dict], root: Path | None = None) -> list[dict]:
    """Which strategy each fill belongs to, for attribution only (the ledger keeps the broker's records as they are):
    the long-term account trades one strategy; a day-trader fill takes the strategy of that symbol's trade that day."""
    if account == "long-term":
        strat = lambda t: "core@v1"
    else:
        live = _load((root or ROOT) / "state" / "daytrade_live.json", {}) or {}
        m = {(t.get("symbol"), t.get("date")): t.get("strategy") for t in live.get("trades") or []}
        from ..lab import DAY_STRATEGY
        from ..lab.learn import logs
        for r in logs(root)["day"].load():
            if r["kind"] == "entry":
                m.setdefault((r["data"]["symbol"], r["data"]["date"]), DAY_STRATEGY)
        strat = lambda t: m.get((t["symbol"], t["at"][:10]))
    out = []
    for t in txs:
        if t["type"] == "FILL" and not (t.get("meta") or {}).get("strategy"):
            t = {**t, "meta": {**(t.get("meta") or {}), "strategy": strat(t)}}
        out.append(t)
    return out


def verify(account: str, led: L.Ledger, data: dict, added: int = 0) -> dict:
    txs = annotate(account, led.transactions())
    book = L.Book(led.policy).apply_all(txs)
    br = data.get("broker") or {}
    rec = L.reconcile(book, {k: br.get(k) for k in ("cash", "equity", "positions", "marks")}, txs,
                      explained=data.get("explained") or None) if br else \
        {"ok": False, "errors": ["no broker report to compare with"], "checks": [], "status": "RECONCILIATION FAILED: performance claims withheld"}
    div = dividend_audit(book, txs)
    if div["status"] == "MISSING DIVIDENDS":
        rec = dict(rec, ok=False, status="RECONCILIATION FAILED: performance claims withheld",
                   errors=rec["errors"] + [f"dividend due and not recorded: {m['symbol']} ex {m['ex_date']} {m['due']:,.2f}" for m in div["missing"]])
    rec["checks"] = rec["checks"] + [{"check": "every dividend due on the shares held at its ex-date is recorded",
                                      "ok": div["status"] != "MISSING DIVIDENDS", "detail": f"{div['checked']} entitlements checked ({div['status']})"}]
    marks = {k: v for k, v in (br.get("marks") or {}).items() if not k.startswith("_")}
    val = book.value(marks)
    if rec["ok"]:
        ex = sum((data.get("explained") or {}).values())          # documented differences (broker fees) count too
        perf = {"status": "RECONCILED", "account_change": val["nav_broker_view"] + ex - sum(a for _, a in book.flows),
                "account_change_economic": val["nav_economic"] + ex - sum(a for _, a in book.flows),
                "documented_differences": data.get("explained") or {},
                "note": "cash plus marked positions minus deposits, at the broker report's time; a time-weighted "
                        "return needs dated valuations"}
    else:
        perf = {"status": "WITHHELD", "why": rec["errors"]}
    return {"account": account, "transactions": len(txs), "added_now": added, "positions": book.positions(), "value": val,
            "reconciliation": rec, "performance": perf, "attribution": L.attribution(book, marks, CLASS_OF_SYMBOL),
            "notes": data.get("notes", []), "broker_as_of": br.get("as_of"), "broker_source": br.get("source"),
            "errors": book.errors}


def save_summary(obj: dict, root: Path | None = None) -> Path:
    p = (root or ROOT) / "state" / "reality" / "accounting.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    tmp.replace(p)
    return p
