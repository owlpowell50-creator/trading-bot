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


def crons(name):
    """Every start of a weekday's work, as (days before it, hour, minute) in UTC."""
    out = []
    for m, a, b, d in re.findall(r'cron: "(\d+) (\d+)-(\d+) \* \* (0-4|1-5)"', (D.ROOT / f".github/workflows/{name}.yml").read_text()):
        out += [(1 if d == "0-4" else 0, h, int(m)) for h in range(int(a), int(b) + 1)]
    return out


class Clock(unittest.TestCase):
    def go(self, s, slot="trade"):
        """The New York minute at which a start arriving at `s` goes ahead, or None."""
        wait, why = D.plan(utc(s), slot)
        return None if why else (utc(s) + timedelta(seconds=wait)).astimezone(D.NY).strftime("%H:%M")

    def test_winter_and_summer_both_trade_at_1030_new_york(self):
        self.assertEqual(self.go("2026-12-22T11:00"), "10:30")
        self.assertEqual(self.go("2027-07-13T10:00"), "10:30")

    def test_a_late_start_may_trade_but_never_in_the_last_hour(self):
        self.assertEqual(self.go("2026-12-22T18:10"), "13:10")
        self.assertEqual(self.go("2026-12-22T20:00"), "15:00")
        self.assertIsNone(self.go("2026-12-22T20:01"))
        self.assertEqual(self.go("2026-12-24T17:00"), "12:00")       # half day: the market shuts at 13:00
        self.assertIsNone(self.go("2026-12-24T17:01"))

    def test_research_comes_two_hours_before_trading_and_the_review_after_the_close(self):
        self.assertEqual(self.go("2026-12-22T10:00", "research"), "08:30")
        self.assertIsNone(self.go("2026-12-22T15:20", "research"))
        self.assertEqual(self.go("2026-12-22T18:00", "review"), "16:30")
        self.assertEqual(self.go("2026-12-24T16:00", "review"), "13:30")
        self.assertEqual(self.go("2026-12-23T02:00", "review"), "21:00")   # late is better than no report

    def test_the_day_traders_two_sessions_and_the_theme_baskets(self):
        self.assertEqual(self.go("2026-12-22T10:00", "morning"), "09:20")
        self.assertEqual(self.go("2026-12-22T15:30", "morning"), "10:30")
        self.assertIsNone(self.go("2026-12-22T15:31", "morning"))            # its window ends at 10:45
        self.assertEqual(self.go("2026-12-22T15:31", "close"), "14:15")
        self.assertEqual(self.go("2026-12-22T20:56", "close"), "15:56")      # an open trade must still be closed
        self.assertIsNone(self.go("2026-12-24T15:00", "close"))              # half day: the day trader sits it out
        self.assertEqual(self.go("2026-12-31T11:00", "themes"), "10:30")
        self.assertIsNone(self.go("2026-12-31T20:01", "themes"))

    def test_nothing_on_a_holiday_or_a_weekend(self):
        for day in ("2026-12-25", "2027-01-01", "2026-12-26"):
            for slot in D.RECORD:
                self.assertIsNone(self.go(day + "T14:00", slot), (day, slot))

    def test_a_start_that_comes_far_too_early_leaves_it_to_a_later_one(self):
        self.assertIsNone(self.go("2026-12-22T09:00"))

    def test_the_wait_fits_in_a_github_job(self):
        for name, waits in (("daily", 1), ("day_research", 1), ("day_report", 1), ("firm-themes", 1), ("daytrade", 2)):
            wf = (D.ROOT / f".github/workflows/{name}.yml").read_text()
            limits = [int(x) for x in re.findall(r"\n  wait[a-z-]*:[^\n]*\n.*?timeout-minutes: (\d+)", wf, re.S)]
            self.assertEqual(len(limits), waits, name)
            for limit in limits:
                self.assertLess(D.MAX_WAIT + 5, limit)
                self.assertLessEqual(limit, 360)

    def test_any_one_delay_seen_in_december_still_leaves_two_starts_in_time(self):
        for name, slot in (("daily", "trade"), ("day_research", "research"), ("day_report", "review"),
                           ("firm-themes", "themes"), ("daytrade", "morning"), ("daytrade", "close")):
            for day in ("2026-12-22", "2027-07-13") if slot == "close" else ("2026-12-22", "2026-12-24", "2027-07-13"):
                for late in range(0, 14 * 60 + 1, 10):
                    ok = sum(1 for back, h, m in crons(name)
                             if not D.plan(utc(f"{day}T{h:02d}:{m:02d}") - timedelta(days=back) + timedelta(minutes=late), slot)[1]
                             and (utc(f"{day}T{h:02d}:{m:02d}") - timedelta(days=back) + timedelta(minutes=late)).astimezone(D.NY).date().isoformat() == day)
                    self.assertGreaterEqual(ok, 2, f"{name} {day}, {late} minutes late")


