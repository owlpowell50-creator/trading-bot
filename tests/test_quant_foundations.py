"""Quant foundations: every formula checked against a worked example from "Quantitative Finance From Scratch"
(QuantFinanceToGo, free eBook; chapter numbers below), plus the error-bar, Kelly and pricing layers and the three
fixes of 14 Dec 2026. The book's answers are rounded; tolerances follow its rounding."""
import math
import random
import unittest

from bot.learn import evaluate as E, tdist
from tools.evidence import errorbars as EB, foundations as F, kelly as K, stats as S
from tools.pricing import bonds as BD, options as O


def noise(seed, n, mu=0.0, sd=0.01):
    rng = random.Random(seed)
    return [mu + sd * rng.gauss(0, 1) for _ in range(n)]


def ar1_series(seed, n, phi, sd=0.01, mu=0.0004):
    rng = random.Random(seed)
    x, out = 0.0, []
    for _ in range(n):
        x = phi * x + sd * rng.gauss(0, 1)
        out.append(mu + x)
    return out


class Area1MoneyAndTime(unittest.TestCase):
    def test_ch1_returns(self):
        self.assertAlmostEqual(F.simple_return(80, 60), -0.25)
        self.assertAlmostEqual(F.simple_return(60, 80), 1 / 3)                      # +33.3% to get back
        self.assertAlmostEqual(F.compound([-0.5, 1.0]), 0.0)                         # -50% then +100%: back to start
        self.assertAlmostEqual(-0.5 + 1.0, 0.5)                                       # adding percents says +50%: wrong
        self.assertAlmostEqual(F.compound([0.10, -0.10]), -0.01)                     # Q1.2: ends 1% lower
        self.assertAlmostEqual(math.log(1.1), 0.0953, places=4)
        self.assertAlmostEqual(math.log(0.9), -0.1054, places=4)
        self.assertAlmostEqual(F.log_total([0.10, -0.10]), math.log(0.99), places=12)  # log returns add
        self.assertAlmostEqual(F.log_return(100, 121), F.log_return(100, 110) + F.log_return(110, 121))

    def test_ch2_interest_and_present_value(self):
        self.assertAlmostEqual(F.future_value(100, 0.05, 10), 162.89, places=2)
        self.assertAlmostEqual(F.future_value(1000, 0.04, 3), 1124.86, places=2)       # vs 1,120 simple
        self.assertAlmostEqual(F.present_value(500, 0.05, 2), 453.51, places=2)
        self.assertAlmostEqual(F.present_value(500, 0.08, 2), 428.67, places=2)


class Area2Chance(unittest.TestCase):
    def test_ch3_expected_value(self):
        self.assertAlmostEqual(F.expected_value([(1 / 6, k) for k in range(1, 7)]), 3.5)
        red = F.expected_value([(18 / 37, 1), (19 / 37, -1)])
        single = F.expected_value([(1 / 37, 35), (36 / 37, -1)])
        self.assertAlmostEqual(red, -1 / 37)                                        # about -2.7 cents per $1
        self.assertAlmostEqual(single, red)                                         # Q3.2: the same edge

    def test_ch4_random_walk_four_days(self):
        from math import comb
        probs = {100 + 2 * k - 4: comb(4, k) / 16 for k in range(5)}
        self.assertEqual(sorted(probs), [96, 98, 100, 102, 104])
        self.assertAlmostEqual(probs[100], 0.375)                                    # 6/16, the most likely

    def test_ch5_square_root_rule(self):
        self.assertAlmostEqual(F.sqrt_time_spread(0.01, 252), 0.1587, places=4)      # ~15.9% a year
        self.assertAlmostEqual(F.sqrt_time_spread(0.01, 4), 0.02)
        self.assertAlmostEqual(F.sqrt_time_spread(1, 400) / F.sqrt_time_spread(1, 100), 2.0)  # 4x steps, 2x spread

    def test_ch6_bell_curve(self):
        self.assertAlmostEqual(F.normal_share_within(1), 0.6827, places=4)
        self.assertAlmostEqual(F.normal_share_within(2), 0.9545, places=4)
        self.assertAlmostEqual(F.normal_share_within(3), 0.9973, places=4)
        self.assertAlmostEqual(F.normal_cdf(-0.24, 0.08, 0.16), 0.0228, places=4)   # Q6.1: 2.28%, one year in 44
        self.assertAlmostEqual(F.normal_pdf(0), 1 / math.sqrt(2 * math.pi))


