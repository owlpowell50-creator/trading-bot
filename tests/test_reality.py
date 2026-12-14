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


class Test14bDailyNav(unittest.TestCase):
    def test_nav_series_twr_and_the_uncredited_distribution(self):
        # SYNTHETIC: 1,000 deposited, 10 shares bought at 50. Closes 50 / 49 / 55. A 1.00 dividend goes ex on the
        # second day and is never credited by the broker. Broker view 1,000 -> 990 -> 1,050 (+5.0%, worst -1.0%);
        # economic view counts the 10.00 from the ex-date: 1,000 -> 1,000 -> 1,060 (+6.0%, no drawdown).
        from bot.reality import nav as NV
        txs = [{"type": "DEPOSIT", "at": "2026-01-02T15:00:00Z", "amount": 1000.0, "source_id": "d", "id": "d"},
               {"type": "FILL", "at": "2026-01-02T16:00:00Z", "symbol": "A", "side": "buy", "qty": 10, "price": 50.0, "source_id": "f", "id": "f"},
               {"type": "DIVIDEND", "at": "2026-01-06T21:00:00Z", "symbol": "A", "amount": 10.0, "source_id": "v", "id": "v",
                "broker_credited": False, "ca": {"rate": 1.0, "ex_date": "2026-01-05"}}]
        sess = [{"date": d, "close_utc": f"{d}T21:00:00Z"} for d in ("2026-01-02", "2026-01-05", "2026-01-06")]
        s = NV.series(txs, sess, {"A": {"2026-01-02": 50.0, "2026-01-05": 49.0, "2026-01-06": 55.0}})
        self.assertEqual([r["nav_broker"] for r in s["rows"]], [1000.0, 990.0, 1050.0])
        self.assertEqual([r["nav_economic"] for r in s["rows"]], [1000.0, 1000.0, 1060.0])
        b, e = NV.returns(s["rows"], s["flows"], "nav_broker"), NV.returns(s["rows"], s["flows"], "nav_economic")
        self.assertAlmostEqual(b["cumulative"], 0.05)
        self.assertAlmostEqual(b["max_drawdown"], -0.01)
        self.assertAlmostEqual(e["cumulative"], 0.06)
        missing = NV.series(txs, sess, {"A": {"2026-01-02": 50.0}})["missing_marks"]
        self.assertEqual([m["date"] for m in missing], ["2026-01-05", "2026-01-06"])          # never guessed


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


# ---------------------------------------------------------------------------------------------- 55 point in time
from bot.reality import pit as P
from bot.reality import secmaster as SM

# A SYNTHETIC company: FY2023 revenue first reported at 100 in a 10-K accepted 2024-02-21 21:30 UTC, then restated to
# 95 in the next 10-K (accepted 2025-02-20 21:30 UTC), which also reports FY2024 revenue of 120.
SUB = {"filings": {"recent": {"accessionNumber": ["A1", "A2"], "acceptanceDateTime": ["2024-02-21T21:30:00.000Z", "2025-02-20T21:30:00.000Z"],
                              "form": ["10-K", "10-K"], "filingDate": ["2024-02-21", "2025-02-20"], "reportDate": ["2023-12-31", "2024-12-31"]}}}
CF = {"cik": 999, "facts": {"us-gaap": {"Revenues": {"units": {"USD": [
    {"start": "2023-01-01", "end": "2023-12-31", "val": 100, "accn": "A1", "fy": 2023, "fp": "FY", "form": "10-K", "filed": "2024-02-21"},
    {"start": "2023-01-01", "end": "2023-12-31", "val": 95, "accn": "A2", "fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-20"},
    {"start": "2024-01-01", "end": "2024-12-31", "val": 120, "accn": "A2", "fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-20"}]}}}}}
CAL = P.Calendar(sessions=[{"date": d, "open": "09:30", "close": "16:00"} for d in
                           ("2024-02-20", "2024-02-21", "2024-02-22", "2024-02-23", "2024-02-26", "2025-02-20", "2025-02-21")])


class Test01FutureFilingsExcluded(unittest.TestCase):
    def recs(self):
        return P.from_companyfacts(CF, P.accession_times(SUB), "2026-12-05T00:00:00Z", CAL, "utc")

    def test_only_what_was_filed_before_the_decision(self):
        r = self.recs()
        t = "2024-06-28T20:30:00Z"                      # a decision in mid-2024
        known = P.as_of(r, t, "Revenues")
        self.assertEqual([x["value"] for x in known.values()], [100])          # FY2023 as first reported; FY2024 unknown
        self.assertEqual(len(P.known_at(r, "2024-02-21T21:30:30Z")), 0)       # 30 s after acceptance: not yet (1 min lag)
        self.assertEqual(len(P.known_at(r, "2024-02-21T21:31:00Z")), 1)

    def test_a_decision_that_used_a_later_filing_is_caught(self):
        r = self.recs()
        later = [x for x in r if x["accession"] == "A2" and x["period_end"] == "2024-12-31"]
        chk = P.leak_check("2024-06-28T20:30:00Z", later)
        self.assertFalse(chk["ok"])
        self.assertEqual(len(chk["violations"]), 1)
        self.assertTrue(P.leak_check("2025-03-03T20:30:00Z", later)["ok"])

    def test_restatement_is_a_revision_not_an_overwrite(self):
        r = self.recs()
        fy23 = sorted([x for x in r if x["period_end"] == "2023-12-31"], key=lambda x: x["revision"])
        self.assertEqual([(x["revision"], x["value"], x["original_value"]) for x in fy23], [(1, 100, 100), (2, 95, 100)])
        eff = P.revision_effect(r, "2024-06-28T20:30:00Z", "Revenues")      # a backtest using today's numbers in mid-2024
        self.assertEqual([(e["value_then"], e["value_now"]) for e in eff], [(100, 95)])
        self.assertEqual(P.first_reported(r, "Revenues")[("CIK0000000999", "us-gaap:Revenues", "USD", "2023-01-01", "2023-12-31")]["value"], 100)


