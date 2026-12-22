"""What each bot actually sends to the paper broker when it creates an order, and what it does when the order fails.

Tests only. LongTermOrderFailures holds what were three known gaps until 22 Dec 2026: fills kept when a later order
fails, and an order id the broker refuses to take twice.

SYNTHETIC TEST DATA ONLY: a stand-in for the broker's API, invented prices and accounts, temporary folders. No request
leaves the machine and no real order, halt file or off switch is read or written.
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))

from bot import broker as B, config  # noqa: E402

FILLED = {"status": "filled", "filled_qty": "2", "filled_avg_price": "100"}


def long_term_broker(positions=None, is_open=True, outcomes=None, post_fails_on=None):
    """An AlpacaBroker on a stand-in API. positions: symbol -> (qty, market value). outcomes: order number -> the final
    order record the broker reports (default: filled). post_fails_on: the order number whose POST raises."""
    positions, outcomes, sent = positions or {}, outcomes or {}, []

    def http(method, path, body=None):
        if path == "/v2/clock":
            return {"is_open": is_open}
        if path == "/v2/positions":
            return [{"symbol": k, "qty": str(q), "market_value": str(v)} for k, (q, v) in positions.items()]
        if path == "/v2/account":
            return {"cash": "1000"}
        if method == "POST" and path == "/v2/orders":
            if post_fails_on == len(sent) + 1:
                raise OSError("SYNTHETIC: the connection timed out")
            sent.append(body)
            return {"id": f"o{len(sent)}"}
        if method == "GET" and path.startswith("/v2/orders/o"):
            return outcomes.get(int(path.rsplit("o", 1)[1]), FILLED)
        raise AssertionError(f"unexpected call {method} {path}")

    return B.AlpacaBroker(dict(config.DEFAULTS, mode="alpaca-paper"), config.US_INSTRUMENTS, http=http), sent


class LongTermOrders(unittest.TestCase):
    """bot/broker.py AlpacaBroker.execute: the long-term bot's orders."""

    def test_it_talks_to_the_paper_host(self):
        b, _ = long_term_broker()
        self.assertEqual(b.base, "https://paper-api.alpaca.markets")

    def test_nothing_is_sent_while_the_market_is_closed(self):
        b, sent = long_term_broker({"VOO": (10.0, 1000.0)}, is_open=False)
        with self.assertRaises(RuntimeError):
            b.execute([{"asset": "US", "side": "SELL", "value": 500.0}, {"asset": "INTL", "side": "BUY", "value": 500.0}], "2026-12-08")
        self.assertEqual(sent, [])

    def test_a_buy_is_a_market_day_order_in_dollars_half_a_percent_under_the_plan(self):
        b, sent = long_term_broker()
        b.execute([{"asset": "US", "side": "BUY", "value": 5000.0}], "2026-12-08")
        self.assertEqual(sent, [{"symbol": config.US_INSTRUMENTS["US"]["symbol"], "notional": "4975.00", "side": "buy",
                                 "type": "market", "time_in_force": "day",
                                 "client_order_id": f"lt-20261208-{config.US_INSTRUMENTS['US']['symbol']}-buy"}])

    def test_a_partial_sell_is_sized_in_shares_from_the_position(self):
        b, sent = long_term_broker({"VOO": (10.0, 1000.0)})
        b.execute([{"asset": "US", "side": "SELL", "value": 250.0}], "2026-12-08")
        self.assertEqual(sent, [{"symbol": "VOO", "qty": "2.5", "side": "sell", "type": "market", "time_in_force": "day",
                                 "client_order_id": "lt-20261208-VOO-sell"}])

    def test_a_sell_of_nearly_everything_closes_the_position_exactly(self):
        b, sent = long_term_broker({"VOO": (10.0, 1000.0)})
        b.execute([{"asset": "US", "side": "SELL", "value": 985.0}], "2026-12-08")      # 98.5% of what is held
        self.assertEqual(sent[0]["qty"], "10.0")                                         # no dust left, never more than held

    def test_a_sell_with_nothing_held_sends_nothing(self):
        for positions in ({}, {"VOO": (0.0, 0.0)}, {"VOO": (-3.0, -300.0)}):             # none, flat, or already short
            with self.subTest(positions=positions):
                b, sent = long_term_broker(positions)
                b.execute([{"asset": "US", "side": "SELL", "value": 500.0}], "2026-12-08")
                self.assertEqual(sent, [])                                                # a sell here would open a short

    def test_the_fill_record_is_what_the_broker_reported(self):
        b, _ = long_term_broker(outcomes={1: {"status": "filled", "filled_qty": "9.95", "filled_avg_price": "500.00"}})
        fills = b.execute([{"asset": "US", "side": "BUY", "value": 5000.0}], "2026-12-08")
        f = fills[0]
        self.assertEqual((f["date"], f["asset"], f["side"], f["units"], f["price"], f["status"], f["order_id"], f["environment"]),
                         ("2026-12-08", "US", "BUY", 9.95, 500.0, "filled", "o1", "ALPACA-PAPER"))
        self.assertAlmostEqual(f["value"], 4975.0)

    def test_an_order_that_does_not_fill_stops_the_run_before_the_next_order(self):
        b, sent = long_term_broker({"VOO": (10.0, 1000.0)}, outcomes={1: {"status": "rejected", "filled_qty": "0"}})
        with self.assertRaises(RuntimeError) as cm:
            b.execute([{"asset": "US", "side": "SELL", "value": 500.0}, {"asset": "INTL", "side": "BUY", "value": 500.0}], "2026-12-08")
        self.assertEqual(len(sent), 1)                            # the buy that the sell was to pay for is never sent
        self.assertIn("VOO order o1 ended as rejected", str(cm.exception))


