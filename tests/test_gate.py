"""The strategy version gate (tools/gate, PLAYBOOK section 34): frozen specs, the gate's criteria, shadow mode, the
owner's approval list, promotion, rejection and one-step rollback. Every test writes to a temporary registry and a
temporary strategy switch; the real state/ files and bot/strategy_config.py are never touched."""
import json
import math
import random
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from tools.gate import decisions as DC, gate as G, registry as R, shadow as SH, tracks as TR, view as V

ROOT = Path(__file__).resolve().parents[1]
PASS_AUDIT = lambda s: {"passed": True, "verdict": "no sign of overfitting", "tries": 12, "tries_global": 420, "record": "OF-1"}
PASS_PIPE = lambda s: {"verdict": "pass", "source": "test"}


def _days(a="2019-01-01", b="2026-03-31"):
    d, out = date.fromisoformat(a), []
    while d <= date.fromisoformat(b):
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


DAYS = _days()


def _track(mu, sd, seed, cost=0.0, cost_every=21):
    rng = random.Random(seed)
    net, c = {}, {}
    for i, d in enumerate(DAYS):
        cc = cost if i % cost_every == 0 else 0.0
        net[d] = rng.gauss(mu, sd) - cc
        c[d] = cc
    return {"net": net, "cost": c, "weights": {d: {"X": 1.0} for d in DAYS[::21]}}


TRACKS = {
    "cash": {"net": {d: 0.00008 for d in DAYS}, "cost": {d: 0.0 for d in DAYS}, "weights": {}},
    "live": _track(0.0003, 0.008, 1),
    "good": _track(0.0011, 0.008, 2),
    "costly": _track(0.0011, 0.008, 2, cost=0.03),     # good before costs, ruined when every trade costs twice as much
    "short": {k: {d: v for d, v in x.items() if d >= "2024-01-01"} for k, x in _track(0.0011, 0.008, 3).items()},
}


def fake_tracks(track, end=None):
    name = "cash" if track.get("provider") == "cash" else track.get("name")
    if name not in TRACKS:
        raise TR.NoTrack(f"no fake track {name}")
    t = TRACKS[name]
    return {k: {d: v for d, v in t[k].items() if end is None or d <= end} for k in ("net", "cost", "weights")}


def spec(name, track, bot="long-term", **kw):
    s = {"strategy": name, "bot": bot, "rules": f"{name} rules", "params": {"a": 1}, "universe": ["SPY", "BIL"],
         "data_period": ["2007-07-02", "2025-11-28"], "evidence": {"protocol_id": "P-test"},
         "track": {"provider": "fake", "name": track}}
    s.update(kw)
    return s


class Env:
    def __init__(self, active=None):
        self.dir = Path(tempfile.mkdtemp())
        self.path = self.dir / "versions.jsonl"
        self.cfg = self.dir / "strategy_config.json"
        self.set_live(active)
        R.register(dict(spec("cash-policy-long-term", "cash"), track={"provider": "cash"}), version=0, path=self.path)
        R.register(spec("core", "live", live_at_registration=True), version=1, path=self.path)

    def set_live(self, active):
        lt = {"mode": "paper", "active": active} if active else {"mode": "cash", "active": []}
        self.cfg.write_text(json.dumps({"paper_only": True, "bots": {"long-term": dict(lt, shadow=[]),
                                                                     "day-trader": {"mode": "no-trade", "active": [], "shadow": []}}}))

    def kw(self):
        return {"path": self.path, "cfg_path": self.cfg}

    def gate(self, key, **kw):
        a = dict(audit_fn=PASS_AUDIT, verdict_fn=PASS_PIPE, track_fn=fake_tracks)
        a.update(kw)
        return G.evaluate(key, **self.kw(), **a)


