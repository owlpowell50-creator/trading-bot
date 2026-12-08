"""Tests for Financial Brain 41.0, the Trading Opportunity Analyst (bot/opportunity). Standard library only (the daily run
uses bare Python 3.11). Every test writes to a temporary directory: nothing touches the real records."""
from __future__ import annotations

import json
import math
import random
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from bot.opportunity import agent as AG
from bot.opportunity import fundamentals as FU
from bot.opportunity import gate as GT
from bot.opportunity import indicators as I
from bot.opportunity import ledger as LG
from bot.opportunity import report as RP
from bot.opportunity import setups as SU
from bot.opportunity import synthetic as SY
from bot.opportunity import universe as UV
from bot.opportunity.marketdata import AlpacaData, OfflineData
from bot.learn.core import Log

ROOT = Path(__file__).resolve().parents[1]


def bars_from(closes, start="2025-01-02", vol=5e6, spread=0.01):
    days = SY.sessions("2026-12-04", len(closes))
    out = []
    prev = closes[0]
    for d, c in zip(days, closes):
        o = prev
        out.append({"d": d, "o": round(o, 4), "h": round(max(o, c) * (1 + spread), 4), "l": round(min(o, c) * (1 - spread), 4), "c": round(c, 4), "v": vol})
        prev = c
    return out


def base_cfg(**k):
    c = AG.defaults()
    c.update(k)
    return c


