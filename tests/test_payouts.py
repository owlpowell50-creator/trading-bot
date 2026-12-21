"""tools/risk42/payouts.py: only a payout the broker recorded, and that explains the fall, changes an adjusted price."""
import unittest

from tools.risk42 import payouts as P

FALL = [("2026-12-01", 17.83, 17.83), ("2026-12-02", 17.95, 17.95), ("2026-12-03", 13.38, 13.38), ("2026-12-04", 13.31, 13.31)]


def ret(rows, k):
    return rows[k][2] / rows[k - 1][2] - 1


class Payouts(unittest.TestCase):
    def test_a_recorded_payout_that_explains_the_fall_is_put_in(self):
        rows, log = P.apply(FALL, {"2026-12-03": 4.48708})
        self.assertAlmostEqual(ret(rows, 2), (13.38 / 17.95) / (1 - 4.48708 / 17.95) - 1)
        self.assertLess(abs(ret(rows, 2)), 0.01)
        self.assertAlmostEqual(ret(rows, 1), 17.95 / 17.83 - 1)
        self.assertEqual([r[1] for r in rows], [r[1] for r in FALL], "as-traded prices never change")
        self.assertEqual(len(log), 1)

    def test_a_real_fall_stays(self):
        self.assertEqual(P.apply(FALL, {})[0], FALL)
        for other in ({"2026-12-02": 4.48708}, {"2026-12-03": 1.50}, {"2026-12-03": 9.0}):
            self.assertEqual(P.apply(FALL, other)[0], FALL, other)

    def test_a_price_the_provider_already_adjusted_is_not_adjusted_twice(self):
        once, _ = P.apply(FALL, {"2026-12-03": 4.48708})
        self.assertEqual(P.apply(once, {"2026-12-03": 4.48708}), (once, []))

    def test_the_saved_file_holds_the_december_payout(self):
        import csv
        rows = {r["date"]: float(r["adjclose"]) for r in csv.DictReader((P.ROOT / "data/risk42_extra.csv").read_text().splitlines()) if r["symbol"] == "PDBC"}
        self.assertLess(abs(rows["2026-12-03"] / rows["2026-12-02"] - 1), 0.02)
        self.assertEqual(P.recorded()["PDBC"]["2026-12-03"], 4.48708)


if __name__ == "__main__":
    unittest.main()
