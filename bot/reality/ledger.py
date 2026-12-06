"""
bot/reality/ledger.py - Financial Brain 59.0: the paper accounts' transaction ledger and accounting (with the
corporate actions of 56.0 applied to holdings).

The ledger is an append-only, hash-chained log (bot/learn/core.Log). A transaction's id comes from its source (the
broker's fill id, the corporate action's id, the order's client id), so feeding the same source twice adds nothing:
a crashed job that is run again cannot double a fill. Corrections are new records, never edits.

Accounting conventions (deterministic; amounts in US dollars, floats rounded only for display):
  cost basis        average cost per share, as the broker reports avg_entry_price; a sale realises
                    (price - average cost) x shares; a short's average is its average sale price
  fees              their own transactions (or the `fee` of a fill); they reduce cash and are reported apart
  dividends         cash on the pay date at rate x shares held on the ex-date. A dividend the paper broker does not
                    credit (Alpaca paper never pays fund distributions) is recorded with broker_credited=false: it
                    counts in the economic view and is left out of the broker view used to reconcile with the broker
  corporate actions applied once each (by id): splits and stock dividends change shares and the average, never the
                    cost or the value; a ticker change moves the position; a cash merger closes it at the deal price;
                    a stock merger converts it; a spin-off needs the issuer's cost-allocation fraction or is refused;
                    a SHARE-CLASS CHANGE (one class of an issuer into another) and a REORGANIZATION (one or more
                    securities into one or more new ones, with or without cash) carry the total cost over to the new
                    shares (split between several new securities by the issuer's cost fractions, refused without
                    them); cash received reduces the carried cost (any excess is a realised gain); fractional new
                    shares are kept, or paid in cash as a sale of the fraction (cash in lieu). All conversions of one
                    event are applied together, so a ticker the new security reuses (SIRI in Sept 2024) is never
                    converted twice;
                    a delisting keeps the position, valued at its last price (or zero when worthless), never dropped
  cash-only         an account marked cash-only may not go below zero cash; that is an error, not a margin loan
  valuation         marks (price, time, source) are VALUATION records; NAV = cash + sum(shares x mark)
  correction        a wrong record is never edited or deleted: a VOID record names it (ref) with the reason, and the
                    books skip the voided record from then on; both stay in the log
A performance figure is given only when the ledger reconciles; otherwise it is WITHHELD with the reasons.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from ..learn.core import Log
from ..data import ROOT

DIR = ROOT / "state" / "reality"
TYPES = {"DEPOSIT", "WITHDRAWAL", "FILL", "FEE", "DIVIDEND", "INTEREST", "FINANCING", "SPLIT", "STOCK_DIVIDEND",
         "TICKER_CHANGE", "MERGER_CASH", "MERGER_STOCK", "SPINOFF", "DELISTING", "SHARE_CLASS_CHANGE", "REORGANIZATION",
         "VALUATION", "ORDER", "VOID"}
CA_TYPES = {"SPLIT", "STOCK_DIVIDEND", "TICKER_CHANGE", "MERGER_CASH", "MERGER_STOCK", "SPINOFF", "DELISTING",
            "SHARE_CLASS_CHANGE", "REORGANIZATION"}
QTY_TOL, CASH_TOL = 1e-6, 0.01
DEFAULT_POLICY = {"cash_only": False, "cost_basis": "average", "dividends": "cash on the pay date",
                  "currency": "USD", "uncredited_dividends": "economic view only"}


NY = ZoneInfo("America/New_York")


class LedgerError(ValueError):
    pass


def norm_ts(s: str) -> str:
    """One timestamp format for ordering: UTC, 'YYYY-MM-DDTHH:MM:SS[.ffffff]Z'. A bare date is refused (ambiguous)."""
    if not isinstance(s, str) or "T" not in s:
        raise LedgerError(f"a transaction needs a UTC timestamp 'at', got {s!r}")
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise LedgerError(f"timestamp {s!r} has no time zone")
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def ex_cutoff(ex_date: str) -> str:
    """Shares held before the regular open (09:30 New York) of the ex-date are entitled to the dividend."""
    d = datetime.fromisoformat(ex_date[:10]).date()
    return datetime.combine(d, time(9, 30), NY).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def tx_id(account: str, kind: str, source_id: str) -> str:
    return f"{account}:{kind}:{source_id}"


class Ledger:
    """One paper account's ledger file: state/reality/ledger_<account>.jsonl."""

    def __init__(self, account: str, path: Path | None = None, policy: dict | None = None):
        self.account = account
        self.log = Log(path or DIR / f"ledger_{account}.jsonl")
        self.policy = {**DEFAULT_POLICY, **(policy or {})}

    def recover(self) -> str | None:
        """After a crash: move a torn last line aside (kept as <file>.torn.<n>, never deleted) so the job can run again.
        Re-running is safe because every transaction id comes from its source."""
        return self.log.repair()

    def record(self, tx: dict, source: str) -> bool:
        """Validate and append one transaction; returns False when its id is already in the ledger."""
        t = dict(tx)
        t.setdefault("account", self.account)
        _validate(t)
        rid = t.get("id") or tx_id(self.account, t["type"], str(t["source_id"]))
        _, added = self.log.append(t["type"], rid, t, source)
        return added

    def transactions(self, upto: str | None = None) -> list[dict]:
        out = [dict(r["data"], id=r["id"]) for r in self.log.load() if r["kind"] in TYPES]
        out.sort(key=lambda t: (t["at"], _ORDER.get(t["type"], 5)))
        return [t for t in out if upto is None or t["at"] <= upto]

    def book(self, upto: str | None = None) -> "Book":
        return Book(self.policy).apply_all(self.transactions(upto))


