"""Tests for Financial Brain 45.0, the Technical Market Analyst (bot/technical). Standard library only (pandas is used as an
independent reference when it is installed). Every test writes to a temporary directory: nothing touches the real records."""
from __future__ import annotations

import json
import math
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from bot.learn.core import Log
from bot.opportunity import indicators as I
from bot.opportunity import synthetic as SY
from bot.opportunity.marketdata import AlpacaData, OfflineData
from bot.opportunity.setups import up, down
from bot.technical import agent as AG
from bot.technical import analysis as A
from bot.technical import history as H
from bot.technical import memory as M
from bot.technical import report as RP
from bot.technical import signal as S
from bot.technical import synthetic as TS
from bot.technical import weekly as WK

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc)          # Saturday: the last completed session is Friday 4 Dec 2026
try:
    import pandas as pd
except ImportError:                                               # the daily run uses bare Python 3.11
    pd = None


def bars(closes, end="2026-12-04", spread=0.01, vol=5e6):
    days = SY.sessions(end, len(closes))
    out, prev = [], closes[0]
    for d, c in zip(days, closes):
        out.append({"d": d, "o": round(prev, 4), "h": round(max(prev, c) * (1 + spread), 4), "l": round(min(prev, c) * (1 - spread), 4),
                    "c": round(c, 4), "v": vol})
        prev = c
    return out


def clean(x):
    """An analysis without its raw series, for comparisons."""
    return json.loads(json.dumps({k: v for k, v in x.items() if not k.startswith("_")}, sort_keys=True, default=str))


