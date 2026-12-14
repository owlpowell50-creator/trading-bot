"""Tests for tools/risk: the five risk measures against hand-worked and textbook values, the out-of-range flags, the
views' missing-data behaviour, and that the scorecard is measurement only (no orders, no limit changes)."""
import ast
import math
import random
import unittest
from pathlib import Path
from statistics import NormalDist

from tools.risk import cards as C, metrics as X, scorecard as S

ROOT = Path(__file__).resolve().parents[1]


class Volatility(unittest.TestCase):
    def test_log_return_sd_and_annualising(self):
        r = [0.01, -0.02, 0.015, 0.0, -0.005]
        lr = [math.log1p(x) for x in r]
        m = sum(lr) / len(lr)
        sd = math.sqrt(sum((x - m) ** 2 for x in lr) / (len(lr) - 1))
        v = X.volatility(r)
        self.assertAlmostEqual(v["daily"], sd, places=12)
        self.assertAlmostEqual(v["annual"], sd * math.sqrt(252), places=12)

    def test_rolling_vol_matches_direct(self):
        rng = random.Random(1)
        r = [rng.gauss(0.0003, 0.01) for _ in range(200)]
        rv = X.rolling_vol(r, 60)
        self.assertIsNone(rv[58])
        for i in (59, 120, 199):
            self.assertAlmostEqual(rv[i], X.volatility(r[i - 59:i + 1])["annual"], places=9)

    def test_too_short(self):
        self.assertIsNone(X.volatility([0.01])["daily"])


class VaRCVaR(unittest.TestCase):
    def setUp(self):
        rng = random.Random(3)
        self.r = [math.expm1(rng.gauss(0.0, 0.01)) for _ in range(20000)]   # log returns ~ N(0, 1%)

    def test_parametric_equals_normal_formula(self):
        lr = X.logs(self.r)
        m, sd = sum(lr) / len(lr), X._sd(lr)
        z = NormalDist().inv_cdf(0.05)
        self.assertAlmostEqual(X.var_param(self.r, 0.95), -math.expm1(m + sd * z), places=12)
        es = -math.expm1(m - sd * NormalDist().pdf(z) / 0.05)
        self.assertAlmostEqual(X.cvar_param(self.r, 0.95), es, places=12)

    def test_three_ways_agree_on_normal_data(self):
        v, c = X.var_all(self.r, seed=5), X.cvar_all(self.r, seed=5)
        for lv, z in (("95", 1.6449), ("99", 2.3263)):
            for k in ("historical", "parametric", "monte_carlo"):
                self.assertAlmostEqual(v[lv][k], 1 - math.exp(-0.01 * z), delta=0.0012, msg=(lv, k))
                self.assertGreater(c[lv][k], v[lv][k])            # CVaR is beyond VaR

    def test_historical_is_the_quantile(self):
        r = [-0.05, -0.03, -0.01, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06]
        # 5% quantile of log returns by linear interpolation; CVaR = mean of the tail at or below it
        lr = sorted(math.log1p(x) for x in r)
        q = lr[0] + 0.45 * (lr[1] - lr[0])
        self.assertAlmostEqual(X.var_hist(r, 0.95), -math.expm1(q), places=12)
        self.assertAlmostEqual(X.cvar_hist(r, 0.95), 0.05, places=12)

    def test_monte_carlo_sees_fat_tails(self):
        rng = random.Random(9)
        fat = []
        for _ in range(20000):                                    # Student-t, 3 dof, scaled
            fat.append(math.expm1(0.006 * rng.gauss(0, 1) / math.sqrt(rng.gammavariate(1.5, 2.0) / 3)))
        v = X.var_all(fat, seed=2)["99"]
        self.assertGreater(v["monte_carlo"], v["parametric"])    # the t draws put more mass in the tail
        self.assertLess(X.t_dof(X._moments(X.logs(fat))[2]), 10)

    def test_seeded(self):
        self.assertEqual(X.var_all(self.r[:500], seed=4), X.var_all(self.r[:500], seed=4))


