"""Self-tests for tools/statarb (statistical arbitrage research). numpy is needed; skipped without it (the Mac's Python).

  - no look-ahead: s-scores at day t from data cut at t equal those from the full data
  - the OU fit recovers a known half-life
  - a planted mean-reverting residual makes money; a random walk residual does not (after costs)
  - the book is hedged: its beta to the market is near zero on synthetic data with strong market moves
  - sector assignment finds the planted sectors
  - costs: tiers, square-root impact, borrow; capacity re-pricing at a larger capital costs more
  - no order, broker or limit-changing code in tools/statarb
"""
from __future__ import annotations

import copy
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None


def make_panel(T=600, N=90, seed=1, b=0.85, mkt_sd=0.01):
    from tools.statarb import data as D
    rng = np.random.default_rng(seed)
    dates = [f"{2010 + i // 250}-{1 + (i % 250) // 21:02d}-{1 + i % 21:02d}" for i in range(T)]
    rm = rng.normal(0.0004, mkt_sd, T)
    secf = rng.normal(0, 0.006, (T, 9))
    E = {"SPY": 100 * np.cumprod(1 + rm), "BIL": 100 * np.cumprod(1 + np.full(T, 0.0001))}
    for k, e in enumerate(D.SECTOR_ETFS):
        E[e] = 100 * np.cumprod(1 + rm + secf[:, k])
    sec = np.arange(N) % 9
    beta = rng.uniform(0.7, 1.3, N)
    X = np.zeros((T, N))
    for t in range(1, T):
        X[t] = b * X[t - 1] + rng.normal(0, 0.01, N)
    eps = np.vstack([np.zeros(N), np.diff(X, axis=0)])
    R = beta * rm[:, None] + secf[:, sec] + eps
    P = 50 * np.cumprod(1 + R, 0)
    return D.Panel(dates, [f"S{i:03d}" for i in range(N)], P, E, np.ones((T, N), bool), np.full((T, N), 5e7),
                   np.full((T, N), 50.0), {})


