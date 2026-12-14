"""Tests of the merger-arbitrage research tool (tools/mergerarb). Standard library; no network."""
from __future__ import annotations

import copy
import gzip
import json
import unittest
from pathlib import Path

from tools.mergerarb import deals as DL
from tools.mergerarb import parse as P
from tools.mergerarb import rules as R
from tools.mergerarb import sim as SIM

ROOT = Path(__file__).resolve().parents[1]

PROXY = ('Dear Stockholder: On March 3, 2019, Acme Corp. entered into an Agreement and Plan of Merger with Big Parent Inc. '
         'If the merger is completed, each share of our common stock will be converted into the right to receive $23.50 in '
         'cash, without interest. Our common stock is listed on the NYSE under the symbol "ACME". Parent common stock '
         'trades on Nasdaq under the symbol "BIGP". We currently expect the merger to close in the second quarter of 2019, '
         'subject to receipt of approval of the European Commission. The merger is not subject to any financing condition. '
         'The termination fee is $45.0 million. As of the record date there were 41,234,567 shares of common stock '
         'outstanding. The board recommends that you vote "FOR" the merger.')


class TestParse(unittest.TestCase):
    def test_cash_deal(self):
        c = P.consideration(PROXY)
        self.assertEqual((c["type"], c["cash"], c["ratio"]), ("cash", 23.5, None))

    def test_fee_in_millions_is_not_the_price(self):
        c = P.consideration("The right to receive $12.00 in cash. A termination fee of $45.00 million in cash. "
                            "converted into the right to receive $12.00 in cash")
        self.assertEqual(c["cash"], 12.0)

    def test_mixed_and_stock(self):
        s = ("each share of Target common stock will be converted into the right to receive 0.4512 shares of Buyer "
             "Holdings, Inc. common stock and $5.00 in cash. Holders will receive 0.4512 shares of Buyer Holdings, Inc. "
             "common stock")
        c = P.consideration(s)
        self.assertEqual((c["type"], c["cash"], c["ratio"]), ("mixed", 5.0, 0.4512))
        self.assertIn("Buyer Holdings", c["acquirer_name_in_ratio"])
        st = P.consideration("each share will be converted into the right to receive 1.2500 shares of Parentco Inc. "
                             "common stock. the right to receive 1.2500 shares of Parentco Inc. common stock")
        self.assertEqual((st["type"], st["ratio"]), ("stock", 1.25))

    def test_nothing_found(self):
        self.assertIsNone(P.consideration("An annual meeting to elect directors.")["type"])

    def test_tickers_pick_own(self):
        m = P.tickers(PROXY)
        self.assertEqual(P.pick_ticker(m, "ACME CORP", "Big Parent Inc"), "ACME")
        self.assertEqual(P.pick_ticker(m, "Big Parent Inc", "ACME CORP", own_doc=False), "BIGP")

    def test_expected_close(self):
        self.assertEqual(P.expected_close(PROXY, "2019-03-20")["date"], "2019-06-30")
        self.assertEqual(P.expected_close("We expect the merger to be completed in the second half of 2020.",
                                          "2020-02-01")["date"], "2020-12-31")
        self.assertEqual(P.expected_close("The Offer will expire at one minute after 11:59 p.m., New York City time, on "
                                          "Friday, May 17, 2019, unless extended.", "2019-04-18")["date"], "2019-05-17")
        # a stale period (before the filing) is ignored
        self.assertIsNone(P.expected_close("We expected the merger to close in the first quarter of 2018.", "2019-01-10")["date"])

    def test_shares_and_flags(self):
        self.assertEqual(P.shares_outstanding(PROXY), 41234567)
        f = P.flags(PROXY)
        self.assertEqual(f["regulators"], ["eu_commission"])
        self.assertFalse(f["financing_condition"])
        self.assertTrue(f["no_financing_condition_stated"])
        self.assertFalse(f["regulatory_high"])
        g = P.flags("approval from the State Administration for Market Regulation of China is a condition")
        self.assertTrue(g["regulatory_high"])
        h = P.flags("The board recommends that you reject the offer and not tender your shares.")
        self.assertTrue(h["hostile_or_unsolicited"])
        k = P.flags("the board considered unsolicited proposals. The board recommends that you vote FOR the merger.")
        self.assertFalse(k["hostile_or_unsolicited"])

    def test_price_change_and_termination(self):
        pc = P.price_change("Parent agreed to increase the Offer Price from $20.00 to $22.50 per Share")
        self.assertEqual((pc["direction"], pc["to"]), ("up", 22.5))
        self.assertTrue(P.merger_termination("On June 1, the Company terminated the Agreement and Plan of Merger dated"))
        self.assertFalse(P.merger_termination("In connection with the closing, the Company terminated its Credit Agreement."))

    def test_html_to_text(self):
        self.assertEqual(P.html_to_text("<p>A&amp;B&nbsp;<b>$1.00</b></p><script>x</script>"), "A&B $1.00")


