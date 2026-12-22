"""Self-tests: python3 run.py test   (or python3 -m unittest discover tests)"""
from __future__ import annotations

import json
import math
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from bot import backtest as bt          # noqa: E402
from bot import config, data, risk     # noqa: E402
from bot import strategies as st        # noqa: E402
from bot.broker import PaperBroker      # noqa: E402

SERIES = data.build_series()


def truncated(s: data.Series, end: str) -> data.Series:
    k = max(i for i, d in enumerate(s.dates) if d <= end) + 1
    return data.Series(s.dates[:k], {a: v[:k] for a, v in s.levels.items()},
                       {a: min(i, k) for a, i in s.first_valid.items()})


class NoLookAhead(unittest.TestCase):
    def test_signal_identical_with_future_removed(self):
        """The target on a past month-end must not change when every later bar is deleted."""
        for cut in ("2001-06-29", "2008-09-30", "2020-03-31", "2022-06-30"):
            short = truncated(SERIES, cut)
            for strat in (st.Core(), st.GEM(), st.Trend(), st.SpyTrend()):
                full_me = st.MonthEnds(SERIES)
                short_me = st.MonthEnds(short, today="2099-01-01")
                i = SERIES.idx[cut]
                a = strat.target(SERIES, full_me, i)
                b = strat.target(short, short_me, i)
                self.assertEqual(a.keys() if a else None, b.keys() if b else None, (cut, strat.name))
                for k in (a or {}):
                    self.assertAlmostEqual(a[k], b[k], places=12, msg=(cut, strat.name, k))

    def test_trades_happen_after_signal_day(self):
        r = bt.run(SERIES, st.Core(), start="2005-01-01", end="2007-01-01")
        me = set(SERIES.dates[i] for i in st.month_end_indices(SERIES))
        for d, _ in r.weights_log:
            self.assertNotIn(d, me, "a trade was filled on the signal day itself")


class Costs(unittest.TestCase):
    def test_costs_are_charged(self):
        """The bug in the old engine: 0, 10 and 500 bps gave identical results."""
        a = bt.run(SERIES, st.Core(), start="2005-01-01", cost_bps=0).equity[-1]
        b = bt.run(SERIES, st.Core(), start="2005-01-01", cost_bps=10).equity[-1]
        c = bt.run(SERIES, st.Core(), start="2005-01-01", cost_bps=500).equity[-1]
        self.assertGreater(a, b)
        self.assertGreater(b, c)

    def test_buy_and_hold_pays_almost_nothing(self):
        r = bt.run(SERIES, st.BuyHold({"US": 1.0}, "SPY"), start="2005-01-01")
        self.assertLessEqual(r.costs_paid, 0.0021)  # only the first purchase


class Tax(unittest.TestCase):
    def test_buy_and_hold_defers_tax(self):
        tx = bt.ItalianTax()
        r = bt.run(SERIES, st.BuyHold({"US": 1.0}, "SPY"), start="2005-01-01", tax=tx)
        self.assertAlmostEqual(tx.paid, 0.0, places=6)
        self.assertGreater(r.liquidation_tax, 0)

    def test_etf_losses_do_not_offset_etf_gains(self):
        tx = bt.ItalianTax()
        tx.basis = {"US": 100.0, "INTL": 100.0}
        self.assertEqual(tx.realise("INTL", 100.0, 0.0, 2020), 0.0)      # sell at cost: nothing
        tx.basis["INTL"] = 150.0
        tx.realise("INTL", 100.0, 0.0, 2020)                               # 50 loss banked
        owed = tx.realise("US", 200.0, 0.0, 2020)                          # 100 ETF gain
        self.assertAlmostEqual(owed, 26.0)                                 # loss NOT used
        tx.basis["GOLD"] = 100.0
        owed_gold = tx.realise("GOLD", 160.0, 0.0, 2021)                   # 60 ETC gain, 50 banked
        self.assertAlmostEqual(owed_gold, 0.26 * 10)


class USTaxRules(unittest.TestCase):
    def test_short_vs_long_term(self):
        t = bt.USTax(st_rate=0.30, lt_rate=0.15)
        t.buy("US", 100.0, 1.0, "2020-01-02")
        t.sell("US", 50.0, 1.2, "2020-06-01")       # held 5 months: short-term
        self.assertAlmostEqual(t.year_st, 50.0 - 50.0 / 1.2, places=9)
        self.assertAlmostEqual(t.year_end(), 0.30 * (50.0 - 50.0 / 1.2), places=9)
        t.sell("US", 60.0, 1.2, "2021-06-01")       # held 17 months: long-term
        self.assertEqual(t.year_st, 0.0)
        self.assertAlmostEqual(t.year_end(), 0.15 * (60.0 - 50.0), places=9)

    def test_losses_offset_and_carry_forward(self):
        t = bt.USTax(0.30, 0.15)
        t.buy("US", 100.0, 1.0, "2020-01-02")
        t.sell("US", 80.0, 0.8, "2020-03-01")       # -20 short-term loss
        self.assertEqual(t.year_end(), 0.0)
        self.assertAlmostEqual(t.carry, 20.0)
        t.buy("BONDS", 100.0, 1.0, "2021-01-04")
        t.sell("BONDS", 130.0, 1.3, "2021-03-01")   # +30 short-term gain, 20 offset by carry
        self.assertAlmostEqual(t.year_end(), 0.30 * 10.0)

    def test_buy_and_hold_pays_only_dividend_tax(self):
        tx = bt.USTax()
        r = bt.run(SERIES, st.BuyHold({"US": 1.0}, "SPY"), start="2010-01-01", end="2015-01-01", tax=tx)
        self.assertGreater(r.tax_paid, 0)                            # dividends taxed yearly
        self.assertLess(r.tax_paid, 0.01 * len(r.equity) / 252 * 3)  # but small (< ~1%/yr)
        self.assertGreater(r.liquidation_tax, 0)                     # the big bill comes at the end


class AlpacaSafety(unittest.TestCase):
    def _broker(self, positions, cash=1000.0):
        from bot.broker import AlpacaBroker
        sent = []

        def http(method, path, body=None):
            if path == "/v2/positions":
                return [{"symbol": k, "qty": str(q), "market_value": str(v)} for k, (q, v) in positions.items()]
            if path == "/v2/account":
                return {"cash": str(cash)}
            if path == "/v2/clock":
                return {"is_open": True}
            if method == "POST":
                sent.append(body)
                return {"id": f"o{len(sent)}"}
            return {"status": "filled", "filled_qty": "1", "filled_avg_price": "100"}
        cfg = dict(config.DEFAULTS, mode="alpaca-paper")
        return AlpacaBroker(cfg, config.US_INSTRUMENTS, http=http), sent

    def test_never_sells_more_than_held(self):
        b, sent = self._broker({"VOO": (2.0, 1000.0)})
        b.execute([{"asset": "US", "side": "SELL", "value": 5000.0}], "2026-12-01")
        self.assertEqual(float(sent[0]["qty"]), 2.0)                  # capped at holding: no short
        b, sent = self._broker({})
        b.execute([{"asset": "LONGBONDS", "side": "SELL", "value": 100.0}], "2026-12-01")
        self.assertEqual(sent, [])                                   # nothing held -> nothing sent

    def test_values_map_symbols(self):
        b, _ = self._broker({"VOO": (2.0, 1000.0), "SGOV": (5.0, 500.0), "AAPL": (1, 200.0)}, cash=300.0)
        v = b.values()
        self.assertEqual(v["US"], 1000.0)
        self.assertEqual(v["CASH"], 800.0)                           # SGOV + plain cash
        self.assertNotIn("AAPL", v)

    def test_live_requires_confirmation(self):
        from bot.broker import AlpacaBroker
        cfg = dict(config.DEFAULTS, mode="alpaca-live", live_trading_confirmed=False)
        with self.assertRaises(RuntimeError):
            AlpacaBroker(cfg, config.US_INSTRUMENTS, http=lambda *a, **k: {})


