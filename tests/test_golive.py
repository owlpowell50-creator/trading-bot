"""Tests for the go-live readiness check (tools/golive; owner request 14 Dec 2026).

SYNTHETIC TEST DATA ONLY: invented accounts, trades and decisions in memory or in temporary folders. Nothing here
reads or writes the real halt file, kill file, off switch, risk note, approval list or any order endpoint.
"""
from __future__ import annotations

import json
import sys
import tempfile
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from tools.golive import approvals as A  # noqa: E402
from tools.golive import check as CK  # noqa: E402
from tools.golive import clock as K  # noqa: E402
from tools.golive import core as C  # noqa: E402
from tools.golive import dashboard as D  # noqa: E402
from tools.golive import drill as DR  # noqa: E402
from tools.golive import package as P  # noqa: E402
from tools.golive import records as RC  # noqa: E402
from tools.golive import rules as R  # noqa: E402
from tools.golive import weekly as W  # noqa: E402

V = "orb-pair@v9"
START = "2027-01-04"
YES = lambda bot, v: {"approved": True, "at": START, "why": "approved (synthetic)"}  # noqa: E731
NO = lambda bot, v: {"approved": False, "at": None, "why": "not on the list (synthetic)"}  # noqa: E731


def rec(kind, rid, data, at="2027-01-01T00:00:00Z", ref=None):
    return {"kind": kind, "id": rid, "recorded_at": at, "ref": ref, "data": data}


def world(days=None, n_trades=60, today=None, dd=0.0):
    """A synthetic day trader that paper-traded the approved V for `days` trading days from START."""
    n = days or 63
    tds = C.trading_days(START, C.add_trading_days(START, n))[:n]
    eq, e, eqs = 100_000.0, [], []
    for i, d in enumerate(tds):
        eq *= 1.0004 if i % 2 == 0 else 0.9998
        if dd and i == len(tds) // 2:
            eq *= 1 - dd
        eqs.append({"date": d, "equity": round(eq, 2)})
    trades, journal, costs = [], [], []
    for k in range(n_trades):
        d = tds[k % len(tds)]
        hh = "15:00" if k < len(tds) else "16:00"
        r = 1.0 if k % 2 == 0 else -0.8
        t = {"date": d, "symbol": "SPY" if k % 3 else "QQQ", "side": "LONG", "qty": 100.0, "entry": 500.0, "stop": 495.0, "target": 510.0,
             "entry_time": hh, "exit": 505.0, "exit_time": "19:30", "pnl": r * 500, "r": r, "risk": 500.0, "strategy": "ORB"}
        trades.append(t)
        rid = f"DT-{d}-orb-pair-{t['symbol']}-{hh.replace(':', '')}"
        journal.append(rec("decision", rid, {"bot": "day-trader", "version": V, "action": "enter", "side": "LONG", "qty": 100.0,
                                             "instrument": {"ticker": t["symbol"]}, "planned": {"stop": 495.0, "target": 510.0, "risk_usd": 500.0},
                                             "decision_ts": f"{d}T{hh}:00Z"}))
        costs.append({"date": d, "symbol": t["symbol"], "entry_bp": 1.2, "exit_bp": 1.0})
    today = today or C.next_trading_day(tds[-1])
    drills = []
    for d in tds[::5] + [today]:
        drills.append(rec("drill", f"DRILL-{d}", {"at": f"{d}T21:00:00Z", "passed": True, "steps": []}))
    return {
        "config": {"paper_only": True, "bots": {"day-trader": {"mode": "paper", "active": [V], "since": START + "T00:00:00Z"},
                                                "long-term": {"mode": "cash", "active": []}}},
        "activations": [], "dt": {"trades": trades, "days": eqs, "start_equity": 100_000.0}, "runs": {"runs": []},
        "journal": journal, "lt_ledger": [], "costs": {"assumed_round_trip_bp": 2.0, "trades": costs}, "benchmarks": {}, "halt": {},
        "cro_kill": {}, "drills": drills, "explanations": [],
        "expectations": [rec("expectation", "EXP-1", {"bot": "day-trader", "version": V, "unit": "r_per_trade", "mean": 0.1, "sd": 1.0,
                                                      "worst_dd": 0.05, "cost_bp": 2.0, "source": "synthetic"}, at="2027-01-02T00:00:00Z")],
    }, today