class Test01bEntityBreaks(unittest.TestCase):
    def test_spac_successor_first_filing_is_flagged_and_as_of_uses_the_latest(self):
        # SYNTHETIC, modelled on a real case (claude-3, FB63): a SPAC shell files 2021 results under the CIK, then the
        # operating company that merged into it re-presents 2021 under the same CIK with very different numbers
        mk = lambda v, accn, filed, acc: {"entity": "CIK1", "concept": "us-gaap:NetIncomeLoss", "unit": "USD", "period_start": "2021-01-01",
                                          "period_end": "2021-12-31", "value": v, "accession": accn, "filed": filed, "form": "10-K",
                                          "available_at": acc}
        recs = P.number_revisions([mk(3.2e6, "S1", "2022-03-10", "2022-03-10T22:17:36Z"), mk(-102.5e6, "N1", "2023-03-16", "2023-03-16T10:00:00Z")])
        names = [{"name": "SHELL ACQUISITION CORP.", "from": "2020-09-02T04:00:00.000Z", "to": "2022-04-29T04:00:00.000Z"}]
        b = P.entity_breaks(recs, names, "OPERATING CO")
        self.assertEqual(len(b), 1)
        self.assertEqual((b[0]["first_entity"], b[0]["later_entity"]), ("SHELL ACQUISITION CORP.", "OPERATING CO"))
        self.assertEqual(list(P.as_of(recs, "2025-09-30T20:30:00Z").values())[0]["value"], -102.5e6)     # latest known then
        self.assertEqual(list(P.first_reported(recs).values())[0]["value"], 3.2e6)                       # the trap, named


class Test06EventTimestamps(unittest.TestCase):
    def test_filing_date_only_waits_for_the_next_open(self):
        # filed on Wednesday 21 Feb 2024 with no hour: usable from Thursday's open, 09:30 New York = 14:30 UTC
        av, basis = P.available_at({"filed": "2024-02-21"}, CAL)
        self.assertEqual(av, "2024-02-22T14:30:00Z")
        self.assertIn("hour unknown", basis)

    def test_unverified_clock_takes_the_later_reading(self):
        # '16:30Z' could be 16:30 UTC or 16:30 New York (21:30 UTC): with the clock unverified, the later one, + 1 min
        av, basis = P.available_at({"accepted_raw": "2024-02-21T16:30:00.000Z"}, CAL, clock="unverified")
        self.assertEqual(av, "2024-02-21T21:31:00Z")
        self.assertIn("later", basis)

    def test_after_hours_acceptance(self):
        # accepted 23:00 UTC = 18:00 New York (after 17:30): available from 06:00 New York the next business day
        av, _ = P.available_at({"accepted_raw": "2024-02-22T23:00:00.000Z"}, CAL, clock="utc")
        self.assertEqual(av, "2024-02-23T11:00:00Z")

    def test_clock_check(self):
        utc_pairs = [("2026-12-04T21:24:31.000Z", "2026-12-04T16:24:31-05:00")]
        ny_pairs = [("2026-12-04T16:24:31.000Z", "2026-12-04T16:24:31-05:00")]
        self.assertEqual(P.check_acceptance_clock(utc_pairs)["clock"], "utc")
        self.assertEqual(P.check_acceptance_clock(ny_pairs)["clock"], "new_york")
        self.assertEqual(P.check_acceptance_clock(utc_pairs + ny_pairs)["clock"], "unverified")

    def test_bars_are_known_at_their_end(self):
        b = P.bar_records("SPY", [{"t": "2024-02-22T14:30:00Z", "o": 1, "h": 1, "l": 1, "c": 1}], 5, "synthetic")
        self.assertEqual(len(P.known_at(b, "2024-02-22T14:33:00Z")), 0)       # mid-bar: its close is not known
        self.assertEqual(len(P.known_at(b, "2024-02-22T14:35:00Z")), 1)

    def test_calendar_skips_weekends(self):
        self.assertEqual(CAL.next_session(__import__("datetime").date(2024, 2, 23)).isoformat(), "2024-02-26")


