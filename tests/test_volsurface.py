"""tools/volsurface: Black-Scholes inversion, bad-quote checks, surface build, read-only client, Part B mechanics."""
import json
import math
import tempfile
import unittest
from pathlib import Path

from tools.volsurface import bs, chain, charts, crashtest as C, history as Hh, surface
from tools.volsurface.__main__ import synthetic_chain, verify


class BlackScholes(unittest.TestCase):
    def test_textbook_value(self):
        # Hull: S=42, K=40, r=10%, sigma=20%, T=0.5 -> call 4.76, put 0.81
        self.assertAlmostEqual(bs.bs_price(42, 40, 0.5, 0.10, 0, 0.2, "call"), 4.76, places=2)
        self.assertAlmostEqual(bs.bs_price(42, 40, 0.5, 0.10, 0, 0.2, "put"), 0.81, places=2)

    def test_put_call_parity(self):
        for K in (80, 100, 125):
            c = bs.bs_price(100, K, 0.7, 0.03, 0.015, 0.3, "call")
            p = bs.bs_price(100, K, 0.7, 0.03, 0.015, 0.3, "put")
            self.assertAlmostEqual(c - p, 100 * math.exp(-0.015 * 0.7) - K * math.exp(-0.03 * 0.7), places=10)

    def test_round_trip_grid(self):
        worst = 0.0
        for S in (50.0, 600.0):
            for K in (0.6, 0.8, 0.95, 1.0, 1.05, 1.3):
                for T in (3 / 365, 0.1, 1.0, 2.5):
                    for sig in (0.05, 0.2, 0.6, 1.5):
                        for kind in ("call", "put"):
                            p = bs.bs_price(S, S * K, T, 0.04, 0.01, sig, kind)
                            lo, _ = bs.bounds(S, S * K, T, 0.04, 0.01, kind)
                            if p - lo < 1e-6 * S:
                                continue      # time value below what a quote could carry
                            iv = bs.implied_vol(p, S, S * K, T, 0.04, 0.01, kind)
                            self.assertIsNotNone(iv, (S, K, T, sig, kind))
                            worst = max(worst, abs(iv - sig))
        self.assertLess(worst, 1e-5)

    def test_impossible_prices_return_none(self):
        self.assertIsNone(bs.implied_vol(0.0, 100, 100, 0.5, 0.0, 0.0, "call"))
        self.assertIsNone(bs.implied_vol(101.0, 100, 100, 0.5, 0.0, 0.0, "call"))      # above the spot
        self.assertIsNone(bs.implied_vol(5.0, 110, 100, 0.5, 0.0, 0.0, "call"))        # below intrinsic
        self.assertIsNone(bs.implied_vol(float("nan"), 100, 100, 0.5, 0.0, 0.0, "put"))

    def test_bad_quotes(self):
        ok = bs.check_quote(2.0, 2.1, 100, 95, 0.1, 0.03, 0.0, "put")
        self.assertIsNone(ok)
        self.assertEqual(bs.check_quote(0, 0.1, 100, 95, 0.1, 0.03, 0, "put"), "no bid")
        self.assertIn("crossed", bs.check_quote(2.1, 2.0, 100, 95, 0.1, 0.03, 0, "put"))
        self.assertIn("spread", bs.check_quote(1.0, 3.0, 100, 95, 0.1, 0.03, 0, "put"))
        self.assertIn("days", bs.check_quote(2.0, 2.1, 100, 95, 1 / 365, 0.03, 0, "put"))
        self.assertIn("intrinsic", bs.check_quote(4.9, 5.0, 100, 105, 0.1, 0.0, 0, "put"))
        self.assertIn("mid below", bs.check_quote(0.01, 0.02, 100, 70, 0.1, 0.0, 0, "put"))
        self.assertEqual(bs.check_quote(None, 1, 100, 95, 0.1, 0, 0, "put"), "no two-sided quote")


