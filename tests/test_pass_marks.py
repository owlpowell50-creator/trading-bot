"""The owner's one-run approval of the eight go-live pass marks (22 Dec 2026): exactly those eight, all or none, and
only from his own Owner decision run. Everything happens on a temporary copy of the approval list."""
import copy
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bot import approval_list as AL
from bot import owner as OW
from tests.test_risk_guard import OWNER_ENV
from tools.golive import approvals as A
from tools.golive import core as C

ROOT = Path(A.__file__).resolve().parents[2]
WF = (ROOT / ".github/workflows/owner_decision.yml").read_text()


class Marks(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.log = Path(t.name) / "approvals.jsonl"
        # the eight proposals as filed, without any decision made since
        lines = [x for x in (ROOT / "state/risklock/approvals.jsonl").read_text().splitlines() if x.strip()][:9]
        self.log.write_text("\n".join(lines) + "\n")
        self.props = {k: dict(v) for k, v in A.proposals().items()}

        class List:
            decision = staticmethod(lambda pid: AL.decision(pid, self.log))
        self.AL = List

    def left(self):
        return A.pass_marks_left(self.props, self.AL)

    def test_one_run_records_each_of_the_eight_and_nothing_else(self):
        ids = self.left()
        self.assertEqual(ids, [f"SA-000{i}" for i in range(1, 9)])
        for i in ids:
            AL.decide(i, "approve", "Yes, all eight", self.log, env=OWNER_ENV)
        self.assertEqual(self.left(), [])                                        # a second press changes nothing
        self.assertTrue(all(A.threshold_status(t, self.props, self.AL)["state"] == "approved" for t in C.THRESHOLDS))
        self.assertEqual(AL.verify(self.log), [])
        self.assertIsNone(AL.approved("long-term", "momentum@v9", self.log))     # no strategy came along
        self.assertEqual(AL.approved("long-term", "core@v1", self.log)["status"], "grandfathered")

    def test_only_the_owners_own_run_can_record_them(self):
        for env in ({}, dict(OWNER_ENV, GITHUB_ACTOR="someone-else"), dict(OWNER_ENV, GITHUB_EVENT_NAME="push")):
            with self.assertRaises(OW.NotOwner):
                AL.decide("SA-0001", "approve", "x", self.log, env=env)
        self.assertEqual(len(self.left()), 8)

    def test_a_changed_or_refiled_or_rejected_mark_stops_all_eight(self):
        looser = copy.deepcopy(C.THRESHOLDS); looser[0]["value"]["trading_days"] = 20
        with mock.patch.object(C, "THRESHOLDS", looser), self.assertRaises(ValueError):
            self.left()
        self.props["GL-T-2"]["approval_id"] = "SA-0009"
        with self.assertRaises(ValueError):
            self.left()
        self.props["GL-T-2"]["approval_id"] = "SA-0002"
        AL.decide("SA-0003", "reject", "no", self.log, env=OWNER_ENV)
        with self.assertRaises(ValueError):
            self.left()


class TheWorkflowStep(unittest.TestCase):
    """The step's own shell, run the way GitHub runs it, with a stand-in for python that only writes down its calls."""

    def run_step(self, action, target="", marks="SA-0001\nSA-0002", code=0):
        step = re.search(r"- name: Record the decision\n.*?run: \|\n(.*?)\n      - name:", WF, re.S).group(1)
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d) / "python"
            fake.write_text(f'#!/bin/bash\nif [ "$3" = "pass-marks" ]; then printf "{marks}\\n"; exit {code}; fi\n'
                            f'printf "%s|" "$@" >> {d}/calls; echo >> {d}/calls\n')
            fake.chmod(0o755)
            r = subprocess.run([shutil.which("bash"), "-e", "-c", step], capture_output=True, text=True,
                               env={"PATH": f"{d}:{os.environ['PATH']}", "ACTION": action, "TARGET": target, "VALUE": "", "REASON": 'Yes, "all" $eight'})
            calls = Path(d) / "calls"
            return r.returncode, calls.read_text().splitlines() if calls.exists() else []

    def test_it_approves_each_mark_with_his_reason_as_typed(self):
        code, calls = self.run_step("approve all eight pass marks")
        self.assertEqual((code, len(calls)), (0, 2))
        self.assertTrue(calls[1].endswith('|approve|--target|SA-0002|--reason|Yes, "all" $eight|'), calls)

    def test_nothing_is_approved_when_the_check_refuses(self):
        code, calls = self.run_step("approve all eight pass marks", marks="", code=1)
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, [])

    def test_the_single_approval_still_works(self):
        code, calls = self.run_step("approve", "SA-0004")
        self.assertEqual((code, len(calls)), (0, 1))
        self.assertIn("|approve|--target|SA-0004|", calls[0])


if __name__ == "__main__":
    unittest.main()
