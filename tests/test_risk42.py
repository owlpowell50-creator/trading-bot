"""Tests for the portfolio risk agent (tools/risk42). Each check compares against a closed form, a textbook
value or a second method, not against the code's own earlier output."""
from __future__ import annotations

import math
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    import numpy as np
    import pandas  # noqa: F401
except ImportError:  # pragma: no cover - the bots' workflows run without numpy
    raise unittest.SkipTest("numpy/pandas not installed: portfolio risk agent tests skipped (research-only)")

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from tools.risk42 import data as D, engine as E, hedges as H, rebalance as RB, review as RV, scenarios as SC  # noqa: E402
from tools.risk42 import __main__ as CLI  # noqa: E402


def _d(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def port(w, value=100_000.0, name="test"):
    return D.Portfolio(name, [D.Holding(t, x, value=x * value) for t, x in w.items()], value, "test", "", "test", True)


class OptionMath(unittest.TestCase):
    def test_black_scholes_textbook(self):
        # Hull: S=100, K=100, T=1, r=5%, vol=20%, no dividends -> call 10.4506, put 5.5735
        self.assertAlmostEqual(H.bs(100, 100, 1, 0.05, 0, 0.2, "call"), 10.4506, places=3)
        self.assertAlmostEqual(H.bs(100, 100, 1, 0.05, 0, 0.2, "put"), 5.5735, places=3)

    def test_put_call_parity_with_dividends(self):
        S, K, T, r, q, v = 730.0, 690.0, 0.25, 0.042, 0.011, 0.22
        c, p = H.bs(S, K, T, r, q, v, "call"), H.bs(S, K, T, r, q, v, "put")
        self.assertAlmostEqual(c - p, S * math.exp(-q * T) - K * math.exp(-r * T), places=8)

    def test_expired_option_is_intrinsic(self):
        self.assertEqual(H.bs(80, 100, 0, 0.05, 0, 0.2, "put"), 20)

    def test_structure_payoffs(self):
        self.assertAlmostEqual(H.structure_payoff([("long put", 0.95)], 1.0, 0.80), 0.15)
        self.assertAlmostEqual(H.structure_payoff([("long put", 0.95), ("short put", 0.80)], 1.0, 0.60), 0.15)
        self.assertAlmostEqual(H.structure_payoff([("long put", 0.95), ("short call", 1.05)], 1.0, 1.20), -0.15)
        o = {"legs": [("long put", 0.95)], "notional_share": 0.9, "cost_pct_of_spy": 0.02}
        self.assertAlmostEqual(H.overlay_pnl(o, -0.20), 0.9 * (0.15 - 0.02))

    def test_zero_cost_collar_is_zero_cost(self):
        st = H.price_structures(H.market_inputs())
        collar = [v for k, v in st.items() if k.startswith("Collar")][0]
        self.assertLess(abs(collar["cost_pct_of_spy"]), 1e-6)


class Solvers(unittest.TestCase):
    def test_projection(self):
        w = RB.project(np.array([0.9, 0.5, -0.2, 0.1]), np.full(4, 0.4))
        self.assertAlmostEqual(w.sum(), 1, places=9)
        self.assertTrue((w <= 0.4 + 1e-12).all() and (w >= 0).all())

    def test_min_variance_uncorrelated_closed_form(self):
        vols = np.array([0.1, 0.2, 0.3])
        w = RB.min_variance(np.diag(vols ** 2), np.ones(3))
        exp = (1 / vols ** 2) / (1 / vols ** 2).sum()
        np.testing.assert_allclose(w, exp, atol=1e-6)

    def test_equal_risk_contributions(self):
        rng = np.random.default_rng(1)
        A = rng.normal(size=(500, 4)) @ np.diag([0.01, 0.02, 0.015, 0.03])
        S = np.cov(A.T)
        w = RB.erc(S)
        rc = w * (S @ w)
        np.testing.assert_allclose(rc / rc.sum(), 0.25, atol=1e-6)

    def test_ledoit_wolf_keeps_a_valid_correlation_matrix(self):
        rng = np.random.default_rng(2)
        R, k = E.ledoit_wolf_corr(rng.normal(size=(60, 5)))
        np.testing.assert_allclose(np.diag(R), 1)
        self.assertGreater(np.linalg.eigvalsh(R).min(), 0)
        self.assertTrue(0 <= k <= 1)


class Inputs(unittest.TestCase):
    def test_weights_must_reconcile(self):
        self.assertTrue(port({"SPY": 0.5, "IEF": 0.4}).validate())
        self.assertTrue(port({"SPY": 1.1, "IEF": -0.1}).validate())
        p = port({"SPY": 0.6, "IEF": 0.4})
        p.holdings.append(D.Holding("SPY", 0.0))
        self.assertTrue(any("twice" in e for e in p.validate()))
        with self.assertRaises(ValueError):
            E.Model(port({"SPY": 0.5, "IEF": 0.4}))

    def test_missing_data_is_refused_not_guessed(self):
        with self.assertRaises(E.MissingData):
            E.Model(port({"SPY": 0.5, "NVDA": 0.3, "BIL": 0.2}))

    def test_too_short_history_is_refused(self):
        with self.assertRaises(E.MissingData):
            E.Model(port({"SPY": 0.5, "BIL": 0.5}), end="2008-01-31")

    def test_markdown_input(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "in.md"
            f.write_text("- Account: Example account\n- Total value: 50,000\n\n| Ticker | Allocation % | Shares | Cost Basis |\n"
                         "|---|---|---|---|\n| VOO | 80 | 10 | 4,000 |\n| cash | 20 |  |  |\n")
            p = D.from_markdown(f)
        self.assertEqual([h.ticker for h in p.holdings], ["VOO", "CASH"])
        self.assertAlmostEqual(p.holdings[0].weight, 0.8)
        self.assertEqual(p.total_value, 50_000)
        self.assertEqual(p.account, "Example account")
        self.assertEqual(p.validate(), [])

    def test_proxy_is_reported(self):
        m = E.Model(port({"VOO": 0.6, "IEF": 0.4}))
        self.assertTrue(any("VOO measured with SPY" in x for x in m.proxies))


class RiskMath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = E.Model(port({"VFINX": 0.6, "VBMFX": 0.4}))

    def test_vol_formula_equals_realized_series(self):
        self.assertAlmostEqual(self.m.port_vol, self.m.port_vol_series, places=10)

    def test_two_asset_vol_closed_form(self):
        a, b = self.m.R["VFINX"], self.m.R["VBMFX"]
        sa, sb, rho = a.std() * math.sqrt(252), b.std() * math.sqrt(252), a.corr(b)
        exp = math.sqrt(0.36 * sa ** 2 + 0.16 * sb ** 2 + 2 * 0.24 * rho * sa * sb)
        self.assertAlmostEqual(self.m.port_vol, exp, places=10)

    def test_euler_risk_contributions(self):
        self.assertAlmostEqual(self.m.rc.sum(), self.m.port_vol, places=12)

    def test_beta_by_regression(self):
        self.assertAlmostEqual(np.polyfit(self.m.m, self.m.rp, 1)[0], self.m.port_beta, places=9)

    def test_var_es_ordering(self):
        for k, v in self.m.var_es().items():
            self.assertGreaterEqual(v["ES"], v["VaR"] - 1e-12, k)

    def test_cash_is_riskless(self):
        m = E.Model(port({"SPY": 0.5, "CASH": 0.5}))
        self.assertAlmostEqual(m.port_vol, 0.5 * m.vol["SPY"], places=10)
        self.assertEqual(m.rc_pct["CASH"], 0)


class Scenarios(unittest.TestCase):
    def test_holding_equal_to_shock_moves_by_the_shock(self):
        m = E.Model(port({"SPY": 0.7, "IEF": 0.3}))
        c = SC.conditional(m, {"SPY": -0.20}, "last 10 years")
        self.assertAlmostEqual(c["per_holding"]["SPY"], -0.20, places=12)

    def test_conditional_matches_two_asset_regression(self):
        m = E.Model(port({"SPY": 0.5, "VNQ": 0.5}))
        F = SC.weekly_frame(m, ["SPY"], m.R.index[0], m.R.index[-1])
        beta = F["VNQ"].cov(F["@SPY"]) / F["@SPY"].var()
        c = SC.conditional(m, {"SPY": -0.20}, "last 10 years")
        self.assertAlmostEqual(c["per_holding"]["VNQ"], -0.20 * beta, places=10)

    def test_contributions_add_up_and_cash_does_not_fall(self):
        m = E.Model(port({"SPY": 0.6, "CASH": 0.4}))
        for s in SC.scenario_set(m, value=100_000, analogs=False):
            if s["method"] != "A + exit cost":
                self.assertAlmostEqual(sum(s["contrib"].values()), s["loss"], places=12)
            self.assertEqual(s["per_holding"]["CASH"], 0)

    def test_historical_replay_is_actual_returns(self):
        m = E.Model(port({"SPY": 1.0}))
        e = [s for s in SC.historical_analogs(m) if "Feb 2020" in s["name"]][0]
        self.assertAlmostEqual(e["loss"], e["market_fall"], places=6)


class Agent(unittest.TestCase):
    def test_router(self):
        cases = {"Analyze my portfolio.": "analyze", "Where am I overexposed?": "overexposed",
                 "Show my hidden correlations.": "correlations", "What happens if the S&P 500 drops 20%?": "shock",
                 "What happens if semiconductor stocks fall 35%?": "shock", "How could I lower my expected drawdown?": "drawdown",
                 "Compare my portfolio with a more defensive allocation.": "defensive", "What would a protective put cost?": "put_cost",
                 "Which holdings contribute most to downside risk?": "contributors",
                 "Compare hedging versus reducing positions.": "hedge_vs_reduce", "tell me a joke": "help"}
        for q, want in cases.items():
            self.assertEqual(CLI.route(q), want, q)

    def test_semiconductor_question_uses_semiconductor_shock(self):
        out = CLI.answer("What happens if semiconductor stocks fall 35%?", port({"FSELX": 0.5, "BIL": 0.5}))
        self.assertIn("semiconductors (FSELX) -35%", out)
        self.assertIn("-17.5%", out)              # half the portfolio is the shocked fund itself

    def test_trade_check_flags_a_correlated_add(self):
        res = CLI.check_trade("QQQ", 30_000, port({"FSPTX": 0.5, "CASH": 0.5}))
        self.assertTrue(any("FSPTX" in w for w in res["warnings"]))
        self.assertGreater(res["vol_after"], res["vol_before"])

    def test_candidates_are_valid_and_reviewed(self):
        p = port({"SPY": 0.6, "IEF": 0.3, "CASH": 0.1})
        mm = RB.menu_model(p)
        cands = RB.evaluate(mm, 100_000)
        for c in cands:
            w = np.array(list(c["weights"].values()))
            self.assertAlmostEqual(w.sum(), 1, places=6)
            self.assertTrue((w >= 0).all())
        m = E.Model(p)
        hedge = H.plan(m, 100_000)
        # Judge the calculations as of the committed data's own date: the freshness rows compare the price files
        # with the clock, so without this the test turns red whenever a price file is a week old (14 Dec 2026).
        # Freshness itself is tested in test_review_flags_stale_inputs.
        asof = min(_d(m.window["to"]), _d(hedge["inputs"]["vix_date"]))
        rv = RV.review(m, SC.scenario_set(m, analogs=False), hedge, cands, today=asof)
        self.assertEqual(rv["fails"], 0, [r for r in rv["rows"] if r["result"] == "FAIL"])

    def test_review_flags_stale_inputs(self):
        m = E.Model(port({"SPY": 0.6, "IEF": 0.3, "CASH": 0.1}))
        hedge = H.plan(m, 100_000)
        late = max(_d(m.window["to"]), _d(hedge["inputs"]["vix_date"])) + timedelta(days=RV.MAX_DATA_AGE_DAYS + 1)
        rv = RV.review(m, [], hedge, None, today=late)
        failed = {r["check"] for r in rv["rows"] if r["result"] == "FAIL"}
        self.assertIn("Market data is fresh", failed)
        self.assertIn("Volatility input is recent", failed)

    def test_review_rejects_a_broken_calculation(self):
        m = E.Model(port({"SPY": 0.6, "IEF": 0.4}))
        m.port_vol_series *= 1.01                    # sabotage: the two vol methods no longer agree
        rv = RV.review(m, [], None, [{"name": "B. x", "weights": {"SPY": 1.0}, "verdict": "SUPPORTED as a risk reduction"}])
        self.assertGreater(rv["fails"], 0)
        self.assertTrue(rv["verdicts"]["B. x"].startswith("REJECTED"))
        self.assertEqual(rv["conclusion"], "No proposed change is sufficiently supported.")


if __name__ == "__main__":
    unittest.main()
