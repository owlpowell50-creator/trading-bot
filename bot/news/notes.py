"""
bot/news/notes.py - the agent's Obsidian notes (written in the repo, mirrored into the vault's Bot/ folder).

  Company/00 - Daily Market Intelligence.md                 the dashboard
  Company/Market Intelligence/Events/<event id>.md          one canonical report per material event
  Company/Market Intelligence/Companies/<name> (<ticker>).md one identity note per company that appears in one
  Company/Market Intelligence/Briefings/Briefing <date>.md  the daily briefing (the archive)
  Company/Market Intelligence/Upcoming Catalysts.md
  Company/Market Intelligence/Forecast Evaluation.md
Licensed wire text (Benzinga summaries) is never copied into a note: headlines, links and timestamps only.
Wikilinks point only at notes that exist in the repo when the note is written.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from . import analysis as A
from .store import ROOT

NY = ZoneInfo("America/New_York")
BASE = ROOT / "Company" / "Market Intelligence"
DASH = ROOT / "Company" / "00 - Daily Market Intelligence.md"
EVENTS_DIR, COMP_DIR, BRIEF_DIR = BASE / "Events", BASE / "Companies", BASE / "Briefings"
CATALYSTS_NOTE, EVAL_NOTE = BASE / "Upcoming Catalysts.md", BASE / "Forecast Evaluation.md"
ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "INSUFFICIENT EVIDENCE": 3, "pending": 4}


def _exists(name: str) -> bool:
    return any(ROOT.glob(f"**/{name}.md"))


def link(name: str, label: str | None = None) -> str:
    """A wikilink only if the target note exists in the repo; plain text otherwise."""
    if _exists(name):
        return f"[[{name}|{label}]]" if label else f"[[{name}]]"
    return label or name


def safe(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|#^\[\]]', "", name).strip()[:90]


def company_note(c: dict) -> str:
    """Note name from the SEC's legal name (other agents link these names: do not change the scheme)."""
    return safe(f"{c['name']} ({c['ticker']})") if c.get("ticker") else safe(f"{c.get('name') or 'CIK'} (CIK {c.get('cik')})")


def ts(s: str | None) -> str:
    if not s:
        return "—"
    dt = datetime.fromisoformat(s)
    return f"{dt.strftime('%Y-%m-%d %H:%M')} UTC ({dt.astimezone(NY).strftime('%H:%M')} New York)"


def _front(kind: str, extra: dict | None = None, cats=('"[[Research]]"',)) -> list[str]:
    L = ["---", f"type: {kind}", "categories:"] + [f"  - {c}" for c in cats]
    for k, v in (extra or {}).items():
        if isinstance(v, list):
            L += [f"{k}:"] + [f"  - {x}" for x in v]
        elif v is not None:
            L.append(f"{k}: {v}")
    L += ["tags:", "  - market-intelligence", "  - financial-brain-43", "---", ""]
    return L


def _write(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines).rstrip() + "\n"
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def _verification(ev: dict) -> str:
    src = set(ev.get("source_types") or [])
    parts = []
    if src & {"fed", "sec"}:
        parts.append("primary source (official)")
    if "alpaca" in src:
        parts.append("licensed news wire (Benzinga via Alpaca)")
    pubs = sorted({a.get("publisher") or a["source"] for a in ev["articles"]})
    if len(pubs) > 1:
        parts.append("reported by " + ", ".join(pubs))
    if ev.get("unverified_symbols"):
        parts.append("tickers not verified: " + ", ".join(ev["unverified_symbols"]))
    if "alpaca" in src and not src & {"fed", "sec"}:
        parts.append("not confirmed by a primary source yet")
    return "; ".join(parts)


def _money(x):
    return f"{x:,.2f}"