class TempState(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self._saved = (LG.LOG, LG.DEMO_LOG, RP.OPP, RP.DASH, RP.DEMO_DIR, AG.STATE)
        LG.LOG, LG.DEMO_LOG = t / "opportunities.jsonl", t / "demo_opportunities.jsonl"
        RP.OPP, RP.DASH, RP.DEMO_DIR, AG.STATE = t / "Opportunities", t / "dash.md", t / "demo", t / "state"

    def tearDown(self):
        LG.LOG, LG.DEMO_LOG, RP.OPP, RP.DASH, RP.DEMO_DIR, AG.STATE = self._saved
        self.tmp.cleanup()


# ------------------------------------------------------------------------------------------------ indicators
class Indicators(unittest.TestCase):
    def test_sma_ema_known_values(self):
        x = [1, 2, 3, 4, 5, 6]
        self.assertEqual(I.sma(x, 3), [None, None, 2.0, 3.0, 4.0, 5.0])
        e = I.ema(x, 3)
        self.assertEqual(e[2], 2.0)
        self.assertAlmostEqual(e[3], 0.5 * 4 + 0.5 * 2.0)

    def test_rsi_matches_the_vendored_scanner_at_every_index(self):
        from bot.skill_trader import pack
        scan = pack()[0]
        rng = random.Random(1)
        c = [100.0]
        for _ in range(120):
            c.append(c[-1] * (1 + rng.gauss(0, 0.02)))
        r = I.rsi(c, 14)
        for i in range(15, len(c)):
            self.assertAlmostEqual(r[i], scan.rsi(c[:i + 1], 14), places=9)

    def test_atr_by_hand(self):
        h, l, c = [10, 11, 12, 13], [9, 10, 10, 12], [9.5, 10.5, 11, 12.5]
        a = I.atr(h, l, c, 2)
        tr1, tr2, tr3 = max(1, 1.5, 0.5), max(2, 1.5, 0.5), max(1, 2, 1)
        self.assertAlmostEqual(a[2], (tr1 + tr2) / 2)
        self.assertAlmostEqual(a[3], (a[2] * 1 + tr3) / 2)

    def test_macd_is_ema12_minus_ema26(self):
        c = [100 + math.sin(i / 5) * 5 + i * 0.1 for i in range(80)]
        line, sig, hist = I.macd(c)
        e12, e26 = I.ema(c, 12), I.ema(c, 26)
        self.assertAlmostEqual(line[60], e12[60] - e26[60])
        self.assertAlmostEqual(hist[60], line[60] - sig[60])
        self.assertIsNone(sig[30])

    def test_adx_bounded_and_vol_positive(self):
        b = SY.daily(["X"], n=120, seed=2)["X"]
        pk = I.daily_pack(b)
        vals = [v for v in pk["adx14"] if v is not None]
        self.assertTrue(vals and all(0 <= v <= 100 for v in vals))
        self.assertTrue(all(v > 0 for v in pk["vol20"] if v is not None))

    def test_vwap_by_hand_and_refuses_daily_bars(self):
        bars = [{"hm": "09:30", "h": 11, "l": 9, "c": 10, "v": 100}, {"hm": "09:35", "h": 13, "l": 11, "c": 12, "v": 300}]
        self.assertAlmostEqual(I.vwap(bars)[-1], (10 * 100 + 12 * 300) / 400)
        with self.assertRaises(ValueError):
            I.vwap([{"d": "2026-12-04", "h": 1, "l": 1, "c": 1, "v": 1}])

    def test_no_lookahead_in_indicators_and_pivots(self):
        b = SY.daily(["X"], n=300, seed=4)["X"]
        cut = 250
        b2 = [dict(x) for x in b]
        for x in b2[cut + 1:]:
            for k in ("o", "h", "l", "c"):
                x[k] *= 1.5
        p1, p2 = I.daily_pack(b), I.daily_pack(b2)
        for key in ("sma20", "sma200", "rsi14", "atr14", "macd", "adx14", "z20", "comp", "hh55", "roc63"):
            self.assertEqual(p1[key][:cut + 1], p2[key][:cut + 1], key)
        self.assertEqual(I.snapshot(p1, cut), I.snapshot(p2, cut))

    def test_market_data_validation(self):
        good = SY.daily(["X"], n=10, seed=1)["X"]
        self.assertEqual(I.check_bars(good), [])
        bad = [dict(x) for x in good]
        bad[3]["h"] = bad[3]["l"] - 1
        bad[5]["c"] = None
        bad[7]["d"] = bad[6]["d"]
        p = I.check_bars(bad)
        self.assertTrue(any("high/low" in x for x in p))
        self.assertTrue(any("missing" in x for x in p))
        self.assertTrue(any("duplicate" in x for x in p))


# ------------------------------------------------------------------------------------------------ setups and gate
def trend_series():
    """A clean uptrend with a pullback to the 20-day average and a prior swing high overhead."""
    c = [100 * (1.003 ** i) for i in range(260)]
    peak = c[-1] * 1.12
    c += [c[-1] * (1 + 0.012 * k) for k in range(1, 10)]          # rally to a swing high
    top = c[-1]
    c += [top * (1 - 0.01 * k) for k in range(1, 9)]               # pullback
    return c, top, peak


class Setups(unittest.TestCase):
    def test_reward_risk_both_directions(self):
        self.assertAlmostEqual(SU.reward_risk("long", 100, 95, 110), 2.0)
        self.assertAlmostEqual(SU.reward_risk("short", 100, 105, 90), 2.0)
        self.assertIsNone(SU.reward_risk("long", 100, 105, 110))      # stop above a long entry
        self.assertIsNone(SU.reward_risk("short", 100, 95, 90))

    def test_trend_pullback_levels(self):
        c, top, _ = trend_series()
        b = bars_from(c)
        pk = I.daily_pack(b)
        i = len(b) - 1
        s = SU.trend_pullback("TST", pk, i)
        self.assertIsNotNone(s)
        a = pk["atr14"][i]
        self.assertEqual(s["entry"]["price"], SU.up(max(pk["h"][i], pk["h"][i - 1]) + 0.05 * a))
        self.assertEqual(s["stop"]["price"], SU.down(min(pk["l"][i - 4:i + 1]) - 0.10 * a))
        self.assertGreater(s["target1"]["price"], s["entry"]["price"])
        self.assertLess(s["stop"]["price"], s["entry"]["price"])
        self.assertTrue(all(v is True for v in s["conditions"].values()))
        self.assertEqual(s["expiry"]["sessions"], 3)

    def test_short_setup_direction_conventions(self):
        c = [300 * (0.997 ** i) for i in range(260)]
        low = c[-1] * (0.88 ** 1)
        c += [c[-1] * (1 - 0.012 * k) for k in range(1, 10)]
        c += [c[-1] * (1 + 0.012 * k) for k in range(1, 9)]
        pk = I.daily_pack(bars_from(c))
        s = SU.trend_pullback("SHT", pk, len(c) - 1, short=True)
        self.assertIsNotNone(s)
        self.assertEqual(s["direction"], "short")
        self.assertGreater(s["stop"]["price"], s["entry"]["price"])
        self.assertLess(s["target1"]["price"], s["entry"]["price"])
        self.assertEqual(s["entry"]["type"], "sell-stop")

    def test_signal_needs_its_conditions(self):
        c = [100.0] * 300                                           # flat: no rule may fire
        pk = I.daily_pack(bars_from(c))
        self.assertEqual(SU.swing_setups("FLAT", pk, 299, allow_short=True), [])


def ctx_ok(setup, **over):
    c = {"fresh": {"ok": True, "detail": "fresh"}, "asset": {"id": "x" * 12, "symbol": setup["symbol"], "status": "active", "tradable": True,
         "exchange": "NASDAQ", "shortable": True, "easy_to_borrow": True}, "cik": "0000000001", "data_problems": [],
         "dvol20": 5e8, "avgvol20": 5e6, "atr": abs(setup["entry"]["price"] - setup["stop"]["price"]) / 1.5,
         "earnings": {"known": True, "overlaps": False}, "events": {"events": [], "complete": True},
         "validation": {"validated": False, "detail": "not validated"}, "routing": {"allowed": False, "short_allowed": False, "detail": "closed"},
         "held": set(), "equity": 100000.0}
    c.update(over)
    return c


def mk(direction="long", e=100.0, s=95.0, t1=112.0, t2=None, horizon="swing", sym="TST"):
    return {"symbol": sym, "setup_type": "trend_pullback", "rule_version": "trend_pullback@1", "label": "t", "horizon": horizon, "direction": direction,
            "as_of": "2026-12-04", "reference_price": e - 1, "entry": {"type": "buy-stop", "price": e, "condition": "c"},
            "stop": {"price": s, "method": "m"}, "target1": {"price": t1, "method": "m"}, "target2": {"price": t2, "method": "m"} if t2 else None,
            "expiry": {"sessions": 3, "rule": "r"}, "hold_sessions": 15, "invalidation": [], "conditions": {"a": True}, "evidence": [], "signal_strength": 0.5}


class Gate(unittest.TestCase):
    def test_candidate_not_qualified_without_validation(self):
        st = mk()
        g = GT.review(st, ctx_ok(st), base_cfg())
        self.assertEqual(g["status"], GT.CANDIDATE)
        self.assertIn("uncertain", g["probability"])

    def test_qualified_only_with_validation_and_open_routing(self):
        st = mk()
        g = GT.review(st, ctx_ok(st, validation={"validated": True, "detail": "owner adopted"}, routing={"allowed": True, "short_allowed": False, "detail": "open"}),
                      base_cfg())
        self.assertEqual(g["status"], GT.QUALIFIED)

    def test_rr_threshold_and_costs(self):
        st = mk(t1=108.0)                      # gross 1.6R
        g = GT.review(st, ctx_ok(st), base_cfg())
        self.assertEqual(g["status"], GT.REJECTED)
        cost = 100 * 20 / 1e4                  # swing: 2 x 10 bp
        self.assertAlmostEqual(g["reward_risk_after_costs"], round((8 - cost) / (5 + cost), 3))
        self.assertEqual(GT.cost_bp(mk(horizon="day", sym="SPY"), base_cfg()), 2.0)
        self.assertEqual(GT.cost_bp(mk(horizon="day", sym="NVDA"), base_cfg()), 4.0)

    def test_position_sizing(self):
        st = mk(e=100, s=95)
        sz = GT.size(st, base_cfg(), 100000)
        per = 5 + 100 * 20 / 1e4
        self.assertEqual(sz["qty"], math.floor(500 / per))
        sz2 = GT.size(mk(e=1000, s=999.9), base_cfg(), 100000)     # tiny risk -> position cap (20% of equity)
        self.assertTrue(sz2["capped_by_position_limit"])
        self.assertLessEqual(sz2["position_usd"], 20000)
        sz3 = GT.size(st, base_cfg(), 20000)                       # kill switch: 1% of equity = $200 < $500
        self.assertEqual(sz3["budget_usd"], 200.0)

    def test_stale_missing_held_and_bad_levels_rejected(self):
        st = mk()
        for over, word in ((dict(fresh={"ok": False, "detail": "stale"}), "fresh"), (dict(data_problems=["bar 3: missing"]), "complete"),
                           (dict(held={"TST"}), "overlap"), (dict(dvol20=1e6), "liquidity"), (dict(asset=None), "identified")):
            g = GT.review(st, ctx_ok(st, **over), base_cfg())
            self.assertEqual(g["status"], GT.REJECTED, word)
            self.assertTrue(any(word in r for r in g["reasons"]), (word, g["reasons"]))
        bad = mk(s=101.0)
        self.assertEqual(GT.review(bad, ctx_ok(bad, atr=1.0), base_cfg())["status"], GT.REJECTED)

    def test_short_not_routable_without_permission(self):
        st = mk(direction="short", e=100, s=105, t1=88)
        g = GT.review(st, ctx_ok(st, validation={"validated": True, "detail": "x"}, routing={"allowed": True, "short_allowed": False, "detail": "open"}),
                      base_cfg())
        self.assertEqual(g["status"], GT.CANDIDATE)

    def test_earnings_window_blocks_swing_not_long(self):
        st = mk()
        ew = {"known": True, "overlaps": True, "windows": [{"quarter_end": "2026-10-31", "window": ["2026-11-20", "2026-12-30"]}], "method": "estimate"}
        self.assertEqual(GT.review(st, ctx_ok(st, earnings=ew), base_cfg())["status"], GT.REJECTED)
        lt = mk(horizon="long")
        lt["stop"]["price"] = 92.0
        lt["target1"]["price"] = 125.0
        self.assertNotEqual(GT.review(lt, ctx_ok(lt, earnings=ew, atr=4.0, dvol20=5e8), base_cfg())["status"], GT.REJECTED)


# ------------------------------------------------------------------------------------------------ outcomes
def later(rows):
    days = ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"]
    return [{"d": d, "o": o, "h": h, "l": l, "c": c} for d, (o, h, l, c) in zip(days, rows)]


class Outcomes(unittest.TestCase):
    def test_expired(self):
        st = mk()
        o = LG.evaluate(st, later([(98, 99, 97, 98)] * 4), 20)
        self.assertEqual(o["status"], "EXPIRED")

    def test_target_and_stop_and_gap(self):
        st = mk()
        o = LG.evaluate(st, later([(99, 100.5, 98.5, 100.2), (100.2, 113, 100, 112.5)]), 20)
        self.assertEqual(o["status"], "TARGET 1")
        self.assertAlmostEqual(o["gross_r"], (112 - 100) / 5, places=3)
        o = LG.evaluate(st, later([(99, 100.5, 98.5, 100.2), (100, 101, 94, 95)]), 20)
        self.assertEqual(o["status"], "STOPPED")
        o = LG.evaluate(st, later([(99, 100.5, 98.5, 100.2), (93, 94, 92, 93)]), 20)
        self.assertEqual(o["status"], "STOPPED (gap)")
        self.assertAlmostEqual(o["exit_price"], 93)
        o = LG.evaluate(st, later([(101, 102, 100.5, 101.5), (101.5, 113, 100, 112)]), 20)
        self.assertEqual(o["fill_price"], 101)                     # gapped over the buy-stop: filled at the open

    def test_same_bar_is_ambiguous_unless_intraday_decides(self):
        st = mk()
        rows = later([(99, 100.5, 98.5, 100.2), (100, 113, 94, 100)])
        self.assertEqual(LG.evaluate(st, rows, 20)["status"], "AMBIGUOUS")
        intr = {"2026-12-08": [{"h": 101, "l": 99}, {"h": 113, "l": 100}, {"h": 101, "l": 94}]}
        self.assertEqual(LG.evaluate(st, rows, 20, intraday=intr)["status"], "TARGET 1")
        self.assertEqual(LG.evaluate(st, later([(99, 101, 94, 95)]), 20)["status"], "AMBIGUOUS")   # entry and stop the same day

    def test_short_outcome(self):
        st = mk(direction="short", e=100, s=105, t1=90)
        o = LG.evaluate(st, later([(101, 101.5, 99.5, 99.8), (99.8, 100, 89, 89.5)]), 20)
        self.assertEqual(o["status"], "TARGET 1")
        self.assertAlmostEqual(o["gross_r"], 2.0, places=3)

    def test_day_outcome_and_expiry(self):
        st = mk(horizon="day")
        st["as_of"] = "2026-12-04 09:55"
        bars = [{"hm": "10:00", "o": 99.5, "h": 112.5, "l": 99.4, "c": 112.0}]
        self.assertEqual(LG.evaluate_day(st, bars, 4)["status"], "AMBIGUOUS")     # entry and target in the trigger bar
        bars = [{"hm": "10:00", "o": 99.5, "h": 100.2, "l": 99.6, "c": 100.1}, {"hm": "10:05", "o": 100.1, "h": 112.5, "l": 100, "c": 112}]
        self.assertEqual(LG.evaluate_day(st, bars, 4)["status"], "TARGET 1")
        none = [{"hm": f"10:{m:02d}", "o": 98, "h": 99, "l": 97, "c": 98} for m in (0, 5, 10)]
        self.assertEqual(LG.evaluate_day(st, none, 4)["status"], "EXPIRED")

    def test_evaluation_uses_only_later_bars(self):
        st = mk()
        o = LG.evaluate(st, [], 20)
        self.assertFalse(o["triggered"])


# ------------------------------------------------------------------------------------------------ fundamentals and universe
class Fundamentals(unittest.TestCase):
    rec = {"cik": "0000000042", "name": "TEST CORP", "fiscal_year_end": "1231", "last_filing": {"date": "2026-11-01"},
           "last_annual": {"form": "10-K", "date": "2026-02-20"},
           "annual": {"Revenue": [{"end": "2024-12-31", "val": 100, "filed": "2025-02-20"}, {"end": "2025-12-31", "val": 120, "filed": "2026-02-20"}],
                      "Operating income": [{"end": "2025-12-31", "val": 24, "filed": "2026-02-20"}],
                      "Net income": [{"end": "2025-12-31", "val": 18, "filed": "2026-02-20"}],
                      "Operating cash flow": [{"end": "2025-12-31", "val": 25, "filed": "2026-02-20"}],
                      "Capex": [{"end": "2025-12-31", "val": 5, "filed": "2026-02-20"}],
                      "Total assets": [{"end": "2025-12-31", "val": 200, "filed": "2026-02-20"}]}}

    def test_metrics_and_provenance(self):
        m = FU.metrics(self.rec, "2026-12-05")
        self.assertAlmostEqual(m["revenue_growth"], 0.2)
        self.assertAlmostEqual(m["operating_margin"], 0.2)
        self.assertEqual(m["free_cash_flow"], 20)
        self.assertEqual(m["provenance"]["revenue"]["filed"], "2026-02-20")

    def test_financial_companies_get_no_quality_score(self):
        bank = dict(self.rec, sic="6022", sic_desc="State commercial banks")
        q = FU.quality(FU.metrics(bank, "2026-12-05"))
        self.assertIsNone(q["score"])
        self.assertIn("financial company", q["why"])
        self.assertIsNotNone(FU.quality(FU.metrics(dict(self.rec, sic="3312"), "2026-12-05"))["score"])

    def test_refuses_past_dates_not_point_in_time(self):
        m = FU.metrics(self.rec, "2025-06-30")
        self.assertFalse(m["available"])
        self.assertIn("F-004", m["why"])

    def test_earnings_window_estimate(self):
        w = FU.earnings_window(self.rec, "2027-01-25", "2027-02-10")       # Q4 ends 31 Dec -> report ~20 Jan to 1 Mar
        self.assertTrue(w["overlaps"] and w["estimated"])
        w2 = FU.earnings_window(self.rec, "2026-12-07", "2026-12-15")
        self.assertFalse(w2["overlaps"])


class Universe(unittest.TestCase):
    HTML = """<table id="constituents"><tr><th>Symbol</th><th>Security</th><th>GICS Sector</th><th>GICS Sub-Industry</th>
    <th>Headquarters Location</th><th>Date added</th><th>CIK</th><th>Founded</th></tr>
    <tr><td><a>NVDA</a></td><td>Nvidia</td><td>Information Technology</td><td>Semiconductors</td><td>x</td><td>2001</td><td>1045810</td><td>1993</td></tr>
    <tr><td>BRK.B</td><td>Berkshire</td><td>Financials</td><td>Multi-Sector Holdings</td><td>x</td><td>2010</td><td>1067983</td><td>1839</td></tr></table>"""

    def test_parse_and_canonical(self):
        rows = UV.parse_sp500(self.HTML)
        self.assertEqual([r["symbol"] for r in rows], ["NVDA", "BRK.B"])
        self.assertEqual(rows[0]["cik"], "0001045810")
        self.assertEqual(UV.canon("brk-b"), "BRK.B")

    def test_resolve_ticker_and_watchlist_no_substitution(self):
        u = UV.resolve("ticker:NVDA,AMD,NVDA")
        self.assertEqual([m["symbol"] for m in u["members"]], ["NVDA", "AMD"])
        w = UV.resolve("watchlist:day-kernels")
        self.assertEqual(len(w["members"]), 34)
        with self.assertRaises(KeyError):
            UV.resolve("watchlist:nope")


# ------------------------------------------------------------------------------------------------ the whole scan
class ScanEndToEnd(TempState):
    def provider(self):
        syms = [f"S{i:02d}" for i in range(40)] + ["TRND"]
        d = SY.daily(syms[:-1], end="2026-12-04", seed=5)
        c, _, _ = trend_series()
        d["TRND"] = bars_from(c)
        return OfflineData(d, SY.assets(syms)), syms

    def test_scan_records_reports_and_never_forces_five(self):
        prov, syms = self.provider()
        now = datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc)
        res = AG.scan("ticker:" + ",".join(syms), "swing", prov, now=now, cfg={"min_rr": 0.5}, sec={}, demo=True)
        self.assertLessEqual(len(res["reported"]), 5)
        self.assertEqual(res["counts"]["qualified"], 0)                     # nothing validated -> research candidates only
        L = Log(LG.DEMO_LOG)
        ok, _ = L.verify()
        self.assertTrue(ok)
        self.assertEqual(len([r for r in L.load() if r["kind"] == "scan"]), 1)
        self.assertEqual(len(LG.setups(L)), res["counts"]["setups_found"])
        note = Path(RP.DEMO_DIR) / Path(res["note"]).name
        txt = note.read_text()
        self.assertIn("DEMONSTRATION", txt)
        self.assertNotIn("high probability", txt.lower())
        res2 = AG.scan("ticker:" + ",".join(syms), "swing", prov, now=now, cfg={"min_rr": 50}, sec={}, demo=True)
        self.assertEqual(res2["reported"], [])
        self.assertIn("NO QUALIFYING SETUPS", res2["decision"])

    def test_stale_universe_is_all_rejected(self):
        prov, syms = self.provider()
        now = datetime(2026, 12, 15, 13, 0, tzinfo=timezone.utc)            # 7 sessions after the last bar
        res = AG.scan("ticker:" + ",".join(syms), "swing", prov, now=now, cfg={"min_rr": 0.5}, sec={}, demo=True, record=False, write_notes=False)
        self.assertEqual(res["counts"]["fresh"], 0)
        self.assertEqual(res["reported"], [])

    def test_duplicates_one_setup_per_symbol(self):
        prov, syms = self.provider()
        now = datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc)
        res = AG.scan("ticker:" + ",".join(syms), "swing", prov, now=now, cfg={"min_rr": 0.1, "max_corr": 2}, sec={}, demo=True, record=False, write_notes=False)
        rep = [f["setup"]["symbol"] for f in res["reported"]]
        self.assertEqual(len(rep), len(set(rep)))

    def test_restart_persistence_and_immutability(self):
        prov, syms = self.provider()
        now = datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc)
        AG.scan("ticker:" + ",".join(syms), "swing", prov, now=now, cfg={"min_rr": 0.1}, sec={}, demo=True, write_notes=False)
        L1 = Log(LG.DEMO_LOG)
        sid = next(iter(LG.setups(L1)))
        before = json.dumps(L1.get(sid), sort_keys=True)
        L2 = Log(LG.DEMO_LOG)                                                 # a fresh process reads the same records
        rec, added = L2.append("outcome", sid + "~O1", {"status": "EXPIRED"}, "test", ref=sid)
        self.assertTrue(added)
        L3 = Log(LG.DEMO_LOG)
        self.assertEqual(json.dumps(L3.get(sid), sort_keys=True), before)    # the setup itself never changes
        _, again = L3.append("outcome", sid + "~O1", {"status": "EXPIRED"}, "test", ref=sid)
        self.assertFalse(again)                                              # idempotent
        self.assertTrue(L3.verify()[0])


