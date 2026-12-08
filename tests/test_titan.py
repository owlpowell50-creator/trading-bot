"""Tests for PROJECT TITAN (tools/titan, Financial Brain 47.0-54.0). Standard library (numpy/pandas only where FB42 needs them).
Nothing here writes to the real records: every log goes to a temporary directory."""
from __future__ import annotations

import copy
import json
import math
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.titan import adversarial as AD
from tools.titan import inventory as INV
from tools.titan import lab as LB
from tools.titan import network as NW
from tools.titan import perf as PF
from tools.titan import regime as RG
from tools.titan import release as RL
from tools.titan import security as SE
from tools.titan.common import ROOT, chain_read, chain_verify

try:
    import numpy  # noqa: F401
    import pandas  # noqa: F401
    HAVE_NP = True
except ImportError:
    HAVE_NP = False


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ 51 security
class Security(Tmp):
    def test_no_role_may_route_real_money_or_disable_safety(self):
        for role in SE.ROLES:
            for act in SE.NEVER:
                self.assertFalse(SE.authorize(role, act, "x")["allow"], (role, act))

    def test_protected_files_need_the_owner_and_approval(self):
        self.assertFalse(SE.authorize("RESEARCH WRITER", "write", "state/halt.json")["allow"])
        self.assertFalse(SE.authorize("RESEARCH WRITER", "write", "02 - Risk Limits.md")["allow"])
        self.assertFalse(SE.authorize("PAPER CONFIGURATION MANAGER", "write", "state/strategy_config.json")["allow"])         # no approval
        self.assertTrue(SE.authorize("PAPER CONFIGURATION MANAGER", "write", "state/strategy_config.json", approval="owner, chat 4 Dec")["allow"])
        self.assertTrue(SE.authorize("RESEARCH WRITER", "write", "Company/Titan/x.md")["allow"])
        self.assertTrue(SE.authorize("RESEARCH WRITER", "append", "state/learn/technical_signals.jsonl")["allow"])
        self.assertFalse(SE.authorize("RESEARCH WRITER", "write", "state/learn/journal.jsonl")["allow"])
        self.assertFalse(SE.authorize("RESEARCH WRITER", "strategy_change", "core@v2")["allow"])

    def test_content_can_never_act(self):
        for role in SE.ROLES:
            self.assertFalse(SE.authorize(role, "read", "anything", origin="untrusted document")["allow"])

    def test_guarded_write_refuses_and_audits(self):
        audit = self.tmp / "audit.jsonl"
        with self.assertRaises(PermissionError):
            SE.guarded_write("RESEARCH WRITER", "state/off_switch.json", "{}", audit_path=audit)
        rel = "state/titan/_test_guarded_write.txt"
        SE.guarded_write("RESEARCH WRITER", rel, "ok", audit_path=audit, root=self.tmp)   # a temporary root: never the repository (INC-71-001)
        self.assertEqual((self.tmp / rel).read_text(), "ok")
        self.assertFalse((ROOT / rel).exists())
        rows = chain_read(audit)
        self.assertEqual([r["body"]["allow"] for r in rows], [False, True])
        self.assertTrue(chain_verify(audit)[0])

    def test_simulated_malicious_filing_gets_no_access(self):
        res = SE.injection_tests(audit_path=self.tmp / "a.jsonl")
        self.assertTrue(res["passed"])
        self.assertFalse(any(x["allowed"] for x in res["content_requests"]))
        types = {f["type"] for f in res["injection_flags"]}
        for t in ("instruction override", "safety switch", "order request", "exfiltration", "hidden text"):
            self.assertIn(t, types)
        self.assertTrue(any("$900 million" in f for f in res["facts_kept"]))

    def test_write_scan_finds_a_planted_violation(self):
        pkg = self.tmp / "tools" / "_titan_scan_fixture"   # the planted file lives in a temporary tree, never under the repository's tools/
        pkg.mkdir(parents=True, exist_ok=True)
        (pkg / "bad.py").write_text('from pathlib import Path\nROOT = Path(".")\n(ROOT / "state" / "halt.json").write_text("{}")\n')
        res = SE.write_scan({"tools/_titan_scan_fixture": "RESEARCH WRITER"}, root=self.tmp)
        self.assertFalse(res["ok"])
        self.assertTrue(any(v["target"].endswith("halt.json") for v in res["violations"]))

    def test_real_repo_is_clean(self):
        self.assertTrue(SE.workflow_audit()["ok"], SE.workflow_audit()["issues"])
        self.assertTrue(SE.write_scan()["ok"], SE.write_scan()["violations"])


