"""Tests for the day-trading strategy kernels (tools/daytrade_kernels.py): fills, stops, no look-ahead."""
import sys
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover - the bots' workflows run without numpy
    raise unittest.SkipTest("numpy not installed: day-trading kernel tests skipped (research-only)")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import daytrade_kernels as K  # noqa: E402


def day(closes, opens=None, highs=None, lows=None):
    """One session (1, 78) from lists (missing tail = flat at the last close)."""
    c = list(closes) + [closes[-1]] * (K.NB - len(closes))
    o = list(opens) if opens else [c[0]] + c[:-1]
    o = o + [c[len(o) - 1]] * (K.NB - len(o))
    h = list(highs) if highs else [max(a, b) for a, b in zip(o, c)]
    h = h + [max(a, b) for a, b in zip(o[len(h):], c[len(h):])]
    lo = list(lows) if lows else [min(a, b) for a, b in zip(o, c)]
    lo = lo + [min(a, b) for a, b in zip(o[len(lo):], c[len(lo):])]
    f = lambda x: np.array([x], np.float64)  # noqa: E731
    return f(o), f(h), f(lo), f(c)


class Kernels(unittest.TestCase):
    def test_orb_long_hits_target_at_its_level(self):
        # range 99-101 (3 bars), breakout close 101.5 at bar 3, entry at bar 4's open 101.6, target 101.6 + 3 x 2 = 107.6
        closes = [100, 100.5, 100.2, 101.5, 102, 103, 104, 105, 106, 107, 108.5, 108]
        opens = [100, 100, 100.5, 100.2, 101.6, 102, 103, 104, 105, 106, 107, 108.5]
        highs = [101, 100.8, 100.6, 101.6, 102.2, 103.2, 104.2, 105.2, 106.2, 107.2, 108.8, 108.6]
        lows = [99, 99.5, 99.8, 100.1, 101.5, 101.9, 102.9, 103.9, 104.9, 105.9, 106.9, 107.9]
        O, H, L, C = day(closes, opens, highs, lows)
        z = np.zeros((1, K.NB), bool)
        ls = z.copy(); ls[0, 3] = True
        r, n = K.simulate(O, H, L, C, ls, z, 0.0002, stop=lambda e, sd, k: np.array([99.0]),
                          target=lambda e, sd, k: e + sd * 3.0 * 2.0, first=3, last=66)
        self.assertEqual(n[0], 1)
        self.assertAlmostEqual(r[0], (107.6 - 101.6) / 101.6 - 0.0002, places=9)

    def test_stop_gapped_through_fills_at_the_open(self):
        closes = [100, 100.5, 100.2, 101.5, 100.0, 97.5]
        opens = [100, 100, 100.5, 100.2, 101.6, 98.0]       # bar 5 opens below the 99 stop
        highs = [101, 100.8, 100.6, 101.6, 101.7, 98.2]
        lows = [99, 99.5, 99.8, 100.1, 99.5, 97.0]
        O, H, L, C = day(closes, opens, highs, lows)
        z = np.zeros((1, K.NB), bool); ls = z.copy(); ls[0, 3] = True
        r, n = K.simulate(O, H, L, C, ls, z, 0.0, stop=lambda e, sd, k: np.array([99.0]), first=3, last=66)
        self.assertAlmostEqual(r[0], (98.0 - 101.6) / 101.6, places=9)

    def test_flat_at_the_1555_open(self):
        closes = [100] * 77 + [110]
        opens = [100] * 77 + [105]
        O, H, L, C = day(closes, opens)
        z = np.zeros((1, K.NB), bool); ls = z.copy(); ls[0, 10] = True
        r, _ = K.simulate(O, H, L, C, ls, z, 0.0, first=1, last=66)
        self.assertAlmostEqual(r[0], (105 - 100) / 100, places=9)      # exits at 105, never sees the 110 close

    def test_indicators_are_causal(self):
        rng = np.random.default_rng(1)
        C = 100 + np.cumsum(rng.normal(0, 0.1, (6, K.NB)), axis=1)
        H, L = C + 0.05, C - 0.05
        C2, H2, L2 = C.copy(), H.copy(), L.copy()
        C2[4:] += 3; H2[4:] += 3; L2[4:] += 3                    # change only days 4-5
        for a, b in ((K.rsi(C, 7), K.rsi(C2, 7)), (K.stoch(H, L, C, 14)[0], K.stoch(H2, L2, C2, 14)[0]),
                     (K.macd(C, 12, 26, 9)[1], K.macd(C2, 12, 26, 9)[1])):
            np.testing.assert_allclose(a[:4], b[:4])

    def test_no_kernel_looks_ahead_across_days(self):
        """Changing every bar from day 200 on must leave every family's results before day 200 unchanged."""
        syms = ["SPY", "QQQ", "AAPL"]
        dates, O, H, L, C, V = K.synthetic(D=260, symbols=syms, seed=3)
        O2, H2, L2, C2, V2 = (x.copy() for x in (O, H, L, C, V))
        rng = np.random.default_rng(9)
        f = np.exp(rng.normal(0, 0.02, (len(syms), 60, 1))).astype(np.float32)
        for m in (O2, H2, L2, C2):
            m[:, 200:] *= f
        seen = set()
        for g, (fam, p) in enumerate(K.genotypes()):
            if fam in seen and fam != "ORB_PAIR":
                continue
            seen.add(fam)
            for j, s in enumerate(syms):
                pair = None
                if s in ("SPY", "QQQ"):
                    o_ = syms.index("QQQ" if s == "SPY" else "SPY")
                    pair, pair2 = (O[o_], H[o_], L[o_], C[o_]), (O2[o_], H2[o_], L2[o_], C2[o_])
                elif fam == "ORB_PAIR":
                    continue
                a, _ = K.kernel(fam, p, O[j], H[j], L[j], C[j], V[j], K.daily_context(O[j], H[j], L[j], C[j]), 0.0002, s, pair)
                b, _ = K.kernel(fam, p, O2[j], H2[j], L2[j], C2[j], V2[j], K.daily_context(O2[j], H2[j], L2[j], C2[j]), 0.0002, s,
                                pair2 if pair else None)
                np.testing.assert_allclose(a[:200], b[:200], err_msg=f"{fam} {p} {s}")

    def test_gap_kernels_trade_on_real_gaps(self):
        dates, O, H, L, C, V = K.synthetic(D=200, symbols=["SPY"], seed=2)
        ctx = K.daily_context(O[0], H[0], L[0], C[0])
        for mode in ("fade", "go"):
            r, n = K.kernel("GAP", dict(gap=0.005, mode=mode), O[0], H[0], L[0], C[0], V[0], ctx, 0.0002, "SPY")
            self.assertGreater(int(n.sum()), 10, mode)          # gaps of over 0.5% happen and get traded

    def test_random_control_is_reproducible(self):
        dates, O, H, L, C, V = K.synthetic(D=60, symbols=["AAPL"], seed=4)
        ctx = K.daily_context(O[0], H[0], L[0], C[0])
        a, _ = K.kernel("RANDOM", dict(seed=3), O[0], H[0], L[0], C[0], V[0], ctx, 0.0004, "AAPL")
        import subprocess
        code = ("import sys; sys.path.insert(0, '.'); from tools import daytrade_kernels as K; "
                "d,O,H,L,C,V = K.synthetic(D=60, symbols=['AAPL'], seed=4); c = K.daily_context(O[0],H[0],L[0],C[0]); "
                "print(repr(float(K.kernel('RANDOM', dict(seed=3), O[0],H[0],L[0],C[0],V[0], c, 0.0004, 'AAPL')[0].sum())))")
        out = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        self.assertAlmostEqual(float(out.stdout.strip()), float(a.sum()), places=12)   # a fresh process gives the same draws

    def test_skill_core_caps_risk_and_trades(self):
        syms = ["SPY"] + K.STOCKS[:5]
        dates, O, H, L, C, V = K.synthetic(D=120, symbols=syms, seed=5)
        out, trades = K.live_skill_core(dates, O, H, L, C, symbols=syms)
        per_day = {}
        for d, s, r, rf in trades:
            per_day[d] = per_day.get(d, 0) + 1
            self.assertLessEqual(rf, 0.005 + 1e-12)
        self.assertTrue(all(v <= 3 for v in per_day.values()))
        self.assertEqual(len(out), len(dates))


if __name__ == "__main__":
    unittest.main()
