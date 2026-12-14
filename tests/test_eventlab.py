"""tools/eventlab: the event-driven backtester, its look-ahead guards and the event-study tool (PLAYBOOK section 30).

The "leak" tests deliberately try to use future data in every way we know of; each attempt must FAIL (raise, or be
caught by the audit). A leak test that passes quietly would mean the backtester can be fooled."""
import json
import math
import random
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from tools import evidence as EV
from tools.eventlab import adapter, audit, calibrate, costs as C, engine as E, study as S
from tools.eventlab.data import Bars, View
from tools.eventlab.events import EventQueue, LookAheadError, Order, TimeTravel

ROOT = Path(__file__).resolve().parents[1]


def weekdays(start="2024-01-01", n=300):
    d, out = date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def make_bars(symbols=("AAA", "MKT"), n=300, seed=7, vol=0.01, volume=1e7, start="2024-01-01"):
    rng = random.Random(seed)
    days = weekdays(start, n)
    bars, p = {s: {} for s in symbols}, {s: 100.0 for s in symbols}
    for d in days:
        for s in symbols:
            o = p[s] * (1 + rng.gauss(0, vol / 3))
            c = o * (1 + rng.gauss(0, vol))
            bars[s][d] = {"open": o, "high": max(o, c) * 1.004, "low": min(o, c) * 0.996, "close": c}
            if volume:
                bars[s][d]["volume"] = volume
            p[s] = c
    return bars, days


ZERO = C.CostModel(half_spread_bps=0, slippage_bps=0, auction_slippage_bps=0, impact_coef=0, regulatory_fees=False,
                   borrow_bps_year=0)


class Once:
    """Sends one order at a given decision (day, phase)."""

    def __init__(self, day, phase, sym, qty, typ, **kw):
        self.day, self.phase, self.sym, self.qty, self.typ, self.kw = day, phase, sym, qty, typ, kw

    def _go(self, ctx, phase):
        if ctx.data.today == self.day and phase == self.phase:
            ctx.submit(self.sym, self.qty, self.typ, **self.kw)

    def on_open(self, ctx):
        self._go(ctx, "open")

    def on_close(self, ctx):
        self._go(ctx, "close")


def fills_of(res):
    return [(f["at"], f["venue"], f["ref_price"], f["qty"]) for f in res["fills"]]


class TestQueue(unittest.TestCase):
    def test_events_in_time_then_kind_order(self):
        q = EventQueue()
        q.push("2024-01-02 16:00", "ORDER", 1)
        q.push("2024-01-02 09:30", "DECISION", 2)
        q.push("2024-01-02 09:30", "MARKET", 3)
        q.push("2024-01-02 09:30", "FILL", 4)
        self.assertEqual([q.pop().payload for _ in range(4)], [3, 4, 2, 1])

    def test_time_travel_refused(self):
        q = EventQueue()
        q.push("2024-01-03 09:30", "MARKET")
        q.pop()
        with self.assertRaises(TimeTravel):
            q.push("2024-01-02 16:00", "FILL")


