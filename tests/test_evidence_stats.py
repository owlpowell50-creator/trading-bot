"""tools/evidence/stats.py: wrappers return the source's number; the statistics written here have known answers."""
import math
import random
import unittest
from statistics import NormalDist

from bot.learn import evaluate as E
from bot.technical import history as TH
from tools.evidence import bar, stats as S

N01 = NormalDist()


def noise(seed, n, mu=0.0, sd=0.01):
    rng = random.Random(seed)
    return [mu + sd * rng.gauss(0, 1) for _ in range(n)]


def binom_upper(n, p, conf=0.999):
    """Smallest k with P(X <= k) >= conf for X ~ Binomial(n, p)."""
    acc = 0.0
    for k in range(n + 1):
        acc += math.comb(n, k) * p ** k * (1 - p) ** (n - k)
        if acc >= conf:
            return k
    return n


class SameNumberAsTheSource(unittest.TestCase):
    def setUp(self):
        self.r = noise(3, 900, 0.0006)
        self.b = noise(4, 900, 0.0002)

    def test_sharpe_drawdown_return(self):
        self.assertEqual(S.sharpe(self.r), E.sharpe(self.r))
        self.assertEqual(S.max_drawdown(self.r), E.max_drawdown(self.r))
        self.assertEqual(S.total_return(self.r), E.total_return(self.r))
        self.assertEqual(S.cagr(self.r), E.cagr(self.r))

    def test_deflated_sharpe(self):
        for n in (1, 7, 287):
            self.assertEqual(S.deflated_sharpe(self.r, n), E.deflated_sharpe(self.r, n))
        self.assertEqual(S.expected_max_sharpe(287), E.expected_max_sharpe(287))

    def test_probabilistic_sharpe_is_the_deflated_sharpe_of_one_trial(self):
        self.assertAlmostEqual(S.probabilistic_sharpe(self.r), E.deflated_sharpe(self.r, 1), places=12)

    def test_standard_error_is_the_one_inside_the_deflated_sharpe(self):
        """deflated_sharpe(r, 1) = Phi(Sharpe / its standard error): the wrapper's standard error must reproduce it."""
        se = S.sharpe_se(self.r)
        self.assertAlmostEqual(N01.cdf(S.sharpe(self.r) / se), E.deflated_sharpe(self.r, 1), places=12)

    def test_mean_difference_p(self):
        self.assertEqual(S.mean_diff_p(self.r, self.b), E.block_bootstrap_p(self.r, self.b))

    def test_holm(self):
        ps = {"a": 0.01, "b": 0.04, "c": 0.03, "d": None}
        src = TH.holm([{"name": k, "p": v} for k, v in ps.items()])
        got = S.holm(ps)
        for t in src:
            self.assertEqual(got[t["name"]], {"p": t["p"], "p_holm": t["p_holm"], "reject": t["reject"]})
        self.assertEqual((got["a"]["reject"], got["c"]["reject"], got["b"]["reject"], got["d"]["reject"]), (True, False, False, False))

    def test_out_of_sample_split(self):
        dates = ["%d-%02d-%02d" % (y, m, d) for y in range(2018, 2026) for m in range(1, 13) for d in (5, 15, 25)]
        self.assertEqual(S.oos_split(dates), E.splits(dates, bar.DEV_END, bar.VAL_END, horizon=1, embargo=bar.EMBARGO))

    def test_walk_forward_folds(self):
        dates = ["%d-%02d-%02d" % (y, m, d) for y in range(2018, 2026) for m in range(1, 13) for d in (5, 15, 25)]
        self.assertEqual(S.walk_forward(dates), E.walk_forward_folds(dates, "2018-12-31", dates[-1], horizon=1, embargo=bar.EMBARGO))


class SharpeDifferenceInterval(unittest.TestCase):
    def test_same_series_gives_zero(self):
        r = noise(5, 600, 0.0005)
        ci = S.sharpe_diff_bootstrap(r, r, n=200)
        self.assertEqual((ci["observed"], ci["lo"], ci["hi"]), (0.0, 0.0, 0.0))

    def test_observed_is_the_difference_of_the_two_sharpes(self):
        a, b = noise(6, 700, 0.0008), noise(7, 700, 0.0)
        ci = S.sharpe_diff_bootstrap(a, b, n=100)
        self.assertAlmostEqual(ci["observed"], E.sharpe(a) - E.sharpe(b), places=9)
        self.assertLessEqual(ci["lo"], ci["hi"])
        self.assertEqual((ci["n"], ci["block"], ci["seed"], ci["level"]), (100, bar.BOOTSTRAP["block"], bar.BOOTSTRAP["seed"], bar.CI_LEVEL))

    def test_a_large_planted_edge_excludes_zero_and_noise_does_not(self):
        b = noise(8, 1500, 0.0)
        a = [x + 0.002 for x in noise(9, 1500, 0.0)]                  # +0.2% a day on 1% daily noise
        self.assertGreater(S.sharpe_diff_bootstrap(a, b, n=300)["lo"], 0)

    def test_noise_pairs_exclude_zero_no_more_often_than_the_level_allows(self):
        trials, out = 100, 0
        for k in range(trials):
            ci = S.sharpe_diff_bootstrap(noise(1000 + k, 500), noise(5000 + k, 500), n=300, seed=k)
            out += ci["lo"] > 0 or ci["hi"] < 0
        self.assertLessEqual(out, binom_upper(trials, 1 - bar.CI_LEVEL))

    def test_too_short_is_none(self):
        self.assertIsNone(S.sharpe_diff_bootstrap([0.01] * 30, [0.0] * 30))

    def test_a_cash_benchmark_counts_as_sharpe_zero(self):
        a = noise(10, 600, 0.001)
        ci = S.sharpe_diff_bootstrap(a, [0.0] * 600, n=100)
        self.assertAlmostEqual(ci["observed"], E.sharpe(a), places=9)


