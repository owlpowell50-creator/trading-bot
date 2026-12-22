"""tools/paper_report.py: each paper account against its benchmark.

The numbers a person will decide on (excess return, drawdown, Sharpe, hit rate, trades, days into the evidence quarter) are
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


CASH = {"bots": {"long-term": {"mode": "cash", "active": [], "shadow": ["core@v1"], "since": "2026-12-02T21:31:54Z", "validated": None},
                 "day-trader": {"mode": "no-trade", "active": [], "shadow": ["orb-pair@v1"], "since": "2026-12-02T21:31:54Z", "validated": None}}}


def trading(mode="paper", active=("core@v1",), since="2026-11-30T14:00:00Z", validated=True):
    return {"mode": mode, "active": list(active), "shadow": [], "since": since, "validated": validated}


class ThePolicy(unittest.TestCase):
    """What an account is doing by the owner's decision (state/strategy_config.json)."""

    def test_cash_and_no_trade_both_read_as_in_cash_with_the_day_it_began(self):
        for bot in ("long-term", "day-trader"):
            pol = R.policy(CASH, bot)
            self.assertEqual((pol["state"], pol["in_cash"], pol["since"]), ("cash", True, "2026-12-02"), bot)
        self.assertEqual(R.policy(CASH, "long-term")["shadow"], ["core@v1"])

    def test_a_strategy_trading_on_paper_is_validated_only_when_the_record_says_so(self):
        self.assertEqual(R.policy({"bots": {"long-term": trading()}}, "long-term")["state"], "validated")
        for flag in (False, None, "yes"):
            pol = R.policy({"bots": {"long-term": trading(validated=flag)}}, "long-term")
            self.assertEqual((pol["state"], pol["in_cash"]), ("experimental", False), flag)

    def test_paper_mode_with_nothing_active_is_in_cash(self):
        self.assertEqual(R.policy({"bots": {"long-term": trading(active=())}}, "long-term")["state"], "cash")

    def test_a_cash_mode_is_in_cash_even_when_a_strategy_is_still_listed(self):
        for mode in ("cash", "no-trade"):
            pol = R.policy({"bots": {"long-term": trading(mode=mode)}}, "long-term")
            self.assertEqual((pol["state"], pol["in_cash"]), ("cash", True), mode)
            self.assertFalse(R.clock(pol, [], "long-term")["running"], mode)

    def test_settings_that_cannot_be_used_are_unknown_not_assumed(self):
        for cfg in (None, {}, {"bots": {}}, {"bots": {"long-term": "cash"}}, {"bots": {"long-term": {}}}):
            pol = R.policy(cfg, "long-term")
            self.assertEqual((pol["state"], pol["in_cash"]), ("unknown", None), cfg)


TRACK = {"bot": "long-term", "version": "core@v1", "started": True, "start": "2026-12-01", "days_done": 4, "days_needed": 63,
         "quarter_end": "2027-03-03"}


