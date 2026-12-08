"""tools/paper_report.py: each paper account against its benchmark.

The numbers a person will decide on (excess return, drawdown, Sharpe, hit rate, trades, days into the quarter) are
checked here against values worked out by hand, and the report is checked for being honest about what it cannot say:
too few days, missing days, a benchmark it could not read.

SYNTHETIC TEST DATA ONLY: invented accounts, trades and index levels. Nothing here reads the real state files and
nothing is written outside a temporary folder.
"""
from __future__ import annotations

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from tools import paper_report as R  # noqa: E402


class TheArithmetic(unittest.TestCase):
    def test_max_drawdown_is_the_worst_fall_from_a_peak(self):
        self.assertAlmostEqual(R.max_drawdown([100, 110, 99, 105, 120, 108]), 99 / 110 - 1)
        self.assertEqual(R.max_drawdown([100, 101, 102]), 0.0)
        self.assertEqual(R.max_drawdown([]), 0.0)

    def test_sharpe_is_the_mean_over_the_spread_of_daily_returns_for_a_year(self):
        rets = [0.01, -0.005, 0.02, 0.0, -0.01]
        mean = sum(rets) / 5
        sd = math.sqrt(sum((r - mean) ** 2 for r in rets) / 4)
        s, se = R.sharpe(rets)
        self.assertAlmostEqual(s, mean / sd * math.sqrt(252))
        self.assertAlmostEqual(se, math.sqrt((1 + 0.5 * (mean / sd) ** 2) / 5) * math.sqrt(252))

    def test_sharpe_takes_the_cash_rate_off_first(self):
        rets = [0.01, -0.005, 0.02, 0.0, -0.01]
        self.assertLess(R.sharpe(rets, cash_daily=0.001)[0], R.sharpe(rets)[0])

    def test_sharpe_is_not_given_when_it_cannot_be_worked_out(self):
        self.assertEqual(R.sharpe([]), (None, None))
        self.assertEqual(R.sharpe([0.01]), (None, None))
        self.assertEqual(R.sharpe([0.01, 0.01, 0.01]), (None, None))       # no spread at all

    def test_the_benchmark_is_read_on_the_accounts_own_days(self):
        acct = {"2026-12-01": 100.0, "2026-12-02": 101.0, "2026-12-04": 99.0}
        bench = {"2026-11-30": 50.0, "2026-12-01": 50.0, "2026-12-02": 51.0, "2026-12-03": 52.0, "2026-12-04": 49.0}
        self.assertEqual(R.align(acct, bench), [("2026-12-01", 100.0, 50.0), ("2026-12-02", 101.0, 51.0), ("2026-12-04", 99.0, 49.0)])

    def test_a_day_the_benchmark_has_no_price_for_uses_its_last_one(self):
        acct = {"2026-11-25": 100.0, "2026-11-26": 101.0}                  # the 26th: a holiday, but the account has a record
        bench = {"2026-11-25": 50.0, "2026-11-27": 51.0}
        self.assertEqual(R.align(acct, bench)[-1], ("2026-11-26", 101.0, 50.0))

    def test_days_before_the_benchmark_starts_are_left_out(self):
        self.assertEqual(R.align({"2026-01-01": 1.0, "2026-01-05": 2.0}, {"2026-01-02": 10.0}), [("2026-01-05", 2.0, 10.0)])


class OneAccountAgainstItsBenchmark(unittest.TestCase):
    POINTS = [("2026-12-01", 100000.0, 500.0), ("2026-12-02", 101000.0, 505.0), ("2026-12-03", 99000.0, 510.0),
              ("2026-12-04", 102000.0, 500.0)]

    def test_return_excess_and_drawdown(self):
        c = R.compare(self.POINTS)
        self.assertAlmostEqual(c["return"], 0.02)
        self.assertAlmostEqual(c["benchmark_return"], 0.0)
        self.assertAlmostEqual(c["excess_return"], 0.02)
        self.assertAlmostEqual(c["max_drawdown"], 99000 / 101000 - 1)
        self.assertAlmostEqual(c["benchmark_max_drawdown"], 500 / 510 - 1)
        self.assertEqual((c["from"], c["to"], c["days"]), ("2026-12-01", "2026-12-04", 3))

    def test_hit_rate_is_the_share_of_days_the_account_beat_the_benchmark(self):
        c = R.compare(self.POINTS)             # day 1: +1.0% v +1.0% (tie, not a win); day 2: -2.0% v +1.0%; day 3: +3.0% v -2.0%
        self.assertEqual((c["days_ahead"], c["days"]), (1, 3))
        self.assertAlmostEqual(c["hit_rate"], 1 / 3)

    def test_sharpe_is_marked_too_early_under_sixty_days(self):
        c = R.compare(self.POINTS)
        self.assertIsNotNone(c["sharpe"])
        self.assertTrue(c["too_early"])
        many = [(f"d{i:03d}", 100000.0 * (1 + 0.001 * (i % 3)), 500.0 + i) for i in range(70)]
        self.assertFalse(R.compare(many)["too_early"])

    def test_nothing_is_claimed_from_fewer_than_two_points(self):
        self.assertEqual(R.compare([])["days"], 0)
        c = R.compare(self.POINTS[:1])
        self.assertEqual(c["days"], 0)
        self.assertIsNone(c["return"])
        self.assertIsNone(c["excess_return"])


