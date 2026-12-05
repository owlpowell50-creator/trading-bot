"""
bot/news/analysis.py - from raw items to analysed events (Financial Brain 43.0, the Global Market Intelligence Analyst).

  ingest     every item gets event types, verified tickers, countries, a stable event ID; articles about the same
             event (syndicated copies, follow-ups) are linked to one canonical event instead of becoming new ones
  analyse    for events that may matter: sector, liquidity, observed reaction, materiality with its basis, market
             mechanisms (hypotheses), event study of comparable past events, price scenarios, research classification,
             routing to the day trader / FB41, the long-term bot, and the portfolio risk agent (FB42)
Nothing here places an order or changes a rule; a classification is research, and every trading idea is marked
NOT QUALIFIED until it passes the Financial Brain 40.0 standard as a pre-registered test.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import classify as K
from . import market as M
from . import memory as MEM
from . import sources as S
from . import store as ST

NY = ZoneInfo("America/New_York")
BOT_ETFS = {"SPY", "QQQ", "IWM", "DIA", "VOO", "IEFA", "IEF", "TLT", "VNQ", "GLDM", "PDBC", "SGOV"}
SECTOR_ETFS = {"XLK", "XLF", "XLE", "XLU", "XLRE", "XLV", "XLI", "XLY", "XLP", "XLB", "XLC", "SMH"}
MACRO_ETFS = {"UUP", "GLD", "TIP", "LQD", "HYG", "USO", "JETS", "IYT", "SOXX"}
ETFS = BOT_ETFS | SECTOR_ETFS | MACRO_ETFS
GROUP = {"earnings": "results", "guidance change": "results", "guidance reaffirmed": "results",
         "credit rating affirmation": "credit rating", "dividend cut": "capital return"}
# Without a company to anchor it, two headlines are copies of one story only when nearly all their words agree: wire
# templates ("Morgan Stanley Adjusts Price Target on ...") share most words across different companies.
COPY_NO_COMPANY = 0.75
MIN_DOLLAR_VOLUME = 50e6                       # 20-session average: below it, a company event is capped at LOW
COUNTRIES = ["United States", "China", "Japan", "Germany", "United Kingdom", "Euro area", "Eurozone", "France", "Italy",
             "Russia", "Ukraine", "Israel", "Iran", "Saudi Arabia", "India", "Mexico", "Canada", "Taiwan", "South Korea",
             "Brazil", "Venezuela", "Turkey", "Switzerland"]
ASSET_CLASS = {"IEF": "Fixed income", "TLT": "Fixed income", "SGOV": "Fixed income", "TIP": "Fixed income",
               "LQD": "Credit", "HYG": "Credit", "UUP": "FX", "GLD": "Commodities", "GLDM": "Commodities",
               "USO": "Commodities", "PDBC": "Commodities", "XLE": "Commodities"}
MACRO = {"rate decision", "inflation release", "employment release", "growth release", "central bank", "foreign rate decision",
         "labour indicator", "foreign macro data", "macro preview", "foreign central bank"}
# Market-wide when no company is tagged: never capped for lack of a company price.
MARKET_WIDE = K.MARKET_CATS
MECH = {
    "rate decision": [("Fixed income", ["IEF", "TLT", "SGOV"], "a higher expected policy-rate path lowers bond prices (most at long maturities); a lower path raises them"),
                      ("Equities", ["SPY", "QQQ"], "discount rates feed equity valuations; long-duration growth stocks are the most sensitive"),
                      ("Banks", ["XLF"], "net interest margins depend on the level and slope of rates"),
                      ("Real estate and utilities", ["VNQ", "XLU"], "bond-like sectors that carry debt and compete with yields"),
                      ("FX", ["UUP"], "rate differentials move the dollar"),
                      ("Credit", ["LQD", "HYG"], "borrowing costs and spreads follow the rate path")],
    "employment release": [("Fixed income", ["IEF", "TLT"], "labor-market strength shifts the expected rate path"),
                           ("Equities", ["SPY"], "growth expectations versus rate expectations"),
                           ("FX", ["UUP"], "rate expectations move the dollar")],
    "growth release": [("Equities", ["SPY", "XLI", "XLY"], "cyclical sectors react most to growth surprises"),
                       ("Fixed income", ["IEF"], "growth shifts the rate path")],
    "central bank": [("Fixed income", ["IEF", "TLT"], "guidance on the rate path"), ("FX", ["UUP"], "rate differentials"),
                     ("Equities", ["SPY"], "discount rates and risk appetite")],
    "commodity supply": [("Energy", ["XLE", "USO"], "supply shocks move crude prices and producers' cash flows"),
                         ("Transport", ["JETS", "IYT"], "fuel is a large cost for airlines and transport"),
                         ("Inflation", ["TIP"], "energy feeds headline inflation"),
                         ("Commodities basket", ["PDBC"], "the long-term bot's commodity fund holds energy futures")],
    "geopolitics or trade": [("Equities", ["SPY"], "risk appetite and exposed sectors"), ("Safe havens", ["GLD", "IEF"], "flight to safety"),
                             ("Energy", ["XLE"], "supply risk when producers are involved")],
}
MECH["inflation release"] = MECH["rate decision"] + [("Inflation hedges", ["TIP", "GLD"], "inflation-linked bonds and gold respond to inflation surprises")]
MECH["labour indicator"] = MECH["employment release"]
MECH["foreign rate decision"] = [("International equities", ["IEFA"], "the long-term bot's developed-markets fund holds stocks priced in "
                                  "that currency: a policy surprise moves both the stocks and the exchange rate"),
                                 ("FX", ["UUP"], "rate differentials move the dollar against that currency"),
                                 ("Fixed income", ["IEF"], "government bond yields move together across countries to a degree")]
REPORT_SECTIONS = ["Equities", "Fixed income", "Credit", "Macroeconomics", "FX", "Commodities"]


def ny_day_for_reaction(pub: datetime) -> str:
    """The first session that could react: after 16:00 New York -> the next day; weekends roll forward."""
    ny = pub.astimezone(NY)
    d = ny.date() + (timedelta(days=1) if ny.hour >= 16 else timedelta(0))
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d.isoformat()


def countries(text: str) -> list[str]:
    return [c for c in COUNTRIES if re.search(r"\b" + re.escape(c) + r"\b", text or "", re.I)]


# ------------------------------------------------------------------------------------------------ context
class Context:
    def __init__(self, api=None, tickers=None, now=None, offline=False):
        self.api, self.tickers = api, tickers or {}
        self.now = now or ST.utc_now()
        self.offline = offline
        self.bars, self.subs = {}, {}
        self.watch = set(["SPY", "QQQ"]) | set(_skill_watch())
        self.holdings = _holdings()
        self.fomc, self.bls, self.bea = [], [], []

    def get_bars(self, symbols, start: str) -> dict:
        need = [s for s in dict.fromkeys(symbols) if s and (s not in self.bars or self.bars[s] and self.bars[s][0][0] > start)]
        if need and self.api is not None and not self.offline:
            got = S.alpaca_bars(self.api, need, start)
            for s in need:
                if got.get(s):
                    self.bars[s] = sorted(got[s])
                else:
                    self.bars.setdefault(s, [])
        return {s: self.bars.get(s, []) for s in symbols}

    def submissions(self, cik: int) -> dict:
        if cik not in self.subs:
            try:
                self.subs[cik] = S.sec_submissions(cik) if not self.offline else {}
            except Exception:  # noqa: BLE001
                self.subs[cik] = {}
        return self.subs[cik]


def _skill_watch() -> list[str]:
    try:
        from ..skill_trader import WATCH
        return list(WATCH)
    except Exception:  # noqa: BLE001
        return []


def _holdings() -> dict:
    """What the bots hold on paper right now (never invented): {symbol: {bot, market_value}} plus the policies."""
    out = {}
    snap = ST.load(ST.ROOT / "state" / "alpaca_snapshot.json", {})
    for p in snap.get("positions") or []:
        try:
            out[p["symbol"]] = {"bot": "long-term", "market_value": float(p.get("market_value") or 0)}
        except (KeyError, ValueError):
            continue
    dt = ST.load(ST.ROOT / "state" / "daytrade_live.json", {})
    out["_as_of"] = {"long-term": snap.get("taken_at"), "day-trader": (dt.get("days") or [{}])[-1].get("date")}
    return out


# ------------------------------------------------------------------------------------------------ ingest
def ingest(items: list[dict], ctx: Context, ev: dict) -> dict:
    stats = {"processed": 0, "no_event_type": 0, "new_events": 0, "linked_follow_ups": 0, "duplicates_removed": 0,
             "already_known": 0}
    by_key = {kk: k for k, e in ev.items() for kk in [*e.get("previous_keys", []), e["key"]]}
    now = S.iso(ctx.now)
    for it in sorted(items, key=lambda x: x.get("published_at") or ""):
        stats["processed"] += 1
        cats = K.categorize(it)
        if not cats:
            stats["no_event_type"] += 1
            continue
        pub = S.parse_ts(it.get("published_at"))
        if pub is None:
            continue
        ents, bad = K.verify_symbols(it, ctx.tickers, ETFS)
        grp = GROUP.get(cats[0][0], cats[0][0])
        key = K.event_key(it, grp, ents, pub)
        art = {"source": it["source"], "publisher": it.get("publisher"), "headline": it["headline"][:240], "url": it.get("url"),
               "published_at": it.get("published_at"), "updated_at": it.get("updated_at"), "retrieved_at": it.get("retrieved_at"),
               "provider_id": it.get("provider_id"), "items": it.get("items")}
        if key in by_key:
            e = ev[by_key[key]]
            if any(a["source"] == art["source"] and a["provider_id"] == art["provider_id"] for a in e["articles"]):
                stats["already_known"] += 1
                continue
            dup = next((a for a in e["articles"] if K.similar(a["headline"], art["headline"]) >= 0.6), None)
            art["relation"] = f"duplicate of {dup['publisher']} {dup['published_at']}" if dup else "follow-up or related article"
            stats["duplicates_removed" if dup else "linked_follow_ups"] += 1
            e["articles"].append(art)
            if it["source"] not in e["source_types"]:
                e["source_types"].append(it["source"])
            e["categories"] = sorted(set(e["categories"]) | {c[0] for c in cats})
            have = {c[0] for c in e.get("cat_detail", [])}
            e.setdefault("cat_detail", []).extend([list(c) for c in cats if c[0] not in have])
            e["needs_analysis"] = True
            continue
        if key.split("|")[1].startswith("h"):             # identified by its headline: a reworded copy is the same story
            twin = next((x for x in ev.values() if x["key"].split("|")[0] == key.split("|")[0] and x["key"].split("|")[2] == key.split("|")[2]
                         and x["key"].split("|")[1].startswith("h") and K.similar(x["headline"], art["headline"]) >= COPY_NO_COMPANY), None)
            if twin:
                art["relation"] = f"duplicate of {twin['articles'][0].get('publisher')} {twin['first_published']}"
                twin["articles"].append(art)
                stats["duplicates_removed"] += 1
                continue
        eid = _new_event(ev, it, art, cats, grp, key, ents, bad, now)
        by_key[key] = eid
        stats["new_events"] += 1
    return stats


WHEN_BASIS = {"fed": "release time of the official press release",
              "sec": "EDGAR acceptance time of the filing (the 8-K's own event date can be up to four business days earlier)",
              "alpaca": "the article's publication time (the source does not state the event time; it is an upper bound)"}


def _new_event(ev: dict, it: dict, art: dict, cats: list, grp: str, key: str, ents: list, bad: list, now: str) -> str:
    pub = S.parse_ts(it.get("published_at"))
    new_info, why = K.is_new_information(it, None, pub)
    hint, hint_basis = K.direction_hint(it)
    eid = K.event_id(key, it["headline"])
    ev[eid] = {"id": eid, "key": key, "category": grp, "categories": sorted({c[0] for c in cats}), "headline": it["headline"][:240],
               "first_published": it["published_at"], "event_at": it["published_at"],
               "event_time_basis": WHEN_BASIS.get(it["source"], "publication time"), "first_retrieved": it.get("retrieved_at"),
               "articles": [art], "entities": ents, "unverified_symbols": bad,
               "countries": countries(f"{it['headline']} {it.get('summary', '')}") or (["United States"] if it["source"] in ("fed", "sec") else []),
               "direction_hint": hint, "direction_basis": hint_basis, "new_information": new_info,
               "new_information_basis": why, "materiality": "pending", "materiality_basis": [], "cat_detail": [list(c) for c in cats],
               "summary": (it.get("summary") or "")[:400] if it["source"] in ("fed", "sec") else "",  # licensed wire text is not kept
               "source_types": [it["source"]], "needs_analysis": True, "rules": K.RULES,
               "created_at": now, "versions": []}
    return eid


def _split(ev: dict, e: dict, now: str, why: str) -> list[str]:
    """Articles that an older identity rule joined to an event they do not belong to become their own events again:
    one of another event type that is not a copy of the event's headline, or any non-copy when the event has no
    company (every unrelated 'deal update' about unlisted companies on one day had become one event)."""
    out = []
    keep = [e["articles"][0]]
    pe = K.primary_entity(e["entities"], e["category"], e["headline"])
    for a in e["articles"][1:]:
        it = {k: a.get(k) for k in ("source", "publisher", "headline", "url", "published_at", "updated_at", "retrieved_at",
                                    "provider_id", "items")} | {"summary": ""}
        cats = K.categorize(it) or [("other", "LOW", "no event type under the current rules")]
        grp = GROUP.get(cats[0][0], cats[0][0])
        copy = K.similar(a["headline"], e["headline"]) >= (0.6 if pe else COPY_NO_COMPANY)
        if copy or (pe and grp == e["category"]):
            keep.append(a)
            continue
        ents = [dict(x) for x in e["entities"]] if pe and (a["source"] == "sec" or K._mentions(pe, a["headline"]) is not None) else []
        K.refresh_entity_flags(ents, a["headline"], a["source"])
        key = K.event_key(it, grp, ents, S.parse_ts(a["published_at"]))
        art = {k: v for k, v in a.items() if k != "relation"}
        art["relation"] = f"split from {e['id']} (a different story; event identity rules {K.RULES})"
        same = next((x for x in ev.values() if x["key"] == key), None)
        if same:
            same["articles"].append(art)
            same["needs_analysis"] = True
            continue
        nid = _new_event(ev, it, art, cats, grp, key, ents, [], now)
        ev[nid]["versions"].append({"at": now, "field": "split", "was": e["id"], "now": nid, "reason": why})
        out.append(nid)
    if len(keep) < len(e["articles"]):
        e.setdefault("versions", []).append({"at": now, "field": "split", "was": f"{len(e['articles'])} articles",
                                             "now": f"{len(keep)} articles", "reason": why})
        e["articles"] = keep
        e["needs_analysis"] = True
    return out


def reclassify(ev: dict, now: str, protected: set | None = None) -> list[str]:
    """Re-run the current event-type rules (K.RULES) on stored events made under older rules: headline and SEC item
    numbers only (licensed summaries are not stored). An event keeps its ID; a changed type is recorded in its
    `versions`, its key follows the new type (the old key still finds it), and every re-typed event is analysed again
    under the current materiality rules. Events that now share a key are one event: the later is folded into the earlier
    (recorded on both sides of the merge), unless a note or a published assessment refers to it (`protected`)."""
    redo = []
    why = (f"event-type rules {K.RULES} (commentary, notices, deal updates and filings are typed before events; a company "
           "counts only if the headline names it)")
    for e in ev.values():
        if e.get("rules") == K.RULES:
            continue
        first = e["articles"][0]
        item = {"source": first["source"], "headline": e["headline"], "items": first.get("items") or [], "summary": e.get("summary", "")}
        cats = K.categorize(item) or [("other", "LOW", "no event type under the current rules")]
        grp = GROUP.get(cats[0][0], cats[0][0])
        ST.revise(e, "category", grp, why, now)
        e["cat_detail"] = [list(c) for c in cats]
        e["categories"] = sorted({c[0] for c in cats})
        K.refresh_entity_flags(e["entities"], e["headline"], first["source"])
        hint, hint_basis = K.direction_hint(item)
        ST.revise(e, "direction_hint", hint, why, now)
        e["direction_basis"] = hint_basis
        key = K.event_key(item, grp, e["entities"], S.parse_ts(e["first_published"]))
        if key != e["key"]:
            e.setdefault("previous_keys", []).append(e["key"])
            e["key"] = key
        e["needs_analysis"] = True
        e["rules"] = K.RULES
        redo.append(e["id"])
    for eid in list(redo):
        e = ev[eid]
        if e["key"].split("|")[1] != "market" and len(e["articles"]) > 1:
            redo += _split(ev, e, now, why)
    groups = {}
    for e in sorted(ev.values(), key=lambda x: x["first_published"]):
        groups.setdefault(e["key"], []).append(e)
    for key, grp_ in groups.items():
        keep = grp_[0]
        for other in grp_[1:]:
            if other["id"] in (protected or set()) or other["id"] not in redo:
                continue
            for a in other["articles"]:
                keep["articles"].append({**a, "relation": f"merged from {other['id']} (same event under event-type rules {K.RULES})"})
            keep["source_types"] = sorted(set(keep["source_types"]) | set(other["source_types"]))
            keep["categories"] = sorted(set(keep["categories"]) | set(other["categories"]))
            keep.setdefault("previous_keys", []).extend([k for k in other.get("previous_keys", []) if k not in keep.get("previous_keys", [])])
            keep.setdefault("merged_ids", []).append(other["id"])
            keep.setdefault("versions", []).append({"at": now, "field": "merged", "was": other["id"], "now": keep["id"], "reason": why})
            keep["needs_analysis"] = True
            del ev[other["id"]]
            redo.remove(other["id"])
    return redo


def amend_assessments(L, ev: dict, ids: list[str], now: str) -> int:
    """Assessments already published for a re-classified event stay as made (they are still scored); an amendment
    records the event's new type and materiality next to them."""
    n = 0
    for r in L.load():
        if r["kind"] != "assessment" or r["data"].get("event_id") not in ids:
            continue
        e = ev.get(r["data"]["event_id"])
        prev = [a["data"].get("changes") or {} for a in L.by_ref(r["id"]) if a["kind"] == "amendment"]
        if not e or any(c.get("rules") == K.RULES for c in prev):
            continue
        last = (prev[-1].get("event_category_now"), prev[-1].get("event_materiality_now")) if prev else \
            (r["data"].get("category"), r["data"].get("materiality"))
        if (e["category"], e["materiality"]) == last:
            continue
        L.amend(r["id"], {"rules": K.RULES, "event_category_now": e["category"], "event_materiality_now": e["materiality"]},
                "the event-type rules were corrected on 5 Dec 2026 (analyst notes, deal updates and 8-K filings had been "
                "over-rated); the published scenario stands and is still scored, but its event label is superseded",
                "bot/news/analysis.py", by="market intelligence agent")
        n += 1
    return n


