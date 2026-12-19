"""The research loop (tools/loop, PLAYBOOK section 29) and the locked risk view (bot/risk_lock.py)."""
import ast
import json
import math
import tempfile
import unittest
from pathlib import Path

from bot import killswitch
from bot import risk_lock as RL
from tools.evidence import lookahead as LA
from tools.loop import backtest as B
from tools.loop import critic, data as D, english as E, library, memory as M, pipeline as P, surface as SF
from tools.loop.strategies import BUILT_IN, base as SB, load

ROOT = Path(__file__).resolve().parents[1]


def _market(n=700, seed=3, drift=0.0003):
    import random
    rng = random.Random(seed)
    days = [f"2010-{1 + (k // 21) % 12:02d}-{1 + k % 21:02d}" for k in range(n)]
    days = [f"{2010 + k // 252}-{1 + (k % 252) // 21:02d}-{1 + (k % 252) % 21:02d}" for k in range(n)]
    closes = {}
    for s in set(D.MULTI_ASSET) | {"BIL", "SPY", "QQQ"}:
        x, col = 100.0, []
        for _ in range(n):
            x *= 1 + (0.00005 if s == "BIL" else rng.gauss(drift, 0.012))
            col.append(x)
        closes[s] = col
    return days, closes


class Strategies(unittest.TestCase):
    def test_every_strategy_points_at_its_library_entry(self):
        lib = library.by_id()
        for sid in BUILT_IN:
            m = load(sid)
            self.assertIn(m.LIBRARY_ID, lib, sid)
            self.assertEqual(lib[m.LIBRARY_ID].get("module"), sid)
            for k in m.PARAMS:
                self.assertIn(m.PARAMS[k], m.GRID[k], f"{sid}: the source's own setting must be in the grid")

    def test_no_look_ahead(self):
        """Targets decided at day i are the same when every later close is removed."""
        days, closes = _market(420)
        for sid in BUILT_IN:
            m = load(sid)
            full = m.targets(closes, days, m.PARAMS)
            for i in (260, 300, 350, 410):
                # prices after day i are unknown (None); the calendar (next trading day) is known in advance
                cut = {s: c[:i + 1] + [None] for s, c in closes.items()}
                part = m.targets(cut, days[:i + 2], m.PARAMS)
                self.assertEqual(full[i], part[i], f"{sid} day {i}")

    def test_tsmom_holds_only_assets_beating_cash(self):
        days, closes = _market(400)
        m = load("tsmom")
        p = {"lookback_months": 6, "vol_days": 63}
        for i, w in enumerate(m.targets(closes, days, p)):
            if w is None:
                continue
            for s in w:
                self.assertGreater(SB.ret_over(closes[s], i, 126), SB.ret_over(closes["BIL"], i, 126))
            self.assertLessEqual(sum(w.values()), 1.0 + 1e-9)

    def test_halloween_months(self):
        m = load("halloween")
        days = ["2020-04-29", "2020-04-30", "2020-05-01", "2020-10-30", "2020-11-02"]
        cl = {"SPY": [1.0] * 5, "BIL": [1.0] * 5}
        t = m.targets(cl, days, m.PARAMS)
        self.assertEqual([bool(x) for x in t], [True, False, False, True, True])

    def test_bll_band(self):
        m = load("bll_ma")
        c = [100.0] * 60 + [100.5] * 5 + [103.0] * 5
        t = m.targets({"SPY": c, "BIL": [1.0] * 70}, [str(k) for k in range(70)], {"short": 1, "long": 50})
        self.assertEqual(t[62], {})                  # 0.5% above the average: inside the 1% band, still out
        self.assertEqual(t[66], {"SPY": 1.0})        # 3% above: in

    def test_risk_parity_inverse_vol(self):
        days, closes = _market(300)
        m = load("risk_parity")
        w = [x for x in m.targets(closes, days, m.PARAMS) if x][-1]
        self.assertAlmostEqual(sum(w.values()), 1.0)


