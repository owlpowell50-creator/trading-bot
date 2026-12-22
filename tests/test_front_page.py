"""tools/front_page.py: the front page says what the records say, and an old page says that it is old."""
import json
import re
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tools import front_page as F
from tools.golive import dashboard as GD

ROOT = Path(F.__file__).resolve().parent.parent
NIGHT = datetime(2026, 12, 22, 23, 47, tzinfo=timezone.utc)          # Tuesday 18:47 New York
NOON = datetime(2026, 12, 22, 17, 0, tzinfo=timezone.utc)            # Tuesday 12:00 New York
PAGE = "---\ntype: dashboard\nupdated: {}\n---\n\n# 00 - Bot Dashboard\n\n> [!info] Bot is ACTIVE\n"


class FrontPage(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.put("state/day_report.json", {"date": "2026-12-22", "short": ["**Did it run?** Yes, all three bots ran."],
                                           "accounts": {"long-term": {"equity": 91900.0}, "day-trader": {"equity": 98281.0}}})
        self.put("state/estimates.json", {"real": {"long-term": [["2026-12-21", 91628.0]], "themes": [["2026-12-21", 108239.0]]}})
        self.put("state/distributions.json", {"updated": "2026-12-08", "entries": [{"symbol": "PDBC", "ex_date": "2026-12-03", "amount": 5746.87}]})
        self.put("state/golive/status.json", {"tracks": [{"bot": "long-term", "started": False, "days_needed": 63}]})
        (self.root / "00 - Bot Dashboard.md").write_text(PAGE.format("2026-12-08"))
        (self.root / "10 - Live Paper Account.md").write_text(PAGE.format("2026-12-22"))

    def put(self, rel, obj):
        p = self.root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(obj))

    def test_it_opens_with_the_report_and_counts_the_payouts(self):
        t = F.note(self.root, NIGHT)
        self.assertLess(t.index("Did it run?"), t.index("The three paper accounts"))
        self.assertIn("| Long-term bot | **$97,647** | **-2.4%** | 22 Dec 2026 |", t)      # the newest value, with 5,747 counted
        self.assertIn("the broker shows $91,900, or -8.1%", t)
        self.assertIn("| Theme baskets | **$108,239** | **+8.2%** | 21 Dec 2026 |", t)
        self.assertIn("The real-money quarter hasn't started", t)
        self.assertIsNone(re.search(r"PA[0-9A-Z]{8,}", t))

    def test_a_missing_report_is_said(self):
        self.put("state/day_report.json", {"date": "2026-12-21", "short": ["x"]})
        self.assertIn("There is no report for 22 Dec 2026", F.note(self.root, NIGHT))
        self.assertNotIn("There is no report for", F.note(self.root, NOON))                # today is not over

    def test_an_old_page_gets_one_warning_and_loses_it_when_it_is_written_again(self):
        self.assertEqual(F.mark_pages(self.root, NIGHT), ["00 - Bot Dashboard.md"])
        p = self.root / "00 - Bot Dashboard.md"
        t = p.read_text()
        self.assertIn("# 00 - Bot Dashboard\n\n" + F.MARK + "\n> [!warning] Out of date. Last written 8 Dec 2026", t)
        self.assertIn("> [!info] Bot is ACTIVE", t)
        self.assertEqual(F.mark_pages(self.root, NIGHT), [])                               # twice changes nothing
        p.write_text(t.replace("updated: 2026-12-08", "updated: 2026-12-22"))
        F.mark_pages(self.root, NIGHT)
        self.assertEqual(p.read_text(), PAGE.format("2026-12-22"))

    def test_weekends_and_holidays_make_nothing_old(self):
        self.assertEqual(F.last_market_day(datetime(2026, 12, 28, 15, 0, tzinfo=timezone.utc)), "2026-12-24")   # Monday after Christmas
        self.assertEqual(F.last_market_day(NIGHT), "2026-12-22")
        self.assertEqual(F.last_market_day(NOON), "2026-12-21")

    def test_other_jobs_pages_are_left_alone_in_market_hours(self):
        before = (self.root / "00 - Bot Dashboard.md").read_text()
        F.main([], NOON, self.root)
        self.assertEqual((self.root / "00 - Bot Dashboard.md").read_text(), before)
        F.main([], NIGHT, self.root)
        self.assertNotEqual((self.root / "00 - Bot Dashboard.md").read_text(), before)

    def test_nothing_new_is_not_written_again(self):
        F.main([], NIGHT, self.root)
        p = self.root / F.NAME
        first = p.read_text()
        F.main([], NIGHT.replace(minute=59), self.root)
        self.assertEqual(p.read_text(), first)

    def test_it_cannot_trade(self):
        src = Path(F.__file__).read_text()
        self.assertIsNone(re.search(r"urllib|requests|Alpaca\(|APCA_|subprocess", src))


class OneQuarter(unittest.TestCase):
    """On 21 Dec 2026 three pages showed three different quarters. Each page now prints the go-live check's line."""

    def test_the_line_names_no_date_before_the_clock_starts(self):
        t = GD.quarter_line({"tracks": [{"bot": "long-term", "started": False, "days_needed": 63}]})
        self.assertIn("hasn't started", t)
        self.assertIsNone(re.search(r"\b20\d\d\b", t))

    def test_the_line_gives_the_real_dates_once_it_runs(self):
        t = GD.quarter_line({"tracks": [{"bot": "long-term", "version": "core@v2", "started": True, "days_done": 5, "days_needed": 63,
                                         "start": "2027-01-04", "quarter_end": "2027-04-05"}]})
        self.assertIn("day 5 of 63, from 4 Jan 2027 to 5 Apr 2027", t)

    def test_no_page_calls_another_period_the_quarter(self):
        for f in ("19 - Scoreboard.md", "23 - Paper Performance.md", "Quant Firm/00 - Firm Dashboard.md", "Quant Firm/03 - Quarter Scorecard.md",
                  "Quant Firm/09 - Projections.md", "Go-Live/00 - Go-Live Check.md", F.NAME):
            t = (ROOT / f).read_text()
            self.assertIsNone(re.search(r"(?i)quarter (ends? )?\(?20\d\d-", t), f)
            self.assertIn("real-money quarter", t, f)


class TheGuide(unittest.TestCase):
    """The old guide told him to install a schedule on the Mac: the bots would have run twice."""

    def test_it_never_tells_him_to_start_a_bot_on_the_mac(self):
        t = (ROOT / "04 - How to Run It.md").read_text()
        for block in re.findall(r"```bash\n(.*?)```", t, re.S):
            self.assertIsNone(re.search(r"run\.py daily|start-trial|install_schedule\.sh", block), block)
        self.assertIn("Don't start the bots on your Mac", t)
        self.assertIsNone(re.search(r"mode: *`?(alpaca|ibkr)-live|live_trading_confirmed: true", t))

    def test_the_script_can_only_remove(self):
        t = (ROOT / "install_schedule.sh").read_text()
        self.assertNotIn("launchctl load", t)
        self.assertNotIn("<plist", t)


if __name__ == "__main__":
    unittest.main()