class TestRegistry(unittest.TestCase):
    def test_freeze_and_versions(self):
        e = Env()
        r1 = R.register(spec("mom", "good"), path=e.path)
        self.assertEqual(r1["id"], "mom@v1")
        self.assertEqual(R.register(spec("mom", "good"), path=e.path)["id"], "mom@v1", "the same spec is not a new version")
        r2 = R.register(spec("mom", "good", params={"a": 2}), path=e.path)
        self.assertEqual(r2["id"], "mom@v2")
        with self.assertRaises(ValueError):
            R.register(spec("mom", "good", params={"a": 3}), version=1, path=e.path)   # versions are immutable
        for f in ("rules", "params", "universe", "data_period", "evidence"):
            self.assertIn(f, R.spec("mom@v1", e.path))
        with self.assertRaises(ValueError):
            R.register({k: v for k, v in spec("x", "good").items() if k != "universe"}, path=e.path)

    def test_edit_is_caught(self):
        e = Env()
        R.register(spec("mom", "good"), path=e.path)
        lines = e.path.read_text().splitlines()
        rec = json.loads(lines[-1])
        rec["data"]["params"] = {"a": 99}
        lines[-1] = json.dumps(rec)
        e.path.write_text("\n".join(lines) + "\n")
        v = R.verify(e.path)
        self.assertFalse(v["ok"])

    def test_incumbent_when_nothing_is_live(self):
        e = Env(active=None)
        self.assertEqual(R.incumbent("long-term", "mom", e.cfg), "cash-policy-long-term@v0")
        self.assertEqual(R.stage("cash-policy-long-term@v0", e.path, e.cfg), "live")
        e.set_live(["core@v1"])
        self.assertEqual(R.incumbent("long-term", "mom", e.cfg), "core@v1")
        self.assertEqual(R.current("core", e.cfg), "core@v1")
        self.assertIsNone(R.current("mom", e.cfg))


class TestGate(unittest.TestCase):
    def test_better_version_passes_and_is_recorded_once(self):
        e = Env(active=["core@v1"])
        R.register(spec("mom", "good"), path=e.path)
        r = e.gate("mom@v1")
        self.assertTrue(r["data"]["passed"], r["data"]["failed"])
        self.assertEqual(r["data"]["incumbent"], "core@v1")
        self.assertEqual(e.gate("mom@v1")["id"], r["id"], "one evaluation per candidate/incumbent pair")
        self.assertEqual(G.trials("mom", e.path), 1)
        self.assertEqual(R.stage("mom@v1", e.path, e.cfg), "gate_passed")
        st = G.status("mom@v1", e.path, e.cfg)
        self.assertTrue(st["passed"])
        self.assertEqual(st["record"], r["id"])

    def test_worse_version_fails(self):
        e = Env(active=["core@v1"])
        R.register(spec("mom", "live", params={"a": 5}), path=e.path)   # no better than the live version
        r = e.gate("mom@v1")
        self.assertFalse(r["data"]["passed"])
        self.assertIn("sharpe_gain", r["data"]["failed"])

    def test_fails_closed_without_audit_or_pipeline(self):
        e = Env(active=["core@v1"])
        R.register(spec("mom", "good"), path=e.path)
        none = lambda s: {"passed": False, "verdict": "not audited", "tries": None, "tries_global": None}
        r = e.gate("mom@v1", audit_fn=none)
        self.assertIn("audit_passed", r["data"]["failed"])
        self.assertIn("trials_counted", r["data"]["failed"])
        R.register(spec("mom", "good", params={"a": 7}), path=e.path)
        r = e.gate("mom@v2", verdict_fn=lambda s: {"verdict": "rejected", "source": "t"})
        self.assertIn("pipeline_pass", r["data"]["failed"])

    def test_real_audit_adapter_fails_closed_when_missing(self):
        out = G.audit_for(dict(spec("mom", "good"), version=1))
        self.assertFalse(out["passed"])

    def test_costs_and_same_period(self):
        e = Env(active=["core@v1"])
        R.register(spec("mom", "costly"), path=e.path)
        r = e.gate("mom@v1")
        self.assertFalse(r["data"]["passed"])
        self.assertIn("double_costs", r["data"]["failed"])
        R.register(spec("late", "short"), path=e.path)
        r = e.gate("late@v1")
        self.assertIn("same_period", r["data"]["failed"])
        R.register(dict(spec("intraday", "x"), track={"provider": "none", "why": "no provider"}), path=e.path)
        r = e.gate("intraday@v1")
        self.assertIn("same_period", r["data"]["failed"])

    def test_against_cash_policy(self):
        e = Env(active=None)
        R.register(spec("mom", "good"), path=e.path)
        r = e.gate("mom@v1")
        self.assertEqual(r["data"]["incumbent"], "cash-policy-long-term@v0")
        self.assertTrue(r["data"]["passed"], r["data"]["failed"])

    def test_common_days_fold_missing_days(self):
        a = {"net": {"d1": 0.0, "d2": 0.01, "d3": 0.01}, "cost": {}}
        b = {"net": {"d1": 0.0, "d3": 0.02}, "cost": {}}
        c = TR.common(a, b, "d0", "d9")
        self.assertEqual(c["days"], ["d3"])
        self.assertAlmostEqual(c["a"][0], 1.01 * 1.01 - 1)


