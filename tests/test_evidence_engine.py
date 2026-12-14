"""tools/evidence/engine.py: evaluate() on synthetic tracks with known answers, the verdict, and run() through the registry."""
import json
import math
import random
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from bot.learn import evaluate as E
from tools import research_index as RI
from tools.evidence import bar, engine as EN, registry as R, stats as S

ROOT = Path(__file__).resolve().parents[1]


def weekdays(start, end):
    d, last, out = date.fromisoformat(start), date.fromisoformat(end), []
    while d <= last:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def track(seed, mu, sd, dates):
    rng = random.Random(seed)
    return {d: mu + sd * rng.gauss(0, 1) for d in dates}


def binom_upper(n, p, conf=0.999):
    acc = 0.0
    for k in range(n + 1):
        acc += math.comb(n, k) * p ** k * (1 - p) ** (n - k)
        if acc >= conf:
            return k
    return n


DATES = weekdays("2012-01-02", "2026-11-30")
BENCH = track(1, 0.0003, 0.01, DATES)
STRONG = track(2, 0.0012, 0.006, DATES)                 # a planted edge: about +30% a year at 9.5% volatility
COSTS = {d: 0.00005 for d in DATES}                     # half a basis point a day at the stated cost
FACTS = {"symbols": ["SPY", "QQQ"], "selection": "predefined", "selection_note": "synthetic track, nothing fitted"}
FULL = dict(bot="long-term", family_trials=4, global_trials=287, costs=COSTS, risk_review_facts=FACTS, bootstrap_n=200)


def held(ev):
    return {c["name"]: c["holds"] for c in ev["criteria"]}


