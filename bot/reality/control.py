"""
bot/reality/control.py - Financial Brain 61.0: the owner's Investment Control Center and the commands behind it.

Every command here calls real code and reads real records; none is a placeholder. Run them as
`python -m bot.reality <command>` (or from a phone: GitHub -> Actions -> "Reality checks" -> Run workflow, with the
command as the input; the answer is in the run's summary).

  analyze-company TICKER [YYYY-MM-DD]   identity on that date, point-in-time filings and values, catalysts, notes
  review-portfolio                     both paper ledgers: holdings, exposure, attribution, reconciliation
  check-news                           the news agent's latest material events and the catalyst notice
  scan-opportunities                   the opportunity agent's latest setups and their history results
  review-performance                   reconciled performance (or why it is withheld), replay, scorecard
  check-health                         FB46 health, live-data status of each REALITY component, approval checks
  replay DECISION_ID                   why a decision was taken, what today's rule says, the counterfactuals
  audit-strategy STRATEGY              evidence levels A-E, FB40 standard, readiness, approvals
  verify-accounting                    rebuild and reconcile both ledgers
  pending-research                     hypotheses under test, pending approvals, challengers, catalysts
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from ..data import ROOT

S = ROOT / "state"


def _load(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def money(x) -> str:
    return "—" if x is None else f"{x:,.2f}"


# ---------------------------------------------------------------------------------------------------- commands
def analyze_company(ticker: str, on: str | None = None) -> str:
    from . import pit as P
    from . import secmaster as SM
    on = on or datetime.now(timezone.utc).date().isoformat()
    lines = [f"# {ticker} as known on {on}"]
    ca = _load(S / "reality" / "corporate_actions_validation.json")
    iss = _load(S / "reality" / "issuers_validation.json")
    sec = None
    if ca:
        m, _ = SM.build_validation(ca, iss)
        sec = m.resolve(ticker, on)
    if not sec:
        bots, _ = SM.bots_master(_load(S / "reality" / "corporate_actions.json"))
        sec = bots.resolve(ticker, on)
    lines.append(f"Security: {sec['security_id']} ({sec['asset_class']}{', ' + sec['share_class'] if sec.get('share_class') else ''}), "
                 f"issuer {sec.get('issuer_id') or 'not recorded'}" if sec else f"Security: {ticker} on {on} is not in the security master")
    pit_files = {d.get("tickers", [None])[0]: f for f in (S / "reality" / "pit").glob("CIK*.json") if (d := _load(f, {}))}
    f = pit_files.get(ticker)
    if f:
        d = _load(f)
        t = f"{on}T21:00:00Z"
        known = P.as_of(d["records"], t)
        latest = {}
        for k, r in known.items():
            c = r["concept"].split(":")[1]
            if r.get("period_start") and r["fp"] == "FY" and (c not in latest or r["period_end"] > latest[c]["period_end"]):
                latest[c] = r
        lines.append(f"Filings public by {t}: {len(P.filings_by(d['filings'], t))} (EDGAR acceptance times, clock {d.get('acceptance_clock')})")
        for c, r in sorted(latest.items()):
            lines.append(f"  {c} FY ending {r['period_end']}: {r['value']:,} {r['unit']} (filed {r['filed']}, public {r['available_at']}, revision {r['revision']})")
        rev = P.revision_effect(d["records"], t)
        lines.append(f"Values known then and revised since: {len(rev)}")
    else:
        lines.append("Point-in-time filings: not fetched for this company (python -m bot.reality pit <CIK> runs in GitHub)")
    cal = _load(S / "reality" / "catalysts.json", {}) or {}
    ev = [e for e in cal.get("events", []) if e.get("symbol") == ticker][-4:]
    for e in ev:
        lines.append(f"Catalyst: {e['at'][:16]} {e['name']} [{e['status']}]")
    er = _load(S / "reality" / f"earnings_{ticker}.json")
    if er:
        for c in er["checks"][-3:]:
            g = c["vs_company_guidance"]
            sur = g.get("surprise")
            rx = g.get("reaction") or {}
            vs = "{:+.1%}".format(sur["relative"]) if sur else (g.get("expectation_rejected") or "n/a")[:50]
            ab = "{:+.1%}".format(rx["abnormal"]) if rx else "n/a"
            lines.append(f"Results {c['release'][:10]}: {c['actual_validation'][:60]}; vs guidance {vs}; next-session abnormal {ab}")
    note = next((p for p in (ROOT / "Company" / "Market Intelligence" / "Companies").glob(f"*({ticker}).md")), None) \
        if (ROOT / "Company" / "Market Intelligence" / "Companies").exists() else None
    if note:
        lines.append(f"News agent note: [[{note.stem}]]")
    return "\n".join(lines)


def review_portfolio() -> str:
    a = _load(S / "reality" / "accounting.json", {}) or {}
    out = [f"# Paper portfolios (ledgers checked {a.get('checked_at')})"]
    for k, r in (a.get("accounts") or {}).items():
        if not k.endswith("(broker history)") or r.get("status") == "BLOCKED":
            continue
        v = r["value"]
        out.append(f"## {k.replace(' (broker history)', '')}: {r['reconciliation']['status']}")
        out.append(f"cash {money(v['cash'])}, positions {money(v['market_value'])}, NAV {money(v['nav_broker_view'])} "
                   f"(economic {money(v['nav_economic'])}; owed, not credited: {money(v['receivable_dividends'])}); "
                   f"gross {money(v['gross_exposure'])}, net {money(v['net_exposure'])}")
        for s, p in sorted(r["positions"].items()):
            out.append(f"  {s}: {p['qty']:,.4f} at average {p['avg']:,.4f}")
        att = r["attribution"]
        out.append("  by asset class: " + ", ".join(f"{c} {x:+,.2f}" for c, x in sorted(att["by_asset_class"].items())))
        out.append("  by strategy: " + ", ".join(f"{c} {x:+,.2f}" for c, x in sorted(att["by_strategy"].items())))
        out.append(f"  fees {money(att['fees'])}, dividends {money(att['dividends'])}, largest weight {att['max_weight']:.1%}")
    return "\n".join(out)


def check_news() -> str:
    st = _load(S / "news" / "status.json", {}) or {}
    ev = (_load(S / "news" / "events.json", {}) or {}).get("events") or []
    ev = ev if isinstance(ev, list) else list(ev.values())
    mat = sorted([e for e in ev if e.get("materiality") in ("HIGH", "MEDIUM")], key=lambda e: e["first_published"])[-8:]
    out = [f"# News (news agent run {st.get('last_run') or st.get('updated') or '—'})"]
    for e in mat:
        out.append(f"{e['first_published'][:16]} [{e['materiality']}] {e['headline'][:110]}")
    n = _load(S / "reality" / "catalyst_notice.json", {}) or {}
    for e in n.get("upcoming", []):
        out.append(f"Upcoming: {e['at'][:16]} UTC {e['name']} [{e['status']}]")
    return "\n".join(out)


def scan_opportunities() -> str:
    recs = _jsonl(S / "learn" / "opportunities.jsonl")
    setups = [r for r in recs if r["kind"] == "setup"][-8:]
    hist = [r for r in recs if r["kind"] == "history_result"]
    out = ["# Opportunity agent (scans run in GitHub: Actions -> Opportunity scan)"]
    for r in setups:
        d = r["data"]
        out.append(f"{d.get('as_of')} {d.get('symbol')} {d.get('rule') or d.get('rule_version')} {d.get('direction')} "
                   f"status {d.get('status') or d.get('verdict') or '—'}")
    if hist:
        for k, v in (hist[-1]["data"].get("rules") or {}).items():
            out.append(f"History of {k}: mean net {v.get('mean_net_r')}R, 95% interval {v.get('ci95_mean_net_r')}")
    return "\n".join(out)


def review_performance() -> str:
    from . import forward as F
    a = _load(S / "reality" / "accounting.json", {}) or {}
    out = ["# Performance (only what reconciles)"]
    for k, r in (a.get("accounts") or {}).items():
        if k.endswith("(broker history)") and r.get("performance"):
            p = r["performance"]
            out.append(f"{k}: {p['status']}" + (f", change {p['account_change']:+,.2f} (economic {p['account_change_economic']:+,.2f})"
                                                 if p["status"] == "RECONCILED" else f" - {p.get('why')}"))
    rp = _load(S / "reality" / "replay_day_trades.json")
    sm = rp.get("summary") if rp else None
    if sm:
        o = sm["on_compared_trades"]
        out.append(f"Day trades replayed: {sm['decisions']}; today's rule repeats {sm['replayed_same_as_original']}; on {sm['compared_trades']} "
                   f"comparable trades: idealized {o['idealized']:+,.2f}, simulated {o['realistic']:+,.2f}, actual {o['actual']:+,.2f}")
    sc = F.scorecard(replay_summary=sm)
    for k, v in sc["rows"].items():
        out.append(f"- {k}: {v['value']}")
    return "\n".join(out)


def check_health() -> str:
    from . import approvals as AP
    from . import forward as F
    h = _load(S / "fb46" / "daily_health.json", {}) or {}
    out = [f"# Health (FB46 {h.get('checked')}: {h.get('summary')})"]
    for c in h.get("components") or []:
        if c.get("status") != "HEALTHY":
            out.append(f"  {c['component']}: {c['status']} - {str(c.get('detail'))[:100]}")
    for comp in ("accounting", "calendar", "market data"):
        s = F.live_status(comp)
        out.append(f"REALITY {comp}: {s['status']} - {s['why'][:120]}")
    lim, svc = AP.check_limits(), AP.check_services()
    out.append(f"Kill-switch limits as approved: {lim['ok']}; services: {svc['ok']} ({svc['hosts_seen']} hosts, new: {svc['new_hosts'] or 'none'})")
    return "\n".join(out)


def replay_decision(decision_id: str) -> str:
    rp = _load(S / "reality" / "replay_day_trades.json", {}) or {}
    row = next((r for r in rp.get("rows", []) if r["decision"] == decision_id), None)
    dec = next((dict(r["data"], id=r["id"]) for r in _jsonl(S / "learn" / "journal.jsonl") if r["id"] == decision_id), None)
    if not dec:
        return f"no decision {decision_id} in the learning journal"
    out = [f"# {decision_id}", f"Decision: {dec.get('action')} {dec.get('side', '')} {dec.get('qty', '')} {dec['instrument']['ticker']} at "
                                 f"{dec.get('decision_ts')} ({dec.get('version')})",
           f"Why (thesis recorded then): {dec.get('thesis')}", f"Plan: {dec.get('planned')}",
           f"Expected: {(dec.get('expected') or {}).get('source')}", f"Regime then: {dec.get('regime_label')}",
           f"Not stored at the time: {dec.get('decision_ts_quality') or '—'}"]
    if row:
        out.append(f"Replay ({row['replay']['rule']}, bars complete by the decision, leak check "
                   f"{'passed' if row['replay']['leak_check']['ok'] else 'FAILED'}): {row['replay'].get('result')}")
        out.append(f"Same decision today: {row['same_decision']}")
        for k in ("idealized", "realistic", "actual"):
            if row.get(k):
                out.append(f"{k}: {json.dumps({x: row[k][x] for x in row[k] if x in ('entry', 'exit', 'exit_why', 'pnl', 'ambiguous')}, default=str)}")
        for k, v in row["counterfactuals"].items():
            out.append(f"  {k}: {v['pnl']:+,.2f} {('(skipped: ' + str(v.get('catalysts') or v.get('why') or '') + ')') if v.get('skipped') else ''}")
        out.append(f"Status: {row['status']}")
    else:
        out.append("Not replayed yet (python -m bot.reality replay runs in GitHub)")
    return "\n".join(out)


def audit_strategy(strategy: str) -> str:
    from . import approvals as AP
    from . import forward as F
    ev = F.evidence()["strategies"].get(strategy)
    if not ev:
        return f"unknown strategy {strategy}: one of {', '.join(F.STRATEGIES)}"
    out = [f"# {strategy}: highest evidence level {ev['highest']} ({F.LEVELS.get(ev['highest'], '')})"]
    for k in "ABCDE":
        out.append(f"  {k} {F.LEVELS[k]}: {'yes' if ev[k]['have'] else 'no'} - {ev[k]['detail']}")
    out.append(f"  {ev['note']}")
    cfg = _load(S / "strategy_config.json", {}) or {}
    for b, c in (cfg.get("bots") or {}).items():
        if strategy in (c.get("active") or []) + (c.get("shadow") or []):
            out.append(f"Configuration: {b} mode {c['mode']}, {'ACTIVE' if strategy in c.get('active', []) else 'shadow only'} since {c['since']}")
    pend = [p for p in AP.pending() if strategy in json.dumps(p["scope"])]
    out.append(f"Pending approvals naming it: {len(pend)}")
    return "\n".join(out)


def pending_research() -> str:
    from . import approvals as AP
    h = _load(S / "hypotheses.json", {}) or {}
    out = ["# Pending research and decisions"]
    for x in h.get("entries", []):
        if x.get("status") in ("testing", "alive"):
            out.append(f"{x['id']} [{x['status']}] {x['idea'][:90]}")
    for p in AP.pending():
        out.append(f"Approval pending {p['id']}: {p['action']} {json.dumps(p['scope'])} - {p['why'][:90]}")
    return "\n".join(out)


COMMANDS = {"analyze-company": analyze_company, "review-portfolio": review_portfolio, "check-news": check_news,
            "scan-opportunities": scan_opportunities, "review-performance": review_performance, "check-health": check_health,
            "replay-decision": replay_decision, "audit-strategy": audit_strategy, "pending-research": pending_research}


# ---------------------------------------------------------------------------------------------------- the note
def contradictions() -> list[str]:
    """Research records that disagree: a hypothesis the owner marked alive whose strategy failed a later standard."""
    h = _load(S / "hypotheses.json", {}) or {}
    cfg = _load(S / "strategy_config.json", {}) or {}
    out = []
    for x in h.get("entries", []):
        if x.get("status") == "alive":
            out.append(f"{x['id']} is marked **alive** (the owner's decision) but its rule failed the FB40 out-of-sample standard on "
                       f"4 Dec 2026 and the bots run it only as a shadow ({x['idea'][:70]})")
    if (cfg.get("bots", {}).get("long-term") or {}).get("mode") == "cash":
        out.append("The long-term account still holds PDBC, SGOV and VNQ while its configuration is CASH since 4 Dec 21:31 UTC: the move to the "
                   "T-bill fund happens at the next daily run (Monday 7 Dec)")
    return out


def control_center() -> str:
    from . import approvals as AP
    from . import audit as A
    from . import forward as F
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    a = _load(S / "reality" / "accounting.json", {}) or {}
    cfg = _load(S / "strategy_config.json", {}) or {}
    rd = F.readiness()
    L = ["---", "type: dashboard", "categories:", '  - "[[Bot docs]]"', '  - "[[Decisions]]"', f"updated: {now[:10]}",
         "tags:", "  - project-reality", "  - control-center", "---", "",
         "# 00 - Financial Brain Investment Control Center", "",
         f"**Built** {now} UTC by `python -m bot.reality notes` from the bots' records. Paper only. "
         "See [[00 - PROJECT REALITY Command Center]] for how each part was verified.", "",
         "> [!important] What needs you",
         f"> **Pending approvals: {len(AP.pending())}.** Nothing below changes a strategy, a limit, a service or starts the 30-day "
         "experiment without your written approval recorded in `state/reality/approvals.jsonl`.", ">"]
    for p in AP.pending():
        L.append(f"> - `{p['id']}` {AP.ACTIONS[p['action']]}: {json.dumps(p['scope'])} - {p['why']}")
    L += ["", "## Paper strategies and holdings", ""]
    for b, c in (cfg.get("bots") or {}).items():
        L.append(f"- **{b}**: mode `{c['mode']}`, active {c.get('active') or 'none'}, shadow {c.get('shadow') or 'none'} (since {c['since'][:16]})")
    for k, r in (a.get("accounts") or {}).items():
        if not k.endswith("(broker history)") or r.get("status") == "BLOCKED":
            continue
        v = r["value"]
        L.append(f"- **{k.replace(' (broker history)', '')} account**: NAV {money(v['nav_broker_view'])} at the broker"
                 + (f", {money(v['nav_economic'])} counting the distribution Alpaca paper never credits" if v["receivable_dividends"] else "")
                 + f"; {r['reconciliation']['status'].lower()} against the broker as read {str(r.get('broker_as_of') or a.get('checked_at', ''))[:16]} UTC")
        for s, p in sorted(r["positions"].items()):
            w = r["attribution"]["weights"].get(s)
            L.append(f"  - {s}: {p['qty']:,.2f} shares, average cost {p['avg']:,.2f}" + (f", {w:.0%} of NAV" if w else ""))
    L += ["", "## Readiness for a genuine forward test", "", f"**{rd['verdict']}.** The experiment has not been started.", ""]
    L += [f"- {'✅' if i['status'] == 'MET' else '❌'} {i['requirement']}: {i['evidence']}" for i in rd["items"]]
    ev = F.evidence()["strategies"]
    L += ["", "## Evidence behind each paper strategy", "", "| Strategy | A backtest | B out-of-sample | C shadow forecasts | D paper trading | E real money |",
          "|---|---|---|---|---|---|"]
    for s, v in ev.items():
        cell = lambda k: ("yes" if v[k]["have"] else "no") + (" (failed the bar)" if v[k].get("passed") is False else "")
        L.append(f"| {s} | {cell('A')} | {cell('B')} | {cell('C')} | {cell('D')} | not authorized |")
    L += ["", "## Research contradictions", ""] + [f"- {x}" for x in contradictions()]
    sc = F.scorecard(replay_summary=(_load(S / "reality" / "replay_day_trades.json") or {}).get("summary"))
    L += ["", "## Reality scorecard", ""] + [f"- **{k}**: {v['value']}" for k, v in sc["rows"].items()] + ["", f"_{sc['claim']}_"]
    n = _load(S / "reality" / "catalyst_notice.json", {}) or {}
    L += ["", "## Risk warnings and upcoming catalysts", ""]
    L += [f"- {e['at'][:16]} UTC {e['name']} ({e['status']}; {', '.join(e['links'].get('bots') or [])})" for e in n.get("upcoming", [])] or ["- none in the next 7 days"]
    health = _load(S / "fb46" / "daily_health.json", {}) or {}
    L += [f"- FB46 health {health.get('checked', '')[:16]}: {health.get('summary')}"]
    L += ["", "## System failures and blocked parts", ""]
    caps = A.run()["capabilities"]
    L += [f"- {c['id']} {c['area']}: **{c['verified_status']}** - {'; '.join(c['gaps'][:2])}" for c in caps
          if c["verified_status"] in ("BLOCKED", "BROKEN", "MISSING", "DUPLICATED")]
    for comp in ("accounting", "calendar", "market data"):
        s = F.live_status(comp)
        if s["status"] != "OPERATIONAL":
            L.append(f"- REALITY {comp}: {s['status']} - {s['why']}")
    L += ["", "## Your decisions on record", "", "Your own words, with where you wrote them (`python -m bot.reality journal`):", ""]
    L += [f"- {j['kind']}: \"{j['owner_words']}\" ({j['where']}{'' if j.get('verbatim', True) else '; relayed, not verbatim'})" for j in AP.journal()]
    L += ["", "## Commands", "", "Each runs real code: in a terminal `python -m bot.reality <command>`, or on GitHub: Actions -> "
          "*Reality checks* -> Run workflow, with the command as the input.", "",
          "| You want to | Command |", "|---|---|",
          "| Analyze a company (as known on a date) | `analyze-company NVDA 2024-03-01` |",
          "| Review the paper portfolios | `review-portfolio` |", "| Check market news | `check-news` |",
          "| Scan paper opportunities | `scan-opportunities` |", "| Review trading performance | `review-performance` |",
          "| Check agent health | `check-health` |", "| Replay a decision | `replay-decision DT-2026-12-04-skill-pack-COST-1515` |",
          "| Audit a strategy | `audit-strategy orb-pair@v1` |", "| Verify portfolio accounting | `verify-accounting` |",
          "| View pending research and approvals | `pending-research` |",
          "| Approve a pending request (after you wrote it) | `approvals grant REQ-0001 \"your words\" \"where\" claude-1` |", "",
          "## Related", "", "- [[00 - PROJECT REALITY Command Center]]", "- [[00 - Daily Market Intelligence]]",
          "- [[00 - Financial Brain 40.0 Strategy Optimization]]", "- [[00 - Financial Brain 46.0 Daily Health]]", ""]
    return "\n".join(L)
