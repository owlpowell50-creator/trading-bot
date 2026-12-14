"""Market regime detection (tools/regime, PLAYBOOK section 37): no look-ahead, models recover planted regimes, the
plain-word naming, the stable interface, the study's timing and costs, and no trading code."""
import ast
import csv
import json
import math
import tempfile
import unittest
from pathlib import Path

import importlib.util

import tools.regime as R          # the reading interface: standard library only

HAVE_NP = importlib.util.find_spec("numpy") is not None
if HAVE_NP:
    import numpy as np
    from tools.regime import build as B, features as F, models as M, study as S

ROOT = Path(__file__).resolve().parents[1]


def _closes(n=900, seed=1):
    """Synthetic closes for every feature symbol on a business-day calendar: a calm rise, a crash, a recovery."""
    rng = np.random.default_rng(seed)
    import datetime as dt
    d0, days = dt.date(2008, 1, 1), []
    d = d0
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    vol = np.where((np.arange(n) > 500) & (np.arange(n) < 560), 0.04, 0.008)
    drift = np.where((np.arange(n) > 500) & (np.arange(n) < 560), -0.006, 0.0006)
    out = {}
    for s in F.SYMBOLS:
        if s.startswith("^"):
            base = 15 + 400 * vol
            out[s] = {dd: float(base[i] * (1.1 if s == "^VIX" and vol[i] > 0.01 else 1.0) * (1 if s == "^VIX" else 1.05))
                      for i, dd in enumerate(days)}
            continue
        r = drift + vol * rng.standard_normal(n) * (0.5 if s == "IEF" else 1.0)
        if s == "IEF":
            r = 0.0001 + 0.003 * rng.standard_normal(n)
        px = 100 * np.exp(np.cumsum(r))
        out[s] = {dd: float(px[i]) for i, dd in enumerate(days)}
    return out, days


@unittest.skipUnless(HAVE_NP, "needs numpy (the regime models)")
class Features(unittest.TestCase):
    def test_no_look_ahead(self):
        """Every feature row is the same when all later closes are removed."""
        cl, days = _closes()
        full = F.build(cl)
        idx = {d: i for i, d in enumerate(full["dates"])}
        for cut in (full["dates"][10], full["dates"][300], full["dates"][-1]):
            part = F.build({s: {d: v for d, v in ser.items() if d <= cut} for s, ser in cl.items()})
            self.assertEqual(part["dates"][-1], cut)
            np.testing.assert_allclose(part["X"][-1], full["X"][idx[cut]])

    def test_six_named_features_and_ranges(self):
        cl, _ = _closes()
        f = F.build(cl)
        self.assertEqual(f["names"], ("ret", "vol", "trend", "breadth", "credit", "vix_ts"))
        self.assertTrue(np.all((f["X"][:, 3] >= 0) & (f["X"][:, 3] <= 1)), "breadth is a share")
        self.assertTrue(np.all(np.isfinite(f["X"])))

    def test_carry_forward_never_backward(self):
        a = F._carry({"2020-01-02": 5.0}, ["2020-01-01", "2020-01-02", "2020-01-03"])
        self.assertTrue(math.isnan(a[0]))
        self.assertEqual(list(a[1:]), [5.0, 5.0])

    def test_sma_with_leading_gap(self):
        x = np.array([np.nan, np.nan, 1, 2, 3, 4.0])
        self.assertEqual(F._sma(x, 2)[3], 1.5)
        self.assertTrue(np.isnan(F._sma(x, 2)[2]))

    def test_splice_rescales_older_days_at_the_seam(self):
        out = F.splice({"a": 1.0, "b": 2.0}, {"b": 4.0, "c": 6.0})
        self.assertEqual(out, {"a": 2.0, "b": 4.0, "c": 6.0})


@unittest.skipUnless(HAVE_NP, "needs numpy (the regime models)")
class Models(unittest.TestCase):
    def _two_regimes(self, n=1200, seed=0):
        rng = np.random.default_rng(seed)
        state = np.zeros(n, int)
        for i in range(1, n):
            state[i] = state[i - 1] if rng.random() > 0.02 else 1 - state[i - 1]
        Z = np.where(state[:, None] == 0, rng.normal(-1.5, 0.5, (n, 3)), rng.normal(1.5, 0.5, (n, 3)))
        return Z, state

    def test_kmeans_recovers_planted_clusters(self):
        Z, st = self._two_regimes()
        km = M.kmeans(Z, k=2)
        agree = max(np.mean(km["labels"] == st), np.mean(km["labels"] != st))
        self.assertGreater(agree, 0.97)

    def test_hmm_recovers_states_and_is_sticky(self):
        Z, st = self._two_regimes()
        hm = M.hmm_fit(Z, k=2)
        lab = np.argmax(M.hmm_filter(Z, hm), axis=1)
        self.assertGreater(max(np.mean(lab == st), np.mean(lab != st)), 0.97)
        self.assertTrue(np.all(np.diag(hm["A"]) > 0.9), "regimes persist")

    def test_hmm_filter_uses_no_later_data(self):
        Z, _ = self._two_regimes(400)
        hm = M.hmm_fit(Z, k=2, iters=20)
        full = M.hmm_filter(Z, hm)
        for t in (5, 150, 399):
            np.testing.assert_allclose(M.hmm_filter(Z[:t + 1], hm)[-1], full[t])

    def test_deterministic(self):
        Z, _ = self._two_regimes(300)
        a, b = M.kmeans(Z, 3), M.kmeans(Z, 3)
        np.testing.assert_array_equal(a["centroids"], b["centroids"])