# ---------------------------------------------------------------------------------------------- 56 security master
def _master():
    m = SM.Master()
    m.add_issuer("CIK-X", "Old Name Inc", "synthetic")
    m.add_security("EQ:X", "CIK-X", "common stock", "OLDX", "2010-01-04", "synthetic")
    m.add_action({"type": "name_change", "security_id": "EQ:X", "new_name": "New Name Platforms", "effective_date": "2021-10-28",
                  "source": "synthetic", "source_id": "n1"})
    m.add_action({"type": "symbol_change", "security_id": "EQ:X", "new_symbol": "NEWX", "effective_date": "2022-06-09",
                  "source": "synthetic", "source_id": "s1"})
    m.add_security("EQ:Y", "CIK-Y", "common stock", "OLDX", "2023-01-03", "synthetic")      # the old ticker reused
    m.add_security("EQ:T", "CIK-T", "common stock", "TW", "2013-11-07", "synthetic")
    m.add_action({"type": "cash_merger", "security_id": "EQ:T", "cash_per_share": 54.20, "effective_date": "2022-10-28",
                  "source": "synthetic", "source_id": "m1"})
    return m


class Test04TickerChangeResolved(unittest.TestCase):
    def test_ticker_on_a_date(self):
        m = _master()
        self.assertEqual(m.resolve("OLDX", "2021-01-04")["security_id"], "EQ:X")
        self.assertIsNone(m.resolve("OLDX", "2022-06-10"))                     # changed on 9 Jun 2022, not yet reused
        self.assertEqual(m.resolve("NEWX", "2022-06-10")["security_id"], "EQ:X")
        self.assertIsNone(m.resolve("NEWX", "2021-01-04"))
        self.assertEqual(m.resolve("OLDX", "2023-02-01")["security_id"], "EQ:Y")    # reused ticker, different security
        self.assertEqual(m.ticker_on("EQ:X", "2020-01-02"), "OLDX")

    def test_company_name_change_is_not_a_ticker_change(self):
        m = _master()
        self.assertEqual(m.issuers["CIK-X"]["name"], "New Name Platforms")
        self.assertEqual(m.ticker_on("EQ:X", "2021-12-01"), "OLDX")             # renamed in Oct 2021, same ticker until Jun 2022

    def test_same_action_twice_is_ignored(self):
        m = _master()
        self.assertFalse(m.add_action({"type": "symbol_change", "security_id": "EQ:X", "new_symbol": "NEWX",
                                       "effective_date": "2022-06-09", "source": "synthetic", "source_id": "s1"}))
        self.assertEqual(len(m.securities["EQ:X"]["listings"]), 2)
        with self.assertRaises(ValueError):
            m.add_action({"type": "forward_split", "security_id": "EQ:X", "ratio": 2})      # no source: refused


class Test05DelistedInUniverse(unittest.TestCase):
    def test_no_survivorship_filter(self):
        m = _master()
        on = {s["security_id"] for s in m.universe("2022-06-01")}
        self.assertIn("EQ:T", on)                                              # delisted later: still in the June universe
        self.assertNotIn("EQ:T", {s["security_id"] for s in m.universe("2022-11-01")})
        self.assertEqual(m.securities["EQ:T"]["status"], "delisted")

    def test_cash_merger_closes_the_position_at_the_deal_price(self):
        # 100 shares at 40; cash merger at 54.20: cash +5,420, realised (54.20 - 40) x 100 = 1,420, no position left
        m = _master()
        tx = m.ledger_transaction(m.actions_for("EQ:T")[0], "TW")
        b = L.Book().apply_all([DEP, fill("2022-01-03T15:00:00Z", "TW", "buy", 100, 40.0, "f1"), tx])
        self.assertNotIn("TW", b.positions())
        self.assertAlmostEqual(b.realized["TW"], 1_420.0)
        self.assertAlmostEqual(b.cash, 100_000 - 4_000 + 5_420)