class TestFills(unittest.TestCase):
    def setUp(self):
        self.bars, self.days = make_bars(n=60)

    def run1(self, strat, cost=ZERO, **kw):
        return E.run(strat, self.bars, cost=cost, **kw)

    def test_moo_after_close_fills_at_next_open(self):
        d0, d1 = self.days[30], self.days[31]
        res = self.run1(Once(d0, "close", "AAA", 10, "MOO"))
        self.assertEqual(fills_of(res), [(f"{d1} 09:30", "open auction", self.bars["AAA"][d1]["open"], 10)])

    def test_moc_after_the_close_waits_for_the_next_close(self):
        d0, d1 = self.days[30], self.days[31]
        res = self.run1(Once(d0, "close", "AAA", 10, "MOC"))
        self.assertEqual(fills_of(res), [(f"{d1} 16:00", "close auction", self.bars["AAA"][d1]["close"], 10)])

    def test_moc_sent_at_the_open_fills_at_that_close(self):
        d0 = self.days[30]
        res = self.run1(Once(d0, "open", "AAA", 10, "MOC"))
        self.assertEqual(fills_of(res), [(f"{d0} 16:00", "close auction", self.bars["AAA"][d0]["close"], 10)])

    def test_mkt_goes_to_the_next_auction(self):
        d0, d1 = self.days[30], self.days[31]
        self.assertEqual(fills_of(self.run1(Once(d0, "open", "AAA", 5, "MKT")))[0][:2], (f"{d0} 16:00", "close auction"))
        self.assertEqual(fills_of(self.run1(Once(d0, "close", "AAA", 5, "MKT")))[0][:2], (f"{d1} 09:30", "open auction"))

    def test_limit_needs_to_trade_through(self):
        d0, d1 = self.days[30], self.days[31]
        b = self.bars["AAA"][d1]
        b["open"], b["low"] = 100.0, 99.0
        touch = self.run1(Once(d0, "close", "AAA", 1, "LMT", limit=99.0))
        self.assertEqual(touch["fills"], [])
        self.assertEqual(touch["orders"][0]["status"], "EXPIRED")
        through = self.run1(Once(d0, "close", "AAA", 1, "LMT", limit=99.5))
        self.assertEqual(fills_of(through), [(f"{d1} 16:00", "continuous", 99.5, 1)])
        gap = self.run1(Once(d0, "close", "AAA", 1, "LMT", limit=101.0))
        self.assertEqual(fills_of(gap)[0][1:3], ("open auction", 100.0))

    def test_stop_gapped_through_fills_at_the_open(self):
        d0, d1 = self.days[30], self.days[31]
        self.bars["AAA"][d1]["open"] = 90.0
        res = self.run1(Once(d0, "close", "AAA", -10, "STP", stop=95.0), limits="research")
        self.assertEqual(fills_of(res)[0][1:3], ("open auction", 90.0))      # not at the stop, 95

    def test_auction_pays_no_spread_continuous_does(self):
        cm = C.CostModel(impact_coef=0, regulatory_fees=False)
        px, c = cm.execute("2024-01-02", 10, 100.0, "open auction")
        self.assertAlmostEqual(px, 100.0 * (1 + 0.5e-4))
        self.assertEqual(c["spread"], 0.0)
        px, c = cm.execute("2024-01-02", 10, 100.0, "continuous")
        self.assertAlmostEqual(px, 100.0 * (1 + 2e-4))
        self.assertGreater(c["spread"], 0)
        px, _ = cm.execute("2024-01-02", -10, 100.0, "continuous")
        self.assertAlmostEqual(px, 100.0 * (1 - 2e-4))

    def test_regulatory_fees_by_trade_date(self):
        self.assertAlmostEqual(C.sec_fee("2024-06-03", 1e6), 27.80)
        self.assertEqual(C.sec_fee("2025-06-02", 1e6), 0.0)
        self.assertAlmostEqual(C.sec_fee("2026-05-01", 1e6), 20.60)
        self.assertAlmostEqual(C.taf("2026-05-01", 1000), 0.195)
        self.assertEqual(C.taf("2026-05-01", 10_000_000), 9.79)
        cm = C.CostModel()
        _, buy = cm.execute("2026-05-01", 100, 50.0, "open auction")
        self.assertEqual(buy["sec_fee"] + buy["taf"], 0.0)          # fees are on sales only

    def test_costs_are_deterministic_and_scale(self):
        a = E.run(Once(self.days[30], "close", "AAA", 10, "MOO"), self.bars)
        b = E.run(Once(self.days[30], "close", "AAA", 10, "MOO"), self.bars)
        self.assertEqual(a["returns"], b["returns"])
        cm = C.CostModel()
        self.assertEqual(cm.scaled(0).execute("2024-01-02", 10, 100.0, "continuous")[0], 100.0)
        self.assertAlmostEqual(cm.scaled(2).slippage_bps, 2 * cm.slippage_bps)

    def test_participation_cap_gives_a_partial_fill(self):
        bars, days = make_bars(n=60, volume=1000)
        res = E.run(Once(days[30], "close", "AAA", 50, "MOO"), bars, cost=C.CostModel(), limits="research")
        cap = 1000 * 0.02 * 0.10
        self.assertAlmostEqual(res["fills"][0]["qty"], cap)
        self.assertEqual(res["orders"][0]["status"], "EXPIRED")
        self.assertIn("rest expired", res["orders"][0]["reason"])

    def test_buy_and_hold_accounting_is_exact(self):
        d0, d1 = self.days[10], self.days[11]
        res = E.run(Once(d0, "close", "AAA", 100, "MOO"), self.bars, cost=ZERO, cash=100_000)
        last = self.days[-1]
        b = self.bars["AAA"]
        want = 100_000 - 100 * b[d1]["open"] + 100 * b[last]["close"]
        self.assertAlmostEqual(res["final_equity"], want, places=6)
        eq = math.prod(1 + r for r in res["returns"]) * 100_000
        self.assertAlmostEqual(eq, want, places=4)

    def test_corporate_action_turns_shares_into_cash(self):
        d0, d5 = self.days[10], self.days[15]
        res = E.run(Once(d0, "close", "AAA", 100, "MOO"), self.bars, cost=ZERO,
                    actions=[{"date": d5, "symbol": "AAA", "cash": 123.0}])
        self.assertEqual(res["positions"], {})
        self.assertEqual(res["corporate_actions"][0]["shares"], 100)
        self.assertAlmostEqual(res["cash"], 100_000 - 100 * self.bars["AAA"][self.days[11]]["open"] + 12_300)


