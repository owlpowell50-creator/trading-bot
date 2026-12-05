"""Tests for PROJECT REALITY, Financial Brain 55.0-62.0 (bot/reality).

The class names carry the number of the test in the owner's list (Phase 12 of the PROJECT REALITY prompt), so the
report can point at the test that proves each item. Every fixture is SYNTHETIC data built for the test, or a LABELLED
HISTORICAL EXAMPLE quoted with its source; none of it is presented as current market data, and no test touches the
network. Expected values are worked out by hand in the comments (independent reference calculations), not by
calling the code under test.
"""
import json
import tempfile
import unittest
from pathlib import Path

from bot.reality import execution as X
from bot.reality import ledger as L


def _tmp():
    return Path(tempfile.mkdtemp(prefix="reality-test-"))


def bar(t, end, o, h, l, c, v=1_000_000):
    return {"t": t, "end": end, "o": o, "h": h, "l": l, "c": c, "v": v}


def fill(at, sym, side, qty, price, fid, fee=0.0, strategy=None):
    return {"type": "FILL", "at": at, "symbol": sym, "side": side, "qty": qty, "price": price, "fee": fee,
            "source_id": fid, "broker_fill_id": fid, "meta": {"strategy": strategy}}


DEP = {"type": "DEPOSIT", "at": "2026-01-02T14:00:00Z", "amount": 100_000.0, "source_id": "dep-1"}


# ---------------------------------------------------------------------------------------------- 59 accounting
class Test02StockSplit(unittest.TestCase):
    def test_forward_split_keeps_cost_and_value(self):
        # 10 shares bought at 100 (cost 1,000). A 2-for-1 split: 20 shares, average 50, cost still 1,000.
        # Marked at 51 after the split the holding is worth 1,020 (not 2,040), unrealised +20.
        b = L.Book().apply_all([DEP, fill("2026-01-05T15:00:00Z", "AAA", "buy", 10, 100.0, "f1"),
                                {"type": "SPLIT", "at": "2026-01-10T09:00:00Z", "symbol": "AAA", "source_id": "ca-split-1",
                                 "ca": {"ratio": 2.0}}])
        p = b.positions()["AAA"]
        self.assertAlmostEqual(p["qty"], 20.0)
        self.assertAlmostEqual(p["avg"], 50.0)
        v = b.value({"AAA": 51.0})
        self.assertAlmostEqual(v["positions"]["AAA"]["value"], 1_020.0)
        self.assertAlmostEqual(v["unrealized"], 20.0)
        self.assertAlmostEqual(v["nav_broker_view"], 100_000 - 1_000 + 1_020)

    def test_reverse_split(self):
        # 100 shares at 2.00, a 1-for-10 reverse split (ratio 0.1): 10 shares at 20.00, cost 200 unchanged.
        b = L.Book().apply_all([DEP, fill("2026-01-05T15:00:00Z", "BBB", "buy", 100, 2.0, "f1"),
                                {"type": "SPLIT", "at": "2026-01-10T09:00:00Z", "symbol": "BBB", "source_id": "ca-rs-1",
                                 "ca": {"ratio": 0.1}}])
        self.assertAlmostEqual(b.positions()["BBB"]["qty"], 10.0)
        self.assertAlmostEqual(b.positions()["BBB"]["avg"], 20.0)

    def test_split_is_applied_once(self):
        # The same corporate action fed twice: the ledger keeps one record (same source id), and a book given two
        # records of the same action under different ids applies it once and reports the second as an error.
        d = _tmp()
        led = L.Ledger("t", path=d / "l.jsonl")
        sp = {"type": "SPLIT", "at": "2026-01-10T09:00:00Z", "symbol": "AAA", "source_id": "ca-split-1", "ca": {"ratio": 2.0}}
        led.record(DEP, "test")
        led.record(fill("2026-01-05T15:00:00Z", "AAA", "buy", 10, 100.0, "f1"), "test")
        self.assertTrue(led.record(sp, "test"))
        self.assertFalse(led.record(sp, "test"))
        self.assertAlmostEqual(led.book().positions()["AAA"]["qty"], 20.0)
        b = L.Book().apply_all([DEP, fill("2026-01-05T15:00:00Z", "AAA", "buy", 10, 100.0, "f1"), dict(sp, id="x1"), dict(sp, id="x2")])
        self.assertAlmostEqual(b.positions()["AAA"]["qty"], 20.0)
        self.assertTrue(any("applied twice" in e for e in b.errors))


