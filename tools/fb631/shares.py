"""
shares.py - shares outstanding by class, and a market capitalisation only where every input is real (Financial Brain 63.1).

Source: the cover page of the latest 10-Q or 10-K accepted before the decision, read from the filing's own XBRL instance
(dei:EntityCommonStockSharesOutstanding per class of stock, with the as-of date the company states; dei:TradingSymbol
and dei:Security12bTitle per class from the registration table). companyfacts drops the class dimension, so it cannot
tell Class A from Class B; it is shown only for comparison.

Rules:
  - weighted-average shares (basic or diluted) are a period average for EPS: never used as shares outstanding
  - market cap = shares of each LISTED class x that class's own price on the decision day. With one class and its price:
    RECONCILED. With several listed classes and a price for only some: PARTIAL (the classes priced are named)
  - a class with no trading symbol (for example the non-economic Class B of an Up-C, paired with operating-company
    units that can be exchanged for Class A) is reported, never priced; an "if exchanged 1:1" figure is shown only as
    a labelled ESTIMATE with its assumption, and never used for a decision
  - no instance, no class facts or a share count older than 120 days before the decision: UNRESOLVED, no market cap
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import date
from typing import List, Optional

VERSION = "fb631-shares-2"
CLASS_AXIS = ("StatementClassOfStockAxis",)
ENTITY_AXIS = ("LegalEntityAxis",)   # a combined filing (a utility and its subsidiaries): subsidiaries' cover facts are not the parent's


def instance_name(index_items: List[dict]) -> Optional[str]:
    """The XBRL instance in an EDGAR filing folder (index.json 'directory.item' entries)."""
    names = [i.get("name", "") for i in index_items]
    for n in names:
        if n.endswith("_htm.xml"):
            return n
    for n in names:
        if n.endswith(".xml") and not re.search(r"(_cal|_def|_lab|_pre)\.xml$|FilingSummary\.xml$|^R\d+\.xml$|MetaLinks", n):
            return n
    return None


def _local(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def parse_instance(xml: bytes) -> dict:
    """Contexts (date, explicit members) and the cover-page facts of an XBRL instance."""
    root = ET.fromstring(xml)
    ctx = {}
    for c in root.iter():
        if _local(c.tag) != "context":
            continue
        cid = c.get("id")
        inst = end = None
        members = []
        for e in c.iter():
            t = _local(e.tag)
            if t == "instant":
                inst = (e.text or "").strip()
            elif t == "endDate":
                end = (e.text or "").strip()
            elif t == "explicitMember":
                members.append((_local(e.get("dimension", "")).split(":")[-1], (e.text or "").strip().split(":")[-1]))
        ctx[cid] = {"date": inst or end, "members": members}
    facts = []
    want = {"EntityCommonStockSharesOutstanding", "TradingSymbol", "Security12bTitle", "SecurityExchangeName", "NoTradingSymbolFlag"}
    for e in root.iter():
        t = _local(e.tag)
        if t in want and e.get("contextRef") in ctx:
            c = ctx[e.get("contextRef")]
            facts.append({"concept": t, "value": (e.text or "").strip(), "date": c["date"], "members": c["members"]})
    return {"contexts": len(ctx), "facts": facts}


def _class(members: list) -> str:
    m = [v for d, v in members if d in CLASS_AXIS]
    return m[0] if m else "(no class axis)"


def _norm(member: str) -> str:
    """CommonClassAMember -> 'class a' (for matching a registered security's title)."""
    m = re.search(r"Class([A-Z])", member or "")
    return f"class {m.group(1).lower()}" if m else ""


def classes(parsed: dict) -> List[dict]:
    """Shares per class for the parent registrant. Facts tagged with a legal-entity member belong to a co-registrant
    subsidiary and are left out (version 1 took them: Evergy's cover page showed '1 share', a subsidiary's count).
    When the registration table names one security without a class member (for example 'Class A Common Stock') and
    a class member matches that title, the trading symbol is attached to that class."""
    out = {}
    for f in parsed["facts"]:
        if any(d in ENTITY_AXIS for d, _ in f["members"]):
            continue
        k = _class(f["members"])
        row = out.setdefault(k, {"class": k, "shares": None, "as_of": None, "trading_symbol": None, "title": None, "exchange": None})
        if f["concept"] == "EntityCommonStockSharesOutstanding":
            try:
                row["shares"] = float(f["value"].replace(",", ""))
                row["as_of"] = f["date"]
            except ValueError:
                pass
        elif f["concept"] == "TradingSymbol":
            row["trading_symbol"] = f["value"].upper()
        elif f["concept"] == "Security12bTitle":
            row["title"] = f["value"]
        elif f["concept"] == "SecurityExchangeName":
            row["exchange"] = f["value"]
    bare = out.get("(no class axis)")
    if bare and bare["trading_symbol"] and not bare["shares"]:
        match = [r for k, r in out.items() if k != "(no class axis)" and r["shares"] and _norm(k) and _norm(k) in (bare["title"] or "").lower()]
        if len(match) == 1 and not match[0]["trading_symbol"]:
            match[0]["trading_symbol"], match[0]["title"], match[0]["exchange"] = bare["trading_symbol"], bare["title"], bare["exchange"]
            match[0]["symbol_basis"] = "the registration table's only security, matched to this class by its title"
            del out["(no class axis)"]
    return sorted(out.values(), key=lambda r: r["class"])


def reconcile(cls: List[dict], symbol: str, close: Optional[float], decided: date, prices: Optional[dict] = None,
              companyfacts_value: Optional[float] = None, weighted_avg_diluted: Optional[float] = None, source: str = "") -> dict:
    """prices: {trading symbol: close on the decision day} for listed classes other than `symbol` (optional)."""
    prices = dict(prices or {})
    if close:
        prices[symbol.upper()] = close
    have = [c for c in cls if c["shares"]]
    base = {"version": VERSION, "source": source, "classes": cls, "companyfacts_undimensioned_value": companyfacts_value,
            "weighted_average_diluted_not_used": weighted_avg_diluted, "decision_day": decided.isoformat()}
    if not have:
        return {**base, "status": "UNRESOLVED", "market_cap": None, "why": "no shares-outstanding fact on the cover page"}
    stale = [c for c in have if c["as_of"] and (decided - date.fromisoformat(c["as_of"][:10])).days > 120]
    if stale:
        return {**base, "status": "UNRESOLVED", "market_cap": None, "why": f"share counts dated {stale[0]['as_of']}: more than 120 days old"}
    if len(have) == 1:
        c = have[0]
        if not close:
            return {**base, "status": "UNRESOLVED", "market_cap": None, "why": "no price"}
        return {**base, "status": "RECONCILED", "market_cap": c["shares"] * close, "shares_used": c["shares"], "as_of": c["as_of"],
                "why": f"one class: {c['shares']:,.0f} shares (cover page, as of {c['as_of']}) x {close:.2f}"}
    listed = [c for c in have if c["trading_symbol"]]
    unlisted = [c for c in have if not c["trading_symbol"]]
    if not listed:
        mine = [c for c in have if c["class"] != "(no class axis)"]
        return {**base, "status": "UNRESOLVED", "market_cap": None,
                "why": f"{len(have)} classes and no trading symbol per class on this cover page: the class of {symbol} cannot be identified"
                       + ("" if mine else "")}
    priced = [c for c in listed if prices.get(c["trading_symbol"])]
    mcap = sum(c["shares"] * prices[c["trading_symbol"]] for c in priced)
    est = None
    if unlisted and close:
        est = {"label": "ESTIMATE (not used for any decision)", "assumption": "every unlisted share exchangeable 1:1 into the listed class at its price",
               "value": mcap + sum(c["shares"] for c in unlisted) * close}
    status = "RECONCILED" if len(priced) == len(listed) else "PARTIAL"
    return {**base, "status": status, "market_cap": mcap if priced else None,
            "listed_classes_priced": [c["trading_symbol"] for c in priced], "listed_classes_unpriced": [c["trading_symbol"] for c in listed if c not in priced],
            "unlisted_classes": [{"class": c["class"], "shares": c["shares"]} for c in unlisted], "if_exchanged": est,
            "why": f"{len(listed)} listed and {len(unlisted)} unlisted classes; market cap of the listed classes priced on the decision day"
                   + ("" if status == "RECONCILED" else " (some listed classes have no price here: PARTIAL)")}
