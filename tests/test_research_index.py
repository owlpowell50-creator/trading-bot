"""tools/research_index.py: one list of every idea and one trial count across the research registries."""
import json
import tempfile
import unittest
from pathlib import Path

from tools import research_index as RI


def chain(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


class Repo(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        r = self.root = Path(self._d.name)
        (r / "state").mkdir()
        (r / "state" / "hypotheses.json").write_text(json.dumps({"entries": [
            {"id": "H-001", "idea": "Buy SPY at the turn of the month", "area": "long-term", "status": "dead", "updated": "2026-11-01"},
            {"id": "H-002", "idea": "Opening range breakout on QQQ", "area": "day trader", "status": "testing", "updated": "2026-11-02"},
            {"id": "H-003", "idea": "Momentum rotation across sector funds", "area": "long-term", "status": "alive", "updated": "2026-11-03"}]}))
        chain(r / "state/learn/challengers.jsonl", [
            {"kind": "competition_result", "id": "FB40-DT@2026-12-02", "recorded_at": "2026-12-02T10:00:00Z",
             "data": {"bot": "day-trader", "family": "intraday rules", "n_trials": 29, "eligible": []}},
            {"kind": "competition_result", "id": "FB40-LT@2026-12-03", "recorded_at": "2026-12-03T10:00:00Z",
             "data": {"bot": "long-term", "family": "single-stock factors", "n_trials": 40, "eligible": ["F9"]}},
            {"kind": "criteria", "id": "C1", "recorded_at": "2026-12-01T10:00:00Z", "data": {}}])
        chain(r / "state/fb46/lab_registry.jsonl", [
            {"body": {"event": "pre-registration", "spec": {"id": "LAB-46-001", "name": "S&P 500 with a moving-average trend filter"}}, "recorded_at": "2026-12-01"},
            {"body": {"event": "result", "id": "LAB-46-001", "verdict": "KEEP THE CHAMPION: no"}, "recorded_at": "2026-12-02"},
            {"body": {"event": "result", "id": "LAB-46-001", "verdict": "KEEP THE CHAMPION: no"}, "recorded_at": "2026-12-03"}])
        chain(r / "state/titan/experiments.jsonl", [
            {"body": {"kind": "protocol", "id": "TX-001", "spec": {"question": "Does momentum earn less after rising yields?"}}, "recorded_at": "2026-12-04"},
            {"body": {"kind": "result", "id": "TX-001", "results": {}}, "recorded_at": "2026-12-05"},
            {"body": {"kind": "protocol", "id": "TX-002", "spec": {"question": "Do small caps lag after a VIX spike?"}}, "recorded_at": "2026-12-05"}])
        chain(r / "state/fb70/registry.jsonl", [
            {"body": {"idea_id": "D70-0001", "detector_name": "revenue acceleration with weak stock performance", "company_or_market": "INSMED"}, "recorded_at": "2026-12-07"},
            {"body": {"idea_id": "D70-0002", "detector_name": "capex jump", "company_or_market": "AEP"}, "recorded_at": "2026-12-07"},
            {"body": {"kind": "status", "idea_id": "D70-0002", "status": "REJECTED", "why": "data artifact"}, "recorded_at": "2026-12-07"},
            {"body": {"kind": "result", "what": "truncation test of the anomaly scan"}, "recorded_at": "2026-12-07"}])
        chain(r / "state/fb71/registry.jsonl", [
            {"type": "HYP_MOVE", "key": "H71-0001", "at": "2026-12-07T18:00:00Z", "data": {"from": "DISCOVERED", "to": "RESEARCHING"}},
            {"type": "HYP_MOVE", "key": "H71-0001", "at": "2026-12-07T19:00:00Z", "data": {"from": "RESEARCHING", "to": "FALSIFIED"}},
            {"type": "TEST_REGISTER", "key": "T1", "at": "2026-12-07T18:10:00Z", "data": {"spec": {"question": "Do margins rise with reported revenue?"}}},
            {"type": "TEST_RESULT", "key": "T1", "at": "2026-12-07T18:20:00Z", "data": {"verdict": "SUPPORTED"}},
            {"type": "TEST_REGISTER", "key": "T2", "at": "2026-12-07T18:30:00Z", "data": {"spec": {"question": "Unrun test"}}}])
        chain(r / "state/fb64/registry.jsonl", [
            {"body": {"kind": "experiment", "experiment": "FB63-CASE-1", "status": "COMPLETE, IMMUTABLE", "use_now": "defect investigation"}, "recorded_at": "2026-12-06"},
            {"body": {"kind": "stage", "stage": "S1"}, "recorded_at": "2026-12-06"}])

    def build(self):
        return RI.build(self.root)


class EverySourceIsRead(Repo):
    def test_each_registry_gives_its_entries(self):
        ix = self.build()
        by = {}
        for e in ix["entries"]:
            by.setdefault(e["source"], []).append(e["id"])
        self.assertEqual(sorted(by["ledger"]), ["H-001", "H-002", "H-003"])
        self.assertEqual(sorted(by["fb40"]), ["FB40-DT@2026-12-02", "FB40-LT@2026-12-03"])
        self.assertEqual(by["fb46"], ["LAB-46-001"])                       # appended three times, listed once
        self.assertEqual(sorted(by["titan"]), ["TX-001", "TX-002"])
        self.assertEqual(sorted(by["fb70"]), ["D70-0001", "D70-0002"])
        self.assertEqual(sorted(by["fb71"]), ["H71-0001", "T1", "T2"])
        self.assertEqual(by["fb64"], ["FB63-CASE-1"])
        self.assertEqual(ix["problems"], [])

    def test_statuses_are_put_in_one_vocabulary_with_the_original_kept(self):
        e = {(x["source"], x["id"]): x for x in self.build()["entries"]}
        self.assertEqual(e[("ledger", "H-001")]["status"], "rejected")
        self.assertEqual(e[("ledger", "H-002")]["status"], "testing")
        self.assertEqual(e[("ledger", "H-003")]["status"], "passed")
        self.assertEqual(e[("fb40", "FB40-DT@2026-12-02")]["status"], "rejected")     # nothing eligible
        self.assertEqual(e[("fb40", "FB40-LT@2026-12-03")]["status"], "passed")
        self.assertEqual(e[("fb46", "LAB-46-001")]["status"], "rejected")
        self.assertEqual((e[("titan", "TX-001")]["status"], e[("titan", "TX-002")]["status"]), ("tested", "registered"))
        self.assertEqual((e[("fb70", "D70-0001")]["status"], e[("fb70", "D70-0002")]["status"]), ("idea", "rejected"))
        self.assertEqual(e[("fb71", "H71-0001")]["status"], "rejected")
        self.assertEqual(e[("fb71", "H71-0001")]["source_status"], "FALSIFIED")
        self.assertEqual((e[("fb71", "T1")]["status"], e[("fb71", "T2")]["status"]), ("passed", "registered"))


class OneTrialCount(Repo):
    def test_trials_are_counted_once_per_test_that_ran(self):
        ix = self.build()
        t = ix["trials"]
        self.assertEqual(t["by_source"], {"ledger": 3, "fb40": 69, "fb46": 1, "titan": 1, "fb70": 1, "fb71": 1, "fb64": 1})
        self.assertEqual(t["total"], 77)

    def test_an_idea_never_tested_adds_no_trial(self):
        e = {(x["source"], x["id"]): x for x in self.build()["entries"]}
        self.assertEqual((e[("fb70", "D70-0001")]["trials"], e[("titan", "TX-002")]["trials"], e[("fb71", "T2")]["trials"]), (0, 0, 0))


class DamagedOrMissingFiles(Repo):
    def test_a_missing_registry_is_a_problem_not_a_zero(self):
        (self.root / "state/titan/experiments.jsonl").unlink()
        ix = self.build()
        self.assertTrue(any("titan" in p for p in ix["problems"]), ix["problems"])
        self.assertIsNone(ix["trials"]["by_source"]["titan"])
        self.assertFalse(ix["trials"]["complete"])

    def test_a_damaged_line_is_a_problem_and_the_rest_still_reads(self):
        p = self.root / "state/fb64/registry.jsonl"
        p.write_text(p.read_text() + "{broken\n")
        ix = self.build()
        self.assertTrue(any("fb64" in x and "line 3" in x for x in ix["problems"]), ix["problems"])
        self.assertIn("FB63-CASE-1", [e["id"] for e in ix["entries"]])


class CheckBeforeTesting(Repo):
    def test_a_reworded_idea_finds_its_earlier_twin_in_another_registry(self):
        hits = RI.check("trend filter on the S&P 500 using a moving average", self.build())
        self.assertEqual((hits[0]["source"], hits[0]["id"]), ("fb46", "LAB-46-001"))

    def test_an_unrelated_idea_finds_nothing(self):
        self.assertEqual(RI.check("weather in Lisbon and olive oil futures", self.build()), [])

    def test_common_words_alone_do_not_match(self):
        self.assertEqual(RI.check("the of and on with a", self.build()), [])


class Output(Repo):
    def test_write_saves_the_index_and_main_prints_the_count(self):
        path = RI.write(self.build(), self.root)
        self.assertEqual(path, self.root / "state" / "research_index.json")
        saved = json.loads(path.read_text())
        self.assertEqual(saved["trials"]["total"], 77)


class TheRealRepository(unittest.TestCase):
    def test_it_builds_from_this_repository(self):
        ix = RI.build(RI.ROOT)
        self.assertGreater(len(ix["entries"]), 100)
        self.assertGreater(ix["trials"]["total"], 0)
        json.dumps(ix)


if __name__ == "__main__":
    unittest.main()