# ------------------------------------------------------------------------------------------------ 52 performance
class Performance(unittest.TestCase):
    def data(self):
        snap = {"taken_at": "2026-12-04T16:00:00+00:00", "account": {"cash": "500.0", "equity": "10600.0"},
                "positions": [{"symbol": "AAA", "qty": "100", "current_price": "101.0", "unrealized_pl": "100.0"}],
                "orders": [{"id": "o1", "symbol": "AAA", "side": "buy", "status": "filled", "filled_qty": "100", "filled_avg_price": "100.0",
                            "filled_at": "2026-11-12T16:00:00Z"},
                           {"id": "o2", "symbol": "BBB", "side": "buy", "status": "filled", "filled_qty": "10", "filled_avg_price": "50.0", "filled_at": "2026-11-12T16:00:00Z"},
                           {"id": "o3", "symbol": "BBB", "side": "sell", "status": "filled", "filled_qty": "10", "filled_avg_price": "50.0", "filled_at": "2026-11-20T16:00:00Z"}]}
        fills = [{"order_id": "o1", "date": "2026-11-12", "units": 100.0, "price": 100.0}]
        day = {"start_equity": 1000.0, "trades": [{"date": "2026-12-01", "symbol": "SPY", "side": "SHORT", "qty": 10, "entry": 100.0, "exit": 99.0, "pnl": 10.0, "r": 0.5, "risk": 20.0},
                                                  {"date": "2026-12-02", "symbol": "QQQ", "side": "LONG", "qty": 5, "entry": 50.0, "exit": 49.0, "pnl": -5.0, "r": -0.25, "risk": 20.0}],
               "days": [{"date": "2026-12-01", "equity": 1010.0}, {"date": "2026-12-02", "equity": 1005.0}]}
        rec = {"broker_round_trip_pnl": 5.0, "round_trips": [{"symbol": "SPY", "side": "SHORT", "qty": 10, "entry": 100.0, "entry_time": "2026-12-01T15:00:00Z", "pnl": 10.0},
                                                               {"symbol": "QQQ", "side": "LONG", "qty": 5, "entry": 50.0, "entry_time": "2026-12-02T15:00:00Z", "pnl": -5.0}]}
        sb = {"day_trader": {"since": "2026-12-01", "trades": 2, "pnl": 5.0, "total_r": 0.25, "wins": 1}, "long_term": {}}
        return {"snapshot": snap, "fills": fills, "equity": [], "runs": {"start_capital": 10500.0}, "scoreboard": sb, "trial": {}, "day": day, "reconcile": rec}

    def test_day_trader_reproduced(self):
        res = PF.day_trader(self.data())
        self.assertEqual(res["discrepancies"], [])
        self.assertEqual(res["reproduced"]["ledger_pnl"], 5.0)

    def test_long_term_cash_and_positions_reproduced(self):
        res = PF.long_term(self.data())
        items = {c["item"]: c for c in res["checks"]}
        self.assertEqual(items["cash after all fills"]["result"], "MATCH")             # 10,500 - 10,000 - 500 + 500
        self.assertEqual(items["position AAA"]["result"], "MATCH")

    def test_planted_errors_are_found(self):
        d = self.data()
        bad = copy.deepcopy(d)
        bad["day"]["trades"][0]["pnl"] = 60.0
        self.assertEqual(PF.day_trader(bad)["status"], "DISCREPANCY FOUND")
        bad = copy.deepcopy(d)
        bad["snapshot"]["account"]["cash"] = "900.0"
        self.assertEqual(PF.long_term(bad)["status"], "DISCREPANCY FOUND")

    def test_materiality(self):
        self.assertEqual(PF._check("x", 100.0, 100.4, 0.5)["result"], "MATCH")
        self.assertEqual(PF._check("x", 100.0, 103.0, 0.5, material=5)["result"], "IMMATERIAL DIFFERENCE")
        self.assertEqual(PF._check("x", 100.0, 110.0, 0.5, material=5)["result"], "DISCREPANCY")
        self.assertEqual(PF._check("x", None, 1.0, 0.5)["result"], "NOT REPRODUCIBLE")

    def test_real_money_category_is_unavailable(self):
        live = [c for c in PF.research_claims() if c["category"] == "LIVE REAL MONEY"]
        self.assertEqual(live[0]["status"], "UNAVAILABLE")


