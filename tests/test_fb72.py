"""Financial Brain 72.0 PROJECT EVOLUTION: registry, critique, priority, diagnosis, statistics and the lab on a
synthetic world (tests/fb72_synth.py: invented prices and filings, no market data)."""
import random
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
try:
    import numpy  # noqa: F401
    HAVE_NUMPY = True
except ImportError:                                   # the daily run's bare Python 3.11 has no numpy
    HAVE_NUMPY = False


class Registry(unittest.TestCase):
    def test_chain_and_tamper(self):
        from tools.fb72 import registry as RG
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "r.jsonl"
            RG.append("hypothesis", {"id": "X", "v": 1}, path=p)
            RG.append("critique", {"id": "X", "verdict": "TEST"}, path=p)
            self.assertTrue(RG.verify(p)["chain_intact"])
            lines = p.read_text().splitlines()
            lines[0] = lines[0].replace('"v": 1', '"v": 2')
            p.write_text("\n".join(lines) + "\n")
            v = RG.verify(p)
            self.assertFalse(v["chain_intact"])
            self.assertIn(1, v["broken_at"])
            with self.assertRaises(ValueError):
                RG.append("not-a-kind", {}, path=p)


class Ideas(unittest.TestCase):
    def test_cards_answer_ten_questions_and_data_is_honest(self):
        from tools.fb72 import ideas as I
        self.assertGreaterEqual(len(I.CARDS), 15)
        for c in I.CARDS:
            for q in I.Q:
                self.assertTrue(c.get(q), f"{c['id']} lacks {q}")
            for d in c["data_required"]:
                self.assertIn(d, I.DATA)
        self.assertFalse(I.DATA["analyst_estimates"]["available"])

    def test_critique_is_labelled_and_needs_data_is_enforced(self):
        from tools.fb72 import critique as CR, ideas as I
        rv = CR.all_reviews()
        self.assertEqual(len(rv), len(I.CARDS))
        for r in rv:
            self.assertIn("ONE MODEL", r["label"])
            ok, _ = I.testable(I.by_id()[r["hypothesis"]])
            if not ok:
                self.assertEqual(r["committee"]["verdict"], "NEEDS DATA")
        self.assertEqual(CR.review("H72-08")["committee"]["verdict"], "REJECT")

    def test_priority_selects_at_most_five_and_gates(self):
        from tools.fb72 import priority as PR
        counts = {c: {"dev_observations": 5000, "eval_observations": 4000} for c in PR.JUDGMENT}
        counts["H72-15"] = {"dev_observations": 50, "eval_observations": 900}
        rows = PR.score(counts)
        sel = PR.select(rows)
        self.assertLessEqual(len(sel), 5)
        by = {r["hypothesis"]: r for r in rows}
        self.assertEqual(by["H72-15"]["path"], "CONFIRMATORY")
        self.assertTrue(by["H72-07"]["gates_failed"])                       # needs data
        counts["H72-10"] = {"dev_observations": 40, "eval_observations": 30}
        self.assertIn("development sample 40 < 300", [r for r in PR.score(counts) if r["hypothesis"] == "H72-10"][0]["gates_failed"])


class Diagnosis(unittest.TestCase):
    def test_frozen_decisions_classified_without_outcomes(self):
        from tools.fb72 import diagnose as DG
        src = Path(DG.__file__).read_text()
        self.assertNotIn("outcome/", src)
        r = DG.run()
        if r["decisions"] == 0:
            self.skipTest("no frozen decision records in this checkout")
        self.assertEqual(r["buys"], 0)
        self.assertFalse(r["quant_edge_validated_in_any_case"])
        self.assertEqual(sum(int(v) for v in r["primary_by_project"].values()), r["decisions"])

    def test_recovery_recount_matches_fb64(self):
        from tools.fb72 import recovery as RC
        if not (ROOT / "data/fb64/results/scorecard.json").exists():
            self.skipTest("no FB64 results")
        self.assertTrue(RC.fb64()["all_match"])