class Area3RiskAndReward(unittest.TestCase):
    def test_ch7_volatility(self):
        r = [0.01, -0.02, 0.03, 0.0, -0.02]
        self.assertAlmostEqual(F.mean(r), 0.0)
        self.assertAlmostEqual(F.daily_vol(r), math.sqrt(0.00036), places=12)        # 1.90% (divide by 5)
        self.assertAlmostEqual(F.annualise_vol(0.00247), 0.0392, places=3)         # calm: 3.9% a year
        self.assertAlmostEqual(F.annualise_vol(0.0199), 0.316, places=3)           # wild: 31.6% a year

    def test_ch8_sharpe(self):
        self.assertAlmostEqual(F.sharpe(0.09, 0.15, 0.03), 0.40)
        self.assertAlmostEqual(F.sharpe(0.06, 0.06, 0.03), 0.50)                    # Fund B wins
        mix = F.mix_with_cash(0.09, 0.15, 0.03, 0.5)
        self.assertAlmostEqual(mix["mean"], 0.06)
        self.assertAlmostEqual(mix["vol"], 0.075)
        self.assertAlmostEqual(mix["sharpe"], 0.40)                                  # mixing with cash keeps the Sharpe
        self.assertAlmostEqual(F.annualise_sharpe(0.1), 1.587, places=3)

    def test_sharpe_from_returns_uses_cash(self):
        r = noise(1, 1000, 0.0005)
        self.assertLess(F.sharpe_from_returns(r, 0.0002), F.sharpe_from_returns(r, 0.0))
        self.assertAlmostEqual(F.sharpe_from_returns(r, 0.0), E.sharpe(r), places=10)  # same population formula

    def test_ch9_volatility_drag(self):
        self.assertAlmostEqual(F.swing_left(0.5), 0.75)                              # +50% then -50%: $75
        self.assertAlmostEqual(F.swing_left(0.2), 0.96)
        self.assertAlmostEqual(F.drag_growth(0.10, 0.20), 0.08)
        self.assertAlmostEqual(F.drag_growth(0.10, 0.40), 0.02)
        d = F.volatility_drag(noise(3, 252 * 20, 0.0005, 0.015))
        self.assertGreater(d["arithmetic_annual"], d["geometric_annual"])           # the average overstates growth
        self.assertAlmostEqual(d["drag"], d["formula_drag"], delta=0.006)           # ~ sigma^2 / 2