class TestLimits(unittest.TestCase):
    def setUp(self):
        self.bars, self.days = make_bars(n=60)

    def test_accounts_refuse_a_short(self):
        res = E.run(Once(self.days[30], "close", "AAA", -10, "MOO"), self.bars)
        self.assertEqual(res["fills"], [])
        self.assertIn("long only", res["rejected"][0]["why"])
        self.assertTrue(res["limits"]["account_compliant"])

    def test_accounts_refuse_leverage(self):
        res = E.run(Once(self.days[30], "close", "AAA", 1500, "MOO"), self.bars, cash=100_000)
        self.assertTrue(res["rejected"])

    def test_rotation_sells_first_and_band_never_breaks_the_gross_limit(self):
        bars, days = make_bars(symbols=("AAA", "BBB", "CCC"), n=60)
        plan = {days[20]: {"AAA": 0.5, "BBB": 0.5}, days[30]: {"AAA": 0.45, "CCC": 0.6}}

        class Rot:
            def on_close(s, ctx):
                w = plan.get(ctx.data.today)
                if w:
                    ctx.target_weights(w, "MOO", band=0.10)       # AAA stays (inside the band): CCC must shrink
        res = E.run(Rot(), bars)
        self.assertEqual(res["rejected"], [])
        self.assertLessEqual(res["limits"]["max_gross_seen"], 1.0 + 0.02)    # price moves between order and fill only
        sent = [o for o in res["orders"] if o["submitted"].startswith(days[30])]
        self.assertLess(sent[0]["qty"], 0)                                   # the sale goes first

    def test_research_mode_allows_a_short_and_says_the_accounts_cannot(self):
        res = E.run(Once(self.days[30], "close", "AAA", -10, "MOO"), self.bars, limits="research")
        self.assertEqual(len(res["fills"]), 1)
        self.assertFalse(res["limits"]["account_compliant"])
        self.assertGreater(res["borrow_paid"], 0)

    def test_kill_switch_breach_reported_and_halt_sells(self):
        bars, days = make_bars(n=80)
        for d in days[41:]:
            for k in ("open", "high", "low", "close"):
                bars["AAA"][d][k] *= 0.5 if d == days[41] else 1.0
        bars["AAA"][days[41]]["open"] = bars["AAA"][days[40]]["close"]
        strat = Once(days[30], "close", "AAA", 500, "MOO")
        res = E.run(strat, bars, cost=ZERO)
        self.assertTrue(any(b["limit"] == "daily loss" for b in res["limits"]["kill_switch_breaches"]))
        res2 = E.run(Once(days[30], "close", "AAA", 500, "MOO"), bars, cost=ZERO, halt_on_limits=True)
        self.assertEqual(res2["positions"], {})
        self.assertEqual(res2["limits"]["halted"], days[41])