_ORDER = {"VOID": -1, "DEPOSIT": 0, "SPLIT": 1, "STOCK_DIVIDEND": 1, "TICKER_CHANGE": 1, "MERGER_CASH": 2, "MERGER_STOCK": 2,
          "SPINOFF": 2, "DELISTING": 2, "SHARE_CLASS_CHANGE": 2, "REORGANIZATION": 2, "DIVIDEND": 3, "FILL": 4, "FEE": 5, "INTEREST": 5, "FINANCING": 5,
          "WITHDRAWAL": 6, "VALUATION": 9, "ORDER": 9}


def _validate(t: dict) -> None:
    if t.get("type") not in TYPES:
        raise LedgerError(f"unknown transaction type {t.get('type')!r}")
    t["at"] = norm_ts(t.get("at"))
    if not (t.get("id") or t.get("source_id")):
        raise LedgerError("a transaction needs a source id (broker fill id, corporate action id ...) so it is never doubled")
    if t["type"] == "FILL":
        if t.get("side") not in ("buy", "sell") or not (float(t.get("qty") or 0) > 0) or not (float(t.get("price") or 0) > 0):
            raise LedgerError(f"invalid fill: side {t.get('side')}, qty {t.get('qty')}, price {t.get('price')}")
    if t["type"] in ("SPLIT", "STOCK_DIVIDEND", "MERGER_STOCK", "SPINOFF") and not float((t.get("ca") or {}).get("ratio") or 0) > 0:
        raise LedgerError(f"{t['type']} needs a positive ratio")
    if t["type"] == "SHARE_CLASS_CHANGE":
        ca = t.get("ca") or {}
        if not ca.get("new_symbol") or not float(ca.get("ratio") or 0) > 0:
            raise LedgerError("SHARE_CLASS_CHANGE needs the new class's symbol and a positive ratio")
    if t["type"] == "REORGANIZATION":
        ca = t.get("ca") or {}
        conv = ca.get("conversions") or [{"symbol": t.get("symbol"), "legs": ca.get("legs") or [], "cash_per_share": ca.get("cash_per_share")}]
        for c in conv:
            if not c.get("symbol"):
                raise LedgerError("a REORGANIZATION conversion names the security it converts")
            legs = c.get("legs") or []
            if not legs and not float(c.get("cash_per_share") or 0) > 0:
                raise LedgerError("a REORGANIZATION conversion gives new shares (legs) or cash")
            for l in legs:
                if not l.get("new_symbol") or not float(l.get("ratio") or 0) > 0:
                    raise LedgerError("a REORGANIZATION leg needs the new symbol and a positive ratio")
    if t["type"] == "VOID" and not (t.get("ref") and t.get("reason")):
        raise LedgerError("a VOID names the record it corrects (ref) and why")


