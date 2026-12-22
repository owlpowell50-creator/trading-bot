"""Tests for the locked risk layer (owner request 14 Dec 2026): strategies can change, risk rules cannot.

They prove that no agent can edit a risk value, bypass the account pause, or bypass the evidence pipeline and the
owner's approval list. SYNTHETIC TEST DATA ONLY: invented accounts and orders in temporary folders. Nothing here writes
the real state/, the real halt file or the real approval list, and no request leaves the machine.
"""
from __future__ import annotations

import json
import os
import tempfile
import types
import unittest
import unittest.mock
from pathlib import Path

from bot import approval_list as AL
from bot import killswitch as KS
from bot import owner as OW
from bot import pause as PA
from bot import risk_guard as RG
from bot import risk_lock as RL
from bot import strategy_config as SC
from bot.learn import core as LC

ROOT = Path(__file__).resolve().parent.parent
OWNER_ENV = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REPOSITORY_OWNER": "the-owner",
             "GITHUB_WORKFLOW_REF": "the-owner/repo/.github/workflows/owner_decision.yml@refs/heads/main",
             "GITHUB_ACTOR": "the-owner", "GITHUB_TRIGGERING_ACTOR": "the-owner", "GITHUB_RUN_ID": "4242",
             "GITHUB_REPOSITORY": "the-owner/repo", "GITHUB_SHA": "abc"}
EXPECTED = {"MAX_DAILY_LOSS": 0.02, "MAX_DRAWDOWN": 0.08, "MAX_TRADE_RISK": 0.01, "TRADE_RISK_USD": 500.0,
            "MAX_SINGLE_ASSET": 0.8, "MAX_DRAWDOWN_HALT_LONG_TERM": 0.25, "MAX_GROSS_EXPOSURE": 1.0, "LONG_ONLY": True,
            "LIVE_TRADING_CONFIRMED": "false", "DAY_RISK_USD": 5000.0, "COMBINED_MAX_DRAWDOWN": 0.1}


def lt_order(**kw):
    o = {"bot": "long-term", "strategy": "core@v1", "symbol": "VOO", "side": "buy", "qty": 1, "equity": 100000.0,
         "weight_after": 0.5, "gross_after": 0.9, "held_qty": 0, "time": "2031-03-04T15:00:00Z"}
    o.update(kw)
    return o


def dt_order(**kw):
    o = {"bot": "day-trader", "strategy": "orb-pair@v9", "symbol": "SPY", "side": "buy", "qty": 10, "price": 500.0,
         "stop": 490.0, "equity": 100000.0, "held_qty": 0, "time": "2031-03-04T15:00:00Z"}
    o.update(kw)
    return o


class Sandbox(unittest.TestCase):
    """A temporary repository root: its own sealed lock, approval list, pause log, strategy config and account files."""

    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.root = Path(self._d.name)
        self.state = self.root / "state"
        (self.state / "risklock").mkdir(parents=True)
        self.saved = LC.STATE
        LC.STATE = self.root / "learn"
        (self.root / "learn").mkdir()
        self.P = RG.paths(self.root)
        RL.seal(self.P["lock"], by="test")
        AL.seed(self.P["approvals"])
        self.set_config("long-term", "paper", ["core@v1"])
        self.set_config("day-trader", "no-trade", [])
        (self.state / "equity.csv").write_text("date,equity\n2031-03-01,100000\n2031-03-02,100000\n")
        (self.state / "daytrade_live.json").write_text(json.dumps({"start_equity": 100000.0, "days": [
            {"date": "2031-03-01", "equity": 100000.0}, {"date": "2031-03-03", "equity": 100000.0}]}))
        # the overfitting audit (tools/loop/overfit.py) reads the sandbox's own audit file, never the repository's
        self.overfit = self.state / "loop" / "overfit.json"
        try:
            from tools.loop import overfit as OF
            real = OF.verdict_for
            self._of = unittest.mock.patch.object(OF, "verdict_for",
                                                  lambda family, version=None, path=None: real(family, version, path=self.overfit))
            self._of.start()
        except ImportError:
            self._of = None

    def tearDown(self):
        if self._of:
            self._of.stop()
        LC.STATE = self.saved
        self._d.cleanup()

    def set_config(self, bot, mode, active):
        """The way the bots' strategy really changes: bot.strategy_config with an activation record."""
        cfg = SC.load(self.P["config"])
        if cfg.get("error"):
            cfg = json.loads(json.dumps(SC.DEFAULT))
        new = {"mode": mode, "active": active, "shadow": [], "since": "t", "why": "test", "approval": "test"}
        old = cfg["bots"][bot]
        cfg["bots"][bot] = new
        SC._record(bot, new, old, "test", "test", None)
        self.P["config"].write_text(json.dumps(cfg))

    def go(self, order, **kw):
        return RG.pre_order(order, root=self.root, **kw)

    def add_passing_experiment(self, name="newidea", version=1, verdict="pass", audited=True):
        p = self.state / "loop" / "experiments.jsonl"
        p.parent.mkdir(exist_ok=True)
        eid = f"loop:{name}@v{version}:abcd"
        with p.open("a") as f:
            f.write(json.dumps({"seq": 1, "body": {"experiment_id": eid, "family": f"loop:{name}", "version": version,
                                                   "verdict": verdict}}) + "\n")
        if audited:                                                     # the overfitting audit found nothing
            a = json.loads(self.overfit.read_text()) if self.overfit.exists() else {"strategies": {}}
            a["strategies"][f"loop:{name}"] = {"family": f"loop:{name}", "version": version, "passed": True,
                                               "verdict": "no sign of overfitting"}
            self.overfit.write_text(json.dumps(a))
        return eid


