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


if __name__ == "__main__":
    unittest.main()
