"""
report.py - the notes of the Trading Opportunity Analyst (Financial Brain 41.0), written only from recorded outputs.

  Company/Opportunities/Scan <date> <time> <universe> <horizon>.md   one per real scan (Phase 13 format)
  Company/00 - Trading Opportunity Agent.md                          the dashboard (Phase 12), rebuilt from the ledger
Demonstrations (synthetic or historical data) are written under state/opportunity/demo/, never into Company/, so a
demonstration can never be mistaken for a live scan.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from ..data import ROOT
from . import ledger as LG
from .gate import QUALIFIED, CANDIDATE, REJECTED

COMPANY = ROOT / "Company"
OPP = COMPANY / "Opportunities"
DASH = COMPANY / "00 - Trading Opportunity Agent.md"
DEMO_DIR = ROOT / "state" / "opportunity" / "demo"
WORKFLOW = ROOT / ".github" / "workflows" / "opportunity.yml"


def _name(res):
    spec = re.sub(r"[^A-Za-z0-9 ._-]", " ", res["universe"]["spec"].split(":", 1)[-1] if res["universe"]["kind"] in ("index",) else res["universe"]["spec"].replace(":", " "))
    spec = " ".join(spec.split())[:40]
    t = res["time"].replace("T", " ")[:16].replace(":", "")
    return f"Scan {t} {spec} {res['horizon']}"


def _p(x):
    return "-" if x is None else f"{x:,.2f}"


def _pct(x, d=1):
    return "-" if x is None else f"{x * 100:.{d}f}%"


def setup_block(k, f):
    s, g = f["setup"], f["gate"]
    fu, sn = f["fundamentals"], f["snapshot"]
    t2 = s.get("target2")
    rr2 = f" / {g['reward_risk_t2']:.2f} to T2" if g.get("reward_risk_t2") else ""
    fund = ("not available: " + (fu.get("why") or "")) if not fu.get("available") else (
        f"{fu.get('name')} (SEC CIK {fu.get('cik')}, {fu.get('sic_desc')}); latest fiscal year to {fu.get('latest_period_end')}"
        f" (10-K filed {((fu.get('last_annual_filing') or {}).get('date'))}): revenue growth {_pct(fu.get('revenue_growth'))}, operating margin "
        f"{_pct(fu.get('operating_margin'))}, free-cash-flow margin {_pct(fu.get('fcf_margin'))}, long-term debt {_pct(fu.get('debt_to_assets'))} of assets, "
        f"quality checks passed {_pct((f.get('quality') or {}).get('score'), 0)} of {(f.get('quality') or {}).get('known')} known"
        + (" - STALE" if fu.get("stale") else ""))
    ew = f["earnings"]
    risks = []
    if ew.get("known") and ew.get("overlaps"):
        risks.append(f"possible earnings report {ew['windows'][0]['window'][0]} to {ew['windows'][0]['window'][1]} (estimated from the fiscal calendar)")
    elif not ew.get("known"):
        risks.append("earnings dates unknown")
    for e in (f["events"].get("events") or [])[:3]:
        risks.append(f"{e['date']} {e['event']}")
    risks.append(f"gap risk: a stop is a plan, not a guarantee; ATR {_pct(sn.get('atr_pct'))} of price a day")
    sz = g["sizing"]
    lines = [f"### Setup {k}: {s['symbol']} - {s['label']}", "",
             f"- **Ticker:** {s['symbol']} · **Company:** {fu.get('name') or s['symbol']} · **Identifier:** {f.get('cik') or 'ETF / no SEC CIK'} · **Setup id:** `{f.get('id', '-')}`",
             f"- **Direction:** {s['direction']} · **Horizon:** {s['horizon']} · **Rule:** `{s['rule_version']}`",
             f"- **Verified reference price:** {_p(s['reference_price'])} (close of {s['as_of']})",
             f"- **Entry trigger:** {s['entry']['condition']}",
             f"- **Stop-loss:** {_p(s['stop']['price'])} - {s['stop']['method']}",
             f"- **Target 1:** {_p(s['target1']['price'])} - {s['target1']['method']}",
             f"- **Target 2:** " + (f"{_p(t2['price'])} - {t2['method']}" if t2 else "none defensible"),
             f"- **Reward-to-risk:** {g['reward_risk']:.2f} to T1 before costs, {g['reward_risk_after_costs']:.2f} after costs{rr2}",
             f"- **Estimated costs:** {g['cost_bp_round_trip']:.0f} bp round trip (${g['cost_per_share']:.2f} a share), included above",
             f"- **Planned size:** {sz['qty']} shares, ${sz['position_usd']:,.0f} position, ${sz['risk_usd']:,.0f} at risk if stopped (basis ${sz['equity_basis_usd']:,.0f})",
             f"- **Technical evidence:** " + "; ".join(x for x in s["evidence"] if x),
             f"- **Fundamental evidence:** {fund}",
             f"- **Main risks:** " + "; ".join(risks),
             f"- **Invalidation:** " + "; ".join(s["invalidation"]),
             f"- **Signal expiration:** {s['expiry']['rule']}" + (f"; holding period up to {s['hold_sessions']} sessions" if s.get("hold_sessions") else "; flat by 15:55"),
             f"- **Qualification status:** **{g['status']}** - {g['probability']}; routing: {f['routing']['detail']}",
             f"- **Rank score:** {f['score']:.0f}/100 (not a probability): " + ", ".join(f"{k2} {v:.2f}" for k2, v in f["components"].items()), ""]
    return lines


def scan_markdown(res, demo=False):
    c = res["counts"]
    fr = [f for f in res["reported"]]
    head = ["---", "categories:", '  - "[[Research]]"', "type: opportunity-scan", f"created: {res['time'][:10]}", f"scan: {res['scan_id']}",
            f"horizon: {res['horizon']}", f"universe: \"{res['universe']['spec']}\"", f"qualified: {c['qualified']}", f"candidates: {c['candidates']}",
            "generated: bot/opportunity", "tags:", "  - opportunity-scan", "---", ""]
    title = f"# {'DEMONSTRATION (' + res['provider']['label'] + ' DATA) - ' if demo else ''}Trading opportunity scan {res['time'][:16].replace('T', ' ')} UTC"
    body = [title, ""]
    if demo:
        body += ["> [!warning] Demonstration on labelled " + res["provider"]["label"].lower() + " data. Not a live market scan.", ""]
    body += ["> [!info] " + res["decision"], "", "**Trading opportunity scan**", "",
             f"- **Date and time:** {res['time']} (New York session of {res['expected_session']} is the last completed one)",
             f"- **Universe:** `{res['universe']['spec']}`, {res['universe']['count']} securities" + ("; " + "; ".join(res["universe"]["limitations"]) if res["universe"]["limitations"] else ""),
             f"- **Trading horizon:** {res['horizon']}",
             f"- **Market-data source:** {res['provider']['name']} ({res['provider']['label']}); fundamentals: {res['fundamentals_source']}",
             f"- **Price freshness:** {c['fresh']} of {c['with_data']} securities have the expected session" + (f"; {res['market']}" if res.get("market") else ""),
             f"- **Strategy versions:** " + (", ".join(sorted({f['setup']['rule_version'] for f in res['reported'] + res['rejected']})) or "no rule fired"),
             f"- **Candidates screened:** {c['screened']} · setups found {c['setups_found']} · rejected {c['rejected']} · reported {len(fr)}",
             f"- **Qualified candidates:** {c['qualified']} qualified for paper orders, {c['candidates']} research candidates (uncertain outcome probability)",
             f"- **Interpretation by a language model:** {res['model_interpretation']}", ""]
    if not fr:
        body += ["## NO QUALIFYING SETUPS", "", "No setup passed the independent risk gate. Staying in cash is the recommendation.", ""]
    for k, f in enumerate(fr, 1):
        body += setup_block(k, f)
    reg = res.get("regime") or {}
    body += ["## Market conditions", "",
             (f"Regime method {reg.get('method')} as of {reg.get('as_of')}: " + ", ".join(f"{k} {v}" for k, v in reg.items() if k not in ("method", "as_of", "note") and not isinstance(v, (dict, list))))
             if reg.get("as_of") else reg.get("note", "regime not classified"), "",
             "## Why these candidates qualified", "",
             "Each reported setup met every condition of its rule on the last completed bar (listed in its record), passed every hard check "
             "of the risk gate (fresh price, identified and eligible instrument, liquidity, valid levels, costs, reward-to-risk after costs, "
             "position limits, data completeness, no earnings window in the holding period where that applies) and ranked in the top "
             f"{res['config']['max_candidates']} after duplicate, share-class, sector and correlation checks. None has a validated edge: "
             "they are research candidates, not trade recommendations.", "",
             "## Rejected alternatives", ""]
    if res["reject_reasons"]:
        body += [f"- {k}: {v}" for k, v in res["reject_reasons"].items()]
        body += [""] + [f"- {f['setup']['symbol']} {f['setup']['setup_type']}: " + "; ".join(f["gate"]["reasons"][:2]) for f in res["rejected"][:12]]
    else:
        body += ["- none"]
    missing = [f"{s}: {p}" for s, p in list(res["data_problems"].items())[:10]]
    body += ["", "## Missing information", ""] + ([f"- {m}" for m in missing] or ["- none reported by the data provider"]) + [
             "- Earnings dates are estimated from each company's fiscal calendar (no confirmed calendar source is connected).",
             "- No language-model interpretation: none is configured.", "",
             "## Portfolio considerations", "",
             f"Sizing uses the {res['equity_basis']['source']} (${res['equity_basis']['usd']:,.0f}), at most ${res['config']['risk_budget_usd']:,.0f} or 1% of equity "
             f"at risk per setup (the kill switch's limit) and at most {res['config']['max_position_fraction'][res['horizon']]:.0%} of equity in one position. "
             f"Overlap: at most {res['config']['max_per_sector']} setups per sector and none with a 60-day return correlation above {res['config']['max_corr']} "
             "to a higher-ranked one; symbols a bot already holds are rejected.", "",
             "## Research limitations", "",
             "- Technical indicators describe past prices; they are not evidence that a trade will work.",
             "- No rule here has a validated edge or a calibrated success probability; the rank score is not a probability.",
             "- The reward-to-risk threshold applies after costs to target 1. A target that is only an R-multiple projection (no market "
             "level beyond the entry) cannot pass a 2:1 threshold after costs: an assumed multiple is not evidence of room to run.",
             "- Financial companies (SEC SIC 6000-6799) get no quality score: industrial cash-flow, margin and debt checks do not fit banks or insurers.",
             "- Fundamentals are annual 10-K values (latest filing), not point in time; fine for today's scan, wrong for backtests (finding F-004).",
             "- The agent places no orders. Both bots run the owner's no-trade / cash paper policy from 7 Dec 2026.", "",
             f"Records: `{res.get('log', 'not recorded')}` · scan `{res['scan_id']}` · dashboard [[00 - Trading Opportunity Agent]]", ""]
    return "\n".join(head + body)


def write_scan(res, demo=False):
    d = DEMO_DIR if demo else OPP
    d.mkdir(parents=True, exist_ok=True)
    p = d / (_name(res) + ".md")
    p.write_text(scan_markdown(res, demo))
    return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)


def write_dashboard(demo=False, path=None):
    L = LG.log(demo)
    recs = L.load()
    scans = [r for r in recs if r["kind"] == "scan"]
    sets = {r["id"]: r for r in recs if r["kind"] == "setup"}
    outs = LG.outcomes(L)
    ok, probs = L.verify() if L.path.exists() else (True, [])
    last = scans[-1] if scans else None
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = ["---", "categories:", '  - "[[Research]]"', "type: dashboard", "generated: bot/opportunity", f"updated: {now[:10]}", "tags:",
             "  - opportunity-agent", "---", "", "# 00 - Trading Opportunity Agent", "",
             "> [!info] Financial Brain 41.0. A research agent that scans a universe, calculates rule-based setups (entry, stop, targets, "
             "reward-to-risk), rejects weak ones through an independent risk gate and records every setup to grade it later. "
             "It places no orders. Every value below comes from its records (`state/learn/opportunities.jsonl`).", ""]
    lines += ["## Status", "", "| Item | Value |", "|---|---|",
              f"| Agent | {'operational' if scans else 'built, no real scan recorded yet'} · records {len(recs)} · hash chain {'intact' if ok else 'BROKEN: ' + probs[0]} |",
              f"| Market-data provider | Alpaca Market Data v2 (daily SIP, intraday IEX) through the GitHub workflow *Opportunity scan*; keys exist only as GitHub secrets |",
              f"| Fundamentals | SEC warehouse (sec-data branch), latest 10-K values, not point in time |",
              f"| Last completed scan | " + (f"{last['data']['time']} · `{last['data']['universe']['spec']}` · {last['data']['horizon']} · {last['data']['decision']}" if last else "none") + " |",
              f"| Data freshness | " + (f"{last['data']['counts']['fresh']} of {last['data']['counts']['with_data']} securities had session {last['data']['expected_session']}" if last else "-") + " |",
              f"| Scheduler | " + ("GitHub Actions workflow present; schedules run only from the main branch" if WORKFLOW.exists() else "not installed") + " |",
              f"| Language model | none configured: deterministic rules only; interpretation PENDING |", ""]
    lines += ["## Latest scan", ""]
    if last:
        c = last["data"]["counts"]
        lines += [f"Universe `{last['data']['universe']['spec']}` ({last['data']['universe']['count']} securities) · setups found {c['setups_found']} · "
                  f"rejected {c['rejected']} · research candidates {c['candidates']} · qualified for paper {c['qualified']}", ""]
        rep = [sets[i] for i in sets if sets[i]["ref"] == last["id"] and sets[i]["data"]["reported"]]
        if rep:
            lines += ["| Setup | Dir | Entry | Stop | T1 | T2 | R:R after costs | Status | Risk notes |", "|---|---|---|---|---|---|---|---|---|"]
            for r in sorted(rep, key=lambda r: -r["data"]["rank_score"]):
                s, g = r["data"]["setup"], r["data"]["gate"]
                plain = {"strategy supported by validation": "rule not validated", "no earnings in the holding window": "possible earnings (estimate)",
                         "scheduled macro events noted": "Fed/CPI/jobs dates in window", "simulated paper order allowed": "routing closed"}
                notes = "; ".join(plain.get(ch["check"], ch["check"]) for ch in g["checks"] if ch["status"] == "WARN")
                lines.append(f"| {s['symbol']} {s['setup_type']} | {s['direction']} | {_p(s['entry']['price'])} | {_p(s['stop']['price'])} | "
                             f"{_p(s['target1']['price'])} | {_p((s.get('target2') or {}).get('price'))} | {g['reward_risk_after_costs']} | {r['data']['decision']} | {notes} |")
        else:
            lines += ["NO QUALIFYING SETUPS in the latest scan: staying in cash."]
        rr = last["data"].get("reject_reasons") or {}
        if rr:
            lines += ["", "Rejected, by first reason: " + "; ".join(f"{k} {v}" for k, v in list(rr.items())[:8])]
        lines += [""]
    rep_all = [r for r in sets.values() if r["data"]["reported"]]
    pending = [r for r in rep_all if r["id"] not in outs or outs[r["id"]]["data"]["status"] in ("PENDING", "OPEN")]
    done = [r for r in rep_all if r["id"] in outs and outs[r["id"]]["data"]["status"] not in ("PENDING", "OPEN")]
    lines += ["## Pending setups", ""]
    amended = {r["ref"]: r["data"]["changes"] for r in recs if r["kind"] == "amendment"}
    lines += [f"- `{r['id']}` {r['data']['setup']['symbol']} entry {_p(r['data']['setup']['entry']['price'])}: " +
              (outs[r["id"]]["data"]["status"] if r["id"] in outs else "not evaluated yet") +
              (f" · amended: {amended[r['id']].get('decision')} ({amended[r['id']].get('why', '')[:80]}...)" if r["id"] in amended else "")
              for r in pending[-15:]] or ["- none"]
    lines += ["", "## Completed setup outcomes (simulated from bars, not broker fills)", ""]
    if done:
        lines += ["| Setup | Outcome | Net R | Failure mode |", "|---|---|---|---|"]
        for r in done[-20:]:
            o = outs[r["id"]]["data"]
            lines.append(f"| {r['data']['setup']['symbol']} {r['data']['setup']['setup_type']} | {o['status']} | {o.get('net_r', '-')} | {o.get('failure_mode') or '-'} |")
    else:
        lines += ["- none yet"]
    by = {}
    for r in done:
        o = outs[r["id"]]["data"]
        by.setdefault(r["data"]["setup"]["rule_version"], []).append(o)
    lines += ["", "## Setup evaluation history and learning", ""]
    if by:
        for k, v in by.items():
            nr = [o["net_r"] for o in v if o.get("net_r") is not None]
            lines.append(f"- `{k}`: {len(v)} resolved, {len(nr)} with a result, average {sum(nr) / len(nr):+.2f}R" if nr else f"- `{k}`: {len(v)} resolved, none triggered")
    else:
        lines.append("- no resolved setups yet")
    br = ROOT / "state" / "opportunity" / "base_rates.json"
    if br.exists():
        b = json.loads(br.read_text())
        lines += ["", f"### Historical base rates (protocol `{b['protocol']}`, written before the replay; {b.get('symbols_with_bars')} symbols, generated {b['generated'][:10]})", "",
                  "| Rule | Triggered | Mean net R (95% interval) | 2016-22 / 2023-26 | Double costs | Target 1 before stop | Historically supported |",
                  "|---|---|---|---|---|---|---|"]
        for k, v in b["rules"].items():
            ci = v.get("ci95_mean_net_r") or [None, None]
            lines.append(f"| `{k}@1` | {v['triggered_with_result']} | {v.get('mean_net_r', 0):+.2f} ({ci[0]:+.2f} to {ci[1]:+.2f}) | "
                         f"{v.get('mean_net_r_2016_2022') or 0:+.2f} / {v.get('mean_net_r_2023_2026') or 0:+.2f} | {v.get('mean_net_r_double_costs') or 0:+.2f} | "
                         f"{(v.get('t1_first_share_of_t1_or_stop') or 0):.0%} | {'yes' if v['supported'] else 'no'} |" if ci[0] is not None else
                         f"| `{k}@1` | {v['triggered_with_result']} | - | - | - | - | no |")
        lines += ["", f"> [!warning] {b['caveat']}. The replay uses today's S&P 500 members (survivorship bias) and no earnings dates.", ""]
    lines += ["- Calibration: no rule carries a forecast probability, so there is nothing to calibrate yet (Brier scoring starts at 30 resolved forecasts).",
              "- Lessons: groups under 20 resolved setups get no verdict. A proposed rule change goes through the ledger and a pre-registered test; only the owner adopts it.", "",
              "## Commands", "", "```bash",
              "python -m bot.opportunity scan --universe index:sp500 --horizon swing      # SCAN MARKET",
              "python -m bot.opportunity scan --universe sector:technology --horizon swing # SCAN SECTOR",
              "python -m bot.opportunity scan --universe ticker:NVDA --horizon long       # SCAN TICKER",
              "python -m bot.opportunity scan --universe watchlist:skill-pack --horizon day # SCAN WATCHLIST",
              "python -m bot.opportunity review OPP-...                                   # REVIEW SETUP",
              "python -m bot.opportunity evaluate                                         # EVALUATE PREVIOUS SETUPS",
              "```", "", "On GitHub: Actions → *Opportunity scan* → Run workflow (the market-data keys live there).", "",
              "Related: [[02 - Risk Limits]] · [[12 - Live Day Trading]] · [[00 - Financial Brain 40.0 Strategy Optimization]]", ""]
    p = path or ((DEMO_DIR / "00 - Trading Opportunity Agent (demo).md") if demo else DASH)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines))
    return str(p)


def write_checkpoint(answers: dict, path=None):
    """Company/_registry/expansion_checkpoint_41.json: the acceptance report's answers, from real records only."""
    p = path or (COMPANY / "_registry" / "expansion_checkpoint_41.json")
    L = LG.log(False)
    recs = L.load()
    ok, _ = L.verify() if L.path.exists() else (True, [])
    doc = {"version": "41.0", "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "agent": "Trading Opportunity Analyst",
           "records": {"total": len(recs), "scans": sum(r["kind"] == "scan" for r in recs), "setups": sum(r["kind"] == "setup" for r in recs),
                       "outcomes": sum(r["kind"] == "outcome" for r in recs), "chain_intact": ok, "file": "state/learn/opportunities.jsonl"},
           "real_money": "never: the agent has no order code; both bots run the owner's no-trade / cash paper policy", **answers}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1))
    return str(p)
