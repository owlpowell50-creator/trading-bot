"""Financial Brain 64.0-65.0: protocol, selection order, freezing, licensed-data stripping, the 63.1 status checks."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

from tools.fb64 import protocol as PR

ROOT = Path(__file__).resolve().parents[1]


class Protocol(unittest.TestCase):
    def test_cohorts_are_chronological_and_purged(self):
        from tools.fb631 import strategy as ST
        a, b, c = (PR.COHORTS[k]["dates"] for k in "ABC")
        self.assertLess(ST.horizon_end(date.fromisoformat(a[-1])), b[0])
        self.assertLess(ST.horizon_end(date.fromisoformat(b[-1])), c[0])
        fb631 = json.loads((ROOT / "data/fb631/protocol.json").read_text())["decision_dates"]
        self.assertFalse(set(a + b + c) & set(fb631), "FB64 dates must not repeat FB63.1's")

    def test_at_most_100_cases_and_two_sectors_ineligible_with_a_reason(self):
        n = sum(len(PR.cases_of(k)) for k in PR.COHORTS)
        self.assertLessEqual(n, 100)
        self.assertEqual(len(PR.SECTORS), 11)
        self.assertEqual(set(PR.INELIGIBLE), {"XLF", "XLRE"})
        from tools.fb63 import fetch as FX
        mapped = {etf for _, _, etf in FX.SECTOR_ETF}
        self.assertEqual(mapped, set(PR.SECTORS) - set(PR.INELIGIBLE))     # every eligible sector exists in BOT 3's SIC map

    def test_selection_order_is_fixed_by_the_ticker_list_alone(self):
        from tools.fb64 import select as SE
        k1 = SE.order_key("2019-06-28", "XLK", "AAPL")
        self.assertEqual(k1, SE.order_key("2019-06-28", "XLK", "AAPL"))
        self.assertNotEqual(k1, SE.order_key("2019-06-28", "XLV", "AAPL"))
        self.assertNotEqual(k1, SE.order_key("2019-12-31", "XLK", "AAPL"))

    def test_the_question_and_the_expected_result_are_written_before_selection(self):
        b = PR.body()
        self.assertIn("H-FB64-1", b["pre_registered"])
        self.assertIn("expected to approve no buy", b["pre_registered"]["expected_decisions"])
        self.assertIn("using cohort B to tune anything", b["not_allowed"])


class Freezing(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = (PR.DATA, PR.PROTO, PR.REGISTRY)
        PR.DATA, PR.PROTO, PR.REGISTRY = self.tmp / "data", self.tmp / "data" / "protocol.json", self.tmp / "registry.jsonl"

    def tearDown(self):
        PR.DATA, PR.PROTO, PR.REGISTRY = self.saved
        shutil.rmtree(self.tmp)

    def test_freeze_once_and_detect_changes(self):
        b = PR.freeze()
        self.assertTrue(PR.check()["ok"])
        with self.assertRaises(SystemExit):
            PR.freeze()
        P = json.loads(PR.PROTO.read_text())
        P["cohorts"]["B"]["dates"].append("2022-06-30")                     # a silent edit after the freeze
        PR.PROTO.write_text(json.dumps(P))
        self.assertFalse(PR.check()["config_intact"])
        self.assertEqual(PR.registry()[-1]["body"]["kind"], "protocol_frozen")
        from tools.fb46.common import chain_verify
        self.assertTrue(chain_verify(PR.REGISTRY)[0])
        self.assertEqual(b["quant_source_sha256"]["trades.jsonl.gz"], PR.sha_file(ROOT / "data/fb631/strategy/trades.jsonl.gz"))

    def test_decision_code_cannot_be_amended(self):
        PR.freeze()
        with self.assertRaises(SystemExit):
            PR.amend(["tools/fb631/strategy.py"], "engineering", "x", "y")


class Licensed(unittest.TestCase):
    def test_raw_prices_are_ignored_by_git_so_the_intermediate_seals_never_commit_them(self):
        import subprocess
        for f in ("data/fb64/cases/FB64-B-2019-06-28-XLK/snapshot/prices_AAPL.csv", "data/fb64/cases/FB64-B-2019-06-28-XLK/outcome/prices_SPY.csv"):
            self.assertEqual(subprocess.run(["git", "check-ignore", "-q", f], cwd=ROOT).returncode, 0, f)
        self.assertNotEqual(subprocess.run(["git", "check-ignore", "-q", "data/fb64/cases/X/decision/decision.json"], cwd=ROOT).returncode, 0)
        from tools.fb64 import pipeline as PL
        import os
        old = os.environ.pop("GITHUB_ACTIONS", None)
        try:
            self.assertIn("nothing committed", PL.seal("test"))
        finally:
            if old is not None:
                os.environ["GITHUB_ACTIONS"] = old

    def test_strip_removes_only_raw_prices(self):
        from tools.fb64 import pipeline as PL
        tmp = Path(tempfile.mkdtemp())
        try:
            base = tmp / "data" / "fb64"
            for sub in ("snapshot", "outcome"):
                d = base / "cases" / "FB64-A-2017-03-31-XLK" / sub
                d.mkdir(parents=True)
                (d / "prices_AAPL.csv").write_text("x")
                (d / "MANIFEST.json").write_text("{}")
            (base / "cases" / "FB64-A-2017-03-31-XLK" / "snapshot" / "sec_companyfacts.json.gz").write_text("x")
            gone = PL.strip_licensed(base)
            self.assertEqual(len(gone), 2)
            left = sorted(p.name for p in base.rglob("*") if p.is_file())
            self.assertEqual(left, ["MANIFEST.json", "MANIFEST.json", "sec_companyfacts.json.gz"])
        finally:
            shutil.rmtree(tmp)

    def test_pipeline_refuses_bot3_modules_pointed_at_another_folder(self):
        import os
        from tools.fb631 import cohort as CO
        from tools.fb64 import pipeline as PL
        if str(CO.DATA) == str(PR.DATA):
            self.skipTest("this process already points BOT 3's pipeline at data/fb64")
        old = os.environ.get("FB631_DATA")
        try:
            with self.assertRaises(SystemExit):
                PL.env()
        finally:
            if old is None:
                os.environ.pop("FB631_DATA", None)
            else:
                os.environ["FB631_DATA"] = old


class Status631(unittest.TestCase):
    def test_the_preserved_63_0_case_is_intact(self):
        from tools.fb64 import status631 as S
        r = S.preserved_63_0()
        self.assertTrue(r["intact"], r["changed_or_missing"])
        self.assertGreater(r["files_checked"], 20)

    def test_spac_values_come_from_bot1_and_differ_from_the_shell(self):
        from tools.fb64 import status631 as S
        r = S.spac()
        self.assertTrue(r["ok"])
        self.assertEqual(r["first_filed"]["value"], 3202748)
        self.assertEqual(r["latest_before_decision"]["value"], -102493000)


class Selection(unittest.TestCase):
    def test_a_stratum_before_its_sector_fund_existed_is_ineligible_with_a_reason(self):
        from tools.fb64 import select as SE
        self.assertIn("began trading 2018-06-19", SE.ineligible_why("2017-03-31", "XLC"))
        self.assertIsNone(SE.ineligible_why("2018-12-31", "XLC"))            # cohort B is unaffected
        self.assertIsNone(SE.ineligible_why("2017-03-31", "XLK"))
        self.assertIn("SIC 6000-6799", SE.ineligible_why("2019-06-28", "XLF"))
        self.assertTrue(all(d >= SE.FUND_START["XLC"] for d in PR.COHORTS["B"]["dates"] + PR.COHORTS["C"]["dates"]))

    def test_the_amendment_is_recorded_and_the_protocol_still_checks(self):
        a = json.loads((PR.DATA / "amendments.json").read_text())
        self.assertTrue(any("tools/fb64/select.py" in x["files"] for x in a))
        self.assertTrue(PR.check()["ok"])


def _case(root: Path, cid: str, excess: float, fund: str = "NEUTRAL", tech: str = "NEUTRAL", ok: bool = True):
    d = root / cid
    (d / "snapshot").mkdir(parents=True)
    (d / "snapshot" / "MANIFEST.json").write_text("{}")
    (d / "snapshot" / "selection.json").write_text(json.dumps({"picked": {"symbol": "T" + cid[-3:]}}))
    (d / "decision").mkdir()
    (d / "decision" / "decision.json").write_text(json.dumps({"protocol_decision": "NO TRADE", "company": {"symbol": "X"},
        "decision": {"final_engine_decision": "NO TRADE", "stances": {"fundamental": fund, "technical": tech},
                     "risk_review": {"decision": "APPROVE (paper only)", "checks": []}}, "comparison_cio_630": {"final_engine_decision": "NO TRADE"}}))
    (d / "results").mkdir()
    (d / "results" / "simulation.json").write_text(json.dumps({"counterfactual_candidate_order": {"excess": excess, "return": excess}}))
    (d / "results" / "audit.json").write_text(json.dumps({"process": "GOOD", "quality": "good process, positive outcome",
        "checks": [{"n": n, "result": "PASS" if (ok or n != "A8") else "FAIL"} for n in ("A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8")]}))
    return {"subject": cid, "verdict": "PASS", "checks": [{"check": f"S{i} x", "result": "PASS"} for i in range(1, 7)]}


try:
    import numpy  # noqa: F401
    HAVE_NUMPY = True
except ImportError:           # the bots' bare Python 3.11 has no numpy; the FB64 statistics run in the FB64 workflow, which installs it
    HAVE_NUMPY = False


@unittest.skipUnless(HAVE_NUMPY, "numpy not installed")
class Report(unittest.TestCase):
    def _run(self, rows):
        from tools.fb64 import report as R
        tmp = Path(tempfile.mkdtemp())
        try:
            cases = tmp / "cases"
            ind = [_case(cases, *r) for r in rows]
            (tmp / "ind.json").write_text(json.dumps({"cases": ind, "summary": {"fail": 0}}))
            old = R.CASES, R.INDEP
            R.CASES, R.INDEP = cases, tmp / "ind.json"
            try:
                return R.build()
            finally:
                R.CASES, R.INDEP = old
        finally:
            shutil.rmtree(tmp)

    def test_small_groups_are_inconclusive_and_failed_simulations_are_not_valid(self):
        rows = [(f"FB64-B-2019-06-28-X{i:02d}", 0.01 * i) for i in range(8)]
        rows += [("FB64-B-2019-12-31-S01", 0.3, "SUPPORTIVE", "SUPPORTIVE"), ("FB64-B-2019-12-31-S02", 0.9, "SUPPORTIVE", "SUPPORTIVE", False)]
        r = self._run(rows)
        self.assertEqual(r["H-FB64-1"]["verdict"], "INCONCLUSIVE")
        self.assertEqual(r["H-FB64-1"]["supportive"], 1)                 # the case whose simulation failed A8 is not an observation
        self.assertEqual(r["cohort_B"]["reliability"]["valid_observations"], 9)
        self.assertEqual(r["cohort_B"]["reliability"]["corporate_action_or_execution_errors"], ["FB64-B-2019-12-31-S02"])
        self.assertIn("no approved buy", r["strategy_performance"])

    def test_the_preregistered_test_is_deterministic_and_finds_a_planted_difference(self):
        rows = [(f"FB64-B-2019-06-28-O{i:02d}", -0.05 + 0.01 * (i % 5)) for i in range(10)]
        rows += [(f"FB64-B-2019-12-31-S{i:02d}", 0.40 + 0.01 * i, "SUPPORTIVE", "SUPPORTIVE") for i in range(6)]
        a, b = self._run(rows)["H-FB64-1"], self._run(rows)["H-FB64-1"]
        self.assertEqual(a["p_value"], b["p_value"])
        self.assertEqual(a["verdict"], "SUPPORTED (higher)")
        self.assertLess(a["p_value"], 0.01)
        self.assertLess(a["ci95_others"][1], a["ci95_supportive"][0])

    def test_mistakes_separate_process_from_outcome_and_challengers_promote_nothing(self):
        from tools.fb64 import improve as IM, report as R
        rows = [("FB64-A-2017-03-31-XLK", 0.25), ("FB64-A-2017-03-31-XLV", -0.02)]
        tmp = Path(tempfile.mkdtemp())
        try:
            cases = tmp / "cases"
            ind = [_case(cases, *r) for r in rows]
            rr = json.loads((cases / rows[1][0] / "decision" / "decision.json").read_text())
            rr["decision"]["risk_review"] = {"decision": "REJECT", "checks": [{"n": 5, "check": "Position size within limits", "result": "FAIL",
                                                                                 "detail": "risk 500.86 USD vs limit 500.00"}]}
            (cases / rows[1][0] / "decision" / "decision.json").write_text(json.dumps(rr))
            (tmp / "ind.json").write_text(json.dumps({"cases": ind}))
            old = R.CASES, R.INDEP
            R.CASES, R.INDEP = cases, tmp / "ind.json"
            try:
                r = IM.build()
            finally:
                R.CASES, R.INDEP = old
        finally:
            shutil.rmtree(tmp)
        per = r["mistakes"]["A"]["per_case"]
        self.assertEqual([m["kind"] for m in per[rows[0][0]]], ["OUTCOME ONLY"])     # a missed gain is not a process error
        self.assertEqual([m["class"] for m in per[rows[1][0]]], ["RISK_SIZE_VETO"])
        self.assertEqual(r["mistakes"]["A"]["recurring"], [])                         # one case is not a pattern
        self.assertTrue(all("promot" not in c["status"].lower() or "not promoted" in c["status"].lower() for c in r["challengers"]))
        self.assertIn("RESERVED", r["cohort_C"])


if __name__ == "__main__":
    unittest.main()


# ------------------------------------------------------------------------------------------------ isolation (INC-71-001)
# No test in this module may write inside the repository: tests/_isolation.py raises at the attempt.
import sys as _sys  # noqa: E402
from pathlib import Path as _P  # noqa: E402
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import _isolation  # noqa: E402
setUpModule, tearDownModule = _isolation.module_guard(__name__)
