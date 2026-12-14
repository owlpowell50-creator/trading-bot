"""Candlestick patterns and machine learning (tools/candles, PLAYBOOK section 47)."""
import ast
import json
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:  # the bots' bare Python 3.11 (daily run) has no numpy: this research tool's tests skip there
    raise unittest.SkipTest("numpy not installed: tools/candles is research only")

from tools.candles import data as D, forward as F, ml, patterns as P, run as R

ROOT = Path(__file__).resolve().parents[1]


def _series(rows, sym="X", start=0):
    """rows: list of (o, h, l, c)."""
    a = np.array(rows, dtype=float)
    dates = [f"{2010 + (start + k) // 250}-{1 + ((start + k) % 250) // 21:02d}-{1 + ((start + k) % 250) % 21:02d}"
             for k in range(len(rows))]
    return D.Series(sym, dates, a[:, 0], a[:, 1], a[:, 2], a[:, 3], np.ones(len(rows), dtype=bool), {})


def _trend(n, start=100.0, step=-1.0):
    """n plain candles moving by `step` a day: open at the previous close, a body of 60% of a 2-point range."""
    rows, c = [], start
    for _ in range(n):
        o, c2 = c, c + step
        hi, lo = max(o, c2) + 0.4, min(o, c2) - 0.4
        rows.append((o, hi, lo, c2))
        c = c2
    return rows


def _flag(rows, name):
    s = _series(rows)
    return bool(P.detect(s)[name][-1])


class Encoding(unittest.TestCase):
    def test_shares_add_to_one(self):
        s = _series(_trend(40) + [(10, 12, 7, 11)])
        e = P.encode(s)
        self.assertAlmostEqual(e["upper"][-1], 0.2)
        self.assertAlmostEqual(e["body"][-1], 0.2)
        self.assertAlmostEqual(e["lower"][-1], 0.6)
        tot = e["upper"] + np.abs(e["body"]) + e["lower"]
        self.assertTrue(np.allclose(tot, 1.0))

    def test_flat_candle_is_not_a_candle(self):
        rows = _trend(30) + [(70, 70, 70, 70)]
        s = _series(rows)
        s.ok[-1] = False
        f = P.detect(s)
        self.assertFalse(any(v[-1] for v in f.values()))
        self.assertFalse(np.isfinite(P.features(P.encode(s), "full")[-1]).all())

    def test_no_look_ahead(self):
        rng = np.random.default_rng(1)
        c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 300)))
        o = np.r_[100, c[:-1]] * (1 + rng.normal(0, 0.002, 300))
        h = np.maximum(o, c) * (1 + rng.uniform(0, 0.01, 300))
        l = np.minimum(o, c) * (1 - rng.uniform(0, 0.01, 300))
        full = _series(list(zip(o, h, l, c)))
        e_full, f_full = P.encode(full), P.detect(full)
        X_full = P.features(e_full, "full")
        for cut in (40, 120, 299):
            part = _series(list(zip(o[:cut], h[:cut], l[:cut], c[:cut])))
            e, f = P.encode(part), P.detect(part)
            np.testing.assert_array_equal(np.isnan(P.features(e, "full")), np.isnan(X_full[:cut]))
            np.testing.assert_allclose(np.nan_to_num(P.features(e, "full")), np.nan_to_num(X_full[:cut]))
            for k in f:
                np.testing.assert_array_equal(f[k], f_full[k][:cut], k)


