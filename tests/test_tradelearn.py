"""Learning from the bots' own paper trades (tools/tradelearn, PLAYBOOK section 30)."""
import json
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from bot.learn import core as LC
from tools.tradelearn import analyse as A
from tools.tradelearn import dashboard as DB
from tools.tradelearn import note as N
from tools.tradelearn import proposals as P
from tools.tradelearn import record as R
from tools.tradelearn import regime as RG

ROOT = Path(__file__).resolve().parents[1]
REG = {"method": "R1", "as_of": "2026-12-01", "volatility": "high", "trend": "up", "strength": "range", "rates": "flat", "stress": "calm"}


def _journal(tmp: Path) -> LC.Log:
    J = LC.Log(tmp / "journal.jsonl")
    did = "DT-2026-12-02-orb-pair-SPY-1450"
    J.append("decision", did, {
        "bot": "day-trader", "strategy": "orb-pair", "version": "orb-pair@v1", "action": "enter", "side": "LONG", "qty": 100,
        "instrument": {"ticker": "SPY"}, "planned": {"stop": 99.0, "target": 103.0, "risk_usd": 100.0},
        "decision_ts": "2026-12-02T14:50:00Z", "decision_ts_quality": "logged", "thesis": "breakout", "regime": REG,
        "evidence": {"orb": {"evidence": {"mine": {"symbol": "SPY", "range": [99, 100], "break": {"bar": "09:45", "side": "buy"}}}}},
        "portfolio": {"equity_prev_close": 100000.0, "same_direction_before": 0}}, "test")
    J.append("outcome", f"{did}~OUT", {"status": "closed", "entry_price": 100.0, "entry_ts": "2026-12-02T14:50:00Z", "exit_price": 102.0,
                                      "exit_ts": "2026-12-02T16:00:00Z", "exit_date": "2026-12-02", "how": "hit target", "pnl_usd": 200.0,
                                      "r": 2.0, "carried_overnight": False, "holding_minutes": 70,
                                      "costs": {"entry_bp": 3.0, "exit_bp": 4.0, "cost_r": 0.07}}, "test", ref=did)
    J.append("review", f"{did}~REV-RV1", {"grid": "sound decision / good outcome", "mistakes": []}, "test", ref=did)
    # a shadow entry with its replayed outcome, and a skipped candidate with its replay
    sid = "DT-SHADOW-2026-12-03-orb-pair-QQQ-100000"
    J.append("decision", sid, {"bot": "day-trader", "strategy": "orb-pair", "version": "orb-pair@v1", "action": "shadow-enter",
                               "side": "SHORT", "instrument": {"ticker": "QQQ"}, "planned": {"qty": 10}, "decision_ts": "2026-12-03T15:00:00Z",
                               "regime": None}, "test")
    J.append("shadow_outcome", f"{sid}~SHADOW", {"outcome": "neither", "entry": 600.0, "exit": 590.0, "r": 0.8}, "test", ref=sid)
    kid = "SK-2026-12-03-DIS-1035"
    J.append("decision", kid, {"bot": "day-trader", "strategy": "skill-pack", "version": "skill-pack@v1", "action": "skip",
                               "side": "LONG", "instrument": {"ticker": "DIS"}, "planned": {"entry": 100.0}, "skip_reason": "time machine",
                               "decision_ts": "2026-12-03T15:35:00Z", "evidence": {"news": [], "time_machine": {"p_target": 0.25}}}, "test")
    J.append("forecast_outcome", f"FC-{kid}~OUT", {"outcome": "stop", "r": -1.0}, "test", ref=f"FC-{kid}")
    return J


def _trade(i, feat_val, r, klass="paper", day="2026-11-10", bot="day-trader"):
    return {"trade": f"T{i}", "class": klass, "bot": bot, "strategy": "orb-pair", "symbol": "SPY", "day": day,
            "exit": {"date": day}, "outcome": {"metric": "R", "value": r, "pnl_usd": r * 100},
            "features": {"strategy": "orb-pair", "regime trend": feat_val}, "after_entry": {"exit": "stop" if r < 0 else "target"},
            "regime": {"parts": {"trend": feat_val}}, "rules": {"rule_breaks": []}, "size": {"risk_pct_equity": 0.005},
            "slippage": None, "missing": []}