def f8k(date, items, acc=None, form="8-K"):
    return {"form": form, "filingDate": date, "items": items, "accessionNumber": acc or f"acc-{date}-{items}",
            "primaryDocument": "d.htm"}


class TestDeals(unittest.TestCase):
    def test_episodes(self):
        rows = [{"cik": 1, "accession": "a", "date": "2019-01-01", "form": "PREM14A"},
                {"cik": 1, "accession": "b", "date": "2019-02-01", "form": "DEFM14A"},
                {"cik": 1, "accession": "b", "date": "2019-02-01", "form": "DEFM14A"},
                {"cik": 1, "accession": "c", "date": "2021-01-01", "form": "PREM14A"}]
        eps = DL.episodes(rows)
        self.assertEqual([len(e) for e in eps[1]], [2, 1])

    def test_outcomes(self):
        yes = lambda f: True  # noqa: E731
        no = lambda f: False  # noqa: E731
        comp = [f8k("2019-05-01", "2.01,3.01,5.01")]
        self.assertEqual(DL.outcome(comp, "2019-02-01", "2026-12-01", yes)["status"], "completed")
        brk = [f8k("2019-04-01", "1.02"), f8k("2020-08-01", "", form="10-Q")]
        self.assertEqual(DL.outcome(brk, "2019-02-01", "2026-12-01", yes)["status"], "broken")
        # a 1.02 that is not about the merger (a credit agreement) is not a break
        self.assertEqual(DL.outcome(brk, "2019-02-01", "2026-12-01", no)["status"], "broken_inferred")
        topped = [f8k("2019-04-01", "1.02"), f8k("2019-09-01", "2.01,5.01")]
        self.assertEqual(DL.outcome(topped, "2019-02-01", "2026-12-01", yes)["status"], "terminated_then_acquired")
        self.assertEqual(DL.outcome([], "2026-06-01", "2026-12-01", yes)["status"], "pending")
        self.assertEqual(DL.outcome([], "2019-06-01", "2026-12-01", yes)["status"], "unknown")
        # the 1.02 filed WITH the completion (a credit agreement ended at closing) is the completion
        same = [f8k("2019-05-01", "1.02,2.01,3.01,5.01")]
        self.assertEqual(DL.outcome(same, "2019-02-01", "2026-12-01", yes)["status"], "completed")

    def test_outcome_edge_cases(self):
        yes = lambda f: True  # noqa: E731
        # item 2.01 alone is a divestiture, not the target being acquired
        self.assertNotEqual(DL.outcome([f8k("2019-05-01", "2.01")], "2019-02-01", "2026-12-01", yes)["status"], "completed")
        # a change of control three years later is a different transaction
        late = DL.outcome([f8k("2022-05-01", "5.01")], "2019-02-01", "2026-12-01", yes, expected_close="2019-06-30")
        self.assertEqual(late["status"], "completed_late")
        # a long regulatory review inside expected close + 365 days is still a completion
        ok = DL.outcome([f8k("2020-09-01", "2.01,3.01,5.01")], "2019-02-01", "2026-12-01", yes, expected_close="2020-06-30")
        self.assertEqual(ok["status"], "completed")
        # a news 8-K (item 8.01) can carry the termination
        brk = DL.outcome([f8k("2019-04-01", "8.01,9.01"), f8k("2020-08-01", "", form="10-Q")], "2019-02-01", "2026-12-01", yes)
        self.assertEqual(brk["status"], "broken")

    def test_second_bidder_is_a_new_deal(self):
        rows = [{"cik": 2, "accession": "a", "date": "2017-09-01", "form": "PREM14A"},
                {"cik": 2, "accession": "b", "date": "2017-10-01", "form": "DEFM14A"},
                {"cik": 2, "accession": "c", "date": "2019-01-10", "form": "PREM14A"}]
        self.assertEqual([len(e) for e in DL.episodes(rows)[2]], [2, 1])

    def test_resolicitation_is_one_deal(self):
        mk = lambda t0, cash, end: {"target_cik": 9, "first_filing": {"date": t0, "form": "PREM14A", "accession": t0},  # noqa: E731
                                    "terms": {"cash": cash}, "outcome": {"status": "completed", "date": end},
                                    "excluded": [], "renegotiated": None}
        a, b = mk("2019-12-18", 135.0, "2021-01-07"), mk("2020-11-16", 131.5, "2021-01-07")
        DL.merge_resolicitations([a, b])
        self.assertEqual((a["renegotiated"]["direction"], a["renegotiated"]["to"]), ("down", 131.5))
        self.assertTrue(b["excluded"])
        c, d = mk("2017-01-01", 10.0, "2017-06-01"), mk("2018-01-01", 12.0, "2018-06-01")
        DL.merge_resolicitations([c, d])
        self.assertEqual((c["renegotiated"], d["excluded"]), (None, []))

    def test_announcement(self):
        fl = [f8k("2018-12-01", "1.01"), f8k("2019-01-05", "1.01"), {"form": "425", "filingDate": "2019-01-04"}]
        self.assertEqual(DL.announcement(fl, "2019-02-01")["date"], "2018-12-01")
        self.assertEqual(DL.announcement(fl[1:], "2019-02-01")["date"], "2019-01-04")
        self.assertEqual(DL.announcement(fl[:2], "2019-02-01")["date"], "2018-12-01")
        self.assertEqual(DL.announcement([], "2019-02-01")["date"], "2019-02-01")

    def test_build_deal_uses_first_filing_terms(self):
        sub = {"cik": 7, "name": "ACME CORP", "sic": "3570", "tickers": [], "filings": [
            {"accessionNumber": "A1", "filingDate": "2019-03-20", "form": "PREM14A", "items": "", "primaryDocument": "p.htm"},
            {"accessionNumber": "A2", "filingDate": "2019-04-20", "form": "DEFM14A", "items": "", "primaryDocument": "d.htm"},
            f8k("2019-03-04", "1.01"), f8k("2019-06-20", "2.01,5.01")]}
        docs = {"A1": PROXY, "A2": PROXY.replace("$23.50", "$25.00")}
        d = DL.build_deal([{"cik": 7, "accession": "A1", "date": "2019-03-20", "form": "PREM14A"}], sub,
                          lambda c, a, p: docs.get(a), "2026-12-01")
        self.assertEqual(d["terms_first"]["cash"], 23.5)
        self.assertEqual(d["terms"]["cash"], 25.0)
        self.assertEqual(d["renegotiated"]["direction"], "up")
        self.assertEqual(d["target_ticker"], "ACME")
        self.assertEqual(d["outcome"]["status"], "completed")
        self.assertEqual(d["announcement"]["date"], "2019-03-04")
        self.assertEqual(d["excluded"], [])

    def test_header(self):
        h = DL.parse_header("FILED BY: COMPANY DATA: COMPANY CONFORMED NAME: BIG PARENT INC CENTRAL INDEX KEY: 0000012345 ")
        self.assertEqual(h, {"filed_by_name": "BIG PARENT INC", "filed_by_cik": 12345})