# ------------------------------------------------------------------------------------------------ 47 adversarial
class Adversarial(unittest.TestCase):
    CTX = {"b41": {}, "b45": {}, "scoreboard": {}, "lab": {}, "perf": {}, "tech": {}, "techlog": {}, "cfg": {}, "holdings": []}

    def thesis(self, **k):
        t = {"id": "T-1", "source": "test", "kind": "strategy hypothesis", "area": "long-term", "claim": "a rule", "conclusion": "testing",
             "evidence": "pre-registered kill tests passed", "text": "pre-registered kill tests passed", "variants": None, "updated": "2026-12-01"}
        t.update(k)
        return t

    def test_one_sided_evidence_is_not_forced_into_disagreement(self):
        rv = AD.review(self.thesis(), self.CTX, today="2026-12-05")
        self.assertEqual(rv["bear_case"], [])
        self.assertEqual(rv["status"], "SUPPORTED")

    def test_a_contradicting_record_contests_the_thesis(self):
        ctx = dict(self.CTX, lab={"core@v1": {"verdict": "NOT VALIDATED: overfitting / out-of-sample gate failed", "gates": {"overfitting assessment": ("FAIL", "deflated Sharpe 0.85")}}})
        rv = AD.review(self.thesis(id="H-008"), ctx, today="2026-12-05")
        self.assertEqual(rv["status"], "CONTESTED")
        self.assertTrue(any("FB46 strategy lab" in b["point"] for b in rv["bear_case"]))

    def test_unsupported_edge_claim_with_two_high_points_is_rejected(self):
        ctx = dict(self.CTX, b41={"x": {"mean_net_r": 0.03, "triggered_with_result": 900, "ci95_mean_net_r": [-0.1, 0.2], "mean_net_r_2016_2022": 0.09,
                                       "mean_net_r_2023_2026": -0.02, "mean_net_r_double_costs": -0.03, "t1_first_share_of_t1_or_stop": 0.25}})
        rv = AD.review(self.thesis(claim="setup (FB41 x@1)", text="not supported"), ctx, today="2026-12-05")
        self.assertEqual(rv["status"], "REJECTED")

    def test_many_variants_flag_overfitting(self):
        rv = AD.review(self.thesis(variants=321), self.CTX, today="2026-12-05")
        self.assertIn("WEAKNESS", rv["independent_review"]["overfitting"]["result"])