def event_note(ev: dict) -> None:
    a = ev.get("analysis") or {}
    comps = a.get("companies") or []
    L = _front("market-intelligence-event", {"event_id": ev["id"], "materiality": ev["materiality"],
                                             "classification": a.get("classification"), "category": ev["category"],
                                             "published": ev["first_published"], "updated": (a.get("analysed_at") or "")[:10],
                                             "tickers": [c["ticker"] for c in comps if c.get("ticker")] or None})
    L += [f"# MARKET INTELLIGENCE REPORT: {ev['headline'][:120]}", "",
          f"**EVENT:** {ev['headline']} ({ev['category']})  ",
          f"**Publication timestamp:** {ts(ev['first_published'])}  ",
          f"**Event timestamp:** {ts(ev['event_at'])}: {ev['event_time_basis']}  ",
          f"**Sources:** " + " · ".join(f"[{a_['publisher'] or a_['source']}]({a_['url']})" for a_ in ev["articles"][:6] if a_.get("url"))
          + (f" (+{len(ev['articles']) - 6} more)" if len(ev["articles"]) > 6 else "") + "  ",
          f"**Verification status:** {_verification(ev)}  ",
          f"**New information:** {'yes' if ev.get('new_information') else 'no'}: {ev.get('new_information_basis')}  ",
          f"**Materiality:** {ev['materiality']}. " + "; ".join(ev.get("materiality_basis") or []), "",
          "> [!info] Research only",
          "> A classification is not a trading signal and no order is placed from this note. Mechanisms below are "
          "hypotheses to check; observed numbers are marked observed.", "",
          "## EXECUTIVE SUMMARY", "",
          f"{ev['headline']}. Classified **{a.get('classification', '—')}**: {a.get('classification_basis', '')}. "
          + (f"The text's direction hint is {ev['direction_hint']} ({'; '.join(ev.get('direction_basis') or [])})."
             if ev.get("direction_hint") else "The text gives no clear direction."), ""]
    if ev.get("summary") and set(ev.get("source_types") or []) & {"fed", "sec"}:
        L += [f"Official text (excerpt): {ev['summary'][:300]}", ""]
    L += ["## WHY IT MATTERS", ""]
    L += [f"- **{m['market']}** ({', '.join(m['instruments']) or '—'}): {m['mechanism']}" for m in a.get("mechanisms") or []] \
        or ["- No mechanism mapped for this event type."]
    L += ["", "## AFFECTED MARKETS", ""]
    for c in comps:
        if not c.get("in_headline", True):
            L.append(f"- {c['name']} ({c['ticker']}): tagged by the provider, but the headline does not name this company "
                     "(the symbol may belong to a different company abroad), so it is not used ("
                     + link("A news ticker tag is trusted only when the headline names the company", "why") + ")")
            continue
        L.append(f"- {link(company_note(c), c['name'] + ' (' + c['ticker'] + ')')}: CIK {c.get('cik')}, {c.get('exchange') or '—'}, "
                 f"sector {c.get('sector', '—')} (SIC {c.get('sic') or '—'} {c.get('sic_description') or ''}, approximate mapping)")
    L += [f"- Instruments: {', '.join(a.get('instruments') or []) or '—'}", f"- Countries: {', '.join(ev.get('countries') or []) or '—'}", ""]
    st = a.get("short_term") or {}
    L += ["## SHORT-TERM IMPLICATIONS", "", f"- **Observed so far:** {st.get('observed') or 'no price reaction measured'}",
          f"- **Intraday / next session:** {st.get('intraday and next session') or 'no comparable sample'}",
          f"- **Next week:** {st.get('next week') or 'no comparable sample'}", f"- **Next month:** {st.get('next month')}"]
    L += [f"- **{k}:** {v}" for k, v in st.items() if k.endswith("release days")]
    if st.get("market regime"):
        L.append(f"- **Market regime:** {st['market regime']}")
    lt = a.get("long_term_horizons") or {}
    L += ["", "## LONG-TERM IMPLICATIONS", ""] + [f"- **{k}:** {v}" for k, v in lt.items()]
    L += ["", "## PRICE MOVEMENT SCENARIOS", ""]
    for sc in a.get("scenarios") or []:
        L += [f"### {sc['ticker']}", ""]
        if not sc.get("current"):
            L += ["PRICE RANGE NOT ESTIMABLE: " + sc.get("reason", "no verified price"), ""]
            continue
        cur = sc["current"]
        L.append(f"- **Current verified price:** {_money(cur['price'])} (close of {cur['as_of_close']}; {cur['source']})")
        ob = sc.get("observed")
        L.append(f"- **Observed post-event move:** {ob['total']:+.2%} since the {ob['pre_event_date']} close; abnormal vs SPY "
                 f"{ob['abnormal']:+.2%}" if ob else "- **Observed post-event move:** not measured (no company-specific reaction for this instrument)")
        ec = sc.get("event_conditional")
        if ec:
            for hname, v in ec.items():
                L.append(f"- **{hname}:** bear {_money(v['bear'])} ({v['bear_car']:+.1%}) · base {_money(v['base'])} "
                         f"({v['base_car']:+.1%}) · bull {_money(v['bull'])} ({v['bull_car']:+.1%})")
            L.append(f"- **Model:** {sc.get('event_conditional_basis')}")
        else:
            L.append(f"- **Event scenarios:** {sc.get('event_conditional_basis') or 'PRICE RANGE NOT ESTIMABLE: no comparable-event sample for this kind of event'}")
        for hname, v in (sc.get("vol_bands") or {}).items():
            L.append(f"- **Volatility band, {hname}:** {_money(v['low'])} to {_money(v['high'])} (+-{v['sigma_pct']:.1%}; "
                     "one standard deviation of recent daily moves, scaled by time: noise, not a forecast)")
        L += ["- **Uncertainty:** small samples, changing regimes and selection of comparable events; the band is not a "
              "trading range and the scenarios are illustrations, not calibrated forecasts", ""]
    if not a.get("scenarios"):
        L += ["PRICE RANGE NOT ESTIMABLE: the event is below MEDIUM materiality or has no instrument with verified prices.", ""]
    tr = a.get("trading") or {}
    L += ["## TRADING IMPLICATIONS", "", f"- **Classification:** {tr.get('classification')}",
          f"- **Security:** {tr.get('security', 'not applicable')}",
          f"- **Potential direction:** {tr.get('potential_direction', 'none')}",
          f"- **Time horizon:** {tr.get('time_horizon', 'not applicable')}",
          f"- **Verified market context:** {tr.get('verified_context', 'not applicable')}",
          f"- **Conditions required:** {tr.get('conditions_required', 'not applicable')}",
          f"- **Entry considerations:** {tr.get('entry_considerations', 'not applicable')}",
          f"- **Invalidation:** {tr.get('invalidation', 'not applicable')}",
          f"- **Exit conditions:** {tr.get('exit_conditions', 'not applicable')}",
          f"- **Risk constraints:** {tr.get('risk_constraints', 'not applicable')}",
          f"- **Supporting evidence:** {tr.get('supporting_evidence', 'not applicable')}",
          f"- **Contradictory evidence:** {tr.get('contradictory_evidence', 'not applicable')}",
          f"- **Model limitations:** {tr.get('model_limitations', 'not applicable')}",
          f"- **Risk factors:** {tr.get('risk_factors', 'not applicable')}",
          f"- **Qualification status:** {tr.get('qualification')}", ""]
    lg = a.get("long_term") or {}
    L += ["## LONG-TERM INVESTMENT IMPLICATIONS", "",
          f"- **Financial effects:** {lt.get('1-3 months', 'unknown')}",
          f"- **Investment thesis effects:** {lg.get('thesis')}" + (f"; recorded for {', '.join(lg['held_instruments_affected'])}" if lg.get("held_instruments_affected") else ""),
          f"- **Company thesis:** {lg.get('company_thesis', 'not applicable')}",
          "- **Valuation considerations:** not modelled; would need filed figures (SEC) and an explicit valuation model",
          "- **Main uncertainties:** whether the information was already expected, and what the next primary source says", ""]
    rk = a.get("portfolio_risk") or []
    L += ["## PORTFOLIO RISK", ""]
    L += [f"- {r['instrument']} ({r['bot']} bot, {r['exposure']}): market value ${r['market_value']:,.0f} as of the last snapshot; "
          f"{r['note']}" for r in rk] or ["- None of the bots' current paper holdings is among the instruments mapped to this event."]
    sc42 = next((r.get("fb42_scenarios") for r in rk if r.get("fb42_scenarios")), None)
    if sc42:
        L += ["", "Stress scenarios of the portfolio risk agent (FB42) that match this kind of event, for the long-term paper "
              f"account as FB42 computed them ({sc42[0].get('as_of') or 'date not given'}; not recomputed here):", ""]
        L += [f"- {x['name']}: {x['loss']:+.1%}" + (f" (${x['loss_usd']:+,.0f})" if x.get("loss_usd") is not None else "")
              for x in sc42 if x.get("loss") is not None]
    L += ["", "## WHAT WOULD CHANGE THE CONCLUSION?", "",
          "- A primary source (filing, central bank, statistics agency) that contradicts or corrects the report",
          "- A price move back through the pre-event close (for company events), or a reversal of the release-day move (macro)",
          "- Comparable-event samples growing past the minimum (8) with a different distribution",
          "- Evidence that the market expected the news (it would then be ALREADY REFLECTED IN PRICE)", "",
          "## SOURCES AND CALCULATIONS", ""]
    for a_ in ev["articles"]:
        L.append(f"- {a_.get('publisher') or a_['source']}, {ts(a_['published_at'])}: [{a_['headline'][:110]}]({a_.get('url')})"
                 + (f" ({a_['relation']})" if a_.get("relation") else ""))
    es = a.get("event_study")
    if es:
        L.append(f"- Event study: {es.get('n')} of {es.get('events_offered')} past events used ({es.get('source')}); "
                 f"used: {', '.join(es.get('used') or []) or '—'}; skipped: {len(es.get('skipped') or {})}")
    L += ["- Prices: Alpaca daily bars (SIP, adjusted); abnormal returns from a market model against SPY (sessions -250 to -30)",
          "- Code: `bot/news/analysis.py`, `bot/news/market.py`; assessment memory: `state/news/assessments.jsonl`", ""]
    if ev.get("versions"):
        L += ["## Revisions", ""] + [f"- {v['at']}: {v['field']} {v.get('was')} -> {v.get('now')} ({v['reason']})" for v in ev["versions"][-8:]] + [""]
    rel = [link("00 - Daily Market Intelligence"), link("Upcoming Catalysts"), link("Forecast Evaluation")] \
        + [link(company_note(c)) for c in comps if c.get("in_headline", True)] \
        + [link(n) for n in a.get("knowledge_links") or [] if _exists(n)]
    L += ["Related: " + " · ".join(rel), ""]
    _write(EVENTS_DIR / f"{ev['id']}.md", L)


