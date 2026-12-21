"""Tests for Financial Brain 46.0 (tools/fb46). Synthetic inputs are labelled; risk-gate and kill-switch tests run in
temporary folders and never touch state/halt.json, the owner's off switch or the real kill file."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from tools.fb46 import audit as AU, cio, common as K, cro, dataq as Q, health as H, lab as LAB, leaderboard as LB  # noqa: E402

LIMITS = "---\nmode: alpaca-paper\nmax_single_asset: 0.80\ncost_bps: 10\nlive_trading_confirmed: false\n---\n"


def sandbox(mode="paper-on", live=False):
    d = Path(tempfile.mkdtemp())
    (d / "state").mkdir()
    (d / "data").mkdir()
    (d / "data" / "history.csv").write_text("symbol,date,open,close,adjclose\n")
    (d / "02 - Risk Limits.md").write_text(LIMITS.replace("alpaca-paper", "alpaca-live") if live else LIMITS)
    cfg = {"paper_only": True, "bots": {"day-trader": {"mode": "paper" if mode == "paper-on" else "no-trade",
                                                       "active": ["orb-pair@v1"] if mode == "paper-on" else [], "shadow": []}}}
    (d / "state" / "strategy_config.json").write_text(json.dumps(cfg))
    return d


ORDER = {"bot": "day-trader", "symbol": "SPY", "side": "buy", "qty": 40, "price": 700.0, "stop": 690.0, "strategy": "orb-pair@v1",
         "equity": 98000.0, "time": "2026-12-08T15:00:00Z", "data_as_of": "2026-12-07", "mode": "paper"}   # SYNTHETIC order


def gate(order, d, positions=None):
    return cro.gate(order, state=d / "state", root=d, data_report={"series": []}, open_positions=positions)["payload"]


class Envelope(unittest.TestCase):
    def test_record_needs_sources(self):
        with self.assertRaises(ValueError):
            K.record("analytical_finding", "x", {}, [], [], "v", "VALIDATED CALCULATION", [], [])
        r = K.record("analytical_finding", "x", {}, ["s"], [], "v", "UNVERIFIED", [], [])
        self.assertEqual(K.check(r), [])

    def test_hash_chain_detects_tampering(self):
        p = Path(tempfile.mkdtemp()) / "j.jsonl"
        for i in range(3):
            K.chain_append(p, {"n": i})
        self.assertEqual(K.chain_verify(p), (True, "intact"))
        rows = p.read_text().splitlines()
        rows[1] = rows[1].replace('"n": 1', '"n": 9')
        p.write_text("\n".join(rows) + "\n")
        self.assertFalse(K.chain_verify(p)[0])


class RiskGate(unittest.TestCase):
    def test_clean_order_is_approved(self):
        p = gate(ORDER, sandbox())
        self.assertTrue(p["decision"].startswith("APPROVE"), p["failed"])

    def test_inactive_strategy_is_rejected(self):
        p = gate(ORDER, sandbox("no-trade"))
        self.assertEqual(p["decision"], "REJECT")
        self.assertIn("Approved strategy active", p["failed"])

    def test_oversized_order(self):
        p = gate({**ORDER, "qty": 100}, sandbox())                  # risk 1,000 USD > 500
        self.assertIn("Position size within limits", p["failed"])

    def test_correlated_same_direction_budget(self):
        p = gate(ORDER, sandbox(), positions=[{"symbol": "QQQ", "side": "buy", "risk": 450}])
        self.assertIn("Portfolio exposure acceptable", p["failed"])
        p = gate(ORDER, sandbox(), positions=[{"symbol": "QQQ", "side": "sell", "risk": 450}])
        self.assertNotIn("Portfolio exposure acceptable", p["failed"])

    def test_market_closed_and_late_entries(self):
        self.assertIn("Market open", gate({**ORDER, "time": "2026-12-05T15:00:00Z"}, sandbox())["failed"])     # Saturday
        self.assertIn("Market open", gate({**ORDER, "time": "2026-12-25T15:00:00Z"}, sandbox())["failed"])     # holiday
        self.assertIn("Market open", gate({**ORDER, "time": "2026-12-08T20:52:00Z"}, sandbox())["failed"])     # 15:52 NY

    def test_stale_data_and_missing_stop(self):
        self.assertIn("Market data valid", gate({**ORDER, "data_as_of": "2026-11-30"}, sandbox())["failed"])
        self.assertIn("Position size within limits", gate({**ORDER, "stop": None}, sandbox())["failed"])

    def test_live_mode_is_rejected(self):
        d = sandbox(live=True)
        p = gate(ORDER, d)
        self.assertIn("Order permitted", p["failed"])
        self.assertTrue(cro.kill_status(d / "state", d)["stopped"])


class KillSwitch(unittest.TestCase):
    def test_trip_blocks_and_recovery_is_never_automatic(self):
        d = sandbox()
        st_, root = d / "state", d
        self.assertFalse(cro.kill_status(st_, root)["stopped"])
        cro.trip("test stop", "test", st_)
        self.assertTrue(cro.kill_status(st_, root)["stopped"])
        self.assertIn("No risk rule violated (kill switches clear)", gate(ORDER, d)["failed"])
        self.assertFalse(cro.recover("why", "test", False, st_, root, triggers=[])["ok"])                # no --confirm
        self.assertFalse(cro.recover("why", "test", True, st_, root, triggers=["data failure"])["ok"])   # trigger active
        self.assertTrue(cro.recover("checked: safe", "test", True, st_, root, triggers=[])["ok"])
        self.assertFalse(cro.kill_status(st_, root)["stopped"])
        self.assertEqual(K.chain_verify(st_ / "fb46" / "kill_log.jsonl"), (True, "intact"))

    def test_existing_halt_and_off_switch_are_respected(self):
        d = sandbox()
        (d / "state" / "halt.json").write_text(json.dumps({"halted": True, "reason": "daily loss"}))
        self.assertTrue(cro.kill_status(d / "state", d)["stopped"])
        d2 = sandbox()
        (d2 / "state" / "off_switch.json").write_text("not json")                                        # unreadable = OFF
        self.assertTrue(cro.kill_status(d2 / "state", d2)["stopped"])

    def test_real_repo_has_no_active_stop_and_paper_only(self):
        ks = cro.kill_status()
        self.assertNotIn("unauthorized trading mode", " ".join(ks["reasons"]))


class Data(unittest.TestCase):
    def test_pdbc_distribution_miss_is_found(self):
        # the price file has carried the payout since 21 Dec 2026 (tools/risk42/payouts.py); the check itself is tested on
        # the prices as they were, and on a real fall of the same size that no payout explains
        import shutil
        import tempfile
        from pathlib import Path
        from unittest import mock
        from tools.risk42 import payouts as P
        flagged = lambda: any(d["fund"] == "PDBC" and d["date"] == "2026-12-03" for d in Q.proxy_divergence())  # noqa: E731
        self.assertFalse(flagged())
        with tempfile.TemporaryDirectory() as t:
            shutil.copytree(Q.ROOT / "data", Path(t) / "data", ignore=lambda d, fs: [f for f in fs if f not in Q.FILES])
            f = Path(t) / "data" / "risk42_extra.csv"
            lines = [x.split(",") for x in f.read_text().split()]
            f.write_text("\n".join(",".join([s, d, c, "adjclose" if s == "symbol" else c]) for s, d, c, _ in lines) + "\n")
            with mock.patch.object(Q, "ROOT", Path(t)):
                self.assertTrue(flagged(), "an adjusted price without the payout is found")
                P.correct_file(f, {})
                self.assertTrue(flagged(), "a real fall with no recorded payout stays refused")
                P.correct_file(f, {"PDBC": {"2026-12-03": 1.50}})
                self.assertTrue(flagged(), "a payout too small to explain the fall changes nothing")
                P.correct_file(f, {"PDBC": {"2026-12-03": 4.48708}})
                self.assertFalse(flagged())

    def test_files_have_no_duplicates_or_disorder(self):
        r = Q.run(date(2026, 12, 5))
        bad = [s for s in r["series"] if any("duplicate" in i or "out of order" in i for i in s["issues"])]
        self.assertEqual(bad, [])

    def test_calendar(self):
        self.assertEqual(Q.last_market_day(date(2026, 12, 6)), date(2026, 12, 4))
        self.assertEqual(Q.last_market_day(date(2026, 12, 25)), date(2026, 12, 24))
        self.assertEqual(H.next_cron("5 15 * * 1-5", datetime(2026, 12, 5, 16, 0, tzinfo=timezone.utc)).strftime("%a %H:%M"), "Mon 15:05")

    def test_crosscheck_flags_a_gap(self):
        res = Q.crosscheck({"SPY": [("2026-12-02", 100.0), ("2026-12-03", 110.0)]})      # SYNTHETIC: +10% vs Yahoo's real move
        self.assertEqual(res[0]["status"], "FAIL")


class Judgement(unittest.TestCase):
    def views(self, f="SUPPORTIVE", t="SUPPORTIVE", n="NEUTRAL", edge=True):
        return {"fundamental": {"stance": f}, "technical": {"stance": t}, "news": {"stance": n},
                "quant": {"stance": "SUPPORTIVE" if edge else "NEGATIVE", "validated_edge": edge}, "exposure": {"stance": "NEUTRAL"}}

    def risk(self, ok=True):
        return {"payload": {"decision": "APPROVE (paper only)" if ok else "REJECT", "failed": [] if ok else ["Approved strategy active"]}}

    def test_decision_paths(self):
        self.assertEqual(cio.decide(self.views(f="INSUFFICIENT"), self.risk())["decision"], "INSUFFICIENT EVIDENCE")
        self.assertEqual(cio.decide(self.views(f="NEGATIVE", t="NEGATIVE"), self.risk())["decision"], "REJECTED")
        self.assertEqual(cio.decide(self.views(edge=False), self.risk())["decision"], "NO TRADE")          # consensus is not proof
        self.assertEqual(cio.decide(self.views(f="SUPPORTIVE", t="NEGATIVE"), self.risk())["decision"], "ADDITIONAL EVIDENCE REQUIRED")
        self.assertEqual(cio.decide(self.views(), self.risk(False))["decision"], "NO TRADE")               # the CRO veto holds
        self.assertEqual(cio.decide(self.views(), self.risk())["decision"], "RESEARCH CANDIDATE APPROVED")

    def test_identity_audit(self):
        ev = {"a": {"id": "a", "headline": "Generali launches two funds", "summary": "", "articles": [], "materiality": "LOW",
                    "entities": [{"kind": "company", "name": "Genpact LTD", "ticker": "G", "cik": 1}]},
              "b": {"id": "b", "headline": "Costco reports November sales", "summary": "COST rose", "articles": [], "materiality": "LOW",
                    "entities": [{"kind": "company", "name": "COSTCO WHOLESALE CORP", "ticker": "COST", "cik": 2}]}}
        self.assertEqual([x["event"] for x in AU.identity_audit(ev)], ["a"])

    def test_brier(self):
        self.assertEqual(LB.brier({"target": 1, "stop": 0, "neither": 0}, "target"), 0)
        self.assertAlmostEqual(LB.brier({"target": 0, "stop": 1, "neither": 0}, "target"), 2)

    def test_forecast_needs_to_precede_outcome(self):
        J = [{"kind": "forecast_outcome", "id": "o", "ref": "f", "seq": 1, "data": {"outcome": "stop"}},
             {"kind": "forecast", "id": "f", "seq": 2, "data": {"forecaster": "x", "probabilities": {"stop": 1}, "registered_at": "t"}}]
        self.assertEqual(LB.probability_forecasts(J), [])

    def test_lab_example_is_preregistered_and_decides(self):
        v = LAB.validate_example(register=False)
        self.assertIn(v["verdict"].split(":")[0], ("KEEP THE CHAMPION", "PROMOTE (paper, owner approval still required)"))
        self.assertTrue(0 <= v["deflated_sharpe"] <= 1)
        self.assertEqual(len(LAB.registry()[0]["gates"]), 12)


class Safety(unittest.TestCase):
    def test_no_order_or_switch_writes(self):
        src = "".join(p.read_text() for p in (HERE / "tools" / "fb46").glob("*.py"))
        for bad in ("submit_order", "place_order", "/v2/orders", "run.py off", "offswitch.set", "strategy_config set"):
            self.assertNotIn(bad, src)
        self.assertNotRegex(src, r"halt\.json\"\)\.write|off_switch\.json\"\)\.write|write_json\([^)]*halt")


if __name__ == "__main__":
    unittest.main()
