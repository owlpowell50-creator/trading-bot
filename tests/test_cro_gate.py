"""Tests for the Financial Brain 46.0 risk officer as the bots call it (bot/cro_gate.py; owner's approval 5 Dec 2026).

SYNTHETIC TEST DATA ONLY: invented bars, prices and accounts, in temporary folders. Nothing here reads or writes the
real state/halt.json, the owner's off switch or the real CRO kill file, and no request leaves the machine.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
import unittest.mock
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))

from bot import cro_gate as G  # noqa: E402
from bot import daytrade_live as dl  # noqa: E402
from bot import killswitch as KS  # noqa: E402
from bot import offswitch as OFF  # noqa: E402
from bot import strategy_config as SC  # noqa: E402
from tools.fb46 import common as K, cro  # noqa: E402

PAPER_DT = {"paper_only": True, "bots": {"day-trader": {"mode": "paper", "active": ["orb-pair@v1", "skill-pack@v1"], "shadow": []},
                                         "long-term": {"mode": "paper", "active": ["core@v1"], "shadow": []}}}
CASH_LT = {"paper_only": True, "bots": {"day-trader": {"mode": "no-trade", "active": [], "shadow": []},
                                        "long-term": {"mode": "cash", "active": [], "shadow": ["core@v1"]}}}


_GUARD = None


def setUpModule():
    """These tests isolate the FB46 risk officer. The locked risk layer that runs before it (bot/risk_guard.pre_order,
    owner request 14 Dec 2026) needs its own sealed records and approvals, and is tested in tests/test_risk_guard.py,
    including that the bots call it first; here it is set aside so the risk officer's own checks are what is tested."""
    global _GUARD
    from bot import risk_guard
    _GUARD = unittest.mock.patch.object(risk_guard, "pre_order", return_value=(True, ""))
    _GUARD.start()


def tearDownModule():
    _GUARD.stop()


def trip(state_dir: Path):
    cro.trip("SYNTHETIC test stop", "test", Path(state_dir))


class DayTraderSession(unittest.TestCase):
    """The synthetic morning of tests/test_e2e.py, now with the risk officer in front of every order."""

    def session(self, cfg, before=None):
        import test_e2e as E
        from bot import risk_guard                     # set aside here too, for modules that reuse this session
        _g = unittest.mock.patch.object(risk_guard, "pre_order", return_value=(True, ""))
        _g.start()
        self.addCleanup(_g.stop)
        self._d = tempfile.TemporaryDirectory()
        d = Path(self._d.name)
        saved = (dl.STATE, dl.ALERT, OFF.FILE, SC.FILE, KS.HALT_FILE, dl.et_now, dl.time.sleep, KS.peak_equity, E.CR.check, E.CR.status)
        clock, posts = E.FakeClock("09:44"), []
        try:
            dl.STATE, dl.ALERT, OFF.FILE, SC.FILE, KS.HALT_FILE = d / "dt.json", d / "alert.md", d / "off.json", d / "cfg.json", d / "halt.json"
            SC.FILE.write_text(json.dumps(cfg))
            dl.et_now, dl.time.sleep = clock.now, clock.sleep
            KS.peak_equity = lambda cur, state_path=None: cur
            E.CR.check = lambda side, eq, lt=None, hist=None: (True, 1.0, "")
            E.CR.status = lambda eq, lt=None, hist=None: {"combined_equity": eq, "drawdown": 0.0, "lt_us_stock_share": 0.0,
                                                          "same_direction_halving": False}
            if before:
                before(d)
            log = []
            dl.run("10:20", gate=False, poll=60, log=log.append, api=dl.Alpaca(http=E.fake_broker(clock, posts)), skills=False)
            st = json.loads(dl.STATE.read_text()) if dl.STATE.exists() else {}
            return d, posts, st, log
        finally:
            (dl.STATE, dl.ALERT, OFF.FILE, SC.FILE, KS.HALT_FILE, dl.et_now, dl.time.sleep, KS.peak_equity, E.CR.check, E.CR.status) = saved

    def tearDown(self):
        if getattr(self, "_d", None):
            self._d.cleanup()

    def test_every_order_is_reviewed_and_logged(self):
        d, posts, st, log = self.session(PAPER_DT)
        self.assertEqual(sorted(p["symbol"] for p in posts), ["QQQ", "SPY"])
        rows = K.chain_read(d / "fb46" / "gate_day-trader.jsonl")
        self.assertEqual([r["body"]["decision"] for r in rows], ["APPROVE (paper only)"] * 2)
        self.assertEqual(K.chain_verify(d / "fb46" / "gate_day-trader.jsonl"), (True, "intact"))
        second = rows[1]["body"]["checks"]
        exposure = next(c for c in second if c["check"] == "Portfolio exposure acceptable")
        self.assertIn("vs 750", exposure["detail"])            # the half-size twin fits the 1.5R correlated budget

    def test_cro_stop_blocks_new_entries(self):
        d, posts, st, log = self.session(PAPER_DT, before=lambda d: trip(d))
        self.assertEqual(posts, [])
        self.assertEqual(len(st["orb_log"]), 2)                                  # both breakouts were seen, both refused
        self.assertTrue(all(x["decision"] == "blocked" and "risk officer" in x["why"] for x in st["orb_log"]), st.get("orb_log"))
        rows = K.chain_read(d / "fb46" / "gate_day-trader.jsonl")
        self.assertEqual([r["body"]["decision"] for r in rows], ["REJECT", "REJECT"])
        self.assertIn("risk officer", (d / "alert.md").read_text())

    def test_gate_failure_fails_closed(self):
        old = G._cro
        try:
            G._cro = lambda: (_ for _ in ()).throw(ImportError("SYNTHETIC: gate missing"))
            d, posts, st, log = self.session(PAPER_DT)
        finally:
            G._cro = old
        self.assertEqual(posts, [])
        self.assertTrue(any("could not run" in line for line in log))

    def test_no_trade_policy_never_reaches_the_gate(self):
        d, posts, st, log = self.session(CASH_LT)
        self.assertEqual(posts, [])
        self.assertFalse((d / "fb46" / "gate_day-trader.jsonl").exists())