class Area4Mixing(unittest.TestCase):
    def test_ch10_correlation(self):
        self.assertAlmostEqual(0.02 / (0.2 * 0.2), 0.5)                               # Q10.1
        x = [-1, 0, 1]
        self.assertAlmostEqual(F.correlation(x, [v * v for v in x]), 0.0)             # Q10.2: rho 0, fully dependent
        a = noise(4, 2000)
        self.assertAlmostEqual(F.correlation(a, [2 * v + 0.001 for v in a]), 1.0)

    def test_ch11_diversification(self):
        self.assertAlmostEqual(F.equal_weight_vol(0.2, 4, 0.0), 0.10)
        self.assertAlmostEqual(F.equal_weight_vol(0.2, 4, 0.25), 0.1323, places=4)
        self.assertAlmostEqual(F.equal_weight_vol(0.2, 10 ** 9, 0.25), 0.10, places=6)  # the floor
        self.assertAlmostEqual(F.equal_weight_vol(0.2, 10, 0.3), 0.1217, places=3)
        self.assertAlmostEqual(F.equal_weight_vol(0.2, 100, 0.3), 0.1106, places=3)
        self.assertAlmostEqual(F.two_asset_vol(0.5, 0.2, 0.2, 0.3),
                               F.equal_weight_vol(0.2, 2, 0.3), places=12)

    def test_ch12_efficient_frontier(self):
        w = F.min_variance_weight(0.10, 0.30, -1.0)
        self.assertAlmostEqual(w, 0.75)                                               # 75/25, zero volatility
        self.assertAlmostEqual(F.two_asset_vol(w, 0.10, 0.30, -1.0), 0.0, places=12)
        fr = F.frontier([0.05, 0.08, 0.11], [[0.01, 0.002, 0.0], [0.002, 0.0225, 0.01], [0.0, 0.01, 0.04]], step=0.05)
        vols, means = [p["vol"] for p in fr], [p["mean"] for p in fr]
        self.assertEqual(vols, sorted(vols))
        self.assertEqual(means, sorted(means))                                        # more risk only for more return
        self.assertTrue(all(abs(sum(p["weights"]) - 1) < 1e-9 for p in fr))

    def test_ch13_beta_capm(self):
        self.assertAlmostEqual(F.beta_from_corr(0.6, 0.30, 0.15), 1.2)
        self.assertAlmostEqual(F.beta_from_corr(0.6, 0.30, 0.15) * -0.04, -0.048)
        self.assertAlmostEqual(F.capm_expected(0.03, 1.4, 0.08), 0.10)
        m = noise(5, 3000)
        a = [1.2 * x + e for x, e in zip(m, noise(6, 3000, sd=0.008))]
        self.assertAlmostEqual(F.beta(a, m), 1.2, delta=0.05)
        self.assertAlmostEqual(F.ols(a, m)["beta"], F.beta(a, m), places=10)


class Area5BetsSimulationTails(unittest.TestCase):
    def test_ch14_kelly(self):
        self.assertAlmostEqual(F.kelly_binary(0.6, 1), 0.20)
        self.assertAlmostEqual(F.kelly_binary(0.4, 2), 0.10)
        self.assertAlmostEqual(F.kelly_growth(0.10, 0.4, 2), 0.0097, places=4)
        self.assertAlmostEqual(F.kelly_growth(0.05, 0.4, 2), 0.0073, places=4)      # half Kelly ~ 3/4 of the growth
        best = max((F.kelly_growth(f / 1000, 0.55, 1), f / 1000) for f in range(1, 999))[1]
        self.assertAlmostEqual(best, F.kelly_binary(0.55, 1), places=3)              # 10% on the 55% coin

    def test_kelly_for_returns(self):
        self.assertAlmostEqual(K.kelly_exposure(0.08, 0.20, 0.03), 1.25)
        g = [K.growth(f / 100, 0.08, 0.2, 0.03) for f in range(0, 301)]
        self.assertAlmostEqual(g.index(max(g)) / 100, 1.25)
        self.assertAlmostEqual(K.growth(0.5 * 1.25, 0.08, 0.2, 0.03) - 0.03,
                               0.75 * (K.growth(1.25, 0.08, 0.2, 0.03) - 0.03))     # half Kelly keeps 75% of extra growth
        self.assertAlmostEqual(K.ruin_probability(0.5, 1.0), 0.5)
        self.assertAlmostEqual(K.ruin_probability(0.5, 0.5), 0.125)
        self.assertAlmostEqual(K.ruin_probability(0.5, 0.25), 0.5 ** 7)

    def test_kelly_never_above_the_locked_limits(self):
        r = noise(7, 3000, 0.0008, 0.004)                                             # a high-Sharpe, low-vol track
        k = K.analyse(r, [0.0001] * len(r), "x", draws=200, sim_years=50)
        self.assertGreater(k["kelly"], 1.0)                                          # Kelly asks for leverage
        for row in ("full", "half", "quarter"):
            self.assertLessEqual(k["rows"][row]["exposure_within_limits"], k["limits"]["max_gross_exposure"])
        self.assertLessEqual(k["recommended"], 1.0)
        neg = K.analyse(noise(8, 3000, -0.0005), [0.0] * 3000, "y", draws=100, sim_years=20)
        self.assertEqual(neg["recommended"], 0.0)                                    # no edge: hold none, never short
        self.assertIn("recommendation only", k["rule"])

    def test_ch15_monte_carlo_seeded(self):
        a = F.monte_carlo_terminal(10_000, 0.06, 0.20, 30, 2000, seed=42)
        b = F.monte_carlo_terminal(10_000, 0.06, 0.20, 30, 2000, seed=42)
        self.assertEqual(a, b)                                                        # same seed, same numbers
        self.assertNotEqual(a, F.monte_carlo_terminal(10_000, 0.06, 0.20, 30, 2000, seed=43))
        med = F.percentile(a, 0.5)
        self.assertAlmostEqual(med, 10_000 * math.exp(0.06 * 30), delta=6000)       # book: median $60,814
        self.assertEqual(F.paths_for_error(10_000, 0.4, 0.1), 160_000)
        se = F.mc_standard_error(a)
        self.assertGreater(se, 0)

    def test_ch16_fat_tails(self):
        self.assertAlmostEqual(F.kurtosis(noise(9, 200_000)), 3.0, delta=0.05)
        p = F.tail_probability(5)
        self.assertAlmostEqual(p, 2.87e-7, delta=0.01e-7)
        self.assertAlmostEqual(1 / (p * 252), 13_800, delta=100)                      # once in ~13,800 years

    def test_ch17_value_at_risk(self):
        self.assertAlmostEqual(F.normal_var(0.01, 0.99, 1_000_000), 23_263, delta=1)
        self.assertAlmostEqual(F.normal_es(0.01, 0.99, 1_000_000), 26_652, delta=1)
        rng = random.Random(10)
        fat = [0.006 * rng.gauss(0, 1) / math.sqrt(rng.gammavariate(1.5, 2) / 3) for _ in range(25_200)]   # t, 3 dof
        cmp_ = F.var_comparison(fat)
        v = cmp_["levels"]["99"]
        self.assertGreater(cmp_["excess_kurtosis"], 2)
        self.assertGreater(v["historical_es"], v["normal_es"])                       # the normal curve hides the tail
        self.assertGreater(v["days_beyond_normal_var"], v["expected_days_beyond"])  # crossed more than 1% of days


