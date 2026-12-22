"""Tests for the evening heartbeat (tools/heartbeat.py): it must fail closed.

A check the heartbeat cannot make is a miss, never a pass: a run list that cannot be fetched, a state file that
cannot be read, a stop it does not look at. The heartbeat is the last alarm, so "could not see" must be loud.

SYNTHETIC TEST DATA ONLY: invented records in temporary folders and a fake run lister. Nothing here reads the real
state files, calls GitHub or leaves the machine.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from tools import heartbeat as HB  # noqa: E402

DAY = "2026-12-03"          # a Thursday, market open
BEFORE = "2026-12-02T23:00:00Z"   # 18:00 New York the evening before: proves the run list reaches back past the day


def good_runs():
    return [{"name": "Trading bot daily run", "conclusion": "success", "createdAt": "2026-12-03T15:05:00Z", "event": "schedule"},
            {"name": "Day trader", "conclusion": "success", "createdAt": "2026-12-03T17:20:00Z", "event": "schedule"},
            {"name": "Checks", "conclusion": "success", "createdAt": BEFORE, "event": "push"}]


def lister(runs=None, returncode=0, stdout=None, raises=None):
    """A stand-in for `gh run list`: returns what the real command would, without any network."""
    def run():
        if raises:
            raise raises
        return SimpleNamespace(returncode=returncode, stdout=json.dumps(good_runs() if runs is None else runs) if stdout is None else stdout,
                               stderr="")
    return run


class Root:
    """A temporary repo folder holding a complete, healthy day. Tests then damage one thing at a time."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name)
        self.write("state/runs.json", {"runs": [{"date": DAY, "status": "HOLD", "equity": 100000.0}], "halted": False})
        self.write("state/daytrade_live.json", {"days": [{"date": DAY, "equity": 100000.0}]})
        self.write("state/macro.json", {"generated": DAY + "T22:40:00Z"})
        self.write(f"Research Desk/Desk Note {DAY}.md", "# desk note\n")

    def write(self, rel, content):
        p = self.path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content if isinstance(content, str) else json.dumps(content))

    def close(self):
        self._tmp.cleanup()


class Case(unittest.TestCase):
    def setUp(self):
        self.root = Root()
        self.addCleanup(self.root.close)

    def checks(self, runner=None):
        return HB.checks(DAY, root=self.root.path, runner=runner or lister())

    def line(self, res, needle):
        hits = [(t, ok) for t, ok in res if needle in t]
        self.assertEqual(len(hits), 1, f"expected exactly one line containing {needle!r}, got {[t for t, _ in res]}")
        return hits[0]

    def run_main(self, runner=None):
        code = HB.main(["heartbeat.py", DAY], root=self.root.path, runner=runner or lister())
        return code, (self.root.path / "heartbeat.md").read_text()


class HealthyDay(Case):
    def test_a_complete_day_passes(self):
        code, text = self.run_main()
        self.assertEqual(code, 0, text)
        self.assertNotIn("❌", text)

    def test_every_line_of_a_complete_day_is_ok(self):
        self.assertEqual([t for t, ok in self.checks() if ok is False], [])


