"""Index rebalancing research (tools/indexrebal, PLAYBOOK section 41)."""
import ast
import random
import unittest
from datetime import date, timedelta
from pathlib import Path

from tools.indexrebal import calendar as CAL, events_bt as EB, match, wiki
from tools.indexrebal.rules import IDS, load

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures" / "indexrebal_changes.wikitext"


def _days(start="2006-01-02", n=1600):
    d, out = date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _closes(days, syms, seed=5):
    rng = random.Random(seed)
    out = {}
    for s in syms:
        x, col = 100.0, []
        for _ in days:
            x *= 1 + (0.00005 if s == "BIL" else rng.gauss(0.0003, 0.012))
            col.append(x)
        out[s] = col
    return out


class Wiki(unittest.TestCase):
    def setUp(self):
        self.rows = wiki.parse(FIX.read_text())

    def test_rows_fields_and_announcement_dates(self):
        self.assertEqual(len(self.rows), 6)
        r = self.rows[0]
        self.assertEqual((r["effective"], r["added_ticker"], r["removed_ticker"], r["announced"]),
                         ("2026-12-04", "RKT", "TECH", "2026-12-01"))
        self.assertEqual(r["added_name"], "Rocket Companies")
        self.assertEqual(r["reason"], "Merck KGaA acquired Bio-Techne.")       # link label, not the target
        self.assertEqual(r["kind"], "corporate action")

    def test_named_references_and_dates_from_urls(self):
        twlo, ctva = self.rows[1], self.rows[2]
        self.assertEqual(twlo["announced"], "2026-10-01")                    # press.spglobal.com/2026-10-01-...
        self.assertEqual(twlo["announced_from"], "release date in URL")
        self.assertEqual(ctva["announced"], "2026-10-01")                    # <ref name=":1" /> reused
        self.assertEqual(ctva["added_ticker"], "")
        self.assertEqual(ctva["kind"], "market cap")

    def test_old_style_double_pipe_rows(self):
        anss = self.rows[4]
        self.assertEqual((anss["effective"], anss["added_ticker"], anss["removed_ticker"], anss["announced"]),
                         ("2017-06-19", "ANSS", "R", "2017-06-09"))

    def test_a_citation_dated_after_the_change_is_not_an_announcement(self):
        old = self.rows[5]
        self.assertEqual(old["announced"], "")
        self.assertTrue(old["announced_from"].startswith("rejected"))

    def test_dates(self):
        self.assertEqual(wiki.parse_date("June 9, 2017"), "2017-06-09")
        self.assertEqual(wiki.parse_date("9 June 2017"), "2017-06-09")
        self.assertEqual(wiki.parse_date("2017-06-09"), "2017-06-09")
        self.assertIsNone(wiki.parse_date("sometime"))


class Calendar(unittest.TestCase):
    def test_russell_dates_follow_the_published_rule(self):
        known = {2007: "2007-06-22", 2012: "2012-06-22", 2013: "2013-06-28", 2018: "2018-06-22", 2019: "2019-06-28",
                 2020: "2020-06-26", 2023: "2023-06-23", 2024: "2024-06-28", 2025: "2025-06-27", 2026: "2026-06-26"}
        for y, d in known.items():
            self.assertEqual(CAL.russell_recon(y).isoformat(), d, y)

    def test_quarterly_third_friday_and_effective_monday(self):
        self.assertEqual(CAL.sp_quarterly(2025, 12).isoformat(), "2025-12-19")
        days = _days("2017-01-02", 400)
        self.assertTrue(CAL.is_quarterly_effective("2017-06-19", days))     # Monday after 16 June 2017
        self.assertFalse(CAL.is_quarterly_effective("2017-06-20", days))
        with self.assertRaises(ValueError):
            CAL.sp_quarterly(2025, 5)
        self.assertTrue(CAL.is_quarterly_friday("2009-12-18"))
        self.assertFalse(CAL.is_quarterly_friday("2009-12-11"))