class TempState(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self._saved = (M.LOG, M.DEMO_LOG, RP.TECH, RP.DASH, RP.DEMO_DIR, AG.STATE, H.OUT, H.NOTE)
        M.LOG, M.DEMO_LOG = t / "technical_signals.jsonl", t / "demo_technical_signals.jsonl"
        RP.TECH, RP.DASH, RP.DEMO_DIR, AG.STATE = t / "Technical", t / "dash.md", t / "demo", t / "state"
        H.OUT, H.NOTE = t / "backtest.json", t / "Backtest.md"
        self.t = t

    def tearDown(self):
        M.LOG, M.DEMO_LOG, RP.TECH, RP.DASH, RP.DEMO_DIR, AG.STATE, H.OUT, H.NOTE = self._saved
        self.tmp.cleanup()

    def provider(self, extra=None, assets=None):
        d = {"TRND": TS.uptrend_with_pullback(n=685), "DOWN": TS.downtrend(n=380),
             "FLAT": SY.daily(["FLAT"], end="2026-12-04", n=700, seed=3, drift={"FLAT": 0.0})["FLAT"], **(extra or {})}
        return OfflineData(d, assets if assets is not None else SY.assets(list(d)), label="SYNTHETIC", name="test fixture")


# --------------------------------------------------------------------------------------------- indicator calculations
class Calculations(unittest.TestCase):
    def setUp(self):
        self.b = TS.uptrend_with_pullback(n=400)
        self.c = [x["c"] for x in self.b]

    def test_sma_ema_against_direct_formulas(self):
        s = I.sma(self.c, 20)
        self.assertIsNone(s[18])
        self.assertAlmostEqual(s[100], sum(self.c[81:101]) / 20, places=9)
        e = I.ema(self.c, 20)
        ref = sum(self.c[:20]) / 20                                # seeded with the first 20-bar average
        for x in self.c[20:]:
            ref = x * 2 / 21 + ref * 19 / 21
        self.assertAlmostEqual(e[-1], ref, places=9)

    def test_rsi_macd_atr_against_direct_formulas(self):
        g = [max(0, self.c[i] - self.c[i - 1]) for i in range(1, len(self.c))]
        lo = [max(0, self.c[i - 1] - self.c[i]) for i in range(1, len(self.c))]
        ag, al = sum(g[:14]) / 14, sum(lo[:14]) / 14
        for i in range(14, len(g)):
            ag, al = (ag * 13 + g[i]) / 14, (al * 13 + lo[i]) / 14
        self.assertAlmostEqual(I.rsi(self.c)[-1], 100 - 100 / (1 + ag / al), places=9)
        line, sig, hist = I.macd(self.c)
        self.assertAlmostEqual(line[-1], I.ema(self.c, 12)[-1] - I.ema(self.c, 26)[-1], places=9)
        self.assertAlmostEqual(hist[-1], line[-1] - sig[-1], places=12)
        h, l = [x["h"] for x in self.b], [x["l"] for x in self.b]
        tr = [None] + [max(h[i] - l[i], abs(h[i] - self.c[i - 1]), abs(l[i] - self.c[i - 1])) for i in range(1, len(self.c))]
        a = sum(tr[1:15]) / 14
        for i in range(15, len(self.c)):
            a = (a * 13 + tr[i]) / 14
        self.assertAlmostEqual(I.atr(h, l, self.c)[-1], a, places=9)

    @unittest.skipUnless(pd is not None, "pandas not installed (bare Python run)")
    def test_against_pandas_reference(self):
        s = pd.Series(self.c)
        self.assertAlmostEqual(I.sma(self.c, 50)[-1], s.rolling(50).mean().iloc[-1], places=8)
        # pandas ewm(adjust=False) seeded with the same 20-bar mean
        seed = pd.concat([pd.Series([s[:20].mean()]), s[20:]], ignore_index=True)
        self.assertAlmostEqual(I.ema(self.c, 20)[-1], seed.ewm(span=20, adjust=False).mean().iloc[-1], places=8)
        d = s.diff()
        gain, loss = d.clip(lower=0)[1:], (-d).clip(lower=0)[1:]
        ag = pd.concat([pd.Series([gain[:14].mean()]), gain[14:]], ignore_index=True).ewm(alpha=1 / 14, adjust=False).mean()
        al = pd.concat([pd.Series([loss[:14].mean()]), loss[14:]], ignore_index=True).ewm(alpha=1 / 14, adjust=False).mean()
        self.assertAlmostEqual(I.rsi(self.c)[-1], 100 - 100 / (1 + ag.iloc[-1] / al.iloc[-1]), places=8)
        self.assertAlmostEqual(I.roc(self.c, 21)[-1], s.pct_change(21).iloc[-1], places=10)
        h, l = pd.Series([x["h"] for x in self.b]), pd.Series([x["l"] for x in self.b])
        tr = pd.concat([h - l, (h - s.shift()).abs(), (l - s.shift()).abs()], axis=1).max(axis=1)
        atr = pd.concat([pd.Series([tr[1:15].mean()]), tr[15:]], ignore_index=True).ewm(alpha=1 / 14, adjust=False).mean()
        self.assertAlmostEqual(I.atr(h.tolist(), l.tolist(), self.c)[-1], atr.iloc[-1], places=8)
        m = I.macd(self.c)
        e12 = pd.concat([pd.Series([s[:12].mean()]), s[12:]], ignore_index=True).ewm(span=12, adjust=False).mean().iloc[-1]
        e26 = pd.concat([pd.Series([s[:26].mean()]), s[26:]], ignore_index=True).ewm(span=26, adjust=False).mean().iloc[-1]
        self.assertAlmostEqual(m[0][-1], e12 - e26, places=8)

    def test_ohlc_integrity_rejected(self):
        b = TS.uptrend_with_pullback(n=400)
        b[-3] = dict(b[-3], h=b[-3]["l"] - 1)                       # high below low
        r = AG.analyze_bars("BAD", b, NOW)
        self.assertEqual(r["assessment"], S.NOTRADE)
        self.assertTrue(any("high/low" in p for p in r["data_problems"]))

    def test_unadjusted_split_is_a_data_problem(self):
        b = TS.uptrend_with_pullback(n=685)
        for x in b[-40:]:                                          # a 2:1 split 40 sessions ago, NOT adjusted
            for k in ("o", "h", "l", "c"):
                x[k] = round(x[k] / 2, 2)
        r = AG.analyze_bars("SPLT", b, NOW)
        self.assertEqual(r["assessment"], S.NOTRADE)
        self.assertTrue(any("unadjusted split" in p for p in r["data_problems"]))
        self.assertEqual(AG.split_suspects(TS.uptrend_with_pullback(n=685)), [])

    def test_alpaca_request_is_adjusted_sip_and_completed_sessions(self):
        calls = []

        def fake(method, path, body):
            calls.append(path)
            return {"bars": {"NVDA": [{"t": "2026-12-03T05:00:00Z", "o": 1, "h": 2, "l": 0.5, "c": 1.5, "v": 10},
                                      {"t": "2026-12-04T05:00:00Z", "o": 1.5, "h": 2, "l": 1, "c": 1.8, "v": 10}]}}
        from bot.daytrade_live import Alpaca
        prov = AlpacaData(api=Alpaca(http=fake))
        mid = prov.daily_bars(["NVDA"], "2026-11-01", datetime(2026, 12, 4, 18, 0, tzinfo=timezone.utc))
        self.assertEqual([b["d"] for b in mid["NVDA"]], ["2026-12-03"])          # the session in progress is excluded
        self.assertIn("adjustment=all", calls[0])
        self.assertIn("feed=sip", calls[0])


# ------------------------------------------------------------------------------------------------------- weekly bars
class Weekly(unittest.TestCase):
    def test_weekly_ohlcv_from_daily(self):
        d = [{"d": "2026-11-16", "o": 10, "h": 11, "l": 9, "c": 10.5, "v": 100}, {"d": "2026-11-17", "o": 10.5, "h": 12, "l": 10, "c": 11, "v": 200},
             {"d": "2026-11-20", "o": 11, "h": 11.5, "l": 8, "c": 9, "v": 50},
             {"d": "2026-11-23", "o": 9, "h": 9.5, "l": 8.5, "c": 9.2, "v": 10}, {"d": "2026-11-24", "o": 9.2, "h": 10, "l": 9, "c": 9.9, "v": 20},
             {"d": "2026-11-25", "o": 9.9, "h": 10.1, "l": 9.7, "c": 10, "v": 30}, {"d": "2026-11-27", "o": 10, "h": 10.4, "l": 9.9, "c": 10.3, "v": 5}]
        w = WK.aggregate(d)
        self.assertEqual(len(w), 2)
        self.assertEqual((w[0]["o"], w[0]["h"], w[0]["l"], w[0]["c"], w[0]["v"], w[0]["sessions"], w[0]["d"]), (10, 12, 8, 9, 350, 3, "2026-11-20"))
        self.assertEqual(w[1]["week"], "2026-W48")
        self.assertEqual((w[1]["sessions"], w[1]["c"], w[1]["d"]), (4, 10.3, "2026-11-27"))   # Thanksgiving week: four sessions
        self.assertTrue(w[1]["complete"])                                                     # 27 Nov is that week's last session

    def test_incomplete_week_excluded(self):
        d = bars([100 + i for i in range(30)], end="2026-12-02")    # ends on a Wednesday
        w = WK.aggregate(d)
        self.assertFalse(w[-1]["complete"])
        self.assertNotIn(w[-1], WK.completed(w))
        self.assertTrue(all(x["complete"] for x in w[:-1]))

    def test_as_of_is_point_in_time(self):
        d = bars([100 + i for i in range(40)], end="2026-12-04")
        thu = next(i for i, b in enumerate(d) if b["d"] == "2026-12-03")
        self.assertNotEqual(WK.as_of(d, thu)[-1]["d"], "2026-12-03")     # Thursday: this week not complete yet
        self.assertEqual(WK.as_of(d, thu + 1)[-1]["d"], "2026-12-04")    # Friday close: complete


# --------------------------------------------------------------------------------------------- levels and trend
class Levels(unittest.TestCase):
    def range_bars(self):
        import random
        rng = random.Random(9)
        c = [105 + 5 * math.sin(t / 6.0) for t in range(400)]          # oscillates 100-110: support ~100, resistance ~110
        b = bars(c, spread=0.0)
        for x in b:                                                    # distinct highs and lows (a tie is never a pivot)
            x["h"] = round(x["h"] + 0.05 + 0.2 * rng.random(), 4)
            x["l"] = round(x["l"] - 0.05 - 0.2 * rng.random(), 4)
        return b

    def test_support_and_resistance_zones(self):
        b = self.range_bars()
        pk = A.pack(b, A.DAILY)
        i = len(b) - 1
        zs = A.zones(pk, i)["zones"]
        self.assertTrue(zs)
        top = max(zs, key=lambda z: z["high"])
        bot = min(zs, key=lambda z: z["low"])
        self.assertGreaterEqual(top["tests"], 3)
        self.assertGreaterEqual(bot["tests"], 3)
        self.assertAlmostEqual((top["low"] + top["high"]) / 2, 110.15, delta=1.0)
        self.assertAlmostEqual((bot["low"] + bot["high"]) / 2, 99.85, delta=1.0)
        self.assertEqual(top["role"], "resistance" if b[-1]["c"] < top["low"] else top["role"])
        for z in zs:
            self.assertLessEqual(z["low"], z["high"])
            self.assertIn(z["role"], ("support", "resistance", "inside"))
            self.assertIn("pivot", z["method"])

    def test_zone_pivots_are_confirmed_only(self):
        b = self.range_bars()
        pk = A.pack(b, A.DAILY)
        for i in (300, 340, 399):
            for z in A.zones(pk, i)["zones"]:
                self.assertLessEqual(z["last_test"], b[i - A.CFG[A.DAILY]["k"]]["d"])   # a pivot needs k later bars

    def test_trendlines_and_trend_views(self):
        b = TS.uptrend_with_pullback(n=600)
        pk = A.pack(b, A.DAILY)
        i = len(b) - 1
        tl = A.trendlines(pk, i)
        self.assertTrue(tl["support"] and tl["support"]["valid"])
        self.assertGreater(tl["support"]["slope_per_bar"], 0)
        self.assertEqual(A.trend_view(pk, i)["view"], "bullish")
        dn = TS.downtrend(n=600)
        self.assertEqual(A.trend_view(A.pack(dn, A.DAILY), len(dn) - 1)["view"], "bearish")

    def test_moving_average_table(self):
        b = TS.uptrend_with_pullback(n=600)
        D = A.analyze_tf(b, A.DAILY)
        names = {r["ma"] for r in D["moving_averages"]["rows"]}
        self.assertEqual(names, {"SMA10", "SMA20", "SMA50", "SMA100", "SMA200", "EMA20", "EMA50", "EMA200"})
        w = A.analyze_tf(WK.completed(WK.aggregate(b)), A.WEEKLY)
        self.assertEqual({r["ma"] for r in w["moving_averages"]["rows"]}, {"SMA10", "SMA30", "SMA40", "EMA20"})
        for r in D["moving_averages"]["rows"]:
            self.assertEqual(r["price_vs"], "above" if D["close"] > r["value"] else "below")


# ---------------------------------------------------------------------------------------------------- no look-ahead
class NoLookAhead(unittest.TestCase):
    def test_analysis_at_i_equals_analysis_of_truncated_bars(self):
        b = TS.uptrend_with_pullback(n=600)
        pk = A.pack(b, A.DAILY)
        for i in (300, 451, 599):
            self.assertEqual(clean(A.analyze_pk(pk, i)), clean(A.analyze_tf(b[:i + 1], A.DAILY)), i)
        w = WK.completed(WK.aggregate(b))
        wp = A.pack(w, A.WEEKLY)
        for j in (70, len(w) - 1):
            self.assertEqual(clean(A.analyze_pk(wp, j)), clean(A.analyze_tf(w[:j + 1], A.WEEKLY)), j)

    def test_future_bars_do_not_change_a_signal(self):
        b = TS.uptrend_with_pullback(n=685)
        now = datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc)
        r1 = AG.analyze_bars("T", b, now)
        later = b + bars([b[-1]["c"] * 0.5] * 20, end="2027-01-04")     # a crash afterwards
        later = [x for x in later if x["d"] <= "2026-12-04"] + [x for x in later if x["d"] > "2026-12-04"]
        r2 = AG.analyze_bars("T", [x for x in later if x["d"] <= "2026-12-04"], now)
        self.assertEqual(r1["signal"]["steps"], r2["signal"]["steps"])

    def test_replay_signals_unchanged_by_truncating_the_future(self):
        syms = ["A1", "A2", "A3"]
        d = SY.daily(syms + ["SPY"], end="2026-11-27", n=900, seed=11, drift={"A1": 0.0007, "A2": -0.0003, "A3": 0.0004, "SPY": 0.0004})
        mem = {s: {"sector": "X", "date_added": "2000-01-01"} for s in syms}
        cut = "2026-03-27"
        full = H.replay({s: d[s] for s in syms}, mem, d["SPY"], start="2025-06-01", end=cut, log=lambda m: None)
        trunc = H.replay({s: [x for x in d[s] if x["d"] <= cut] for s in syms}, mem, [x for x in d["SPY"] if x["d"] <= cut],
                         start="2025-06-01", end=cut, log=lambda m: None)
        key = lambda rs: [(r["d"], r["sym"]) for r in rs]                     # noqa: E731
        self.assertEqual(key(full["buy"]), key(trunc["buy"]))
        self.assertEqual(key(full["sell"]), key(trunc["sell"]))
        self.assertEqual(full["counts"]["stock_weeks"], trunc["counts"]["stock_weeks"])