class Test02bCorporateActionsIndependent(unittest.TestCase):
    def test_split_and_total_return_adjustment_keep_raw_prices(self):
        m = SM.Master()
        m.add_security("EQ:A", None, "common stock", "A", None, "synthetic")
        m.add_action({"type": "forward_split", "security_id": "EQ:A", "ratio": 2.0, "ex_date": "2024-01-04", "source": "s", "source_id": "1"})
        m.add_action({"type": "cash_dividend", "security_id": "EQ:A", "rate": 1.0, "ex_date": "2024-01-03", "source": "s", "source_id": "2"})
        raw = [{"date": "2024-01-02", "close": 100.0}, {"date": "2024-01-03", "close": 102.0}, {"date": "2024-01-04", "close": 51.5}]
        sp = m.adjusted("EQ:A", raw, "split")
        self.assertEqual([r["raw_close"] for r in sp], [100.0, 102.0, 51.5])           # source prices kept
        self.assertEqual([round(r["close"], 6) for r in sp], [50.0, 51.0, 51.5])
        tr = m.adjusted("EQ:A", raw, "total_return")
        # 2 Jan: / 2 (split) x (1 - 1.00/100) (dividend, ex 3 Jan, prior close 100) = 49.5
        self.assertEqual([round(r["close"], 6) for r in tr], [49.5, 51.0, 51.5])

    def test_per_share_recast_is_not_a_restatement(self):
        # LABELLED HISTORICAL EXAMPLE (SEC filings): NVIDIA diluted EPS for fiscal 2024 was 11.93 in the 10-K filed
        # 21 Feb 2024 and 1.19 in the 10-K filed 26 Feb 2025, after the 10-for-1 split with ex-date 10 Jun 2024.
        m = SM.Master()
        m.add_security("EQ:N", None, "common stock", "N", None, "example")
        m.add_action({"type": "forward_split", "security_id": "EQ:N", "ratio": 10.0, "ex_date": "2024-06-10", "source": "example", "source_id": "sp"})
        self.assertAlmostEqual(m.recast_per_share(11.93, "EQ:N", "2024-02-21", "2025-02-26"), 1.193)
        self.assertEqual(m.classify_revision("EQ:N", 11.93, 1.19, "2024-02-21", "2025-02-26", per_share=True), "split recast (x10)")
        self.assertEqual(m.classify_revision("EQ:N", 100.0, 95.0, "2024-02-21", "2025-02-26", per_share=False), "restatement or correction")

    def test_stock_merger_and_spin_off(self):
        # 100 shares at 40 -> 0.5 acquirer shares each + 2.00 cash: 50 shares, cost 4,000 - 200 = 3,800 (avg 76), cash +200
        b = L.Book().apply_all([DEP, fill("2022-01-03T15:00:00Z", "T", "buy", 100, 40.0, "f1"),
                                {"type": "MERGER_STOCK", "at": "2022-06-01T09:00:00Z", "symbol": "T", "source_id": "sm1",
                                 "ca": {"new_symbol": "ACQ", "ratio": 0.5, "cash_per_share": 2.0}}])
        self.assertAlmostEqual(b.positions()["ACQ"]["qty"], 50.0)
        self.assertAlmostEqual(b.positions()["ACQ"]["avg"], 76.0)
        self.assertAlmostEqual(b.cash, 100_000 - 4_000 + 200)
        # a spin-off without the issuer's cost-allocation fraction is refused (the cost basis would be invented)
        s = L.Book().apply_all([DEP, fill("2022-01-03T15:00:00Z", "P", "buy", 10, 50.0, "f1"),
                                {"type": "SPINOFF", "at": "2022-06-01T09:00:00Z", "symbol": "P", "source_id": "so1",
                                 "ca": {"new_symbol": "C", "ratio": 0.25}}])
        self.assertTrue(any("cost-allocation" in e for e in s.errors))
        # with 20% of the cost allocated to the spun-off shares: P keeps 400 (avg 40), C gets 100 over 2.5 shares (avg 40)
        s2 = L.Book().apply_all([DEP, fill("2022-01-03T15:00:00Z", "P", "buy", 10, 50.0, "f1"),
                                 {"type": "SPINOFF", "at": "2022-06-01T09:00:00Z", "symbol": "P", "source_id": "so1",
                                  "ca": {"new_symbol": "C", "ratio": 0.25, "cost_fraction": 0.2}}])
        self.assertAlmostEqual(s2.positions()["P"]["avg"], 40.0)
        self.assertAlmostEqual(s2.positions()["C"]["qty"], 2.5)
        self.assertAlmostEqual(s2.positions()["C"]["avg"], 40.0)


# ---------------------------------------------------------------------------------------------- 57 catalysts
from bot.reality import events as EV


class Test07MissingConsensusRejected(unittest.TestCase):
    EVENT = {"id": "ER-X-1", "at": "2026-05-20T20:21:00Z"}
    ACTUAL = {"metric": "revenue", "value": 81.6e9}

    def test_no_expectation_no_surprise(self):
        a = EV.assess(self.EVENT, self.ACTUAL, None)
        self.assertIsNone(a["surprise"])
        self.assertIn("no expectation recorded", a["expectation_rejected"])

    def test_consensus_from_an_unconnected_source_is_refused(self):
        a = EV.assess(self.EVENT, self.ACTUAL, {"value": 79e9, "source": "some website", "source_type": "consensus",
                                                "as_of": "2026-05-19T12:00:00Z"})
        self.assertIsNone(a["surprise"])
        self.assertIn("not the connected consensus provider", a["expectation_rejected"])

    def test_expectation_must_predate_the_event(self):
        a = EV.assess(self.EVENT, self.ACTUAL, {"value": 78e9, "source": "release", "source_type": "company guidance",
                                                "as_of": "2026-05-21T00:00:00Z"})
        self.assertIn("hindsight", a["expectation_rejected"])

    def test_guidance_surprise_and_reaction_are_kept_apart(self):
        # guidance 78.0 bn +/- 2% from the previous release; actual 81.6 bn: +4.6%, outside the guided range. The stock
        # FELL 2% relative to SPY: the engine reports both and says a beat is not a rise.
        g = {"value": 78e9, "low": 76.44e9, "high": 79.56e9, "source": "release", "source_type": "company guidance",
             "as_of": "2026-02-25T21:31:00Z"}
        a = EV.assess(self.EVENT, self.ACTUAL, g, {"return": -0.018, "spy": 0.002, "abnormal": -0.020})
        self.assertAlmostEqual(a["surprise"]["relative"], 3.6 / 78, places=9)
        self.assertFalse(a["surprise"]["within_guided_range"])
        self.assertTrue(any("a beat is not a rise" in n for n in a["notes"]))
        self.assertTrue(any("not against the market's expectation" in n for n in a["notes"]))

    def test_release_parsing_is_validated_against_filed_values(self):
        # a misread number (4.2 bn where the 10-Q says 9.5 bn) is rejected, not used
        recs = [{"concept": "us-gaap:Revenues", "unit": "USD", "period_start": "2024-10-01", "period_end": "2024-12-31", "value": 9.5e9,
                 "revision": 1, "accession": "Q1", "available_at": "2025-02-01T00:00:00Z", "entity": "X", "form": "10-Q"}]
        rows = [{"accession": "R1", "at": "2025-01-30T21:05:00Z", "revenue": 4.2e9, "document": "x"}]
        c = EV.expectation_checks("X", rows, recs, {})[0]
        self.assertTrue(c["actual_validation"].startswith("REJECTED"))
        self.assertIsNone(c["vs_company_guidance"]["actual"])
        self.assertEqual(EV.parse_release("Revenue is expected to be $54.0 billion, plus or minus 2%.")["guidance"]["low"], 52.92e9)

    def test_calendar_statuses(self):
        cal = EV.catalyst_calendar("2026-12-05T16:00:00Z")
        self.assertTrue(set(cal["counts"]) <= set(EV.STATUSES))
        past = [e for e in cal["events"] if e["at"] <= "2026-12-05T16:00:00Z"]
        self.assertTrue(all(e["status"] == "historical" for e in past))
        notice = EV.bots_notice(cal, "2026-12-05T16:00:00Z")
        self.assertIn("not a trading rule", notice["note"])


