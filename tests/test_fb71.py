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
            self.assertTrue(d["status"] == "READY FOR FORMAL TESTING" or d.get("withdrawn"), f"{p.name}: a handoff that left READY must say why")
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


class FB711(unittest.TestCase):
    def test_the_fb72_review_maths_and_refusal(self):
        import hashlib, json as _j
        from unittest import mock
        from tools.fb71 import fb72review as RV
        x = [0.01, -0.02, 0.03, 0.0, 0.015, -0.005, 0.02, -0.01, 0.005, 0.012]
        r = RV.nw_t(x, lags=0)
        m = sum(x) / len(x)
        sd = (sum((v - m) ** 2 for v in x) / len(x)) ** 0.5
        self.assertAlmostEqual(r["t"], m / (sd / len(x) ** 0.5), places=9)
        self.assertAlmostEqual(RV.max_drawdown([0.1, -0.5, 0.2]), -0.5, places=9)
        self.assertEqual(RV.holm({"a": 0.01, "b": 0.04, "c": 0.03}), {"a": 0.03, "c": 0.06, "b": 0.06})
        prev, recs = "0" * 64, []
        for i in range(3):
            rec = {"seq": i + 1, "recorded_at": "t", "by": "x", "kind": "k", "body": {"i": i}, "prev": prev}
            rec["hash"] = hashlib.sha256((prev + RV._canon({k: rec[k] for k in ("seq", "recorded_at", "by", "kind", "body")})).encode()).hexdigest()
            prev = rec["hash"]
            recs.append(rec)
        good = "\n".join(_j.dumps(r_) for r_ in recs).encode()
        recs[1]["body"] = {"i": 99}
        bad = "\n".join(_j.dumps(r_) for r_ in recs).encode()
        with mock.patch.object(RV, "blob", return_value=good):
            self.assertTrue(RV.r1({})[1])
        with mock.patch.object(RV, "blob", return_value=bad):
            self.assertFalse(RV.r1({})[1])
        with mock.patch.object(RV, "_git", side_effect=RV.subprocess.CalledProcessError(128, "git")):
            with self.assertRaises(RV.Missing) as cm:
                RV.ref_commit()
            self.assertIn("git fetch origin", str(cm.exception))

    def test_lessons_are_complete_and_harvesting_is_idempotent(self):
        import shutil
        from tools.fb71 import lessons as LS
        from tools.fb71.registry import Registry
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(ROOT / "state" / "fb71" / "registry.jsonl", Path(d) / "r.jsonl")
            r = Registry(Path(d) / "r.jsonl")
            LS.harvest(r)
            n = len(r.of_type("LESSON"))
            self.assertEqual(LS.harvest(r)["new"], 0)
            self.assertEqual(len(r.of_type("LESSON")), n)
            for L in LS.all_lessons(r):
                for f in ("what_happened", "why", "explanation_status", "do_differently", "enforced_by", "applies_to"):
                    self.assertTrue(L.get(f), f"{L['key']}: {f}")

    @unittest.skipUnless(HAVE_PANEL, "FB71 panel not built")
    def test_a_restructuring_question_retrieves_the_falsified_restructuring_lesson(self):
        from tools.fb71 import lessons as LS
        from tools.fb71.registry import Registry
        got = [x["key"] for x in LS.relevant({"kind": "mechanism", "question": "Do margins recover after a restructuring year?"}, Registry())]
        self.assertIn("fb71:falsified:H71-0001", got)

    def test_challenges_and_causal_links_were_registered_with_probabilities_before_results(self):
        from tools.fb71.registry import Registry
        r = Registry()
        regd = {e["key"]: e for e in r.of_type("TEST_REGISTER")}
        for e in r.of_type("TEST_RESULT"):
            if e["data"].get("kind") == "challenge":
                self.assertLess(regd[e["key"]]["seq"], e["seq"])
                self.assertTrue(0 < e["data"]["p_survive"] < 1)
            if e["data"].get("kind") == "causal chain":
                self.assertLess(regd[e["key"]]["seq"], e["seq"])
                for lid, x in e["data"]["result"].items():
                    self.assertIn(x["level"], ("MEASURED RELATIONSHIP", "DOCUMENTED MECHANISM", "SPECULATIVE"), lid)

    def test_brier_and_the_stated_set(self):
        from tools.fb71 import calibration as C
        self.assertAlmostEqual(C.brier([(1.0, 1), (0.0, 0)]), 0.0)
        self.assertAlmostEqual(C.brier([(0.5, 1), (0.5, 0)]), 0.25)
        p = ROOT / "state" / "fb71" / "calibration.json"
        if p.exists():
            d = json.loads(p.read_text())
            self.assertEqual(d["stated_beforehand"]["n"], len(d["stated_beforehand"]["rows"]))
            for f in d["forward_journal"]:
                self.assertTrue(0 < f["p"] < 1 and f["due"] and f["rule"])

    @unittest.skipUnless(HAVE_PANEL, "FB71 panel not built")
    def test_intuition_needs_a_signal_and_positioning_never_guesses(self):
        from tools.fb71 import frameworks as F
        self.assertEqual(F.apply("positioning", "MSFT")["status"], "INSUFFICIENT EVIDENCE")
        self.assertIsNone(F.translate({"framework": "fear_and_greed", "status": "NO SIGNAL", "findings": [], "missing": []}).get("competing_hypotheses"))
        t = F.translate({"framework": "competitive_advantage", "status": "SIGNAL", "company": "X", "findings": ["f"], "missing": []})
        self.assertTrue(t["competing_hypotheses"] and t["measurable_prediction"] and t["invalidated_if"])

    @unittest.skipUnless(HAVE_PANEL, "FB71 panel not built")
    def test_the_lab_has_ten_perspectives_and_says_it_is_not_independent(self):
        from tools.fb71 import perspectives as P
        self.assertEqual(len(P.PERSPECTIVES) + 1, 10)
        self.assertIn("not independent", P.LABEL)
        o = P.lab("MSFT", save=False)
        self.assertTrue(all(v["stance"] in ("SUPPORTS", "OPPOSES", "UNCERTAIN") and v["method"] for v in o["perspectives"].values()))

    @unittest.skipUnless(HAVE_PANEL, "FB71 panel not built")
    def test_one_off_items_are_measured_against_the_usual_level(self):
        from tools.fb71 import evidence as E
        o = E.abnormal_oneoff(E.company("SOLV"), "2025-12-31")
        self.assertGreater(o["largest_share_of_assets"], 0.05)

    def test_the_sealed_harness_refuses_out_of_order_and_repeated_runs(self):
        import hashlib
        from tools.fb71 import sealed as S
        old = S.SD
        try:
            with tempfile.TemporaryDirectory() as d:
                S.SD = Path(d)
                q = Path(d) / "q.json"
                q.write_text(json.dumps({"version": 1, "items": []}))
                sha = hashlib.sha256(q.read_bytes()).hexdigest()
                S.freeze("t")
                import time
                time.sleep(1.1)
                S.commit(sha, "k", "test")
                with self.assertRaises(SystemExit):  # committed after the freeze
                    S.run("t", str(q), systems=("null",))
                with self.assertRaises(SystemExit):  # a freeze is never overwritten
                    S.freeze("t")
        finally:
            S.SD = old

    def test_proposals_carry_every_required_field(self):
        for p in (ROOT / "state" / "fb71" / "proposals").glob("*.json"):
            d = json.loads(p.read_text())
            for f in ("economic_mechanism", "relevant_market", "testable_prediction", "required_data", "investment_horizon", "alternative_explanations",
                      "falsification", "expected_limitations", "transaction_costs", "risk_considerations", "not_claimed"):
                self.assertTrue(d.get(f), f"{p.name}: {f}")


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