# ------------------------------------------------------------------------------------------------ signal classification
class Signals(unittest.TestCase):
    def test_buy_candidate_levels_math(self):
        b = TS.uptrend_with_pullback(n=685)
        r = AG.analyze_bars("TRND", b, NOW)
        self.assertEqual(r["assessment"], S.BUY)
        lv = r["signal"]["levels"]
        st = lv["setup"]
        pk, i = r["daily"]["_pk"], r["daily"]["_i"]
        atr = pk["atr14"][i]
        self.assertAlmostEqual(st["entry"]["price"], up(max(pk["h"][i], pk["h"][i - 1]) + 0.05 * atr), places=6)
        z = r["signal"]["trigger"]["zone"]
        self.assertAlmostEqual(st["stop"]["price"], down(z["low"] - 0.25 * atr), places=6)
        e, s, t1 = st["entry"]["price"], st["stop"]["price"], st["target1"]["price"]
        self.assertAlmostEqual(lv["reward_risk"], round((t1 - e) / (e - s), 3), places=3)
        cost = e * lv["cost_bp_round_trip"] / 1e4
        self.assertAlmostEqual(lv["reward_risk_after_costs"], round((t1 - e - cost) / (e - s + cost), 3), places=3)
        self.assertGreaterEqual(lv["reward_risk_after_costs"], AG.defaults()["min_rr"])
        self.assertTrue(0.5 <= lv["risk_atr"] <= 3.5)
        self.assertGreater(t1, e)
        self.assertLess(s, e)
        self.assertEqual(st["direction"], "long")
        self.assertEqual(st["expiry"]["sessions"], S.EXPIRY)
        sz = lv["sizing"]
        self.assertLessEqual(sz["position_usd"], sz["position_cap_usd"] + 1e-6)
        self.assertLessEqual(sz["risk_usd"], sz["budget_usd"] + 1e-6)
        self.assertLessEqual(sz["budget_usd"], 0.01 * sz["equity_basis_usd"] + 1e-6)      # the kill switch's 1% per order

    def test_hold_and_sell_only_for_held(self):
        up_r = AG.analyze_bars("TRND", TS.uptrend_with_pullback(n=685), NOW, held=True)
        self.assertEqual(up_r["assessment"], S.HOLD)
        self.assertIn("invalidation", " ".join(up_r["signal"]["steps"]))
        self.assertTrue(up_r["signal"]["invalidation"][0].isdigit())            # always a price, even with no zone below
        steady = bars([50 * 1.001 ** k for k in range(700)], spread=0.0005)      # a T-bill-like steady rise: no pivot zone below
        sr = AG.analyze_bars("BILL", steady, NOW, held=True)
        self.assertEqual(sr["assessment"], S.HOLD)
        self.assertTrue(sr["signal"]["invalidation"][0].isdigit(), sr["signal"]["invalidation"])
        dn_held = AG.analyze_bars("DOWN", TS.downtrend(n=380), NOW, held=True)
        self.assertEqual(dn_held["assessment"], S.SELL)
        dn_free = AG.analyze_bars("DOWN", TS.downtrend(n=380), NOW)
        self.assertEqual(dn_free["assessment"], S.NOTRADE)                 # no short candidates
        self.assertIn("short", " ".join(dn_free["signal"]["all_reasons"]))
        for x in (TS.uptrend_with_pullback(n=600), TS.downtrend(n=600)):
            self.assertIn(AG.analyze_bars("X", x, NOW)["assessment"], (S.BUY, S.NOTRADE))   # never HOLD/SELL when not held

    def test_stale_and_short_history_are_no_trade(self):
        b = TS.uptrend_with_pullback(n=685)
        stale = AG.analyze_bars("TRND", b, datetime(2026, 12, 16, 13, 0, tzinfo=timezone.utc))
        self.assertEqual(stale["assessment"], S.NOTRADE)
        self.assertIn("stale", stale["signal"]["reason"])
        short = AG.analyze_bars("NEW", b[-200:], NOW)
        self.assertEqual(short["assessment"], S.NOTRADE)
        self.assertIsNone((short.get("signal") or {}).get("levels"))

    def test_evidence_counts_families_not_probability(self):
        r = AG.analyze_bars("TRND", TS.uptrend_with_pullback(n=685), NOW)
        ev = r["signal"]["evidence"]
        fams = [f["family"] for f in ev["families"]]
        self.assertEqual(len(fams), len(set(fams)))
        self.assertEqual(sum("momentum" in f for f in fams), 1)            # RSI, MACD and ROC vote once
        self.assertIn("not a probability", ev["note"])

    def test_research_flag_only_drops_the_weekly_condition(self):
        b = TS.uptrend_with_pullback(n=685)
        r = AG.analyze_bars("TRND", b, NOW)
        W = dict(r["weekly"], trend=dict(r["weekly"]["trend"], view="neutral"))
        ctx = {"held": False, "fresh": {"ok": True, "detail": "test"}, "regime": None, "equity": 100000.0}
        self.assertEqual(S.decide("TRND", W, r["daily"], ctx, AG.defaults())["assessment"], S.NOTRADE)
        self.assertEqual(S.decide("TRND", W, r["daily"], dict(ctx, ignore_weekly=True), AG.defaults())["assessment"], S.BUY)