# ------------------------------------------------------------------ 1. no agent can edit a risk value

class LimitsCannotChange(Sandbox):
    def test_current_values_are_sealed_unchanged(self):
        """The lock holds exactly the limits already in force (2%, 8%, 1%, $500, 80%, 25%, no leverage, $5,000, 10%)."""
        for k, v in EXPECTED.items():
            self.assertEqual(RL.LIMITS[k], v, k)
        real = RL.locked()
        self.assertEqual(real["problems"], [])
        for k, v in EXPECTED.items():
            self.assertEqual(real["values"][k], v, k)
        self.assertEqual(RL.verify(), [])
        self.assertEqual((KS.MAX_DAILY_LOSS, KS.MAX_DRAWDOWN, KS.MAX_TRADE_RISK), (0.02, 0.08, 0.01))

    def test_run_time_assignment_is_refused(self):
        with self.assertRaises(TypeError):
            RL.LIMITS["MAX_DRAWDOWN"] = 0.5
        with self.assertRaises(AttributeError):
            RL.LIMITS = {"MAX_DRAWDOWN": 0.5}
        with self.assertRaises(AttributeError):
            del RL.verify

    def test_run_time_change_to_the_kill_switch_blocks_orders(self):
        saved = KS.MAX_DRAWDOWN
        try:
            KS.MAX_DRAWDOWN = 0.5                                       # an agent loosens it in memory
            self.assertTrue(any("MAX_DRAWDOWN" in p for p in RL.verify(lock_path=self.P["lock"])))
            ok, why = self.go(lt_order())
            self.assertFalse(ok)
            self.assertIn("locked risk limits", why)
        finally:
            KS.MAX_DRAWDOWN = saved
        self.assertTrue(self.go(lt_order())[0])

    def test_editing_a_source_file_value_blocks_orders(self):
        """Simulates an edit of the value in its file (bot/killswitch.py, tools/fb46/cro.py, the note, ...)."""
        for k, bad in (("MAX_TRADE_RISK", 0.02), ("TRADE_RISK_USD", 900.0), ("MAX_SINGLE_ASSET", 1.0),
                       ("DAY_RISK_USD", 50000.0), ("LIVE_TRADING_CONFIRMED", "true"), ("MAX_DAILY_LOSS", 0.01)):
            now = dict(RL.LIMITS, **{k: bad})
            orig = RL._read
            types.ModuleType.__setattr__(RL, "_read", lambda now=now: now)   # what reading the edited file returns
            try:
                p = RL.verify(lock_path=self.P["lock"])
                self.assertTrue(any(k in x for x in p), (k, p))       # tighter or looser: any change is caught
                self.assertFalse(self.go(lt_order())[0], k)
            finally:
                types.ModuleType.__setattr__(RL, "_read", orig)

    def test_tampering_with_the_lock_is_caught(self):
        good = self.P["lock"].read_text()
        rec = json.loads(good.splitlines()[0])
        rec["data"]["values"]["MAX_DRAWDOWN"] = 0.5
        self.P["lock"].write_text(json.dumps(rec) + "\n")
        self.assertTrue(RL.locked(self.P["lock"])["problems"])
        self.assertFalse(self.go(lt_order())[0])
        self.P["lock"].write_text("")                                   # deleting the seal
        self.assertIn("no sealed limits", " ".join(RL.locked(self.P["lock"])["problems"]))
        self.assertFalse(self.go(lt_order())[0])
        self.P["lock"].write_text(good)
        RL._lock_log(self.P["lock"]).append("change", "LOCK-0002", {"limit": "MAX_DRAWDOWN", "old": 0.08, "new": 0.5,
                                                                    "reason": "agent"}, "forged")
        self.assertTrue(any("not an owner change" in p for p in RL.locked(self.P["lock"])["problems"]))

    def test_only_the_owner_changes_a_locked_value(self):
        with self.assertRaises(PermissionError):
            RL.seal(self.P["lock"])                                     # sealed once only
        for env in ({}, dict(OWNER_ENV, GITHUB_ACTOR="claude"), dict(OWNER_ENV, GITHUB_EVENT_NAME="push"),
                    dict(OWNER_ENV, GITHUB_WORKFLOW_REF="x/.github/workflows/owner_decision.yml@refs/heads/claude/x"),
                    dict(OWNER_ENV, GITHUB_TRIGGERING_ACTOR="bot")):
            with self.assertRaises(OW.NotOwner):
                RL.change("MAX_DRAWDOWN", 0.05, "tighter", self.P["lock"], env=env)
        RL.change("MAX_DRAWDOWN", 0.05, "owner tightens it", self.P["lock"], env=OWNER_ENV)
        self.assertEqual(RL.locked(self.P["lock"])["values"]["MAX_DRAWDOWN"], 0.05)
        # until the code says 5% too, the lock and the source disagree: no order that adds risk is sent
        self.assertTrue(any("differs from the locked value" in p for p in RL.verify(lock_path=self.P["lock"])))
        self.assertFalse(self.go(lt_order())[0])