class Stats(unittest.TestCase):
    def test_basics(self):
        from tools.fb72 import stats as ST
        self.assertAlmostEqual(ST.norm_ppf(0.975), 1.959964, places=5)
        self.assertAlmostEqual(ST.norm_cdf(ST.norm_ppf(0.01)), 0.01, places=6)
        self.assertIsNone(ST.nw_t([0.01] * 5)["t"])                          # too few months: no t
        rng = random.Random(1)
        x = [0.01 + rng.gauss(0, 0.02) for _ in range(240)]
        t = ST.nw_t(x)["t"]
        self.assertTrue(4 < t < 11)
        h = ST.holm({"a": 0.001, "b": 0.02, "c": 0.06})
        self.assertTrue(h["a"]["reject"])
        self.assertAlmostEqual(h["b"]["adjusted"], 0.04)
        self.assertTrue(h["b"]["reject"])
        self.assertFalse(h["c"]["reject"])
        d1 = ST.deflated_sharpe(x, 1)["dsr"]
        d100 = ST.deflated_sharpe(x[:36], 100, sr_var=0.04)["dsr"]
        self.assertGreater(d1, 0.99)
        self.assertLess(d100, d1)
        self.assertAlmostEqual(ST.max_drawdown([0.1, -0.5, 0.2]), -0.5)

    @unittest.skipUnless(HAVE_NUMPY, "numpy is not installed (the lab runs in GitHub with numpy)")
    def test_regression_and_bootstrap(self):
        from tools.fb72 import stats as ST
        rng = random.Random(2)
        x = [rng.gauss(0, 0.02) for _ in range(120)]
        o = ST.ols([2 * a + 0.01 for a in x], {"f": x})
        self.assertAlmostEqual(o["coef"]["f"]["b"], 2.0, places=6)
        b = ST.block_bootstrap([0.01 + v for v in x])
        self.assertLess(b["lo"], 0.01)
        self.assertGreater(b["hi"], 0.01)

    def test_sec_fee_matches_bot1(self):
        from bot.reality.execution import DEFAULT_COSTS
        from tools.fb72 import lab as LB
        self.assertEqual(LB.SEC_FEE, DEFAULT_COSTS["sec_fee_rate"])