class Recorder(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.J = _journal(self.tmp)
        self.T = LC.Log(self.tmp / "trades.jsonl")

    def test_full_record_of_a_paper_trade(self):
        R.run(self.J, self.T)
        t = self.T.view("DT-2026-12-02-orb-pair-SPY-1450")["data"]
        for k in ("signal", "reason", "entry", "exit", "size", "slippage", "regime", "outcome", "rules", "features", "missing"):
            self.assertIn(k, t)
        self.assertEqual(t["class"], "paper")
        self.assertEqual(t["entry"]["price"], 100.0)
        self.assertEqual(t["exit"]["price"], 102.0)
        self.assertEqual(t["size"]["risk_pct_equity"], 0.001)
        self.assertEqual(t["slippage"]["round_trip_bp"], 7.0)
        self.assertEqual(t["slippage"]["excess_bp"], 5.0)
        self.assertEqual(t["outcome"]["result"], "win")
        self.assertIn("broke its opening range", t["signal"]["what_fired"])
        self.assertEqual(t["regime"]["parts"]["trend"], "up")
        self.assertEqual(t["features"]["session"], "09:30-10:30 NY")

    def test_classes_are_kept_apart(self):
        R.run(self.J, self.T)
        cls = {t["trade"]: t["class"] for t in R.all_trades(self.T)}
        self.assertEqual(cls["DT-SHADOW-2026-12-03-orb-pair-QQQ-100000"], "shadow")
        self.assertEqual(cls["SK-2026-12-03-DIS-1035"], "counterfactual")

    def test_idempotent_and_amended_never_rewritten(self):
        R.run(self.J, self.T)
        n = len(self.T.load())
        self.assertEqual(R.run(self.J, self.T)["added"], 0)
        self.assertEqual(len(self.T.load()), n)
        self.J.amend("DT-2026-12-02-orb-pair-SPY-1450~OUT", {"pnl_usd": 150.0}, "fill check", "test")
        self.J._recs = None
        out = R.run(self.J, LC.Log(self.T.path))
        self.assertEqual(out["amended"], 1)
        T2 = LC.Log(self.T.path)
        self.assertTrue(T2.verify()[0])
        v = T2.view("DT-2026-12-02-orb-pair-SPY-1450")
        self.assertEqual(v["data"]["outcome"]["pnl_usd"], 150.0)
        self.assertEqual(v["original"]["outcome"]["pnl_usd"], 200.0)

    def test_rule_breaks_found(self):
        dec = {"planned": {}, "evidence": {}}
        rv = {"mistakes": [{"category": "execution", "kind": "position carried overnight", "evidence": "x"},
                           {"category": "execution", "kind": "slippage", "evidence": "y"}]}
        out = R._rules(dec, rv, {"verdict": "does not follow its rule: late"}, 0.02, True)
        self.assertEqual(len(out["rule_breaks"]), 3)
        self.assertEqual(out["review_slippage"], ["slippage: y"])

    def test_regime_provider_placeholder(self):
        mod = types.ModuleType("tl_fake_regime")
        mod.regime_at = lambda day: {"label": "bull quiet", "parts": {"state": "bull"}}
        with mock.patch.dict(sys.modules, {"tl_fake_regime": mod}), mock.patch.object(RG, "PROVIDERS", ["tl_fake_regime:regime_at"]):
            self.assertEqual(RG.regime_at("2026-12-02")["label"], "bull quiet")
        with mock.patch.object(RG, "PROVIDERS", ["no_such_module:x"]):
            self.assertIn("stored", RG.regime_at("2026-12-02", REG)["source"])


class Analysis(unittest.TestCase):
    def test_a_real_pattern_becomes_a_candidate(self):
        ts = [_trade(i, "down", -1.0 + (i % 3) * 0.1) for i in range(25)] + [_trade(100 + i, "up", 1.0 - (i % 3) * 0.1) for i in range(25)]
        a = A.analyse(ts, "2026-W46")
        c = [x for x in a["candidates"] if x["value"] == "down"]
        self.assertEqual(len(c), 1)
        self.assertLess(c[0]["p_holm"], A.ALPHA)
        self.assertEqual(a["groups"]["paper day-trader"]["losers_had"][0]["value"], "down")

    def test_small_groups_get_no_verdict(self):
        ts = [_trade(i, "down", -1.0) for i in range(8)] + [_trade(100 + i, "up", 1.0) for i in range(8)]
        a = A.analyse(ts, "2026-W46")
        self.assertEqual(a["candidates"], [])
        self.assertTrue(all(t["verdict"].startswith("no verdict") for t in a["tests"]))

    def test_classes_never_mixed(self):
        ts = [_trade(i, "down", -1.0) for i in range(25)] + [_trade(100 + i, "up", 1.0, klass="shadow") for i in range(25)]
        a = A.analyse(ts, "2026-W46")
        self.assertEqual(set(a["groups"]), {"paper day-trader", "shadow day-trader"})
        self.assertEqual(a["candidates"], [])

    def test_week_bounds(self):
        self.assertEqual(A.week_bounds("2026-W50"), ("2026-12-07", "2026-12-13"))
        from datetime import date
        self.assertEqual(A.last_full_week(date(2026, 12, 19)), "2026-W51")
        self.assertEqual(A.last_full_week(date(2026, 12, 14)), "2026-W50")


class Proposals(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.L = LC.Log(self.tmp / "proposals.jsonl")
        fw = mock.patch.object(P, "FORWARD", self.tmp / "forward")     # tests never write into the repository's state
        fw.start()
        self.addCleanup(fw.stop)
        ts = [_trade(i, "down", -1.0 + (i % 3) * 0.1) for i in range(25)] + [_trade(100 + i, "up", 1.0 - (i % 3) * 0.1) for i in range(25)]
        self.cands = A.analyse(ts, "2026-W46")["candidates"]

    def test_acceptance_written_before_any_stage_and_no_duplicates(self):
        made = P.propose(self.cands, "2026-W46", 10, self.L)
        self.assertEqual(len(made), 1)
        rec = self.L.load()[0]
        self.assertEqual(rec["kind"], "proposal")
        self.assertIn("forward", rec["data"]["acceptance"]["data"])
        self.assertEqual(P.propose(self.cands, "2026-W47", 12, self.L), [])

    def _forward(self, n=40):
        return [_trade(500 + i, "down" if i % 2 else "up", (-1.0 if i % 2 else 1.0), day=f"2099-01-{1 + i % 28:02d}") for i in range(n)]

    def _gates(self, trades, modules=None):
        with mock.patch.object(P, "stage_memory", return_value=("PASS", "ok")), \
                mock.patch.dict(sys.modules, modules or {}):
            reg = self.tmp / "registry.jsonl"
            return P.run_gates(trades, self.L, registry_path=reg), reg

    def test_pending_is_never_a_pass(self):
        P.propose(self.cands, "2026-W46", 10, self.L)
        out, _ = self._gates([])
        self.assertTrue(out[0]["status"].startswith("OPEN"))
        self.assertEqual(out[0]["stages"]["evidence"]["state"], "PENDING")
        self.assertIn("forward trades", out[0]["stages"]["evidence"]["why"])

    def test_only_forward_trades_count(self):
        P.propose(self.cands, "2026-W46", 10, self.L)
        p = list(P.fold(self.L).values())[0]
        old = [_trade(i, "down", -1.0) for i in range(50)]          # before the proposal: never used to test it
        self.assertEqual(P.forward_trades(p, old), [])
        self.assertEqual(len(P.forward_trades(p, self._forward())), 40)

    def test_evidence_runs_on_the_registry_and_stays_closed_without_audit_and_gate(self):
        P.propose(self.cands, "2026-W46", 10, self.L)
        with mock.patch.object(P, "_module", side_effect=lambda name: None):
            out, reg = self._gates(self._forward())
        ev = out[0]["stages"]["evidence"]
        self.assertTrue(reg.exists(), ev)
        self.assertIn("protocol_id", ev)
        self.assertNotEqual(out[0]["status"].split(":")[0], "PASSED ALL STAGES")

    def test_all_stages_pass_only_with_audit_and_gate(self):
        P.propose(self.cands, "2026-W46", 10, self.L)
        ov = types.SimpleNamespace(audit=lambda r: {"passed": True, "verdict": "no sign of overfitting"})
        gt = types.SimpleNamespace(check=lambda c: {"verdict": "pass", "key": "x@v2", "reasons": []})
        mods = {"tools.loop.overfit": ov, "tools.gate": gt}
        with mock.patch.object(P, "stage_evidence", return_value=("PASS", "verdict pass", {"protocol_id": "abc"})), \
                mock.patch.object(P, "_module", side_effect=lambda name: mods.get(name)):
            out, _ = self._gates(self._forward())
        self.assertTrue(out[0]["status"].startswith("PASSED ALL STAGES"))
        self.assertIn("Claude 3", out[0]["status"])

    def test_failed_audit_rejects(self):
        P.propose(self.cands, "2026-W46", 10, self.L)
        ov = types.SimpleNamespace(audit=lambda r: {"passed": False, "verdict": "overfit", "flags": ["PBO 0.7"]})
        with mock.patch.object(P, "stage_evidence", return_value=("PASS", "verdict pass", {"protocol_id": "abc"})), \
                mock.patch.object(P, "_module", side_effect=lambda name: {"tools.loop.overfit": ov}.get(name)):
            out, _ = self._gates(self._forward())
        self.assertEqual(out[0]["status"], "REJECTED AT OVERFIT")
        self.assertTrue(self.L.verify()[0])

    def test_unchanged_stage_writes_nothing(self):
        P.propose(self.cands, "2026-W46", 10, self.L)
        self._gates([])
        n = len(LC.Log(self.L.path).load())
        self.L = LC.Log(self.L.path)
        self._gates([])
        self.assertEqual(len(LC.Log(self.L.path).load()), n)


class Safety(unittest.TestCase):
    def test_no_orders_strategy_switches_or_limits(self):
        code = "\n".join(f.read_text() for f in (ROOT / "tools" / "tradelearn").glob("*.py"))
        for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "strategy_config", "halt.json", "kill.json",
                  "off_switch", "live_trading_confirmed"):
            self.assertFalse(w in code, w)


class Views(unittest.TestCase):
    def test_panel_without_and_with_data(self):
        self.assertIn("No weekly analysis yet", DB.panel({}))
        s = {"week": "2026-W50", "proposals": [{"id": "TL-P-0001", "rule_text": "skip <x>", "status": "OPEN: waiting at evidence",
                                                "stages": {"memory": {"state": "PASS"}}}], "watch": [], "kpi": {}}
        h = DB.panel(s)
        self.assertIn("TL-P-0001", h)
        self.assertIn("skip &lt;x&gt;", h)
        self.assertIn("memory: PASS", h)

    def test_loop_dashboard_shows_the_panel(self):
        from tools.loop import dashboard as LD
        out = Path(tempfile.mkdtemp()) / "d.html"
        LD.write({}, out)
        self.assertIn('id="trade-lessons"', out.read_text())

    def test_note_links_resolve_and_states_rule(self):
        ts = [_trade(i, "down", -1.0) for i in range(8)] + [_trade(100 + i, "up", 1.0) for i in range(8)]
        a = A.analyse(ts, "2026-W46")
        a["missing"] = {}
        txt = N.weekly(a, {}, [], {"added": 16}, "2026-11-21T08:00:00Z")
        self.assertIn("no new rules", txt)
        names = {p.stem for p in ROOT.rglob("*.md")} | {"00 - Trade Lessons"}
        for link in re.findall(r"\[\[([^\]|#]+)", txt):
            if link not in ("Research",):
                self.assertIn(link, names, link)


if __name__ == "__main__":
    unittest.main()
