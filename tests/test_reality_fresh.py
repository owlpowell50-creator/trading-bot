"""
tests/test_reality_fresh.py - the five items added to PROJECT REALITY on 6 Dec 2026, on synthetic data with hand-worked
answers (no network): Treasury auctions, consensus, level-4 execution, share-class changes and reorganizations, and the
pre-registered fresh-data checks. Company names, tickers and headlines here are invented.
"""
import json
import tempfile
import unittest
from pathlib import Path

from bot.reality import approvals as AP
from bot.reality import brokers as BR
from bot.reality import consensus as C
from bot.reality import events as EV
from bot.reality import execution as X
from bot.reality import fetch as FT
from bot.reality import forward as FW
from bot.reality import forward_checks as FC
from bot.reality import fresh as FR
from bot.reality import ledger as L
from bot.reality import level4 as L4
from bot.reality import secmaster as SM
from bot.reality import treasury as T


def auction(date, term="10-Year", typ="Note", cusip="91282CAA1", btc=None, hy=None, ind=None, comp=None, orig=None, close="01:00 PM"):
    r = {"cusip": cusip, "auctionDate": f"{date}T00:00:00", "securityType": typ, "securityTerm": term,
         "originalSecurityTerm": orig or term, "closingTimeCompetitive": close, "offeringAmount": "42000000000"}
    if btc is not None:
        r.update({"bidToCoverRatio": str(btc), "highYield": str(hy), "indirectBidderAccepted": str(ind), "competitiveAccepted": str(comp)})
    return r


# ==================================================================================================== Treasury
class TestTreasury(unittest.TestCase):
    def test_terms_times_and_links(self):
        self.assertEqual(T.term_years("10-Year"), 10)
        self.assertAlmostEqual(T.term_years("29-Year 10-Month"), 29 + 10 / 12, places=3)
        self.assertAlmostEqual(T.term_years("13-Week"), 13 * 7 / 365.25, places=3)
        # 1:00 PM New York on 9 Dec 2026 (EST, UTC-5) is 18:00 UTC
        self.assertEqual(T.close_at(auction("2026-12-09")).isoformat(), "2026-12-09T18:00:00+00:00")
        # 11:30 AM in July (EDT, UTC-4) is 15:30 UTC
        self.assertEqual(T.close_at(auction("2026-07-14", close="11:30 AM")).isoformat(), "2026-07-14T15:30:00+00:00")
        self.assertEqual(T.instruments_for(auction("2026-12-09")), ["IEF"])
        self.assertEqual(T.instruments_for(auction("2026-12-10", term="30-Year", typ="Bond")), ["TLT"])
        self.assertEqual(T.instruments_for(auction("2026-12-08", term="13-Week", typ="Bill")), ["SGOV"])
        self.assertEqual(T.instruments_for(auction("2026-12-08", term="3-Year")), [])
        self.assertTrue(T.major(auction("2026-12-09")))
        self.assertFalse(T.major(auction("2026-12-08", term="3-Year")))

    def test_result_shares_and_baseline(self):
        recs = [auction(f"2026-0{m}-1{m}", cusip=f"C{m}", btc=2.5, hy=4.1, ind=30e9, comp=40e9) for m in range(4, 9)]
        recs.append(auction("2026-12-09", cusip="NEW", btc=2.2, hy=4.3, ind=24e9, comp=40e9))
        r = T.result(recs[-1])
        self.assertAlmostEqual(r["indirect_share"], 0.60)
        b = T.baseline(recs, recs[-1])
        self.assertEqual(len(b["auctions"]), 5)                   # the five earlier ones (fewer than six exist)
        self.assertAlmostEqual(b["bid_to_cover"], 2.5)
        self.assertAlmostEqual(b["indirect_share"], 0.75)
        a = T.assess_auction(recs, recs[-1], {"return": -0.002})
        self.assertAlmostEqual(a["surprise"]["bid_to_cover_vs_baseline"], -0.3)
        self.assertEqual(a["surprise"]["demand"], "weaker than recent auctions")
        self.assertIn("same direction", a["reaction_note"])
        self.assertIn("when-issued", a["not_computed"])           # no tail without market data
        self.assertEqual(a["expectation"]["source_type"], "model baseline")

    def test_calendar_statuses(self):
        recs = [auction(f"2026-0{m}-1{m}", cusip=f"C{m}", btc=2.5, hy=4.1, ind=30e9, comp=40e9) for m in range(4, 10)]
        recs.append(auction("2026-12-09", cusip="UPCOMING"))       # announced, not held yet
        ev = T.calendar_events({"auctions": recs}, now_at="2026-12-06T12:00:00+00:00", bots={"IEF": ["long-term"]})
        by = {e["id"]: e for e in ev}
        self.assertEqual(by["UST-2026-12-09-UPCOMING"]["status"], "confirmed")
        self.assertEqual(by["UST-2026-09-19-C9"]["status"], "historical")
        self.assertIn("result", by["UST-2026-09-19-C9"])
        self.assertIn("long-term", by["UST-2026-12-09-UPCOMING"]["links"]["bots"])
        self.assertIn("day trader (SPY/QQQ)", by["UST-2026-12-09-UPCOMING"]["links"]["bots"])
        tent = [e for e in ev if e["status"] == "tentative"]
        self.assertTrue(all("projection" in e["basis"] for e in tent))

    def test_live_field_names(self):
        # the shape TreasuryDirect served on 6 Dec 2026 for the 7-year note of 25 Nov 2026 (public domain)
        live = {"cusip": "91282CSA0", "securityType": "Note", "securityTerm": "7-Year", "originalSecurityTerm": "7-Year",
                "competitiveAuctionCloseDate": "2026-11-25T00:00:00", "competitiveAuctionCloseTime": "11:30 AM", "bidToCoverRatio": "2.43",
                "highYield": "4.708", "indirectBiddersCompetitiveParAwarded": "25325938800", "directBiddersCompetitiveParAwarded": "14445058100",
                "primaryDealersCompetitiveParAwarded": "3748000000", "subtotalCompetitiveParAwardedInsideOfOfferingAmount": "43518996900",
                "treasuryAuctionResultsPressReleaseFileName": "R_20261125_3.pdf", "inflationProtected": "No", "cashManagementBill": "No"}
        r = T.slim(live)
        self.assertEqual(T.auction_id(r), "UST-2026-11-25-91282CSA0")
        self.assertEqual(T.close_at(r).isoformat(), "2026-11-25T16:30:00+00:00")
        res = T.result(r)
        self.assertAlmostEqual(res["indirect_share"], 25325938800 / 43518996900)
        self.assertAlmostEqual(res["indirect_share"] + res["direct_share"] + res["dealer_share"], 1.0)
        self.assertEqual(T.kind(r), "Note")
        ev = T.calendar_events({"auctions": [r]}, now_at="2026-12-06T12:00:00+00:00")
        self.assertTrue(ev[0]["url"].endswith("/2026/R_20261125_3.pdf"))

    def test_fetch_refused_without_the_owners_grant_and_allowed_with_it(self):
        with tempfile.TemporaryDirectory() as d:
            ap = Path(d) / "approvals.jsonl"
            with self.assertRaises(T.Refused):
                T.fetch(http=lambda u: (200, b"[]"), grant_path=ap)
            rid = AP.request("CONNECT_EXTERNAL_SERVICE", {"host": T.HOST}, "test", by="test", path=ap)
            AP.grant(rid, "owner words for the test, verbatim", "test", by="test", single_use=False, path=ap)
            calls = []

            def http(u):
                calls.append(u)
                if "/announced" in u:
                    return 200, json.dumps([auction("2026-12-09", cusip="A1")]).encode()
                if "type=Note" in u:
                    return 200, json.dumps([auction("2026-11-12", cusip="H1", btc=2.4, hy=4.0, ind=1, comp=2)]).encode()
                if "type=TIPS" in u:
                    return 500, b""                                   # one type failing does not lose the others
                return 200, b"[]"
            out = T.fetch(http=http, grant_path=ap)
            self.assertEqual(len(out["auctions"]), 2)                # the announced auction and the held one
            self.assertEqual(out["errors"], ["auctioned TIPS: TreasuryDirect auctioned: HTTP 500"])
            self.assertTrue(all(u.startswith("https://www.treasurydirect.gov/TA_WS/securities/") for u in calls))


