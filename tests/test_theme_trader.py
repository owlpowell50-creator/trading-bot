import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bot import theme_trader as t


class Fake:
    def __init__(self, positions=None, acct="PA123"):
        self.pos, self.acct, self.sent = positions or [], acct, []

    def __call__(self, method, path, body=None, host=None):
        if path.startswith("/v2/stocks/snapshots"):
            syms = path.split("symbols=")[1].split("&")[0].split(",")
            return {s: {"latestTrade": {"p": 100.0}} for s in syms}
        if path.startswith("/v2/calendar"):
            return [{"date": "2026-12-31"}]
        if path == "/v2/account":
            return {"account_number": self.acct, "equity": "100000"}
        if path == "/v2/positions":
            return self.pos
        if path == "/v2/orders":
            self.sent.append(body)
            return {"id": str(len(self.sent))}
        raise AssertionError(path)


class ThemeTrader(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.p = [mock.patch.object(t, "STATE", d / "s.json"), mock.patch.object(t, "NOTE", d / "n.md")]
        for x in self.p:
            x.start()

    def tearDown(self):
        for x in self.p:
            x.stop()

    def test_target_is_twenty_percent_per_basket(self):
        w = t.target()
        self.assertAlmostEqual(sum(w.values()), 1.0)
        self.assertAlmostEqual(w["GEV"], 0.2 / len(t.themes.BASKETS["T4-us-grid"]))

    def test_first_run_buys_every_name_on_paper(self):
        f = Fake()
        row = t.run("2026-12-10", http=f)
        self.assertTrue(row["rebalanced"])
        self.assertEqual(len(f.sent), len(t.target()))
        self.assertTrue(all(o["side"] == "buy" for o in f.sent))

    def test_no_orders_mid_month(self):
        t.run("2026-12-10", http=Fake())
        f = Fake(positions=[{"symbol": s, "market_value": str(w * 100000)} for s, w in t.target().items()])
        t.run("2026-12-11", http=f)
        self.assertEqual(f.sent, [])

    def test_a_second_run_the_same_day_reuses_the_order_ids_so_the_broker_refuses_it(self):
        ids = []
        for _ in range(2):
            f = Fake()                                  # the account still looks empty: the first orders are not filled yet
            t.run("2026-12-31", http=f)
            ids.append(sorted(o["client_order_id"] for o in f.sent))
        self.assertEqual(ids[0], ids[1])
        self.assertEqual(len(set(ids[0])), len(t.target()))
        self.assertTrue(all(i.startswith("themes-20261231-") for i in ids[0]))

    def test_month_end_asks_for_a_date_that_exists(self):
        for day, last in (("2027-02-26", "2027-02-28"), ("2027-04-30", "2027-04-30"), ("2028-02-29", "2028-02-29")):
            asked = []
            t.month_end_today(lambda m, p: asked.append(p) or [{"date": day}], day)
            self.assertIn(f"end={last}", asked[0])

    def test_a_missed_month_end_is_made_up_once_on_the_next_run(self):
        class Cal(Fake):
            def __call__(self, method, path, body=None, host=None):
                if path.startswith("/v2/calendar"):
                    return [{"date": {"2026-11": "2026-11-30", "2026-12": "2026-12-31", "2027-01": "2027-01-29"}[path[-10:-3]]}]
                return super().__call__(method, path, body, host)
        t.run("2026-12-10", http=Cal())
        self.assertFalse(t.run("2026-12-30", http=Cal())["rebalanced"])
        self.assertTrue(t.run("2027-01-04", http=Cal())["rebalanced"])        # nothing ran on 31 December
        self.assertFalse(t.run("2027-01-05", http=Cal())["rebalanced"])

    def test_a_fall_to_the_limit_pauses_the_account(self):
        class Down(Fake):
            eq = "100000"

            def __call__(self, method, path, body=None, host=None):
                r = super().__call__(method, path, body, host)
                return dict(r, equity=self.eq) if path == "/v2/account" else r
        t.run("2026-12-10", http=Down())
        f = Down()
        f.eq = "76000"                                                       # 24% down: still trades at month end
        self.assertTrue(t.run("2026-12-31", http=f)["rebalanced"])
        f = Down()
        f.eq = "75000"                                                       # 25% down
        row = t.run("2026-12-31", http=f)
        self.assertEqual((row["rebalanced"], f.sent), (False, []))
        self.assertIn("25.0% below its best value", row["paused"])
        self.assertIn("> [!danger] Paused", t.NOTE.read_text())
        f = Down()                                                           # back at $100,000: still the owner's to resume
        self.assertTrue(t.run("2027-01-29", http=f)["paused"])
        self.assertEqual(f.sent, [])

    def test_refused_orders_are_counted_and_shown(self):
        class Refuse(Fake):
            def __call__(self, method, path, body=None, host=None):
                if path == "/v2/orders" and body["symbol"] == "GEV":
                    raise RuntimeError("Alpaca POST /v2/orders: HTTP 422")
                return super().__call__(method, path, body, host)
        self.assertEqual(t.run("2026-12-10", http=Refuse())["failed_orders"], 1)
        self.assertIn("orders were refused on 2026-12-10: GEV", t.NOTE.read_text())

    def test_refuses_other_bots_account_and_keys(self):
        with self.assertRaises(RuntimeError):
            t.check_account(Fake(positions=[{"symbol": "SGOV", "market_value": "1"}]))
        with self.assertRaises(RuntimeError):
            t.check_account(Fake(acct="123"))
        with mock.patch.dict(os.environ, {"THEMES_APCA_KEY_ID": "K", "THEMES_APCA_SECRET_KEY": "S", "APCA_API_KEY_ID": "K"}):
            with self.assertRaises(RuntimeError):
                t.keys()


if __name__ == "__main__":
    unittest.main()