class TestLeaksMustFail(unittest.TestCase):
    """Each strategy here cheats. The cheat must not work."""

    def setUp(self):
        self.bars, self.days = make_bars(n=120)

    def test_asking_for_tomorrows_close_raises(self):
        class Peek:
            def on_close(s, ctx):
                i = self.days.index(ctx.data.today)
                if i + 1 < len(self.days):
                    ctx.data.get("AAA", self.days[i + 1], "close")
        with self.assertRaises(LookAheadError):
            E.run(Peek(), self.bars)

    def test_asking_for_todays_close_at_the_open_raises(self):
        class Early:
            def on_open(s, ctx):
                ctx.data.get("AAA", ctx.data.today, "close")
        with self.assertRaises(LookAheadError):
            E.run(Early(), self.bars)

    def test_tomorrows_bar_raises_and_todays_bar_is_partial_at_the_open(self):
        seen = {}

        class Look:
            def on_open(s, ctx):
                seen["bar"] = ctx.data.bar("AAA", ctx.data.today)
                seen["hist_last"] = ctx.data.history("AAA", "close")[-1:]
                i = self.days.index(ctx.data.today)
                if i + 1 < len(self.days):
                    ctx.data.bar("AAA", self.days[i + 1])
        with self.assertRaises(LookAheadError):
            E.run(Look(), self.bars, end=self.days[5])
        self.assertEqual(set(seen["bar"]), {"open"})

    def test_history_at_the_open_stops_at_yesterday(self):
        out = []

        class H:
            def on_open(s, ctx):
                if ctx.data.today == self.days[10]:
                    out.append(ctx.data.history("AAA", "close")[-1])
                    out.append(ctx.data.history("AAA", "open")[-1])
        E.run(H(), self.bars)
        self.assertEqual(out[0], self.bars["AAA"][self.days[9]]["close"])
        self.assertEqual(out[1], self.bars["AAA"][self.days[10]]["open"])

    def test_side_data_is_invisible_before_known_at(self):
        side = {"deals": [{"known_at": f"{self.days[50]} 16:05", "symbol": "AAA"}]}
        seen = []

        class D:
            def on_close(s, ctx):
                seen.append((ctx.data.today, len(ctx.data.known("deals"))))
        E.run(D(), self.bars, side=side, end=self.days[52])
        got = dict(seen)
        self.assertEqual(got[self.days[50]], 0)       # announced after that close (16:05)
        self.assertEqual(got[self.days[51]], 1)

    def test_strategy_holding_tomorrows_prices_is_caught_by_the_audit(self):
        def cheat(bars, side):
            closes = {d: b["close"] for d, b in bars.bars["AAA"].items()}
            ds = sorted(closes)

            class Cheat:
                def on_close(s, ctx):
                    i = ds.index(ctx.data.today)
                    up = i + 1 < len(ds) and closes[ds[i + 1]] > closes[ds[i]]     # tomorrow's close: a leak
                    ctx.target_weights({"AAA": 0.5 if up else 0.0}, "MOO")
            return Cheat()
        res = E.run(cheat(Bars(self.bars), {}), self.bars)
        self.assertTrue(res["fills"])
        a = audit.lookahead(cheat, self.bars, n=8)
        self.assertFalse(a["ok"])
        self.assertIsNotNone(a["first_mismatch"])

    def test_whole_sample_normalisation_is_caught(self):
        def cheat(bars, side):
            allc = [b["close"] for b in bars.bars["AAA"].values()]
            mean = sum(allc) / len(allc)                    # an average over dates not yet known

            class Z:
                def on_close(s, ctx):
                    ctx.signal("above_mean", ctx.data.price("AAA") > mean)
            return Z()
        self.assertFalse(audit.lookahead(cheat, self.bars, n=8)["ok"])

    def test_side_data_read_around_the_view_is_caught(self):
        side = {"deals": [{"known_at": f"{self.days[80]} 08:00", "symbol": "AAA"}]}

        def cheat(bars, side_known):
            future = side_known.get("deals", [])            # everything in the table, known or not

            class Early:
                def on_close(s, ctx):
                    if future and ctx.data.today == self.days[60]:
                        ctx.submit("AAA", 10, "MOO")
            return Early()

        def honest(bars, side_known):
            class Late:
                def on_close(s, ctx):
                    if ctx.data.known("deals") and not ctx.positions():
                        ctx.submit("AAA", 10, "MOO")
            return Late()
        self.assertFalse(audit.lookahead(cheat, self.bars, side=side, n=10)["ok"])
        self.assertTrue(audit.lookahead(honest, self.bars, side=side, n=10)["ok"])

    def test_honest_strategy_passes_the_audit(self):
        def honest(bars, side):
            class MA:
                def on_close(s, ctx):
                    h = ctx.data.history("AAA", "close", 20)
                    if len(h) == 20:
                        ctx.target_weights({"AAA": 0.6 if h[-1] > sum(h) / 20 else 0.0}, "MOO")
            return MA()
        a = audit.lookahead(honest, self.bars, n=8)
        self.assertTrue(a["ok"], a["first_mismatch"])
        self.assertEqual(a["checked"], 8)

    def test_fill_at_the_signal_price_is_refused(self):
        eng = E._Engine(Bars(self.bars), {}, ZERO, 1e5, "accounts", 2.0, True, None, [], False)
        eng.start_cash = 1e5
        d = self.days[5]
        o = Order(1, "AAA", 1.0, "MOC", submitted=f"{d} 16:00", status="ACCEPTED")
        with self.assertRaises(E.EngineError):
            eng._fill(o, d, self.bars["AAA"][d]["close"], f"{d} 16:00", "close auction")

    def test_loop_module_that_reads_ahead_is_caught_through_the_adapter(self):
        import types
        mod = types.SimpleNamespace(UNIVERSE=("AAA",))

        def targets(closes, days, p, filters=()):
            c = closes["AAA"]
            return [({"AAA": 0.5} if i + 1 < len(c) and c[i + 1] > c[i] else {}) for i in range(len(days))]
        mod.targets = targets

        def make(bars, side):
            days = bars.calendar
            closes = {"AAA": [bars.bars["AAA"][d]["close"] for d in days]}
            return adapter.LoopStrategy(mod, {}, days, closes, "MOO", band=0.0)
        self.assertFalse(audit.lookahead(make, self.bars, n=8)["ok"])

        def honest_targets(closes, days, p, filters=()):
            c = closes["AAA"]
            return [({"AAA": 0.5} if i > 0 and c[i] > c[i - 1] else {}) for i in range(len(days))]
        mod.targets = honest_targets
        self.assertTrue(audit.lookahead(make, self.bars, n=8)["ok"])