class Area6Evidence(unittest.TestCase):
    def test_ch18_confidence_intervals(self):
        lo, hi = F.mean_ci(0.08, 0.15, 9)
        self.assertAlmostEqual(lo, -0.018, places=3)
        self.assertAlmostEqual(hi, 0.178, places=3)                                   # includes zero: no edge shown
        self.assertAlmostEqual(F.years_for_ci(0.20, 0.04), 96.04, places=1)

    def test_student_t(self):
        self.assertAlmostEqual(tdist.t_critical(1), 12.706, places=3)
        self.assertAlmostEqual(tdist.t_critical(4), 2.776, places=3)
        self.assertAlmostEqual(tdist.t_critical(30), 2.042, places=3)
        self.assertAlmostEqual(tdist.t_critical(10_000), 1.960, places=2)
        self.assertAlmostEqual(tdist.t_cdf(0.0, 7), 0.5)
        self.assertAlmostEqual(tdist.t_cdf(2.0, 1), 0.5 + math.atan(2.0) / math.pi, places=10)   # Cauchy

    def test_ch19_hypothesis_testing(self):
        t = F.t_stat(0.06, 0.10, 4)
        self.assertAlmostEqual(t, 1.2)
        self.assertAlmostEqual(F.p_two_sided(t), 0.23, places=2)
        self.assertAlmostEqual(F.chance_of_a_false_pass(60), 0.954, places=3)
        self.assertAlmostEqual(1.0 * math.sqrt(4), 2.0)                                # Sharpe 1 needs ~4 years for t = 2

    def test_ch20_regression(self):
        self.assertAlmostEqual(0.0002 + 1.5 * -0.02, -0.0298)
        self.assertAlmostEqual(F.r_squared(30, 120), 0.75)
        self.assertAlmostEqual(math.sqrt(0.75), 0.866, places=3)
        x = noise(11, 504)
        y = [0.0001 + 1.2 * v + e for v, e in zip(x, noise(12, 504))]
        fit = F.ols(y, x)
        self.assertAlmostEqual(fit["beta"], 1.2, delta=0.1)
        self.assertGreater(fit["r2"], 0.4)
        self.assertAlmostEqual(fit["r2"], F.correlation(x, y) ** 2, places=10)

    def test_ch21_autocorrelation_half_life(self):
        self.assertAlmostEqual(F.half_life(0.90), 6.58, places=2)
        self.assertAlmostEqual(4 * 0.9 ** 2, 3.24)
        self.assertAlmostEqual(F.half_life(0.933), 10.0, delta=0.05)
        self.assertIsNone(F.half_life(1.0))
        self.assertAlmostEqual(F.ar1(ar1_series(13, 20_000, 0.9, mu=0.0)), 0.9, delta=0.01)

    def test_ch22_backtest_and_overfitting(self):
        self.assertAlmostEqual(2.46 / math.sqrt(4), 1.23)                              # best of 100 on 4 years
        self.assertAlmostEqual(F.expected_best_sharpe(100, 4, exact=False), 2.326 / 2, places=3)
        self.assertAlmostEqual(F.expected_best_sharpe(100, 4), E.expected_max_sharpe(100) / 2, places=12)
        net = F.net_return_after_costs([1, 1, 0], [0.01, 0.02, 0.03], 0.001)
        self.assertEqual([round(x, 6) for x in net], [0.009, 0.02, -0.001])