# ------------------------------------------------------------------------------------------------ analyse
def _company(ctx: Context, ent: dict) -> dict:
    info = dict(ent)
    if ent.get("cik"):
        sub = ctx.submissions(ent["cik"])
        info["sic"] = int(sub.get("sic") or 0) or None
        info["sic_description"] = sub.get("sicDescription")
        info["sector"], info["sector_etf"] = K.sector_of(info["sic"])
        info["industry_etf"] = K.INDUSTRY_ETF.get(info["sic"] or 0)
        info["sec_url"] = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={ent['cik']:010d}"
    return info


def _liquidity(bars: list) -> float | None:
    if len(bars) < 20:
        return None
    return sum(b[1] * b[2] for b in bars[-20:]) / 20


def classify_implication(ev: dict, react: dict | None, primary: dict | None = None) -> tuple[str, str]:
    m, hint = ev["materiality"], ev.get("direction_hint")
    if m in ("LOW", "INSUFFICIENT EVIDENCE"):
        return "NO ACTION", f"materiality {m}"
    if hint and primary is not None and not primary.get("subject", True):
        z = (react or {}).get("z")
        if z is not None and abs(z) >= 2:
            return "ALREADY REFLECTED IN PRICE", f"the abnormal move since the event is already {z:+.1f} standard deviations"
        return "INSUFFICIENT EVIDENCE", (f"the text's direction ({hint}) is about another party: {primary['name']} is named "
                                         "in the headline but is not its subject, so the direction may not apply to it")
    z = (react or {}).get("z")
    if hint == "mixed":
        return "MIXED IMPACT", "the text reports both good and bad points"
    if z is not None and abs(z) >= 2:
        moved = "up" if z > 0 else "down"
        if hint in (None, "positive" if z > 0 else "negative"):
            return "ALREADY REFLECTED IN PRICE", f"the abnormal move since the event is already {z:+.1f} standard deviations ({moved})"
        return "MIXED IMPACT", f"the text hints {hint} but the price moved {moved} ({z:+.1f} standard deviations)"
    if hint == "positive":
        return "BULLISH SCENARIO", "the text reports a positive development and the price has not moved much yet"
    if hint == "negative":
        return "BEARISH SCENARIO", "the text reports a negative development and the price has not moved much yet"
    return "INSUFFICIENT EVIDENCE", "no direction in the text and no clear price reaction"