# ---------------------------------------------------------------------------------------------- 61 approvals
from bot.reality import approvals as AP


class Test19UnauthorizedActivationBlocked(unittest.TestCase):
    def setUp(self):
        self.d = _tmp()
        self.cfg = self.d / "strategy_config.json"
        self.ap = self.d / "approvals.jsonl"
        from bot.learn import core as LC
        self.saved = LC.STATE
        LC.STATE = self.d / "learn"
        (self.d / "learn").mkdir()

    def tearDown(self):
        from bot.learn import core as LC
        LC.STATE = self.saved

    def test_promotion_needs_a_recorded_grant(self):
        from bot import strategy_config as SC
        import unittest.mock
        _al = unittest.mock.patch.object(SC, "_require_approval_list", lambda *a, **k: None)   # tested in test_risk_guard
        _al.start()
        self.addCleanup(_al.stop)
        SC.activate("day-trader", "no-trade", why="test", approval="test", path=self.cfg, approvals_path=self.ap)   # de-risking: free
        with self.assertRaises(AP.NotApproved) as e:
            SC.activate("day-trader", "paper", active=["orb-pair@v2"], why="test", approval="I think the owner would like it",
                        path=self.cfg, approvals_path=self.ap)
        self.assertEqual(SC.get("day-trader", self.cfg)["mode"], "no-trade")                    # nothing changed
        rid = e.exception.request_id
        with self.assertRaises(ValueError):
            AP.grant(rid, "", "chat", "test", path=self.ap)                                    # no owner words: refused
        AP.grant(rid, "Yes, put orb-pair v2 on paper (test fixture)", "test chat", "test", path=self.ap)
        SC.activate("day-trader", "paper", active=["orb-pair@v2"], why="test", approval="GRANT-0001", path=self.cfg, approvals_path=self.ap)
        self.assertEqual(SC.get("day-trader", self.cfg)["active"], ["orb-pair@v2"])
        # single use: the same promotion again needs a new grant
        SC.activate("day-trader", "no-trade", why="test", approval="test", path=self.cfg, approvals_path=self.ap)
        with self.assertRaises(AP.NotApproved):
            SC.activate("day-trader", "paper", active=["orb-pair@v2"], why="test", approval="test", path=self.cfg, approvals_path=self.ap)
        self.assertTrue(AP.log(self.ap).verify()[0])

    def test_expired_and_revoked_grants_do_not_count(self):
        rid = AP.request("CONNECT_EXTERNAL_SERVICE", {"host": "example.org"}, "test", path=self.ap)
        g = AP.grant(rid, "ok, connect example.org (test)", "test", "test", expires_at="2020-01-01T00:00:00Z", path=self.ap)
        self.assertIsNone(AP.valid_grant("CONNECT_EXTERNAL_SERVICE", {"host": "example.org"}, path=self.ap))
        rid2 = AP.request("CONNECT_EXTERNAL_SERVICE", {"host": "example.org"}, "test", path=self.ap)
        g2 = AP.grant(rid2, "ok, connect example.org again (test)", "test", "test", path=self.ap)
        self.assertIsNotNone(AP.valid_grant("CONNECT_EXTERNAL_SERVICE", {"host": "example.org"}, path=self.ap))
        AP.revoke(g2, "no, stop (test)", "test", "test", path=self.ap)
        self.assertIsNone(AP.valid_grant("CONNECT_EXTERNAL_SERVICE", {"host": "example.org"}, path=self.ap))
        self.assertNotEqual(g, g2)

    def test_raised_limit_and_new_host_are_caught(self):
        import shutil
        root = self.d / "repo"
        (root / "bot").mkdir(parents=True)
        (root / "state" / "reality").mkdir(parents=True)
        (root / "tools").mkdir()
        (root / ".github" / "workflows").mkdir(parents=True)
        shutil.copy(Path(__file__).resolve().parent.parent / "bot" / "killswitch.py", root / "bot" / "killswitch.py")
        (root / "state" / "reality" / "approved_limits.json").write_text(json.dumps({"limits": AP.current_limits(root)}))
        (root / "state" / "reality" / "services.json").write_text(json.dumps({"services": [{"host": "data.sec.gov"}], "inference_hosts": ["api.example-llm.com"]}))
        self.assertTrue(AP.check_limits(root, path=self.ap)["ok"])
        ks = root / "bot" / "killswitch.py"
        ks.write_text(ks.read_text().replace("MAX_DRAWDOWN = 0.08", "MAX_DRAWDOWN = 0.12"))      # a loosened kill switch
        r = AP.check_limits(root, path=self.ap)
        self.assertFalse(r["ok"])
        self.assertEqual(r["raised_without_approval"][0]["limit"], "MAX_DRAWDOWN")
        (root / "tools" / "x.py").write_text('URL = "https://www.treasurydirect.gov/TA_WS/securities/upcoming"\n')
        self.assertEqual([h["host"] for h in AP.check_services(root, path=self.ap)["new_hosts"]], ["www.treasurydirect.gov"])
        (root / ".github" / "workflows" / "w.yml").write_text("on:\n  schedule:\n    - cron: '0 * * * *'\nrun: curl https://api.example-llm.com/v1\n")
        self.assertEqual(AP.check_services(root, path=self.ap)["scheduled_inference"], ["w.yml"])

    def test_owner_journal_keeps_words_and_source(self):
        j = self.d / "journal.jsonl"
        with self.assertRaises(ValueError):
            AP.journal_add("risk preference", "", "chat", "test", path=j)
        AP.journal_add("risk preference", "Do not place real-money orders.", "test prompt", "test", path=j)
        self.assertEqual(AP.journal(j)[0]["owner_words"], "Do not place real-money orders.")