class Rules(unittest.TestCase):
    def test_hammer_and_hanging_man(self):
        down, up = _trend(30, 100, -1), _trend(30, 50, 1)
        self.assertTrue(_flag(down + [(70, 70.2, 66, 70.1)], "hammer"))
        self.assertFalse(_flag(down + [(70, 70.2, 66, 70.1)], "hanging_man"))
        self.assertTrue(_flag(up + [(80, 80.2, 76, 80.1)], "hanging_man"))

    def test_shooting_star(self):
        up = _trend(30, 50, 1)
        self.assertTrue(_flag(up + [(80, 84, 79.9, 80.1)], "shooting_star"))

    def test_engulfing(self):
        down = _trend(30, 100, -1)              # last close 70, last candle 71 -> 70 (down)
        self.assertTrue(_flag(down + [(69.8, 71.5, 69.5, 71.3)], "bull_engulfing"))
        self.assertFalse(_flag(down + [(70.2, 71.5, 69.5, 71.3)], "bull_engulfing"))   # opens above the prior close
        up = _trend(30, 50, 1)                  # last candle 79 -> 80 (up)
        self.assertTrue(_flag(up + [(80.2, 80.5, 78.5, 78.7)], "bear_engulfing"))

    def test_morning_star_and_soldiers(self):
        down = _trend(30, 100, -1)
        rows = down + [(70, 70.2, 66.8, 67), (66.9, 67.2, 66.5, 66.95), (67, 69.6, 66.9, 69.5)]
        self.assertTrue(_flag(rows, "morning_star"))
        up = _trend(30, 50, 1)
        sold = up + [(80, 81.1, 79.9, 81), (80.5, 82.1, 80.4, 82), (81.5, 83.1, 81.4, 83)]
        self.assertTrue(_flag(sold, "three_white_soldiers"))

    def test_priority_and_class_list(self):
        self.assertEqual(P.CLASSES[0], "none")
        self.assertEqual(sorted(P.CLASSES[1:]), sorted(P.PATTERNS))
        n = 5
        flags = {k: np.zeros(n, dtype=bool) for k in P.PATTERNS}
        flags["doji"][2] = True
        flags["morning_star"][2] = True
        flags["doji"][3] = True
        y = P.classes(flags)
        self.assertEqual(P.CLASSES[y[2]], "morning_star")
        self.assertEqual(P.CLASSES[y[3]], "doji")
        self.assertEqual(y[0], 0)

    def test_every_pattern_has_a_direction_and_length(self):
        for k, (d, n) in P.PATTERNS.items():
            self.assertIn(d, (-1, 0, 1), k)
            self.assertIn(n, (1, 2, 3), k)


class Learning(unittest.TestCase):
    def test_models_learn_a_separable_problem(self):
        rng = np.random.default_rng(0)
        centers = rng.normal(0, 4, (4, 6))
        y = rng.integers(0, 4, 4000)
        X = centers[y] + rng.normal(0, 1, (4000, 6))
        for kind in ("logreg", "mlp"):
            m = ml.fit(kind, X[:3000], y[:3000], 4, epochs=30, lr=0.02 if kind == "logreg" else 0.01)
            sc = ml.scores(y[3000:], ml.predict(m, X[3000:]), 4)
            self.assertGreater(sc["accuracy"], 0.9, kind)
            self.assertEqual(sum(map(sum, sc["confusion"])), 1000)

    def test_network_beats_logistic_regression_on_xor(self):
        rng = np.random.default_rng(2)
        X = rng.uniform(-1, 1, (4000, 2))
        y = ((X[:, 0] > 0) ^ (X[:, 1] > 0)).astype(int)
        lr = ml.scores(y[3000:], ml.predict(ml.fit("logreg", X[:3000], y[:3000], 2, epochs=30), X[3000:]), 2)
        nn = ml.scores(y[3000:], ml.predict(ml.fit("mlp", X[:3000], y[:3000], 2, epochs=60, lr=0.01), X[3000:]), 2)
        self.assertLess(lr["accuracy"], 0.7)
        self.assertGreater(nn["accuracy"], 0.9)

    def test_scores(self):
        sc = ml.scores(np.array([0, 0, 1, 1, 2]), np.array([0, 1, 1, 1, 0]), 3)
        self.assertAlmostEqual(sc["accuracy"], 0.6)
        self.assertEqual(sc["confusion"], [[1, 1, 0], [0, 2, 0], [1, 0, 0]])
        self.assertAlmostEqual(sc["balanced_accuracy"], (0.5 + 1 + 0) / 3)

    def test_refuses_missing_values(self):
        with self.assertRaises(ValueError):
            ml.fit("logreg", np.array([[np.nan, 1.0]]), np.array([0]), 2)