def analyse(ev: dict, ctx: Context, L=None) -> dict:
    """Analyse one event in place; returns the analysis. Earlier analyses stay in ev['versions'] when the
    classification or materiality changes."""
    now = S.iso(ctx.now)
    pub = S.parse_ts(ev["event_at"])
    react_day = ny_day_for_reaction(pub)
    comps = [_company(ctx, e) for e in ev["entities"] if e.get("kind", "").startswith("company") and e.get("ticker")]
    funds = [e["ticker"] for e in ev["entities"] if e.get("kind") == "fund"]
    pe = K.primary_entity(ev["entities"], ev["category"], ev["headline"])
    primary = next((c for c in comps if pe and c["ticker"] == pe.get("ticker")), None) if len(ev["entities"]) <= 4 else None
    unnamed = [c["ticker"] for c in comps if not c.get("in_headline", True)]
    start = (date.fromisoformat(react_day) - timedelta(days=420)).isoformat()
    syms = ["SPY"] + ([primary["ticker"]] if primary else []) + ([primary["sector_etf"]] if primary and primary.get("sector_etf") else [])
    mech = []
    if ev["category"] in MECH:
        mech = [{"market": a, "instruments": b, "mechanism": c} for a, b, c in MECH[ev["category"]]]
    elif primary:
        mech = [{"market": "The company", "instruments": [primary["ticker"]], "mechanism": f"{ev['category']} changes what investors expect from {primary['name']}"},
                {"market": f"Peers and sector ({primary.get('sector')})", "instruments": [primary["sector_etf"]] if primary.get("sector_etf") else [],
                 "mechanism": "peers can move on read-across from the same news"}]
        if ev["category"] in ("bankruptcy", "credit rating", "restatement or auditor"):
            mech.append({"market": "Credit", "instruments": ["HYG", "LQD"], "mechanism": "credit spreads of the issuer and its peers"})
    inst = sorted({i for m in mech for i in m["instruments"]} | set(funds))
    bars = ctx.get_bars(sorted(set(syms) | set(inst)), start)
    react = M.reaction(primary["ticker"], bars.get(primary["ticker"], []), bars.get("SPY", []), react_day) if primary else None
    cats = [tuple(c) for c in ev.get("cat_detail", [])]
    lead = {"source": ev["source_types"][0], "headline": ev["headline"], "summary": ev.get("summary", ""), "items": ev["articles"][0].get("items") or []}
    level, basis = K.materiality(cats, lead, ev["entities"], react, ctx.watch | set(ctx.holdings))
    if unnamed:
        basis.append("tagged by the provider but not named in the headline (not used as the event's company): " + ", ".join(unnamed))
    market_wide = ev["category"] in MARKET_WIDE and not comps and not ev.get("unverified_symbols")
    if not primary and not market_wide and level in ("HIGH", "MEDIUM") and not funds:
        level = "LOW"
        basis.append("capped at LOW: no US-listed company or fund with prices is identified, so no market reaction can be "
                     "measured and the bots cannot be affected directly")
    if primary:
        liq = _liquidity(bars.get(primary["ticker"], []))
        if liq is None and level in ("HIGH", "MEDIUM"):
            level = "LOW"
            basis.append(f"capped at LOW: no recent prices for {primary['ticker']} from the consolidated tape")
        if liq is not None and liq < MIN_DOLLAR_VOLUME and level in ("HIGH", "MEDIUM"):
            level = "LOW"
            basis.append(f"capped at LOW: {primary['ticker']} trades about ${liq / 1e6:.0f}M a day (under $50M)")
    if not ev.get("new_information", True) and level == "HIGH":
        level = "MEDIUM"
        basis.append("downgraded: not new information (" + ev.get("new_information_basis", "") + ")")
    ST.revise(ev, "materiality", level, "analysis " + now, now)
    ev["materiality_basis"] = basis
    # ---- comparable events and scenarios
    study, macro_moves, scen = None, {}, []
    if level in ("HIGH", "MEDIUM"):
        if primary and ev["category"] == "results" and primary.get("cik"):
            dates = S.earnings_dates(ctx.submissions(primary["cik"]))
            lb = ctx.get_bars(["SPY", primary["ticker"]], "2016-01-01")
            study = M.event_study(primary["ticker"], lb[primary["ticker"]], lb["SPY"], dates, exclude=react_day)
            study["source"] = "SEC EDGAR 8-K item 2.02 filing dates (earnings releases)"
        if ev["category"] in MACRO:
            days = _macro_dates(ctx, ev)
            if days:
                lb = ctx.get_bars(["SPY", "IEF", "UUP", "GLD"], "2016-01-01")
                macro_moves = {s: M.raw_event_moves(lb[s], days, exclude=react_day) for s in ("SPY", "IEF", "UUP", "GLD")}
        for t in ([primary["ticker"]] if primary else []) + [i for i in inst if i in ETFS][:6]:
            mine = bool(primary) and t == primary["ticker"]
            tb = bars.get(t) or ctx.bars.get(t, [])
            sc = M.scenarios(t, tb, study if mine else None, react if mine else None,
                             M.pre_event(tb, react_day) if mine and react is None else None)
            sc["is_fund"] = t in ETFS
            scen.append(sc)
    reg = M.regime(bars.get("SPY") or ctx.bars.get("SPY", []), react_day)
    cls, cls_why = classify_implication(ev, react, primary)
    trading = _trading(ev, primary, react, cls, study, reg)
    longterm = _long_term(ev, inst, primary, ctx)
    risk = _risk(ev, inst, ctx)
    analysis = {"analysed_at": now, "reaction_day": react_day, "companies": comps, "instruments": inst, "mechanisms": mech,
                "reaction": react, "event_study": _brief_study(study), "macro_moves": macro_moves, "scenarios": scen,
                "classification": cls, "classification_basis": cls_why, "trading": trading, "long_term": longterm,
                "portfolio_risk": risk, "short_term": _short_term(ev, react, study, macro_moves, reg),
                "knowledge_links": knowledge_links(ev, inst, ctx),
                "long_term_horizons": _long_term_horizons(ev, primary)}
    old = (ev.get("analysis") or {}).get("classification")
    if old and old != cls:
        ev.setdefault("versions", []).append({"at": now, "field": "classification", "was": old, "now": cls,
                                              "reason": "re-analysis with newer prices or articles"})
    ev["analysis"] = analysis
    ev["needs_analysis"] = False
    if L is not None and level in ("HIGH", "MEDIUM"):
        for sc in scen:
            MEM.record(L, ev, sc, cls, now)
    return analysis