@unittest.skipUnless(HAVE_NP, "needs numpy (the regime models)")
class Naming(unittest.TestCase):
    def test_four_words_from_state_means(self):
        i = {n: k for k, n in enumerate(F.NAMES)}
        m = np.zeros((4, 6))
        m[0, [i["vol"], i["vix_ts"]]] = 3; m[0, [i["ret"], i["trend"], i["breadth"], i["credit"]]] = -3   # crash
        m[1, i["vol"]] = 1.0; m[1, i["trend"]] = -0.5                                                    # volatile
        m[2, i["trend"]] = 1.0; m[2, i["vol"]] = -1                                                       # calm uptrend
        m[3, i["trend"]] = 0.2; m[3, i["vol"]] = -0.2                                                     # sideways
        self.assertEqual(B.name_states(m), {0: "crash", 1: "volatile", 2: "calm uptrend", 3: "sideways"})

    def test_quarterly_refit_dates(self):
        days = ["2009-12-31", "2010-01-04", "2010-03-31", "2010-04-01", "2010-06-30", "2010-07-02", "2010-10-01", "2011-01-03"]
        self.assertEqual(B.refit_dates(days), ["2010-01-04", "2010-04-01", "2010-07-02", "2010-10-01", "2011-01-03"])


@unittest.skipUnless(HAVE_NP, "needs numpy (the regime models)")
class BuildAndInterface(unittest.TestCase):
    def test_fits_use_only_earlier_days_and_labels_are_point_in_time(self):
        cl, _ = _closes(900)
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            first = B.FIRST_FIT
            B.FIRST_FIT = "2009-06-01"
            try:
                r = B.run(cl, fits_path=t / "fits.json", labels_path=t / "labels.csv", today_path=t / "today.json")
                for day, f in r["fits"].items():
                    self.assertLess(f["data_through"], day)
                for row in r["rows"]:
                    self.assertLessEqual(row["fit"], row["date"])
                    self.assertIn(row["hmm"], R.WORDS)
                # the crash in the synthetic market (days 500-560) is labelled crash or volatile by the HMM
                hit = [x["hmm"] for x in r["rows"] if "2009-12-15" <= x["date"] <= "2010-02-15"]
                self.assertTrue(set(hit) & {"crash", "volatile"})
                # labels for early days do not change when later data arrives
                cut = r["rows"][len(r["rows"]) // 2]["date"]
                r2 = B.run({s: {d: v for d, v in ser.items() if d <= cut} for s, ser in cl.items()},
                           fits_path=t / "f2.json", labels_path=t / "l2.csv", today_path=t / "t2.json")
                early = {x["date"]: x["hmm"] for x in r2["rows"]}
                for x in r["rows"]:
                    if x["date"] in early:
                        self.assertEqual(early[x["date"]], x["hmm"], x["date"])
                self.assertEqual(json.loads((t / "today.json").read_text())["label"], r["rows"][-1]["hmm"])
                # a kept fit is never redone
                before = (t / "fits.json").read_text()
                B.run(cl, fits_path=t / "fits.json", labels_path=t / "labels.csv", today_path=t / "today.json")
                self.assertEqual(json.loads(before), json.loads((t / "fits.json").read_text()))
                # the stable interface
                R._rows.cache_clear()
                h = R.history("hmm", path=t / "labels.csv")
                self.assertEqual(len(h), len(r["rows"]))
                self.assertEqual(R.label_on("2099-01-01", path=t / "labels.csv"), r["rows"][-1]["hmm"])
                self.assertIsNone(R.label_on("1990-01-01", path=t / "labels.csv"))
                self.assertEqual(R.today(t / "today.json")["date"], r["rows"][-1]["date"])
            finally:
                B.FIRST_FIT = first

    def test_committed_files_verify_(self):
        from tools.regime.__main__ import verify
        if R.TODAY.exists():
            self.assertEqual(verify(), [])
            t = R.today()
            for k in ("date", "label", "model", "probabilities", "note"):
                self.assertIn(k, t)
            self.assertIn("not a trading signal", t["note"])


@unittest.skipUnless(HAVE_NP, "needs numpy (the regime models)")
class Study(unittest.TestCase):
    def test_label_of_previous_close(self):
        days = ["d1", "d2", "d3"]
        R._rows.cache_clear()
        orig = S.history
        S.history = lambda m: {"d1": "crash", "d2": "sideways"}
        try:
            self.assertEqual(S.prev_labels("hmm", days), {"d2": "crash", "d3": "sideways"})
        finally:
            S.history = orig

    def test_sizing_charges_switches_and_uses_cash(self):
        tr = {"r": {"a": 0.01, "b": 0.01, "c": 0.01}, "w": {"a": {"SPY": 1.0}, "b": {"SPY": 1.0}, "c": {"SPY": 1.0}}}
        cash = {"a": 0.0001, "b": 0.0001, "c": 0.0001}
        lab = {"b": "crash", "c": "calm uptrend"}
        out = S.sized(tr, cash, lab, ["a", "b", "c"], {"crash": 0.0})
        self.assertAlmostEqual(out["b"], 0.0001 - 1.0 * S.COST_BPS / 1e4)    # out to cash: one unit of turnover
        self.assertAlmostEqual(out["c"], 0.01 - 1.0 * S.COST_BPS / 1e4)      # back in
        self.assertNotIn("a", out)                                           # no label known: not scored

    def test_switch_turnover_between_strategies(self):
        T = {"x": {"r": {"a": 0.0, "b": 0.02}, "w": {"a": {"SPY": 1.0}, "b": {"SPY": 1.0}}},
             "y": {"r": {"a": 0.0, "b": 0.03}, "w": {"a": {"TLT": 1.0}, "b": {"TLT": 1.0}}}}
        out = S.switched(T, {"a": 0.0, "b": 0.0}, {"a": "calm uptrend", "b": "crash"}, ["a", "b"],
                         {"calm uptrend": "x", "crash": "y"})
        self.assertAlmostEqual(out["b"], 0.03 - 2.0 * S.COST_BPS / 1e4)

    def test_bootstrap_p_detects_a_better_track(self):
        rng = np.random.default_rng(1)
        c = [0.0] * 1000
        a = list(0.002 + 0.01 * rng.standard_normal(1000))
        b = list(0.0 + 0.01 * rng.standard_normal(1000))
        self.assertLess(S.boot_p(a, b, c, n=300), 0.05)
        self.assertGreater(S.boot_p(b, a, c, n=300), 0.5)

    def test_circular_shift_test(self):
        x = [1.0] * 100 + [0.0] * 300
        lab = ["crash"] * 100 + ["calm uptrend"] * 300
        self.assertLess(S._shift_p(x, lab, 199), 0.05)

    def test_study_results_are_committed_and_nothing_promoted(self):
        if not R.STUDY.exists():
            self.skipTest("study not run")
        s = json.loads(R.STUDY.read_text())
        self.assertEqual(s["windows"]["development"][1], "2020-12-31")
        for m in ("hmm", "kmeans"):
            self.assertIn(m, s["methods"])
        self.assertIsInstance(s["passes"], list)


class Interface(unittest.TestCase):
    """Standard library only: what other tools (journal, briefing, home page) read."""
    def test_committed_files_verify(self):
        from tools.regime.__main__ import verify
        if not R.TODAY.exists():
            self.skipTest("no regime files yet")
        self.assertEqual(verify(), [])
        t = R.today()
        for k in ("date", "label", "model", "probabilities", "note", "since"):
            self.assertIn(k, t)
        self.assertIn(t["label"], R.WORDS)
        self.assertIn("not a trading signal", t["note"])
        R._rows.cache_clear()
        self.assertEqual(R.label_on(t["date"]), t["label"])
        with self.assertRaises(ValueError):
            R.history("rules")


class Safety(unittest.TestCase):
    def test_no_trading_code(self):
        bad = ("place_order", "submit_order", "cancel_order", "alpaca", "broker", "strategy_config", "halt.json", "off_switch")
        for p in (ROOT / "tools" / "regime").glob("*.py"):
            src = p.read_text().lower()
            tree = ast.parse(p.read_text())
            names = {n.id.lower() for n in ast.walk(tree) if isinstance(n, ast.Name)} | \
                    {n.attr.lower() for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
            for b in ("place_order", "submit_order", "cancel_order"):
                self.assertNotIn(b, names, p.name)
            for b in ("alpaca", "halt.json", "off_switch", "strategy_config.json"):
                self.assertNotIn(b, src, p.name)


if __name__ == "__main__":
    unittest.main()
