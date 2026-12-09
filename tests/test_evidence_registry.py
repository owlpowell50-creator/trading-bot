"""tools/evidence/registry.py: pre-registration in a hash-chained JSONL file, results only against a registered protocol."""
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.evidence import bar, registry as R
from tools.fb46 import common as FC

ROOT = Path(__file__).resolve().parents[1]


def spec(**over):
    s = {"hypothesis": "A 12-month momentum tilt across the seven funds earns more per unit of risk than holding the S&P 500 fund",
         "bot": "long-term", "benchmark": "S&P 500 fund, total return, same days",
         "metric": "annualised Sharpe ratio of daily returns after costs",
         "criteria": bar.default_criteria("long-term"), "data": ["data/prices.csv"],
         "cost_assumption": "10 bp per unit of turnover (bot.config.DEFAULTS['cost_bps'])",
         "trial_family": {"name": "fund momentum", "trials": 4},
         "known_biases": ["the seven funds were chosen in 2026 with hindsight"]}
    s.update(over)
    return s


class Base(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        self.root = Path(self._d.name)
        (self.root / "data").mkdir()
        self.data = self.root / "data" / "prices.csv"
        self.data.write_text("date,close\n2020-01-02,100\n2020-01-03,101\n")
        self.reg = self.root / "state" / "evidence" / "registry.jsonl"

    def register(self, **over):
        return R.register(spec(**over), self.reg, root=self.root, code_commit="abc123")

    def lines(self):
        return [json.loads(x) for x in self.reg.read_text().splitlines() if x.strip()]


class Register(Base):
    def test_record_carries_the_protocol_the_data_hash_the_commit_and_the_previous_hash(self):
        a = self.register()
        b = self.register(hypothesis="A different idea: low-volatility funds beat the S&P 500 fund per unit of risk")
        rows = self.lines()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["prev"], "GENESIS")
        self.assertEqual(rows[1]["prev"], rows[0]["hash"])
        body = rows[0]["body"]
        self.assertEqual(body["kind"], "protocol")
        self.assertEqual(body["protocol_id"], a["protocol_id"])
        self.assertNotEqual(a["protocol_id"], b["protocol_id"])
        self.assertEqual(body["code_commit"], "abc123")
        self.assertEqual(body["data"], [{"path": "data/prices.csv", "sha256": hashlib.sha256(self.data.read_bytes()).hexdigest(),
                                         "bytes": self.data.stat().st_size}])
        for k in ("hypothesis", "benchmark", "metric", "criteria", "cost_assumption", "trial_family", "known_biases"):
            self.assertEqual(body["spec"][k], spec()[k])

    def test_every_part_of_a_protocol_is_required(self):
        for k in ("hypothesis", "bot", "benchmark", "metric", "criteria", "data", "cost_assumption", "trial_family", "known_biases"):
            s = spec()
            del s[k]
            with self.assertRaises(R.InvalidProtocol) as cm:
                R.register(s, self.reg, root=self.root, code_commit="abc123")
            self.assertIn(k, str(cm.exception))
        for over in ({"hypothesis": " "}, {"data": []}, {"known_biases": []}, {"trial_family": {"name": "x"}},
                     {"trial_family": {"name": "x", "trials": 0}}, {"bot": "crypto"}):
            with self.assertRaises(R.InvalidProtocol):
                self.register(**over)
        self.assertFalse(self.reg.exists())

    def test_criteria_looser_than_the_bar_are_refused(self):
        c = bar.default_criteria("long-term")
        c["dsr_family_min"] = 0.80
        with self.assertRaises(R.InvalidProtocol) as cm:
            self.register(criteria=c)
        self.assertIn("dsr_family_min", str(cm.exception))

    def test_the_same_content_is_refused_whatever_the_commit(self):
        self.register()
        with self.assertRaises(R.DuplicateProtocol):
            R.register(spec(), self.reg, root=self.root, code_commit="another-commit")
        self.assertEqual(len(self.lines()), 1)

    def test_data_must_exist_and_match_a_stated_hash(self):
        with self.assertRaises(R.InvalidProtocol):
            self.register(data=["data/missing.csv"])
        with self.assertRaises(R.InvalidProtocol):
            self.register(data=[{"path": "data/prices.csv", "sha256": "0" * 64}])
        good = hashlib.sha256(self.data.read_bytes()).hexdigest()
        self.register(data=[{"path": "data/prices.csv", "sha256": good}])

    def test_the_commit_is_read_from_git_when_not_given(self):
        rec = R.register(spec(), self.reg, root=self.root)
        self.assertEqual(rec["code_commit"], "unknown")                       # the temporary folder is not a repository
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT), capture_output=True, text=True).stdout.strip()
        self.assertEqual(R.code_commit(ROOT)["commit"], head)

    def test_family_trials_add_up(self):
        self.register()
        self.register(hypothesis="second idea in the family", trial_family={"name": "fund momentum", "trials": 6})
        self.register(hypothesis="another family", trial_family={"name": "low volatility", "trials": 3})
        self.assertEqual(R.family_trials(self.reg, "fund momentum"), 10)
        self.assertEqual(R.family_trials(self.reg, "low volatility"), 3)
        self.assertEqual(R.family_trials(self.reg, "never registered"), 0)
        self.assertEqual(R.registered_trials(self.reg), 13)


