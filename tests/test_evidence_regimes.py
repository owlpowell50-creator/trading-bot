"""tools/evidence/regimes.py: every label for a day uses only what was known the day before."""
import random
import unittest
from datetime import date, timedelta

from bot.learn import evaluate as E
from bot.learn import regime as R1
from tools.evidence import regimes as G


def weekdays(start, n):
    d, out = date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


class FakeSeries:
    def __init__(self, dates, levels):
        self.dates, self.levels = dates, {"US": levels}


class Trend(unittest.TestCase):
    def setUp(self):
        rng = random.Random(5)
        self.dates = weekdays("2015-01-01", 700)
        self.b = [(0.002 if (i // 120) % 2 == 0 else -0.002) + 0.01 * rng.gauss(0, 1) for i in range(700)]

    def test_same_label_as_the_learning_system_s_regime_method(self):
        """bot.learn.regime.classify (method R1): the last close before the day against the average of the last 200 closes."""
        labels = G.trend_labels(self.b)
        levels, lv = [], 100.0
        for x in self.b:
            lv *= 1 + x
            levels.append(lv)
        s = FakeSeries(self.dates, levels)
        seen = set()
        for t in range(301, 700, 7):
            src = R1.classify(self.dates[t], s)["trend"]
            self.assertEqual(labels[t], {"up": "above", "down": "below"}[src], t)
            seen.add(labels[t])
        self.assertEqual(seen, {"above", "below"})

    def test_no_label_before_200_closes_exist(self):
        labels = G.trend_labels(self.b)
        self.assertTrue(all(x is None for x in labels[:200]))
        self.assertIsNotNone(labels[200])

    def test_today_s_return_does_not_change_today_s_label(self):
        labels = G.trend_labels(self.b)
        b2 = list(self.b)
        b2[450] = -0.5
        after = G.trend_labels(b2)
        self.assertEqual(after[:451], labels[:451])
        self.assertNotEqual(after[451:], labels[451:])


class VixAndYield(unittest.TestCase):
    def setUp(self):
        self.dates = weekdays("2018-01-01", 400)

    def test_vix_against_its_own_trailing_median(self):
        up = {d: 10 + 0.01 * i for i, d in enumerate(self.dates)}
        down = {d: 40 - 0.01 * i for i, d in enumerate(self.dates)}
        lu, ld = G.vix_labels(self.dates, up), G.vix_labels(self.dates, down)
        self.assertTrue(all(x is None for x in lu[:253]))
        self.assertEqual(set(lu[253:]), {"high"})
        self.assertEqual(set(ld[253:]), {"low"})

    def test_vix_label_uses_yesterday(self):
        v = {d: 20.0 for d in self.dates}
        v[self.dates[300]] = 90.0
        lab = G.vix_labels(self.dates, v)
        self.assertEqual((lab[300], lab[301]), ("low", "high"))

    def test_yield_rising_or_falling_over_63_sessions(self):
        up = {d: 2 + 0.001 * i for i, d in enumerate(self.dates)}
        lab = G.yield_labels(self.dates, up)
        self.assertTrue(all(x is None for x in lab[:64]))
        self.assertEqual(set(lab[64:]), {"rising"})
        self.assertEqual(set(G.yield_labels(self.dates, {d: 5 - 0.001 * i for i, d in enumerate(self.dates)})[64:]), {"falling"})

    def test_a_gap_in_the_series_is_filled_from_the_past_only(self):
        v = {d: 10 + 0.01 * i for i, d in enumerate(self.dates)}
        del v[self.dates[299]]
        self.assertEqual(G.vix_labels(self.dates, v)[300], "high")


class ByRegime(unittest.TestCase):
    def test_fixed_windows_count_only_their_months(self):
        dates = weekdays("2019-12-02", 130)                         # into June 2020
        r = [0.01] * len(dates)
        b = [0.0] * len(dates)
        out = G.by_regime(dates, r, b)
        feb_mar = [i for i, d in enumerate(dates) if "2020-02" <= d[:7] <= "2020-03"]
        w = out["windows"]["2020-02 to 2020-03"]
        self.assertEqual(w["days"], len(feb_mar))
        self.assertAlmostEqual(w["strategy_return"], E.total_return([0.01] * len(feb_mar)), places=12)
        self.assertEqual(w["benchmark_return"], 0.0)
        self.assertEqual(out["windows"]["2007-10 to 2009-03"]["days"], 0)
        self.assertEqual(sorted(out["windows"]), ["2000-03 to 2002-10", "2007-10 to 2009-03", "2020-02 to 2020-03", "2022-01 to 2022-10"])

    def test_every_day_lands_in_one_trend_bucket(self):
        rng = random.Random(9)
        dates = weekdays("2016-01-01", 600)
        b = [0.0004 + 0.01 * rng.gauss(0, 1) for _ in dates]
        r = [0.0006 + 0.01 * rng.gauss(0, 1) for _ in dates]
        out = G.by_regime(dates, r, b)
        t = out["benchmark_vs_200_day_average"]
        self.assertEqual(t["above"]["days"] + t["below"]["days"] + t["unlabelled_days"], 600)
        self.assertEqual(t["unlabelled_days"], 200)
        labels = G.trend_labels(b)
        above = [x for x, lab in zip(r, labels) if lab == "above"]
        self.assertEqual(t["above"]["strategy_sharpe"], E.sharpe(above))
        self.assertAlmostEqual(t["above"]["excess_return"], t["above"]["strategy_return"] - t["above"]["benchmark_return"], places=12)

    def test_vix_and_yield_are_reported_only_when_supplied(self):
        dates = weekdays("2018-01-01", 400)
        r, b = [0.001] * 400, [0.0005] * 400
        out = G.by_regime(dates, r, b)
        self.assertEqual(out["vix"], {"supplied": False})
        self.assertEqual(out["ten_year_yield"], {"supplied": False})
        out = G.by_regime(dates, r, b, vix={d: 10 + 0.01 * i for i, d in enumerate(dates)},
                          yield_10y={d: 2 + 0.001 * i for i, d in enumerate(dates)})
        self.assertEqual(out["vix"]["high"]["days"], 400 - 253)
        self.assertEqual(out["vix"]["low"]["days"], 0)
        self.assertEqual(out["ten_year_yield"]["rising"]["days"], 400 - 64)


if __name__ == "__main__":
    unittest.main()