class TestShadowAndDecisions(unittest.TestCase):
    def _through_shadow(self, e, key="mom@v1", days=20):
        R.register(spec("mom", "good"), path=e.path)
        self.assertTrue(e.gate(key)["data"]["passed"])
        TRACKS["cash"]["net"]  # noqa: B018
        with self.assertRaises(ValueError):
            SH.start("core@v1", **e.kw(), track_fn=fake_tracks)          # only a gate pass goes to shadow
        # the shadow starts after the newest close: pretend the data then grows
        s = SH.start(key, **e.kw(), track_fn=lambda t, end=None: fake_tracks(t, end or "2025-12-31"), days=days)
        self.assertEqual(s["data"]["start_after"], "2025-12-31")
        out = SH.run(**e.kw(), track_fn=fake_tracks)
        self.assertGreater(out["logged"], days)
        self.assertEqual(SH.run(**e.kw(), track_fn=fake_tracks)["logged"], 0, "idempotent")
        rows = R.records("shadow_day", path=e.path)
        self.assertTrue(all(r["data"]["date"] > "2025-12-31" for r in rows), "only days after the start")
        self.assertIn("candidate_signal", rows[0]["data"])
        return out

    def test_shadow_then_approval_then_promotion(self):
        e = Env(active=["core@v1"])
        self._through_shadow(e)
        self.assertEqual(R.stage("mom@v1", e.path, e.cfg), "ready_for_approval")
        with self.assertRaises(ValueError):
            DC.promote("mom@v1", "SA-1", **e.kw(), status_fn=lambda a: {"status": "approved"}, switch_fn=lambda *a: {})
        filed = []
        prop = lambda bot, strat, ev, summ, by: filed.append((bot, strat, ev)) or {"id": "SA-0001", "status": "pending"}
        out = DC.sync(**e.kw(), propose_fn=prop, status_fn=lambda a: {"status": "pending"}, switch_fn=lambda *a: {})
        self.assertEqual(out["filed"], ["mom@v1"])
        self.assertEqual(filed[0][1], "mom@v1")
        self.assertTrue(filed[0][2][0].startswith("GV-") and filed[0][2][1].startswith("SR-"))
        self.assertEqual(R.stage("mom@v1", e.path, e.cfg), "proposed")
        with self.assertRaises(PermissionError):
            DC.promote("mom@v1", "SA-0001", **e.kw(), status_fn=lambda a: {"status": "pending"}, switch_fn=lambda *a: {})
        switched = []
        out = DC.sync(**e.kw(), status_fn=lambda a: {"status": "approved"}, switch_fn=lambda *a: switched.append(a) or {})
        self.assertEqual(out["promoted"], ["mom@v1"])
        self.assertEqual(switched, [], "a version no bot can run is never switched in")
        self.assertEqual(R.stage("mom@v1", e.path, e.cfg), "approved_waiting_engineering")

    def test_runnable_promotion_switches_and_retires_old(self):
        e = Env(active=["core@v1"])
        self._through_shadow(e)
        DC.sync(**e.kw(), propose_fn=lambda *a: {"id": "SA-0002", "status": "pending"}, status_fn=lambda a: {"status": "pending"})
        switched = []
        old = DC.RUNNABLE["long-term"]
        DC.RUNNABLE["long-term"] = old | {"mom@v1"}
        try:
            d = DC.promote("mom@v1", "SA-0002", **e.kw(), status_fn=lambda a: {"status": "approved"},
                           switch_fn=lambda *a: switched.append(a) or {"activation_record": "ACT-x"})
        finally:
            DC.RUNNABLE["long-term"] = old
        self.assertEqual(d["data"]["outcome"], "promoted")
        self.assertEqual(d["data"]["approval"], "SA-0002")
        self.assertEqual(d["data"]["replaced"], "core@v1")
        self.assertEqual(switched[0][1], "mom@v1")
        e.set_live(["mom@v1"])
        self.assertEqual(R.stage("core@v1", e.path, e.cfg), "retired")
        self.assertEqual(R.stage("mom@v1", e.path, e.cfg), "promoted")
        # one-step rollback to the old version, recorded with its reason
        rb = []
        r = DC.rollback("long-term", "core@v1", "shadow lead vanished", **e.kw(), switch_fn=lambda *a: rb.append(a) or {})
        self.assertEqual(r["data"]["outcome"], "rolled_back")
        self.assertEqual(r["data"]["replaced"], "mom@v1")
        self.assertEqual(rb[0][1], "core@v1")
        e.set_live(["core@v1"])
        self.assertEqual(R.stage("mom@v1", e.path, e.cfg), "retired")
        self.assertEqual(R.stage("core@v1", e.path, e.cfg), "live")
        self.assertTrue(R.verify(e.path)["ok"])

    def test_rollback_rules(self):
        e = Env(active=["core@v1"])
        R.register(spec("mom", "good"), path=e.path)
        with self.assertRaises(ValueError):
            DC.rollback("long-term", "mom@v1", "x", **e.kw(), switch_fn=lambda *a: {})     # never live
        with self.assertRaises(ValueError):
            DC.rollback("long-term", "core@v1", "", **e.kw(), switch_fn=lambda *a: {})     # needs a reason
        r = DC.rollback("long-term", "cash-policy-long-term@v0", "stand down", **e.kw(), switch_fn=lambda *a: {})
        self.assertEqual(r["data"]["replaced"], "core@v1")

    def test_shadow_failure_is_rejected_with_reason(self):
        e = Env(active=["core@v1"])
        R.register(spec("mom", "good"), path=e.path)
        e.gate("mom@v1")
        SH.start("mom@v1", **e.kw(), track_fn=lambda t, end=None: fake_tracks(t, end or "2025-12-31"), days=10)
        e.set_live(["other@v1"])          # the live version changed during the shadow
        SH.run(**e.kw(), track_fn=fake_tracks)
        self.assertEqual(R.stage("mom@v1", e.path, e.cfg), "shadow_failed")
        DC.sync(**e.kw())
        d = R.records("decision", path=e.path)[-1]["data"]
        self.assertEqual(d["outcome"], "rejected")
        self.assertIn("live version changed", d["why"])

    def test_refused_proposal_is_rejected(self):
        e = Env(active=["core@v1"])
        self._through_shadow(e)
        out = DC.sync(**e.kw(), propose_fn=lambda *a: {"id": "SA-9", "status": "refused", "why": "no evidence pass"})
        self.assertEqual(out["rejected"], ["mom@v1"])
        self.assertEqual(R.stage("mom@v1", e.path, e.cfg), "rejected")

    def test_promotion_without_approval_list_is_impossible(self):
        self.assertEqual(DC.approval_status("SA-404")["status"] in ("unknown", "pending", "missing", "not found"), True)

    def test_history_card_and_check(self):
        e = Env(active=["core@v1"])
        R.register(spec("mom", "good"), path=e.path)
        e.gate("mom@v1")
        h = R.history("mom", e.path, e.cfg)
        self.assertEqual(h[0]["stage"], "gate_passed")
        html = V.card(e.path, e.cfg)
        self.assertIn("mom", html)
        self.assertIn("gate passed", html)
        out = G.check({"key": "mom@v1"}, path=e.path, cfg_path=e.cfg, audit_fn=PASS_AUDIT, verdict_fn=PASS_PIPE, track_fn=fake_tracks)
        self.assertEqual(out["verdict"], "pass")
        out = G.check(spec("prop", "live", params={"z": 1}), path=e.path, cfg_path=e.cfg, audit_fn=PASS_AUDIT,
                      verdict_fn=PASS_PIPE, track_fn=fake_tracks)
        self.assertEqual(out["key"], "prop@v1")
        self.assertEqual(out["verdict"], "fail")


class TestSafety(unittest.TestCase):
    def test_no_orders_and_no_direct_switch(self):
        code = "\n".join(p.read_text() for p in (ROOT / "tools" / "gate").glob("*.py"))
        for w in ("submit_order", "place_order", "/v2/orders", "paper-api.alpaca", "halt.json", "kill.json",
                  "off_switch", "requests.", "urllib"):
            self.assertNotIn(w, code)
        self.assertNotIn("strategy_config.json\").write", code)
        self.assertIn("SC.activate(", code, "the only switch is bot.strategy_config.activate")

    def test_real_registry_is_intact(self):
        if (ROOT / "state" / "gate" / "versions.jsonl").exists():
            self.assertTrue(R.verify()["ok"], R.verify()["problems"][:3])


if __name__ == "__main__":
    unittest.main()
