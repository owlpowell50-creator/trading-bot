"""tools/research_index.py: one list of every idea, one trial count, integrity, failures, contradictions, the guard."""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bot.learn import core as LEARN
from tools import research_index as RI
from tools.fb46 import common as FB46
from tools.fb71 import registry as FB71


# ------------------------------------------------------------------ writers that follow each registry's own chain rule
def learn_chain(path: Path, recs):
    path.parent.mkdir(parents=True, exist_ok=True)
    prev, out = LEARN.GENESIS, []
    for i, (kind, rid, at, data) in enumerate(recs, 1):
        r = {"seq": i, "kind": kind, "id": rid, "recorded_at": at, "source": "test", "ref": None, "data": data, "prev": prev}
        r["hash"] = prev = LEARN.digest(r)
        out.append(r)
    path.write_text("".join(json.dumps(r) + "\n" for r in out))


def fb46_chain(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    prev, out = "GENESIS", []
    for i, (at, body) in enumerate(rows, 1):
        e = {"seq": i, "recorded_at": at, "body": body, "prev": prev}
        e["hash"] = prev = FB46._h(e["prev"], {"seq": i, "recorded_at": at, "body": body})
        out.append(e)
    path.write_text("".join(json.dumps(e) + "\n" for e in out))


def fb71_chain(path: Path, events):
    path.parent.mkdir(parents=True, exist_ok=True)
    prev, out = "GENESIS", []
    for i, (typ, key, at, data) in enumerate(events, 1):
        e = {"seq": i, "at": at, "type": typ, "key": key, "data": data, "prev": prev}
        e["hash"] = prev = FB71._h(e)
        out.append(e)
    path.write_text("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in out))


def tamper(path: Path, line: int, old: str, new: str):
    lines = path.read_text().splitlines()
    assert old in lines[line - 1], lines[line - 1]
    lines[line - 1] = lines[line - 1].replace(old, new)
    path.write_text("\n".join(lines) + "\n")


S40 = {"E2_luck_adjusted": "deflated Sharpe ratio (probability the true Sharpe beats the best of N pure-luck tracks) >= 0.95 against cash",
       "E4_risk_limits": "worst out-of-sample fall inside the bot's existing limit"}
DECISION_RULE = ["a challenger that meets E1-E7 becomes ACTIVE", "else the bot's ACTIVE paper policy is CASH / NO-TRADE"]


class Repo(unittest.TestCase):
    ELIGIBLE = ["F9 quality + value"]          # what the fixture's factor competition lists as eligible

    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        r = self.root = Path(self._d.name)
        (r / "state").mkdir()
        # the counting decisions are tables keyed by real ledger ids: the fixture brings its own
        for name, value in (("LEDGER_COUNTED_IN", {"H-904": ("daytrade", "DTE-seed-7", True, "the same bots")}),
                            ("LEDGER_NOT_RUN", {"H-905": "0 taken: no test result"}),
                            ("LEDGER_TEXT_VARIANTS", {"H-901": (3, "'three windows'")}),
                            ("SAME_SUBJECT", [(("ledger", "H-903"), ("fb40", "RR-orb@v1"), "the review's subject is the live rule")])):
            p = mock.patch.object(RI, name, value)
            p.start(); self.addCleanup(p.stop)
        (r / "state" / "hypotheses.json").write_text(json.dumps({"entries": [
            {"id": "H-901", "idea": "Buy SPY at the turn of the month", "area": "long-term", "status": "dead", "created": "2026-11-01",
             "updated": "2026-11-01", "why": "no edge after costs", "evidence": "412 windows: +0.1 bp a day"},
            {"id": "H-902", "idea": "Opening range breakout on QQQ", "area": "day trader", "status": "testing", "created": "2026-11-02",
             "updated": "2026-11-02", "why": "not supported: average +0.03R, negative at double costs", "evidence": "983 trades", "variants": 12},
            {"id": "H-903", "idea": "Momentum rotation across sector funds", "area": "long-term", "status": "alive", "created": "2026-11-03",
             "updated": "2026-11-03", "why": "paper trading since 12 Nov", "evidence": "1987-2026 about 9.6%/yr"},
            {"id": "H-904", "idea": "Intraday RSI and gap bots on large stocks", "area": "day trader", "status": "dead", "created": "2026-12-03",
             "updated": "2026-12-03", "why": "all lose money after costs", "evidence": "walk-forward Sharpe -0.17", "variants": 500},
            {"id": "H-905", "idea": "Skill-pack time machine", "area": "swing (opportunity agent)", "status": "testing", "created": "2026-12-01",
             "updated": "2026-12-01", "why": "too few decisions to judge", "evidence": "22 breakouts checked, 0 taken"}]}))
        learn_chain(r / "state/learn/challengers.jsonl", [
            ("criteria", "CR-orb@v2", "2026-12-01T10:00:00Z", {"challenger": "orb@v2"}),
            ("evaluation", "EV-orb@v2", "2026-12-01T10:00:01Z", {"challenger": "orb@v2", "family": "day-trader ORB", "decision": "REJECT",
             "reason": "validation Sharpe gain -0.15 below +0.10; the holdout was not touched", "validation_gain": -0.152,
             "meta": {"n_trials": 57, "selection": "predefined"}}),
            ("evaluation", "EV-search-gap@c4", "2026-12-01T10:00:02Z", {"challenger": "search-gap@c4", "family": "day-trader (any kernel)",
             "decision": "REJECT", "reason": "validation Sharpe gain -1.03 below +0.10", "validation_gain": -1.03,
             "meta": {"n_trials": 40, "selection_note": "best of 40 on 2016-2020 only"}}),
            ("search_regression", "SR-kernels", "2026-12-01T10:00:03Z", {"searched": 40, "note": "the 20 best development-period kernels",
             "top_dev_avg": 1.3, "top_validation_avg": 0.1}),
            ("competition_protocol", "FB40-PROTOCOL", "2026-12-01T11:00:00Z", {"title": "the standard", "standard_S40": S40, "decision_rule": DECISION_RULE}),
            ("competition_result", "FB40-DT@2026-12-02", "2026-12-02T10:00:00Z", {"bot": "day-trader", "n_trials": 16, "eligible": [],
             "best_out_of_sample": "RSI (walk-forward)", "table": [
                 {"name": "RSI (walk-forward)", "kind": "family", "sharpe": 0.44, "maxdd": -0.13, "deflated_sharpe": 0.261},
                 {"name": "GAP (walk-forward)", "kind": "family", "sharpe": 0.16, "maxdd": -0.23, "deflated_sharpe": 0.058},
                 {"name": "C5 breakout + trend confirmation", "kind": "combination", "sharpe": 0.43, "maxdd": -0.22, "deflated_sharpe": 0.247},
                 {"name": "C6 trained regime filter", "kind": "model", "sharpe": -0.2, "maxdd": -0.1, "deflated_sharpe": 0.003},
                 {"name": "B2 live ORB pair rule (exact replay, in-sample)", "kind": "current", "sharpe": 0.93, "maxdd": -0.09, "deflated_sharpe": 0.83},
                 {"name": "B0 no trade (cash)", "kind": "baseline", "sharpe": 0.0, "maxdd": 0.0, "deflated_sharpe": None}]}),
            ("competition_result", "FB40-LT@2026-12-01", "2026-12-03T10:00:00Z", {"bot": "long-term", "n_trials": 3, "eligible": [],
             "best_out_of_sample": "tech (family walk-forward)", "table": [
                 {"name": "tech (family walk-forward)", "kind": "family", "sharpe": 0.63, "maxdd": -0.215, "deflated_sharpe": 0.87},
                 {"name": "livecore (family walk-forward)", "kind": "family", "sharpe": 0.61, "maxdd": -0.169, "deflated_sharpe": 0.855},
                 {"name": "P1 S&P 500 fund (buy and hold)", "kind": "passive", "sharpe": 0.48, "maxdd": -0.51, "deflated_sharpe": 0.649}]}),
            ("competition_result", "FB40-SA@2026-12-02", "2026-12-04T10:00:00Z", {"bot": "day-trader", "family": "statistical arbitrage (intraday pairs)",
             "n_trials": 18, "eligible": [], "best": "S2 stock pairs (walk-forward)", "table": [
                 {"name": "S1 ETF pairs (walk-forward)", "sharpe": -0.68, "maxdd": -0.07, "deflated_sharpe": 0.0, "eligible": False},
                 {"name": "S2 stock pairs (walk-forward)", "sharpe": -0.53, "maxdd": -0.12, "deflated_sharpe": 0.0, "eligible": False}]}),
            ("competition_result", "FB40-FACTORS@2026-11", "2026-12-05T10:00:00Z", {"bot": "long-term", "family": "single-stock factors",
             "n_trials": 4, "eligible": self.ELIGIBLE, "table": [
                 {"name": "F9 quality + value", "kind": "factor", "sharpe": 1.4, "maxdd": -0.12, "deflated_sharpe": 0.97},
                 {"name": "P1 S&P 500 fund (buy and hold)", "kind": "reference", "sharpe": 0.79, "maxdd": -0.24, "deflated_sharpe": 0.61}]}),
            ("competition_result", "FB40-FACTORS-FB691@2026-11", "2026-12-06T10:00:00Z", {"bot": "long-term",
             "family": "single-stock factors, repaired data", "n_trials": 4, "eligible": [], "table": [
                 {"name": "F9 quality + value", "sharpe": 0.52, "maxdd": -0.33, "deflated_sharpe": 0.29, "eligible": False},
                 {"name": "EW universe", "sharpe": 0.51, "maxdd": -0.28, "deflated_sharpe": 0.28, "eligible": None}]}),
            ("amendment", "FB40-DT@2026-12-02~A1", "2026-12-06T11:00:00Z", {"changes": {}, "reason": "recomputed", "by": "x"}),
            ("risk_review", "RR-orb@v1", "2026-12-06T12:00:00Z", {"subject": "orb@v1", "pass": False, "checks": [
                {"check": "drawdown", "pass": True, "detail": "worst fall -17.3%"},
                {"check": "model risk / overfitting", "pass": False, "detail": "deflated Sharpe on the holdout 0.61 with 57 trials"}]}),
            ("prospective_criteria", "PC-orb@v1", "2026-12-06T12:00:01Z", {"subject": "orb@v1", "from": "2026-12-07",
             "rule": "z-test of the mean R against the expectation", "expected_note": "the deflated average (H-902)"}),
            ("stability", "ST-search-gap@c4", "2026-12-06T12:00:02Z", {"candidate": "search-gap@c4", "unstable": True,
             "why": ["after it was chosen it kept 13% of its Sharpe (1.70 -> 0.22)"]}),
            ("walk_forward", "WF-day-trader ORB", "2026-12-06T12:00:03Z", {"family": "day-trader ORB", "candidates": ["g1", "g2"],
             "note": "selection among the 2 ORB pair variants", "selection_oos": {"sharpe": 0.29}, "champion_same_days": {"sharpe": 0.30}})])
        fb46_chain(r / "state/fb46/lab_registry.jsonl", [
            ("2026-12-01", {"event": "pre-registration", "spec": {"id": "LAB-46-001", "trials": 4,
                            "name": "S&P 500 with a moving-average trend filter (challenger) vs buy-and-hold (champion)"}}),
            ("2026-12-02", {"event": "result", "id": "LAB-46-001", "verdict": "KEEP THE CHAMPION: the challenger did not meet the rule",
                            "reasons": ["out-of-sample Sharpe 0.69 vs 0.87 (needs +0.10)", "deflated Sharpe 0.99 (needs 0.95)"]}),
            ("2026-12-03", {"event": "result", "id": "LAB-46-001", "verdict": "KEEP THE CHAMPION: the challenger did not meet the rule",
                            "reasons": ["out-of-sample Sharpe 0.69 vs 0.87 (needs +0.10)", "deflated Sharpe 0.99 (needs 0.95)"]}),
            ("2026-12-04", {"event": "pre-registration", "spec": {"id": "LAB-46-002", "trials": 2, "name": "Gold above its 10-month average"}})])
        fb46_chain(r / "state/titan/experiments.jsonl", [
            ("2026-12-04", {"kind": "protocol", "id": "TX-001", "spec": {"question": "Does momentum earn less after rising yields?",
                            "primary_tests": ["P1 CORE", "P2 CORE minus SPY"]}}),
            ("2026-12-05", {"kind": "result", "id": "TX-001", "results": {"P1": {"p": 0.06}, "P2": {"p": 0.37}}, "decision": "INCONCLUSIVE",
                            "why": "not significant after Holm", "interpretation": "a description, not a switching rule"}),
            ("2026-12-05", {"kind": "protocol", "id": "TX-002", "spec": {"question": "Do small caps lag after a VIX spike?"}}),
            ("2026-12-05", {"kind": "protocol", "id": "TX-003", "spec": {"question": "Does CORE differ in high-volatility months?"}}),
            ("2026-12-06", {"kind": "result", "id": "TX-003", "results": {"P1": {"p": 0.78}}, "decision": "REJECT",
                            "why": "|t| < 1 in the full sample", "interpretation": "The data do not support the hypothesis."})])
        cross = {"kind": "result", "what": "cross-market tests", "tests": 3, "rows": [
            {"test": "X1", "target": "IGV-SPY", "lag": 0, "class": "NOT DETECTED"}, {"test": "X1", "target": "IGV-SPY", "lag": 1, "class": "NOT DETECTED"},
            {"test": "X2", "target": "XLE-SPY", "lag": 0, "class": "OBSERVED ASSOCIATION, STABLE"}]}
        fb46_chain(r / "state/fb70/registry.jsonl", [
            ("2026-12-07T10:00:00", {"kind": "protocol", "id": "FB70-PROTOCOL-1", "protocol": {"tests": {
                "X1": {"question": "Do rising real yields hurt long-duration equities?"},
                "X2": {"question": "Do oil price rises help energy stocks?"}}}}),
            ("2026-12-07T10:00:01", {"kind": "result", "what": "truncation test of the anomaly scan", "all_identical": True}),
            ("2026-12-07T10:00:02", cross),
            ("2026-12-07T10:00:03", {"kind": "idea", "idea_id": "D70-0001", "detector_name": "revenue acceleration with weak stock performance",
                                     "company_or_market": "INSMED Inc", "observation": "growth +19% to +67%", "status": "TO BOT 2"}),
            ("2026-12-07T10:00:04", {"kind": "idea", "idea_id": "D70-0002", "detector_name": "unusual increase in capital expenditure",
                                     "company_or_market": "AEP", "observation": "capex doubled", "status": "TO BOT 2"}),
            ("2026-12-07T10:00:05", {"kind": "idea", "idea_id": "F70-0001", "detector": "A01", "subject_type": "family",
                                     "observation": "328 occurrences of 'revenue acceleration'", "status": "READY FOR BOT 3"}),
            ("2026-12-07T10:00:06", {"kind": "status", "idea_id": "D70-0002", "status": "REJECTED",
                                     "why": "data artifact: AEP capex read from the fallback concept", "evidence": []}),
            ("2026-12-07T10:00:07", cross)])
        fb71_chain(r / "state/fb71/registry.jsonl", [
            ("TEST_REGISTER", "T1", "2026-12-07T18:10:00Z", {"spec": {"name": "Do margins recover after a restructuring year?", "falsify": "median at or below 0"}}),
            ("TEST_RESULT", "T1", "2026-12-07T18:20:00Z", {"verdict": "SUPPORTED", "result": {"n": 223, "median": 0.022}}),
            ("HYP_CREATE", "H71-0001", "2026-12-07T18:21:00Z", {"hypothesis": {"title": "Margins recover after a restructuring year by more than the charge",
                                                                              "supporting_evidence": ["registered test T1 (b966): SUPPORTED", "n: 223"]}}),
            ("HYP_MOVE", "H71-0001", "2026-12-07T18:22:00Z", {"from": "DISCOVERED", "to": "RESEARCHING", "reason": "investigation started", "evidence": []}),
            ("TEST_REGISTER", "T3", "2026-12-07T18:30:00Z", {"spec": {"name": "Do restructuring companies recover more than matched controls?"}}),
            ("TEST_RESULT", "T3", "2026-12-07T18:31:00Z", {"verdict": "FALSIFIED", "result": {"pairs": 190, "median_difference": -0.001}}),
            ("HYP_MOVE", "H71-0001", "2026-12-07T19:00:00Z", {"from": "RESEARCHING", "to": "FALSIFIED",
                                                               "reason": "follow-up test T3: FALSIFIED; the simpler explanation accounts for the effect",
                                                               "evidence": ["state/fb71/investigations/INV71-0012.json"]}),
            ("TEST_REGISTER", "T2", "2026-12-07T19:10:00Z", {"spec": {"name": "Unrun test"}}),
            ("TEST_REGISTER", "T6", "2026-12-07T19:11:00Z", {"spec": {"name": "How many strong reporters saw their shares fall?"}}),
            ("TEST_RESULT", "T6", "2026-12-07T19:12:00Z", {"verdict": "DESCRIPTIVE ONLY", "result": {"n": 40}}),
            ("TEST_REGISTER", "C1", "2026-12-07T19:13:00Z", {"spec": {"name": "Interest rates -> financing costs -> investment", "links": []}}),
            ("TEST_RESULT", "C1", "2026-12-07T19:14:00Z", {"verdict": "C1-L1 SUPPORTED; C1-L2 NOT MEASURABLE",
                                                           "result": {"C1-L1": {"verdict": "SUPPORTED"}, "C1-L2": {"verdict": "NOT MEASURABLE"}}}),
            ("TEST_REGISTER", "FB72R-R1", "2026-12-08T10:00:00Z", {"spec": {"name": "FB72's registry is an intact hash chain", "holds_if": "no break"}}),
            ("TEST_RESULT", "FB72R-R1", "2026-12-08T10:01:00Z", {"verdict": "HOLDS", "result": {"records": 223}}),
            ("TEST_CORRECTION", "T1", "2026-12-08T10:02:00Z", {"defect": "one company was skipped", "corrected_verdict": "SUPPORTED"}),
            ("TEST_RESULT", "T1", "2026-12-08T10:03:00Z", {"verdict": "SUPPORTED", "result": {"n": 224, "median": 0.022}})])
        fb46_chain(r / "state/fb64/registry.jsonl", [
            ("2026-12-06T13:00:00", {"kind": "experiment", "experiment": "FB63-CASE-1", "status": "COMPLETE, IMMUTABLE", "cases": 1,
                                     "use_now": "defect investigation only"}),
            ("2026-12-06T13:00:01", {"kind": "experiment", "experiment": "FB64-PROTOCOL-1", "status": "REGISTERED"}),
            ("2026-12-06T14:00:00", {"kind": "stage", "experiment": "FB64-PROTOCOL-1", "cohort": "B", "stage": "completed"})])
        (r / "state/fb64/report.json").write_text(json.dumps({"H-FB64-1": {
            "hypothesis": "H-FB64-1", "verdict": "INCONCLUSIVE", "why": "groups of 4 and 59; the pre-registered minimum is 5",
            "evidence_kind": "about the research view, not a return anyone earned"},
            "strategy_performance": "no approved buy in any case"}))
        fb46_chain(r / "state/fb691/registry.jsonl", [
            ("2026-12-06T15:00:00", {"kind": "correction_rule_registered", "version": "fb691-1"}),
            ("2026-12-06T21:00:00", {"kind": "evaluation_look", "holdout_looks": 3, "variants": ["v2 (primary)", "v1f (frozen rules)"],
                                     "eligible_primary": []})])
        (r / "state/fb691/evaluation.json").write_text(json.dumps({"variants": {
            "v2 (primary)": {"F9 quality + value": {"sharpe": 0.52, "deflated_sharpe": 0.29, "eligible": False},
                             "EW universe": {"sharpe": 0.5, "deflated_sharpe": 0.28, "eligible": None}},
            "v1f (frozen rules)": {"F9 quality + value": {"sharpe": 0.53, "deflated_sharpe": 0.3, "eligible": False}}}}))
        (r / "state/evolution_robustness.json").write_text(json.dumps({"runs": [
            {"label": "Main run", "seed": 7, "created": 100, "trials": 100, "dsr_above_95": 0, "max_dsr": 0.68, "candidates": 0},
            {"label": "Second seed", "seed": 11, "created": 90, "trials": 90, "dsr_above_95": 0, "max_dsr": 0.72, "candidates": 0}]}))
        (r / "state/daytrade_ecosystem.json").write_text(json.dumps({
            "generated": "2026-12-03", "compute": {"seed": 7}, "totals": {"bots_ever": 480},
            "ranking": {"pre_tax": {"families_tried": 11}},
            "other_seeds": [{"seed": 11, "totals": {"bots_ever": 470}}]}))
        (r / "state/orb_research.json").write_text(json.dumps({"generated": "2026-12-06", "rows": [
            {"kind": "target", "name": "1.5x range (live)"}, {"kind": "filter", "name": "Longs only"}, {"kind": "combo", "name": "trend + gap"}]}))
        (r / "state/backtest_results.json").write_text(json.dumps({"generated": "2026-11-12", "grid": [
            {"top_k": k, "lookbacks": lb} for k in (2, 3) for lb in ("3/6/12", "12")]}))
        (r / "state/strategy_config.json").write_text(json.dumps({"bots": {
            "day-trader": {"mode": "no-trade", "since": "2026-12-04T21:31:54Z", "why": "no day-trading candidate met the standard",
                           "evidence": "FB40-DT@2026-12-02"},
            "long-term": {"mode": "cash", "since": "2026-12-04T21:31:54Z", "why": "no long-term candidate met the standard",
                          "evidence": "FB40-LT@2026-12-01"}}}))

    def build(self):
        return RI.build(self.root)

    def entries(self):
        return {(x["source"], x["id"]): x for x in self.build()["entries"]}


class EverySourceIsRead(Repo):
    def test_each_registry_gives_its_entries(self):
        ix = self.build()
        by = {}
        for e in ix["entries"]:
            by.setdefault(e["source"], []).append(e["id"])
        self.assertEqual(sorted(by["ledger"]), ["H-901", "H-902", "H-903", "H-904", "H-905"])
        self.assertEqual(sorted(by["fb40"]), ["EV-orb@v2", "EV-search-gap@c4", "FB40-DT@2026-12-02", "FB40-FACTORS-FB691@2026-11",
                                              "FB40-FACTORS@2026-11", "FB40-LT@2026-12-01", "FB40-SA@2026-12-02", "PC-orb@v1", "RR-orb@v1",
                                              "SR-kernels", "ST-search-gap@c4", "WF-day-trader ORB"])
        self.assertEqual(sorted(by["fb46"]), ["LAB-46-001", "LAB-46-002"])            # the result appended twice is listed once
        self.assertEqual(sorted(by["titan"]), ["TX-001", "TX-002", "TX-003"])
        self.assertEqual(sorted(by["fb70"]), ["D70-0001", "D70-0002", "F70-0001", "X1", "X2"])
        self.assertEqual(sorted(by["fb71"]), ["C1", "FB72R-R1", "H71-0001", "T1", "T2", "T3", "T6"])
        self.assertEqual(sorted(by["fb64"]), ["FB63-CASE-1", "FB64-PROTOCOL-1", "H-FB64-1"])
        self.assertEqual(by["fb691"], ["FB691-evaluation-look-3"])
        self.assertEqual(sorted(by["evolution"]), ["EVO-seed-11", "EVO-seed-7"])
        self.assertEqual(sorted(by["daytrade"]), ["DTE-seed-11", "DTE-seed-7"])
        self.assertEqual((by["orb"], by["coregrid"]), (["ORB-GRID"], ["CORE-GRID"]))
        self.assertEqual(ix["problems"], [])

    def test_statuses_are_put_in_one_vocabulary_with_the_original_kept(self):
        e = self.entries()
        self.assertEqual(e[("ledger", "H-901")]["status"], "rejected")
        self.assertEqual(e[("ledger", "H-902")]["status"], "testing")
        self.assertEqual(e[("fb40", "FB40-DT@2026-12-02")]["status"], "rejected")     # nothing eligible
        self.assertEqual(e[("fb40", "EV-orb@v2")]["status"], "rejected")
        self.assertEqual(e[("fb40", "RR-orb@v1")]["status"], "rejected")              # the review says pass: false
        self.assertEqual(e[("fb40", "PC-orb@v1")]["status"], "registered")
        self.assertEqual(e[("fb40", "SR-kernels")]["status"], "tested")
        self.assertEqual(e[("fb46", "LAB-46-001")]["status"], "rejected")
        self.assertEqual(e[("fb46", "LAB-46-002")]["status"], "registered")
        self.assertEqual([e[("titan", k)]["status"] for k in ("TX-001", "TX-002", "TX-003")], ["tested", "registered", "rejected"])
        self.assertEqual((e[("fb70", "D70-0001")]["status"], e[("fb70", "D70-0002")]["status"]), ("idea", "rejected"))
        self.assertEqual(e[("fb70", "X1")]["status"], "tested")
        self.assertEqual(e[("fb71", "H71-0001")]["status"], "rejected")
        self.assertEqual(e[("fb71", "H71-0001")]["source_status"], "FALSIFIED")
        self.assertEqual([e[("fb71", k)]["status"] for k in ("T1", "T2", "T3", "T6")], ["supported", "registered", "rejected", "tested"])
        self.assertEqual(e[("fb64", "FB64-PROTOCOL-1")]["status"], "tested")           # its later stage record says cohort B completed
        self.assertEqual(e[("fb64", "H-FB64-1")]["source_status"], "INCONCLUSIVE")

    def test_passed_only_mirrors_a_source_registry_and_alive_is_the_owners_mark(self):
        e = self.entries()
        self.assertEqual(e[("fb40", "FB40-FACTORS@2026-11")]["status"], "passed")      # the competition record lists an eligible track
        self.assertEqual(e[("ledger", "H-903")]["status"], "adopted")                  # 'alive' is the owner's mark, not a test result
        self.assertEqual(e[("fb71", "T1")]["status"], "supported")                     # a mechanism verdict is not the evidence bar
        passed = [(x["source"], x["id"]) for x in self.build()["entries"] if x["status"] == "passed"]
        self.assertEqual(passed, [("fb40", "FB40-FACTORS@2026-11")])

    def test_every_entry_has_a_family(self):
        e = self.entries()
        self.assertTrue(all(x["family"] in RI.FAMILIES for x in e.values()), {k: x["family"] for k, x in e.items() if x["family"] not in RI.FAMILIES})
        fam = {k: x["family"] for k, x in e.items()}
        self.assertEqual((fam[("ledger", "H-901")], fam[("ledger", "H-902")], fam[("ledger", "H-905")]), ("long-term", "day-trading", "long-term"))
        self.assertEqual((fam[("fb40", "FB40-DT@2026-12-02")], fam[("fb40", "FB40-SA@2026-12-02")], fam[("fb40", "FB40-LT@2026-12-01")]),
                         ("day-trading", "day-trading", "long-term"))
        self.assertEqual((fam[("fb40", "EV-orb@v2")], fam[("fb40", "SR-kernels")]), ("day-trading", "day-trading"))
        self.assertEqual((fam[("fb46", "LAB-46-001")], fam[("titan", "TX-001")]), ("long-term", "mechanism"))
        self.assertEqual((fam[("fb70", "D70-0001")], fam[("fb70", "X1")]), ("company-research", "mechanism"))
        self.assertEqual((fam[("fb71", "H71-0001")], fam[("fb71", "T1")], fam[("fb71", "FB72R-R1")]), ("mechanism", "mechanism", "system"))
        self.assertEqual((fam[("fb64", "FB64-PROTOCOL-1")], fam[("fb691", "FB691-evaluation-look-3")]), ("company-research", "long-term"))
        self.assertEqual((fam[("evolution", "EVO-seed-7")], fam[("daytrade", "DTE-seed-7")], fam[("orb", "ORB-GRID")], fam[("coregrid", "CORE-GRID")]),
                         ("long-term", "day-trading", "day-trading", "long-term"))


class OneTrialCount(Repo):
    def test_the_ledger_counts_variants_and_removes_what_another_source_holds(self):
        e = self.entries()
        self.assertEqual(e[("ledger", "H-902")]["trials"], 12)                         # the ledger's own variants field
        self.assertEqual(e[("ledger", "H-903")]["trials"], 1)                          # no field: one tested idea, one trial
        self.assertEqual(e[("ledger", "H-901")]["trials"], 3)                          # versions named in its own text (decision table)
        self.assertEqual((e[("ledger", "H-904")]["trials"], e[("ledger", "H-904")]["trials_stated"]), (0, 500))
        self.assertEqual(e[("ledger", "H-904")]["counted_in"], "daytrade DTE-seed-7")
        self.assertEqual(e[("ledger", "H-905")]["trials"], 0)                          # checked, nothing taken: no result

    def test_competition_trials_are_distinct_tracks_not_the_running_totals(self):
        e = self.entries()
        self.assertEqual(e[("fb40", "FB40-DT@2026-12-02")]["trials"], 4)               # family, combination, model: not current or baseline
        self.assertEqual(e[("fb40", "FB40-DT@2026-12-02")]["trials_stated"], 16)       # its own N for its own deflated Sharpe
        self.assertEqual(e[("fb40", "FB40-LT@2026-12-01")]["trials"], 3)               # passive benchmarks are in the record's own N
        self.assertEqual(e[("fb40", "FB40-SA@2026-12-02")]["trials"], 2)
        self.assertEqual(e[("fb40", "FB40-FACTORS@2026-11")]["trials"], 1)             # references are not candidates
        self.assertEqual(e[("fb40", "FB40-FACTORS-FB691@2026-11")]["trials"], 0)       # the same track scored again
        self.assertEqual((e[("fb40", "EV-orb@v2")]["trials"], e[("fb40", "EV-search-gap@c4")]["trials"]), (1, 0))   # c4 is the search's own pick
        self.assertEqual(e[("fb40", "SR-kernels")]["trials"], 40)
        self.assertEqual([e[("fb40", k)]["trials"] for k in ("RR-orb@v1", "PC-orb@v1", "ST-search-gap@c4", "WF-day-trader ORB")], [0, 0, 0, 0])

    def test_each_other_source_follows_its_stated_rule(self):
        e = self.entries()
        self.assertEqual((e[("fb46", "LAB-46-001")]["trials"], e[("fb46", "LAB-46-002")]["trials"]), (4, 0))     # the spec's own 'trials'
        self.assertEqual([e[("titan", k)]["trials"] for k in ("TX-001", "TX-002", "TX-003")], [2, 0, 1])          # primary tests with a result
        self.assertEqual((e[("fb70", "X1")]["trials"], e[("fb70", "X2")]["trials"]), (2, 1))                      # rows, counted once
        self.assertEqual((e[("fb70", "D70-0001")]["trials"], e[("fb70", "D70-0002")]["trials"]), (0, 0))          # triage is not a test
        self.assertEqual([e[("fb71", k)]["trials"] for k in ("T1", "T2", "T3", "T6", "C1", "FB72R-R1", "H71-0001")], [1, 0, 1, 0, 1, 0, 0])
        self.assertEqual([e[("fb64", k)]["trials"] for k in ("FB63-CASE-1", "FB64-PROTOCOL-1", "H-FB64-1")], [0, 0, 0])
        self.assertEqual(e[("fb691", "FB691-evaluation-look-3")]["trials"], 2)                                     # data variants x factors
        self.assertEqual((e[("evolution", "EVO-seed-7")]["trials"], e[("evolution", "EVO-seed-11")]["trials"]), (100, 90))
        self.assertEqual((e[("daytrade", "DTE-seed-7")]["trials"], e[("daytrade", "DTE-seed-11")]["trials"]), (480, 470))
        self.assertEqual((e[("orb", "ORB-GRID")]["trials"], e[("coregrid", "CORE-GRID")]["trials"]), (3, 4))

    def test_the_fb64_hypothesis_counts_only_when_its_test_ran(self):
        p = self.root / "state/fb64/report.json"
        d = json.loads(p.read_text()); d["H-FB64-1"].update(verdict="SUPPORTED (higher)", p_value=0.01); p.write_text(json.dumps(d))
        self.assertEqual(self.entries()[("fb64", "H-FB64-1")]["trials"], 1)

    def test_totals_by_source_by_family_and_by_unit_agree(self):
        t = self.build()["trials"]
        self.assertEqual(t["by_source"], {"ledger": 16, "fb40": 51, "fb46": 4, "titan": 3, "fb70": 3, "fb71": 3, "fb64": 0, "fb691": 2,
                                          "evolution": 190, "daytrade": 950, "orb": 3, "coregrid": 4})
        self.assertEqual(t["total"], 1229)
        self.assertEqual(t["by_family"], {"long-term": 208, "day-trading": 1012, "company-research": 0, "mechanism": 9, "system": 0})
        self.assertEqual(sum(t["by_family"].values()), t["total"])
        self.assertEqual(t["by_unit"]["bot"], 1140)
        self.assertEqual(sum(t["by_unit"].values()), t["total"])
        self.assertTrue(t["complete"])

    def test_every_source_states_its_counting_rule(self):
        ix = self.build()
        self.assertEqual(sorted(ix["rules"]), sorted(ix["sources"]))
        self.assertTrue(all(len(r) > 20 for r in ix["rules"].values()))

    def test_a_registry_named_in_the_records_but_absent_is_a_known_gap(self):
        ix = self.build()
        self.assertTrue(any("FB72" in g for g in ix["known_gaps"]), ix["known_gaps"])


class DamagedOrMissingFiles(Repo):
    def test_a_missing_registry_is_a_problem_not_a_zero(self):
        (self.root / "state/titan/experiments.jsonl").unlink()
        ix = self.build()
        self.assertTrue(any("titan" in p for p in ix["problems"]), ix["problems"])
        self.assertIsNone(ix["trials"]["by_source"]["titan"])
        self.assertFalse(ix["trials"]["complete"])
        self.assertEqual(ix["integrity"]["titan"]["status"], "missing")

    def test_a_damaged_line_is_a_problem_and_the_rest_still_reads(self):
        p = self.root / "state/fb64/registry.jsonl"
        p.write_text(p.read_text() + "{broken\n")
        ix = self.build()
        self.assertTrue(any("fb64" in x and "line 4" in x for x in ix["problems"]), ix["problems"])
        self.assertIn("FB63-CASE-1", [e["id"] for e in ix["entries"]])
        self.assertEqual((ix["integrity"]["fb64"]["status"], ix["integrity"]["fb64"]["broken_at"]), ("broken", 4))


class Integrity(Repo):
    def test_intact_chains_are_ok_and_plain_files_are_not_chained(self):
        g = self.build()["integrity"]
        self.assertEqual({k: v["status"] for k, v in g.items()},
                         {"ledger": "not chained", "fb40": "ok", "fb46": "ok", "titan": "ok", "fb70": "ok", "fb71": "ok", "fb64": "ok",
                          "fb691": "ok", "evolution": "not chained", "daytrade": "not chained", "orb": "not chained", "coregrid": "not chained"})
        self.assertEqual((g["fb40"]["records"], g["fb71"]["records"], g["fb70"]["records"]), (15, 16, 8))

    def test_an_edited_record_breaks_each_kind_of_chain_at_that_record(self):
        for name, rel, line, old, new in (("fb70", "state/fb70/registry.jsonl", 7, "data artifact", "real effect"),
                                         ("fb71", "state/fb71/registry.jsonl", 6, "FALSIFIED", "SUPPORTED"),
                                         ("fb40", "state/learn/challengers.jsonl", 6, '"eligible": []', '"eligible": ["RSI"]')):
            with self.subTest(name):
                p = self.root / rel
                keep = p.read_text()
                tamper(p, line, old, new)
                ix = self.build()
                self.assertEqual((ix["integrity"][name]["status"], ix["integrity"][name]["broken_at"]), ("broken", line))
                self.assertTrue(any(name in x and f"record {line}" in x for x in ix["problems"]), ix["problems"])
                self.assertFalse(ix["trials"]["complete"])
                self.assertEqual(RI.integrity_text(ix["integrity"][name]), f"broken at record {line}")
                p.write_text(keep)

    def test_a_removed_record_breaks_the_chain(self):
        p = self.root / "state/fb46/lab_registry.jsonl"
        lines = p.read_text().splitlines()
        p.write_text("\n".join(lines[:1] + lines[2:]) + "\n")
        g = self.build()["integrity"]["fb46"]
        self.assertEqual((g["status"], g["broken_at"]), ("broken", 2))

    def test_an_unknown_scheme_is_never_reported_as_ok(self):
        with mock.patch.dict(RI.CHAINS, {"titan": "mystery"}):
            ix = self.build()
        self.assertEqual(ix["integrity"]["titan"]["status"], "unknown")
        self.assertEqual(RI.integrity_text(ix["integrity"]["titan"]), "unknown")

    def test_a_verifier_that_cannot_run_is_unknown_not_ok(self):
        def boom(path):
            raise ImportError("no module")
        with mock.patch.dict(RI.VERIFIERS, {"fb46": boom}):
            ix = self.build()
        self.assertEqual({ix["integrity"][k]["status"] for k in ("fb46", "titan", "fb70", "fb64", "fb691")}, {"unknown"})
        self.assertEqual(ix["integrity"]["fb71"]["status"], "ok")

    def test_a_file_with_hash_fields_declared_unchained_is_unknown(self):
        (self.root / "state/orb_research.json").write_text(json.dumps({"rows": [{"name": "a"}], "hash": "abc", "prev": "GENESIS"}))
        self.assertEqual(self.build()["integrity"]["orb"]["status"], "unknown")


class FailureLibrary(Repo):
    def test_every_rejected_entry_keeps_its_reason_and_where_the_evidence_is(self):
        fails = RI.failures(self.build())
        self.assertGreaterEqual(len(fails), 9)
        self.assertTrue(all(f["status"] == "rejected" and f["reason"] and f["evidence_at"] for f in fails),
                        [(f["source"], f["id"]) for f in fails if not (f["reason"] and f["evidence_at"])])

    def test_reasons_are_the_source_records_own_words(self):
        f = {(x["source"], x["id"]): x for x in RI.failures(self.build())}
        self.assertEqual(f[("ledger", "H-901")]["reason"], "no edge after costs")
        self.assertEqual(f[("ledger", "H-901")]["evidence"], "412 windows: +0.1 bp a day")
        self.assertIn("state/hypotheses.json", f[("ledger", "H-901")]["evidence_at"])
        self.assertEqual(f[("fb40", "EV-orb@v2")]["reason"], "validation Sharpe gain -0.15 below +0.10; the holdout was not touched")
        self.assertIn("state/learn/challengers.jsonl record 2", f[("fb40", "EV-orb@v2")]["evidence_at"])
        self.assertIn("model risk / overfitting: deflated Sharpe on the holdout 0.61 with 57 trials", f[("fb40", "RR-orb@v1")]["reason"])
        self.assertNotIn("drawdown", f[("fb40", "RR-orb@v1")]["reason"])               # only the checks that failed
        self.assertEqual(f[("fb40", "ST-search-gap@c4")]["reason"], "after it was chosen it kept 13% of its Sharpe (1.70 -> 0.22)")
        self.assertEqual(f[("fb46", "LAB-46-001")]["reason"], "KEEP THE CHAMPION: the challenger did not meet the rule")
        self.assertIn("deflated Sharpe 0.99 (needs 0.95)", f[("fb46", "LAB-46-001")]["evidence"])
        self.assertEqual(f[("titan", "TX-003")]["reason"], "|t| < 1 in the full sample")
        self.assertEqual(f[("fb70", "D70-0002")]["reason"], "data artifact: AEP capex read from the fallback concept")
        self.assertIn("state/fb70/registry.jsonl record 7", f[("fb70", "D70-0002")]["evidence_at"])
        self.assertEqual(f[("fb71", "H71-0001")]["reason"], "follow-up test T3: FALSIFIED; the simpler explanation accounts for the effect")
        self.assertIn("state/fb71/investigations/INV71-0012.json", f[("fb71", "H71-0001")]["evidence_at"])
        self.assertEqual(f[("fb71", "T3")]["reason"], "FALSIFIED")
        self.assertIn("median_difference", f[("fb71", "T3")]["evidence"])
        self.assertIn("eligible: []", f[("fb40", "FB40-DT@2026-12-02")]["reason"])
        self.assertIn("RSI (walk-forward)", f[("fb40", "FB40-DT@2026-12-02")]["evidence"])


class Contradictions(Repo):
    def kinds(self, kind):
        return [c for c in self.build()["contradictions"] if c["kind"] == kind]

    def test_a_testing_idea_whose_own_text_says_not_supported(self):
        c = self.kinds("status against its own text")
        self.assertEqual([x["sides"] for x in c], [[["ledger", "H-902"]]])
        self.assertIn("not supported", c[0]["detail"])

    def test_an_adopted_idea_and_a_later_competition_with_nothing_eligible(self):
        c = self.kinds("adopted, but a later competition found nothing eligible")
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0]["sides"], [["ledger", "H-903"], ["fb40", "FB40-LT@2026-12-01"], ["fb40", "FB40-FACTORS-FB691@2026-11"]])

    def test_the_same_subject_favourable_in_one_registry_and_rejected_in_another(self):
        c = self.kinds("favourable in one registry, rejected in another")
        self.assertIn([["ledger", "H-903"], ["fb40", "RR-orb@v1"]], [x["sides"] for x in c])
        self.assertTrue(all("the review's subject is the live rule" in x["detail"] for x in c if x["sides"][1] == ["fb40", "RR-orb@v1"]))

    def test_a_rejected_hypothesis_whose_own_registered_test_is_recorded_as_supported(self):
        c = self.kinds("hypothesis rejected, its own registered test supported")
        self.assertEqual([x["sides"] for x in c], [[["fb71", "H71-0001"], ["fb71", "T1"]]])

    def test_the_same_count_stated_differently_in_two_registries(self):
        sides = [x["sides"] for x in self.kinds("the same count stated differently")]
        self.assertIn([["ledger", "H-904"], ["daytrade", "DTE-seed-7"]], sides)       # 500 against 480 bots
        self.assertIn([["fb40", "EV-orb@v2"], ["orb", "ORB-GRID"]], sides)            # deflated with 57, the grid has 3 rows

    def test_contradictions_are_listed_not_resolved(self):
        ix = self.build()
        e = {(x["source"], x["id"]): x for x in ix["entries"]}
        self.assertEqual((e[("ledger", "H-902")]["status"], e[("ledger", "H-903")]["status"]), ("testing", "adopted"))
        self.assertTrue(all(c["sides"] and c["detail"] for c in ix["contradictions"]))


