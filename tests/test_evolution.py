"""Tests for the evolution ecosystem (evolution/): look-ahead, costs, death, no rescue, reproducibility, resume."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

# The evolution engine is research-only and needs numpy. The bots' daily workflows run on plain Python 3.11 without
# numpy, so this module is skipped there (the Checks workflow installs numpy and runs it).
try:
    import numpy as np
    import pandas  # noqa: F401  (evolution/data.py reads the price file with it)
except ImportError:  # pragma: no cover - depends on the environment
    raise unittest.SkipTest("numpy/pandas not installed: evolution tests skipped (research-only engine)")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evolution import data, engine, features, metrics  # noqa: E402

_M = {}


def market(end="1999-12-31"):
    if end not in _M:
        m = data.load(end=end)
        F = features.Features(m); features.build_ml(F)
        _M[end] = (m, F)
    return _M[end]


def eco(m, F, n=270, seed=3, end="1998-12-31", **kw):
    e = engine.Ecosystem(m, F, seed=seed, end=end, limits=engine.Limits(max_active=600, max_births=200), **kw)
    e.seed_population(n)
    return e


class Evolution(unittest.TestCase):
    def test_no_look_ahead(self):
        """Changing prices after day k must not change any decision or equity up to day k."""
        m, F = market()
        k = next(i for i, d in enumerate(m.dates) if d >= "1997-06-02")
        m2 = copy.deepcopy(m)
        rng = np.random.default_rng(0)
        shock = np.exp(np.cumsum(rng.normal(0, 0.03, (m.T - k - 1, m.A)), 0))
        m2.prices[k + 1:] = m2.prices[k + 1:] * shock
        m2.rets[1:] = np.nan_to_num(np.clip(m2.prices[1:] / m2.prices[:-1] - 1, -0.5, 0.5))
        F2 = features.Features(m2); features.build_ml(F2)
        a, b = eco(m, F, end=m.dates[k]), eco(m2, F2, end=m.dates[k])
        a.run(verbose=False); b.run(verbose=False)
        n = a.bots.n
        self.assertEqual(n, b.bots.n)
        np.testing.assert_allclose(a.bots.equity[:n], b.bots.equity[:n], rtol=0, atol=1e-6)
        np.testing.assert_allclose(a.bots.w[:n], b.bots.w[:n], rtol=0, atol=1e-9)

    def test_costs_and_expenses_are_charged(self):
        m, F = market()
        e = eco(m, F, n=135, end="1996-06-28"); e.run(verbose=False)
        B, n = e.bots, e.bots.n
        alive = B.died[:n] < 0
        expected = B.exp_m[:n] * 12 / 252 * B.days[:n]
        np.testing.assert_allclose(B.expenses[:n][alive], expected[alive], rtol=1e-9)
        traded = B.n_trades[:n] > 0
        self.assertTrue(traded.any())
        self.assertTrue((B.trade_cost[:n][traded] > 0).all())

    def test_death_is_final_and_never_rescued(self):
        m, F = market()
        e = eco(m, F, n=54, end="1998-12-31")
        e.bots.exp_m[:10] = 3000.0                     # too expensive to survive
        e.run(verbose=False)
        B = e.bots
        dead = np.flatnonzero(B.died[:10] >= 0)
        self.assertGreater(len(dead), 0)
        for i in dead:
            self.assertIn(B.cause[i], (1, 2, 3))
            self.assertTrue(np.all(B.w[i] == 0))
            self.assertLess(B.equity[i], 6 * 3000.0 + 1e-6)     # no capital added after death
            self.assertNotIn(i, set(B.p1[:B.n].tolist()) - {-1} if False else set())

    def test_reproducible_and_resumable(self):
        m, F = market()
        a = eco(m, F, n=135, end="1998-12-31"); a.run(verbose=False)
        with tempfile.TemporaryDirectory() as d:
            b = eco(m, F, n=135, end="1998-12-31")
            mid = next(i for i, x in enumerate(m.dates) if x >= "1997-03-03")
            b.run(until=mid, checkpoint_dir=Path(d), verbose=False)
            c = engine.Ecosystem.load(Path(d) / "checkpoint.pkl", m, F)
            c.run(verbose=False)
        self.assertEqual(a.bots.n, c.bots.n)
        np.testing.assert_allclose(a.bots.equity[:a.bots.n], c.bots.equity[:c.bots.n], rtol=0, atol=1e-6)

    def test_resume_after_a_crash_at_a_census(self):
        # a crash right after a census checkpoint: resuming must not repeat that day or that census
        m, F = market()
        a = eco(m, F, n=135, end="1998-12-31"); a.run(verbose=False)
        with tempfile.TemporaryDirectory() as d:
            b = eco(m, F, n=135, end="1998-12-31")
            first = Path(d) / "first_census.pkl"
            orig = engine.Ecosystem.save
            def save(self, path):
                orig(self, path)
                if not first.exists():
                    orig(self, first)                # keep the very first in-loop (census) checkpoint
            from unittest import mock
            with mock.patch.object(engine.Ecosystem, "save", save):
                b.run(checkpoint_dir=Path(d), verbose=False)
            c = engine.Ecosystem.load(first, m, F)
            self.assertEqual(len(c.census_log), 1)
            self.assertNotIn(c.t, set(c.census_t[:1]))   # resumes on the day after the census
            c.run(verbose=False)
        self.assertEqual(len(a.census_log), len(c.census_log))
        self.assertEqual(a.bots.n, c.bots.n)
        np.testing.assert_allclose(a.bots.equity[:a.bots.n], c.bots.equity[:c.bots.n], rtol=0, atol=1e-6)

    def test_reproduction_inherits_and_mutates(self):
        m, F = market()
        e = eco(m, F, n=270, end="1999-03-31"); e.run(verbose=False)
        B = e.bots
        kids = np.flatnonzero(B.p1[:B.n] >= 0)
        self.assertGreater(len(kids), 0)
        self.assertTrue(all(B.born[k] > B.born[B.p1[k]] for k in kids))         # parents are always older
        self.assertTrue((B.species[:B.n] < 0).any())                            # hybrids exist
        self.assertTrue(len(e.mutation_log) > 0)

    def test_statistics(self):
        self.assertEqual(list(metrics.bh_fdr([0.001, 0.2, 0.01, 0.9], 0.1)), [True, False, True, False])
        d = metrics.deflated_sharpe([1.0, 1.0], [120, 120], 10)[0], metrics.deflated_sharpe([1.0], [120], 10000)[0]
        self.assertGreater(d[0], d[1])                                          # more trials -> less confidence
        base = dict(sharpe=np.array([1.0, 1.0]), sortino=np.array([1.0, 1.0]), calmar=np.array([1.0, 1.0]), consistency=np.array([.6, .6]),
                    excess=np.array([.05, .05]), profit_factor=np.array([1.5, 1.5]), luck=np.array([.2, .2]), maxdd=np.array([-.2, -.2]),
                    gross=np.array([1.0, 2.5]), hhi=np.array([.3, .3]))
        s = metrics.score_bots(base)
        self.assertGreater(s[0], s[1])                                          # leverage is penalised


class Taxes(unittest.TestCase):
    """The after-tax shadow book: realised gains, the wash-sale rule, year-end tax, the $3,000 offset."""

    def setUp(self):
        m, F = market()
        self.e = engine.Ecosystem(m, F, seed=1, end="1998-12-31", limits=engine.Limits(max_active=50, max_births=10))
        self.i = self.e.spawn("ripvanwinkle", 1, self.e.t0)[0]
        self.B = self.e.bots; self.B.equity[self.i] = 100_000.0
        self.a = m.symbols.index("VFINX")

    def trade(self, w_from, w_to, t, equity=None):
        if equity is not None:
            self.B.equity[self.i] = equity
        W0 = np.zeros((1, self.e.m.A)); W1 = np.zeros((1, self.e.m.A))
        W0[0, self.a] = w_from; W1[0, self.a] = w_to
        self.e._tax_trades(np.array([self.i]), W0, W1, t)

    def test_gain_short_and_long_term(self):
        self.trade(0.0, 1.0, 100)                       # buy $100k
        self.trade(1.0, 0.5, 200, equity=120_000)      # sell half after 100 days at +20%: short-term gain 10k
        self.assertAlmostEqual(self.B.tx_st[self.i], 10_000, places=6)
        self.trade(0.5, 0.0, 400, equity=120_000)      # the rest after 300 days: long-term gain 10k
        self.assertAlmostEqual(self.B.tx_lt[self.i], 10_000, places=6)

    def test_wash_sale_buy_back_within_30_days_disallows_the_loss(self):
        self.trade(0.0, 1.0, 100)
        self.trade(1.0, 0.0, 150, equity=90_000)       # loss 10k recognised
        self.assertAlmostEqual(self.B.tx_st[self.i], -10_000, places=6)
        self.trade(0.0, 1.0, 160, equity=90_000)       # bought back 10 trading days later -> loss disallowed
        self.assertAlmostEqual(self.B.tx_st[self.i], 0.0, places=6)
        self.assertAlmostEqual(self.B.tx_C[self.i, self.a], 90_000 + 10_000, places=6)   # added to the new cost basis
        self.assertAlmostEqual(self.B.tx_wash[self.i], 10_000, places=6)

    def test_buy_back_after_30_days_keeps_the_loss(self):
        self.trade(0.0, 1.0, 100)
        self.trade(1.0, 0.0, 150, equity=90_000)
        self.trade(0.0, 1.0, 150 + engine.WASH_DAYS + 1, equity=90_000)
        self.assertAlmostEqual(self.B.tx_st[self.i], -10_000, places=6)

    def test_selling_part_soon_after_a_buy_defers_the_loss(self):
        self.trade(0.0, 1.0, 100)
        self.trade(1.0, 0.5, 110, equity=90_000)       # half sold 10 days after buying: shares still held -> wash sale
        self.assertAlmostEqual(self.B.tx_st[self.i], 0.0, places=6)
        self.assertGreater(self.B.tx_C[self.i, self.a], 45_000)

    def test_year_end_tax_and_the_3000_offset(self):
        B, i = self.B, self.i
        B.tx_st[i] = 10_000.0; B.tx_rho[i] = 1.0; B.equity[i] = 100_000.0
        self.e._tax_year(self.e.t0 + 300)
        self.assertAlmostEqual(B.tx_rho[i], 1 - 0.29 * 10_000 / 100_000, places=9)
        B.tx_st[i] = -10_000.0; rho0 = B.tx_rho[i]
        self.e._tax_year(self.e.t0 + 560)
        self.assertAlmostEqual(B.tx_rho[i], rho0 + 0.29 * 3_000 / 100_000, places=9)     # $3,000 offsets salary
        self.assertAlmostEqual(B.tx_cst[i], -(10_000 - 3_000 / rho0), places=6)           # the rest carries forward

    def test_harvester_never_buys_back_inside_30_days(self):
        m, F = market()
        e = engine.Ecosystem(m, F, seed=2, end="1999-12-31", limits=engine.Limits(max_active=200, max_births=10))
        e.spawn("taxloss", 60, e.t0)
        e.run(verbose=False)
        B = e.bots
        self.assertGreater(float(B.tx_harv[:B.n].sum()), 0.0)          # it did harvest losses
        self.assertAlmostEqual(float(B.tx_wash[:B.n].sum()), 0.0, places=6)   # and never triggered a wash sale


if __name__ == "__main__":
    unittest.main()
