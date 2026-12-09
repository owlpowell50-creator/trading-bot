"""tools/evidence/engine.py: the difference between "rejected" and "insufficient evidence", and the verdict under the
existing bar alone.

"rejected" goes into the list of disproven ideas, so it must mean that a full-length track failed, never that the data
to judge it was not there. Found by review on 8 Dec 2026: a 60-day track, a track with no days after the development
period and a protocol that did not say how its variant was chosen were all recorded as rejected."""
import tempfile
import unittest
from pathlib import Path

from bot.learn import evaluate as E
from tools.evidence import bar, engine as EN, stats as S

from tests.test_evidence_engine import BENCH, COSTS, DATES, FACTS, FULL, STRONG, held, track, weekdays

LONG = weekdays("2008-01-01", "2026-11-30")                       # 19 calendar years
BENCH_L = track(1, 0.0003, 0.01, LONG)
STRONG_L = track(2, 0.0012, 0.006, LONG)
FULL_L = dict(FULL, costs={d: 0.00005 for d in LONG})


def cut(series, first, last):
    return {d: x for d, x in series.items() if first <= d <= last}


def review_failures(ev):
    return [c["check"] for c in ev["risk_review"]["checks"] if not c["pass"]]


class TooFewYears(unittest.TestCase):
    def test_a_track_shorter_than_the_years_the_bar_asks_for_is_not_rejected_on_evidence(self):
        s = cut(STRONG, "2018-01-01", "2024-12-31")                  # 7 calendar years, the bar asks for 10
        ev = EN.evaluate(s, dict(s), **FULL)                          # against itself: no gain over the benchmark
        h = held(ev)
        self.assertIs(h["min_track_years"], False)
        self.assertIs(h["min_track_record_confidence"], True)         # long enough to tell its Sharpe from zero
        self.assertIs(h["sharpe_gain_vs_benchmark_min"], False)       # a real, computable failure
        self.assertEqual(ev["verdict"], "insufficient evidence", ev["reasons"])
        self.assertTrue(any("min_track_years" in x for x in ev["reasons"]), ev["reasons"])

    def test_a_few_losing_weeks_do_not_disprove_an_idea(self):
        dates = weekdays("2020-09-01", "2021-03-31")
        s = track(31, -0.0004, 0.004, dates)
        ev = EN.evaluate(s, {d: BENCH[d] for d in dates}, **dict(FULL, costs={d: 0.00001 for d in dates}))
        self.assertLess(ev["strategy"]["sharpe"], 0)
        self.assertGreater(ev["strategy"]["worst_fall"], bar.WORST_FALL_LIMIT["long-term"])
        self.assertEqual(ev["verdict"], "insufficient evidence", ev["reasons"])

    def test_too_few_years_does_not_excuse_a_broken_risk_limit(self):
        s = cut(STRONG, "2018-01-01", "2024-12-31")
        s["2022-03-15"] = -0.40
        ev = EN.evaluate(s, cut(BENCH, "2018-01-01", "2024-12-31"), **FULL)
        self.assertIs(held(ev)["worst_fall_limit"], False)
        self.assertEqual(ev["verdict"], "rejected")

    def test_a_full_length_track_with_no_gain_is_still_rejected(self):
        ev = EN.evaluate(STRONG, dict(STRONG), **FULL)                # 15 calendar years, against itself
        self.assertIs(held(ev)["min_track_years"], True)
        self.assertEqual(ev["verdict"], "rejected")


