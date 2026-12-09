"""Tests for tools/pr_overlap.py: which open pull requests touch the same file, and which are stale
against main. Anything the tool cannot read is UNKNOWN, never "no conflicts"."""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from tools import pr_overlap as P  # noqa: E402


def pr(n, head, files, base="main"):
    return {"number": n, "headRefName": head, "baseRefName": base,
            "files": [{"path": f, "additions": 1, "deletions": 0} for f in files]}


THREE = json.dumps([pr(10, "a", ["tools/x.py", "tests/test_x.py"]),
                    pr(11, "b", ["tools/y.py"]),
                    pr(12, "c", ["tools/x.py", "tools/y.py"])])


class Parse(unittest.TestCase):
    def test_reads_gh_json(self):
        prs, err = P.parse_prs(THREE)
        self.assertIsNone(err)
        self.assertEqual([p["number"] for p in prs], [10, 11, 12])
        self.assertEqual(prs[0]["files"], ["tests/test_x.py", "tools/x.py"])

    def test_not_json_is_an_error(self):
        prs, err = P.parse_prs("gh: not logged in")
        self.assertIsNone(prs)
        self.assertIn("JSON", err)

    def test_not_a_list_is_an_error(self):
        self.assertIsNone(P.parse_prs('{"number": 1}')[0])

    def test_missing_files_field_is_an_error(self):
        prs, err = P.parse_prs(json.dumps([{"number": 1, "headRefName": "a", "baseRefName": "main"}]))
        self.assertIsNone(prs)
        self.assertIn("files", err)

    def test_missing_number_is_an_error(self):
        self.assertIsNone(P.parse_prs(json.dumps([{"headRefName": "a", "baseRefName": "main", "files": []}]))[0])

    def test_file_entry_without_path_is_an_error(self):
        bad = [{"number": 1, "headRefName": "a", "baseRefName": "main", "files": [{"additions": 1}]}]
        self.assertIsNone(P.parse_prs(json.dumps(bad))[0])

    def test_empty_list_is_valid(self):
        self.assertEqual(P.parse_prs("[]"), ([], None))


class Overlaps(unittest.TestCase):
    def test_pairs_sharing_a_file(self):
        prs, _ = P.parse_prs(THREE)
        self.assertEqual(P.overlaps(prs), [(10, 12, ["tools/x.py"]), (11, 12, ["tools/y.py"])])

    def test_no_shared_files(self):
        prs, _ = P.parse_prs(json.dumps([pr(1, "a", ["x"]), pr(2, "b", ["y"])]))
        self.assertEqual(P.overlaps(prs), [])


class Stale(unittest.TestCase):
    def test_pr_whose_files_changed_on_main_is_stale(self):
        prs, _ = P.parse_prs(THREE)
        main = {10: ["tools/x.py", "README.md"], 11: ["README.md"], 12: []}
        res = P.stale(prs, main)
        self.assertEqual(res["stale"], {10: ["tools/x.py"]})
        self.assertEqual(res["unknown"], [])

    def test_pr_without_main_changes_is_unknown(self):
        prs, _ = P.parse_prs(THREE)
        res = P.stale(prs, {10: []})
        self.assertEqual(res["stale"], {})
        self.assertEqual(res["unknown"], [11, 12])

    def test_main_changes_from_git_through_runner(self):
        calls = []

        def runner(args):
            calls.append(args)
            if args[:2] == ["git", "merge-base"]:
                return 0, "abc123\n"
            if args[:2] == ["git", "diff"]:
                return 0, "tools/y.py\nREADME.md\n"
            return 1, ""
        prs, _ = P.parse_prs(json.dumps([pr(11, "b", ["tools/y.py"])]))
        main = P.main_changes(prs, runner, main_ref="origin/main")
        self.assertEqual(main, {11: ["README.md", "tools/y.py"]})
        self.assertEqual(calls[0], ["git", "merge-base", "origin/main", "b"])
        self.assertEqual(calls[1], ["git", "diff", "--name-only", "abc123", "origin/main"])

    def test_failed_git_leaves_that_pr_unknown(self):
        prs, _ = P.parse_prs(json.dumps([pr(11, "b", ["tools/y.py"])]))
        main = P.main_changes(prs, lambda args: (128, "fatal: bad revision"), main_ref="origin/main")
        self.assertEqual(main, {})
        self.assertEqual(P.stale(prs, main)["unknown"], [11])

    def test_main_changes_file_parsing(self):
        self.assertEqual(P.parse_main_changes('{"10": ["a", "b"]}'), ({10: ["a", "b"]}, None))
        self.assertIsNone(P.parse_main_changes("nope")[0])
        self.assertIsNone(P.parse_main_changes('{"10": "a"}')[0])
        self.assertIsNone(P.parse_main_changes('{"ten": ["a"]}')[0])