class PlantedEdge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ev = EN.evaluate(STRONG, BENCH, **FULL)
        cls.r = [STRONG[d] for d in DATES]
        cls.b = [BENCH[d] for d in DATES]
        cls.c = [COSTS[d] for d in DATES]

    def test_passes_when_every_criterion_holds(self):
        self.assertEqual(self.ev["verdict"], "pass", self.ev["reasons"])
        self.assertEqual(set(held(self.ev).values()), {True})
        self.assertEqual(self.ev["missing"], [])
        self.assertEqual({c["name"] for c in self.ev["criteria"]}, set(bar.default_criteria("long-term")))

    def test_return_volatility_sharpe_and_worst_fall_are_the_source_s_numbers(self):
        s = self.ev["strategy"]
        self.assertEqual(s["sharpe"], E.sharpe(self.r))
        self.assertEqual(s["worst_fall"], E.max_drawdown(self.r))
        self.assertEqual(s["total_return"], E.total_return(self.r))
        self.assertEqual(s["cagr"], E.cagr(self.r))
        self.assertEqual(s["sharpe_se"], S.sharpe_se(self.r))
        self.assertAlmostEqual(s["volatility"], E.sharpe(self.r) and (sum(self.r) / len(self.r)) / E.sharpe(self.r) * 252, places=9)
        self.assertEqual(self.ev["benchmark"]["sharpe"], E.sharpe(self.b))
        self.assertEqual(self.ev["sample"], dict(self.ev["sample"], first=DATES[0], last=DATES[-1], days=len(DATES), calendar_years=15))

    def test_excess_over_the_benchmark(self):
        x = self.ev["excess"]
        self.assertAlmostEqual(x["total_return"], E.total_return(self.r) - E.total_return(self.b), places=12)
        self.assertAlmostEqual(x["cagr"], E.cagr(self.r) - E.cagr(self.b), places=12)
        self.assertAlmostEqual(x["sharpe_diff"], E.sharpe(self.r) - E.sharpe(self.b), places=12)
        self.assertEqual(x["sharpe_diff_interval"], S.sharpe_diff_bootstrap(self.r, self.b, n=200))
        self.assertEqual(x["mean_diff_p"], E.block_bootstrap_p(self.r, self.b, n=200))

    def test_deflated_sharpe_at_the_family_and_the_global_trial_count(self):
        d = self.ev["deflated_sharpe"]
        self.assertEqual(d["family"], {"trials": 4, "value": E.deflated_sharpe(self.r, 4)})
        self.assertEqual(d["global"], {"trials": 287, "value": E.deflated_sharpe(self.r, 287)})
        self.assertLess(d["global"]["value"], d["family"]["value"] + 1e-15)
        self.assertEqual(self.ev["probabilistic_sharpe"], S.probabilistic_sharpe(self.r))

    def test_minimum_track_record(self):
        m = self.ev["min_track_record"]
        self.assertEqual(m["sample_days"], len(DATES))
        self.assertEqual(m["confidence"], bar.DSR_MIN)
        self.assertEqual(m["days_vs_zero"], S.min_track_record(self.r, 1, bar.DSR_MIN))
        self.assertEqual(m["days_at_family_trials"], S.min_track_record(self.r, 4, bar.DSR_MIN))
        self.assertEqual(m["days_at_global_trials"], S.min_track_record(self.r, 287, bar.DSR_MIN))

    def test_out_of_sample_split_is_the_existing_protocol_s(self):
        sp = E.splits(DATES, bar.DEV_END, bar.VAL_END, horizon=1, embargo=bar.EMBARGO)
        got = self.ev["split"]
        self.assertEqual(got["bounds"], {k: list(v) for k, v in sp["bounds"].items()})
        self.assertEqual(got["purged_and_embargoed"], sp["purged_and_embargoed"])
        self.assertEqual(got["holdout"]["days"], len(sp["test"]))
        self.assertEqual(got["holdout"]["strategy_sharpe"], E.sharpe(E.pick(self.r, sp["test"])))
        self.assertEqual(got["out_of_sample"]["strategy_sharpe"], E.sharpe(E.pick(self.r, sp["validation"] + sp["test"])))
        self.assertEqual(got["development"]["strategy_return"], E.total_return(E.pick(self.r, sp["dev"])))

    def test_walk_forward_segments_one_per_later_calendar_year(self):
        folds = E.walk_forward_folds(DATES, "2012-12-31", DATES[-1], horizon=1, embargo=bar.EMBARGO)
        segs = self.ev["walk_forward"]["segments"]
        self.assertEqual([s["year"] for s in segs], [str(y) for y in range(2013, 2027)])
        for s, f in zip(segs, folds):
            self.assertEqual(s["days"], len(f["test"]))
            self.assertEqual(s["strategy_return"], E.total_return(E.pick(self.r, f["test"])))
            self.assertEqual(s["benchmark_return"], E.total_return(E.pick(self.b, f["test"])))
            self.assertEqual(s["train_days"], len(f["train"]))

    def test_calendar_years(self):
        yrs = {}
        for d, x in zip(DATES, self.r):
            yrs.setdefault(d[:4], []).append(x)
        worst = min((E.total_return(v), y) for y, v in yrs.items())
        cy = self.ev["calendar_years"]
        self.assertEqual((cy["worst_year"]["return"], cy["worst_year"]["year"]), worst)
        self.assertEqual(cy["positive_years"], sum(1 for v in yrs.values() if E.total_return(v) > 0))
        self.assertEqual(len(cy["years"]), 15)

    def test_cost_sensitivity_is_the_fb40_double_cost_formula(self):
        cs = self.ev["cost_sensitivity"]
        self.assertEqual(sorted(cs["multiples"]), ["0x", "1x", "2x", "3x"])
        self.assertEqual(cs["multiples"]["1x"]["sharpe"], E.sharpe(self.r))
        self.assertEqual(cs["multiples"]["2x"]["sharpe"], E.sharpe([x - c for x, c in zip(self.r, self.c)]))     # tools/fb40_daytrade.py: r - c
        self.assertEqual(cs["multiples"]["0x"]["sharpe"], E.sharpe([x + c for x, c in zip(self.r, self.c)]))
        self.assertEqual(cs["multiples"]["3x"]["sharpe"], E.sharpe([x - 2 * c for x, c in zip(self.r, self.c)]))
        self.assertGreater(cs["multiples"]["0x"]["total_return"], cs["multiples"]["3x"]["total_return"])

    def test_risk_review_is_the_existing_one(self):
        sp = E.splits(DATES, bar.DEV_END, bar.VAL_END, horizon=1, embargo=bar.EMBARGO)
        crit = bar.default_criteria("long-term")
        meta = dict(FACTS, n_trials=4, extra_cost_series=self.c, max_drawdown_limit=crit["worst_fall_limit"],
                    dsr_min=crit["dsr_family_min"], worst_year_limit=crit["worst_year_limit"])
        self.assertEqual(self.ev["risk_review"], E.risk_review(self.r, self.b, DATES, sp, meta))

    def test_regimes_are_reported(self):
        g = self.ev["regimes"]
        self.assertEqual(g["windows"]["2020-02 to 2020-03"]["days"], len([d for d in DATES if "2020-02" <= d[:7] <= "2020-03"]))
        self.assertEqual(g["windows"]["2000-03 to 2002-10"]["days"], 0)
        t = g["benchmark_vs_200_day_average"]
        self.assertEqual(t["above"]["days"] + t["below"]["days"], len(DATES) - 200)
        self.assertEqual(g["vix"], {"supplied": False})

    def test_the_result_is_plain_json(self):
        json.dumps(self.ev, allow_nan=False)


