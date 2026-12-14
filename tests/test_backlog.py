"""Backlog ledger (tools/backlog): order, one writer, chain, honest out-of-order starts, reports, notes."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.backlog import ledger as L, notes as N, tickets as T

REPORT = {"pr": 1, "built": "x", "tests": "3 pass", "decisions": ["d"], "evidence": {"passed": False, "detail": "none"}}


class BacklogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = Path(self.tmp.name) / "tickets.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def file(self, n):
        for tid, title in T.ORDER[:n]:
            L.post("FILE", tid, {"title": title}, path=self.p)

    def test_nineteen_in_owners_order(self):
        self.assertEqual(len(T.ORDER), 19)
        self.assertEqual(T.TITLE["T-01"], "Locked risk rules")
        self.assertEqual(T.TITLE["T-19"], "Capital structure feasibility")

    def test_filed_out_of_order_refused(self):
        L.post("FILE", "T-01", {"title": "Locked risk rules"}, path=self.p)
        with self.assertRaises(L.Refused):
            L.post("FILE", "T-03", {"title": "Risk scorecard"}, path=self.p)
        with self.assertRaises(L.Refused):
            L.post("FILE", "T-02", {"title": "Something else"}, path=self.p)

    def test_start_before_previous_reported_needs_reason(self):
        self.file(2)
        L.post("START", "T-01", {}, path=self.p)
        with self.assertRaises(L.Refused):
            L.post("START", "T-02", {}, path=self.p)
        L.post("START", "T-02", {"out_of_order": "prompts arrived first"}, path=self.p)
        self.assertEqual(L.tickets(self.p)[1]["out_of_order"], "prompts arrived first")

    def test_in_order_start_after_report(self):
        self.file(2)
        L.post("START", "T-01", {}, path=self.p)
        L.post("REPORT", "T-01", REPORT, path=self.p)
        L.post("START", "T-02", {}, path=self.p)
        self.assertEqual([t["status"] for t in L.tickets(self.p)], ["REPORTED", "RUNNING"])

    def test_report_needs_every_field(self):
        self.file(1)
        L.post("START", "T-01", {}, path=self.p)
        for k in ("built", "tests", "decisions", "evidence"):
            bad = {x: v for x, v in REPORT.items() if x != k}
            with self.assertRaises(L.Refused):
                L.post("REPORT", "T-01", bad, path=self.p)
        with self.assertRaises(L.Refused):
            L.post("REPORT", "T-01", {**REPORT, "evidence": {"passed": "no"}}, path=self.p)

    def test_merged_only_after_report(self):
        self.file(1)
        L.post("START", "T-01", {}, path=self.p)
        with self.assertRaises(L.Refused):
            L.post("STATE", "T-01", {"state": "MERGED", "note": "x"}, path=self.p)

    def test_secret_refused(self):
        with self.assertRaises(L.Refused):
            L.post("FILE", "T-01", {"title": "Locked risk rules", "scope": "mail someone@example.com"}, path=self.p)

    def test_edit_breaks_chain(self):
        self.file(2)
        self.assertEqual(L.verify(self.p), [])
        lines = self.p.read_text().splitlines()
        ev = json.loads(lines[0]); ev["data"]["title"] = "Loosened risk rules"
        self.p.write_text("\n".join([json.dumps(ev)] + lines[1:]) + "\n")
        self.assertTrue(L.verify(self.p))

    def test_deleted_line_and_other_writer_caught(self):
        self.file(3)
        lines = self.p.read_text().splitlines()
        self.p.write_text("\n".join([lines[0], lines[2]]) + "\n")
        self.assertTrue(any("chain" in x or "seq" in x for x in L.verify(self.p)))
        self.p.unlink(); self.file(1)
        ev = json.loads(self.p.read_text()); ev["actor"] = "claude-3"; ev["hash"] = L._h(ev)
        self.p.write_text(json.dumps(ev) + "\n")
        self.assertTrue(any("one writer" in x for x in L.verify(self.p)))

    def test_amend_keeps_history(self):
        self.file(1)
        L.post("AMEND", "T-01", {"of": 1, "note": "title typo"}, path=self.p)
        self.assertEqual(L.tickets(self.p)[0]["amendments"][0]["note"], "title typo")

    def test_notes_and_handoff(self):
        self.file(19)
        L.post("START", "T-01", {}, path=self.p)
        L.post("REPORT", "T-01", REPORT, path=self.p)
        out = Path(self.tmp.name) / "Backlog"
        N.write(out, self.p)
        idx = (out / "00 - Backlog.md").read_text()
        self.assertIn("[[T-01 Locked risk rules]]", idx)
        self.assertIn("1 of 19 finished", idx)
        self.assertIn("passed the evidence pipeline: none", idx)
        self.assertNotIn("## Final tally", idx)
        rep = (out / "Reports" / "T-01 Locked risk rules.md").read_text()
        for h in ("## What was built", "## Test results", "## Decisions made without asking", "evidence pipeline?"):
            self.assertIn(h, rep)
        h = json.loads((self.p.parent / "coord_handoff.json").read_text())
        self.assertEqual([x["coord_status"] for x in h["tickets"][:2]], ["IN REVIEW", "AVAILABLE"])
        note = (out / "Coordination hand-off.md").read_text()
        self.assertNotIn("--files", note)
        self.assertNotIn("--session claude-1", note)

    def test_final_tally_when_all_reported(self):
        self.file(19)
        for i, (tid, _) in enumerate(T.ORDER):
            L.post("START", tid, {}, path=self.p)
            L.post("REPORT", tid, {**REPORT, "pr": i + 1, "open": [f"item {i}"]}, path=self.p)
        out = Path(self.tmp.name) / "Backlog"
        N.write(out, self.p)
        idx = (out / "00 - Backlog.md").read_text()
        self.assertIn("## Final tally", idx)
        self.assertIn("Strategies that passed the evidence pipeline: 0.", idx)
        self.assertIn("- T-19 (PR 19): item 18", idx)

    def test_bookkeeping_only(self):
        code = "\n".join(f.read_text() for f in Path(L.__file__).parent.glob("*.py"))
        for w in ("submit_order", "/v2/orders", "live_trading_confirmed", "strategy_config", "coord.py send", "halt.json"):
            self.assertNotIn(w, code)

    def test_repo_ledger_intact(self):
        if L.LEDGER.exists():
            self.assertEqual(L.verify(), [])


if __name__ == "__main__":
    unittest.main()