class Test03Dividend(unittest.TestCase):
    def _txs(self, amount, credited=True):
        return [DEP,
                fill("2026-03-02T15:00:00Z", "DDD", "buy", 100, 40.0, "f1"),
                # bought AFTER the ex-date: not entitled (the dividend is on the 100 shares held before 10 Mar)
                fill("2026-03-12T15:00:00Z", "DDD", "buy", 50, 41.0, "f2"),
                {"type": "DIVIDEND", "at": "2026-03-20T12:00:00Z", "symbol": "DDD", "amount": amount, "source_id": "div-1",
                 "broker_credited": credited, "ca": {"rate": 0.5, "ex_date": "2026-03-10", "pay_date": "2026-03-20"}}]

    def test_dividend_on_shares_held_on_the_ex_date(self):
        # rate 0.50 x 100 shares held before the ex-date = 50.00 cash on the pay date.
        b = L.Book().apply_all(self._txs(50.0))
        self.assertEqual(b.errors, [])
        self.assertAlmostEqual(b.cash, 100_000 - 4_000 - 2_050 + 50)
        self.assertAlmostEqual(b.dividends["DDD"], 50.0)

    def test_wrong_dividend_amount_is_an_error(self):
        # 75.00 = 0.50 x 150 shares held on the PAY date: the classic mistake, caught.
        b = L.Book().apply_all(self._txs(75.0))
        self.assertTrue(any("does not equal rate" in e for e in b.errors))

    def test_uncredited_dividend_counts_in_the_economic_view_only(self):
        b = L.Book().apply_all(self._txs(50.0, credited=False))
        v = b.value({"DDD": 40.0})
        self.assertAlmostEqual(v["cash"], 100_000 - 4_000 - 2_050)
        self.assertAlmostEqual(v["nav_economic"] - v["nav_broker_view"], 50.0)


class Test05DelistingRetained(unittest.TestCase):
    def test_delisted_position_stays_in_the_book(self):
        # 100 shares at 10; delisted with a last price of 0.80. The position is still there, valued at 0.80 (80.00),
        # unrealised -920; a worthless delisting values it at zero. Nothing silently disappears.
        base = [DEP, fill("2026-02-02T15:00:00Z", "ZZZ", "buy", 100, 10.0, "f1")]
        b = L.Book().apply_all(base + [{"type": "DELISTING", "at": "2026-04-01T20:00:00Z", "symbol": "ZZZ", "source_id": "dl-1",
                                        "ca": {"last_price": 0.80}}])
        self.assertIn("ZZZ", b.positions())
        v = b.value({})
        self.assertAlmostEqual(v["positions"]["ZZZ"]["value"], 80.0)
        self.assertAlmostEqual(v["unrealized"], -920.0)
        self.assertEqual(v["missing_marks"], [])
        w = L.Book().apply_all(base + [{"type": "DELISTING", "at": "2026-04-01T20:00:00Z", "symbol": "ZZZ", "source_id": "dl-1",
                                        "ca": {"worthless": True}}])
        self.assertAlmostEqual(w.value({})["positions"]["ZZZ"]["value"], 0.0)


