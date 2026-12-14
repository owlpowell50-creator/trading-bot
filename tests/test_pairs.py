"""Pairs trading study (tools/pairs, PLAYBOOK section 38): cointegration tests equal statsmodels', hedge ratios and
z-scores are exact and point in time, the book never uses tomorrow's price, costs and borrow are charged, the broker's
short list is respected, the re-test retires pairs, every pair counts as a trial, and nothing here can trade."""
import math
import random
import unittest
from pathlib import Path

from tools.pairs import backtest as BT, coint as C, costs as CO, hedge as HG, screen as S, universe as U
from tools.pairs import _statarb_costs as COPY

ROOT = Path(__file__).resolve().parents[1]

# statsmodels 0.15.0 on synth() below: coint(y, x, maxlag=10) and coint_johansen(..., 0, 1) (computed 14 Dec 2026)
REF = {True: (-4.87645031703464, 0.000275976659197674, [26.36609440730291, 2.672233001055322], [23.69386140624759, 2.672233001055322]),
       False: (-2.074271746748477, 0.48982037686843094, [9.319739144727423, 2.705571497730922], [6.614167646996501, 2.705571497730922])}


def synth(n=600, seed=3, coint=True):
    """x a random walk in logs; y = 0.5 + 1.2 x + AR(1) noise (cointegrated) or an independent random walk."""
    rng = random.Random(seed)
    x = [0.0]
    for _ in range(n - 1):
        x.append(x[-1] + rng.gauss(0, 0.01))
    e = w = 0.0
    y = []
    for t in range(n):
        if coint:
            e = 0.9 * e + rng.gauss(0, 0.01)
            y.append(0.5 + 1.2 * x[t] + e)
        else:
            w += rng.gauss(0, 0.01)
            y.append(w)
    return y, x


def market(n=900, seed=11, pairs=(("AAA", "BBB"), ("CCC", "DDD"), ("EEE", "FFF"))):
    """A small synthetic data set in tools.pairs.data's shape: cointegrated pairs, SPY and BIL."""
    rng = random.Random(seed)
    days = [f"{2010 + k // 250}-{1 + (k % 250) // 21:02d}-{1 + (k % 250) % 21:02d}" for k in range(n)]
    logp = {}
    for a, b in pairs:
        x, e, xs, ys = 4.0, 0.0, [], []
        for _ in range(n):
            x += rng.gauss(0, 0.012)
            e = 0.93 * e + rng.gauss(0, 0.01)
            xs.append(x)
            ys.append(0.3 + 0.9 * x + e)
        logp[a], logp[b] = ys, xs
    s = 5.0
    logp["SPY"] = [s := s + rng.gauss(0.0003, 0.01) for _ in range(n)]
    logp["BIL"] = [4.0 + 0.00005 * k for k in range(n)]
    D = {"days": days, "logp": logp, "ret": {}, "adv": {}, "sigma": {}, "missing": []}
    for k, v in logp.items():
        D["ret"][k] = [None] + [math.exp(b - a) - 1 for a, b in zip(v, v[1:])]
        D["adv"][k] = [5e8] * n
        D["sigma"][k] = [0.015] * n
    return D, [(a, b, "test", "synthetic") for a, b in pairs]


class Cointegration(unittest.TestCase):
    def test_engle_granger_and_johansen_equal_statsmodels(self):
        for c in (True, False):
            y, x = synth(coint=c)
            eg = C.engle_granger(y, x, maxlag=10)
            jo = C.johansen_trace(y, x)
            stat, p, tr, me = REF[c]
            self.assertAlmostEqual(eg["stat"], stat, places=9)
            self.assertAlmostEqual(eg["p"], p, places=9)
            for a, b in zip(jo["trace"], tr):
                self.assertAlmostEqual(a, b, places=8)
            for a, b in zip(jo["max_eig"], me):
                self.assertAlmostEqual(a, b, places=8)

    def test_against_statsmodels_when_installed(self):
        try:
            import numpy as np
            from statsmodels.tsa.stattools import adfuller, coint
            from statsmodels.tsa.vector_ar.vecm import coint_johansen
        except ImportError:
            self.skipTest("statsmodels not installed (the stored reference values above still apply)")
        for seed in (1, 2, 5):
            y, x = synth(n=400, seed=seed)
            s = coint(y, x, maxlag=6)
            eg = C.engle_granger(y, x, maxlag=6)
            self.assertAlmostEqual(eg["stat"], float(s[0]), places=8)
            self.assertAlmostEqual(eg["p"], float(s[1]), places=8)
            for k, v in zip(("1%", "5%", "10%"), s[2]):
                self.assertAlmostEqual(eg["crit"][k], float(v), places=8)
            J = coint_johansen(np.column_stack([y, x]), 0, 1)
            self.assertAlmostEqual(C.johansen_trace(y, x)["trace"][0], float(J.lr1[0]), places=6)
            a = adfuller(y, regression="c", autolag="AIC")
            self.assertAlmostEqual(C.adf(y, trend="c")["stat"], float(a[0]), places=8)

    def test_cointegrated_pair_passes_and_random_walks_do_not(self):
        y, x = synth()
        self.assertLess(C.engle_granger(y, x)["p"], 0.01)
        self.assertGreaterEqual(C.johansen_trace(y, x)["rank_95"], 1)
        self.assertAlmostEqual(C.engle_granger(y, x)["beta"], 1.2, delta=0.15)
        y2, x2 = synth(coint=False)
        self.assertGreater(C.engle_granger(y2, x2)["p"], 0.05)
        self.assertEqual(C.johansen_trace(y2, x2)["rank_95"], 0)

    def test_half_life_of_ar1(self):
        rng = random.Random(4)
        s, e = [], 0.0
        for _ in range(20000):
            e = 0.9 * e + rng.gauss(0, 1)
            s.append(e)
        self.assertAlmostEqual(C.half_life(s), math.log(2) / -math.log(0.9), delta=0.5)
        self.assertIsNone(C.half_life([float(k) for k in range(50)]))


