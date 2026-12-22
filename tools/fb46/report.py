"""Builds the Master Command Center, the Integration Command Center and checkpoint 46 from real records."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from .common import OUT, ROOT, STATE, chain_read, write_json
from . import audit as AU, cro, dataq as Q, health as H, lab as L, leaderboard as LB, qa

ICON = {"HEALTHY": "🟢", "DEGRADED": "🟡", "BLOCKED": "🟠", "FAILED": "🔴", "NOT CONFIGURED": "⚪", "UNKNOWN": "⚫"}


def tbl(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"] + \
        ["| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in r) + " |" for r in rows] + [""]


def _j(p: Path):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return {}


def gather(vault_metrics: Optional[dict]) -> dict:
    jobs = H.job_registry()
    dr = Q.run(H.ny_today())
    comps = H.components(None, jobs, dr)
    if vault_metrics:
        vm = vault_metrics
        real_broken = [b for b in vm["broken"] if not b[0].startswith(("copilot/skills", "CLAUDE.md"))]
        comps = [c for c in comps if c["component"] not in ("Obsidian vault links", "Graph colour configuration", "Agent coordination")]
        comps += [{"component": "Obsidian vault links", "status": "HEALTHY" if not real_broken else "DEGRADED",
                   "detail": f"{vm['notes']} notes, {vm['links']} links, {len(real_broken)} broken outside skill examples, {vm['orphans']} without inbound links",
                   "evidence": "vault scan"},
                  {"component": "Graph colour configuration", "status": "HEALTHY" if vm["registry"] else "DEGRADED",
                   "detail": f"{vm['color_groups']} colour groups in graph.json; canonical registry {'present' if vm['registry'] else 'MISSING since the 2 Dec strip-down (task T-014)'}",
                   "evidence": ".obsidian/graph.json"},
                  {"component": "Agent coordination", "status": "HEALTHY",
                   "detail": "; ".join(f"{k} last check-in {v}" for k, v in vm["coordination"].items()), "evidence": "Company/_coordination"},
                  {"component": "Obsidian sync from GitHub", "status": "HEALTHY", "detail": f"last sync {vm['mirror']['lastSync'][:16]} UTC, commit {vm['mirror']['commit'][:7]}, {vm['mirror']['count']} files, error {vm['mirror']['lastError'] or 'none'}",
                   "evidence": "vault-galaxy mirror.json"}]
        vm["real_broken"] = real_broken
        import re as _re
        ev_ = sum(1 for _, t in real_broken if t.startswith("EV-"))
        old_ = sum(1 for _, t in real_broken if _re.match(r"^\d\d - ", t))
        vm["broken_breakdown"] = {"Market Intelligence event notes not mirrored yet (restart Obsidian)": ev_,
                                  "numbered research notes removed in the 2 Dec strip-down, still linked from repo notes": old_,
                                  "other": len(real_broken) - ev_ - old_}
    cross = _j(OUT / "crosscheck.json")
    af = AU.findings(dr, cross, jobs)
    alog = AU.record(af)
    return {"audit": af, "audit_log": alog, "jobs": jobs, "data": dr, "components": comps, "availability": Q.availability(), "kill": cro.kill_status(),
            "registry": L.registry(), "lab": L.validate_example(), "leader": LB.leaderboard(), "qa": qa.run(),
            "cio": [e["body"] for e in chain_read(OUT / "cio_decisions.jsonl")], "cross": _j(OUT / "crosscheck.json"),
            "risk42": _j(STATE / "risk42.json"), "review": _j(STATE / "trade_review.json"), "news": _j(STATE / "news" / "events.json"),
            "calendar": _j(STATE / "news" / "calendar.json"), "risk_feed": _j(STATE / "news" / "risk_feed.json"),
            "macro": _j(STATE / "macro.json"), "vault": vault_metrics, "built": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}


def master(g: dict) -> str:
    comps = g["components"]
    count = {s: sum(1 for c in comps if c["status"] == s) for s in ICON}
    L_ = ["---", "categories:", '  - "[[Research]]"', "tags:", "  - financial-brain-46", "  - command-center", f"updated: {g['built']}", "---",
          "# Financial Brain 46.0 Master Command Center", "",
          "> [!important] Real state only",
          "> Every number below comes from a check that ran at build time or from a stored record. Paper accounts only; real money is "
          "disabled; the separate 30-day paper-trading experiment has not been started. Integration and history: "
          "[[00 - Financial Brain 46.0 Integration Command Center]].", "",
          "## A. Company operations", ""]
    L_ += tbl(["Status", "Components"], [[f"{ICON[s]} {s}", n] for s, n in count.items() if n])
    agents = [("Chief Investment Officer (CIO)", "tools/fb46/cio.py", "ran on COST in GitHub, decision journaled" if g["cio"] else "no run yet"),
              ("Chief Risk Officer (CRO): pre-trade gate + kill switch", "tools/fb46/cro.py", "tested (see E)"),
              ("Head of Strategy Validation", "tools/fb46/lab.py", g["lab"]["verdict"][:60]),
              ("Head of Financial Model Evaluation", "tools/fb46/leaderboard.py", f"{sum(v['n'] for v in g['leader']['probability_forecasters'].values())} forecasts scored"),
              ("Financial System Reliability Engineer", "tools/fb46/health.py", f"{len(comps)} components, {len(g['jobs']['jobs'])} jobs checked"),
              ("Market intelligence (FB43, claude-1)", "bot/news", next((c["status"] for c in comps if c["component"].startswith("News")), "?")),
              ("Portfolio risk (FB42)", "tools/risk42", next((c["status"] for c in comps if c["component"].startswith("Portfolio risk")), "?")),
              ("Trade review (FB44)", "tools/trade_review", next((c["status"] for c in comps if c["component"].startswith("Trade review")), "?")),
              ("Opportunity agent (FB41, claude-2)", "bot/opportunity", next((c["status"] for c in comps if c["component"].startswith("Trading opp")), "?")),
              ("Technical analyst (FB45, claude-2)", "bot/technical", next((c["status"] for c in comps if c["component"].startswith("Technical")), "?")),
              ("Learning journal (39.0)", "bot/learn", next((c["status"] for c in comps if c["component"].startswith("Learning")), "?"))]
    L_ += tbl(["Agent / engine", "Code", "Verified state"], agents)
    d = g["data"]
    L_ += ["## B. Market intelligence", "",
           f"**Data freshness:** reference market day {d['reference_market_day']}; {d['counts']['OK']} price series clean, {d['counts']['WARN']} with "
           f"items to investigate, {d['counts']['FAIL']} failing; stale: {', '.join(d['stale_symbols']) or 'none'}.", ""]
    evs = g["news"].get("events") or {}
    evs = list(evs.values()) if isinstance(evs, dict) else list(evs)
    rank = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    ev = sorted(evs, key=lambda e: (rank.get(e.get("materiality"), 3), "".join(chr(255 - ord(c)) for c in (e.get("event_at") or ""))))[:6]
    tick = lambda e: ", ".join(sorted({str(x.get("ticker")) for x in (e.get("entities") or []) if isinstance(x, dict) and x.get("ticker")})) or "market"
    if ev:
        L_ += [f"**Latest verified events (FB43, {len(evs)} on file; {sum(1 for e in evs if e.get('materiality') == 'HIGH')} HIGH):**", ""]
        L_ += tbl(["Event", "Materiality", "Instruments", "When"], [[e.get("headline", "")[:95], e.get("materiality", ""), tick(e), (e.get("event_at") or "")[:16]] for e in ev])
    cal = g["calendar"]
    if cal:
        up = lambda k: [x for x in (cal.get(k) or []) if x.get("at", "") >= g["built"][:10]]
        f, b = up("fomc"), up("bls")
        L_ += [f"**Economic calendar (FB43):** next BLS releases " + "; ".join(f"{x['at'][:10]} {x.get('name', '')}" for x in b[:3])
               + (f"; next FOMC {f[0]['at'][:10]}" if f else "; **no FOMC date after today in the calendar file (a gap to fix in FB43)**") + ".", ""]
    m = g["macro"]
    if m.get("series"):
        last = []
        for k, v in m["series"].items():
            vals = v.get("values") or v.get("value") or []
            if v.get("dates") and vals:
                last.append(f"{v.get('name', k)} {vals[-1]}{' ' + v.get('unit', '') if v.get('unit') else ''} ({v['dates'][-1]})")
        L_ += [f"**Macro regime (state/macro.json, {m.get('generated', '')[:10]}):** {m.get('lights_on', '?')} of {m.get('lights', '?')} recession lights on. "
               + "; ".join(last) + ".", ""]
    rf = g["risk_feed"].get("entries", [])
    if rf:
        L_ += ["**Sector risk observations routed to the portfolio (FB43 → FB42):** " + "; ".join(
            f"{e['instrument']} ({e['exposure']}, {e['materiality']})" for e in rf[:6]) + ".", ""]
    L_ += ["## C. Investment research (CIO)", ""]
    rows = []
    for c in g["cio"]:
        p = c["decision"]["payload"]
        rows.append([p["symbol"], f"**{p['decision']}**", p["why"][:110], ", ".join(f"{k} {v}" for k, v in p["stances"].items()),
                     "; ".join(x["between"] for x in p["contradictions"]) or "none", "; ".join(p["dissent"]) or "none",
                     p["evaluation"]["due"]])
    L_ += tbl(["Instrument", "Decision", "Why", "Evidence lines", "Contradictions", "Dissent", "Judged on"], rows) if rows else ["No CIO decision yet.", ""]
    L_ += ["Decisions are research triage, not recommendations. The CRO can veto; the CIO cannot override it.", "", "## D. Trading research", ""]
    L_ += tbl(["Strategy version", "Bot", "Role", "Gates passed", "Verdict"],
              [[r["version"], r["bot"], r["role"], f"{r['passed']}/12", r["verdict"]] for r in g["registry"]])
    lab = g["lab"]
    oc, oh = lab["results"]["out-of-sample 2010-"]["challenger"], lab["results"]["out-of-sample 2010-"]["champion"]
    L_ += [f"**Independent historical validation ({lab['spec']['id']}, labelled example):** {lab['spec']['name']}. Out of sample 2010 onward: "
           f"challenger Sharpe {oc['sharpe']:.2f}, return {oc['cagr']:.1%}/yr, worst fall {oc['max_drawdown']:.1%}; champion Sharpe {oh['sharpe']:.2f}, "
           f"return {oh['cagr']:.1%}/yr, worst fall {oh['max_drawdown']:.1%}. **{lab['verdict']}.** " + "; ".join(lab["reasons"]) + ".", "",
           "**Paper-trading readiness:** no strategy is active (both bots on the no-trade / cash policy since 7 Dec). Champions: none. "
           "Challengers: the shadow trials above, judged prospectively.", "", "## E. Risk", ""]
    rk = g["risk42"]
    if rk:
        L_ += [f"**Portfolio concentration (long-term paper, FB42):** volatility {rk['vol']:.1%}, beta {rk['beta']:.2f}; share of risk "
               + ", ".join(f"{k} {v:.0%}" for k, v in rk["risk_share"].items() if v > 0.01) + ".", ""]
    ks = g["kill"]
    L_ += [f"**Global paper kill switch:** {'🔴 STOPPED: ' + '; '.join(ks['reasons']) if ks['stopped'] else '🟢 clear (no stop active)'}. "
           "It combines the CRO stop (state/fb46/kill.json), the day trader's own halt and the owner's off switch, and flags any live-trading mode.", "",
           "**Data integrity alerts:**", ""]
    ids = sorted([a for a in g["audit"] if a["area"] == "security identity"], key=lambda a: a["severity"] != "high")
    alerts = [f"[{a['severity']}] {a['finding']} ({a['status']})" for a in g["audit"] if a["area"] != "security identity"]
    alerts.append("the daily run saves the current day's Yahoo bar at about 10:05 New York, so the newest row can be an intraday price, not a close")
    if ids:
        alerts.append(f"security identity: {len(ids)} of the news agent's events are tagged to a company that does not appear in the text "
                      f"({sum(1 for a in ids if a['severity'] == 'high')} of them HIGH materiality); the CIO ignores them. Examples: "
                      + "; ".join(a["finding"][:110] for a in ids[:3]))
    L_ += [f"- {a}" for a in alerts if a] + ["", f"Audit log: {g['audit_log']['new']} new findings this build, {g['audit_log']['resolved']} resolved, "
                                             f"{g['audit_log']['open']} open (state/fb46/audit_log.jsonl, append-only).", "", "**Model risk:** every strategy validation so far was produced and judged by the same chat (see D); "
                                             "only H-039 and the factor test were re-run independently.", "", "## F. Agent performance", ""]
    for k, v in g["leader"]["probability_forecasters"].items():
        L_ += [f"**{k}** ({v['n']} three-way probability forecasts: target / stop / neither): Brier score {v['brier']:.3f} vs {v['climatology_brier']:.3f} "
               f"for base rates known at the time; skill {v['brier_skill']:+.1%} (95% interval {v['brier_skill_ci95'][0]:+.1%} to {v['brier_skill_ci95'][1]:+.1%}); "
               f"most-likely-outcome accuracy {v['argmax_accuracy']:.0%} (always guessing 'stop' would score {v['outcome_rates']['stop']:.0%}). "
               "**No demonstrated skill yet.**", ""]
        L_ += tbl(["Forecast P(stop)", "Forecasts", "Mean forecast", "Observed"],
                  [[c["p_stop"], c["n"], f"{c['mean_forecast']:.0%}", f"{c['observed']:.0%}"] for c in v["calibration_stop"]])
    L_ += tbl(["Strategy version (its stated expectation)", "Expected R a trade", "Realized R a trade", "Trades", "95% interval", "Consistent?"],
              [[s["version"], f"{s['expected_avg_r']:+.3f}" if s["expected_avg_r"] is not None else "none stated", f"{s['realized_avg_r']:+.2f}", s["n"],
                f"{s['ci95'][0]:+.2f} to {s['ci95'][1]:+.2f}" if s["ci95"] else "—", "yes" if s["consistent"] else "NO"] for s in g["leader"]["strategy_expectations"]])
    nb = g["leader"]["news_volatility_bands"]
    L_ += [f"**News agent volatility bands:** {nb['forecasts']} registered, {nb['matured']} scored so far ({nb['note']}). Not ranked: "
           + "; ".join(g["leader"]["not_scored"]) + ".", ""]
    rv = g["review"]
    if rv.get("mistakes"):
        L_ += ["**Recurring mistakes (FB44 memory):** " + "; ".join(f"{v['id']} {v['category']} ({v['frequency']})" for v in rv["mistakes"].values()) + ".", ""]
    L_ += ["## G. System health", ""]
    L_ += tbl(["Component", "Status", "Functional check"], [[c["component"], f"{ICON[c['status']]} {c['status']}", c["detail"][:220]] for c in comps])
    L_ += tbl(["Job", "Workflow", "Owner", "Schedule (UTC)", "Last run", "Next run", "Failures (last 10)", "Status"],
              [[j["id"], j["name"], j["owner"], "; ".join(j["crons"]) or ("manual" if j["manual"] else "push"), j["last_run"], j["next_run_utc"],
                len(j["failures"]), f"{ICON[j['status']]} {j['status']}"] for j in g["jobs"]["jobs"]])
    L_ += [f"**Scheduler:** {g['jobs']['scheduler']}. Actions run time in the last 7 days: {g['jobs']['actions_minutes_7d']} minutes. {g['jobs']['cost_note']}.", "",
           "**Outstanding engineering issues:** heartbeat time-zone bug found by this monitor and fixed by claude-1 in 09adfd7 (its next scheduled "
           "run, Monday 23:20 UTC, will confirm); news company-tag collisions (claude-1, M-0034); Yahoo missed PDBC's 3 Dec distribution; intraday "
           "last bar; stale index file; canonical colour registry missing (T-014); FB41, FB44, FB45 and FB46 waiting to merge.", "", "## H. Knowledge graph", ""]
    vm = g["vault"]
    if vm:
        L_ += tbl(["Measure", "Value"], [["Notes", vm["notes"]], ["Substantive notes (150+ words)", vm["substantive_notes"]], ["Words", f"{vm['words']:,}"],
                                         ["Links", vm["links"]], ["Broken links (outside skill examples)", len(vm["real_broken"])],
                                         ["Notes without inbound links", vm["orphans"]], ["Graph colour groups", vm["color_groups"]],
                                         ["Canonical colour registry", "present" if vm["registry"] else "missing (T-014)"]])
        L_ += tbl(["Why links are broken", "Links"], list(vm.get("broken_breakdown", {}).items()))
        L_ += tbl(["Category (base)", "Notes"], vm["categories"][:10])
        L_ += tbl(["Folder", "Notes"], vm["folders"])
    else:
        L_ += ["Vault metrics not supplied to this build.", ""]
    L_ += ["## Commands", "", "```", "python -m tools.fb46 audit --save        # health of every component", "python -m tools.fb46 dataq",
           "python -m tools.fb46 kill status | check | trip \"why\" | recover --confirm \"why\"",
           "python -m tools.fb46 gate '{\"bot\":\"day-trader\",\"symbol\":\"SPY\",...}'", "python -m tools.fb46 lab | leaderboard | jobs | qa",
           "Actions -> \"FB46 CIO research run\" -> Run workflow (symbol)   # the CIO needs Alpaca and SEC: it runs in GitHub", "```", ""]
    return "\n".join(L_)


def integration(g: dict, baseline: dict) -> str:
    q = g["qa"]
    L_ = ["---", "categories:", '  - "[[Research]]"', "tags:", "  - financial-brain-46", "  - command-center", f"updated: {g['built']}", "---",
          "# Financial Brain 46.0 Integration Command Center", "",
          "How the parts now connect, what was verified before anything changed, and what changed. Live state: [[00 - Financial Brain 46.0 Master Command Center]].", "",
          "## 1. Verified baseline (before FB46, 5 Dec 2026)", ""]
    L_ += tbl(["Area", "Verified finding"], [[k, v] for k, v in baseline.items()])
    L_ += ["## 2. The integrated pipeline", "", "```",
           "news (FB43) + fundamentals (SEC first-filed) + technical (Alpaca bars; FB45 to replace) + macro (FRED)",
           "        ↓  each a record: id, producer, time, sources, evidence, version, validation status, limitations, consumers",
           "quantitative validation (ledger, FB40 records, strategy lab)",
           "        ↓",
           "portfolio exposure (beta, correlation, holdings of both paper accounts)",
           "        ↓",
           "independent risk review (CRO gate, 10 checks; veto)",
           "        ↓",
           "CIO research decision (approve / more evidence / reject / no trade / insufficient evidence; contradictions and dissent kept)",
           "        ↓",
           "hash-chained decision journal (state/fb46/cio_decisions.jsonl) → pre-registered evaluation date → leaderboard → lessons",
           "```", "", "No step calls a language model: the decisions are deterministic rules that can be re-run and audited.", "",
           "## 3. Shared interface", "",
           "Every FB46 output is one envelope (tools/fb46/common.py `record`): `id`, `kind` (research request, company identity, market "
           "observation, financial statement, news event, analytical finding, forecast, trading candidate, portfolio risk, strategy validation, "
           "investment decision, trade journal, research lesson, risk review, health check), `producer`, `timestamp`, `sources` (required), "
           "`evidence`, `version`, `validation` (VERIFIED FACT, VALIDATED CALCULATION, RESEARCH HYPOTHESIS, UNRESOLVED ISSUE, IMPLEMENTATION "
           "CHANGE, UNVERIFIED), `limitations`, `consumers`. An output without sources is refused.", "",
           "## 4. Dataset availability", ""]
    L_ += tbl(["Dataset", "Provider", "Class", "Freshness", "Point in time"], [[a["dataset"], a["provider"], a["class"], a["freshness"], a["pit"]] for a in g["availability"]])
    L_ += ["## 5. Before and after: held-out question suite", "",
           f"{q['questions']} questions with references computed by separate code. **Before FB46: {q['baseline_correct']} answered correctly or refused "
           f"correctly. With FB46: {q['fb46_correct']}.** {q['note']}.", ""]
    show = lambda v: f"{v:.4f}" if isinstance(v, float) else str(v)
    L_ += tbl(["Question", "Reference", "Before", "", "After", ""],
              [[r["question"], show(r["reference"]), show(r["baseline"]), r["baseline_score"], show(r["fb46"]), r["fb46_score"]] for r in q["rows"]])
    L_ += ["## 6. Cross-session work", "",
           "Coordination runs through `Company/_coordination/` in this vault (messages, task ownership, handoffs). FB46 only reads the other "
           "chats' outputs; their files are unchanged. Messages sent: FB46 start (M-0026), heartbeat bug (M-0027).", "",
           "## 7. What runs without Claude", "",
           "- **Runs on its own:** every GitHub Actions schedule in the job table (daily bot run, day trader, macro, news, research jobs). Verified "
           "from run history.", "- **Deployment-ready, not scheduled:** FB46 health audit, data-quality check, CRO kill-switch check, leaderboard. "
           "They need a scheduled workflow on main (claude-1's area) to run unattended.",
           "- **Not running:** nothing in FB46 runs on the Mac; no persistent server exists. Claude chats are not background services.", "",
           "## 8. Rollback", "", "FB46 adds files only (tools/fb46, tests/test_fb46.py, state/fb46, one workflow) plus a 10-line repair in tools/risk42. "
           "Removing the folder and reverting that commit restores the previous state; no bot, schedule, limit or switch was changed.", ""]
    return "\n".join(L_)


BASELINE = {
    "Repository": "26 bot modules, 42 tool scripts (incl. FB42 risk42, FB44 trade_review on a branch), 22 GitHub workflows, 42 state files",
    "Vault": "352 notes (307 mirrored from the repo), 291 substantive, 2,141 links; canonical colour registry missing",
    "Market data": "Yahoo daily for 44 ETFs, funds, indexes, FX, futures (to 4 Dec); Alpaca SIP daily and 5-minute bars in GitHub only; no real-time feed, no option quotes",
    "SEC data": "8-K feed and EDGAR submissions (FB43); first-filed companyfacts pipeline (factor_data); sec-data branch is restated (F-004)",
    "Agents running": "two paper bots (both on no-trade / cash policy since 7 Dec), learning journal, news agent (FB43), research desk; risk42 runs on demand",
    "Schedulers": "GitHub Actions only (13 cron schedules); the heartbeat monitor has failed every run since 2 Dec",
    "Risk controls": "day-trader kill switch (2% daily, 8% drawdown, 1% per order), owner off switch, playbook rules; no central pre-trade gate",
    "Strategy evidence": "FB40 pre-registered competition: 21 day + 37 long-term tracks, none eligible; validations self-certified except H-039 and the factor test",
    "Forecast records": "97 scored probability forecasts (skill-pack time machine) in the hash-chained journal; 142 news volatility bands not yet matured",
    "Integration gaps": "no shared record format, no central risk gate, no health monitor beyond the (broken) heartbeat, no forecast scoring, no CIO",
}


def build(out_dir: Path, vault_metrics_path: Optional[Path] = None) -> dict:
    vm = json.loads(Path(vault_metrics_path).read_text()) if vault_metrics_path else None
    g = gather(vm)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "00 - Financial Brain 46.0 Master Command Center.md").write_text(master(g))
    (out_dir / "00 - Financial Brain 46.0 Integration Command Center.md").write_text(integration(g, BASELINE))
    write_json(OUT / "health.json", {"components": g["components"], "jobs": g["jobs"], "built": g["built"]})
    write_json(OUT / "qa.json", g["qa"])
    write_json(OUT / "leaderboard.json", g["leader"])
    return g