class Book:
    """Holdings and cash rebuilt from the transactions, in order. Deterministic: same transactions, same book."""

    def __init__(self, policy: dict | None = None):
        self.policy = {**DEFAULT_POLICY, **(policy or {})}
        self.cash = 0.0                  # broker view: what the broker's cash should be
        self.receivable = 0.0            # dividends owed but not credited by the paper broker (economic view only)
        self.pos = {}                    # symbol -> {"qty", "avg"}
        self.realized = defaultdict(float)
        self.fees = defaultdict(float)
        self.dividends = defaultdict(float)
        self.flows = []                  # (at, amount): deposits positive, withdrawals negative
        self.applied_ca = set()
        self.delisted = {}
        self.aliases = {}                # old ticker -> new ticker
        self.valuations = []
        self.errors, self.warnings = [], []
        self.fills_seen = {}
        self.sigs_seen = set()
        self.strategy_of = {}            # symbol -> strategy of the open position (for attribution)
        self.by_strategy = defaultdict(float)
        self.history = defaultdict(list)  # symbol -> [(at, qty after)] for ex-date entitlement
        self.n = 0

    # ------------------------------------------------------------------------------------------------ apply
    def apply_all(self, txs: list[dict]) -> "Book":
        voided = {t["ref"] for t in txs if t["type"] == "VOID"}
        self.voided = sorted(voided)
        for t in txs:
            if t["type"] == "VOID" or t.get("id") in voided:
                continue
            self.apply(t)
        return self

    def apply(self, t: dict) -> None:
        self.n += 1
        before = {k: v["qty"] for k, v in self.pos.items()}
        getattr(self, "_" + t["type"].lower())(t)
        for k, v in self.pos.items():
            if before.get(k) != v["qty"]:
                self.history[k].append((t["at"], v["qty"]))

    def held_at(self, symbol: str, at: str) -> float:
        """Shares of `symbol` held just before time `at` (UTC ISO)."""
        q = 0.0
        for when, qty in self.history.get(symbol, []):
            if when < at:
                q = qty
        return q

    def _qty(self, s):
        return self.pos.get(s, {}).get("qty", 0.0)

    def _deposit(self, t):
        self.cash += float(t["amount"])
        self.flows.append((t["at"], float(t["amount"])))

    def _withdrawal(self, t):
        self.cash -= abs(float(t["amount"]))
        self.flows.append((t["at"], -abs(float(t["amount"]))))
        self._cash_check(t)

    def _fee(self, t):
        a = abs(float(t["amount"]))
        self.cash -= a
        self.fees[t.get("symbol") or "account"] += a

    def _interest(self, t):
        self.cash += float(t["amount"])

    def _financing(self, t):
        self.cash -= abs(float(t["amount"]))
        self.fees["financing"] += abs(float(t["amount"]))

    def _order(self, t):
        pass                                             # order events are kept for the audit trail only

    def _void(self, t):
        pass                                             # handled in apply_all: the named record is skipped

    def _valuation(self, t):
        self.valuations.append(t)

    def _fill(self, t):
        key = t.get("broker_fill_id") or t.get("source_id")
        sig = (t["symbol"], t["side"], round(float(t["qty"]), 9), round(float(t["price"]), 6), t["at"][:19])
        # the same fill id twice is a duplicate; without a broker fill id, the same symbol, side, size, price and
        # second is treated as one (partial fills of one order carry their own ids, so they are never merged)
        if key in self.fills_seen or (not t.get("broker_fill_id") and sig in self.sigs_seen):
            self.errors.append(f"duplicate fill {key} ({t['symbol']} {t['side']} {t['qty']} @ {t['price']} {t['at']})")
            return
        self.fills_seen[key] = sig
        self.sigs_seen.add(sig)
        s = self.aliases.get(t["symbol"], t["symbol"])
        if s in self.delisted:
            self.errors.append(f"fill in {s} after its delisting on {self.delisted[s]['at'][:10]}")
        qty, px, fee = float(t["qty"]), float(t["price"]), float(t.get("fee") or 0)
        p = self.pos.setdefault(s, {"qty": 0.0, "avg": 0.0})
        q, avg = p["qty"], p["avg"]
        strat = (t.get("meta") or {}).get("strategy")
        if t["side"] == "buy":
            self.cash -= qty * px + fee
            if q < -QTY_TOL:                                   # covering a short
                cov = min(qty, -q)
                r = (avg - px) * cov
                self.realized[s] += r
                self.by_strategy[self.strategy_of.get(s) or strat or "unattributed"] += r
                q += cov
                rest = qty - cov
                if rest > QTY_TOL:
                    p["avg"], q = px, rest
                    self.strategy_of[s] = strat
                p["qty"] = q
            else:
                p["avg"] = (q * avg + qty * px) / (q + qty)
                p["qty"] = q + qty
                if q <= QTY_TOL:
                    self.strategy_of[s] = strat
        else:
            self.cash += qty * px - fee
            if q > QTY_TOL:                                    # selling a long
                sold = min(qty, q)
                r = (px - avg) * sold
                self.realized[s] += r
                self.by_strategy[self.strategy_of.get(s) or strat or "unattributed"] += r
                q -= sold
                rest = qty - sold
                if rest > QTY_TOL:
                    if self.policy.get("cash_only"):
                        self.errors.append(f"short sale of {s} in a cash-only account ({t['at']})")
                    p["avg"], q = px, -rest
                    self.strategy_of[s] = strat
                p["qty"] = q
            else:                                              # opening or adding to a short
                if self.policy.get("cash_only"):
                    self.errors.append(f"short sale of {s} in a cash-only account ({t['at']})")
                p["avg"] = (abs(q) * avg + qty * px) / (abs(q) + qty) if abs(q) > QTY_TOL else px
                p["qty"] = q - qty
                if abs(q) <= QTY_TOL:
                    self.strategy_of[s] = strat
        if fee:
            self.fees[s] += fee
            self.by_strategy[self.strategy_of.get(s) or strat or "unattributed"] -= fee
        if abs(p["qty"]) <= QTY_TOL:
            p["qty"], p["avg"] = 0.0, 0.0
        self._cash_check(t)

    def _cash_check(self, t):
        if self.policy.get("cash_only") and self.cash < -CASH_TOL:
            self.errors.append(f"cash {self.cash:,.2f} below zero in a cash-only account after {t['type']} {t.get('id') or t.get('source_id')}")

    def _dividend(self, t):
        s = self.aliases.get(t["symbol"], t["symbol"])
        ex = (t.get("ca") or {}).get("ex_date")
        held = self.held_at(s, ex_cutoff(ex)) if ex else self._qty(s)
        rate = (t.get("ca") or {}).get("rate")
        amt = float(t["amount"])
        if rate is not None:
            exp = round(float(rate) * held, 2)
            if abs(exp - round(amt, 2)) > max(CASH_TOL, 1e-6 * abs(exp)):
                self.errors.append(f"dividend on {s} of {amt:,.2f} does not equal rate {rate} x {held:g} shares held = {exp:,.2f}")
        if abs(held) <= QTY_TOL:
            self.errors.append(f"dividend on {s} ({amt:,.2f}) but no shares were held on its ex-date")
        if t.get("broker_credited", True):
            self.cash += amt
        else:
            self.receivable += amt
        self.dividends[s] += amt
        self.by_strategy[self.strategy_of.get(s) or "unattributed"] += amt

    def _ca_once(self, t) -> bool:
        cid = t.get("source_id") or t.get("id")
        if cid in self.applied_ca:
            self.errors.append(f"corporate action {cid} applied twice")
            return False
        self.applied_ca.add(cid)
        return True

    def _split(self, t):
        if not self._ca_once(t):
            return
        s, r = self.aliases.get(t["symbol"], t["symbol"]), float(t["ca"]["ratio"])
        p = self.pos.get(s)
        if p and abs(p["qty"]) > QTY_TOL:
            p["qty"] *= r                                # shares x ratio, average / ratio: cost and value unchanged
            p["avg"] /= r

    def _stock_dividend(self, t):
        if not self._ca_once(t):
            return
        s, d = self.aliases.get(t["symbol"], t["symbol"]), float(t["ca"]["ratio"])
        p = self.pos.get(s)
        if p and abs(p["qty"]) > QTY_TOL:
            p["qty"] *= (1 + d)
            p["avg"] /= (1 + d)

    def _ticker_change(self, t):
        if not self._ca_once(t):
            return
        old, new = t["symbol"], t["ca"]["new_symbol"]
        if old in self.pos:
            self.pos[new] = self.pos.pop(old)
            for d in (self.realized, self.fees, self.dividends):
                if old in d:
                    d[new] += d.pop(old)
            if old in self.strategy_of:
                self.strategy_of[new] = self.strategy_of.pop(old)
        self.aliases[old] = new

    def _merger_cash(self, t):
        if not self._ca_once(t):
            return
        s = self.aliases.get(t["symbol"], t["symbol"])
        p = self.pos.get(s)
        if not p or abs(p["qty"]) <= QTY_TOL:
            return
        cps = float(t["ca"]["cash_per_share"])
        self.realized[s] += (cps - p["avg"]) * p["qty"]
        self.by_strategy[self.strategy_of.get(s) or "unattributed"] += (cps - p["avg"]) * p["qty"]
        self.cash += cps * p["qty"]
        p["qty"], p["avg"] = 0.0, 0.0

    def _merger_stock(self, t):
        """Shares of the acquirer for each share held (plus any cash): the conversion rules of _convert_all."""
        if not self._ca_once(t):
            return
        ca = t["ca"]
        self._convert_all([{"symbol": t["symbol"], "legs": [{"new_symbol": ca["new_symbol"], "ratio": ca["ratio"], "cost_fraction": 1.0}],
                            "cash_per_share": ca.get("cash_per_share")}], "keep", "stock merger")

    def _spinoff(self, t):
        if not self._ca_once(t):
            return
        s = self.aliases.get(t["symbol"], t["symbol"])
        p = self.pos.get(s)
        if not p or abs(p["qty"]) <= QTY_TOL:
            return
        f = t["ca"].get("cost_fraction")
        if f is None:
            self.errors.append(f"spin-off from {s} into {t['ca'].get('new_symbol')}: the issuer's cost-allocation fraction is missing, "
                               "so the cost basis of both positions is unknown")
            return
        cost = p["qty"] * p["avg"]
        new_qty = p["qty"] * float(t["ca"]["ratio"])
        np_ = self.pos.setdefault(t["ca"]["new_symbol"], {"qty": 0.0, "avg": 0.0})
        np_["avg"] = (np_["qty"] * np_["avg"] + cost * float(f)) / (np_["qty"] + new_qty)
        np_["qty"] += new_qty
        p["avg"] = cost * (1 - float(f)) / p["qty"]

    def _share_class_change(self, t):
        """One class of an issuer becomes another (ratio new per old, optional cash per old share)."""
        if not self._ca_once(t):
            return
        ca = t["ca"]
        leg = {"new_symbol": ca["new_symbol"], "ratio": ca["ratio"], "cost_fraction": 1.0, "cash_in_lieu_price": ca.get("cash_in_lieu_price")}
        done = self._convert_all([{"symbol": t["symbol"], "legs": [leg], "cash_per_share": ca.get("cash_per_share")}],
                                 ca.get("fractional", "keep"), "share-class change")
        if done and ca["new_symbol"] != t["symbol"]:
            self.aliases[t["symbol"]] = ca["new_symbol"]

    def _reorganization(self, t):
        """One or more securities into one or more new ones (and/or cash), all conversions of the event at once."""
        if not self._ca_once(t):
            return
        ca = t["ca"]
        conv = ca.get("conversions") or [{"symbol": t["symbol"], "legs": ca.get("legs") or [], "cash_per_share": ca.get("cash_per_share")}]
        self._convert_all(conv, ca.get("fractional", "keep"), "reorganization")

    def _convert_all(self, conversions: list[dict], fractional: str, what: str) -> bool:
        """Phase 1 takes every converting position out; phase 2 pays the cash and books the new shares. Nothing is
        applied when a conversion cannot be costed (missing or inconsistent cost fractions)."""
        taken = []
        for c in conversions:
            s = self.aliases.get(c["symbol"], c["symbol"])
            p = self.pos.get(s)
            if not p or abs(p["qty"]) <= QTY_TOL:
                continue
            legs = c.get("legs") or []
            if len(legs) > 1 and any(l.get("cost_fraction") is None for l in legs):
                self.errors.append(f"{what} of {s} into {', '.join(l['new_symbol'] for l in legs)}: the issuer's cost-allocation "
                                   "fractions are missing (Form 8937), so the cost of the new positions is unknown: not applied")
                return False
            fr = [1.0] if len(legs) == 1 and legs[0].get("cost_fraction") is None else [float(l.get("cost_fraction") or 0) for l in legs]
            if legs and abs(sum(fr) - 1.0) > 1e-6:
                self.errors.append(f"{what} of {s}: cost fractions add up to {sum(fr):g}, not 1: not applied")
                return False
            taken.append((s, legs, fr, float(c.get("cash_per_share") or 0), p["qty"], p["qty"] * p["avg"], self.strategy_of.get(s)))
        for s, *_ in taken:
            self.pos[s] = {"qty": 0.0, "avg": 0.0}
        for s, legs, fr, cps, qty, cost, strat in taken:
            key = strat or "unattributed"
            cash = cps * qty
            carried = cost - cash
            if not legs:                                   # all cash: a sale of the whole position
                self.realized[s] += cash - cost
                self.by_strategy[key] += cash - cost
                carried = 0.0
            elif qty > 0 and carried < 0:                  # cash above the cost basis: the excess is a realised gain
                self.realized[s] += -carried
                self.by_strategy[key] += -carried
                carried = 0.0
            self.cash += cash
            for l, f in zip(legs, fr):
                new, nq, lc = l["new_symbol"], qty * float(l["ratio"]), carried * f
                if fractional == "cash_in_lieu" and qty > 0:
                    whole = math.floor(nq + 1e-9)
                    frac = nq - whole
                    if frac > 1e-9:
                        px = l.get("cash_in_lieu_price")
                        if px is None:
                            self.warnings.append(f"{what} of {s}: {frac:g} fractional {new} kept (no cash-in-lieu price given)")
                        else:
                            fc = lc * frac / nq
                            proceeds = frac * float(px)
                            self.cash += proceeds
                            self.realized[new] += proceeds - fc
                            self.by_strategy[key] += proceeds - fc
                            lc -= fc
                            nq = whole
                np_ = self.pos.setdefault(new, {"qty": 0.0, "avg": 0.0})
                tot = np_["qty"] * np_["avg"] + lc
                np_["qty"] += nq
                np_["avg"] = tot / np_["qty"] if abs(np_["qty"]) > QTY_TOL else 0.0
                if strat:
                    self.strategy_of[new] = strat
        return bool(taken)

    def _delisting(self, t):
        if not self._ca_once(t):
            return
        s = self.aliases.get(t["symbol"], t["symbol"])
        self.delisted[s] = {"at": t["at"], "last_price": float((t.get("ca") or {}).get("last_price") or 0.0),
                            "worthless": bool((t.get("ca") or {}).get("worthless"))}

    # ------------------------------------------------------------------------------------------------ views
    def positions(self) -> dict:
        return {s: dict(p) for s, p in self.pos.items() if abs(p["qty"]) > QTY_TOL}

    def value(self, marks: dict) -> dict:
        """Valuation at marks {symbol: price}. Missing marks are reported, never guessed (delisted: last price or 0)."""
        out, missing = {}, []
        mv = gross = unreal = 0.0
        for s, p in self.positions().items():
            if s in self.delisted:
                px = 0.0 if self.delisted[s]["worthless"] else self.delisted[s]["last_price"]
            else:
                px = marks.get(s)
            if px is None:
                missing.append(s)
                continue
            v = p["qty"] * float(px)
            mv += v
            gross += abs(v)
            unreal += (float(px) - p["avg"]) * p["qty"]
            out[s] = {"qty": p["qty"], "avg": p["avg"], "price": float(px), "value": v, "unrealized": (float(px) - p["avg"]) * p["qty"]}
        nav = self.cash + mv
        return {"complete": not missing, "cash": self.cash, "positions": out, "market_value": mv, "nav_broker_view": nav,
                "nav_economic": nav + self.receivable, "receivable_dividends": self.receivable, "gross_exposure": gross,
                "net_exposure": mv, "unrealized": unreal, "realized": sum(self.realized.values()),
                "fees": sum(self.fees.values()), "dividends": sum(self.dividends.values()), "missing_marks": missing}