def company_notes(ev_all: dict) -> int:
    by = {}
    for e in ev_all.values():
        if e.get("materiality") not in ("HIGH", "MEDIUM") and not (EVENTS_DIR / f"{e['id']}.md").exists():
            continue
        for c in (e.get("analysis") or {}).get("companies") or []:
            if c.get("in_headline", True):                 # a provider tag for a company the headline does not name is not its news
                by.setdefault(company_note(c), (c, []))[1].append(e)
    for name, (c, evs) in by.items():
        L = _front("company-identity", {"ticker": c.get("ticker"), "cik": c.get("cik"), "exchange": c.get("exchange"),
                                        "sic": c.get("sic"), "sector": c.get("sector")}, cats=('"[[Companies]]"',))
        L += [f"# {c['name']} ({c.get('ticker') or 'no listed ticker'})", "",
              "| | |", "|---|---|", f"| Legal name (SEC) | {c['name']} |", f"| Ticker | {c.get('ticker') or '—'} |",
              f"| SEC CIK | {c.get('cik')} |", f"| Exchange | {c.get('exchange') or '—'} |",
              f"| Industry (SIC) | {c.get('sic') or '—'} {c.get('sic_description') or ''} |",
              f"| Sector (approximate, from SIC) | {c.get('sector') or '—'} |",
              f"| Filings | [EDGAR]({c.get('sec_url')}) |" if c.get("sec_url") else "| Filings | — |", "",
              "## Market intelligence events", ""]
        for e in sorted(evs, key=lambda x: x["first_published"], reverse=True):
            L.append(f"- {e['first_published'][:10]} [[{e['id']}|{e['headline'][:90]}]] ({e['materiality']}, "
                     f"{(e.get('analysis') or {}).get('classification', '—')})")
        L += ["", "Identity from the SEC's official ticker file and EDGAR submissions; tickers are taken only from the "
              "provider's tags and checked against it, never guessed from text.", ""]
        _write(COMP_DIR / f"{name}.md", L)
    # Generated notes only: one that no event refers to any more is removed. An event note stays on disk after its
    # LOW event is pruned from events.json (store.prune), so a company note it still links is kept, not removed:
    # removing it left [[links]] that resolve to nothing and turned the Checks run red (18-19 Dec 2026).
    linked = set()
    for p in EVENTS_DIR.glob("*.md"):
        linked |= {m.split("|", 1)[0].strip() for m in re.findall(r"\[\[([^\]]+)\]\]", p.read_text(encoding="utf-8"))}
    for p in COMP_DIR.glob("*.md"):
        if p.stem not in by and p.stem not in linked:
            p.unlink()
    return len(by)