class Results(Base):
    RESULT = {"verdict": "rejected", "reasons": ["deflated Sharpe 0.41 at 4 trials"]}

    def test_a_result_for_an_unregistered_protocol_is_refused(self):
        self.register()
        with self.assertRaises(R.UnregisteredProtocol):
            R.record_result("not-a-protocol", self.RESULT, self.reg, root=self.root, code_commit="abc123")
        self.assertEqual(len(self.lines()), 1)

    def test_a_result_after_a_data_file_changed_is_refused(self):
        p = self.register()
        self.data.write_text(self.data.read_text() + "2020-01-06,250\n")
        with self.assertRaises(R.DataChanged) as cm:
            R.record_result(p["protocol_id"], self.RESULT, self.reg, root=self.root, code_commit="abc123")
        self.assertIn("data/prices.csv", str(cm.exception))
        self.assertEqual(len(self.lines()), 1)
        self.data.unlink()
        with self.assertRaises(R.DataChanged):
            R.record_result(p["protocol_id"], self.RESULT, self.reg, root=self.root, code_commit="abc123")

    def test_a_result_is_recorded_once(self):
        p = self.register()
        rec = R.record_result(p["protocol_id"], self.RESULT, self.reg, root=self.root, code_commit="def456")
        rows = self.lines()
        self.assertEqual(rows[1]["prev"], rows[0]["hash"])
        self.assertEqual(rows[1]["body"]["kind"], "result")
        self.assertEqual(rows[1]["body"]["protocol_id"], p["protocol_id"])
        self.assertEqual(rows[1]["body"]["verdict"], "rejected")
        self.assertEqual(rows[1]["body"]["code_commit"], "def456")
        self.assertEqual(rec["evaluation"], self.RESULT)
        with self.assertRaises(R.ResultAlreadyRecorded):
            R.record_result(p["protocol_id"], dict(self.RESULT, verdict="pass"), self.reg, root=self.root, code_commit="def456")
        self.assertEqual(len(self.lines()), 2)

    def test_only_the_three_verdicts_exist(self):
        p = self.register()
        for bad in ({"verdict": "promising"}, {"reasons": []}, "pass"):
            with self.assertRaises(ValueError):
                R.record_result(p["protocol_id"], bad, self.reg, root=self.root, code_commit="abc123")
        self.assertEqual(R.VERDICTS, ("pass", "rejected", "insufficient evidence"))

    def test_nothing_is_added_to_a_broken_registry(self):
        p = self.register()
        self.reg.write_text(self.reg.read_text().replace("12-month", "6-month"))
        with self.assertRaises(R.BrokenRegistry):
            R.record_result(p["protocol_id"], self.RESULT, self.reg, root=self.root, code_commit="abc123")
        with self.assertRaises(R.BrokenRegistry):
            self.register(hypothesis="a new idea registered on top of an edited file")


