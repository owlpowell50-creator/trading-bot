"""Generated with user_e_956e9d7d: the coded rule must match the confirmed reading, checked with independent, naive formulas."""
import random
import unittest

from tools.loop.strategies import user_e_956e9d7d as S


def naive_sma(c, i, n):
    return None if i + 1 < n else sum(c[i - n + 1:i + 1]) / n


def naive_rsi(c, i, n):
    if i < n:
        return None
    g = sum(max(c[k] - c[k - 1], 0) for k in range(1, n + 1)) / n
    l = sum(max(c[k - 1] - c[k], 0) for k in range(1, n + 1)) / n
    for k in range(n + 1, i + 1):
        ch = c[k] - c[k - 1]
        g = (g * (n - 1) + max(ch, 0)) / n
        l = (l * (n - 1) + max(-ch, 0)) / n
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)


def holds(cond, c, i):
    op = (lambda a, b: a < b) if cond["op"] == "<" else (lambda a, b: a > b)
    if cond["ind"] == "rsi":
        v = naive_rsi(c, i, cond["n"])
        return v is not None and op(v, cond["value"])
    if cond["ind"] == "price_vs_sma":
        v = naive_sma(c, i, cond["n"])
        return v is not None and op(c[i], v)
    if cond["ind"] == "sma_vs_sma":
        a, b = naive_sma(c, i, cond["n"]), naive_sma(c, i, cond["m"])
        return a is not None and b is not None and op(a, b)
    if cond["ind"] in ("price_vs_high", "price_vs_low"):
        if i < cond["n"]:
            return False
        w = c[i - cond["n"]:i]
        return op(c[i], max(w) if cond["ind"].endswith("high") else min(w))
    if i < cond["n"]:
        return False
    return op(c[i] / c[i - cond["n"]] - 1, cond["value"])


class GeneratedRule(unittest.TestCase):
    def test_matches_the_confirmed_rule(self):
        rng = random.Random(7)
        for trial in range(3):
            c, x = [], 100.0
            for _ in range(600):
                x *= 1 + rng.gauss(0.0003, 0.015)
                c.append(x)
            days = [f"d{k:04d}" for k in range(len(c))]
            t = S.targets({"SPY": c, "BIL": [1.0] * len(c)}, days, S.PARAMS)
            held = False
            for i in range(len(c)):
                if not held and all(holds(k, c, i) for k in S.SPEC["entry"]):
                    held = True
                elif held and any(holds(k, c, i) for k in S.SPEC["exit"]):
                    held = False
                self.assertEqual(bool(t[i]), held, f"day {i}: code and rule disagree")

    def test_long_only_and_one_symbol(self):
        c = [100 + k for k in range(300)]
        for w in S.targets({"SPY": c, "BIL": [1.0] * 300}, [str(k) for k in range(300)], S.PARAMS):
            self.assertTrue(set(w) <= {"SPY"} and all(v >= 0 for v in w.values()))


if __name__ == "__main__":
    unittest.main()