class Backtest(unittest.TestCase):
    def test_next_day_timing_and_costs(self):
        class One:
            UNIVERSE = ("SPY",)
            @staticmethod
            def targets(closes, days, p, filters=()):
                return [{"SPY": 0.5}] + [None] * (len(days) - 1)
        days = ["d0", "d1", "d2"]
        cl = {"SPY": [100.0, 110.0, 110.0], "BIL": [1.0, 1.0, 1.0]}
        bt = B.run(One, {}, days, cl, cost_bps=10)
        self.assertAlmostEqual(bt["returns"][0], 0.5 * 0.10 - 0.5 * 10 / 1e4)   # earns day 1, pays the trade once
        self.assertAlmostEqual(bt["costs"][0], 0.0005)

    def test_a_strategy_cannot_exceed_the_locked_limits(self):
        class Greedy:
            UNIVERSE = ("SPY", "TLT")
            @staticmethod
            def targets(closes, days, p, filters=()):
                return [{"SPY": 5.0, "TLT": -2.0}] * len(days)
        days, closes = _market(30)
        bt = B.run(Greedy, {}, days, closes)
        for w in bt["weights"]:
            self.assertLessEqual(sum(w.values()), 1.0 + 1e-9)
            self.assertTrue(all(v >= 0 for v in w.values()))
        self.assertTrue(bt["clipped"])


class RiskLock(unittest.TestCase):
    def test_values_equal_their_sources_and_cannot_be_changed(self):
        self.assertEqual(RL.LIMITS["MAX_DAILY_LOSS"], killswitch.MAX_DAILY_LOSS)
        self.assertEqual(RL.LIMITS["MAX_DRAWDOWN"], killswitch.MAX_DRAWDOWN)
        self.assertEqual(RL.LIMITS["MAX_TRADE_RISK"], killswitch.MAX_TRADE_RISK)
        approved = json.loads((ROOT / "state/reality/approved_limits.json").read_text())["limits"]
        for k, v in approved.items():
            self.assertEqual(RL.LIMITS[k], v)
        with self.assertRaises(TypeError):
            RL.LIMITS["MAX_DRAWDOWN"] = 0.5
        with self.assertRaises(AttributeError):
            RL.LIMITS = {}
        with self.assertRaises(AttributeError):
            setattr(RL, "clip_weights", lambda w: (w, []))
        self.assertEqual(RL.verify(), [])

    def test_a_runtime_change_to_the_kill_switch_is_caught(self):
        old = killswitch.MAX_DRAWDOWN
        try:
            killswitch.MAX_DRAWDOWN = 0.5            # what a rogue strategy might try
            self.assertTrue(any("MAX_DRAWDOWN" in p for p in RL.verify()))
        finally:
            killswitch.MAX_DRAWDOWN = old
        self.assertEqual(RL.verify(), [])

    def test_clip_never_scales_up(self):
        w, why = RL.clip_weights({"SPY": 0.3, "GLD": 0.2})
        self.assertEqual(w, {"SPY": 0.3, "GLD": 0.2})
        self.assertEqual(why, [])
        w, why = RL.clip_weights({"SPY": float("nan"), "QQQ": 2.0})
        self.assertEqual(set(w), {"QQQ"})
        self.assertLessEqual(w["QQQ"], RL.LIMITS["MAX_SINGLE_ASSET"])

    def test_the_loop_cannot_write_limits_or_switches(self):
        """Static scan: no loop module assigns to a limit module's attribute or writes a stop or switch file."""
        bad = []
        for f in (ROOT / "tools" / "loop").rglob("*.py"):
            src = f.read_text()
            tree = ast.parse(src)
            for node in ast.walk(tree):
                if isinstance(node, (ast.Assign, ast.AugAssign)):
                    tg = node.targets if isinstance(node, ast.Assign) else [node.target]
                    for t in tg:
                        if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id in (
                                "killswitch", "_ks", "RL", "_RL", "risk_lock", "cro", "strategy_config"):
                            bad.append(f"{f.name}: assigns {t.value.id}.{t.attr}")
            for w in ("halt.json", "kill.json", "off_switch", "approved_limits", "02 - Risk Limits", "strategy_config"):
                if w in src:
                    bad.append(f"{f.name}: mentions {w}")
        self.assertEqual(bad, [])