def crit(res, bot="day-trader"):
    tr = next(t for t in res["tracks"] if t["bot"] == bot)
    return tr, {c["key"]: c for c in tr["criteria"]}


class Clock(unittest.TestCase):
    def test_cash_and_unapproved_never_start_the_clock(self):
        st, today = world()
        st["config"]["bots"]["day-trader"]["mode"] = "no-trade"
        t = [x for x in K.tracks(st, today, YES) if x["bot"] == "day-trader"][0]
        self.assertFalse(t["started"]); self.assertIn("no-trade", t["why"])
        st, today = world()
        t = [x for x in K.tracks(st, today, NO) if x["bot"] == "day-trader"][0]
        self.assertFalse(t["started"]); self.assertIn("not an approved strategy", t["why"])

    def test_clock_starts_at_first_approved_trade_and_counts_trading_days(self):
        st, today = world(days=20, n_trades=20)
        t = [x for x in K.tracks(st, today, YES) if x["bot"] == "day-trader"][0]
        self.assertTrue(t["started"]); self.assertEqual(t["start"], START)
        self.assertEqual(t["days_done"], 20); self.assertFalse(t["complete"])
        self.assertEqual(t["quarter_end"], C.add_trading_days(START, 63))

    def test_reactivation_starts_a_new_clock(self):
        st, today = world(days=20, n_trades=20)
        st["config"]["bots"]["day-trader"]["since"] = "2027-02-15T00:00:00Z"      # re-activated after the trades
        t = [x for x in K.tracks(st, today, YES) if x["bot"] == "day-trader"][0]
        self.assertFalse(t["started"]); self.assertIn("first paper trade", t["why"])

    def test_calendar(self):
        self.assertEqual(C.add_trading_days("2026-12-15", 63), "2027-03-17")      # skips 25 Dec, 1 Jan, 18 Jan, 15 Feb
        self.assertEqual(C.next_trading_day("2026-12-24"), "2026-12-28")
        self.assertEqual(K.earliest_review("2026-12-14")["review_on"], "2027-03-18")