# ==================================================================================================== consensus
ITEMS = [
    {"id": 1, "source": "benzinga", "symbols": ["EXMP"], "created_at": "2026-05-26T12:00:00Z", "headline": "Earnings Preview For Example Corp",
     "summary": "Analysts estimate that Example Corp. will report an earnings per share (EPS) of $0.74. Revenue of $33.1 billion is expected."},
    {"id": 2, "source": "benzinga", "symbols": ["EXMP"], "created_at": "2026-05-27T20:21:00Z",
     "headline": "Example Corp Q1 2027 Adj EPS $0.81 Beats $0.75 Estimate, Sales $35.08B Beat $33.13B"},
    {"id": 3, "source": "benzinga", "symbols": ["EXMP"], "created_at": "2026-05-27T20:25:00Z",
     "headline": "Other Corp Q1 EPS $1.00 Beats $0.90 Estimate, Sales $9.99B Beat $9.00B"},
    {"id": 4, "source": "otherwire", "symbols": ["EXMP"], "created_at": "2026-05-27T20:22:00Z",
     "headline": "Example Corp Q1 EPS $0.81 Beats $0.70 Estimate, Sales $35.08B Beat $30.00B"},
]


class TestConsensus(unittest.TestCase):
    def test_scorecard_and_preview_parsing(self):
        p = C.parse_scorecard("Example Corp Q3 2025 Adj EPS $0.81 Beats $0.75 Estimate, Sales $35.08B Beat $33.13B")
        self.assertEqual((p["eps"], p["eps_est"], p["basis"], p["period"]), (0.81, 0.75, "adjusted EPS", "Q3 2025"))
        self.assertAlmostEqual(p["sales"], 35.08e9)
        n = C.parse_scorecard("Demo Inc Q2 EPS $(0.12) Misses $(0.08) Estimate, Sales $1.2M Beat $1.1M")
        self.assertEqual((n["eps"], n["eps_est"]), (-0.12, -0.08))
        self.assertIsNone(C.parse_scorecard("Example Corp Q3 EPS $0.81 Up From $0.40 YoY, Sales $35.08B Up From $18.12B YoY"))
        pv = C.parse_preview(ITEMS[0]["summary"])
        self.assertEqual(pv["eps_est"], 0.74)
        self.assertAlmostEqual(pv["sales_est"], 33.1e9)

    def test_match_keeps_point_in_time_apart_and_cross_checks_sales(self):
        m = C.match_release(ITEMS, "EXMP", "2026-05-27T20:20:00Z", revenue=35.082e9)
        self.assertTrue(m["preview"]["before_release"])
        self.assertEqual(m["scorecard"]["item_id"], "2")             # the other wire and the other company are not used
        self.assertTrue(m["scorecard"]["observed_after_event"])
        s = C.surprise(m, revenue=35.082e9)
        self.assertAlmostEqual(s["eps"]["surprise_pct"], (0.81 - 0.75) / 0.75 * 100)
        self.assertAlmostEqual(s["revenue"]["surprise_pct"], (35.082e9 - 33.13e9) / 33.13e9 * 100)
        self.assertTrue(s["point_in_time"]["usable_before_the_release"])
        self.assertNotIn("eps_est", json.dumps(s))                   # the licensed estimate itself is not kept
        bad = C.match_release(ITEMS, "EXMP", "2026-05-27T20:20:00Z", revenue=50e9)
        self.assertIsNone(bad["scorecard"])                          # sales 35.08B vs filed 50B: rejected, not used
        self.assertTrue(bad["rejected"])

    def test_no_item_means_no_consensus(self):
        m = C.match_release([], "EXMP", "2026-05-27T20:20:00Z")
        self.assertIsNone(C.surprise(m))
        self.assertEqual(C.assess(None, None)["status"], "NO CONSENSUS")

    def test_a_beat_is_not_a_rise(self):
        s = C.surprise(C.match_release(ITEMS, "EXMP", "2026-05-27T20:20:00Z", revenue=35.082e9), revenue=35.082e9)
        a = C.assess(s, {"abnormal": -0.03})
        self.assertEqual(a["eps_direction"], "beat")
        self.assertFalse(a["reaction_matches_surprise"])
        self.assertIn("a beat is not a rise", a["reading"])

    def test_free_text_estimates_and_actuals(self):
        post = ("Example Co reports fiscal Q3 2026 results. The company posted revenue of $43.9 billion and earnings per share of $0.96. "
                "Revenue came in above the LSEG consensus estimate of $43.1 billion, and EPS topped the consensus estimate of $0.93. "
                "Net income rose to $4.1 billion versus estimates of $3.9 billion. Shares rose 3% in 2026 trading.")
        got = {(v["metric"], v["role"], v["value"]) for v in C.extract_free_text(post, before_release=False)}
        self.assertEqual(got, {("revenue", "actual", 43.9e9), ("eps", "actual", 0.96), ("revenue", "estimate", 43.1e9), ("eps", "estimate", 0.93)})
        pre = "Analysts expect Example Co to report earnings of $0.93 per share on revenue of $43.3 billion. The stock rose 2% to $180."
        got = {(v["metric"], v["role"], v["value"]) for v in C.extract_free_text(pre, before_release=True)}
        self.assertEqual(got, {("eps", "estimate", 0.93), ("revenue", "estimate", 43.3e9)})

    def test_free_text_cross_checks(self):
        pre = "Analysts expect Example Co to report earnings of $0.93 per share on revenue of $43.3 billion."
        post = ("Net sales for the quarter were $63.21 billion, above the consensus estimate of $62.9 billion. "
                "Earnings per share were $4.50, versus estimates of $4.30.")
        other = "Rival Inc posted revenue of $12.0 billion, below the consensus estimate of $12.5 billion."
        items = [{"id": 1, "source": "fiscal.ai", "symbols": ["EXMP"], "created_at": "2026-05-19T10:30:00Z", "headline": "Preview", "summary": pre},
                 {"id": 2, "source": "fiscal.ai", "symbols": ["EXMP"], "created_at": "2026-05-20T21:00:00Z", "headline": "Results", "summary": post},
                 {"id": 3, "source": "fiscal.ai", "symbols": ["EXMP"], "created_at": "2026-05-20T22:00:00Z", "headline": "Peers", "summary": other}]
        cands = {"us-gaap:Revenues": 64.5e9, "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax": 63.21e9}
        f = C.from_free_text(items, "EXMP", "2026-05-20T20:21:00Z", cands)
        self.assertEqual(f["revenue_concept"], "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax")   # net sales, not total
        self.assertTrue(any(r["item_id"] == "3" for r in f["rejected"]))                                    # the peer's numbers
        # the preview's 43.3B is not within 25% of either filed revenue and its 0.93 EPS is not within a factor of two of the
        # actual stated after the release (4.50): both dropped, so there is no preview
        self.assertIsNone(f["preview"])
        s = C.free_text_surprise(f, "2026-05-20T20:21:00Z", "EXMP", None)
        self.assertAlmostEqual(s["revenue"]["surprise_pct"], (63.21e9 - 62.9e9) / 62.9e9 * 100)
        self.assertAlmostEqual(s["eps"]["surprise_pct"], (4.50 - 4.30) / 4.30 * 100)
        self.assertFalse(s["point_in_time"]["usable_before_the_release"])
        text = json.dumps(s)
        self.assertNotIn("62900000000", text)                       # the licensed estimates themselves are not kept
        self.assertNotIn("4.3,", text)

    def test_events_accept_only_the_provider_and_flag_post_release_quotes(self):
        ev = "2026-05-27T20:20:00Z"
        ok = EV.check_expectation({"value": 0.75, "source": C.PROVIDER, "source_type": "consensus", "as_of": "2026-05-26T12:00:00Z"}, ev)
        self.assertTrue(ok["usable_before_event"])
        late = EV.check_expectation({"value": 0.75, "source": C.PROVIDER, "source_type": "consensus", "as_of": "2026-05-27T20:21:00Z",
                                     "quoted_pre_release_estimate": True}, ev)
        self.assertFalse(late["usable_before_event"])
        with self.assertRaises(EV.Rejected):
            EV.check_expectation({"value": 0.75, "source": C.PROVIDER, "source_type": "consensus", "as_of": "2026-05-27T20:21:00Z"}, ev)
        with self.assertRaises(EV.Rejected):
            EV.check_expectation({"value": 0.75, "source": "a blog", "source_type": "consensus", "as_of": "2026-05-26T12:00:00Z"}, ev)