class Test04TickerChangeInTheBook(unittest.TestCase):
    def test_position_follows_the_new_ticker(self):
        # 10 shares of OLD at 50; OLD becomes NEW; a later sale reported under the OLD symbol is booked against NEW.
        b = L.Book().apply_all([DEP, fill("2026-02-02T15:00:00Z", "OLD", "buy", 10, 50.0, "f1"),
                                {"type": "TICKER_CHANGE", "at": "2026-03-01T09:00:00Z", "symbol": "OLD", "source_id": "tc-1",
                                 "ca": {"new_symbol": "NEW"}},
                                fill("2026-03-05T15:00:00Z", "OLD", "sell", 4, 55.0, "f2")])
        self.assertNotIn("OLD", b.positions())
        self.assertAlmostEqual(b.positions()["NEW"]["qty"], 6.0)
        self.assertAlmostEqual(b.realized["NEW"], 20.0)        # (55 - 50) x 4


class Test12DuplicateOrder(unittest.TestCase):
    def test_duplicate_submission_and_duplicate_fill(self):
        d = _tmp()
        led = L.Ledger("t", path=d / "l.jsonl")
        led.record(DEP, "test")
        sim = X.Simulator(level=1, ledger=led)
        spec = {"client_order_id": "dec-001", "symbol": "SPY", "side": "buy", "qty": 10, "type": "market"}
        o1 = sim.submit(spec, "2026-03-02T14:29:00Z")
        o2 = sim.submit(spec, "2026-03-02T14:29:05Z")          # the same order sent again (a retry)
        self.assertIs(o1, o2)
        self.assertEqual(len(sim.orders), 1)
        sim.on_bar("SPY", bar("2026-03-02T14:30:00Z", "2026-03-02T14:35:00Z", 500, 501, 499, 500.5))
        sim.on_bar("SPY", bar("2026-03-02T14:35:00Z", "2026-03-02T14:40:00Z", 500.5, 502, 500, 501))
        self.assertAlmostEqual(led.book().positions()["SPY"]["qty"], 10.0)
        # a second process re-sending the same broker fill: one transaction, and a book fed the copy flags it
        f = fill("2026-03-02T14:30:00Z", "SPY", "buy", 10, 500.0, "SIM-dec-001-F1")
        self.assertFalse(led.record(f, "test"))
        b = L.Book().apply_all([DEP, f, dict(f, id="copy")])
        self.assertAlmostEqual(b.positions()["SPY"]["qty"], 10.0)
        self.assertTrue(any("duplicate fill" in e for e in b.errors))


class Test13CashReconciles(unittest.TestCase):
    TX = [DEP,
          fill("2026-01-05T15:00:00Z", "AAA", "buy", 10, 100.0, "f1", fee=1.0),
          fill("2026-01-06T15:00:00Z", "AAA", "sell", 5, 110.0, "f2", fee=0.5),
          {"type": "DIVIDEND", "at": "2026-01-20T12:00:00Z", "symbol": "AAA", "amount": 2.0, "source_id": "div-1",
           "ca": {"rate": 0.4, "ex_date": "2026-01-15"}}]
    # cash = 100,000 - (1,000 + 1) + (550 - 0.5) + 2 = 99,550.50

    def test_cash_matches_independent_recomputation_and_broker(self):
        b = L.Book().apply_all(self.TX)
        self.assertAlmostEqual(b.cash, 99_550.50)
        self.assertAlmostEqual(L.independent_cash(self.TX), 99_550.50)
        rec = L.reconcile(b, {"cash": 99_550.50, "positions": {"AAA": {"qty": 5, "avg": 100.0}}}, self.TX)
        self.assertTrue(rec["ok"], rec)

    def test_unexplained_cash_difference_withholds_performance(self):
        b = L.Book().apply_all(self.TX)
        rec = L.reconcile(b, {"cash": 99_540.50, "positions": {"AAA": {"qty": 5, "avg": 100.0}}}, self.TX)
        self.assertFalse(rec["ok"])
        perf = L.performance(b, rec, [("2026-01-02T14:00:00Z", 100_000.0), ("2026-01-30T21:00:00Z", 100_200.0)], b.flows)
        self.assertEqual(perf["status"], "WITHHELD")
        # the same difference, documented (a fee the fills do not itemise), reconciles
        rec2 = L.reconcile(b, {"cash": 99_540.50, "positions": {"AAA": {"qty": 5, "avg": 100.0}}}, self.TX,
                           explained={"regulatory fee not in the fills": -10.0})
        self.assertTrue(rec2["ok"], rec2)

    def test_cash_only_account_cannot_go_negative(self):
        b = L.Book({"cash_only": True}).apply_all([{"type": "DEPOSIT", "at": "2026-01-02T14:00:00Z", "amount": 1_000.0, "source_id": "d"},
                                                   fill("2026-01-05T15:00:00Z", "AAA", "buy", 11, 100.0, "f1")])
        self.assertTrue(any("below zero" in e for e in b.errors))