class SkillPack(unittest.TestCase):
    def test_refuses_without_the_risk_officer_and_sends_with_it(self):
        from bot import skill_trader as STR
        with tempfile.TemporaryDirectory() as tmp:
            day = datetime.now(dl.NY).date()
            now_et = dl.at(day, "10:00")
            bar_t = (datetime.now(timezone.utc) - timedelta(minutes=6)).strftime("%Y-%m-%dT%H:%M:%SZ")
            posts = []
            api = dl.Alpaca(http=lambda m, p, b=None: (posts.append(b) or {"id": "synthetic-1"}) if m == "POST" else [])
            saved = (STR.fetch_bars, STR.evaluate, dl.STATE, dl.ALERT)
            try:
                dl.STATE, dl.ALERT = Path(tmp) / "dt.json", Path(tmp) / "alert.md"
                STR.fetch_bars = lambda api, syms, start, end, feed: {s: [{"t": bar_t}] for s in syms}
                STR.evaluate = lambda api, sym, *a, **k: ({"symbol": sym, "time": "09:55", "price": 100.0, "stop": 99.0,
                                                           "target": 102.0, "qty": 100, "risk": 100.0, "verdict": "SYNTHETIC"}
                                                          if sym == "AAPL" else None)
                t = STR.SkillTrader(api, day, log=lambda *a: None, mods=(None, None, None))
                t.ready, t.guard = True, (lambda r: (True, ""))
                t.poll(100000.0, now_et, 1000.0)
                self.assertEqual(posts, [])                                     # no risk officer attached: refused
                self.assertIn("risk officer", t.decisions[0]["skip"])
                t2 = STR.SkillTrader(api, day, log=lambda *a: None, mods=(None, None, None))
                t2.ready, t2.guard, t2.cro = True, (lambda r: (True, "")), (lambda d: (True, "", None))
                t2.poll(100000.0, now_et, 1000.0)
                self.assertEqual([p["symbol"] for p in posts], ["AAPL"])
            finally:
                STR.fetch_bars, STR.evaluate, dl.STATE, dl.ALERT = saved