class Matching(unittest.TestCase):
    def test_same_company(self):
        self.assertTrue(match.same_company("Align Technology", "Align Technology, Inc."))
        self.assertTrue(match.same_company("Everest Re", "Everest Group, Ltd."))
        self.assertFalse(match.same_company("Ryder System", "Rocket Companies, Inc."))
        self.assertFalse(match.same_company("Teradata", None))
        self.assertFalse(match.same_company("American Airlines Group", "American Express Company"))
        self.assertTrue(match.same_company("Google", "Alphabet Inc."))              # renamed, same listing (ALIASES)
        self.assertTrue(match.same_company("VF Corporation", "V.F. Corporation"))

    def test_a_reused_ticker_is_refused(self):
        syms = {"RE": {"long_name": "Some Other Company Inc.", "days": 500, "first": "2000-01-03", "last": "2026-12-01"}}
        m = match.pick("RE", "Everest Re", "2017-01-01", "2017-07-01", syms, [])
        self.assertIsNone(m["symbol"])
        self.assertIn("ticker reused", m["why"])

    def test_today_ticker_is_used_when_the_name_matches(self):
        syms = {"RE": {"error": "404"},
                "EG": {"long_name": "Everest Group, Ltd.", "days": 5000, "first": "1995-01-03", "last": "2026-12-01"}}
        m = match.pick("RE", "Everest Re", "2017-01-01", "2017-07-01", syms,
                       [{"symbol": "EG", "name": "Everest Group", "date_added": "2017-06-19", "cik": "1"}])
        self.assertEqual(m["symbol"], "EG")


class StockTrack(unittest.TestCase):
    def setUp(self):
        self.days = _days("2010-01-04", 120)
        n = len(self.days)
        self.spy = [100.0] * n
        self.bil = [100.0] * n
        c = [50.0] * n
        c[60] = 55.0                     # +10% on day 60, held from day 58's open
        c[61:] = [55.0] * (n - 61)
        o = list(c)
        self.px = {"AAA": {"open": o, "close": c, "dollar_volume": [1e9] * n}}

    def test_no_trades_is_spy_capped_plus_cash(self):
        spy = [100 * (1.001 ** k) for k in range(len(self.days))]
        t = EB.track([], self.px, spy, spy, self.bil, self.days)
        self.assertAlmostEqual(t["returns"][5], 0.8 * 0.001, places=5)
        self.assertTrue(all(w["SPY"] <= EB.SPY_CAP + EB.SPY_BAND + 1e-9 for w in t["weights"]))
        self.assertEqual(sum(t["costs"]), 0.0)

    def test_event_gain_and_costs(self):
        tr = [{"symbol": "AAA", "id": "x", "enter_i": 58, "enter_at": "open", "exit_i": 62, "auction_entry": False, "auction_exit": True}]
        t = EB.track(tr, self.px, self.spy, self.spy, self.bil, self.days)
        total = 1.0
        for r in t["returns"]:
            total *= 1 + r
        gain = EB.POSITION_CAP * 0.10
        cost_in = EB.POSITION_CAP * EB.STOCK_BPS / 1e4
        cost_out = EB.POSITION_CAP * 1.1 * (EB.STOCK_BPS + EB.AUCTION_BPS) / 1e4
        self.assertAlmostEqual(total - 1, gain - cost_in - cost_out, delta=2e-4)
        self.assertEqual(len(t["trades"]), 1)
        self.assertEqual(t["trades"][0]["exit"], self.days[62])

    def test_no_return_before_entry(self):
        """A price move before the entry day does not reach the track (no look-ahead in the accounting)."""
        c = list(self.px["AAA"]["close"])
        c[40] = 80.0
        px = {"AAA": {"open": c, "close": c, "dollar_volume": [1e9] * len(c)}}
        tr = [{"symbol": "AAA", "id": "x", "enter_i": 58, "enter_at": "open", "exit_i": 62, "auction_entry": False, "auction_exit": True}]
        a = EB.track(tr, self.px, self.spy, self.spy, self.bil, self.days)
        b = EB.track(tr, px, self.spy, self.spy, self.bil, self.days)
        self.assertEqual(a["returns"][:57], b["returns"][:57])

    def test_trade_selection_uses_the_release_and_the_auction_day(self):
        n = len(self.days)
        px = {"AAA": {"open": [50.0] * n, "close": [50.0] * n, "dollar_volume": [1e9] * n}}
        evs = [{"side": "added", "symbol": "AAA", "id": "a", "ann_i": 50, "last_i": 55, "eff_i": 56, "quarterly": False, "kind": "market cap"},
               {"side": "added", "symbol": "AAA", "id": "b", "ann_i": None, "last_i": 70, "eff_i": 71, "quarterly": False, "kind": "market cap"},
               {"side": "removed", "symbol": "AAA", "id": "c", "ann_i": 80, "last_i": 85, "eff_i": 86, "quarterly": True, "kind": "market cap"},
               {"side": "removed", "symbol": "AAA", "id": "d", "ann_i": 90, "last_i": 95, "eff_i": 96, "quarterly": True, "kind": "corporate action"}]
        add = EB.trades_add(evs, px, {"entry": "open", "which": "all"})
        self.assertEqual([(t["id"], t["enter_i"], t["exit_i"]) for t in add], [("a", 50, 55)])
        self.assertEqual(EB.trades_add(evs, px, {"entry": "open", "which": "quarterly"}), [])
        dl = EB.trades_del(evs, px, {"hold": 10, "which": "all"}, n)
        self.assertEqual([(t["id"], t["enter_i"], t["exit_i"]) for t in dl], [("c", 85, 95)])   # acquisitions are not index effects

    def test_illiquid_stocks_are_skipped(self):
        n = len(self.days)
        px = {"AAA": {"open": [50.0] * n, "close": [50.0] * n, "dollar_volume": [1e6] * n}}
        evs = [{"side": "added", "symbol": "AAA", "id": "a", "ann_i": 50, "last_i": 55, "eff_i": 56, "quarterly": False, "kind": "x"}]
        self.assertEqual(EB.trades_add(evs, px, {"entry": "open", "which": "all"}), [])