class MissingInputs(unittest.TestCase):
    def test_a_missing_input_is_never_a_pass(self):
        for drop, word in (("costs", "cost"), ("global_trials", "global"), ("risk_review_facts", "risk review")):
            kw = dict(FULL)
            kw[drop] = None
            ev = EN.evaluate(STRONG, BENCH, **kw)
            self.assertEqual(ev["verdict"], "insufficient evidence", drop)
            self.assertTrue(any(word in m for m in ev["missing"]), (drop, ev["missing"]))
            self.assertIn(None, held(ev).values())
        ev = EN.evaluate(STRONG, BENCH, **dict(FULL, costs=None))
        self.assertIsNone(held(ev)["risk_review_must_pass"])                # its only failed check is the missing cost series
        self.assertFalse(ev["risk_review"]["pass"])

    def test_a_missing_input_does_not_hide_a_real_failure(self):
        ev = EN.evaluate(track(11, -0.0003, 0.01, DATES), BENCH, **dict(FULL, costs=None))
        self.assertIs(held(ev)["risk_review_must_pass"], False)
        self.assertEqual(ev["verdict"], "rejected")

    def test_a_cost_series_of_zeros_cannot_show_sensitivity_to_costs(self):
        ev = EN.evaluate(STRONG, BENCH, **dict(FULL, costs={d: 0.0 for d in DATES}))
        self.assertIsNone(held(ev)["sharpe_at_double_costs_above"])
        self.assertEqual(ev["verdict"], "insufficient evidence")

    def test_criteria_cannot_be_loosened_at_the_last_moment(self):
        c = bar.default_criteria("long-term")
        c["dsr_global_min"] = 0.5
        with self.assertRaises(ValueError):
            EN.evaluate(STRONG, BENCH, criteria=c, **FULL)
        with self.assertRaises(ValueError):
            EN.evaluate(STRONG, BENCH, **dict(FULL, bot="crypto"))
        with self.assertRaises(ValueError):
            EN.evaluate(STRONG, BENCH, **dict(FULL, family_trials=0))
        with self.assertRaises(ValueError):                                 # the global count includes the family's
            EN.evaluate(STRONG, BENCH, **dict(FULL, family_trials=300, global_trials=287))

    def test_a_return_that_is_not_a_number_is_refused(self):
        bad = dict(STRONG)
        bad[DATES[100]] = float("nan")
        with self.assertRaises(ValueError):
            EN.evaluate(bad, BENCH, **FULL)
        with self.assertRaises(ValueError):
            EN.evaluate(STRONG, dict(BENCH, **{DATES[5]: float("inf")}), **FULL)

    def test_days_must_overlap(self):
        with self.assertRaises(ValueError):
            EN.evaluate({"2024-01-02": 0.01}, {"2024-01-03": 0.01}, **FULL)
        ev = EN.evaluate(STRONG, {d: BENCH[d] for d in DATES[10:]}, **FULL)
        self.assertEqual((ev["sample"]["days"], ev["sample"]["unmatched_strategy_days"]), (len(DATES) - 10, 10))


