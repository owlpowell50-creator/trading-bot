"""
bot/reality/secmaster.py - Financial Brain 56.0: who issued what, under which ticker, when; and what happened to it.

An ISSUER is a company or a fund trust (SEC CIK). A SECURITY is one tradable line of it (a share class, an ETF, an
index level that is not tradable). A ticker belongs to a security only for a span of dates: tickers are reused and
changed, so a ticker is never an identity. A company's NAME change is an issuer event; a TICKER change is a security
event; they are kept apart (Facebook became Meta Platforms in October 2021 but its shares traded as FB until June 2022).

Corporate actions are events on a security, each with its source and the source's own id. They are turned into
ledger transactions (bot/reality/ledger.py) whose ids come from that source id, so an action is applied once however
often it is fed. Price series keep the unadjusted source prices; adjusted series are derived next to them with the
factors that were used.

Share-class changes and reorganizations (Financial Brain 56.0):
  share_class_change  one class of an issuer becomes another class of the SAME issuer (with or without cash). Alpaca
                      reports these as stock mergers; a merger whose two CUSIPs share the 6-character issuer number is
                      re-typed as a share-class change (the CUSIP issuer number is the source-backed test).
  reorganization      one or more securities become one or more new securities of a new or reorganised issuer on one
                      date (unit splits, split-offs, a holding company swapped into its listed subsidiary). Conversions
                      of one event are grouped, so a ticker that the new security takes over (SIRI on 9 Sept 2024)
                      is converted once, and the old security keeps its own history under its own id.
Both end the old security's listing ('converted', never 'dropped': it stays in the universe on earlier dates) and
start the new one's on the effective date when it is a new issue.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from ..data import ROOT

ASSET_CLASSES = ("common stock", "preferred stock", "ETF", "ETN", "index", "bond", "fund")
CA_TYPES = ("forward_split", "reverse_split", "cash_dividend", "stock_dividend", "cash_merger", "stock_merger",
            "stock_and_cash_merger", "spin_off", "name_change", "symbol_change", "delisting", "suspension",
            "share_class_change", "reorganization", "worthless_removal", "redemption")
FILE = ROOT / "state" / "reality" / "secmaster.json"


class Master:
    def __init__(self, issuers: dict | None = None, securities: dict | None = None, actions: list | None = None):
        self.issuers = dict(issuers or {})
        self.securities = dict(securities or {})
        self.actions = []
        self._ids = set()
        for a in actions or []:
            self.add_action(a)

    # ------------------------------------------------------------------------------------------------ building
    def add_issuer(self, issuer_id: str, name: str, source: str, former_names=None, **kw) -> dict:
        i = {"issuer_id": issuer_id, "name": name, "former_names": list(former_names or []), "source": source, **kw}
        self.issuers[issuer_id] = i
        return i

    def add_security(self, security_id: str, issuer_id: str | None, asset_class: str, ticker: str, listed_from: str | None,
                     source: str, share_class: str | None = None, exchange: str | None = None, **kw) -> dict:
        if asset_class not in ASSET_CLASSES:
            raise ValueError(f"asset class {asset_class!r}")
        s = {"security_id": security_id, "issuer_id": issuer_id, "asset_class": asset_class, "share_class": share_class,
             "listings": [{"ticker": ticker, "exchange": exchange, "from": listed_from, "to": None}], "status": "active",
             "delisted_on": None, "source": source, **kw}
        self.securities[security_id] = s
        return s

    def add_action(self, a: dict) -> bool:
        """Add one source-backed corporate action; the same source id twice is ignored (returns False)."""
        if a.get("type") not in CA_TYPES:
            raise ValueError(f"corporate action type {a.get('type')!r}")
        if not a.get("source") or not a.get("source_id"):
            raise ValueError("a corporate action needs its source and the source's id")
        k = (a["source"], a["source_id"])
        if k in self._ids:
            return False
        self._ids.add(k)
        self.actions.append(a)
        self._apply_listing_effect(a)
        return True

    def _apply_listing_effect(self, a: dict) -> None:
        s = self.securities.get(a.get("security_id"))
        if not s:
            return
        d = a.get("effective_date") or a.get("ex_date")
        if a["type"] == "symbol_change" and a.get("new_symbol"):
            cur = s["listings"][-1]
            if cur["ticker"] != a["new_symbol"]:
                cur["to"] = d
                s["listings"].append({"ticker": a["new_symbol"], "exchange": cur.get("exchange"), "from": d, "to": None})
        elif a["type"] in ("delisting", "cash_merger", "stock_merger", "stock_and_cash_merger", "worthless_removal", "redemption"):
            s["listings"][-1]["to"] = d
            s["status"], s["delisted_on"] = "delisted", d
        elif a["type"] in ("share_class_change", "reorganization"):
            s["listings"][-1]["to"] = d
            s["status"], s["delisted_on"] = "converted", d
            s["converted_into"] = a.get("new_security_id") or a.get("new_symbol") or [l.get("new_symbol") for l in a.get("legs") or []]
            for nid in [a.get("new_security_id")] + [l.get("new_security_id") for l in a.get("legs") or []]:
                ns = self.securities.get(nid) if nid else None
                if ns and ns["listings"][0]["from"] is None and a.get("new_issue"):
                    ns["listings"][0]["from"] = d
        elif a["type"] == "suspension":
            s.setdefault("suspensions", []).append({"from": d, "to": a.get("end_date")})
        elif a["type"] == "name_change" and a.get("new_name"):
            iss = self.issuers.get(s.get("issuer_id"))
            if iss:
                iss["former_names"].append({"name": iss["name"], "to": d})
                iss["name"] = a["new_name"]

    # ------------------------------------------------------------------------------------------------ queries
    def resolve(self, ticker: str, on: str) -> dict | None:
        """The security that traded under `ticker` on date `on` (ISO). A listing runs from its 'from' date up to,
        not including, its 'to' date."""
        hits = []
        for s in self.securities.values():
            for l in s["listings"]:
                if l["ticker"] == ticker and (l["from"] is None or l["from"] <= on) and (l["to"] is None or on < l["to"]):
                    hits.append(s)
        if len(hits) > 1:
            raise LookupError(f"ticker {ticker} on {on} matches {len(hits)} securities: {[h['security_id'] for h in hits]}")
        return hits[0] if hits else None

    def ticker_on(self, security_id: str, on: str) -> str | None:
        for l in self.securities[security_id]["listings"]:
            if (l["from"] is None or l["from"] <= on) and (l["to"] is None or on < l["to"]):
                return l["ticker"]
        return None

    def universe(self, on: str, asset_classes=None) -> list[dict]:
        """Securities listed on date `on`, INCLUDING those delisted later (no survivorship filter)."""
        out = []
        for s in self.securities.values():
            if asset_classes and s["asset_class"] not in asset_classes:
                continue
            first = s["listings"][0]["from"]
            last_to = s["listings"][-1]["to"]
            if (first is None or first <= on) and (last_to is None or on < last_to):
                out.append(s)
        return out

    def securities_of(self, issuer_id: str) -> list[dict]:
        return [s for s in self.securities.values() if s.get("issuer_id") == issuer_id]

    def actions_for(self, security_id: str, start: str | None = None, end: str | None = None, types=None) -> list[dict]:
        out = [a for a in self.actions if a.get("security_id") == security_id
               and (start is None or (a.get("ex_date") or a.get("effective_date") or "") >= start)
               and (end is None or (a.get("ex_date") or a.get("effective_date") or "") <= end)
               and (types is None or a["type"] in types)]
        return sorted(out, key=lambda a: a.get("ex_date") or a.get("effective_date") or "")

    def split_factor(self, security_id: str, after: str, upto: str) -> float:
        """Product of split ratios (new shares per old) with ex-date in (after, upto]."""
        f = 1.0
        for a in self.actions_for(security_id, types=("forward_split", "reverse_split", "stock_dividend")):
            d = a.get("ex_date") or a.get("effective_date")
            if after < d <= upto:
                f *= float(a["ratio"]) if a["type"] != "stock_dividend" else (1 + float(a["ratio"]))
        return f

    def recast_per_share(self, value: float, security_id: str, reported_on: str, as_of: str) -> float:
        """A per-share number reported on `reported_on`, expressed in shares as of `as_of` (later splits divide it)."""
        return value / self.split_factor(security_id, reported_on, as_of)

    def classify_revision(self, security_id: str, value_then: float, value_now: float, then: str, now: str,
                          per_share: bool | None = None, kind: str | None = None, tol: float = 0.006) -> str:
        """Why a reported value changed between two filings. kind: 'per_share' (EPS), 'shares' (share counts) or
        'amount' (dollars). Splits between the filings explain per-share and share-count changes; an exact factor of
        1,000 is a scale (units) change in the tagging; a change under 0.1% to a rounder number is rounding; anything
        else is a restatement or correction and stays one until a filing says otherwise."""
        kind = kind or ("per_share" if per_share else "amount")
        if value_then == value_now:
            return "unchanged"
        f = self.split_factor(security_id, then, now)
        if kind == "per_share" and f != 1.0 and value_now and abs(value_then / f - value_now) <= tol * abs(value_now) + 0.005:
            return f"split recast (x{f:g})"
        if kind == "shares" and f != 1.0 and value_now and abs(value_then * f - value_now) <= tol * abs(value_now):
            return f"split recast (share count x{f:g})"
        if value_now and value_then:
            r = value_then / value_now
            for k in (1000.0, 0.001, 1e6, 1e-6):
                if abs(r - k) <= 1e-9 * k + 1e-12 * k:
                    return f"scale change (x{1 / k:g}): the later filing tagged the number in other units"
            if abs(value_then - value_now) <= 0.001 * abs(value_then) and (value_now % 1_000_000 == 0 or value_then % 1_000_000 == 0):
                return "rounding (the later filing rounds to millions)"
        return "restatement or correction"

    # ------------------------------------------------------------------------------------------------ prices
    def adjusted(self, security_id: str, raw: list[dict], method: str = "split") -> list[dict]:
        """Back-adjusted closes next to the raw ones. raw: [{date, close}] oldest first, UNADJUSTED. 'split' divides
        prices before each split by its ratio; 'total_return' also reinvests cash dividends on their ex-date."""
        acts = self.actions_for(security_id)
        out = [dict(r, raw_close=r["close"], factor=1.0) for r in raw]
        for a in acts:
            d = a.get("ex_date") or a.get("effective_date")
            if a["type"] in ("forward_split", "reverse_split"):
                f = 1.0 / float(a["ratio"])
            elif a["type"] == "stock_dividend":
                f = 1.0 / (1 + float(a["ratio"]))
            elif a["type"] == "cash_dividend" and method == "total_return":
                prev = [r for r in raw if r["date"] < d]
                if not prev:
                    continue
                f = 1.0 - float(a["rate"]) / float(prev[-1]["close"])
            else:
                continue
            for r in out:
                if r["date"] < d:
                    r["factor"] *= f
        for r in out:
            r["close"] = r["raw_close"] * r["factor"]
            r["adjustment"] = method
        return out

    # ------------------------------------------------------------------------------------------------ ledger
    def ledger_transaction(self, a: dict, held_symbol: str) -> dict | None:
        """The ledger transaction for a corporate action on a holding. Cash dividends need the share count, so
        they are left to the account's own dividend records; everything that changes shares or ownership is here."""
        at = f"{a.get('ex_date') or a.get('effective_date')}T09:00:00Z"
        base = {"at": at, "symbol": held_symbol, "source_id": f"{a['source']}:{a['source_id']}",
                "meta": {"evidence": a["source"], "corporate_action": a["type"]}}
        t = a["type"]
        if t in ("forward_split", "reverse_split"):
            return {**base, "type": "SPLIT", "ca": {"ratio": float(a["ratio"])}}
        if t == "stock_dividend":
            return {**base, "type": "STOCK_DIVIDEND", "ca": {"ratio": float(a["ratio"])}}
        if t == "symbol_change":
            return {**base, "type": "TICKER_CHANGE", "ca": {"new_symbol": a["new_symbol"]}}
        if t == "cash_merger":
            return {**base, "type": "MERGER_CASH", "ca": {"cash_per_share": float(a["cash_per_share"])}}
        if t in ("stock_merger", "stock_and_cash_merger"):
            return {**base, "type": "MERGER_STOCK", "ca": {"new_symbol": a["new_symbol"], "ratio": float(a["ratio"]),
                                                           "cash_per_share": float(a.get("cash_per_share") or 0)}}
        if t == "spin_off":
            return {**base, "type": "SPINOFF", "ca": {"new_symbol": a["new_symbol"], "ratio": float(a["ratio"]),
                                                      "cost_fraction": a.get("cost_fraction")}}
        if t in ("delisting", "worthless_removal"):
            return {**base, "type": "DELISTING", "ca": {"last_price": a.get("last_price"), "worthless": t == "worthless_removal"}}
        if t == "share_class_change":
            return {**base, "type": "SHARE_CLASS_CHANGE", "ca": {"new_symbol": a["new_symbol"], "ratio": float(a["ratio"]),
                                                                 "cash_per_share": float(a.get("cash_per_share") or 0),
                                                                 "fractional": a.get("fractional", "keep"),
                                                                 "cash_in_lieu_price": a.get("cash_in_lieu_price")}}
        if t == "reorganization":
            legs = a.get("legs") or [{"new_symbol": a["new_symbol"], "ratio": float(a["ratio"])}]
            return {**base, "type": "REORGANIZATION", "ca": {"legs": [{k: l.get(k) for k in ("new_symbol", "ratio", "cost_fraction",
                                                                                            "cash_in_lieu_price")} for l in legs],
                                                             "cash_per_share": float(a.get("cash_per_share") or 0),
                                                             "fractional": a.get("fractional", "keep")}}
        return None

    def group_transaction(self, group: dict, held: list[str]) -> dict | None:
        """One REORGANIZATION transaction for every converting security of a grouped event that the account holds,
        so all of them convert together (see reorganization_groups)."""
        conv = []
        for a in group["actions"]:
            if a["symbol"] not in held:
                continue
            legs = a.get("legs") or [{"new_symbol": a["new_symbol"], "ratio": float(a["ratio"])}]
            conv.append({"symbol": a["symbol"], "legs": legs, "cash_per_share": float(a.get("cash_per_share") or 0)})
        if not conv:
            return None
        return {"type": "REORGANIZATION", "at": f"{group['effective_date']}T09:00:00Z", "symbol": conv[0]["symbol"],
                "source_id": "group:" + "+".join(sorted(f"{a['source']}:{a['source_id']}" for a in group["actions"])),
                "ca": {"conversions": conv, "fractional": group.get("fractional", "keep")},
                "meta": {"evidence": "; ".join(sorted({a["source"] for a in group["actions"]})), "corporate_action": "reorganization (grouped)"}}

    # ------------------------------------------------------------------------------------------------ storage
    def to_json(self) -> dict:
        return {"issuers": self.issuers, "securities": self.securities, "actions": self.actions}

    @classmethod
    def load(cls, path: Path | None = None) -> "Master":
        try:
            d = json.loads((path or FILE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        return cls(d.get("issuers"), d.get("securities"), d.get("actions"))


# ---------------------------------------------------------------------------------------------------- Alpaca source
def actions_from_alpaca(payload: dict, sec_of_symbol) -> tuple[list[dict], list[str]]:
    """Alpaca GET /v1/corporate-actions -> source-backed actions. sec_of_symbol(symbol, date) -> security_id or None.
    Returns (actions, problems): an action whose security is unknown is reported, never guessed."""
    out, probs = [], []
    src = "Alpaca corporate actions"

    def sid(sym, d):
        s = sec_of_symbol(sym, d)
        if not s:
            probs.append(f"no security for {sym} on {d}")
        return s

    acts = payload.get("actions") or payload.get("corporate_actions") or {}
    for it in acts.get("forward_splits", []) + acts.get("reverse_splits", []):
        rev = float(it["new_rate"]) < float(it["old_rate"])
        out.append({"type": "reverse_split" if rev else "forward_split", "security_id": sid(it["symbol"], it["ex_date"]),
                    "symbol": it["symbol"], "ex_date": it["ex_date"], "record_date": it.get("record_date"),
                    "payable_date": it.get("payable_date"), "ratio": float(it["new_rate"]) / float(it["old_rate"]),
                    "old_cusip": it.get("old_cusip"), "new_cusip": it.get("new_cusip"), "source": src, "source_id": it["id"]})
    for it in acts.get("cash_dividends", []):
        out.append({"type": "cash_dividend", "security_id": sid(it["symbol"], it["ex_date"]), "symbol": it["symbol"],
                    "ex_date": it["ex_date"], "record_date": it.get("record_date"), "payable_date": it.get("payable_date"),
                    "rate": float(it["rate"]), "special": it.get("special"), "source": src, "source_id": it["id"]})
    for it in acts.get("stock_dividends", []):
        out.append({"type": "stock_dividend", "security_id": sid(it["symbol"], it["ex_date"]), "symbol": it["symbol"],
                    "ex_date": it["ex_date"], "ratio": float(it["rate"]), "source": src, "source_id": it["id"]})
    for it in acts.get("name_changes", []):
        d = it.get("process_date")
        out.append({"type": "symbol_change", "security_id": sid(it["old_symbol"], d), "symbol": it["old_symbol"],
                    "new_symbol": it["new_symbol"], "effective_date": d, "source": src, "source_id": it["id"]})
    for it in acts.get("cash_mergers", []):
        d = it.get("effective_date") or it.get("process_date")
        out.append({"type": "cash_merger", "security_id": sid(it["acquiree_symbol"], d), "symbol": it["acquiree_symbol"],
                    "acquirer": it.get("acquirer_symbol"), "cash_per_share": float(it["rate"]), "effective_date": d,
                    "source": src, "source_id": it["id"]})
    for k in ("stock_mergers", "stock_and_cash_mergers"):
        for it in acts.get(k, []):
            d = it.get("effective_date") or it.get("process_date")
            typ = "stock_merger" if k == "stock_mergers" else "stock_and_cash_merger"
            if same_issuer(it.get("acquirer_cusip"), it.get("acquiree_cusip")):
                typ = "share_class_change"                  # one issuer's class into another class of the same issuer
            out.append({"type": typ, "security_id": sid(it["acquiree_symbol"], d), "symbol": it["acquiree_symbol"], "new_symbol": it["acquirer_symbol"],
                        "ratio": float(it["acquirer_rate"]) / float(it.get("acquiree_rate") or 1),
                        "cash_per_share": float(it.get("cash_rate") or 0), "effective_date": d, "source": src, "source_id": it["id"],
                        "old_cusip": it.get("acquiree_cusip"), "new_cusip": it.get("acquirer_cusip"), "alpaca_type": k})
    for it in acts.get("unit_splits", []):
        d = it.get("effective_date") or it.get("process_date")
        old_rate = float(it.get("old_rate") or 1)
        legs = [{"new_symbol": it["new_symbol"], "ratio": float(it["new_rate"]) / old_rate, "cost_fraction": None, "new_cusip": it.get("new_cusip")}]
        if it.get("alternate_symbol"):
            legs.append({"new_symbol": it["alternate_symbol"], "ratio": float(it.get("alternate_rate") or 0) / old_rate, "cost_fraction": None,
                         "new_cusip": it.get("alternate_cusip")})
        out.append({"type": "reorganization", "security_id": sid(it["old_symbol"], d), "symbol": it["old_symbol"], "legs": legs,
                    "effective_date": d, "source": src, "source_id": it["id"], "alpaca_type": "unit_splits",
                    "note": "unit split: the cost split between the share and the warrant needs their relative values (issuer or first prices)"})
    for it in acts.get("spin_offs", []):
        out.append({"type": "spin_off", "security_id": sid(it["source_symbol"], it["ex_date"]), "symbol": it["source_symbol"],
                    "new_symbol": it["new_symbol"], "ratio": float(it["new_rate"]) / float(it.get("source_rate") or 1),
                    "ex_date": it["ex_date"], "cost_fraction": None, "source": src, "source_id": it["id"],
                    "note": "the cost-allocation fraction comes from the issuer's Form 8937, not from Alpaca"})
    for it in acts.get("worthless_removals", []):
        d = it.get("process_date")
        out.append({"type": "worthless_removal", "security_id": sid(it["symbol"], d), "symbol": it["symbol"],
                    "effective_date": d, "source": src, "source_id": it["id"]})
    for it in acts.get("redemptions", []):
        d = it.get("process_date")
        out.append({"type": "redemption", "security_id": sid(it["symbol"], d), "symbol": it["symbol"], "rate": float(it.get("rate") or 0),
                    "effective_date": d, "source": src, "source_id": it["id"]})
    # Alpaca can report one conversion twice: a stock merger into a NEW CUSIP and, on the same date, a split of the old
    # CUSIP into that new one (Sirius XM, 10 Sept 2024: merger x0.1 and reverse split 10:1). Applied twice, 100 shares
    # would become 1 instead of 10. The split is dropped and the reason kept.
    conv = {(a.get("old_cusip"), a.get("effective_date")) for a in out
            if a["type"] in ("stock_merger", "stock_and_cash_merger", "share_class_change", "reorganization") and a.get("old_cusip")}
    kept = []
    for a in out:
        if a["type"] in ("forward_split", "reverse_split") and a.get("old_cusip") and a.get("new_cusip") \
                and a["old_cusip"] != a["new_cusip"] and (a["old_cusip"], a["ex_date"]) in conv:
            probs.append(f"duplicate: {a['type']} of {a['symbol']} on {a['ex_date']} (CUSIP {a['old_cusip']} -> {a['new_cusip']}) is the "
                         "same conversion as the stock merger of that CUSIP on that date; counted once, as the merger")
            continue
        kept.append(a)
    return [a for a in kept if a["security_id"]], probs


def same_issuer(cusip_a: str | None, cusip_b: str | None) -> bool:
    """CUSIP characters 1-6 are the issuer number: two securities with the same six are classes of one issuer."""
    return bool(cusip_a and cusip_b and len(cusip_a) >= 6 and len(cusip_b) >= 6 and cusip_a[:6] == cusip_b[:6])


def reorganization_groups(actions: list[dict]) -> list[dict]:
    """Conversions that belong to one event: same effective date and same new security, from two or more old
    securities, or where the new security took over one of the old tickers. Each group is re-typed 'reorganization'
    unless it is a single share-class change."""
    by = {}
    for a in actions:
        if a["type"] not in ("stock_merger", "stock_and_cash_merger", "share_class_change", "reorganization") or not a.get("new_symbol"):
            continue
        by.setdefault((a.get("effective_date"), a["new_symbol"]), []).append(a)
    out = []
    for (d, new), acts in sorted(by.items(), key=lambda x: (x[0][0] or "", x[0][1])):
        olds = {a["symbol"] for a in acts}
        reuse = new in olds
        if len(olds) >= 2 or reuse:
            out.append({"effective_date": d, "new_symbol": new, "old_symbols": sorted(olds), "ticker_reused": reuse,
                        "actions": acts, "type": "reorganization"})
    return out


def mark_groups(actions: list[dict]) -> list[dict]:
    """Re-type the conversions that belong to a grouped event as 'reorganization' (Alpaca's own type is kept in
    'alpaca_type'); returns the groups."""
    groups = reorganization_groups(actions)
    for g in groups:
        for a in g["actions"]:
            if a["type"] != "share_class_change":
                a["type"] = "reorganization"
            a["group"] = f"{g['effective_date']}:{g['new_symbol']}"
    return groups


def bots_master(ca_payload: dict | None = None) -> tuple[Master, list[str]]:
    """The securities the two paper bots trade, as a master: the long-term funds, SPY/QQQ and the day trader's stocks.
    Issuer CIKs come from tools/ciks.tsv (SEC); funds are ETFs whose issuer is their trust (not recorded here)."""
    from ..config import US_INSTRUMENTS
    m = Master()
    ciks = {}
    try:
        for line in (ROOT / "tools" / "ciks.tsv").read_text(encoding="utf-8").splitlines():
            c, t = line.split("\t")
            ciks[t] = c
    except (OSError, ValueError):
        pass
    for k, v in US_INSTRUMENTS.items():
        m.add_security(f"ETF:{v['symbol']}", None, "ETF", v["symbol"], None, "bot/config.py US_INSTRUMENTS", name=v["name"])
    for sym, name in (("SPY", "SPDR S&P 500 ETF Trust"), ("QQQ", "Invesco QQQ Trust")):
        m.add_security(f"ETF:{sym}", None, "ETF", sym, None, "day trader universe", name=name)
    for sym in ("COST", "V"):
        cik = ciks.get(sym)
        iid = f"CIK{cik}" if cik else None
        if iid:
            m.add_issuer(iid, sym, "tools/ciks.tsv (SEC company tickers)")
        m.add_security(f"EQ:{iid or sym}:common", iid, "common stock", sym, None, "day trader trades; CIK from tools/ciks.tsv")
    probs = []
    if ca_payload:
        acts, probs = actions_from_alpaca(ca_payload, lambda s, d: (m.resolve(s, d) or {}).get("security_id"))
        mark_groups(acts)
        for a in acts:
            m.add_action(a)
    return m, probs


# ---------------------------------------------------------------------------------------------------- validation
# Real securities used to validate the master against source data (Alpaca corporate actions 2020-2026, SEC EDGAR
# submissions). CUSIPs and dates come from those sources, not from memory: build_validation() reads them.
VALIDATION_SECURITIES = {
    "30303M102": ("CIK0001326801", "common stock", "Class A", "Meta Platforms (formerly Facebook)"),
    "53656F417": (None, "ETF", None, "Roundhill Ball Metaverse ETF"),
    "02079K305": ("CIK0001652044", "common stock", "Class A", "Alphabet Class A"),
    "02079K107": ("CIK0001652044", "common stock", "Class C", "Alphabet Class C"),
    "67066G104": ("CIK0001045810", "common stock", None, "NVIDIA"),
    "M51363113": (None, "common stock", None, "Mellanox Technologies"),
    "90184L102": ("CIK0001418091", "common stock", None, "Twitter"),
    "037833100": ("CIK0000320193", "common stock", None, "Apple"),
}


def build_validation(ca_payload: dict, issuers_payload: dict | None = None) -> tuple[Master, list[str]]:
    """A master of the validation securities, built from the corporate-action records themselves: each CUSIP's
    first ticker is the one it had at the start of the window; name changes move it."""
    acts = ca_payload.get("actions") or {}
    first_ticker = {}
    for it in acts.get("name_changes", []):
        first_ticker.setdefault(it["old_cusip"], (it["process_date"], it["old_symbol"]))
    for k in ("forward_splits", "reverse_splits", "cash_dividends"):
        for it in acts.get(k, []):
            c, d = it.get("cusip"), it.get("ex_date")
            if c and (c not in first_ticker or d < first_ticker[c][0]):
                if c not in {x["old_cusip"] for x in acts.get("name_changes", [])}:
                    first_ticker[c] = (d, it["symbol"])
    for it in acts.get("cash_mergers", []):
        first_ticker.setdefault(it["acquiree_cusip"], (it["effective_date"], it["acquiree_symbol"]))
    m = Master()
    for iss_sym, v in ((issuers_payload or {}).get("issuers") or {}).items():
        if v.get("cik"):
            m.add_issuer(f"CIK{int(v['cik']):010d}", v.get("name"), "SEC EDGAR submissions",
                         former_names=v.get("formerNames") or [], tickers=v.get("tickers"))
    for cusip, (iid, cls, share_class, name) in VALIDATION_SECURITIES.items():
        if cusip in first_ticker:
            m.add_security(f"CUSIP:{cusip}", iid, cls, first_ticker[cusip][1], None, "Alpaca corporate actions (ticker at the "
                           "start of the 2020-2026 window)", share_class=share_class, name=name, cusip=cusip)
    probs = []
    for k, items in acts.items():
        for it in items:
            c = it.get("cusip") or it.get("old_cusip") or it.get("acquiree_cusip")
            sid = f"CUSIP:{c}" if c and f"CUSIP:{c}" in m.securities else None
            if not sid:
                continue
            if k in ("forward_splits", "reverse_splits"):
                a = {"type": "reverse_split" if float(it["new_rate"]) < float(it["old_rate"]) else "forward_split",
                     "ratio": float(it["new_rate"]) / float(it["old_rate"]), "ex_date": it["ex_date"]}
            elif k == "cash_dividends":
                a = {"type": "cash_dividend", "rate": float(it["rate"]), "ex_date": it["ex_date"], "payable_date": it.get("payable_date")}
            elif k == "name_changes":
                a = {"type": "symbol_change", "new_symbol": it["new_symbol"], "effective_date": it["process_date"]}
            elif k == "cash_mergers":
                a = {"type": "cash_merger", "cash_per_share": float(it["rate"]), "effective_date": it["effective_date"],
                     "acquirer": it.get("acquirer_symbol")}
            else:
                probs.append(f"{k} not used in the validation")
                continue
            m.add_action({**a, "security_id": sid, "symbol": it.get("symbol") or it.get("old_symbol") or it.get("acquiree_symbol"),
                          "source": "Alpaca corporate actions", "source_id": it["id"]})
    return m, probs


PER_SHARE_UNITS = ("USD/shares",)
SHARE_UNITS = ("shares",)


def validate_history(ca_payload: dict, issuers_payload: dict | None, pit_payload: dict | None) -> dict:
    """Checks of the master against what the sources say happened (each check states its expected answer)."""
    m, probs = build_validation(ca_payload, issuers_payload)
    checks = []

    def ck(name, got, want):
        checks.append({"check": name, "ok": got == want, "got": got, "expected": want})

    sid = lambda t, d: (m.resolve(t, d) or {}).get("name")
    ck("META on 2021-06-01 is the Roundhill metaverse ETF (the ticker before Meta Platforms took it)", sid("META", "2021-06-01"), "Roundhill Ball Metaverse ETF")
    ck("META on 2022-07-01 is Meta Platforms", sid("META", "2022-07-01"), "Meta Platforms (formerly Facebook)")
    ck("FB on 2021-06-01 is Meta Platforms (then Facebook)", sid("FB", "2021-06-01"), "Meta Platforms (formerly Facebook)")
    ck("FB on 2022-07-01 resolves to nothing", sid("FB", "2022-07-01"), None)
    ck("META between 31 Jan and 9 Jun 2022 resolves to nothing", sid("META", "2022-03-01"), None)
    alpha = sorted(s["share_class"] for s in m.securities_of("CIK0001652044"))
    ck("Alphabet: one issuer, two share classes", alpha, ["Class A", "Class C"])
    ck("GOOG and GOOGL split 20-for-1 on 2022-07-18",
       [m.split_factor("CUSIP:02079K305", "2022-01-01", "2022-12-31"), m.split_factor("CUSIP:02079K107", "2022-01-01", "2022-12-31")], [20.0, 20.0])
    ck("NVIDIA split factor 2021-2024 (4-for-1 then 10-for-1)", m.split_factor("CUSIP:67066G104", "2021-01-01", "2024-12-31"), 40.0)
    ck("Apple split 4-for-1 on 2020-08-31", m.split_factor("CUSIP:037833100", "2020-01-01", "2020-12-31"), 4.0)
    ck("Twitter in the universe on 2022-06-01", "CUSIP:90184L102" in {s["security_id"] for s in m.universe("2022-06-01")}, True)
    ck("Twitter not listed on 2022-11-01 (cash merger 2022-10-28)", "CUSIP:90184L102" in {s["security_id"] for s in m.universe("2022-11-01")}, False)
    ck("Mellanox delisted by NVIDIA's cash merger on 2020-04-27", m.securities.get("CUSIP:M51363113", {}).get("delisted_on"), "2020-04-27")
    from . import ledger as L
    tw = m.actions_for("CUSIP:90184L102", types=("cash_merger",))
    nv = m.actions_for("CUSIP:67066G104", types=("forward_split",))
    b = L.Book().apply_all([{"type": "DEPOSIT", "at": "2020-12-31T15:00:00Z", "amount": 10_000.0, "source_id": "d"},
                            {"type": "FILL", "at": "2021-01-04T15:00:00Z", "symbol": "NVDA", "side": "buy", "qty": 10, "price": 500.0, "source_id": "f1"},
                            {"type": "FILL", "at": "2022-01-04T15:00:00Z", "symbol": "TWTR", "side": "buy", "qty": 10, "price": 50.0, "source_id": "f2"}]
                           + [m.ledger_transaction(a, "NVDA") for a in nv] + [m.ledger_transaction(a, "TWTR") for a in tw])
    ck("10 NVIDIA shares held through both splits become 400, cost still 5,000",
       [round(b.positions()["NVDA"]["qty"], 6), round(b.positions()["NVDA"]["qty"] * b.positions()["NVDA"]["avg"], 2)], [400.0, 5000.0])
    ck("10 Twitter shares closed by the merger at 54.20: realised +42.00, no position", [round(b.realized["TWTR"], 2), "TWTR" in b.positions()], [42.0, False])
    ck("Meta issuer's former name (company rename, Oct 2021) is Facebook",
       [x.get("name") for x in m.issuers.get("CIK0001326801", {}).get("former_names", [])][:1], ["Facebook Inc"])
    rev = {}
    if pit_payload:
        from . import pit as P
        recs = pit_payload["records"]
        groups = {}
        for r in recs:
            groups.setdefault(P.key(r), []).append(r)
        for k, rs in groups.items():
            rs.sort(key=lambda r: r["revision"])
            for a, b2 in zip(rs, rs[1:]):
                if not b2.get("changed_from_previous"):
                    continue
                unit = b2["unit"]
                kind = "per_share" if unit in PER_SHARE_UNITS else "shares" if unit in SHARE_UNITS else "amount"
                c = m.classify_revision("CUSIP:67066G104", float(a["value"]), float(b2["value"]), a["filed"], b2["filed"], kind=kind)
                rev.setdefault(c, {"count": 0, "examples": []})
                rev[c]["count"] += 1
                if len(rev[c]["examples"]) < 3:
                    rev[c]["examples"].append({"concept": b2["concept"], "period": f"{b2.get('period_start') or ''}..{b2['period_end']}",
                                               "then": a["value"], "filed_then": a["filed"], "now": b2["value"], "filed_now": b2["filed"]})
        ck("NVIDIA fiscal 2024 diluted EPS: 11.93 then 1.19 is a split recast",
           m.classify_revision("CUSIP:67066G104", 11.93, 1.19, "2024-02-21", "2025-02-26", True), "split recast (x10)")
    return {"checks": checks, "passed": sum(c["ok"] for c in checks), "total": len(checks), "problems": probs,
            "nvidia_revisions_classified": rev, "securities": len(m.securities), "actions": len(m.actions)}


# ---------------------------------------------------------------------------------------------------- reorganizations
REORG_VALIDATION = {   # the real events checked (symbols and windows only; the terms come from Alpaca's records)
    "Liberty Sirius XM split-off and combination with Sirius XM Holdings (Sept 2024)": (["LSXMA", "LSXMB", "LSXMK", "SIRI"], "2024-08-15", "2024-10-15"),
    "Constellation Brands Class B reclassified into Class A (Nov 2022)": (["STZ", "STZ.B"], "2022-10-15", "2022-12-15"),
    "Discovery's three classes into Warner Bros. Discovery (Apr 2022)": (["DISCA", "DISCB", "DISCK", "WBD"], "2022-03-20", "2022-05-15"),
    "Lions Gate separation into Lionsgate Studios and Starz (May 2025)": (["LGF.A", "LGF.B", "LION", "STRZ"], "2025-04-15", "2025-06-15"),
}


def validate_reorganizations(ca_payload: dict) -> dict:
    """Master and ledger checks on real share-class changes and reorganizations, built from Alpaca's records alone:
    every expected answer below is derived from the record it checks (ratio, cash, CUSIPs, dates), so the checks test
    the mechanics and the identity rules, not numbers typed from memory."""
    from . import ledger as L
    acts = ca_payload.get("actions") or ca_payload.get("corporate_actions") or {}
    recs = [dict(it, _kind=k) for k in ("stock_mergers", "stock_and_cash_mergers") for it in acts.get(k, [])]
    m = Master()
    for it in recs:                                       # every CUSIP in the records becomes a security
        d = it.get("effective_date") or it.get("process_date")
        for role in ("acquiree", "acquirer"):
            c, sym = it.get(f"{role}_cusip"), it.get(f"{role}_symbol")
            if c and f"CUSIP:{c}" not in m.securities:
                m.add_security(f"CUSIP:{c}", f"ISSUER:{c[:6]}", "common stock", sym, None, "Alpaca corporate actions", cusip=c)
    # a new security that takes over a converting security's ticker starts trading on the effective date
    olds = {(it.get("effective_date") or it.get("process_date"), it["acquiree_symbol"]) for it in recs}
    for it in recs:
        d = it.get("effective_date") or it.get("process_date")
        if (d, it["acquirer_symbol"]) in olds and it["acquirer_cusip"] != it["acquiree_cusip"]:
            m.securities[f"CUSIP:{it['acquirer_cusip']}"]["listings"][0]["from"] = d

    def sec_of(sym, d):
        hits = [s for s in m.securities.values() if any(l["ticker"] == sym and (l["from"] is None or l["from"] <= d) and (l["to"] is None or d < l["to"])
                                                      for l in s["listings"])]
        old = [s for s in hits if s["listings"][0]["from"] is None]       # on the effective date the converting (old) one
        return (old or hits or [{}])[0].get("security_id")

    actions, probs = actions_from_alpaca({"corporate_actions": {k: acts.get(k, []) for k in
                                                                ("stock_mergers", "stock_and_cash_mergers", "forward_splits", "reverse_splits")}}, sec_of)
    dup = [p for p in probs if p.startswith("duplicate:")]
    actions = [a for a in actions if a["type"] not in ("forward_split", "reverse_split")]
    groups = mark_groups(actions)
    for a in actions:
        new = [it for it in recs if it["id"] == a["source_id"]][0]
        a["new_security_id"] = f"CUSIP:{new['acquirer_cusip']}"
        m.add_action(a)
    checks = []

    def ck(name, got, want):
        checks.append({"check": name, "ok": got == want, "got": got, "expected": want})

    from datetime import date as D, timedelta as TD
    for g in groups:
        d = g["effective_date"]
        before = (D.fromisoformat(d) - TD(days=1)).isoformat()
        if g["ticker_reused"]:
            reused = [a for a in g["actions"] if a["symbol"] == g["new_symbol"]][0]
            ck(f"{g['new_symbol']} on {before} is the old security {reused['old_cusip']}",
               (m.resolve(g["new_symbol"], before) or {}).get("cusip"), reused["old_cusip"])
            ck(f"{g['new_symbol']} on {d} is the new security {reused['new_cusip']}",
               (m.resolve(g["new_symbol"], d) or {}).get("cusip"), reused["new_cusip"])
            ck(f"the old {g['new_symbol']} security is in the universe on {before} and converted on {d}",
               [f"CUSIP:{reused['old_cusip']}" in {s['security_id'] for s in m.universe(before)},
                m.securities[f"CUSIP:{reused['old_cusip']}"]["status"]], [True, "converted"])
        held = g["old_symbols"]
        tx = m.group_transaction(g, held)
        txs = [{"type": "DEPOSIT", "at": f"{before}T12:00:00Z", "amount": 1e7, "source_id": "dep"}]
        for i, s in enumerate(held):
            txs.append({"type": "FILL", "at": f"{before}T15:00:00Z", "symbol": s, "side": "buy", "qty": 100, "price": 100.0, "source_id": f"f{i}"})
        b = L.Book().apply_all(txs + [tx, dict(tx)])     # fed twice: must apply once
        want_qty = sum(100 * float(a["ratio"]) for a in g["actions"] if a["symbol"] in held)
        want_cash = sum(100 * float(a.get("cash_per_share") or 0) for a in g["actions"] if a["symbol"] in held)
        got = b.positions().get(g["new_symbol"], {})
        ck(f"{g['effective_date']} reorganization into {g['new_symbol']}: 100 shares of each of {', '.join(held)} become "
           f"{want_qty:g} {g['new_symbol']} in one grouped conversion",
           round(got.get("qty", 0), 6), round(want_qty, 6))
        ck(f"... cost carried over ({len(held)} x 10,000 less cash {want_cash:,.2f})",
           round(got.get("qty", 0) * got.get("avg", 0), 2), round(len(held) * 10_000 - want_cash, 2))
        ck("... fed twice, applied once (the second is reported as an error, not applied)",
           [len([e for e in b.errors if "applied twice" in e]), sorted(b.positions())], [1, [g["new_symbol"]]])
    for a in [a for a in actions if a["type"] == "share_class_change"]:
        d = a["effective_date"]
        before = (D.fromisoformat(d) - TD(days=1)).isoformat()
        ck(f"{a['symbol']} -> {a['new_symbol']} ({d}) is typed a share-class change: CUSIPs {a['old_cusip']} and {a['new_cusip']} "
           "share the issuer number", same_issuer(a["old_cusip"], a["new_cusip"]), True)
        tx = m.ledger_transaction(a, a["symbol"])
        b = L.Book().apply_all([{"type": "DEPOSIT", "at": f"{before}T12:00:00Z", "amount": 1e6, "source_id": "dep"},
                                {"type": "FILL", "at": f"{before}T15:00:00Z", "symbol": a["symbol"], "side": "buy", "qty": 100, "price": 250.0, "source_id": "f"}, tx])
        p = b.positions().get(a["new_symbol"], {})
        cash = 100 * float(a.get("cash_per_share") or 0)
        ck(f"100 {a['symbol']} at 250 -> {100 * a['ratio']:g} {a['new_symbol']} + cash {cash:,.2f}; cost {25_000 - cash:,.2f}",
           [round(p.get("qty", 0), 6), round(b.cash - (1e6 - 25_000), 2), round(p.get("qty", 0) * p.get("avg", 0), 2)],
           [round(100 * a["ratio"], 6), round(cash, 2), round(25_000 - cash, 2)])
        ck(f"{a['symbol']} on {before} resolves, on {d} it does not (converted, kept in the history)",
           [bool(m.resolve(a["symbol"], before)), m.resolve(a["symbol"], d) is None, m.securities[a["security_id"]]["status"]],
           [True, True, "converted"])
    for it in acts.get("reverse_splits", []) + acts.get("forward_splits", []):
        if it.get("old_cusip") and it.get("new_cusip") and it["old_cusip"] != it["new_cusip"] and any(
                r.get("acquiree_cusip") == it["old_cusip"] and (r.get("effective_date") or r.get("process_date")) == it["ex_date"] for r in recs):
            ck(f"Alpaca also reports {it['symbol']}'s conversion on {it['ex_date']} as a split ({it['old_rate']}:{it['new_rate']}, CUSIP "
               f"{it['old_cusip']} -> {it['new_cusip']}): recognised as the same event and counted once",
               any(it["symbol"] in p and it["ex_date"] in p for p in dup), True)
    return {"checks": checks, "passed": sum(c["ok"] for c in checks), "total": len(checks), "duplicates_dropped": dup, "groups": [
        {k: g[k] for k in ("effective_date", "new_symbol", "old_symbols", "ticker_reused")} for g in groups],
        "share_class_changes": [{"symbol": a["symbol"], "new_symbol": a["new_symbol"], "effective_date": a["effective_date"],
                                 "ratio": a["ratio"], "cash_per_share": a.get("cash_per_share")} for a in actions if a["type"] == "share_class_change"],
        "records": len(recs), "problems": probs}


def scan_conversions(payload: dict) -> dict:
    """Every stock merger, stock-and-cash merger, unit split and CUSIP-changing split Alpaca reported in a window
    (all symbols), through the master and the ledger on a 100-share holding at 100: share-class changes found by the
    CUSIP issuer number, grouped reorganizations, duplicate reports, and the ledger's invariants on each."""
    from . import ledger as L
    acts = payload.get("actions") or payload.get("corporate_actions") or {}
    parsed, probs = actions_from_alpaca({"corporate_actions": acts}, lambda s, d: f"SYM:{s}")
    groups = mark_groups(parsed)
    m = Master()
    fails, scc, groups_ok, refused, singles = [], [], 0, 0, 0
    for a in parsed:
        if a["type"] not in ("stock_merger", "stock_and_cash_merger", "share_class_change", "reorganization") or a.get("group"):
            continue
        tx = m.ledger_transaction(a, a["symbol"])
        base = [{"type": "DEPOSIT", "at": "2000-01-03T15:00:00Z", "amount": 1e6, "source_id": "dep"},
                {"type": "FILL", "at": "2000-01-04T15:00:00Z", "symbol": a["symbol"], "side": "buy", "qty": 100, "price": 100.0, "source_id": "f"}]
        b = L.Book().apply_all(base + [tx, dict(tx)])
        legs = a.get("legs") or [{"new_symbol": a["new_symbol"], "ratio": a["ratio"], "cost_fraction": 1.0}]
        if len(legs) > 1 and any(l.get("cost_fraction") is None for l in legs):
            refused += 1
            if a["symbol"] not in b.positions() or not any("cost-allocation" in e for e in b.errors):
                fails.append({"event": a["source_id"], "why": "multi-leg conversion without cost fractions was not refused"})
            continue
        singles += 1
        if a["type"] == "share_class_change":
            scc.append({"symbol": a["symbol"], "new_symbol": a["new_symbol"], "date": a.get("effective_date"), "ratio": a["ratio"],
                        "cash_per_share": a.get("cash_per_share"), "old_cusip": a.get("old_cusip"), "new_cusip": a.get("new_cusip")})
        if legs[0]["new_symbol"] != a["symbol"]:
            p = b.positions().get(legs[0]["new_symbol"], {})
            want_q = 100 * float(legs[0]["ratio"])
            want_c = max(0.0, 10_000 - 100 * float(a.get("cash_per_share") or 0))
            if abs(p.get("qty", 0) - want_q) > 1e-6 or abs(p.get("qty", 0) * p.get("avg", 0) - want_c) > 0.01:
                fails.append({"event": a["source_id"], "why": f"{a['symbol']} -> {legs[0]['new_symbol']}: {p} vs {want_q:g} shares, cost {want_c:,.2f}"})
        if len([e for e in b.errors if "applied twice" in e]) != 1:
            fails.append({"event": a["source_id"], "why": "fed twice was not applied exactly once"})
    for g in groups:
        tx = m.group_transaction(g, g["old_symbols"])
        txs = [{"type": "DEPOSIT", "at": "2000-01-03T15:00:00Z", "amount": 1e7, "source_id": "dep"}]
        txs += [{"type": "FILL", "at": "2000-01-04T15:00:00Z", "symbol": s, "side": "buy", "qty": 100, "price": 100.0, "source_id": f"f{i}"}
                for i, s in enumerate(g["old_symbols"])]
        b = L.Book().apply_all(txs + [tx])
        want = sum(100 * float(a["ratio"]) for a in g["actions"] if a.get("ratio"))
        got = b.positions().get(g["new_symbol"], {}).get("qty", 0)
        if abs(got - want) > 1e-6:
            fails.append({"event": f"group {g['effective_date']} {g['new_symbol']}", "why": f"{got:g} shares, expected {want:g}"})
        else:
            groups_ok += 1
    return {"records": {k: len(v) for k, v in acts.items()}, "conversions_checked": singles, "share_class_changes": scc,
            "groups": [{k: g[k] for k in ("effective_date", "new_symbol", "old_symbols", "ticker_reused")} for g in groups],
            "groups_ok": groups_ok, "multi_leg_refused": refused, "duplicates_dropped": [p for p in probs if p.startswith("duplicate:")],
            "failures": fails}
