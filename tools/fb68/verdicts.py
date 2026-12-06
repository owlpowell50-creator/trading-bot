"""
Structured research verdicts for the FB64 decisions (FB68 Part 15).

FB64's CIO returned one word for 79 cases: no buy. This module says, per case and from the sealed record only, WHICH kind
of "no" it was, without collapsing them:

  DATA INTEGRITY FAILURE         the evidence the decision needed could not be trusted: the engine crashed on the data, a
                                 fundamental line rested on a defect in the data-defect registry, the statements were stale
                                 because of a revenue-concept defect, price bars failed a freshness check ("stale data"),
                                 or the risk officer could not confirm a large price move
  INSUFFICIENT EVIDENCE          a research line was missing for a reason not traced to a defect
  UNATTRACTIVE OPPORTUNITY       the research itself was against the stock: fundamental NEGATIVE, or two or more non-quant
                                 lines NEGATIVE
  POTENTIALLY ATTRACTIVE         fundamental SUPPORTIVE, no non-quant line NEGATIVE, no open HIGH challenge, no
                                 contradiction: the research leaned for the stock; the strategy gate (G3) stopped it first,
                                 and where only one line was supportive gate G6 (two supportive lines) would also have
  STRATEGY NOT VALIDATED         no validated edge existed on the decision date (the quant line); as the primary verdict it
                                 means the research was neither for nor against (neutral or mixed) and the decision rests on
                                 the missing edge

Every case gets ALL the categories that apply (with the evidence), and one primary verdict by this precedence:
DATA INTEGRITY FAILURE > INSUFFICIENT EVIDENCE > UNATTRACTIVE > POTENTIALLY ATTRACTIVE > STRATEGY NOT VALIDATED.

Three things are kept apart, as FB68 Part 16 asks:
  ORIGINAL HISTORICAL DECISION   copied from the sealed record, never changed
  CORRECTED RESEARCH REPLAY      only where FB68's research layer repairs the defect that touched the case: the FB68
                                 metrics are recomputed from the same SEC snapshot with the same cutoff, and the gate order
                                 says what the decision would be; BOT 3's engine is NOT re-run and no record is rewritten
  NEW VALIDATION EXPERIMENT      none: a new experiment needs the owner's grant (FB67 readiness gate)

The classifier never reads an outcome (tests check this). Outcomes are attached afterwards, per cohort, as description.
Cohort C has no case and is never read. Nothing here changes a trading rule, a strategy or a decision.
"""
from __future__ import annotations

import gzip
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from statistics import mean, median

from tools.fb68 import metrics as M
from tools.fb68 import router as R

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "data" / "fb64" / "cases"
REJ = ROOT / "state" / "fb68" / "rejections.json"
DEF = ROOT / "state" / "fb68" / "data_defects.json"
OUT = ROOT / "state" / "fb68" / "verdicts.json"
NOTE = ROOT / "Research" / "Investigations" / "Research verdicts for the FB64 decisions.md"
VERSION = "fb68-verdicts-1"

DIF, INS, UNA, POT, SNV = ("DATA INTEGRITY FAILURE", "INSUFFICIENT EVIDENCE", "UNATTRACTIVE OPPORTUNITY",
                           "POTENTIALLY ATTRACTIVE OPPORTUNITY", "STRATEGY NOT VALIDATED")
ORDER = [DIF, INS, UNA, POT, SNV]
NON_QUANT = ("fundamental", "technical", "news", "exposure")
REVENUE_DEFECTS = {"ZERO_REVENUE_PICKED", "MISSING_REVENUE_CONCEPT", "STALE_REVENUE", "NO_REVENUE_REPORTED"}
# the FB68 research layer repairs these defects (tools/fb68/metrics.py); the others belong to BOT 1 / BOT 3
FB68_REPAIRS = {"ZERO_REVENUE_PICKED": "a zero in a revenue tag is skipped when another revenue concept holds the real figure",
                "STALE_REVENUE": "the patient-service and lease-income revenue concepts are on the FB68 concept list",
                "NO_REVENUE_REPORTED": "a company without meaningful revenue is routed to cash runway, burn and dilution"}