class Trades(unittest.TestCase):
    TRADES = [{"date": "2026-11-20", "pnl": 100.0, "r": 0.2, "strategy": "ORB"}, {"date": "2026-12-01", "pnl": -50.0, "r": -0.1, "strategy": "ORB"},
              {"date": "2026-12-02", "pnl": 0.0, "r": 0.0, "strategy": "Skill pack"}, {"date": "2026-12-03", "pnl": 30.0, "r": 0.06, "strategy": "Skill pack"}]

    def test_count_winners_and_money(self):
        t = R.trades_summary(self.TRADES)
        self.assertEqual((t["trades"], t["wins"]), (4, 2))             # a trade that made nothing is not a winner
        self.assertAlmostEqual(t["win_rate"], 0.5)
        self.assertAlmostEqual(t["pnl"], 80.0)
        self.assertAlmostEqual(t["avg_r"], 0.04)

    def test_only_trades_on_or_after_a_date(self):
        self.assertEqual(R.trades_summary(self.TRADES, since="2026-12-01")["trades"], 3)

    def test_each_strategy_is_counted_on_its_own(self):
        by = R.trades_summary(self.TRADES)["by_strategy"]
        self.assertEqual({k: v["trades"] for k, v in by.items()}, {"ORB": 2, "Skill pack": 2})
        self.assertAlmostEqual(by["ORB"]["pnl"], 50.0)

    def test_no_trades_gives_no_rate(self):
        t = R.trades_summary([])
        self.assertEqual(t["trades"], 0)
        self.assertIsNone(t["win_rate"])


class TheQuarter(unittest.TestCase):
    def test_days_into_the_quarter_counts_trading_days(self):
        q = R.quarter_progress("2026-12-08")
        self.assertEqual(q["start"], "2026-12-01")
        self.assertEqual(q["day"], 6)                                  # 1, 2, 3, 4, 7 and 8 December
        self.assertGreater(q["of"], 55)
        self.assertEqual(R.quarter_progress("2026-11-30")["day"], 0)   # not started
        self.assertEqual(R.quarter_progress("2027-06-01")["day"], R.quarter_progress("2027-06-01")["of"])


