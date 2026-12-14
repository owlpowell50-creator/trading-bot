"""tools/evidence/lookahead.py: a signal computed on data cut at a date must equal the signal computed on all the data."""
import random
import unittest

from tools.evidence import lookahead as L


def prices(n=120, seed=3):
    rng = random.Random(seed)
    out, p = {}, 100.0
    for i in range(n):
        p *= 1 + 0.01 * rng.gauss(0, 1)
        out["2024-%02d-%02d" % (1 + i // 28, 1 + i % 28)] = p
    return out


def honest(data):
    """Up if today's close is above the close five sessions earlier: uses nothing after the date."""
    ds = sorted(data)
    return {d: (1 if data[d] > data[ds[i - 5]] else -1) for i, d in enumerate(ds) if i >= 5}


def peeks_at_tomorrow(data):
    ds = sorted(data)
    return {d: (1 if data[ds[i + 1]] > data[d] else -1) for i, d in enumerate(ds) if i + 1 < len(ds)}


def full_sample_mean(data):
    """A quieter leak: each day is compared with the average of the whole file, future included."""
    m = sum(data.values()) / len(data)
    return {d: data[d] - m for d in data}


class Truncation(unittest.TestCase):
    def setUp(self):
        self.data = prices()
        self.dates = sorted(self.data)[10:-1]

    def test_an_honest_signal_passes(self):
        out = L.truncation_check(honest, self.data, self.dates)
        self.assertTrue(out["ok"])
        self.assertEqual((out["checked"], out["mismatches"], out["first_mismatch"]), (len(self.dates), [], None))

    def test_a_planted_look_ahead_is_caught(self):
        out = L.truncation_check(peeks_at_tomorrow, self.data, self.dates)
        self.assertFalse(out["ok"])
        self.assertEqual(out["first_mismatch"], self.dates[0])
        self.assertEqual(out["mismatch_count"], len(self.dates))            # cut at d, tomorrow is gone: no signal at all
        self.assertEqual(out["mismatches"][0]["truncated"], None)

    def test_a_full_sample_statistic_is_caught(self):
        out = L.truncation_check(full_sample_mean, self.data, self.dates)
        self.assertFalse(out["ok"])
        self.assertEqual(out["first_mismatch"], self.dates[0])

    def test_tolerance_is_for_rounding_only(self):
        def noisy(data):
            return {d: 1.0 + 1e-13 * len(data) for d in data}
        self.assertFalse(L.truncation_check(noisy, self.data, self.dates)["ok"])
        self.assertTrue(L.truncation_check(noisy, self.data, self.dates, tolerance=1e-9)["ok"])

    def test_several_series_are_cut_together(self):
        data = {"SPY": self.data, "VIX": {d: 20.0 + i for i, d in enumerate(sorted(self.data))}}

        def uses_next_vix(dd):
            ds = sorted(dd["VIX"])
            return {d: dd["VIX"][ds[min(i + 1, len(ds) - 1)]] for i, d in enumerate(ds)}

        def uses_today(dd):
            return {d: dd["SPY"][d] * dd["VIX"][d] for d in dd["SPY"]}
        self.assertFalse(L.truncation_check(uses_next_vix, data, self.dates[:5])["ok"])
        self.assertTrue(L.truncation_check(uses_today, data, self.dates[:5])["ok"])

    def test_other_shapes_need_their_own_cut(self):
        rows = [(d, p) for d, p in sorted(self.data.items())]
        with self.assertRaises(TypeError):
            L.truncation_check(lambda r: {d: p for d, p in r}, rows, self.dates[:3])
        out = L.truncation_check(lambda r: {d: p for d, p in r}, rows, self.dates[:3],
                                 cut=lambda r, day: [x for x in r if x[0] <= day])
        self.assertTrue(out["ok"])

    def test_a_date_with_no_signal_in_the_full_run_cannot_be_checked(self):
        out = L.truncation_check(honest, self.data, [sorted(self.data)[0]] + self.dates[:2])
        self.assertTrue(out["ok"])
        self.assertEqual((out["checked"], out["no_signal"]), (2, 1))

    def test_nothing_checked_is_not_a_pass(self):
        self.assertFalse(L.truncation_check(honest, self.data, [])["ok"])
        self.assertFalse(L.truncation_check(honest, self.data, [sorted(self.data)[0]])["ok"])


if __name__ == "__main__":
    unittest.main()