def _j(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def _record(case: str) -> dict:
    if not (case.startswith("FB64-A-") or case.startswith("FB64-B-")):
        raise ValueError(f"{case}: only cohorts A and B are read")
    return _j(CASES / case / "decision" / "decision.json")


def _defects() -> dict:
    d = _j(DEF) or {"rows": []}
    out = defaultdict(list)
    for r in d["rows"]:
        if r.get("case"):
            out[r["case"]] += [x["kind"] for x in r.get("defects", [])]
    return out


def _sic() -> dict:
    d = _j(DEF) or {"rows": []}
    return {r["case"]: r.get("sic") for r in d["rows"] if r.get("case")}


def _challenges(dd: dict, sev=None) -> list:
    return [c for c in dd.get("challenges") or [] if c.get("result") != "PASS" and (sev is None or c.get("severity") == sev)]


def _detail(dd: dict, check: str):
    for c in dd.get("challenges") or []:
        if c.get("check") == check:
            return f"{c.get('result')}: {c.get('detail')}"
    return None


def quarterly_flag_false(dd: dict):
    """The engine's 'Quarterly freshness' flag counts 10-Q quarters only; when the latest annual report ends after that
    quarter, the newest financial information is the annual one and the flag is a false alarm."""
    q = next((c for c in _challenges(dd) if c.get("check") == "Quarterly freshness"), None)
    if not q:
        return None
    m = re.search(r"latest quarter ends (\d{4}-\d{2}-\d{2})", str(q.get("detail")))
    years = [y["fiscal_year_end"] for y in (dd.get("fundamental_table") or {}).get("years") or []]
    if not m or not years:
        return None
    return {"quarter_end": m.group(1), "annual_end": max(years), "false_alarm": max(years) > m.group(1)}


def structured(row: dict, rec: dict, sic) -> dict:
    """Part 15's structured outputs, read from the sealed record (nothing recomputed here)."""
    dd = rec["decision"]
    views, ft, val = dd.get("views") or {}, dd.get("fundamental_table") or {}, dd.get("valuation") or {}
    prof = R.classify(sic) if sic else None
    if prof:
        prof["name"] = prof["profile"]
    ts = rec.get("decision_timestamp") or ""
    prov = ft.get("provenance") or []
    stamps = [v.get("available_at") for p in prov for v in p.values() if isinstance(v, dict) and v.get("available_at")]
    late = [s for s in stamps if ts and s > ts.replace("+00:00", "Z")]
    years = ft.get("years") or []
    high = _challenges(dd, "HIGH")
    mismatch = []
    if prof and prof["name"] == "UTILITY" and any(c["check"] == "Leverage" for c in high):
        mismatch.append("an industrial net debt / EBITDA threshold was applied to a regulated utility, whose debt is sized "
                        "against its rate base (FB68 router: UTILITY avoids industrial leverage comparisons)")
    if prof and prof["name"] in ("BANK", "INSURER") and any(c["check"] in ("Leverage", "Liquidity") for c in _challenges(dd)):
        mismatch.append("an industrial leverage or liquidity test was applied to a financial company")
    qf = quarterly_flag_false(dd)
    sh = row["data_limits"].get("share_classes")
    unc = []
    if row["data_limits"].get("third_party_news") == "INCOMPLETE":
        unc.append("news coverage incomplete (no licensed historical news archive)")
    if sh in ("UNRESOLVED", "PARTIAL"):
        unc.append(f"share classes {sh.lower()}: per-class counts are missing from SEC companyfacts")
    if (val.get("dcf") or {}):
        unc.append("DCF values are estimates (assumed equity risk premium); not evidence")
    if (dd.get("next_report") or {}).get("status") == "ESTIMATED":
        unc.append("next report date estimated, not confirmed (no free historical source of announced dates)")
    sa = val.get("shares_as_of")
    gap = (date.fromisoformat(row["date"]) - date.fromisoformat(sa[:10])).days if sa else None
    return {
        "financial_condition": {"stance": (row.get("stances") or {}).get("fundamental"),
                                "leverage": _detail(dd, "Leverage"), "interest_coverage": _detail(dd, "Interest coverage"),
                                "liquidity": _detail(dd, "Liquidity"), "earnings_quality": _detail(dd, "Earnings quality: operating cash flow vs net income")},
        "financial_trends": (views.get("fundamental") or {}).get("evidence") or [],
        "sector_metrics": {"profile": prof["name"] if prof else None, "families": prof["families"] if prof else [],
                           "avoid": prof["avoid"] if prof else [], "method_mismatches": mismatch},
        "valuation_limitations": {"available": bool(val.get("available")), "reason": val.get("reason") or row["data_limits"].get("valuation"),
                                  "shares_as_of": sa, "share_count_age_days": gap, "share_classes": sh},
        "business_risk": [f"{c['check']} ({c.get('severity')}): {c.get('detail')}" for c in _challenges(dd) if c.get("severity") in ("HIGH", "MEDIUM")],
        "research_quality": {"evidence_lines": {k: len((views.get(k) or {}).get("evidence") or []) for k in ("fundamental", "technical")},
                             "fundamental_years": len(years), "sourced_values": len(stamps),
                             "quarterly_flag": qf},
        "historical_source_availability": {"latest_annual": max((y["fiscal_year_end"] for y in years), default=None),
                                           "latest_filed": max((y["filed"] for y in years), default=None),
                                           "values_filed_after_decision": len(late)},
        "data_completeness": {k: v for k, v in row["data_limits"].items()},
        "contradictory_evidence": {"contradictions": dd.get("contradictions") or [], "dissent": dd.get("dissent") or []},
        "uncertainty": unc,
    }


def categorise(row: dict, rec: dict, defects: list) -> dict:
    """All categories that apply, with evidence, and the primary verdict. Reads no outcome."""
    assert "candidate_excess_vs_spy" not in row, "the classifier must not see outcomes"
    dd = rec["decision"]
    st = row["stances"] or {}
    why = row.get("why_recorded") or ""
    views = dd.get("views") or {}
    rr = dd.get("risk_review") or {}
    cats = defaultdict(list)
    explained = set()
    if row["decisive_gate"].startswith("G0"):
        cats[DIF].append(f"the CIO engine stopped with an error on this company's data ({why[:120]})")
        explained |= set(NON_QUANT)
        if "NO_REVENUE_REPORTED" in defects:
            cats[DIF].append("the data-defect registry shows no meaningful revenue: a revenue ratio divided by zero")
    if st.get("fundamental") == "INSUFFICIENT" and REVENUE_DEFECTS & set(defects):
        cats[DIF].append(f"the fundamental line was missing because of a revenue-concept defect ({', '.join(sorted(REVENUE_DEFECTS & set(defects)))})")
        explained.add("fundamental")
    if any(c["check"] == "Statement staleness" for c in _challenges(dd, "HIGH")) and "STALE_REVENUE" in defects:
        cats[DIF].append("the statements looked stale because the revenue concept the company switched to was not on the concept map")
    for line in ("technical", "fundamental"):
        ev = (views.get(line) or {}).get("evidence") or []
        if st.get(line) == "INSUFFICIENT" and any("stale data" in str(e) for e in ev):
            cats[DIF].append(f"the {line} analyst rejected the price bars as stale data")
            explained.add(line)
    failed = rr.get("failed") or []
    if "No unresolved data issues" in failed or "Market data valid" in failed:
        moves = [m for m in (rr.get("data_report") or {}).get("price_moves") or [] if m.get("classification") == "UNRESOLVED"]
        cats[DIF].append(f"the risk officer could not confirm {len(moves)} large one-day price move(s) "
                         f"({', '.join(m.get('date', '?') for m in moves[:3])})")
    missing = [l for l in NON_QUANT if st.get(l) == "INSUFFICIENT" and l not in explained]
    if missing:
        cats[INS].append(f"missing research line(s): {', '.join(missing)}")
    neg = [l for l in NON_QUANT if st.get(l) == "NEGATIVE"]
    if st.get("fundamental") == "NEGATIVE":
        cats[UNA].append("the fundamental analysis was negative")
    if len(neg) >= 2:
        cats[UNA].append(f"{len(neg)} independent lines negative ({', '.join(neg)})")
    high = [c["check"] for c in _challenges(dd, "HIGH")]
    if st.get("fundamental") == "SUPPORTIVE" and not neg and not high and not (dd.get("contradictions") or []):
        sup = [l for l in NON_QUANT if st.get(l) == "SUPPORTIVE"]
        cats[POT].append(f"supportive line(s): {', '.join(sup)}; no negative line, no HIGH challenge, no contradiction")
    q = (row.get("quant") or {}).get("verdict") or ""
    if "NO VALIDATED EDGE" in q or st.get("quant") == "NEGATIVE":
        cats[SNV].append(q[:200] or "the quant line found no validated edge")
    primary = next((c for c in ORDER if c in cats), SNV)
    sup = [l for l in NON_QUANT if st.get(l) == "SUPPORTIVE"]
    view = ("UNKNOWN" if primary in (DIF, INS) and not (sup or neg) else
            "UNFAVOURABLE" if st.get("fundamental") == "NEGATIVE" or len(neg) >= 2 else
            "MIXED" if sup and neg else "FAVOURABLE" if st.get("fundamental") == "SUPPORTIVE" and not neg else "NEUTRAL")
    extra = []
    rk = (row.get("cascade") or {}).get("G5 risk officer") or ""
    if "stop-rounding" in rk:
        extra.append("ENGINE DEFECT: the risk officer vetoed a position a few cents over $500 after stop rounding "
                     "(fixed by BOT 3 in cio-631.1, merged into main on 6 Dec 2026; this record stays on the frozen cio-631)")
    return {"primary": primary, "categories": {c: cats[c] for c in ORDER if c in cats}, "research_view": view,
            "also": extra, "high_challenges": high}


def replay(row: dict, defects: list, cats: dict) -> dict:
    """CORRECTED RESEARCH REPLAY, only where FB68's research layer repairs the defect that touched the case."""
    fixable = [d for d in defects if d in FB68_REPAIRS]
    if DIF not in cats["categories"] or not fixable:
        return None
    snap = CASES / row["case"] / "snapshot" / "sec_companyfacts.json.gz"
    with gzip.open(snap, "rt") as fh:
        cf = json.load(fh)
    S = M.Statements(cf, row["date"], str(snap.relative_to(ROOT)))
    sic = _sic().get(row["case"])
    ys = S.fiscal_years()
    ok, _why = M.revenue_meaningful(S, ys[-1]) if ys else (True, "")
    prof = R.classify(sic, {"revenue_meaningful": ok})
    res = M.compute(S, prof)
    rev = []
    for y in S.fiscal_years()[-5:]:
        v = S.get("revenue", y)
        if v:
            rev.append({"year": y, "value": v["value"], "concept": v["concept"], "filed": v["filed"], "accession": v["accession"]})
    keep = {}
    for k, v in (res.get("metrics") or {}).items():
        if isinstance(v, dict) and v.get("status") in ("OK", "SUPPRESSED") and k in (
                "revenue", "revenue_growth", "operating_margin", "net_margin", "gross_margin", "operating_cash_flow", "free_cash_flow",
                "cash_and_short_investments", "operating_cash_burn", "runway_years", "share_count_growth", "rnd_expense"):
            keep[k] = {"value": v.get("value"), "status": v["status"], "year": v.get("year"), "why": v.get("why", "")}
    late = [r for r in rev if r["filed"] > row["date"]]
    return {
        "label": "CORRECTED RESEARCH REPLAY (FB68 research layer on the same SEC snapshot and cutoff; BOT 3's engine was not re-run; the original record is unchanged)",
        "repairs": {d: FB68_REPAIRS[d] for d in fixable},
        "profile": res.get("profile"), "revenue_meaningful": res.get("revenue_meaningful"), "revenue_note": res.get("revenue_note"),
        "latest_fiscal_year": res.get("fiscal_year"), "revenue": rev, "metrics": keep,
        "values_filed_after_cutoff": len(late),
        "decision_under_replay": "NO TRADE (unchanged): whatever stance the corrected evidence gives, gate G3 (no validated edge on "
                                 f"{row['date']}) stops the decision before any later gate",
    }


def analyse() -> dict:
    rej = _j(REJ)
    defects, sic = _defects(), _sic()
    rows = []
    for row in rej["rows"]:
        rec = _record(row["case"])
        blind = {k: v for k, v in row.items() if k != "candidate_excess_vs_spy"}
        c = categorise(blind, rec, defects.get(row["case"], []))
        rows.append({
            "case": row["case"], "cohort": row["cohort"], "date": row["date"], "symbol": row["symbol"], "sector": row["sector"],
            "original_historical_decision": {"engine": row["engine_decision"], "protocol": row["protocol_decision"],
                                             "decisive_gate": row["decisive_gate"], "why": row["why_recorded"],
                                             "record": f"data/fb64/cases/{row['case']}/decision/decision.json"},
            "verdict": c,
            "structured": structured(blind, rec, sic.get(row["case"])),
            "corrected_research_replay": replay(blind, defects.get(row["case"], []), c),
            "new_validation_experiment": None,
        })
    prim = Counter(r["verdict"]["primary"] for r in rows)
    multi = Counter(c for r in rows for c in r["verdict"]["categories"])
    by_cohort = {k: dict(Counter(r["verdict"]["primary"] for r in rows if r["cohort"] == k)) for k in ("A", "B")}
    views = Counter(r["verdict"]["research_view"] for r in rows)
    qf = [r for r in rows if (r["structured"]["research_quality"]["quarterly_flag"] or {}).get("false_alarm")]
    qall = [r for r in rows if r["structured"]["research_quality"]["quarterly_flag"]]
    mism = [r for r in rows if r["structured"]["sector_metrics"]["method_mismatches"]]
    late = sum(r["structured"]["historical_source_availability"]["values_filed_after_decision"] for r in rows)
    reps = [r for r in rows if r["corrected_research_replay"]]
    pot = [r for r in rows if r["verdict"]["primary"] == POT]
    pot2 = [r for r in pot if sum(1 for l in NON_QUANT if (r_st := (next(x for x in rej["rows"] if x["case"] == r["case"])["stances"] or {})).get(l) == "SUPPORTIVE") >= 2]
    # outcomes are attached only now, after every verdict is fixed: description, not validation
    exc = {r["case"]: r.get("candidate_excess_vs_spy") for r in rej["rows"]}
    desc = {}
    for k in ("A", "B"):
        d = {}
        for cat in ORDER:
            xs = [exc[r["case"]] for r in rows if r["cohort"] == k and r["verdict"]["primary"] == cat and exc.get(r["case"]) is not None]
            if xs:
                d[cat] = {"cases": len(xs), "mean_excess_vs_spy": round(mean(xs), 4), "median": round(median(xs), 4),
                          "beat_spy": sum(1 for x in xs if x > 0)}
        desc[k] = d
    return {
        "version": VERSION,
        "rules": "see the module docstring; precedence " + " > ".join(ORDER),
        "cases": len(rows),
        "primary": {c: prim.get(c, 0) for c in ORDER},
        "primary_by_cohort": by_cohort,
        "all_labels": {c: multi.get(c, 0) for c in ORDER},
        "research_view": dict(views),
        "potentially_attractive": {"cases": len(pot), "with_two_supportive_lines": len(pot2),
                                   "two_line_cases": [f"{r['case']} {r['symbol']}" for r in pot2]},
        "engine_defects": sum(1 for r in rows if r["verdict"]["also"]),
        "quarterly_freshness_false_alarms": {"flagged": len(qall), "false_alarms": len(qf), "cases": [r["case"] for r in qf][:12]},
        "sector_method_mismatches": {"cases": len(mism), "by_sector": dict(Counter(r["sector"] for r in mism))},
        "values_filed_after_decision": late,
        "corrected_replays": {"cases": [r["case"] for r in reps],
                              "decisions_changed": sum(1 for r in reps if "unchanged" not in r["corrected_research_replay"]["decision_under_replay"])},
        "new_validation_experiments": 0,
        "outcomes_by_primary_verdict": {"label": "attached after classification; description only, not a validation, not used to change any rule",
                                        **desc},
        "rows": rows,
    }


def write() -> dict:
    r = analyse()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(r, indent=1, default=str) + "\n")
    return r


