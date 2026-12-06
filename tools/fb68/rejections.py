"""
Why FB64 approved no buy (FB68 Part 2): an explainable rejection analysis read from the sealed decision records.

Nothing here re-decides a case. The CIO engine (tools/fb46/cio.decide, used by cio-631) applies its gates in a fixed order:

  G1 missing evidence      fundamental or technical stance INSUFFICIENT          -> INSUFFICIENT EVIDENCE
  G2 two negative lines    two or more non-quant stances NEGATIVE                -> REJECTED (protocol: NO TRADE)
  G3 track record          the quant line has no validated edge                  -> NO TRADE
  G4 contradictions        fundamental vs technical (or news vs technical) clash -> ADDITIONAL EVIDENCE REQUIRED
  G5 risk officer          the FB46 risk officer rejects the candidate order     -> NO TRADE
  G6 independent support   fewer than two supportive non-quant lines             -> ADDITIONAL EVIDENCE REQUIRED
  G7 challenges            an open HIGH-severity research challenge              -> ADDITIONAL EVIDENCE REQUIRED (tools/fb631/strategy)

The decisive gate is the first one that fired (it is in the record's `why`). The cascade reads the record's own stances,
contradictions, risk review and challenges to say what each LATER gate would have said had the earlier ones passed. That
is a reading of evidence already sealed, labelled as such; it is not a corrected replay and changes no decision.

Cohort B's outcomes are known. They are used only in the last section (were the attractive cases visible to the research?),
which is marked outcome-informed and is diagnosis, never validation. Cohort C has no case and is not read.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "data" / "fb64" / "cases"
OUT = ROOT / "state" / "fb68" / "rejections.json"
SECTOR = {"XLK": "Information Technology", "XLV": "Health Care", "XLE": "Energy", "XLI": "Industrials", "XLY": "Consumer Discretionary",
          "XLP": "Consumer Staples", "XLU": "Utilities", "XLB": "Materials", "XLC": "Communication Services"}
COSTLY = 0.10


def _j(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def decisive(dec: dict) -> tuple:
    d = dec["decision"]
    f, why = d.get("final_engine_decision"), str(d.get("why") or "")
    if f == "ERROR":
        return "G0 engine error", why
    if f == "INSUFFICIENT EVIDENCE":
        return "G1 missing evidence", why
    if f == "REJECTED":
        return "G2 two negative lines", why
    if f == "NO TRADE" and "quant" in why:
        return "G3 track record not validated", why
    if f == "NO TRADE" and "CRO" in why:
        return "G5 risk officer", why
    if f == "ADDITIONAL EVIDENCE REQUIRED" and "contradiction" in why:
        return "G4 contradictions", why
    if f == "ADDITIONAL EVIDENCE REQUIRED":
        return ("G7 challenges" if d.get("challenge_veto") else "G6 independent support"), why
    return "OTHER", why


def risk_kind(rr: dict):
    if not rr or str(rr.get("decision", "")).startswith("APPROVE"):
        return None
    failed = [c for c in rr.get("checks", []) if c.get("result") == "FAIL"]
    if failed and all(c["check"] == "Position size within limits" for c in failed):
        return "position size (risk a few cents over $500 after rounding: the stop-rounding defect)"
    if any(c["check"] in ("Market data valid", "No unresolved data issues") for c in failed):
        return "data quality (a large one-day move the price check could not confirm)"
    return "other: " + ", ".join(c["check"] for c in failed)


def cascade(dec: dict) -> dict:
    """What each gate says, read from the sealed record, as if every earlier gate had passed."""
    d = dec["decision"]
    st = d.get("stances") or {}
    non_q = {k: v for k, v in st.items() if k != "quant"}
    out = {
        "G1 missing evidence": [k for k in ("fundamental", "technical") if st.get(k) == "INSUFFICIENT"],
        "G2 two negative lines": [k for k, v in non_q.items() if v == "NEGATIVE"],
        "G3 track record": ((d.get("views") or {}).get("quant") or {}).get("verdict"),
        "G4 contradictions": [c.get("between") for c in d.get("contradictions") or []],
        "G5 risk officer": risk_kind(d.get("risk_review") or {}),
        "G6 supportive lines": [k for k, v in non_q.items() if v == "SUPPORTIVE"],
        "G7 HIGH challenges": [c["check"] for c in d.get("challenges") or [] if c.get("result") == "FLAG" and c.get("severity") == "HIGH"],
    }
    blocks = []
    if out["G1 missing evidence"]:
        blocks.append("G1")
    if len(out["G2 two negative lines"]) >= 2:
        blocks.append("G2")
    if not ((d.get("views") or {}).get("quant") or {}).get("validated_edge"):
        blocks.append("G3")
    if out["G4 contradictions"]:
        blocks.append("G4")
    if out["G5 risk officer"]:
        blocks.append("G5")
    if len(out["G6 supportive lines"]) < 2:
        blocks.append("G6")
    if out["G7 HIGH challenges"]:
        blocks.append("G7")
    out["gates_that_block"] = blocks
    rest = [b for b in blocks if b != "G3"]
    out["without_the_track_record_gate"] = ("would pass every other gate (a research candidate the track-record rule alone stopped)" if not rest
                                            else "still blocked by " + ", ".join(rest))
    return out


def analyse() -> dict:
    rows = []
    for c in sorted(p for p in CASES.iterdir() if p.is_dir() and (p / "decision" / "decision.json").exists()):
        if c.name.startswith("FB64-C-"):
            raise SystemExit("cohort C must not exist, let alone be read")
        dec = _j(c / "decision" / "decision.json")
        d = dec["decision"]
        gate, why = decisive(dec)
        sim = _j(c / "results" / "simulation.json") or {}
        o = sim.get("counterfactual_candidate_order") or {}
        snap = c / "snapshot"
        news = (_j(snap / "news_archive.json") or {}).get("coverage") or {}
        sr = _j(c / "results" / "shares_recheck.json") or {}
        ft = (d.get("fundamental_table") or {}).get("years") or []
        stale = bool(ft) and (int(dec["decision_timestamp"][:4]) * 12 + int(dec["decision_timestamp"][5:7])
                              - int(ft[-1]["fiscal_year_end"][:4]) * 12 - int(ft[-1]["fiscal_year_end"][5:7])) > 15
        q = (d.get("views") or {}).get("quant") or {}
        rows.append({
            "case": c.name, "cohort": c.name.split("-")[1], "date": dec["decision_timestamp"][:10], "sector": SECTOR.get(c.name.split("-")[-1]),
            "symbol": dec["company"]["symbol"], "engine_decision": d.get("final_engine_decision"), "protocol_decision": dec.get("protocol_decision"),
            "decisive_gate": gate, "why_recorded": why, "stances": d.get("stances"), "cascade": cascade(dec) if gate != "G0 engine error" else None,
            "quant": {"formation_months": q.get("formation_months") or _months(q.get("verdict")), "verdict": str(q.get("verdict"))[:400]},
            "data_limits": {
                "third_party_news": news.get("label"),
                "valuation": "available" if (d.get("valuation") or {}).get("available") else (d.get("valuation") or {}).get("why", "not computed"),
                "share_classes": sr.get("status"),
                "stale_statements": stale,
                "latest_fiscal_year": ft[-1]["fiscal_year_end"] if ft else None,
            },
            "candidate_excess_vs_spy": o.get("excess"),
        })
    return summarise(rows)


def _months(v):
    import re
    m = re.search(r"(\d+) formation months", str(v or ""))
    return int(m.group(1)) if m else None


def summarise(rows: list) -> dict:
    ok = [r for r in rows if r["cascade"]]
    res = {"version": "fb68-rejections-1", "cases": len(rows), "by_cohort": dict(Counter(r["cohort"] for r in rows)),
           "decisive_gate": dict(Counter(r["decisive_gate"] for r in rows)),
           "decisive_gate_by_cohort": {co: dict(Counter(r["decisive_gate"] for r in rows if r["cohort"] == co)) for co in ("A", "B")},
           "gates_that_would_block": dict(Counter(g for r in ok for g in r["cascade"]["gates_that_block"])),
           "without_the_track_record_gate": dict(Counter("passes every other gate" if r["cascade"]["without_the_track_record_gate"].startswith("would pass")
                                                         else "still blocked" for r in ok)),
           "second_blockers": dict(Counter(g for r in ok for g in r["cascade"]["gates_that_block"] if g != "G3")),
           "risk_officer": dict(Counter(r["cascade"]["G5 risk officer"] for r in ok if r["cascade"]["G5 risk officer"])),
           "supportive_lines": dict(Counter(len(r["cascade"]["G6 supportive lines"]) for r in ok)),
           "stance_counts": {k: dict(Counter((r["stances"] or {}).get(k) for r in ok)) for k in ("fundamental", "technical", "news", "quant", "exposure")},
           "track_record_by_date": {d: sorted({str(r["quant"]["verdict"]) for r in rows if r["date"] == d}) for d in sorted({r["date"] for r in rows})},
           "data_limits": {"third_party_news": dict(Counter(r["data_limits"]["third_party_news"] for r in rows)),
                           "valuation": dict(Counter(r["data_limits"]["valuation"] for r in rows)),
                           "share_classes": dict(Counter(r["data_limits"]["share_classes"] for r in rows)),
                           "stale_statements": [r["case"] for r in rows if r["data_limits"]["stale_statements"]]},
           "high_challenges_by_sector": {}, "rows": rows}
    hc = defaultdict(Counter)
    for r in ok:
        for ch in r["cascade"]["G7 HIGH challenges"]:
            hc[r["sector"]][ch] += 1
    res["high_challenges_by_sector"] = {k: dict(v) for k, v in sorted(hc.items())}
    fs = defaultdict(Counter)
    for r in ok:
        fs[r["sector"]][(r["stances"] or {}).get("fundamental")] += 1
    res["fundamental_stance_by_sector"] = {k: dict(v) for k, v in sorted(fs.items())}
    # outcome-informed diagnosis (cohort B outcomes are known; used to diagnose, never to validate or tune)
    costly = [r for r in ok if r["cohort"] == "B" and (r["candidate_excess_vs_spy"] or 0) > COSTLY]
    res["outcome_informed_B"] = {
        "label": "diagnosis with known outcomes: not a validation, not used to change any rule",
        "cases_beating_spy_by_10_points": len(costly),
        "of_which_pass_every_gate_but_the_track_record": sum(r["cascade"]["without_the_track_record_gate"].startswith("would pass") for r in costly),
        "their_supportive_lines": dict(Counter(len(r["cascade"]["G6 supportive lines"]) for r in costly)),
        "their_fundamental_stance": dict(Counter((r["stances"] or {}).get("fundamental") for r in costly)),
        "their_technical_stance": dict(Counter((r["stances"] or {}).get("technical") for r in costly)),
        "cases": [{"case": r["case"], "symbol": r["symbol"], "excess": round(r["candidate_excess_vs_spy"], 4), "stances": r["stances"],
                   "without_track_record_gate": r["cascade"]["without_the_track_record_gate"]} for r in costly],
    }
    passers = [r for r in ok if r["cascade"]["without_the_track_record_gate"].startswith("would pass")]
    res["research_candidates_stopped_only_by_the_track_record"] = [
        {"case": r["case"], "symbol": r["symbol"], "cohort": r["cohort"], "stances": r["stances"],
         "outcome_excess_vs_spy": (round(r["candidate_excess_vs_spy"], 4) if r["candidate_excess_vs_spy"] is not None else None)} for r in passers]
    return res


def write() -> dict:
    r = analyse()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(r, indent=1, default=str) + "\n")
    return r


NOTE = ROOT / "Research" / "Investigations" / "Why FB64 approved no investments.md"


def note(r: dict = None) -> str:
    r = r or json.loads(OUT.read_text())
    dg, ok = r["decisive_gate"], r["cases"] - r["decisive_gate"].get("G0 engine error", 0)
    tr = r["track_record_by_date"]
    neg_dates = {d: v[0] for d, v in tr.items() if v and "mean excess" in v[0]}
    oi = r["outcome_informed_B"]
    sl = r["supportive_lines"]
    st = r["stance_counts"]
    util = r["high_challenges_by_sector"].get("Utilities", {}).get("Leverage", 0)
    lev_other = sum(v.get("Leverage", 0) for k, v in r["high_challenges_by_sector"].items() if k != "Utilities")
    n_util = sum(1 for x in r["rows"] if x["sector"] == "Utilities")
    rows = "\n".join(f"| {d} | {v[0][:260].replace('|', '/')} |" for d, v in tr.items() if v and v[0] != "None")
    passers = r["research_candidates_stopped_only_by_the_track_record"]
    L = f"""---