@unittest.skipUnless(HAVE_NUMPY, "numpy is not installed (the lab runs in GitHub with numpy)")
class Lab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests import fb72_synth as W
        from tools.fb72 import lab as LB
        cls.LB = LB
        cls.D = LB.Data(**W.world())

    def test_point_in_time_shell_and_cutoff(self):
        import numpy as np
        f = self.D.fin[1007]                                                # its 2019 10-K was filed 2020-03-30
        self.assertEqual(f.years("2020-03-30", date(2020, 3, 31))[0], "2018-12-31")
        self.assertEqual(f.years("2020-04-29", date(2020, 4, 30))[0], "2019-12-31")
        self.assertGreaterEqual(min(self.D.fin[1005].ends), "2019-06-15")   # FD-691: no shell-period value
        self.assertNotIn(5, self.D.U["2019-07"])                             # before closing month + 3
        self.assertIn(5, self.D.U["2019-09"])
        k = self.D.B["dates"].index("2024-07-01")
        self.assertTrue(np.isnan(self.D.B["c"][:, k]).all())                 # nothing after 2024-06-28
        self.assertEqual(self.D.D[-1], "2024-06-28")

    def test_returns_open_to_open_unfilled_and_stopped(self):
        import numpy as np
        D = self.D
        B = D.B
        m, n = "2019-03", "2019-04"
        a, b = D.fs[m] + 1, D.fs[n] + 1
        j = 1
        jd = D.drow[j]
        exp = (B["o"][jd, b] * B["all"][jd, b] / B["c"][jd, b]) / (B["o"][jd, a] * B["all"][jd, a] / B["c"][jd, a]) - 1
        r, unf = D.returns(m, n, [j])
        self.assertAlmostEqual(r[j], exp, places=12)
        save = B["o"][jd, a:a + 3].copy()
        B["o"][jd, a:a + 3] = np.nan                                        # no open in three sessions: not filled
        r, unf = D.returns(m, n, [j])
        self.assertIn(j, unf)
        self.assertEqual(r[j], 0.0)
        B["o"][jd, a:a + 3] = save
        save2 = (B["o"][jd, b - 5:b + 1].copy(), B["all"][jd, b - 5:b + 1].copy())
        B["o"][jd, b - 5:b + 1] = np.nan
        B["all"][jd, b - 5:b + 1] = np.nan                                  # stopped trading: last close, then cash
        r, _ = D.returns(m, n, [j])
        last = B["all"][jd, b - 6]
        self.assertAlmostEqual(r[j], last / (B["o"][jd, a] * B["all"][jd, a] / B["c"][jd, a]) - 1, places=12)
        B["o"][jd, b - 5:b + 1], B["all"][jd, b - 5:b + 1] = save2

    def test_portfolio_overlap_and_costs(self):
        LB = self.LB
        fms = ["2019-01", "2019-02", "2019-03"]
        names_a = list(range(0, 12))
        names_b = list(range(12, 24))
        co = {"2019-01": names_a, "2019-02": names_b, "2019-03": names_b}
        R = {m: {j: 0.01 for j in range(60)} for m in fms}
        rows = LB.run_portfolio(self.D, co, fms, 2, R, 0.001)
        self.assertAlmostEqual(sum(rows[1]["weights"].values()), 1.0)
        self.assertAlmostEqual(rows[1]["weights"][0], 0.5 / 12)
        self.assertAlmostEqual(rows[0]["cost"], 0.001 * 1.0)                   # buying from cash
        self.assertAlmostEqual(rows[1]["traded"], 1.0)                         # half sold, half bought
        self.assertAlmostEqual(rows[0]["gross"], 0.01)
        co2 = {"2019-01": names_a[:5], "2019-02": names_b, "2019-03": names_b}
        rows2 = LB.run_portfolio(self.D, co2, fms, 1, R, 0.0)
        self.assertEqual(rows2[0]["empty_cohorts"], 1)                        # < 10 names: the universe instead

    def test_stages_end_to_end_and_gates(self):
        from tools.fb72 import decide as DC
        LB = self.LB
        old = LB.N_PLACEBO
        LB.N_PLACEBO = 10
        try:
            el = LB.eligibility(self.D, ["H72-01", "H72-06", "H72-14"])
            self.assertIn("counts only", el["note"])
            res = LB.develop(self.D, ["H72-01", "H72-06"])
            self.assertEqual(res["n_trials"], 7)                               # 2 x (base + 2 variants) + H72-18 control
            s = res["strategies"]["H72-06:base"]
            self.assertEqual(s["months"], 48)
            self.assertEqual(s["last_month"], "2020-12")
            self.assertGreater(s["audit_second_path"]["corr_monthly_excess"], 0.8)
            self.assertLess(s["execution_sample"]["mean_cost_bps_per_side"], 10)
            dd = DC.decide_dev(res, {"development": ["H72-01", "H72-06"], "confirmatory": []})
            plan = DC.eval_plan({"development": ["H72-01", "H72-06"]}, dd, res)
            self.assertIn("H72-14", plan["strategies"])                        # the preregistered child
            ev = LB.evaluate(self.D, plan["strategies"], plan["n_trials"], plan["trial_srs"])
            for s in ev["strategies"].values():
                self.assertEqual(s["first_month"], "2021-07")
                self.assertEqual(s["last_month"], "2024-05")
            de = DC.decide_eval(ev)
            for g in de["gates"].values():
                self.assertEqual(g["trading_approval"], "NOT APPROVED FOR TRADING")
        finally:
            LB.N_PLACEBO = old

    def test_guards_refuse_out_of_order(self):
        from tools.fb72 import registry as RG
        LB = self.LB
        with tempfile.TemporaryDirectory() as d:
            old_rg, old_out = RG.PATH, LB.OUT
            RG.PATH, LB.OUT = Path(d) / "r.jsonl", Path(d) / "out"
            try:
                for st in ("eligibility", "develop", "evaluate"):
                    with self.assertRaises(SystemExit):
                        LB.main([st])
            finally:
                RG.PATH, LB.OUT = old_rg, old_out