class RunListFailsClosed(Case):
    """Before: any failure to list the workflow runs was recorded as a pass (tools/heartbeat.py:74-75 at 44fbe6c)."""

    def assert_miss(self, runner, reason):
        text, ok = self.line(self.checks(runner), "orkflow")
        self.assertIs(ok, False, text)
        self.assertIn(reason, text)
        self.assertEqual(self.run_main(runner)[0], 1)

    def test_command_that_cannot_start_is_a_miss(self):
        self.assert_miss(lister(raises=FileNotFoundError("gh")), "could not be listed")

    def test_command_that_times_out_is_a_miss(self):
        import subprocess
        self.assert_miss(lister(raises=subprocess.TimeoutExpired("gh", 60)), "could not be listed")

    def test_nonzero_exit_is_a_miss(self):
        self.assert_miss(lister(returncode=1, stdout=""), "could not be listed")

    def test_nonzero_exit_with_plausible_output_is_still_a_miss(self):
        self.assert_miss(lister(returncode=1), "could not be listed")

    def test_empty_output_is_a_miss(self):
        self.assert_miss(lister(stdout=""), "could not be listed")

    def test_output_that_is_not_json_is_a_miss(self):
        self.assert_miss(lister(stdout="HTTP 502: bad gateway"), "could not be listed")

    def test_json_that_is_not_a_list_is_a_miss(self):
        self.assert_miss(lister(stdout='{"message": "Bad credentials"}'), "could not be listed")

    def test_an_empty_list_is_a_miss(self):
        self.assert_miss(lister(runs=[]), "could not be listed")

    def test_a_full_page_that_never_reaches_back_past_the_day_is_a_miss(self):
        runs = [{"name": f"Job {i}", "conclusion": "success", "createdAt": "2026-12-03T15:00:00Z", "event": "push"}
                for i in range(HB.LIMIT)]
        self.assert_miss(lister(runs=runs), "do not reach back")

    def test_a_short_list_that_stays_inside_the_day_is_complete(self):
        runs = [r for r in good_runs() if r["createdAt"] != BEFORE]      # fewer than LIMIT: this is the whole history
        text, ok = self.line(self.checks(lister(runs=runs)), "orkflow")
        self.assertIs(ok, True, text)


class WhichRunsCountAsFailed(unittest.TestCase):
    def one(self, conclusion):
        return HB.failed_runs([{"name": "Day trader", "conclusion": conclusion, "createdAt": "2026-12-03T17:20:00Z"}], DAY)

    def test_a_timed_out_run_is_a_failure(self):
        self.assertEqual(self.one("timed_out"), (["Day trader"], []))

    def test_a_run_that_could_not_start_is_a_failure(self):
        self.assertEqual(self.one("startup_failure"), (["Day trader"], []))

    def test_a_cancelled_run_is_not_a_failure(self):
        self.assertEqual(self.one("cancelled"), ([], []))       # Checks and the day trader cancel older runs by design

    def test_a_run_still_in_progress_is_not_a_failure(self):
        self.assertEqual(self.one(None), ([], []))

    def test_a_timeout_followed_by_a_success_is_recovered(self):
        runs = [{"name": "Day trader", "conclusion": "timed_out", "createdAt": "2026-12-03T15:00:00Z"},
                {"name": "Day trader", "conclusion": "success", "createdAt": "2026-12-03T16:00:00Z"}]
        self.assertEqual(HB.failed_runs(runs, DAY), ([], ["Day trader"]))


class DamagedFilesAreMisses(Case):
    """Before: any unreadable file became an empty record, so a damaged state/halt.json read as 'not tripped'."""

    def test_a_missing_halt_file_means_not_tripped(self):
        text, ok = self.line(self.checks(), "state/halt.json")
        self.assertIs(ok, True, text)

    def test_a_tripped_kill_switch_is_a_miss(self):
        self.root.write("state/halt.json", {"halted": True, "reason": "daily loss limit hit", "at": "2026-12-03T15:40:00+00:00"})
        text, ok = self.line(self.checks(), "state/halt.json")
        self.assertIs(ok, False, text)

    def test_a_damaged_halt_file_is_a_miss(self):
        self.root.write("state/halt.json", '{"halted": tr')
        text, ok = self.line(self.checks(), "state/halt.json")
        self.assertIs(ok, False, text)
        self.assertIn("unreadable", text)
        self.assertEqual(self.run_main()[0], 1)

    def test_a_halt_file_that_is_not_a_record_is_a_miss(self):
        self.root.write("state/halt.json", "[]")
        text, ok = self.line(self.checks(), "state/halt.json")
        self.assertIs(ok, False, text)

    def test_a_damaged_runs_file_says_so(self):
        self.root.write("state/runs.json", "not json at all")
        text, ok = self.line(self.checks(), "saved today's record")
        self.assertIs(ok, False, text)
        self.assertIn("unreadable", text)

    def test_a_damaged_day_trader_file_says_so(self):
        self.root.write("state/daytrade_live.json", "")
        text, ok = self.line(self.checks(), "saved today's report")
        self.assertIs(ok, False, text)
        self.assertIn("unreadable", text)

    def test_a_missing_day_trader_file_says_so(self):
        (self.root.path / "state/daytrade_live.json").unlink()
        text, ok = self.line(self.checks(), "saved today's report")
        self.assertIs(ok, False, text)
        self.assertIn("missing", text)


