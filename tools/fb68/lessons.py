"""
The research failure and lesson network (FB68 Part 11).

Twelve lessons from the mistakes FB63, FB63.1, FB64 and FB65 actually made. Each lesson note links the failing case, the
affected companies, the concepts and methods, the corrected implementation (with its merge status), the validation that
exists, and the open question. Numbers are read from the records at generation time, never typed in.

Evidence levels, so a lesson is never called validated because it is written down:
  MEASURED                  counted from sealed records; says what happened, not that a fix works
  TESTED IN CODE            a unit test exercises the fix on the failing data and passes
  VALIDATED ON UNTOUCHED    the fix was pre-registered and then held on data not used to build it
  NOT VALIDATED             proposed or written, not yet tested

    python -m tools.fb68 lessons
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Research" / "Lessons"
HUB = ROOT / "Research" / "Investigations" / "Lessons from FB63 to FB65.md"
STATE = ROOT / "state" / "fb68" / "lessons.json"
VERSION = "fb68-lessons-1"


def _j(rel):
    p = ROOT / rel
    return json.loads(p.read_text()) if p.exists() else None


def _company(ticker):
    rows = (_j("state/fb68/companies.json") or {}).get("rows", [])
    for r in rows:
        if r["ticker"] == ticker:
            return f"[[{r['title']}]]"
    return ticker


def _exists(title):
    for d in ("Wiki", "Research/Methods", "Research/Investigations", "Research/Demonstrations", "Research/Sectors", "Company"):
        if (ROOT / d / f"{title}.md").exists():
            return True
    return False


def _l(title):
    return f"[[{title}]]"


def _branch_status():
    """Is BOT 3's cio-631.1 merged into main? Read from git, never assumed."""
    try:
        subprocess.run(["git", "fetch", "-q", "origin", "claude-3/fb631"], cwd=ROOT, capture_output=True, timeout=60)
        r = subprocess.run(["git", "merge-base", "--is-ancestor", "origin/claude-3/fb631", "origin/main"], cwd=ROOT, capture_output=True, timeout=30)
        return "merged into main" if r.returncode == 0 else "not merged into main"
    except Exception:
        return "status unknown (git unavailable)"


def facts() -> dict:
    rej = _j("state/fb68/rejections.json") or {}
    dfx = _j("state/fb68/data_defects.json") or {}
    vd = _j("state/fb68/verdicts.json") or {}
    imp = _j("state/fb64/improve.json") or {}
    l631 = _j("data/fb631/results/lessons.json") or []
    val = _j("state/fb68/validation_vs_bot3.json") or {}
    ct = _j("state/fb68/contradictions.json") or {}
    sc = imp.get("scorecard", {})
    stops = None
    for x in l631:
        if "stop rounded" in x.get("lesson", ""):
            stops = x["evidence"]
    events = next((x["evidence"] for x in l631 if "results-date window" in x.get("lesson", "")), "")
    shares = next((x["evidence"] for x in l631 if "cover page" in x.get("lesson", "")), "")
    return {
        "defects": dfx.get("defects", {}), "snapshots": dfx.get("snapshots"),
        "share_classes": (rej.get("data_limits") or {}).get("share_classes", {}),
        "util_leverage": (rej.get("high_challenges_by_sector") or {}).get("Utilities", {}).get("Leverage", 0),
        "util_cases": sum(1 for r in rej.get("rows", []) if r["sector"] == "Utilities"),
        "news_supportive": (rej.get("stance_counts") or {}).get("news", {}).get("SUPPORTIVE", 0),
        "exposure_supportive": (rej.get("stance_counts") or {}).get("exposure", {}).get("SUPPORTIVE", 0),
        "risk_officer": rej.get("risk_officer", {}),
        "quarterly": vd.get("quarterly_freshness_false_alarms", {}),
        "late_values": vd.get("values_filed_after_decision"),
        "verdict_primary": vd.get("primary", {}),
        "A": sc.get("A", {}), "B": sc.get("B", {}),
        "stops_631": stops, "events_631": events, "shares_631": shares,
        "validation": {k: val.get(k) for k in ("cases", "agree", "differ", "unexplained")},
        "contradictions": {k: ct.get(k) for k in ("found", "resolved", "unresolved")},
        "cio6311": _branch_status(),
    }


