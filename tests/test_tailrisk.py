"""Tail-risk portfolio construction (tools/tailrisk): the Rockafellar-Uryasev LP, the locked limits, no look-ahead in
the walk-forward, the protocol registration and the proposal path that stays blocked."""
import ast
import tempfile
import unittest
from pathlib import Path

from bot import risk_lock as RL

try:
    import numpy as np
except ImportError:  # the bots' bare Python 3.11 has no numpy: the optimiser tests skip there
    np = None

ROOT = Path(__file__).resolve().parents[1]

try:
    import cvxpy  # noqa: F401
    HAVE_CVXPY = True
except ImportError:  # the Mac may not have it; GitHub's Checks installs it
    HAVE_CVXPY = False


def _scenarios(T=600, n=5, seed=4):
    rng = np.random.default_rng(seed)
    vol = np.array([0.004, 0.008, 0.012, 0.016, 0.02])[:n]
    R = rng.standard_t(4, size=(T, n)) * vol / np.sqrt(2) + 0.0003
    R[:, 3] -= np.where(rng.random(T) < 0.03, 0.05, 0.0)          # asset 3: fat left tail, decent variance
    return R


@unittest.skipUnless(HAVE_CVXPY, "cvxpy not installed: pip install cvxpy")
class Optimisers(unittest.TestCase):
    def setUp(self):
        from tools.tailrisk import optimize as O
        self.O = O
        self.R = _scenarios()

    def test_lp_optimum_equals_empirical_cvar(self):
        r = self.O.min_cvar(self.R, 0.95, 0.8)
        self.assertAlmostEqual(r["cvar"], self.O.cvar_of(self.R @ r["w"], 0.95), places=6)

    def test_fully_invested_long_only_capped(self):
        for res in (self.O.min_cvar(self.R, 0.95, 0.4), self.O.min_variance(self.R, 0.4)):
            w = res["w"]
            self.assertAlmostEqual(w.sum(), 1.0, places=9)
            self.assertTrue((w >= 0).all())
            self.assertTrue((w <= 0.4 + 1e-6).all())

    def test_min_cvar_beats_min_variance_on_cvar_and_vice_versa(self):
        a = self.O.min_cvar(self.R, 0.95, 0.8)["w"]
        b = self.O.min_variance(self.R, 0.8)["w"]
        self.assertLessEqual(self.O.cvar_of(self.R @ a), self.O.cvar_of(self.R @ b) + 1e-9)
        self.assertLessEqual(np.var(self.R @ b), np.var(self.R @ a) + 1e-12)

    def test_cvar_beats_any_random_portfolio(self):
        best = self.O.min_cvar(self.R, 0.95, 1.0)["cvar"]
        rng = np.random.default_rng(1)
        for _ in range(200):
            w = rng.dirichlet(np.ones(5))
            self.assertLessEqual(best, self.O.cvar_of(self.R @ w) + 1e-9)

    def test_target_return_is_met(self):
        mu = self.R.mean(axis=0)
        t = float(np.median(mu))
        for res in (self.O.min_cvar(self.R, 0.95, 0.8, t), self.O.min_variance(self.R, 0.8, t)):
            self.assertGreaterEqual(float(mu @ res["w"]), t - 1e-9)

    def test_frontier_is_monotone(self):
        f = self.O.frontier(self.R, "cvar", 6, 0.95, 0.8)
        cv = [p["cvar"] for p in f]
        self.assertTrue(all(b >= a - 1e-9 for a, b in zip(cv, cv[1:])))
        g = self.O.frontier(self.R, "mv", 6, 0.95, 0.8)
        vo = [p["vol"] for p in g]
        self.assertTrue(all(b >= a - 1e-9 for a, b in zip(vo, vo[1:])))

    def test_impossible_caps_refused(self):
        with self.assertRaises(ValueError):
            self.O.min_cvar(self.R, 0.95, 0.1)              # 5 x 10% cannot be fully invested

    def test_cap_is_the_locked_limit(self):
        self.assertEqual(self.O.limits()["cap"], RL.LIMITS["MAX_SINGLE_ASSET"])
        self.assertTrue(self.O.limits()["long_only"])