# ==================================================================================================== level 4
Q = [{"t": "2026-11-17T15:10:00.000000000Z", "bp": 100.00, "bs": 300, "ap": 100.02, "as": 200},
     {"t": "2026-11-17T15:10:00.500000000Z", "bp": 100.00, "bs": 300, "ap": 100.02, "as": 200},
     {"t": "2026-11-17T15:10:00.700000000Z", "bp": 100.05, "bs": 100, "ap": 100.01, "as": 100},     # crossed: dropped
     {"t": "2026-11-17T15:10:00.800000000Z", "bp": 100.01, "bs": 100, "ap": 100.03, "as": 500}]
TR = [{"t": "2026-11-17T15:10:01.000000000Z", "p": 100.03, "s": 100, "c": ["@"]},
      {"t": "2026-11-17T15:10:02.000000000Z", "p": 99.90, "s": 50, "c": ["I"]},                       # odd lot
      {"t": "2026-11-17T15:10:02.500000000Z", "p": 99.96, "s": 100, "c": ["@"]},                      # touches 99.96
      {"t": "2026-11-17T15:10:03.000000000Z", "p": 99.95, "s": 200, "c": ["@", "F"]}]


class TestLevel4(unittest.TestCase):
    def test_bars_cannot_give_level_4(self):
        with self.assertRaises(X.NotSupported):
            X.Simulator(level=4)

    def test_market_at_the_nbbo_and_the_size_walk(self):
        sim = X.QuoteSimulator(Q, TR)
        self.assertEqual(sim.dropped_quotes, 1)
        f = sim.market("buy", 150, "2026-11-17T15:10:00.100Z")
        self.assertEqual((f["price"], f["nbbo"]["ask"], f["quotes_walked"]), (100.02, 100.02, 1))
        self.assertEqual(f["label"], X.LEVEL4_LABEL)
        g = sim.market("buy", 400, "2026-11-17T15:10:00.100Z")     # 200 at 100.02 (the repeat quote adds nothing), 200 at 100.03
        self.assertAlmostEqual(g["price"], 100.025)
        s = sim.market("sell", 100, "2026-11-17T15:10:00.900Z")
        self.assertEqual(s["price"], 100.01)

    def test_latency_moves_the_arrival(self):
        sim = X.QuoteSimulator(Q, TR, latency_ms=800)
        self.assertEqual(sim.market("buy", 100, "2026-11-17T15:10:00.100Z")["price"], 100.03)

    def test_sizes_were_round_lots_before_november_2025(self):
        self.assertEqual(X.QuoteSimulator.shares(3, X.ts_ns("2025-10-31T15:00:00Z")), 300)
        self.assertEqual(X.QuoteSimulator.shares(3, X.ts_ns("2025-11-03T15:00:00Z")), 3)

    def test_stop_needs_an_eligible_print(self):
        f = X.QuoteSimulator(Q, TR).stop("sell", 100, 99.955, "2026-11-17T15:10:00.100Z", "2026-11-17T15:11:00Z")
        self.assertEqual(f["trigger"]["price"], 99.95)                # the odd lot at 99.90 does not trigger it
        self.assertEqual(f["trigger"]["t"], "2026-11-17T15:10:03+00:00")

    def test_limit_needs_a_trade_through(self):
        sim = X.QuoteSimulator(Q, TR)
        f = sim.limit("buy", 100, 99.96, "2026-11-17T15:10:00.100Z", "2026-11-17T15:11:00Z")
        self.assertEqual(f["trigger"]["price"], 99.95)                # the print AT 99.96 (a touch) did not fill it
        self.assertEqual(f["price"], 99.96)
        g = X.QuoteSimulator(Q, TR, touch_fill=True).limit("buy", 100, 99.96, "2026-11-17T15:10:00.100Z", "2026-11-17T15:11:00Z")
        self.assertEqual(g["trigger"]["price"], 99.96)

    def test_bracket_order_inside_one_minute(self):
        # one 1-minute bar would show both 99.95 and 100.03: bars cannot say which came first; the prints can
        r = X.QuoteSimulator(Q, TR).bracket("long", 100, 99.955, 100.025, "2026-11-17T15:10:00.100Z", "2026-11-17T15:11:00Z")
        self.assertEqual(r["exit"], "target")                         # 100.03 printed at :01, the stop's print at :03
        bar = {"o": 100.0, "h": 100.03, "l": 99.95}
        self.assertTrue(X.bracket_exit("long", 99.955, 100.025, bar)["ambiguous"])

    def test_validation_summary_applies_the_pre_registered_criteria(self):
        rows = [{"kind": "market", "level4_error_bps": e, "level3_error_bps": 5.0, "level4_exact_cent": e == 0} for e in (0, 0.5, -1, 1)]
        rows += [{"kind": "bracket exit", "actual_exit": "stop", "level4_same_leg": True, "level3_same_leg": False}] * 9
        rows += [{"kind": "bracket exit", "actual_exit": "target", "level4_same_leg": False, "level3_same_leg": True}]
        s = L4.summarize(rows)
        self.assertTrue(all(s["criteria_met"].values()))
        self.assertTrue(s["status"].startswith("VALIDATED WITH HISTORICAL DATA"))
        rows[-2] = dict(rows[-2], level4_same_leg=False)
        self.assertTrue(L4.summarize(rows)["status"].startswith("TESTED WITH SYNTHETIC DATA"))   # 8/10 < 90%


# ==================================================================================================== share classes, reorganizations
DEP = {"type": "DEPOSIT", "at": "2024-01-02T15:00:00Z", "amount": 20_000.0, "source_id": "d"}


