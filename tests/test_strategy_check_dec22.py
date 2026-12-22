"""Faults found in the 22 Dec 2026 strategy check: block bootstraps that never drew the last month, and the FB46 health
check calling a working agent FAILED and using the UTC date as the market's day."""
import random
import unittest
from datetime import date, datetime, timezone
from unittest import mock

from bot import backtest as bt
from tools.fb46 import health as H


def result(months):
    """A Result whose monthly returns are 0 except the last month's."""
    dates, eq = ["2000-01-31"], [100.0]
    for k in range(1, months + 1):
        dates.append(f"{2000 + k // 12}-{k % 12 + 1:02d}-28")
        eq.append(100.0 if k < months else 50.0)
    return bt.Result("x", dates, eq, [], 0, 0, 0)


class LastMonthIsDrawn(unittest.TestCase):
    def test_the_drawdown_bootstrap_can_draw_a_crash_in_the_final_month(self):
        out = bt.bootstrap_drawdowns(result(36), n_sims=400)
        self.assertLessEqual(out["p1"], -0.49)          # before the fix: 0.0, the crash month was never in a block

    def test_both_bootstraps_ask_for_every_start(self):
        asked = []
        real = random.Random

        class Spy(real):
            def randrange(self, a, b=None, *k):
                asked.append(b)
                return super().randrange(a, b, *k)
        r = result(36)
        n = len(r.monthly())
        with mock.patch.object(bt.random, "Random", Spy):
            bt.bootstrap_drawdowns(r, n_sims=20)
            bt.block_bootstrap_beat(r, r, n_sims=20)
        self.assertEqual(set(asked), {n - 12 + 1})


class HealthCheck(unittest.TestCase):
    def test_the_market_day_is_new_yorks(self):
        self.assertEqual(H.ny_today(datetime(2026, 12, 22, 3, 20, tzinfo=timezone.utc)), date(2026, 12, 21))

    def test_old_prices_degrade_the_risk_agent_and_a_wrong_sum_fails_it(self):
        row = lambda c, r: {"check": c, "result": r, "detail": "d"}  # noqa: E731
        rv = lambda *rows: {"rows": list(rows), "fails": sum(x["result"] == "FAIL" for x in rows), "warnings": 0}  # noqa: E731
        ok, stale, wrong = row("Enough history", "PASS"), row("Market data is fresh", "FAIL"), row("Hedge size arithmetic", "FAIL")
        self.assertEqual(H.risk_review_status(rv(ok))[0], "HEALTHY")
        status, why = H.risk_review_status(rv(ok, stale))
        self.assertEqual(status, "DEGRADED")
        self.assertIn("Market data is fresh", why)       # the check that failed is named
        self.assertEqual(H.risk_review_status(rv(stale, wrong))[0], "FAILED")


class ResearchTiming(unittest.TestCase):
    def test_a_rule_that_needs_its_own_close_loses_its_edge_a_day_later(self):
        from tools.loop import backtest as B, data as D
        days = [f"d{i:03d}" for i in range(101)]
        px = [100.0]
        for i in range(100):
            px.append(px[-1] * (1.01 if i % 2 else 0.99))                  # down, up, down, up

        class Bounce:                                                       # buy at the close of every down day
            UNIVERSE = ("SPY",)

            @staticmethod
            def targets(closes, days, p, f):
                c = closes["SPY"]
                return [None] + [{"SPY": 0.5} if c[i] < c[i - 1] else {} for i in range(1, len(c))]
        closes = {"SPY": px, D.CASH: [100.0] * 101}
        same, late = (B.run(Bounce, {}, days, closes, cost_bps=0, delay=k) for k in (0, 1))
        self.assertGreater(sum(same["returns"]), 0.2)
        self.assertLess(sum(late["returns"]), 0)

    def test_the_band_never_leaves_more_than_the_account_invested(self):
        from tools.loop import backtest as B, data as D

        class Two:                                                          # 0.75 A, then 0.70 A + 0.30 B: the band keeps A at 0.75
            UNIVERSE = ("SPY", "TLT")

            @staticmethod
            def targets(closes, days, p, f):
                return [{"SPY": 0.75}, {"SPY": 0.70, "TLT": 0.30}, None]
        r = B.run(Two, {}, ["a", "b", "c"], {"SPY": [100.0] * 3, "TLT": [50.0] * 3, D.CASH: [100.0] * 3}, cost_bps=0)
        self.assertAlmostEqual(sum(r["weights"][-1].values()), 1.0)


class WeeklyResearch(unittest.TestCase):
    def test_the_weekly_job_never_marks_the_rule_alive_by_itself(self):
        from tools.orb_research import ledger_status as S
        self.assertEqual([S(True, None), S(True, {"status": "testing"}), S(True, {"status": "dead"})], ["testing", "testing", "dead"])
        self.assertEqual([S(True, {"status": "alive"}), S(False, {"status": "alive"})], ["alive", "dead"])   # the owner's mark stays


if __name__ == "__main__":
    unittest.main()