class Test14NavReconciles(unittest.TestCase):
    def test_nav_equals_cash_plus_marked_positions(self):
        b = L.Book().apply_all(Test13CashReconciles.TX)
        v = b.value({"AAA": 120.0})
        self.assertAlmostEqual(v["nav_broker_view"], 99_550.50 + 5 * 120.0)     # 100,150.50
        rec = L.reconcile(b, {"cash": 99_550.50, "equity": 100_150.50, "marks": {"AAA": 120.0},
                              "positions": {"AAA": {"qty": 5, "avg": 100.0}}}, Test13CashReconciles.TX)
        self.assertTrue(rec["ok"], rec)
        bad = L.reconcile(b, {"cash": 99_550.50, "equity": 100_250.50, "marks": {"AAA": 120.0},
                              "positions": {"AAA": {"qty": 5, "avg": 100.0}}}, Test13CashReconciles.TX)
        self.assertFalse(bad["ok"])

    def test_missing_mark_is_reported_not_guessed(self):
        b = L.Book().apply_all(Test13CashReconciles.TX)
        rec = L.reconcile(b, {"cash": 99_550.50, "equity": 100_150.50, "marks": {"XXX": 1.0},
                              "positions": {"AAA": {"qty": 5, "avg": 100.0}}}, Test13CashReconciles.TX)
        self.assertFalse(rec["ok"])
        self.assertTrue(any("no mark for AAA" in e for e in rec["errors"]))

    def test_time_weighted_return_ignores_deposits(self):
        # 100,000 -> 110,000 (+10%), then a 50,000 deposit, 160,000 -> 152,000 (-5%): TWR = 1.10 x 0.95 - 1 = 4.5%
        r = L.twr([("2026-01-01T00:00:00Z", 100_000.0), ("2026-02-01T00:00:00Z", 110_000.0), ("2026-03-01T00:00:00Z", 152_000.0)],
                  [("2026-02-15T00:00:00Z", 50_000.0)])
        self.assertAlmostEqual(r["cumulative"], 0.045, places=9)
        self.assertAlmostEqual(r["max_drawdown"], -0.05, places=9)


class Test15CostBasis(unittest.TestCase):
    def test_average_cost(self):
        # buy 10 @ 100 and 10 @ 110: average 105. Sell 5 @ 120: average stays 105, realised (120-105) x 5 = 75.
        # Buy 5 @ 90: average (15 x 105 + 5 x 90) / 20 = 101.25.
        b = L.Book().apply_all([DEP, fill("2026-01-05T15:00:00Z", "AAA", "buy", 10, 100.0, "f1"),
                                fill("2026-01-06T15:00:00Z", "AAA", "buy", 10, 110.0, "f2"),
                                fill("2026-01-07T15:00:00Z", "AAA", "sell", 5, 120.0, "f3"),
                                fill("2026-01-08T15:00:00Z", "AAA", "buy", 5, 90.0, "f4")])
        self.assertAlmostEqual(b.positions()["AAA"]["avg"], 101.25)
        self.assertAlmostEqual(b.positions()["AAA"]["qty"], 20.0)
        self.assertAlmostEqual(b.realized["AAA"], 75.0)

    def test_invalid_fill_is_refused(self):
        led = L.Ledger("t", path=_tmp() / "l.jsonl")
        with self.assertRaises(L.LedgerError):
            led.record(fill("2026-01-05T15:00:00Z", "AAA", "buy", -10, 100.0, "bad"), "test")
        with self.assertRaises(L.LedgerError):
            led.record(dict(fill("2026-01-05T15:00:00Z", "AAA", "buy", 10, 100.0, "bad2"), at="2026-01-05"), "test")


