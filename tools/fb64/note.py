"""
The FB64-65 note: Company/00 - Financial Brain 64.0 100-Decision Challenge.md (generated; never edit by hand).

Every figure is read from state/fb64/report.json, state/fb64/improve.json, state/fb64/registry.jsonl and data/fb64
(written by tools/fb64). A section whose source is missing says NOT RUN.
"""
from __future__ import annotations

import json
from collections import Counter

from . import protocol as PR

NOTE = PR.ROOT / "Company" / "00 - Financial Brain 64.0 100-Decision Challenge.md"


def _j(p):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def _pct(x):
    return "n/a" if x is None else f"{x:+.1%}"


def _d(x) -> str:
    if not isinstance(x, dict):
        return str(x)
    return "; ".join(f"{v} {k}" for k, v in sorted(x.items(), key=lambda kv: (-kv[1], str(kv[0])))) or "none"


def _baselines(cohort: str) -> list:
    """Descriptive, computed by this note after the evaluation (not part of the pre-registered analysis): what the frozen
    strategy did (it held cash) against SPY over the same one-year windows, per decision day, and the spread of the candidate
    orders' excess returns. SPY's one-year figure is taken from a candidate order that ran to the horizon (entry at the next
    open, 10 bp costs, dividends), so it is a derived figure from BOT 3's simulation records."""
    from statistics import mean, pstdev
    from . import report as RP
    cs = [c for c in RP.load_cases(cohort) if RP.valid(c)]
    if not cs:
        return []
    spy = {}
    for c in cs:
        o = RP._order(c)[1]
        if o.get("reason") == "horizon" and o.get("spy_same_dates") is not None:
            spy.setdefault(c["date"], o["spy_same_dates"])
    for d in sorted({c["date"] for c in cs}):
        spy.setdefault(d, None)
    ex = [RP._order(c)[1]["excess"] for c in cs]
    bought = [c["case"] for c in RP.load_cases(cohort) if (c.get("simulation") or {}).get("trade")]
    head = ("- the frozen strategy held cash in every case (net return 0, no costs, no drawdown); SPY over the same one-year windows: " if not bought else
            f"- the frozen strategy bought in {len(bought)} cases (see decision quality) and held cash in the rest; SPY over the same one-year windows: ")
    out = [head
           + ("; ".join(f"{d} {_pct(v)}" if v is not None else f"{d} n/a (no candidate order ran to the horizon)" for d, v in sorted(spy.items())) or "n/a")
           + " (a positive figure is what cash gave up that year, a negative one what cash avoided; the per-day rows are the regime view)",
           f"- spread of the candidate orders' excess returns: standard deviation {pstdev(ex):.1%} across {len(ex)} cases (mean {mean(ex):+.1%}); "
           "no risk-adjusted ratio is given: with no approved trade there is no strategy return to adjust, and the candidate orders overlap in time",
           "  - *descriptive figures computed by the note after the evaluation, not part of the pre-registered analysis*"]
    return out


def _post_checks(imp: dict) -> list:
    """Checks written after cohort B was seen: they describe what happened and are not used to tune anything."""
    import glob
    L = []
    late = []
    for p in sorted(glob.glob(str(PR.DATA / "cases" / "*" / "decision" / "decision.json"))):
        d = json.loads(open(p).read())["decision"]
        nr = d.get("next_report") or {}
        dl = (nr.get("deadline") or {}).get("latest_10k")
        if nr.get("expected_around") and dl and nr["expected_around"] > dl:
            late.append(f"{p.split('/')[-3]} (estimate {nr['expected_around']}, latest filing deadline {dl}, last results {(nr.get('last_results') or {}).get('date')})")
    L += [f"- report-date estimates later than the SEC filing deadline the same record states: {len(late)}" + (": " + "; ".join(late) if late else ""),
          "  - such an estimate cannot be right; a cap at the deadline would have caught it (for BOT 3's events estimator; not tested here)"]
    moves = []
    for co in ("A", "B"):
        for cid, ms in ((imp.get("mistakes") or {}).get(co) or {}).get("per_case", {}).items():
            for m in ms:
                if m["class"] == "RISK_OTHER_VETO":
                    moves.append(f"{cid}: " + "; ".join(str(x)[:110] for x in m["detail"] if "move" in str(x)))
    L += [f"- risk vetoes for a data issue on a large one-day move: {len(moves)}" + (": " + " | ".join(moves) if moves else ""),
          "  - the price-move check (63.1 item 'price jumps', PARTIALLY FIXED) still leaves some real moves UNRESOLVED when no second source covers the day"]
    return L