class OnlyOnce(unittest.TestCase):
    NOW = utc("2026-12-22T15:31")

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

    def test_research_and_report_run_once_a_day_and_never_ask_the_broker(self):
        api = Api()
        for slot, now in (("research", utc("2026-12-22T13:31")), ("review", utc("2026-12-22T21:31"))):
            self.assertIsNone(D.gate(now, False, api, self.root, slot))
            (self.root / D.RECORD[slot]).write_text(json.dumps({"date": "2026-12-22"}))
            self.assertIn("already happened", D.gate(now, False, api, self.root, slot))
        self.assertEqual(api.asked, [])

    def test_the_themes_and_each_day_trading_session_run_once_a_day(self):
        (self.root / "state/firm").mkdir()
        for slot, now, done in (("themes", "2026-12-22T15:31", {"history": [{"date": "2026-12-21"}, {"date": "2026-12-22"}]}),
                                ("morning", "2026-12-22T14:21", {"last_morning": "2026-12-22"}),
                                ("close", "2026-12-22T19:16", {"last_close": "2026-12-22"})):
            f = self.root / D.RECORD[slot]
            f.unlink(missing_ok=True)
            self.assertIsNone(D.gate(utc(now), False, None, self.root, slot))
            f.write_text(json.dumps(done))
            self.assertIn("already happened", D.gate(utc(now), False, None, self.root, slot))
        f.write_text(json.dumps({"last_morning": "2026-12-22"}))      # the morning's mark does not stop the close
        self.assertIsNone(D.gate(utc("2026-12-22T19:16"), False, None, self.root, "close"))

    def test_the_client_can_only_read(self):
        from bot.reality import brokers as BR
        seen = []
        api = BR.ReadOnlyAlpaca("long-term", http=lambda m, u: seen.append((m, u)) or [])
        self.assertIsNone(D.gate(self.NOW, False, api, self.root))
        self.assertEqual([m for m, _ in seen], ["GET"])