categories:
  - "[[Research]]"
type: investigation
generated: tools/fb68/rejections.py
updated: {r.get('made', '')[:10] or '2026-12-06'}
tags:
  - domain/methods
  - type/research
sources:
  - data/fb64/cases/*/decision/decision.json (sealed decision records)
  - state/fb68/rejections.json
---

# Why FB64 approved no investments

> [!info] Read from the 79 sealed FB64 decision records (16 development, 63 frozen evaluation). No decision was re-made. The gate
> cascade below reads each record's own stances, contradictions, risk review and challenges; it is not a corrected replay. Cohort C
> has no case and was not read. Generated by `python -m tools.fb68 rejections`.

## The decisive gate

The CIO engine checks its gates in a fixed order (`tools/fb46/cio.decide`, then the challenge check in `tools/fb631/strategy`), and the
first one that fires decides. Across the 79 cases:

| Decisive gate | Cases |
|---|---|
""" + "\n".join(f"| {k} | {v} |" for k, v in sorted(dg.items(), key=lambda kv: -kv[1])) + f"""

So the track-record rule decided {dg.get('G3 track record not validated', 0)} of {r['cases']} cases. That rule asks for the exact strategy's backtest
trades closed before the decision day: at least 24 formation months, a positive mean excess return over SPY, t of at least 2, and a
positive mean in both halves. What the record said on each decision day:

| Decision day | Track record (verdict as sealed) |
|---|---|
{rows}

Before mid-2019 the record was simply too short (0, 5 and 21 months). From June 2019 on it was long enough, and it was negative on
every date: the CIO's own approach, tested the way it would trade, trailed SPY by between {-max(float(v.split('mean excess over SPY ')[1].split('%')[0]) for v in neg_dates.values()):.2f}% and
{-min(float(v.split('mean excess over SPY ')[1].split('%')[0]) for v in neg_dates.values()):.2f}% per trade on average, the first half of each record positive and the second half sharply negative.
Refusing to trade an approach whose own history loses money is the rule doing its job.

## What the other gates would have said

Reading the same records gate by gate, as if every earlier gate had passed ({ok} cases; the engine-error case has no stances):

- **{r['without_the_track_record_gate'].get('still blocked', 0)} of {ok}** would still have been stopped by another gate; **{r['without_the_track_record_gate'].get('passes every other gate', 0)}** pass every other gate.
- The most common second blocker is independent support (G6): {r['second_blockers'].get('G6', 0)} cases have fewer than two supportive lines
  (0 lines: {sl.get('0', 0)}, 1 line: {sl.get('1', 0)}, 2 lines: {sl.get('2', 0)}).
- Open HIGH challenges (G7): {r['second_blockers'].get('G7', 0)}; contradictions (G4): {r['second_blockers'].get('G4', 0)}; risk-officer vetoes (G5): {r['second_blockers'].get('G5', 0)}
  ({'; '.join(f'{v} {k}' for k, v in r['risk_officer'].items())}); two negative lines (G2): {r['second_blockers'].get('G2', 0)}.

The cases that pass every gate except the track record: """ + ", ".join(f"{p['symbol']} ({p['case']})" for p in passers) + f""".
Outcome-informed, for diagnosis only: {sum(1 for p in passers if (p['outcome_excess_vs_spy'] or 0) < 0)} of these {len(passers)} trailed SPY over the next year.

## Diagnosis (the six questions)

**A. Correctly refusing unsupported investments: yes, for most cases.** The approach's own backtest was negative wherever it was long
enough to judge, and {r['without_the_track_record_gate'].get('still blocked', 0)} of {ok} cases fail at least one other gate too.

**B. Rejecting because information is missing: yes, structurally.** The third-party newswire archive starts in May 2026, so every
historical case has news coverage INCOMPLETE ({r['data_limits']['third_party_news'].get('INCOMPLETE', 0)} of {r['cases']}); the news line was never SUPPORTIVE
(news stances: {', '.join(f'{v} {k}' for k, v in st['news'].items())}). Valuation could not be computed in {r['data_limits']['valuation'].get('no shares outstanding or no annual report', 0)} cases
(no share count), share classes were unresolved or partial in {r['data_limits']['share_classes'].get('UNRESOLVED', 0) + r['data_limits']['share_classes'].get('PARTIAL', 0)},
and {dg.get('G1 missing evidence', 0)} decisions were INSUFFICIENT EVIDENCE.

**C. Rules stricter in history than they read: yes, two.** (1) The track-record bar cannot pass before a strategy has 24 months of closed
trades: every case dated 2017-03-31, 2017-09-29 and 2018-12-31 ({sum(1 for x in r['rows'] if x['date'] in ('2017-03-31', '2017-09-29', '2018-12-31'))} cases) was refused for lack
of history, not for bad history. (2) "Two independent supportive lines" counts fundamental, technical, news and exposure, but news cannot
be supportive without a news archive and exposure was NEUTRAL in all {st['exposure'].get('NEUTRAL', 0)} cases, so in practice the rule asks for
fundamental AND technical both SUPPORTIVE: {sl.get('2', 0)} of {ok} cases. Neither rule is shown to be wrong; their effective strictness was
never measured before this analysis.

**D. Implementation defects: present, decisive once.** The Insmed zero-revenue crash decided 1 case. The others never decided a case
because the track-record gate came first: the stop-rounding defect ({r['risk_officer'].get('position size (risk a few cents over $500 after rounding: the stop-rounding defect)', 0)} risk vetoes), the price check
that cannot confirm real large moves ({r['risk_officer'].get('data quality (a large one-day move the price check could not confirm)', 0)}), and the HCA statements frozen at 2014 ({len(r['data_limits']['stale_statements'])}).

**E. Sector-inappropriate methods: yes.** The fundamental stance is revenue growth and net margin for every company. The leverage
challenge was HIGH on {util} of {n_util} utility cases and on {lev_other} of the {r['cases'] - n_util} others: a regulated utility's debt is
judged like a growth company's. Financials and Real Estate were excluded from the test entirely because the engine has no bank or REIT
metrics. See [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] and
[[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]].

**F. Unable to recognise attractive investments: the research lines did not see them.** Outcome-informed (cohort B outcomes are known;
this is diagnosis, not validation): {oi['cases_beating_spy_by_10_points']} cases beat SPY by more than 10 points over the year;
{oi['of_which_pass_every_gate_but_the_track_record']} of them would have passed the other gates, {oi['their_supportive_lines'].get('0', 0)} had no supportive line at all, and the fundamental
stance was NEGATIVE for {oi['their_fundamental_stance'].get('NEGATIVE', 0)}. Whether any of them was recognisable at the time is not answered here.

## What this does not change

No decision, outcome or frozen record was changed (the FB64 manifest check in `state/fb68/fb64_frozen_manifest.json` proves it). Nothing
here relaxes the track-record rule; a revised rule would need its own pre-registered test on data it was not developed on.

Related: [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[00 - Financial Brain 68.0 Vault Intelligence Command Center]] ·
[[A revenue concept the shared map does not know makes the latest year look years old]] · [[A one-job pipeline must still commit each seal on its own]]
"""
    return L


def write_note() -> str:
    NOTE.parent.mkdir(parents=True, exist_ok=True)
    NOTE.write_text(note())
    return str(NOTE.relative_to(ROOT))