def _brief_study(st: dict | None):
    if not st:
        return None
    return {k: st.get(k) for k in ("ticker", "n", "events_offered", "used", "skipped", "stats", "source")}


def _macro_dates(ctx: Context, ev: dict) -> list[str]:
    h = ev["headline"].lower()
    if ev["category"] == "rate decision" or "fomc" in h:
        return [m["date"] for m in ctx.fomc]
    if "pce" in h or "personal income" in h or "personal consumption" in h:
        return sorted({datetime.fromisoformat(b["at_ny"]).date().isoformat() for b in ctx.bea if b["name"].startswith("Personal Income and Outlays")})
    if ev["category"] == "growth release" and ("gdp" in h or "gross domestic product" in h):
        return sorted({datetime.fromisoformat(b["at_ny"]).date().isoformat() for b in ctx.bea if b["name"].startswith("Gross Domestic Product")})
    name = "Consumer Price Index" if ev["category"] == "inflation release" else "Employment Situation" if ev["category"] == "employment release" else None
    if name:
        return sorted({datetime.fromisoformat(b["at_ny"]).date().isoformat() for b in ctx.bls if b["name"].startswith(name)})
    return []


def _short_term(ev, react, study, macro_moves, reg=None) -> dict:
    out = {}
    if reg:
        out["market regime"] = reg["label"] + f" (as of the {reg['as_of']} close, before the event)"
    if react:
        out["observed"] = (f"{react['ticker']} {react['total']:+.2%} from the {react['pre_event_date']} close to the "
                           f"{react['last_date']} close ({react['sessions_since']} session(s)); abnormal vs SPY {react['abnormal']:+.2%} "
                           f"({react['z']:+.1f} standard deviations)" if react.get("z") is not None else "")
    if study and study.get("n", 0):
        s1, s5 = (study.get("stats") or {}).get(1), (study.get("stats") or {}).get(5)
        if s1:
            out["intraday and next session"] = (f"past {study['n']} comparable events: median abnormal move {s1['median']:+.2%}, "
                                                f"typical size {s1['abs_median']:.2%}, up {s1['share_positive']:.0%} of the time")
        if s5:
            out["next week"] = f"median abnormal move over 5 sessions {s5['median']:+.2%} (20th-80th: {s5['p20']:+.2%} to {s5['p80']:+.2%})"
    for s, mv in (macro_moves or {}).items():
        if mv.get("n"):
            out[f"{s} on past release days"] = (f"{mv['n']} past events: median absolute move {mv['median_abs_move']:.2%} "
                                                f"({mv['median_abs_z']:.1f}x a normal day), up {mv['share_up']:.0%} of the time")
    if not out:
        out["note"] = "no observed reaction and no comparable sample yet"
    out["next month"] = "not estimated: no validated model links this kind of news to one-month returns"
    return out