class TestReorganizations(unittest.TestCase):
    def test_share_class_change_with_cash(self):
        # 150 class B at 40 (cost 6,000) -> 150 class A + 5.00 a share: cash 750, cost carried 5,250 (35.00 a share)
        b = L.Book().apply_all([DEP, {"type": "FILL", "at": "2024-01-03T15:00:00Z", "symbol": "OLDB", "side": "buy", "qty": 150, "price": 40.0, "source_id": "f"},
                                {"type": "SHARE_CLASS_CHANGE", "at": "2024-02-01T09:00:00Z", "symbol": "OLDB", "source_id": "ca",
                                 "ca": {"new_symbol": "NEWA", "ratio": 1.0, "cash_per_share": 5.0}}])
        self.assertEqual(b.positions(), {"NEWA": {"qty": 150.0, "avg": 35.0}})
        self.assertAlmostEqual(b.cash, 20_000 - 6_000 + 750)
        self.assertEqual(dict(b.realized), {})

    def test_reorganization_with_cash_in_lieu_and_a_reused_ticker(self):
        # 100 TRK at 30 -> 83.75 OLDS: 83 kept, 0.75 paid at 25 = 18.75; cost of the fraction 3,000 x 0.75/83.75 = 26.8657
        # 100 OLDS (old) at 4 -> 10 OLDS (new), in the SAME event: the reused ticker is converted once
        b = L.Book().apply_all([DEP,
                                {"type": "FILL", "at": "2024-01-03T15:00:00Z", "symbol": "TRK", "side": "buy", "qty": 100, "price": 30.0, "source_id": "f1"},
                                {"type": "FILL", "at": "2024-01-03T15:00:00Z", "symbol": "OLDS", "side": "buy", "qty": 100, "price": 4.0, "source_id": "f2"},
                                {"type": "REORGANIZATION", "at": "2024-09-09T09:00:00Z", "symbol": "TRK", "source_id": "ca", "ca": {
                                    "fractional": "cash_in_lieu", "conversions": [
                                        {"symbol": "TRK", "legs": [{"new_symbol": "OLDS", "ratio": 0.8375, "cash_in_lieu_price": 25.0}]},
                                        {"symbol": "OLDS", "legs": [{"new_symbol": "OLDS", "ratio": 0.1, "cash_in_lieu_price": 25.0}]}]}}])
        p = b.positions()["OLDS"]
        self.assertEqual(p["qty"], 93.0)
        self.assertAlmostEqual(p["qty"] * p["avg"], 3_000 - 3_000 * 0.75 / 83.75 + 400, places=6)
        self.assertAlmostEqual(b.realized["OLDS"], 18.75 - 3_000 * 0.75 / 83.75, places=6)
        self.assertAlmostEqual(b.cash, 20_000 - 3_000 - 400 + 18.75)

    def test_multi_leg_without_cost_fractions_is_refused(self):
        b = L.Book().apply_all([DEP, {"type": "FILL", "at": "2024-01-03T15:00:00Z", "symbol": "UNIT", "side": "buy", "qty": 100, "price": 10.0, "source_id": "f"},
                                {"type": "REORGANIZATION", "at": "2024-02-01T09:00:00Z", "symbol": "UNIT", "source_id": "ca",
                                 "ca": {"legs": [{"new_symbol": "SHR", "ratio": 1.0}, {"new_symbol": "WTS", "ratio": 0.5}]}}])
        self.assertIn("UNIT", b.positions())                          # nothing applied
        self.assertTrue(any("cost-allocation" in e for e in b.errors))
        b2 = L.Book().apply_all([DEP, {"type": "FILL", "at": "2024-01-03T15:00:00Z", "symbol": "UNIT", "side": "buy", "qty": 100, "price": 10.0, "source_id": "f"},
                                 {"type": "REORGANIZATION", "at": "2024-02-01T09:00:00Z", "symbol": "UNIT", "source_id": "ca",
                                  "ca": {"legs": [{"new_symbol": "SHR", "ratio": 1.0, "cost_fraction": 0.9}, {"new_symbol": "WTS", "ratio": 0.5, "cost_fraction": 0.1}]}}])
        self.assertAlmostEqual(b2.positions()["SHR"]["avg"], 9.0)
        self.assertAlmostEqual(b2.positions()["WTS"]["qty"] * b2.positions()["WTS"]["avg"], 100.0)

    def test_cash_above_the_cost_is_a_realised_gain(self):
        b = L.Book().apply_all([DEP, {"type": "FILL", "at": "2024-01-03T15:00:00Z", "symbol": "LOW", "side": "buy", "qty": 10, "price": 5.0, "source_id": "f"},
                                {"type": "MERGER_STOCK", "at": "2024-02-01T09:00:00Z", "symbol": "LOW", "source_id": "ca",
                                 "ca": {"new_symbol": "ACQ", "ratio": 0.5, "cash_per_share": 8.0}}])
        self.assertAlmostEqual(b.realized["LOW"], 80 - 50)
        self.assertEqual(b.positions()["ACQ"], {"qty": 5.0, "avg": 0.0})

    def test_alpaca_records_retyped_by_the_cusip_issuer_number(self):
        self.assertTrue(SM.same_issuer("21036P108", "21036P207"))
        self.assertFalse(SM.same_issuer("829933100", "82968B103"))
        payload = {"corporate_actions": {
            "stock_and_cash_mergers": [{"id": "x", "acquirer_symbol": "CLA", "acquirer_cusip": "222222108", "acquirer_rate": "1", "acquiree_symbol": "CLA.B",
                                        "acquiree_cusip": "222222207", "acquiree_rate": "1", "cash_rate": "64.64", "effective_date": "2022-11-10"}],
            "unit_splits": [{"id": "u", "old_symbol": "SPACU", "old_rate": "1", "new_symbol": "SPAC", "new_rate": "1", "alternate_symbol": "SPACW",
                             "alternate_rate": "0.5", "effective_date": "2021-03-01"}]}}
        acts, probs = SM.actions_from_alpaca(payload, lambda s, d: f"S:{s}")
        types = {a["symbol"]: a["type"] for a in acts}
        self.assertEqual(types, {"CLA.B": "share_class_change", "SPACU": "reorganization"})
        unit = [a for a in acts if a["symbol"] == "SPACU"][0]
        self.assertEqual([(l["new_symbol"], l["ratio"], l["cost_fraction"]) for l in unit["legs"]], [("SPAC", 1.0, None), ("SPACW", 0.5, None)])

    def test_a_conversion_reported_twice_is_counted_once(self):
        # the shape Alpaca used for Sirius XM (10 Sept 2024): a merger of the old CUSIP into the new one (x0.1) AND a
        # 10:1 reverse split of the old CUSIP into the new one, same day. Both applied: 100 shares -> 1. Once: -> 10.
        payload = {"corporate_actions": {
            "stock_mergers": [{"id": "m", "acquirer_symbol": "ABC", "acquirer_cusip": "999999100", "acquirer_rate": "0.1", "acquiree_symbol": "ABC",
                               "acquiree_cusip": "888888103", "acquiree_rate": "1", "effective_date": "2024-09-10"}],
            "reverse_splits": [{"id": "s", "symbol": "ABC", "ex_date": "2024-09-10", "old_rate": "10", "new_rate": "1",
                                "old_cusip": "888888103", "new_cusip": "999999100"}],
            "forward_splits": [{"id": "n", "symbol": "XYZ", "ex_date": "2024-06-10", "old_rate": "1", "new_rate": "10",
                                "old_cusip": "777777105", "new_cusip": "777777105"}]}}
        acts, probs = SM.actions_from_alpaca(payload, lambda s, d: f"S:{s}")
        self.assertEqual(sorted(a["type"] for a in acts), ["forward_split", "stock_merger"])   # an ordinary split stays
        self.assertTrue(any(p.startswith("duplicate: reverse_split of ABC") for p in probs))
        m = SM.Master()
        b = L.Book().apply_all([DEP, {"type": "FILL", "at": "2024-01-03T15:00:00Z", "symbol": "ABC", "side": "buy", "qty": 100, "price": 4.0, "source_id": "f"}]
                               + [m.ledger_transaction(a, "ABC") for a in acts if a["symbol"] == "ABC"])
        self.assertAlmostEqual(b.positions()["ABC"]["qty"], 10.0)

    def test_scan_counts_and_invariants(self):
        payload = {"actions": {
            "stock_and_cash_mergers": [{"id": "x", "acquirer_symbol": "CLA", "acquirer_cusip": "222222108", "acquirer_rate": "1", "acquiree_symbol": "CLA.B",
                                        "acquiree_cusip": "222222207", "acquiree_rate": "1", "cash_rate": "64.64", "effective_date": "2022-11-10"}],
            "stock_mergers": [{"id": "y", "acquirer_symbol": "BIG", "acquirer_cusip": "333333101", "acquirer_rate": "0.5", "acquiree_symbol": "SMALL",
                               "acquiree_cusip": "444444102", "acquiree_rate": "1", "effective_date": "2023-05-01"}],
            "unit_splits": [{"id": "u", "old_symbol": "SPACU", "old_rate": "1", "new_symbol": "SPAC", "new_rate": "1", "alternate_symbol": "SPACW",
                             "alternate_rate": "0.5", "effective_date": "2021-03-01"}]}}
        r = SM.scan_conversions(payload)
        self.assertEqual((r["conversions_checked"], len(r["share_class_changes"]), r["multi_leg_refused"], r["failures"]), (2, 1, 1, []))

    def test_grouped_reorganization_on_alpaca_shaped_records(self):
        payload = {"actions": {"stock_mergers": [
            {"id": "r1", "acquirer_symbol": "NEWX", "acquirer_cusip": "999999100", "acquirer_rate": "0.8", "acquiree_symbol": "TRKA", "acquiree_cusip": "111111722", "acquiree_rate": "1", "effective_date": "2024-09-09"},
            {"id": "r2", "acquirer_symbol": "NEWX", "acquirer_cusip": "999999100", "acquirer_rate": "0.8", "acquiree_symbol": "TRKK", "acquiree_cusip": "111111714", "acquiree_rate": "1", "effective_date": "2024-09-09"},
            {"id": "r3", "acquirer_symbol": "NEWX", "acquirer_cusip": "999999100", "acquirer_rate": "1", "acquiree_symbol": "NEWX", "acquiree_cusip": "888888103", "acquiree_rate": "10", "effective_date": "2024-09-09"}],
            "stock_and_cash_mergers": [{"id": "r4", "acquirer_symbol": "CLA", "acquirer_cusip": "222222108", "acquirer_rate": "1", "acquiree_symbol": "CLA.B",
                                        "acquiree_cusip": "222222207", "acquiree_rate": "1", "cash_rate": "64.64", "effective_date": "2022-11-10"}]}}
        v = SM.validate_reorganizations(payload)
        self.assertEqual((v["passed"], v["total"]), (9, 9), [c for c in v["checks"] if not c["ok"]])
        self.assertTrue(v["groups"][0]["ticker_reused"])


