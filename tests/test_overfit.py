"""The overfitting audit (tools/loop/overfit.py, PLAYBOOK section 29): noise data, the holdout look log, the rising
bar, the regime-change view, the gate functions and the dashboard panel. Nothing here writes the repository's state."""
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

from tools.evidence import bar
from tools.evidence import stats as S
from tools.loop import data as D, memory as M, overfit as OF, pipeline as P


def _closes(n=400, seed=1):
    rng = random.Random(seed)
    out = {}
    for s, start in (("SPY", 0), ("BIL", 0), ("EFA", 0), ("LATE", 150)):
        x, col = 100.0, []
        for i in range(n):
            if i < start:
                col.append(None)
                continue
            x *= math.exp(rng.gauss(0.0003 if s != "BIL" else 0.00005, 0.01 if s != "BIL" else 0.0001))
            col.append(x)
        out[s] = col
    out["SPY.high"] = [c * 1.01 for c in out["SPY"]]
    out["SPY.low"] = [c * 0.99 for c in out["SPY"]]
    return out


class Noise(unittest.TestCase):
    def test_shuffle_keeps_every_move_and_destroys_the_order(self):
        c = _closes()
        syn = OF.synthetic(c, "shuffle", random.Random(5))
        lr = lambda col: sorted(round(math.log(b / a), 12) for a, b in zip(col, col[1:]) if a and b)
        self.assertEqual(lr(c["SPY"]), lr(syn["SPY"]))
        self.assertNotEqual(c["SPY"], syn["SPY"])
        self.assertEqual(syn["SPY"][0], c["SPY"][0])

    def test_availability_and_pseudo_series_are_kept(self):
        c = _closes()
        for kind in ("shuffle", "random_walk"):
            syn = OF.synthetic(c, kind, random.Random(2))
            self.assertTrue(all(x is None for x in syn["LATE"][:150]))
            self.assertTrue(all(x is not None for x in syn["LATE"][150:]))
            for i in range(len(c["SPY"])):
                self.assertAlmostEqual(syn["SPY.high"][i] / syn["SPY"][i], 1.01, places=9)
                self.assertGreater(syn["SPY.high"][i], syn["SPY.low"][i])

    def test_random_walk_keeps_mean_volatility_and_correlation_roughly(self):
        rng = random.Random(9)
        n = 3000
        a, b = [100.0], [100.0]
        for _ in range(n - 1):
            z = rng.gauss(0, 1)
            a.append(a[-1] * math.exp(0.0004 + 0.01 * z))
            b.append(b[-1] * math.exp(0.0001 + 0.01 * (0.8 * z + 0.6 * rng.gauss(0, 1))))
        syn = OF.synthetic({"A": a, "B": b}, "random_walk", random.Random(1))
        ra = [math.log(y / x) for x, y in zip(syn["A"], syn["A"][1:])]
        rb = [math.log(y / x) for x, y in zip(syn["B"], syn["B"][1:])]
        ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
        sa = math.sqrt(sum((x - ma) ** 2 for x in ra) / len(ra))
        sb = math.sqrt(sum((x - mb) ** 2 for x in rb) / len(rb))
        corr = sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / len(ra) / sa / sb
        self.assertAlmostEqual(sa, 0.01, delta=0.001)
        self.assertAlmostEqual(corr, 0.8, delta=0.06)

    def test_a_real_timing_edge_beats_its_noise_and_a_fake_one_does_not(self):
        from tools.loop.strategies import base as SB

        class Trend:                                 # hold SPY after an up-move: works only if moves persist
            UNIVERSE = ("SPY",)
            GRID = {"n": [3, 5, 10]}

            @staticmethod
            def targets(closes, days, p, filters=()):
                out = []
                for i in range(len(days)):
                    r = SB.ret_over(closes["SPY"], i, p["n"])
                    out.append(None if r is None else ({"SPY": 0.5} if r > 0 else {}))
                return out

        def market(phi, seed):
            rng = random.Random(seed)
            spy, bil, e = [100.0], [100.0], 0.0
            for _ in range(1500):
                e = phi * e + rng.gauss(0, 0.01)
                spy.append(spy[-1] * math.exp(e))
                bil.append(bil[-1] * 1.00005)
            return {"SPY": spy, "BIL": bil}
        days = [f"d{i:05d}" for i in range(1501)]

        def p_value(closes):
            real = max(v["sharpe"] for v in OF._rule_tracks(Trend, [[]], days, closes).values())
            rng = random.Random(1)
            win = [max(v["sharpe"] for v in OF._rule_tracks(Trend, [[]], days, OF.synthetic(closes, "shuffle", rng)).values())
                   for _ in range(19)]
            return (1 + sum(1 for x in win if x >= real)) / 20
        self.assertLessEqual(p_value(market(0.3, 2)), OF.NOISE_P)       # persistent moves: the rule has an edge
        self.assertGreater(p_value(market(0.0, 2)), OF.NOISE_P)         # a random walk: the same rule is noise

    def test_a_real_family_runs_on_noise_and_reports_the_distribution(self):
        r = OF.noise_test("halloween", [[]], draws=2)
        self.assertEqual(r["rules"], 1)
        self.assertEqual(r["build_period"][1], bar.DEV_END)
        for kind in ("shuffle", "random_walk"):
            self.assertEqual(r["noise"][kind]["draws"], 2)
            self.assertIsNotNone(r["noise"][kind]["p"])
        self.assertEqual(sum(r["histogram_real"]), 1)