class EtfRules(unittest.TestCase):
    def test_no_look_ahead_in_prices(self):
        """Targets at day i are unchanged when every later price is removed (the calendar of scheduled dates is
        published in advance, so the trading-day list itself stays whole)."""
        days = _days("2006-01-02", 1600)
        closes = _closes(days, ["SPY", "IWM", "IEF", "BIL"])
        for sid in IDS:
            m = load(sid)
            full = m.targets(closes, days, m.PARAMS)
            for i in (300, 610, 900, 1200, 1500):
                cut = {s: c[:i + 1] + [None] * (len(days) - i - 1) for s, c in closes.items()}
                self.assertEqual(full[i], m.targets(cut, days, m.PARAMS)[i], f"{sid} day {i}")

    def test_russell_window(self):
        days = _days("2010-01-04", 300)
        m = load("russell_runup")
        t = m.targets(_closes(days, ["SPY", "IWM"]), days, {"days_before": 5})
        r = days.index("2010-06-25")
        self.assertEqual(t[r - 6], {"SPY": 1.0})
        self.assertEqual(t[r - 5], {"IWM": 1.0})
        self.assertEqual(t[r - 1], {"IWM": 1.0})
        self.assertEqual(t[r], {"SPY": 1.0})

    def test_month_end_switches_only_when_stocks_are_ahead(self):
        days = _days("2010-01-04", 80)
        n = len(days)
        spy = [100 * (1.002 ** k) for k in range(n)]
        ief = [100.0] * n
        m = load("month_end_flows")
        t = m.targets({"SPY": spy, "IEF": ief}, days, {"days_left": 2, "gap": 0.02})
        feb_end = max(i for i, d in enumerate(days) if d[:7] == "2010-02")
        self.assertEqual(t[feb_end - 2], {"IEF": 1.0})
        self.assertEqual(t[feb_end], {"SPY": 1.0})
        t2 = m.targets({"SPY": ief, "IEF": spy}, days, {"days_left": 2, "gap": 0.02})
        self.assertTrue(all(x == {"SPY": 1.0} for x in t2))


class Safety(unittest.TestCase):
    def test_no_order_or_broker_code(self):
        bad = ("submit_order", "alpaca", "place_order", "cancel_order", "robinhood", "strategy_config", "off_switch", "halt.json")
        for p in (ROOT / "tools" / "indexrebal").rglob("*.py"):
            src = p.read_text().lower()
            ast.parse(src)
            for b in bad:
                self.assertNotIn(b, src, f"{p.name} mentions {b}")

    def test_prices_are_never_committed(self):
        self.assertIn("data/indexrebal/cache/", (ROOT / ".gitignore").read_text())


if __name__ == "__main__":
    unittest.main()