# ==================================================================================================== fresh-data checks
class TestForwardChecks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.root = Path(self.d.name)
        (self.root / "state" / "reality").mkdir(parents=True)
        sessions = ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16",
                    "2026-12-17", "2026-12-18", "2026-12-21"]
        (self.root / "state" / "reality" / "calendar.json").write_text(json.dumps({"sessions": [{"date": s} for s in sessions]}))
        self.log = self.root / "state" / "reality" / "forward_checks.jsonl"

    def tearDown(self):
        self.d.cleanup()

    def hist(self, days, ok=True):
        from bot.learn.core import Log
        L = Log(self.root / "state" / "reality" / "accounting_history.jsonl")
        for d in days:
            L.append("accounting", f"ACC-{d}-{ok}", {"session": d, "accounts": {"day-trader (broker history)": {"ok": ok},
                                                                                  "long-term (broker history)": {"ok": True}}}, "test")

    def test_registered_once_and_never_edited(self):
        self.assertEqual(len(FC.register(path=self.log, at="2026-12-06T13:00:00Z")), len(FC.BASE_CHECKS))
        self.assertEqual(FC.register(path=self.log), [])

    def test_accounting_check_passes_only_after_ten_clean_sessions(self):
        FC.register(path=self.log)
        self.hist(["2026-12-07", "2026-12-08"])
        self.assertEqual(FC.evaluate(self.root, self.log, today="2026-12-08")["FC-01"]["result"], "PENDING")
        self.hist(["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"])
        self.assertEqual(FC.evaluate(self.root, self.log, today="2026-12-19")["FC-01"]["result"], "PASS")

    def test_a_break_is_a_fail_that_stays(self):
        FC.register(path=self.log)
        self.hist(["2026-12-07"], ok=False)
        self.assertEqual(FC.evaluate(self.root, self.log, today="2026-12-08")["FC-01"]["result"], "FAIL")
        self.hist(["2026-12-08", "2026-12-09"])
        self.assertEqual(FC.evaluate(self.root, self.log, today="2026-12-20")["FC-01"]["result"], "FAIL")

    def test_official_times(self):
        FC.register(path=self.log)
        (self.root / "state" / "reality" / "official_times.json").write_text(json.dumps({
            "FOMC": {"published_at": "2026-12-09T19:00:00+00:00"}, "CPI": {"published_at": "2026-12-10T13:30:00+00:00"}}))
        self.assertEqual(FC.evaluate(self.root, self.log, today="2026-12-10")["FC-07"]["result"], "PASS")

    def test_evaluations_append_only_on_change(self):
        FC.register(path=self.log)
        FC.evaluate(self.root, self.log, today="2026-12-08")
        n = len(self.log.read_text().splitlines())
        FC.evaluate(self.root, self.log, today="2026-12-08")
        self.assertEqual(len(self.log.read_text().splitlines()), n)

    def test_amendment_only_before_the_data(self):
        FC.register(path=self.log)
        self.assertTrue(FC.amend("FC-05", "wording", "test", path=self.log, at="2026-12-06T13:00:00Z").startswith("AMEND-FC-05"))
        with self.assertRaises(ValueError):
            FC.amend("FC-05", "too late", "test", path=self.log, at="2026-12-08T13:00:00Z")
        self.assertEqual(FC.status(self.log)[[x["id"] for x in FC.status(self.log)].index("FC-05")]["amendments"], ["wording"])

    def partial(self, days):
        # the daily run could not read the long-term account: that ledger is left out of the line and the reason is kept
        from bot.learn.core import Log
        L = Log(self.root / "state" / "reality" / "accounting_history.jsonl")
        for d in days:
            L.append("accounting", f"ACC-{d}-partial", {"session": d, "accounts": {"day-trader (broker history)": {"ok": True}},
                                                         "not_observed": {"long-term (broker history)": "the broker was last read on 8 Dec"}}, "test")

    def test_a_session_counts_only_when_both_brokers_were_read(self):
        # 10 sessions; on 9, 10 and 11 Dec only the day trader's broker was read: 7 sessions observed, 9 are needed
        FC.register(path=self.log)
        self.hist(["2026-12-07", "2026-12-08"])
        self.partial(["2026-12-09", "2026-12-10", "2026-12-11"])
        mid = FC.evaluate(self.root, self.log, today="2026-12-12")["FC-01"]
        self.assertEqual((mid["result"], mid["evidence"]["observed"]), ("PENDING", ["2026-12-07", "2026-12-08"]))
        self.assertEqual(sorted(mid["evidence"]["not_observed"]), ["2026-12-09", "2026-12-10", "2026-12-11"])
        self.assertEqual(mid["evidence"]["cannot_reach_min_observed"], {"observed": 2, "sessions_left": 5, "needed": 9})
        self.hist(["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"])
        end = FC.evaluate(self.root, self.log, today="2026-12-19")["FC-01"]
        self.assertEqual((end["result"], len(end["evidence"]["observed"])), ("INCOMPLETE", 7))     # not a PASS, and not a FAIL: no break was seen

    def test_a_later_line_for_a_session_replaces_its_first_line(self):
        # ten clean-looking lines, then corrections for three sessions (the last line of a session is the one judged)
        FC.register(path=self.log)
        self.hist(["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16",
                   "2026-12-17", "2026-12-18"])
        self.partial(["2026-12-09", "2026-12-10", "2026-12-11"])
        self.assertEqual(FC.evaluate(self.root, self.log, today="2026-12-19")["FC-01"]["result"], "INCOMPLETE")

    def test_a_finding_is_kept_next_to_the_check_and_changes_no_criteria(self):
        FC.register(path=self.log, at="2026-12-06T13:00:00Z")
        before = self.log.read_text()
        rid = FC.finding("FC-01", "three sessions were counted without a broker read", "test", path=self.log, at="2026-12-12T00:30:00Z")
        self.assertEqual(rid, "FIND-FC-01-1")
        self.assertTrue(self.log.read_text().startswith(before))                                   # appended, nothing edited
        st = {x["id"]: x for x in FC.status(self.log)}
        self.assertEqual(st["FC-01"]["findings"], [{"at": "2026-12-12T00:30:00Z", "note": "three sessions were counted without a broker read"}])
        self.assertEqual(st["FC-02"]["findings"], [])
        with self.assertRaises(ValueError):
            FC.finding("FC-99", "no such check", "test", path=self.log)

    def test_a_tips_reopening_does_not_hide_the_projection_of_the_note(self):
        # SYNTHETIC: six monthly 5-year notes, then only a 5-year TIPS reopening announced for next week
        notes = [{"auctionDate": f"2026-{m:02d}-25T00:00:00", "securityTerm": "5-Year", "securityType": "Note", "floatingRate": "No", "tips": "No"}
                 for m in (6, 7, 8, 9, 10, 11)]
        tips = {"auctionDate": "2026-12-23T00:00:00", "securityTerm": "4-Year 10-Month", "originalSecurityTerm": "5-Year", "securityType": "Note",
                "floatingRate": "No", "tips": "Yes"}
        self.assertEqual([x["term"] for x in T.projected(notes + [tips], "2026-12-17", terms=("5-Year",))], ["5-Year"])
        real = {"auctionDate": "2026-12-28T00:00:00", "securityTerm": "5-Year", "securityType": "Note", "floatingRate": "No", "tips": "No"}
        self.assertEqual(T.projected(notes + [tips, real], "2026-12-17", terms=("5-Year",)), [])     # the note itself is announced: no projection

    def test_a_projected_note_is_not_matched_by_a_tips_or_floating_rate_reopening(self):
        # 22 Dec 2026: the 2-year FRN and the 5-year TIPS reopenings of 23 Dec were counted as the projected 2- and 5-year notes
        recs = [{"auctionDate": "2026-12-23T00:00:00", "securityTerm": "1-Year 10-Month", "originalSecurityTerm": "2-Year", "securityType": "Note", "floatingRate": "Yes", "tips": "No"},
                {"auctionDate": "2026-12-23T00:00:00", "securityTerm": "4-Year 10-Month", "originalSecurityTerm": "5-Year", "securityType": "Note", "floatingRate": "No", "tips": "Yes"},
                {"auctionDate": "2026-12-22T00:00:00", "securityTerm": "19-Year 11-Month", "originalSecurityTerm": "20-Year", "securityType": "Bond", "floatingRate": "No", "tips": "No"}]
        (self.root / "state" / "reality" / "treasury_auctions.json").write_text(json.dumps({"auctions": recs}))
        c = {"deadline": "2027-01-29", "criteria": {"tolerance_days": 4, "projections": [
            {"term": "2-Year", "date": "2026-12-21"}, {"term": "5-Year", "date": "2026-12-23"}, {"term": "7-Year", "date": "2026-12-24"},
            {"term": "20-Year", "date": "2026-12-16"}]}}
        res, ev = FC._fc04(c, self.root, "2026-12-22")
        self.assertEqual(res, "PENDING")
        by = {x["term"]: x for x in ev["judged"]}
        self.assertEqual(by["2-Year"], {"term": "2-Year", "projected": "2026-12-21", "announced": None, "ok": False})   # no 2-year note was announced
        self.assertEqual((by["20-Year"]["announced"], by["20-Year"]["days_off"], by["20-Year"]["ok"]), ("2026-12-22", 6, False))
        self.assertEqual([x["term"] for x in ev["open"]], ["5-Year", "7-Year"])                      # the TIPS is not the 5-year note
        # a real 5-year note five days after the projection: judged, and outside the 4-day tolerance
        recs.append({"auctionDate": "2026-12-28T00:00:00", "securityTerm": "5-Year", "securityType": "Note", "floatingRate": "No", "tips": "No"})
        (self.root / "state" / "reality" / "treasury_auctions.json").write_text(json.dumps({"auctions": recs}))
        _, ev2 = FC._fc04(c, self.root, "2026-12-22")
        five = {x["term"]: x for x in ev2["judged"]}["5-Year"]
        self.assertEqual((five["announced"], five["days_off"], five["ok"]), ("2026-12-28", 5, False))

    def test_treasury_checks_list_the_auctions(self):
        recs = [auction("2026-12-08", cusip="W1"), auction("2026-12-09", cusip="W2"), auction("2026-12-15", cusip="LATER")]
        cs = FC.treasury_checks({"auctions": recs}, "2026-12-06")
        self.assertEqual(cs[0]["criteria"]["auctions"], ["UST-2026-12-08-W1", "UST-2026-12-09-W2"])