def setUpModule():
    """The day trader's orders go through bot/cro_gate.check, which since the locked risk layer (PR 63) runs
    bot/risk_guard.pre_order first. That guard is tested in tests/test_risk_guard.py; here it is set aside the same way
    tests/test_cro_gate.py does, so what is tested is the order the bot builds."""
    import test_cro_gate as CG
    CG.setUpModule()


def tearDownModule():
    import test_cro_gate as CG
    CG.tearDownModule()


class DayTraderOrders(unittest.TestCase):
    """bot/daytrade_live.py on the synthetic morning of tests/test_e2e.py: SPY and QQQ both break up, with the trend."""

    def session(self, wrap=None):
        import test_cro_gate as CG
        import test_e2e as E
        real = E.fake_broker
        if wrap:
            E.fake_broker = lambda clock, posts: wrap(real(clock, posts))
        try:
            return CG.DayTraderSession.session(self, CG.PAPER_DT)        # (folder, orders sent, saved state, log lines)
        finally:
            E.fake_broker = real

    def tearDown(self):
        if getattr(self, "_d", None):
            self._d.cleanup()

    def test_every_entry_goes_out_with_its_stop_and_its_target(self):
        _, posts, st, _ = self.session()
        self.assertEqual(len(posts), 2)
        for p in posts:
            with self.subTest(symbol=p["symbol"]):
                plan = next(x["plan"] for x in st["orb_log"] if x["symbol"] == p["symbol"])
                self.assertEqual((p["order_class"], p["type"], p["side"]), ("bracket", "market", "buy"))
                stop, target = float(p["stop_loss"]["stop_price"]), float(p["take_profit"]["limit_price"])
                self.assertLess(stop, plan["ref"])                # a long: the stop is under the price, the target over it
                self.assertGreater(target, plan["ref"])
                self.assertEqual(float(p["qty"]), int(float(p["qty"])))
                self.assertGreater(int(float(p["qty"])), 0)

    def test_what_each_order_can_lose_is_inside_the_limits(self):
        _, posts, st, _ = self.session()
        risks = {}
        for p in posts:
            plan = next(x["plan"] for x in st["orb_log"] if x["symbol"] == p["symbol"])
            risks[p["symbol"]] = (plan["ref"] - float(p["stop_loss"]["stop_price"])) * int(p["qty"])
            self.assertLessEqual(int(p["qty"]) * plan["ref"], 2 * 100000.0)          # one position at most 2x the account
        self.assertLessEqual(max(risks.values()), 500.0 + 1e-6)                      # $500 a trade
        self.assertLessEqual(max(risks.values()), 0.01 * 100000.0)                   # and 1% of the account
        self.assertLessEqual(min(risks.values()), 250.0 + 1e-6)                      # the second same-way trade: half
        self.assertLessEqual(sum(risks.values()), 750.0 + 1e-6)                      # together: the 1.5R shared budget

    def test_each_order_carries_an_id_that_names_the_day_symbol_side_and_risk(self):
        _, posts, _, _ = self.session()
        ids = [p["client_order_id"] for p in posts]
        self.assertEqual(len(set(ids)), len(ids))
        for cid in ids:
            self.assertRegex(cid, r"^orb-20310304-(SPY|QQQ)-L-r\d+$")              # the broker refuses a second order with the same id

    def test_an_order_the_broker_refuses_is_logged_and_not_tried_again_that_day(self):
        tried = []

        def refuse_spy(http):
            def wrapped(method, path, body=None):
                if method == "POST" and path.startswith("/v2/orders") and body.get("symbol") == "SPY":
                    tried.append(body)
                    raise RuntimeError("Alpaca POST /v2/orders: HTTP 403 SYNTHETIC insufficient buying power")
                return http(method, path, body)
            return wrapped

        _, posts, st, log = self.session(refuse_spy)
        self.assertEqual(len(tried), 1)                                               # one attempt, then left alone
        self.assertEqual([p["symbol"] for p in posts], ["QQQ"])                       # the other symbol is still traded
        spy = [x for x in st["orb_log"] if x["symbol"] == "SPY"]
        self.assertEqual([(x["decision"], bool(re.search("order rejected", x["why"]))) for x in spy], [("blocked", True)])
        self.assertTrue(any("SPY: order rejected" in line for line in log))