class RiskRules(unittest.TestCase):
    def test_vol_cap_matches_risk_note(self):
        self.assertAlmostEqual(config.vol_cap(0.08), 0.08 / 2.326 * math.sqrt(12))
        self.assertAlmostEqual(round(config.vol_cap(0.08), 3), 0.119)

    def test_clamp_no_leverage_and_cap(self):
        w, notes = risk.clamp_weights({"US": 0.9, "BONDS": 0.5}, 0.6)
        self.assertLessEqual(sum(w.values()), 1.0 + 1e-9)
        self.assertLessEqual(w["US"], 0.6 + 1e-9)
        self.assertTrue(notes)

    def test_core_never_levered_and_capped(self):
        me = st.MonthEnds(SERIES)
        c = st.Core()
        for i in me.me[150:]:
            t = c.target(SERIES, me, i)
            if t:
                self.assertLessEqual(sum(t.values()), 1.0 + 1e-9)
                self.assertTrue(all(x <= 0.6 + 1e-9 for a, x in t.items() if a != "CASH"))

    def test_pre_trade_blocks(self):
        vals = {"US": 5000.0, "CASH": 5000.0}
        self.assertTrue(risk.pre_trade_checks([{"asset": "BTC", "side": "BUY", "value": 100}], vals, 10000, ["US", "CASH"]))
        self.assertTrue(risk.pre_trade_checks([{"asset": "US", "side": "SELL", "value": 9000}], vals, 10000, ["US", "CASH"]))
        self.assertTrue(risk.pre_trade_checks([{"asset": "US", "side": "BUY", "value": 9000}], vals, 10000, ["US", "CASH"]))
        self.assertFalse(risk.pre_trade_checks([{"asset": "US", "side": "BUY", "value": 4000}], vals, 10000, ["US", "CASH"]))

    def test_sells_before_buys(self):
        _, orders, _ = risk.plan_orders({"US": 6000, "CASH": 4000}, {"BONDS": 0.6, "CASH": 0.4}, 10000, 0.0, 50)
        sides = [o["side"] for o in orders]
        self.assertEqual(sides, sorted(sides, key=lambda x: 0 if x == "SELL" else 1))

    def test_drawdown_halt(self):
        _, dd, halt = risk.drawdown_status([("a", 100), ("b", 120), ("c", 85)], 0.25)
        self.assertAlmostEqual(dd, 85 / 120 - 1)
        self.assertTrue(halt)


class PaperAccount(unittest.TestCase):
    def test_round_trip_costs(self):
        tmp = Path(tempfile.mkdtemp()) / "acct.json"
        b = PaperBroker(10000, 10, tmp)
        prices = {"US": 100.0, "CASH": 1.0}
        b.execute([{"asset": "US", "side": "BUY", "value": 5000}], prices, "2026-01-01")
        self.assertAlmostEqual(b.equity(prices), 10000 - 5.0, places=6)
        b.execute([{"asset": "US", "side": "SELL", "value": 99999}], prices, "2026-01-02")
        self.assertNotIn("US", b.acct["units"])                      # cannot sell more than held
        self.assertLess(b.equity(prices), 10000)
        shutil.rmtree(tmp.parent)


class DataQuality(unittest.TestCase):
    def test_splices_have_no_jumps(self):
        for a in SERIES.assets:
            lv = SERIES.levels[a]
            for i in range(SERIES.first_valid[a] + 1, len(lv)):
                if lv[i] and lv[i - 1]:
                    self.assertLess(abs(lv[i] / lv[i - 1] - 1), 0.25, (a, SERIES.dates[i]))

    def test_known_2008_returns(self):
        y0, y1 = SERIES.idx["2007-12-31"], SERIES.idx["2008-12-31"]
        us = SERIES.levels["US"][y1] / SERIES.levels["US"][y0] - 1
        self.assertAlmostEqual(us, -0.368, delta=0.01)     # SPY total return 2008


class Config(unittest.TestCase):
    def test_frontmatter(self):
        tmp = Path(tempfile.mkdtemp()) / "n.md"
        tmp.write_text("---\nmode: paper   # comment\nworst_month_loss: 0.06\nlive_trading_confirmed: false\n---\n# x\n")
        c = config.load(tmp)
        self.assertEqual(c["worst_month_loss"], 0.06)
        self.assertIs(c["live_trading_confirmed"], False)
        self.assertAlmostEqual(c["vol_cap"], 0.06 / 2.326 * math.sqrt(12))
        shutil.rmtree(tmp.parent)