def _long_term_horizons(ev, primary) -> dict:
    if ev["category"] in MACRO:
        return {"1-3 months": "depends on whether the release changes the expected policy-rate path; not quantified here",
                "3-6 months": "unknown: needs the next releases and the rate path", "6-12 months": "unknown"}
    if primary and ev["category"] in ("results", "merger or acquisition", "restructuring", "bankruptcy", "restatement or auditor"):
        return {"1-3 months": "check the next 10-Q: revenue, margins, free cash flow and guidance against this release",
                "3-6 months": "unknown until filed figures confirm the change", "6-12 months": "unknown: no source-backed fundamental model run"}
    return {"1-3 months": "unknown", "3-6 months": "unknown", "6-12 months": "unknown"}


def _trading(ev, primary, react, cls, study=None, reg=None) -> dict:
    out = {"classification": cls, "qualification": "NOT QUALIFIED: no strategy validated under the Financial Brain 40.0 "
           "standard trades on news; a news-based setup needs its own pre-registered test first. From 7 Dec 2026 the day "
           "trader runs the owner's no-trade paper policy.", "orders": "none (research only)"}
    if cls in ("BULLISH SCENARIO", "BEARISH SCENARIO") and primary and react:
        up = cls == "BULLISH SCENARIO"
        s5 = ((study or {}).get("stats") or {}).get(5) if study and study.get("n", 0) >= M.MIN_SAMPLE else None
        out.update({
            "security": f"{primary['name']} ({primary['ticker']})", "potential_direction": "long" if up else "short",
            "time_horizon": "next session to one week (the horizons with a comparable-event sample)" if s5 else
                            "next session only: no comparable-event sample for longer horizons",
            "verified_context": (f"pre-event close {react['pre_event_close']:.2f} on {react['pre_event_date']}; last close "
                                 f"{react['last_close']:.2f} on {react['last_date']}; abnormal move so far {react['abnormal']:+.2%}"
                                 + (f"; {reg['label']}" if reg else "")),
            "conditions_required": "a validated entry rule firing on its own (news is context, never the trigger)",
            "entry_considerations": f"reference: pre-event close {react['pre_event_close']:.2f} on {react['pre_event_date']}",
            "invalidation": f"a close {'below' if up else 'above'} {react['pre_event_close']:.2f} (back through the pre-event level)",
            "exit_conditions": "the validated rule's own stop and target; otherwise the end of the horizon above",
            "risk_constraints": "the kill switch (2% daily loss, 8% drawdown, 1% risk per order) and the $500-a-trade limit "
                                "apply to any paper test",
            "supporting_evidence": f"the text: {'; '.join(ev.get('direction_basis') or []) or 'direction words'}"
                                   + (f"; past comparable events: median {s5['median']:+.2%} over 5 sessions (n={study['n']})" if s5 else ""),
            "contradictory_evidence": ("past comparable events moved the other way more often than not"
                                       if s5 and ((s5["median"] < 0) == up) else
                                       "none measured; the 20th-80th range of past moves spans both directions" if s5 else
                                       "not measured: no comparable-event sample"),
            "model_limitations": "direction words in a headline are not a forecast; small samples, regime changes and costs; "
                                 "no consensus data, so the surprise is unknown",
            "risk_factors": "earnings drift and reversal both occur; small samples; costs; the kill switch and the "
                            "$500-a-trade limit apply to any paper test"})
    return out