class HedgeAndZ(unittest.TestCase):
    def test_rolling_ols_equals_direct_least_squares(self):
        y, x = synth(n=200)
        B, A = HG.rolling_ols(y, x, 60)
        for t in (59, 100, 199):
            r = C.ols(y[t - 59:t + 1], [[v, 1.0] for v in x[t - 59:t + 1]])
            self.assertAlmostEqual(B[t], r["b"][0], places=9)
            self.assertAlmostEqual(A[t], r["b"][1], places=9)
        self.assertIsNone(B[58])

    def test_zscore_equals_brute_force_with_todays_beta(self):
        y, x = synth(n=150)
        beta = HG.rolling_ols(y, x, 60)[0]
        z = HG.zscore(y, x, beta, 20)
        for t in (80, 149):
            s = [y[k] - beta[t] * x[k] for k in range(t - 19, t + 1)]
            m = sum(s) / 20
            sd = math.sqrt(sum((v - m) ** 2 for v in s) / 19)
            self.assertAlmostEqual(z[t], (s[-1] - m) / sd, places=8)

    def test_kalman_finds_the_hedge_ratio(self):
        y, x = synth(n=1500, seed=9)
        b = HG.kalman(y, x)[0]
        self.assertAlmostEqual(sum(b[-200:]) / 200, 1.2, delta=0.25)

    def test_no_look_ahead_in_signals(self):
        y, x = synth(n=400)
        for cut in (150, 300):
            for fn in (lambda a, b: HG.rolling_ols(a, b, 60)[0], lambda a, b: HG.kalman(a, b)[0]):
                full, part = fn(y, x), fn(y[:cut], x[:cut])
                self.assertEqual(full[:cut], part)
            beta = HG.rolling_ols(y, x, 60)[0]
            self.assertEqual(HG.zscore(y, x, beta, 20)[:cut], HG.zscore(y[:cut], x[:cut], beta[:cut], 20))


class Book(unittest.TestCase):
    def setUp(self):
        self.D, self.pairs = market()
        self.act = {f"{a}/{b}": [True] * len(self.D["days"]) for a, b, *_ in self.pairs}

    def test_no_look_ahead_in_the_book(self):
        """Changing prices after day j changes nothing up to day j's return."""
        p = {"hedge": "ols", "lookback": 20, "k": 1.5}
        r1 = BT.run(self.D, self.pairs, self.act, p)
        j = 700
        D2 = {k: (dict(v) if isinstance(v, dict) else v) for k, v in self.D.items()}
        for s in ("AAA", "BBB", "CCC"):
            D2["logp"][s] = self.D["logp"][s][:j + 1] + [v + 0.3 for v in self.D["logp"][s][j + 1:]]
            lp = D2["logp"][s]
            D2["ret"][s] = [None] + [math.exp(b - a) - 1 for a, b in zip(lp, lp[1:])]
        r2 = BT.run(D2, self.pairs, self.act, p)
        self.assertEqual(r1["returns"][:j], r2["returns"][:j])     # returns[j-1] is day j's return
        self.assertNotEqual(r1["returns"][j:], r2["returns"][j:])

    def test_trades_happen_costs_and_borrow_are_charged_and_scale(self):
        p = {"hedge": "kalman", "lookback": 20, "k": 2.0}
        r1 = BT.run(self.D, self.pairs, self.act, p)
        r2 = BT.run(self.D, self.pairs, self.act, p, cost_mult=2.0)
        self.assertGreater(len(r1["trades"]), 10)
        self.assertGreater(sum(r1["costs"]), 0)
        self.assertAlmostEqual(sum(r2["costs"]), 2 * sum(r1["costs"]), delta=0.1 * sum(r1["costs"]))
        held = [c for c, o in zip(r1["costs"], r1["open"]) if o > 0]
        self.assertTrue(all(c > 0 for c in held))                 # borrow is charged every day a short is held

    def test_position_limits(self):
        D, pairs = market(pairs=tuple((f"Y{k}", f"X{k}") for k in range(8)), seed=5)
        act = {f"{a}/{b}": [True] * len(D["days"]) for a, b, *_ in pairs}
        r = BT.run(D, pairs, act, {"hedge": "ols", "lookback": 20, "k": 1.5})
        self.assertLessEqual(max(r["open"]), BT.MAX_OPEN)
        self.assertLessEqual(max(r["gross"]), BT.MAX_OPEN * BT.PAIR_GROSS * 1.25)   # drift between entries only
        self.assertEqual(max(r["open"]), BT.MAX_OPEN)

    def test_unshortable_leg_blocks_that_side_only(self):
        p = {"hedge": "ols", "lookback": 20, "k": 1.5}
        r = BT.run(self.D, self.pairs, self.act, p, oneway={"AAA/BBB": {"AAA": False, "BBB": True}})
        dirs = {t["dir"] for t in r["trades"] if t["pair"] == "AAA/BBB"}
        self.assertEqual(dirs, {"long spread"})                   # shorting AAA (short spread) never happens

    def test_retired_pair_is_closed_and_not_reentered(self):
        p = {"hedge": "ols", "lookback": 20, "k": 1.5}
        n = len(self.D["days"])
        act = dict(self.act)
        act["AAA/BBB"] = [True] * 500 + [False] * (n - 500)
        r = BT.run(self.D, self.pairs, act, p)
        after = [t for t in r["trades"] if t["pair"] == "AAA/BBB" and t["entry"] >= self.D["days"][500]]
        self.assertEqual(after, [])
        self.assertTrue(all(t["exit"] is None or t["exit"] <= self.D["days"][500] for t in r["trades"] if t["pair"] == "AAA/BBB"))