def _ev_line(e: dict) -> str:
    a = e.get("analysis") or {}
    return (f"- **{e['materiality']}** [[{e['id']}|{e['headline'][:110]}]] ({e['category']}; {a.get('classification', 'not analysed')}; "
            f"{e['first_published'][:16].replace('T', ' ')} UTC)")


def briefing(ev_all: dict, status: dict, catalysts: dict, day: str) -> Path:
    todays = [e for e in ev_all.values() if (e.get("first_published") or "")[:10] == day]
    mat = sorted([e for e in todays if e["materiality"] in ("HIGH", "MEDIUM")], key=lambda e: (ORDER[e["materiality"]], e["first_published"]))
    L = _front("market-briefing", {"date": day, "refreshed": status.get("last_refresh")})
    L += [f"# Market Intelligence Briefing {day}", "", f"Refreshed {ts(status.get('last_refresh'))}. Events first reported on "
          f"{day} (UTC): {len(todays)}, of which {len(mat)} HIGH or MEDIUM.", "", "## Material events", ""]
    L += [_ev_line(e) for e in mat] or ["- none"]
    low = [e for e in todays if e["materiality"] == "LOW"]
    L += ["", f"## Lower-materiality events ({len(low)})", ""] + [f"- {e['headline'][:120]} ({e['category']})" for e in low[:25]]
    if len(low) > 25:
        L.append(f"- ... and {len(low) - 25} more (kept 14 days in state/news/events.json)")
    L += ["", "Related: " + " · ".join([link("00 - Daily Market Intelligence"), link("Upcoming Catalysts")]), ""]
    path = BRIEF_DIR / f"Briefing {day}.md"
    _write(path, L)
    return path