class Test16RealizedUnrealized(unittest.TestCase):
    def test_long_and_short(self):
        # long: as in Test15, marked at 100: unrealised (100 - 101.25) x 20 = -25.
        # short: sell 10 @ 50, buy back 4 @ 45: realised (50 - 45) x 4 = 20; 6 short at 50 marked at 47: +18.
        b = L.Book().apply_all([DEP, fill("2026-01-05T15:00:00Z", "AAA", "buy", 10, 100.0, "f1"),
                                fill("2026-01-06T15:00:00Z", "AAA", "buy", 10, 110.0, "f2"),
                                fill("2026-01-07T15:00:00Z", "AAA", "sell", 5, 120.0, "f3"),
                                fill("2026-01-08T15:00:00Z", "AAA", "buy", 5, 90.0, "f4"),
                                fill("2026-01-09T15:00:00Z", "SSS", "sell", 10, 50.0, "s1"),
                                fill("2026-01-12T15:00:00Z", "SSS", "buy", 4, 45.0, "s2")])
        v = b.value({"AAA": 100.0, "SSS": 47.0})
        self.assertAlmostEqual(v["positions"]["AAA"]["unrealized"], -25.0)
        self.assertAlmostEqual(v["positions"]["SSS"]["unrealized"], 18.0)
        self.assertAlmostEqual(b.realized["SSS"], 20.0)
        self.assertAlmostEqual(v["realized"], 95.0)                        # 75 + 20
        self.assertAlmostEqual(v["gross_exposure"], 20 * 100 + 6 * 47)    # 2,282
        self.assertAlmostEqual(v["net_exposure"], 20 * 100 - 6 * 47)      # 1,718


# ---------------------------------------------------------------------------------------------- 58 execution
B1 = ("2026-03-02T14:30:00Z", "2026-03-02T14:35:00Z")
B2 = ("2026-03-02T14:35:00Z", "2026-03-02T14:40:00Z")
B3 = ("2026-03-02T14:40:00Z", "2026-03-02T14:45:00Z")


class Test08LimitOrderDoesNotAutoFill(unittest.TestCase):
    def test_touch_is_not_a_fill(self):
        sim = X.Simulator(level=1)
        o = sim.submit({"client_order_id": "L1", "symbol": "SPY", "side": "buy", "qty": 10, "type": "limit", "limit": 99.50},
                       "2026-03-02T14:29:00Z")
        self.assertEqual(sim.on_bar("SPY", bar(*B1, 100.00, 101.00, 99.50, 100.20)), [])      # low = limit: a touch
        self.assertEqual(o["state"], "PENDING")
        f = sim.on_bar("SPY", bar(*B2, 100.10, 100.30, 99.40, 99.90))                      # traded through
        self.assertEqual(len(f), 1)
        self.assertAlmostEqual(f[0]["price"], 99.50)
        self.assertEqual(o["state"], "FILLED")

    def test_never_fills_inside_the_signal_bar(self):
        sim = X.Simulator(level=1)
        o = sim.submit({"client_order_id": "L2", "symbol": "SPY", "side": "buy", "qty": 10, "type": "limit", "limit": 99.50},
                       "2026-03-02T14:32:00Z")                                              # placed mid-bar
        self.assertEqual(sim.on_bar("SPY", bar(*B1, 100.0, 100.0, 98.0, 99.0)), [])
        self.assertEqual(o["state"], "PENDING")

    def test_day_order_expires_at_the_close(self):
        sim = X.Simulator(level=1)
        o = sim.submit({"client_order_id": "L3", "symbol": "SPY", "side": "buy", "qty": 10, "type": "limit", "limit": 90.0, "tif": "day"},
                       "2026-03-02T14:29:00Z")
        sim.on_bar("SPY", bar("2026-03-03T14:30:00Z", "2026-03-03T14:35:00Z", 100, 100, 89, 95))
        self.assertEqual(o["state"], "EXPIRED")