class TestEvidenceAndLoop(unittest.TestCase):
    def test_evidence_inputs_feed_the_harness(self):
        bars, days = make_bars(n=300)

        class MA:
            def on_close(s, ctx):
                h = ctx.data.history("AAA", "close", 20)
                if len(h) == 20:
                    ctx.target_weights({"AAA": 0.6 if h[-1] > sum(h) / 20 else 0.0}, "MOO")
        res = E.run(MA(), bars)
        bench = {d: bars["MKT"][d]["close"] / bars["MKT"][days[i - 1]]["close"] - 1 for i, d in enumerate(days) if i}
        inp = E.evidence_inputs(res, bench)
        self.assertEqual(set(inp), {"strategy_returns", "benchmark_returns", "costs"})
        self.assertEqual(set(inp["strategy_returns"]), set(inp["costs"]))
        self.assertTrue(all(c >= 0 for c in inp["costs"].values()))
        out = EV.evaluate(inp["strategy_returns"], inp["benchmark_returns"], costs=inp["costs"], bot="long-term", family_trials=1)
        self.assertIn(out["verdict"], EV.VERDICTS)

    @unittest.skipUnless((ROOT / "data" / "loop" / "prices.csv").exists(), "loop prices not in this checkout")
    def test_loop_strategy_through_the_engine_matches_the_loop_costs(self):
        out = adapter.compare("volmanaged", start="2015-01-02", end="2019-12-31")
        loop = out["loop (decide and trade at the same close, 10 bp per unit of turnover)"]
        flat = out["engine MOO next open, loop's 10 bp"]
        self.assertAlmostEqual(loop["cost_per_year"], flat["cost_per_year"], delta=0.25 * loop["cost_per_year"])
        self.assertLess(abs(loop["cagr"] - flat["cagr"]), 0.01)
        self.assertEqual(flat["rejected"], 0)

    def test_calibration_report_runs(self):
        r = calibrate.report()
        self.assertIn("verdict", r)
        self.assertTrue(r["verdict"])