@unittest.skipIf(np is None, "numpy not installed")
class StatArb(unittest.TestCase):
    def setUp(self):
        from tools.statarb import model as M
        self._saved = (M.CORR_WIN, M.MIN_DAYS_SECTOR)
        M.CORR_WIN, M.MIN_DAYS_SECTOR = 120, 100

    def tearDown(self):
        from tools.statarb import model as M
        M.CORR_WIN, M.MIN_DAYS_SECTOR = self._saved

    def test_no_lookahead(self):
        from tools.statarb import model as M
        p = make_panel(T=420, N=60)
        for meth in ("etf", "pca"):
            full = M.compute(p, meth)
            for cut in (300, 410):
                q = copy.deepcopy(p)
                q.dates = q.dates[:cut + 1]
                q.P, q.member, q.adv, q.px = q.P[:cut + 1], q.member[:cut + 1], q.adv[:cut + 1], q.px[:cut + 1]
                q.E = {k: v[:cut + 1] for k, v in q.E.items()}
                part = M.compute(q, meth)
                self.assertTrue(np.allclose(part.s[cut], full.s[cut], equal_nan=True), (meth, cut))
                self.assertTrue(np.allclose(part.beta_m[cut], full.beta_m[cut], equal_nan=True))
                self.assertGreater(np.isfinite(full.s[cut]).sum(), 10)

    def test_future_change_does_not_move_past_scores(self):
        from tools.statarb import model as M
        p = make_panel(T=400, N=40)
        a = M.compute(p, "etf")
        q = copy.deepcopy(p)
        q.P[350:] *= 1.5                     # a shock after day 349
        b = M.compute(q, "etf")
        self.assertTrue(np.allclose(a.s[:350], b.s[:350], equal_nan=True))

    def test_ou_half_life(self):
        from tools.statarb import model as M
        rng = np.random.default_rng(3)
        bt, n = 0.8, 4000
        X = np.zeros((n, 50))
        for t in range(1, n):
            X[t] = bt * X[t - 1] + rng.normal(0, 1, 50)
        eps = np.vstack([X[:1], np.diff(X, axis=0)])
        m, sd, b, ok = M.ou_fit(eps)
        self.assertTrue(ok.all())
        self.assertAlmostEqual(float(np.median(b)), bt, delta=0.02)
        hl = np.median(M.half_life_days(b))
        self.assertAlmostEqual(float(hl), np.log(2) / -np.log(bt), delta=0.3)

    def test_planted_reversion_pays_and_random_walk_does_not(self):
        from tools.statarb import book as B, model as M
        good = make_panel(b=0.85)
        sg = B.simulate(good, M.compute(good, "etf"), 1.25, 130, len(good.dates) - 1)
        rw = make_panel(b=1.0, seed=2)
        sr = B.simulate(rw, M.compute(rw, "etf"), 1.25, 130, len(rw.dates) - 1)
        g, r = np.array(sg["net"]) - 0.0001, np.array(sr["net"]) - 0.0001     # over cash
        self.assertGreater(g.mean() / g.std() * 16, 3.0)
        self.assertLess(r.mean() / r.std() * 16, 1.0)
        self.assertGreater(sum(sg["n_long"]), 0)
        self.assertGreater(sum(sg["n_short"]), 0)
        self.assertTrue(all(x <= B.SLOTS for x in sg["n_long"] + sg["n_short"]))

    def test_book_is_market_neutral(self):
        from tools.statarb import book as B, data as D, model as M
        p = make_panel(mkt_sd=0.03, seed=5)
        sim = B.simulate(p, M.compute(p, "pca"), 1.25, 130, len(p.dates) - 1)
        rm = D.returns(p.E["SPY"])[131:]
        y = np.array(sim["net"])
        beta = np.cov(y, rm)[0, 1] / rm.var(ddof=1)
        self.assertLess(abs(beta), 0.05)

    def test_sector_assignment(self):
        from tools.statarb import data as D, model as M
        p = make_panel(T=300, N=45)
        sec = M.assign_sectors(D.returns(p.P), {e: D.returns(v) for e, v in p.E.items()}, 250)
        self.assertEqual(sec.tolist(), (np.arange(45) % 9).tolist())

    def test_costs(self):
        from tools.statarb import costs as C
        self.assertEqual(C.half_spread_bps(2e8), 2.0)
        self.assertEqual(C.half_spread_bps(3e6), 15.0)
        self.assertEqual(C.half_spread_bps(None), C.UNKNOWN_ADV_BPS)
        self.assertAlmostEqual(C.impact_bps(1e6, 1e8, 0.02), 0.02 * 0.1 * 1e4)
        self.assertGreater(C.impact_bps(4e6, 1e8, 0.02), C.impact_bps(1e6, 1e8, 0.02) * 1.99)
        self.assertEqual(C.borrow_bps_year(5e7), C.BORROW_LIQUID_BPS)
        self.assertEqual(C.borrow_bps_year(1e6), C.BORROW_OTHER_BPS)
        self.assertGreater(C.trade_cost_bps(1e5, 5e7, 0.02, sell=True), C.trade_cost_bps(1e5, 5e7, 0.02))

    def test_capacity_reprice(self):
        from tools.statarb import book as B, model as M
        p = make_panel(T=400, N=60)
        sim = B.simulate(p, M.compute(p, "etf"), 1.25, 130, len(p.dates) - 1)
        base = np.array(B.reprice(sim, B.CAPITAL))
        self.assertTrue(np.allclose(base, np.array(sim["net"]), atol=2e-6))
        big = np.array(B.reprice(sim, 1e10))
        self.assertLess(big.sum(), base.sum())

    def test_walk_forward_picks_only_from_past(self):
        from tools.statarb import run as RN
        dates = [f"{y}-06-{d:02d}" for y in range(2007, 2026) for d in range(1, 29)]
        runs = {}
        for i, (m, s) in enumerate([(m, s) for m in RN.GRID["method"] for s in RN.GRID["s_open"]]):
            # grid point i earns only after 2020: a walk-forward that peeked would pick it
            net = [(0.01 if (i == 5 and d >= "2021") else 0.0001 * (1 + (i == 0))) + 0.0005 * ((k % 3) - 1)
                   for k, d in enumerate(dates)]
            runs[f"method={m},s_open={s}"] = {"net": net, "costs": [0] * len(net), "borrow": [0] * len(net),
                                              "n_long": [1] * len(net), "n_short": [1] * len(net)}
        W = RN.walk_forward(dates, runs, [0.0] * len(dates))
        self.assertNotEqual(W["frozen"], "method=pca,s_open=1.5")
        self.assertEqual(set(W["picks"]), set(range(RN.FIRST_WF_YEAR, 2021)))

    def test_no_trading_code(self):
        bad = re.compile(r"alpaca|place_order|submit_order|robinhood|killswitch\.(trip|reset)|off_switch|halt\.json|"
                         r"strategy_config\.set|live_trading_confirmed", re.I)
        for f in (ROOT / "tools" / "statarb").glob("*.py"):
            self.assertIsNone(bad.search(f.read_text()), f.name)


if __name__ == "__main__":
    unittest.main()