class Test09PartialFill(unittest.TestCase):
    def test_remaining_quantity(self):
        # 1,000 shares, at most 10% of each bar's volume: 300 of a 3,000-share bar, then the other 700.
        sim = X.Simulator(level=2)
        o = sim.submit({"client_order_id": "P1", "symbol": "XYZ", "side": "buy", "qty": 1000, "type": "market"}, "2026-03-02T14:29:00Z")
        sim.on_bar("XYZ", bar(*B1, 20.0, 20.1, 19.9, 20.0, v=3_000))
        self.assertEqual(o["state"], "PARTIALLY FILLED")
        self.assertAlmostEqual(o["filled_qty"], 300.0)
        self.assertAlmostEqual(o["qty"] - o["filled_qty"], 700.0)
        sim.on_bar("XYZ", bar(*B2, 20.0, 20.1, 19.9, 20.0, v=10_000))
        self.assertEqual(o["state"], "FILLED")
        self.assertAlmostEqual(o["filled_qty"], 1000.0)

    def test_cancel_leaves_the_rest_unfilled(self):
        sim = X.Simulator(level=2)
        o = sim.submit({"client_order_id": "P2", "symbol": "XYZ", "side": "buy", "qty": 1000, "type": "market"}, "2026-03-02T14:29:00Z")
        sim.on_bar("XYZ", bar(*B1, 20.0, 20.1, 19.9, 20.0, v=3_000))
        sim.cancel(o["order_id"], "2026-03-02T14:36:00Z")
        self.assertEqual(o["state"], "CANCELLED")
        self.assertIn("700 of 1000 unfilled", o["history"][-1]["why"])
        sim.on_bar("XYZ", bar(*B3, 20.0, 20.1, 19.9, 20.0, v=10_000))
        self.assertAlmostEqual(o["filled_qty"], 300.0)


class Test10StopGap(unittest.TestCase):
    def test_stop_gapped_through_fills_at_the_open(self):
        # a sell stop at 95; the next bar opens at 90: the fill is 90, not 95.
        sim = X.Simulator(level=1)
        o = sim.submit({"client_order_id": "S1", "symbol": "AAA", "side": "sell", "qty": 10, "type": "stop", "stop": 95.0}, "2026-03-02T14:29:00Z")
        f = sim.on_bar("AAA", bar(*B1, 90.0, 91.0, 88.0, 89.0))
        self.assertAlmostEqual(f[0]["price"], 90.0)
        self.assertIn("gapped", f[0]["why"])
        self.assertEqual(o["state"], "FILLED")

    def test_stop_inside_the_bar(self):
        sim = X.Simulator(level=1)
        sim.submit({"client_order_id": "S2", "symbol": "AAA", "side": "sell", "qty": 10, "type": "stop", "stop": 95.0}, "2026-03-02T14:29:00Z")
        f = sim.on_bar("AAA", bar(*B1, 96.0, 96.5, 94.0, 94.5))
        self.assertAlmostEqual(f[0]["price"], 95.0)

    def test_bracket_both_hit_assumes_the_stop_and_says_so(self):
        r = X.bracket_exit("long", 95.0, 105.0, {"o": 100.0, "h": 106.0, "l": 94.0})
        self.assertEqual(r["reason"], "stop")
        self.assertTrue(r["ambiguous"])
        g = X.bracket_exit("short", 105.0, 95.0, {"o": 107.0, "h": 108.0, "l": 104.0})
        self.assertEqual((g["exit"], g["reason"], g["gap"]), (107.0, "stop", True))

    def test_stop_limit_triggered_inside_a_bar_does_not_fill_on_it(self):
        sim = X.Simulator(level=1)
        o = sim.submit({"client_order_id": "S3", "symbol": "AAA", "side": "sell", "qty": 10, "type": "stop_limit", "stop": 95.0,
                        "limit": 94.5}, "2026-03-02T14:29:00Z")
        self.assertEqual(sim.on_bar("AAA", bar(*B1, 96.0, 96.5, 94.0, 94.2)), [])
        self.assertTrue(o["triggered"])
        f = sim.on_bar("AAA", bar(*B2, 94.4, 94.8, 94.0, 94.6))            # high 94.8 trades through the 94.5 limit
        self.assertAlmostEqual(f[0]["price"], 94.5)


