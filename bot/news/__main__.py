"""
python -m bot.news <command> [argument]      Financial Brain 43.0: the Global Market Intelligence Analyst (research only)

  run                 the scheduled job: probe, scan, retype, catalysts, analyze, review, risk, alerts, notes, checkpoint
  probe               which sources work right now (nothing is assumed)
  scan                fetch new items (Alpaca/Benzinga news, Federal Reserve, SEC 8-K) and fold them into events
  retype              re-type stored events made under older event-type rules (headline and 8-K items; recorded)
  analyze [EVENT-ID]  analyse the events that need it, or one event
  company TICKER      fetch and analyse the last 7 days of news on one company
  sector NAME         material events whose companies map to that sector (e.g. Energy, Financials)
  macro               macro events and the official release calendar
  implications        research classification and conditional, NOT QUALIFIED trading ideas of material events
  catalysts           official calendars (BLS, FOMC), company-announced results dates, today's news on the bots'
                      symbols -> state/news/catalysts.json
  risk                material events touching the bots' paper holdings -> state/news/risk_feed.json (for FB42)
  alerts              important new events by the rules in state/news/alert_rules.json -> a GitHub Issue (in the workflow)
  review              append outcomes for assessments whose horizon has passed; rewrite Forecast Evaluation
  brief               rewrite the briefing, the event notes and the dashboard from stored state
  selftest            offline run on labelled historical fixtures (no network, nothing presented as current)
Network commands need the Alpaca keys and SEC_USER_AGENT (GitHub secrets): run them in GitHub Actions.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone

from . import alerts as AL
from . import analysis as A
from . import classify as K
from . import memory as MEM
from . import notes as N
from . import sources as S
from . import store as ST

CHECKPOINT = ST.ROOT / "Company" / "_registry" / "expansion_checkpoint_43.json"
FULL_TICKER_SCAN = 3000


def _ctx(offline=False):
    api, tickers = None, {}
    status = ST.load(ST.STATUS, {})
    if not offline:
        try:
            api = S.alpaca()
        except Exception as e:  # noqa: BLE001
            print(f"no Alpaca access here ({type(e).__name__}): price and news commands run in GitHub")
        try:
            tickers = S.sec_tickers()
        except Exception as e:  # noqa: BLE001
            print(f"SEC ticker file not reachable ({e}): tickers stay unverified this run")
    ctx = A.Context(api=api, tickers=tickers, offline=offline or api is None)
    cal = ST.load(ST.DIR / "calendar.json", {})
    ctx.fomc, ctx.bls, ctx.bea = cal.get("fomc", []), cal.get("bls", []), cal.get("bea", [])
    return ctx, status


def _save_status(status, providers=None, stats=None, ctx=None):
    if providers:
        status["providers"] = {**status.get("providers", {}), **providers}
    if stats:
        status["last_stats"] = stats
        tot = status.setdefault("totals", {})
        for k, v in stats.items():
            tot[k] = tot.get(k, 0) + v
    status["last_refresh"] = S.iso(ctx.now if ctx else ST.utc_now())
    ST.save(ST.STATUS, status)


def scan(ctx, status) -> dict:
    """Fetch everything new since the last scan (first run: the last 24 hours)."""
    since = S.parse_ts(status.get("last_scan_until")) or (ctx.now - timedelta(hours=24))
    since = min(since, ctx.now - timedelta(minutes=5))
    items, prov = [], {}

    def take(name, fn):
        try:
            got = fn()
            items.extend(got)
            ts = sorted(x.get("published_at") or "" for x in got)
            prov[name] = {"ok": True, "items": len(got), "newest": ts[-1] if ts else None, "checked": S.iso(ctx.now)}
        except Exception as e:  # noqa: BLE001
            prov[name] = {"ok": False, "error": str(e)[:160], "checked": S.iso(ctx.now)}

    if ctx.api is not None:
        take("alpaca_news", lambda: S.alpaca_news(ctx.api, since - timedelta(minutes=10), ctx.now, limit_pages=60))
    else:
        prov["alpaca_news"] = {"ok": False, "error": "no Alpaca keys in this environment", "checked": S.iso(ctx.now)}
    take("fed_press", lambda: [x for x in S.fed_press() if x["published_at"] >= S.iso(since - timedelta(days=2))])
    take("sec_8k", lambda: [x for x in S.sec_8k() if x["published_at"] >= S.iso(since - timedelta(hours=6))])
    ev = ST.events()
    stats = A.ingest(items, ctx, ev)
    for e in ev.values():                       # licensed wire text is not kept (public repo): official text only
        if "alpaca" in e.get("source_types", []) and not set(e["source_types"]) & {"fed", "sec"}:
            e["summary"] = ""
    stats["pruned"] = ST.prune(ev, ctx.now)
    ST.save_events(ev)
    status["last_scan_until"] = S.iso(ctx.now)
    _save_status(status, prov, stats, ctx)
    print(f"scan: {json.dumps(stats)}")
    return stats


def catalysts(ctx) -> dict:
    cal = ST.load(ST.DIR / "calendar.json", {})
    for name, fn in (("bls", S.bls_calendar), ("bea", S.bea_calendar), ("fomc", S.fomc_calendar)):
        if ctx.offline:
            break
        try:
            cal[name] = fn()
            cal[f"{name}_checked"] = S.iso(ctx.now)
        except Exception as e:  # noqa: BLE001
            cal[f"{name}_error"] = str(e)[:160]
    ST.save(ST.DIR / "calendar.json", cal)
    ctx.fomc, ctx.bls, ctx.bea = cal.get("fomc", []), cal.get("bls", []), cal.get("bea", [])
    horizon = S.iso(ctx.now + timedelta(days=14))
    up = []
    for b in cal.get("bls", []):
        if S.iso(ctx.now) <= b["at"] <= horizon:
            major = any(b["name"].startswith(x) for x in ("Consumer Price Index", "Employment Situation", "Producer Price Index",
                                                         "Job Openings", "Real Earnings", "Employment Cost Index"))
            up.append({"at": b["at"], "at_ny": b["at_ny"], "name": b["name"], "publisher": b["publisher"],
                       "note": "08:30 New York, before the open: gaps at the open are common" if major else "scheduled release", "major": major})
    for b in cal.get("bea", []):
        if S.iso(ctx.now) <= b["at"] <= horizon:
            major = any(b["name"].startswith(x) for x in ("Gross Domestic Product", "Personal Income and Outlays", "GDP"))
            up.append({"at": b["at"], "at_ny": b["at_ny"], "name": b["name"], "publisher": b["publisher"],
                       "note": ("08:30 New York, before the open: GDP and PCE inflation can move rates and stocks" if major
                                else "scheduled release"), "major": major})
    for f in cal.get("fomc", []):
        if S.iso(ctx.now) <= f["statement_at"] <= horizon:
            up.append({"at": f["statement_at"], "at_ny": datetime.fromisoformat(f["statement_at"]).astimezone(A.NY).isoformat(),
                       "name": "FOMC statement" + (" and projections" if f["projections"] else ""), "publisher": f["publisher"],
                       "note": "14:00 New York, during the session: the day trader's open positions are exposed", "major": True})
    ev = ST.events()
    today = ctx.now.astimezone(A.NY).date().isoformat()
    known = {(c["symbol"], c["date"]): c for c in cal.get("company_dates", [])}
    for e in ev.values():
        if "earnings date" not in e.get("categories", []):
            continue
        d = K.announced_date(e["headline"])
        tick = next((x for x in e["entities"] if x.get("ticker") and x.get("kind", "").startswith("company")), None)
        if d and tick and (tick["ticker"], d) not in known:
            known[(tick["ticker"], d)] = {"date": d, "symbol": tick["ticker"], "name": tick["name"], "event_id": e["id"],
                                          "headline": e["headline"][:160], "url": e["articles"][0].get("url"),
                                          "published_at": e["first_published"],
                                          "source": "the company's own announcement, carried by the licensed news wire (date written in the headline)"}
    cal["company_dates"] = sorted((c for c in known.values() if c["date"] >= today), key=lambda c: (c["date"], c["symbol"]))
    ST.save(ST.DIR / "calendar.json", cal)
    for c in cal["company_dates"]:              # date only (no time of day), so kept apart from upcoming[] (UTC timestamps)
        c["bots_symbol"] = c["symbol"] in ctx.watch or c["symbol"] in ctx.holdings
    up.sort(key=lambda x: x["at"])
    watch = []
    for e in ev.values():
        if e["first_published"][:10] < (ctx.now - timedelta(hours=20)).date().isoformat():
            continue
        for ent in e["entities"]:
            if ent.get("ticker") in ctx.watch:
                watch.append({"symbol": ent["ticker"], "event_id": e["id"], "headline": e["headline"][:160], "category": e["category"],
                              "materiality": e["materiality"], "published_at": e["first_published"]})
    out = {"generated": S.iso(ctx.now), "for_session": today, "upcoming": up, "watch_news": sorted(watch, key=lambda x: x["published_at"]),
           "company_dates": cal["company_dates"],
           "note": "information for the day trader and the Trading Opportunity Agent (FB41); not a trading rule or a restriction "
                   "unless the owner adopts one", "sources": ["BLS release calendar (iCalendar)", "FOMC calendar (federalreserve.gov)"]}
    ST.save(ST.CATALYSTS, out)
    print(f"catalysts: {len(up)} scheduled in 14 days, {len(cal['company_dates'])} company-announced results dates, "
          f"{len(watch)} news items on the bots' symbols")
    return out


def _wants_analysis(e, ctx) -> bool:
    if not e.get("needs_analysis"):
        return False
    base = max((["INSUFFICIENT EVIDENCE", "LOW", "MEDIUM", "HIGH"].index(c[1]) for c in e.get("cat_detail", [])), default=0)
    syms = {x.get("ticker") for x in e["entities"]}
    return (base >= 2 or e["category"] in A.MACRO or bool(syms & (ctx.watch | set(ctx.holdings)))
            or bool(e.get("analysis")))          # analysed before: analysed again, so its note never goes stale


def retype(ctx) -> list[str]:
    ev = ST.events()
    protected = {p.stem for p in N.EVENTS_DIR.glob("*.md")} | {r["data"].get("event_id") for r in MEM.log().load() if r["kind"] == "assessment"}
    now = S.iso(ctx.now)
    redo = A.reclassify(ev, now, protected)
    ST.save_events(ev)
    merged = sum(1 for e in ev.values() for v in e.get("versions", []) if v["field"] == "merged" and v["at"] == now)
    split = sum(1 for e in ev.values() for v in e.get("versions", []) if v["field"] == "split" and v["at"] == now and str(v["was"]).startswith("EV-"))
    print(f"retype: {len(redo)} stored events re-typed under event-type rules {K.RULES}; {split} split out as separate stories, "
          f"{merged} merged into an earlier event with the same identity")
    return redo


def analyze(ctx, only: str | None = None) -> int:
    ev = ST.events()
    L = MEM.log()
    n = 0
    for k, e in sorted(ev.items(), key=lambda kv: kv[1]["first_published"]):
        if only and k != only:
            continue
        if not only and not _wants_analysis(e, ctx):
            if e.get("materiality") == "pending" or e.get("needs_analysis"):
                base = max((c[1] for c in e.get("cat_detail", [])), key=["INSUFFICIENT EVIDENCE", "LOW", "MEDIUM", "HIGH"].index, default="LOW")
                ST.revise(e, "materiality", "LOW" if base in ("LOW", "MEDIUM", "HIGH") else "INSUFFICIENT EVIDENCE",
                          f"text only, event-type rules {K.RULES}", S.iso(ctx.now))
                e["materiality_basis"] = ["text only: event type " + ", ".join(e["categories"]), "not price-checked (low base level and no symbol the bots trade)"]
                e["needs_analysis"] = False
            continue
        if ctx.offline and e["category"] not in A.MACRO and not only:
            continue
        try:
            A.analyse(e, ctx, L)
            n += 1
        except Exception as ex:  # noqa: BLE001 - one bad event must not stop the run
            e.setdefault("errors", []).append(f"{S.iso(ctx.now)}: {type(ex).__name__}: {str(ex)[:160]}")
    ST.save_events(ev)
    print(f"analyze: {n} events analysed")
    return n


def risk(ctx) -> list:
    ev = ST.events()
    feed = [r for e in ev.values() if e.get("materiality") in ("HIGH", "MEDIUM")
            for r in ((e.get("analysis") or {}).get("portfolio_risk") or [])
            if e["first_published"] >= S.iso(ctx.now - timedelta(days=3))]
    out = {"generated": S.iso(ctx.now), "holdings_as_of": ctx.holdings.get("_as_of"), "entries": feed,
           "for": "the Portfolio Risk and Crash Protection Agent (FB42); research only, no rebalancing"}
    ST.save(ST.RISK_FEED, out)
    print(f"risk: {len(feed)} event-holding links in the last 3 days")
    return feed


def alerts(ctx) -> list:
    new = AL.evaluate(ST.events(), ctx.now)
    path = AL.deliver(new, ctx.now)
    print(f"alerts: {len(new)} new" + (f" (issue body {path})" if path else "") + (": " + "; ".join(x["event_id"] for x in new) if new else ""))
    return new


def review(ctx) -> int:
    L = MEM.log()
    recs = [r for r in L.load() if r["kind"] == "assessment"]
    syms = sorted({r["data"]["instrument"] for r in recs})
    if syms and not ctx.offline:
        ctx.get_bars(syms, (ctx.now - timedelta(days=120)).date().isoformat())
    new = MEM.evaluate(L, ctx.bars)
    N.evaluation_note(MEM.summary(L), len(recs))
    print(f"review: {len(new)} new outcomes, {len(recs)} assessments in memory")
    return len(new)


def brief(ctx, status) -> None:
    ev = ST.events()
    day = ctx.now.astimezone(A.NY).date().isoformat()
    for e in ev.values():
        if (e.get("materiality") in ("HIGH", "MEDIUM") and e.get("analysis")) or (N.EVENTS_DIR / f"{e['id']}.md").exists():
            N.event_note(e)
    nc = N.company_notes(ev)
    cat = ST.load(ST.CATALYSTS, {})
    N.catalysts_note(cat)
    N.briefing(ev, status, cat, (ctx.now).date().isoformat())
    rf = ST.load(ST.RISK_FEED, {}).get("entries", [])
    N.dashboard(ev, status, cat, rf, day)
    print(f"brief: notes written ({nc} company notes)")


def checkpoint(ctx, status) -> dict:
    ev = ST.events()
    mat = [e for e in ev.values() if e.get("materiality") in ("HIGH", "MEDIUM")]
    L = MEM.log()
    doc = {"version": "43.0", "name": "Global Market Intelligence Analyst", "updated": S.iso(ctx.now),
           "status": "operational in GitHub Actions (scheduled weekdays 12:47 and 21:23 UTC); research only",
           "providers": status.get("providers"), "last_refresh": status.get("last_refresh"), "totals": status.get("totals"),
           "event_type_rules": K.RULES, "events_stored": len(ev), "material_events": len(mat),
           "materiality_counts": {m: sum(1 for e in ev.values() if e.get("materiality") == m) for m in ("HIGH", "MEDIUM", "LOW", "INSUFFICIENT EVIDENCE")},
           "latest_material_event": max(mat, key=lambda e: e["first_published"])["id"] if mat else None,
           "assessments": sum(1 for r in L.load() if r["kind"] == "assessment"),
           "outcomes": sum(1 for r in L.load() if r["kind"] == "outcome"), "chain_intact": L.verify()[0],
           "interfaces": {"day trader / FB41": "state/news/catalysts.json", "FB42 portfolio risk": "state/news/risk_feed.json",
                          "long-term thesis context": "state/news/thesis_evidence.jsonl"},
           "no_orders": True, "commands": "python -m bot.news -h"}
    ST.save(CHECKPOINT, doc)
    return doc


def selftest() -> int:
    """Offline: labelled historical fixtures through ingest, materiality, notes; nothing is presented as current."""
    import unittest
    suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_news")
    r = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if r.wasSuccessful() else 1


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "help"
    arg = argv[1] if len(argv) > 1 else None
    if cmd in ("help", "-h", "--help"):
        print(__doc__)
        return 0
    if cmd == "probe":
        print(json.dumps(S.probe(), indent=1))
        return 0
    if cmd == "selftest":
        return selftest()
    ctx, status = _ctx()
    if cmd == "run":
        p = S.probe(ctx.api)
        status["probe"] = p
        scan(ctx, status)
        changed = retype(ctx)
        catalysts(ctx)
        analyze(ctx)
        if changed:
            print(f"retype: {A.amend_assessments(MEM.log(), ST.events(), changed, S.iso(ctx.now))} published assessments amended")
        review(ctx)
        risk(ctx)
        alerts(ctx)
        status = ST.load(ST.STATUS, status)
        brief(ctx, status)
        checkpoint(ctx, status)
        return 0
    if cmd == "scan":
        scan(ctx, status); return 0
    if cmd == "retype":
        changed = retype(ctx)
        if changed and not ctx.offline:
            analyze(ctx)
            print(f"retype: {A.amend_assessments(MEM.log(), ST.events(), changed, S.iso(ctx.now))} published assessments amended")
            brief(ctx, ST.load(ST.STATUS, status))
        return 0
    if cmd == "analyze":
        analyze(ctx, arg); brief(ctx, ST.load(ST.STATUS, status)); return 0
    if cmd == "company":
        sym = (arg or "").upper()
        if not sym:
            print("usage: python -m bot.news company TICKER"); return 2
        if ctx.api is None:
            print("company news needs the Alpaca keys: run it in GitHub"); return 1
        items = S.alpaca_news(ctx.api, ctx.now - timedelta(days=7), ctx.now, symbols=[sym], limit_pages=10)
        ev = ST.events(); st = A.ingest(items, ctx, ev); ST.save_events(ev)
        for k, e in ev.items():
            if any(x.get("ticker") == sym for x in e["entities"]) and e.get("needs_analysis"):
                analyze(ctx, k)
        ev = ST.events()
        for e in sorted((e for e in ev.values() if any(x.get("ticker") == sym for x in e["entities"])), key=lambda e: e["first_published"]):
            a = e.get("analysis") or {}
            print(f"{e['first_published'][:16]} {e['materiality']:8s} {a.get('classification', '-'):26s} {e['headline'][:100]}")
        print(json.dumps(st)); brief(ctx, ST.load(ST.STATUS, status)); return 0
    if cmd == "sector":
        name = (arg or "").lower()
        for e in ST.events().values():
            comps = (e.get("analysis") or {}).get("companies") or []
            if any(name in (c.get("sector") or "").lower() for c in comps) and e["materiality"] in ("HIGH", "MEDIUM"):
                print(f"{e['first_published'][:16]} {e['materiality']:8s} {e['analysis']['classification']:26s} {e['headline'][:100]}")
        return 0
    if cmd == "macro":
        catalysts(ctx)
        for e in sorted(ST.events().values(), key=lambda e: e["first_published"]):
            if e["category"] in A.MACRO:
                print(f"{e['first_published'][:16]} {e['materiality']:8s} {e['category']:18s} {e['headline'][:100]}")
        return 0
    if cmd == "implications":
        for e in sorted(ST.events().values(), key=lambda e: e["first_published"]):
            a = e.get("analysis") or {}
            if e["materiality"] in ("HIGH", "MEDIUM") and a:
                t = a["trading"]
                print(f"{e['id']}: {a['classification']} | direction {t.get('potential_direction', 'none')} | "
                      f"invalidation {t.get('invalidation', '-')} | NOT QUALIFIED")
        return 0
    if cmd == "catalysts":
        catalysts(ctx); brief(ctx, ST.load(ST.STATUS, status)); return 0
    if cmd == "risk":
        risk(ctx); return 0
    if cmd == "alerts":
        alerts(ctx); return 0
    if cmd == "review":
        review(ctx); return 0
    if cmd == "brief":
        brief(ctx, status); return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