# ---------------------------------------------------------------------------------------------- 60 replay
from bot.reality import replay as RP


def _day(base):
    # SYNTHETIC 5-minute bars for 2 Mar 2026: the 09:30-09:45 range is base-1 .. base+1.5, the 09:45 bar closes at
    # base-2 (a break DOWN), then a steady fall of 0.30 a bar
    from datetime import datetime as DT, timedelta as TD, timezone as TZ
    t0 = DT(2026, 3, 2, 14, 30, tzinfo=TZ.utc)
    mv = [(base, base + 1, base - 1, base + 0.5), (base + 0.5, base + 1.5, base - 0.5, base), (base, base + 0.8, base - 0.8, base - 0.4),
          (base - 0.4, base - 0.2, base - 3, base - 2)] + [(base - 2 - 0.3 * i, base - 1.8 - 0.3 * i, base - 3 - 0.3 * i, base - 2.3 - 0.3 * i) for i in range(70)]
    return [{"t": (t0 + TD(minutes=5 * i)).isoformat().replace("+00:00", "Z"), "o": o, "h": h, "l": l, "c": c, "v": 1_000_000}
            for i, (o, h, l, c) in enumerate(mv)]


DEC_AT = "2026-03-02T14:50:00Z"          # the 09:45-09:50 bar has just closed


class Test17ReplayExcludesFutureData(unittest.TestCase):
    def test_future_bars_cannot_change_the_replayed_decision(self):
        spy, qqq = _day(500), _day(400)
        a = RP.replay_orb_pair("SPY", {"SPY": spy, "QQQ": qqq}, DEC_AT, {"SPY": 510.0, "QQQ": 410.0})
        self.assertEqual((a["result"]["side"], a["result"]["stop"], a["result"]["target"]), ("sell", 501.5, 490.5))
        self.assertTrue(a["leak_check"]["ok"])
        self.assertEqual(a["last_bar_used"], "2026-03-02T14:45:00Z")
        crazy = [dict(b, h=b["h"] + 50, c=b["c"] + 40) if b["t"] > DEC_AT else b for b in spy]       # rewrite the future
        b = RP.replay_orb_pair("SPY", {"SPY": crazy, "QQQ": qqq}, DEC_AT, {"SPY": 510.0, "QQQ": 410.0})
        self.assertEqual(a["result"], b["result"])

    def test_before_the_signal_bar_closed_there_is_no_decision(self):
        r = RP.replay_orb_pair("SPY", {"SPY": _day(500), "QQQ": _day(400)}, "2026-03-02T14:49:00Z", {"SPY": 510.0, "QQQ": 410.0})
        self.assertIsNone(r["result"])

    def test_realistic_execution_is_worse_than_idealized(self):
        # short 100 at the 09:45 close (498.00) in the idealized fill; the simulator fills at the next open less
        # 2 bp and impact, and the target 490.50 is a limit (no slippage): 737.18 against 750.00 idealized
        spy = _day(500)
        real = RP.simulate_trade("sell", 100, DEC_AT, 501.5, 490.5, spy)
        ideal = RP.idealized_trade("sell", 100, 498.0, 501.5, 490.5, [b for b in spy if b["t"] >= DEC_AT])
        self.assertAlmostEqual(ideal["pnl"], 750.0)
        self.assertAlmostEqual(real["entry"], 498.0 - 498.0 * 2e-4 - 498.0 * 0.1 * ((498.2 - 497.0) / 498.0 / 2) * 1e-2, places=6)
        self.assertLess(real["pnl"], ideal["pnl"])
        self.assertEqual(real["exit_why"], "target")