class Drawdown(unittest.TestCase):
    def test_peak_low_recovery_current(self):
        dates = [f"d{i}" for i in range(8)]
        eq = [1.0, 1.1, 0.99, 0.88, 1.0, 1.1, 1.2, 1.08]
        r = [eq[0] - 1] + [b / a - 1 for a, b in zip(eq, eq[1:])]
        d = X.drawdown(dates, r)
        self.assertAlmostEqual(d["max"], 0.2, places=12)
        self.assertEqual((d["peak"], d["low"], d["recovered"]), ("d1", "d3", "d5"))
        self.assertEqual(d["recovery_days"], 2)
        self.assertAlmostEqual(d["current"], 0.1, places=12)
        self.assertEqual((d["current_peak"], d["days_under"]), ("d6", 1))

    def test_never_recovered_and_from_start(self):
        d = X.drawdown(["a", "b"], [-0.1, -0.1])
        self.assertAlmostEqual(d["max"], 0.19, places=12)
        self.assertEqual(d["peak"], "start of the record")
        self.assertIsNone(d["recovered"])

    def test_only_up(self):
        d = X.drawdown(["a", "b"], [0.01, 0.02])
        self.assertEqual((d["max"], d["current"]), (0.0, 0.0))


class Beta(unittest.TestCase):
    def test_ols_recovers_alpha_and_beta(self):
        rng = random.Random(11)
        m = [rng.gauss(0.0004, 0.01) for _ in range(3000)]
        r = [0.0002 + 0.6 * x + rng.gauss(0, 0.002) for x in m]
        b = X.beta_alpha(r, m)
        self.assertAlmostEqual(b["beta"], 0.6, delta=0.01)
        self.assertAlmostEqual(b["alpha_daily"], 0.0002, delta=0.0001)
        self.assertAlmostEqual(b["alpha_annual"], b["alpha_daily"] * 252, places=12)
        self.assertGreater(b["r2"], 0.9)

    def test_beta_is_cov_over_var(self):
        m = [0.01, -0.02, 0.005, 0.015, -0.01]
        r = [0.02, -0.01, 0.0, 0.01, -0.02]
        mx, my = sum(m) / 5, sum(r) / 5
        cov = sum((a - mx) * (b - my) for a, b in zip(m, r))
        var = sum((a - mx) ** 2 for a in m)
        self.assertAlmostEqual(X.beta_alpha(r, m)["beta"], cov / var, places=12)

    def test_rolling_beta_catches_a_strategy_that_starts_tracking_the_market(self):
        rng = random.Random(5)
        m = [rng.gauss(0, 0.01) for _ in range(600)]
        r = [rng.gauss(0, 0.005) for _ in range(300)] + [0.9 * x for x in m[300:]]  # "market neutral", then not
        rb = X.rolling_beta(r, m, 126)
        self.assertLess(abs(rb[290]), 0.25)
        self.assertGreater(rb[-1], 0.85)
        self.assertAlmostEqual(rb[450], X.beta_alpha(r[325:451], m[325:451])["beta"], places=9)