# --------------------------------------------------------------------------------- agent, memory, reports, safety
class AgentRuns(TempState):
    def test_run_records_and_reports(self):
        out = AG.run("ticker:TRND,DOWN,FLAT", self.provider(), now=NOW, sec={}, demo=True)
        got = {r["symbol"]: r["assessment"] for r in out["results"]}
        self.assertEqual(got["TRND"], S.BUY)
        self.assertEqual(got["DOWN"], S.NOTRADE)
        L = Log(M.DEMO_LOG)
        an = [x for x in L.load() if x["kind"] == "analysis"]
        self.assertEqual(len(an), 3)
        rec = next(x for x in an if x["data"]["symbol"] == "TRND")
        for k in ("as_of", "assessment", "rule_version", "reference_price", "steps", "levels", "data_version", "indicators", "identity"):
            self.assertIn(k, rec["data"], k)
        self.assertEqual(rec["data"]["rule_version"], S.VERSION)
        self.assertEqual(rec["data"]["identity"]["alpaca_asset_id"], "synthetic-trnd-0000")
        self.assertIn("not routed", out["results"][0]["routing"]["day_trader"])
        notes = sorted((RP.DEMO_DIR).rglob("*.md"))
        self.assertTrue(notes)
        md = next(p for p in notes if "TRND" in p.name).read_text()
        for h in ("## 3. Multi-timeframe assessment", "## 4. Trading signal", "## 5. Potential trade levels", "## 6. Risks",
                  "## 7. What would change the signal?", "## 8. Sources and calculations", "<svg"):
            self.assertIn(h, md, h)
        self.assertIn("SYNTHETIC", md)

    def test_scheduled_scans_record_changes_and_compact_no_trade_records(self):
        prov = self.provider()
        AG.run("ticker:TRND,DOWN,FLAT", prov, now=NOW, sec={}, demo=True, write_notes=False, record="changes")
        n1 = len(Log(M.DEMO_LOG).load())
        out = AG.run("ticker:TRND,DOWN,FLAT", prov, now=NOW, sec={}, demo=True, write_notes=False, record="changes")
        self.assertEqual(len(Log(M.DEMO_LOG).load()), n1)                     # nothing new on the same bars
        self.assertTrue(all("unchanged" in r["recorded"] for r in out["results"]))
        recs = {x["data"]["symbol"]: x for x in Log(M.DEMO_LOG).load() if x["kind"] == "analysis"}
        self.assertTrue(recs["FLAT"]["data"]["indicators"]["daily"]["compact"])
        self.assertNotIn("compact", recs["TRND"]["data"]["indicators"]["daily"])
        self.assertLess(len(json.dumps(recs["FLAT"])), 7000)
        RP.write_dashboard(demo=True)                                          # compact records render in the dashboard

    def test_news_is_context_only(self):
        (self.t / "state" / "news").mkdir(parents=True)
        (self.t / "state" / "news" / "catalysts.json").write_text(json.dumps({"generated": "2026-12-05T14:00:00+00:00",
            "upcoming": [{"at": "2026-12-09T19:00:00+00:00", "at_ny": "2026-12-09T14:00:00-05:00", "name": "FOMC statement", "major": True, "note": "x"}],
            "company_dates": [{"date": "2027-01-06", "symbol": "TRND", "headline": "TRND to release results on January 6, 2027", "source": "x"},
                              {"date": "2026-11-01", "symbol": "TRND", "headline": "old", "source": "x"}],
            "watch_news": [{"symbol": "TRND", "headline": "Something happened", "category": "product", "materiality": "pending",
                            "published_at": "2026-12-04T10:00:00+00:00", "event_id": "EV-1"}]}))
        saved = AG.ROOT
        AG.ROOT = self.t
        try:
            n = AG.news_context("TRND", NOW)
        finally:
            AG.ROOT = saved
        self.assertEqual(n["items"][0]["headline"], "Something happened")
        self.assertEqual(n["macro_next_7_days"][0]["name"], "FOMC statement")
        self.assertIn("never", n["note"])
        self.assertIn("FOMC statement", RP._news(n))
        self.assertEqual([x["date"] for x in n["company_dates"]], ["2027-01-06"])      # past dates dropped
        self.assertIn("results date 2027-01-06", RP._news(n))
        import inspect
        self.assertNotIn("news", inspect.getsource(S.decide))                 # the signal engine never reads news

    def test_stance_for_other_agents(self):
        self.assertEqual(AG.stance("TRND", TS.uptrend_with_pullback(n=685), NOW)["stance"], AG.SUPPORTIVE)
        neg = AG.stance("DOWN", TS.downtrend(n=380), NOW)
        self.assertEqual(neg["stance"], AG.NEGATIVE)
        self.assertTrue(any("weekly trend" in x for x in neg["evidence"]))
        self.assertEqual(AG.stance("NEW", TS.uptrend_with_pullback(n=685)[-200:], NOW)["stance"], AG.INSUFFICIENT)
        self.assertEqual(AG.stance("OLD", TS.uptrend_with_pullback(n=685), datetime(2026, 12, 16, 13, 0, tzinfo=timezone.utc))["stance"], AG.INSUFFICIENT)
        self.assertFalse(M.LOG.exists())                                       # pure: nothing recorded

    def test_inactive_asset_is_no_trade(self):
        assets = SY.assets(["TRND", "DOWN", "FLAT"])
        assets["TRND"] = dict(assets["TRND"], status="inactive")
        out = AG.run("ticker:TRND", self.provider(assets=assets), now=NOW, sec={}, demo=True, write_notes=False)
        self.assertEqual(out["results"][0]["assessment"], S.NOTRADE)
        self.assertIn("active asset", out["results"][0]["signal"]["reason"])

    def test_restart_persistence_immutability_and_observations(self):
        AG.run("ticker:TRND", self.provider(), now=NOW, sec={}, demo=False, write_notes=False)
        L1 = Log(M.LOG)
        sid = next(x["id"] for x in L1.load() if x["kind"] == "analysis")
        before = json.dumps(L1.get(sid), sort_keys=True)
        later = TS.uptrend_with_pullback(n=685) + bars([120 + i * 0.3 for i in range(70)], end="2027-03-15")[1:]
        later = [x for x in later if x["d"] > "2026-12-04"]
        prov = OfflineData({"TRND": TS.uptrend_with_pullback(n=685) + later}, SY.assets(["TRND"]))
        from bot.technical import __main__ as CLI
        n0 = len(Log(M.LOG).load())
        CLI.evaluate_all(OfflineData({"TRND": TS.uptrend_with_pullback(n=685)}, SY.assets(["TRND"])), Log(M.LOG), now=NOW, log=lambda m: None)
        self.assertEqual(len(Log(M.LOG).load()), n0)                         # no later bars yet: nothing recorded
        CLI.evaluate_all(prov, Log(M.LOG), now=datetime(2027, 3, 16, 13, 0, tzinfo=timezone.utc), log=lambda m: None)
        L2 = Log(M.LOG)                                                        # a fresh process reads the same records
        self.assertEqual(json.dumps(L2.get(sid), sort_keys=True), before)    # the signal is never rewritten
        obs = [x for x in L2.load() if x["kind"] == "observation" and x["ref"] == sid]
        self.assertEqual(len(obs), 1)
        self.assertIn("20", obs[0]["data"]["forward"])
        self.assertIn(obs[0]["data"]["kind"], ("simulated trade", "unfilled", "pending"))
        self.assertTrue(L2.verify()[0])
        lines = M.LOG.read_text().splitlines()
        lines[0] = lines[0].replace(S.BUY, S.SELL)
        M.LOG.write_text("\n".join(lines) + "\n")
        self.assertFalse(Log(M.LOG).verify()[0])                             # an edit breaks the chain

    def test_dashboard(self):
        AG.run("ticker:TRND,DOWN", self.provider(), now=NOW, sec={}, demo=False, write_notes=True)
        md = RP.DASH.read_text()
        for x in ("[[00 - Trading Opportunity Agent]]", "[[02 - Risk Limits]]", "python -m bot.technical analyze", "TRND"):
            self.assertIn(x, md, x)


