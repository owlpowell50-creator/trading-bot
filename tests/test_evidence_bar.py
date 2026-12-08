"""tools/evidence/bar.py: the acceptance bar is read from the code that already applies it, never restated."""
import json
import unittest
from pathlib import Path

from bot import killswitch
from bot.learn import evaluate as E
from tools.evidence import bar

ROOT = Path(__file__).resolve().parents[1]


class Sources(unittest.TestCase):
    def test_values_come_from_the_existing_code(self):
        self.assertEqual(bar.MIN_SHARPE_GAIN, E.DEFAULT_CRITERIA["min_validation_sharpe_gain"])
        self.assertEqual(bar.MAX_BOOTSTRAP_P, E.DEFAULT_CRITERIA["max_bootstrap_p"])
        self.assertEqual(bar.MIN_TEST_DAYS, E.DEFAULT_CRITERIA["min_test_days"])
        self.assertEqual(bar.WORST_FALL_LIMIT["day-trader"], -killswitch.MAX_DRAWDOWN)

    def test_risk_review_defaults_are_the_ones_risk_review_applies(self):
        """The deflated-Sharpe bar has no named constant: it is the default inside bot.learn.evaluate.risk_review.
        A candidate whose holdout deflated Sharpe sits just under / just over it must fail / pass that check."""
        d = bar.risk_review_defaults()
        self.assertEqual(bar.DSR_MIN, d["dsr_min"])
        self.assertEqual(bar.WORST_YEAR_LIMIT, d["worst_year_limit"])
        import random
        rng = random.Random(1)
        dates = ["2024-%02d-%02d" % (1 + i // 28, 1 + i % 28) for i in range(300)]
        cand = [0.001 + 0.01 * rng.gauss(0, 1) for _ in dates]
        sp = {"dev": list(range(100)), "validation": list(range(100, 200)), "test": list(range(200, 300)),
              "bounds": {"dev": (dates[0], dates[99])}}
        dsr = E.deflated_sharpe([cand[i] for i in sp["test"]], 1)
        for lim, want in ((dsr + 1e-9, False), (dsr - 1e-9, True)):
            rr = E.risk_review(cand, cand, dates, sp, {"dsr_min": lim})
            got = next(c["pass"] for c in rr["checks"] if c["check"].startswith("model risk"))
            self.assertEqual(got, want)
        rr = E.risk_review(cand, cand, dates, sp, {})          # no override: the default decides
        got = next(c["pass"] for c in rr["checks"] if c["check"].startswith("model risk"))
        self.assertEqual(got, dsr >= bar.DSR_MIN)

    def test_known_values_on_8_dec_2026(self):
        """A drift alarm, not a definition: if the project changes its bar these numbers must be updated on purpose."""
        self.assertEqual(bar.DSR_MIN, 0.95)
        self.assertEqual(bar.WORST_YEAR_LIMIT, -0.25)
        self.assertEqual(bar.MIN_TRACK_YEARS, 10)
        self.assertEqual(bar.MIN_SHARPE_GAIN, 0.10)
        self.assertEqual(bar.MAX_BOOTSTRAP_P, 0.05)
        self.assertEqual(bar.WORST_FALL_LIMIT, {"long-term": -0.25, "day-trader": -0.08})
        self.assertEqual((bar.DEV_END, bar.VAL_END, bar.EMBARGO), ("2020-12-31", "2022-12-31", 5))
        self.assertEqual(bar.BOOTSTRAP, {"n": 2000, "block": 20, "seed": 7})

    def test_matches_the_registered_fb40_protocol_text(self):
        p = ROOT / "state" / "learn" / "challengers.jsonl"
        if not p.exists():
            self.skipTest("no challengers log")
        std = None
        for line in p.read_text().splitlines():
            r = json.loads(line)
            if r.get("id") == "FB40-PROTOCOL":
                std = r["data"]["standard_S40"]
        self.assertIsNotNone(std)
        self.assertIn(">= %s" % bar.DSR_MIN, std["E2_luck_adjusted"])
        self.assertIn("at least %d years" % bar.MIN_TRACK_YEARS, std["E1_out_of_sample"])
        self.assertIn("worse than %d%%" % round(bar.WORST_YEAR_LIMIT * 100), std["E5_costs_and_bad_years"])
        self.assertIn("long-term %d%% halt" % round(-bar.WORST_FALL_LIMIT["long-term"] * 100), std["E4_risk_limits"])
        self.assertIn("day trader %d%% kill-switch" % round(-bar.WORST_FALL_LIMIT["day-trader"] * 100), std["E4_risk_limits"])

    def test_numpy_modules_agree_when_importable(self):
        try:
            from tools import fb40_longterm, learn_challengers
        except ImportError:
            self.skipTest("numpy not installed: constants were read from the source text")
        self.assertEqual(bar.WORST_FALL_LIMIT["long-term"], fb40_longterm.DD_LIMIT)
        self.assertEqual((bar.DEV_END, bar.VAL_END, bar.EMBARGO),
                         (learn_challengers.DEV_END, learn_challengers.VAL_END, learn_challengers.EMBARGO))


class Criteria(unittest.TestCase):
    def test_default_criteria_carry_the_bar(self):
        c = bar.default_criteria("long-term")
        self.assertEqual(c["dsr_family_min"], bar.DSR_MIN)
        self.assertEqual(c["dsr_global_min"], bar.DSR_MIN)
        self.assertEqual(c["worst_fall_limit"], bar.WORST_FALL_LIMIT["long-term"])
        self.assertEqual(bar.default_criteria("day-trader")["worst_fall_limit"], bar.WORST_FALL_LIMIT["day-trader"])
        self.assertEqual(bar.check_criteria(c, "long-term"), [])
        with self.assertRaises(ValueError):
            bar.default_criteria("crypto")

    def test_a_looser_criterion_is_named(self):
        c = bar.default_criteria("long-term")
        c["dsr_global_min"] = 0.90
        self.assertTrue(any("dsr_global_min" in p and "looser" in p for p in bar.check_criteria(c, "long-term")))

    def test_a_missing_or_unknown_criterion_is_named(self):
        c = bar.default_criteria("day-trader")
        del c["worst_year_limit"]
        c["my_new_gate"] = 1
        probs = bar.check_criteria(c, "day-trader")
        self.assertTrue(any("worst_year_limit" in p and "missing" in p for p in probs))
        self.assertTrue(any("my_new_gate" in p and "unknown" in p for p in probs))

    def test_a_stricter_criterion_is_allowed(self):
        c = bar.default_criteria("long-term")
        c["dsr_family_min"] = 0.99
        c["worst_fall_limit"] = -0.15
        self.assertEqual(bar.check_criteria(c, "long-term"), [])

    def test_a_day_trader_cannot_borrow_the_long_term_limit(self):
        c = bar.default_criteria("day-trader")
        c["worst_fall_limit"] = bar.WORST_FALL_LIMIT["long-term"]
        self.assertTrue(any("worst_fall_limit" in p for p in bar.check_criteria(c, "day-trader")))


if __name__ == "__main__":
    unittest.main()