class Verify(Base):
    def three(self):
        a = self.register()
        R.record_result(a["protocol_id"], {"verdict": "insufficient evidence", "reasons": ["3 years"]}, self.reg,
                        root=self.root, code_commit="abc123")
        self.register(hypothesis="a third record")
        return a

    def test_intact(self):
        self.three()
        out = R.verify(self.reg)
        self.assertEqual((out["ok"], out["records"], out["first_broken"]), (True, 3, None))
        self.assertEqual(FC.chain_verify(self.reg), (True, "intact"))

    def test_no_registry_yet(self):
        out = R.verify(self.reg)
        self.assertEqual((out["ok"], out["records"]), (True, 0))

    def test_one_edited_line_fails_and_is_named(self):
        self.three()
        saved = self.reg.read_text()
        for n, (old, new) in enumerate((("12-month", "6-month"), ("insufficient evidence", "pass"), ("a third record", "a 3rd record")), 1):
            rows = saved.splitlines()
            self.assertIn(old, rows[n - 1])
            rows[n - 1] = rows[n - 1].replace(old, new)                       # still valid JSON, one line edited
            self.reg.write_text("\n".join(rows) + "\n")
            out = R.verify(self.reg)
            self.assertFalse(out["ok"])
            self.assertEqual(out["first_broken"]["record"], n)
            ok, msg = FC.chain_verify(self.reg)                               # the source agrees
            self.assertFalse(ok)
            self.assertIn("entry %d:" % n, msg)
        self.reg.write_text(saved)
        self.assertTrue(R.verify(self.reg)["ok"])

    def test_a_removed_line_fails(self):
        self.three()
        rows = self.reg.read_text().splitlines()
        self.reg.write_text("\n".join([rows[0], rows[2]]) + "\n")
        out = R.verify(self.reg)
        self.assertEqual((out["ok"], out["first_broken"]["record"]), (False, 2))

    def test_a_line_that_is_not_json_fails(self):
        self.three()
        rows = self.reg.read_text().splitlines()
        self.reg.write_text("\n".join([rows[0], rows[1][:-9], rows[2]]) + "\n")
        out = R.verify(self.reg)
        self.assertEqual((out["ok"], out["first_broken"]["record"]), (False, 2))

    def test_a_rehashed_forgery_of_the_protocol_is_still_caught_by_its_own_content_hash(self):
        """Someone rewrites a protocol's criteria and recomputes the chain: the protocol id no longer matches its content."""
        self.three()
        rows = [json.loads(x) for x in self.reg.read_text().splitlines()]
        rows[0]["body"]["spec"]["known_biases"] = ["none"]
        prev = "GENESIS"
        for r in rows:
            r["prev"] = prev
            r["hash"] = FC._h(prev, {"seq": r["seq"], "recorded_at": r["recorded_at"], "body": r["body"]})
            prev = r["hash"]
        self.reg.write_text("".join(json.dumps(r) + "\n" for r in rows))
        self.assertEqual(FC.chain_verify(self.reg), (True, "intact"))        # the chain alone does not see it
        out = R.verify(self.reg)
        self.assertEqual((out["ok"], out["first_broken"]["record"]), (False, 1))


class CommandLine(Base):
    def test_verify_exit_code(self):
        import contextlib
        import io
        from tools.evidence import __main__ as M
        self.register()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(M.main(["verify", str(self.reg)]), 0)
            self.reg.write_text(self.reg.read_text().replace("12-month", "6-month"))
            self.assertEqual(M.main(["verify", str(self.reg)]), 1)

    def test_package_exports(self):
        from tools import evidence as EV
        for name in ("register", "record_result", "verify", "evaluate", "run", "truncation_check", "global_trial_count",
                     "default_criteria", "family_trials"):
            self.assertTrue(callable(getattr(EV, name)), name)


if __name__ == "__main__":
    unittest.main()