class Flags(unittest.TestCase):
    def _track(self, n, sd, beta, seed, start=0):
        rng = random.Random(seed)
        d = [f"2000-{i + start:05d}" for i in range(n)]
        m = {x: rng.gauss(0, 0.01) for x in d}
        return d, [beta * m[x] + rng.gauss(0, sd) for x in d], m

    def test_quiet_backtest_loud_live_is_flagged(self):
        rd, rr, m1 = self._track(1500, 0.004, 0.1, 1)
        ld, lr, m2 = self._track(200, 0.02, 1.2, 2, start=1500)
        mkt_px, lvl = {}, 100.0
        mret = {**m1, **m2}
        for x in sorted(mret):
            lvl *= 1 + mret[x]
            mkt_px[x] = lvl
        mkt_px["1999-99999"] = 100.0
        fl = {f["measure"]: f for f in S.flags((ld, lr), (rd, rr), mkt_px, len(lr))}
        for k in ("beta", "cvar95", "drawdown"):
            self.assertIn(fl[k]["status"], ("outside", "beyond extremes"), k)
            self.assertEqual(fl[k]["direction"], "higher")
        self.assertEqual(S.summary_flag(list(fl.values())), "outside range")

    def test_same_behaviour_is_inside(self):
        rd, rr, m1 = self._track(1500, 0.006, 0.5, 3)
        ld, lr, m2 = self._track(252, 0.006, 0.5, 4, start=1500)
        mkt_px, lvl = {"1999-99999": 100.0}, 100.0
        for x in sorted({**m1, **m2}):
            lvl *= 1 + {**m1, **m2}[x]
            mkt_px[x] = lvl
        fl = S.flags((ld, lr), (rd, rr), mkt_px, len(lr))
        self.assertTrue(all(f["status"] == "inside" for f in fl), fl)

    def test_short_or_missing_is_not_judged(self):
        self.assertEqual(S.judge("beta", 0.5, [0.1] * 50, 10, 10, True)["status"], "not judged")
        self.assertEqual(S.judge("beta", 0.5, [], 60, 60, True)["status"], "not judged")
        self.assertTrue(S.judge("beta", 0.5, [0.4, 0.6] * 20, 30, 30, True)["low_confidence"])

    def test_gap_days_are_compared_with_the_markets_move_over_the_same_span(self):
        px = {"a": 100.0, "b": 101.0, "c": 103.02}
        a, b, d = S._paired(["a", "c"], [0.0, 0.02], px)
        self.assertEqual(d, ["c"])
        self.assertAlmostEqual(b[0], 0.0302, places=6)           # a -> c over two days, not b -> c (0.02)


class Views(unittest.TestCase):
    def test_no_scorecard_shows_a_message_not_an_error(self):
        self.assertIn("No scorecard yet", C.panel({}))
        self.assertIn("No daily return track", "\n".join(C.card_for_strategy("nope", "v9", {})))

    def test_missing_numbers_are_dashes(self):
        self.assertEqual(C._p(None), "–")
        self.assertEqual(C._p(-0.00001), "0.0%")
        self.assertEqual(C._n(None), "–")


class MeasurementOnly(unittest.TestCase):
    BANNED = {"submit_order", "place_order", "cancel_order", "close_position", "alpaca", "broker", "cro_gate",
              "killswitch", "strategy_config", "off_switch", "halt", "pause", "risk_guard"}

    def test_no_order_broker_or_limit_code(self):
        import io
        import tokenize
        for p in (ROOT / "tools" / "risk").glob("*.py"):
            names = {t.string.lower() for t in tokenize.generate_tokens(io.StringIO(p.read_text()).readline)
                     if t.type == tokenize.NAME}
            self.assertFalse(names & self.BANNED, f"{p.name} uses {names & self.BANNED}")
            strings = " ".join(t.string for t in tokenize.generate_tokens(io.StringIO(p.read_text()).readline)
                               if t.type == tokenize.STRING and not t.string.startswith('"""'))
            for f in ("halt.json", "kill.json", "off_switch.json", "approved_limits.json", "02 - Risk Limits.md"):
                self.assertNotIn(f, strings, f"{p.name} names {f}")
            tree = ast.parse(p.read_text())
            for node in ast.walk(tree):
                if isinstance(node, (ast.Assign, ast.AugAssign)):
                    for t in getattr(node, "targets", [getattr(node, "target", None)]):
                        if isinstance(t, ast.Subscript) and "LIMITS" in ast.dump(t):
                            self.fail(f"{p.name} writes a limit")

    def test_limits_are_unchanged_by_a_run(self):
        from bot import risk_lock as RL
        before = dict(RL.LIMITS)
        S._limits()
        self.assertEqual(dict(RL.LIMITS), before)
        self.assertEqual(RL.verify(), [])


if __name__ == "__main__":
    unittest.main()