class LiveAndDayTrade(unittest.TestCase):
    """Real-account note and intraday simulator logic (fake broker responses)."""

    def _bars(self, path):
        from datetime import datetime, timedelta, timezone
        out, t0 = [], datetime(2026, 11, 10, 14, 30, tzinfo=timezone.utc)   # 09:30 New York
        for i, (o, h, l, c) in enumerate(path):
            out.append({"t": (t0 + timedelta(minutes=5 * i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "o": o, "h": h, "l": l, "c": c, "v": 1000})
        return out

    def test_orb_long_hits_target(self):
        from bot import daytrade as dt
        path = [(100, 101, 99, 100)] * 3                      # range 99-101
        path += [(100.5, 101.5, 100.4, 101.2)]                # 09:45 closes above 101 -> signal
        path += [(101.3, 101.6, 101.1, 101.5)]                # entry at 101.3 open
        path += [(101.5, 104.5, 101.4, 104.2)]                # target 101.31+3 = 104.31 hit
        path += [(104, 104.1, 103.9, 104)] * 70
        days = dt.session_bars(self._bars(path))
        bars = list(days.values())[0]
        tr = dt.simulate_day("SPY", bars, 25000, 1.0)
        self.assertEqual(tr["side"], "LONG")
        self.assertEqual(tr["reason"], "Target")
        self.assertAlmostEqual(tr["entry"], 101.3 * 1.0001, places=3)
        self.assertGreater(tr["pnl"], 0)
        self.assertLessEqual(tr["shares"] * tr["entry"], 25000 * 0.2 + 1e-6)   # 20% position cap

    def test_orb_same_bar_assumes_stop(self):
        from bot import daytrade as dt
        path = [(100, 101, 99, 100)] * 3 + [(100.5, 101.5, 100.4, 101.2), (101.3, 105, 98.5, 100)]
        path += [(100, 100.1, 99.9, 100)] * 70
        bars = list(dt.session_bars(self._bars(path)).values())[0]
        tr = dt.simulate_day("SPY", bars, 25000, 1.0)
        self.assertEqual(tr["reason"], "Stop")
        self.assertLess(tr["pnl"], 0)

    def test_orb_no_breakout_no_trade(self):
        from bot import daytrade as dt
        path = [(100, 101, 99, 100)] * 78
        bars = list(dt.session_bars(self._bars(path)).values())[0]
        self.assertIsNone(dt.simulate_day("SPY", bars, 25000, 1.0))

    def test_realized_pnl_fifo(self):
        from bot import live
        orders = [{"symbol": "VOO", "side": "buy", "filled_qty": "10", "filled_avg_price": "100", "filled_at": "1"},
                  {"symbol": "VOO", "side": "buy", "filled_qty": "10", "filled_avg_price": "110", "filled_at": "2"},
                  {"symbol": "VOO", "side": "sell", "filled_qty": "15", "filled_avg_price": "120", "filled_at": "3"}]
        self.assertAlmostEqual(live.realized_pnl(orders)["VOO"], 10 * 20 + 5 * 10)


class LiveDayTrader(unittest.TestCase):
    def _bars(self, path):
        hms = [f"{9 + (30 + 5 * i) // 60:02d}:{(30 + 5 * i) % 60:02d}" for i in range(len(path))]
        return [{"hm": h, "o": o, "h": hi, "l": lo, "c": c} for h, (o, hi, lo, c) in zip(hms, path)]

    def test_plan_long_on_fresh_breakout(self):
        from bot.daytrade_live import plan
        p = plan(self._bars([(100, 101, 99, 100)] * 3 + [(100.5, 101.6, 100.4, 101.4)]), 25000)
        self.assertEqual(p["side"], "buy"); self.assertEqual(p["stop"], 99.0)
        self.assertAlmostEqual(p["target"], round(101.4 + 3.0 * 2, 2))
        self.assertLessEqual(p["qty"] * 101.4, 25000 * 2.0 + 1)

    def test_plan_skips_old_breakout(self):
        from bot.daytrade_live import plan
        p = plan(self._bars([(100, 101, 99, 100)] * 3 + [(100.5, 101.6, 100.4, 101.4), (101.4, 101.5, 101.0, 101.2)]), 25000)
        self.assertIn("skip", p)

    def test_plan_none_inside_range(self):
        from bot.daytrade_live import plan
        self.assertIsNone(plan(self._bars([(100, 101, 99, 100)] * 5), 25000))

    def test_refuses_long_term_account(self):
        from bot import daytrade_live as dl
        def fake(method, path, body=None):
            if path == "/v2/clock": return {"is_open": True, "next_open": "2099-01-01T14:30:00Z"}
            if path == "/v2/account": return {"equity": "99000", "last_equity": "99000"}
            if path == "/v2/positions": return [{"symbol": "VOO"}]
            return {}
        if True:
            with self.assertRaises(RuntimeError):
                dl.run("15:57", gate=False, log=lambda *a: None, api=dl.Alpaca(http=fake))


class MorningTriggers(unittest.TestCase):
    """Several scheduled start times per morning: only the first to arrive may run the session."""

    def test_second_trigger_same_day_exits(self):
        import tempfile
        from bot import daytrade_live as dl
        calls = []
        def fake(method, path, body=None):
            calls.append(path)
            if path == "/v2/clock": return {"is_open": False, "next_open": dl.et_now().strftime("%Y-%m-%dT23:59:00-05:00")}
            raise RuntimeError("stop here")          # past the guard: the session would start
        with tempfile.TemporaryDirectory() as d:
            old = dl.STATE
            dl.STATE = Path(d) / "daytrade_live.json"
            try:
                hour = dl.et_now().hour
                with self.assertRaises(RuntimeError):     # first trigger passes the guard and marks the day
                    dl.run("10:45", gate=(hour,), log=lambda *a: None, api=dl.Alpaca(http=fake))
                self.assertEqual(json.loads(dl.STATE.read_text())["last_morning"], dl.et_now().date().isoformat())
                n = len(calls)
                self.assertFalse(dl.run("10:45", gate=(hour,), log=lambda *a: None, api=dl.Alpaca(http=fake)))
                self.assertEqual(calls[n:], ["/v2/clock"])   # only the clock was read: nothing else touched
            finally:
                dl.STATE = old

    def test_close_already_flattened_today_exits(self):
        import tempfile
        from bot import daytrade_live as dl
        calls = []
        def fake(method, path, body=None):
            calls.append(path)
            if path == "/v2/clock": return {"is_open": True, "next_open": "2099-01-01T14:30:00Z"}
            raise RuntimeError("should not get here")
        with tempfile.TemporaryDirectory() as d:
            old = dl.STATE
            dl.STATE = Path(d) / "daytrade_live.json"
            dl.STATE.write_text(json.dumps({"trades": [], "days": [], "last_close": dl.et_now().date().isoformat()}))
            try:
                self.assertFalse(dl.run("15:57", "15:55", gate=(dl.et_now().hour,), log=lambda *a: None, api=dl.Alpaca(http=fake)))
                self.assertEqual(calls, ["/v2/clock"])
            finally:
                dl.STATE = old

    def test_close_job_opens_nothing_before_1420(self):
        from datetime import date as D
        from bot import daytrade_live as dl
        d = D(2026, 12, 3)
        self.assertFalse(dl.entries_open(dl.at(d, "12:30"), d, "14:20"))
        self.assertTrue(dl.entries_open(dl.at(d, "14:20"), d, "14:20"))
        self.assertTrue(dl.entries_open(dl.at(d, "10:00"), d))           # morning job: no floor
        self.assertFalse(dl.entries_open(dl.at(d, "15:00"), d))          # nobody enters from 15:00

    def test_wrong_hour_exits_before_any_call(self):
        from bot import daytrade_live as dl
        calls = []
        def fake(method, path, body=None):
            calls.append(path); return {}
        other = (dl.et_now().hour + 12) % 24
        self.assertFalse(dl.run("10:45", gate=(other,), log=lambda *a: None, api=dl.Alpaca(http=fake)))
        self.assertEqual(calls, [])


class OffSwitchAndFreshData(unittest.TestCase):
    """The owner's off switch, the fresh-data rule and the blocked-order alert (video checklist, 3 Dec 2026)."""

    def test_switch_round_trip_and_fail_safe(self):
        import tempfile
        from bot import offswitch as OFF
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "off.json"
            self.assertIsNone(OFF.status(f))
            OFF.set_off("testing", path=f)
            self.assertEqual(OFF.status(f)["reason"], "testing")
            OFF.set_on(path=f)
            self.assertIsNone(OFF.status(f))
            self.assertTrue(f.exists())                       # ON is written, not deleted: save.sh only commits files that exist
            f.write_text("{broken")
            self.assertTrue(OFF.status(f)["off"])            # unreadable file = OFF, never silently ON

    def test_off_switch_stops_the_morning_session_before_any_order(self):
        import tempfile
        from bot import daytrade_live as dl, offswitch as OFF
        calls = []
        def fake(method, path, body=None):
            calls.append((method, path))
            if path == "/v2/clock": return {"is_open": True, "next_open": "2099-01-01T14:30:00Z"}
            if path == "/v2/account": return {"equity": "100000", "last_equity": "100000"}
            if path == "/v2/positions": return []
            return []
        with tempfile.TemporaryDirectory() as d:
            old_off, old_state = OFF.FILE, dl.STATE
            OFF.FILE = Path(d) / "off.json"; dl.STATE = Path(d) / "dt.json"
            try:
                OFF.set_off("owner is changing the rules")
                self.assertFalse(dl.run("10:45", log=lambda *a: None, api=dl.Alpaca(http=fake), skills=False))
                self.assertFalse(any(m == "POST" for m, _ in calls))
            finally:
                OFF.FILE, dl.STATE = old_off, old_state

    def test_run_py_off_and_on_commands(self):
        import argparse, contextlib, io, tempfile
        import run as R
        from bot import offswitch as OFF
        with tempfile.TemporaryDirectory() as d:
            old = OFF.FILE
            OFF.FILE = Path(d) / "off.json"
            try:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(R.cmd_off(argparse.Namespace(reason="checking the rules", by="owner")), 0)
                    self.assertEqual(OFF.status()["reason"], "checking the rules")
                    self.assertEqual(R.cmd_on(argparse.Namespace()), 0)
                self.assertIsNone(OFF.status()); self.assertIn("it was off since", out.getvalue())
            finally:
                OFF.FILE = old

    def test_fresh_data_rule(self):
        from datetime import date as D
        from bot import daytrade_live as dl
        d = D(2026, 12, 3)
        self.assertTrue(dl.fresh("10:00", d, now=dl.at(d, "10:06"))[0])           # bar closed 10:05, 1 minute old
        ok, age = dl.fresh("10:00", d, now=dl.at(d, "10:20"))
        self.assertFalse(ok); self.assertAlmostEqual(age, 15.0)

    def test_alert_file_collects_lines(self):
        import tempfile
        from bot import daytrade_live as dl
        with tempfile.TemporaryDirectory() as d:
            old = dl.ALERT
            dl.ALERT = Path(d) / "a.md"
            try:
                dl.alert("SPY order blocked by the kill switch - test"); dl.alert("QQQ trade skipped: the data was 12 minutes old")
                txt = dl.ALERT.read_text()
                self.assertIn("things to review", txt); self.assertEqual(txt.count("\n- "), 2)
            finally:
                dl.ALERT = old


class BrainWeights(unittest.TestCase):
    """Research desk, 3 Dec 2026: the T-bill fund vanished from the Brain's held weights and GLDM was not mapped."""

    def test_cash_fund_and_gold_fund_are_counted(self):
        from bot import brain
        snap = {"account": {"equity": "100000"},
                "positions": [{"symbol": "SGOV", "market_value": "42000"}, {"symbol": "GLDM", "market_value": "10000"},
                              {"symbol": "VNQ", "market_value": "47000"}]}
        w, eq = brain.account_weights(snap)
        self.assertAlmostEqual(sum(w.values()), 1.0)
        self.assertAlmostEqual(w["CASH"], 0.43)          # SGOV 42% + 1% uninvested
        self.assertAlmostEqual(w["GOLD"], 0.10)

    def test_comparisons_count_uncredited_payouts(self):
        from bot import brain
        led = {"entries": [{"symbol": "PDBC", "ex_date": "2026-12-03", "amount": 5746.87}]}
        curve = [("2026-12-02", 97500.0), ("2026-12-03", 91728.11)]
        adj = brain.adjusted_curve(curve, led)
        self.assertEqual(adj[0], curve[0])
        self.assertAlmostEqual(adj[1][1], 91728.11 + 5746.87)
        self.assertEqual(brain.adjusted_curve(curve, {"entries": []}), curve)


class FundPayouts(unittest.TestCase):
    """Payouts the paper broker never credits are tracked for reporting only (PDBC, 3 Dec 2026)."""

    ORDERS = [{"symbol": "PDBC", "side": "buy", "filled_qty": "100", "filled_at": "2026-11-13T15:00:00Z"},
              {"symbol": "PDBC", "side": "sell", "filled_qty": "30", "filled_at": "2026-12-01T15:00:00Z"},
              {"symbol": "PDBC", "side": "buy", "filled_qty": "10", "filled_at": "2026-12-03T15:00:00Z"},
              {"symbol": "SGOV", "side": "buy", "filled_qty": "50", "filled_at": "2026-12-02T20:30:00Z"}]

    def fake(self, calls):
        def call(method, path, body=None):
            calls.append(path)
            if "capital_gains" in path:
                raise RuntimeError("Alpaca GET /v1/corporate-actions: HTTP 400 unknown type")
            return {"corporate_actions": {"cash_dividends": [
                {"id": "a", "symbol": "PDBC", "ex_date": "2026-12-03", "payable_date": "2026-12-04", "rate": 4.3, "special": False},
                {"id": "b", "symbol": "PDBC", "ex_date": "2026-12-21", "payable_date": "2026-12-28", "rate": 0.5, "special": False},
                {"id": "c", "symbol": "SGOV", "ex_date": "2026-12-01", "payable_date": "2026-12-05", "rate": 0.35, "special": False},
                {"id": "d", "symbol": "VOO", "ex_date": "2026-12-02", "payable_date": "2026-12-06", "rate": 1.8, "special": False}]},
                "next_page_token": None}
        return call

    def test_shares_on_ex_date_come_from_fills_before_it(self):
        from bot import distributions as DI
        self.assertEqual(DI.shares_on(self.ORDERS, "PDBC", "2026-12-03"), 70.0)     # the 3 Dec buy does not qualify
        self.assertEqual(DI.shares_on(self.ORDERS, "SGOV", "2026-12-01"), 0.0)      # bought after its ex-date

    def test_ledger_is_idempotent_and_reporting_only(self):
        import tempfile
        from bot import distributions as DI
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "dist.json"
            calls = []
            snap = {"orders": self.ORDERS, "positions": [{"symbol": "PDBC"}, {"symbol": "SGOV"}]}
            new = DI.update(self.fake(calls), snap, "2026-12-03", path=f)
            self.assertEqual([(e["symbol"], e["ex_date"], e["amount"]) for e in new], [("PDBC", "2026-12-03", 301.0)])
            self.assertTrue(any("types=cash_dividend&" in c for c in calls))           # fell back after the HTTP 400
            self.assertEqual(DI.update(self.fake([]), snap, "2026-12-03", path=f), [])  # never added twice
            self.assertAlmostEqual(DI.owed("2026-12-02", path=f), 0.0)
            self.assertAlmostEqual(DI.owed("2026-12-03", path=f), 301.0)
            self.assertEqual(DI.adjusted_series([("2026-12-03", 1000.0)], path=f), [("2026-12-03", 1301.0)])
        src = (Path(__file__).resolve().parents[1] / "bot" / "killswitch.py").read_text()
        self.assertNotIn("distributions", src)                                       # never a risk input


class SkillPack(unittest.TestCase):
    """The vendored day-trader-skill pipeline: scanner -> exit -> news -> time machine -> sizing."""

    def _data(self, news):
        import random
        from datetime import date as D, datetime as DT, timedelta as TD, timezone as TZ
        from zoneinfo import ZoneInfo
        ny = ZoneInfo("America/New_York")

        def bars(d, rnd, upto=None):
            out, p = [], 100.0
            for k in range(78):
                if upto is not None and k > upto:
                    break
                t = DT(d.year, d.month, d.day, 9, 30, tzinfo=ny) + TD(minutes=5 * k)
                o = p; c = p * (1.01 if k == upto else 1 + rnd.gauss(0.0002, 0.002))
                out.append({"t": t.astimezone(TZ.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "o": o, "h": max(o, c) * 1.0005,
                            "l": min(o, c) * 0.9995, "c": c, "v": 1000}); p = c
            return out
        rnd = random.Random(1); hist = []; d = D(2026, 9, 20); n = 0
        while n < 40:
            d += TD(days=1)
            if d.weekday() < 5:
                hist += bars(d, rnd); n += 1

        class Api:
            def call(self, m, p, b=None, data=False):
                return {"news": [{"headline": news}]}
        now = DT(2026, 11, 18, 9, 55, 10, tzinfo=ny)
        return Api(), bars(D(2026, 11, 18), rnd, upto=4), hist, D(2026, 11, 18), now

    def test_breakout_passes_pipeline_and_sizes(self):
        from bot import skill_trader as sk
        api, tb, hist, day, now = self._data("Analyst upgrade")
        d = sk.evaluate(api, "XYZ", tb, hist, day, now, 100000)
        self.assertNotIn("skip", d, d)
        self.assertLess(d["stop"], d["price"]); self.assertGreater(d["target"], d["price"])
        self.assertLessEqual(d["qty"] * d["price"], 100000 * sk.RULES["max_position_x"] + 1)
        self.assertLessEqual(d["risk"], sk.RULES["risk_usd"] + 1)
        body = sk.order_body(d, day)
        self.assertEqual(body["side"], "buy"); self.assertEqual(body["order_class"], "bracket")
        self.assertTrue(body["client_order_id"].startswith("dts-20261118-XYZ-L-r"))

    def test_earnings_news_blocks_trade(self):
        from bot import skill_trader as sk
        api, tb, hist, day, now = self._data("XYZ earnings results beat estimates")
        d = sk.evaluate(api, "XYZ", tb, hist, day, now, 100000)
        self.assertIn("news", d["skip"])


class DayRiskBudget(unittest.TestCase):
    """$5,000 of risk a day across both day-trading strategies."""

    class Api:
        def __init__(self, pos, orders):
            self.pos, self.orders = pos, orders

        def call(self, m, p, b=None, data=False):
            return self.pos if p.startswith("/v2/positions") else self.orders

    def test_budget_counts_losses_and_open_stops(self):
        from bot import daytrade_live as dl
        api = self.Api([{"symbol": "SPY", "qty": "100", "current_price": "500"}],
                       [{"symbol": "SPY", "type": "market", "status": "filled",
                         "legs": [{"symbol": "SPY", "type": "stop", "stop_price": "497", "status": "held"},
                                  {"symbol": "SPY", "type": "limit", "limit_price": "505", "status": "new"}]}])
        # down $200 on the day, and the open SPY trade can still lose $300 at its stop -> $4,500 left
        self.assertAlmostEqual(dl.risk_left(api, 100000, 99800), 4500.0)
        short = self.Api([{"symbol": "QQQ", "qty": "-50", "current_price": "400"}],
                         [{"symbol": "QQQ", "type": "stop", "stop_price": "404", "status": "held"}])
        self.assertAlmostEqual(dl.risk_left(short, 100000, 100000), 4800.0)
        self.assertAlmostEqual(dl.risk_left(self.Api([], []), 100000, 95000), 0.0)

    def test_plan_is_shrunk_to_the_budget_left(self):
        from bot import daytrade_live as dl
        self.assertEqual(dl.DAY_RISK_USD, 5000.0)
        bars = [{"hm": f"09:{m:02d}", "o": 100, "h": 101, "l": 99, "c": 100} for m in (30, 35, 40)]
        bars.append({"hm": "09:45", "o": 100, "h": 102, "l": 100, "c": 101.5})
        full = dl.plan(bars, 100000)
        small = dl.plan(bars, 100000, 150)
        if full and "skip" not in full:
            self.assertLessEqual(small["risk"], 150.0 + 1e-6)
            self.assertLess(small["qty"], full["qty"])


class Brain(unittest.TestCase):
    def test_flip_moves(self):
        from bot.brain import flips
        sc = {"US": 0.10, "INTL": 0.08, "GOLD": 0.05, "REIT": 0.04, "CASH": 0.02}
        f = {x["asset"]: x for x in flips(sc)}
        self.assertEqual(f["US"]["status"], "held"); self.assertEqual(f["REIT"]["status"], "out")
        # REIT must beat GOLD's 5%: (1.05/1.04) - 1
        self.assertAlmostEqual(f["REIT"]["move"], 1.05 / 1.04 - 1, places=6)
        # GOLD drops out once it falls below REIT's 4%
        self.assertAlmostEqual(f["GOLD"]["move"], 1.04 / 1.05 - 1, places=6)

class Playbook(unittest.TestCase):
    """PLAYBOOK.md checks: ledger notes, secret scan, link parsing (tools/check_done.py)."""

    def _cd(self):
        import importlib.util, sys
        spec = importlib.util.spec_from_file_location("check_done", "tools/check_done.py"); m = importlib.util.module_from_spec(spec)
        sys.modules["check_done"] = m; spec.loader.exec_module(m)
        return m

    def test_ledger_writes_one_note_per_idea_and_removes_stale_ones(self):
        import tempfile
        from pathlib import Path
        from bot import ledger as L
        p = Path(tempfile.mkdtemp()) / "h.json"
        L.record("Gap fade", "day trader", "dead", "costs beat edge", "n=100, -0.1R", path=p)
        f = p.parent / "Hypotheses" / "H-001.md"
        self.assertTrue(f.exists()); t = f.read_text()
        self.assertIn('categories:\n  - "[[Hypotheses]]"', t); self.assertIn("status: dead", t); self.assertIn("## Related", t)
        own = p.parent / "Hypotheses" / "H-009.md"; own.write_text("a note written by hand")
        d = L.load(p); d["entries"] = []; L.save(d, p); L.export_notes(p)
        self.assertFalse(f.exists()); self.assertTrue(own.exists())          # generated note removed, hand-written kept

    def test_secret_scan_flags_keys_and_private_emails_only(self):
        import tempfile
        from pathlib import Path
        m = self._cd(); f = Path(tempfile.mkdtemp()) / "x.md"
        key, mail = "PK" + "ABCDEFGHIJKLMNOPQR", "someone" + "@" + "gmail.com"      # built at run time so the repo scan stays clean
        f.write_text(f"id {key}\nwrite to {mail}\nbot trading-bot@users.noreply.github.com\n"
                     "token gh" + "p_" + "a" * 36 + "\nsafe: research@tradingbot-research.example\n")
        kinds = sorted(h.split("(")[1].rstrip(")") for h in m.scan_secrets([f]))
        self.assertEqual(kinds, ["Alpaca key id", "GitHub token", "email address"])

    def test_wikilinks_and_desk_sections(self):
        m = self._cd()
        self.assertEqual(m.wikilinks("[[A]] [[B|b]] [[C#h]] ![[D.base]] `x` ```\n[[E]]\n```"), ["A", "B", "C", "D.base"])
        self.assertTrue(any("Lessons for the wiki" in s for s in m.desk_sections("2026-12-10")))
        self.assertFalse(any("Lessons for the wiki" in s for s in m.desk_sections("2026-11-30")))

    def test_repo_passes_its_own_playbook_checks(self):
        m = self._cd(); r = m.Report()
        for fn in (m.check_safety, m.check_ledger, m.check_wiki, m.check_vault_kit):
            fn(r)
        self.assertEqual(r.failed, 0, r.text())

class NextSteps(unittest.TestCase):
    """Combined risk, cost measurement, deflated expectation, heartbeat (2 Dec 2026)."""

    def test_combined_risk(self):
        from bot import combined as C
        lt_us = {"equity": 100000.0, "us_stock_value": 60000.0, "us_stock_share": 0.6}
        lt_none = {"equity": 100000.0, "us_stock_value": 0.0, "us_stock_share": 0.0}
        hist = [("2026-12-01", 200000.0)]
        self.assertEqual(C.check("buy", 100000.0, lt_us, hist)[:2], (True, 0.5))     # same bet: half risk
        self.assertEqual(C.check("sell", 100000.0, lt_us, hist)[:2], (True, 1.0))    # a short hedges it
        self.assertEqual(C.check("buy", 100000.0, lt_none, hist)[:2], (True, 1.0))
        ok, _, why = C.check("sell", 100000.0, C.long_term(Path("/nonexistent/snapshot.json")), hist)
        self.assertFalse(ok)                                                          # no snapshot: the limit is unknown
        self.assertIn("cannot be read", why)
        ok, _, why = C.check("sell", 79000.0, lt_none, hist)                          # 179k vs 200k peak = -10.5%
        self.assertFalse(ok); self.assertIn("combined peak", why)

    def test_costs_from_fills(self):
        import importlib.util, sys
        spec = importlib.util.spec_from_file_location("costs", "tools/costs.py"); m = importlib.util.module_from_spec(spec)
        sys.modules["costs"] = m; spec.loader.exec_module(m)
        # long: stop 99, planned risk $100 on 100 shares -> planned entry 100; filled at 100.02 (2 bp worse)
        e, x, r = m.trade_costs({"side": "LONG", "qty": 100, "risk": 100.0, "stop": 99.0, "entry": 100.02, "how": "stopped out", "exit": 98.99})
        self.assertAlmostEqual(e, 2.0, places=3); self.assertAlmostEqual(x, 1.0, places=3); self.assertAlmostEqual(r, 0.03, places=6)
        e2, _, _ = m.trade_costs({"side": "SHORT", "qty": 10, "risk": 10.0, "stop": 101.0, "entry": 99.99})
        self.assertAlmostEqual(e2, 1.0, places=3)                                    # sold 1 bp below the planned 100

    def test_deflated_expectation_is_below_the_backtest(self):
        import json
        from tools import scoreboard as SB
        orb = json.loads(open("state/orb_research.json").read())
        d = SB.deflate(orb)
        # every scored variant counts (57 on 2 Dec, 54 after the 6 Dec rerun dropped 3 combination rows)
        self.assertEqual(d["variants_tested"], sum(1 for r in orb["rows"] if r.get("all", {}).get("n")))
        self.assertGreaterEqual(d["variants_tested"], 50)
        self.assertLess(d["deflated_avg_r"], d["backtest_avg_r"]); self.assertGreater(d["luck_from_choosing_r"], 0)
        v = SB.day_trader({"trades": [{"date": "2026-12-02", "r": 1.0}] * 5}, d)
        self.assertEqual(v["tone"], "wait")                                          # 5 trades: too early to judge
        bad = SB.day_trader({"trades": [{"date": "2026-12-02", "r": -1.0}] * 40}, d)
        self.assertEqual(bad["tone"], "bad")

    def test_heartbeat_finds_missed_day(self):
        from tools import heartbeat as HB
        res = dict(HB.checks("2026-12-01"))
        self.assertFalse(res["Day trader's close job saved today's report (state/daytrade_live.json)"])
        self.assertEqual(HB.main(["x", "2026-12-05"]), 0)                            # Saturday: nothing expected

    def test_heartbeat_new_york_dates_and_not_itself(self):
        from tools import heartbeat as HB
        runs = [{"name": "Heartbeat", "conclusion": "failure", "createdAt": "2026-12-04T01:24:08Z"},       # itself: ignored
                {"name": "Checks", "conclusion": "failure", "createdAt": "2026-12-04T02:00:00Z"},          # 3 Dec in New York
                {"name": "Day trader", "conclusion": "failure", "createdAt": "2026-12-04T15:00:00Z"},
                {"name": "Day trader", "conclusion": "success", "createdAt": "2026-12-04T16:00:00Z"},     # recovered
                {"name": "Research desk", "conclusion": "failure", "createdAt": "2026-12-05T00:30:00Z"},  # 4 Dec 19:30 New York
                {"name": "News", "conclusion": None, "createdAt": "2026-12-04T20:00:00Z"}]               # still running
        self.assertEqual(HB.failed_runs(runs, "2026-12-04"), (["Research desk"], ["Day trader"]))
        self.assertEqual(HB.failed_runs(runs, "2026-12-03"), (["Checks"], []))


if __name__ == "__main__":
    unittest.main()


class CarriedTrades(unittest.TestCase):
    def test_overnight_trade_gets_exit_from_later_fill(self):
        from datetime import date
        from bot import daytrade_live as dl
        st = {"trades": [{"date": "2026-11-23", "symbol": "SPY", "side": "LONG", "qty": 39.0, "entry": 726.68, "entry_time": "15:25",
                          "exit": None, "exit_time": None, "pnl": 0.0, "r": 0.0, "risk": 494.0, "strategy": "ORB"}]}
        class Api:
            def call(self, m, p, b=None):
                return [{"symbol": "SPY", "side": "buy", "qty": "39", "price": "726.68", "transaction_time": "2026-11-23T15:25:01Z"},
                        {"symbol": "QQQ", "side": "sell", "qty": "35", "price": "650", "transaction_time": "2026-11-24T14:31:00Z"},
                        {"symbol": "SPY", "side": "sell", "qty": "39", "price": "720.00", "transaction_time": "2026-11-24T14:31:02Z"}]
        dl.close_old_trades(Api(), st, date(2026, 11, 24), log=lambda *a: None)
        t = st["trades"][0]
        self.assertEqual(t["exit"], 720.0); self.assertEqual(t["exit_date"], "2026-11-24")
        self.assertAlmostEqual(t["pnl"], (720.0 - 726.68) * 39, places=2); self.assertTrue(t["carried"])


class FlattenChecks(unittest.TestCase):
    def _api(self, stuck_rounds):
        state = {"pos": [{"symbol": "SPY", "qty": "84"}], "n": 0}
        class Api:
            def call(self, m, p, b=None):
                if m == "GET" and p.startswith("/v2/orders"):
                    return []
                if m == "GET" and p == "/v2/positions":
                    return list(state["pos"])
                if m == "DELETE" and p.startswith("/v2/positions"):
                    state["n"] += 1
                    if state["n"] > stuck_rounds:
                        state["pos"] = []
                return {}
        return Api()

    def test_retries_until_flat(self):
        from bot import daytrade_live as dl
        logs = []
        self.assertTrue(dl.flatten(self._api(1), logs.append, wait=0))
        self.assertTrue(any("still open" in l for l in logs))

    def test_reports_when_not_flat(self):
        import tempfile
        from bot import daytrade_live as dl
        logs = []
        with tempfile.TemporaryDirectory() as d:
            old = dl.ALERT
            dl.ALERT = Path(d) / "alert.md"
            try:
                self.assertFalse(dl.flatten(self._api(99), logs.append, tries=3, wait=0))
                self.assertIn("NOT FLAT", dl.ALERT.read_text())           # the owner gets an Issue, not just a red run
            finally:
                dl.ALERT = old
        self.assertTrue(any("NOT FLAT" in l for l in logs))

    def test_cancels_bracket_legs_that_hold_the_shares_and_lets_the_close_fill(self):
        """3 Dec 2026: QQQ's bracket legs held all 106 shares at 15:55 and every close was refused."""
        from bot import daytrade_live as dl

        class Api:
            def __init__(self):
                self.legs = [{"id": "tp", "symbol": "QQQ", "type": "limit", "status": "new"},
                             {"id": "sl", "symbol": "QQQ", "type": "stop", "status": "held"}]
                self.pos = [{"symbol": "QQQ", "qty": "106"}]
                self.close, self.fill_rounds, self.calls = None, 2, []

            def call(self, m, p, b=None):
                self.calls.append((m, p))
                if m == "DELETE" and p == "/v2/orders":                  # accepted, but the legs are slow to go
                    return [{"id": o["id"], "status": 200} for o in self.legs]
                if m == "GET" and p == "/v2/orders?status=open":
                    return list(self.legs)
                if m == "GET" and p.startswith("/v2/orders?status=open&symbols="):
                    return list(self.legs) + ([self.close] if self.close else [])
                if m == "DELETE" and p.startswith("/v2/orders/"):
                    oid = p.rsplit("/", 1)[1]
                    self.legs = [o for o in self.legs if o["id"] != oid]
                    if oid == "mc":
                        self.close = None
                    return {}
                if m == "DELETE" and p.startswith("/v2/positions"):
                    if self.legs:
                        raise RuntimeError('HTTP 403 {"held_for_orders":"106","message":"insufficient qty available"}')
                    if self.pos and not self.close:
                        self.close = {"id": "mc", "symbol": "QQQ", "type": "market", "status": "partially_filled"}
                    return {}
                if m == "GET" and p == "/v2/positions":
                    if self.close:
                        self.fill_rounds -= 1
                        if self.fill_rounds <= 0:
                            self.pos, self.close = [], None
                    held = bool(self.legs or self.close)
                    return [dict(x, qty_available="0" if held else x["qty"]) for x in self.pos]
                return {}

        api, logs = Api(), []
        self.assertTrue(dl.flatten(api, logs.append, wait=0))
        deleted = [p for m, p in api.calls if m == "DELETE" and p.startswith("/v2/orders/")]
        self.assertEqual(sorted(deleted), ["/v2/orders/sl", "/v2/orders/tp"])    # legs cancelled one by one
        self.assertNotIn("/v2/orders/mc", deleted)                                # our own close is never cancelled
        self.assertTrue(any("close order filling" in l for l in logs))
        self.assertTrue(any("flat: all orders cancelled" in l for l in logs))


class PairRule(unittest.TestCase):
    def bars(self, closes, hi=101.0, lo=99.0):
        hms = ["09:30", "09:35", "09:40"] + [f"{9 + (45 + 5 * i) // 60:02d}:{(45 + 5 * i) % 60:02d}" for i in range(len(closes))]
        out = [dict(hm=h, o=100, h=hi, l=lo, c=100) for h in hms[:3]]
        out += [dict(hm=h, o=c, h=c + .1, l=c - .1, c=c) for h, c in zip(hms[3:], closes)]
        return out

    def test_waits_for_confirmation_then_trades_with_trend(self):
        from bot import daytrade_live as dl
        spy = self.bars([100.5, 101.5])                  # SPY breaks up at 09:50
        qqq = self.bars([100.5, 100.6])                  # QQQ not yet
        self.assertIn("wait", dl.plan_pair({"SPY": spy, "QQQ": qqq}, "SPY", 100000, 500, {"SPY": 95, "QQQ": 95}))
        spy = self.bars([100.5, 101.5, 101.6]); qqq = self.bars([100.5, 100.6, 101.4])   # QQQ confirms at 09:55
        p = dl.plan_pair({"SPY": spy, "QQQ": qqq}, "SPY", 100000, 500, {"SPY": 95, "QQQ": 95})
        self.assertEqual(p["side"], "buy"); self.assertEqual(p["confirmed"], "09:55"); self.assertEqual(p["stop"], 99.0)
        self.assertLessEqual(p["risk"], 500)

    def test_against_trend_and_opposite_breaks_skip(self):
        from bot import daytrade_live as dl
        spy = self.bars([101.5]); qqq = self.bars([101.4])
        self.assertIn("against the 20-day trend", dl.plan_pair({"SPY": spy, "QQQ": qqq}, "SPY", 100000, 500, {"SPY": 105, "QQQ": 95})["skip"])
        qqq = self.bars([98.5])
        self.assertIn("opposite", dl.plan_pair({"SPY": spy, "QQQ": qqq}, "SPY", 100000, 500, {"SPY": 95, "QQQ": 95})["skip"])
        self.assertIn("not trading blind", dl.plan_pair({"SPY": spy, "QQQ": self.bars([101.4])}, "SPY", 100000, 500, None)["skip"])


class EdgeCheck(unittest.TestCase):
    def test_flags_a_broken_edge(self):
        from bot.brain import edge_check
        res = {"rows": [{"name": "Live rule now, target 3.0x range", "second": {"avg": 0.15}}], "years_confirmed": {}}
        dt = {"trades": [{"date": "2026-12-%02d" % (1 + k % 28), "strategy": "ORB", "exit": 1, "r": -1.0 if k % 3 else 0.5} for k in range(40)]}
        out = edge_check(dt, res)
        self.assertTrue(any(o[0] == "alert" and o[1] == "red" for o in out))

    def test_quiet_when_on_track(self):
        from bot.brain import edge_check
        res = {"rows": [{"name": "Live rule now, target 3.0x range", "second": {"avg": 0.15}}], "years_confirmed": {}}
        dt = {"trades": [{"date": "2026-12-01", "strategy": "ORB", "exit": 1, "r": r} for r in (1.0, -1.0, 2.0, -1.0, 0.2)]}
        self.assertFalse(any(o[0] == "alert" for o in edge_check(dt, res)))


class PerformanceContext(unittest.TestCase):
    def test_tracking_and_context_run_on_real_series(self):
        from bot import brain, data, config, strategies as st
        cfg = config.load(); s = data.build_series()
        strat = st.by_name(cfg["strategy"], cfg["vol_cap"], cfg["max_single_asset"])
        d = s.dates[-25:]
        curve = [(x, 100000 * s.levels["US"][s.idx[x]] / s.levels["US"][s.idx[d[0]]]) for x in d]
        t = brain.tracking_check(s, strat, curve, {"start": d[0]})
        self.assertIsNotNone(t); self.assertAlmostEqual(t["live"], curve[-1][1] / curve[0][1] - 1)
        c = brain.context_check(s, strat, cfg, curve)
        self.assertTrue(c is None or 0 <= c["rank"] <= 1)


class TailRisk(unittest.TestCase):
    def test_var_es_ordering_and_cash(self):
        from bot import brain, data
        s = data.build_series(); i = len(s.dates) - 1
        v = brain.hist_var_es(s, {"US": 1.0}, i, 21)
        self.assertGreater(v["es99"], v["var99"]); self.assertGreater(v["var99"], v["var95"]); self.assertGreater(v["var95"], 0)
        c = brain.hist_var_es(s, {"CASH": 1.0}, i, 21)
        self.assertLess(c["var95"], 0.005)            # cash almost never loses money over a month
        rc = brain.risk_contrib(s, {"US": 0.5, "BONDS": 0.5}, i)
        self.assertAlmostEqual(sum(rc.values()), 1.0, places=6)


class KillSwitch(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        self.p = Path(tempfile.mkdtemp()) / "halt.json"

    def test_allows_normal_order(self):
        from bot import killswitch as K
        self.assertEqual(K.guard(500, 97000, 97500, 100000, self.p), (True, ""))

    def test_drawdown_halts_and_stays_halted(self):
        from bot import killswitch as K
        ok, why = K.guard(500, 91900, 92000, 100000, self.p)
        self.assertFalse(ok); self.assertIn("drawdown", why)
        ok2, why2 = K.guard(10, 99000, 99000, 99000, self.p)       # even a recovered account stays halted
        self.assertFalse(ok2); self.assertIn("HALTED", why2)

    def test_daily_loss_halts(self):
        from bot import killswitch as K
        ok, why = K.guard(500, 97900, 100000, 100000, self.p)
        self.assertFalse(ok); self.assertIn("daily loss", why)

    def test_trade_risk_cap_does_not_halt(self):
        from bot import killswitch as K
        ok, why = K.guard(1500, 100000, 100000, 100000, self.p)
        self.assertFalse(ok); self.assertIsNone(K.halted(self.p))


class Ledger(unittest.TestCase):
    def test_dead_ideas_blocked_and_rewrite_budget(self):
        import tempfile
        from pathlib import Path
        from bot import ledger as L
        p = Path(tempfile.mkdtemp()) / "h.json"
        L.record("Gap fade", "day trader", "dead", "costs beat edge", path=p)
        self.assertFalse(L.check("gap fade", p)[0])
        self.assertTrue(L.check("Overnight drift", p)[0])
        for i in range(L.MAX_REWRITES + 1):
            e = L.record("Vol breakout", "day trader", "testing", f"rewrite {i}", path=p, rewrite=True)
        self.assertEqual(e["status"], "dead"); self.assertFalse(L.check("Vol breakout", p)[0])
        self.assertEqual(e["id"], "H-002")


class TryToKill(unittest.TestCase):
    def test_breaker(self):
        import importlib.util, sys
        spec = importlib.util.spec_from_file_location("orbr", "tools/orb_research.py"); m = importlib.util.module_from_spec(spec)
        sys.modules["orbr"] = m; spec.loader.exec_module(m)
        good = [dict(date=f"20{16 + i // 50}-01-{1 + i % 28:02d}", r=0.3, entry=500.0, risk=2.0) for i in range(300)]
        k = m.try_to_kill(good)
        self.assertTrue(k["passed"]); self.assertLess(k["sealed_2x"]["avg"], k["sealed"]["avg"])
        bad = good[:200] + [dict(t, r=-0.2) for t in good[200:]]
        self.assertFalse(m.try_to_kill(bad)["passed"])


@unittest.skipUnless(__import__("importlib.util").util.find_spec("pandas"), "needs pandas (research environment)")
class H051Shadow(unittest.TestCase):
    """H-051 rule code and its forward shadow log (research only)."""

    def _daily(self):
        import numpy as np
        import pandas as pd
        idx = pd.bdate_range("2020-01-01", "2021-12-31")
        n = len(idx)
        vti = np.linspace(100, 200, n)
        vti[-40:] = vti[-41] * 0.7  # a late crash below the 10-month average
        return pd.DataFrame({"VTI": vti, "IJS": np.linspace(50, 80, n) * (1 + 0.01 * np.sin(np.arange(n))),
                             "BIL": np.linspace(90, 91, n)}, index=idx)

    def test_signal_uses_month_end_and_turns_off(self):
        from tools.h051 import core
        s = core.signal(core.month_ends(self._daily()))
        self.assertTrue(s.iloc[:9].isna().all())
        self.assertTrue(bool(s.loc["2021-06"]))
        self.assertFalse(bool(s.loc["2021-12"]))

    def test_shadow_log_chain_and_late_flag(self):
        import tempfile
        from datetime import datetime, timezone
        from pathlib import Path
        from tools.h051 import shadow
        p = Path(tempfile.mkdtemp()) / "s.jsonl"
        d = self._daily()
        recs = shadow.run(d, datetime(2021, 12, 1, 7, 15, tzinfo=timezone.utc), p)
        self.assertEqual([r["kind"] for r in recs], ["signal"])
        self.assertEqual(recs[0]["applies_to"], "2021-12"); self.assertFalse(recs[0]["late"])
        self.assertEqual(shadow.run(d, datetime(2021, 12, 2, tzinfo=timezone.utc), p), [])  # nothing twice
        recs = shadow.run(d, datetime(2022, 1, 3, 20, tzinfo=timezone.utc), p)
        self.assertEqual([r["kind"] for r in recs], ["resolution", "signal"])
        self.assertTrue(recs[1]["late"]); self.assertEqual(recs[1]["weights"]["plain"], 0.0)
        self.assertTrue(shadow.verify(p)[0])
        lines = p.read_text().splitlines(); lines[0] = lines[0].replace("2021-12", "2021-11")
        p.write_text("\n".join(lines) + "\n")
        self.assertFalse(shadow.verify(p)[0])