class Holdout(unittest.TestCase):
    def test_once_per_idea_then_burned_and_counted(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "looks.jsonl"
            first = OF.before_look("loop:x", 1, p)
            self.assertEqual(first, {"prior": 0, "extra_trial": 0, "burned": False})
            OF.record_look("loop:x", 1, by="t", purpose="t", path=p)
            self.assertFalse(OF.holdout_state("loop:x", p)["burned"])
            with self.assertRaises(OF.RepeatLook):          # the same version twice
                OF.before_look("loop:x", 1, p)
            second = OF.before_look("loop:x", 2, p)          # a patched version: a second look
            self.assertEqual(second["extra_trial"], 1)
            lk = OF.record_look("loop:x", 2, by="t", purpose="t", declared=True, path=p)
            self.assertTrue(lk["counts_as_new_trial"])
            st = OF.holdout_state("loop:x", p)
            self.assertTrue(st["burned"])
            self.assertEqual(st["looks"], 2)
            self.assertTrue(OF.verify(p)["ok"])
            # a declared extra trial is not counted twice; an undeclared one is
            OF.record_look("loop:x", 3, by="t", purpose="t", declared=False, path=p)
            self.assertEqual(OF.tries("loop:x", Path(d) / "none.jsonl", p)["extra_looks"], 1)

    def test_an_informal_look_burns_the_holdout(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "looks.jsonl"
            OF.record_look("loop:y", None, by="quick check", purpose="t", formal=False, time_known=False, path=p)
            self.assertTrue(OF.holdout_state("loop:y", p)["burned"])
            self.assertEqual(OF.before_look("loop:y", 1, p)["extra_trial"], 1)

    def test_backfill_is_honest_and_runs_once(self):
        with tempfile.TemporaryDirectory() as d:
            p, reg = Path(d) / "looks.jsonl", Path(d) / "holdout.jsonl"
            rows = [{"seq": 1, "kind": "holdout_touch", "recorded_at": "2026-12-12T17:13:38Z",
                     "data": {"family": "loop:tsmom", "by": "loop:tsmom@v1", "purpose": "p"}},
                    {"seq": 2, "kind": "holdout_touch", "recorded_at": "2026-12-12T17:37:45Z",
                     "data": {"family": "loop:country_mom", "by": "loop:country_mom@v1", "purpose": "p"}},
                    {"seq": 3, "kind": "holdout_touch", "recorded_at": "2026-12-12T17:37:50Z",
                     "data": {"family": "loop:country_mom", "by": "loop:country_mom@v2", "purpose": "p"}},
                    {"seq": 4, "kind": "holdout_touch", "recorded_at": "2026-12-01T00:00:00Z",
                     "data": {"family": "orb", "by": "x", "purpose": "p"}}]
            reg.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
            self.assertTrue(OF.backfill(p, reg)["done"])
            self.assertFalse(OF.backfill(p, reg)["done"])
            self.assertFalse(OF.holdout_state("loop:tsmom", p)["burned"])
            cm = OF.holdout_state("loop:country_mom", p)
            self.assertEqual((cm["looks"], cm["informal_looks"], cm["burned"]), (3, 1, True))
            self.assertEqual([h["at"] for h in cm["history"]], [OF.HUNT_QUICK_CHECKS_BY, "2026-12-12T17:37:45Z", "2026-12-12T17:37:50Z"])
            self.assertTrue(OF.holdout_state("loop:vix_ts", p)["burned"])       # hunt module, only looked at informally
            self.assertEqual(OF.looks("orb", p), [])                            # not the loop's: left alone


class Tries(unittest.TestCase):
    def test_the_bar_rises_with_every_try_and_matches_the_deflated_sharpe(self):
        bars = [OF.bar_sharpe(n, 3400) for n in (1, 2, 10, 100, 1000)]
        self.assertEqual(bars, sorted(bars))
        self.assertLess(bars[0], bars[-1])
        rng = random.Random(4)
        n, trials = 3400, 50
        target = OF.bar_sharpe(trials, n) / math.sqrt(252)
        z = [rng.gauss(0, 1) for _ in range(n)]
        m = sum(z) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in z) / n)
        r = [(x - m) / sd * 0.01 + target * 0.01 for x in z]          # Sharpe exactly at the bar
        self.assertAlmostEqual(S.deflated_sharpe(r, trials), bar.DSR_MIN, delta=0.02)


