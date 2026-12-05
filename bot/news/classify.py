"""
bot/news/classify.py - what an item is about, whether it is new, how much it may matter, and who it concerns.

Rules, not a language model: every label comes with the words or facts that produced it, so a reader can check it.
A category says what kind of event it is; materiality says how likely it is to matter (HIGH / MEDIUM / LOW /
INSUFFICIENT EVIDENCE) and why; a direction hint says what the text claims (beat, cut, downgrade...), never what the
price will do. High materiality is not a trading signal.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta

# (category, regex on headline + summary, base materiality, direction hint or None)
CATEGORIES = [
    ("rate decision", r"\bFOMC statement\b|\bfederal funds rate\b|\brate (?:decision|hike|cut)s?\b|\b(?:raises|lowers|cuts|holds) (?:interest )?rates?\b|\bmonetary policy (?:statement|decision)\b", "HIGH", None),
    ("inflation release", r"\bconsumer price index\b|\bCPI\b|\bPCE (?:price|inflation)\b|\bproducer price index\b|\bPPI\b|\binflation (?:rate|data|report)\b", "HIGH", None),
    ("employment release", r"\bemployment situation\b|\bnonfarm payrolls?\b|\bjobs report\b|\bunemployment rate\b|\bjobless claims\b|\bJOLTS\b", "HIGH", None),
    ("growth release", r"\bGDP\b|\bgross domestic product\b|\bretail sales\b|\bISM (?:manufacturing|services)\b|\bPMI\b|\bindustrial production\b", "MEDIUM", None),
    ("central bank", r"\bECB\b|\bBank of Japan\b|\bBank of England\b|\bPBOC\b|\bFed (?:chair|governor|official)s?\b|\bPowell\b|\bbeige book\b|\bFOMC minutes\b", "MEDIUM", None),
    ("bankruptcy", r"\bchapter 11\b|\bbankruptcy\b|\binsolven|\breceivership\b|\bItem 1\.03\b", "HIGH", "negative"),
    ("credit rating", r"\b(?:Moody'?s|S&P Global Ratings|Fitch)\b.*\b(?:downgrade|upgrade|cuts|raises|outlook)\b|\bcredit rating\b|\bjunk status\b", "MEDIUM", None),
    ("guidance change", r"\b(?:raises|lifts|boosts|ups)\b.{0,40}\b(?:guidance|outlook|forecast)\b|\b(?:cuts|lowers|slashes|withdraws|reduces)\b.{0,40}\b(?:guidance|outlook|forecast)\b|\bguidance\b", "HIGH", None),
    ("earnings", r"\b(?:Q[1-4]|quarter(?:ly)?|fiscal|first|second|third|fourth)\b.{0,60}\b(?:earnings|results|EPS|revenue|sales)\b|\bbeats?\b.{0,30}\bestimates?\b|\bmiss(?:es)?\b.{0,30}\bestimates?\b|\bresults of operations\b|\bItem 2\.02\b", "MEDIUM", None),
    ("merger or acquisition", r"\bto (?:acquire|buy)\b|\bacquisition of\b|\bmerger\b|\bbuyout\b|\btakeover\b|\btender offer\b|\bdefinitive agreement\b|\bItem 2\.01\b", "HIGH", None),
    ("restructuring", r"\blayoffs?\b|\bjob cuts\b|\brestructuring\b|\bspin-?off\b|\bItem 2\.05\b|\bimpairment\b|\bItem 2\.06\b", "MEDIUM", "negative"),
    ("restatement or auditor", r"\brestate|\bnon-reliance\b|\bItem 4\.02\b|\bauditor\b.{0,20}\b(?:resign|dismiss)|\bItem 4\.01\b", "HIGH", "negative"),
    ("regulation or legal", r"\bSEC (?:charges|sues|probe)\b|\bantitrust\b|\bFTC\b|\bDOJ\b|\bFDA (?:approv|reject)|\bsettlement\b|\blawsuit\b|\bfine[sd]?\b|\bregulat", "MEDIUM", None),
    ("geopolitics or trade", r"\bsanctions?\b|\btariffs?\b|\bexport (?:ban|controls?)\b|\bwar\b|\bmilitary\b|\bembargo\b", "MEDIUM", None),
    ("commodity supply", r"\bOPEC\+?\b|\boutput (?:cut|increase)\b|\bproduction cut\b|\bpipeline\b.{0,30}\b(?:shut|outage|leak)\b|\brefinery\b.{0,30}\b(?:outage|fire|shut)\b|\bcrude (?:supply|inventor)", "MEDIUM", None),
    ("management change", r"\bCEO\b.{0,30}\b(?:steps down|resign|depart|to retire|appoint|named)\b|\bItem 5\.02\b", "LOW", None),
    ("analyst action", r"\b(?:upgrades?|downgrades?|initiates? coverage|price target|reiterates?|maintains)\b", "LOW", None),
    ("technology or product", r"\blaunch(?:es|ed)?\b|\bunveil|\bAI (?:chip|model)\b|\bbreakthrough\b", "LOW", None),
]
DIRECTION = [
    ("positive", r"\bbeats?\b|\btops\b|\bexceeds?\b|\braises?\b.{0,40}\b(?:guidance|outlook|forecast|dividend)\b|\bupgrade[sd]?\b|\brecord (?:revenue|profit)\b|\bapprov(?:al|ed|es)\b"),
    ("negative", r"\bmiss(?:es|ed)?\b|\bfalls? short\b|\bcuts?\b.{0,40}\b(?:guidance|outlook|forecast|dividend)\b|\blowers?\b.{0,40}\b(?:guidance|outlook|forecast)\b|\bdowngrade[sd]?\b|\bwarns?\b|\bprobe\b|\brecall\b|\bdelay"),
]
SOURCE_WEIGHT = {"fed": "official primary source", "sec": "official primary source (regulatory filing)",
                 "bls": "official primary source", "alpaca": "licensed news wire (Benzinga)"}
LEVELS = ["INSUFFICIENT EVIDENCE", "LOW", "MEDIUM", "HIGH"]
STOP = {"the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "as", "at", "by", "with", "its", "is", "are", "from",
        "after", "says", "said", "report", "reports", "update", "shares", "stock", "inc", "corp", "co", "ltd"}


def norm_words(text: str) -> set[str]:
    w = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {x for x in w if x not in STOP and len(x) > 1}


def similar(a: str, b: str) -> float:
    A, B = norm_words(a), norm_words(b)
    return len(A & B) / len(A | B) if A and B else 0.0


def categorize(item: dict) -> list[tuple[str, str, str]]:
    """[(category, base level, the words that matched)] in table order."""
    hay = f"{item.get('headline', '')} {item.get('summary', '')} {' '.join('Item ' + i for i in item.get('items', []))} " \
          f"{item.get('category_hint', '')}"
    out = []
    for name, rx, lvl, _ in CATEGORIES:
        m = re.search(rx, hay, re.I)
        if m:
            out.append((name, lvl, m.group(0)[:60]))
    return out


def direction_hint(item: dict) -> tuple[str | None, list[str]]:
    hay = f"{item.get('headline', '')} {item.get('summary', '')}"
    found = {}
    for d, rx in DIRECTION:
        m = re.search(rx, hay, re.I)
        if m:
            found[d] = m.group(0)[:50]
    for name, rx, _, d in CATEGORIES:
        if d and re.search(rx, hay, re.I):
            found.setdefault(d, name)
    if len(found) == 2:
        return "mixed", [f"{k}: {v}" for k, v in found.items()]
    if found:
        k = next(iter(found))
        return k, [f"{k}: {found[k]}"]
    return None, []


# ------------------------------------------------------------------------------------------------ identities
def verify_symbols(item: dict, tickers: dict, etfs: set[str]) -> tuple[list[dict], list[str]]:
    """The provider's ticker tags, checked against the SEC's official ticker file (companies) or the list of
    ETFs the bots know. Free-text ticker guessing is never done (it is how 'A', 'ALL' or 'IT' become false matches).
    A story tagged with more than 4 tickers is a round-up: its tags are kept but none is the primary company."""
    ok, bad = [], []
    syms = [s.upper() for s in item.get("symbols") or []]
    for s in syms:
        t = tickers.get(s)
        if t:
            ok.append({"ticker": s, "cik": t["cik"], "name": t["name"], "exchange": t.get("exchange"), "kind": "company"})
        elif s in etfs:
            ok.append({"ticker": s, "cik": None, "name": s, "exchange": None, "kind": "fund"})
        else:
            bad.append(s)
    if item.get("cik") and not ok:
        cik = item["cik"]
        hit = next(({"ticker": k, "cik": v["cik"], "name": v["name"], "exchange": v.get("exchange"), "kind": "company"}
                    for k, v in tickers.items() if v["cik"] == cik), None)
        if hit:
            ok.append(hit)
        else:
            ok.append({"ticker": None, "cik": cik, "name": item.get("company"), "exchange": None, "kind": "company (no listed ticker)"})
    return ok, bad


# SIC code -> (sector, sector ETF); approximate, documented as such
SIC_SECTORS = [
    ((1311, 1389), "Energy", "XLE"), ((2911, 2911), "Energy", "XLE"), ((1000, 1499), "Materials", "XLB"),
    ((2834, 2836), "Health Care", "XLV"), ((2800, 2899), "Materials", "XLB"), ((2000, 2199), "Consumer Staples", "XLP"),
    ((3570, 3579), "Information Technology", "XLK"), ((3660, 3679), "Information Technology", "XLK"),
    ((3711, 3716), "Consumer Discretionary", "XLY"), ((3720, 3729), "Industrials", "XLI"), ((3812, 3812), "Industrials", "XLI"),
    ((3841, 3851), "Health Care", "XLV"), ((4011, 4799), "Industrials", "XLI"), ((4800, 4899), "Communication Services", "XLC"),
    ((4900, 4999), "Utilities", "XLU"), ((5411, 5411), "Consumer Staples", "XLP"), ((5912, 5912), "Consumer Staples", "XLP"),
    ((5200, 5999), "Consumer Discretionary", "XLY"), ((6798, 6798), "Real Estate", "XLRE"), ((6000, 6799), "Financials", "XLF"),
    ((7370, 7379), "Information Technology", "XLK"), ((7810, 7819), "Communication Services", "XLC"),
    ((8000, 8099), "Health Care", "XLV"), ((3400, 3599), "Industrials", "XLI"), ((2200, 2799), "Consumer Discretionary", "XLY"),
]
INDUSTRY_ETF = {3674: "SMH"}                              # semiconductors


def sector_of(sic: int | None) -> tuple[str, str | None]:
    if not sic:
        return "unknown (no SIC code)", None
    for (lo, hi), name, etf in SIC_SECTORS:
        if lo <= sic <= hi:
            return name, etf
    return "unmapped (SIC %d)" % sic, None


# ------------------------------------------------------------------------------------------------ materiality
def materiality(cats: list, item: dict, entities: list[dict], reaction: dict | None, watch: set[str]) -> tuple[str, list[str]]:
    """Level and the reasons for it. Reaction = the observed abnormal move (z-score) when prices exist."""
    basis = []
    if not cats and not reaction:
        return "INSUFFICIENT EVIDENCE", ["no recognised event type and no price data"]
    lvl = max((LEVELS.index(c[1]) for c in cats), default=LEVELS.index("LOW"))
    if cats:
        basis.append("event type: " + "; ".join(f"{c[0]} ('{c[2]}', base {c[1]})" for c in cats[:3]))
    src = item.get("source")
    basis.append(f"source: {SOURCE_WEIGHT.get(src, src)}")
    if src in ("fed", "bls") and cats and cats[0][0] in ("rate decision", "inflation release", "employment release"):
        lvl = max(lvl, LEVELS.index("HIGH"))
    syms = [e["ticker"] for e in entities if e.get("ticker")]
    if len(syms) > 4:
        lvl = min(lvl, LEVELS.index("LOW"))
        basis.append(f"round-up tagged with {len(syms)} tickers: not specific to one company")
    if reaction and reaction.get("z") is not None:
        z = abs(reaction["z"])
        basis.append(f"observed abnormal move {reaction['abnormal']:+.2%} ({reaction['z']:+.1f} standard deviations, "
                     f"{reaction['ticker']} vs SPY)")
        if z >= 3:
            lvl = max(lvl, LEVELS.index("HIGH"))
        elif z >= 2:
            lvl = max(lvl, LEVELS.index("MEDIUM"))
        elif z < 1 and lvl == LEVELS.index("HIGH") and src == "alpaca":
            lvl = LEVELS.index("MEDIUM")
            basis.append("downgraded from HIGH: the price barely reacted (under 1 standard deviation)")
    if watch & set(syms):
        basis.append("concerns a symbol the bots trade or hold: " + ", ".join(sorted(watch & set(syms))))
        lvl = max(lvl, LEVELS.index("MEDIUM")) if lvl >= LEVELS.index("LOW") and cats else lvl
    return LEVELS[lvl], basis


# ------------------------------------------------------------------------------------------------ event identity
def event_key(item: dict, cat: str | None, entities: list[dict], when: datetime) -> str:
    """Stable event identity: category + primary entity + New York date. The same story from two publishers, or
    an update of it, maps to the same key; an SEC filing keeps its accession number."""
    prim = next((e["ticker"] or str(e["cik"]) for e in entities if e.get("kind", "").startswith("company")), None)
    if item.get("source") == "sec":
        prim = prim or str(item.get("cik"))
    ny = when.astimezone(__import__("zoneinfo").ZoneInfo("America/New_York")).date().isoformat()
    return f"{(cat or 'other').replace(' ', '-')}|{prim or 'market'}|{ny}"


def event_id(key: str, first_headline: str) -> str:
    cat, prim, day = key.split("|")
    h = hashlib.sha1(key.encode()).hexdigest()[:6]
    return f"EV-{day.replace('-', '')}-{prim}-{cat}-{h}".replace(" ", "")


def is_new_information(item: dict, existing: dict | None, published: datetime) -> tuple[bool, str]:
    """A newly published article about an old event is not new market information."""
    hay = f"{item.get('headline', '')} {item.get('summary', '')}"
    if existing:
        return False, f"follow-up of {existing['id']} (first reported {existing['first_published']})"
    if re.search(r"\b(?:last (?:week|month|year)|earlier this (?:week|month|year)|recap|week in review|look back)\b", hay, re.I):
        return False, "the text points to an earlier event (recap or look-back)"
    return True, "first report of this event in the agent's records"