# ==================================================================================================== 12 Dec 2026 repairs
def _recon(as_of, ok=True):
    return {"reconciliation": {"ok": ok, "status": "RECONCILED" if ok else "BREAK"}, "broker_as_of": as_of}


class TestBrokerReadAfterTheClose(unittest.TestCase):
    """A reconciliation is an observation of a session only if the broker was read after that session closed."""

    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.out = Path(self.d.name)
        days = ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"]
        cal = [{"date": x, "open": "09:30", "close": "16:00"} for x in days] + [{"date": "2026-12-24", "open": "09:30", "close": "13:00"}]
        (self.out / "calendar.json").write_text(json.dumps({"sessions": cal}))

    def tearDown(self):
        self.d.cleanup()

    def test_the_close_in_utc(self):
        cal = json.loads((self.out / "calendar.json").read_text())
        self.assertEqual(FR.session_close_utc(cal, "2026-12-11"), "2026-12-11T21:00:00Z")           # 16:00 New York, EST = UTC-5
        self.assertEqual(FR.session_close_utc(cal, "2026-12-24"), "2026-12-24T18:00:00Z")           # the 13:00 half day
        self.assertIsNone(FR.session_close_utc(cal, "2026-12-12"))                                  # a Saturday is not a session

    def test_a_ledger_whose_broker_was_not_read_after_the_close_is_left_out(self):
        acc = {"long-term": _recon("2026-12-08T16:09:58+00:00"), "long-term (broker history)": _recon("2026-12-08T23:07:26Z"),
               "day-trader": _recon("the last 'Day trader fill check' run"), "day-trader (broker history)": _recon("2026-12-11T23:17:52Z")}
        line = FR.accounting_history(acc, out=self.out, at="2026-12-11T23:17:52Z")
        self.assertEqual(line["session"], "2026-12-11")
        self.assertEqual(sorted(line["accounts"]), ["day-trader", "day-trader (broker history)", "long-term"])
        self.assertEqual(line["accounts"]["day-trader (broker history)"], {"ok": True, "status": "RECONCILED", "broker_as_of": "2026-12-11T23:17:52Z"})
        self.assertIn("2026-12-08T23:07:26Z", line["not_observed"]["long-term (broker history)"])
        # read one minute before the 21:00 UTC close: still not an observation of that session
        early = FR.accounting_history({"day-trader (broker history)": _recon("2026-12-14T20:59:00Z")}, out=self.out, at="2026-12-14T23:10:00Z")
        self.assertEqual((early["accounts"], sorted(early["not_observed"])), ({}, ["day-trader (broker history)"]))

    def test_a_run_after_midnight_utc_belongs_to_the_session_that_has_closed(self):
        # GitHub started the 22:10 UTC run at 00:45 UTC the next day (22 Dec 2026): it observes the session that closed
        # at 21:00 UTC, not the one whose date the UTC clock already shows
        acc = {"long-term (broker history)": _recon("2026-12-15T00:45:47Z"), "day-trader (broker history)": _recon("2026-12-15T00:45:47Z")}
        line = FR.accounting_history(acc, out=self.out, at="2026-12-15T00:45:48Z")
        self.assertEqual(line["session"], "2026-12-14")
        self.assertNotIn("not_observed", line)
        self.assertEqual(sorted(line["accounts"]), ["day-trader (broker history)", "long-term (broker history)"])
        # a run during a session (15:00 UTC on 14 Dec, six hours before its close) still belongs to the last closed one
        mid = FR.accounting_history({"day-trader (broker history)": _recon("2026-12-14T15:00:00Z")}, out=self.out, at="2026-12-14T15:00:01Z")
        self.assertEqual(mid["session"], "2026-12-11")

    def test_a_break_seen_on_a_fresh_read_is_still_a_break(self):
        line = FR.accounting_history({"long-term (broker history)": _recon("2026-12-11T23:17:52Z", ok=False)}, out=self.out, at="2026-12-11T23:17:52Z")
        self.assertEqual(line["accounts"]["long-term (broker history)"]["ok"], False)
        self.assertNotIn("not_observed", line)

    def test_old_lines_are_corrected_by_a_new_line_and_never_edited(self):
        from bot.learn.core import Log
        H = Log(self.out / "accounting_history.jsonl")
        four = {k: {"ok": True, "status": "RECONCILED"} for k in ("long-term", "long-term (broker history)", "day-trader", "day-trader (broker history)")}
        for d, at in (("2026-12-08", "2026-12-08T23:07:29Z"), ("2026-12-09", "2026-12-09T23:17:19Z"), ("2026-12-10", "2026-12-10T23:32:01Z")):
            H.append("accounting", f"ACC-{d}-{at}", {"session": d, "checked_at": at, "accounts": four}, "bot/reality/fresh.py")
        (self.out / "broker_long-term.json").write_text(json.dumps({"fetched_at": "2026-12-08T23:07:26Z"}))
        (self.out / "broker_day-trader.json").write_text(json.dumps({"fetched_at": "2026-12-10T23:32:00Z"}))
        before = (self.out / "accounting_history.jsonl").read_text()
        r = FR.correct_accounting_history(out=self.out, at="2026-12-12T00:30:00Z")
        # 8 Dec: read at 23:07 UTC, after its 21:00 UTC close -> stays. 9 and 10 Dec: the long-term file is still the 8 Dec read.
        self.assertEqual(r["corrected"], ["2026-12-09", "2026-12-10"])
        after = (self.out / "accounting_history.jsonl").read_text()
        self.assertTrue(after.startswith(before))
        new = [json.loads(x) for x in after[len(before):].splitlines()]
        self.assertEqual([x["data"]["correction_of"] for x in new], ["ACC-2026-12-09-2026-12-09T23:17:19Z", "ACC-2026-12-10-2026-12-10T23:32:01Z"])
        self.assertEqual(sorted(new[0]["data"]["accounts"]), ["day-trader", "day-trader (broker history)", "long-term"])
        self.assertEqual(sorted(new[0]["data"]["not_observed"]), ["long-term (broker history)"])
        self.assertEqual(FR.correct_accounting_history(out=self.out, at="2026-12-12T00:31:00Z")["corrected"], [])     # once
        self.assertEqual(Log(self.out / "accounting_history.jsonl").verify(), (True, []))        # the chain is intact