class Area7Pricing(unittest.TestCase):
    def test_ch23_bonds(self):
        self.assertAlmostEqual(BD.bond_price(100, 0.04, 3, 0.05), 97.28, places=2)
        self.assertAlmostEqual(BD.bond_price(100, 0.04, 10, 0.05), 92.28, places=2)
        self.assertAlmostEqual(BD.bond_price(100, 0.04, 3, 0.06), 94.65, places=2)
        self.assertAlmostEqual(BD.bond_price(100, 0.04, 10, 0.06), 85.28, places=2)
        self.assertAlmostEqual(BD.bond_price(100, 0.05, 2, 0.04), 101.89, places=2)
        self.assertAlmostEqual(BD.price_change(8, 0.005), -0.04)
        self.assertAlmostEqual(BD.yield_to_maturity(97.28, 100, 0.04, 3), 0.05, places=4)
        d = BD.modified_duration(100, 0.04, 10, 0.05)
        p0, p1 = BD.bond_price(100, 0.04, 10, 0.05), BD.bond_price(100, 0.04, 10, 0.0501)
        self.assertAlmostEqual((p1 - p0) / p0, -d * 0.0001, delta=1e-6)               # duration = first-order change
        self.assertEqual(BD.curve_shape(-0.3), "inverted")
        self.assertEqual(BD.curve_shape(0.3), "flat")
        self.assertEqual(BD.curve_shape(1.5), "normal")

    def test_ch24_forwards(self):
        self.assertAlmostEqual(BD.forward_price(100, 0.04, 1), 104.0)
        self.assertAlmostEqual(BD.forward_price(50, 0.06, 2), 56.18, places=2)
        arb = BD.forward_arbitrage(58, 50, 0.06, 2)
        self.assertAlmostEqual(arb["profit_at_delivery"], 1.82, places=2)
        self.assertIn("sell the forward", arb["how"])
        self.assertAlmostEqual(BD.forward_rate(0.04, 1, 0.05, 2), 1.05 ** 2 / 1.04 - 1)

    def test_ch25_binomial_tree(self):
        one = O.one_step(100, 1.2, 0.9, 0.05, 100)
        self.assertAlmostEqual(one["q"], 0.5)
        self.assertAlmostEqual(one["value"], 9.52, places=2)
        two = O.one_step(50, 1.2, 0.9, 0.04, 50)
        self.assertAlmostEqual(two["q"], 0.467, places=3)
        self.assertAlmostEqual(two["value"], 4.49, places=2)
        rep = O.replicate(50, 1.2, 0.9, 0.04, 50)
        self.assertAlmostEqual(rep["shares"], 2 / 3)
        self.assertAlmostEqual(rep["cash"], -28.85, places=2)
        self.assertAlmostEqual(rep["value"], two["value"], places=10)

    def test_tree_converges_to_black_scholes(self):
        bs = O.black_scholes(100, 100, 1, 0.05, 0.2)
        self.assertAlmostEqual(bs, 10.4506, places=4)
        errs = [abs(x["error"]) for x in O.convergence(100, 100, 1, 0.05, 0.2, steps_list=(10, 100, 1000))]
        self.assertLess(errs[2], errs[1])
        self.assertLess(errs[1], errs[0])
        self.assertLess(errs[2], 0.003)
        for K_ in (80, 100, 120):
            for kind in ("call", "put"):
                self.assertAlmostEqual(O.price(100, K_, 0.5, 0.03, 0.01, 0.25, kind), O.black_scholes(100, K_, 0.5, 0.03, 0.25, kind, 0.01),
                                       delta=1e-3)
        c, p = O.black_scholes(100, 95, 1, 0.04, 0.3, "call", 0.01), O.black_scholes(100, 95, 1, 0.04, 0.3, "put", 0.01)
        self.assertAlmostEqual(c - p, 100 * math.exp(-0.01) - 95 * math.exp(-0.04), places=10)   # put-call parity

    def test_american_put_and_implied_vol(self):
        self.assertAlmostEqual(O.price(100, 100, 1, 0.05, 0.0, 0.2, "put", american=True), 6.090, places=2)
        self.assertGreaterEqual(O.price(100, 100, 1, 0.05, 0.0, 0.2, "put", american=True),
                                O.price(100, 100, 1, 0.05, 0.0, 0.2, "put"))
        px = O.black_scholes(100, 110, 0.5, 0.03, 0.27, "put")
        self.assertAlmostEqual(O.implied_vol(px, 100, 110, 0.5, 0.03, "put"), 0.27, places=5)
        self.assertIsNone(O.implied_vol(101, 100, 50, 0.5, 0.03, "call"))               # a call above the share price: no volatility fits
        self.assertIsNone(O.implied_vol(40, 100, 50, 0.5, 0.03, "call"))                # below intrinsic value