class CheckBeforeTesting(Repo):
    def test_a_reworded_idea_finds_its_earlier_twin_in_another_registry(self):
        hits = RI.check("trend filter on the S&P 500 using a moving average", self.build())
        self.assertEqual((hits[0]["source"], hits[0]["id"]), ("fb46", "LAB-46-001"))

    def test_an_unrelated_idea_finds_nothing(self):
        self.assertEqual(RI.check("weather in Lisbon and olive oil futures", self.build()), [])

    def test_common_words_alone_do_not_match(self):
        self.assertEqual(RI.check("the of and on with a", self.build()), [])

    def test_a_track_inside_a_competition_is_found_by_its_name(self):
        hits = RI.check("stock picking on quality and value", self.build())
        self.assertIn(("fb40", "FB40-FACTORS@2026-11"), [(h["source"], h["id"]) for h in hits])

    def run_main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = RI.main(["research_index", *args], root=self.root)
        return code, out.getvalue()

    def test_the_command_exits_1_and_prints_the_twins_when_a_close_twin_exists(self):
        code, out = self.run_main("check", "trend filter on the S&P 500 using a moving average")
        self.assertEqual(code, 1)
        self.assertIn("fb46 LAB-46-001", out)
        self.assertIn("rejected", out)

    def test_the_command_exits_0_when_nothing_is_close(self):
        code, out = self.run_main("check", "weather in Lisbon and olive oil futures")
        self.assertEqual((code, out.strip()), (0, "no earlier idea like this"))

    def test_the_guard_is_measured_on_known_repeats(self):
        repeats = [(("ledger", "H-904"), ("fb40", "FB40-DT@2026-12-02"), "the RSI family track"),
                   (("ledger", "H-903"), ("fb46", "LAB-46-001"), "not a twin by words")]
        m = RI.measure(self.build(), repeats)
        self.assertEqual((m["pairs"], m["caught"], m["missed"]), (2, 1, 1))
        self.assertEqual([(r["query"], r["caught"]) for r in m["rows"]], [("ledger H-904", True), ("ledger H-903", False)])