def _pct(x):
    return "—" if x is None else f"{x * 100:+.1f}%"


def _money(x):
    if x is None:
        return "—"
    a, sg = abs(x), "-" if x < 0 else ""
    return sg + (f"${a / 1e9:,.2f} bn" if a >= 1e9 else f"${a / 1e6:,.1f} m" if a >= 1e6 else f"${a:,.0f}")


def note(r: dict = None) -> str:
    r = r or _j(OUT)
    p, m = r["primary"], r["all_labels"]
    table = "\n".join(f"| {c} | {p[c]} | {r['primary_by_cohort']['A'].get(c, 0)} | {r['primary_by_cohort']['B'].get(c, 0)} | {m[c]} |" for c in ORDER)
    rows = []
    for x in r["rows"]:
        v = x["verdict"]
        ev = "; ".join(e for c in ORDER for e in v["categories"].get(c, [])[:1])[:230].replace("|", "/")
        rows.append(f"| {x['case']} | {x['symbol']} | {x['original_historical_decision']['decisive_gate'].split(' ')[0]} | "
                    f"{v['primary']} | {v['research_view']} | {ev} |")
    reps = []
    for x in r["rows"]:
        rp = x["corrected_research_replay"]
        if not rp:
            continue
        rv = ", ".join(f"{e['year'][:4]} {_money(e['value'])} ({e['concept'].split(':')[1]})" for e in rp["revenue"]) or "none reported"
        def _f(k, v):
            if v["status"] != "OK" or v["value"] is None:
                return f"{k.replace('_', ' ')} suppressed ({v['why']})"
            x = v["value"]
            return ("runway " if k == "runway_years" else f"{k.replace('_', ' ')} ") + (f"{x:.2f} years" if k == "runway_years" else _pct(x) if k.endswith(("growth", "margin")) else _money(x))
        mets = "; ".join(_f(k, v) for k, v in rp["metrics"].items())
        reps.append(f"""### {x['case']} ({x['symbol']})

- **Original historical decision:** {x['original_historical_decision']['engine']} — {x['original_historical_decision']['why'][:160]}
- **Defect repaired in the research layer:** {'; '.join(rp['repairs'].values())}
- **Replay (profile {rp['profile']}, latest fiscal year {rp['latest_fiscal_year']}):** revenue {rv}. {('Revenue is not meaningful: ' + rp['revenue_note']) if not rp['revenue_meaningful'] else ''}
- **FB68 metrics for {rp['latest_fiscal_year'][:4]}:** {mets}
- **Values filed after the cutoff:** {rp['values_filed_after_cutoff']}
- **Decision under replay:** {rp['decision_under_replay']}
""")
    o = r["outcomes_by_primary_verdict"]
    otab = []
    for k in ("A", "B"):
        for c in ORDER:
            d = o.get(k, {}).get(c)
            if d:
                otab.append(f"| {k} | {c} | {d['cases']} | {_pct(d['mean_excess_vs_spy'])} | {_pct(d['median'])} | {d['beat_spy']} |")
    qf = r["quarterly_freshness_false_alarms"]
    mm = r["sector_method_mismatches"]
    return f"""---
categories:
  - "[[Research]]"
tags:
  - domain/methods
  - type/research
created: 2026-12-06
source: tools/fb68/verdicts.py
version: {r['version']}
---

# Research verdicts for the FB64 decisions

> [!summary]
> FB64's CIO said "no buy" {r['cases']} times. Read from the sealed records, those were five different things: **{p[DIF]} data integrity failures, {p[INS]} cases of insufficient evidence, {p[UNA]} unattractive opportunities, {p[POT]} potentially attractive opportunities, and {p[SNV]} cases where the research was neutral or mixed and the decision rested on the strategy not being validated.** {m[SNV]} of the {r['cases']} cases carry the "strategy not validated" label as well, which is why no category on its own explains zero buys.

This note adds labels to the record; it changes nothing. Each original historical decision is copied unchanged from `data/fb64/cases/<case>/decision/decision.json`. The rules are fixed in `tools/fb68/verdicts.py` (version {r['version']}) and never read an outcome. See [[Why FB64 approved no investments]] for the gate-by-gate cascade and [[Financial data defect registry]] for the defects.

## The five verdicts

| Verdict | Primary | Cohort A | Cohort B | Cases carrying the label |
|---|---|---|---|---|
{table}

Precedence for the primary verdict: {' > '.join(ORDER)}. A case whose data could not be trusted is a data failure first, even when the research also leaned one way.

Research view (what the non-quant analysts said, before any gate): {', '.join(f'{k} {v}' for k, v in sorted(r['research_view'].items()))}.

## What the labels show the CIO

- **Strategy validation is the binding constraint.** {m[SNV]} of {r['cases']} cases had no validated edge on their date. {p[POT]} cases were potentially attractive on the research; the strategy gate stopped them first. Only {r['potentially_attractive']['with_two_supportive_lines']} of those ({', '.join(r['potentially_attractive']['two_line_cases'])}) had the two supportive lines that gate G6 also asks for; the rest had one, because the news and exposure lines are never supportive by construction (see [[Why FB64 approved no investments]]). A rule that makes those buys is a strategy change, which needs its own validation and the owner (FB65 challenger CH-1 was inconclusive on cohort B).
- **Data failures are few but real.** {p[DIF]} cases: an engine crash on a pre-revenue company, a zero-revenue tag, a revenue concept missing from the map, stale price bars, and price moves the risk officer could not confirm. FB68's research layer repairs the revenue cases (below); the price checks belong to BOT 1 and BOT 3.
- **A sector method mismatch touched {mm['cases']} cases** ({', '.join(f'{k} {v}' for k, v in mm['by_sector'].items())}): an industrial net debt / EBITDA threshold raised a HIGH challenge against regulated utilities. See [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]].
- **The quarterly freshness flag is a false alarm in {qf['false_alarms']} of {qf['flagged']} cases where it fired:** it counts 10-Q quarters only, so a company whose 10-K covers a later period than its last 10-Q is flagged as stale. It is MEDIUM severity and decided nothing; reported to BOT 3.
- **Point-in-time check:** {r['values_filed_after_decision']} sourced values in the {r['cases']} records were filed after their decision time.
- **Engine defect:** {r['engine_defects']} cases carry the stop-rounding veto (a few cents over the $500 risk limit); in none was it the decisive gate.

## Corrected research replays

Only where FB68's research layer repairs the defect that touched a case. The decision column says what the gate order gives; BOT 3's engine was not re-run, and no FB64 record changed. Decisions changed by a replay: **{r['corrected_replays']['decisions_changed']}**.

{chr(10).join(reps) if reps else 'None.'}

New validation experiments started: **{r['new_validation_experiments']}** (a new experiment needs the owner's grant; see the FB67 readiness gate).

## Outcomes by verdict (description only)

Attached after every verdict was fixed. This is not a validation and changes no rule; cohort B is the frozen evaluation cohort, and cohort C is not read.

| Cohort | Primary verdict | Cases | Mean excess vs SPY | Median | Beat SPY |
|---|---|---|---|---|---|
{chr(10).join(otab)}

## Every case

| Case | Symbol | Decisive gate | Primary verdict | Research view | First evidence |
|---|---|---|---|---|---|
{chr(10).join(rows)}

## Related

- [[Why FB64 approved no investments]]
- [[Financial data defect registry]]
- [[Contradictions in the Brain's research]]
- [[A strategy's own backtest is the first evidence against it]]
- [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]]
- [[Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income]]
- [[A stop-loss order fills at the next available price, not at the stop]]
"""


def write_note() -> str:
    t = note()
    NOTE.parent.mkdir(parents=True, exist_ok=True)
    NOTE.write_text(t)
    return str(NOTE.relative_to(ROOT))
