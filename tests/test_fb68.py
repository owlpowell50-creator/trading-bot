"""Financial Brain 68.0 (PROJECT ATLAS): router, sector metrics, point-in-time statements, defect registry, rejection
analysis, FB64 preservation. Every numeric check uses a public SEC figure or a case snapshot already in the repo."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAVE_SEC = (ROOT / "data" / "fb68" / "sec" / "CIK0000719739.json.gz").exists()


class Router(unittest.TestCase):
    def test_sector_profiles_follow_the_registered_sic(self):
        from tools.fb68 import router as R
        self.assertEqual(R.classify("6021")["profile"], "BANK")
        self.assertEqual(R.classify("6331")["profile"], "INSURER")
        self.assertEqual(R.classify("6798")["profile"], "REIT")
        self.assertEqual(R.classify("4911")["profile"], "UTILITY")
        self.assertEqual(R.classify("4922")["profile"], "MIDSTREAM")        # a pipeline is not a rate-regulated electric utility
        self.assertEqual(R.classify("3674")["profile"], "SEMICONDUCTOR")
        self.assertIn("gross_margin", R.classify("6021")["avoid"])

    def test_a_company_without_meaningful_revenue_gets_no_margins(self):
        from tools.fb68 import router as R
        p = R.classify("2834", {"revenue_meaningful": False})
        self.assertEqual(p["profile"], "PRE_REVENUE_BIOTECH")
        self.assertNotIn("margins", p["families"])
        self.assertIn("runway", p["families"])

    def test_questions_are_decomposed_into_methods_and_a_cutoff(self):
        from tools.fb68 import router as R
        a = R.plan("Why did this company's free cash flow deteriorate even though revenue increased?")
        self.assertIn("FCF_BRIDGE", a["intents"])
        self.assertTrue({"operating_cash_flow", "capital_expenditure"} <= set(a["metrics"]))
        b = R.plan("Why is debt considered normal for some utilities but dangerous for certain growth companies?")
        self.assertIn("LEVERAGE_BY_SECTOR", b["intents"])
        self.assertIn("UTILITY", b["profiles"])
        c = R.plan("Explain an investment thesis from 2019")
        self.assertEqual(c["historical_cutoff"], "2019-12-31")
        self.assertIn("THESIS_EVIDENCE", c["intents"])
        d = R.plan("Analyze a regional bank")
        self.assertIn("BANK", d["profiles"])
        self.assertIn("gross_margin", d["avoid"])


class Metrics(unittest.TestCase):
    def test_statements_are_point_in_time(self):
        from tools.fb68 import metrics as M
        S = M.Statements.load(1104506, "2017-09-29")                     # Insmed, the FB64 engine-error case
        filed = [r["filed"] for d in (S.dur, S.inst) for c in d.values() for r in c.values()]
        self.assertTrue(filed and max(filed) <= "2017-09-29")

    def test_pre_revenue_margins_are_suppressed_and_runway_computed(self):
        from tools.fb68 import metrics as M, router as R
        S = M.Statements.load(1104506, "2017-09-29")
        ok, why = M.revenue_meaningful(S, S.fiscal_years()[-1])
        self.assertFalse(ok)
        m = M.compute(S, R.classify("2834", {"revenue_meaningful": ok}))["metrics"]
        self.assertNotIn("net_margin", m)
        self.assertEqual(m["operating_cash_burn"]["value"], 146708000)       # 2016 operating cash flow -146.7m (10-K FY2016)
        self.assertAlmostEqual(m["runway_years"]["value"], 162591000 / 146708000, places=6)
        self.assertEqual(m["interest_coverage"]["status"], "SUPPRESSED")

    def test_a_zero_revenue_tag_is_not_picked_over_the_real_figure(self):
        from tools.fb68 import metrics as M
        S = M.Statements.load(30625, "2020-06-30")                       # Flowserve: FB64's insufficient-evidence case
        r = S.get("revenue", "2019-12-31")
        self.assertEqual(r["value"], 3944850000)
        self.assertEqual(r["concept"], "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax")

    def test_every_metric_carries_its_inputs(self):
        from tools.fb68 import metrics as M, router as R
        S = M.Statements.load(30625, "2020-06-30")
        m = M.compute(S, R.classify("3561"))["metrics"]
        for k, v in m.items():
            if v["status"] == "OK" and k != "shares_outstanding_cover":
                self.assertTrue(v["inputs"] and all(i.get("accession") for i in v["inputs"] if i), k)

    @unittest.skipUnless(HAVE_SEC, "FB68 SEC research snapshots not present")
    def test_svb_held_to_maturity_losses_nearly_equalled_its_equity(self):
        from tools.fb68 import metrics as M, router as R
        S = M.Statements.load(719739)
        m = M.compute(S, R.classify("6022"))
        self.assertEqual(m["fiscal_year"], "2022-12-31")
        x = m["metrics"]["htm_unrealized_loss_to_equity"]["value"]
        self.assertTrue(-1.0 < x < -0.85, x)                               # 10-K 2022: about 15bn of HTM losses against about 16bn of equity

    @unittest.skipUnless(HAVE_SEC, "FB68 SEC research snapshots not present")
    def test_bank_and_insurer_metrics_use_their_own_concepts(self):
        from tools.fb68 import metrics as M, router as R
        jpm = M.compute(M.Statements.load(19617), R.classify("6021"))["metrics"]
        self.assertEqual(jpm["cet1_ratio"]["status"], "NOT IN XBRL")
        self.assertGreater(jpm["net_interest_income"]["value"], 5e10)
        self.assertNotIn("gross_margin", jpm)
        pgr = M.compute(M.Statements.load(80661), R.classify("6331"))["metrics"]
        self.assertTrue(0.5 < pgr["combined_ratio_approx"]["value"] < 1.2)


class Registry(unittest.TestCase):
    def test_defects_found_in_fb64_are_in_the_registry(self):
        d = json.loads((ROOT / "state" / "fb68" / "data_defects.json").read_text())
        kinds = {(r["symbol"], x["kind"]) for r in d["rows"] for x in r["defects"]}
        self.assertIn(("HCA", "STALE_REVENUE"), kinds)
        self.assertIn(("FLS", "ZERO_REVENUE_PICKED"), kinds)
        self.assertIn(("INSM", "NO_REVENUE_REPORTED"), kinds)

    def test_rejection_analysis_covers_every_case_and_never_cohort_c(self):
        r = json.loads((ROOT / "state" / "fb68" / "rejections.json").read_text())
        self.assertEqual(r["cases"], 79)
        self.assertEqual(sum(r["decisive_gate"].values()), 79)
        self.assertFalse(any(x["case"].startswith("FB64-C-") for x in r["rows"]))

    def test_fb64_frozen_records_are_unchanged(self):
        from tools.fb68 import baseline as B
        c = B.check_fb64()
        self.assertTrue(c["ok"], c)


class RetrievalAndContradictions(unittest.TestCase):
    def test_retrieval_puts_the_company_and_the_method_first(self):
        from tools.fb68 import retrieve as RT
        docs = RT.corpus()
        a = RT.atlas("Why did this company's free cash flow deteriorate even though revenue increased? (Southern Company)", docs)
        top = [n["note"] for n in a["notes"][:2]]
        self.assertIn("Southern Co (SO)", top)
        self.assertIn("Free cash flow can fall while revenue rises", top)
        b = RT.atlas("Explain an investment thesis for Southern Company from 2019", docs)
        self.assertEqual(b["plan"]["historical_cutoff"], "2019-12-31")
        self.assertTrue(any("Southern Co (SO)" in w for w in b["warnings"]))   # the note is dated after the cutoff: said, not hidden

    def test_benchmark_is_frozen_and_atlas_beats_the_baseline(self):
        r = json.loads((ROOT / "state" / "fb68" / "benchmark.json").read_text())
        from tools.fb68 import benchmark as B
        self.assertEqual(r["frozen"]["questions_sha256"], B._qhash())
        self.assertEqual(r["frozen"]["retriever_sha256"], B._rhash())
        s = r["summary"]
        self.assertGreaterEqual(s["atlas"]["held_out"]["mrr"], s["baseline_new_notes"]["held_out"]["mrr"])
        self.assertEqual(r["numeric_summary"]["pass"], r["numeric_summary"]["checks"])

    def test_contradictions_keep_both_sides_and_an_owner(self):
        r = json.loads((ROOT / "state" / "fb68" / "contradictions.json").read_text())
        self.assertGreater(r["found"], 0)
        for f in r["items"]:
            self.assertTrue(f["sides"] and f["owner"] and f["resolution"])
        self.assertFalse([f for f in r["items"] if f["check"] == "K5 leakage"])  # no note cites a filing after its own as-of date


class VerdictsAndLessons(unittest.TestCase):
    def test_every_no_buy_gets_one_of_five_verdicts_and_keeps_all_labels(self):
        from tools.fb68 import verdicts as V
        r = json.loads((ROOT / "state" / "fb68" / "verdicts.json").read_text())
        self.assertEqual(r["cases"], 79)
        self.assertEqual(sum(r["primary"].values()), 79)
        self.assertEqual(set(r["primary"]), set(V.ORDER))
        self.assertFalse(any(x["case"].startswith("FB64-C-") for x in r["rows"]))
        by = {x["case"]: x for x in r["rows"]}
        self.assertEqual(by["FB64-A-2017-09-29-XLV"]["verdict"]["primary"], V.DIF)        # Insmed: engine crash on zero revenue
        self.assertEqual(by["FB64-B-2020-06-30-XLI"]["verdict"]["primary"], V.DIF)        # Flowserve: zero revenue tag
        self.assertEqual(by["FB64-A-2017-09-29-XLP"]["verdict"]["primary"], V.UNA)        # Hain: two negative lines
        self.assertEqual(by["FB64-B-2019-06-28-XLI"]["verdict"]["primary"], V.POT)        # Cummins: research for, strategy gate against
        for x in r["rows"]:                                                                # the original decision is a copy, never rewritten
            self.assertIn(x["original_historical_decision"]["engine"], ("NO TRADE", "INSUFFICIENT EVIDENCE", "REJECTED", "ERROR"))
            self.assertIsNone(x["new_validation_experiment"])

    def test_the_classifier_never_reads_an_outcome(self):
        from tools.fb68 import verdicts as V
        rej = json.loads((ROOT / "state" / "fb68" / "rejections.json").read_text())
        row = dict(rej["rows"][0])
        with self.assertRaises(AssertionError):
            V.categorise(row, V._record(row["case"]), [])                                  # a row carrying an outcome is refused
        row.pop("candidate_excess_vs_spy")
        a = V.categorise(row, V._record(row["case"]), [])
        row["stances"] = dict(row["stances"])
        b = V.categorise(dict(row), V._record(row["case"]), [])
        self.assertEqual(a, b)

    def test_corrected_replays_change_no_decision_and_use_no_later_filing(self):
        r = json.loads((ROOT / "state" / "fb68" / "verdicts.json").read_text())
        reps = [x for x in r["rows"] if x["corrected_research_replay"]]
        self.assertEqual({x["case"] for x in reps}, {"FB64-A-2017-03-31-XLV", "FB64-A-2017-09-29-XLV", "FB64-B-2020-06-30-XLI"})
        for x in reps:
            rp = x["corrected_research_replay"]
            self.assertEqual(rp["values_filed_after_cutoff"], 0)
            self.assertIn("unchanged", rp["decision_under_replay"])
        self.assertEqual(r["values_filed_after_decision"], 0)

    def test_lessons_carry_an_evidence_level_and_resolve_their_links(self):
        import re
        r = json.loads((ROOT / "state" / "fb68" / "lessons.json").read_text())
        self.assertEqual(len(r["lessons"]), 12)
        allowed = {"MEASURED", "TESTED IN CODE", "VALIDATED ON UNTOUCHED", "NOT VALIDATED"}
        names = {p.stem for p in ROOT.rglob("*.md") if ".git" not in p.parts} | {"Research"}
        for L in r["lessons"]:
            self.assertIn(L["level"], allowed)
            t = (ROOT / "Research" / "Lessons" / f"{L['title']}.md").read_text()
            self.assertNotIn("links not yet in the vault", t)
            for m in re.findall(r"\[\[([^\]|#]+)", t):
                self.assertIn(m.strip(), names, (L["title"], m))

    @unittest.skipUnless(HAVE_SEC, "FB68 SEC research snapshots not present")
    def test_cecl_era_held_to_maturity_concepts_are_read(self):
        from tools.fb68 import metrics as M
        S = M.Statements.load(70858)                                                       # Bank of America, 10-K 2022
        a, f = S.get("htm_amortized", "2022-12-31"), S.get("htm_fair", "2022-12-31")
        self.assertEqual(a["value"], 632825000000)
        self.assertEqual(f["value"], 524267000000)


class Licensing(unittest.TestCase):
    def test_every_committed_raw_price_file_is_hashed_and_nothing_was_removed(self):
        r = json.loads((ROOT / "state" / "fb68" / "licensing.json").read_text())
        self.assertEqual(r["hashes_in_manifests"], r["committed_raw_price_files"])
        self.assertEqual(r["hash_mismatches"], [])
        self.assertGreaterEqual(r["committed_raw_price_files"], 163)                       # FB68 deletes nothing: an owner decision


if __name__ == "__main__":
    unittest.main()


# ------------------------------------------------------------------------------------------------ isolation (INC-71-001)
# No test in this module may write inside the repository: tests/_isolation.py raises at the attempt.
import sys as _sys  # noqa: E402
from pathlib import Path as _P  # noqa: E402
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import _isolation  # noqa: E402
setUpModule, tearDownModule = _isolation.module_guard(__name__)
