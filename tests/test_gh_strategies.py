"""Self-tests for tools/gh_strategies (research only). Skipped on bare Python without numpy/pandas."""
import json
import unittest
from pathlib import Path

try:
    import numpy as np
    import pandas as pd
    HAVE = True
except ImportError:  # the daily run uses bare Python
    HAVE = False

FIX = Path(__file__).resolve().parent / "fixtures" / "gh_strategies_original.json"


@unittest.skipUnless(HAVE, "needs numpy and pandas")
class GhStrategiesRules(unittest.TestCase):
    def setUp(self):
        from tools.gh_strategies import engine, rules
        self.R, self.E = rules, engine

    def test_ports_match_the_vendored_originals(self):
        # fixture = the je-suis-tm functions themselves, lifted by AST and run on seeded bars (pandas 2.2)
        f = json.loads(FIX.read_text())
        b = f["bars"]
        real = self.R.parabolic_sar(np.array(b["high"]), np.array(b["low"]), np.array(b["close"]))
        self.assertTrue(np.allclose(real, f["sar_real"], rtol=0, atol=1e-12))
        self.assertTrue((self.R.sar_positions(b["high"], b["low"], b["close"]) == np.array(f["sar_positions"])).all())
        self.assertTrue((self.R.ha_signals(b["open"], b["high"], b["low"], b["close"]) == np.array(f["ha_signals"])).all())

    def test_no_look_ahead_next_open(self):
        s = pd.Series([0.0, 1.0, 1.0, 0.0], index=pd.bdate_range("2020-01-01", periods=4))
        self.assertEqual(self.R.next_open(s).tolist(), [0.0, 0.0, 1.0, 1.0])

    def test_opex_week(self):
        d = pd.bdate_range("2024-03-01", "2024-03-29")
        w = self.R.opex_week_weights(d)
        self.assertEqual(list(w[w > 0].index.strftime("%m-%d")), ["03-11", "03-12", "03-13", "03-14"])

    def test_january_barometer(self):
        d = pd.bdate_range("2019-12-02", "2021-02-26")
        px = pd.Series(np.linspace(100, 120, len(d)), index=d)  # rising: January positive -> hold all year
        w = self.R.january_barometer_weights(d, px)
        self.assertEqual(w.loc["2020-06-01"], 1.0)
        px2 = px.copy()
        px2.loc["2020-01-31"] = 50.0  # January 2020 negative -> out until 2021
        w2 = self.R.january_barometer_weights(d, px2)
        self.assertEqual(w2.loc["2020-06-01"], 0.0)
        self.assertEqual(w2.loc["2021-01-04"], 1.0)

    def test_vix_hysteresis(self):
        v = pd.Series([20.0] * 10 + [40.0] + [20.0] * 3 + [5.0])
        pos = self.R.vix_positions(v, window=5)
        self.assertEqual(pos.iloc[10], 1.0)
        self.assertEqual(pos.iloc[12], 1.0)   # keeps the position in the middle band
        self.assertEqual(pos.iloc[14], 0.0)

    def test_lunar_phase_known_new_moon(self):
        # new moon 2024-04-08 18:21 UTC (USNO): the week around it is long, a week before full moon is not
        self.assertLess(min(self.R.moon_age_days(pd.Timestamp("2024-04-08 18:21")),
                            29.53 - self.R.moon_age_days(pd.Timestamp("2024-04-08 18:21"))), 0.6)
        w = self.R.lunar_weights(pd.DatetimeIndex(["2024-04-08", "2024-04-17"]))
        self.assertEqual(w.tolist(), [1.0, 0.0])

    def test_costs_and_cash(self):
        idx = pd.bdate_range("2020-01-01", periods=3)
        r = self.E.run(pd.Series([1.0, 0.0, 0.0], index=idx), pd.Series([0.01, 0.01, 0.01], index=idx),
                       pd.Series(0.0001, index=idx), 0.001)
        self.assertAlmostEqual(r.iloc[0], 0.01 - 0.001)
        self.assertAlmostEqual(r.iloc[1], 0.0001 - 0.001)
        self.assertAlmostEqual(r.iloc[2], 0.0001)

    def test_holm(self):
        self.assertEqual(self.E.holm({"a": 0.001, "b": 0.06}), {"a": True, "b": False})
        self.assertEqual(self.E.holm({"a": 0.001, "b": 0.04}), {"a": True, "b": True})
        self.assertEqual(self.E.holm({"a": 0.03, "b": 0.04}), {"a": False, "b": False})


if __name__ == "__main__":
    unittest.main()