class Screen(unittest.TestCase):
    def test_retest_hysteresis(self):
        D, pairs = market(n=10)
        tests = {"AAA/BBB": [{"i": 1, "p": 0.04}, {"i": 3, "p": 0.08}, {"i": 5, "p": 0.2}, {"i": 7, "p": 0.07}]}
        a = S.active_paths(D, pairs[:1], tests, "rolling")["AAA/BBB"]
        self.assertEqual(a, [False, True, True, True, True, False, False, False, False, False])
        b = S.active_paths(D, pairs[:1], tests, "build", {"AAA/BBB": {"qualified": False}})["AAA/BBB"]
        self.assertFalse(any(b))
        self.assertEqual(S.retirements(tests)["AAA/BBB"], {"tests": 4, "admitted": 1, "retired": 1, "quarters_active": 2})

    def test_build_screen_uses_build_period_only(self):
        D, pairs = market(n=900)
        q1 = S.build_screen(D, pairs, end=D["days"][400])
        D2 = {k: (dict(v) if isinstance(v, dict) else v) for k, v in D.items()}
        D2["logp"]["AAA"] = D["logp"]["AAA"][:401] + [v + 1.0 for v in D["logp"]["AAA"][401:]]
        q2 = S.build_screen(D2, pairs, end=D["days"][400])
        self.assertEqual(q1, q2)
        self.assertTrue(q1["AAA/BBB"]["qualified"])


class Safety(unittest.TestCase):
    def test_cost_copy_equals_the_shared_model(self):
        try:
            from tools.statarb import costs as shared
        except ImportError:
            self.skipTest("tools/statarb not on this branch yet: the copy is the model")
        self.assertEqual(shared.TIERS, COPY.TIERS)
        for adv in (None, 1e6, 6e6, 3e7, 2e8):
            self.assertEqual(shared.trade_cost_bps(1e4, adv, 0.02, True), COPY.trade_cost_bps(1e4, adv, 0.02, True))
            self.assertEqual(shared.borrow_bps_year(adv), COPY.borrow_bps_year(adv))

    def test_costs(self):
        self.assertEqual(CO.leg_cost(0, 1e8, 0.01, True), 0.0)
        self.assertGreater(CO.leg_cost(0.1, 1e6, 0.02, True), CO.leg_cost(0.1, 1e9, 0.02, True))
        self.assertAlmostEqual(CO.borrow_per_day(-0.1, 1e9), 0.1 * 30 / 1e4 / 252)

    def test_every_pair_has_a_reason_and_no_duplicates(self):
        names = [U.name(p) for p in U.PAIRS]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(len(p[3]) > 20 and p[0] != p[1] for p in U.PAIRS))

    def test_research_only(self):
        code = "\n".join(f.read_text() for f in (ROOT / "tools" / "pairs").glob("*.py"))
        for w in ("submit_order", "place_order", "/v2/orders", "strategy_config.set", "halt.json", "kill.json",
                  "off_switch", "live_trading_confirmed"):
            self.assertNotIn(w, code)
        self.assertNotIn("POST", code)

    def test_every_pair_tried_is_a_trial(self):
        from tools.pairs import study
        spec = study._spec("rolling", len(U.PAIRS), 12, U.PAIRS, {})
        self.assertEqual(spec["trial_family"]["trials"], len(U.PAIRS) * 12)
        self.assertEqual(spec["trial_family"]["name"], study.FAMILY)


if __name__ == "__main__":
    unittest.main()