class MinimumTrackRecord(unittest.TestCase):
    def test_known_answer(self):
        """Bailey and Lopez de Prado: 1 + (1 - skew*SR + (kurt-1)/4*SR^2) * (z / SR)^2, per-period SR 0.1, normal returns."""
        z = N01.inv_cdf(0.95)
        want = 1 + (1 + 0.5 * 0.1 ** 2) * (z / 0.1) ** 2
        self.assertAlmostEqual(S.min_track_record_from(0.1, 0.0, 3.0, 1, 0.95), want, places=9)
        self.assertAlmostEqual(want, 272.9, places=1)

    def test_no_length_proves_a_sharpe_that_is_not_positive(self):
        self.assertIsNone(S.min_track_record_from(0.0, 0.0, 3.0, 1, 0.95))
        self.assertIsNone(S.min_track_record_from(-0.05, 0.0, 3.0, 1, 0.95))
        losing = noise(1, 300, -0.01)                                # a drift of one standard deviation a day: the mean is negative
        self.assertLess(E.sharpe(losing), 0)
        self.assertIsNone(S.min_track_record(losing))

    def test_more_trials_need_a_longer_record(self):
        r = noise(11, 800, 0.0008)
        self.assertGreater(S.min_track_record(r, 287), S.min_track_record(r, 1))

    def test_the_sample_is_long_enough_exactly_when_the_deflated_sharpe_reaches_the_bar(self):
        checked = 0
        for k in range(120):
            r = noise(2000 + k, 250 + 10 * k, 0.0003 * (k % 7))
            for trials in (1, 50):
                need = S.min_track_record(r, trials, bar.DSR_MIN)
                dsr = E.deflated_sharpe(r, trials)
                if need is None:
                    self.assertLess(dsr, bar.DSR_MIN)
                elif abs(dsr - bar.DSR_MIN) > 1e-9:
                    self.assertEqual(len(r) >= need, dsr >= bar.DSR_MIN)
                    checked += 1
        self.assertGreater(checked, 150)


class DeflatedSharpeUnderNoise(unittest.TestCase):
    def test_one_noise_strategy_clears_the_bar_about_as_often_as_the_bar_says(self):
        trials = 400
        hits = sum(E.deflated_sharpe(noise(30000 + k, 500), 1) >= bar.DSR_MIN for k in range(trials))
        self.assertLessEqual(hits, binom_upper(trials, 1 - bar.DSR_MIN))
        self.assertGreater(hits, 0)                                 # the check is not vacuous

    def test_the_best_of_a_family_of_noise_strategies_clears_it_no_more_often(self):
        families, size, hits = 60, 20, 0
        for f in range(families):
            fam = [noise(70000 + f * size + k, 400) for k in range(size)]
            best = max(fam, key=E.sharpe)
            hits += E.deflated_sharpe(best, size) >= bar.DSR_MIN
        self.assertLessEqual(hits, binom_upper(families, 1 - bar.DSR_MIN))

    def test_without_the_trial_count_the_best_of_a_family_would_pass_far_too_often(self):
        """Why the trial count matters: the same picks, judged as if each were the only test."""
        families, size, hits = 60, 20, 0
        for f in range(families):
            fam = [noise(70000 + f * size + k, 400) for k in range(size)]
            hits += E.deflated_sharpe(max(fam, key=E.sharpe), 1) >= bar.DSR_MIN
        self.assertGreater(hits, binom_upper(families, 1 - bar.DSR_MIN))


class Overfitting(unittest.TestCase):
    def test_best_in_sample_is_worst_out_of_sample(self):
        up, down = [0.01, 0.02] * 20, [-0.01, -0.02] * 20
        out = S.pbo_cscv({"A": up + down, "B": down + up}, blocks=2)
        self.assertEqual((out["pbo"], out["combinations"]), (1.0, 2))

    def test_a_variant_that_is_best_everywhere(self):
        base = noise(12, 400)
        m = {"good": [x + 0.01 for x in base], "v2": noise(13, 400), "v3": noise(14, 400), "v4": noise(15, 400)}
        out = S.pbo_cscv(m, blocks=8)
        self.assertEqual(out["pbo"], 0.0)
        self.assertEqual(out["combinations"], math.comb(8, 4))

    def test_noise_variants_average_one_half(self):
        """With no skill anywhere the two halves are independent, so the in-sample winner's out-of-sample rank is
        uniform and the expected PBO is exactly 0.5. One matrix scatters widely around that (its splits overlap), so
        the check is on the mean of 60 independent matrices, within 3.29 standard errors (99.9%, two-sided)."""
        vals = []
        for k in range(60):
            m = {"v%d" % j: noise(900000 + k * 8 + j, 320) for j in range(8)}
            out = S.pbo_cscv(m, blocks=8)
            self.assertEqual(out["combinations"], math.comb(8, 4))
            vals.append(out["pbo"])
        mean = sum(vals) / len(vals)
        se = math.sqrt(sum((v - mean) ** 2 for v in vals) / (len(vals) - 1) / len(vals))
        self.assertLessEqual(abs(mean - 0.5), N01.inv_cdf(0.9995) * se, (mean, se))

    def test_needs_two_variants_of_equal_length(self):
        self.assertIsNone(S.pbo_cscv({"only": noise(1, 100)}))
        with self.assertRaises(ValueError):
            S.pbo_cscv({"a": noise(1, 100), "b": noise(2, 90)})
        with self.assertRaises(ValueError):
            S.pbo_cscv({"a": noise(1, 100), "b": noise(2, 100)}, blocks=5)


if __name__ == "__main__":
    unittest.main()