class Output(Repo):
    def test_write_saves_the_index_and_main_prints_the_count(self):
        path = RI.write(self.build(), self.root)
        self.assertEqual(path, self.root / "state" / "research_index.json")
        saved = json.loads(path.read_text())
        self.assertEqual(saved["trials"]["total"], 1229)

    def test_the_policy_and_the_bar_come_from_the_records(self):
        ix = self.build()
        self.assertEqual({b: p["mode"] for b, p in ix["policy"].items()}, {"day-trader": "no-trade", "long-term": "cash"})
        self.assertEqual(ix["bar"]["deflated_sharpe_min"], 0.95)
        self.assertIn(">= 0.95", ix["bar"]["text"])
        self.assertEqual(ix["bar"]["from"], "fb40 FB40-PROTOCOL")

    def test_candidates_are_the_scored_tracks_with_their_own_numbers(self):
        c = self.build()["candidates"]
        top = c[0]
        self.assertEqual((top["name"], top["deflated_sharpe"], top["in"], top["eligible"]), ("F9 quality + value", 0.97, "FB40-FACTORS@2026-11", True))
        names = [x["name"] for x in c]
        self.assertIn("tech (family walk-forward)", names)
        self.assertNotIn("B0 no trade (cash)", names)
        self.assertEqual([x["deflated_sharpe"] for x in c], sorted((x["deflated_sharpe"] for x in c), reverse=True))