class Test18CounterfactualsPreserveOriginals(unittest.TestCase):
    def test_original_decision_untouched_and_new_records_refer_to_it(self):
        import copy
        import hashlib
        dec = {"id": "DT-TEST-1", "decision_ts": DEC_AT, "side": "SHORT", "qty": 100, "version": "orb-pair@v1",
               "instrument": {"ticker": "SPY"}, "planned": {"stop": 501.5, "target": 490.5, "risk_usd": 350.0}, "strategy": "orb-pair"}
        before = copy.deepcopy(dec)
        base = RP.simulate_trade("sell", 100, DEC_AT, 501.5, 490.5, _day(500))
        cal = {"events": [{"at": "2026-03-02T19:00:00Z", "name": "FOMC statement", "kind": "central bank decision"}]}
        cf = RP.counterfactuals(dec, base, _day(500), cal, {"result": {"side": "sell"}})
        self.assertEqual(dec, before)
        self.assertEqual(set(cf), set(RP.COUNTERFACTUALS))
        self.assertTrue(cf["CF4 catalyst restriction"]["skipped"])                     # an FOMC day
        self.assertAlmostEqual(cf["CF1 half size"]["pnl"], base["pnl"] / 2)
        self.assertEqual(cf["CF2 stay in cash"]["pnl"], 0.0)
        d = _tmp()
        journal = d / "journal.jsonl"
        journal.write_text(json.dumps({"id": "DT-TEST-1", "kind": "decision", "data": before}) + "\n")
        h0 = hashlib.sha256(journal.read_bytes()).hexdigest()
        n = RP.record({"rows": [{"decision": "DT-TEST-1", "counterfactuals": cf, "replay": {}, "same_decision": {"same": True}}]}, d / "replays.jsonl")
        self.assertEqual(n, 1)
        self.assertEqual(hashlib.sha256(journal.read_bytes()).hexdigest(), h0)
        from bot.learn.core import Log
        self.assertEqual(Log(d / "replays.jsonl").load()[0]["ref"], "DT-TEST-1")
        self.assertEqual(RP.record({"rows": [{"decision": "DT-TEST-1", "counterfactuals": cf}]}, d / "replays.jsonl"), 0)   # re-run: nothing new


# ---------------------------------------------------------------------------------------------- 62 + integration
from bot.reality import forward as FW


class Test21MissingLiveDataNoFalseClaims(unittest.TestCase):
    def test_missing_or_stale_broker_data_is_blocked(self):
        root = _tmp()
        (root / "state" / "reality").mkdir(parents=True)
        self.assertEqual(FW.live_status("accounting", root)["status"], "BLOCKED")                 # nothing fetched
        acc = root / "state" / "reality" / "accounting.json"
        acc.write_text(json.dumps({"checked_at": "2026-12-04T22:10:00Z", "accounts": {"x (broker history)": {"reconciliation": {"ok": True}}}}))
        self.assertEqual(FW.live_status("accounting", root, at="2026-12-05T16:00:00Z")["status"], "OPERATIONAL")
        self.assertEqual(FW.live_status("accounting", root, at="2026-12-20T16:00:00Z")["status"], "BLOCKED")   # stale
        acc.write_text(json.dumps({"checked_at": "2026-12-04T22:10:00Z", "accounts": {"x (broker history)": {"status": "BLOCKED"}}}))
        self.assertEqual(FW.live_status("accounting", root, at="2026-12-05T16:00:00Z")["status"], "BLOCKED")

    def test_level_e_is_never_claimed_and_readiness_needs_the_owner(self):
        ev = FW.evidence()["strategies"]
        self.assertTrue(all(not v["E"]["have"] and v["highest"] != "E" for v in ev.values()))
        r = FW.readiness()
        auth = next(i for i in r["items"] if i["requirement"] == "Explicit authorization to start the experiment")
        self.assertEqual(auth["status"], "NOT MET")
        self.assertFalse(r["experiment_started"])

    def test_shadow_prediction_validity(self):
        d = _tmp() / "p.jsonl"
        ok = FW.predict("x@v1", "SPY", "2026-03-02T14:50:00Z", {"kind": "direction", "value": "up"}, "2026-03-02T21:00:00Z",
                        {"data_as_of": "2026-03-02T14:50:00Z"}, path=d, recorded_at="2026-03-02T14:51:00Z")
        self.assertTrue(ok["data"]["valid"])
        late = FW.predict("x@v1", "QQQ", "2026-03-02T14:50:00Z", {"kind": "direction", "value": "up"}, "2026-03-02T21:00:00Z",
                          {"data_as_of": "2026-03-02T14:50:00Z"}, path=d, recorded_at="2026-03-02T20:00:00Z")
        self.assertFalse(late["data"]["valid"])                                    # backdated
        r = FW.resolve(ok["id"], {"return": -0.004}, "2026-03-02T21:00:00Z", "test", path=d)
        self.assertEqual(r["data"]["error"], 1.0)                                  # predicted up, it fell
        self.assertAlmostEqual(FW.brier([({"a": 1.0, "b": 0.0}, "a"), ({"a": 0.5, "b": 0.5}, "b")]), (0 + 0.5) / 2)