class LongTerm(unittest.TestCase):
    """AlpacaBroker.execute with run.long_term_gate, on a SYNTHETIC account (fake HTTP, temporary state)."""

    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.d = Path(self._d.name)
        import run as R
        self.R = R
        self.saved = (R.STATE, SC.FILE, OFF.FILE, KS.HALT_FILE, G.data_quality)
        R.STATE, SC.FILE, OFF.FILE, KS.HALT_FILE = self.d, self.d / "cfg.json", self.d / "off.json", self.d / "halt.json"
        G.data_quality = lambda as_of=None: {"series": [{"symbol": "PDBC", "status": "FAIL", "issues": ["SYNTHETIC distribution miss"]}]}

    def tearDown(self):
        (self.R.STATE, SC.FILE, OFF.FILE, KS.HALT_FILE, G.data_quality) = self.saved
        self._d.cleanup()

    def broker(self, positions):
        from bot import config
        from bot.broker import AlpacaBroker
        sent = []

        def http(method, path, body=None):
            if path == "/v2/positions":
                return [{"symbol": k, "qty": str(q), "market_value": str(v)} for k, (q, v) in positions.items()]
            if path == "/v2/account":
                return {"cash": "0"}
            if path == "/v2/clock":
                return {"is_open": True}
            if method == "POST":
                sent.append(body)
                return {"id": f"o{len(sent)}"}
            return {"status": "filled", "filled_qty": "1", "filled_avg_price": "100"}
        return AlpacaBroker(dict(config.DEFAULTS, mode="alpaca-paper"), config.US_INSTRUMENTS, http=http), sent

    def run_orders(self, cfg, orders, values, final, positions):
        SC.FILE.write_text(json.dumps(cfg))
        lt = SC.get("long-term", SC.FILE)
        gate = self.R.long_term_gate({}, lt, lt["mode"] == "cash", values, 100000.0, final, date.today().isoformat(),
                                     date.today().isoformat())
        b, sent = self.broker(positions)
        b.execute(orders, date.today().isoformat(), gate=gate)
        return b, sent

    def test_cash_move_goes_through_a_cro_stop_and_bad_data(self):
        trip(self.d)
        values = {"REIT": 50000.0, "COMMOD": 10000.0, "CASH": 40000.0}
        orders = [{"asset": "REIT", "side": "SELL", "value": 50000.0}, {"asset": "COMMOD", "side": "SELL", "value": 10000.0},
                  {"asset": "CASH", "side": "BUY", "value": 59000.0}]
        b, sent = self.run_orders(CASH_LT, orders, values, {"CASH": 1.0},
                                  {"VNQ": (500.0, 50000.0), "PDBC": (700.0, 10000.0), "SGOV": (400.0, 40000.0)})
        self.assertEqual([(s["symbol"], s["side"]) for s in sent], [("VNQ", "sell"), ("PDBC", "sell"), ("SGOV", "buy")])
        self.assertEqual(b.blocked, [])
        rows = K.chain_read(self.d / "fb46" / "gate_long-term.jsonl")
        self.assertTrue(all(r["body"]["reduces_risk"] for r in rows))

    def test_cash_policy_refuses_a_risk_buy(self):
        b, sent = self.run_orders(CASH_LT, [{"asset": "REIT", "side": "BUY", "value": 5000.0}], {"CASH": 100000.0},
                                  {"CASH": 0.95, "REIT": 0.05}, {"SGOV": (1000.0, 100000.0)})
        self.assertEqual(sent, [])
        self.assertIn("Approved strategy active", b.blocked[0]["why"])

    def test_stop_lets_sells_go_and_blocks_buys(self):
        trip(self.d)
        values = {"US": 60000.0, "REIT": 40000.0}
        orders = [{"asset": "REIT", "side": "SELL", "value": 20000.0}, {"asset": "US", "side": "BUY", "value": 19000.0}]
        b, sent = self.run_orders(PAPER_DT, orders, values, {"US": 0.79, "REIT": 0.20, "CASH": 0.01},
                                  {"VOO": (100.0, 60000.0), "VNQ": (400.0, 40000.0)})
        self.assertEqual([s["symbol"] for s in sent], ["VNQ"])
        self.assertIn("CRO kill switch", b.blocked[0]["why"])

    def test_weight_limit_and_bad_data_block_a_buy(self):
        values = {"US": 70000.0, "CASH": 30000.0}
        b, sent = self.run_orders(PAPER_DT, [{"asset": "US", "side": "BUY", "value": 20000.0}], values,
                                  {"US": 0.9, "CASH": 0.1}, {"VOO": (100.0, 70000.0)})
        self.assertEqual(sent, [])
        self.assertIn("Position size within limits", b.blocked[0]["why"])          # 90% > max_single_asset 80%
        b, sent = self.run_orders(PAPER_DT, [{"asset": "COMMOD", "side": "BUY", "value": 5000.0}], {"CASH": 100000.0},
                                  {"COMMOD": 0.05, "CASH": 0.95}, {})
        self.assertEqual(sent, [])
        self.assertIn("No unresolved data issues", b.blocked[0]["why"])

    def test_broken_gate_still_lets_risk_reducing_orders_go(self):
        old = G._cro
        try:
            G._cro = lambda: (_ for _ in ()).throw(ImportError("SYNTHETIC: gate missing"))
            values = {"REIT": 50000.0, "US": 50000.0}
            orders = [{"asset": "REIT", "side": "SELL", "value": 50000.0}, {"asset": "US", "side": "BUY", "value": 10000.0}]
            b, sent = self.run_orders(PAPER_DT, orders, values, {"US": 0.6, "CASH": 0.4},
                                      {"VNQ": (500.0, 50000.0), "VOO": (80.0, 50000.0)})
        finally:
            G._cro = old
        self.assertEqual([(s["symbol"], s["side"]) for s in sent], [("VNQ", "sell")])
        self.assertIn("could not run", b.blocked[0]["why"])

    def test_without_a_gate_the_old_behaviour_is_unchanged(self):
        b, sent = self.broker({"VOO": (2.0, 1000.0)})
        b.execute([{"asset": "US", "side": "SELL", "value": 5000.0}], "2026-12-01")
        self.assertEqual(float(sent[0]["qty"]), 2.0)