class ErrorBarsAndAutocorrelation(unittest.TestCase):
    def test_bootstrap_is_seeded_and_covers(self):
        r = noise(14, 2520, 0.0004)
        a, b = EB.bootstrap_ci(r, n=300), EB.bootstrap_ci(r, n=300)
        self.assertEqual(a, b)
        sh = a["sharpe"]
        self.assertLess(sh["lo"], sh["value"])
        self.assertLess(sh["value"], sh["hi"])
        self.assertAlmostEqual(sh["value"], E.sharpe(r), places=10)
        # ten years: the 95% range of a Sharpe is about +-1.96 / sqrt(10) wide
        self.assertAlmostEqual((sh["hi"] - sh["lo"]) / 2, 1.96 / math.sqrt(10), delta=0.2)
        self.assertTrue(EB.bootstrap_ci(noise(15, 2520, 0.0), n=300)["sharpe"]["includes_zero"])

    def test_ljung_box_and_lo(self):
        iid = noise(16, 3000)
        self.assertGreater(EB.ljung_box(iid)["p"], 0.01)
        ar = ar1_series(17, 3000, 0.2)
        lb = EB.ljung_box(ar)
        self.assertLess(lb["p"], 1e-6)
        self.assertAlmostEqual(lb["acf"][0], 0.2, delta=0.05)
        lo = EB.lo_sharpe(ar)
        self.assertLess(lo["sharpe_lo"], lo["sharpe_sqrt_time"])                      # positive autocorrelation: sqrt(252) flatters
        neg = EB.lo_sharpe(ar1_series(18, 3000, -0.2))
        self.assertGreater(neg["sharpe_lo"], neg["sharpe_sqrt_time"])
        self.assertAlmostEqual(EB.lo_factor([0.0] * 10), math.sqrt(252))
        # Lo's eta(q) for AR(1) rho_k = phi^k: q / sqrt(q + 2 phi/(1-phi) (q - (1 - phi^q)/(1 - phi)))
        phi, q = 0.2, 252
        rho = [phi ** k for k in range(1, q)]
        exact = q / math.sqrt(q + 2 * phi / (1 - phi) * (q - (1 - phi ** q) / (1 - phi)))
        self.assertAlmostEqual(EB.lo_factor(rho, q), exact, places=9)
        s = EB.summary(ar, 0.0, n=200)
        self.assertTrue(s["autocorrelated"])
        self.assertEqual(s["headline_sharpe"], s["lo"]["sharpe_lo"])

    def test_variance_ratio_shows_when_sqrt_time_breaks(self):
        self.assertAlmostEqual(EB.variance_ratio(noise(19, 5000), 5)["ratio"], 1.0, delta=0.1)
        self.assertGreater(EB.variance_ratio(ar1_series(20, 5000, 0.3), 5)["ratio"], 1.4)
        self.assertLess(EB.variance_ratio(ar1_series(21, 5000, -0.3), 5)["ratio"], 0.75)

    def test_chi2(self):
        self.assertAlmostEqual(EB.chi2_sf(18.307, 10), 0.05, places=4)
        self.assertAlmostEqual(EB.chi2_sf(2.0, 2), math.exp(-1.0), places=10)