@unittest.skipUnless(HAVE_CVXPY, "cvxpy not installed: pip install cvxpy")
class WalkForward(unittest.TestCase):
    def test_no_look_ahead(self):
        """Changing every return after a rebalance day leaves that day's weights unchanged."""
        from tools.tailrisk import walk as W
        R = _scenarios(T=900)
        days = [f"{2010 + k // 252}-{1 + (k % 252) // 21:02d}-{1 + (k % 252) % 21:02d}" for k in range(900)]
        names = list("ABCDE")
        pol = W.policies(0.8)["min-CVaR"]
        a = W.run_policy(days, R, names, pol, 10.0, lookback=400)
        cut = a["rebalances"][3]["date"]
        i = days.index(cut)
        R2 = R.copy()
        R2[i + 1:] = _scenarios(T=900, seed=99)[i + 1:]
        b = W.run_policy(days, R2, names, pol, 10.0, lookback=400)
        for x, y in zip(a["rebalances"][:4], b["rebalances"][:4]):
            self.assertEqual(x, y)
        self.assertEqual(a["returns"][: i - days.index(a["rebalances"][0]["date"])],
                         b["returns"][: i - days.index(b["rebalances"][0]["date"])])

    def test_costs_are_charged_after_each_trade(self):
        from tools.tailrisk import walk as W
        R = np.zeros((500, 2))
        days = [f"{2010 + k // 252}-{1 + (k % 252) // 21:02d}-{1 + (k % 252) % 21:02d}" for k in range(500)]
        flip = {"n": 0}

        def pol(Rw, n):
            flip["n"] += 1
            return np.array([1.0, 0.0]) if flip["n"] % 2 else np.array([0.0, 1.0])
        out = W.run_policy(days, R, ["A", "B"], pol, 10.0, lookback=100)
        self.assertAlmostEqual(out["returns"][0], -0.001)           # first buy: turnover 1 x 10 bp
        self.assertAlmostEqual(min(out["returns"]), -0.002)         # each flip: turnover 2 x 10 bp

    def test_bootstrap_sign(self):  # numpy only; the class needs cvxpy anyway
        from tools.tailrisk import walk as W
        rng = np.random.default_rng(0)
        calm = rng.normal(0, 0.005, 2000)
        wild = calm * 3
        g = W.bootstrap_cvar_gap(list(calm), list(wild), draws=200)
        self.assertLess(g["ci95"][1], 0)


class Registry(unittest.TestCase):
    def test_protocol_registered_once_and_tamper_caught(self):
        from tools.tailrisk import registry as G
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "log.jsonl"
            G.register(p)
            G.register(p)                                           # idempotent
            self.assertEqual(G.verify(p), [])
            look1, look2 = G.record_look("t", p), G.record_look("t", p)
            self.assertTrue(look1["formal"])
            self.assertFalse(look2["formal"])
            txt = p.read_text().replace('"alpha": 0.95', '"alpha": 0.9')
            p.write_text(txt)
            self.assertTrue(G.verify(p))

    def test_changed_choice_refused(self):
        from tools.tailrisk import registry as G
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "log.jsonl"
            G.register(p)
            old = dict(G.PROTOCOL)
            try:
                G.PROTOCOL["lookback_days"] = 252
                with self.assertRaises(RuntimeError):
                    G.register(p)
            finally:
                G.PROTOCOL.clear()
                G.PROTOCOL.update(old)


class Proposal(unittest.TestCase):
    def test_path_is_never_open_for_a_live_change(self):
        from tools.tailrisk import proposal as PR
        st = PR.path_status()
        self.assertFalse(st["live_change_possible"])

    def test_limit_check(self):
        from tools.tailrisk import proposal as PR
        self.assertEqual(PR.check_limits({"SPY": 0.5, "IEF": 0.5}), [])
        self.assertTrue(PR.check_limits({"SPY": 0.9, "IEF": 0.1}))
        self.assertTrue(PR.check_limits({"SPY": 1.2, "IEF": -0.2}))
        self.assertTrue(PR.check_limits({"SPY": 0.5}))              # not fully invested

    def test_no_order_or_switch_code(self):
        banned = ("submit_order", "place_order", "alpaca", "strategy_config.set", "activate(", "approval_list.propose",
                  "halt.json", "off_switch", "decide(")
        for f in (ROOT / "tools" / "tailrisk").glob("*.py"):
            src = f.read_text()
            ast.parse(src)
            code = "\n".join(l for l in src.splitlines() if not l.strip().startswith("#"))
            body = code.split('"""', 2)[-1] if code.lstrip().startswith('"""') else code
            for b in banned:
                self.assertNotIn(b, body, f"{f.name} contains {b}")

    def test_card_without_run(self):
        from tools.tailrisk import report
        old = report.LATEST
        try:
            report.LATEST = Path(tempfile.gettempdir()) / "no-such-tailrisk.json"
            self.assertIn("No tail-risk run yet", report.card_html())
        finally:
            report.LATEST = old
        self.assertIsInstance(report.card_html({}), str)            # an empty run renders, never raises

if __name__ == "__main__":
    unittest.main()
