"""End-to-end tests (Financial Brain 40.0). SYNTHETIC TEST DATA ONLY: invented bars, prices and accounts, clearly
labelled, in temporary folders. They prove the machinery works; they say nothing about any strategy's performance.
Standard library only."""
import json
import math
import tempfile
import unittest
import unittest.mock
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from bot import combined as CR
from bot import daytrade_live as dl
from bot import killswitch as KS
from bot import offswitch as OFF
from bot import shadow as SH
from bot import strategy_config as SC
from bot.learn import core as LC
from bot.learn import evaluate as E
from bot.learn import forecast as F
from bot.learn import ingest as ING

SYNTH_DAY = date(2031, 3, 4)            # a Tuesday in winter time; SYNTHETIC session


def bar(sym_base, hm, o, h, l, c):
    t = dl.at(SYNTH_DAY, hm).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"t": t, "o": o, "h": h, "l": l, "c": c, "v": 1000}


SPY = [("09:30", 500.0, 500.5, 499.6, 500.1), ("09:35", 500.1, 500.4, 499.5, 499.9), ("09:40", 499.9, 500.3, 499.7, 500.0),
       ("09:45", 500.0, 500.4, 499.8, 500.2), ("09:50", 500.2, 501.0, 500.1, 500.8), ("09:55", 500.8, 501.2, 500.6, 501.0),
       ("10:00", 501.0, 501.5, 500.9, 501.3), ("10:05", 501.3, 501.6, 501.1, 501.4), ("10:10", 501.4, 501.7, 501.2, 501.5)]
QQQ = [("09:30", 400.0, 400.4, 399.6, 400.1), ("09:35", 400.1, 400.3, 399.7, 399.9), ("09:40", 399.9, 400.2, 399.8, 400.0),
       ("09:45", 400.0, 400.3, 399.9, 400.1), ("09:50", 400.1, 400.35, 400.0, 400.3), ("09:55", 400.3, 400.8, 400.2, 400.6),
       ("10:00", 400.6, 400.9, 400.5, 400.8), ("10:05", 400.8, 401.0, 400.7, 400.9), ("10:10", 400.9, 401.1, 400.8, 401.0)]


class FakeClock:
    def __init__(self, hm):
        self.t = dl.at(SYNTH_DAY, hm)

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += timedelta(seconds=s)


def fake_broker(clock, posts):
    def http(method, path, body=None):
        if path == "/v2/clock":
            return {"is_open": True, "next_open": f"{SYNTH_DAY}T14:30:00Z", "next_close": f"{SYNTH_DAY}T21:00:00Z"}
        if path == "/v2/account":
            return {"equity": "100000", "last_equity": "100000"}
        if path == "/v2/positions":
            return []
        if path.startswith("/v2/orders") and method == "GET":
            return []
        if path.startswith("/v2/orders") and method == "POST":
            posts.append(body)
            return {"id": f"synthetic-order-{len(posts)}"}
        if path.startswith("/v2/stocks/bars") and "1Day" in path:
            days = [SYNTH_DAY - timedelta(days=k) for k in range(40, 0, -1)]
            mk = lambda px: [{"t": f"{d}T05:00:00Z", "o": px, "h": px, "l": px, "c": px} for d in days]  # noqa: E731
            return {"bars": {"SPY": mk(490.0), "QQQ": mk(390.0)}}
        if path.startswith("/v2/stocks/bars"):
            now = clock.now().astimezone(timezone.utc)
            def done(rows):
                out = [bar(None, *r) for r in rows]
                return [b for b in out if datetime.fromisoformat(b["t"].replace("Z", "+00:00")) + timedelta(minutes=5) <= now]
            return {"bars": {"SPY": done(SPY), "QQQ": done(QQQ)}}
        return {}
    return http