class LongTermOrderFailures(unittest.TestCase):
    """What the long-term bot keeps when an order fails (bot/broker.py execute and its caller in run.py). Written down as
    known gaps on 8 Dec 2026, fixed 22 Dec 2026."""

    @staticmethod
    def fills_kept(broker, error):
        """Wherever a fix would put them: on the error it raises, or on the broker."""
        return getattr(error, "fills", None) or getattr(broker, "fills", None) or []

    def test_a_fill_made_before_a_later_order_fails_still_reaches_the_record(self):
        b, _ = long_term_broker({"VOO": (10.0, 1000.0)}, outcomes={2: {"status": "rejected", "filled_qty": "0"}})
        with self.assertRaises(RuntimeError) as cm:
            b.execute([{"asset": "US", "side": "SELL", "value": 500.0}, {"asset": "INTL", "side": "BUY", "value": 500.0}], "2026-12-08")
        self.assertEqual([f["asset"] for f in self.fills_kept(b, cm.exception)][:1], ["US"])

    def test_a_fill_made_before_the_connection_drops_still_reaches_the_record(self):
        b, _ = long_term_broker({"VOO": (10.0, 1000.0)}, post_fails_on=2)
        with self.assertRaises(Exception) as cm:
            b.execute([{"asset": "US", "side": "SELL", "value": 500.0}, {"asset": "INTL", "side": "BUY", "value": 500.0}], "2026-12-08")
        self.assertEqual([f["asset"] for f in self.fills_kept(b, cm.exception)][:1], ["US"])

    def test_a_long_term_order_carries_an_id_so_the_broker_refuses_a_repeat(self):
        # The day trader's orders have one (see DayTraderOrders). Without it, a run that is started twice on the same
        # day, or a request that timed out after the broker accepted it, cannot be told apart from a new order.
        b, sent = long_term_broker()
        b.execute([{"asset": "US", "side": "BUY", "value": 5000.0}], "2026-12-08")
        self.assertIn("client_order_id", sent[0])

    def test_an_order_the_broker_took_before_the_connection_dropped_is_found_not_sent_again(self):
        b, _ = long_term_broker()
        real, posts = b.http, []

        def http(method, path, body=None):
            if method == "POST":
                posts.append(body)
                raise TimeoutError("SYNTHETIC: the answer was lost")
            if path == "/v2/orders:by_client_order_id?client_order_id=" + (posts[0]["client_order_id"] if posts else ""):
                return {"id": "o1"}
            return real(method, path, body)

        b.http = http
        fills = b.execute([{"asset": "US", "side": "BUY", "value": 5000.0}], "2026-12-08")
        self.assertEqual((len(posts), [f["order_id"] for f in fills]), (1, ["o1"]))

    def test_too_little_buying_power_is_not_reported_as_refused_keys(self):
        import io
        import urllib.error
        from unittest import mock
        b, _ = long_term_broker()

        def refuse(req, timeout=0):
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(b"insufficient buying power"))

        with mock.patch.object(B.urllib.request, "urlopen", refuse):
            with self.assertRaises(RuntimeError) as cm:
                b._http("POST", "/v2/orders", {"symbol": "VOO"})
            self.assertNotIsInstance(cm.exception, B.BrokerKeysRefused)
            self.assertIn("insufficient buying power", str(cm.exception))
            with self.assertRaises(B.BrokerKeysRefused):                # anywhere else a 403 still means the keys
                b._http("GET", "/v2/account")