# ------------------------------------------------------------------ 2. the pause and the owner-only resume

class PauseCannotBeBypassed(Sandbox):
    def test_drawdown_pauses_the_account_and_it_stays_paused(self):
        ok, why = self.go(dt_order(equity=91000.0), )
        self.assertFalse(ok)
        self.assertIn("PAUSED", why)
        self.assertTrue(PA.status("day-trader", self.P["pauses"])["paused"])
        ok, why = self.go(dt_order(equity=100000.0))                   # the loss recovered: still paused
        self.assertFalse(ok)
        self.assertIn("Only the owner resumes it", why)
        self.assertFalse(PA.status("long-term", self.P["pauses"])["paused"])   # the other account is not paused by it
        self.assertTrue(self.go(lt_order())[0])

    def test_daily_loss_pauses_the_day_trader(self):
        ok, why = self.go(dt_order(equity=97900.0))                    # -2.1% since yesterday's close
        self.assertFalse(ok)
        self.assertIn("today", why)
        self.assertEqual(json.loads(self.P["pauses"].read_text().splitlines()[0])["data"]["limit"], "MAX_DAILY_LOSS")

    def test_long_term_drawdown_pauses_the_long_term_account(self):
        ok, why = self.go(lt_order(equity=74000.0))
        self.assertFalse(ok)
        self.assertTrue(PA.status("long-term", self.P["pauses"])["paused"])

    def test_deleting_the_halt_file_does_not_resume(self):
        self.P["halt"].write_text(json.dumps({"halted": True, "reason": "drawdown limit hit", "at": "2031-03-04T15:00:00"}))
        RG.sync_legacy(self.P)
        self.P["halt"].unlink()                                         # an agent deletes state/halt.json
        self.assertTrue(PA.status("day-trader", self.P["pauses"])["paused"])
        (self.state / "runs.json").write_text(json.dumps({"runs": [], "halted": True}))
        RG.sync_legacy(self.P)
        (self.state / "runs.json").write_text(json.dumps({"runs": [], "halted": False}))   # flips the long-term halt
        ok, why = self.go(lt_order())
        self.assertFalse(ok)
        self.assertIn("PAUSED", why)

    def test_a_forged_or_damaged_pause_log_does_not_resume(self):
        PA.pause("long-term", "test", "test", self.P["pauses"], limit="MAX_DRAWDOWN_HALT_LONG_TERM")
        PA._log(self.P["pauses"]).append("resume", "RESUME-00002", {"account": "long-term", "reason": "agent"}, "forged")
        st = PA.status("long-term", self.P["pauses"])
        self.assertTrue(st["paused"])                                   # a resume without the owner's run is ignored
        self.assertTrue(st["problems"])
        lines = self.P["pauses"].read_text().splitlines()
        self.P["pauses"].write_text(lines[1] + "\n")                    # removing the pause record breaks the chain
        self.assertTrue(PA.status("long-term", self.P["pauses"])["paused"])
        self.assertTrue(PA.status("day-trader", self.P["pauses"])["paused"])
        self.assertFalse(self.go(lt_order())[0])

    def test_truncating_a_log_is_caught_against_the_committed_copy(self):
        base = "a\nb\nc\n"
        self.assertEqual(RG.append_only_problems("x.jsonl", base, base + "d\n"), [])
        self.assertTrue(RG.append_only_problems("x.jsonl", base, "a\nb\n"))
        self.assertTrue(RG.append_only_problems("x.jsonl", base, ""))
        self.assertTrue(RG.append_only_problems("x.jsonl", base, "a\nX\nc\nd\n"))

    def test_only_the_owner_resumes(self):
        (self.state / "equity.csv").write_text("date,equity\n2026-12-01,100000\n")    # history before the resume day
        self.assertFalse(self.go(lt_order(equity=74000.0))[0])
        for env in ({}, dict(OWNER_ENV, GITHUB_ACTOR="claude[bot]"), dict(OWNER_ENV, GITHUB_ACTIONS="false")):
            with self.assertRaises(OW.NotOwner):
                PA.resume("long-term", "agent", self.P["pauses"], env=env, root=self.root)
        (self.state / "runs.json").write_text(json.dumps({"runs": [], "halted": True}))
        rec = PA.resume("long-term", "reviewed the account", self.P["pauses"], env=OWNER_ENV, root=self.root)
        self.assertEqual(rec["data"]["run"]["run_id"], "4242")
        self.assertFalse(json.loads((self.state / "runs.json").read_text())["halted"])
        self.assertFalse(PA.status("long-term", self.P["pauses"])["paused"])
        # after the resume the drawdown is measured from the resume on, not from the old peak
        self.assertTrue(self.go(lt_order(equity=74000.0))[0])

    def test_run_py_resume_is_refused_outside_the_owner_run(self):
        import run
        with unittest.mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "", "GITHUB_EVENT_NAME": ""}):
            self.assertEqual(run.cmd_resume(type("A", (), {"reason": "agent"})()), 1)

    def test_orders_that_only_reduce_risk_always_go(self):
        self.go(lt_order(equity=74000.0))                               # paused
        self.assertTrue(self.go(lt_order(side="sell", held_qty=5, qty=5))[0])
        self.assertTrue(self.go(lt_order(symbol="SGOV", cash_equivalent=True))[0])
        self.P["lock"].write_text("")                                   # even with the lock broken
        self.assertTrue(self.go(lt_order(side="sell", held_qty=5, qty=2))[0])