def synth(n=300, deals=None):
    days = [f"D{i:04d}" for i in range(n)]
    cash = [None] + [0.0001] * (n - 1)
    return days, cash, deals or []


def cash_panel(pid, signal_i, cash=20.0, entry_px=19.0, unaffected=15.0, n=300, break_at=None, complete_at=None,
               exp_close_i=None, vol=1e6, outcome="completed"):
    close, ret, dvol = [], [], []
    px = unaffected
    for i in range(n):
        if i < signal_i - 30:
            px = unaffected
        elif i <= signal_i:
            px = entry_px
        else:
            px = px + (cash - px) * 0.01
        if break_at is not None and i >= break_at:
            px = unaffected * 0.9
        if complete_at is not None and i > complete_at:
            close.append(None); ret.append(None); dvol.append(None)
            continue
        ret.append(px / close[-1] - 1 if close and close[-1] else None)
        close.append(px)
        dvol.append(px * vol)
    return {"id": pid, "kind": "cash", "signal_i": signal_i, "i0": 0, "close": close, "ret": ret, "dvol": dvol,
            "cash": cash, "unaffected": unaffected, "exp_close_i": exp_close_i, "term_i": break_at,
            "last_i": complete_at, "equity_value": None, "flags": {}, "outcome": outcome}