class DailyRunAfterAFailedOrder(unittest.TestCase):
    """run.py cmd_daily with a broker whose second order fails: the first fill is on file and the rebalance stays due."""

    def daily(self, fail):
        import json
        import tempfile
        from contextlib import ExitStack
        from types import SimpleNamespace
        from unittest import mock
        import run as R
        from bot import brain, offswitch, shadow, strategy_config as SC
        fill = {"date": "2026-12-22", "asset": "CASH", "side": "SELL", "units": 5.0, "price": 100.0, "value": 500.0}

        class Fake:
            def __init__(self, *a):
                self.fills, self.blocked = [], []

            def values(self):
                return {"CASH": 100_000.0}

            def execute(self, orders, today, gate=None):
                self.fills.append(fill)
                if fail:
                    raise RuntimeError("SYNTHETIC: the second order was rejected")
                return self.fills

            def close(self):
                pass

        d = Path(tempfile.mkdtemp())
        journal, cfg = [], dict(config.load(), mode="alpaca-paper")
        with ExitStack() as st:
            for target, name, new in (
                    (R, "STATE", d), (R, "RUNS", d / "runs.json"), (R, "EQUITY", d / "equity.csv"), (R, "TRIAL", d / "trial.json"),
                    (R.cfgmod, "load", lambda: cfg), (B, "AlpacaBroker", Fake), (R.data, "sanity_check", lambda *a: []),
                    (R.vault, "write_journal", lambda run: journal.append(run) or d / "j.md"),
                    (R.vault, "write_dashboard", lambda *a: None), (R, "refresh_extras", lambda *a: None),
                    (R, "live_notes", lambda *a: None), (R, "long_term_gate", lambda *a: None), (brain, "think", lambda *a: None),
                    (shadow, "update_long_term", lambda *a: None), (offswitch, "status", lambda *a: None),
                    (SC, "get", lambda *a: {"mode": "paper", "active": ["core@v1"], "shadow": []})):
                st.enter_context(mock.patch.object(target, name, new))
            code = R.cmd_daily(SimpleNamespace(today="2026-12-22", dry_run=False, no_download=True))
        return code, journal[0], json.loads((d / "runs.json").read_text()), json.loads((d / "broker_fills.json").read_text())

    def test_the_fill_is_recorded_and_the_rebalance_is_retried(self):
        code, run, state, fills = self.daily(fail=True)
        self.assertEqual((code, run["status"], len(fills)), (1, "INCOMPLETE", 1))
        self.assertIsNone(state["last_signal"])                         # still due: the next run finishes it
        self.assertTrue(any("second order was rejected" in p for p in run["problems"]))

    def test_a_clean_rebalance_is_marked_done(self):
        code, run, state, fills = self.daily(fail=False)
        self.assertEqual((code, run["status"], len(fills)), (0, "TRADED", 1))
        self.assertEqual(state["last_signal"], run["signal"]["date"])


if __name__ == "__main__":
    unittest.main()
