"""Financial Brain 71.0 (PROJECT COGNITION): the registry, the autonomy policy, the frozen benchmark, research memory,
idea critique, BOT 1 intake, BOT 3 handoffs, the research loop and its notes. Research only: nothing here trades."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAVE_PANEL = (ROOT / "state" / "fb71" / "panel.json.gz").exists()
HAVE_SEC = (ROOT / "data" / "fb68" / "sec" / "CIK0000719739.json.gz").exists()


class RegistryRules(unittest.TestCase):
    def _reg(self, d):
        from tools.fb71.registry import Registry
        return Registry(Path(d) / "r.jsonl", clock=lambda: "2026-12-07T00:00:00+00:00")

    def test_the_chain_detects_an_edited_line(self):
        with tempfile.TemporaryDirectory() as d:
            r = self._reg(d)
            hid = r.create_hypothesis({"title": "x", "economic_mechanism": "y"}, "test")
            r.move(hid, "RESEARCHING", "start")
            self.assertTrue(r.verify()["intact"])
            p = Path(d) / "r.jsonl"
            lines = p.read_text().splitlines()
            lines[0] = lines[0].replace('"test"', '"edited"')
            p.write_text("\n".join(lines) + "\n")
            self.assertFalse(self._reg(d).verify()["intact"])

    def test_no_record_may_call_an_idea_profitable_or_approved(self):
        with tempfile.TemporaryDirectory() as d:
            r = self._reg(d)
            with self.assertRaises(ValueError):
                r.create_hypothesis({"title": "a profitable rule"}, "test")
            with self.assertRaises(ValueError):
                r.append("NOTE", "k", {"text": "this is an approved strategy"})

    def test_validation_needs_a_bot3_record_and_moves_follow_the_lifecycle(self):
        with tempfile.TemporaryDirectory() as d:
            r = self._reg(d)
            hid = r.create_hypothesis({"title": "x"}, "test")
            with self.assertRaises(ValueError):
                r.move(hid, "READY FOR FORMAL TESTING", "skipping research is not allowed")
            for to in ("RESEARCHING", "PLAUSIBLE BUT UNTESTED", "READY FOR FORMAL TESTING"):
                r.move(hid, to, "step")
            with self.assertRaises(PermissionError):
                r.move(hid, "VALIDATED FOR A SPECIFIC CONTEXT", "no BOT 3 record")


class Policy(unittest.TestCase):
    def test_reserved_and_frozen_sources_are_refused(self):
        from tools.fb71 import policy
        for p in ("data/fb64/cases/FB64-C-2020-01-31-XLK/snapshot/x.json", "data/fb64/cases/FB64-B-2021-12-31-XLU/outcome/o.json", "state/fb64/registry.jsonl"):
            with self.assertRaises(PermissionError):
                policy.guard("read", str(ROOT / p))
        self.assertTrue(policy.guard("read", str(ROOT / "state" / "fb71" / "panel.json.gz")))

    def test_orders_permissions_and_writes_outside_fb71_are_refused(self):
        from tools.fb71 import policy
        for a in ("place order", "paper trade", "subscribe to a paid service", "change permission", "promote strategy"):
            with self.assertRaises(PermissionError):
                policy.guard(a)
        with self.assertRaises(PermissionError):
            policy.guard("write", str(ROOT / "state" / "strategy_config.json"))
        self.assertTrue(policy.guard("write", str(ROOT / "state" / "fb71" / "x.json")))
        self.assertEqual(policy.BUDGETS["orders"], 0)
        self.assertEqual(policy.BUDGETS["paid_services"], 0)

    def test_the_budget_stops_a_run(self):
        from tools.fb71 import policy
        b = policy.Budget(max_investigations_per_run=2)
        self.assertTrue(b.take("investigations") and b.take("investigations"))
        self.assertFalse(b.take("investigations"))
        self.assertIn("investigations budget", b.stopped)

    def test_the_code_is_research_only(self):
        code = "\n".join(f.read_text() for f in (ROOT / "tools" / "fb71").glob("*.py"))
        for w in ('"POST"', "submit_order", "place_order", "/v2/orders", "robinhood", "strategy_config.py", "halt.json", "off_switch.json"):
            self.assertNotIn(w, code)


class Benchmark(unittest.TestCase):
    def test_the_benchmark_is_frozen_and_the_held_out_set_runs_once(self):
        from tools.fb71 import bench, benchrun
        self.assertTrue(bench.check_frozen())
        runs = [json.loads(l) for l in (ROOT / "state" / "fb71" / "bench_runs.jsonl").read_text().splitlines()]
        held = [r for r in runs if r["split"] == "heldout"]
        self.assertEqual(sorted(r["system"] for r in held), ["fb68", "fb71"])
        with self.assertRaises(SystemExit):
            benchrun.run("heldout")

    def test_the_baseline_does_not_see_fb71_notes(self):
        from tools.fb71 import benchrun
        it = {"prompt": "Why could a company's stock fall even when earnings rise?"}
        out = benchrun.answer_fb68(it)
        self.assertFalse(any(t.startswith(("H71-", "INV71-", "HQ", "Financial Brain 71.0")) for t in out["retrieved"]))


@unittest.skipUnless(HAVE_PANEL, "FB71 panel not built")
class Evidence(unittest.TestCase):
    def test_share_classes_resolve_to_one_company(self):
        from tools.fb71 import evidence as E
        self.assertEqual(E.company("GOOGL")["cik"], E.company("GOOG")["cik"])

    def test_a_registered_spender_cannot_go_missing_silently(self):
        from tools.fb71 import evidence as E, mechanisms as MT
        old = MT.SPENDERS
        try:
            MT.SPENDERS = old + ["NOSUCH"]
            with self.assertRaises(ValueError):
                MT.t4()
        finally:
            MT.SPENDERS = old
        self.assertIsNotNone(E.company("GOOGL"))

    def test_fd691_shell_years_are_dropped(self):
        from tools.fb71 import evidence as E
        for cik, reg in E.fd691().items():
            c = E.panel()["companies"].get(str(cik))
            if c:
                self.assertTrue(all(e >= reg["closing"] for e in c["years"]))


class Memory(unittest.TestCase):
    def test_an_investigation_is_written_once(self):
        from tools.fb71 import memory as MEM
        rec = {f: None for f in MEM.FIELDS}
        with tempfile.TemporaryDirectory() as d:
            MEM.save("INV71-9999", rec, Path(d))
            with self.assertRaises(FileExistsError):
                MEM.save("INV71-9999", rec, Path(d))
            with self.assertRaises(ValueError):
                MEM.save("INV71-9998", {"question": "q"}, Path(d))

    @unittest.skipUnless(HAVE_PANEL, "FB71 panel not built")
    def test_a_reworded_falsified_idea_is_recalled(self):
        from tools.fb71 import memory as MEM
        from tools.fb71.registry import Registry
        r = MEM.recall("are investors too pessimistic about companies whose temporary expenses are about to decline", None, Registry())
        self.assertEqual(r["mapped_mechanism"], "temporary_expense_reversal")
        self.assertEqual(r["prior_hypotheses"][0]["status"], "FALSIFIED")


class Ideas(unittest.TestCase):
    def test_weak_ideas_are_rejected_with_their_defect(self):
        from tools.fb71 import ideas as I
        c = I.critique("buy stocks that will report strong earnings next quarter")
        self.assertIn(c["status"], ("REJECTED", "NOT READY"))
        self.assertTrue(c["defects"])

    def test_questions_map_to_mechanisms_only_when_they_match(self):
        from tools.fb71 import ideas as I
        self.assertEqual(I.from_question("Do companies whose accruals are high see earnings fall next year?")["key"], "accrual_reversal")
        self.assertIsNone(I.from_question("Why do airlines go bankrupt?"))


class Handoffs(unittest.TestCase):
    def test_anomaly_packages_are_validated(self):
        from tools.fb71 import handoff as H
        now = datetime(2026, 12, 7, tzinfo=timezone.utc)
        good = {"id": "AN-1", "contract": "FD-ANOM-1", "as_of": "2026-12-06T00:00:00Z", "cik": 1, "anomaly": "x", "kind": "data defect",
                "records": [{"accession": "0000000001-26-000001"}], "verification": {"passed": True}, "usable_from": "2026-12-01"}
        self.assertEqual(H.validate_anomaly(good, now), [])
        self.assertTrue(H.validate_anomaly({**good, "records": [{"value": 1}]}, now))
        self.assertTrue(H.validate_anomaly({**good, "verification": {"passed": False}}, now))
        self.assertTrue(H.validate_anomaly({**good, "as_of": (now - timedelta(days=90)).isoformat()}, now))
        self.assertTrue(H.validate_anomaly({k: v for k, v in good.items() if k != "records"}, now))

    def test_consensus_rows_without_an_estimate_are_rejected_not_guessed(self):
        from tools.fb71 import handoff as H
        c = H.intake_consensus(datetime.now(timezone.utc))
        if not c["accepted"] and not c["rejected"]:
            self.skipTest("no consensus files")
        self.assertTrue(all("unsupported" in r["why"] or "stale" in r["why"] or "provenance" in r["why"] for r in c["rejected"]))
        self.assertTrue(all(a["item_id"] for a in c["accepted"]))

    def test_bot3_handoffs_carry_the_required_fields_and_controls(self):
        for p in (ROOT / "state" / "fb71" / "handoffs").glob("*.json"):
            d = json.loads(p.read_text())
            for k in ("id", "mechanism", "target_universe", "horizon", "signal", "expected_observations", "risks", "confounders", "falsification", "sources", "status"):
                self.assertTrue(d.get(k), f"{p.name}: {k}")
            self.assertEqual(d["status"], "READY FOR FORMAL TESTING")
            self.assertTrue(any("point-in-time universe" in c for c in d["required_controls"]))
            self.assertTrue(any("after realistic costs" in c for c in d["required_controls"]))


class Bot1Ideas(unittest.TestCase):
    def test_every_fd70_verdict_has_a_reason_and_no_kept_idea_failed_its_recheck(self):
        p = ROOT / "state" / "fb71" / "fd70_review.json"
        if not p.exists():
            self.skipTest("no FD-70 review")
        d = json.loads(p.read_text())
        self.assertEqual(sum(d["by_verdict"].values()), d["ideas_reviewed"])
        for v in d["verdicts"]:
            self.assertIn(v["verdict"], ("KEEP", "NEEDS DATA", "REJECT"))
            self.assertTrue(v["why"])
            if v["verdict"] == "KEEP":
                self.assertEqual(v["recheck"]["disagree"], 0)
                self.assertFalse(v["artifacts"])

    def test_a_listing_and_a_collapse_are_not_signals(self):
        from tools.fb71 import bot1ideas as B
        base = {"detector": "A01", "metrics": {"rev_growth": [0.31, -0.70]}, "available_source_evidence": [], "cutoff": "2026-11-29"}
        self.assertTrue(any("base effect" in a for a in B.artifacts(base)))
        self.assertTrue(B.recent_listing({"identity": {"operating_from": "2025-01-14"}, "cutoff": "2026-11-29"}))
        self.assertIsNone(B.recent_listing({"identity": {"operating_from": "2012-12-14"}, "cutoff": "2026-11-29"}))


class OfficialRecords(unittest.TestCase):
    def test_the_official_registry_is_intact_and_nothing_is_validated(self):
        from tools.fb71.registry import Registry
        r = Registry()
        if not r.events:
            self.skipTest("no registry")
        self.assertTrue(r.verify()["intact"])
        self.assertFalse(any(h["status"] == "VALIDATED FOR A SPECIFIC CONTEXT" for h in r.hypotheses().values()))
        regd = {e["key"]: e["seq"] for e in r.of_type("TEST_REGISTER")}
        for e in r.of_type("TEST_RESULT"):
            self.assertLess(regd[e["key"]], e["seq"], f"{e['key']} result recorded before its registration")

    def test_every_hypothesis_has_the_thirteen_fields_and_a_note(self):
        from tools.fb71.registry import Registry
        from tools.fb71.notes import hyp_name
        need = ["original_intuition", "economic_mechanism", "financial_concepts", "supporting_evidence", "alternative_explanations", "works_when", "fails_when",
                "confounders", "data_requirements", "testable_prediction", "falsification_criteria", "strategy_family", "originality"]
        for h in Registry().hypotheses().values():
            for f in need:
                self.assertTrue(h.get(f), f"{h['id']}: {f}")
            self.assertTrue((ROOT / "Research" / "Cognition" / "Hypotheses" / f"{hyp_name(h)}.md").exists(), h["id"])

    def test_every_graph_edge_has_evidence_and_a_level(self):
        p = ROOT / "state" / "fb71" / "graph.json"
        if not p.exists():
            self.skipTest("no graph")
        for e in json.loads(p.read_text())["edges"]:
            self.assertIn(e["level"], ("MEASURED", "DOCUMENTED", "ANECDOTE", "HYPOTHESISED", "REJECTED"))
            self.assertTrue(e["evidence"] and e["refs"], e["relation"])


@unittest.skipUnless(HAVE_SEC, "raw SEC archive not present")
class Answers(unittest.TestCase):
    def test_a_claim_is_checked_against_the_filing(self):
        from tools.fb71 import qa
        a = qa.answer("Claim to check: SVB Financial's unrealized held-to-maturity losses were small relative to its equity at the end of 2022.")
        self.assertEqual(a["verdict"], "CONTRADICTED")
        self.assertAlmostEqual(a["value"], -0.947, places=2)

    def test_history_uses_only_what_was_filed_by_the_date(self):
        from tools.fb71 import qa
        a = qa.answer("As of 2017-03-31, what was HCA Healthcare's latest annual revenue?")
        self.assertEqual(a["period_end"], "2016-12-31")
        self.assertTrue(all(x["filed"] <= "2017-03-31" for x in a["evidence"]))


@unittest.skipUnless(HAVE_PANEL, "FB71 panel not built")
class Loop(unittest.TestCase):
    def test_a_bounded_run_on_a_scratch_registry(self):
        from tools.fb71 import loop as L
        from tools.fb71.registry import Registry
        with tempfile.TemporaryDirectory() as d:
            reg = Registry(Path(d) / "r.jsonl")
            r = L.run(2, reg, Path(d) / "inv")
            self.assertEqual(len(r["investigations"]), 2)
            self.assertIn("budget", r["stopped"])
            self.assertTrue(reg.verify()["intact"])
            recs = list((Path(d) / "inv").glob("INV71-*.json"))
            self.assertEqual(len(recs), 2)
            rec = json.loads(recs[0].read_text())
            self.assertEqual(len(rec["reasoning_chain"]), 14)


if __name__ == "__main__":
    unittest.main()