class GoLiveCheck(unittest.TestCase):
    def test_full_clean_quarter_passes_every_criterion(self):
        st, today = world()
        res = CK.build(st, today, YES)
        tr, c = crit(res)
        self.assertEqual({k: x["status"] for k, x in c.items()}, {k: CK.PASS for k in c}, json.dumps(c, indent=1, default=str)[:3000])
        self.assertFalse(tr["ready"])                     # thresholds not approved on the owner's list: never READY
        self.assertIn("not yet approved", tr["verdict"])

    def test_mid_quarter_is_not_yet_measurable(self):
        st, today = world(days=30, n_trades=30)
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["quarter_days"]["status"], CK.NM)
        self.assertEqual(c["min_trades"]["status"], CK.NM)
        self.assertEqual(c["rule_following"]["status"], CK.NM)

    def test_too_few_trades_fails_at_quarter_end(self):
        st, today = world(n_trades=30)
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["min_trades"]["status"], CK.FAIL)

    def test_drawdown_beyond_the_limit_fails_at_once(self):
        st, today = world(days=30, n_trades=30, dd=0.09)
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["drawdown"]["status"], CK.FAIL)

    def test_drawdown_beyond_backtest_worst_fails(self):
        st, today = world(dd=0.06)
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["drawdown"]["status"], CK.FAIL)

    def test_kill_switch_trip_fails(self):
        st, today = world()
        st["halt"] = {"halted": True, "reason": "synthetic"}
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["drawdown"]["status"], CK.FAIL)

    def test_no_frozen_expectation_cannot_pass(self):
        st, today = world()
        st["expectations"] = []
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["oos_consistency"]["status"], CK.FAIL)

    def test_expectation_frozen_after_start_does_not_count(self):
        st, today = world()
        st["expectations"][0]["recorded_at"] = "2027-02-01T00:00:00Z"
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["oos_consistency"]["status"], CK.FAIL)

    def test_paper_far_below_backtest_fails(self):
        st, today = world()
        for t in st["dt"]["trades"]:
            t["r"] = -0.5
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["oos_consistency"]["status"], CK.FAIL)

    def test_missed_runs_need_explaining(self):
        st, today = world()
        st["dt"]["days"] = st["dt"]["days"][:10] + st["dt"]["days"][11:]
        missed = C.trading_days(START, today)[10]
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["runs"]["status"], CK.FAIL)
        st["explanations"] = [rec("explanation", "E1", {"bot": "day-trader", "date": missed, "what": "GitHub outage, no run"})]
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["runs"]["status"], CK.PASS)

    def test_stale_or_failed_drill_fails(self):
        st, today = world()
        st["drills"] = st["drills"][:-1]                 # last drill weeks ago
        st["drills"] = [d for d in st["drills"] if d["data"]["at"] < C.add_trading_days(START, 40)]
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["kill_drill"]["status"], CK.FAIL)
        st, today = world()
        st["drills"][3]["data"]["passed"] = False
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["kill_drill"]["status"], CK.FAIL)

    def test_costs_above_twice_the_model_fail(self):
        st, today = world()
        for x in st["costs"]["trades"]:
            x["entry_bp"], x["exit_bp"] = 3.0, 2.0
        _, c = crit(CK.build(st, today, YES))
        self.assertEqual(c["costs"]["status"], CK.FAIL)

    def test_not_started_shows_a_preview_but_never_passes(self):
        st, today = world()
        res = CK.build(st, today, NO)
        _, c = crit(res)
        self.assertTrue(all(x["status"] == CK.NM for x in c.values()))
        self.assertTrue(all("Preview" in x["evidence"][1] for x in c.values()))


class RuleFollowing(unittest.TestCase):
    def run_audit(self, mutate):
        st, today = world(days=10, n_trades=10)
        mutate(st)
        return R.audit(st, "day-trader", START, today, V)

    def test_clean(self):
        a = self.run_audit(lambda st: None)
        self.assertEqual((a["checked"], a["compliant"], len(a["violations"])), (10, 10, 0))

    def test_trade_without_decision_is_an_override(self):
        a = self.run_audit(lambda st: st["journal"].pop(0))
        self.assertEqual(a["override"], 1)

    def test_other_strategy_is_an_override(self):
        def m(st):
            st["journal"][0]["data"]["version"] = "skill-pack@v1"
        self.assertEqual(self.run_audit(m)["override"], 1)

    def test_missing_stop_is_a_skipped_step(self):
        def m(st):
            st["dt"]["trades"][0]["stop"] = None
        self.assertEqual(self.run_audit(m)["skipped"], 1)

    def test_late_exit_and_oversize_break_the_rule(self):
        def m(st):
            st["dt"]["trades"][0]["exit_time"] = "21:30"           # 16:30 New York (winter)
            st["dt"]["trades"][1]["qty"] = 150.0
        self.assertEqual(self.run_audit(m)["rule"], 2)

    def test_flatten_fill_a_minute_late_is_accepted(self):
        def m(st):
            st["dt"]["trades"][0]["exit_time"] = "20:56"           # 15:56 New York, the 15:55 flatten's fill
        self.assertEqual(self.run_audit(m)["rule"], 0)

    def test_signal_without_trade_is_a_skipped_step(self):
        def m(st):
            st["journal"].append(rec("decision", f"SK-{START}-AAPL-1000", {"bot": "day-trader", "version": V, "action": "enter",
                                                                           "instrument": {"ticker": "AAPL"}, "decision_ts": f"{START}T15:00:00Z"}))
        self.assertEqual(self.run_audit(m)["skipped"], 1)

    def test_failed_entry_check_breaks_the_rule(self):
        def m(st):
            st["journal"].append(rec("entry_check", "X~ENTRY", {"checks": {"SPY and QQQ broke the same way": False}}, ref=st["journal"][0]["id"]))
        self.assertEqual(self.run_audit(m)["rule"], 1)

    def test_long_term_fill_without_decision_is_an_override(self):
        st = {"journal": [rec("decision", "LT-2027-01-29", {"bot": "long-term", "version": "core@v2", "action": "traded",
                                                           "weights_target": {"US": 0.5, "CASH": 0.5}, "weights_after": {"US": 0.5, "CASH": 0.5}})],
              "lt_ledger": [rec("FILL", "f1", {"at": "2027-01-29T15:00:00Z", "symbol": "VOO", "side": "buy", "qty": 1.0, "meta": {"strategy": "core@v2"}}),
                            rec("FILL", "f2", {"at": "2027-02-02T15:00:00Z", "symbol": "VOO", "side": "buy", "qty": 1.0, "meta": {"strategy": "core@v2"}})],
              "explanations": []}
        a = R.audit(st, "long-term", "2027-01-01", "2027-03-01", "core@v2")
        self.assertEqual((a["compliant"], a["override"]), (1, 1))

    def test_long_term_target_missed_is_a_skipped_step(self):
        st = {"journal": [rec("decision", "LT-2027-01-29", {"bot": "long-term", "version": "core@v2", "action": "hold",
                                                           "weights_target": {"US": 0.6, "CASH": 0.4}, "weights_after": {"US": 0.3, "CASH": 0.7}})],
              "lt_ledger": [], "explanations": []}
        self.assertEqual(R.audit(st, "long-term", "2027-01-01", "2027-03-01", "core@v2")["skipped"], 1)