class TheWholeReport(unittest.TestCase):
    """build() on a made-up repository folder."""

    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        self.root = Path(self._d.name)
        (self.root / "state").mkdir()
        (self.root / "data").mkdir()
        days = ["2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
        self.days = days
        self.write("state/runs.json", {"runs": [{"date": d, "equity": e, "status": "HOLD"} for d, e in
                                                zip(days, [100000.0, 101000.0, 100500.0, 97000.0, 98000.0])]})
        self.write("state/distributions.json", {"entries": [{"symbol": "XX", "ex_date": "2026-12-03", "amount": 3000.0}]})
        self.write("state/daytrade_live.json", {"start": "2026-12-01", "start_equity": 100000.0,
                                                "days": [{"date": d, "equity": e} for d, e in zip(days[1:], [100200.0, 99900.0, 100100.0, 100400.0])],
                                                "trades": [{"date": "2026-12-01", "pnl": 200.0, "r": 0.4, "strategy": "ORB"},
                                                           {"date": "2026-12-02", "pnl": -300.0, "r": -0.6, "strategy": "ORB"}]})
        # the index file starts earlier than the account, at very different levels: the benchmark must not start there
        self.write("state/benchmarks.json", {"series": {"^GSPC": [["2026-11-27", 6000.0]] + [[d, v] for d, v in zip(days, [7000.0, 7070.0, 7000.0, 6930.0, 7000.0])],
                                                        "^IXIC": [["2026-11-27", 18000.0]] + [[d, v] for d, v in zip(days, [20000.0, 20000.0, 20200.0, 20000.0, 20400.0])]}})
        rows = ["symbol,date,open,close,adjclose"]
        rows += [f"SPY,{d},1,1,{v}" for d, v in zip(days, [700.0, 707.0, 700.0, 693.0, 700.0])]
        rows += [f"^IRX,{d},4.2,4.2,4.2" for d in days]
        (self.root / "data" / "history.csv").write_text("\n".join(rows) + "\n")

    def write(self, rel, obj):
        (self.root / rel).write_text(json.dumps(obj))

    def test_long_term_account_against_the_sp500_fund(self):
        lt = R.build(self.root, today="2026-12-04")["long_term"]
        self.assertEqual(lt["benchmark"]["series"], "SPY")
        self.assertAlmostEqual(lt["since_start"]["return"], -0.02)
        self.assertAlmostEqual(lt["since_start"]["benchmark_return"], 0.0)
        self.assertAlmostEqual(lt["since_start"]["excess_return"], -0.02)

    def test_payouts_the_paper_broker_never_credits_are_shown_beside_the_raw_figure(self):
        lt = R.build(self.root, today="2026-12-04")["long_term"]
        self.assertAlmostEqual(lt["payouts_owed"], 3000.0)
        self.assertAlmostEqual(lt["since_start_with_payouts"]["return"], 0.01)      # 98,000 + 3,000 owed
        self.assertAlmostEqual(lt["since_start_with_payouts"]["max_drawdown"], 100000 / 101000 - 1)   # the ex-date is not a fall

    def test_day_trader_against_half_sp500_half_nasdaq_from_the_day_before_it_started(self):
        dt = R.build(self.root, today="2026-12-04")["day_trader"]
        self.assertAlmostEqual(dt["since_start"]["return"], 0.004)
        self.assertAlmostEqual(dt["since_start"]["benchmark_return"], 0.5 * 0.0 + 0.5 * 0.02)
        self.assertAlmostEqual(dt["since_start"]["excess_return"], 0.004 - 0.01)
        self.assertEqual(dt["since_start"]["from"], "2026-11-30")                    # its starting money, the evening before
        self.assertEqual((dt["trades"]["trades"], dt["trades"]["wins"]), (2, 1))

    def test_this_quarter_starts_from_the_last_record_before_it(self):
        r = R.build(self.root, today="2026-12-04")
        self.assertEqual(r["quarter"]["day"], 4)
        self.assertEqual(r["long_term"]["this_quarter"]["from"], "2026-11-30")
        self.assertAlmostEqual(r["long_term"]["this_quarter"]["return"], -0.02)

    def test_days_with_no_record_are_listed_not_hidden(self):
        runs = json.loads((self.root / "state" / "runs.json").read_text())
        runs["runs"] = [x for x in runs["runs"] if x["date"] != "2026-12-02"]
        self.write("state/runs.json", runs)
        lt = R.build(self.root, today="2026-12-04")["long_term"]
        self.assertEqual(lt["missing_days"], ["2026-12-02"])

    def test_a_benchmark_that_cannot_be_read_is_said_so_and_no_excess_is_invented(self):
        (self.root / "state" / "benchmarks.json").write_text("{")
        r = R.build(self.root, today="2026-12-04")
        dt = r["day_trader"]
        self.assertIsNone(dt["since_start"]["excess_return"])
        self.assertIsNotNone(dt["since_start"]["return"])                            # the account's own figure is still given
        self.assertTrue(any("benchmark" in p for p in r["problems"]), r["problems"])

    def test_an_account_file_that_cannot_be_read_is_a_problem_not_a_zero(self):
        (self.root / "state" / "runs.json").write_text("{")
        r = R.build(self.root, today="2026-12-04")
        self.assertIsNone(r["long_term"]["since_start"]["return"])
        self.assertTrue(any("runs.json" in p for p in r["problems"]), r["problems"])

    def test_the_note_says_too_early_and_shows_the_headline_numbers(self):
        r = R.build(self.root, today="2026-12-04")
        note = R.note(r)
        self.assertIn("# 23 - Paper Performance", note)
        self.assertIn("too early", note.lower())
        self.assertIn("-2.0%", note)                                                 # long-term return
        self.assertIn("Day 4 of", note)

    def test_the_note_gives_both_long_term_readings_when_payouts_are_owed(self):
        note = R.note(R.build(self.root, today="2026-12-04"))
        self.assertIn("2.0 pts behind the benchmark", note)                          # raw: -2.0% against 0.0%
        self.assertIn("1.0 pts ahead", note)                                         # with the 3,000 owed: +1.0%

    def test_the_note_writes_money_and_dates_plainly(self):
        note = R.note(R.build(self.root, today="2026-12-04"))
        self.assertIn("-$100", note)                                                 # the two trades: +200 and -300
        self.assertNotIn("$-", note)
        self.assertIn("30 Nov 2026 to 4 Dec 2026", note)                             # each table says the days it covers

    def test_write_puts_the_two_files_in_the_folder_and_nothing_else(self):
        before = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()}
        R.write(R.build(self.root, today="2026-12-04"), self.root)
        after = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(after - before, {"state/paper_report.json", "23 - Paper Performance.md"})
        self.assertEqual(json.loads((self.root / "state" / "paper_report.json").read_text())["as_of"], "2026-12-04")


if __name__ == "__main__":
    unittest.main()
