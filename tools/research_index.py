"""One list of every research idea, one trial count, and what the registries say about each other. Read-only.

Each research tool keeps its own registry and counts its own trials, so no one number says how many things have been
tried, which every deflated Sharpe ratio needs. This file reads them all and writes state/research_index.json (on
demand, not committed): every entry with a family, a status in one vocabulary, its trials, and for a rejected entry the
source's own reason and where its evidence is; a hash-chain check per source; contradictions between registries, listed
and never resolved here; the scored candidates with the bar they were measured against; the paper policy in force.

  python -m tools.research_index                 write the index, print the counts and the integrity of every source
  python -m tools.research_index check "idea"    exit 1 and print the earlier twins if a close one exists, else exit 0
  python -m tools.research_index measure         what the check catches and misses on the known repeats

SOURCES AND COUNTING RULES (the text of RULES below is the same, per source, and goes into the index)

A trial is one configuration, track or statistical test that was run against data and gave a result. A trial held by
two registries is counted in one of them: the other entry keeps its own figure in `trials_stated` (the N for its own
deflated Sharpe) and names the holder in `counted_in`. `trials.by_unit` separates simulated bots from everything else.

COUNTING DECISIONS, from two independent recounts of 8 Dec 2026 (A: 188 entries / 61,991 trials; B: 192 / 56,719)
against the first index (184 / 287). Where both agreed against the index, the index changed:

 1. ledger: the `variants` field is the trial count (bot/ledger.py record(): "how many versions of the idea were tried
    ... for the luck haircut"); the first index counted 1 per idea. Both recounts.
 2. ledger H-007 adds 0: "22 breakouts checked 24 Nov, 0 taken" is not a test result. Both recounts.
 3. ledger H-025..H-031 are species inside the evolution run that H-023 covers, and H-036's 25,966 habit bots are the
    same day-trade bots as H-032/H-034/H-035. Both recounts removed these overlaps; here they are counted in the
    `evolution` and `daytrade` sources, which hold every run (the ledger holds one seed of each).
 4. ledger H-001..H-005: A counted them beside H-006's 54 variants, B inside them. Checked: state/orb_research.json row
    0 "1.5x range (live)" has H-001's figures (-0.022R), row 17 "SPY and QQQ break the same way" +0.065R is H-002's
    "+0.065R with hindsight", rows 39-40 are H-005's DIA and IWM. B is right: all six are counted in `orb` (54 rows).
 5. ledger text-named versions (no `variants` field): both read H-009 as 3, H-010 as 3, H-018 as 3. H-019: A 3, B 2.
    The record gives a base threshold and "thresholds 0.5pt/12m" with two gains ("+0.05-0.06 pt"): 3. H-002 (A 1, B 2)
    no longer matters (decision 4). See LEDGER_TEXT_VARIANTS.
 6. ledger H-008 (CORE) is one of the 36 rows of state/backtest_results.json `grid` (top_k 3, lookbacks 3/6/12, the
    live vol cap; the same CAGR to 15 digits): counted in `coregrid`. Both recounts list the grid as unread.
 7. ledger H-040..H-042 are FB40's factor tracks F1-F3 (B subtracted 3 from its total): counted in `fb40`.
    H-039's 192 pair x variant cells stay in the ledger; FB40-SA's 3 walk-forward tracks over them stay in `fb40`.
 8. fb40: each competition's n_trials is a running total for its bot (tools/fb40_statarb.py: previous + 3;
    tools/fb40_factors.py: previous + 3; tools/fb40_daytrade.py: + N_PRIOR 11), so their sum (178) counts tracks up to
    three times. Both recounts. Counted here: the distinct scored tracks in each record's table, a name scored before
    for the same bot adding nothing. A kept the day trader's 11 prior tracks (72), B did not (61). Checked: N_PRIOR is
    "the 3 Dec family ranking's tracks", which is the day-trade ecosystem, now its own source. B's 61.
 9. fb40 also holds FB39 records the first index ignored (both recounts): the kernel search (`searched`: 5,242), four
    challenger evaluations (one trial each, except the search's own pick, already inside the 5,242), a walk-forward
    over 6 ORB pair variants, a stability test, a risk review and three prospective criteria (entries, no new trial).
10. fb46: the spec's own `trials` (4: N chosen from {6, 8, 10, 12}), once, though the result was appended 7 times. Both.
11. titan: the primary tests that have a result (P1 and P2 of each protocol: 4). Both.
12. fb70: a REJECTED status is data triage (every one has `evidence: []`), not a test: 0. The 25 Holm-adjusted
    (test, target, lag) rows of the cross-market tests are the trials, counted once though recorded 4 times. Both.
    Entries: A made the cross-market tests 1 entry, B 8. The protocol registers X1-X8 with a question each: 8.
13. fb71: 24 = T1-T9 without T6 ("DESCRIPTIVE ONLY") + X1-X9 + the 7 measurable links of C1 and C2. The 15 FB72R
    records are audits of another registry (family `system`): 0. A result re-run after a correction counts once. Both.
14. fb64: A 1, B 0. Checked tools/fb64/report.py: H-FB64-1 returns INCONCLUSIVE before the permutation test runs
    (groups of 4 and 59, minimum 5) and the report has no p_value. B's 0. The three experiments replay decisions and
    report no strategy return. H-FB64-1 is listed as an entry (from state/fb64/report.json) and counts when it has run.
15. Added sources, each named by both recounts: `fb691` (4 data variants x F1-F3 = 12 evaluations; only v2 reached
    fb40, where the re-run adds 0), `evolution` (3 runs), `daytrade` (2 seeds), `orb` (54 rows), `coregrid` (36).
16. Not added, with the reason: state/learn/holdout.jsonl (15 looks at sealed windows: neither ideas nor trials);
    state/learn/opportunities.jsonl and technical_signals.jsonl replays and state/new_edges.json (already ledger
    H-043..H-046 and H-020..H-022); notes 09 and 18 (prose: A reads 28 versions there against the ledger's 19, so the
    ledger undercounts by about 9); FB72 (its registry is not in this checkout: reported in `known_gaps`).
17. Overlaps between registries that are different units are NOT subtracted: walk-forward tracks built from
    ecosystem bots (fb40 and evolution/daytrade), the kernel search and the ecosystem bots over the same kernels.

FAMILIES: long-term (rules held overnight or longer: the long-term bot's candidates, swing setups, stock factors),
day-trading (intraday rules, flat by the close), company-research (single-company ideas and decision replays),
mechanism (tests of an economic relationship, not of a trading rule), system (audits of the research machinery).

HONESTY: `passed` only mirrors a source registry (a competition with an eligible track, a lab PROMOTE, an evaluation
RECOMMEND). `adopted` is the ledger's `alive`, which only the owner sets. `supported` is a mechanism or audit verdict,
not the evidence bar. Nothing here changes a registry.

DUPLICATE GUARD, measured 8 Dec 2026 (`python -m tools.research_index measure`, on KNOWN_REPEATS: 27 pairs the
registries themselves document as the same subject): 18 of 27 caught, 9 missed. Missed: H-030, H-031 -> FB40-LT and
H-020, H-022 -> FB40-DT (a competition's long title dilutes the two or three shared words; "ripvanwinkle" and
"taxloss" are written as one word there); H-006 -> RR-orb-pair@v1 (no shared word); H-008 -> PC-core@v1,
D70-0025 and D70-0028 -> H71-0005 (pushed out of the five printed by nearer look-alikes); LAB-46-001 -> H-010 (one
shared word). It also over-warns: it fires for 197 of the 212 indexed titles with the entry itself excluded, and for
1 of 6 unrelated phrases tried by hand ("Weather in New York and next-day stock returns"). It compares words, not
meaning: a twin is a reason to read the earlier record, never a verdict.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
OUT = "state/research_index.json"
FAMILIES = ("long-term", "day-trading", "company-research", "mechanism", "system")
SOURCES = {"ledger": "state/hypotheses.json", "fb40": "state/learn/challengers.jsonl", "fb46": "state/fb46/lab_registry.jsonl",
           "titan": "state/titan/experiments.jsonl", "fb70": "state/fb70/registry.jsonl", "fb71": "state/fb71/registry.jsonl",
           "fb64": "state/fb64/registry.jsonl", "fb691": "state/fb691/registry.jsonl", "evolution": "state/evolution_robustness.json",
           "daytrade": "state/daytrade_ecosystem.json", "orb": "state/orb_research.json", "coregrid": "state/backtest_results.json"}
LABELS = {"ledger": "hypothesis ledger", "fb40": "FB39 challengers and FB40 competitions", "fb46": "FB46 strategy lab",
          "titan": "Titan experiment lab", "fb70": "FB70 discovery registry", "fb71": "FB71 hypotheses and mechanism tests",
          "fb64": "FB64 decision experiments", "fb691": "FB69.1 repaired-data evaluation", "evolution": "long-term evolution ecosystem",
          "daytrade": "day-trade ecosystem", "orb": "ORB research grid", "coregrid": "CORE parameter grid"}
FB64_REPORT, FB691_EVAL, POLICY, FB72 = "state/fb64/report.json", "state/fb691/evaluation.json", "state/strategy_config.json", "state/fb72/registry.jsonl"
RULES = {
    "ledger": "the entry's `variants` field; without it the versions its own text names (LEDGER_TEXT_VARIANTS) or 1; 0 when no test "
              "gave a result (LEDGER_NOT_RUN) and 0 when another source holds the same trials (LEDGER_COUNTED_IN)",
    "fb40": "competition_result: each distinct scored track once (not current, baseline or reference rows; a name already scored for "
            "that bot adds 0), never the running n_trials; search_regression: `searched`; evaluation: 1, or 0 for the search's own pick; "
            "walk_forward, stability, risk_review and prospective_criteria: 0",
    "fb46": "the pre-registration's own `trials`, once per experiment that has a result, however often the result was appended",
    "titan": "one per primary test that has a result (the keys of `results`); a protocol without a result adds 0",
    "fb70": "one per (test, target, lag) row of the latest cross-market result; ideas and REJECTED statuses (data triage) add 0",
    "fb71": "one per registered test with a measured verdict: 0 for DESCRIPTIVE ONLY, for a NOT MEASURABLE link and for FB72R audits; "
            "a causal chain counts its measurable links; a re-run after a correction counts once; hypotheses add 0",
    "fb64": "0 for a decision replay (no strategy return); H-FB64-1 from state/fb64/report.json counts 1 only when it has a p_value",
    "fb691": "data variants x factor tracks of state/fb691/evaluation.json (rows whose `eligible` is true or false)",
    "evolution": "the simulated bots of each run (`trials`), every seed and the 100,000-bot run",
    "daytrade": "the simulated bots of each seed (`bots_ever`)",
    "orb": "the rows of the ORB research table, one per variant",
    "coregrid": "the rows of the CORE parameter `grid`, one per configuration"}
CHAINS = {"ledger": "none", "fb40": "learn", "fb46": "fb46", "titan": "fb46", "fb70": "fb46", "fb71": "fb71", "fb64": "fb46",
          "fb691": "fb46", "evolution": "none", "daytrade": "none", "orb": "none", "coregrid": "none"}

# ---- counting decisions that no field of the ledger states (docstring decisions 2-7): id -> (source, entry, same population?, why)
_EVO, _DTE, _ORB = ("evolution", "EVO-seed-7"), ("daytrade", "DTE-seed-7"), ("orb", "ORB-GRID")
LEDGER_COUNTED_IN = dict(
    [(f"H-00{i}", _ORB + (i == 6, "a row of state/orb_research.json" if i < 6 else "its 54 variants are the 54 rows")) for i in range(1, 7)]
    + [("H-008", ("coregrid", "CORE-GRID", False, "the live setting is one of the 36 grid rows")),
       ("H-023", _EVO + (True, "its bots are the seed-7 run"))]
    + [(f"H-{i:03d}", _EVO + (False, "a species inside the seed-7 run")) for i in range(25, 32)]
    + [(f"H-{i:03d}", _DTE + (False, why)) for i, why in ((32, "RSI, STOCHASTIC and MACD family bots of the seed-7 run"),
                                                           (34, "five families' bots of the seed-7 run"), (35, "ORB_PAIR family bots of the seed-7 run"),
                                                           (36, "the wash-sale-habit bots are the same seed-7 bots"))]
    + [(f"H-{i:03d}", ("fb40", "FB40-FACTORS@2026-11", False, f"factor track F{i - 39} of the competition")) for i in range(40, 43)])
LEDGER_NOT_RUN = {"H-007": "'22 breakouts checked 24 Nov, 0 taken': no test result"}
LEDGER_TEXT_VARIANTS = {"H-009": (3, "'Ensemble of 12 CORE variants; 2-asset or no-bond versions'"),
                        "H-010": (3, "'Crash brake below the 100/150/200-day average'"),
                        "H-018": (3, "'Three crash guards'"),
                        "H-019": (3, "the +0.25pt/6m rule and 'thresholds 0.5pt/12m' with two gains quoted")}
# the same subject under two names, where no record carries the other's id: (favourable side, other side, where the link is written)
SAME_SUBJECT = [(("ledger", "H-006"), ("fb40", "RR-orb-pair@v1@daytrade_kernels@2026-12-02"),
                 "orb-pair@v1 is 'the live champion' the review examined (state/learn/holdout.jsonl record 6); the live day-trading "
                 "rule is H-006 (holdout record 1: 'H-006: 57 ORB variants compared')")]
# an FB39 evaluation in this family deflates with the ORB research's variant count (tools/learn_challengers.py: n_trials)
N_CLAIMS = {"day-trader ORB": _ORB}
# repeats the registries themselves document: (ledger idea, the later record of the same subject, where it says so)
_DT, _LT = "FB40-DT@2026-12-02", "FB40-LT@2026-12-01"
KNOWN_REPEATS = [
    (("ledger", "H-039"), ("fb40", "FB40-SA@2026-12-02"), "H-039 why: 'Financial Brain 40.0 addendum ... 16 pairs x 12 variants'"),
    (("ledger", "H-040"), ("fb40", "FB40-FACTORS@2026-11"), "H-040 why: 'Financial Brain 40.0 addendum'; track F1"),
    (("ledger", "H-041"), ("fb40", "FB40-FACTORS@2026-11"), "H-041 why: 'Financial Brain 40.0 addendum'; track F2"),
    (("ledger", "H-042"), ("fb40", "FB40-FACTORS@2026-11"), "H-042 why: 'Financial Brain 40.0 addendum'; track F3"),
    (("ledger", "H-025"), ("fb40", _LT), "H-025 why: 'best walk-forward family'; track tech"),
    (("ledger", "H-026"), ("fb40", _LT), "H-026 why: 'Survival-ecosystem pick'; track growth"),
    (("ledger", "H-027"), ("fb40", _LT), "H-027 evidence: 'Walk-forward rank 11 of 34'; track macd"),
    (("ledger", "H-028"), ("fb40", _LT), "H-028 evidence: 'Walk-forward rank 24 of 34'; track stochastic"),
    (("ledger", "H-029"), ("fb40", _LT), "H-029 evidence: 'Walk-forward rank 27 of 34'; track rsi"),
    (("ledger", "H-030"), ("fb40", _LT), "H-030 evidence: 'Walk-forward rank 28 of 34'; track ripvanwinkle"),
    (("ledger", "H-031"), ("fb40", _LT), "H-031 evidence: 'Walk-forward Sharpe 0.34'; track taxloss"),
    (("ledger", "H-032"), ("fb40", _DT), "H-032 evidence: walk-forward RSI, stochastic, MACD; the same family tracks"),
    (("ledger", "H-034"), ("fb40", _DT), "H-034 evidence: ORB, VWAP, gap, momentum; the same family tracks"),
    (("ledger", "H-035"), ("fb40", _DT), "H-035 evidence: 'Walk-forward family'; track ORB_PAIR"),
    (("ledger", "H-022"), ("fb40", _DT), "gap fade: the competition's GAP family track"),
    (("ledger", "H-020"), ("fb40", _DT), "intraday momentum: the competition's INTRADAY_MOMENTUM family track"),
    (("ledger", "H-006"), ("fb40", "RR-orb-pair@v1@daytrade_kernels@2026-12-02"), "the live ORB pair rule (SAME_SUBJECT)"),
    (("ledger", "H-006"), ("orb", "ORB-GRID"), "H-006 variants 54 = the 54 rows"),
    (("ledger", "H-001"), ("orb", "ORB-GRID"), "row 0 '1.5x range (live)'"),
    (("ledger", "H-033"), ("fb40", "PC-skill-pack@v1@from-2026-12-07"), "the criteria's expected_note names H-033"),
    (("ledger", "H-008"), ("fb40", "PC-core@v1@from-2026-12-07"), "core@v1 is the long-term rule CORE"),
    (("ledger", "H-008"), ("titan", "TX-001"), "TX-001: 'prompted by the adversarial review of H-008'"),
    (("ledger", "H-008"), ("coregrid", "CORE-GRID"), "the live setting is a grid row"),
    (("ledger", "H-023"), ("evolution", "EVO-seed-7"), "H-023 is that run's watchlist"),
    (("fb70", "D70-0025"), ("fb71", "H71-0005"), "fb70 record 105: 'instance of FB71's accrual mechanism H71-0005'"),
    (("fb70", "D70-0028"), ("fb71", "H71-0005"), "fb70 record 106: 'instance of FB71's accrual mechanism H71-0005'"),
    (("fb46", "LAB-46-001"), ("ledger", "H-010"), "both time an index with a 100- to 200-day (6- to 12-month) average")]

STOP = set("a an the of on in at to for and or with by from is are be it its this that than as into after before over "
           "under per vs versus using use does do when what which".split())
NEGATIVE = re.compile(r"\bnot supported\b|\bno edge\b|\bfalsified\b|\bdoes not hold\b|\bloses money\b", re.I)
LONG_ID = re.compile(r"\b(H-\d{3}|H71-\d{4}|[DF]70-\d{4}|LAB-\d+-\d+|TX-\d{3})\b")
FAVOURABLE = ("adopted", "passed", "supported")
NOT_CANDIDATE = ("current", "baseline", "reference")
VERDICTS = {"SUPPORTED": "supported", "SURVIVES": "supported", "HOLDS": "supported", "FALSIFIED": "rejected", "NOT SUPPORTED": "rejected",
            "DOES NOT HOLD": "rejected", "DESCRIPTIVE ONLY": "tested"}
HYP_STATES = {"DISCOVERED": "idea", "RESEARCHING": "testing", "CHALLENGED": "testing", "EVIDENCE INCOMPLETE": "testing",
              "PLAUSIBLE BUT UNTESTED": "testing", "READY FOR FORMAL TESTING": "testing", "FALSIFIED": "rejected", "ARCHIVED": "rejected",
              "VALIDATED FOR A SPECIFIC CONTEXT": "supported", "MERGED": "tested"}


def _entry(source, id_, title, family, source_status, status, updated, kind="", trials=0, stated=None, unit="", counted_in="",
           reason="", evidence="", evidence_at="", text="", created=None) -> dict:
    return {"source": source, "id": id_, "kind": kind, "title": str(title or "")[:240], "family": family, "source_status": source_status,
            "status": status, "trials": trials, "trials_stated": trials if stated is None else stated, "unit": unit, "counted_in": counted_in,
            "reason": str(reason or ""), "evidence": str(evidence or ""), "evidence_at": evidence_at, "created": created, "updated": updated,
            "text": str(text or "")[:1500]}


def _json(root: Path, rel: str, problems: List[str], name: str):
    try:
        return json.loads((root / rel).read_text())
    except FileNotFoundError:
        problems.append(f"{name}: {rel} does not exist")
    except Exception as e:  # noqa: BLE001
        problems.append(f"{name}: {rel} could not be read ({type(e).__name__})")
    return None


def _jsonl(root: Path, rel: str, problems: List[str], name: str) -> Optional[list]:
    """The records of a JSONL registry, each with `_n`, its record number (line number among the non-empty lines)."""
    p = root / rel
    if not p.exists():
        problems.append(f"{name}: {rel} does not exist")
        return None
    rows, n = [], 0
    for line in p.read_text().splitlines():
        if not line.strip():
            continue
        n += 1
        try:
            row = json.loads(line)
        except ValueError:
            problems.append(f"{name}: {rel} line {n} is not JSON and was skipped")
            continue
        if isinstance(row, dict):
            rows.append(dict(row, _n=n))
    return rows


def _short(obj, n=300) -> str:
    s = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, default=str)
    return s if len(s) <= n else s[:n - 1] + "…"


# ------------------------------------------------------------------------------------------------ the readers
def _ledger(root, problems, extra):
    rel = SOURCES["ledger"]
    d = _json(root, rel, problems, "ledger")
    if not isinstance(d, dict) or not isinstance(d.get("entries"), list):
        if d is not None:
            problems.append(f"ledger: {rel} has no entries list")
        return None
    out = []
    for h in d["entries"]:
        if not isinstance(h, dict):
            continue
        hid, st, stated = h.get("id"), h.get("status"), h.get("variants")
        if hid in LEDGER_NOT_RUN:
            trials, stated = 0, 0
        elif isinstance(stated, int):
            trials = stated
        else:
            trials = stated = LEDGER_TEXT_VARIANTS.get(hid, (1,))[0]
        counted_in = ""
        if hid in LEDGER_COUNTED_IN:
            src, eid = LEDGER_COUNTED_IN[hid][:2]
            trials, counted_in = 0, f"{src} {eid}" if eid else src
        note = f"Hypotheses/{hid}.md"
        out.append(_entry("ledger", hid, h.get("idea"), "day-trading" if "day" in str(h.get("area", "")).lower() else "long-term", st,
                          {"dead": "rejected", "testing": "testing", "alive": "adopted"}.get(st, "unknown"), h.get("updated"), "idea",
                          trials, stated, "variant", counted_in, h.get("why"), h.get("evidence"),
                          f"{rel} {hid}" + (f"; {note}" if (root / note).exists() else ""), created=h.get("created")))
    return out


def _is_candidate(row: dict) -> bool:
    return row.get("kind") not in NOT_CANDIDATE if row.get("kind") is not None else isinstance(row.get("eligible"), bool)


def _track(row: dict) -> str:
    bits = [f"Sharpe {row['sharpe']:.2f}" if isinstance(row.get("sharpe"), (int, float)) else "",
            f"deflated Sharpe {row['deflated_sharpe']:.2f}" if isinstance(row.get("deflated_sharpe"), (int, float)) else "",
            f"worst fall {row['maxdd'] * 100:.1f}%" if isinstance(row.get("maxdd"), (int, float)) else ""]
    return f"{row.get('name')}: " + ", ".join(b for b in bits if b)


def _fb40(root, problems, extra):
    rel = SOURCES["fb40"]
    rows = _jsonl(root, rel, problems, "fb40")
    if rows is None:
        return None
    searched = {r["data"].get("searched") for r in rows if r.get("kind") == "search_regression" and isinstance(r.get("data"), dict)}
    out, seen, candidates = {}, {}, extra.setdefault("candidates", [])
    for r in rows:
        k, rid, d, at = r.get("kind"), r.get("id"), r.get("data") or {}, r.get("recorded_at")
        where = f"{rel} record {r['_n']}"
        if k == "competition_protocol" and isinstance(d.get("standard_S40"), dict):
            text = str(d["standard_S40"].get("E2_luck_adjusted") or "")
            m = re.search(r">=\s*(\d*\.\d+)", text)
            extra["bar"] = {"from": f"fb40 {rid}", "text": text, "deflated_sharpe_min": float(m.group(1)) if m else None,
                            "standard": d["standard_S40"], "decision_rule": d.get("decision_rule") or []}
        elif k == "competition_result":
            bot, table, elig = d.get("bot"), [t for t in d.get("table") or [] if isinstance(t, dict)], d.get("eligible") or []
            family = "day-trading" if "day" in str(bot) else "long-term"
            scored, names = [t for t in table if _is_candidate(t)], seen.setdefault(bot, {})
            new = [t for t in scored if t.get("name") not in names]
            earlier = sorted({names[t.get("name")] for t in scored if t.get("name") in names})
            for t in scored:
                names.setdefault(t.get("name"), rid)
            for t in table:
                if t.get("kind") not in ("baseline", "reference") and isinstance(t.get("deflated_sharpe"), (int, float)) and \
                        (t.get("kind") is not None or isinstance(t.get("eligible"), bool)):
                    candidates.append({"source": "fb40", "in": rid, "family": family, "name": t.get("name"), "kind": t.get("kind") or "track",
                                       "sharpe": t.get("sharpe"), "deflated_sharpe": t.get("deflated_sharpe"), "maxdd": t.get("maxdd"),
                                       "eligible": t.get("name") in elig or t.get("eligible") is True, "at": where})
            best_name = d.get("best_out_of_sample") or d.get("best")
            best = next((t for t in table if t.get("name") == best_name), None) or \
                max(scored, key=lambda t: t.get("deflated_sharpe") or 0, default=None)
            out[rid] = _entry("fb40", rid, f"{bot}: {d.get('family') or 'strategy competition'}", family, f"{len(elig)} eligible",
                              "passed" if elig else "rejected", at, k, len(new), d.get("n_trials"), "track",
                              f"fb40 {earlier[0]}" if scored and not new and earlier else "",
                              f"eligible: {json.dumps(elig)} of {len(scored)} scored tracks", ("best: " + _track(best)) if best else "", where,
                              " ".join(str(t.get("name")) for t in table if t.get("kind") != "baseline"))
        elif k == "evaluation":
            meta, dec = d.get("meta") or {}, str(d.get("decision") or "")
            own_pick = meta.get("n_trials") in searched
            out[rid] = _entry("fb40", rid, f"challenger {d.get('challenger')} ({d.get('family')})",
                              "day-trading" if "day" in str(d.get("family")) else "long-term", dec,
                              "rejected" if dec == "REJECT" else "passed" if dec.startswith("RECOMMEND") else "tested", at, k,
                              0 if own_pick else 1, meta.get("n_trials"), "challenger", "fb40 the kernel search" if own_pick else "",
                              d.get("reason"), f"validation Sharpe gain {d.get('validation_gain')}", where,
                              " ".join(str(meta.get(x) or "") for x in ("selection_note", "overlap_note")))
            out[rid]["claims_family"] = d.get("family") if not own_pick else None
        elif k == "search_regression":
            out[rid] = _entry("fb40", rid, f"kernel search: {d.get('searched')} day-trading kernels ranked by development Sharpe", "day-trading",
                              f"searched {d.get('searched')}", "tested", at, k, int(d.get("searched") or 0), None, "kernel", "", "",
                              f"top development average {d.get('top_dev_avg')}, the same kernels in validation {d.get('top_validation_avg')}",
                              where, str(d.get("note") or "") + " " + " ".join(str(t.get("kernel")) for t in (d.get("top") or [])[:20]))
        elif k == "stability":
            why = "; ".join(d.get("why") or [])
            out[rid] = _entry("fb40", rid, f"stability of {d.get('candidate')} after it was chosen", "day-trading",
                              "unstable" if d.get("unstable") else "stable", "rejected" if d.get("unstable") else "tested", at, k,
                              reason=why, evidence=_short(d.get("selection") or ""), evidence_at=where)
        elif k == "risk_review":
            failed = [c for c in d.get("checks") or [] if isinstance(c, dict) and not c.get("pass")]
            out[rid] = _entry("fb40", rid, f"independent risk review of {d.get('subject')}", "day-trading",
                              "pass" if d.get("pass") else "pass: false", "supported" if d.get("pass") else "rejected", at, k,
                              reason="; ".join(f"{c.get('check')}: {c.get('detail')}" for c in failed),
                              evidence=_short(d.get("stats") or ""), evidence_at=where, text=str(d.get("subject")))
        elif k == "prospective_criteria":
            out[rid] = _entry("fb40", rid, f"forward test of {d.get('subject')} from {d.get('from')}",
                              "long-term" if "core" in str(d.get("subject")) else "day-trading", "registered before data", "registered", at, k,
                              evidence_at=where, text=f"{d.get('rule')} {d.get('expected_note')}")
        elif k == "walk_forward":
            out[rid] = _entry("fb40", rid, f"walk-forward selection, {d.get('family')}", "day-trading", "result", "tested", at, k,
                              counted_in="the evaluations and the day-trade ecosystem" if d.get("candidates") else "",
                              evidence=f"selection Sharpe {(d.get('selection_oos') or {}).get('sharpe')} against the fixed rule's "
                                       f"{(d.get('champion_same_days') or {}).get('sharpe')}", evidence_at=where, text=str(d.get("note") or ""))
    return list(out.values())


def _fb46(root, problems, extra):
    rel = SOURCES["fb46"]
    rows = _jsonl(root, rel, problems, "fb46")
    if rows is None:
        return None
    specs, out = {}, {}
    for r in rows:
        b, at = r.get("body") or {}, r.get("recorded_at")
        if b.get("event") == "pre-registration":
            spec = b.get("spec") or {}
            specs[spec.get("id")] = spec
            out.setdefault(spec.get("id"), _entry("fb46", spec.get("id"), spec.get("name"), "long-term", "pre-registered", "registered", at,
                                                  "experiment", 0, spec.get("trials"), "configuration", text=str(spec.get("rule") or "")))
        elif b.get("event") == "result":
            v, spec = str(b.get("verdict") or ""), specs.get(b.get("id")) or {}
            out[b.get("id")] = _entry("fb46", b.get("id"), spec.get("name"), "long-term", v[:80],
                                      "passed" if v.startswith("PROMOTE") else "rejected" if v.startswith(("KEEP THE CHAMPION", "NOT VALIDATED")) else "tested",
                                      at, "experiment", int(spec.get("trials") or 1), None, "configuration", "", v,
                                      "; ".join(b.get("reasons") or []), f"{rel} record {r['_n']}", str(spec.get("rule") or ""))
    return list(out.values())


def _titan(root, problems, extra):
    rel = SOURCES["titan"]
    rows = _jsonl(root, rel, problems, "titan")
    if rows is None:
        return None
    out = {}
    for r in rows:
        b, at = r.get("body") or {}, r.get("recorded_at")
        if b.get("kind") == "protocol":
            spec = b.get("spec") or {}
            out[b.get("id")] = _entry("titan", b.get("id"), spec.get("question"), "mechanism", "protocol", "registered", at, "experiment",
                                      unit="test", text=f"{spec.get('hypothesis') or ''} {spec.get('analyst') or ''}")
        elif b.get("kind") == "result":
            dec = str(b.get("decision") or "result")
            e = out.setdefault(b.get("id"), _entry("titan", b.get("id"), "", "mechanism", dec, "tested", at, "experiment", unit="test"))
            n = len(b.get("results") or {}) or 1
            e.update(source_status=dec, status={"REJECT": "rejected", "ACCEPT": "supported"}.get(dec, "tested"), trials=n, trials_stated=n,
                     updated=at, reason=str(b.get("why") or ""), evidence=str(b.get("interpretation") or ""), evidence_at=f"{rel} record {r['_n']}")
    return list(out.values())


def _fb70(root, problems, extra):
    rel = SOURCES["fb70"]
    rows = _jsonl(root, rel, problems, "fb70")
    if rows is None:
        return None
    out, tests, cross = {}, {}, None
    for r in rows:
        b, at = r.get("body") or {}, r.get("recorded_at")
        kind, iid = b.get("kind"), b.get("idea_id")
        if kind == "protocol":
            tests = {k: (v, at) for k, v in ((b.get("protocol") or {}).get("tests") or {}).items()}
        elif iid and kind in (None, "idea"):
            title = f"{b.get('detector_name')}: {b.get('company_or_market')}" if b.get("detector_name") else b.get("observation")
            out[iid] = _entry("fb70", iid, title, "company-research", b.get("status") or "idea", "idea", at, "idea",
                              text=f"{b.get('observation') or ''} {b.get('definition') or ''}")
        elif kind == "status" and iid in out:
            s = b.get("status")
            out[iid].update(source_status=s, updated=at)
            if s == "REJECTED":
                out[iid].update(status="rejected", reason=str(b.get("why") or ""), evidence=_short(b["evidence"]) if b.get("evidence") else "",
                                evidence_at=f"{rel} record {r['_n']}")
        elif kind == "observation" and iid in out:
            out[iid]["text"] = (out[iid]["text"] + f" {b.get('what') or ''} {b.get('detail') or ''}")[:1500]
        elif kind == "result" and b.get("what") == "cross-market tests":
            cross = (b, at, r["_n"])
    by_test = {}
    for row in (cross[0].get("rows") or []) if cross else []:
        by_test.setdefault(row.get("test"), []).append(row)
    for tid in list(tests) + [t for t in by_test if t not in tests]:
        spec, at = tests.get(tid, ({}, None))
        got = by_test.get(tid) or []
        classes = {}
        for row in got:
            classes[row.get("class")] = classes.get(row.get("class"), 0) + 1
        seen = [f"{row.get('target')} lag {row.get('lag')}: {row.get('class')}" for row in got if row.get("class") != "NOT DETECTED"]
        out[tid] = _entry("fb70", tid, spec.get("question") or f"cross-market test {tid}", "mechanism",
                          "; ".join(f"{k} {v}" for k, v in classes.items()) or "registered", "tested" if got else "registered",
                          cross[1] if got else at, "cross-market test", len(got), None, "test", "", "",
                          "; ".join(seen), f"{rel} record {cross[2]}" if got else "", " ".join(sorted({str(row.get("target")) for row in got})))
    return list(out.values())


def _fb71(root, problems, extra):
    rel = SOURCES["fb71"]
    rows = _jsonl(root, rel, problems, "fb71")
    if rows is None:
        return None
    out = {}
    for r in rows:
        t, k, d, at = r.get("type"), r.get("key"), r.get("data") or {}, r.get("at")
        where = f"{rel} record {r['_n']}"
        if t == "HYP_CREATE":
            h = d.get("hypothesis") or {}
            out[k] = _entry("fb71", k, h.get("title"), "mechanism", d.get("status") or "DISCOVERED", "idea", at, "hypothesis", created=at,
                            text=f"{h.get('economic_mechanism') or ''} {h.get('original_intuition') or ''}")
            out[k]["own_tests"] = re.findall(r"registered test (\w+)", " ".join(str(x) for x in h.get("supporting_evidence") or []))
        elif t == "HYP_MOVE":
            s = d.get("to")
            e = out.setdefault(k, _entry("fb71", k, d.get("title") or "", "mechanism", s, "idea", at, "hypothesis"))
            files = [str(x) for x in d.get("evidence") or []]
            e.update(source_status=s, status=HYP_STATES.get(s, "unknown"), updated=at, reason=str(d.get("reason") or ""),
                     evidence="; ".join(files), evidence_at="; ".join([where] + files))
        elif t == "TEST_REGISTER":
            spec = d.get("spec") or {}
            out[k] = _entry("fb71", k, spec.get("name") or spec.get("question") or _short(spec, 200),
                            "system" if str(k).startswith("FB72R") else "mechanism", "registered", "registered", at,
                            "audit" if str(k).startswith("FB72R") else "test", unit="test", created=at,
                            text=" ".join(str(spec.get(x) or "") for x in ("premise", "measure", "target", "conclusion")))
        elif t == "TEST_RESULT":
            v = str(d.get("verdict") or "")
            parts = [p.strip() for p in v.split(";") if p.strip()]
            n = 0 if str(k).startswith("FB72R") else sum(1 for p in parts if not p.endswith(("NOT MEASURABLE", "DESCRIPTIVE ONLY")))
            e = out.setdefault(k, _entry("fb71", k, "", "system" if str(k).startswith("FB72R") else "mechanism", v, "tested", at, "test", unit="test"))
            e.update(source_status=v, status=VERDICTS.get(v, "tested"), trials=n, trials_stated=n, updated=at, reason=v,
                     evidence=_short(d.get("result") or ""), evidence_at=where)
    if any(str(k).startswith("FB72R") for k in out) and not (root / FB72).exists():
        n = sum(1 for k in out if str(k).startswith("FB72R"))
        extra.setdefault("known_gaps", []).append(
            f"FB72: {n} fb71 records (FB72R-...) audit another registry's strategy tests, but {FB72} is not in this checkout, so its trials are not counted")
    return list(out.values())


def _fb64(root, problems, extra):
    rel = SOURCES["fb64"]
    rows = _jsonl(root, rel, problems, "fb64")
    if rows is None:
        return None
    out = {}
    for r in rows:
        b, at = r.get("body") or {}, r.get("recorded_at")
        x = b.get("experiment")
        if b.get("kind") == "experiment":
            s = str(b.get("status") or "")
            out[x] = _entry("fb64", x, f"{x}" + (f": {b['use_now']}" if b.get("use_now") else ": historical decision replay")
                            + (f" ({b['cases']} cases)" if b.get("cases") else ""), "company-research", s,
                            "tested" if "COMPLETE" in s else "registered" if s == "REGISTERED" else "testing", at, "experiment",
                            unit="test", evidence_at=f"{rel} record {r['_n']}")
        elif b.get("kind") == "stage" and x in out and str(b.get("stage")) == "completed":
            out[x].update(status="tested", updated=at, source_status=f"{out[x]['source_status']}; cohort {b.get('cohort')} completed (record {r['_n']})")
    rep = None
    if (root / FB64_REPORT).exists():
        rep = _json(root, FB64_REPORT, problems, "fb64")
    else:
        problems.append(f"fb64: {FB64_REPORT} does not exist, so the pre-registered hypothesis H-FB64-1 was not read")
    h = (rep or {}).get("H-FB64-1") if isinstance(rep, dict) else None
    if isinstance(h, dict):
        v = str(h.get("verdict") or "")
        out["H-FB64-1"] = _entry("fb64", "H-FB64-1", f"H-FB64-1: {h.get('test') or 'pre-registered hypothesis of FB64-PROTOCOL-1'}",
                                 "company-research", v, "supported" if v.startswith("SUPPORTED") else "rejected" if v.startswith("REJECTED") else "tested",
                                 (rep or {}).get("made"), "hypothesis", 1 if "p_value" in h else 0, None, "test", "", h.get("why"),
                                 str(h.get("evidence_kind") or ""), FB64_REPORT)
    return list(out.values())


def _fb691(root, problems, extra):
    rel = SOURCES["fb691"]
    rows = _jsonl(root, rel, problems, "fb691")
    ev = _json(root, FB691_EVAL, problems, "fb691")
    if rows is None or not isinstance(ev, dict):
        return None
    variants = ev.get("variants") or {}
    out = []
    for r in rows:
        b = r.get("body") or {}
        if b.get("kind") != "evaluation_look":
            continue
        names = [v for v in b.get("variants") or [] if v in variants] or list(variants)
        factors = {v: {k: x for k, x in (variants.get(v) or {}).items() if isinstance(x, dict) and isinstance(x.get("eligible"), bool)} for v in names}
        elig, primary = b.get("eligible_primary") or [], factors.get(names[0], {}) if names else {}
        out.append(_entry("fb691", f"FB691-evaluation-look-{b.get('holdout_looks')}",
                          "FB40 stock factors scored again on repaired SEC data: " + "; ".join(str(v) for v in b.get("variants") or []), "long-term",
                          f"{len(elig)} eligible on the primary variant", "passed" if elig else "rejected", r.get("recorded_at"), "evaluation",
                          sum(len(f) for f in factors.values()), None, "track", "", f"eligible_primary: {json.dumps(elig)}",
                          "; ".join(f"{k}: deflated Sharpe {x.get('deflated_sharpe')}" for k, x in primary.items()),
                          f"{rel} record {r['_n']}; {FB691_EVAL}", " ".join(sorted({k for f in factors.values() for k in f}))))
    return out


def _evolution(root, problems, extra):
    rel = SOURCES["evolution"]
    d = _json(root, rel, problems, "evolution")
    if not isinstance(d, dict) or not isinstance(d.get("runs"), list):
        return None
    made = None
    if (root / "state/evolution.json").exists():
        made = (_json(root, "state/evolution.json", problems, "evolution") or {}).get("generated")
    return [_entry("evolution", f"EVO-seed-{r.get('seed')}",
                   f"long-term evolution ecosystem, {r.get('label')} (seed {r.get('seed')}): {r.get('trials')} simulated bots", "long-term",
                   f"{r.get('dsr_above_95')} of {r.get('trials')} bots above the 95% deflated Sharpe bar; candidates {r.get('candidates')}; "
                   f"best {round(r.get('max_dsr') or 0, 2)}", "tested", made, "run", int(r.get("trials") or 0), None, "bot",
                   evidence_at=f"{rel} run {i}") for i, r in enumerate(d["runs"], 1) if isinstance(r, dict)]


def _daytrade(root, problems, extra):
    rel = SOURCES["daytrade"]
    d = _json(root, rel, problems, "daytrade")
    if not isinstance(d, dict) or not isinstance(d.get("totals"), dict):
        return None
    fams = ((d.get("ranking") or {}).get("pre_tax") or {}).get("families_tried")
    runs = [((d.get("compute") or {}).get("seed"), d["totals"])] + [(o.get("seed"), o.get("totals") or {}) for o in d.get("other_seeds") or []]
    return [_entry("daytrade", f"DTE-seed-{seed}", f"day-trade ecosystem (seed {seed}): {t.get('bots_ever')} simulated bots in {fams} families",
                   "day-trading", f"{fams} families ranked", "tested", d.get("generated"), "run", int(t.get("bots_ever") or 0), None, "bot",
                   evidence_at=rel, text=" ".join(str(f.get("family")) for f in d.get("families") or [] if isinstance(f, dict)))
            for seed, t in runs]


def _orb(root, problems, extra):
    rel = SOURCES["orb"]
    d = _json(root, rel, problems, "orb")
    if not isinstance(d, dict) or not isinstance(d.get("rows"), list):
        return None
    return [_entry("orb", "ORB-GRID", f"ORB research: {len(d['rows'])} variants of the opening-range breakout day-trading rule on SPY and QQQ",
                   "day-trading", f"{len(d['rows'])} rows", "tested", d.get("generated"), "grid", len(d["rows"]), None, "variant",
                   evidence_at=rel, text=" ".join(str(r.get("name")) for r in d["rows"] if isinstance(r, dict)))]


def _coregrid(root, problems, extra):
    rel = SOURCES["coregrid"]
    d = _json(root, rel, problems, "coregrid")
    if not isinstance(d, dict) or not isinstance(d.get("grid"), list):
        return None
    return [_entry("coregrid", "CORE-GRID", f"CORE parameter grid: {len(d['grid'])} configurations of the long-term momentum rotation "
                   "(top_k x lookbacks x vol_cap)", "long-term", f"{len(d['grid'])} rows", "tested", d.get("generated"), "grid",
                   len(d["grid"]), None, "configuration", evidence_at=f"{rel} grid")]


READERS = {"ledger": _ledger, "fb40": _fb40, "fb46": _fb46, "titan": _titan, "fb70": _fb70, "fb71": _fb71, "fb64": _fb64, "fb691": _fb691,
           "evolution": _evolution, "daytrade": _daytrade, "orb": _orb, "coregrid": _coregrid}


# ------------------------------------------------------------------------------------------------ integrity
def _first_number(texts) -> Optional[int]:
    m = re.search(r"(?:line|entry|record) (\d+)", " ".join(str(t) for t in texts))
    return int(m.group(1)) if m else None


def _verify_learn(path: Path) -> Tuple[bool, Optional[int], str]:
    from bot.learn.core import Log
    ok, probs = Log(path).verify()
    return ok, _first_number(probs), "; ".join(probs[:2]) or "intact"


def _verify_fb46(path: Path) -> Tuple[bool, Optional[int], str]:
    from tools.fb46.common import chain_verify
    ok, why = chain_verify(path)
    return ok, None if ok else _first_number([why]), why


def _verify_fb71(path: Path) -> Tuple[bool, Optional[int], str]:
    from tools.fb71.registry import Registry
    v = Registry(path).verify()
    return v["intact"], (v["broken_at"][0] if v["broken_at"] else None), "intact" if v["intact"] else f"events {v['broken_at']} do not match their hash"


# each scheme is checked by the registry's own read-only verify function: bot/learn/core.py Log.verify, tools/fb46/common.py
# chain_verify (also Titan, FB70, FB64 and FB69.1, which append through it), tools/fb71/registry.py Registry.verify
VERIFIERS: Dict[str, Callable] = {"learn": _verify_learn, "fb46": _verify_fb46, "fb71": _verify_fb71}


def integrity_of(root: Path, name: str) -> dict:
    """ok / broken (with the first bad record) / not chained / unknown / missing. Unknown is never ok."""
    rel, scheme = SOURCES[name], CHAINS.get(name, "unknown")
    p, row = Path(root) / rel, {"file": rel, "scheme": scheme, "status": "unknown", "records": None, "broken_at": None, "detail": ""}
    if not p.exists():
        return dict(row, status="missing", detail="the file does not exist")
    if scheme == "none":
        try:
            d = json.loads(p.read_text())
        except Exception as e:  # noqa: BLE001
            return dict(row, detail=f"could not be read ({type(e).__name__})")
        chained = isinstance(d, dict) and ("hash" in d or "prev" in d) or isinstance(d, list) and any(isinstance(x, dict) and "hash" in x for x in d)
        return dict(row, detail="hash fields present but no chain rule is known for this file") if chained else \
            dict(row, status="not chained", detail="a plain file: an edit leaves no trace")
    lines = [l for l in p.read_text().splitlines() if l.strip()]
    row["records"] = len(lines)
    for n, line in enumerate(lines, 1):
        try:
            rec = json.loads(line)
        except ValueError:
            return dict(row, status="broken", broken_at=n, detail=f"line {n} is not JSON")
        if not isinstance(rec, dict) or "hash" not in rec or "prev" not in rec:
            return dict(row, status="broken", broken_at=n, detail=f"record {n} has no hash or prev field")
    if scheme not in VERIFIERS:
        return dict(row, detail=f"no verify function is known for the scheme '{scheme}'")
    try:
        ok, at, detail = VERIFIERS[scheme](p)
    except Exception as e:  # noqa: BLE001 - a check that cannot run proves nothing
        return dict(row, detail=f"the registry's own verify could not run ({type(e).__name__}: {e})")
    return dict(row, status="ok" if ok else "broken", broken_at=None if ok else at, detail=detail)


def integrity_text(row: dict) -> str:
    if row["status"] == "broken":
        return f"broken at record {row['broken_at']}" if row["broken_at"] else "broken"
    return row["status"]


# ------------------------------------------------------------------------------------------------ contradictions
def _contradictions(entries: List[dict]) -> List[dict]:
    """Where the registries disagree with themselves or each other. Listed with both sides; nothing is changed or decided."""
    by = {(e["source"], e["id"]): e for e in entries}
    out = []

    def add(kind, sides, detail):
        out.append({"kind": kind, "sides": [list(s) for s in sides], "detail": detail})

    for e in entries:
        if e["status"] in FAVOURABLE + ("testing", "registered", "idea") and NEGATIVE.search(e["reason"]):
            add("status against its own text", [(e["source"], e["id"])],
                f"{e['id']} is marked '{e['source_status']}' but its own record says: {_short(e['reason'], 200)}")
    comps = [e for e in entries if e["source"] == "fb40" and e["kind"] == "competition_result" and e["status"] == "rejected"]
    for e in entries:
        if e["status"] != "adopted":
            continue
        later = [c for c in comps if c["family"] == e["family"] and str(c["updated"] or "")[:10] > str(e.get("created") or e["updated"] or "")[:10]]
        if later:
            add("adopted, but a later competition found nothing eligible", [(e["source"], e["id"])] + [(c["source"], c["id"]) for c in later],
                f"{e['id']} is '{e['source_status']}' (the owner's mark, {e.get('created') or e['updated']}); later {e['family']} competitions "
                "with no eligible track: " + "; ".join(f"{c['id']} ({str(c['updated'])[:10]}, {c['evidence']})" for c in later))
    links = [(tuple(a), tuple(b), why) for a, b, why in SAME_SUBJECT]
    for e in entries:
        blob = " ".join((e["title"], e["reason"], e["evidence"], e["text"]))
        for other in by.values():
            if other["source"] != e["source"] and LONG_ID.fullmatch(str(other["id"])) and re.search(r"\b%s\b" % re.escape(other["id"]), blob):
                links.append(((other["source"], other["id"]), (e["source"], e["id"]), f"{e['id']}'s record names {other['id']}"))
    done = set()
    for a, b, why in links:
        if a not in by or b not in by:
            continue
        for fav, rej in ((a, b), (b, a)):
            if by[fav]["status"] in FAVOURABLE and by[rej]["status"] == "rejected" and (fav, rej) not in done:
                done.add((fav, rej))
                add("favourable in one registry, rejected in another", [fav, rej],
                    f"{fav[1]} is '{by[fav]['source_status']}' in {fav[0]}; {rej[1]} is '{by[rej]['source_status']}' in {rej[0]}: "
                    f"{_short(by[rej]['reason'], 200)}. Same subject because: {why}")
    for e in entries:
        tests = [by[("fb71", t)] for t in e.get("own_tests") or [] if ("fb71", t) in by]
        good = [t for t in tests if t["status"] == "supported"]
        if e["status"] == "rejected" and good:
            add("hypothesis rejected, its own registered test supported", [(e["source"], e["id"])] + [(t["source"], t["id"]) for t in good],
                f"{e['id']} is '{e['source_status']}' ({_short(e['reason'], 160)}) while " + ", ".join(f"{t['id']} is '{t['source_status']}'" for t in good))
    for hid, (src, eid, same, _why) in LEDGER_COUNTED_IN.items():
        a, b = by.get(("ledger", hid)), by.get((src, eid))
        if same and a and b and a["trials_stated"] != b["trials_stated"]:
            add("the same count stated differently", [("ledger", hid), (src, eid)],
                f"{hid} states {a['trials_stated']:,} for the population that {eid} states as {b['trials_stated']:,}")
    claims = {}
    for e in entries:
        target = N_CLAIMS.get(e.get("claims_family"))
        if target and target in by and isinstance(e["trials_stated"], int) and e["trials_stated"] != by[target]["trials_stated"]:
            claims.setdefault((target, e["trials_stated"]), []).append(e)
    for (target, n), es in claims.items():
        add("the same count stated differently", [(e["source"], e["id"]) for e in es] + [target],
            f"{', '.join(e['id'] for e in es)} deflate with n_trials {n}; {target[1]} holds {by[target]['trials_stated']} variants")
    return out


# ------------------------------------------------------------------------------------------------ the index
def build(root: Path = ROOT) -> dict:
    root, problems, entries, by_source, extra, integrity = Path(root), [], [], {}, {}, {}
    for name, read in READERS.items():
        got = read(root, problems, extra)
        by_source[name] = None if got is None else sum(e["trials"] for e in got)
        entries += got or []
        integrity[name] = integrity_of(root, name)
        if integrity[name]["status"] == "broken":
            problems.append(f"{name}: {SOURCES[name]} hash chain broken at record {integrity[name]['broken_at']} ({integrity[name]['detail']})")
    policy = None
    if (root / POLICY).exists():
        bots = (_json(root, POLICY, problems, "policy") or {}).get("bots")
        if isinstance(bots, dict):
            policy = {b: {k: c.get(k) for k in ("mode", "since", "why", "evidence")} for b, c in bots.items() if isinstance(c, dict)}
    def tally(key, keys=()):
        out = {k: 0 for k in keys}
        for e in entries:
            if e["trials"] or e[key] in out:
                out[e[key]] = out.get(e[key], 0) + e["trials"]
        return out
    complete = all(v is not None for v in by_source.values()) and not any(g["status"] in ("broken", "missing") for g in integrity.values())
    return {"sources": SOURCES, "labels": LABELS, "rules": RULES, "entries": entries, "problems": problems, "integrity": integrity,
            "trials": {"total": sum(v for v in by_source.values() if v is not None), "by_source": by_source, "by_family": tally("family", FAMILIES),
                       "by_unit": tally("unit"), "complete": complete,
                       "rule": "one trial per configuration, track or statistical test that ran and gave a result, counted in one source only"},
            "counts": {s: sum(1 for e in entries if e["status"] == s) for s in
                       ("idea", "registered", "testing", "tested", "supported", "passed", "adopted", "rejected", "unknown")},
            "families": {f: sum(1 for e in entries if e["family"] == f) for f in FAMILIES},
            "contradictions": _contradictions(entries),
            "candidates": sorted(extra.get("candidates", []), key=lambda c: -c["deflated_sharpe"]),
            "bar": extra.get("bar"), "policy": policy, "known_gaps": extra.get("known_gaps", [])}


def failures(index: dict) -> List[dict]:
    """The failure library: every rejected entry, with the source's own reason and where its evidence is."""
    return [e for e in index["entries"] if e["status"] == "rejected"]