class MissedDay(unittest.TestCase):
    """A market day without its trading check turns one run red; a normal day never does."""
    ENV = {"GITHUB_EVENT_NAME": "schedule", "GITHUB_REPOSITORY": "o/r", "GITHUB_WORKFLOW_REF": "o/r/.github/workflows/daily.yml@refs/heads/main"}

    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root = Path(t.name); (self.root / "state/firm").mkdir(parents=True)

    def missed(self, at, slot="trade"):
        now = utc(at)
        return D.missed(now, slot, D.plan(now, slot, self.root)[1], self.root)

    def test_red_only_when_the_window_is_over_and_there_is_no_record(self):
        for slot, late in (("trade", "2026-12-22T21:05"), ("themes", "2026-12-22T21:05"), ("morning", "2026-12-22T16:35"), ("close", "2026-12-22T22:00")):
            self.assertTrue(self.missed(late, slot), slot)
            f = self.root / D.RECORD[slot]
            f.write_text(json.dumps({"date": "2026-12-22", "history": [{"date": "2026-12-22"}], "last_morning": "2026-12-22", "last_close": "2026-12-22"}))
            self.assertFalse(self.missed(late, slot), slot)
            f.unlink()

    def test_a_run_that_is_still_working_is_not_called_a_miss(self):
        for slot, at in (("morning", "2026-12-22T15:50"), ("close", "2026-12-22T21:10"), ("trade", "2026-12-22T20:20")):
            self.assertIsNotNone(D.plan(utc(at), slot, self.root)[1])
            self.assertFalse(self.missed(at, slot), slot)

    def test_holidays_early_starts_research_half_days_and_the_off_switch_are_no_miss(self):
        self.assertFalse(D.missed(utc("2026-12-25T21:30"), "trade", D.plan(utc("2026-12-25T21:30"), "trade")[1]))
        self.assertFalse(self.missed("2026-12-22T08:00"))
        self.assertFalse(self.missed("2026-12-22T19:00", "research"))
        self.assertFalse(D.missed(utc("2026-12-24T17:30"), "morning", D.plan(utc("2026-12-24T17:30"), "morning")[1]))
        (self.root / "state/off_switch.json").write_text("{}")
        self.assertFalse(self.missed("2026-12-22T21:05"))

    def ask(self, *jobs, at="2026-12-22T21:00:00Z"):
        return lambda path: {"jobs": [{"name": n, "conclusion": c} for n, c in jobs]} if path.endswith("/jobs") else \
            {"workflow_runs": [{"id": 1, "run_started_at": at}]}

    def test_it_is_said_once_a_day(self):
        f = lambda ask, slot="trade": D.failed_today("2026-12-22", slot, self.ENV, ask)                # noqa: E731
        self.assertTrue(f(self.ask(("wait", "failure"))))
        self.assertTrue(f(self.ask(("wait", "success"), ("run", "failure"))))                           # a crash was red already
        self.assertFalse(f(self.ask(("wait", "failure"), at="2026-12-21T21:00:00Z")))
        self.assertFalse(f(self.ask(("wait-morning", "failure")), "close"))                             # the other session still counts
        self.assertFalse(D.failed_today("2026-12-22", "trade", {}))                                     # unknown: say it

    def test_exit_codes(self):
        import unittest.mock as M
        go = lambda now, env: D.main(["wait", "trade"], env, utc(now), lambda s: None)                 # noqa: E731
        with M.patch.object(D, "already_ran", return_value=False), M.patch.object(D, "failed_today", side_effect=[False, True]):
            self.assertEqual(go("2026-12-22T21:05", self.ENV), 1)
            self.assertEqual(go("2026-12-22T22:05", self.ENV), 0)
        with M.patch.object(D, "already_ran", return_value=True):
            self.assertEqual(go("2026-12-22T21:05", self.ENV), 0)
        self.assertEqual(go("2026-12-22T21:05", {"GITHUB_EVENT_NAME": "workflow_dispatch"}), 0)


class Starter(unittest.TestCase):
    def slept(self, **env):
        out = []
        D.main(["wait", "trade"], env, utc("2026-12-22T15:20"), out.append)
        return out

    def test_an_outside_starter_waits_like_a_scheduled_start_and_the_button_does_not(self):
        self.assertEqual(self.slept(GITHUB_EVENT_NAME="workflow_dispatch", TIMED="yes"), [600])
        self.assertEqual(self.slept(GITHUB_EVENT_NAME="schedule", TIMED="no"), [600])
        self.assertEqual(self.slept(GITHUB_EVENT_NAME="workflow_dispatch", TIMED="no"), [])