class BinomialCrossCheck(unittest.TestCase):
    """The quant-foundations thread's tree pricer (tools/pricing/options.py), when it is on this branch."""

    def setUp(self):
        try:
            from tools.pricing import options as T   # noqa: F401
        except ImportError:
            self.skipTest("tools/pricing/options.py (binomial tree) not on this branch yet")
        self.T = T

    def test_european_matches(self):
        for K in (80, 100, 120):
            for kind in ("call", "put"):
                a = self.T.price(100, K, 0.5, 0.04, 0.01, 0.25, kind, american=False, steps=500)
                self.assertAlmostEqual(a, bs.bs_price(100, K, 0.5, 0.04, 0.01, 0.25, kind), delta=1e-3)

    def test_otm_put_early_exercise_small(self):
        eu = bs.bs_price(600, 570, 0.25, 0.04, 0.013, 0.2, "put")
        am = self.T.price(600, 570, 0.25, 0.04, 0.013, 0.2, "put", american=True, steps=500)
        self.assertLess((am - eu) / eu, 0.05)


class Surface(unittest.TestCase):
    def setUp(self):
        self.ch = synthetic_chain()
        self.s = surface.build("DEMO", self.ch, 600.0, "2026-12-14")

    def test_recovers_known_smile(self):
        truth = {(c["expiry"], c["strike"], c["type"]): c["true_iv"] for c in self.ch}
        errs = [abs(p["iv"] - truth[(p["expiry"], p["K"], p["type"])]) for p in self.s["points"]]
        self.assertGreater(len(errs), 100)
        self.assertLess(max(errs), 1e-3)

    def test_forward_from_parity(self):
        for x in self.s["expiries"]:
            F = 600 * math.exp((0.04 - 0.013) * x["T"])
            self.assertAlmostEqual(x["forward"], F, delta=0.05)
            self.assertEqual(x["forward_method"], "parity regression")

    def test_only_out_of_the_money(self):
        for p in self.s["points"]:
            F = next(x["forward"] for x in self.s["expiries"] if x["expiry"] == p["expiry"])
            self.assertEqual(p["type"] == "put", p["K"] < F)

    def test_bad_quotes_dropped_and_counted(self):
        self.assertIn("crossed quote (ask below bid)", self.s["dropped"])
        self.assertEqual(self.s["contracts_in"], len(self.ch))

    def test_grid_skew_and_term(self):
        g = self.s["grid"]
        self.assertEqual(len(g["iv"]), len(g["days"]))
        r30 = g["iv"][g["days"].index(30)]
        k0, km = g["k"].index(0.0), g["k"].index(-0.10)
        self.assertGreater(r30[km], r30[k0])                # put skew
        sm = surface.summary(self.s)
        self.assertGreater(sm["put_skew_30d"], 0)
        self.assertGreater(sm["term_slope_30_365"], 0)       # the smile adds 0.02 sqrt(T)

    def test_no_extrapolation(self):
        s = surface.build("DEMO", [c for c in self.ch if c["expiry"] <= "2027-01-13"], 600.0, "2026-12-14")
        g = s["grid"]
        self.assertTrue(all(v is None for v in g["iv"][g["days"].index(365)]))

    def test_charts_render(self):
        self.assertIn("<svg", charts.surface_svg(self.s))
        self.assertIn("<svg", charts.skew_svg(self.s))
        self.assertIn("<svg", charts.term_svg([self.s]))
        h = charts.surface_html([self.s])
        self.assertIn("<canvas", h.replace("createElement('canvas')", "<canvas"))
        self.assertNotIn("https://cdn", h)