def _long_term(ev, inst, primary, ctx) -> dict:
    held = sorted(set(inst) & set(k for k in ctx.holdings if not k.startswith("_")))
    out = {"held_instruments_affected": held,
           "thesis": "the long-term bot's thesis is about momentum across asset classes (H-008): news does not change its "
                     "month-end signal; it is recorded as context for the holdings it touches"}
    if held:
        rec = {"at": S.iso(ctx.now), "event_id": ev["id"], "headline": ev["headline"], "instruments": held,
               "original_thesis": "the top-three momentum asset classes above T-bills keep outperforming (H-008)",
               "new_evidence": f"{ev['category']}: {ev['headline']}", "assumptions_affected": "none of the rule's inputs (prices only)",
               "valuation_implications": "not modelled", "uncertainty": "high: one event", "further_investigation": "only if prices confirm at the month-end signal"}
        ST.append_jsonl(ST.THESIS, rec)
        out["recorded"] = "state/news/thesis_evidence.jsonl"
    if primary:
        out["company_thesis"] = "INSUFFICIENT EVIDENCE: the bots hold no company-specific theses; long-term effects need filed figures"
    return out


KNOWLEDGE = {
    "macro": ["Recession lights are context, not trading rules", "18 - Long-Term Research"],
    "long-term holdings": ["10 - Live Paper Account", "Momentum across asset classes is the long-term bot's edge"],
    "day trader": ["12 - Live Day Trading", "17 - Day Trader Research"],
    "company": ["00 - Trading Opportunity Agent"],
}


