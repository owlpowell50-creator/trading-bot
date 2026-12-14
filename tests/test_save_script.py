"""tools/save.sh: the script 23 workflows use to commit their results and push them to the repository.

What it must do: save the named files, keep another job's push that landed first, try again when it only lost a race,
and turn the run red with the reason when the results could not be saved. A conflict (another job changed the same
file) cannot be fixed by retrying, so it must stop at once, name the files, and leave the checkout clean.

SYNTHETIC TEST DATA ONLY: throwaway git repositories in a temporary folder (one stand-in "origin" and its clones).
Nothing here touches this repository's own history, and no request leaves the machine.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
SAVE = HERE / "tools" / "save.sh"
WHO = ["-c", "user.name=another-job", "-c", "user.email=another-job" + chr(64) + "users.noreply.github.com"]


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "needs git and bash")
class Sandbox(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        (self.tmp / "home").mkdir()
        # no personal or system git settings, no prompts, and no waiting between attempts
        self.env = {**os.environ, "HOME": str(self.tmp / "home"), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_TERMINAL_PROMPT": "0", "SAVE_RETRY_SLEEP": "0"}
        self.origin = self.tmp / "origin.git"
        self.git(self.tmp, "init", "-q", "--bare", str(self.origin))
        self.git(self.origin, "symbolic-ref", "HEAD", "refs/heads/main")
        seed = self.clone("seed")
        (seed / "state").mkdir()
        (seed / "state" / "a.json").write_text('{"n": 1}\n')
        (seed / "notes.md").write_text("first line\n")
        self.git(seed, "add", "-A")
        self.git(seed, *WHO, "commit", "-q", "-m", "seed")
        self.git(seed, "push", "-q", "origin", "HEAD:main")
        self.work = self.clone("work")          # the job whose results are being saved
        self.other = self.clone("other")        # another job that pushes while this one runs

    # ---- helpers
    def git(self, cwd, *args):
        r = subprocess.run(["git", *args], cwd=cwd, env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, f"git {' '.join(args)}: {r.stderr}")
        return r.stdout.strip()

    def clone(self, name):
        subprocess.run(["git", "clone", "-q", str(self.origin), name], cwd=self.tmp, env=self.env, capture_output=True, text=True,
                       timeout=60, check=True)
        return self.tmp / name

    def save(self, msg, *paths):
        r = subprocess.run(["bash", str(SAVE), msg, *paths], cwd=self.work, env=self.env, capture_output=True, text=True, timeout=180)
        return r.returncode, r.stdout + r.stderr

    def other_job_pushes(self, rel, text):
        (self.other / rel).write_text(text)
        self.git(self.other, "add", "-A")
        self.git(self.other, *WHO, "commit", "-q", "-m", "another job")
        self.git(self.other, "push", "-q", "origin", "HEAD:main")

    def on_origin(self, rel):
        return self.git(self.origin, "show", f"main:{rel}")

    def origin_subjects(self):
        return self.git(self.origin, "log", "--format=%s", "main").splitlines()

    def refuse_pushes(self, first_n=None):
        """Make the stand-in origin refuse pushes: the first n, or every one. Returns the file that counts the attempts."""
        count = self.tmp / "push_attempts"
        hook = self.origin / "hooks" / "pre-receive"
        hook.parent.mkdir(exist_ok=True)
        test = "exit 1" if first_n is None else f'[ "$n" -gt {first_n} ]'
        hook.write_text(f'#!/bin/sh\nn=$(cat "{count}" 2>/dev/null || echo 0)\nn=$((n + 1))\necho "$n" > "{count}"\n'
                        f'echo "SYNTHETIC refusal number $n" >&2\n{test}\n')
        hook.chmod(0o755)
        return count

    def mid_rebase(self):
        return any((self.work / ".git" / d).exists() for d in ("rebase-merge", "rebase-apply"))


class SavesWhatItIsGiven(Sandbox):
    def test_nothing_changed_is_not_an_error(self):
        code, out = self.save("Nothing new", "state/a.json")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.origin_subjects(), ["seed"])

    def test_a_change_is_committed_and_pushed(self):
        (self.work / "state" / "a.json").write_text('{"n": 2}\n')
        code, out = self.save("Bot run 2026-12-08", "state/a.json")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.origin_subjects()[0], "Bot run 2026-12-08")
        self.assertEqual(self.on_origin("state/a.json"), '{"n": 2}')

    def test_a_missing_optional_file_does_not_stop_the_others(self):
        (self.work / "state" / "a.json").write_text('{"n": 2}\n')
        code, out = self.save("Day trader report", "state/a.json", "state/halt.json")      # no halt file: not halted
        self.assertEqual(code, 0, out)
        self.assertIn("state/halt.json does not exist (skipped)", out)
        self.assertEqual(self.on_origin("state/a.json"), '{"n": 2}')

    def test_only_the_named_paths_are_saved_and_other_work_is_left_in_place(self):
        (self.work / "state" / "a.json").write_text('{"n": 2}\n')
        (self.work / "notes.md").write_text("first line\nnot part of this save\n")
        code, out = self.save("Only the state file", "state/a.json")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.on_origin("notes.md"), "first line")
        self.assertIn("not part of this save", (self.work / "notes.md").read_text())

    def test_a_whole_folder_can_be_named(self):
        (self.work / "state" / "b.json").write_text("{}\n")
        (self.work / "new note.md").write_text("a new note\n")
        code, out = self.save("Bot run 2026-12-08", ".")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.on_origin("state/b.json"), "{}")
        self.assertEqual(self.on_origin("new note.md"), "a new note")


class AnotherJobPushedFirst(Sandbox):
    def test_both_jobs_results_are_kept_when_they_changed_different_files(self):
        self.other_job_pushes("notes.md", "first line\nfrom the other job\n")
        (self.work / "state" / "a.json").write_text('{"n": 2}\n')
        code, out = self.save("Bot run 2026-12-08", "state/a.json")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.origin_subjects()[:2], ["Bot run 2026-12-08", "another job"])
        self.assertEqual(self.on_origin("state/a.json"), '{"n": 2}')
        self.assertIn("from the other job", self.on_origin("notes.md"))

    def test_the_same_file_changed_by_both_fails_at_once_and_names_the_file(self):
        self.other_job_pushes("state/a.json", '{"n": "theirs"}\n')
        count = self.refuse_pushes(first_n=0)                     # accepts every push; only counts them
        (self.work / "state" / "a.json").write_text('{"n": "ours"}\n')
        code, out = self.save("Bot run 2026-12-08", "state/a.json")
        self.assertNotEqual(code, 0, out)
        self.assertIn("::error", out)                             # the line GitHub shows on the run page
        self.assertIn("NOT saved", out)
        self.assertIn("state/a.json", out)                        # which file, so a person knows where to look
        self.assertFalse(count.exists(), "a conflict cannot be fixed by pushing: nothing should have been pushed")
        self.assertEqual(self.on_origin("state/a.json"), '{"n": "theirs"}')       # the other job's push is not overwritten

    def test_after_a_conflict_the_checkout_is_clean_and_this_runs_copy_is_kept(self):
        self.other_job_pushes("state/a.json", '{"n": "theirs"}\n')
        (self.work / "state" / "a.json").write_text('{"n": "ours"}\n')
        (self.work / "notes.md").write_text("first line\nnot part of this save\n")
        self.save("Bot run 2026-12-08", "state/a.json")
        self.assertFalse(self.mid_rebase(), "left in the middle of a rebase: every later git step in the job would fail")
        self.assertEqual(self.git(self.work, "log", "-1", "--format=%s"), "Bot run 2026-12-08")
        self.assertEqual((self.work / "state" / "a.json").read_text(), '{"n": "ours"}\n')
        self.assertIn("not part of this save", (self.work / "notes.md").read_text())


class ThePushIsRefused(Sandbox):
    def test_a_push_refused_once_is_tried_again(self):
        count = self.refuse_pushes(first_n=1)
        (self.work / "state" / "a.json").write_text('{"n": 2}\n')
        code, out = self.save("Bot run 2026-12-08", "state/a.json")
        self.assertEqual(code, 0, out)
        self.assertEqual(count.read_text().strip(), "2")
        self.assertEqual(self.on_origin("state/a.json"), '{"n": 2}')

    def test_a_push_refused_every_time_fails_loudly_after_five_attempts(self):
        count = self.refuse_pushes()
        (self.work / "state" / "a.json").write_text('{"n": 2}\n')
        code, out = self.save("Bot run 2026-12-08", "state/a.json")
        self.assertNotEqual(code, 0, out)
        self.assertEqual(count.read_text().strip(), "5")
        self.assertIn("::error", out)
        self.assertIn("NOT saved", out)
        self.assertIn("SYNTHETIC refusal number 5", out)          # git's own last words are in the log
        self.assertEqual(self.origin_subjects(), ["seed"])


if __name__ == "__main__":
    unittest.main()