class TestLedgerStatusUsesTheBrokerReadTime(unittest.TestCase):
    def test_a_ledger_reconciled_against_an_old_broker_file_is_not_fresh(self):
        # the accounting ran on 11 Dec, but the long-term broker file it compared with was read on 8 Dec at 23:07 UTC
        d = tempfile.TemporaryDirectory()
        root = Path(d.name)
        (root / "state" / "reality").mkdir(parents=True)
        (root / "state" / "reality" / "accounting.json").write_text(json.dumps({"checked_at": "2026-12-11T23:17:52Z", "accounts": {
            "long-term (broker history)": {"reconciliation": {"ok": True}, "broker_as_of": "2026-12-08T23:07:26Z"},
            "day-trader (broker history)": {"reconciliation": {"ok": True}, "broker_as_of": "2026-12-11T23:17:52Z"}}}))
        a = FW.live_status("accounting", root, at="2026-12-12T00:10:00Z")                            # 3 days 1 hour after the oldest read
        self.assertEqual(a["status"], "OPERATIONAL")
        self.assertIn("long-term 2026-12-08 23:07", a["why"])                                       # the read times are said, not 'fresh'
        self.assertIn("day-trader 2026-12-11 23:17", a["why"])
        b = FW.live_status("accounting", root, at="2026-12-13T12:00:00Z")                            # 4 days 12 hours: past the 4-day limit
        self.assertEqual(b["status"], "BLOCKED")
        self.assertIn("long-term", b["why"])
        d.cleanup()


class TestShadowBracketShapes(unittest.TestCase):
    """The skill pack journals a top-level side and planned.entry; the opening-range pair journals planned.side and planned.ref."""

    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.root = Path(self.d.name)
        (self.root / "state" / "learn").mkdir(parents=True)
        self.pf = self.root / "pred.jsonl"
        self.rec = {"id": "SK-X", "kind": "decision", "recorded_at": "2026-03-02T22:00:00Z",
                    "data": {"bot": "day-trader", "version": "skill-pack@v1", "instrument": {"ticker": "ZZZ"}, "action": "shadow-enter",
                             "side": "LONG", "shadow": True, "planned": {"entry": 100.0, "stop": 99.0, "target": 102.0, "qty": 300},
                             "decision_ts": "2026-03-02T14:50:00Z"}}
        (self.root / "state" / "learn" / "journal.jsonl").write_text(json.dumps(self.rec) + "\n")

    def tearDown(self):
        self.d.cleanup()

    @staticmethod
    def rising(api, sym, a, b, **kw):
        # SYNTHETIC 5-minute bars from 09:30 New York on 2 Mar 2026: flat at 100 for four bars, then +0.30 a bar
        from datetime import datetime as DT, timedelta as TD, timezone as TZ
        t0 = DT(2026, 3, 2, 14, 30, tzinfo=TZ.utc)
        px = [100.0] * 4 + [100.0 + 0.3 * i for i in range(1, 60)]
        return [{"t": (t0 + TD(minutes=5 * i)).isoformat().replace("+00:00", "Z"), "o": p, "h": p + 0.2, "l": p - 0.2, "c": p + 0.1, "v": 1_000_000}
                for i, p in enumerate(px)], "synthetic"

    def test_a_skill_pack_decision_keeps_its_side_and_entry(self):
        self.assertEqual(FW.ingest_shadow_decisions(root=self.root, path=self.pf)["added"], 1)
        o = json.loads(self.pf.read_text().splitlines()[0])["data"]["outcome"]
        self.assertEqual((o["side"], o["ref"], o["stop"], o["target"]), ("buy", 100.0, 99.0, 102.0))
        r = FW.resolve_shadow(self.rising, None, path=self.pf, root=self.root)
        self.assertEqual(r["resolved"], 1)
        res = json.loads(self.pf.read_text().splitlines()[1])["data"]
        self.assertTrue(res["observed"]["exit"].startswith("target"))                               # 102 is reached on the way up
        self.assertEqual((res["error"], res["problems"]), (0.0, []))

    def test_a_prediction_stored_without_side_or_entry_is_resolved_from_the_journal_record_it_cites(self):
        # the record the 11 Dec 2026 run wrote: the bracket's side and reference price were dropped
        FW.predict("skill-pack@v1", "ZZZ", "2026-03-02T14:50:00Z",
                   {"kind": "bracket", "side": None, "ref": None, "stop": 99.0, "target": 102.0, "claim": "target before stop"},
                   "2026-03-02T20:55:00Z", {"data_as_of": "2026-03-02T14:50:00Z", "journal_record": "SK-X"}, path=self.pf,
                   recorded_at="2026-03-02T14:50:00Z")
        self.assertEqual(FW.resolve_shadow(self.rising, None, path=self.pf, root=self.root)["resolved"], 1)
        res = json.loads(self.pf.read_text().splitlines()[1])["data"]
        self.assertTrue(res["observed"]["exit"].startswith("target"))
        self.assertIn("SK-X", res["problems"][0])                                                   # said in the record

    def test_one_prediction_that_cannot_be_resolved_does_not_stop_the_others(self):
        FW.predict("skill-pack@v1", "AAA", "2026-03-02T14:50:00Z", {"kind": "bracket", "side": None, "ref": None, "stop": 99.0, "target": 102.0},
                   "2026-03-02T20:55:00Z", {"data_as_of": "2026-03-02T14:50:00Z", "journal_record": "NOT-IN-THE-JOURNAL"}, path=self.pf,
                   recorded_at="2026-03-02T14:50:00Z")
        FW.predict("orb-pair@v1", "BBB", "2026-03-02T14:50:00Z", {"kind": "bracket", "side": "buy", "ref": 100.0, "stop": 99.0, "target": 102.0},
                   "2026-03-02T20:55:00Z", {"data_as_of": "2026-03-02T14:50:00Z"}, path=self.pf, recorded_at="2026-03-02T14:50:00Z")
        r = FW.resolve_shadow(self.rising, None, path=self.pf, root=self.root)
        self.assertEqual(r["resolved"], 1)
        self.assertEqual(len(r["errors"]), 1)
        self.assertIn("AAA", r["errors"][0])


