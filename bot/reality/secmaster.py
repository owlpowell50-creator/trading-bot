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
        return None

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
                    "source": src, "source_id": it["id"]})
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
            out.append({"type": "stock_merger" if k == "stock_mergers" else "stock_and_cash_merger",
                        "security_id": sid(it["acquiree_symbol"], d), "symbol": it["acquiree_symbol"], "new_symbol": it["acquirer_symbol"],
                        "ratio": float(it["acquirer_rate"]) / float(it.get("acquiree_rate") or 1),
                        "cash_per_share": float(it.get("cash_rate") or 0), "effective_date": d, "source": src, "source_id": it["id"]})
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
    return [a for a in out if a["security_id"]], probs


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