class RiskReviewThatCannotBeMade(unittest.TestCase):
    """A check of bot.learn.evaluate.risk_review that fails because its input does not exist is unknown, not failed."""

    def test_no_days_after_the_development_period(self):
        s, b = cut(STRONG_L, "2008-01-01", "2019-12-31"), cut(BENCH_L, "2008-01-01", "2019-12-31")
        ev = EN.evaluate(s, b, **FULL_L)
        self.assertIs(held(ev)["min_track_years"], True)              # 12 calendar years: not short
        self.assertEqual(ev["split"]["out_of_sample"]["days"], 0)
        self.assertEqual(set(review_failures(ev)),                    # the source review fails exactly these, each on a None
                         {"transaction costs (double)", "model risk / overfitting", "development vs later years"})
        self.assertIsNone(held(ev)["risk_review_must_pass"])
        self.assertEqual(ev["verdict"], "insufficient evidence", ev["reasons"])
        self.assertTrue(any("after the development period" in x for x in ev["missing"]), ev["missing"])

    def test_a_holdout_too_short_for_a_deflated_sharpe(self):
        s, b = cut(STRONG_L, "2008-01-01", "2023-02-15"), cut(BENCH_L, "2008-01-01", "2023-02-15")
        ev = EN.evaluate(s, b, **FULL_L)
        self.assertLess(ev["split"]["holdout"]["days"], 60)
        self.assertEqual(review_failures(ev), ["model risk / overfitting"])
        self.assertIsNone(held(ev)["risk_review_must_pass"])
        self.assertEqual(ev["verdict"], "insufficient evidence", ev["reasons"])
        self.assertTrue(any("holdout" in x for x in ev["missing"]), ev["missing"])

    def test_a_protocol_that_does_not_say_how_the_variant_was_chosen(self):
        facts = {"symbols": ["SPY", "QQQ"]}                           # no selection, no selected_through
        ev = EN.evaluate(STRONG, BENCH, **dict(FULL, risk_review_facts=facts))
        self.assertEqual(review_failures(ev), ["data leakage"])
        self.assertIsNone(held(ev)["risk_review_must_pass"])
        self.assertEqual(ev["verdict"], "insufficient evidence", ev["reasons"])
        self.assertTrue(any("how the variant was chosen" in x for x in ev["missing"]), ev["missing"])

    def test_a_variant_chosen_with_later_data_is_a_real_failure(self):
        facts = dict(FACTS, selection="fitted", selected_through="2023-06-30")
        ev = EN.evaluate(STRONG, BENCH, **dict(FULL, risk_review_facts=facts))
        self.assertEqual(review_failures(ev), ["data leakage"])
        self.assertIs(held(ev)["risk_review_must_pass"], False)
        self.assertEqual(ev["verdict"], "rejected")
        self.assertTrue(any("data leakage" in x for x in ev["reasons"]), ev["reasons"])

    def test_an_edge_that_vanishes_after_development_is_a_real_failure(self):
        s = {d: (STRONG[d] if d <= bar.DEV_END else -abs(STRONG[d]) / 4) for d in DATES}
        ev = EN.evaluate(s, BENCH, **FULL)
        self.assertIn("development vs later years", review_failures(ev))
        self.assertIs(held(ev)["risk_review_must_pass"], False)
        self.assertEqual(ev["verdict"], "rejected")
        self.assertTrue(any("development vs later years" in x for x in ev["reasons"]), ev["reasons"])

    def test_a_record_that_rests_on_the_later_years_only_is_a_real_failure(self):
        s = {d: (-abs(STRONG[d]) / 4 if d <= bar.DEV_END else STRONG[d]) for d in DATES}     # loses all through development
        ev = EN.evaluate(s, BENCH, **FULL)
        self.assertLess(ev["split"]["development"]["strategy_sharpe"], 0)
        self.assertIn("development vs later years", review_failures(ev))
        self.assertIs(held(ev)["risk_review_must_pass"], False)
        self.assertTrue(any("development vs later years" in x for x in ev["reasons"]), ev["reasons"])

    def test_a_holdout_that_does_not_clear_the_bar_is_a_real_failure(self):
        weak = track(41, 0.0002, 0.006, DATES)                        # a Sharpe near 0.5 on the holdout years
        s = {d: (STRONG[d] if d <= bar.VAL_END else weak[d]) for d in DATES}
        ev = EN.evaluate(s, BENCH, **FULL)
        self.assertGreater(ev["split"]["holdout"]["days"], 500)
        self.assertIn("model risk / overfitting", review_failures(ev))
        self.assertIs(held(ev)["risk_review_must_pass"], False)
        self.assertEqual(ev["verdict"], "rejected")
        self.assertTrue(any("model risk" in x for x in ev["reasons"]), ev["reasons"])

    def test_a_check_that_cannot_be_made_does_not_hide_one_that_failed(self):
        facts = {"symbols": ["SPY", "QQQ"], "needs": ["a new data feed"]}   # undeclared selection AND an operational failure
        ev = EN.evaluate(STRONG, BENCH, **dict(FULL, risk_review_facts=facts))
        self.assertEqual(set(review_failures(ev)), {"data leakage", "operational"})
        self.assertIs(held(ev)["risk_review_must_pass"], False)
        self.assertEqual(ev["verdict"], "rejected")
        self.assertTrue(any("operational" in x and "data leakage" not in x for x in ev["reasons"]), ev["reasons"])

    def test_the_names_this_rule_reads_are_the_source_s(self):
        sp = S.oos_split(DATES)
        r, b = [STRONG[d] for d in DATES], [BENCH[d] for d in DATES]
        names = {c["check"] for c in E.risk_review(r, b, DATES, sp, {})["checks"]}
        self.assertLessEqual(set(EN.REVIEW_INPUTS), names)