# ------------------------------------------------------------------ 3. fixed exposure limits

class ExposureLimits(Sandbox):
    def setUp(self):
        super().setUp()
        AL._log(self.P["approvals"])                                    # day trader on paper with an approved strategy
        eid = self.add_passing_experiment("orb-pair", 9)
        pid = AL.propose("day-trader", "orb-pair@v9", [eid], "test", "test", self.P["approvals"], root=self.root)["id"]
        AL.decide(pid, "approve", "test", self.P["approvals"], env=OWNER_ENV)
        self.set_config("day-trader", "paper", ["orb-pair@v9"])

    def test_day_trader_per_order_and_total_risk(self):
        self.assertTrue(self.go(dt_order(qty=50, price=500, stop=490))[0])             # $500 risk: at the limit
        ok, why = self.go(dt_order(qty=51, price=500, stop=490))
        self.assertFalse(ok)
        self.assertIn("position size", why)
        ok, why = self.go(dt_order(qty=40), open_positions=[{"symbol": "QQQ", "risk": 4700.0}])
        self.assertFalse(ok)
        self.assertIn("total risk", why)
        self.assertFalse(self.go(dt_order(stop=None))[0])                             # risk unmeasurable: refused

    def test_long_term_position_and_total_exposure(self):
        self.assertTrue(self.go(lt_order(weight_after=0.8))[0])
        self.assertFalse(self.go(lt_order(weight_after=0.81))[0])
        self.assertFalse(self.go(lt_order(gross_after=1.05))[0])
        self.assertFalse(self.go(lt_order(weight_after=None))[0])

    def test_every_refusal_is_logged_with_its_limit_and_shown(self):
        self.go(lt_order(weight_after=0.95))
        t = RG.last_triggers(self.root)
        self.assertIn("MAX_SINGLE_ASSET", t)
        row = next(r for r in RG.limits_table(self.root) if r["limit"] == "MAX_SINGLE_ASSET")
        self.assertEqual(row["shown"], "80% of the account")
        self.assertIsNotNone(row["last_triggered"])
        self.assertTrue(LC.Log(self.P["triggers"]).verify()[0])