class TestReleaseRevisit(unittest.TestCase):
    def test_a_release_is_looked_at_again_for_six_days(self):
        f = {"A-1": {"form": "8-K", "items": "2.02,9.01", "accepted_raw": "2026-09-24T20:17:37.000Z"},
             "A-2": {"form": "8-K", "items": "2.02,9.01", "accepted_raw": "2026-12-10T21:20:01.000Z"},
             "A-3": {"form": "8-K", "items": "5.02", "accepted_raw": "2026-12-11T21:00:00.000Z"}}
        # the day it arrives: new. The next days: known, but looked at again (a scorecard within 24 hours, the next session's close)
        self.assertEqual(FR.results_to_refresh(f, {"A-1"}, "2026-12-10"), (["A-2"], []))
        self.assertEqual(FR.results_to_refresh(f, {"A-1", "A-2"}, "2026-12-11"), ([], ["A-2"]))
        self.assertEqual(FR.results_to_refresh(f, {"A-1", "A-2"}, "2026-12-16"), ([], ["A-2"]))
        self.assertEqual(FR.results_to_refresh(f, {"A-1", "A-2"}, "2026-12-17"), ([], []))               # 7 days later: left alone


class TestReactionToAFreshRelease(unittest.TestCase):
    def test_the_request_stops_20_minutes_ago_and_an_unfinished_session_is_not_a_close(self):
        from datetime import datetime as DT, timezone as TZ
        seen = []

        class Api:                                              # SYNTHETIC daily closes of 9, 10 and 11 Dec 2026
            def get(self, host, path, q):
                seen.append(q["end"])
                px = {"ZZZ": [100, 104, 110], "SPY": [500, 505, 520]}[path.split("/")[3]]
                return {"bars": [{"t": f"2026-12-{d:02d}T05:00:00Z", "c": c} for d, c in zip((9, 10, 11), px)]}

        # released 10 Dec at 21:20 UTC (16:20 New York, after the close); asked on 11 Dec at 23:15 UTC (18:15 New York)
        r = FT.reactions(Api(), "ZZZ", ["2026-12-10T21:20:01Z"], at=DT(2026, 12, 11, 23, 15, tzinfo=TZ.utc))
        self.assertEqual(seen, ["2026-12-11T22:55:00Z"] * 2)                                        # not 20 Dec: recent SIP data is refused
        x = r["reactions"]["2026-12-10T21:20:01Z"]
        self.assertAlmostEqual(x["return"], 110 / 104 - 1)                                          # 10 Dec close -> 11 Dec close
        self.assertAlmostEqual(x["abnormal"], (110 / 104 - 1) - (520 / 505 - 1))
        # asked during the 11 Dec session (15:00 UTC, 10:00 New York): 11 Dec has no close yet, so no reaction is recorded
        r2 = FT.reactions(Api(), "ZZZ", ["2026-12-10T21:20:01Z"], at=DT(2026, 12, 11, 15, 0, tzinfo=TZ.utc))
        self.assertEqual(r2["reactions"], {})
        # a release of months ago is asked for as before (the end date stays a date)
        seen.clear()
        FT.reactions(Api(), "ZZZ", ["2026-09-24T20:17:37Z"], at=DT(2026, 12, 11, 23, 15, tzinfo=TZ.utc))
        self.assertEqual(seen, ["2026-10-04"] * 2)


    def test_a_release_without_consensus_still_keeps_its_measured_reaction(self):
        a = C.assess(None, {"abnormal": -0.012})
        self.assertEqual((a["status"], a["abnormal_return"]), ("NO CONSENSUS", -0.012))             # a reaction is not a surprise
        self.assertNotIn("abnormal_return", C.assess(None, None))


class TestEitherPaperKeyReadsMarketData(unittest.TestCase):
    def test_market_data_uses_the_key_that_is_set(self):
        dt = {"APCA_DT_KEY_ID": "test-id", "APCA_DT_SECRET_KEY": "test-secret"}
        lt = {"APCA_API_KEY_ID": "test-id", "APCA_API_SECRET_KEY": "test-secret"}
        self.assertEqual(BR.market_data_client(env=dt).account, "day-trader")                       # the long-term key is missing
        self.assertEqual(BR.market_data_client(env={**dt, **lt}).account, "long-term")
        self.assertEqual(BR.market_data_client(env={**dt, "APCA_API_KEY_ID": "", "APCA_API_SECRET_KEY": "test-secret"}).account, "day-trader")
        with self.assertRaises(BR.MissingKeys):
            BR.market_data_client(env={})
        with self.assertRaises(BR.MissingKeys):                                                      # an account's own data never falls back
            BR.ReadOnlyAlpaca("long-term", env=dt)


# ==================================================================================================== 22 Dec 2026 repair
class TestOneAccountDownDoesNotStopTheRun(unittest.TestCase):
    """14-18 Dec 2026: the long-term key was refused (HTTP 401) and the daily run stopped at its first line, five
    sessions in a row. Nothing else ran: no day-trader reconciliation, no resolutions, no judgments."""

    def test_a_refused_key_blocks_that_account_only(self):
        from unittest.mock import patch
        calls = []

        def http(method, url):                                   # SYNTHETIC broker: the first account's key is refused
            calls.append(url)
            if len(calls) == 1:
                raise RuntimeError('GET /v2/account: HTTP 401 {"message": "unauthorized."}')
            if url.endswith("/v2/account"):
                return {"status": "ACTIVE", "currency": "USD", "cash": "100000", "equity": "100000", "created_at": "2026-11-17T00:00:00Z"}
            return []                                            # no positions, no activities

        with tempfile.TemporaryDirectory() as d, patch.object(FT, "OUT", Path(d)):
            r = FT.accounts(http=http)
            self.assertEqual(r["long-term"]["status"], "BLOCKED")
            self.assertIn("HTTP 401", r["long-term"]["why"])
            self.assertEqual(r["day-trader"]["status"], "OK")                                       # the other account is still read
            self.assertFalse((Path(d) / "broker_long-term.json").exists())                          # nothing is written for an unread account
            self.assertTrue((Path(d) / "broker_day-trader.json").exists())
        self.assertEqual(FT.unread(r), ["long-term"])
        self.assertEqual(FT.unread({"long-term": {"status": "OK"}, "day-trader": {"status": "OK"}}), [])


if __name__ == "__main__":
    unittest.main()
