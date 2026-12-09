"""The home page's status file (tools/status_feed.py -> state/status.json).

One rule runs through every test: the file never says more than it could read. A stop file that cannot be read is
"unknown", never "clear"; a missing record is named; a missing report is said plainly.
"""
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from bot import data
from tools import status_feed

NOW = datetime(2026, 12, 8, 17, 0, tzinfo=timezone.utc)            # a Tuesday
LIVE = ["SPY", "EFA", "IEF", "TLT", "VNQ", "GLD", "DBC", "^IRX"]
DAMAGED = ['{"halted": tr', "", "   ", "[]", "null", '"on"', "0"]
STOP_FILES = {"day_trader_halt": "state/halt.json", "risk_officer_stop": "state/fb46/kill.json",
              "owner_off_switch": "state/off_switch.json"}
NOTE = "---\nmode: alpaca-paper\ndata_max_age_days: 4\nlive_trading_confirmed: false\n---\n# Risk limits\n"


def weekdays(first: str, last: str) -> list:
    d, e, out = date.fromisoformat(first), date.fromisoformat(last), []
    while d <= e:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


class Repo(unittest.TestCase):
    """A stand-in repository in which everything is in order on 8 Dec 2026."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "state" / "fb46").mkdir(parents=True)
        (self.root / "data").mkdir()
        (self.root / "02 - Risk Limits.md").write_text(NOTE)
        self.prices({s: "2026-12-08" for s in LIVE})
        days = weekdays("2026-11-23", "2026-12-08")
        days.remove("2026-11-26")                                   # Thanksgiving: the market was closed
        self.put("state/runs.json", {"runs": [{"date": d, "status": "NO CHANGE", "equity": 1.0} for d in days]})
        self.put("state/daytrade_live.json", {"days": [{"date": d, "equity": 1.0} for d in days[:-1]],
                                              "last_morning": "2026-12-08", "last_close": "2026-12-07"})
        cash = lambda since: {"state": "cash", "in_cash": True, "mode": "cash", "since": since, "active": [], "shadow": ["core@v1"]}
        stopped = {"running": False, "why": "the account is in cash by policy", "start": None, "day": 0, "of": 60, "last_day": None}
        self.put("state/paper_report.json", {
            "as_of": "2026-12-08", "quarter": {"running": False, "days_needed": 60, "rule": "..."},
            "long_term": {"benchmark": {"name": "S&P 500 buy-and-hold"}, "policy": cash("2026-12-04"), "clock": stopped,
                          "under_current_policy": {"return": -0.046, "benchmark_return": -0.017, "excess_return": -0.029,
                                                   "too_early": True},
                          "under_current_policy_with_payouts": {"return": 0.014, "benchmark_return": -0.017,
                                                                "excess_return": 0.031, "too_early": True}},
            "day_trader": {"benchmark": {"name": "Half S&P 500, half Nasdaq, bought and held"}, "policy": cash("2026-12-04"),
                           "clock": stopped,
                           "under_current_policy": {"return": 0.008, "benchmark_return": -0.022, "excess_return": 0.030,
                                                    "too_early": True}}})

    def put(self, rel: str, value) -> Path:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(value if isinstance(value, str) else json.dumps(value))
        return p

    def prices(self, last_by_symbol: dict):
        hist = {}
        for sym, last in last_by_symbol.items():
            if last:
                hist[sym] = {d: (100.0, 100.0, 100.0) for d in weekdays("2026-10-01", last)}
        data.save_history(hist, self.root / "data" / "history.csv")

    def status(self, now=NOW) -> dict:
        return status_feed.build(self.root, now)


class WhenEverythingIsInOrder(Repo):
    def test_the_page_is_told_ok_and_given_nothing_to_look_at(self):
        s = self.status()
        self.assertEqual((s["overall"], s["lines"], s["missing"]), ("ok", [], []))

    def test_it_says_when_it_was_made_in_utc(self):
        s = self.status()
        self.assertEqual((s["made_at"], s["day"]), ("2026-12-08T17:00:00Z", "2026-12-08"))

    def test_write_puts_the_file_where_the_page_reads_it(self):
        s = self.status()
        path = status_feed.write(s, self.root)
        self.assertEqual(path, self.root / "state" / "status.json")
        self.assertEqual(json.loads(path.read_text()), s)


class TheThreeStops(Repo):
    def test_no_stop_file_reads_clear_for_all_three(self):
        stops = self.status()["stops"]
        self.assertEqual({k: v["state"] for k, v in stops.items()}, {k: "clear" for k in STOP_FILES})
        self.assertEqual({k: v["file"] for k, v in stops.items()}, STOP_FILES)

    def test_a_tripped_halt_file_reads_on_with_its_reason_and_time(self):
        self.put("state/halt.json", {"halted": True, "reason": "daily loss limit", "at": "2026-12-08T15:01:00+00:00"})
        s = self.status()
        halt = s["stops"]["day_trader_halt"]
        self.assertEqual((halt["state"], halt["reason"], halt["since"]),
                         ("on", "daily loss limit", "2026-12-08T15:01:00+00:00"))
        self.assertEqual(s["overall"], "attention")
        self.assertIn("daily loss limit", s["lines"][0])

    def test_a_halt_record_that_says_not_halted_reads_clear(self):
        self.put("state/halt.json", {"halted": False})
        self.assertEqual(self.status()["stops"]["day_trader_halt"]["state"], "clear")

    def test_the_risk_officers_stop_reads_on_when_tripped(self):
        self.put("state/fb46/kill.json", {"tripped": True, "reason": "drawdown", "at": "2026-12-08 14:00 UTC"})
        stop = self.status()["stops"]["risk_officer_stop"]
        self.assertEqual((stop["state"], stop["reason"], stop["since"]), ("on", "drawdown", "2026-12-08 14:00 UTC"))

    def test_the_off_switch_is_on_unless_its_record_says_off_false(self):
        for record, want in (({"off": True, "since": "2026-12-08 09:00 UTC", "reason": "holiday"}, "on"),
                             ({}, "on"), ({"off": False, "since": "2026-12-08 10:00 UTC"}, "clear")):
            self.put("state/off_switch.json", record)
            self.assertEqual(self.status()["stops"]["owner_off_switch"]["state"], want, record)

    def test_a_stop_file_that_cannot_be_read_is_unknown_never_clear(self):
        for key, rel in STOP_FILES.items():
            for text in DAMAGED:
                p = self.put(rel, text)
                s = self.status()
                self.assertEqual(s["stops"][key]["state"], "unknown", (rel, text))
                self.assertEqual(s["overall"], "attention", (rel, text))
                self.assertTrue(any("UNKNOWN" in line and rel in line for line in s["lines"]), (rel, text, s["lines"]))
                p.unlink()

    def test_a_folder_where_a_stop_file_should_be_is_unknown(self):
        (self.root / "state" / "halt.json").mkdir()
        self.assertEqual(self.status()["stops"]["day_trader_halt"]["state"], "unknown")

    def test_reading_never_changes_a_stop_file(self):
        p = self.put("state/halt.json", '{"halted": tr')
        self.status()
        self.assertEqual(p.read_text(), '{"halted": tr')


class TheTradingMode(Repo):
    def test_paper_mode_is_reported_as_paper(self):
        mode = self.status()["mode"]
        self.assertEqual((mode["state"], mode["mode"], mode["live_trading_confirmed"]), ("paper", "alpaca-paper", False))

    def test_a_live_mode_or_a_confirmed_flag_is_the_first_line(self):
        for note in (NOTE.replace("alpaca-paper", "alpaca-live"),
                     NOTE.replace("live_trading_confirmed: false", "live_trading_confirmed: true")):
            (self.root / "02 - Risk Limits.md").write_text(note)
            self.put("state/halt.json", {"halted": True, "reason": "x", "at": "y"})
            s = self.status()
            self.assertEqual((s["mode"]["state"], s["overall"]), ("not_paper", "attention"))
            self.assertTrue(s["lines"][0].startswith("NOT PAPER"), s["lines"])

    def test_without_the_risk_limits_note_the_mode_is_unknown(self):
        (self.root / "02 - Risk Limits.md").unlink()
        s = self.status()
        self.assertEqual((s["mode"]["state"], s["overall"]), ("unknown", "attention"))
        self.assertIn("02 - Risk Limits.md", s["missing"])


class ThePrices(Repo):
    def test_every_series_the_live_signal_uses_is_listed_with_its_last_day(self):
        d = self.status()["data"]
        self.assertEqual(d["state"], "ok")
        self.assertEqual(sorted(d["series"]), sorted(LIVE))
        self.assertEqual(d["series"]["DBC"], {"last": "2026-12-08", "age_days": 0, "stale": False})
        self.assertEqual((d["through"], d["max_age_days"]), ("2026-12-08", 4))

    def test_a_series_older_than_the_limit_is_named_with_its_last_day(self):
        self.prices({**{s: "2026-12-08" for s in LIVE}, "DBC": "2026-12-01"})
        s = self.status()
        self.assertEqual(s["data"]["state"], "problems")
        self.assertEqual(s["data"]["series"]["DBC"], {"last": "2026-12-01", "age_days": 7, "stale": True})
        self.assertEqual(s["data"]["through"], "2026-12-01")
        self.assertTrue(any("DBC" in line and "2026-12-01" in line for line in s["lines"]), s["lines"])

    def test_a_series_exactly_at_the_limit_is_not_stale(self):
        self.prices({**{s: "2026-12-08" for s in LIVE}, "GLD": "2026-12-04"})
        s = self.status()
        self.assertEqual((s["data"]["state"], s["data"]["series"]["GLD"]["stale"]), ("ok", False))

    def test_a_series_with_no_rows_is_named(self):
        self.prices({**{s: "2026-12-08" for s in LIVE}, "TLT": None})
        s = self.status()
        self.assertEqual(s["data"]["state"], "problems")
        self.assertEqual(s["data"]["series"]["TLT"], {"last": None, "age_days": None, "stale": True})
        self.assertTrue(any("TLT" in line and "no prices" in line for line in s["lines"]), s["lines"])

    def test_the_bots_own_check_is_passed_on_word_for_word(self):
        later = datetime(2027, 1, 4, 17, 0, tzinfo=timezone.utc)        # a day that is not today
        hist = data.load_history(self.root / "data" / "history.csv")
        want = data.sanity_check(hist, 4, later.date())
        self.assertTrue(want)
        self.assertEqual(self.status(later)["data"]["bot_check"], want)

    def test_the_limit_comes_from_the_risk_limits_note(self):
        (self.root / "02 - Risk Limits.md").write_text(NOTE.replace("data_max_age_days: 4", "data_max_age_days: 2"))
        self.prices({**{s: "2026-12-08" for s in LIVE}, "GLD": "2026-12-04"})
        d = self.status()["data"]
        self.assertEqual((d["max_age_days"], d["series"]["GLD"]["stale"], d["state"]), (2, True, "problems"))

    def test_without_the_price_file_the_data_is_unknown(self):
        (self.root / "data" / "history.csv").unlink()
        s = self.status()
        self.assertEqual((s["data"]["state"], s["overall"]), ("unknown", "attention"))
        self.assertIn("data/history.csv", s["missing"])


class TheDailyRecords(Repo):
    def test_both_accounts_have_every_recent_trading_day(self):
        r = self.status()["records"]
        self.assertEqual((r["long_term"]["state"], r["long_term"]["last"], r["long_term"]["last_status"]),
                         ("ok", "2026-12-08", "NO CHANGE"))
        self.assertEqual((r["day_trader"]["state"], r["day_trader"]["last"]), ("ok", "2026-12-07"))
        self.assertEqual(r["long_term"]["checked_days"],
                         ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07"])

    def test_a_trading_day_without_a_record_is_named(self):
        runs = json.loads((self.root / "state" / "runs.json").read_text())
        runs["runs"] = [r for r in runs["runs"] if r["date"] != "2026-12-02"]
        self.put("state/runs.json", runs)
        s = self.status()
        self.assertEqual((s["records"]["long_term"]["state"], s["records"]["long_term"]["missing_days"]),
                         ("missing_days", ["2026-12-02"]))
        self.assertEqual(s["records"]["day_trader"]["state"], "ok")
        self.assertTrue(any("2026-12-02" in line and "ong-term" in line for line in s["lines"]), s["lines"])

    def test_todays_record_is_not_demanded_before_the_day_is_over(self):
        self.assertNotIn("2026-12-08", self.status()["records"]["day_trader"]["checked_days"])
        self.assertEqual(self.status()["records"]["day_trader"]["missing_days"], [])

    def test_weekends_and_market_holidays_are_not_missing_days(self):
        s = self.status(datetime(2026, 12, 1, 17, 0, tzinfo=timezone.utc))
        self.assertEqual(s["records"]["long_term"]["checked_days"],
                         ["2026-11-23", "2026-11-24", "2026-11-25", "2026-11-27", "2026-11-30"])
        self.assertEqual(s["records"]["long_term"]["missing_days"], [])

    def test_days_before_an_accounts_first_record_are_not_missing(self):
        self.put("state/daytrade_live.json", {"days": [{"date": "2026-12-04"}, {"date": "2026-12-07"}]})
        r = self.status()["records"]["day_trader"]
        self.assertEqual((r["state"], r["checked_days"]), ("ok", ["2026-12-04", "2026-12-07"]))

    def test_a_run_file_that_cannot_be_read_is_unknown(self):
        for rel, key in (("state/runs.json", "long_term"), ("state/daytrade_live.json", "day_trader")):
            good = (self.root / rel).read_text()
            for text in ('{"runs": [', "[]", ""):
                self.put(rel, text)
                s = self.status()
                self.assertEqual((s["records"][key]["state"], s["overall"]), ("unknown", "attention"), (rel, text))
                self.assertIn(rel, s["missing"])
            self.put(rel, good)

    def test_an_account_with_no_record_at_all_is_unknown(self):
        self.put("state/runs.json", {"runs": []})
        self.assertEqual(self.status()["records"]["long_term"]["state"], "unknown")


class TheScoreboardHeadline(Repo):
    def test_the_numbers_come_from_the_paper_report_unchanged(self):
        sb = self.status()["scoreboard"]
        self.assertEqual((sb["state"], sb["as_of"], sb["quarter_running"], sb["quarter_days"]), ("ok", "2026-12-08", False, 60))
        self.assertNotIn("review_on", sb)
        cash = {"policy": "cash", "in_cash": True, "policy_since": "2026-12-04", "quarter_day": None,
                "headline": "In cash by policy since 2026-12-04: the evidence quarter is not running."}
        self.assertEqual(sb["long_term"], {"benchmark": "S&P 500 buy-and-hold", "period": "since the cash policy began",
                                           "return": -0.046, "benchmark_return": -0.017, "excess_return": -0.029,
                                           "excess_return_with_payouts": 0.031, "too_early": True, **cash})
        self.assertEqual(sb["day_trader"], {"benchmark": "Half S&P 500, half Nasdaq, bought and held",
                                            "period": "since the cash policy began", "return": 0.008,
                                            "benchmark_return": -0.022, "excess_return": 0.030, "too_early": True, **cash})
        self.assertEqual(self.status()["lines"], [l for l in self.status()["lines"] if "cash" not in l])  # cash is policy, not a fault

    def test_a_validated_strategy_shows_its_quarter_day(self):
        report = json.loads((self.root / "state" / "paper_report.json").read_text())
        report["quarter"]["running"] = True
        report["long_term"]["policy"] = {"state": "validated", "in_cash": False, "mode": "paper", "since": "2026-11-30",
                                         "active": ["core@v1"], "shadow": []}
        report["long_term"]["clock"] = {"running": True, "why": None, "start": "2026-12-01", "day": 6, "of": 60, "last_day": "2027-02-26"}
        self.put("state/paper_report.json", report)
        row = self.status()["scoreboard"]["long_term"]
        self.assertEqual((row["policy"], row["in_cash"], row["quarter_day"], row["period"]), ("validated", False, 6, "under the current strategy"))
        self.assertEqual(row["headline"], "Trading core@v1 on paper: day 6 of 60 of its evidence quarter.")
        self.assertTrue(self.status()["scoreboard"]["quarter_running"])

    def test_a_policy_the_report_could_not_read_needs_a_look(self):
        report = json.loads((self.root / "state" / "paper_report.json").read_text())
        report["day_trader"]["policy"] = {"state": "unknown", "in_cash": None, "mode": None, "since": None, "active": [], "shadow": []}
        self.put("state/paper_report.json", report)
        s = self.status()
        self.assertEqual(s["scoreboard"]["day_trader"]["policy"], "unknown")
        self.assertTrue(any(l.startswith("Day trader: what it is set to trade is UNKNOWN") for l in s["lines"]), s["lines"])
        self.assertEqual(s["overall"], "attention")

    def test_an_old_style_report_is_unknown_not_read_as_cash(self):
        report = json.loads((self.root / "state" / "paper_report.json").read_text())
        for key in ("long_term", "day_trader"):
            report[key].pop("policy")
        self.put("state/paper_report.json", report)
        row = self.status()["scoreboard"]["long_term"]
        self.assertEqual((row["policy"], row["in_cash"]), ("unknown", None))

    def test_without_the_paper_report_the_score_is_missing_not_invented(self):
        (self.root / "state" / "paper_report.json").unlink()
        s = self.status()
        self.assertEqual(s["scoreboard"], {"state": "missing", "file": "state/paper_report.json"})
        self.assertEqual(s["overall"], "attention")
        self.assertIn("state/paper_report.json", s["missing"])

    def test_a_report_older_than_the_latest_record_is_said_to_be_old(self):
        report = json.loads((self.root / "state" / "paper_report.json").read_text())
        report["as_of"] = "2026-12-03"
        self.put("state/paper_report.json", report)
        s = self.status()
        self.assertEqual(s["scoreboard"]["state"], "old")
        self.assertTrue(any("2026-12-03" in line for line in s["lines"]), s["lines"])


class TheRealRepository(unittest.TestCase):
    def test_it_builds_from_the_files_in_this_repository(self):
        s = status_feed.build(status_feed.ROOT, NOW)
        self.assertIn(s["overall"], ("ok", "attention"))
        self.assertEqual(set(s), {"made_at", "day", "overall", "lines", "stops", "mode", "data", "records",
                                  "scoreboard", "missing"})
        self.assertEqual(s["mode"]["state"], "paper")
        json.dumps(s)


if __name__ == "__main__":
    unittest.main()