class Verdicts(unittest.TestCase):
    def test_a_short_track_with_a_positive_sharpe_is_insufficient_evidence(self):
        dates = weekdays("2025-01-01", "2025-12-31")
        ev = EN.evaluate(track(9, 0.0004, 0.01, dates), {d: 0.0 for d in dates}, **dict(FULL, costs={d: 0.00001 for d in dates}))
        self.assertGreater(ev["strategy"]["sharpe"], 0)
        self.assertLess(ev["min_track_record"]["sample_days"], ev["min_track_record"]["days_vs_zero"])
        self.assertGreater(ev["strategy"]["worst_fall"], bar.WORST_FALL_LIMIT["long-term"])
        self.assertEqual(ev["verdict"], "insufficient evidence", ev["reasons"])
        self.assertIs(held(ev)["min_track_record_confidence"], False)

    def test_a_short_track_that_broke_the_risk_limit_is_rejected(self):
        dates = weekdays("2025-01-01", "2025-12-31")
        s = track(9, 0.0004, 0.01, dates)
        s[dates[100]] = -0.40
        ev = EN.evaluate(s, {d: 0.0 for d in dates}, **dict(FULL, costs={d: 0.00001 for d in dates}))
        self.assertEqual(ev["verdict"], "rejected")
        self.assertIs(held(ev)["worst_fall_limit"], False)

    def test_a_long_losing_track_is_rejected(self):
        ev = EN.evaluate(track(11, -0.0003, 0.01, DATES), BENCH, **FULL)
        self.assertLess(ev["strategy"]["sharpe"], 0)
        self.assertIsNone(ev["min_track_record"]["days_vs_zero"])
        self.assertEqual(ev["verdict"], "rejected")

    def test_long_enough_alone_but_not_against_287_trials_is_rejected(self):
        ev = EN.evaluate(track(12, 0.0005, 0.01, DATES), BENCH, **dict(FULL, family_trials=1))
        self.assertGreaterEqual(ev["min_track_record"]["sample_days"], ev["min_track_record"]["days_vs_zero"])
        h = held(ev)
        self.assertIs(h["dsr_family_min"], True)                     # one trial: the track clears the bar on its own
        self.assertIs(h["dsr_global_min"], False)                    # not against every test the repository has run
        self.assertEqual(ev["verdict"], "rejected")
        self.assertTrue(any("dsr_global_min" in x for x in ev["reasons"]))

    def test_the_benchmark_itself_does_not_pass(self):
        ev = EN.evaluate(BENCH, BENCH, **FULL)
        self.assertEqual((ev["excess"]["total_return"], ev["excess"]["sharpe_diff"]), (0.0, 0.0))
        self.assertIs(held(ev)["sharpe_gain_vs_benchmark_min"], False)
        self.assertNotEqual(ev["verdict"], "pass")

    def test_an_edge_smaller_than_twice_its_costs_fails_the_cost_criterion(self):
        ev = EN.evaluate(track(13, 0.0004, 0.004, DATES), BENCH, **dict(FULL, costs={d: 0.0006 for d in DATES}))
        self.assertGreater(ev["cost_sensitivity"]["multiples"]["1x"]["sharpe"], 0)
        self.assertLess(ev["cost_sensitivity"]["multiples"]["2x"]["sharpe"], 0)
        self.assertIs(held(ev)["sharpe_at_double_costs_above"], False)
        self.assertNotEqual(ev["verdict"], "pass")

    def test_pure_noise_passes_no_more_often_than_the_nominal_rate_allows(self):
        """60 noise tracks, each judged as the only test ever run (1 trial): the most lenient setting the engine has."""
        dates = weekdays("2019-01-01", "2026-11-30")
        bench = track(100, 0.0, 0.01, dates)
        costs = {d: 0.00001 for d in dates}
        n, passes, clear_dsr, verdicts = 60, 0, 0, set()
        for k in range(n):
            ev = EN.evaluate(track(40000 + k, 0.0, 0.01, dates), bench, bot="long-term", family_trials=1, global_trials=1,
                             costs=costs, risk_review_facts=FACTS, bootstrap_n=100)
            passes += ev["verdict"] == "pass"
            clear_dsr += held(ev)["dsr_global_min"] is True
            verdicts.add(ev["verdict"])
        limit = binom_upper(n, 1 - bar.DSR_MIN)
        self.assertLessEqual(clear_dsr, limit)
        self.assertLessEqual(passes, limit)
        self.assertLessEqual(passes, clear_dsr)
        self.assertTrue(verdicts <= set(R.VERDICTS))


class SmallAndOtherTracks(unittest.TestCase):
    def test_a_track_of_a_few_days_is_insufficient_evidence_not_an_error(self):
        dates = DATES[-5:]
        ev = EN.evaluate({d: 0.01 for d in dates}, {d: 0.0 for d in dates}, **FULL)
        self.assertEqual(ev["verdict"], "insufficient evidence")
        self.assertIsNone(ev["strategy"]["sharpe"])
        self.assertIsNone(ev["excess"]["sharpe_diff_interval"])
        json.dumps(ev, allow_nan=False)

    def test_the_day_trader_is_held_to_the_kill_switch_drawdown(self):
        ev = EN.evaluate(STRONG, BENCH, **dict(FULL, bot="day-trader"))
        row = next(c for c in ev["criteria"] if c["name"] == "worst_fall_limit")
        self.assertEqual(row["threshold"], bar.WORST_FALL_LIMIT["day-trader"])
        self.assertEqual(row["holds"], ev["strategy"]["worst_fall"] > bar.WORST_FALL_LIMIT["day-trader"])

    def test_run_takes_the_protocol_s_criteria_not_the_caller_s(self):
        with self.assertRaises(TypeError):
            EN.run("0123456789abcdef", STRONG, BENCH, criteria=bar.default_criteria("long-term"))
        with self.assertRaises(TypeError):
            EN.run("0123456789abcdef", STRONG, BENCH, family_trials=1)