class Safety(unittest.TestCase):
    def test_no_order_code_and_no_personal_brokerage(self):
        code = "\n".join(p.read_text() for p in (ROOT / "bot" / "technical").glob("*.py"))
        for w in ('"POST"', "/v2/orders", "submit_order", "live_trading_confirmed", "halt.json", "off_switch", "strategy_config.set",
                  "strategy_config.activate", "anthropic", "openai"):
            self.assertNotIn(w, code, w)
        self.assertNotIn("robinhood", code.lower())                        # owner's rule 11: the bots' paper accounts only

    def test_holdings_come_from_the_paper_snapshot_only(self):
        import inspect
        src = inspect.getsource(AG.holdings)
        self.assertIn("alpaca_snapshot.json", src)

    def test_run_refuses_anything_but_agent_commands(self):
        from bot.technical import __main__ as CLI
        import io
        from contextlib import redirect_stdout
        with redirect_stdout(io.StringIO()):
            self.assertEqual(CLI.main(["run", "rm -rf /"]), 2)
            self.assertEqual(CLI.main(["run", "demo; curl x"]), 2)
            self.assertEqual(CLI.main(["run", ""]), 2)

    def test_schedule_runs_after_the_close_on_trading_days_only(self):
        import io
        from contextlib import redirect_stdout
        from bot.technical import __main__ as CLI
        calls = []
        real = CLI.main
        CLI.main = lambda args: calls.append(args) or 0
        try:
            with redirect_stdout(io.StringIO()):
                CLI.cmd_scheduled(None, now=datetime(2026, 12, 5, 22, 0, tzinfo=timezone.utc))      # Saturday
                CLI.cmd_scheduled(None, now=datetime(2026, 12, 7, 18, 0, tzinfo=timezone.utc))      # Monday 13:00 New York
                self.assertEqual(calls, [])
                CLI.cmd_scheduled(None, now=datetime(2026, 12, 7, 22, 0, tzinfo=timezone.utc))      # Monday 17:00 New York
        finally:
            CLI.main = real
        self.assertEqual(calls[0], ["evaluate"])
        self.assertIn(["scan", "portfolio", "--record", "changes"], calls)

    def test_workflow_uses_secrets_and_never_live(self):
        wf = ROOT / ".github" / "workflows" / "technical.yml"
        self.assertTrue(wf.exists())
        t = wf.read_text()
        self.assertIn("secrets.APCA_DT_KEY_ID", t)
        for w in ("-live", "live_trading_confirmed", "install_schedule"):
            self.assertNotIn(w, t)