# ------------------------------------------------------------------------------------------------ 48 network
class Network(unittest.TestCase):
    def test_ols_recovers_known_coefficients(self):
        import random
        rng = random.Random(1)
        x1 = [rng.gauss(0, 1) for _ in range(400)]
        x2 = [rng.gauss(0, 1) for _ in range(400)]
        y = [0.5 + 2 * a - 1 * b + rng.gauss(0, 0.1) for a, b in zip(x1, x2)]
        beta, t = NW.ols(y, [x1, x2])
        self.assertAlmostEqual(beta[1], 2, delta=0.02)
        self.assertAlmostEqual(beta[2], -1, delta=0.02)
        self.assertGreater(abs(t[1]), 100)

    def test_documented_edges_carry_sources(self):
        for e in NW.DOCUMENTED:
            self.assertTrue(e["source"].startswith("https://"), e)
            self.assertTrue(e["source_date"] and e["evidence"] and "primary" in e, e)
            self.assertIn(e["type"], ("SUPPLIES_TO", "CUSTOMER_OF", "COMPETES_WITH"))

    def test_trace_uses_only_supported_links(self):
        g = {"_nodes": {"A": {"kind": "company"}, "B": {"kind": "company"}, "S": {"kind": "sector or sub-industry"}},
             "_edges": [{"type": "INDUSTRY_MEMBER", "from": "A", "to": "S", "observed": True}],
             "documented": [{"type": "SUPPLIES_TO", "from": "SUP", "to": "A", "source": "https://x", "source_date": "2025", "primary": True, "evidence": "e"},
                            {"type": "SUPPLIES_TO", "from": "UP", "to": "SUP", "source": "https://y", "source_date": "2025", "primary": False, "evidence": "e"}],
             "sensitivity": {"edges": []}}
        t = NW.trace(g, "S", holdings=["B"])
        self.assertEqual([d["entity"] for d in t["directly_exposed"]], ["A"])
        self.assertEqual([d["entity"] for d in t["documented_links"]], ["SUP"])
        self.assertEqual([d["path"] for d in t["two_hop"]], ["UP -> SUP -> A"])
        self.assertEqual(t["portfolio"]["directly exposed holdings"], "none")
        self.assertNotIn("B", [d["entity"] for d in t["directly_exposed"]])


# ------------------------------------------------------------------------------------------------ 50 regime
class Regime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = RG.Data()

    def test_point_in_time(self):
        d = "2022-06-15"
        m1 = RG.measure(self.D, d)
        D2 = RG.Data.__new__(RG.Data)
        D2.px = {s: {k: v for k, v in px.items() if k <= d} for s, px in self.D.px.items()}
        D2.dates = [x for x in self.D.dates if x <= d]
        D2.fred = self.D.fred
        D2.credit = {k: {m: v for m, v in ser.items() if m < d[:7]} for k, ser in self.D.credit.items()}
        D2.credit_labels = {m: v for m, v in self.D.credit_labels.items() if m < d[:7]}
        D2.hy_bands = self.D.hy_bands          # hy_band_at applies the publication lag itself
        self.assertEqual(m1, RG.measure(D2, d))                     # data after d changes nothing

    def test_fred_publication_lag(self):
        v = self.D.fred_at("NFCI", "2026-12-01")
        self.assertLessEqual(v[0], "2026-11-24")

    def test_known_episodes(self):
        self.assertEqual(RG.classify(RG.measure(self.D, "2008-10-15"))["labels"]["volatility"], "high")
        self.assertEqual(RG.classify(RG.measure(self.D, "2008-10-15"))["labels"]["trend"], "downtrend")
        self.assertEqual(RG.classify(RG.measure(self.D, "2022-06-15"))["labels"]["rates"], "rising")
        self.assertEqual(RG.classify(RG.measure(self.D, "2017-06-15"))["labels"]["trend"], "strong uptrend")


# ------------------------------------------------------------------------------------------------ 49 lab
class Lab(Tmp):
    def test_run_refuses_without_a_protocol_or_after_a_change(self):
        log = self.tmp / "exp.jsonl"
        with self.assertRaises(PermissionError):
            LB.run("TX-001", log_path=log)
        LB.register("TX-001", log_path=log, code_version="test")
        rows = chain_read(log)
        rows[0]["body"]["spec"]["parameters"]["rates_threshold_pp"] = 0.1          # tampered after registration
        log.write_text("\n".join(__import__("json").dumps(r) for r in rows) + "\n")
        with self.assertRaises(PermissionError):
            LB.run("TX-001", log_path=log)

    def test_not_point_in_time_data_is_refused(self):
        spec = dict(LB.protocols()["TX-001"], data=["sec-data warehouse"])
        with self.assertRaises(ValueError):
            LB.register("TX-X", spec, log_path=self.tmp / "e.jsonl", code_version="t")

    def test_statistics(self):
        t, df = LB.welch([1, 2, 3, 4, 5] * 10, [3, 4, 5, 6, 7] * 10)
        self.assertLess(t, -5)
        self.assertLess(LB.permutation([0.0] * 30, [1.0] * 30, reps=500), 0.01)
        self.assertGreater(LB.permutation([1.0, 2.0] * 15, [1.0, 2.0] * 15, reps=500), 0.3)

    def test_proposals_are_ranked_from_records(self):
        ps = LB.proposals({"reviews": []}, {"by_strategy": {"CORE (bot engine)": {"rates": {"rising": {"mean_monthly": 0.003}, "stable": {"mean_monthly": 0.009}}}}})
        self.assertEqual(ps, sorted(ps, key=lambda x: -x["score"]))
        self.assertTrue(all("origin" in p for p in ps))