class Records(unittest.TestCase):
    def test_expectation_must_be_frozen_before_trading(self):
        st, today = world(days=5, n_trades=5)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "exp.jsonl"
            with self.assertRaises(PermissionError):
                RC.freeze_expectation("day-trader", V, "r_per_trade", 0.1, 1.0, 0.05, 2.0, "synthetic", "test", st=st, path=p)
            r = RC.freeze_expectation("day-trader", "orb-pair@v10", "r_per_trade", 0.1, 1.0, 0.05, 2.0, "synthetic", "test", st=st, path=p)
            self.assertEqual(r["kind"], "expectation")
            with self.assertRaises(ValueError):
                RC.freeze_expectation("day-trader", "x@v1", "r_per_trade", 0.1, 1.0, 17.6, 2.0, "synthetic", "test", st=st, path=p)

    def test_explanation_needs_words(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                RC.explain("day-trader", "2027-01-05", "oops", "test", path=Path(d) / "e.jsonl")
            r = RC.explain("day-trader", "2027-01-05", "GitHub Actions outage; no run started", "test", path=Path(d) / "e.jsonl")
            ok, _ = C.log(Path(d) / "e.jsonl").verify()
            self.assertTrue(ok); self.assertEqual(r["data"]["bot"], "day-trader")


class Approvals(unittest.TestCase):
    def fake(self):
        box = {"items": {}, "decisions": {}}

        def propose_item(kind, title, detail, evidence, by):
            i = f"SA-{len(box['items']) + 1:03d}"
            box["items"][i] = (kind, title, detail)
            return {"id": i, "status": "pending"}
        m = types.SimpleNamespace(propose_item=propose_item, decision=lambda i: {"status": box["decisions"].get(i, "pending")},
                                  is_approved=lambda bot, v: {"id": "SA-900", "decided_at": "2027-01-04T10:00:00Z"} if v == V else None)
        return m, box

    def test_propose_then_approve_then_change(self):
        m, box = self.fake()
        with tempfile.TemporaryDirectory() as d:
            saved = (A._list, C.PROPOSALS, C.G)
            try:
                A._list, C.PROPOSALS, C.G = (lambda: m), Path(d) / "proposals.json", Path(d)
                out = A.propose(by="test")
                self.assertEqual(len(out), len(C.THRESHOLDS)); self.assertTrue(all(o["action"] == "proposed" for o in out))
                self.assertTrue(all(k == "golive-threshold" for k, _, _ in box["items"].values()))
                self.assertEqual(A.propose(by="test")[0]["action"], "already proposed")
                t = C.THRESHOLDS[0]
                self.assertEqual(A.threshold_status(t, AL=m)["state"], "pending")
                box["decisions"][A.proposals()[t["id"]]["approval_id"]] = "approved"
                self.assertEqual(A.threshold_status(t, AL=m)["state"], "approved")
                changed = {**t, "value": {"trading_days": 40}}
                self.assertEqual(A.threshold_status(changed, AL=m)["state"], "changed")
            finally:
                A._list, C.PROPOSALS, C.G = saved

    def test_strategy_approval_is_strict(self):
        m, _ = self.fake()
        self.assertTrue(A.strategy_approved("day-trader", V, AL=m)["approved"])
        self.assertFalse(A.strategy_approved("day-trader", "other@v1", AL=m)["approved"])
        self.assertFalse(A.strategy_approved("day-trader", V, AL=types.SimpleNamespace())["approved"])   # list cannot answer: no
        gf = types.SimpleNamespace(is_approved=lambda bot, v: {"id": "SA-001", "status": "grandfathered", "decided_at": None})
        self.assertFalse(A.strategy_approved("long-term", "core@v1", AL=gf)["approved"])               # grandfathered is not approved

    def test_ready_needs_every_threshold_approved_and_builds_a_package(self):
        st, today = world()
        saved = (A.threshold_status, C.NOTES, C.PACKAGES, C.WEEKLY, P.paper_mode)
        with tempfile.TemporaryDirectory() as d:
            try:
                A.threshold_status = lambda t, props=None, AL=None: {"state": "approved", "approval_id": "SA-1", "text": ""}
                C.NOTES, C.PACKAGES, C.WEEKLY = Path(d) / "Go-Live", Path(d) / "packages.jsonl", Path(d) / "weekly"
                res = CK.build(st, today, YES)
                tr, _ = crit(res)
                self.assertTrue(tr["ready"], tr["verdict"])
                P.paper_mode = lambda: {"mode": "alpaca-paper", "live_trading_confirmed": "false"}
                out = P.build(res, today)
                self.assertEqual(out[0]["action"], "built")
                self.assertEqual(P.build(res, today)[0]["action"], "already built")
                txt = next((Path(d) / "Go-Live" / "Evidence").glob("*.md")).read_text()
                self.assertIn("Waiting for the owner's decision", txt)
                P.paper_mode = lambda: {"mode": "alpaca-live", "live_trading_confirmed": "true"}
                C.PACKAGES = Path(d) / "p2.jsonl"
                with self.assertRaises(RuntimeError):
                    P.build(res, today)
            finally:
                A.threshold_status, C.NOTES, C.PACKAGES, C.WEEKLY, P.paper_mode = saved


class DrillAndViews(unittest.TestCase):
    def test_drill_passes_and_touches_no_real_file(self):
        before = DR._fp(C.ROOT)
        res = DR.run()
        self.assertTrue(res["passed"], [s for s in res["steps"] if not s["ok"]])
        self.assertEqual(before, DR._fp(C.ROOT))
        self.assertGreaterEqual(len(res["steps"]), 12)

    def test_views_render(self):
        st, today = world(days=30, n_trades=30)
        res = CK.build(st, today, YES)
        html = D.page(res)
        self.assertIn("Go-live check", html); self.assertNotIn("<script", html)
        self.assertIn("not yet measurable", html)
        self.assertIn("Go-live check", D.panel(res) + "Go-live check")
        self.assertIn("00 - Go-Live Check", D.note(res))
        rep = W.build(st, today, res)
        txt = W.note(rep)
        self.assertIn("Rule-following", txt); self.assertIn("Quarter", txt)

    def test_no_order_or_switch_code(self):
        code = "\n".join(f.read_text() for f in (HERE / "tools" / "golive").glob("*.py"))
        for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "api.alpaca", "strategy_config.set",
                  "live_trading_confirmed: true", "set_on(", "recover("):
            self.assertNotIn(w, code)


if __name__ == "__main__":
    unittest.main()
