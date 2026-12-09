"""Self-tests for tools/strategy_search (research only). Synthetic data; skipped on bare Python without pandas/scipy."""
import unittest

try:
    import numpy as np
    import pandas as pd
    import scipy  # noqa: F401
    HAVE = True
except ImportError:  # the daily run uses bare Python
    HAVE = False


@unittest.skipUnless(HAVE, "needs numpy, pandas and scipy")
class StrategySearchEngine(unittest.TestCase):
    def setUp(self):
        from tools.strategy_search import engine
        self.E = engine
        rng = np.random.default_rng(1)
        idx = pd.period_range("2000-01", periods=120, freq="M")
        self.R = pd.DataFrame({"A": rng.normal(0.01, 0.04, 120), "B": rng.normal(0.005, 0.02, 120)}, index=idx)
        self.R["CASH"] = 0.002

    def test_buy_and_hold_without_costs_matches_asset(self):
        w = pd.DataFrame({"A": 1.0}, index=self.R.index)
        out = self.E.run(w, self.R, {}, 0.0)
        # the first month has no position yet (weights decided at month end are held the next month)
        self.assertAlmostEqual(out["net"].iloc[0], 0.002)
        self.assertTrue(np.allclose(out["net"].iloc[1:], self.R["A"].iloc[1:]))

    def test_weights_are_applied_one_month_later(self):
        w = pd.DataFrame({"A": 0.0}, index=self.R.index)
        w.iloc[10, 0] = 1.0  # decided at the end of month 10
        out = self.E.run(w, self.R, {}, 0.0)
        self.assertAlmostEqual(out["net"].iloc[11], self.R["A"].iloc[11])
        self.assertAlmostEqual(out["net"].iloc[10], 0.002)

    def test_costs_charge_turnover(self):
        w = pd.DataFrame({"A": [1.0, 0.0] * 60}, index=self.R.index)
        free = self.E.run(w, self.R, {}, 0.0)["net"].sum()
        paid = self.E.run(w, self.R, {}, 0.001)["net"].sum()
        self.assertLess(paid, free)

    def test_missing_prices_earn_cash_and_are_flagged(self):
        R = self.R.copy()
        R.iloc[:50, 0] = np.nan
        out = self.E.run(pd.DataFrame({"A": 1.0}, index=R.index), R, {}, 0.0)
        self.assertTrue(out["missing"].iloc[1:50].all())
        self.assertAlmostEqual(out["net"].iloc[20], 0.002)

    def test_deflated_sharpe_falls_with_more_trials(self):
        a = self.E.deflated_sharpe(0.2, 10, 0.003, 240, 0.0, 3.0)["dsr"]
        b = self.E.deflated_sharpe(0.2, 1000, 0.003, 240, 0.0, 3.0)["dsr"]
        self.assertGreater(a, b)

    def test_reality_check_finds_no_edge_in_noise(self):
        rng = np.random.default_rng(3)
        X = rng.normal(0, 0.03, (200, 40))
        self.assertGreater(self.E.reality_check(X, draws=300)["p"], 0.05)


if __name__ == "__main__":
    unittest.main()