class FixesOf14Dec2026(unittest.TestCase):
    def test_risk_review_sharpe_is_over_cash_when_given(self):
        dates = [f"{2010 + i // 252}-{1 + (i % 252) // 21:02d}-{1 + i % 21:02d}" for i in range(252 * 12)]
        r = noise(22, len(dates), 0.0004)
        cash = [0.0002] * len(dates)
        rx = [a - b for a, b in zip(r, cash)]
        sp = S.oos_split(dates)
        meta = {"symbols": ["SPY"], "n_trials": 1, "selection": "predefined", "extra_cost_series": [0.0] * len(dates)}
        raw = {c["check"]: c["detail"] for c in E.risk_review(r, r, dates, sp, meta)["checks"]}
        exc = {c["check"]: c["detail"] for c in E.risk_review(r, r, dates, sp, meta, cand_excess=rx)["checks"]}
        self.assertNotEqual(raw["transaction costs (double)"], exc["transaction costs (double)"])
        self.assertEqual(raw["drawdown"], exc["drawdown"])                             # drawdown stays on raw returns
        same = {c["check"]: c["detail"] for c in E.risk_review(r, r, dates, sp, meta, cand_excess=r)["checks"]}
        self.assertEqual(raw, same)                                                    # default unchanged for old callers

    def test_cagr_counts_returns_not_points(self):
        from bot import backtest as BT
        e = [100.0 * 1.1 ** (k / 252) for k in range(253)]                             # exactly one year at +10%
        res = BT.Result("x", [f"d{k}" for k in range(253)], e, [], 0, 0, 0)
        self.assertAlmostEqual(BT.metrics(res)["cagr"], 0.10, places=10)

    def test_learning_ranges_use_student_t(self):
        from bot.learn import report
        v = [1.0, -0.5, 0.8, -1.0, 2.0]
        m = sum(v) / 5
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / 4)
        lo, hi = report._ci(v)
        self.assertAlmostEqual(hi - lo, 2 * 2.776 * sd / math.sqrt(5), delta=0.02)

    def test_engine_reports_error_bars_without_changing_the_verdict_rules(self):
        from tools.evidence import engine
        days = [f"{2007 + i // 252}-{1 + (i % 252) // 21:02d}-{1 + i % 21:02d}" for i in range(252 * 18)]
        r = dict(zip(days, noise(23, len(days), 0.0003)))
        b = dict(zip(days, noise(24, len(days), 0.0003)))
        ev = engine.evaluate(r, b, bot="long-term", family_trials=1, global_trials=1, bootstrap_n=200,
                             risk_free={d: 0.0001 for d in days}, yield_10y={d: 2.0 for d in days},
                             yield_3m={d: (3.0 if d < "2015" else 0.5) for d in days})
        st = ev["error_bars"]["strategy"]
        self.assertIn("sharpe", st["bootstrap"])
        self.assertIn("volatility_drag", st)
        self.assertNotIn("error_bars", [c["name"] for c in ev["criteria"]])
        yc = ev["regimes"]["yield_curve"]
        self.assertTrue(yc["supplied"])
        self.assertGreater(yc["inverted"]["days"], 0)
        self.assertGreater(yc["normal"]["days"], 0)


if __name__ == "__main__":
    unittest.main()
