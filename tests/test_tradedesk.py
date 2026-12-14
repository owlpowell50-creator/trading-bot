"""Self-tests of the six-agent trading desk (tools/tradedesk, PLAYBOOK section 30). Every test writes to a temporary
folder, never to state/desk."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.tradedesk import agents, queue as Q, roles as R, view


def _exp(lib="X-1", passed=True, dsr=0.97):
    return {"experiment_id": f"loop:x@v1:{lib}", "library_id": lib, "protocol_id": "p1", "status": "alive" if passed else "dead",
            "verdict": "pass" if passed else "rejected", "recorded_at": "2026-12-14T00:00:00Z",
            "results": {"strategy": {"sharpe": 1.1, "cagr": 0.12, "worst_fall": -0.18},
                        "deflated_sharpe": {"family": {"trials": 5, "value": dsr}, "global": {"trials": 300, "value": dsr}},
                        "reasons": [] if passed else ["dsr_family_min: too low"]}}


CLEAN = {"locks": [], "halted": False, "fb46_stop": False, "limits": {"MAX_DRAWDOWN_HALT_LONG_TERM": 0.25}}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name) / "outbox"

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, role, kind, **kw):
        kw.setdefault("actor", "workflow")
        return Q.post(role, kind, base=self.base, **kw)

    def idea(self, cid="X-1"):
        return self.post("researcher", "OPEN", type="IDEA", subject="an idea", body={"catalogue_id": cid})["ticket"]


class OneWriterPerFile(Base):
    def test_each_role_writes_only_its_own_outbox(self):
        self.idea()
        self.post("quant", "REPORT", subject="hello")
        files = sorted(p.name for p in self.base.glob("*.jsonl"))
        self.assertEqual(files, ["quant.jsonl", "researcher.jsonl"])
        for f in self.base.glob("*.jsonl"):
            self.assertTrue(all(json.loads(x)["role"] == f.stem for x in f.read_text().splitlines()))
        self.assertEqual(R.owner_of("state/desk/outbox/risk.jsonl"), "risk")
        self.assertIsNone(R.owner_of("Desk/Trading Desk.html"))

    def test_a_line_written_into_another_roles_outbox_is_caught(self):
        self.idea()
        ev = json.loads((self.base / "researcher.jsonl").read_text().splitlines()[0])
        (self.base / "quant.jsonl").write_text(json.dumps(ev) + "\n")
        self.assertTrue(any("one writer per file" in p for p in Q.verify(self.base)))

    def test_a_changed_line_breaks_the_chain(self):
        self.idea(); self.idea("X-2")
        p = self.base / "researcher.jsonl"
        lines = p.read_text().splitlines()
        p.write_text(lines[0].replace("an idea", "another idea") + "\n" + lines[1] + "\n")
        self.assertTrue(any("content changed" in x for x in Q.verify(self.base)))
        p.write_text(lines[1] + "\n")                       # a deleted line
        self.assertTrue(any("chain broken" in x for x in Q.verify(self.base)))

    def test_stray_file_in_the_outbox_folder_is_flagged(self):
        self.idea()
        (self.base / "queue.jsonl").write_text("{}\n")
        self.assertTrue(any("not a role's outbox" in p for p in Q.verify(self.base)))


class Routes(Base):
    def test_only_the_listed_routes_open(self):
        with self.assertRaises(Q.Refused):
            self.post("researcher", "OPEN", type="RISK_REVIEW", subject="skip the quant")
        with self.assertRaises(Q.Refused):
            self.post("trader", "OPEN", type="IDEA", subject="trader writing ideas")
        t = self.idea()
        self.assertEqual(Q.state(self.base)["tickets"][t]["to"], "quant")

    def test_only_the_assignee_works_a_ticket(self):
        t = self.idea()
        with self.assertRaises(Q.Refused):
            self.post("risk", "DONE", ticket=t, body={"verdict": "pass"})
        self.post("quant", "DONE", ticket=t, body={"verdict": "rejected"})
        with self.assertRaises(Q.Refused):          # closed tickets take no more events
            self.post("quant", "TAKE", ticket=t)

    def test_risk_review_needs_a_passed_idea(self):
        t = self.idea()
        with self.assertRaises(Q.Refused):
            self.post("quant", "OPEN", type="RISK_REVIEW", ref=t, subject="not passed yet")
        self.post("quant", "DONE", ticket=t, body={"verdict": "rejected"})
        with self.assertRaises(Q.Refused):
            self.post("quant", "OPEN", type="RISK_REVIEW", ref=t, subject="rejected idea")

    def test_only_risk_vetoes_and_says_why(self):
        t = self.idea()
        with self.assertRaises(Q.Refused):
            self.post("auditor", "VETO", ticket=t, body={"reason": "no"})
        with self.assertRaises(Q.Refused):
            self.post("risk", "VETO", ticket=t, body={})
        self.post("risk", "VETO", ticket=t, body={"reason": "too much risk"})
        self.assertEqual(Q.state(self.base)["tickets"][t]["status"], "vetoed")

    def test_secrets_and_emails_are_refused(self):
        with self.assertRaises(Q.Refused):
            self.post("researcher", "REPORT", subject="mail someone@example.com")
        with self.assertRaises(Q.Refused):
            self.post("researcher", "REPORT", subject="key PKABCDEFGHIJKLMNOPQRST")

    def test_every_event_names_its_actor(self):
        with self.assertRaises(Q.Refused):
            Q.post("researcher", "REPORT", actor="", subject="x", base=self.base)


class StrategyGates(Base):
    """Owner's standing rule: no strategy reaches him without Claude 3 and the Auditor; the Auditor is independent of
    the work it checks, and says how independent it is."""

    def chain_to_audit(self, quant_actor="claude-3"):
        t = self.idea()
        self.post("quant", "DONE", ticket=t, actor=quant_actor, body={"verdict": "pass"})
        rr = self.post("quant", "OPEN", type="RISK_REVIEW", ref=t, actor=quant_actor, subject="rr")["ticket"]
        self.post("risk", "DONE", ticket=rr, body={"verdict": "pass"})
        return self.post("risk", "OPEN", type="AUDIT", ref=rr, subject="audit")["ticket"]

    def test_audit_needs_a_risk_pass(self):
        t = self.idea()
        self.post("quant", "DONE", ticket=t, actor="claude-3", body={"verdict": "pass"})
        rr = self.post("quant", "OPEN", type="RISK_REVIEW", ref=t, actor="claude-3", subject="rr")["ticket"]
        with self.assertRaises(Q.Refused):
            self.post("risk", "OPEN", type="AUDIT", ref=rr, subject="before the review")

    def test_approval_needs_claude_3_and_an_auditor_pass(self):
        au = self.chain_to_audit(quant_actor="workflow")
        self.post("auditor", "DONE", ticket=au, body={"verdict": "pass", "independence": "recompute"})
        with self.assertRaises(Q.Refused) as e:
            self.post("auditor", "OPEN", type="APPROVAL", ref=au, subject="for Oliver")
        self.assertIn("Claude 3", str(e.exception))

    def test_full_chain_reaches_the_owner(self):
        au = self.chain_to_audit()
        with self.assertRaises(Q.Refused):          # not before the audit passes
            self.post("auditor", "OPEN", type="APPROVAL", ref=au, subject="early")
        self.post("auditor", "DONE", ticket=au, body={"verdict": "pass", "independence": "recompute"})
        ap = self.post("auditor", "OPEN", type="APPROVAL", ref=au, subject="for Oliver")["ticket"]
        st = Q.state(self.base)
        self.assertEqual(st["tickets"][ap]["to"], R.OWNER)
        self.assertEqual(Q.verify(self.base), [])
        self.assertEqual(view.build(self.base)["waiting_for_owner"], [ap])

    def test_nobody_audits_their_own_work(self):
        au = self.chain_to_audit()
        with self.assertRaises(Q.Refused):
            self.post("auditor", "DONE", ticket=au, actor="claude-3", body={"verdict": "pass", "independence": "same-model"})
        self.post("auditor", "DONE", ticket=au, actor="claude-2", body={"verdict": "pass", "independence": "same-model"})

    def test_independence_is_stated_and_honest(self):
        au = self.chain_to_audit()
        with self.assertRaises(Q.Refused):
            self.post("auditor", "DONE", ticket=au, body={"verdict": "pass"})
        with self.assertRaises(Q.Refused):          # the workflow is code: it cannot claim a human review
            self.post("auditor", "DONE", ticket=au, body={"verdict": "pass", "independence": "human"})
        with self.assertRaises(Q.Refused):          # a session is not a deterministic recompute
            self.post("auditor", "DONE", ticket=au, actor="claude-2", body={"verdict": "pass", "independence": "recompute"})
        self.assertNotIn("same-model", R.INDEPENDENT)
        self.assertNotIn("recompute", R.INDEPENDENT)

    def test_verify_replays_the_gates(self):
        """A forged event that skips a gate, written straight to the file with a valid hash, is still caught."""
        t = self.idea()
        p = R.outbox("quant", self.base)
        ev = {"seq": 1, "clock": 99, "at": "2099-01-01T00:00:00Z", "role": "quant", "actor": "x", "kind": "OPEN", "ticket": "QN-0001",
              "type": "RISK_REVIEW", "to": "risk", "subject": "forged", "body": {}, "ref": t, "prev": "0" * 64}
        ev["hash"] = Q._h(ev)
        p.write_text(json.dumps(ev) + "\n")
        self.assertTrue(any("needs a IDEA ticket" in x for x in Q.verify(self.base)))


class Steps(Base):
    def test_the_daily_pass_moves_a_passing_idea_to_oliver(self):
        exps = [_exp("X-1", passed=True)]
        with mock.patch.object(agents, "_experiments", return_value=exps), \
             mock.patch.object(agents, "_risk_checks", return_value=CLEAN), \
             mock.patch.object(agents, "recompute", return_value={"ok": True, "checks": {"stub": True}}):
            t = self.idea("X-1")
            agents.quant(self.base)
            st = Q.state(self.base)
            self.assertEqual(st["tickets"][t]["status"], "taken")        # waits for Claude 3
            agents.risk(self.base)
            self.assertFalse([x for x in Q.state(self.base)["tickets"].values() if x["type"] == "AUDIT"])
            rr = agents.signoff(t, "claude-3", base=self.base)["ticket"]
            agents.risk(self.base)
            agents.auditor(self.base, run_safety=False)
        st = Q.state(self.base)
        self.assertEqual(st["tickets"][rr]["verdict"], "pass")
        ap = [x for x in st["tickets"].values() if x["type"] == "APPROVAL"]
        self.assertEqual(len(ap), 1)
        self.assertEqual(ap[0]["to"], R.OWNER)
        self.assertEqual(Q.verify(self.base), [])

    def test_a_rejected_backtest_is_closed_and_risk_vetoes_a_deep_drawdown(self):
        with mock.patch.object(agents, "_experiments", return_value=[_exp("X-1", passed=False), _exp("X-2")]), \
             mock.patch.object(agents, "_risk_checks", return_value=CLEAN):
            a, b = self.idea("X-1"), self.idea("X-2")
            agents.quant(self.base)
            self.assertEqual(Q.state(self.base)["tickets"][a]["verdict"], "rejected")
            rr = agents.signoff(b, "claude-3", base=self.base)["ticket"]
            # the ticket's numbers say a 40% fall: the risk manager vetoes
            st = Q.state(self.base)
            self.assertEqual(st["tickets"][rr]["body"]["worst_fall"], -0.18)
        deep = dict(CLEAN)
        with mock.patch.object(agents, "_risk_checks", return_value=deep):
            # re-open with a deep drawdown via a second idea
            exp = _exp("X-3"); exp["results"]["strategy"]["worst_fall"] = -0.40
            with mock.patch.object(agents, "_experiments", return_value=[exp]):
                c = self.idea("X-3")
                rr2 = agents.signoff(c, "claude-3", base=self.base)["ticket"]
                agents.risk(self.base)
        st = Q.state(self.base)
        self.assertEqual(st["tickets"][rr2]["status"], "vetoed")
        self.assertEqual(st["tickets"][rr]["status"], "done")

    def test_drifted_limits_veto_every_strategy_ticket(self):
        with mock.patch.object(agents, "_experiments", return_value=[_exp("X-1")]), \
             mock.patch.object(agents, "_risk_checks", return_value={**CLEAN, "locks": ["MAX_DRAWDOWN 0.08 != 0.10"]}):
            t = self.idea("X-1")
            rr = agents.signoff(t, "claude-3", base=self.base)["ticket"]
            body = agents.risk(self.base)
        self.assertFalse(body["locks_ok"])
        self.assertEqual(Q.state(self.base)["tickets"][rr]["status"], "vetoed")

    def test_signoff_needs_a_passing_experiment(self):
        with mock.patch.object(agents, "_experiments", return_value=[_exp("X-1", passed=False)]):
            t = self.idea("X-1")
            with self.assertRaises(Q.Refused):
                agents.signoff(t, "claude-3", base=self.base)

    def test_trader_flags_an_active_strategy_without_approval(self):
        d = Path(self.tmp.name) / "state"
        d.mkdir()
        (d / "strategy_config.json").write_text(json.dumps({"paper_only": True, "bots": {
            "long-term": {"mode": "paper", "active": ["x@v1"], "approval": "", "activation_record": "ACT-1"},
            "day-trader": {"mode": "live", "active": []}}}))
        (d / "last_run.json").write_text(json.dumps({"date": "2026-12-12", "fills": [{"a": 1}], "orders": [{"a": 1}]}))
        with mock.patch.object(agents, "STATE", d):
            body = agents.trader(self.base)
        self.assertFalse(body["approved_only"])
        self.assertEqual(len(body["problems"]), 2)
        self.assertEqual(len(body["opened"]), 1)                       # the run with a fill goes to the Analyst
        with mock.patch.object(agents, "STATE", d):
            self.assertEqual(agents.trader(self.base)["opened"], [])  # once
        self.assertEqual(view.build(self.base)["roles"][3]["health"], "alert")

    def test_analyst_turns_a_rule_break_into_a_proposal_not_an_edit(self):
        d = Path(self.tmp.name) / "state"
        (d / "firm").mkdir(parents=True)
        (d / "firm" / "mistakes.jsonl").write_text(json.dumps(
            {"date": "2026-12-12", "kind": "MISTAKE", "lesson": "broke P5", "rule_name": "No single holding above 25%"}) + "\n")
        tr = self.post("trader", "OPEN", type="TRADE_REVIEW", subject="run", body={"date": "2026-12-12"})["ticket"]
        with mock.patch.object(agents, "STATE", d):
            body = agents.analyst(self.base)
        st = Q.state(self.base)
        self.assertEqual(st["tickets"][tr]["status"], "done")
        rc = st["tickets"][body["proposed"][0]]
        self.assertEqual((rc["type"], rc["to"]), ("RULE_CHANGE", "researcher"))
        with mock.patch.object(agents, "_experiments", return_value=[]), \
             mock.patch("tools.loop.hunt.table", return_value=[]):
            agents.researcher(self.base)
        ideas = [t for t in Q.state(self.base)["tickets"].values() if t["type"] == "IDEA"]
        self.assertEqual(ideas[0]["ref"], rc["id"])

    def test_researcher_keeps_at_most_three_ideas_open(self):
        rows = [{"id": f"C-{i}", "name": f"s{i}", "grade": "A", "rank": i, "stage": "coded, queued"} for i in range(1, 8)]
        with mock.patch.object(agents, "_experiments", return_value=[]), mock.patch("tools.loop.hunt.table", return_value=rows):
            agents.researcher(self.base)
            agents.researcher(self.base)
        self.assertEqual(sum(1 for t in Q.state(self.base)["tickets"].values() if t["type"] == "IDEA"), agents.WIP_IDEAS)

    def test_auditor_recompute_catches_numbers_changed_in_transit(self):
        e = _exp("X-1")
        with mock.patch.object(agents, "_experiments", return_value=[e]):
            good = agents._metrics(e)
            self.assertTrue(agents.recompute(good)["checks"]["ticket numbers equal the record"])
            bad = dict(good, dsr_family=0.99, dsr_global=0.99, sharpe=2.0)
            self.assertFalse(agents.recompute(bad)["ok"])
            self.assertFalse(agents.recompute({"experiment_id": "nope"})["ok"])


class Safety(unittest.TestCase):
    def test_no_trading_or_switch_code_in_the_desk(self):
        code = "\n".join(f.read_text() for f in (R.ROOT / "tools" / "tradedesk").glob("*.py"))
        for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config.set(",
                  "strategy_config.activate", "write_text(json.dumps({\"halted\"", "off_switch.json", "killswitch.halt(",
                  "live_trading_confirmed: true", "approvals.grant("):
            self.assertNotIn(w, code, w)

    def test_six_roles_each_with_one_outbox_and_a_job(self):
        self.assertEqual(R.ORDER, ("researcher", "quant", "risk", "trader", "analyst", "auditor"))
        self.assertEqual(len({R.outbox(r) for r in R.ORDER}), 6)
        self.assertTrue(all(R.ROLES[r]["job"] and R.ROLES[r]["never"] for r in R.ORDER))
        self.assertIn("loosen", " ".join(R.ROLES["risk"]["never"]))

    def test_view_works_with_an_empty_desk(self):
        with tempfile.TemporaryDirectory() as d:
            s = view.build(Path(d) / "outbox")
            html = view.panel(s)
        self.assertEqual(len(s["roles"]), 6)
        self.assertIn("No open tickets", html)
        self.assertIn("no run yet", html)


if __name__ == "__main__":
    unittest.main()