class GateRules(unittest.TestCase):
    def sandbox(self, cfg=PAPER_DT):
        d = Path(tempfile.mkdtemp())
        (d / "state").mkdir()
        (d / "02 - Risk Limits.md").write_text("---\nmode: alpaca-paper\nmax_single_asset: 0.80\ncost_bps: 10\n"
                                               "data_max_age_days: 4\nlive_trading_confirmed: false\n---\n")
        (d / "state" / "strategy_config.json").write_text(json.dumps(cfg))
        return d

    ORDER = {"bot": "day-trader", "symbol": "SPY", "side": "buy", "qty": 40, "price": 700.0, "stop": 690.0,
             "strategy": "orb-pair@v1", "equity": 98000.0, "mode": "paper", "held_qty": 0}      # SYNTHETIC

    def gate(self, d, **kw):
        order = {**self.ORDER, **kw}
        return cro.gate(order, state=d / "state", root=d)["payload"]

    def test_summer_time_is_new_york_time(self):
        d = self.sandbox()
        p = self.gate(d, time="2026-07-07T13:45:00Z", data_as_of="2026-07-07T13:40:00Z")      # 09:45 EDT
        self.assertNotIn("Market open", p["failed"], p["checks"][7])
        p = self.gate(d, time="2026-07-07T19:52:00Z", data_as_of="2026-07-07T19:50:00Z")      # 15:52 EDT
        self.assertIn("Market open", p["failed"])

    def test_broker_clock_wins_and_closing_orders_pass_late(self):
        d = self.sandbox()
        o = {**self.ORDER, "time": "2026-12-08T15:00:00Z", "data_as_of": "2026-12-08T14:58:00Z"}
        self.assertIn("Market open", cro.gate(o, state=d / "state", root=d, clock_open=False)["payload"]["failed"])
        late = {**o, "side": "sell", "held_qty": 40, "time": "2026-12-08T20:53:00Z"}             # 15:53 EST, closing a long
        self.assertNotIn("Market open", cro.gate(late, state=d / "state", root=d, clock_open=True)["payload"]["failed"])

    def test_intraday_data_age_in_minutes(self):
        d = self.sandbox()
        p = self.gate(d, time="2026-12-08T15:00:00Z", data_as_of="2026-12-08T14:30:00Z")      # 30 minutes old
        self.assertIn("Market data valid", p["failed"])

    def test_day_trader_halt_does_not_stop_the_long_term_bot(self):
        d = self.sandbox()
        (d / "state" / "halt.json").write_text(json.dumps({"halted": True, "reason": "SYNTHETIC daily loss"}))
        self.assertTrue(cro.kill_status(d / "state", d, bot="day-trader")["stopped"])
        self.assertFalse(cro.kill_status(d / "state", d, bot="long-term")["stopped"])
        self.assertTrue(cro.kill_status(d / "state", d)["stopped"])                          # the global view still shows it

    def test_accounting_check_covers_only_reconciled_dates(self):
        d = self.sandbox()
        (d / "data").mkdir()
        (d / "data" / "history.csv").write_text("x\n")
        rec = {"broker_round_trip_pnl": -100.0, "round_trips": [{"entry_time": "2026-12-04T15:00:00Z"}]}
        (d / "state" / "daytrade_reconcile.json").write_text(json.dumps(rec))
        trades = [{"date": "2026-12-04", "pnl": -100.0}, {"date": "2026-12-07", "pnl": -400.0}]      # 7 Dec not reconciled yet
        (d / "state" / "daytrade_live.json").write_text(json.dumps({"trades": trades}))
        self.assertEqual(cro.auto_triggers(d / "state", d), [])
        trades[0]["pnl"] = -300.0                                                                 # a real gap inside the window
        (d / "state" / "daytrade_live.json").write_text(json.dumps({"trades": trades}))
        self.assertTrue(any("accounting mismatch" in t for t in cro.auto_triggers(d / "state", d)))