# ------------------------------------------------------------------------------------------------ independent checks
def independent_cash(txs: list[dict]) -> float:
    """Cash recomputed by a separate, simple path (sum of signed cash effects), to cross-check Book.cash."""
    c, seen = 0.0, set()
    voided = {t["ref"] for t in txs if t["type"] == "VOID"}
    for t in txs:
        if t.get("id") in voided:
            continue
        k = t["type"]
        key = t.get("broker_fill_id") or t.get("source_id") or t.get("id")
        if k == "FILL":
            if key in seen:
                continue
            seen.add(key)
            gross = float(t["qty"]) * float(t["price"])
            c += (-gross if t["side"] == "buy" else gross) - float(t.get("fee") or 0)
        elif k in ("DEPOSIT", "INTEREST"):
            c += float(t["amount"])
        elif k in ("WITHDRAWAL", "FEE", "FINANCING"):
            c -= abs(float(t["amount"]))
        elif k == "DIVIDEND" and t.get("broker_credited", True):
            c += float(t["amount"])
    return c


def reconcile(book: Book, broker: dict, txs: list[dict], tol_cash: float = CASH_TOL, explained: dict | None = None) -> dict:
    """Compare the ledger with the broker's own account report {cash, equity, positions: {sym: {qty, avg}}, marks}.
    `explained` lists known, documented differences (for example fees the fills do not itemise). Any other difference
    is an error, and an error withholds performance claims."""
    errs = list(book.errors)
    checks = []
    ic = independent_cash(txs)
    checks.append(("ledger cash = independently recomputed cash", abs(ic - book.cash) <= tol_cash, f"{book.cash:,.2f} vs {ic:,.2f}"))
    pos_b = {s: v for s, v in (broker.get("positions") or {}).items()}
    mine = book.positions()
    for s in sorted(set(pos_b) | set(mine)):
        a, b = mine.get(s, {"qty": 0.0, "avg": 0.0}), pos_b.get(s, {"qty": 0.0, "avg": 0.0})
        ok = abs(a["qty"] - float(b["qty"])) <= max(QTY_TOL, 1e-9 * abs(a["qty"]))
        checks.append((f"{s} shares match the broker", ok, f"{a['qty']:g} vs {float(b['qty']):g}"))
        if b.get("avg") is not None and abs(a["qty"]) > QTY_TOL:
            okp = abs(a["avg"] - float(b["avg"])) <= max(1e-4, 1e-6 * abs(a["avg"]))
            checks.append((f"{s} average cost matches the broker", okp, f"{a['avg']:.6f} vs {float(b['avg']):.6f}"))
    if broker.get("cash") is not None:
        d = float(broker["cash"]) - book.cash
        expl = sum((explained or {}).values())
        ok = abs(d - expl) <= tol_cash
        checks.append(("cash matches the broker" + (" after the documented differences" if explained else ""), ok,
                       f"ledger {book.cash:,.2f}, broker {float(broker['cash']):,.2f}, difference {d:+,.2f}"
                       + (f", documented {expl:+,.2f} ({'; '.join(explained)})" if explained else "")))
    if broker.get("equity") is not None and broker.get("marks"):
        v = book.value(broker["marks"])
        if not v["complete"]:
            errs.append(f"no mark for {', '.join(v['missing_marks'])}: NAV cannot be checked")
        d = float(broker["equity"]) - v["nav_broker_view"]
        expl = sum((explained or {}).values())
        checks.append(("NAV (broker view) matches the broker's equity", abs(d - expl) <= tol_cash + 0.01 * len(mine),
                       f"ledger {v['nav_broker_view']:,.2f}, broker {float(broker['equity']):,.2f}, difference {d:+,.2f}"))
    for name, ok, detail in checks:
        if not ok:
            errs.append(f"{name}: {detail}")
    return {"ok": not errs, "checks": [{"check": n, "ok": ok, "detail": d} for n, ok, d in checks], "errors": errs,
            "warnings": list(book.warnings),
            "status": "RECONCILED" if not errs else "RECONCILIATION FAILED: performance claims withheld"}