class Regimes(unittest.TestCase):
    def test_finds_the_crash_and_scores_three_phases(self):
        days = [f"2010-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(336)]
        spy = [100 * (1.001 ** i) for i in range(150)]
        spy += [spy[-1] * (0.99 ** (i + 1)) for i in range(40)]             # about -33%
        spy += [spy[-1]] * (len(days) - len(spy))
        ep = OF.episodes(spy, days)
        self.assertEqual(len(ep), 1)
        self.assertEqual(ep[0]["peak"], days[149])
        self.assertEqual(ep[0]["low"], days[189])
        self.assertLess(ep[0]["fall"], -0.3)
        cash = [0.0] * (len(days) - 1)                                       # a strategy that sits in cash
        rc = OF.regime_change(days[1:], cash, spy, days)
        g = rc["average_gap_vs_spy"]
        self.assertLess(g["calm"], 0)          # missed the rise
        self.assertGreater(g["crash"], 0)      # avoided the fall
        self.assertEqual(rc["lost_less_than_spy_in_crash"], "1/1")
        self.assertTrue(rc["breaks_after_change"] is False)

    def test_shallow_dips_are_not_crashes(self):
        days = [f"d{i:04d}" for i in range(300)]
        spy = [100 + 5 * math.sin(i / 10) for i in range(300)]
        self.assertEqual(OF.episodes(spy, days), [])


class Gates(unittest.TestCase):
    def test_verdict_for_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            v = OF.verdict_for("loop:nothing", path=Path(d) / "none.json")
            self.assertFalse(v["passed"])
            self.assertEqual(v["verdict"], "not audited")
            f = Path(d) / "o.json"
            f.write_text(json.dumps({"strategies": {"loop:a": {"family": "loop:a", "version": 2, "verdict": OF.PASS,
                                                               "passed": True, "tries": {"total": 3}, "holdout": {"used": True}}}}))
            self.assertTrue(OF.verdict_for("a", path=f)["passed"])
            self.assertFalse(OF.verdict_for("loop:a", 1, path=f)["passed"])      # another version: not audited

    def test_outside_audit_counts_tries_logs_the_look_and_burns_a_second(self):
        rng = random.Random(3)
        dates = [f"{2015 + i // 252}-{1 + (i % 252) // 21:02d}-{1 + (i % 252) % 21:02d}" for i in range(252 * 9)]
        variants = {f"v{k}": {d: rng.gauss(0.0002, 0.01) for d in dates} for k in range(6)}
        with tempfile.TemporaryDirectory() as d:
            kw = dict(path=Path(d) / "a.jsonl", looks_path=Path(d) / "l.jsonl", registry_path=Path(d) / "reg.jsonl")
            a1 = OF.audit({"name": "noise idea", "variants": variants, "chosen": "v0", "tries": 40}, **kw)
            self.assertFalse(a1["passed"])
            self.assertEqual(a1["tries"], 40)
            self.assertTrue(a1["holdout_used"])
            self.assertNotIn("holdout burned", a1["flags"])
            a2 = OF.audit({"name": "noise idea", "variants": variants, "chosen": "v0", "tries": 40}, **kw)
            self.assertIn("holdout burned", a2["flags"])
            self.assertEqual(len(M.records(kw["path"], "audit")), 2)
            self.assertFalse(OF.audit({"name": "x"}, **kw)["passed"])
            with self.assertRaises(ValueError):
                OF.audit({"name": "x", "variants": variants, "chosen": "missing"}, **kw)


class PipelineHook(unittest.TestCase):
    def test_a_second_look_is_an_extra_declared_trial_and_never_a_pass(self):
        with tempfile.TemporaryDirectory() as d:
            reg, log, ho = Path(d) / "reg.jsonl", Path(d) / "log.jsonl", Path(d) / "ho.jsonl"
            looks = OF.looks_path_for(log)
            self.assertNotEqual(looks, OF.LOOKS)
            OF.record_look("loop:halloween", None, by="earlier informal look", purpose="t", formal=False, path=looks)
            rec = P.run_idea("halloween", registry_path=reg, log_path=log, holdout_path=ho, write_ledger=False,
                             write_notes=False, skip_check=True, bootstrap_n=200)
            self.assertNotEqual(rec["verdict"], "pass")
            proto = [json.loads(x)["body"] for x in reg.read_text().splitlines()][0]
            self.assertEqual(proto["spec"]["trial_family"]["trials"], 2)                  # 1 grid point + 1 look
            self.assertTrue(any("not out of sample" in b for b in proto["spec"]["known_biases"]))
            self.assertEqual(rec["results"]["holdout_look"]["look_number"], 2)
            self.assertIn("episodes", rec["results"]["regime_change"])
            st = OF.holdout_state("loop:halloween", looks)
            self.assertEqual((st["looks"], st["burned"]), (2, True))
            self.assertEqual(OF.tries("loop:halloween", reg, looks)["total"], 2)           # declared: not added twice


class Panel(unittest.TestCase):
    def test_panel_renders_escaped_and_says_when_not_run(self):
        self.assertIn("Not run yet", OF.panel({}))
        row = {"family": "loop:a", "strategy": "a", "name": "<b>A</b>", "version": 1, "tested": True, "verdict": "holdout burned",
               "passed": False, "flags": [{"kind": "holdout", "headline": "holdout burned", "text": "2 looks"}],
               "tries": {"total": 13, "extra_looks": 1}, "tries_global": 700, "is_sharpe": 0.6, "oos_sharpe": 0.2,
               "deflated_sharpe": {"family": {"value": 0.8}, "global": {"value": 0.3}}, "pbo": 0.4,
               "holdout": {"used": True, "looks": 2}, "bar": {"global": 1.2},
               "noise": {"rules_sharpe": {"x": 0.6, "y": 0.1}, "winner_sharpe": 0.6,
                         "noise": {"shuffle": {"p": 0.3, "winners": [0.5, 0.7]}, "random_walk": {"p": 0.2, "winners": [0.4]}}},
               "regime_change": {"average_gap_vs_spy": {"calm": 0.01, "crash": -0.05, "after": 0.02},
                                 "lost_less_than_spy_in_crash": "2/6"}}
        h = OF.panel({"generated": "t", "settings": {"draws_per_kind": 20}, "tries": {"total": 700},
                      "loop_wide": {"rules": 2, "histogram_real": [0] * 20 + [1] * 20}, "strategies": {"loop:a": row}})
        for s in ("Overfitting check", "&lt;b&gt;A&lt;/b&gt;", "holdout burned", "13 family", "0.60 / 0.20", "yes (2 looks)", "<svg"):
            self.assertIn(s, h)
        self.assertNotIn("<b>A</b>", h)


if __name__ == "__main__":
    unittest.main()