class Risk(unittest.TestCase):
    def test_veto_cannot_be_overridden(self):
        from tools.fb72 import risk as RK
        s = {"sign_predicted": 1, "max_drawdown_net": -0.6, "max_drawdown_bench": -0.3, "avg_names": 8, "avg_largest_sector_share": 0.7,
             "beta_to_universe": 1.5, "worst_month_excess": -0.2}
        r = RK.review("X", s)
        self.assertEqual(r["verdict"], "VETO")
        self.assertEqual(len([c for c in r["checks"] if not c["ok"]]), 5)
        self.assertTrue(r["flags"])                                         # the 8% kill-switch drawdown
        import inspect
        self.assertEqual(list(inspect.signature(RK.review).parameters), ["sid", "s"])


if __name__ == "__main__":
    unittest.main()


class Execution2(unittest.TestCase):
    @unittest.skipUnless(HAVE_NUMPY, "numpy is not installed")
    def test_spread_estimator_and_costs(self):
        import numpy as np
        from tools.fb72 import execution2 as EX
        rng = np.random.default_rng(3)
        mid = 50 * np.exp(np.cumsum(rng.normal(0, 0.01, 60)))
        half = 0.005                                                     # a 1% full spread
        side = rng.choice([-1, 1], 60)
        c = mid * (1 + side * half)
        h, lo = np.maximum(mid * (1 + half), c) * 1.002, np.minimum(mid * (1 - half), c) * 0.998
        s = EX.spread_estimate(c, h, lo, c)
        self.assertIsNotNone(s)
        self.assertTrue(0.002 < s < 0.03, s)
        self.assertIsNone(EX.spread_estimate(c[:5], h[:5], lo[:5], c[:5]))
        self.assertEqual(EX.delisting_class([("2020-03-01", "8-K", {"3.01"})], "2020-04-15"), "PERFORMANCE")
        self.assertEqual(EX.delisting_class([("2020-03-01", "8-K", {"3.01"}), ("2020-04-10", "8-K", {"2.01"})], "2020-04-15"), "MERGER")
        self.assertEqual(EX.delisting_class([("2019-01-01", "25-NSE", set())], "2020-04-15"), "UNKNOWN")


