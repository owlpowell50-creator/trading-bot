"""Every workflow that saves results to the repository must retry, and must turn red when the save fails.

A job that trades or measures and then loses its results is worse than one that never ran: the orders are at the
broker but the record is not in the repository. These checks read the workflow files as text and hold three rules:

  1. a push goes through tools/save.sh (which retries, and fails with the reason), or the file is listed below with
     the reason it does not;
  2. no hand-written retry loop that ends green when every attempt failed;
  3. a step that is allowed to fail (continue-on-error) is always raised by a later step.

Nothing here runs a workflow or changes one, and no schedule is checked or touched.
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
WORKFLOWS = HERE / ".github" / "workflows"

# Pushes that do not go through tools/save.sh, each with the reason it is accepted. Nothing else may push by hand.
PUSHES_BY_HAND = {
    "case_data.yml": "force-pushes a data branch (case-data), not the main line; fails the step when the push fails",
    "sec_data.yml": "force-pushes a data branch (sec-data), not the main line; fails the step when the push fails",
    "sec_fix.yml": "force-pushes a data branch (sec-data), not the main line; fails the step when the push fails",
    "daytrade_kernels.yml": "force-pushes a data branch (research-data), not the main line; the summary is saved through save.sh",
    "statarb_kernels.yml": "force-pushes a data branch (research-data), not the main line; the summary is saved through save.sh",
    "fb46_cio.yml": "manual research job: one pull --rebase and push to the branch it ran on; a failed push fails the step",
    "fb63_case.yml": "manual research job: one pull --rebase and push to the branch it ran on; a failed push fails the step",
    "risk42_data.yml": "manual data job: one pull --rebase and push to the branch it ran on; a failed push fails the step",
}
PUSH = re.compile(r"\bgit\s+push\b")
STEP = re.compile(r"^\s*- (name|uses|run|id|if):")


def workflows():
    return sorted(WORKFLOWS.glob("*.yml"))


def pushes(f: Path):
    """The lines of a workflow file that push, as "line number: text". A comment that mentions a push is not one."""
    return [f"{n}: {l.strip()}" for n, l in enumerate(f.read_text().splitlines(), 1)
            if PUSH.search(l) and not l.lstrip().startswith("#")]


def steps(text: str):
    """The steps of a workflow file as (first line number, text of the step), in order."""
    out, cur, start = [], [], 0
    for n, line in enumerate(text.splitlines(), 1):
        if STEP.match(line):
            if cur:
                out.append((start, "\n".join(cur)))
            cur, start = [], n
        if start:
            cur.append(line)
    if cur:
        out.append((start, "\n".join(cur)))
    return out


class EveryPushRetriesOrIsAccountedFor(unittest.TestCase):
    def test_there_are_workflows_to_check(self):
        self.assertGreater(len(workflows()), 30)

    def test_a_push_goes_through_the_save_script_or_the_file_is_listed_with_a_reason(self):
        by_hand = {}
        for f in workflows():
            if pushes(f) and f.name not in PUSHES_BY_HAND:
                by_hand[f.name] = pushes(f)
        self.assertEqual(by_hand, {}, "these workflows push by hand: use `bash tools/save.sh \"message\" paths` so the save "
                                      "retries and fails with the reason")

    def test_the_list_of_exceptions_is_not_stale(self):
        for name in PUSHES_BY_HAND:
            with self.subTest(workflow=name):
                f = WORKFLOWS / name
                self.assertTrue(f.exists(), "listed as pushing by hand, but the file is gone: remove it from the list")
                self.assertTrue(pushes(f), "listed as pushing by hand, but it no longer does: remove it from the list")

    def test_no_retry_loop_that_ends_green_when_every_attempt_failed(self):
        # `for i in 1 2 3; do git pull --rebase && git push && break; sleep 5; done` ends with the status of `sleep`.
        bad = {}
        for f in workflows():
            lines = [l for l in pushes(f) if re.search(r"&&\s*break\b", l)]
            if lines:
                bad[f.name] = lines
        self.assertEqual(bad, {})

    def test_the_daily_run_saves_through_the_retrying_script(self):
        text = (WORKFLOWS / "daily.yml").read_text()
        self.assertRegex(text, r'bash tools/save\.sh "Bot run ')


class AStepThatMayFailIsAlwaysRaised(unittest.TestCase):
    def test_every_continue_on_error_step_has_a_later_step_that_turns_the_run_red(self):
        missing = []
        for f in workflows():
            text = f.read_text()
            all_steps = steps(text)
            for i, (line, body) in enumerate(all_steps):
                if not re.search(r"^\s*continue-on-error:\s*true\b", body, re.M):
                    continue
                m = re.search(r"^\s*(?:- )?id:\s*([\w-]+)", body, re.M)
                later = "\n".join(b for _, b in all_steps[i + 1:])
                if not m or not re.search(rf"steps\.{re.escape(m.group(1))}\.outcome\s*==\s*'failure'", later):
                    missing.append(f"{f.name}:{line}")
        self.assertEqual(missing, [], "these steps may fail without the run ever turning red: give the step an id and add a "
                                      "later step with `if: steps.<id>.outcome == 'failure'` that exits 1")


class TheReaders(unittest.TestCase):
    def test_a_comment_that_mentions_a_push_is_not_a_push(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.yml"
            f.write_text("      # a plain `git push` here was refused\n        run: |\n          git push -q\n")
            self.assertEqual(pushes(f), ["3: git push -q"])

    def test_it_splits_a_workflow_into_its_steps(self):
        text = ("jobs:\n  a:\n    steps:\n      - uses: actions/checkout@v5\n      - name: One\n        id: one\n"
                "        continue-on-error: true\n        run: echo 1\n      - name: Two\n        if: steps.one.outcome == 'failure'\n"
                "        run: exit 1\n")
        got = steps(text)
        self.assertEqual([n for n, _ in got], [4, 5, 9])
        self.assertIn("continue-on-error: true", got[1][1])
        self.assertIn("steps.one.outcome == 'failure'", got[2][1])


if __name__ == "__main__":
    unittest.main()