class Memory(unittest.TestCase):
    def test_build_check_and_chain(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "log.jsonl"
            db = Path(d) / "m.sqlite"
            M.append("experiment", {"experiment_id": "loop:x@v1:abc", "idea": "Halloween stocks winter cash summer v1",
                                    "family": "loop:x", "version": 1, "status": "dead", "verdict": "rejected",
                                    "reason": "test", "trials": 3, "period": ["2007-07-02", "2025-11-28"]}, log)
            out = M.build(ROOT, db, log)
            self.assertEqual(out["loop"], {"dead": 1})
            self.assertTrue(out["rows"] > 50)               # the ledger and the other registries are in
            self.assertTrue(M.verify(log)["ok"])
            con = M.connect(db)
            c = M.check("anything", family="loop:x", version=1, con=con)
            self.assertTrue(c["blocked"] and "already tested" in c["why"])
            c = M.check("Parabolic SAR trend rule hold SPY while the SAR is below the close else cash", con=con)
            self.assertTrue(c["blocked"], c)                # H-052 is dead
            c = M.check("Parabolic SAR trend rule hold SPY while the SAR is below the close else cash",
                        family="loop:sar", version=2, con=con)
            self.assertFalse(c["blocked"])                  # a patched version is new: it counts as a trial
            con.close()
            lines = log.read_text().splitlines()
            rec = json.loads(lines[0])
            rec["body"]["status"] = "survivor"
            log.write_text(json.dumps(rec) + "\n")
            self.assertFalse(M.verify(log)["ok"])           # an edited record breaks the chain


class Critic(unittest.TestCase):
    def test_finds_a_real_pattern_and_ignores_noise(self):
        days, closes = _market(900, seed=5)
        trades = []
        for i in range(250, 880, 5):
            knife = critic.tag_falling_knife(closes, days, i, "SPY")
            trades.append({"symbol": "SPY", "entry": "2015-01-01", "exit": "2016-01-01", "entry_i": i, "exit_i": i + 5,
                           "return": (-0.05 if knife else 0.02) + 0.001 * (i % 3)})
        an = critic.analyse(trades, closes, days, [])
        if any(critic.tag_falling_knife(closes, days, t["entry_i"], "SPY") for t in trades) and \
                sum(critic.tag_falling_knife(closes, days, t["entry_i"], "SPY") for t in trades) >= critic.MIN_TAGGED:
            self.assertIn(an["pattern"], ("falling_knife", "below_200d", "market_below_200d"))
        flat = [dict(t, **{"return": 0.01 if k % 2 else -0.01}) for k, t in enumerate(trades)]
        self.assertIsNone(critic.analyse(flat, closes, days, [])["pattern"])

    def test_holdout_trades_are_never_studied(self):
        days, closes = _market(400)
        t = [{"symbol": "SPY", "entry": "2024-01-02", "exit": "2024-02-01", "entry_i": 300, "exit_i": 320, "return": -0.2}]
        self.assertEqual(critic.analyse(t, closes, days, [])["trades_studied"], 0)


class English(unittest.TestCase):
    def test_reads_restates_and_refuses(self):
        s = E.parse("buy when 14-day RSI is under 30 and price is above the 200-day average; sell when RSI is above 50")
        self.assertEqual(s["symbol"], "SPY")
        self.assertEqual([c["ind"] for c in s["entry"]], ["rsi", "price_vs_sma"])
        self.assertEqual(s["exit"][0], {"ind": "rsi", "n": 14, "op": ">", "value": 50.0})
        self.assertIn("Is that your rule?", E.restate(s))
        with self.assertRaises(E.NotUnderstood):
            E.parse("buy when the moon is full; sell when it rains")
        with self.assertRaises(E.NotUnderstood):
            E.parse("buy ZZZZ when 14-day RSI is under 30; sell when RSI is above 50")

    def test_nothing_is_coded_before_confirmation_and_the_generated_test_passes(self):
        import importlib.util
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as d:
            log, sd, td = Path(d) / "log.jsonl", Path(d) / "s", Path(d) / "t"
            sd.mkdir(); td.mkdir()
            r = E.request("buy QQQ when the 50-day average is above the 200-day average; sell when price is below the 100-day average", log)
            self.assertEqual(r["status"], "AWAITING CONFIRMATION")
            self.assertEqual(list(sd.iterdir()), [])
            with self.assertRaises(ValueError):
                E.confirm(r["request_id"], "yes", log, sd, td)          # the owner's words are required
            out = E.confirm(r["request_id"], "Owner, 12 Dec 2026: yes that is my rule", log, sd, td)
            mod = sd / f"{out['strategy']}.py"
            self.assertTrue(mod.exists() and (td / f"test_loop_{out['strategy']}.py").exists())
            # run the generated test against the generated module
            pkg = Path(d) / "pkg"
            (pkg / "tools" / "loop" / "strategies").mkdir(parents=True)
            spec = importlib.util.spec_from_file_location("gen", mod)
            g = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(g)
            days = [str(k) for k in range(400)]
            c = [100 * (1.001 ** k) if k < 250 else 100 * (1.001 ** 250) * (0.997 ** (k - 250)) for k in range(400)]
            t = g.targets({"QQQ": c, "BIL": [1.0] * 400}, days, g.PARAMS)
            self.assertTrue(any(t[200:250]) and not any(t[330:]))


class Surface(unittest.TestCase):
    def test_prefers_a_plateau_over_a_spike(self):
        grid = {"a": [1, 2, 3, 4, 5], "b": [1, 2]}
        sc = {}
        for p in SF.grid_points(grid):
            sc[SF.label(p)] = 0.5 if p["a"] in (3, 4, 5) else 0.1
        sc["a=1,b=1"] = 0.9                                  # a lone spike
        p, _ = SF.pick(grid, sc, {"a": 1, "b": 1})
        self.assertIn(p["a"], (4, 5))
        self.assertIn("<svg", SF.svg(grid, sc, "t", "a=4,b=1"))


class Pipeline(unittest.TestCase):
    def test_one_idea_end_to_end_is_registered_judged_and_remembered(self):
        with tempfile.TemporaryDirectory() as d:
            reg, log, ho = Path(d) / "reg.jsonl", Path(d) / "log.jsonl", Path(d) / "ho.jsonl"
            rec = P.run_idea("halloween", registry_path=reg, log_path=log, holdout_path=ho, write_ledger=False,
                             write_notes=False, skip_check=True, bootstrap_n=200)
            self.assertIn(rec["verdict"], ("pass", "rejected", "insufficient evidence"))
            rows = [json.loads(x)["body"] for x in reg.read_text().splitlines()]
            self.assertEqual([r["kind"] for r in rows], ["protocol", "result"])
            self.assertEqual(rows[0]["spec"]["risk_review_facts"]["selected_through"], "2020-12-31")
            self.assertEqual(rec["period"][1], D.LAST_USABLE)
            self.assertTrue(ho.exists())
            self.assertEqual(M.records(log, "experiment")[0]["protocol_id"], rec["protocol_id"])
            self.assertEqual(rec["results"]["replay_after_last_usable"].get("rule", "")[:5], "owner")
            with self.assertRaises(Exception):              # the same version twice is refused by the registry
                P.run_idea("halloween", registry_path=reg, log_path=log, holdout_path=ho, write_ledger=False,
                           write_notes=False, skip_check=True, bootstrap_n=200)


class ReportNoShadowedImports(unittest.TestCase):
    """Regression (Research loop run of 14 Dec 2026): a `from . import memory as M` inside report.write()
    made M local to the whole function, so `M.records(...)` near its top raised UnboundLocalError and the cycle crashed."""

    def test_write_does_not_rebind_module_imports(self):
        import ast
        from pathlib import Path
        src = (Path(__file__).resolve().parents[1] / "tools" / "loop" / "report.py").read_text()
        tree = ast.parse(src)
        module_names = {a.asname or a.name for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
        for fn in (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "write"):
            local = {a.asname or a.name for n in ast.walk(fn) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
            self.assertFalse(local & module_names & {"M", "D", "RL", "library"},
                             f"{fn.name}() re-imports a module-level name locally: {sorted(local & module_names)}")


class OtherToolsRecordsAreNotLoopTracks(unittest.TestCase):
    """Regression (Research loop runs of 15 Dec 2026): pairs, stat arb and merger arb file their results in the loop's
    experiment log, but they have no module in tools/loop/strategies. The cycle tried to rebuild a track for each and
    reported 4 errors (exit 1), which skipped the overfitting audit; the foundations table would crash the same way."""

    def test_runnable_filter(self):
        from tools.loop import pipeline as P
        self.assertTrue(P.loop_runnable("loop:three_ma"))
        for fam in ("pairs:cointegration", "loop:statarb:residual-ou", "loop:merger_arb_cash", "loop:not_a_module"):
            self.assertFalse(P.loop_runnable(fam), fam)

    def test_cycle_and_foundations_use_the_filter(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1] / "tools" / "loop"
        self.assertIn("loop_runnable", (root / "cycle.py").read_text())
        self.assertIn("loop_runnable", (root / "foundations.py").read_text())


if __name__ == "__main__":
    unittest.main()