class Isolation(unittest.TestCase):
    """Regression tests for incident INC-71-001 (a self-test wrote state/fb71/lab/MSFT.json)."""

    def test_the_guard_refuses_every_kind_of_write_inside_the_repository(self):
        import os, shutil
        import _isolation as ISO
        probe = ROOT / "state" / "fb71" / "_isolation_probe.json"
        real = ROOT / "state" / "fb71" / "registry.jsonl"
        before = real.read_bytes()
        with ISO.expected_violation() as ev:
            for attempt in (lambda: probe.write_text("x"), lambda: open(real, "a"), lambda: os.remove(real), lambda: os.rename(real, str(real) + ".x"),
                            lambda: (ROOT / "state" / "fb71" / "_probe_dir").mkdir(), lambda: shutil.copyfile(real, probe),
                            lambda: os.open(str(probe), os.O_WRONLY | os.O_CREAT)):
                with self.assertRaises(ISO.IsolationError):
                    attempt()
        self.assertEqual(len(ev.caught), 7)
        self.assertFalse(probe.exists())
        self.assertFalse((ROOT / "state" / "fb71" / "_probe_dir").exists())
        self.assertEqual(real.read_bytes(), before)

    def test_code_that_catches_exception_cannot_swallow_the_refusal(self):
        import _isolation as ISO
        with ISO.expected_violation():
            with self.assertRaises(ISO.IsolationError):
                try:
                    (ROOT / "state" / "fb71" / "_isolation_probe.json").write_text("x")
                except Exception:  # noqa: BLE001 - what a production error handler would do
                    self.fail("the refusal was swallowed")

    def test_reading_and_temporary_files_stay_free(self):
        self.assertTrue((ROOT / "state" / "fb71" / "registry.jsonl").read_text())
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "x.json").write_text("{}")
            self.assertEqual((Path(d) / "x.json").read_text(), "{}")

    @unittest.skipUnless(HAVE_PANEL, "FB71 panel not built")
    def test_the_incident_cannot_recur_the_lab_with_default_arguments_is_refused(self):
        import _isolation as ISO
        from tools.fb71 import perspectives as P
        target = ROOT / "state" / "fb71" / "lab" / "MSFT.json"
        with ISO.expected_violation() as ev:
            with self.assertRaises(ISO.IsolationError):
                P.lab("MSFT")               # exactly what the FB71.1 test did on 7 Dec 2026
        self.assertTrue(any(v["path"].startswith("state/fb71/lab") for v in ev.caught))   # stopped at the first touch of the lab folder
        self.assertFalse(target.exists())

    def test_the_audit_finds_a_planted_write_and_passes_a_clean_tree(self):
        from tools.fb71 import isolation as IA
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "tests").mkdir()
            (root / "state").mkdir()
            (root / "tests" / "test_dirty.py").write_text(
                "import unittest, pathlib\nR = pathlib.Path(__file__).resolve().parents[1]\n"
                "class T(unittest.TestCase):\n    def test_w(self):\n        (R / 'state' / 'leak.json').write_text('x')\n")
            (root / "tests" / "test_clean.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_r(self):\n        self.assertTrue(True)\n")
            dirty = IA.audit(["test_dirty"], root=root)
            self.assertEqual([w["path"] for w in dirty["writes_inside_repository"]], ["state/leak.json"])
            self.assertEqual(dirty["writes_inside_repository"][0]["test"], "test_dirty.T.test_w")
            self.assertEqual([c["path"] for c in dirty["working_tree_changed"]], ["state/leak.json"])
            (root / "state" / "leak.json").unlink()
            clean = IA.audit(["test_clean"], root=root)
            self.assertFalse(clean["writes_inside_repository"] or clean["working_tree_changed"])


# ------------------------------------------------------------------------------------------------ isolation (INC-71-001)
# No test in this module may write inside the repository: tests/_isolation.py raises at the attempt.
import sys as _sys  # noqa: E402
from pathlib import Path as _P  # noqa: E402
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import _isolation  # noqa: E402
setUpModule, tearDownModule = _isolation.module_guard(__name__)