def note() -> str:
    rep = _j(PR.ROOT / "state" / "fb64" / "report.json") or {}
    imp = _j(PR.ROOT / "state" / "fb64" / "improve.json") or {}
    P = _j(PR.PROTO) or {}
    reg = PR.registry() if PR.REGISTRY.exists() else []
    amend = _j(PR.DATA / "amendments.json") or []
    st = _j(PR.ROOT / "state" / "fb64" / "status_631.json") or {}
    L = ["---", "categories:", '  - "[[Decisions]]"', '  - "[[Research]]"', "type: dashboard", "generated: tools/fb64",
         f"updated: {(rep.get('made') or '')[:10]}", "tags:", "  - validation", "  - financial-brain", "  - fb64", "---", "",
         "# 00 - Financial Brain 64.0 100-Decision Challenge", "",
         "> [!info] Historical decisions under a frozen protocol (FB64) and what they teach (FB65). Research only: no order was placed, no strategy",
         "> changed, nothing promoted. Built by BOT 2 (claude-2) with BOT 3's FB63.1 pipeline, because BOT 3 was not working on it (owner, 6 Dec 2026).",
         "> Generated by `python -m tools.fb64 note` from `state/fb64/` and `data/fb64/`.", ""]
    # protocol
    L += ["## Protocol", ""]
    if P:
        L += [f"- **{P.get('id', PR.ID)}** frozen {str(P.get('frozen_at'))[:16]} UTC before any case was selected: config `{P.get('config_sha256', '')[:12]}`, "
              f"code commit `{str(P.get('code_commit_at_freeze'))[:7]}`; strategy {P['strategy_version']['decision']} (cio-630 compared), decision code pinned.",
              f"- cohorts: A development {', '.join(PR.COHORTS['A']['dates'])}; B frozen evaluation {', '.join(PR.COHORTS['B']['dates'])}; "
              f"C reserved {', '.join(PR.COHORTS['C']['dates'])} (not selected). Purged: each cohort starts after the previous one's last one-year horizon.",
              "- one case per (decision day, sector), the first universe member in SHA-256 order passing every check; delisted stocks included; Financials and "
              "Real Estate ineligible (the engine has no bank or REIT metrics).",
              f"- registry: {len(reg)} hash-chained entries (`state/fb64/registry.jsonl`); amendments: {len(amend)}"]
        L += [f"  - amendment {a['n']} ({a['kind']}, {a['made'][:10]}): {a['what']}" for a in amend]
        ef = [r for r in reg if r["body"].get("kind") == "evaluation_config_frozen"]
        L += [f"- evaluation configuration for cohort B frozen {ef[0]['recorded_at'][:16]} UTC, before cohort B was selected; analysis code "
              + ", ".join(f"`{f.split('/')[-1]}` {h[:10]}" for f, h in ef[0]["body"]["analysis_code"].items())
              if ef and ef[0]["body"].get("analysis_code") else "- evaluation configuration for cohort B: " + ("frozen" if ef else "NOT FROZEN YET")]
    else:
        L += ["- NOT FROZEN"]
    L += [""]
    # 63.1 status
    if st:
        L += ["## FB63.1 status (phase 1)", "", "| Issue | Status |", "|---|---|"]
        L += [f"| {i['issue']} | {i['status']} |" for i in st.get("issues", [])]
        L += ["", f"- FB63.0 preserved: {(st.get('preserved_63_0') or {}).get('intact')}; issues that invalidate the experiment: {st.get('invalidates_the_experiment') or 'none'}", ""]
    for co in ("A", "B"):
        r = rep.get(f"cohort_{co}") or {}
        L += [f"## Cohort {co}: {PR.COHORTS[co]['role'].split(':')[0].lower()}", ""]
        if "reliability" not in r:
            L += ["- NOT RUN", ""]
            continue
        rel, cand, dq, ed = r["reliability"], r["candidate_orders"], r["decision_quality"], r["earnings_dates"]
        L += ["| Reliability (phase 8) | Count |", "|---|---|",
              f"| strata | {rel['strata']} |", f"| selected | {rel['selected']} |", f"| empty strata | {len(rel['empty_strata'])} |",
              f"| ineligible strata | {len(rel['ineligible_strata'])} |", f"| completed | {rel['completed']} |", f"| blocked | {len(rel['blocked'])} |",
              f"| invalid source data | {len(rel['invalid_source_data'])} |", f"| look-ahead violations | {len(rel['look_ahead_violations'])} |",
              f"| BOT 3 audit (A1-A8) | {_d(rel['audits']['bot3_process'])} |", f"| BOT 2 independent audit (S1-S6) | {_d(rel['audits']['bot2_verdict'])} |",
              f"| auditors agree | {rel['audits']['agree']} of {rel['completed']} |", f"| accounting failures | {len(rel['accounting_failures'])} |",
              f"| decisions (cio-631) | {_d(rel['decisions'])} |", f"| engine decisions (cio-630) | {_d(rel['decisions_cio_630'])} |",
              f"| risk vetoes of the candidate order | {len(rel['risk_vetoes'])} |", f"| rule violations | {len(rel['rule_violations'])} |",
              f"| provenance failures | {len(rel['provenance_failures'])} |", f"| corporate-action or execution errors | {len(rel['corporate_action_or_execution_errors'])} |",
              f"| share counts not reconciled | {len(rel['share_count_flags'])} |", f"| missing data | {len(rel['missing_data'])} |",
              f"| repeatable | {rel['repeatable']['pass']} of {rel['repeatable']['of']} |", f"| valid observations | {rel['valid_observations']} |", ""]
        L += [f"- blocked: {b['case']}: {b['why']}" for b in rel["blocked"]]
        L += [f"- ineligible: {', '.join(x.split('-', 2)[2] for x in rel['ineligible_strata'])}" if rel["ineligible_strata"] else ""]
        if rel.get("seal_order_not_proven"):
            L += [f"- BOT 3's A4 (seal order read from git) fails on {len(rel['seal_order_not_proven'])} cases: "
                  + ("decisions and outcomes were committed together in the pilot; amendment 2 seals each stage with its own commit (cohort B: A4 passes)"
                     if co == "A" else "see the registry")]
        L += ["", f"**Performance (phase 9).** Approved buys: {len(dq['approved_trades'])}. "
              + ("With no approved buy, the strategy's result is cash in every case: no traded return, drawdown or risk-adjusted figure exists." if not dq["approved_trades"] else "")]
        if cand.get("n"):
            ci = cand.get("mean_95ci_resampling_decision_days")
            L += [f"- candidate orders (what the rule would have bought; nobody earned these): {cand['n']} valid on {cand['decision_days']} decision days; "
                  f"mean excess vs SPY {_pct(cand['mean_excess_vs_spy'])}, median {_pct(cand['median_excess_vs_spy'])}"
                  + (f", 95% interval {_pct(ci[0])} to {_pct(ci[1])} (resampling decision days)" if ci else "")
                  + f"; beat SPY {cand['beat_spy']}, by more than 10 points {cand['beat_spy_by_more_than_10_points']}, trailed by more than 10 points "
                  f"{cand['trailed_spy_by_more_than_10_points']}.",
                  "- per decision day (overlapping one-year windows are never added up): "
                  + "; ".join(f"{d} {_pct(x['mean_excess'])} (n {x['n']})" for d, x in cand["per_decision_day"].items())]
        L += _baselines(co)
        L += [f"- decision quality (BOT 3's rule): {_d(dq['by_quality'])}; costly NO TRADEs: "
              + (", ".join(f"{x['symbol']} {_pct(x['candidate_excess'])}" for x in dq["costly_no_trades"]) or "none")]
        if ed.get("with_estimate_and_report"):
            L += [f"- next report date estimates checked against EDGAR: {ed['with_estimate_and_report']}; median miss {ed['median_abs_error_days']:.0f} days; "
                  f"within 7 days {ed['within_7_days']}, within 14 days {ed['within_14_days']}; worst {ed['worst']} days"]
        else:
            L += [f"- next report date estimates: {ed.get('checked', 0)} checked, none with both an estimate and a later report"]
        L += [""]
    L += ["## Cohort C", "", f"- {rep.get('cohort_C', {}).get('status', 'RESERVED')}: {', '.join(PR.COHORTS['C']['dates'])}", ""]
    h = rep.get("H-FB64-1") or {}
    L += ["## H-FB64-1 (pre-registered before cohort B was selected)", "",
          "> In cohort B, do the cases where the CIO's fundamental and technical views are both SUPPORTIVE beat SPY by more than the other cases?",
          "> Evidence about the research view, not a return anyone earned.", "",
          f"- **verdict: {h.get('verdict', 'NOT RUN')}**" + (f" ({h['why']})" if h.get("why") else ""),
          f"- valid cases {h.get('valid_cases')}: supportive {h.get('supportive')}, others {h.get('others')}; mean excess {_pct(h.get('mean_supportive'))} vs {_pct(h.get('mean_others'))}"
          + (f"; difference {_pct(h['difference'])}, permutation p = {h['p_value']:.4f}" if h.get("p_value") is not None else ""),
          f"- test: {h.get('test', '')}"]
    if h.get("mean_supportive") is not None and h.get("mean_others") is not None:
        L += [f"- direction in this sample: the supportive group did {'better' if h['mean_supportive'] > h['mean_others'] else 'worse'} than the others"
              + (" (the opposite of the hypothesis)" if h["mean_supportive"] <= h["mean_others"] else "")
              + "; the pre-registered rule draws no conclusion" + (" from so few cases" if str(h.get("verdict")).startswith("INCONCLUSIVE") else " beyond its verdict")]
    if h.get("caveat"):
        L += [f"- caveat: {h['caveat']}"]
    L += [""]
    # FB65
    L += ["## FB65: mistakes, challengers, scorecard", ""]
    if imp:
        for co in ("A", "B"):
            m = (imp.get("mistakes") or {}).get(co) or {}
            L += [f"- cohort {co} ({m.get('use', '')}): " + ("; ".join(f"{k} {v['cases']}" for k, v in (m.get("by_class") or {}).items()) or "no mistake class found")]
        L += [f"- recurring development mistakes (at least 2 cohort A cases, outcome-only classes excluded): {', '.join(imp['summary']['recurring_development_mistakes'] or []) or 'none'}", "",
              "| Challenger | Change | Untouched test | Status |", "|---|---|---|---|"]
        L += [f"| {c['id']} {c['name']} | {c['change']} | {c['untouched_test']} | {c['status']} |" for c in imp.get("challengers", [])]
        L += ["", "| Scorecard | " + " | ".join(f"Cohort {co}" for co in ("A", "B")) + " |", "|---|---|---|"]
        sc = imp.get("scorecard") or {}
        rows = [("process: completed", ("process", "completed")), ("process: BOT 3 audit good", ("process", "bot3_audit_good")),
                ("process: BOT 2 audit pass", ("process", "bot2_audit_pass")), ("process: look-ahead violations", ("process", "look_ahead_violations")),
                ("process: repeatable", ("process", "repeatable")), ("data: missing evidence", ("data", "missing_evidence")),
                ("data: risk vetoes", ("data", "risk_vetoes")), ("estimates: median report-date miss (days)", ("estimates", "median_abs_error_days")),
                ("returns: approved trades", ("returns_kept_apart", "approved_trades")),
                ("returns: candidate mean excess vs SPY", ("returns_kept_apart", "candidate_mean_excess_vs_spy"))]
        for label, (a, b) in rows:
            vals = []
            for co in ("A", "B"):
                v = (sc.get(co) or {}).get(a, {}).get(b) if isinstance((sc.get(co) or {}).get(a), dict) else None
                vals.append(_pct(v) if "excess" in b and v is not None else ("n/a" if v is None else str(v)))
            L += [f"| {label} | " + " | ".join(vals) + " |"]
        L += ["", "Lessons (with their evidence level):"]
        L += [f"- {x['claim']} ({x['evidence']}; {x['level']})" for x in imp.get("lessons", [])]
    else:
        L += ["- NOT RUN"]
    if imp:
        L += ["", "## Checks written after cohort B was seen (descriptive, not used to tune)", ""] + _post_checks(imp)
    L += ["", "## Not done", "",
          "- no strategy was promoted, no rule adopted and no bot changed: a challenger that passes is a candidate for the owner's review only",
          "- the owner's 30-day forward experiment was not started; shadow forecasts wait for the owner's grant (see [[00 - Financial Brain Validation Command Center]])",
          "- raw prices (Yahoo, Alpaca) are not in the repo: they stay in the run's cache (`fb64-cases-*`); each file's SHA-256 is in its case manifest", "",
          "## Commands", "", "```bash",
          "python -m tools.fb64 status          # phase 1: FB63.1 issues with independent evidence",
          "python -m tools.fb64 report          # phases 8-9 and H-FB64-1 from the stored cases",
          "python -m tools.fb64 improve         # FB65: mistakes, challengers, scorecard",
          "python -m tools.fb64 note            # this note",
          "python -m unittest tests.test_fb64   # the tests",
          "python tools/check_done.py validation   # protocol intact, registry chain, no raw prices, C reserved, frozen analysis code",
          "# cohorts run in GitHub: write 'pilot', 'evaluate' or 'reaudit' to data/fb64/STAGE on claude-2/fb64 (Actions -> FB64 historical decisions);",
          "# 'reaudit' re-runs BOT 3's A1-A8 (A6 re-decides every case in a fresh guarded process and compares) and BOT 2's S1-S6, never re-deciding",
          "# one decision, with the raw prices restored from the run cache or re-fetched and matched to the manifest SHA-256:",
          "FB631_DATA=data/fb64 python -m tools.fb631 decide-one FB64-B-2019-06-28-XLK /tmp/redo   # writes to /tmp/redo, never over the sealed record",
          "```", "", "Related: [[00 - Financial Brain Validation Command Center]] · [[Licensed market data stays inside the run and only derived figures are committed]] · "
          "[[A revenue concept the shared map does not know makes the latest year look years old]] · [[A one-job pipeline must still commit each seal on its own]]"]
    return "\n".join(L) + "\n"


def write() -> str:
    NOTE.write_text(note())
    return str(NOTE.relative_to(PR.ROOT))