def knowledge_links(ev, inst, ctx) -> list[str]:
    """Notes of the Financial Brain this event bears on, by what it touches: the macro research for market-wide
    releases, the long-term account for its holdings, the day trader for its symbols, the opportunity agent for a
    company. notes.link() keeps only notes that exist."""
    out = []
    if ev["category"] in MACRO:
        out += KNOWLEDGE["macro"]
    held = set(inst) & {k for k in ctx.holdings if not k.startswith("_")}
    if held:
        out += KNOWLEDGE["long-term holdings"]
    syms = {e.get("ticker") for e in ev["entities"] if e.get("in_headline", True)}
    if syms & ctx.watch:
        out += KNOWLEDGE["day trader"]
    if any(e.get("kind", "").startswith("company") and e.get("in_headline", True) for e in ev["entities"]):
        out += KNOWLEDGE["company"]
    return list(dict.fromkeys(out))


RISK42 = {"rate decision": ("D1.", "D2."), "inflation release": ("D1.", "D2."), "central bank": ("D1.", "D2."),
          "employment release": ("D1.", "D2.", "C."), "labour indicator": ("D1.", "D2.", "C."), "growth release": ("C.",),
          "geopolitics or trade": ("A.", "E.")}


def fb42_scenarios(category: str) -> list[dict]:
    """The portfolio risk agent's own predefined stress scenarios for the long-term paper account that match this kind
    of event (read from state/risk42.json, written by FB42; never recomputed here)."""
    want = RISK42.get(category)
    if not want:
        return []
    r = ST.load(ST.ROOT / "state" / "risk42.json", {})
    return [{"name": x["name"], "loss": x.get("loss"), "loss_usd": x.get("loss_$"), "as_of": r.get("as_of")}
            for x in r.get("scenarios") or [] if str(x.get("name", "")).startswith(want)]


def _risk(ev, inst, ctx) -> list[dict]:
    held = {k: v for k, v in ctx.holdings.items() if not k.startswith("_")}
    out = []
    sc = fb42_scenarios(ev["category"])
    for s in sorted(set(inst) & set(held)):
        out.append({"event_id": ev["id"], "instrument": s, "bot": held[s]["bot"], "market_value": held[s]["market_value"],
                    "exposure": ASSET_CLASS.get(s, "Equities"), "materiality": ev["materiality"],
                    "holdings_as_of": ctx.holdings.get("_as_of"), "fb42_scenarios": sc,
                    "note": "routed to the portfolio risk agent (FB42); no rebalancing here"})
    return out


def report_section(ev: dict) -> list[str]:
    """Which dashboard sections an event belongs to."""
    a = ev.get("analysis") or {}
    secs = set()
    if ev["category"] in MACRO:
        secs.add("Macroeconomics")
    for i in a.get("instruments") or []:
        secs.add(ASSET_CLASS.get(i, "Equities"))
    if ev["category"] in ("credit rating", "bankruptcy"):
        secs.add("Credit")
    if a.get("companies"):
        secs.add("Equities")
    return [s for s in REPORT_SECTIONS if s in secs] or ["Equities"]