PRM = {"min_spread": 0.005, "max_spread": 0.25, "reg": "all", "min_adv": 2e6}


class TestSim(unittest.TestCase):
    def test_grid_is_counted(self):
        self.assertEqual(len(R.grid_points()), 16)
        self.assertIn(R.PARAMS, R.grid_points())

    def test_completed_deal_earns_spread(self):
        days, cash, _ = synth()
        p = cash_panel("a", 50, complete_at=150)
        res = SIM.simulate(days, cash, [p], PRM, max_trade_risk=0.01)
        t = res["trades"][0]
        self.assertEqual(t["exit_reason"], "last trading day")
        self.assertGreater(t["return"], 0.03)
        self.assertEqual(t["entry"], days[51])        # never on the filing day itself

    def test_break_loses_more_and_exits_day_after(self):
        days, cash, _ = synth()
        p = cash_panel("b", 50, break_at=120, outcome="broken")
        res = SIM.simulate(days, cash, [p], PRM, max_trade_risk=0.01)
        t = res["trades"][0]
        self.assertEqual((t["exit_reason"], t["exit"]), ("termination", days[121]))
        self.assertLess(t["return"], -0.2)
        # the position limit kept the loss near 1% of equity (downside margin 1.5x the fall to the unaffected price)
        self.assertLess(-t["return"] * t["weight"], 0.0125)

    def test_limits(self):
        days, cash, _ = synth()
        ps = [cash_panel(f"d{k}", 40 + k, unaffected=18.5) for k in range(40)]
        res = SIM.simulate(days, cash, ps, PRM, max_trade_risk=0.01)
        self.assertTrue(all(t["weight"] <= R.CAP_PER_DEAL + 1e-12 for t in res["trades"]))
        self.assertTrue(all(x <= 1.0 + 1e-9 for x in res["exposure"]))
        self.assertIn("no room under the 100% limit", res["skipped"])

    def test_no_lookahead_and_outcome_unused(self):
        days, cash, _ = synth()
        base = cash_panel("c", 50, break_at=200, outcome="broken")
        a = SIM.simulate(days, cash, [base], PRM, max_trade_risk=0.01)
        # change the future after the entry: entry day and weight must not move
        fut = copy.deepcopy(base)
        for k in range(60, 300):
            if fut["close"][k] is not None:
                fut["close"][k] *= 0.5
        b = SIM.simulate(days, cash, [fut], PRM, max_trade_risk=0.01)
        self.assertEqual((a["trades"][0]["entry"], a["trades"][0]["weight"]), (b["trades"][0]["entry"], b["trades"][0]["weight"]))
        self.assertEqual(a["returns"][:52], b["returns"][:52])
        # the dataset's outcome label is for reporting only
        lab = copy.deepcopy(base)
        lab["outcome"] = "completed"
        c = SIM.simulate(days, cash, [lab], PRM, max_trade_risk=0.01)
        self.assertEqual(a["returns"], c["returns"])

    def test_hedged_leg_earns_the_spread_whatever_the_acquirer_does(self):
        import random
        rnd = random.Random(1)
        n = 300
        days, cash = [f"D{i:04d}" for i in range(n)], [None] + [0.0] * (n - 1)
        a = [50.0]
        for i in range(1, n):
            a.append(a[-1] * (1 + rnd.gauss(0, 0.02)))
        tc = [0.5 * a[i] / (1 + (0.05 * max(0, 150 - i) / 100 if i >= 50 else 0.05)) for i in range(n)]
        tr = [None] + [tc[i] / tc[i - 1] - 1 for i in range(1, n)]
        ar = [None] + [a[i] / a[i - 1] - 1 for i in range(1, n)]
        p = {"id": "h", "kind": "hedged", "signal_i": 49, "i0": 0, "close": tc[:151] + [None] * (n - 151),
             "ret": tr[:151] + [None] * (n - 151), "dvol": [x * 1e6 for x in tc], "acq_close": a, "acq_ret": ar,
             "ratio": 0.5, "cash": 0.0, "unaffected": tc[0] * 0.8, "exp_close_i": None, "term_i": None, "last_i": 150,
             "equity_value": None, "flags": {}, "outcome": "completed"}
        t = SIM.simulate(days, cash, [p], PRM, max_trade_risk=0.01)["trades"][0]
        self.assertAlmostEqual(t["spread"], 0.05, places=6)
        self.assertTrue(0.035 < t["return"] < 0.05, t["return"])     # the spread less costs and borrow

    def test_spread_bounds_and_regulatory_filter(self):
        days, cash, _ = synth()
        wide = cash_panel("w", 50, entry_px=14.0, unaffected=13.0)   # 43% spread: the market expects a break
        self.assertEqual(SIM.simulate(days, cash, [wide], PRM, max_trade_risk=0.01)["trades"], [])
        reg = cash_panel("r", 50)
        reg["flags"] = {"regulatory_high": True}
        self.assertEqual(SIM.simulate(days, cash, [reg], dict(PRM, reg="exclude_high"), max_trade_risk=0.01)["trades"], [])
        self.assertEqual(len(SIM.simulate(days, cash, [reg], PRM, max_trade_risk=0.01)["trades"]), 1)

    def test_universe_baseline_takes_every_deal(self):
        days, cash, _ = synth()
        wide = cash_panel("w", 50, entry_px=14.0, unaffected=13.0, vol=1)   # wide spread, illiquid
        uni = {"min_spread": -1.0, "max_spread": 10.0, "reg": "all", "min_adv": 0.0, "universe": True}
        t = SIM.simulate(days, cash, [wide], uni, max_trade_risk=1e-6, max_gross=1e9)["trades"]
        self.assertEqual((len(t), t[0]["entry"]), (1, days[51]))

    def test_deal_stats(self):
        st = SIM.deal_stats([
            {"exit": "x", "exit_reason": "last trading day", "return": 0.04, "spread": 0.05, "annualised": 0.1, "days_held": 100},
            {"exit": "x", "exit_reason": "termination", "return": -0.3, "spread": 0.1, "annualised": 0.2, "days_held": 50}])
        self.assertEqual(st["break_rate"], 0.5)
        self.assertAlmostEqual(st["loss_to_gain_ratio"], 7.5)