class TheRealRepository(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ix = RI.build(RI.ROOT)

    def test_it_builds_from_this_repository(self):
        self.assertGreater(len(self.ix["entries"]), 100)
        self.assertGreater(self.ix["trials"]["total"], 0)
        json.dumps(self.ix)

    def test_every_chain_in_this_repository_is_intact(self):
        self.assertEqual(sorted({v["status"] for v in self.ix["integrity"].values()}), ["not chained", "ok"])
        self.assertEqual(self.ix["problems"], [])

    def test_every_rejected_entry_here_has_a_reason_and_a_place(self):
        bad = [(f["source"], f["id"]) for f in RI.failures(self.ix) if not (f["reason"] and f["evidence_at"])]
        self.assertEqual(bad, [])

    def test_nothing_here_is_marked_passed_by_the_index_itself(self):
        for e in self.ix["entries"]:
            if e["status"] == "passed":
                self.assertEqual(e["source"], "fb40", e)                               # only a competition's own eligible list

    def test_the_counting_tables_name_real_entries(self):
        ids = {(e["source"], e["id"]) for e in self.ix["entries"]}
        for hid, (src, eid, _same, _why) in RI.LEDGER_COUNTED_IN.items():
            self.assertIn(("ledger", hid), ids)
            self.assertTrue(eid is None or (src, eid) in ids, (hid, src, eid))
        for a, b, _why in list(RI.SAME_SUBJECT) + list(RI.KNOWN_REPEATS):
            self.assertIn(tuple(a), ids); self.assertIn(tuple(b), ids)


if __name__ == "__main__":
    unittest.main()