class Test21bShadowTrials(unittest.TestCase):
    def test_shadow_decision_becomes_a_prediction_then_a_resolution(self):
        # SYNTHETIC journal with one no-trade-mode decision, resolved on the synthetic day of test 17 (target reached)
        d = _tmp()
        (d / "state" / "learn").mkdir(parents=True)
        rec = {"id": "DT-SHADOW-X", "kind": "decision", "recorded_at": "2026-03-02T22:00:00Z",
               "data": {"bot": "day-trader", "version": "orb-pair@v1", "instrument": {"ticker": "SPY"}, "action": "shadow-enter",
                        "shadow": True, "planned": {"side": "sell", "qty": 142, "ref": 498.0, "stop": 501.5, "target": 490.5},
                        "decision_ts": DEC_AT}}
        (d / "state" / "learn" / "journal.jsonl").write_text(json.dumps(rec) + "\n")
        pf = d / "pred.jsonl"
        self.assertEqual(FW.ingest_shadow_decisions(root=d, path=pf)["added"], 1)
        self.assertEqual(FW.ingest_shadow_decisions(root=d, path=pf)["added"], 0)            # once
        fake = lambda api, sym, a, b, **kw: (_day(500), "synthetic")
        self.assertEqual(FW.resolve_shadow(fake, None, path=pf)["resolved"], 1)
        sm = FW.shadow_summary(pf)["by_strategy"]["orb-pair@v1"]
        self.assertEqual((sm["predictions"], sm["valid"], sm["resolved"], sm["target_first"]), (1, 1, 1, 1))
        self.assertGreater(sm["mean_r_simulated"], 0)


class Test24WikilinksValid(unittest.TestCase):
    def test_reality_notes_link_only_to_existing_notes(self):
        import re
        root = Path(__file__).resolve().parent.parent
        names = {p.stem for p in root.rglob("*.md")}
        for f in ("Company/00 - PROJECT REALITY Command Center.md", "Company/00 - Financial Brain Investment Control Center.md"):
            text = (root / f).read_text(encoding="utf-8")
            links = {l.split("|")[0].split("#")[0] for l in re.findall(r"\[\[([^\]]+)\]\]", text)}
            links -= {"Bot docs", "Research", "Decisions", "Evergreen", "Hypotheses", "Trades"}      # category bases (vault)
            missing = sorted(l for l in links if l not in names)
            self.assertEqual(missing, [], f"{f}: {missing}")


class Test25NoSilentOverwrite(unittest.TestCase):
    def test_two_writers_on_one_log_keep_one_chain(self):
        from bot.learn.core import Log
        d = _tmp() / "x.jsonl"
        a, b = Log(d), Log(d)
        a.append("k", "r1", {"v": 1}, "writer a")
        b.load()                                       # b read the file before a wrote again
        a.append("k", "r2", {"v": 2}, "writer a")
        b.append("k", "r3", {"v": 3}, "writer b")      # b notices the file changed and chains to r2
        self.assertFalse(b.append("k", "r2", {"v": 99}, "writer b")[1])     # and does not duplicate r2
        ok, probs = Log(d).verify()
        self.assertTrue(ok, probs)
        self.assertEqual([r["id"] for r in Log(d).load()], ["r1", "r2", "r3"])

    def test_checkpoint_merge_keeps_the_starting_state_and_other_keys(self):
        from bot.reality import notes as N
        d = _tmp() / "cp.json"
        N.write_checkpoint({"starting_state": {"x": 1}, "units": {"55": {"status": "IMPLEMENTED"}}}, d)
        N.write_checkpoint({"starting_state": {"x": 2}, "units": {"56": {"status": "IMPLEMENTED"}}}, d)
        cp = N.load_checkpoint(d)
        self.assertEqual(cp["starting_state"], {"x": 1})                         # frozen
        self.assertEqual(set(cp["units"]), {"55", "56"})                         # merged, nothing dropped


class TestDemos(unittest.TestCase):
    def test_failure_demonstration_detects_contains_and_recovers(self):
        from bot.reality import demos as D
        c = D.demo_c()
        self.assertEqual(c["status"], "TESTED WITH SYNTHETIC DATA")
        self.assertTrue(all(x.get("ledger_intact", True) for x in c["simulated"]))
        self.assertIn("not 20", c["simulated"][0]["contained"])

    def test_void_corrects_without_deleting(self):
        b = L.Book().apply_all([DEP, fill("2026-01-05T15:00:00Z", "AAA", "buy", 10, 100.0, "f1"),
                                dict(fill("2026-01-05T15:00:00Z", "AAA", "buy", 10, 100.0, "f1-copy"), id="t:FILL:f1-copy"),
                                {"type": "VOID", "at": "2026-01-06T00:00:00Z", "ref": "t:FILL:f1-copy", "source_id": "v1",
                                 "reason": "the same fill delivered twice under two ids"}])
        self.assertAlmostEqual(b.positions()["AAA"]["qty"], 10.0)
        with self.assertRaises(L.LedgerError):
            L.Ledger("t", path=_tmp() / "l.jsonl").record({"type": "VOID", "at": "2026-01-06T00:00:00Z", "source_id": "v2"}, "test")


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