class NeverTrades(unittest.TestCase):
    def test_no_order_code(self):
        code = "\n".join(p.read_text() for p in (ROOT / "bot" / "opportunity").glob("*.py"))
        for w in ('"POST"', "/v2/orders", "submit_order", "live_trading_confirmed", "halt.json", "off_switch", "strategy_config.activate",
                  "strategy_config.set", "anthropic", "openai"):
            self.assertNotIn(w, code, w)

    def test_alpaca_daily_completed_sessions_and_timestamps(self):
        calls = []

        def fake(method, path, body):
            calls.append(path)
            return {"bars": {"NVDA": [{"t": "2026-12-03T05:00:00Z", "o": 1, "h": 2, "l": 0.5, "c": 1.5, "v": 10},
                                      {"t": "2026-12-04T05:00:00Z", "o": 1.5, "h": 2, "l": 1, "c": 1.8, "v": 10}]}}
        from bot.daytrade_live import Alpaca
        prov = AlpacaData(api=Alpaca(http=fake))
        mid = prov.daily_bars(["NVDA"], "2026-11-01", datetime(2026, 12, 4, 18, 0, tzinfo=timezone.utc))      # 13:00 New York
        self.assertEqual([b["d"] for b in mid["NVDA"]], ["2026-12-03"])                                     # today's bar is not complete
        after = prov.daily_bars(["NVDA"], "2026-11-01", datetime(2026, 12, 4, 22, 0, tzinfo=timezone.utc))    # 17:00 New York
        self.assertEqual([b["d"] for b in after["NVDA"]], ["2026-12-03", "2026-12-04"])
        self.assertIn("feed=sip", calls[0])
        self.assertIn("adjustment=all", calls[0])