@unittest.skipUnless(HAVE_NUMPY, "numpy is not installed (the lab runs in GitHub with numpy)")
class Ecosystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests import fb72_synth as W
        from tools.fb72 import eco as E, lab as LB
        cls.E = E
        D = LB.Data(**W.world(), formation_months=LB.months("2016-12", "2020-12"))
        E.restrict(D)
        cls.W = E.World(D)
        old = (E.N_RANDOM, E.N_PLACEBO)
        E.N_RANDOM, E.N_PLACEBO = 3, 10
        try:
            cls.res = E.run(cls.W)
        finally:
            E.N_RANDOM, E.N_PLACEBO = old

    def test_cutoff_keeps_the_evaluation_window_out(self):
        import numpy as np
        D = self.W.D
        self.assertLessEqual(D.D[-1], self.E.ECO_CUTOFF)
        k = D.B["dates"].index("2021-07-01")
        self.assertTrue(np.isnan(D.B["o"][:, k]).all())
        t = D.L["M"].index("2021-06")
        self.assertTrue(np.isnan(D.L["tot"][:, t]).all())

    def test_population_goes_through_one_procedure_and_nothing_advances(self):
        r = self.res
        self.assertEqual(r["population"]["economic_agents"], len(self.E.AGENTS))
        self.assertEqual(r["population"]["random_agents"], 3)
        self.assertEqual(r["population"]["trials_counted_on_this_window"],
                         16 + sum(len(a["variants"]) for a in self.E.AGENTS.values()) + (1 if r["agents"]["COMBO"].get("survival") else 0) + 1)
        for k, x in list(r["agents"].items()) + list(r["random"].items()):
            self.assertIn("eliminated_by", x)
            self.assertEqual(x["survived"], not x["eliminated_by"])
            if x.get("survival") and k in self.E.AGENTS:
                self.assertFalse(x["advancement"]["advanced"])
                self.assertIn("variants", x)
                self.assertIn(x["chosen"], self.E.AGENTS[k]["variants"])
        self.assertIn("return_verdict", r["h71_0005"])
        self.assertIn("PENDING", r["h71_0005"]["confirmatory_look"])

    def test_adaptation_rule_and_elimination(self):
        E = self.E
        v = {"base": {"ic": {"t": 0.5}, "gross_excess": {"t": 3}}, "a": {"ic": {"t": 1.2}, "gross_excess": {"t": 0}}}
        self.assertEqual(E.choose(v, "rank"), "a")
        self.assertEqual(E.choose(v, "event"), "base")
        sel = {"net_excess": {"mean": -0.001, "t": -0.5}}
        sur = {"net_excess": {"mean": -0.002}, "gross_excess": {"mean": 0.001, "t": 0.3}, "ic": {"t": 0.2}, "max_drawdown_net": -0.5,
               "max_drawdown_universe": -0.3, "beta_to_universe": 1.0, "avg_largest_sector_share": 0.2, "worst_two_months_excess": -0.02,
               "exec": {"avg_cost_per_side": 0.001, "unfilled_share": 0.0, "avg_days_to_exit_1m_at_10pct_volume": 0.1},
               "placebo_percentile": 0.6, "quintile_order": 0.5}
        fired = E.eliminate(sel, sur, "rank")
        self.assertEqual(fired, ["X1_drawdown", "X2_underperformance", "X5_statistical_weakness"])

    def test_guard_refuses_without_a_frozen_protocol(self):
        from tools.fb72 import registry as RG
        with tempfile.TemporaryDirectory() as d:
            old = RG.PATH
            RG.PATH = Path(d) / "r.jsonl"
            try:
                with self.assertRaises(SystemExit):
                    self.E.main(["run"])
            finally:
                RG.PATH = old


class Postmortem(unittest.TestCase):
    def test_reconciles_the_trial_records_without_editing_them(self):
        if not (ROOT / "data/fb72/eval/results.json").exists():
            self.skipTest("no FB72 evaluation results in this checkout")
        from tools.fb72 import postmortem as PM
        before = (ROOT / "data/fb72/eval_prereg.json").read_bytes()
        pm = PM.run()
        self.assertEqual((ROOT / "data/fb72/eval_prereg.json").read_bytes(), before)
        mt = pm["multiple_testing"]
        self.assertEqual((mt["registered_trials"], mt["trial_srs_recorded"]), (17, 16))
        self.assertTrue(all(v < 0.95 for v in mt["dsr_sensitivity"].values()))
        self.assertGreater(pm["power"]["evaluation_gate"]["mde_80pct"], 0.01)
        self.assertEqual(sum(1 for c in pm["criteria"] if not c["passed"]), 5)
        self.assertTrue(PM.escalations())