class TheRealMoneyClock(unittest.TestCase):
    """Owner, 14 Dec 2026: the quarter starts at an approved strategy's first paper trade. The report copies the go-live
    check's clock and never counts days of its own (three pages showed three quarters on 21 Dec 2026)."""

    def test_it_does_not_run_in_cash_for_an_experiment_or_when_unknown_whatever_the_check_says(self):
        for cfg, word in ((CASH, "cash"), ({"bots": {"long-term": trading(validated=False)}}, "evidence bar"), (None, "could not be read")):
            c = R.clock(R.policy(cfg, "long-term"), [TRACK], "long-term")
            self.assertEqual((c["running"], c["day"], c["start"]), (False, 0, None), cfg)
            self.assertIn(word, c["why"])

    def test_it_is_the_go_live_checks_own_clock(self):
        pol = R.policy({"bots": {"long-term": trading()}}, "long-term")
        c = R.clock(pol, [TRACK], "long-term")
        self.assertEqual((c["running"], c["start"], c["day"], c["of"], c["last_day"]), (True, "2026-12-01", 4, 63, "2027-03-03"))
        self.assertEqual(R.clock(pol, [{**TRACK, "days_done": 80}], "long-term")["day"], 63)

    def test_another_bots_or_versions_clock_is_not_taken(self):
        pol = R.policy({"bots": {"long-term": trading()}}, "long-term")
        for t in ({**TRACK, "bot": "day-trader"}, {**TRACK, "version": "core@v2"}, {**TRACK, "started": False}):
            self.assertFalse(R.clock(pol, [t], "long-term")["running"], t)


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
        self.write("state/strategy_config.json", CASH)
        (self.root / "state" / "golive").mkdir()
        self.write("state/golive/status.json", {"tracks": [{"bot": "long-term", "started": False, "days_needed": 63}]})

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

    def test_the_period_under_the_current_policy_starts_from_the_record_on_the_policy_day(self):
        r = R.build(self.root, today="2026-12-04")
        lt, dt = r["long_term"], r["day_trader"]
        self.assertEqual((lt["under_current_policy"]["from"], lt["under_current_policy"]["to"]), ("2026-12-02", "2026-12-04"))
        self.assertAlmostEqual(lt["under_current_policy"]["return"], 98000 / 100500 - 1)
        self.assertAlmostEqual(lt["under_current_policy"]["benchmark_return"], 0.0)
        self.assertAlmostEqual(lt["under_current_policy_with_payouts"]["return"], 101000 / 100500 - 1)
        self.assertAlmostEqual(dt["under_current_policy"]["return"], 100400 / 99900 - 1)
        self.assertNotIn("this_quarter", lt)

    def test_in_cash_the_report_says_so_and_the_clock_does_not_run(self):
        r = R.build(self.root, today="2026-12-04")
        self.assertEqual(r["quarter"], {"running": False, "days_needed": 63, "rule": R.CLOCK_RULE, "line": r["quarter"]["line"]})
        for key in ("long_term", "day_trader"):
            self.assertEqual((r[key]["policy"]["in_cash"], r[key]["policy"]["since"]), (True, "2026-12-02"), key)
            self.assertFalse(r[key]["clock"]["running"], key)

    def test_a_validated_strategy_starts_the_clock_for_its_own_account_only(self):
        self.write("state/strategy_config.json", {"bots": {**CASH["bots"], "long-term": trading(since="2026-11-30T09:00:00Z")}})
        self.write("state/golive/status.json", {"tracks": [TRACK]})
        r = R.build(self.root, today="2026-12-04")
        self.assertEqual((r["long_term"]["clock"]["running"], r["long_term"]["clock"]["start"], r["long_term"]["clock"]["day"]),
                         (True, "2026-12-01", 4))
        self.assertFalse(r["day_trader"]["clock"]["running"])
        self.assertTrue(r["quarter"]["running"])
        self.assertEqual(r["long_term"]["under_current_policy"]["from"], "2026-11-30")

    def test_without_the_strategy_settings_the_policy_is_unknown_and_a_problem(self):
        (self.root / "state" / "strategy_config.json").unlink()
        r = R.build(self.root, today="2026-12-04")
        self.assertEqual((r["long_term"]["policy"]["state"], r["long_term"]["clock"]["running"]), ("unknown", False))
        self.assertIsNone(r["long_term"]["under_current_policy"]["return"])
        self.assertTrue(any("strategy_config.json" in p for p in r["problems"]), r["problems"])

    def test_settings_with_no_usable_entry_for_one_account_are_a_named_problem(self):
        self.write("state/strategy_config.json", {"bots": {"long-term": CASH["bots"]["long-term"]}})
        r = R.build(self.root, today="2026-12-04")
        self.assertEqual((r["long_term"]["policy"]["state"], r["day_trader"]["policy"]["state"]), ("cash", "unknown"))
        named = [p for p in r["problems"] if "no usable entry" in p]
        self.assertEqual(len(named), 1, r["problems"])
        self.assertIn("day-trader", named[0])

    def test_each_account_is_measured_from_its_own_policy_day(self):
        later = dict(CASH["bots"]["day-trader"], since="2026-12-03T21:10:00Z")
        self.write("state/strategy_config.json", {"bots": {"long-term": CASH["bots"]["long-term"], "day-trader": later}})
        r = R.build(self.root, today="2026-12-04")
        self.assertEqual(r["long_term"]["under_current_policy"]["from"], "2026-12-02")
        self.assertEqual(r["day_trader"]["under_current_policy"]["from"], "2026-12-03")
        self.assertAlmostEqual(r["day_trader"]["under_current_policy"]["return"], 100400 / 100100 - 1)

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

    def test_the_note_says_plainly_when_an_account_is_in_cash(self):
        note = R.note(R.build(self.root, today="2026-12-04"))
        self.assertIn("Both accounts are in cash by policy", note)
        self.assertEqual(note.count("in cash by policy since 2 Dec 2026"), 2)       # once under each account
        self.assertIn("The real-money quarter hasn't started", note)
        self.assertIn("Since the cash policy began", note)
        self.assertNotIn("This quarter", note)
        self.assertNotIn("Day 4 of", note)

    def test_the_note_counts_the_days_once_a_validated_strategy_trades(self):
        self.write("state/strategy_config.json", {"bots": {**CASH["bots"], "long-term": trading(since="2026-11-30T09:00:00Z")}})
        self.write("state/golive/status.json", {"tracks": [TRACK]})
        note = R.note(R.build(self.root, today="2026-12-04"))
        self.assertIn("The real-money quarter is running for core@v1 on the long-term account: day 4 of 63, from 1 Dec 2026 to 3 Mar 2027.", note)
        self.assertIn("day 4 of 63 of the real-money quarter", note)
        self.assertNotIn("hasn't started", note)
        self.assertIn("core@v1", note)
        self.assertNotIn("Both accounts are in cash", note)
        self.assertEqual(note.count("in cash by policy since 2 Dec 2026"), 1)       # the day trader still is

    def test_the_note_marks_an_experiment_as_not_counting(self):
        self.write("state/strategy_config.json", {"bots": {**CASH["bots"], "long-term": trading(since="2026-11-30", validated=False)}})
        note = R.note(R.build(self.root, today="2026-12-04"))
        self.assertIn("experiment", note)
        self.assertIn("The real-money quarter hasn't started", note)
        self.assertIn("these days do not count towards the real-money quarter", note)
        self.assertNotIn("Both accounts are in cash", note)                         # only the day trader is

    def test_the_note_gives_both_long_term_readings_when_payouts_are_owed(self):
        note = R.note(R.build(self.root, today="2026-12-04"))
        self.assertIn("2.0 pts behind the benchmark", note)                          # raw: -2.0% against 0.0%
        self.assertIn("1.0 pts ahead", note)                                         # with the 3,000 owed: +1.0%
        self.assertLess(note.index("1.0 pts ahead"), note.index("2.0 pts behind"))    # the fair figure comes first

    def test_the_note_writes_money_and_dates_plainly(self):
        note = R.note(R.build(self.root, today="2026-12-04"))
        self.assertIn("-$100", note)                                                 # the two trades: +200 and -300
        self.assertNotIn("$-", note)
        self.assertIn("30 Nov 2026 to 4 Dec 2026", note)                             # each table says the days it covers

    def test_a_report_made_today_from_old_records_carries_the_records_date(self):
        note = R.note(R.build(self.root, today="2026-12-18"))
        self.assertIn("updated: 2026-12-04", note)

    def test_one_day_is_not_written_as_one_days(self):
        self.assertTrue(R._span({"from": "2026-12-04", "to": "2026-12-07", "days": 1}).endswith("(1 day)"))
        self.assertTrue(R._span({"from": "2026-12-04", "to": "2026-12-08", "days": 2}).endswith("(2 days)"))
        one = {"return": 0.01, "excess_return": 0.002, "benchmark_return": 0.008, "days": 1, "too_early": True}
        self.assertNotIn("1 days", R._reading(one, "since it started"))
        self.assertIn("over 1 day.", R._reading(one, "since it started"))
        self.assertNotIn("1 days", R._reading(dict(one, excess_return=None), "since it started"))

    def test_write_puts_the_two_files_in_the_folder_and_nothing_else(self):
        before = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()}
        R.write(R.build(self.root, today="2026-12-04"), self.root)
        after = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(after - before, {"state/paper_report.json", "23 - Paper Performance.md"})
        self.assertEqual(json.loads((self.root / "state" / "paper_report.json").read_text())["as_of"], "2026-12-04")


if __name__ == "__main__":
    unittest.main()
