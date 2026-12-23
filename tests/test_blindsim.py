"""Self-tests of the blind training market (tools/blindsim/server.py): made-up prices, no network."""
import unittest

from tools.blindsim.server import Daily, Day, Refused, START


def daily(px, years=None, kind="stock"):
    n = len(next(iter(px.values())))
    return {"first": 1, "year": years or [0] * n, "wd": [k % 5 for k in range(n)], "px": px,
            "assets": {i: {"kind": kind, "label": "company share", "sector": "A", "from": 0, "to": 10 ** 6, "payout": 1.0} for i in px}}


def day(bars, years=None):
    n = len(next(iter(bars.values())))
    return {"first": 0, "year": years or [0] * n, "wd": [0] * n, "nbars": [len(x) for x in next(iter(bars.values()))],
            "bars": bars, "assets": {i: {"kind": "stock", "label": "x"} for i in bars}}


LONG_TEXT = "x" * 300


class DailyMarket(unittest.TestCase):
    def test_order_fills_at_the_next_close_with_costs(self):
        a = Daily("long", daily({"S1": [10, 10, 20, 40]}))
        a.target({"S1": 1.0})
        s = a.step()                                     # bought at 20, not at 10: the doubling is missed
        self.assertAlmostEqual(s["equity"], START * (1 - .0005), delta=1)
        self.assertAlmostEqual(a.step()["equity"], 2 * START, delta=START * .0011)

    def test_only_the_past_is_visible(self):
        a = Daily("long", daily({"S1": [10, 11, 12, 13]}))
        self.assertEqual(a.history(0)["px"]["S1"], [10, 11])
        a.step()
        self.assertEqual(a.history(0)["px"]["S1"], [10, 11, 12])

    def test_ten_percent_rule_kills_and_the_gap_counts(self):
        a = Daily("long", daily({"S1": [10, 10, 10, 8.9, 8, 8, 8]}))
        a.target({"S1": 1.0})
        a.step()
        s = a.step(3)
        self.assertFalse(s["alive"])
        self.assertAlmostEqual(s["equity"], START * .8, delta=200)        # sold at 8, the next close
        with self.assertRaises(Refused):
            a.step()
        s = a.new_life()
        self.assertEqual((s["life"], s["equity"], s["death_line"]), (2, START, START * .9))
        a.step()

    def test_a_drop_of_just_under_ten_percent_survives(self):
        a = Daily("long", daily({"S1": [10, 10, 10, 9.05, 9.05, 9.05]}))
        a.target({"S1": 1.0})
        a.step(2)
        self.assertTrue(a.step()["alive"])

    def test_the_line_resets_each_year(self):
        a = Daily("long", daily({"S1": [10, 10, 10, 20, 17.9, 17.9]}, [0, 0, 0, 0, 1, 1]))
        a.target({"S1": 1.0})
        a.step(2)
        self.assertAlmostEqual(a.base, 2 * START, delta=200)
        self.assertFalse(a.step()["alive"])

    def test_no_borrowed_money_and_review_gate(self):
        a = Daily("long", daily({"S1": [10] * 60, "S2": [10] * 60}))
        with self.assertRaises(Refused):
            a.target({"S1": .7, "S2": -.4})
        a.step(21)
        with self.assertRaises(Refused):
            a.step()
        a.review(LONG_TEXT)
        self.assertEqual(a.step()["day"], 23)

    def test_failed_company_pays_almost_nothing(self):
        d = daily({"S1": [10] * 6})
        d["assets"]["S1"].update(to=3, payout=.01)
        a = Daily("long", d)
        a.target({"S1": .05})
        a.step(2)
        self.assertAlmostEqual(a.equity(), START * .9505, delta=20)

    def test_theme_needs_four_stocks(self):
        a = Daily("theme", daily({f"S{k}": [10, 10, 11, 12] for k in range(5)}))
        with self.assertRaises(Refused):
            a.target({}, {"x": {"weight": .5, "stocks": {"S1": 1, "S2": 1, "S3": 1}}})
        a.target({}, {"x": {"weight": .8, "stocks": {f"S{k}": 1 for k in range(4)}}})
        self.assertAlmostEqual(sum(a.step()["weights"].values()), .8, delta=.001)


class DayMarket(unittest.TestCase):
    B = [[10, 10, 10, 10, 1], [10, 12, 10, 12, 1], [12, 12, 8, 9, 1], [9, 9, 9, 9, 1]]

    def test_fill_at_next_open_stop_and_flat_at_the_close(self):
        a = Day("day", day({"A": [self.B, self.B]}))
        a.step()
        r = a.step(targets={"A": 1.0}, stops={"A": 11})  # bought at 10; bar low 10 touches the stop of 11 at once
        self.assertEqual([f["why"] for f in r["fills"]], ["order", "stop"])
        self.assertAlmostEqual(r["fills"][1]["price"], 10 * .9998, places=4)      # opened below the stop: worse price
        a.step(targets={"A": 1.0})                       # bought at 12, closes 9
        r = a.step()
        self.assertEqual(r["fills"][-1]["why"], "end of day")
        self.assertFalse(a.alive)

    def test_flat_overnight_and_history_has_finished_days_only(self):
        up = [[10, 11, 10, 11, 1]] * 4
        a = Day("day", day({"A": [up, up, up]}))
        self.assertEqual(a.history(0)["days"], [])
        r = a.step(targets={"A": .5}, skip_day=True)
        self.assertIn("day_done", r)
        self.assertEqual((a.pos, a.d, a.b), ({}, 1, -1))
        self.assertEqual(a.history(0)["days"], [0])
        self.assertGreater(a.cash, START)

    def test_too_much_is_scaled_down(self):
        a = Day("day", day({"A": [self.B], "B": [self.B]}))
        r = a.step(targets={"A": 1.0, "B": -1.0})
        self.assertAlmostEqual(sum(abs(v) for v in r["positions"].values()), 1.0, delta=.001)


if __name__ == "__main__":
    unittest.main()