class Library(unittest.TestCase):
    def test_library_scorecard_and_packages(self):
        if not (ROOT / "data/fb72/eco/results.json").exists():
            self.skipTest("no ecosystem results in this checkout")
        from tools.fb72 import library as L
        lib = L.failure_library()
        ids = {e["id"] for e in lib["entries"]}
        self.assertTrue({"H72-03", "H72-14", "E07", "N03", "H71-0005"} <= ids)
        for e in lib["entries"]:
            self.assertIn(e["kind"], ("REVISION", "NEW EXPERIMENT"))
            self.assertIn("justified", e["further_investigation"])
        sc = L.scorecard()
        self.assertEqual(sc["approved_for_trading"], 0)
        self.assertEqual(sc["outcomes"]["cycle_2"]["advanced"], 0)
        self.assertTrue(L.check("buy companies whose gross margin expands"))
        for pid in L.PACKAGE_FILES:
            if (ROOT / "data/fb72/packages" / pid / "manifest.json").exists():
                v = L.verify_package(pid)
                self.assertTrue(v["registry"]["chain_intact"])


class SharedFileConflicts(unittest.TestCase):
    """Regression tests for the 7 Dec 2026 incident: a daily note written with a forced file commit and no existence check."""

    def test_selftest_of_the_safe_write_path(self):
        from tools.fb72 import vaultsafe as V
        self.assertEqual(V.selftest(verbose=False), 0)

    def test_a_second_writer_never_replaces_a_daily_note(self):
        from tools.fb72 import vaultsafe as V
        own = {"resources": [{"name": "Daily notes", "paths": ["vault:Daily/"], "writer": V.SHARED_APPEND}],
               "tasks": [{"id": "T-004", "owner": "claude-3", "status": "IN PROGRESS", "files": ["vault:Daily/"]}]}
        with tempfile.TemporaryDirectory() as d:
            coord = Path(d) / "Company" / "_coordination"
            coord.mkdir(parents=True)
            note = Path(d) / "Daily" / "2026-12-08.md"
            note.parent.mkdir()
            note.write_text("## Notes\n\n- written by someone else first\n\n![[Daily.base]]\n")
            for mode, kw in (("create", {}), ("replace", {"expect_sha": V.sha(note.read_bytes())})):
                with self.assertRaises(V.Refused):                       # even the folder's task owner cannot replace
                    V.put(d, str(coord), "claude-3", "Daily/2026-12-08.md", b"MINE", mode, ownership=own, **kw)
            self.assertIn("written by someone else first", note.read_text())
            rec = V.put(d, str(coord), "claude-3", "Daily/2026-12-08.md", b"- claude-3 entry", "append", marker="![[Daily.base]]", ownership=own)
            text = note.read_text()
            self.assertIn("written by someone else first", text)
            self.assertLess(text.index("- claude-3 entry"), text.index("![[Daily.base]]"))
            self.assertEqual((coord / rec["shadow"]).read_text(), "## Notes\n\n- written by someone else first\n\n![[Daily.base]]\n")
            self.assertTrue(V.journal_verify(str(coord))["chain_intact"])

    def test_owner_resolution_prefers_the_most_specific_claim(self):
        from tools.fb72 import vaultsafe as V
        own = {"resources": [{"name": "mirror", "paths": ["vault:Bot/"], "writer": "nobody (GitHub mirror)"}],
               "tasks": [{"id": "T-003", "owner": "claude-3", "status": "COMPLETE", "files": ["vault:Company/"]},
                         {"id": "T-9", "owner": "claude-2", "status": "IN PROGRESS", "files": ["vault:Company/Two/"]}]}
        self.assertEqual(V.resolve_owner(own, "Company/x.md")["owner"], "claude-3")
        self.assertEqual(V.resolve_owner(own, "vault:Company/Two/y.md")["owner"], "claude-2")
        self.assertEqual(V.resolve_owner(own, "Bot/z.md")["policy"], "forbidden")
        self.assertEqual(V.resolve_owner(own, "Notes/n.md")["policy"], "unclaimed")