# ------------------------------------------------------------------------------------------------ the duplicate guard
def _words(text: str) -> set:
    words = {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", str(text).lower())}
    return {w for w in words if w not in STOP and len(w) > 1}


def check(idea: str, index: dict, threshold: float = 0.25, top: int = 5, exclude: Optional[Tuple[str, str]] = None) -> List[dict]:
    """Earlier entries whose words overlap the idea's (share of the idea's own content words found in the entry's title, track
    names and notes). Rewording does not hide a twin as long as two key words survive; common words alone never match."""
    want = _words(idea)
    if len(want) < 2:
        return []
    hits = []
    for e in index["entries"]:
        if exclude and (e["source"], e["id"]) == tuple(exclude):
            continue
        both = want & _words(e["title"] + " " + e.get("text", ""))
        score = len(both) / len(want)
        if score >= threshold and len(both) >= 2:
            hits.append(dict(e, score=round(score, 2)))
    return sorted(hits, key=lambda h: (-h["score"], -len(_words(h["title"]) & want)))[:top]


def measure(index: dict, repeats=None) -> dict:
    """Run the check on repeats the registries document: the first entry's title as the idea, itself left out; caught when the
    known twin is among the twins printed."""
    by = {(e["source"], e["id"]): e for e in index["entries"]}
    rows = []
    for a, b, basis in (KNOWN_REPEATS if repeats is None else repeats):
        a, b = tuple(a), tuple(b)
        if a not in by or b not in by:
            continue
        hits = [(h["source"], h["id"]) for h in check(by[a]["title"], index, exclude=a)]
        rows.append({"query": " ".join(a), "twin": " ".join(b), "caught": b in hits, "rank": hits.index(b) + 1 if b in hits else None,
                     "printed": len(hits), "basis": basis})
    return {"pairs": len(rows), "caught": sum(r["caught"] for r in rows), "missed": sum(not r["caught"] for r in rows), "rows": rows}


def write(index: dict, root: Path = ROOT) -> Path:
    p = Path(root) / OUT
    p.write_text(json.dumps(index, indent=1) + "\n")
    return p


def main(argv: List[str], root: Path = ROOT) -> int:
    ix = build(root)
    if len(argv) > 2 and argv[1] == "check":
        hits = check(" ".join(argv[2:]), ix)
        print("\n".join(f"{h['score']:.2f}  {h['source']} {h['id']} [{h['status']}]  {h['title']}"
                        + (f"\n      why: {_short(h['reason'], 160)}" if h["status"] == "rejected" else "") for h in hits) or "no earlier idea like this")
        return 1 if hits else 0
    if len(argv) > 1 and argv[1] == "measure":
        m = measure(ix)
        for r in m["rows"]:
            print(f"{'caught' if r['caught'] else 'MISSED'}  {r['query']} -> {r['twin']}" + (f" (twin {r['rank']} of {r['printed']})" if r["caught"] else f" ({r['printed']} others printed)"))
        print(f"{m['caught']} of {m['pairs']} known repeats caught, {m['missed']} missed")
        return 0
    write(ix, root)
    t = ix["trials"]
    print(f"{len(ix['entries'])} entries; {t['total']:,} trials{'' if t['complete'] else ' (INCOMPLETE)'}: "
          + ", ".join(f"{k} {v}" for k, v in t["by_source"].items()))
    print("by family: " + ", ".join(f"{k} {v:,}" for k, v in t["by_family"].items()))
    print("by unit: " + ", ".join(f"{k} {v:,}" for k, v in sorted(t["by_unit"].items(), key=lambda kv: -kv[1])))
    print("integrity: " + ", ".join(f"{k} {integrity_text(g)}" for k, g in ix["integrity"].items()))
    print(f"{len(failures(ix))} rejected entries with reasons; {len(ix['contradictions'])} contradictions listed; "
          f"{len(ix['known_gaps'])} known gap(s)")
    for p in ix["problems"]:
        print("problem:", p)
    return 0 if t["complete"] else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