class EveryStopIsOnTheReport(Case):
    """Before: only the day trader's kill switch was checked. The long-term halt, the risk officer's stop and the
    owner's off switch were not on the heartbeat at all."""

    def test_long_term_halt_is_a_miss(self):
        self.root.write("state/runs.json", {"runs": [{"date": DAY, "status": "HALTED", "equity": 70000.0}], "halted": True})
        text, ok = self.line(self.checks(), "Long-term bot not halted")
        self.assertIs(ok, False, text)

    def test_long_term_not_halted_is_ok(self):
        text, ok = self.line(self.checks(), "Long-term bot not halted")
        self.assertIs(ok, True, text)

    def test_risk_officer_stop_is_a_miss(self):
        self.root.write("state/fb46/kill.json", {"tripped": True, "reason": "broken hash chain", "at": "2026-12-03T22:13:00Z"})
        text, ok = self.line(self.checks(), "state/fb46/kill.json")
        self.assertIs(ok, False, text)
        self.assertIn("broken hash chain", text)

    def test_risk_officer_stop_file_missing_is_ok(self):
        text, ok = self.line(self.checks(), "state/fb46/kill.json")
        self.assertIs(ok, True, text)

    def test_risk_officer_stop_cleared_is_ok(self):
        self.root.write("state/fb46/kill.json", {"tripped": False})
        text, ok = self.line(self.checks(), "state/fb46/kill.json")
        self.assertIs(ok, True, text)

    def test_damaged_risk_officer_stop_file_is_a_miss(self):
        self.root.write("state/fb46/kill.json", "{")
        text, ok = self.line(self.checks(), "state/fb46/kill.json")
        self.assertIs(ok, False, text)
        self.assertIn("unreadable", text)

    def test_off_switch_not_set_is_ok(self):
        text, ok = self.line(self.checks(), "state/off_switch.json")
        self.assertIs(ok, True, text)

    def test_off_switch_set_by_the_owner_is_shown_but_does_not_fail_the_day(self):
        self.root.write("state/off_switch.json", {"off": True, "since": "2026-12-03 09:00 UTC", "reason": "holiday", "by": "owner"})
        text, ok = self.line(self.checks(), "state/off_switch.json")
        self.assertIsNone(ok, text)                      # neither a pass nor a miss: a deliberate pause, shown as such
        self.assertIn("holiday", text)
        code, report = self.run_main()
        self.assertEqual(code, 0, report)
        self.assertIn("⏸", report)
        self.assertNotIn("❌", report)

    def test_off_switch_turned_back_on_is_ok(self):
        self.root.write("state/off_switch.json", {"off": False})
        text, ok = self.line(self.checks(), "state/off_switch.json")
        self.assertIs(ok, True, text)

    def test_damaged_off_switch_file_is_a_miss(self):
        self.root.write("state/off_switch.json", "{{")      # the bots treat an unreadable switch as OFF: trading has stopped
        text, ok = self.line(self.checks(), "state/off_switch.json")
        self.assertIs(ok, False, text)
        self.assertIn("unreadable", text)


class TheHeartbeatItselfFailsLoudly(Case):
    """The workflow opens its Issue from heartbeat.md. If the script dies before writing it, no Issue is opened."""

    def test_a_crash_still_writes_the_issue_text_and_fails(self):
        def boom():
            raise RuntimeError("unexpected")
        original = HB.checks
        HB.checks = lambda *a, **k: boom()
        self.addCleanup(setattr, HB, "checks", original)
        code = HB.main(["heartbeat.py", DAY], root=self.root.path, runner=lister())
        self.assertEqual(code, 1)
        text = (self.root.path / "heartbeat.md").read_text()
        self.assertIn("could not finish", text)
        self.assertIn("RuntimeError", text)

    def test_a_bad_date_argument_fails_and_writes_the_issue_text(self):
        code = HB.main(["heartbeat.py", "yesterday"], root=self.root.path, runner=lister())
        self.assertEqual(code, 1)
        self.assertIn("could not finish", (self.root.path / "heartbeat.md").read_text())

    def test_a_closed_market_day_expects_nothing(self):
        self.assertEqual(HB.main(["heartbeat.py", "2026-12-05"], root=self.root.path, runner=lister(raises=RuntimeError("unused"))), 0)


