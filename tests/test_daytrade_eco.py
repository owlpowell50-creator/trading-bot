"""Tests for the day-trading survival ecosystem (evolution/daytrade.py). Research only: needs numpy."""
import unittest
from datetime import date, timedelta

try:
    import numpy as np
except ImportError:  # pragma: no cover - depends on the environment
    raise unittest.SkipTest("numpy not installed: day-trading ecosystem tests skipped (research-only engine)")

from evolution import daytrade as DT


def weekdays(a, b):
    d, out = date.fromisoformat(a), []
    while d <= date.fromisoformat(b):
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def kernels(dates, G, S=1, seed=0, trade_p=0.5, sd=0.006):
    rng = np.random.default_rng(seed)
    D = len(dates)
    N = (rng.random((len(G), S, D)) < trade_p).astype(np.int8)
    R = np.where(N > 0, rng.normal(0.0002, sd, (len(G), S, D)), 0.0).astype(np.float32)
    return {"R": R, "N": N, "avail": np.ones((len(G), S), bool), "dates": dates, "symbols": [f"S{j}" for j in range(S)],
            "G": G, "live_orb_pair": np.zeros(D), "live_skill_core": np.zeros(D)}


class WashSales(unittest.TestCase):
    def setUp(self):
        self.dates = weekdays("2020-11-02", "2021-03-31")
        self.i = {d: k for k, d in enumerate(self.dates)}
        K = kernels(self.dates, [("ORB", {})], trade_p=0.0)
        K["R"][:] = 0.0; K["N"][:] = 0
        for d, r in (("2020-12-28", -0.01), ("2021-01-05", 0.005)):
            K["R"][0, 0, self.i[d]] = r; K["N"][0, 0, self.i[d]] = 1
        self.K = K

    def run_bot(self, wash):
        E = DT.DayEcosystem(self.K, seed=1, capacity=4)
        b = E.add(0, 1, 1.0, 0, wash, day=0, syms=[0])
        for d in range(1, E.D):
            E.step(d)
        return E, b

    def test_december_loss_washed_in_january_moves_to_next_year(self):
        E, b = self.run_bot(wash=0)
        y20, y21 = 0, 1
        self.assertAlmostEqual(E.real[b, y20], 0.0)                       # the 1,000 loss was disallowed in 2020
        self.assertAlmostEqual(E.deferred[b], 1000.0, places=2)           # ... and moved into 2021
        jan = 99000.0 * 0.005                                               # the January trade's gain on the after-tax account
        self.assertAlmostEqual(E.real[b, y21], jan - 1000.0, places=2)    # basis raised by the washed loss
        self.assertEqual(E.taxed_y[b], 1)                                   # 2020 settled (nothing due); 2021 is not over

    def test_december_habit_skips_the_symbol_so_the_loss_counts_this_year(self):
        E, b = self.run_bot(wash=1)
        self.assertAlmostEqual(E.real[b, 0], -1000.0, places=2)           # realized in 2020 ...
        self.assertAlmostEqual(E.deferred[b], 0.0)
        self.assertEqual(E.trades[b], 1)                                    # ... because the January trade was skipped
        self.assertAlmostEqual(E.refunds[b], 0.29 * 1000.0, places=2)     # a 2020 net loss offsets salary
        self.assertAlmostEqual(E.eq[b], 99000.0, places=2)

    def test_kill_switch_live_ends_the_bot(self):
        K = kernels(self.dates, [("ORB", {})], trade_p=0.0)
        K["R"][:] = 0.0; K["N"][:] = 0
        K["R"][0, 0, 10] = -0.025; K["N"][0, 0, 10] = 1
        E = DT.DayEcosystem(K, seed=1, capacity=4)
        live = E.add(0, 1, 1.0, 2, 0, day=0, syms=[0]); free = E.add(0, 1, 1.0, 0, 0, day=0, syms=[0])
        for d in range(1, E.D):
            E.step(d)
        self.assertEqual(E.died[live], 10); self.assertEqual(DT.CAUSES[E.cause[live]], "kill switch")
        self.assertEqual(E.died[free], -1)


class Ecosystem(unittest.TestCase):
    G = [("ORB", {}), ("ORB", {"x": 1}), ("RSI", {}), ("MACD", {}), ("RANDOM", {}), ("RANDOM", {"seed": 1})]

    def run_eco(self, K):
        E = DT.DayEcosystem(K, seed=5, capacity=4000, freeze="2018-12-31")
        cash = np.zeros(len(E.cal["me"]))
        days = E.run(per_family=60, cash_m=cash, log=lambda *a, **k: None)
        return E, days, cash

    def test_no_look_ahead_and_counts(self):
        dates = weekdays("2016-01-04", "2019-06-28")
        K = kernels(dates, self.G, S=4, seed=2)
        E1, days, cash = self.run_eco(K)
        cut = self.dates_index(dates, "2018-06-29")
        K2 = dict(K, R=K["R"].copy())
        K2["R"][:, :, cut + 1:] *= -3.0                                    # rewrite everything after the cut
        E2, _, _ = self.run_eco(K2)
        mo = int(E1.cal["month_of"][cut])
        n1 = int((E1.born[:E1.n] <= cut).sum())
        self.assertEqual(n1, int((E2.born[:E2.n] <= cut).sum()))
        np.testing.assert_array_equal(E1.Mpre[: mo + 1, :n1], E2.Mpre[: mo + 1, :n1])
        np.testing.assert_array_equal(E1.g[:n1], E2.g[:n1])
        s = DT.summarize(E1, days, cash, np.zeros(len(cash)), np.zeros(len(cash)))
        self.assertTrue(s["totals"]["counts_add_up"])
        self.assertGreater(len(E1.census_log), 1)
        self.assertEqual(sum(r["born"] for r in E1.census_log), E1.n - 60 * 4)  # births only at censuses
        self.assertTrue(all(E1.born[:E1.n] <= E1.freeze_day))                  # nothing born after the freeze

    @staticmethod
    def dates_index(dates, d):
        return max(i for i, x in enumerate(dates) if x <= d)


if __name__ == "__main__":
    unittest.main()