class TestRules(unittest.TestCase):
    def test_weight_respects_risk(self):
        self.assertAlmostEqual(R.weight(20.0, 15.0, 0.01), 0.01 / (1.5 * 0.25))
        self.assertEqual(R.weight(20.0, 19.9, 0.01), min(R.CAP_PER_DEAL, 0.01 / (1.5 * 0.10)))
        self.assertLessEqual(R.weight(20.0, 19.99, 0.10), R.CAP_PER_DEAL)

    def test_reads_limits_from_risk_lock(self):
        from bot import risk_lock as RL
        self.assertEqual(RL.LIMITS["MAX_TRADE_RISK"], 0.01)

    def test_annualised(self):
        self.assertAlmostEqual(R.annualised(0.02, 365), 0.02)
        self.assertGreater(R.annualised(0.02, 30), 0.2)


class TestSafety(unittest.TestCase):
    def test_checks_pass(self):
        from tools.mergerarb import checks
        self.assertEqual(checks.problems(), [])

    def test_samples_parse(self):
        """The committed public filing extracts parse to what the dataset says (when the samples exist)."""
        idx = ROOT / "data" / "mergerarb" / "samples" / "INDEX.json"
        if not idx.exists():
            self.skipTest("no samples yet")
        for s in json.loads(idx.read_text()):
            with gzip.open(idx.parent / f"{s['accession']}.txt.gz", "rt") as fh:
                c = P.consideration(fh.read())
            if s["type"] == "cash" and c["cash"] is not None:     # the extract is only the first 60k characters
                self.assertEqual(c["cash"], s["cash"], s["accession"])


if __name__ == "__main__":
    unittest.main()