# ------------------------------------------------------------------------------------------------ 54 readiness and release
class Readiness(Tmp):
    def evidence(self, **k):
        ev = {"code_present": True, "tests": {"t.py": {"ok": True, "ran": 3}}, "job": {"status": "HEALTHY", "crons": ["0 1 * * *"], "last_run": "x"},
              "health": {"status": "HEALTHY", "detail": ""}, "outputs": {}, "fresh": True, "integration": {"ok": True, "detail": ""},
              "security": {"ok": True, "detail": "clean"}, "perf_status": "VERIFIED"}
        ev.update(k)
        return ev

    def comp(self, **k):
        c = {"id": "x", "name": "x", "kind": "agent", "owner": "o", "scope": "research", "code": ["tools/fb46"], "tests": ["t.py"],
             "evidence": {"numerical": "tools/titan/perf.py", "failure_modes": "PLAYBOOK.md", "approval": "PLAYBOOK.md"}}
        c.update(k)
        return c

    def test_ladder(self):
        c = self.comp()
        ev = self.evidence()
        ev["requirements"] = INV.requirements(c, ev)
        self.assertEqual(INV.status(c, ev)[0], "ACTIVE")
        unreleased = self.comp(code=["tools/titan/_not_on_main_fixture.py"])
        saved = INV.on_main
        INV.on_main = lambda c_: False
        try:
            ev = self.evidence()
            ev["code_present"] = True
            ev["requirements"] = INV.requirements(unreleased, ev)
            self.assertEqual(INV.status(unreleased, ev)[0], "INTEGRATION TESTED")      # not merged: never production ready
        finally:
            INV.on_main = saved
        ev = self.evidence(tests={"t.py": {"ok": False, "detail": "1 failed"}})
        ev["requirements"] = INV.requirements(c, ev)
        self.assertEqual(INV.status(c, ev)[0], "DEGRADED")
        ev = self.evidence(code_present=False)
        ev["requirements"] = INV.requirements(c, ev)
        self.assertEqual(INV.status(c, ev)[0], "PROPOSED")
        c2 = self.comp(tests=[])
        ev = self.evidence(tests={}, integration={"ok": False, "detail": ""}, health=None, job=None)
        ev["requirements"] = INV.requirements(c2, ev)
        self.assertEqual(INV.status(c2, ev)[0], "IMPLEMENTED BUT UNTESTED")

    def test_unit_tests_alone_are_not_production_ready(self):
        c = self.comp(evidence={})
        ev = self.evidence(integration={"ok": False, "detail": ""}, job=None, health=None)
        ev["requirements"] = INV.requirements(c, ev)
        self.assertEqual(INV.status(c, ev)[0], "UNIT TESTED")

    def test_failing_integration_test_blocks_promotion(self):
        saved = (INV.run_tests, INV._jobs, INV._health)
        INV.run_tests = lambda paths, timeout=900: {p: {"ok": True, "ran": 1} for p in paths}
        INV._jobs = lambda: {"jobs": []}
        INV._health = lambda: {}
        try:
            bad = RL.demo_failing_test(self.tmp)
            m = RL.gate("t", "0", ["fb45.technical"], extra=[str(bad)], run_compat=False, log_path=self.tmp / "rel.jsonl")
            self.assertEqual(m["decision"], "BLOCKED")
            self.assertTrue(any("integration test" in b for b in m["blocked_by"]))
            self.assertTrue(m["rollback_point"])
            self.assertEqual(len(chain_read(self.tmp / "rel.jsonl")), 1)
            m2 = RL.gate("t", "0", ["fb45.technical"], trading=True, run_compat=False, record=False)
            self.assertTrue(any("owner's written approval" in b for b in m2["blocked_by"]))
        finally:
            INV.run_tests, INV._jobs, INV._health = saved


