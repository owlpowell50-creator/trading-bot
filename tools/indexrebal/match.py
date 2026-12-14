"""Which price series belongs to which event. Tickers are reused (Wikipedia's 'RE' was Everest Re in 2017, Yahoo's
'RE' today may be someone else), so a series is used only when Yahoo's name for it matches the company named in the
event, and it has prices on the event's dates. Everything refused is listed with the reason."""
from __future__ import annotations

import re
from typing import List, Optional

STOP = {"inc", "incorporated", "corp", "corporation", "co", "company", "companies", "plc", "ltd", "limited", "group",
        "holdings", "holding", "the", "and", "n", "v", "nv", "sa", "ag", "lp", "llc", "trust", "class", "a", "b", "c",
        "common", "stock", "shares", "new", "de", "international", "intl", "s"}


# Renamed companies whose listing continued under the new name (same legal entity and price history). Checked by
# hand against the companies' own announcements; mergers that created a new entity are NOT here.
ALIASES = {
    "supermicro": "Super Micro Computer", "aimco": "Apartment Investment and Management",
    "wabtec": "Westinghouse Air Brake Technologies", "pacific gas and electric": "PG&E",
    "owens illinois": "O-I Glass", "avago technologies": "Broadcom", "google": "Alphabet",
    "cliffs natural resources": "Cleveland-Cliffs", "allegheny technologies": "ATI",
    "consol energy": "CNX Resources", "facebook": "Meta Platforms", "pricelinecom": "Booking Holdings",
    "quintilesims": "IQVIA", "deckers brands": "Deckers Outdoor", "penn national gaming": "PENN Entertainment",
    "united continental holdings": "United Airlines Holdings", "mid america apartments": "Mid-America Apartment Communities",
}


def _key(name: Optional[str]) -> str:
    s = (name or "").lower().replace("&", " and ").replace(".", "")
    return " ".join(t for t in re.split(r"[^a-z0-9]+", s) if t and t not in ("inc", "corp", "corporation", "company", "co", "the"))


def canonical(name: Optional[str]) -> Optional[str]:
    return ALIASES.get(_key(name), name)


def tokens(name: Optional[str]) -> List[str]:
    s = (canonical(name) or "").lower().replace("&", " and ").replace("'", "").replace(".", "")
    s = re.sub(r"\([^)]*\)", " ", s)
    out = []
    for t in re.split(r"[^a-z0-9]+", s):
        if not t or t in STOP:
            continue
        out.append(t[:-1] if len(t) > 4 and t.endswith("s") else t)      # plural: apartments = apartment
    return out


def same_company(a: Optional[str], b: Optional[str]) -> bool:
    """True when two company names are plainly the same company: the same significant words, one's words contained
    in the other's, or at least half of all their words shared (so 'American Airlines' is not 'American Express')."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return False
    if "".join(ta) == "".join(tb):
        return True
    sa, sb = set(ta), set(tb)
    if sa <= sb or sb <= sa:
        return True
    return len(sa & sb) / len(sa | sb) >= 0.5


def current_symbol(name: str, constituents: List[dict]) -> Optional[str]:
    """Today's ticker of a company named `name`, if it is in today's constituents table under that name."""
    for c in constituents:
        if same_company(name, c["name"]):
            return c["symbol"]
    return None


def pick(ticker: str, name: str, need_from: str, need_to: str, symbols: dict, constituents: List[dict],
         dates_of=None) -> dict:
    """{"symbol": the series to use or None, "why": reason}. `symbols` is data/indexrebal/symbols.json["symbols"];
    `dates_of(sym)` returns the sorted list of dates that series has (to check coverage)."""
    from .fetch import yahoo_symbol
    cands = [yahoo_symbol(ticker)] if ticker else []
    alt = current_symbol(name, constituents)
    if alt and yahoo_symbol(alt) not in cands:
        cands.append(yahoo_symbol(alt))
    why = []
    for s in cands:
        meta = symbols.get(s) or {}
        if meta.get("error") or not meta.get("days"):
            why.append(f"{s}: no Yahoo series")
            continue
        yn = meta.get("long_name") or meta.get("short_name")
        if not same_company(name, yn):
            why.append(f"{s}: Yahoo's name '{yn}' is not '{name}' (ticker reused or renamed)")
            continue
        if meta.get("first") and meta["first"] > need_from:
            why.append(f"{s}: series starts {meta['first']}, after {need_from}")
            continue
        if meta.get("last") and meta["last"] < need_to:
            why.append(f"{s}: series ends {meta['last']}, before {need_to}")
            continue
        if dates_of is not None:
            ds = dates_of(s)
            if not ds or ds[0] > need_from or ds[-1] < need_to:
                why.append(f"{s}: no prices over {need_from}..{need_to}")
                continue
        return {"symbol": s, "why": "ok" + (f" (via today's ticker {s})" if s != (cands[0] if cands else None) else "")}
    if not cands:
        why.append("no ticker in the table")
    return {"symbol": None, "why": "; ".join(why) or "no candidate"}