class Report(unittest.TestCase):
    def test_conflicts_found(self):
        r = P.report(THREE, main={10: [], 11: [], 12: []})
        self.assertEqual(r["status"], "conflicts")
        self.assertEqual(len(r["overlaps"]), 2)

    def test_clean(self):
        r = P.report(json.dumps([pr(1, "a", ["x"])]), main={1: ["y"]})
        self.assertEqual(r["status"], "clean")

    def test_unreadable_input_is_unknown_not_clean(self):
        r = P.report("<html>rate limited</html>", main={})
        self.assertEqual(r["status"], "unknown")
        self.assertTrue(r["errors"])

    def test_missing_main_changes_makes_status_unknown_even_without_overlaps(self):
        r = P.report(json.dumps([pr(1, "a", ["x"])]), main={})
        self.assertEqual(r["status"], "unknown")
        self.assertEqual(r["unknown_staleness"], [1])

    def test_no_main_changes_given_at_all_is_unknown(self):
        r = P.report(json.dumps([pr(1, "a", ["x"])]), main=None)
        self.assertEqual(r["status"], "unknown")

    def test_overlap_beats_unknown_staleness(self):
        r = P.report(THREE, main=None)
        self.assertEqual(r["status"], "conflicts")
        self.assertEqual(r["unknown_staleness"], [10, 11, 12])

    def test_gh_through_runner(self):
        def runner(args):
            if args[0] == "gh":
                self.assertEqual(args[:5], ["gh", "pr", "list", "--state", "open"])
                return 0, THREE
            return 1, ""
        text, err = P.fetch_prs(runner)
        self.assertIsNone(err)
        self.assertEqual(text, THREE)

    def test_gh_failure_is_unknown(self):
        text, err = P.fetch_prs(lambda args: (1, "HTTP 401"))
        self.assertIsNone(text)
        self.assertIn("gh", err)
        self.assertEqual(P.report(text, main=None, fetch_error=err)["status"], "unknown")

    def test_runner_raising_is_unknown(self):
        def boom(args):
            raise OSError("gh not installed")
        text, err = P.fetch_prs(boom)
        self.assertIsNone(text)
        self.assertIn("gh not installed", err)


class Cli(unittest.TestCase):
    def run_cli(self, argv, runner=None, stdin=None):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = P.main(argv, runner=runner, stdin=stdin)
        return code, buf.getvalue()

    def test_file_input_with_conflicts_exit_1(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "prs.json"
            f.write_text(THREE)
            m = Path(d) / "main.json"
            m.write_text('{"10": ["tools/x.py"], "11": [], "12": []}')
            code, out = self.run_cli(["--input", str(f), "--main-changes", str(m)])
        self.assertEqual(code, 1)
        self.assertIn("#10 and #12", out)
        self.assertIn("tools/x.py", out)
        self.assertIn("STALE", out)

    def test_stdin_garbage_exit_2_says_unknown(self):
        code, out = self.run_cli(["--input", "-"], stdin=io.StringIO("not json"))
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN", out)
        self.assertNotIn("No conflicts", out)

    def test_missing_input_file_exit_2(self):
        code, out = self.run_cli(["--input", "/nonexistent/prs.json"])
        self.assertEqual(code, 2)
        self.assertIn("UNKNOWN", out)

    def test_clean_exit_0(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "prs.json"
            f.write_text(json.dumps([pr(1, "a", ["x"])]))
            m = Path(d) / "main.json"
            m.write_text('{"1": ["y"]}')
            code, out = self.run_cli(["--input", str(f), "--main-changes", str(m)])
        self.assertEqual(code, 0)
        self.assertIn("No conflicts", out)

    def test_gh_and_git_through_runner(self):
        def runner(args):
            if args[0] == "gh":
                return 0, THREE
            if args[:2] == ["git", "merge-base"]:
                return 0, "abc\n"
            return 0, "README.md\n"
        code, out = self.run_cli(["--gh", "--git"], runner=runner)
        self.assertEqual(code, 1)
        self.assertIn("#11 and #12", out)

    def test_json_output(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "prs.json"
            f.write_text(THREE)
            code, out = self.run_cli(["--input", str(f), "--json"])
        data = json.loads(out)
        self.assertEqual(data["status"], "conflicts")
        self.assertEqual(data["overlaps"][0], {"a": 10, "b": 12, "files": ["tools/x.py"]})


if __name__ == "__main__":
    unittest.main()