class Test11SpreadAndSlippage(unittest.TestCase):
    def test_costs_reduce_net_result(self):
        # Level 1: buy 100 at the open 100, sell 100 at the next open 101: +100.00.
        # Level 2 (1 bp half-spread, 1 bp slippage, impact 0.1 x vol x sqrt(participation)):
        #   buy:  100 + 0.01 + 0.01 + 100 x 0.1 x 0.01 x 0.01 = 100.021      (vol = (101-99)/100/2 = 0.01, part = 1e-4)
        #   sell: 101 - 0.0101 - 0.0101 - 101 x 0.1 x (2/101/2) x 0.01 = 100.9788
        #   fees on the sale: 100.9788 x 100 x 27.80e-6 = 0.28072 SEC fee + 100 x 0.000166 = 0.0166 TAF
        #   net = (100.9788 - 100.021) x 100 - 0.29732 = 95.48268
        res = {}
        for lvl in (1, 2):
            sim = X.Simulator(level=lvl)
            sim.submit({"client_order_id": "B", "symbol": "AAA", "side": "buy", "qty": 100, "type": "market"}, "2026-03-02T14:29:00Z")
            fb = sim.on_bar("AAA", bar(*B1, 100.0, 101.0, 99.0, 100.5))[0]
            sim.submit({"client_order_id": "S", "symbol": "AAA", "side": "sell", "qty": 100, "type": "market"}, "2026-03-02T14:34:00Z")
            fs = sim.on_bar("AAA", bar(*B2, 101.0, 102.0, 100.0, 101.5))[0]
            res[lvl] = (fs["price"] - fb["price"]) * 100 - fb["fee"] - fs["fee"]
            if lvl == 2:
                self.assertAlmostEqual(fb["price"], 100.021, places=9)
                self.assertAlmostEqual(fs["price"], 100.9788, places=9)
                self.assertAlmostEqual(fs["fee"], 0.29732, places=5)
        self.assertAlmostEqual(res[1], 100.0)
        self.assertAlmostEqual(res[2], 95.48268, places=4)
        self.assertLess(res[2], res[1])

    def test_idealized_vs_realistic_labels(self):
        self.assertEqual(X.idealized("buy", 10, 100.0)["level"], 0)
        with self.assertRaises(X.NotSupported):
            X.Simulator(level=4)
        sim = X.Simulator(level=3)
        sim.submit({"client_order_id": "D", "symbol": "AAA", "side": "buy", "qty": 1, "type": "market"}, "2026-03-01T22:00:00Z")
        f = sim.on_bar("AAA", bar("2026-03-02T05:00:00Z", "2026-03-03T05:00:00Z", 100, 101, 99, 100))
        self.assertEqual(f[0]["level"], 2)                       # daily bars cannot give level 3, and it says so
        self.assertTrue(any("level 2 used" in n for n in sim.notes))


class Test20PaperOnlyRouting(unittest.TestCase):
    def test_live_venues_are_refused(self):
        with self.assertRaises(PermissionError):
            X.Simulator(venue="ALPACA-LIVE")
        sim = X.Simulator()
        o = sim.submit({"client_order_id": "V", "symbol": "AAA", "side": "buy", "qty": 1, "type": "market", "venue": "LIVE"},
                       "2026-03-02T14:29:00Z")
        self.assertEqual(o["state"], "REJECTED")
        self.assertIn("not a paper venue", o["history"][-1]["why"])

    def test_risk_gate_rejection_is_a_state(self):
        sim = X.Simulator(risk_gate=lambda o: (o["qty"] * 100 <= 500, "at most $500 a trade"))
        o = sim.submit({"client_order_id": "R", "symbol": "AAA", "side": "buy", "qty": 10, "type": "market"}, "2026-03-02T14:29:00Z")
        self.assertEqual([h["state"] for h in o["history"]], ["CREATED", "RISK CHECKED", "REJECTED"])