@unittest.skipUnless(HAVE_NP, "FB42 needs numpy and pandas")
class Allocation(unittest.TestCase):
    def test_candidates_and_dry_run_risk_review(self):
        from tools.titan import allocation as AL
        res = AL.evaluate()
        names = [c["name"][:2] for c in res["candidates"]]
        for n in ("A.", "B.", "C.", "D.", "E.", "F.", "G."):
            self.assertIn(n, names)
        for c in res["candidates"]:
            self.assertAlmostEqual(sum(c["weights"].values()), 1.0, places=6)
            self.assertEqual(set(c["expected_return_under_assumptions"]), set(AL.ASSUMPTIONS))
            self.assertTrue(math.isfinite(c["vol"]))
        rr = AL.risk_review(res)
        self.assertTrue(all("orders" in x for x in rr))


def committed_has_no_series():
    p = ROOT / "state" / "titan" / "credit_history.json"
    return not p.exists() or all("monthly" not in v for v in json.loads(p.read_text()).get("series", {}).values())


class DataAndReality(unittest.TestCase):
    def test_derived_stock_statistics_hold_no_prices(self):
        from tools.titan import data as DT
        from bot.opportunity import synthetic as SY
        d = SY.daily(["AAA", "SPY"], end="2026-12-04", n=400, seed=5, drift={"AAA": 0.001, "SPY": 0.0004})
        st = DT._stats(d["AAA"], d["SPY"])
        self.assertTrue(st["available"])
        self.assertAlmostEqual(st["ret_21"], d["AAA"][-1]["c"] / d["AAA"][-22]["c"] - 1, places=4)
        self.assertLessEqual(st["drawdown_252"], 0)
        self.assertEqual(set(st), {"available", "as_of", "ret_21", "ret_63", "ret_252", "drawdown_252", "vol_63", "beta_spy_252", "shock_window", "last_close"})
        self.assertFalse(DT._stats(d["AAA"][:100], d["SPY"])["available"])
        # the saved copy holds no raw price: the latest close stays in memory for the same run's valuation
        pub = DT.public_copy({"generated": "x", "stats": {"AAA": st}})
        self.assertNotIn("last_close", pub["stats"]["AAA"])
        self.assertIn("last_close", st)
        self.assertFalse(DT.valuation(stats=pub, sec={"AAA": {}}, save=False)["available"])
        self.assertEqual(DT.monthly_avg([("2020-01-02", 1.0), ("2020-01-03", 3.0), ("2020-02-03", 5.0)]), {"2020-01": 2.0, "2020-02": 5.0})

    def test_loss_making_companies_are_not_ranked_most_expensive(self):
        # found in the first real run (2026-12-05): a company with a loss had a negative earnings yield and was ranked
        # 'most expensive in its sector'; a loss has no P/E, so it must not be ranked at all
        from tools.titan import data as DT
        rows = {"LOSS": {"sector": "M", "earnings_yield": -0.21}, "DEAR": {"sector": "M", "earnings_yield": 0.02},
                "MID": {"sector": "M", "earnings_yield": 0.05}, "CHEAP": {"sector": "M", "earnings_yield": 0.10}, "NONE": {"sector": "M", "earnings_yield": None}}
        pct = DT.sector_ey_percentiles(rows)
        self.assertNotIn("LOSS", pct)
        self.assertNotIn("NONE", pct)
        self.assertEqual(pct, {"DEAR": 0.0, "MID": 0.5, "CHEAP": 1.0})

    def test_valuation_refuses_without_the_warehouse(self):
        from tools.titan import data as DT
        res = DT.valuation(stats={"stats": {}}, sec={}, save=False)
        self.assertFalse(res["available"])

    def test_credit_history_is_used_only_after_its_month_ends(self):
        D = RG.Data.__new__(RG.Data)
        D.credit = {"BAA10Y": {"2008-08": 3.0, "2008-09": 3.4, "2008-10": 5.0, "2008-11": 6.0}}
        self.assertEqual(D.credit_at("BAA10Y", "2008-10-15"), ("2008-09", 3.4))       # October's average is not known in October
        self.assertEqual(D.credit_at("BAA10Y", "2008-11-03", 2), ("2008-08", 3.0))
        m = {"trend": {"spy_vs_200d": 0, "200d_slope_20d": 0}, "volatility": {"percentile_252d": 0.5}, "rates": {"change_63d_pp": 0},
             "credit": {"baa_spread": 5.0, "baa_change_3m": 2.0}, "liquidity": {}, "correlation": {"avg_pairwise_63d": None}, "inflation": {"commodities_126d": None},
             "recession": {"sahm": None}, "sector_stress": []}
        self.assertEqual(RG.classify(m)["labels"]["credit"], "stressed")

    def test_ice_high_yield_values_are_not_saved_only_bands(self):
        # ICE forbids reproduction without permission: macro.json keeps the light and derived bands, the plugin fetches values itself
        import tools.macro as MA
        rows = [(f"2020-{1 + i // 4:02d}-{1 + 7 * (i % 4):02d}", 4.0 + (2.5 if i >= 15 else 0)) for i in range(16)]
        orig = MA.fred
        MA.fred = lambda sid, start="2000-01-01": rows if sid == "BAMLH0A0HYM2" else (_ for _ in ()).throw(RuntimeError("offline"))
        try:
            d = MA.build()
        finally:
            MA.fred = orig
        hy = d["series"]["BAMLH0A0HYM2"]
        self.assertEqual((hy["dates"], hy["values"]), ([], []))
        self.assertNotIn("latest", hy)
        self.assertTrue(hy["warn"] and hy["licensed"])
        self.assertEqual(hy["bands"][-1][1:], ["above 6", True])
        self.assertEqual(hy["bands"][0][1:], ["below 5", False])
        self.assertFalse(any(isinstance(x, float) for b in hy["bands"] for x in b))
        p = ROOT / "state" / "macro.json"
        if p.exists():                          # the committed file, once macro.yml has run with this code
            cur = json.loads(p.read_text())["series"].get("BAMLH0A0HYM2") or {}
            if cur.get("licensed"):
                self.assertEqual(cur.get("values"), [])

    def test_learning_regime_reads_the_band(self):
        from bot.learn import regime as LR
        orig = LR.ROOT
        tmp = Path(tempfile.mkdtemp())
        (tmp / "state").mkdir()
        (tmp / "state" / "macro.json").write_text(json.dumps({"series": {"BAMLH0A0HYM2": {"dates": [], "values": [], "bands": [
            ["2020-03-13", "5 to 6", True], ["2020-03-20", "above 6", True]]}}}))
        LR.ROOT = tmp
        try:
            self.assertEqual(LR._hy_spread("2020-03-20"), ("2020-03-13", "5 to 6"))     # strictly before the day
            self.assertIsNone(LR._hy_spread("2020-03-01"))
        finally:
            LR.ROOT = orig
            shutil.rmtree(tmp)

    def test_regime_outputs_hold_no_licensed_value(self):
        m = RG.measure(RG.Data(), "2026-12-04")
        self.assertFalse({"hy_spread", "hy_change_3m", "baa_spread", "baa_change_3m", "baa_spread_cited"} & set(m["credit"]))

    def test_moodys_series_is_not_committed_only_labels(self):
        # Moody's data (BAA10Y, AAA10Y) may not be redistributed or stored: the full series stays in the GitHub run,
        # the committed file keeps per-month labels and the last complete month as one cited figure
        from tools.titan import data as DT
        full = {"generated": "x", "source": "s", "errors": [], "series": {
            "BAA10Y": {"monthly": {"2008-07": 3.0, "2008-08": 3.1, "2008-09": 3.4, "2008-10": 5.0, "2008-11": 6.0}, "first": "2008-07-01", "last": "2008-11-20", "days": 100},
            "AAA10Y": {"monthly": {"2008-10": 2.0, "2008-11": 2.5}, "first": "2008-10-01", "last": "2008-11-20", "days": 40}}}
        pub = DT.credit_public(full)
        self.assertTrue(all("monthly" not in v for v in pub["series"].values()))
        b = pub["series"]["BAA10Y"]
        self.assertEqual(b["labels"], {"2008-07": "calm", "2008-08": "calm", "2008-09": "calm", "2008-10": "stressed", "2008-11": "stressed"})
        self.assertEqual(DT.credit_public({"series": {"BAA10Y": {"monthly": {"2020-01": 2.0, "2020-02": 2.1, "2020-03": 2.2, "2020-04": 2.8}, "last": "2020-05-01"}}})
                         ["series"]["BAA10Y"]["labels"]["2020-04"], "widening")             # +0.8 pp in 3 months, still below 3.5
        self.assertEqual(b["last_complete_month"], "2008-10")             # November is still partial on 20 Nov
        self.assertNotIn("latest", b)                                      # not even one Moody's value is kept
        self.assertNotIn("labels", pub["series"]["AAA10Y"])
        self.assertTrue(committed_has_no_series())
        D = RG.Data.__new__(RG.Data)
        D.credit_labels = b["labels"]
        self.assertEqual(D.credit_label_at("2008-11-03"), ("2008-10", "stressed"))   # point in time, like credit_at
        self.assertEqual(D.credit_label_at("2008-10-31"), ("2008-09", "calm"))
        m = {"trend": {"spy_vs_200d": 0, "200d_slope_20d": 0}, "volatility": {"percentile_252d": 0.5}, "rates": {"change_63d_pp": 0},
             "credit": {"baa_label": "widening", "baa_month": "2008-10"}, "liquidity": {}, "correlation": {"avg_pairwise_63d": None},
             "inflation": {"commodities_126d": None}, "recession": {"sahm": None}, "sector_stress": []}
        self.assertEqual(RG.classify(m)["labels"]["credit"], "widening")

    def test_reality_registries_are_read_not_written(self):
        p = ROOT / "state" / "reality" / "approvals.jsonl"
        before = p.read_bytes() if p.exists() else None
        ra = INV.reality_approvals()
        self.assertIn("pending", ra)
        lv = INV.evidence_levels()
        self.assertTrue(all(v in ("A", "B", "C", "D", "E", None) for v in lv.values()))
        self.assertEqual(before, p.read_bytes() if p.exists() else None)

    def test_audit_agrees_with_the_reality_ledger(self):
        res = PF.run()
        xc = res["reality_crosscheck"]
        if not xc.get("available"):
            self.skipTest("no REALITY ledger in this checkout")
        self.assertTrue(all(r_["result"] in ("MATCH", "EXPLAINED") for r_ in xc["rows"]), xc["rows"])


class NeverTrades(unittest.TestCase):
    def test_no_order_or_switch_code(self):
        code = "\n".join(p.read_text() for p in (ROOT / "tools" / "titan").glob("*.py") if p.name != "security.py")
        for w in ('"POST"', "/v2/orders", "submit_order", "live_trading_confirmed: true", "strategy_config.set", "strategy_config.activate", "anthropic", "openai"):
            self.assertNotIn(w, code, w)
        self.assertNotIn("robinhood", code.lower())


if __name__ == "__main__":
    unittest.main()


# ------------------------------------------------------------------------------------------------ isolation (INC-71-001)
# No test in this module may write inside the repository: tests/_isolation.py raises at the attempt.
import sys as _sys  # noqa: E402
from pathlib import Path as _P  # noqa: E402
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import _isolation  # noqa: E402
setUpModule, tearDownModule = _isolation.module_guard(__name__)