def _panel(n_sym=6, n_days=1200, seed=5, drift=0.0):
    rng = np.random.default_rng(seed)
    days = [f"{2010 + k // 250}-{1 + (k % 250) // 21:02d}-{1 + (k % 250) % 21:02d}" for k in range(n_days)]
    series = {}
    for i in range(n_sym):
        r = rng.normal(drift, 0.01, n_days)
        c = 100 * np.exp(np.cumsum(r))
        o = c * np.exp(rng.normal(0, 0.003, n_days))
        series[f"S{i}"] = D.Series(f"S{i}", days, o, np.maximum(o, c) * 1.002, np.minimum(o, c) * 0.998, c,
                                   np.ones(n_days, dtype=bool), {})
    regime = {d: ("calm" if (k // 100) % 2 == 0 else "volatile") for k, d in enumerate(days)}
    return series, days, regime


class Forward(unittest.TestCase):
    def test_entry_next_open_exit_close(self):
        series, days, regime = _panel(2, 300)
        p = F.Panel(series, days, regime, horizons=(1, 5))
        s = series["S0"]
        self.assertAlmostEqual(p.fwd[1][0, 10], s.c[11] / s.o[11] - 1)
        self.assertAlmostEqual(p.fwd[5][0, 10], s.c[15] / s.o[11] - 1)
        self.assertTrue(np.isnan(p.fwd[5][0, -1]))

    def test_baseline_is_the_cell_mean(self):
        series, days, regime = _panel(2, 600)
        p = F.Panel(series, days, regime, horizons=(1,))
        cols = p.cell == p.cell[50]
        self.assertAlmostEqual(p.base[1][1, 50], np.nanmean(p.fwd[1][1, cols]))

    def test_random_events_are_not_significant_often(self):
        series, days, regime = _panel(6, 1200, seed=9)
        p = F.Panel(series, days, regime, horizons=(1, 5))
        rng = np.random.default_rng(3)
        hits = 0
        for k in range(30):
            ev = {"s": rng.integers(0, 6, 150), "d": rng.integers(0, 1150, 150)}
            r = F.test(p, ev, 5, 1, draws=200, seed=k)
            hits += r["p_signal"] < 0.05
        self.assertLessEqual(hits, 5)

    def test_a_planted_edge_is_found_and_costs_are_charged(self):
        series, days, regime = _panel(6, 1200, seed=11)
        rng = np.random.default_rng(4)
        d = rng.choice(np.arange(30, 1150), 200, replace=False)
        sy = rng.integers(0, 6, 200)
        for s_i, t in zip(sy, d):
            ser = series[f"S{s_i}"]
            ser.c[t + 1:] *= 1.01                     # +1% on the day after the pattern (open t+1 -> close t+1)
        p = F.Panel(series, days, regime, horizons=(1,))
        r = F.test(p, {"s": sy, "d": d}, 1, 1, draws=300)
        self.assertGreater(r["mean_excess"], 0.007)
        self.assertLess(r["p_signal"], 0.01)
        self.assertAlmostEqual(r["tradable_1x"], r["signal"] - F.COST_RT)
        self.assertAlmostEqual(r["tradable_2x"], r["signal"] - 2 * F.COST_RT)
        bear = F.test(p, {"s": sy, "d": d}, 1, -1, draws=300)
        self.assertLess(bear["tradable_1x"], 0)
        self.assertGreater(bear["p_tradable"], 0.5)

    def test_hac_without_lags_is_the_plain_t(self):
        x = np.array([0.1, -0.2, 0.3, 0.05, 0.0, 0.12])
        t = F.hac_t(x, np.arange(6.0) * 10, 0)
        plain = x.mean() / (x.std() / np.sqrt(len(x)))
        self.assertAlmostEqual(t, plain)
        self.assertLess(abs(F.hac_t(x, np.arange(6.0), 5)), abs(t) * 3)

    def test_holm(self):
        self.assertEqual(F.holm([0.01, 0.04, None, 0.03]), [0.04, 0.09, None, 0.09])


class FailClosed(unittest.TestCase):
    def test_no_regime_labels_refuses(self):
        import builtins
        real = builtins.__import__

        def fake(name, *a, **k):
            if name == "tools" and a and a[2] and "regime" in a[2]:
                raise ImportError("no tools.regime")
            if name == "tools.regime":
                raise ImportError("no tools.regime")
            return real(name, *a, **k)
        builtins.__import__ = fake
        try:
            with self.assertRaises(R.FailClosed):
                R.regime_labels()
        finally:
            builtins.__import__ = real

    def test_one_holdout_look_per_version_and_files(self):
        series, days, regime = _panel(3, 4300, seed=13, drift=0.0002)
        days = [f"{2010 + k // 252}-{1 + (k % 252) // 21:02d}-{1 + (k % 252) % 21:02d}" for k in range(4300)]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            csv = tmp / "prices.csv"
            lines = ["symbol,date,open,high,low,close,adjclose"]
            rng = np.random.default_rng(1)
            for sym in ("SPY", "AAA", "BBB"):
                c = 100 * np.exp(np.cumsum(rng.normal(0.0002, 0.01, 4300)))
                o = c * np.exp(rng.normal(0, 0.004, 4300))
                for d, oo, cc in zip(days, o, c):
                    lines.append(f"{sym},{d},{oo:.4f},{max(oo, cc) * 1.003:.4f},{min(oo, cc) * 0.997:.4f},{cc:.4f},{cc:.4f}")
            csv.write_text("\n".join(lines) + "\n")
            reg = {d: ("calm" if (k // 200) % 2 else "volatile") for k, d in enumerate(days)}
            kw = dict(prices_path=csv, regime=reg, symbols=["SPY", "AAA", "BBB"], draws=30,
                      epochs={"logreg": 2, "mlp": 2}, events=False, register=False,
                      holdout_path=tmp / "holdout.jsonl", out_path=tmp / "res.json", proposal_path=tmp / "prop.json")
            out = R.run(**kw)
            self.assertEqual(out["trials"]["trading"], 102)
            self.assertEqual(len(out["tests"]), 102)
            self.assertIn(out["verdict"], ("pass", "rejected"))
            prop = json.loads((tmp / "prop.json").read_text())
            self.assertNotEqual(prop["status"], "alive")
            for r in out["tests"]:
                for w in ("selection", "validation", "holdout", "replay"):
                    self.assertIn(w, r)
                if r["pattern"] == "doji":
                    self.assertFalse(r["decision"]["passed"])
            with self.assertRaises(R.FailClosed):
                R.run(**kw)                                    # a second look at the same version
            R.run(**{**kw, "version": 2})                     # a new version is allowed (one more look, one more trial)

    def test_dry_run_never_sees_later_windows(self):
        series, days, regime = _panel(2, 10)
        self.assertEqual(D.window_of("2020-12-31"), "selection")
        self.assertEqual(D.window_of("2021-01-04"), "validation")
        self.assertEqual(D.window_of("2023-01-03"), "holdout")
        self.assertEqual(D.window_of("2025-12-01"), "replay")


class Safety(unittest.TestCase):
    def test_no_trading_code(self):
        bad = ("submit_order", "place_order", "alpaca", "broker", "strategy_config", "killswitch", "halt.json",
               "off_switch", "hypotheses.json")
        for f in (ROOT / "tools" / "candles").glob("*.py"):
            src = f.read_text().lower()
            ast.parse(src)
            for b in bad:
                self.assertNotIn(b, src, f"{f.name} mentions {b}")


if __name__ == "__main__":
    unittest.main()