class EdgesOfTheSplit(unittest.TestCase):
    """bot.learn.evaluate.splits raises IndexError for a track that ends before, or within the embargo after, a boundary."""

    def test_a_track_that_ends_before_the_development_end(self):
        dates = [d for d in DATES if d <= "2019-06-28"]
        with self.assertRaises(IndexError):
            E.splits(dates, bar.DEV_END, bar.VAL_END, horizon=1, embargo=bar.EMBARGO)
        sp = S.oos_split(dates)
        self.assertEqual((sp["dev"], sp["validation"], sp["test"]), (list(range(len(dates))), [], []))
        self.assertEqual(sp["bounds"], {"dev": (dates[0], dates[-1]), "validation": (None, None), "test": (None, dates[-1])})
        self.assertEqual(sp["purged_and_embargoed"], 0)
        ev = EN.evaluate({d: STRONG[d] for d in dates}, {d: BENCH[d] for d in dates}, **FULL)
        self.assertEqual(ev["split"]["holdout"]["days"], 0)
        self.assertNotEqual(ev["verdict"], "pass")

    def test_a_track_that_ends_inside_the_embargo(self):
        dates = [d for d in DATES if d <= "2021-01-05"]                    # three sessions after the development end
        sp = S.oos_split(dates)
        self.assertEqual(sp["dev"], [i for i, d in enumerate(dates) if d <= bar.DEV_END])
        self.assertEqual((sp["validation"], sp["test"]), ([], []))
        self.assertEqual(sp["purged_and_embargoed"], len(dates) - len(sp["dev"]))

    def test_an_ordinary_track_is_split_exactly_as_the_source_does(self):
        self.assertEqual(S.oos_split(DATES), E.splits(DATES, bar.DEV_END, bar.VAL_END, horizon=1, embargo=bar.EMBARGO))


class OptionalInputs(unittest.TestCase):
    def test_pbo_only_with_a_matrix_of_variants(self):
        self.assertIsNone(EN.evaluate(STRONG, BENCH, **FULL)["pbo"])
        dates = DATES[:1000]
        variants = {"v%d" % k: track(200 + k, 0.0, 0.01, dates) for k in range(6)}
        ev = EN.evaluate({d: STRONG[d] for d in dates}, {d: BENCH[d] for d in dates}, variants=variants, **FULL)
        self.assertEqual(ev["pbo"], S.pbo_cscv({k: [v[d] for d in dates] for k, v in variants.items()}))
        self.assertEqual(ev["walk_forward"]["selection"]["picks"][0]["year"], "2013")
        mat = {k: [v[d] for d in dates] for k, v in variants.items()}
        src = E.walk_forward_select(mat, E.walk_forward_folds(dates, "2012-12-31", dates[-1], horizon=1, embargo=bar.EMBARGO))
        self.assertEqual(ev["walk_forward"]["selection"]["picks"], src["picks"])
        self.assertEqual(ev["walk_forward"]["selection"]["stats"], src["stats"])

    def test_risk_free_is_taken_off_before_the_sharpe(self):
        rf = {d: 0.0001 for d in DATES}
        ev = EN.evaluate(STRONG, BENCH, risk_free=rf, **FULL)
        self.assertEqual(ev["strategy"]["sharpe"], E.sharpe([STRONG[d] - 0.0001 for d in DATES]))
        self.assertEqual(ev["strategy"]["total_return"], E.total_return([STRONG[d] for d in DATES]))
        with self.assertRaises(ValueError):
            EN.evaluate(STRONG, BENCH, risk_free={DATES[0]: 0.0001}, **FULL)

    def test_a_cash_benchmark_has_sharpe_zero(self):
        ev = EN.evaluate(STRONG, {d: 0.0 for d in DATES}, **FULL)
        self.assertEqual(ev["benchmark"]["sharpe"], 0.0)
        self.assertEqual(ev["excess"]["sharpe_diff"], ev["strategy"]["sharpe"])

    def test_vix_and_yield_regimes(self):
        ev = EN.evaluate(STRONG, BENCH, vix={d: 15 + (i % 50) for i, d in enumerate(DATES)},
                         yield_10y={d: 2 + 0.0005 * i for i, d in enumerate(DATES)}, **FULL)
        self.assertTrue(ev["regimes"]["vix"]["supplied"])
        self.assertEqual(ev["regimes"]["ten_year_yield"]["rising"]["days"], len(DATES) - 64)