class Hold(unittest.TestCase):
    """An early start is kept alive by two hold jobs in a row, then `wait` takes over."""
    SLOTS = {"daily": ["trade"], "day_research": ["research"], "day_report": ["review"], "firm-themes": ["themes"],
             "daytrade": ["morning", "close"], "watch": ["watch"]}

    def chain(self, s, slot):
        """When the work goes ahead for a start arriving at `s`, New York time, or None."""
        now = utc(s)
        for _ in range(D.HOLDS):
            secs = D.hold(now, slot)
            self.assertLessEqual(secs, D.MAX_WAIT * 60)
            now += timedelta(seconds=secs)
        wait, why = D.plan(now, slot)
        self.assertLessEqual(wait, D.MAX_WAIT * 60)
        return None if why else (now + timedelta(seconds=wait)).astimezone(D.NY).strftime("%d %H:%M")

    def test_the_starts_of_22_december_would_all_have_been_on_time(self):
        for s, slot, at in (("2026-12-22T06:51", "trade", "22 10:30"), ("2026-12-22T07:00", "research", "22 08:30"),
                            ("2026-12-22T06:56", "themes", "22 10:30"), ("2026-12-22T07:01", "morning", "22 09:20"),
                            ("2026-12-22T07:01", "close", "22 14:15"), ("2026-12-22T07:29", "watch", "22 08:30"),
                            ("2026-12-22T14:39", "review", "22 16:30")):
            self.assertEqual(self.chain(s, slot), at, slot)

    def test_an_evening_start_holds_for_the_next_market_day(self):
        self.assertEqual(self.chain("2026-12-22T03:23", "trade"), "22 10:30")
        self.assertEqual(self.chain("2026-12-21T01:00", "trade"), "21 10:30")        # Sunday evening
        self.assertIsNone(self.chain("2026-12-19T03:23", "trade"))                   # Friday evening: nothing on Saturday
        self.assertIsNone(self.chain("2026-12-25T03:23", "trade"))                   # Christmas is shut

    def test_a_start_that_wait_can_handle_is_not_held(self):
        for s in ("2026-12-22T10:15", "2026-12-22T15:06", "2026-12-22T18:00", "2026-12-22T20:30"):
            self.assertEqual(D.hold(utc(s), "trade"), 0)

    def test_a_miss_is_reported_before_a_late_start_holds(self):
        import unittest.mock as M
        out = []
        go = lambda: D.main(["hold", "trade"], MissedDay.ENV, utc("2026-12-22T03:23"), out.append)     # noqa: E731
        with M.patch.object(D, "already_ran", return_value=False), M.patch.object(D, "failed_today", side_effect=[False, True]):
            self.assertEqual((go(), out), (0, []))              # Monday's miss is still unsaid: `wait` turns the run red
            self.assertEqual((go(), len(out)), (0, 1))          # said: this start holds for Tuesday

    def test_every_wait_has_its_hold_and_the_button_skips_both(self):
        try:
            import yaml
        except ImportError:             # the daily run tests itself on bare Python: an error here would stop its trading
            self.skipTest("needs PyYAML")
        holder = yaml.safe_load((D.ROOT / ".github/workflows/hold.yml").read_text())["jobs"]
        self.assertEqual(len(holder), D.HOLDS)
        self.assertNotIn("secrets.", (D.ROOT / ".github/workflows/hold.yml").read_text())
        for name, slots in self.SLOTS.items():
            jobs = yaml.safe_load((D.ROOT / f".github/workflows/{name}.yml").read_text())["jobs"]
            for slot in slots:
                w = "wait" if len(slots) == 1 else f"wait-{slot}"
                h = jobs[jobs[w]["needs"]]
                self.assertEqual((h["uses"], h["with"]["slot"]), ("./.github/workflows/hold.yml", slot))
                self.assertIn(h["if"], jobs[w]["if"])
                self.assertIn(f"daily_start.py wait {slot}", str(jobs[w]["steps"]))


class Workflow(unittest.TestCase):
    def test_the_trading_job_reads_the_newest_state_and_runs_alone(self):
        run = WF[WF.index("\n  run:"):]
        self.assertRegex(run, r"checkout@v5\n\s+with:\n\s+ref: main")
        self.assertRegex(run, r"group: trading-bot\s")
        self.assertLess(run.index("daily_start.py gate trade"), run.index("python run.py daily"))
        for name in ("Self-tests", "Daily run", "Save notes"):
            self.assertRegex(run, rf"- name: {name}[^\n]*\n(?:\s+(?:id|#)[^\n]*\n)*\s+if: steps\.gate\.outputs\.skip != '1'")

    def test_the_other_trading_jobs_do_too(self):
        for name, job, slot, work in (("firm-themes", "themes", "themes", "python -m bot.theme_trader"),
                                      ("daytrade", "morning", "morning", "daytrade-live --until 10:45"),
                                      ("daytrade", "close", "close", "--flatten 15:55")):
            wf = (D.ROOT / f".github/workflows/{name}.yml").read_text()
            run = wf[wf.index(f"\n  {job}:"):]
            self.assertRegex(run, r"checkout@v5\n\s+with:\n\s+ref: main")
            self.assertLess(run.index(f"daily_start.py gate {slot}"), run.index(work))
            step = run[:run.index(work)]
            self.assertIn("if: steps.gate.outputs.skip != '1'", step[step.rindex("- name:"):])


if __name__ == "__main__":
    unittest.main()
