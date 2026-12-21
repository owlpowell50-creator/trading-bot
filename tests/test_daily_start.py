"""tools/daily_start.py and daily.yml: many start times, one trading run a day."""
import json
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tools import daily_start as D

WF = (D.ROOT / ".github/workflows/daily.yml").read_text()
UTC = timezone.utc


def utc(s):
    return datetime.fromisoformat(s).replace(tzinfo=UTC)


class Api:
    """The account as the broker shows it: orders sent so far."""
    def __init__(self, orders=(), error=None):
        self.orders, self.error, self.asked = list(orders), error, []

    def get(self, host, path, params=None):
        self.asked.append((path, params))
        if self.error:
            raise RuntimeError(self.error)
        after = datetime.fromisoformat(params["after"])
        return [o for o in self.orders if o["at"] >= after]


class Clock(unittest.TestCase):
    def go(self, s):
        """The New York minute at which a start arriving at `s` goes ahead, or None."""
        wait, why = D.plan(utc(s))
        return None if why else (utc(s) + timedelta(seconds=wait)).astimezone(D.NY).strftime("%H:%M")

    def test_winter_and_summer_both_trade_at_1545_new_york(self):
        self.assertEqual(self.go("2026-12-22T16:00"), "15:45")
        self.assertEqual(self.go("2027-07-13T15:00"), "15:45")

    def test_half_day_moves_to_15_minutes_before_the_early_close(self):
        self.assertEqual(self.go("2026-12-24T14:00"), "12:45")
        self.assertIsNone(self.go("2026-12-24T18:00"))

    def test_no_run_on_a_holiday_or_a_weekend(self):
        for day in ("2026-12-25", "2027-01-01", "2026-12-26"):
            self.assertIsNone(self.go(day + "T16:00"), day)

    def test_too_early_and_too_late_starts_stop(self):
        self.assertIsNone(self.go("2026-12-22T14:00"))
        self.assertIsNone(self.go("2026-12-22T20:51"))
        self.assertEqual(self.go("2026-12-22T20:49"), "15:49")

    def test_the_wait_fits_in_a_github_job(self):
        limit = int(re.search(r"  wait:.*?timeout-minutes: (\d+)", WF, re.S).group(1))
        self.assertLess(D.MAX_WAIT + 5, limit)
        self.assertLessEqual(limit, 360)

    def test_any_single_delay_seen_in_december_still_leaves_two_starts_in_time(self):
        minute, a, b = map(int, re.search(r'cron: "(\d+) (\d+)-(\d+) \* \* 1-5"', WF).groups())
        for day in ("2026-12-22", "2026-12-24", "2027-07-13"):
            for late in range(0, 14 * 60 + 1, 10):
                ok = sum(1 for h in range(a, b + 1)
                         if not D.plan(utc(f"{day}T{h:02d}:{minute:02d}") + timedelta(minutes=late))[1])
                self.assertGreaterEqual(ok, 2, f"{day}, {late} minutes late")


class OnlyOnce(unittest.TestCase):
    NOW = utc("2026-12-22T20:46")

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.root = Path(self.t.name)
        (self.root / "state/reality").mkdir(parents=True)
        self.addCleanup(self.t.cleanup)

    def record(self, day):
        (self.root / "state/last_run.json").write_text(json.dumps({"date": day}))

    def start(self, api, saves=True, manual=False, now=None):
        """One start reaching the bot: returns True if it traded."""
        if D.gate(now or self.NOW, manual, api, self.root):
            return False
        api.orders.append({"at": now or self.NOW})
        if saves:
            self.record("2026-12-22")
        return True

    def test_eighteen_starts_trade_once(self):
        self.record("2026-12-21")
        api = Api()
        self.assertEqual(sum(self.start(api) for _ in range(18)), 1)
        self.assertEqual(len(api.orders), 1)

    def test_still_once_when_the_first_runs_record_was_lost(self):
        self.record("2026-12-21")
        api = Api()
        self.assertEqual(sum(self.start(api, saves=False) for _ in range(5)), 1)

    def test_a_manual_start_after_todays_orders_does_not_trade_either(self):
        api = Api()
        self.assertTrue(self.start(api, saves=False))
        self.assertFalse(self.start(api, manual=True))

    def test_yesterdays_orders_do_not_block_today(self):
        self.assertTrue(self.start(Api([{"at": utc("2026-12-21T20:46")}])))

    def test_unreadable_orders_stop_the_run_but_refused_keys_reach_the_alert(self):
        with self.assertRaises(RuntimeError):
            D.gate(self.NOW, False, Api(error="GET /v2/orders: HTTP 500 x"), self.root)
        self.assertIsNone(D.gate(self.NOW, False, Api(error="GET /v2/orders: HTTP 401 x"), self.root))

    def test_the_client_can_only_read(self):
        from bot.reality import brokers as BR
        seen = []
        api = BR.ReadOnlyAlpaca("long-term", http=lambda m, u: seen.append((m, u)) or [])
        self.assertIsNone(D.gate(self.NOW, False, api, self.root))
        self.assertEqual([m for m, _ in seen], ["GET"])


class Workflow(unittest.TestCase):
    def test_the_trading_job_reads_the_newest_state_and_runs_alone(self):
        run = WF[WF.index("\n  run:"):]
        self.assertRegex(run, r"checkout@v5\n\s+with:\n\s+ref: main")
        self.assertRegex(run, r"group: trading-bot\s")
        self.assertLess(run.index("daily_start.py gate"), run.index("python run.py daily"))
        for name in ("Self-tests", "Daily run", "Save notes"):
            self.assertRegex(run, rf"- name: {name}[^\n]*\n(?:\s+(?:id|#)[^\n]*\n)*\s+if: steps\.gate\.outputs\.skip != '1'")


if __name__ == "__main__":
    unittest.main()