class ThroughTheRegistry(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        self.root = Path(self._d.name)
        (self.root / "data").mkdir()
        self.data = self.root / "data" / "returns.csv"
        self.data.write_text("date,ret\n" + "".join(f"{d},{STRONG[d]!r}\n" for d in DATES[:50]))
        self.reg = self.root / "state" / "evidence" / "registry.jsonl"

    def spec(self, **over):
        s = {"hypothesis": "synthetic planted edge", "bot": "long-term", "benchmark": "synthetic noise benchmark",
             "metric": "annualised Sharpe of daily returns after costs", "criteria": bar.default_criteria("long-term"),
             "data": ["data/returns.csv"], "cost_assumption": "half a basis point a day", "risk_review_facts": FACTS,
             "trial_family": {"name": "synthetic", "trials": 4}, "known_biases": ["synthetic data: says nothing about markets"]}
        s.update(over)
        return s

    def test_run_records_the_result_against_the_registered_protocol(self):
        p = R.register(self.spec(), self.reg, root=self.root, code_commit="t")
        R.register(self.spec(hypothesis="a sibling in the same family", trial_family={"name": "synthetic", "trials": 6}),
                   self.reg, root=self.root, code_commit="t")
        ev = EN.run(p["protocol_id"], STRONG, BENCH, registry_path=self.reg, root=self.root, global_trials=287, costs=COSTS,
                    bootstrap_n=100, code_commit="t")
        self.assertEqual(ev["protocol_id"], p["protocol_id"])
        self.assertEqual(ev["deflated_sharpe"]["family"]["trials"], 10)          # every trial registered in the family so far
        self.assertEqual(ev["verdict"], "pass", ev["reasons"])
        rows = [json.loads(x) for x in self.reg.read_text().splitlines()]
        self.assertEqual([r["body"]["kind"] for r in rows], ["protocol", "protocol", "result"])
        self.assertEqual(rows[2]["body"]["evaluation"]["verdict"], "pass")
        self.assertTrue(R.verify(self.reg)["ok"])
        with self.assertRaises(R.ResultAlreadyRecorded):
            EN.run(p["protocol_id"], STRONG, BENCH, registry_path=self.reg, root=self.root, global_trials=287, costs=COSTS,
                   bootstrap_n=100, code_commit="t")

    def test_run_refuses_an_unregistered_protocol_and_changed_data(self):
        with self.assertRaises(R.UnregisteredProtocol):
            EN.run("0123456789abcdef", STRONG, BENCH, registry_path=self.reg, root=self.root, global_trials=287, costs=COSTS)
        p = R.register(self.spec(), self.reg, root=self.root, code_commit="t")
        self.data.write_text(self.data.read_text() + "2030-01-01,0.5\n")
        with self.assertRaises(R.DataChanged):
            EN.run(p["protocol_id"], STRONG, BENCH, registry_path=self.reg, root=self.root, global_trials=287, costs=COSTS)
        self.assertEqual(len(self.reg.read_text().splitlines()), 1)

    def test_global_trial_count_reads_the_research_index_and_adds_this_registry(self):
        R.register(self.spec(), self.reg, root=self.root, code_commit="t")
        g = EN.global_trial_count(self.reg)
        ix = RI.build(ROOT)["trials"]
        if not ix["complete"]:
            self.skipTest("a research registry is missing in this checkout")
        self.assertEqual(g["research_index"], ix["total"])
        self.assertEqual(g["evidence_registry"], 4)
        self.assertEqual(g["total"], ix["total"] + 4)

    def test_an_incomplete_index_gives_no_count(self):
        g = EN.global_trial_count(self.reg, root=self.root)                      # a folder with none of the seven registries
        self.assertIsNone(g["total"])
        self.assertTrue(g["problems"])
        p = R.register(self.spec(), self.reg, root=self.root, code_commit="t")
        ev = EN.run(p["protocol_id"], STRONG, BENCH, registry_path=self.reg, root=self.root, costs=COSTS, bootstrap_n=100,
                    code_commit="t", index_root=self.root)
        self.assertEqual(ev["verdict"], "insufficient evidence")


if __name__ == "__main__":
    unittest.main()