def catalysts_note(cat: dict) -> None:
    L = _front("market-catalysts", {"updated": (cat.get("generated") or "")[:10]})
    L += ["# Upcoming Catalysts", "", f"Scheduled releases and meetings from official calendars, refreshed {ts(cat.get('generated'))}. "
          "The day trader and the Trading Opportunity Agent (FB41) read the same list from `state/news/catalysts.json`.", "",
          "| When (New York) | What | Source | Why it matters to the bots |", "|---|---|---|---|"]
    for c in cat.get("upcoming") or []:
        L.append(f"| {c['at_ny'][:16].replace('T', ' ')} | {c['name']} | {c['publisher']} | {c['note']} |")
    if not cat.get("upcoming"):
        L.append("| — | none found in the next 14 days | — | — |")
    L += ["", "## News today on symbols the bots trade", ""]
    L += [f"- {x['symbol']}: {link(x['event_id'], x['headline'][:90].replace('|', '-').replace(']', ')').replace('[', '('))} ({x['materiality']})"
          for x in cat.get("watch_news") or []] or ["- none"]     # a link only when the event has its own note
    cd = cat.get("company_dates") or []
    L += ["", f"## Results dates announced by companies ({len(cd)})", "",
          "Taken only from a company's own announcement on the news wire whose headline states the date (no time of day "
          "unless the company gives one). Companies that have not announced a date are not listed: no authorized source "
          "here publishes estimated earnings dates. Past results dates come from SEC 8-K item 2.02 filings.", ""]
    L += [f"- {c['date']}: {c['name']} ({c['symbol']}), [announcement]({c['url']}) published {c['published_at'][:10]}" for c in cd[:40]] or ["- none announced yet"]
    if len(cd) > 40:
        L.append(f"- ... and {len(cd) - 40} more in `state/news/calendar.json`")
    L += ["", "Related: " + link("00 - Daily Market Intelligence"), ""]
    _write(CATALYSTS_NOTE, L)