class DayTraderCycle(unittest.TestCase):
    """A full synthetic morning: SPY breaks up at 09:50, QQQ confirms at 09:55; the pair rule fires at 10:00."""

    def run_session(self, cfg, real_guard=False):
        self._d = tempfile.TemporaryDirectory()
        d = Path(self._d.name)
        # the locked risk layer (bot/risk_guard.pre_order) is tested in tests/test_risk_guard.py; this synthetic session
        # tests the day trader's own cycle and the risk officer, so the guard is set aside here
        from bot import risk_guard
        _g = unittest.mock.patch.object(risk_guard, "pre_order", return_value=(True, ""))
        if not real_guard:
            _g.start()
            self.addCleanup(_g.stop)
        saved = (dl.STATE, dl.ALERT, OFF.FILE, SC.FILE, dl.et_now, dl.time.sleep, KS.peak_equity, CR.check, CR.status)
        clock, posts = FakeClock("09:44"), []
        try:
            dl.STATE, dl.ALERT, OFF.FILE, SC.FILE = d / "dt.json", d / "alert.md", d / "off.json", d / "cfg.json"
            SC.FILE.write_text(json.dumps(cfg))
            dl.et_now, dl.time.sleep = clock.now, clock.sleep
            KS.peak_equity = lambda cur, state_path=None: cur
            CR.check = lambda side, eq, lt=None, hist=None: (True, 1.0, "")
            CR.status = lambda eq, lt=None, hist=None: {"combined_equity": eq, "drawdown": 0.0, "lt_us_stock_share": 0.0,
                                                        "same_direction_halving": False}
            log = []
            dl.run("10:20", gate=False, poll=60, log=log.append, api=dl.Alpaca(http=fake_broker(clock, posts)), skills=False)
            st = json.loads(dl.STATE.read_text()) if dl.STATE.exists() else {}
            return posts, st, log
        finally:
            (dl.STATE, dl.ALERT, OFF.FILE, SC.FILE, dl.et_now, dl.time.sleep, KS.peak_equity, CR.check, CR.status) = saved

    def tearDown(self):
        if getattr(self, "_d", None):
            self._d.cleanup()

    def test_paper_mode_sends_two_bracket_orders_to_the_paper_api(self):
        cfg = {"paper_only": True, "bots": {"day-trader": {"mode": "paper", "active": ["orb-pair@v1"], "shadow": []},
                                            "long-term": {"mode": "paper", "active": ["core@v1"], "shadow": []}}}
        posts, st, log = self.run_session(cfg)
        self.assertEqual(sorted(p["symbol"] for p in posts), ["QQQ", "SPY"])
        self.assertTrue(all(p["order_class"] == "bracket" and p["side"] == "buy" for p in posts))
        risks = sorted(float(p["client_order_id"].split("-r")[-1]) for p in posts)
        self.assertLessEqual(risks[1], 500.0)                    # $500 a trade
        self.assertLessEqual(risks[0], 250.0 + 1)                # the second same-direction trade at half risk
        self.assertTrue(dl.PAPER.startswith("https://paper-api.alpaca.markets"))
        self.assertEqual([x["decision"] for x in st["orb_log"]], ["enter", "enter"])

    def test_the_owners_exception_trades_through_the_real_guard_and_only_while_it_stands(self):
        from bot import approval_list as AL
        cfg = {"paper_only": True, "bots": {"day-trader": {"mode": "paper", "active": ["orb-pair@v1"], "shadow": ["skill-pack@v1"]},
                                            "long-term": {"mode": "paper", "active": ["core@v1"], "shadow": []}}}
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(LC, "STATE", Path(d)):
            SC._record("day-trader", cfg["bots"]["day-trader"], {}, "t", "t", None)
            posts, st, _ = self.run_session(cfg, real_guard=True)
            self.assertEqual(sorted(p["symbol"] for p in posts), ["QQQ", "SPY"])
            self.assertTrue(all(p["order_class"] == "bracket" and "stop_loss" in p for p in posts))
            with unittest.mock.patch.object(AL, "OWNER_EXCEPTIONS", []):
                posts, st, _ = self.run_session(cfg, real_guard=True)
            self.assertEqual(posts, [])
            self.assertTrue(all(x["decision"] == "blocked" and "no owner approval" in x["why"] for x in st["orb_log"]))

    def test_no_trade_policy_sends_nothing_and_journals_shadow_decisions(self):
        cfg = {"paper_only": True, "bots": {"day-trader": {"mode": "no-trade", "active": [], "shadow": ["orb-pair@v1"]},
                                            "long-term": {"mode": "cash", "active": [], "shadow": ["core@v1"]}}}
        posts, st, log = self.run_session(cfg)
        self.assertEqual(posts, [])                                                # no order of any kind
        self.assertEqual(sorted(x["decision"] for x in st["orb_log"]), ["shadow-enter", "shadow-enter"])
        self.assertTrue(any("SHADOW" in line for line in log))
        # the learning journal records the shadow decisions, and a replay gives their outcome
        J = LC.Log(Path(self._d.name) / "j.jsonl")
        old = ING.STATE
        try:
            ING.STATE = Path(self._d.name)
            Path(self._d.name, "daytrade_live.json").write_text(json.dumps(st))
            self.assertEqual(ING.ingest_orb_skips(J, log=lambda *a: None), 2)
        finally:
            ING.STATE = old
        dec = [r for r in J.load() if r["data"].get("action") == "shadow-enter"]
        self.assertTrue(all(r["data"]["shadow"] and r["data"]["side"] == "LONG" for r in dec))
        spy = next(r for r in dec if r["data"]["instrument"]["ticker"] == "SPY")
        bars = [{"hm": h, "o": o, "h": hi, "l": lo, "c": c} for h, o, hi, lo, c in SPY] + \
               [{"hm": "15:55", "o": 502.0, "h": 502.1, "l": 501.9, "c": 502.0}]
        hm = datetime.fromisoformat(spy["data"]["decision_ts"].replace("Z", "+00:00")).astimezone(dl.NY).strftime("%H:%M")
        res = F.replay_side(bars, hm, "LONG", spy["data"]["planned"]["stop"], spy["data"]["planned"]["target"])
        self.assertIn(res["outcome"], ("target", "stop", "neither"))

    def test_unreadable_config_fails_safe_to_no_trade(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "cfg.json"
            f.write_text("{broken")
            self.assertEqual(SC.get("day-trader", f)["mode"], "no-trade")
            self.assertEqual(SC.get("long-term", f)["mode"], "cash")


class StrategyConfig(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        d = Path(self._d.name)
        self.f = d / "cfg.json"
        self.saved = LC.STATE, LC.DEMO
        LC.STATE = d                                   # activation records go to a temporary strategies log

    def tearDown(self):
        LC.STATE, LC.DEMO = self.saved
        self._d.cleanup()

    def test_default_is_the_old_configuration(self):
        self.assertEqual(SC.get("day-trader", self.f)["mode"], "paper")
        self.assertIn("orb-pair@v1", SC.get("day-trader", self.f)["active"])

    def test_activation_is_recorded_and_rollback_restores(self):
        with self.assertRaises(ValueError):
            SC.activate("day-trader", "no-trade", why="", approval="", path=self.f)          # reason and approval required
        with self.assertRaises(ValueError):
            SC.activate("day-trader", "alpaca-live", why="x", approval="y", path=self.f)     # no live mode exists here
        new = SC.activate("day-trader", "no-trade", shadow=["orb-pair@v1"], why="test", approval="test", path=self.f)
        self.assertEqual(SC.get("day-trader", self.f)["mode"], "no-trade")
        acts = [r for r in LC.strategies_log().load() if r["kind"] == "activation"]
        self.assertEqual(acts[-1]["data"]["previous"]["mode"], "paper")                      # the previous config is kept
        self.assertEqual(acts[-1]["id"], new["activation_record"])
        # PROJECT REALITY 61.0: going back to paper ORDERS is a promotion and needs the owner's recorded grant
        ap = Path(self._d.name) / "approvals.jsonl"
        from bot.reality import approvals as AP
        # the owner's approval list (bot/approval_list.py) is tested in tests/test_risk_guard.py; here only the grant
        _al = unittest.mock.patch.object(SC, "_require_approval_list", lambda *a, **k: None)
        _al.start()
        self.addCleanup(_al.stop)
        with self.assertRaises(PermissionError):
            SC.rollback("day-trader", "test rollback", path=self.f, approvals_path=ap)
        self.assertEqual(SC.get("day-trader", self.f)["mode"], "no-trade")                  # refused: nothing changed
        rid = AP.pending(ap)[0]["id"]
        AP.grant(rid, "yes, put the ORB pair and the skill pack back on paper (test fixture)", "test", "test", path=ap)
        back = SC.rollback("day-trader", "test rollback", path=self.f, approvals_path=ap)
        self.assertEqual(back["mode"], "paper")
        self.assertEqual(SC.get("day-trader", self.f)["mode"], "paper")                     # restart reads the restored file
        self.assertTrue(LC.strategies_log().verify()[0])

    def test_paper_only_is_enforced(self):
        self.f.write_text(json.dumps({"paper_only": False, "bots": {}}))
        self.assertEqual(SC.get("day-trader", self.f)["mode"], "no-trade")                  # invalid -> fail safe

    def test_long_term_policy(self):
        values = {"US": 30000.0, "BONDS": 20000.0, "CASH": 50000.0}
        tgt, force, cash = SC.long_term_policy({"US": 0.5, "CASH": 0.5}, values, 100000.0, {"mode": "cash"})
        self.assertEqual((tgt, force, cash), ({"CASH": 1.0}, True, True))
        tgt, force, cash = SC.long_term_policy({"US": 0.5, "CASH": 0.5}, values, 100000.0, {"mode": "paper"})
        self.assertEqual((tgt, force, cash), ({"US": 0.5, "CASH": 0.5}, False, False))


class LongTermCycle(unittest.TestCase):
    """SYNTHETIC prices: the cash policy turns the strategy's target into orders that sell everything into the cash
    fund, while the strategy's own target keeps running as a shadow NAV."""

    def test_cash_policy_orders_and_shadow_nav(self):
        from bot import risk
        values = {"US": 40000.0, "REIT": 30000.0, "CASH": 30000.0}
        tgt, force, cash = SC.long_term_policy({"US": 0.6, "REIT": 0.4}, values, 100000.0, {"mode": "cash"})
        w, _ = risk.clamp_weights(tgt, 0.8)
        final, orders, _ = risk.plan_orders(values, w, 100000.0, 0.0, 200.0)
        sells = {o["asset"]: o["value"] for o in orders if o["side"].lower() == "sell"}
        self.assertAlmostEqual(sells["US"], 40000.0, places=2)
        self.assertAlmostEqual(sells["REIT"], 30000.0, places=2)
        self.assertAlmostEqual(final.get("CASH"), 1.0)

        class S:
            pass
        s = S()
        s.dates = [f"2031-01-{d:02d}" for d in range(1, 11)]
        s.levels = {"US": [100 * 1.01 ** i for i in range(10)], "CASH": [100.0] * 10}
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "shadow.json"
            s1 = S(); s1.dates, s1.levels = s.dates[:5], {k: v[:5] for k, v in s.levels.items()}
            SH.update_long_term(s1, {"US": 1.0}, "2031-01-05", path=f)
            st = SH.update_long_term(s, {"US": 1.0}, "2031-01-05", path=f)              # same signal: no new rebalance
            self.assertEqual(len(st["rebalances"]), 1)
            self.assertAlmostEqual(st["nav"][-1][1], (1 - 0.0005) * 1.01 ** 5, places=5)
            again = SH.update_long_term(s, {"US": 1.0}, "2031-01-05", path=f)           # idempotent
            self.assertEqual(again["nav"], st["nav"])
            self.assertEqual(SH.summary(f)["days"], 5)


class StatisticsAndLeakage(unittest.TestCase):
    def test_walk_forward_track_uses_only_earlier_data(self):
        """The selection rule picks on data up to each census: changing a later year cannot change an earlier pick."""
        import random
        rng = random.Random(3)
        dates = []
        d = date(2016, 1, 4)
        while len(dates) < 1000:
            if d.weekday() < 5:
                dates.append(d.isoformat())
            d += timedelta(days=1)
        cands = {k: [rng.gauss(0.0002 * (k % 3), 0.01) for _ in dates] for k in range(6)}
        folds = E.walk_forward_folds(dates, "2016-12-31", "2019-12-31")
        a = E.walk_forward_select(cands, folds)
        later = {k: v[:] for k, v in cands.items()}
        cut = next(i for i, x in enumerate(dates) if x >= "2019-01-01")
        for k in later:
            later[k][cut:] = [x * -5 for x in later[k][cut:]]
        b = E.walk_forward_select(later, folds)
        self.assertEqual([p["picked"] for p in a["picks"] if p["year"] < "2019"], [p["picked"] for p in b["picks"] if p["year"] < "2019"])

    def test_deflation_penalises_the_number_of_trials(self):
        import random
        rng = random.Random(5)
        r = [rng.gauss(0.0006, 0.01) for _ in range(2500)]
        self.assertGreater(E.deflated_sharpe(r, 2), E.deflated_sharpe(r, 37))


if __name__ == "__main__":
    unittest.main()