if __name__ == "__main__":
    unittest.main()


class Scheduling(unittest.TestCase):
    def test_slots_follow_new_york_time_and_the_calendar(self):
        import io
        from contextlib import redirect_stdout
        from bot.opportunity import __main__ as CLI
        calls = []
        real = CLI.main
        CLI.main = lambda args: calls.append(args) or 0
        try:
            for when, expect in ((datetime(2026, 12, 5, 13, 45, tzinfo=timezone.utc), None),            # Saturday
                                 (datetime(2026, 12, 7, 12, 45, tzinfo=timezone.utc), None),            # 07:45 New York (summer line in winter)
                                 (datetime(2026, 12, 7, 13, 45, tzinfo=timezone.utc), "swing"),         # 08:45 New York
                                 (datetime(2026, 12, 7, 15, 15, tzinfo=timezone.utc), "day"),           # 10:15 New York
                                 (datetime(2026, 12, 7, 21, 45, tzinfo=timezone.utc), "evaluate"),      # 16:45 New York
                                 (datetime(2026, 12, 25, 13, 45, tzinfo=timezone.utc), None)):          # Christmas
                calls.clear()
                with redirect_stdout(io.StringIO()):
                    CLI.cmd_scheduled(None, now=when)
                flat = " ".join(" ".join(c) for c in calls)
                if expect is None:
                    self.assertEqual(calls, [], when)
                else:
                    self.assertIn(expect, flat, when)
        finally:
            CLI.main = real

    def test_run_refuses_anything_but_agent_commands(self):
        import io
        from contextlib import redirect_stdout
        from bot.opportunity import __main__ as CLI
        with redirect_stdout(io.StringIO()):
            self.assertEqual(CLI.main(["run", "rm -rf /"]), 2)
            self.assertEqual(CLI.main(["run", "demo; curl x"]), 2)


class History(TempState):
    def test_protocol_first_and_replay_on_synthetic(self):
        from bot.opportunity import history as H
        L = Log(LG.DEMO_LOG)
        rec, added = H.register(L)
        self.assertTrue(added)
        d = SY.daily([f"H{i}" for i in range(6)], end="2026-11-27", n=500, seed=9)
        c, _, _ = trend_series()
        d["TRND"] = bars_from(c)
        rows = H.replay(d, base_cfg(min_rr=0.5), start="2025-01-01", log=lambda *a: None)
        summ = H.summarize(rows)
        self.assertEqual(set(summ), {"trend_pullback", "compression_breakout", "oversold_uptrend"})
        for s in summ.values():
            self.assertFalse(s["supported"])          # a few synthetic signals can never clear 200 trades
        self.assertLess(L.get(H.PROTOCOL_ID)["seq"], 2)


# ------------------------------------------------------------------------------------------------ isolation (INC-71-001)
# No test in this module may write inside the repository: tests/_isolation.py raises at the attempt.
import sys as _sys  # noqa: E402
from pathlib import Path as _P  # noqa: E402
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import _isolation  # noqa: E402
setUpModule, tearDownModule = _isolation.module_guard(__name__)