# ------------------------------------------------------------------ 4. evidence pipeline and the owner's approval list

class ApprovalCannotBeBypassed(Sandbox):
    def test_no_passing_evidence_means_refused_forever(self):
        bad = self.add_passing_experiment("weak", 1, verdict="rejected")
        r = AL.propose("day-trader", "weak@v1", [bad, "no-such-protocol"], "test", "test", self.P["approvals"], root=self.root)
        self.assertEqual(r["status"], "refused")
        with self.assertRaises(PermissionError):
            AL.decide(r["id"], "approve", "owner", self.P["approvals"], env=OWNER_ENV)
        other = self.add_passing_experiment("other", 1)
        self.assertEqual(AL.propose("day-trader", "weak@v1", [other], "", "t", self.P["approvals"], root=self.root)["status"],
                         "refused")                                        # evidence for a different strategy

    def test_only_the_owner_approves(self):
        eid = self.add_passing_experiment("good", 2)
        pid = AL.propose("day-trader", "good@v2", [eid], "test", "test", self.P["approvals"], root=self.root)["id"]
        self.assertIsNone(AL.approved("day-trader", "good@v2", self.P["approvals"], self.root))   # pending is not approved
        with self.assertRaises(OW.NotOwner):
            AL.decide(pid, "approve", "agent", self.P["approvals"], env={})
        AL._log(self.P["approvals"]).append("decision", f"D-{pid}", {"proposal": pid, "decision": "approve",
                                                                     "reason": "forged"}, "forged")
        self.assertIsNone(AL.approved("day-trader", "good@v2", self.P["approvals"], self.root))
        self.assertTrue(AL.verify(self.P["approvals"], self.root))

    def test_owner_approval_after_evidence_lets_the_strategy_trade(self):
        eid = self.add_passing_experiment("good", 2)
        pid = AL.propose("day-trader", "good@v2", [eid], "test", "test", self.P["approvals"], root=self.root)["id"]
        self.set_config("day-trader", "paper", ["good@v2"])
        ok, why = self.go(dt_order(strategy="good@v2", qty=20))
        self.assertFalse(ok)
        self.assertIn("no owner approval", why)
        AL.decide(pid, "approve", "evidence reviewed", self.P["approvals"], env=OWNER_ENV)
        self.assertEqual(AL.decision(pid, self.P["approvals"])["status"], "approved")
        self.assertTrue(self.go(dt_order(strategy="good@v2", qty=20))[0])
        self.assertIsNone(AL.approved("long-term", "good@v2", self.P["approvals"], self.root))   # per bot

    def test_a_hand_written_passing_proposal_is_caught(self):
        AL._log(self.P["approvals"]).append("proposal", "SA-0001", {
            "kind": "strategy", "bot": "day-trader", "strategy": "fake@v1", "status": "pending", "by": "agent",
            "evidence": [{"id": "loop:fake@v1:0", "passed": True}]}, "forged")
        self.assertTrue(any("does not pass" in p for p in AL.verify(self.P["approvals"], self.root)))
        AL.decide("SA-0001", "approve", "owner did not see the forgery", self.P["approvals"], env=OWNER_ENV)
        self.assertIsNone(AL.approved("day-trader", "fake@v1", self.P["approvals"], self.root))

    def test_a_rejected_strategy_cannot_trade(self):
        eid = self.add_passing_experiment("good", 3)
        pid = AL.propose("day-trader", "good@v3", [eid], "", "t", self.P["approvals"], root=self.root)["id"]
        AL.decide(pid, "reject", "no", self.P["approvals"], env=OWNER_ENV)
        self.assertIsNone(AL.approved("day-trader", "good@v3", self.P["approvals"], self.root))
        with self.assertRaises(ValueError):
            AL.decide(pid, "approve", "again", self.P["approvals"], env=OWNER_ENV)                 # decided once

    def test_a_pass_the_overfitting_audit_has_not_cleared_cannot_be_approved(self):
        """With the overfitting audit merged (PR 68), a loop pass that the audit has not cleared is refused."""
        eid = self.add_passing_experiment("unaudited", 2, audited=False)
        pid = AL.propose("day-trader", "unaudited@v2", [eid], "", "t", self.P["approvals"], root=self.root)["id"]
        with self.assertRaises(PermissionError):
            AL.decide(pid, "approve", "t", self.P["approvals"], env=OWNER_ENV)
        self.assertIsNone(AL.approved("day-trader", "unaudited@v2", self.P["approvals"], self.root))

    def test_grandfathered_core_runs_only_on_the_long_term_account(self):
        self.assertEqual(AL.approved("long-term", "core@v1", self.P["approvals"], self.root)["status"], "grandfathered")
        self.assertIsNone(AL.approved("day-trader", "core@v1", self.P["approvals"], self.root))
        self.assertTrue(self.go(lt_order())[0])

    def test_hand_editing_the_strategy_config_is_refused(self):
        cfg = json.loads(self.P["config"].read_text())
        cfg["bots"]["day-trader"] = {"mode": "paper", "active": ["orb-pair@v9"], "shadow": []}
        self.P["config"].write_text(json.dumps(cfg))                    # no activation record
        ok, why = self.go(dt_order())
        self.assertFalse(ok)
        self.assertIn("changed outside bot.strategy_config", why)

    def test_activation_needs_the_approval_list_as_well_as_the_grant(self):
        from bot.reality import approvals as AP
        cfg, ap = self.root / "cfg.json", self.root / "grants.jsonl"
        SC.activate("day-trader", "no-trade", why="t", approval="t", path=cfg, approvals_path=ap,
                    approval_list_path=self.P["approvals"])
        with self.assertRaises(PermissionError) as e:
            SC.activate("day-trader", "paper", active=["new@v1"], why="t", approval="t", path=cfg, approvals_path=ap,
                        approval_list_path=self.P["approvals"])
        self.assertIn("approval list", str(e.exception))
        self.assertEqual(SC.get("day-trader", cfg)["mode"], "no-trade")
        eid = self.add_passing_experiment("new", 1)
        pid = AL.propose("day-trader", "new@v1", [eid], "", "t", self.P["approvals"], root=self.root)["id"]
        with unittest.mock.patch.object(AL, "ROOT", self.root):          # the evidence is read from the sandbox
            AL.decide(pid, "approve", "ok", self.P["approvals"], env=OWNER_ENV)
            with self.assertRaises(AP.NotApproved):                     # the owner's grant is still needed as well
                SC.activate("day-trader", "paper", active=["new@v1"], why="t", approval="t", path=cfg, approvals_path=ap,
                            approval_list_path=self.P["approvals"])

    def test_the_owners_exception_covers_one_strategy_on_one_paper_bot(self):
        self.assertEqual([(x["bot"], x["strategy"]) for x in AL.OWNER_EXCEPTIONS],
                         [("day-trader", "orb-pair@v1"), ("day-trader", "learning-lab@v1"), ("themes", "learning-swing@v1")])
        ok = lambda bot, s: AL.approved(bot, s, self.P["approvals"], self.root)                      # noqa: E731
        self.assertEqual(ok("day-trader", "orb-pair@v1")["status"], "owner-exception")
        for bot, s in (("day-trader", "skill-pack@v1"), ("day-trader", "orb-pair@v2"), ("long-term", "orb-pair@v1")):
            self.assertIsNone(ok(bot, s), (bot, s))
        from tools.golive import approvals as GA
        view = types.SimpleNamespace(is_approved=lambda b, v: ok(b, v))
        self.assertFalse(GA.strategy_approved("day-trader", "orb-pair@v1", AL=view)["approved"])        # never counts towards go-live

    def test_an_exception_without_the_owners_words_is_not_in_force(self):
        x = dict(AL.OWNER_EXCEPTIONS[0], id="OX-T", strategy="new-idea@v1")
        for words, want in (("", False), ("yes, go", True)):
            with unittest.mock.patch.object(AL, "OWNER_EXCEPTIONS", [dict(x, approved=words)]):
                self.assertEqual(bool(AL.approved("day-trader", "new-idea@v1", self.P["approvals"], self.root)), want)

    def test_the_exception_waives_the_evidence_and_no_limit(self):
        self.set_config("day-trader", "paper", ["orb-pair@v1"])
        o = dt_order(strategy="orb-pair@v1")
        self.assertEqual(self.go(o), (True, ""))
        self.assertIn("position size", self.go(dict(o, qty=60))[1])                                    # $600 at risk
        self.assertIn("total risk", self.go(o, open_positions=[{"symbol": "QQQ", "side": "buy", "risk": 4950}])[1])
        self.assertIn("not an active paper strategy", self.go(dict(o, strategy="skill-pack@v1"))[1])
        with unittest.mock.patch.object(AL, "OWNER_EXCEPTIONS", []):                                    # entry deleted = off
            self.assertIn("no owner approval", self.go(o)[1])
        self.set_config("day-trader", "no-trade", [])
        self.assertIn("not an active paper strategy", self.go(o)[1])                                    # switched off
        self.set_config("day-trader", "paper", ["orb-pair@v1"])
        self.assertIn("PAUSED", self.go(dict(o, equity=97000.0))[1])                                    # a 3% day still stops it

    def test_a_rejection_on_the_list_beats_the_exception(self):
        eid = self.add_passing_experiment("orb-pair", 1)
        pid = AL.propose("day-trader", "orb-pair@v1", [eid], "", "t", self.P["approvals"], root=self.root)["id"]
        with unittest.mock.patch.object(AL, "ROOT", self.root):
            AL.decide(pid, "reject", "stop it", self.P["approvals"], env=OWNER_ENV)
        self.assertIsNone(AL.approved("day-trader", "orb-pair@v1", self.P["approvals"], self.root))