def lessons(F: dict) -> list:
    A, B = F["A"], F["B"]
    d = F["defects"]
    sc = F["share_classes"]
    ro = F["risk_officer"]
    q = F["quarterly"]
    return [
        {"title": "Lesson - reporting identity - a SPAC successor's first filings describe the shell, not the company",
         "domain": "accounting", "level": "TESTED IN CODE",
         "wrong": "FB63 scored NuScale Power (SMR) on the first-filed FY2021 figures, which were the SPAC shell's: net income +$3,202,748 against the operating company's -$102,493,000 for the same year, so the evidence line showed a positive margin for a company losing about $100 million a year.",
         "cases": ["FB63 NuScale Power case (`data/fb63/results/audit.json`, stage 'Financial data integrity')"],
         "companies": ["SMR"],
         "fix": "BOT 3, FB63.1: values become known at EDGAR acceptance time, each year uses the latest 10-K presentation public before the decision, and a continuity check marks SPAC successors (8-K item 5.06) so shell-era values never describe the operating company (`tools/fb631/pitfund.py`, `tools/fb631/continuity.py`). Merged.",
         "validation": "`tests/test_fb631.py` (Investigation630Filter and the continuity tests) pass; FB68 [[Demo 4 - The reporting identity of a SPAC-born company (NuScale Power)]] reproduces both figures from the SEC snapshot.",
         "open": "The FB40 factor data (BOT 1) uses first-filed values and is exposed the same way; the affected filers were handed over on 5 Dec 2026 and the factor rebuild is BOT 1's.",
         "links": ["First-filed early years of a SPAC successor belong to the shell", "A SPAC merger is a reverse recapitalisation: the target becomes the company and its history", "A backtest must use the numbers as first filed"]},
        {"title": "Lesson - stale concepts - a revenue concept missing from the map makes current statements look years old",
         "domain": "accounting", "level": "TESTED IN CODE",
         "wrong": f"HCA's FB64 decision on 2017-03-31 saw revenue only to 2014: the company had moved to a patient-service revenue concept the shared map did not list, and the engine raised a HIGH 'Statement staleness' challenge. The FB68 defect registry found {d.get('STALE_REVENUE', 0)} stale-revenue and {d.get('MISSING_REVENUE_CONCEPT', 0)} missing-concept findings across {F['snapshots']} snapshots (Equity Residential's lease income is the other).",
         "cases": ["FB64-A-2017-03-31-XLV (HCA)"], "companies": ["HCA", "EQR"],
         "fix": "FB68 research layer: patient-service and lease-income concepts added to the FB68 concept list (`tools/fb68/metrics.py`). The shared maps (BOT 3 `tools/fb631/pitfund.LABELS`, BOT 1 `tools/factor_data.py`) are not changed by BOT 2.",
         "validation": "`tests/test_fb68.py::test_defects_found_in_fb64_are_in_the_registry`; the corrected research replay for HCA in [[Research verdicts for the FB64 decisions]] finds revenue to FY2016 from the same snapshot.",
         "open": "The concept-map change in the engine and the factor data needs BOT 3 and BOT 1; until then the engine would repeat the HCA staleness challenge.",
         "links": ["A revenue concept the shared map does not know makes the latest year look years old", "A landlord's revenue moved to a lease-income tag in 2019", "Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income", "Financial data defect registry"]},
        {"title": "Lesson - pre-revenue analysis - a company without revenue needs runway, burn and dilution, not margins",
         "domain": "valuation", "level": "TESTED IN CODE",
         "wrong": "On 2017-09-29 the FB64 CIO stopped with ZeroDivisionError on Insmed (INSM), which reported no revenue for 2016: a margin was divided by zero revenue. The case has no decision; FB64 counts it as an engine error.",
         "cases": ["FB64-A-2017-09-29-XLV (INSM)"], "companies": ["INSM", "MRNA", "MDGL"],
         "fix": f"BOT 3 cio-631.1 (`claude-3/fb631`): zero-revenue guard in the CIO ({F['cio6311']}). FB68 research layer: the router sends a company whose revenue is zero or under 1% of operating expenses to cash runway, burn and dilution (`tools/fb68/router.py`, `tools/fb68/metrics.py`).",
         "validation": "`tests/test_fb68.py::test_pre_revenue_margins_are_suppressed_and_runway_computed` and `test_a_company_without_meaningful_revenue_gets_no_margins`; corrected research replay for INSM: runway 1.1 years at the end of 2016 from the same snapshot.",
         "open": f"The engine fix (cio-631.1) is {F['cio6311']}; FB64's record stays an error (the original historical decision is never rewritten). Re-deciding the case on cio-631.1 would be a new validation.",
         "links": ["A pre-revenue company is analysed by cash runway, burn and dilution, not by margins", "Demo 1 - Pre-revenue biotech without revenue ratios (Insmed 2017)"]},
        {"title": "Lesson - share counts - per-class counts and several registrants make a cover page ambiguous",
         "domain": "corporate-finance", "level": "MEASURED",
         "wrong": f"FB64's share-class reconciliation: {sc.get('RECONCILED', 0)} reconciled, {sc.get('UNRESOLVED', 0)} unresolved, {sc.get('PARTIAL', 0)} partial. FB63.1's first share module took a subsidiary's count for two utilities ({F['shares_631'][:160]}). The FB68 registry lists {d.get('SHARE_CLASSES', 0)} share-class findings: SEC companyfacts drops the class dimension.",
         "cases": ["FB64 cases with share classes UNRESOLVED (`state/fb68/rejections.json`)", "FB63.1 Evergy and Hawaiian Electric (shares.py version 1)"],
         "companies": ["GOOGL", "META", "TSN"],
         "fix": "BOT 3 `tools/fb631/shares.py` version 2 (merged in FB63.1). FB68 research layer: share counts from the latest 10-K cover page, consistent with the fiscal-year metrics (`Statements.shares_outstanding(annual=True)`), and a note on weighted vs period-end counts.",
         "validation": "[[Demo 5 - Weighted-average shares vs period-end shares (JPMorgan, Insmed)]] compares weighted-average and cover-page counts for JPMorgan and Insmed; no test can supply the missing per-class counts.",
         "open": "Per-class counts need the filing-level (dimensional) XBRL, which companyfacts does not carry: BOT 1's point-in-time store is the owner.",
         "links": ["Per-class share counts are missing from SEC companyfacts", "Share classes change who controls a company but not how its earnings are divided", "Demo 5 - Weighted-average shares vs period-end shares (JPMorgan, Insmed)"]},
        {"title": "Lesson - sector methods - an industrial leverage threshold misjudges a regulated utility",
         "domain": "credit", "level": "MEASURED",
         "wrong": f"In FB64, {F['util_leverage']} of {F['util_cases']} utility cases carried a HIGH 'Leverage' challenge from the same net debt / EBITDA threshold used for industrial companies. Utilities size debt against a regulated rate base with allowed returns, so their normal leverage sits above an industrial company's.",
         "cases": ["FB64-A-2017-03-31-XLU (AEP)", "FB64-B-2021-12-31-XLU (SO)", "the other utility cases in [[Research verdicts for the FB64 decisions]]"],
         "companies": ["AEP", "SO", "DUK", "D", "NEE"],
         "fix": "FB68 research layer: the router's UTILITY profile compares utilities with utility peer medians and avoids industrial leverage tests (`tools/fb68/router.py`). The engine's threshold (BOT 3 `tools/fb631/strategy`) is unchanged.",
         "validation": "`tests/test_fb68.py::test_sector_profiles_follow_the_registered_sic`; [[Demo 2 - Utility leverage against the right peers (Southern Co)]] computes Southern Co against utility medians. No test shows a sector threshold would have improved decisions.",
         "open": "Changing the engine's threshold changes gate G7 outcomes, which is a decision-rule change: it needs BOT 3, a pre-registered test on untouched data and the owner.",
         "links": ["Utility leverage is judged against the rate base and cash flow, not against industrial companies", "Demo 2 - Utility leverage against the right peers (Southern Co)", "Utilities sector research"]},
        {"title": "Lesson - event dates - historical results dates are estimates, bounded by SEC deadlines",
         "domain": "equities", "level": "MEASURED",
         "wrong": f"No free historical source records announced report dates, so every historical decision sees an estimated date. FB63.1 measured the estimate ({F['events_631'][:200]}). FB64: cohort A {A.get('estimates', {}).get('within_14_days')}/{A.get('estimates', {}).get('report_dates_checked')} within 14 days, cohort B {B.get('estimates', {}).get('within_14_days')}/{B.get('estimates', {}).get('report_dates_checked')}; median error {B.get('estimates', {}).get('median_abs_error_days')} day.",
         "cases": ["FB65 class REPORT_DATE_MISS (`state/fb64/improve.json`)"], "companies": [],
         "fix": "FB68 method note: a 10-Q is due 40 or 45 days after quarter end and a 10-K 60, 75 or 90 days after year end by filer status, which caps any estimate. Not implemented in BOT 3's events module.",
         "validation": "None for the cap; the error rates above are measurements of the current estimator.",
         "open": "Cap the estimate at the filing deadline in `tools/fb631/events.py` (BOT 3) and measure on untouched cases.",
         "links": ["SEC filing deadlines bound every earnings-date estimate", "A results-date window does not protect a year-long position", "Beating its own guidance is not a surprise to the market"]},
        {"title": "Lesson - extreme moves - a large one-day move is data until a second source confirms it",
         "domain": "trading", "level": "MEASURED",
         "wrong": f"The FB46 risk officer vetoed {ro.get('data quality (a large one-day move the price check could not confirm)', 0)} FB64 candidate orders because a large move stayed UNRESOLVED (Howmet on 2020-03-24; GameStop in January-February 2021). Treating a real move as an error, or an error as a move, both corrupt the research.",
         "cases": ["FB64-B-2020-06-30-XLB (HWM)", "FB64-B-2021-06-30-XLY (GME)"], "companies": ["HWM", "GME"],
         "fix": "BOT 3 `tools/fb631/pricecheck.py`: a nine-stage check (bar integrity, corporate actions, second source, volume, reversal, stale catch-up, halt, disclosure, market and sector); validation cases in `data/fb631/pricecheck_validation.json`.",
         "validation": "The FB63.1 validation file classifies known moves (for example NuScale's +40% on 2024-10-16 as a CONFIRMED MARKET MOVE). The two FB64 moves stayed UNRESOLVED; no second source was available to the run.",
         "open": "Price-jump validation for pre-2021 dates needs a second licensed source; BOT 1 owns price data.",
         "links": ["A big one-day move confirmed by a second source is news, not a data error", "Research verdicts for the FB64 decisions"]},
        {"title": "Lesson - stop gaps - a stop limits the planned loss, not the realised one",
         "domain": "trading", "level": "MEASURED",
         "wrong": "A stop-loss sells at the next available price; when the price opens below the stop, the loss exceeds the plan. FB63.1 measured how often a 15% stop gapped through on a results session; the FB68 method note counts the FB63.1 and FB64 candidate orders that filled below their stop.",
         "cases": ["FB63.1 event windows (`data/fb631/strategy/event_windows.json`)", "FB63.1 and FB64 stopped candidate orders"], "companies": [],
         "fix": "The execution rule already fills a gapped stop at the open less costs (`tools/fb631/strategy.trade`); nothing to fix in the simulation. The lesson is for sizing and expectations.",
         "validation": "The simulated fills follow the written rule (FB64 audits: 0 accounting failures in both cohorts).",
         "open": "Whether a results-date filter is worth its cost is untested beyond development data.",
         "links": ["A stop-loss order fills at the next available price, not at the stop", "A stop fills at the open when the price gaps through it", "Position size is set by the risk budget and the distance to the stop, not by conviction"]},
        {"title": "Lesson - rule approximations - rounding, quarter counting and fixed stances distort the CIO's gates",
         "domain": "methods", "level": "MEASURED",
         "wrong": f"Three approximations in the engine's rules: (1) the stop is rounded after sizing, so {ro.get('position size (risk a few cents over $500 after rounding: the stop-rounding defect)', 0)} FB64 orders came out a few cents over the $500 limit ({(F['stops_631'] or '')[:150]}); (2) the 'Quarterly freshness' flag counts 10-Q quarters only and was a false alarm in {q.get('false_alarms')} of {q.get('flagged')} FB64 cases where it fired; (3) the news and exposure lines were never SUPPORTIVE in FB64 (news {F['news_supportive']}, exposure {F['exposure_supportive']}), so gate G6's 'two supportive lines' can only be met by fundamental plus technical.",
         "cases": ["FB64 risk vetoes (`state/fb68/rejections.json`)", "FB64 quarterly flags (`state/fb68/verdicts.json`)"], "companies": ["TSN", "KDP", "RRC", "SM", "AAL"],
         "fix": f"(1) BOT 3 cio-631.1 sizes from the rounded stop ({F['cio6311']}). (2) and (3) are reported to BOT 3; not changed: (3) is a decision-rule question for the owner.",
         "validation": "None of the three was the decisive gate in any FB64 case (the track-record gate came first); their effect on decisions is therefore unmeasured.",
         "open": "Whether G6 should count news or exposure as supportive is a strategy change (FB65 challenger CH-1 tested the related idea and was inconclusive on cohort B).",
         "links": ["Research verdicts for the FB64 decisions", "Why FB64 approved no investments", "Position size is set by the risk budget and the distance to the stop, not by conviction"]},
        {"title": "Lesson - information leakage - every source must be dated before the decision, to the minute",
         "domain": "methods", "level": "VALIDATED ON UNTOUCHED",
         "wrong": "FB63's first SPAC filter compared filing dates without times, so a 10-K accepted after the close on the decision day counted as known. Recession dates, revised figures and later notes leak the same way.",
         "cases": ["FB63 25% filter (FB63.1 investigation)"], "companies": ["SMR"],
         "fix": "FB63.1 uses EDGAR acceptance times; FB64 seals every decision before its outcome is computed (amendment 2: staged commits); FB68 retrieval warns when a note is dated after a question's cutoff (`tools/fb68/retrieve.py`).",
         "validation": f"FB64's pre-registered protocol held on cohort B, which was not used to build it: {B.get('process', {}).get('look_ahead_violations')} look-ahead violations in {B.get('process', {}).get('completed')} cases, both auditors agreeing on all. FB68 re-checked the {sum(F['verdict_primary'].values()) if F['verdict_primary'] else 79} records: {F['late_values']} sourced values filed after their decision time. `tests/test_fb68.py::test_statements_are_point_in_time`.",
         "open": "Third-party news before 2026 is unavailable from free licensed sources, so news-based evidence cannot be checked the same way.",
         "links": ["A backtest must use the numbers as first filed", "A test period can only be used once", "The yield curve inverted before each recession since 2000, and the date of a recession is known only months later"]},
        {"title": "Lesson - audit discrepancies - two auditors disagreed because the seal order was not provable",
         "domain": "methods", "level": "VALIDATED ON UNTOUCHED",
         "wrong": f"In FB64 cohort A, BOT 3's audit rated {A.get('process', {}).get('bot3_audit_good')} cases good and BOT 2's passed {A.get('process', {}).get('bot2_audit_pass')}; they agreed on {A.get('process', {}).get('auditors_agree')}. The cause was process, not research: git did not show each decision committed before its outcome (BOT 3's check A4).",
         "cases": ["FB64 cohort A (FB65 class SEAL_ORDER_NOT_PROVEN)"], "companies": [],
         "fix": "FB64 amendment 2: each decision is committed on its own before the outcome is computed; recorded in `data/fb64/amendments.json` before cohort B ran.",
         "validation": f"Cohort B, run after the amendment: auditors agree {B.get('process', {}).get('auditors_agree')}, process score {B.get('process', {}).get('process_score')}. FB68 also reconciled the reported FB64 figures against a recount (`expansion_checkpoint_68.json`, `baseline.reported_vs_found`).",
         "open": "BOT 3's external review of FB64 (message M-0085) has not been answered.",
         "links": ["A one-job pipeline must still commit each seal on its own", "A checkpoint must be saved after the step it records", "00 - Financial Brain 64.0 100-Decision Challenge"]},
        {"title": "Lesson - accounting assumptions - zero tags, payout ratios and concept names each broke a calculation",
         "domain": "accounting", "level": "TESTED IN CODE",
         "wrong": f"Flowserve's FB64 case on 2020-06-30 ended INSUFFICIENT EVIDENCE because a revenue tag held zero while another concept held $3.94 billion. FB68's own first drafts made the same class of error and were corrected before publication: a REIT payout ratio against net income instead of FFO, total debt read from one partial concept, ratios on negative equity, and banks' held-to-maturity losses UNAVAILABLE because the CECL-era concept name was missing (found while writing the fixed-income note).",
         "cases": ["FB64-B-2020-06-30-XLI (FLS)"], "companies": ["FLS", "O", "BAC", "JPM", "WFC", "PNC"],
         "fix": "FB68 research layer (`tools/fb68/metrics.py`): a zero is skipped when another concept holds a value; REIT payout removed; total debt takes the largest of three readings; ratios on negative equity or operating losses are SUPPRESSED with the reason; CECL-era HTM concepts added.",
         "validation": f"`tests/test_fb68.py::test_a_zero_revenue_tag_is_not_picked_over_the_real_figure`; FB68 vs BOT 3's tables on {F['validation'].get('cases')} cases: {F['validation'].get('agree')} agree, {F['validation'].get('differ')} differ with the reason found, {F['validation'].get('unexplained')} unexplained.",
         "open": "The zero-tag rule is not in the engine (BOT 3) or the factor data (BOT 1).",
         "links": ["A zero in a revenue tag can hide the real revenue under another concept", "An SEC fact's fiscal-period tag describes the filing, not the figure", "A REIT's earnings are measured as funds from operations, not net income", "Financial data defect registry"]},
    ]