class ResearchDeskMisses(Case):
    """Founder, 8 Dec 2026: a desk note missed because of the Claude usage limit is labelled as such, not as a broken task."""

    def setUp(self):
        super().setUp()
        (self.root.path / "Research Desk" / f"Desk Note {DAY}.md").unlink()

    def test_a_missing_note_with_no_recorded_cause_still_fails_and_points_at_the_usual_cause(self):
        text, ok = self.line(self.checks(), "Research desk")
        self.assertIs(ok, False)
        self.assertIn("usage limit", text)
        self.assertIn("run history", text)
        self.assertNotIn("broken", text.lower().replace("not a broken task", ""))

    def test_a_miss_recorded_as_the_usage_limit_is_labelled_and_does_not_fail_the_day(self):
        self.root.write("state/research_desk_misses.json", {"days": {DAY: {"cause": "usage-limit", "note": "the account hit its limit"}}})
        text, ok = self.line(self.checks(), "Research desk")
        self.assertIsNone(ok)
        self.assertIn("usage limit", text)
        self.assertIn("not a broken task", text)
        code, report = self.run_main()
        self.assertEqual(code, 0, report)
        self.assertIn("⏸", report)

    def test_a_miss_recorded_for_another_day_does_not_excuse_today(self):
        self.root.write("state/research_desk_misses.json", {"days": {"2026-12-07": {"cause": "usage-limit"}}})
        self.assertIs(self.line(self.checks(), "Research desk")[1], False)

    def test_a_recorded_cause_other_than_the_usage_limit_still_fails(self):
        self.root.write("state/research_desk_misses.json", {"days": {DAY: {"cause": "task error"}}})
        text, ok = self.line(self.checks(), "Research desk")
        self.assertIs(ok, False)
        self.assertIn("task error", text)

    def test_a_damaged_misses_file_excuses_nothing(self):
        self.root.write("state/research_desk_misses.json", "{not json")
        text, ok = self.line(self.checks(), "Research desk")
        self.assertIs(ok, False)
        self.assertIn("unreadable", text)

    def test_a_written_note_is_ok_whatever_the_misses_file_says(self):
        self.root.write(f"Research Desk/Desk Note {DAY}.md", "# desk note\n")
        self.root.write("state/research_desk_misses.json", {"days": {DAY: {"cause": "usage-limit"}}})
        self.assertIs(self.line(self.checks(), "Research desk")[1], True)


class ALateStartChecksTheRightDay(unittest.TestCase):
    """GitHub has started this job up to 11 hours late. On 16 Dec 2026 it ran at 5:13 AM New York and reported every record
    of a day that had not begun as missing (Issue 98)."""

    def day(self, y, m, d, h, mi=0):
        from datetime import datetime
        return HB.session_day(datetime(y, m, d, h, mi, tzinfo=HB.NY))

    def test_an_evening_run_checks_that_day(self):
        self.assertEqual(self.day(2026, 12, 21, 18, 20), "2026-12-21")
        self.assertEqual(self.day(2026, 12, 21, 22, 56), "2026-12-21")

    def test_a_run_after_midnight_checks_the_day_that_just_ended(self):
        self.assertEqual(self.day(2026, 12, 16, 5, 13), "2026-12-15")

    def test_a_friday_run_that_starts_on_saturday_still_checks_friday(self):
        self.assertEqual(self.day(2026, 12, 19, 0, 30), "2026-12-18")


class OnlyMainCounts(unittest.TestCase):
    """21 Dec 2026: two throwaway test workflows on side branches were listed as failed jobs."""

    def test_the_run_list_is_asked_for_main_only(self):
        from unittest import mock
        with mock.patch.object(HB.subprocess, "run") as run:
            HB._gh_runs()
        cmd = run.call_args[0][0]
        self.assertEqual(cmd[cmd.index("--branch") + 1], "main")


if __name__ == "__main__":
    unittest.main()
