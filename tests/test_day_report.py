"""tools/day_report.py: the owner's daily report says what the records say, and never more."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from tools import day_report as D

DAY = "2026-12-22"
RUN = {"date": DAY, "headline": "Rebalanced on the 2026-11-30 signal: 3 orders.", "signal": {"date": "2026-11-30"},
       "weights_target": {"REIT": 0.36, "CASH": 0.33, "COMMOD": 0.31},
       "problems": ["risk officer (FB46 gate) blocked BUY COMMOD (PDBC, 28,234): Market data valid: bad price"]}
ACC = {"long-term": {"equity": 91900.0, "change": -0.004, "fills": [{"symbol": "VNQ", "side": "buy", "value": 32700.0}]},
       "day-trader": {"equity": 100000.0, "change": 0.0, "fills": []}}


class Report(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root = Path(t.name); (self.root / "state").mkdir()

    def put(self, rel, obj):
        p = self.root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(obj))

    def test_trades_reasons_result_and_what_needs_him(self):
        self.put("state/last_run.json", RUN)
        r = D.build(DAY, ACC, 0.006, [], [], self.root)
        for x in ("One paper trade: bought $32,700 of VNQ", "month-end ranking of 2026-11-30", "S&P 500 (SPY): +0.60%",
                  "-0.40% today, now $91,900 (-8.1% since it started)", "1.0% behind the S&P 500", "The risk check refused to buy commodities"):
            self.assertIn(x, r["text"])
        self.assertEqual(r["trades"], 1)

    def test_a_missed_run_an_unread_account_and_an_unknown_market_are_said(self):
        self.put("state/last_run.json", {**RUN, "date": "2026-12-21"})
        r = D.build(DAY, {}, None, ["I couldn't read the day trader's account (HTTP 401)"], ["Titan"], self.root)
        for x in ("I couldn't read the paper accounts", "No, none of the bots ran", "Nothing: no research job ran today",
                  "S&P 500 (SPY): unknown", "Jobs that failed today: Titan", "HTTP 401"):
            self.assertIn(x, r["text"])
        self.assertNotIn("Rebalanced", r["text"])

    def test_stops_are_reported(self):
        self.put("state/halt.json", {"halted": True})
        self.assertIn("The day trader's kill switch is on", D.build(DAY, ACC, 0.0, [], [], self.root)["text"])

    def test_the_accounts_are_only_read_and_no_account_number_leaves(self):
        seen = []

        class Fake:
            def account_summary(self): return {"equity": "100", "last_equity": "99"}

            def get(self, host, path, params=None):
                seen.append(path)
                if "snapshots" in path:
                    return {"SPY": {"dailyBar": {"t": f"{DAY}T05:00:00Z", "c": 101}, "prevDailyBar": {"c": 100}}}
                return [{"symbol": "VNQ", "side": "buy", "filled_qty": "2", "filled_avg_price": "95", "account": "PA1234567"},
                        {"symbol": "X", "side": "buy", "filled_qty": "0", "filled_avg_price": None}]
        acc, spx, problems = D.read_accounts(DAY, {"long-term": Fake()})
        self.assertEqual((acc["long-term"]["fills"], round(spx, 4)), ([{"symbol": "VNQ", "side": "buy", "value": 190.0}], 0.01))
        self.assertEqual(len(problems), 2)                       # the two accounts without keys are named
        self.assertNotRegex(json.dumps(D.build(DAY, acc, spx, problems, [], self.root)), r"PA\d{7}")
        src = Path(D.__file__).read_text()
        self.assertIsNone(re.search(r"\"(POST|DELETE|PATCH)\"", src))

    def test_the_note_and_the_message_are_saved(self):
        r = D.build(DAY, ACC, 0.0, [], [], self.root)
        p = D.write(r, self.root)
        self.assertIn(r["text"], p.read_text())
        self.assertEqual(json.loads((self.root / "state/day_report.json").read_text())["date"], DAY)


class TheThreeLines(unittest.TestCase):
    """His request, 22 Dec 2026: open with did it run, what changed, what needs you."""
    setUp, put = Report.setUp, Report.put

    def ran(self, trade=DAY, morning=DAY, close=DAY, themes=DAY):
        self.put("state/last_run.json", {**RUN, "date": trade})
        self.put("state/daytrade_live.json", {"last_morning": morning, "last_close": close})
        self.put("state/firm/themes_live.json", {"history": [{"date": themes}]})

    def test_they_come_first_in_his_order(self):
        self.ran()
        r = D.build(DAY, ACC, 0.006, [], [], self.root)
        self.assertEqual(r["text"].splitlines()[:3], [f"- {x}" for x in r["short"]])
        for line, start in zip(r["short"], ("**Did it run?** Yes, all three bots ran.", "**What changed?** One paper trade: bought $32,700 of VNQ.",
                                            "**What needs you?** Nothing.")):
            self.assertTrue(line.startswith(start), line)

    def test_a_bot_that_missed_its_session_is_named(self):
        self.ran(morning="2026-12-21", themes="2026-12-11")
        self.assertEqual(D.did_it_run(DAY, self.root), "Partly. The long-term bot and the day trader's afternoon session ran. "
                                                       "The day trader's morning session and the theme baskets didn't.")

    def test_a_half_day_is_not_a_miss_for_the_day_trader(self):
        day = "2026-12-24"
        self.put("state/reality/calendar.json", {"sessions": [{"date": "2026-12-23", "close": "16:00"}, {"date": day, "close": "13:00"},
                                                              {"date": "2026-12-28", "close": "16:00"}]})
        self.ran(trade=day, themes=day)
        self.assertEqual(D.did_it_run(day, self.root), "Yes. The long-term bot and the theme baskets ran. The day trader sits out half days.")
        self.ran(themes=day)
        self.assertEqual(D.did_it_run(day, self.root), "Partly. The long-term bot didn't run. The day trader sits out half days.")

    def test_only_what_he_alone_can_do_is_asked_of_him(self):
        self.ran()
        r = D.build(DAY, ACC, 0.0, ["I couldn't read the day trader's account (URLError)"], ["Titan"], self.root)
        self.assertEqual((r["needs_owner"], len(r["problems"])), ([], 3))          # with the refused order of RUN
        self.assertIn("Nothing. 3 problems for Claude to look at", r["short"][2])
        self.put("state/halt.json", {"halted": True})
        r = D.build(DAY, ACC, 0.0, ["I have no working keys for the theme baskets"], [], self.root)
        self.assertIn("I have no working keys for the theme baskets. The day trader's kill switch is on.", r["short"][2])

    def test_the_fair_figure_comes_before_the_brokers(self):
        self.put("state/distributions.json", {"entries": [{"symbol": "PDBC", "ex_date": "2026-12-03", "amount": 5746.87}]})
        t = D.build(DAY, ACC, 0.0, [], [], self.root)["text"]
        self.assertIn("now $97,647 (-2.4% since it started)", t)
        self.assertLess(t.index("$97,647"), t.index("the broker shows $91,900"))


if __name__ == "__main__":
    unittest.main()