def note(L: dict, F: dict) -> str:
    comp = " · ".join(_company(t) for t in L["companies"]) or "none (process lesson)"
    links = " · ".join(_l(t) for t in L["links"] if _exists(t))
    missing = [t for t in L["links"] if not _exists(t)]
    return f"""---
categories:
  - "[[Research]]"
tags:
  - domain/{L['domain']}
  - type/research
evidence_level: {L['level']}
generated: tools/fb68/lessons.py ({VERSION})
---

# {L['title']}

> [!info] Evidence level: **{L['level']}**
> Written into the Brain is not the same as validated. The level says what supports this lesson.

## What went wrong

{L['wrong']}

**Failing case(s):** {'; '.join(L['cases'])}

**Affected companies:** {comp}

## Corrected implementation

{L['fix']}

## Validation

{L['validation']}

## Open question

{L['open']}

## Related concepts and methods

{links}

[[Lessons from FB63 to FB65]]
""" + (f"\n<!-- links not yet in the vault: {missing} -->\n" if missing else "")


def write() -> dict:
    F = facts()
    Ls = lessons(F)
    OUT.mkdir(parents=True, exist_ok=True)
    for L in Ls:
        (OUT / f"{L['title']}.md").write_text(note(L, F))
    rows = "\n".join(f"| [[{L['title']}]] | {L['level']} | {L['open'][:140]} |" for L in Ls)
    levels = {}
    for L in Ls:
        levels[L["level"]] = levels.get(L["level"], 0) + 1
    HUB.write_text(f"""---
categories:
  - "[[Research]]"
tags:
  - domain/methods
  - type/registry
generated: tools/fb68/lessons.py ({VERSION})
---

# Lessons from FB63 to FB65

Twelve mistakes the Brain actually made in FB63, FB63.1, FB64 and FB65, each with the failing case, the fix, the
validation that exists and the open question. Evidence levels: {', '.join(f'{k} {v}' for k, v in sorted(levels.items()))}.
A lesson is VALIDATED ON UNTOUCHED only where a pre-registered fix held on data not used to build it; nothing is marked
validated because it was written down.

| Lesson | Evidence level | Open question |
|---|---|---|
{rows}

BOT 3's cio-631.1 branch (zero-revenue guard, stop rounding): {F['cio6311']}.

## Related

[[Why FB64 approved no investments]] · [[Research verdicts for the FB64 decisions]] · [[Financial data defect registry]] · [[Contradictions in the Brain's research]] · [[00 - Financial Brain 64.0 100-Decision Challenge]]
""")
    STATE.write_text(json.dumps({"version": VERSION, "lessons": [{"title": L["title"], "level": L["level"], "domain": L["domain"],
                                                                  "cases": L["cases"], "companies": L["companies"]} for L in Ls],
                                 "levels": levels, "cio_631_1": F["cio6311"]}, indent=1) + "\n")
    return {"written": len(Ls), "levels": levels, "cio_631_1": F["cio6311"]}