class TheRuleItself(unittest.TestCase):
    """_decide on hand-made rows: every way of not passing, one at a time."""
    ROW = {"name": "x", "kind": "evidence", "value": 1, "threshold": 0, "holds": True, "rule": "x > 0"}

    def decide(self, missing=(), **changes):
        return EN._decide([dict(self.ROW), dict(self.ROW, name="y", **changes)], list(missing), lambda x: x["name"])

    def test_everything_holds(self):
        self.assertEqual(self.decide(), ("pass", []))

    def test_a_row_that_could_not_be_computed_is_never_a_pass(self):
        self.assertEqual(self.decide(holds=None), ("insufficient evidence", ["y: not computable"]))

    def test_a_missing_input_is_never_a_pass_even_when_every_row_holds(self):
        self.assertEqual(self.decide(missing=["costs"])[0], "insufficient evidence")

    def test_a_failed_evidence_row_rejects_a_full_length_track(self):
        self.assertEqual(self.decide(holds=False), ("rejected", ["y"]))

    def test_a_failed_sample_row_is_insufficient_evidence(self):
        self.assertEqual(self.decide(holds=False, kind="sample"), ("insufficient evidence", ["y"]))

    def test_a_broken_limit_rejects_whatever_the_sample(self):
        rows = [dict(self.ROW, kind="sample", holds=False), dict(self.ROW, name="y", kind="limit", holds=False)]
        self.assertEqual(EN._decide(rows, [], lambda x: x["name"]), ("rejected", ["y"]))


class ExistingBar(unittest.TestCase):
    """The repository-wide trial count is this engine's addition to S40. The result says what S40 alone would say."""

    def test_only_the_repository_wide_count_fails(self):
        ev = EN.evaluate(track(20, 0.0005, 0.006, DATES), BENCH, **dict(FULL, family_trials=1, global_trials=243883))
        self.assertEqual([k for k, v in held(ev).items() if v is not True], ["dsr_global_min"])
        self.assertEqual(ev["verdict"], "rejected")
        self.assertEqual(ev["existing_bar"]["verdict"], "pass")
        self.assertEqual(ev["existing_bar"]["leaves_out"], ["dsr_global_min"])
        self.assertEqual(ev["existing_bar"]["reasons"], [])

    def test_a_planted_edge_passes_both(self):
        ev = EN.evaluate(STRONG, BENCH, **FULL)
        self.assertEqual((ev["verdict"], ev["existing_bar"]["verdict"]), ("pass", "pass"))

    def test_without_a_global_count_only_the_existing_bar_can_be_judged(self):
        ev = EN.evaluate(STRONG, BENCH, **dict(FULL, global_trials=None))
        self.assertEqual(ev["verdict"], "insufficient evidence")
        self.assertEqual(ev["existing_bar"]["verdict"], "pass")

    def test_the_existing_bar_is_never_kinder_about_anything_else(self):
        ev = EN.evaluate(STRONG, dict(STRONG), **FULL)                # no gain over the benchmark
        self.assertEqual((ev["verdict"], ev["existing_bar"]["verdict"]), ("rejected", "rejected"))
        ev = EN.evaluate(STRONG, BENCH, **dict(FULL, costs=None))     # a missing input
        self.assertEqual((ev["verdict"], ev["existing_bar"]["verdict"]), ("insufficient evidence", "insufficient evidence"))


class TrialCountUnits(unittest.TestCase):
    """The repository-wide count mixes units (variants, tracks, simulated bots). The result carries the breakdown."""

    def test_the_count_carries_the_index_s_breakdown_by_unit(self):
        from unittest import mock
        from tools import research_index as RI
        fake = {"trials": {"total": 300, "complete": True, "by_unit": {"variant": 60, "bot": 240}}, "problems": []}
        with tempfile.TemporaryDirectory() as t, mock.patch.object(RI, "build", return_value=fake):
            g = EN.global_trial_count(Path(t) / "registry.jsonl")
        self.assertEqual((g["total"], g["by_unit"]), (300, {"variant": 60, "bot": 240}))

    def test_an_index_without_a_breakdown_gives_none_not_a_guess(self):
        from unittest import mock
        from tools import research_index as RI
        fake = {"trials": {"total": 287, "complete": True}, "problems": []}
        with tempfile.TemporaryDirectory() as t, mock.patch.object(RI, "build", return_value=fake):
            g = EN.global_trial_count(Path(t) / "registry.jsonl")
        self.assertEqual((g["total"], g["by_unit"]), (287, None))


if __name__ == "__main__":
    unittest.main()