class DailyHealth(unittest.TestCase):
    """tools/fb46/daily.py in a temporary folder: SYNTHETIC records, stubbed component checks, no network."""

    def setUp(self):
        from tools.fb46 import daily as D, health as H
        self.D, self.H = D, H
        self._d = tempfile.TemporaryDirectory()
        self.root = Path(self._d.name)
        self.state = self.root / "state"
        (self.state / "fb46").mkdir(parents=True)
        (self.root / "data").mkdir()
        (self.root / "data" / "history.csv").write_text("x\n")
        (self.state / "strategy_config.json").write_text(json.dumps(PAPER_DT))
        self.saved = (H.components, cro.ROOT, cro.auto_triggers.__defaults__)
        H.components = lambda vault=None, jobs=None, data_report=None: [{"component": "SYNTHETIC", "status": "HEALTHY", "detail": "ok"}]
        self.jobs = {"jobs": [], "actions_minutes_7d": None}
        self.dr = {"reference_market_day": "2026-12-04", "counts": {"OK": 1, "WARN": 0, "FAIL": 0}, "stale_symbols": [], "series": []}

    def tearDown(self):
        self.H.components = self.saved[0]
        self._d.cleanup()

    def run_daily(self):
        r = self.D.run(self.state, trip=True, jobs=self.jobs, data_report=self.dr)
        return r

    def test_quiet_day_needs_no_attention_and_summarises_the_gate(self):
        G.check({"bot": "day-trader", "mode": "paper", "strategy": "orb-pair@v1", "symbol": "SPY", "side": "buy", "qty": 1,
                 "price": 100.0, "stop": 99.0, "equity": 100000.0, "held_qty": 0, "time": "2026-12-08T15:00:00Z",
                 "data_as_of": "2026-12-08T14:55:00Z"}, self.state, {"config": self.state / "strategy_config.json"}, True)
        with unittest.mock.patch.object(cro, "auto_triggers", lambda state=None, root=None, data_ok=None: []):
            r = self.run_daily()
        self.assertFalse(r["attention"])
        self.assertIsNone(r["tripped_now"])
        self.assertEqual(r["gates"]["bots"]["day-trader"]["reviewed"], 1)
        self.assertTrue(all(c["intact"] for c in r["chains"]))
        self.assertIn("Nothing needs attention", self.D.note(r))

    def test_trigger_adds_a_stop_once_and_never_touches_the_other_switches(self):
        (self.state / "halt.json").write_text(json.dumps({"halted": False}))
        (self.state / "off_switch.json").write_text(json.dumps({"off": False}))
        before = {p.name: p.read_text() for p in (self.state / "halt.json", self.state / "off_switch.json", self.state / "strategy_config.json")}
        with unittest.mock.patch.object(cro, "auto_triggers", lambda state=None, root=None, data_ok=None: ["SYNTHETIC trigger"]):
            r = self.run_daily()
            self.assertTrue(r["attention"])
            self.assertTrue(r["tripped_now"]["tripped"])
            self.assertTrue(r["kill"]["stopped"])
            r2 = self.run_daily()                                                  # already tripped: no second trip entry
            self.assertIsNone(r2["tripped_now"])
        self.assertEqual(len(K.chain_read(self.state / "fb46" / "kill_log.jsonl")), 1)
        self.assertEqual(before, {p.name: p.read_text() for p in (self.state / "halt.json", self.state / "off_switch.json", self.state / "strategy_config.json")})
        self.assertIn("Needs attention", self.D.note(r))

    def test_broken_chain_needs_attention(self):
        K.chain_append(self.state / "fb46" / "gate_long-term.jsonl", {"event": "gate", "decision": "REJECT", "symbol": "X", "side": "buy", "failed": []})
        p = self.state / "fb46" / "gate_long-term.jsonl"
        p.write_text(p.read_text().replace("REJECT", "APPROVE (paper only)"))                # an edit after the fact
        with unittest.mock.patch.object(cro, "auto_triggers", lambda state=None, root=None, data_ok=None: []):
            r = self.run_daily()
        self.assertTrue(r["attention"])
        self.assertFalse(next(c for c in r["chains"] if c["file"].endswith("gate_long-term.jsonl"))["intact"])


if __name__ == "__main__":
    unittest.main()