class ReadOnlyClient(unittest.TestCase):
    def test_refuses_writes_and_other_hosts(self):
        api = chain.ReadOnly(http=lambda u: {})
        for path in ("/v2/orders", "/v2/positions", "/v2/account/activities", "/v2/options/contracts/X/exercise"):
            with self.assertRaises(chain.NotAllowed):
                api.get(chain.PAPER_HOST, path)
        with self.assertRaises(chain.NotAllowed):
            api.get("https://api.alpaca.markets", "/v2/account")       # the live host is never read
        api.get(chain.PAPER_HOST, "/v2/account")

    def test_options_level_keeps_only_options_fields(self):
        api = chain.ReadOnly(http=lambda u: {"account_number": "PA123", "cash": "1", "equity": "2", "id": "x",
                                             "options_approved_level": 3, "options_trading_level": 3})
        a = chain.options_level(api)
        self.assertEqual(a["options_approved_level"], 3)
        self.assertFalse({"account_number", "cash", "equity", "id"} & set(a))

    def test_chain_merges_quotes(self):
        def fake(url):
            if "/v2/options/contracts" in url:
                return {"option_contracts": [{"symbol": "SPY1", "type": "put", "strike_price": "590",
                                              "expiration_date": "2027-01-15", "open_interest": "10"}]}
            return {"snapshots": {"SPY1": {"latestQuote": {"bp": 5.0, "ap": 5.2}, "impliedVolatility": 0.18}}}
        ch = chain.option_chain(chain.ReadOnly(http=fake), "SPY", 600, "2026-12-14", "2027-12-31")
        self.assertEqual((ch[0]["bid"], ch[0]["ask"], ch[0]["alpaca_iv"]), (5.0, 5.2, 0.18))


class PartB(unittest.TestCase):
    def test_realised_forward_constant_vol(self):
        closes = [100 * math.exp(0.01 * (i % 2)) for i in range(60)]      # +-1% every day
        rv = Hh.realised_forward([str(i) for i in range(60)], closes)
        self.assertAlmostEqual(rv[0], 0.01 * math.sqrt(252), places=6)
        self.assertIsNone(rv[-1])

    def test_har_uses_only_the_fit_window(self):
        dates = [f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(300)] + [f"2021-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(300)]
        import random
        rnd = random.Random(3)
        closes = [100.0]
        for i in range(599):
            closes.append(closes[-1] * math.exp(rnd.gauss(0, 0.005 + 0.01 * (i % 50 < 10))))
        f = Hh.har_features(closes)
        rv = Hh.realised_forward(dates, closes)
        a = Hh.fit_har(dates, f, rv, fit_end="2020-12-31")
        rv2 = rv[:]
        for i in range(330, 600):                      # change the future: the fit must not move
            rv2[i] = None if rv2[i] is None else rv2[i] * 5
        b = Hh.fit_har(dates, f, rv2, fit_end="2020-12-31")
        self.assertEqual(a["beta"], b["beta"])

    def test_spread_loss_is_capped_at_one_percent(self):
        n = 120
        dates = [f"2008-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(n)]
        spx = [1000.0] * 30 + [1000.0 * (0.97 ** k) for k in range(1, n - 29)]   # a crash
        vix = [20.0] * 30 + [80.0] * (n - 30)
        r = C.simulate(dates, spx, vix, [0.0] * n, [True] * n)
        for t in r["trades"]:
            self.assertGreaterEqual(t["pnl"], -C.RISK * t["equity_at_entry"] * 1.0001 - t["cost"])
        self.assertFalse([k for k in r["kills"] if k["rule"] == "2% daily loss"])
        cs = C.simulate(dates, spx, vix, [0.0] * n, [True] * n, cash_secured=True)
        self.assertLess(min(cs["returns"].values()), -0.02)        # the illustration does break the limit

    def test_no_entry_when_condition_false(self):
        n = 80
        dates = [f"2010-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(n)]
        r = C.simulate(dates, [1000.0] * n, [20.0] * n, [0.0] * n, [False] * n)
        self.assertEqual(r["trades"], [])


class SessionDate(unittest.TestCase):
    def test_weekend_and_evening_map_to_the_last_weekday(self):
        from datetime import datetime, timezone
        from tools.volsurface.__main__ import ny_today
        self.assertEqual(ny_today(datetime(2026, 12, 14, 2, 38, tzinfo=timezone.utc)), "2026-12-11")   # Sunday evening NY
        self.assertEqual(ny_today(datetime(2026, 12, 14, 21, 30, tzinfo=timezone.utc)), "2026-12-14")  # Monday after close
        self.assertEqual(ny_today(datetime(2026, 7, 1, 21, 30, tzinfo=timezone.utc)), "2026-07-01")    # summer time


class Safety(unittest.TestCase):
    def test_verify_passes_on_repo(self):
        self.assertEqual(verify(), [])


if __name__ == "__main__":
    unittest.main()