class Test22CrashRecovery(unittest.TestCase):
    def test_rerun_after_a_torn_write_adds_nothing_twice(self):
        d = _tmp()
        path = d / "ledger_t.jsonl"
        txs = [DEP, fill("2026-01-05T15:00:00Z", "AAA", "buy", 10, 100.0, "f1"), fill("2026-01-06T15:00:00Z", "AAA", "sell", 4, 101.0, "f2")]
        led = L.Ledger("t", path=path)
        for t in txs[:2]:
            led.record(t, "job")
        with path.open("a") as f:                      # the job dies half-way through writing the third record
            f.write('{"seq": 3, "id": "t:FILL:f2", "kind": "FI')
        led2 = L.Ledger("t", path=path)               # the job is run again from the start
        self.assertIsNotNone(led2.recover())          # the torn line is moved aside (kept), never deleted
        added = [led2.record(t, "job") for t in txs]
        self.assertEqual(added, [False, False, True])
        self.assertEqual(len(L.Ledger("t", path=path).transactions()), 3)
        ok, probs = L.Ledger("t", path=path).log.verify()
        self.assertTrue(ok, probs)
        self.assertTrue(any(p.name.startswith("ledger_t.jsonl.torn") for p in d.iterdir()))


class Test23RecordsSurviveRestart(unittest.TestCase):
    def test_same_book_after_restart(self):
        d = _tmp()
        led = L.Ledger("t", path=d / "l.jsonl")
        for t in Test13CashReconciles.TX:
            led.record(t, "job")
        before = led.book().value({"AAA": 120.0})
        after = L.Ledger("t", path=d / "l.jsonl").book().value({"AAA": 120.0})    # a new process
        self.assertEqual(json.dumps(before, sort_keys=True), json.dumps(after, sort_keys=True))
        self.assertTrue(L.Ledger("t", path=d / "l.jsonl").log.verify()[0])


class TestNoAccountNumbersStored(unittest.TestCase):
    def test_broker_text_is_scrubbed_before_it_is_stored(self):
        from bot.reality import brokers as BR
        a = {"id": "A1", "activity_type": "FEE", "date": "2026-12-01", "net_amount": "-1.53",
             "description": "REG fee for proceed of $73842.08 on 2026-12-01 by PZ1X2Y3Z4"}      # synthetic account number
        tx, _ = BR.activity_to_tx(a)
        self.assertEqual(BR.find_account_numbers(json.dumps(tx)), [])
        self.assertEqual(tx["amount"], 1.53)
        self.assertEqual(BR.find_account_numbers("PARTIALLY FILLED, PAPER"), [])

    def test_repository_outputs_are_clean(self):
        from bot.reality import audit as A
        self.assertEqual(A.scan_for_account_numbers(), [])

    def test_read_only_client_refuses_writes_and_other_hosts(self):
        from bot.reality import brokers as BR
        api = BR.ReadOnlyAlpaca("long-term", http=lambda m, u: {"ok": True})
        with self.assertRaises(BR.Refused):
            api.get("https://api.alpaca.markets", "/v2/account")                      # the live host
        with self.assertRaises(BR.Refused):
            api.get(BR.PAPER, "/v2/watchlists")                                        # not on the allow-list
        self.assertFalse(hasattr(api, "post") or hasattr(api, "submit_order"))
        with self.assertRaises(BR.MissingKeys):
            BR.ReadOnlyAlpaca("day-trader", env={})


if __name__ == "__main__":
    unittest.main()