def lessons(summary: dict) -> list[str]:
    """Rule-based proposals from scored outcomes, only for groups large enough to say something."""
    out = []
    for k, g in sorted(summary.items()):
        if g["band_n"] >= 20:
            cov = g["band_in"] / g["band_n"]
            if cov < 0.5:
                out.append(f"- {k}: the volatility band held only {g['band_in']} of {g['band_n']} outcomes ({cov:.0%}, expected about 68%): "
                           "it is too narrow here; propose a longer or stress-weighted volatility window, tested on the next 20 outcomes")
            elif cov > 0.85:
                out.append(f"- {k}: the volatility band held {g['band_in']} of {g['band_n']} outcomes ({cov:.0%}): too wide to be "
                           "informative; propose a shorter volatility window, tested on the next 20 outcomes")
        if g["range_n"] >= 20 and g["range_in"] / g["range_n"] < 0.4:
            out.append(f"- {k}: the bear-to-bull range held {g['range_in']} of {g['range_n']} outcomes: the comparable-event "
                       "scenarios understate the spread; propose widening them to the 10th-90th percentiles")
        if g["dir_n"] >= 30 and 0.45 <= g["dir_hit"] / g["dir_n"] <= 0.55:
            out.append(f"- {k}: the text's direction matched the price {g['dir_hit']} of {g['dir_n']} times, no better than a coin: "
                       "propose showing headline direction as context only for this group")
    return out


def evaluation_note(summary: dict, n_assess: int) -> None:
    L = _front("forecast-evaluation", {"assessments": n_assess})
    L += ["# Forecast Evaluation", "", f"{n_assess} assessments recorded in `state/news/assessments.jsonl` (hash-chained; the "
          "original scenario is never rewritten). An outcome is added once each horizon has passed.", "",
          "| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |",
          "|---|---|---|---|---|---|"]
    for k, g in sorted(summary.items()):
        L.append(f"| {k} | {g['n']} | {g['band_in']}/{g['band_n']} | {g['range_in']}/{g['range_n']} | {g['dir_hit']}/{g['dir_n']} | "
                 f"{g['median_abs_error_vs_base']:.1%} |" if g["median_abs_error_vs_base"] is not None else
                 f"| {k} | {g['n']} | {g['band_in']}/{g['band_n']} | {g['range_in']}/{g['range_n']} | {g['dir_hit']}/{g['dir_n']} | — |")
    if not summary:
        L.append("| — | no horizon has passed yet | — | — | — | — |")
    L += ["", "A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means "
          "it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.", "",
          "## Lessons proposed", ""] + (lessons(summary) or ["- none yet: no group has the 20 outcomes (30 for direction) a lesson needs"])
    L += ["", "Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the "
          "assessments it would change are never rewritten.", "", "Related: " + link("00 - Daily Market Intelligence"), ""]
    _write(EVAL_NOTE, L)