def twr(navs: list[tuple[str, float]], flows: list[tuple[str, float]]) -> dict:
    """Time-weighted return between valuation points; an external flow is counted at the start of the period it falls
    in (deposits do not count as gains). Returns the cumulative return, per-period returns and the worst drawdown."""
    if len(navs) < 2:
        return {"cumulative": None, "periods": [], "max_drawdown": None, "note": "fewer than two valuations"}
    navs = sorted(navs)
    idx, peak, mdd, per = 1.0, 1.0, 0.0, []
    for (t0, v0), (t1, v1) in zip(navs, navs[1:]):
        f = sum(a for t, a in flows if t0 < t <= t1)
        base = v0 + f
        r = v1 / base - 1 if base else 0.0
        idx *= 1 + r
        peak = max(peak, idx)
        mdd = min(mdd, idx / peak - 1)
        per.append({"from": t0, "to": t1, "return": r, "flow": f})
    return {"cumulative": idx - 1, "periods": per, "max_drawdown": mdd}


def performance(book: Book, rec: dict, navs, flows) -> dict:
    """Performance only when the ledger reconciles."""
    if not rec["ok"]:
        return {"status": "WITHHELD", "why": rec["errors"]}
    return {"status": "RECONCILED", **twr(navs, flows)}


def attribution(book: Book, marks: dict, classes: dict | None = None) -> dict:
    """P&L by security (realised + unrealised + dividends - fees), by asset class, by strategy; concentration."""
    v = book.value(marks)
    by_sec = defaultdict(float)
    for s, r in book.realized.items():
        by_sec[s] += r
    for s, p in v["positions"].items():
        by_sec[s] += p["unrealized"]
    for s, d in book.dividends.items():
        by_sec[s] += d
    for s, f in book.fees.items():
        by_sec[s] -= f
    by_class = defaultdict(float)
    for s, x in by_sec.items():
        by_class[(classes or {}).get(s, "unclassified")] += x
    by_strat = defaultdict(float, book.by_strategy)          # realised, dividends and fees ...
    for s, p in v["positions"].items():                     # ... plus the open positions' unrealised P&L
        by_strat[book.strategy_of.get(s) or "unattributed"] += p["unrealized"]
    nav = v["nav_economic"]
    weights = {s: p["value"] / nav for s, p in v["positions"].items()} if nav else {}
    return {"by_security": dict(by_sec), "by_asset_class": dict(by_class), "by_strategy": dict(by_strat),
            "fees": v["fees"], "dividends": v["dividends"], "max_weight": max(weights.values(), default=0.0),
            "weights": weights, "note": "accounting P&L from the ledger, not a strategy's modelled expectation"}


def money(x: float) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:,.2f}"