# --------------------------------------------------------------------------------------------------- history replay
class History(TempState):
    def test_student_t_and_holm(self):
        self.assertAlmostEqual(H.t_sf(2.0, 10), 0.036694, places=5)
        self.assertAlmostEqual(H.t_sf(1.959964, 10 ** 7), 0.025, places=4)
        self.assertAlmostEqual(H.t_sf(-1.0, 5), 0.818391, places=5)
        tests = [{"id": "a", "p": 0.01}, {"id": "b", "p": 0.02}, {"id": "c", "p": 0.04}, {"id": "d", "p": None}]
        H.holm(tests)
        self.assertEqual([t["reject"] for t in tests], [True, False, False, False])   # 0.01 <= 0.05/4; 0.02 > 0.05/3
        self.assertAlmostEqual(tests[0]["p_holm"], 0.04)
        self.assertAlmostEqual(tests[1]["p_holm"], 0.06)

    def test_clustered_test_averages_a_week_first(self):
        pairs = [("w1", 1.0)] * 50 + [(f"w{k}", -0.1 if k % 2 else 0.1) for k in range(2, 20)]
        r = H.one_sample(pairs)
        self.assertEqual(r["clusters"], 19)
        self.assertEqual(r["observations"], 68)

    def test_protocol_is_recorded_before_any_replay(self):
        import argparse
        import io
        from contextlib import redirect_stdout
        with redirect_stdout(io.StringIO()):
            H.main(argparse.Namespace(register_only=True, universe="index:sp500"))
            H.main(argparse.Namespace(register_only=True, universe="index:sp500"))
        recs = Log(M.LOG).load()
        self.assertEqual([r["kind"] for r in recs], ["protocol"])
        self.assertEqual(recs[0]["id"], H.PROTOCOL_ID)
        for k in ("primary_tests", "multiple_testing", "supported_if", "split", "benchmarks", "regimes"):
            self.assertIn(k, recs[0]["data"])

    def test_replay_and_summary_on_synthetic_data(self):
        syms = [f"S{k}" for k in range(6)]
        d = SY.daily(syms + ["SPY"], end="2026-11-27", n=1000, seed=7, drift={**{s: (0.0007 if k % 2 else -0.0002) for k, s in enumerate(syms)}, "SPY": 0.0004})
        d["S0"] = TS.uptrend_with_pullback(n=1000)
        mem = {s: {"sector": "A" if k % 2 else "B", "date_added": "2025-01-01" if s == "S5" else "1990-01-01"} for k, s in enumerate(syms)}
        rows = H.replay({s: d[s] for s in syms}, mem, d["SPY"], start="2024-01-01", end="2026-11-27", log=lambda m: None)
        self.assertGreater(rows["counts"]["skipped_not_member"], 0)                  # S5 only counts from its date added
        self.assertGreater(rows["counts"]["BUY"], 0)
        self.assertEqual(rows["counts"]["stock_weeks"], rows["counts"]["BUY"] + rows["counts"]["NO TRADE"])
        self.assertEqual(rows["counts"]["stock_weeks"], rows["counts"]["SELL"] + rows["counts"]["HOLD"])
        doc = H.write(H.summarize(rows, {"provider": "synthetic", "symbols_with_bars": 6}))
        self.assertEqual([t["id"] for t in doc["tests"]], ["P1", "P2", "P3", "P4", "P5", "P6"])
        self.assertIn("headline", doc)
        self.assertTrue(H.OUT.exists() and H.NOTE.exists())
        self.assertIn("Pre-registered tests", H.NOTE.read_text())
        for r in rows["buy"]:
            self.assertLessEqual(r["d"], r.get("fill_date") or "9999")              # outcomes start after the signal


if __name__ == "__main__":
    unittest.main()


# ------------------------------------------------------------------------------------------------ isolation (INC-71-001)
# No test in this module may write inside the repository: tests/_isolation.py raises at the attempt.
import sys as _sys  # noqa: E402
from pathlib import Path as _P  # noqa: E402
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import _isolation  # noqa: E402
setUpModule, tearDownModule = _isolation.module_guard(__name__)