def ST_load_alerts() -> dict:
    from . import store as ST
    return ST.load(ST.DIR / "alerts.json", {"sent": {}}).get("sent", {})


def dashboard(ev_all: dict, status: dict, catalysts: dict, risk: list, day: str) -> None:
    now = datetime.fromisoformat(status["last_refresh"]) if status.get("last_refresh") else None
    recent = [e for e in ev_all.values() if now and e.get("first_published") and
              datetime.fromisoformat(e["first_published"]) >= now - timedelta(hours=36)]
    mat = sorted([e for e in recent if e["materiality"] in ("HIGH", "MEDIUM")], key=lambda e: (ORDER[e["materiality"]], e["first_published"]))
    prov = status.get("providers") or {}
    stale = [k for k, v in prov.items() if not v.get("ok")]
    L = _front("dashboard", {"updated": day}, cats=('"[[Research]]"', '"[[Bot docs]]"'))
    L += ["# 00 - Daily Market Intelligence", "",
          f"**Date:** {day} · **Last successful refresh:** {ts(status.get('last_refresh'))} · **Window:** events first reported in the 36 hours before it", ""]
    if stale:
        L += ["> [!warning] Not every source answered", "> " + "; ".join(f"{k}: {prov[k].get('error', 'failed')}" for k in stale)
              + ". Coverage below is incomplete for those sources.", ""]
    L += ["> [!info] Financial Brain 43.0: research only",
          "> Verified sources, observed reactions and clearly labelled scenarios. No orders, no rule changes, no headline "
          "turned into a trade: every trading idea here is NOT QUALIFIED until it passes a pre-registered test.", "",
          "## Data providers", "", "| Source | Status | Items last run | Newest item |", "|---|---|---|---|"]
    for k, v in prov.items():
        L.append(f"| {k} | {'working' if v.get('ok') else 'FAILED'} | {v.get('items', '—')} | {ts(v['newest']) if v.get('newest') and 'T' in str(v.get('newest')) else v.get('newest') or '—'} |")
    st = status.get("last_stats") or {}
    L += ["", f"Last run: {st.get('processed', 0)} items processed, {st.get('new_events', 0)} new events, "
          f"{st.get('duplicates_removed', 0)} duplicate copies linked instead of re-reported, {st.get('linked_follow_ups', 0)} follow-ups linked.", "",
          "## Most important developments", ""]
    L += [_ev_line(e) for e in mat[:12]] or ["- No HIGH or MEDIUM event in the window."]
    for sec in A.REPORT_SECTIONS:
        sub = [e for e in mat if sec in A.report_section(e)]
        L += ["", f"## {sec}", ""] + ([_ev_line(e) for e in sub[:8]] or ["- nothing material in the window"])
    sectors = {}
    for e in mat:
        for c in (e.get("analysis") or {}).get("companies") or []:
            sectors.setdefault(c.get("sector") or "unknown", []).append(c.get("ticker"))
    L += ["", "## Sector implications", ""] + ([f"- {s}: {', '.join(sorted(set(t for t in v if t)))}" for s, v in sorted(sectors.items())]
                                              or ["- no company-specific material event"])
    tr = [e for e in mat if (e.get("analysis") or {}).get("classification") not in (None, "NO ACTION")]
    L += ["", "## Trading implications", ""] + ([f"- [[{e['id']}|{e['headline'][:80]}]]: {e['analysis']['classification']}, NOT QUALIFIED "
                                                 f"(research only)" for e in tr[:10]] or ["- none"])
    lt = [e for e in mat if ((e.get("analysis") or {}).get("long_term") or {}).get("held_instruments_affected")]
    L += ["", "## Long-term investment implications", ""] + ([f"- [[{e['id']}|{e['headline'][:80]}]]: touches "
                                                             f"{', '.join(e['analysis']['long_term']['held_instruments_affected'])} "
                                                             "(context for the long-term bot; its momentum rule is unchanged)" for e in lt[:8]]
                                                            or ["- nothing that touches the long-term bot's holdings"])
    L += ["", "## Portfolio risks", ""] + ([f"- {r['instrument']} ({r['exposure']}): [[{r['event_id']}]] ({r['materiality']})" for r in risk[:10]]
                                           or ["- no material event touches the bots' current paper holdings"])
    soon = (now + timedelta(days=14)).date().isoformat() if now else "9999"
    mine = [c for c in catalysts.get("company_dates") or [] if c.get("bots_symbol") and c["date"] <= soon]
    sent = ST_load_alerts()
    recent_alerts = sorted(((k, v) for k, v in sent.items() if now and v.get("at", "") >= (now - timedelta(days=7)).isoformat()),
                           key=lambda kv: kv[1]["at"], reverse=True)
    L += ["", "## Alerts (last 7 days)", ""] + ([f"- {v['at'][:16].replace('T', ' ')} UTC: [[{k}|{v['headline'][:90]}]] ({', '.join(v['rules'])})"
                                                 if (EVENTS_DIR / f"{k}.md").exists() else
                                                 f"- {v['at'][:16].replace('T', ' ')} UTC: {v['headline'][:90]} ({', '.join(v['rules'])})"
                                                 for k, v in recent_alerts[:8]]
                                                or ["- none (rules and the off switch for alerts: `state/news/alert_rules.json`)"])
    L += ["", "## Upcoming catalysts", ""] + ([f"- {c['at_ny'][:16].replace('T', ' ')} New York: {c['name']}" for c in (catalysts.get("upcoming") or [])[:8]]
                                              or ["- none in the next 14 days"])
    L += [f"- {c['date']} (time not stated): {c['name']} ({c['symbol']}) results, date announced by the company" for c in mine[:6]]
    L += [f"- Full list: {link('Upcoming Catalysts')}"]
    L += ["", "## Important unknowns", "",
          "- Market expectations (consensus forecasts) are not available from an authorized source here, so a release's "
          "surprise and direction cannot be measured; macro scenarios give typical move sizes only",
          "- Licensed wire stories are not independently confirmed until a primary source (filing, central bank, statistics agency) agrees",
          "- No valuation model is run; long-term effects stay unknown until filed figures show them", "",
          "## Commands", "", "```bash", "python -m bot.news run           # everything below in order (the scheduled job)",
          "python -m bot.news scan          # fetch and de-duplicate new items",
          "python -m bot.news retype        # re-type stored events after a change to the event-type rules",
          "python -m bot.news analyze       # analyse events that need it (or: analyze <EVENT-ID>)",
          "python -m bot.news company NVDA  # one company's recent news, analysed", "python -m bot.news sector Energy",
          "python -m bot.news macro         # macro events and the release calendar", "python -m bot.news implications",
          "python -m bot.news catalysts     # official calendars (BLS, BEA, FOMC) + today's news on the bots' symbols",
          "python -m bot.news risk          # events touching the bots' paper holdings (for FB42)",
          "python -m bot.news alerts        # important new events -> a GitHub Issue (rules: state/news/alert_rules.json)",
          "python -m bot.news review        # score past assessments whose horizon has passed",
          "python -m bot.news brief         # rewrite the briefing and this dashboard", "python -m bot.news probe          # which sources work right now",
          "```", "", "Network commands run in GitHub (Actions -> \"Market intelligence (news agent)\" -> Run workflow), where the keys are.", "",
          "Related: " + " · ".join([link("Upcoming Catalysts"), link("Forecast Evaluation"), link(f"Briefing {day}"),
                                    link("12 - Live Day Trading"), link("00 - Bot Dashboard"), link("00 - Financial Brain 40.0 Strategy Optimization")]), ""]
    _write(DASH, L)