def study_prices(n_events=40, ar0=0.0, seed=11, n_days=1200, beta=1.2, common_day=False):
    rng = random.Random(seed)
    days = weekdays("2015-01-01", n_days)
    mkt = [rng.gauss(0.0003, 0.01) for _ in days]
    prices = {"SPY": {}}
    x = 100.0
    for d, r in zip(days, mkt):
        x *= 1 + r
        prices["SPY"][d] = x
    events = []
    for i in range(n_events):
        s = f"S{i:03d}"
        k0 = 600 if common_day else 300 + (i * 17) % (n_days - 340)
        y, ser = 50.0, {}
        for k, (d, r) in enumerate(zip(days, mkt)):
            e = rng.gauss(0, 0.015)
            y *= 1 + 0.0001 + beta * r + e + (ar0 if k == k0 else 0.0)
            ser[d] = y
        prices[s] = ser
        events.append({"id": f"ev{i}", "symbol": s, "date": days[k0], "group": "a" if i % 2 else "b"})
    return events, prices, days


class TestEventStudy(unittest.TestCase):
    def test_p_values(self):
        self.assertAlmostEqual(S.p_t(2.0, 10), 0.07339, places=4)
        self.assertAlmostEqual(S.p_t(2.228, 10), 0.05, places=3)
        self.assertAlmostEqual(S.p_normal(1.959964), 0.05, places=5)
        self.assertAlmostEqual(S.p_t(1.959964, 1e7), 0.05, places=4)

    def test_finds_an_injected_abnormal_return(self):
        ev, px, _ = study_prices(ar0=0.03)
        res = S.run(ev, px, cars=[(-1, 1), (0, 0), (2, 5)])
        t = res["tests"]["-1,1"]
        self.assertEqual(t["n"], 40)
        self.assertAlmostEqual(t["mean_car"], 0.03, delta=0.01)
        for p in ("p_cs", "p_patell", "p_bmp", "p_corrado", "p_sign"):
            self.assertLess(t[p], 0.001, p)
        self.assertAlmostEqual(res["aar"][0], 0.03, delta=0.006)
        self.assertGreater(res["tests"]["2,5"]["p_bmp"], 0.001)
        beta = sum(e["beta"] for e in res["events"]) / len(res["events"])
        self.assertAlmostEqual(beta, 1.2, delta=0.05)

    def test_size_under_the_null(self):
        rej = {k: 0 for k in ("p_cs", "p_patell", "p_bmp", "p_corrado", "p_sign")}
        trials = 150
        for s in range(trials):
            ev, px, _ = study_prices(n_events=25, seed=1000 + s, n_days=700)
            t = S.run(ev, px, estimation=(-200, -11), cars=[(-1, 1)])["tests"]["-1,1"]
            for k in rej:
                rej[k] += (t[k] or 1) < 0.05
        for k, v in rej.items():
            self.assertTrue(0.01 <= v / trials <= 0.10, f"{k}: rejects {v}/{trials} true nulls at 5%")

    def test_estimation_window_must_end_before_the_event_window(self):
        ev, px, _ = study_prices(n_events=3)
        with self.assertRaises(ValueError):
            S.run(ev, px, estimation=(-250, -5), window=(-10, 10))
        with self.assertRaises(ValueError):
            S.run(ev, px, window=(-5, 5), cars=[(-1, 8)])

    def test_later_prices_cannot_change_earlier_abnormal_returns(self):
        ev, px, days = study_prices(n_events=5, ar0=0.02)
        base = S.run(ev, px)
        for e in ev:
            i = days.index(e["date"])
            for d in days[i + 2:]:
                px[e["symbol"]][d] *= 1.5                      # rewrite everything after day +1
        moved = S.run(ev, px)
        for a, b in zip(base["events"], moved["events"]):
            self.assertEqual((a["alpha"], a["beta"], a["sigma"]), (b["alpha"], b["beta"], b["sigma"]))
            for k in range(-10, 2):
                self.assertAlmostEqual(a["ar"][k], b["ar"][k], places=12)
            self.assertNotAlmostEqual(a["ar"][2], b["ar"][2], places=6)

    def test_event_window_returns_do_not_enter_the_model(self):
        ev, px, days = study_prices(n_events=3)
        base = S.run(ev, px)
        for e in ev:
            i = days.index(e["date"])
            px[e["symbol"]][days[i]] *= 1.2
        moved = S.run(ev, px)
        for a, b in zip(base["events"], moved["events"]):
            self.assertEqual((a["alpha"], a["beta"]), (b["alpha"], b["beta"]))

    def test_after_the_close_moves_day_zero(self):
        ev, px, days = study_prices(n_events=2)
        ev[0]["timing"] = "amc"
        ev[1]["timing"] = "bmo"
        res = S.run(ev, px)
        self.assertEqual(res["events"][0]["day0"], days[days.index(ev[0]["date"]) + 1])
        self.assertEqual(res["events"][1]["day0"], ev[1]["date"])
        sat = {"id": "w", "symbol": ev[0]["symbol"], "date": "2017-03-04"}   # a Saturday
        r2 = S.run([sat], px)
        self.assertEqual(r2["events"][0]["day0"], "2017-03-06")

    def test_exclusions_are_listed(self):
        ev, px, days = study_prices(n_events=2)
        ev.append({"id": "x1", "symbol": "NOPE", "date": days[400]})
        ev.append({"id": "x2", "symbol": ev[0]["symbol"], "date": days[20]})
        res = S.run(ev, px)
        why = {x["id"]: x["reason"] for x in res["excluded"]}
        self.assertIn("no prices", why["x1"])
        self.assertIn("x2", why)
        self.assertEqual(len(res["events"]), 2)

    def test_clustered_events_get_the_kolari_pynnonen_correction(self):
        ev, px, _ = study_prices(n_events=20, ar0=0.0, common_day=True, seed=5)
        res = S.run(ev, px)
        self.assertEqual(res["clusters"]["largest_cluster"], 20)
        t = res["tests"]["-1,1"]
        self.assertIn("kp_t", t)
        self.assertIn("avg_cross_corr", t)

    def test_groups_and_files(self):
        ev, px, _ = study_prices(n_events=10, ar0=0.02)
        res = S.run(ev, px)
        g = S.by_group(res)
        self.assertEqual(set(g), {"a", "b"})
        self.assertEqual(g["a"]["tests"]["-1,1"]["n"] + g["b"]["tests"]["-1,1"]["n"], 10)
        with tempfile.TemporaryDirectory() as tmp:
            S.write(res, Path(tmp) / "out")
            j = json.loads((Path(tmp) / "out.json").read_text())
            self.assertNotIn("_detail", j)
            self.assertEqual(len((Path(tmp) / "out.csv").read_text().strip().splitlines()), 11)


class TestNoTradingCode(unittest.TestCase):
    def test_no_broker_or_order_route(self):
        import re
        for p in (ROOT / "tools" / "eventlab").glob("*.py"):
            txt = p.read_text()
            for bad in ("alpaca", "requests.post", "submit_order", "place_order", "halt.json", "off_switch"):
                self.assertNotIn(bad, txt.lower(), f"{p.name} mentions {bad}")
            self.assertIsNone(re.search(r"live_trading_confirmed\s*[:=]\s*true", txt, re.I))


if __name__ == "__main__":
    unittest.main()