# ------------------------------------------------------------------ 5. owner runs, wiring, workflow

class OwnerRunsAndWiring(Sandbox):
    def test_github_confirms_the_owner_run(self):
        run = {"run_id": "4242", "repository": "the-owner/repo"}
        good = {"path": ".github/workflows/owner_decision.yml", "event": "workflow_dispatch", "head_branch": "main",
                "actor": {"login": "the-owner"}, "triggering_actor": {"login": "the-owner"}}
        self.assertEqual(OW.check_run(run, "the-owner", fetch=lambda p: good), [])
        for k, v in (("path", ".github/workflows/other.yml"), ("event", "push"), ("head_branch", "claude/x"),
                     ("triggering_actor", {"login": "claude"})):
            self.assertTrue(OW.check_run(run, "the-owner", fetch=lambda p, k=k, v=v: dict(good, **{k: v})), k)
        self.assertTrue(OW.check_run({}, "the-owner", fetch=lambda p: good))

    def test_the_bots_call_the_guard_before_the_risk_officer(self):
        from bot import cro_gate as G
        called = []
        with unittest.mock.patch("tools.fb46.cro.gate", side_effect=lambda *a, **k: called.append(1)):
            ok, why, rec = G.check(lt_order(weight_after=0.95), self.state, {"config": self.P["config"]}, True, log=False)
        self.assertFalse(ok)
        self.assertIn("locked risk layer", why)
        self.assertEqual(called, [])

    def test_owner_workflow_is_locked_to_the_owner_on_main(self):
        wf = (ROOT / ".github" / "workflows" / "owner_decision.yml").read_text()
        self.assertIn("workflow_dispatch", wf)
        self.assertIn("github.actor == github.repository_owner", wf)
        self.assertIn("github.triggering_actor == github.repository_owner", wf)
        self.assertIn("github.ref == 'refs/heads/main'", wf)
        self.assertIn("environment: owner", wf)
        self.assertNotIn("schedule", wf)
        never = (ROOT / "CLAUDE.md").read_text().split("## Map")[0]
        self.assertIn("Owner decision", never)                          # agents never run it (CLAUDE.md, Never list)

    def test_the_real_layer_is_intact(self):
        with unittest.mock.patch.object(LC, "STATE", self.saved):       # the repository's activation records, not the sandbox's
            self.assertEqual(RG.check(), [])
        self.assertEqual(AL.verify(), [])


if __name__ == "__main__":
    unittest.main()
