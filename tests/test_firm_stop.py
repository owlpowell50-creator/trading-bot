"""Tests for a Quant Firm night on which the paper guard's stop is still set (Dec 2026).

The key the guard refused on 14 Dec was replaced on 21 Dec, but the stop it left stays until the owner clears it. That
night the run died with KeyError 'date' instead of saying so, and the scorecard could not have counted the stop.

SYNTHETIC TEST DATA ONLY: invented messages and a fake daily run. Nothing here reads or writes the firm's real files.
"""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from firm import __main__ as M, agents, bus, guard  # noqa: E402

STOP = {"at": "2026-12-19T00:50:43+00:00", "status": "STOP", "failed": ["long-term: paper host refused the key: HTTP 401"]}


class AStoppedNightSaysSo(unittest.TestCase):
    def run_daily(self, st):
        out = io.StringIO()
        with mock.patch.object(agents, "daily", lambda offline: st), mock.patch.object(guard, "stopped", lambda: STOP), \
                contextlib.redirect_stdout(out):
            code = M.main(["daily"])
        return code, out.getvalue()

    def test_an_old_stop_is_named_and_still_fails_the_run(self):
        code, text = self.run_daily({"status": "STOPPED", "guard": {"status": "PASS", "failed": []}})
        self.assertEqual(code, 2)
        self.assertIn("2026-12-19", text)
        self.assertIn("HTTP 401", text)
        self.assertIn("only the owner", text)

    def test_a_normal_night_still_prints_its_summary(self):
        code, text = self.run_daily({"date": "2026-12-22", "guard": "PASS", "needs_owner": [], "messages": []})
        self.assertEqual(code, 0)
        self.assertIn('"date": "2026-12-22"', text)


class TheScorecardRemembersStops(unittest.TestCase):
    """Clearing the stop file must not make the review say the guard never stopped the firm."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.bus = Path(d.name) / "bus.jsonl"

    def send(self, sender, kind, day):
        bus.send(sender, "OWNER", kind, "x", {}, path=self.bus, now=day + "T22:00:00+00:00")

    def test_stops_since_the_review_began_are_counted_from_the_message_log(self):
        self.send("GUARD", "ALERT", "2026-12-08")        # before the review
        self.send("GUARD", "ALERT", "2026-12-14")
        self.send("GUARD", "ALERT", "2026-12-16")
        self.send("GUARD", "REPORT", "2026-12-17")       # not a stop
        self.send("RISK", "ALERT", "2026-12-17")         # not the guard
        self.assertEqual(guard.stops_since("2026-12-09", self.bus), 2)

    def test_no_message_log_means_no_stops(self):
        self.assertEqual(guard.stops_since("2026-12-09", self.bus), 0)


if __name__ == "__main__":
    unittest.main()
