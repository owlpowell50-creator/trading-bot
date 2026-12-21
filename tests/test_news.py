"""Tests for Financial Brain 43.0, the market intelligence agent (bot/news).

Every fixture below is a LABELLED HISTORICAL EXAMPLE or synthetic data built for the test: none of it is presented as
current news, and no test touches the network. Tests that need numpy are skipped on the bare Python the bots run on.
"""
import json
import math
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    import numpy as np
except ImportError:  # the bots' bare Python
    np = None

from bot.news import classify as K
from bot.news import sources as S

if np is not None:
    from bot.news import analysis as A
    from bot.news import market as M
    from bot.news import memory as MEM
    from bot.news import notes as N
    from bot.news import store as ST

UTC = timezone.utc
FED_RSS = b"""<rss><channel>
<item><title>Federal Reserve issues FOMC statement</title><link>https://www.federalreserve.gov/newsevents/pressreleases/monetary20251210a.htm</link>
<description>Recent indicators suggest that economic activity has been expanding at a moderate pace.</description>
<pubDate>Wed, 10 Dec 2025 19:00:00 GMT</pubDate><category>Monetary Policy</category></item>
<item><title>Federal Reserve Board announces approval of application</title><link>https://www.federalreserve.gov/x.htm</link>
<pubDate>Thu, 11 Dec 2025 21:30:00 GMT</pubDate><category>Orders on Banking Applications</category></item>
</channel></rss>"""
SEC_ATOM = b"""<feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>8-K - EXAMPLE SEMICONDUCTOR CORP (0001045810) (Filer)</title>
<link rel="alternate" type="text/html" href="https://www.sec.gov/Archives/edgar/data/1045810/000104581025000123/0001045810-25-000123-index.htm"/>
<summary type="html">&lt;b&gt;Filed:&lt;/b&gt; 2025-11-19 &lt;b&gt;AccNo:&lt;/b&gt; 0001045810-25-000123 &lt;b&gt;Size:&lt;/b&gt; 1 MB
Item 2.02: Results of Operations and Financial Condition Item 9.01: Financial Statements and Exhibits</summary>
<updated>2025-11-19T16:21:13-05:00</updated></entry></feed>"""
TICKERS = {"NVDA": {"cik": 1045810, "name": "EXAMPLE SEMICONDUCTOR CORP", "exchange": "Nasdaq"},     # synthetic identity
           "AVT": {"cik": 8858, "name": "AVNET INC", "exchange": "Nasdaq"},
           "XOM": {"cik": 34088, "name": "EXXON MOBIL CORP", "exchange": "NYSE"},
           "ALL": {"cik": 899051, "name": "ALLSTATE CORP", "exchange": "NYSE"}}


def news(i, headline, syms, published, summary=""):
    return {"source": "alpaca", "publisher": "Benzinga", "provider_id": str(i), "headline": headline, "summary": summary,
            "url": f"https://www.benzinga.com/example/{i}", "author": "x", "published_at": published, "updated_at": None,
            "symbols": syms, "retrieved_at": "2025-11-20T12:00:00+00:00", "kind": "news"}


class Timestamps(unittest.TestCase):
    def test_zones(self):
        self.assertEqual(S.iso(S.parse_ts("2025-11-19T16:21:13-05:00")), "2025-11-19T21:21:13+00:00")
        self.assertEqual(S.iso(S.parse_ts("2025-11-19T21:21:13Z")), "2025-11-19T21:21:13+00:00")
        self.assertEqual(S.iso(S.parse_ts("Wed, 10 Dec 2025 19:00:00 GMT")), "2025-12-10T19:00:00+00:00")
        self.assertIsNone(S.parse_ts("2025-11-19T21:21:13"), "a timestamp without a time zone is refused")

    def test_bls_calendar_zone_alias(self):
        ics = b"BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART;TZID=US-Eastern:20251210T083000\nSUMMARY:Consumer Price Index for November 2025\nEND:VEVENT\nEND:VCALENDAR"
        ev = S.bls_calendar(ics)[0]
        self.assertEqual(ev["at"], "2025-12-10T13:30:00+00:00")
        self.assertTrue(ev["at_ny"].endswith("-05:00"))

    def test_bea_calendar_utc_times_and_escapes(self):
        ics = (b"BEGIN:VCALENDAR\r\nX-WR-TIMEZONE:America/New_York\r\nBEGIN:VEVENT\r\nDTSTART:20251223T133000Z\r\n"
               b"SUMMARY:Gross Domestic Product\\, 3rd Quarter 2025 (Third Estimate)\\, Corporat\r\n e Profits\r\nEND:VEVENT\r\n"
               b"END:VCALENDAR\r\n")
        x = S.bea_calendar(ics)[0]
        self.assertEqual(x["name"], "Gross Domestic Product, 3rd Quarter 2025 (Third Estimate), Corporate Profits")
        self.assertEqual((x["at"], x["at_ny"]), ("2025-12-23T13:30:00+00:00", "2025-12-23T08:30:00-05:00"))

    def test_fomc_page(self):
        html = (b'<h4><a id="1">2025 FOMC Meetings</a></h4><div class="fomc-meeting__month"><strong>December</strong></div>'
                b'<div class="fomc-meeting__date">9-10*</div><div class="fomc-meeting__month"><strong>October/November</strong></div>'
                b'<div class="fomc-meeting__date">28-29</div>')
        got = S.fomc_calendar(html)
        self.assertEqual([g["date"] for g in got], ["2025-11-29", "2025-12-10"])
        self.assertTrue(got[1]["projections"])
        self.assertEqual(got[1]["statement_at"], "2025-12-10T19:00:00+00:00")


class Sources(unittest.TestCase):
    def test_fed_rss(self):
        items = S.fed_press(FED_RSS)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["published_at"], "2025-12-10T19:00:00+00:00")
        self.assertEqual(K.categorize(items[0])[0][0], "rate decision")

    def test_sec_8k(self):
        it = S.sec_8k(SEC_ATOM)[0]
        self.assertEqual((it["cik"], it["items"], it["provider_id"]), (1045810, ["2.02", "9.01"], "0001045810-25-000123"))
        self.assertEqual(it["published_at"], "2025-11-19T21:21:13+00:00")
        self.assertIn("results of operations", it["headline"])
        self.assertEqual(K.categorize(it)[0][0], "earnings")

    def test_earnings_dates_after_close_roll_forward(self):
        sub = {"filings": {"recent": {"form": ["8-K", "8-K", "10-Q"], "items": ["2.02,9.01", "5.02", ""],
                                      "acceptanceDateTime": ["2025-11-19T16:21:13.000Z", "2025-10-01T12:00:00.000Z", "2025-11-19T20:00:00.000Z"]}}}
        self.assertEqual(S.earnings_dates(sub), ["2025-11-19"])        # 11:21 New York: same session
        sub["filings"]["recent"]["acceptanceDateTime"][0] = "2025-11-19T21:21:13.000Z"   # 16:21 New York: next day
        self.assertEqual(S.earnings_dates(sub), ["2025-11-20"])


class Identity(unittest.TestCase):
    def test_tags_checked_never_guessed(self):
        it = news(1, "IT stocks rally as ALL eyes turn to chips", ["NVDA", "XYZQ"], "2025-11-20T14:00:00+00:00")
        ok, bad = K.verify_symbols(it, TICKERS, {"SPY"})
        self.assertEqual([o["ticker"] for o in ok], ["NVDA"])
        self.assertEqual(bad, ["XYZQ"])                               # unknown tag reported, not used
        self.assertNotIn("ALL", [o["ticker"] for o in ok])           # words in the text are never tickers

    def test_sec_filing_mapped_by_cik(self):
        it = S.sec_8k(SEC_ATOM)[0]
        ok, _ = K.verify_symbols(it, TICKERS, set())
        self.assertEqual(ok[0]["ticker"], "NVDA")

    def test_same_symbol_different_company_is_not_the_event_company(self):
        it = news(5, "Avenir Telecom Reports First-Half 2026-2027 Financial Results", ["AVT"], "2026-12-05T08:04:12+00:00")
        ok, _ = K.verify_symbols(it, TICKERS, set())
        self.assertEqual((ok[0]["ticker"], ok[0]["in_headline"]), ("AVT", False))    # a French AVT is not Avnet
        it = news(6, "U.S. FDA Approves Globex's Biosimilars to Example Semiconductor's Drug", ["NVDA"], "2026-12-04T21:31:00+00:00")
        e = K.verify_symbols(it, TICKERS, set())[0][0]
        self.assertEqual((e["in_headline"], e["subject"]), (True, False))           # named, but not the subject
        e = K.verify_symbols(news(7, "Example Semiconductor Receives FDA Approval", ["NVDA"], "2026-12-04T21:31:00+00:00"), TICKERS, set())[0][0]
        self.assertTrue(e["subject"])

    def test_an_analyst_note_is_about_the_company_covered(self):
        tick = dict(TICKERS, GS={"cik": 886982, "name": "GOLDMAN SACHS GROUP INC", "exchange": "NYSE"})
        it = news(8, "Goldman Sachs Upgrades Example Semiconductor to Buy", ["GS", "NVDA"], "2026-12-04T14:00:00+00:00")
        ents, _ = K.verify_symbols(it, tick, set())
        self.assertEqual(K.primary_entity(ents, "analyst action", it["headline"])["ticker"], "NVDA")
        self.assertIn("|NVDA|", K.event_key(it, "analyst action", ents, datetime(2026, 12, 4, 14, tzinfo=UTC)))
        it = news(9, "Goldman Sachs Reports Fourth Quarter Results", ["GS", "NVDA"], "2026-12-04T14:00:00+00:00")
        ents, _ = K.verify_symbols(it, tick, set())
        self.assertEqual(K.primary_entity(ents, "results")["ticker"], "GS")
        it = news(10, "Example Semiconductor Price Target Raised by Goldman Sachs", ["GS", "NVDA"], "2026-12-04T14:00:00+00:00")
        ents, _ = K.verify_symbols(it, tick, set())
        self.assertEqual(K.primary_entity(ents, "analyst action", it["headline"])["ticker"], "NVDA")   # the bank wrote it
        it = news(11, "Goldman Sachs Adjusts Price Target", ["GS"], "2026-12-04T14:00:00+00:00")
        ents, _ = K.verify_symbols(it, tick, set())
        self.assertIsNone(K.primary_entity(ents, "analyst action", it["headline"]))     # only the bank is tagged

    def test_sectors(self):
        self.assertEqual(K.sector_of(3674), ("Information Technology", "XLK"))
        self.assertEqual(K.sector_of(1311), ("Energy", "XLE"))
        self.assertEqual(K.sector_of(6798), ("Real Estate", "XLRE"))
        self.assertTrue(K.sector_of(None)[0].startswith("unknown"))


class Materiality(unittest.TestCase):
    def test_levels(self):
        cpi = {"source": "fed", "headline": "Consumer Price Index rose 0.3 percent", "summary": ""}
        self.assertEqual(K.materiality(K.categorize(cpi), cpi, [], None, set())[0], "HIGH")
        pt = news(2, "Analyst raises price target on Example Corp", ["NVDA"], "2025-11-20T14:00:00+00:00")
        self.assertEqual(K.materiality(K.categorize(pt), pt, [{"ticker": "NVDA"}], None, set())[0], "LOW")
        none = news(3, "Five things to watch this weekend", [], "2025-11-20T14:00:00+00:00")
        self.assertEqual(K.materiality([], none, [], None, set())[0], "INSUFFICIENT EVIDENCE")

    def test_roundup_capped_and_reaction_raises(self):
        it = news(4, "Example Corp to acquire Rival Inc in definitive agreement", ["NVDA"] * 1, "2025-11-20T14:00:00+00:00")
        many = [{"ticker": t} for t in ("A", "B", "C", "D", "E")]
        self.assertEqual(K.materiality(K.categorize(it), it, many, None, set())[0], "LOW")
        low = news(5, "Example Corp launches new product", ["NVDA"], "2025-11-20T14:00:00+00:00")
        lvl, basis = K.materiality(K.categorize(low), low, [{"ticker": "NVDA"}],
                                   {"z": 3.4, "abnormal": -0.08, "ticker": "NVDA"}, set())
        self.assertEqual(lvl, "HIGH")
        self.assertTrue(any("abnormal move" in b for b in basis))

    def test_direction_hint_is_text_only(self):
        self.assertEqual(K.direction_hint({"headline": "Example Corp beats estimates and raises guidance"})[0], "positive")
        self.assertEqual(K.direction_hint({"headline": "Example Corp misses estimates, cuts outlook"})[0], "negative")
        self.assertEqual(K.direction_hint({"headline": "Example Corp beats on revenue but cuts guidance"})[0], "mixed")


@unittest.skipIf(np is None, "needs numpy")
class Events(unittest.TestCase):
    def ctx(self):
        c = A.Context(api=None, tickers=TICKERS, now=datetime(2025, 11, 20, 23, 0, tzinfo=UTC), offline=True)
        c.holdings = {"PDBC": {"bot": "long-term", "market_value": 1.0}, "_as_of": {}}
        return c

    def test_syndicated_copies_merge_and_ids_are_stable(self):
        ev = {}
        items = [news(10, "Example Semiconductor Q3 earnings beat estimates; revenue up 60%", ["NVDA"], "2025-11-19T21:25:00+00:00"),
                 news(11, "Example Semiconductor Q3 earnings beat estimates, revenue up 60%", ["NVDA"], "2025-11-19T21:31:00+00:00"),
                 news(12, "Example Semiconductor raises guidance for Q4", ["NVDA"], "2025-11-19T22:10:00+00:00"),
                 news(13, "Example Semiconductor Q3 earnings beat estimates; revenue up 60%", ["NVDA"], "2025-11-21T15:00:00+00:00")]
        st = A.ingest(items, self.ctx(), ev)
        self.assertEqual(st["new_events"], 2)                  # 19 Nov results (3 articles) and a new 21 Nov key
        self.assertEqual(st["duplicates_removed"], 1)          # the near-identical syndicated copy
        self.assertEqual(st["linked_follow_ups"], 1)           # the guidance story joins the results event
        first = sorted(ev.values(), key=lambda e: e["first_published"])[0]
        self.assertEqual(len(first["articles"]), 3)
        ev2 = {}
        A.ingest(list(reversed(items[:3])), self.ctx(), ev2)
        self.assertEqual(sorted(ev), sorted(ev | ev2)[:len(ev)])
        self.assertIn(first["id"], ev2)                        # the same event gets the same ID in any order
        st2 = A.ingest(items, self.ctx(), ev)
        self.assertEqual(st2["already_known"], 4)              # re-fetching adds nothing

    def test_old_event_is_not_new_information(self):
        ev = {}
        A.ingest([news(20, "Recap: Example Corp's acquisition of Rival Inc, announced last week", ["NVDA"], "2025-11-20T14:00:00+00:00")], self.ctx(), ev)
        e = next(iter(ev.values()))
        self.assertFalse(e["new_information"])

    def test_retype_keeps_id_history_and_old_key(self):
        ev = {}
        A.ingest([news(50, "Example Semiconductor Price Target Raised by Freedom Capital Markets", ["NVDA"], "2025-11-20T14:00:00+00:00")], self.ctx(), ev)
        e = next(iter(ev.values()))
        old_key = e["key"]
        e.update({"category": "merger or acquisition", "cat_detail": [["merger or acquisition", "HIGH", "x"]], "rules": "old",
                  "materiality": "HIGH", "key": "merger-or-acquisition|NVDA|2025-11-20"})
        changed = A.reclassify(ev, "2025-11-21T00:00:00+00:00")
        self.assertEqual(changed, [e["id"]])
        self.assertEqual((e["category"], e["rules"], e["needs_analysis"]), ("analyst action", K.RULES, True))
        self.assertEqual(e["key"], old_key)
        self.assertIn("merger-or-acquisition|NVDA|2025-11-20", e["previous_keys"])
        self.assertTrue(any(v["field"] == "category" and v["was"] == "merger or acquisition" for v in e["versions"]))
        self.assertEqual(A.reclassify(ev, "2025-11-21T00:01:00+00:00"), [])        # once per rules version
        st = A.ingest([news(51, "Freedom Capital Markets raises Example Semiconductor price target to $120", ["NVDA"], "2025-11-20T15:00:00+00:00")],
                      self.ctx(), ev)
        self.assertEqual(st["new_events"], 0)                  # the same analyst note joins the existing event

    def test_retype_merges_events_that_now_share_an_identity(self):
        ev = {}
        A.ingest([news(53, "Morgan Stanley Raises Price Target on Example Semiconductor to $84", ["NVDA"], "2025-11-20T14:00:00+00:00"),
                  news(54, "BofA Securities Raises Price Target on Example Semiconductor to $76", ["NVDA"], "2025-11-20T16:00:00+00:00")], self.ctx(), ev)
        self.assertEqual(len(ev), 1)                            # same identity from the start
        e1 = next(iter(ev.values()))
        e2 = json.loads(json.dumps(e1))
        e2.update({"id": "EV-OLD-2", "key": "results|NVDA|2025-11-20", "category": "results", "rules": "old",
                   "first_published": "2025-11-20T16:00:00+00:00", "articles": [e1["articles"][1]]})
        e1["articles"] = e1["articles"][:1]; e1["rules"] = "old"
        ev["EV-OLD-2"] = e2
        A.reclassify(ev, "2025-11-21T00:00:00+00:00", protected=set())
        self.assertEqual(list(ev), [e1["id"]])                 # folded into the earlier event, recorded on it
        self.assertEqual(len(e1["articles"]), 2)
        self.assertIn("EV-OLD-2", e1["merged_ids"])
        ev["EV-OLD-3"] = {**json.loads(json.dumps(e2)), "id": "EV-OLD-3", "rules": "old"}
        A.reclassify(ev, "2025-11-21T00:01:00+00:00", protected={"EV-OLD-3"})
        self.assertIn("EV-OLD-3", ev)                          # a note or an assessment refers to it: kept

    def test_unrelated_unlisted_stories_never_share_an_event(self):
        ev = {}
        A.ingest([news(60, "Tekova Oyj Acquires Majority Stake in Adde Oy", [], "2025-11-20T09:00:00+00:00"),
                  news(61, "Eventer Technologies Closes Full Acquisition of Israeli Subsidiary", [], "2025-11-20T10:00:00+00:00"),
                  news(62, "Eventer Technologies Completes Full Acquisition of Its Israeli Subsidiary", [], "2025-11-20T11:00:00+00:00")],
                 self.ctx(), ev)
        self.assertEqual(sorted(len(e["articles"]) for e in ev.values()), [1, 2])       # a reworded copy joins its story only
        mixed = next(e for e in ev.values() if len(e["articles"]) == 1)
        other = next(e for e in ev.values() if len(e["articles"]) == 2)
        other["articles"].append({**mixed["articles"][0], "relation": "follow-up or related article"})   # the old 'market' merge
        del ev[mixed["id"]]
        for e in ev.values():
            e["rules"] = "old"
        A.reclassify(ev, "2025-11-21T00:00:00+00:00", protected=set())
        self.assertEqual(sorted(len(e["articles"]) for e in ev.values()), [1, 2])       # split back into its own event
        self.assertTrue(any(v["field"] == "split" for e in ev.values() for v in e["versions"]))

    def test_company_comment_on_macro_is_not_market_wide(self):
        ev = {}
        A.ingest([news(52, "Initech CEO Comments on US Tariff Announcements", ["INTC.SW"], "2025-11-20T14:00:00+00:00")], self.ctx(), ev)
        e = next(iter(ev.values()))
        self.assertEqual(e["category"], "geopolitics or trade")
        self.assertEqual(e["unverified_symbols"], ["INTC.SW"])
        ctx = self.ctx()
        ctx.bars = {"SPY": synthetic_bars()[1]}
        A.analyse(e, ctx)
        self.assertEqual(e["materiality"], "LOW")
        self.assertTrue(any("capped at LOW" in b for b in e["materiality_basis"]))

    def test_unnamed_tag_is_not_the_event_company(self):
        ev = {}
        A.ingest([news(55, "Avenir Telecom Reports First-Half 2026-2027 Financial Results", ["AVT"], "2025-11-20T08:04:00+00:00")], self.ctx(), ev)
        e = next(iter(ev.values()))
        ctx = self.ctx()
        days, spy, stk = synthetic_bars()
        ctx.bars = {"SPY": spy, "AVT": stk}
        A.analyse(e, ctx)
        self.assertEqual(e["materiality"], "LOW")
        self.assertTrue(any("not named in the headline" in b for b in e["materiality_basis"]))
        self.assertIsNone(e["analysis"]["reaction"])          # Avnet's prices are never read as Avenir's reaction

    def test_licensed_text_not_kept(self):
        ev = {}
        A.ingest([news(30, "Example Corp to acquire Rival Inc", ["NVDA"], "2025-11-20T14:00:00+00:00", summary="licensed summary text")],
                 self.ctx(), ev)
        self.assertEqual(next(iter(ev.values()))["summary"], "")

    def test_implication_classes(self):
        e = {"materiality": "MEDIUM", "direction_hint": "positive"}
        self.assertEqual(A.classify_implication(e, {"z": 2.5})[0], "ALREADY REFLECTED IN PRICE")
        self.assertEqual(A.classify_implication(e, {"z": 0.4})[0], "BULLISH SCENARIO")
        self.assertEqual(A.classify_implication(e, {"z": -2.5})[0], "MIXED IMPACT")
        self.assertEqual(A.classify_implication({"materiality": "LOW", "direction_hint": "positive"}, None)[0], "NO ACTION")
        self.assertEqual(A.classify_implication({"materiality": "HIGH", "direction_hint": None}, None)[0], "INSUFFICIENT EVIDENCE")
        other = {"name": "EXAMPLE SEMICONDUCTOR CORP", "subject": False}          # "FDA approves a rival's copy of its drug"
        self.assertEqual(A.classify_implication(e, {"z": 0.4}, other)[0], "INSUFFICIENT EVIDENCE")

    def test_reaction_day(self):
        self.assertEqual(A.ny_day_for_reaction(datetime(2025, 11, 19, 21, 25, tzinfo=UTC)), "2025-11-20")   # after the close
        self.assertEqual(A.ny_day_for_reaction(datetime(2025, 11, 21, 22, 0, tzinfo=UTC)), "2025-11-24")    # Friday evening -> Monday


def synthetic_bars(n=900, jumps=(), seed=1, ticker_beta=1.2):
    """Synthetic market (SPY) and stock with planted abnormal moves on given indices (not market data)."""
    rng = np.random.default_rng(seed)
    d0 = date(2022, 1, 3)
    days, d = [], d0
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += timedelta(days=1)
    rm = rng.normal(0.0004, 0.01, n)
    ri = ticker_beta * rm + rng.normal(0, 0.012, n)
    for k, j in jumps:
        ri[k] += j
    pm = 400 * np.cumprod(1 + rm); pi = 100 * np.cumprod(1 + ri)
    spy = [(days[k], float(pm[k]), 1e8, days[k]) for k in range(n)]
    stk = [(days[k], float(pi[k]), 2e6, days[k]) for k in range(n)]
    return days, spy, stk


class EventTypes(unittest.TestCase):
    """Regression cases from the first real run (5 Dec 2026), rewritten with invented company names: the same headline
    shapes had been typed as mergers, central-bank or rate decisions, or results, and several were rated HIGH."""
    CASES = [
        ("Globex Medical Price Target Raised by Freedom Capital Markets", "analyst action"),
        ("Peel Hunt Upgrades Initech plc to Buy", "analyst action"),
        ("BTIG Raises Globex Price Target to $199", "analyst action"),
        ("Several Brokers Adjust Price Targets on Globex Following Q3 Earnings", "analyst action"),
        ("Initech Initiated at Outperform by LifeSci Capital", "analyst action"),
        ("Morgan Stanley Maintains Globex Rating in Telecom Sector Update", "analyst action"),
        ("Barclays Expects Bank of England to Hold Rates Through 2027", "third-party forecast"),
        ("Globex's Higher Cost-Savings Target Boosts Earnings Outlook, RBC Says", "third-party forecast"),
        ("Economists Expect Payrolls to Rise by 150,000 in November", "third-party forecast"),
        ("CPI Preview: Core Inflation Expected to Rise 0.3% in November", "macro preview"),
        ("Shareholder Rights Litigation Firm Investigates Initech, Inc. Over Securities Law Claims", "law-firm solicitation"),
        ("Globex Completes Acquisition of Initech's Former Houston Plant", "deal update"),
        ("Initech Shareholders Approve Merger with Globex", "deal update"),
        ("Globex Extends Tender Offer for Initech Shares", "deal update"),
        ("Globex Accelerates Executive Stock Awards Ahead of Pending Merger", "deal update"),
        ("Globex Terminates Merger Agreement with Initech", "deal break"),
        ("Globex in Advanced Talks to Acquire Initech for $15 Billion", "merger or acquisition"),
        ("Globex Announces 20% Workforce Reduction Following Acquisition of Initech Subsidiaries", "restructuring"),
        ("Globex Announces Fourth Quarter 2026 Earnings Conference Call Details", "earnings date"),
        ("Globex to Release Fiscal 2027 Second Quarter Earnings on January 6, 2027", "earnings date"),
        ("Globex Reports Q3 2026 Financial Results and Receives Analyst Coverage Update", "earnings"),
        ("Globex Raises 2026 AFFO and Acquisition Guidance", "guidance change"),
        ("Globex Reaffirms 2026 Financial Guidance", "guidance reaffirmed"),
        ("Fitch Affirms Globex's BB- Rating with Stable Outlook", "credit rating affirmation"),
        ("S&P Upgrades Globex Credit Rating to 'A'", "credit rating"),
        ("Moody's Raises Full-Year Guidance", "guidance change"),           # the rating agency as a company
        ("Globex Set to Join S&P 500", "index change"),
        ("Globex Launches New SEK 50 Million Share Buyback Program", "capital return"),
        ("Globex SE Finalizes \u20ac146 Million Cartel Fine", "enforcement or litigation"),
        ("Globex Insider Sold Shares Worth $3,127,902", "insider transaction"),
        ("Globex SE Publishes Voting Rights Notification", "holdings disclosure"),
        ("Globex and Initech Delay U.S. Regulatory Submission for Examplimab", "FDA or regulatory decision"),
        ("Fed Holds Rates Steady, Signals Two Cuts in 2027", "rate decision"),
        ("U.S. CPI Rises 0.3% in November", "inflation release"),
        ("Eurozone Inflation Slows to 2.1% in November", "foreign macro data"),
    ]

    def test_headline_shapes(self):
        for head, want in self.CASES:
            got = K.categorize(news(900, head, ["NVDA"], "2026-12-04T14:00:00+00:00"))
            self.assertEqual(got[0][0] if got else None, want, head)

    def test_not_turned_into_events(self):
        for head in ("Tech Giants' Call for Quantum-Safe Encryption Boosts Initech Outlook",   # nobody's guidance
                     "Globex Maintains Quarterly Dividend at $0.70 a Share"):
            got = K.categorize(news(901, head, ["NVDA"], "2026-12-04T14:00:00+00:00"))
            self.assertNotIn(got[0][0] if got else None, ("guidance change", "analyst action", "merger or acquisition"), head)

    def test_8k_items_alone_never_make_a_merger(self):
        it = {"source": "sec", "headline": "GLOBEX CORP: 8-K Item 1.01 material agreement; Item 2.03 new direct financial obligation",
              "items": ["1.01", "2.03", "9.01"]}
        cats = K.categorize(it)
        self.assertEqual([c[0] for c in cats], ["material agreement", "financing"])
        self.assertEqual(K.materiality(cats, it, [{"ticker": "NVDA"}], None, set())[0], "LOW")
        self.assertEqual(K.categorize({"source": "sec", "headline": "x", "items": ["2.02", "9.01"]})[0][0], "earnings")

    def test_announced_dates(self):
        self.assertEqual(K.announced_date("Globex to Release Fiscal 2027 Second Quarter Earnings on January 6, 2027"), "2027-01-06")
        self.assertEqual(K.announced_date("Globex Announces Q4 Results Date: Feb. 12, 2027"), "2027-02-12")
        self.assertIsNone(K.announced_date("Globex Schedules Fiscal Year 2026 Financial Results Announcement"))
        self.assertIsNone(K.announced_date("Globex to report on February 30, 2027"))       # not a real date

    def test_commentary_is_never_credited_with_a_move(self):
        it = news(902, "BTIG Raises Globex Price Target to $199", ["NVDA"], "2026-12-04T14:00:00+00:00")
        lvl, basis = K.materiality(K.categorize(it), it, [{"ticker": "NVDA"}],
                                   {"z": 3.6, "abnormal": 0.07, "ticker": "NVDA", "sessions_since": 1}, {"NVDA"})
        self.assertEqual(lvl, "LOW")                                   # no reaction bump, no watch-list bump
        self.assertTrue(any("not credited" in b for b in basis))

    def test_no_reaction_lowers_company_news(self):
        it = news(903, "Globex in Advanced Talks to Acquire Initech", ["NVDA"], "2026-12-04T14:00:00+00:00")
        lvl, basis = K.materiality(K.categorize(it), it, [{"ticker": "NVDA"}],
                                   {"z": 0.3, "abnormal": 0.002, "ticker": "NVDA", "sessions_since": 1}, {"NVDA"})
        self.assertEqual(lvl, "LOW")                                   # MEDIUM base, the market did not react
        self.assertTrue(any("barely reacted" in b for b in basis))
        lvl, _ = K.materiality(K.categorize(it), it, [{"ticker": "NVDA"}],
                               {"z": 3.2, "abnormal": 0.15, "ticker": "NVDA", "sessions_since": 1}, set())
        self.assertEqual(lvl, "HIGH")                                  # a target's jump confirms it


@unittest.skipIf(np is None, "needs numpy")
class Market(unittest.TestCase):
    def test_reaction_and_event_study(self):
        ks = list(range(300, 880, 60))                        # 10 planted events, +8% abnormal on the day
        days, spy, stk = synthetic_bars(jumps=[(k, 0.08) for k in ks])
        r = M.reaction("EX", stk[:ks[-1] + 3], spy[:ks[-1] + 3], days[ks[-1]])
        self.assertGreater(r["abnormal"], 0.05)
        self.assertGreater(r["z"], 2)
        st = M.event_study("EX", stk, spy, [days[k] for k in ks], exclude=days[ks[-1]])
        self.assertEqual(st["n"], 9)                           # the analysed event is never in its own sample
        self.assertGreater(st["stats"][1]["median"], 0.05)
        ov = M.event_study("EX", stk, spy, [days[300], days[305]])
        self.assertEqual(ov["n"], 1)                           # overlapping windows are skipped
        self.assertIn("overlaps", " ".join(ov["skipped"].values()))

    def test_scenarios_and_refusals(self):
        days, spy, stk = synthetic_bars()
        self.assertFalse(M.scenarios("EX", [], None, None)["estimable"])          # no prices: PRICE RANGE NOT ESTIMABLE
        sc = M.scenarios("EX", stk, {"n": 3}, None)
        self.assertIsNone(sc["event_conditional"])
        self.assertIn("NOT ESTIMABLE", sc["event_conditional_basis"])
        w = sc["vol_bands"]["one week"]
        self.assertLess(w["low"], sc["current"]["price"])
        self.assertAlmostEqual(math.log(w["high"] / sc["current"]["price"]), w["sigma_pct"], places=9)
        ks = list(range(300, 880, 60))
        days, spy, stk = synthetic_bars(jumps=[(k, -0.05) for k in ks])
        st = M.event_study("EX", stk, spy, [days[k] for k in ks])
        r = M.reaction("EX", stk, spy, days[ks[-1]])
        sc = M.scenarios("EX", stk, st, r)
        ec = sc["event_conditional"]["next session"]
        self.assertLess(ec["bear"], ec["base"]); self.assertLess(ec["base"], ec["bull"])
        # news after the last close: no reaction yet, scenarios anchored on the last close before the reacting session
        pre = M.pre_event(stk, days[ks[-1]])
        self.assertEqual(pre[0], days[ks[-1] - 1])
        sc2 = M.scenarios("EX", stk[:ks[-1]], st, None, pre)
        self.assertAlmostEqual(sc2["event_conditional"]["next session"]["base"], pre[1] * (1 + st["stats"][1]["median"]))
        self.assertIn("before the first session that can react", sc2["event_conditional_basis"])


@unittest.skipIf(np is None, "needs numpy")
class Memory(unittest.TestCase):
    def test_original_kept_and_outcomes_appended(self):
        with tempfile.TemporaryDirectory() as td:
            MEM.FILE = Path(td) / "assessments.jsonl"
            L = MEM.log()
            days, spy, stk = synthetic_bars(n=400)
            sc = M.scenarios("EX", stk[:380], None, None)
            ev = {"id": "EV-TEST", "category": "earnings", "materiality": "MEDIUM", "direction_hint": "positive"}
            self.assertTrue(MEM.record(L, ev, sc, "BULLISH SCENARIO", "2025-01-01T00:00:00+00:00"))
            self.assertFalse(MEM.record(L, ev, sc, "BEARISH SCENARIO", "2025-01-02T00:00:00+00:00"))   # never replaced
            new = MEM.evaluate(L, {"EX": stk})
            self.assertEqual(len(new), 3)                     # next session, one week, one month
            self.assertEqual(len(MEM.evaluate(L, {"EX": stk})), 0)
            a = next(r for r in L.load() if r["kind"] == "assessment")
            self.assertEqual(a["data"]["classification"], "BULLISH SCENARIO")
            self.assertTrue(L.verify()[0])
            s = MEM.summary(L)
            self.assertEqual(s["company / one week"]["n"], 1)

    def test_retyped_event_amends_never_edits(self):
        with tempfile.TemporaryDirectory() as td:
            L = MEM.Log(Path(td) / "a.jsonl")
            L.append("assessment", "AS-EV1-X", {"event_id": "EV1", "category": "merger or acquisition", "materiality": "HIGH"}, "t")
            ev = {"EV1": {"category": "analyst action", "materiality": "LOW"}}
            self.assertEqual(A.amend_assessments(L, ev, ["EV1"], "t"), 1)
            self.assertEqual(A.amend_assessments(L, ev, ["EV1"], "t"), 0)          # once per rules version
            a = L.load()[0]
            self.assertEqual(a["data"]["materiality"], "HIGH")                    # the original is untouched
            self.assertEqual(L.by_ref("AS-EV1-X")[-1]["data"]["changes"]["event_materiality_now"], "LOW")   # a new record says what changed
            self.assertTrue(L.verify()[0])


@unittest.skipIf(np is None, "needs numpy")
class Routing(unittest.TestCase):
    """Alerts, portfolio routing, regime and the graph categories of the notes."""
    def ev(self, **kw):
        e = {"id": "EV-X", "category": "rate decision", "materiality": "HIGH", "headline": "Fed holds rates steady",
             "first_published": "2026-12-09T19:00:00+00:00", "entities": [], "direction_hint": None,
             "articles": [{"source": "fed", "items": None, "url": "https://www.federalreserve.gov/x"}], "analysis": {}}
        e.update(kw)
        return e

    def test_alert_rules_thresholds_dedupe_and_cap(self):
        from bot.news import alerts as AL
        now = datetime(2026, 12, 9, 21, 23, tzinfo=UTC)
        ev = {"A": self.ev(id="A"), "B": self.ev(id="B", materiality="MEDIUM"),                       # below the rule's HIGH
              "C": self.ev(id="C", category="analyst action", materiality="LOW"),
              "D": self.ev(id="D", first_published="2026-12-01T10:00:00+00:00"),                      # too old
              "E": self.ev(id="E", category="results", entities=[{"kind": "company", "ticker": "NVDA"}],
                           analysis={"reaction": {"z": 1.2}}),                                       # no large reaction
              "F": self.ev(id="F", category="results", analysis={"reaction": {"z": -3.1}})}
        got = AL.evaluate(ev, now, AL.DEFAULTS, {"sent": {}})
        self.assertEqual([x["event_id"] for x in got], ["A", "F"])
        self.assertEqual(AL.evaluate(ev, now, AL.DEFAULTS, {"sent": {"A": {}, "F": {}}}), [])          # each event once
        many = {str(i): self.ev(id=str(i)) for i in range(6)}
        self.assertEqual(len(AL.evaluate(many, now, AL.DEFAULTS, {"sent": {}})), 3)                     # at most 3 a run
        self.assertEqual(AL.evaluate(ev, now, dict(AL.DEFAULTS, enabled=False), {"sent": {}}), [])      # the owner's switch
        sec = self.ev(id="S", category="restructuring", materiality="MEDIUM",
                      articles=[{"source": "sec", "items": ["1.03", "9.01"], "url": "https://www.sec.gov/x"}])
        self.assertEqual(AL.evaluate({"S": sec}, now, AL.DEFAULTS, {"sent": {}})[0]["rules"], ["filing"])

    def test_alert_issue_is_written_for_the_workflow(self):
        from bot.news import alerts as AL
        import os
        with tempfile.TemporaryDirectory() as td:
            old = (AL.SENT_FILE, AL.RULES_FILE, os.environ.get("RUNNER_TEMP"))
            AL.SENT_FILE, AL.RULES_FILE = Path(td) / "alerts.json", Path(td) / "rules.json"
            os.environ["RUNNER_TEMP"] = td
            try:
                now = datetime(2026, 12, 9, 21, 23, tzinfo=UTC)
                self.assertIsNone(AL.deliver([], now))
                p = AL.deliver(AL.evaluate({"A": self.ev(id="A")}, now, AL.DEFAULTS, {"sent": {}}), now)
                self.assertIn("Fed holds rates steady", p.read_text())
                self.assertIn("Research only", p.read_text())
                self.assertIn("A", json.loads(AL.SENT_FILE.read_text())["sent"])
            finally:
                AL.SENT_FILE, AL.RULES_FILE = old[0], old[1]
                if old[2] is None:
                    os.environ.pop("RUNNER_TEMP", None)
                else:
                    os.environ["RUNNER_TEMP"] = old[2]

    def test_portfolio_routing_carries_fb42_scenarios(self):
        c = A.Context(api=None, tickers=TICKERS, now=datetime(2026, 12, 9, 21, 0, tzinfo=UTC), offline=True)
        c.holdings = {"IEF": {"bot": "long-term", "market_value": 1000.0}, "_as_of": {"long-term": "2026-12-04"}}
        with tempfile.TemporaryDirectory() as td:
            old = ST.ROOT
            ST.ROOT = Path(td)
            (Path(td) / "state").mkdir()
            (Path(td) / "state" / "risk42.json").write_text(json.dumps({"as_of": "2026-12-04T16:06 UTC", "scenarios": [
                {"name": "D1. Interest-rate shock", "loss": -0.046, "loss_$": -4272.9}, {"name": "B. Technology-led crash", "loss": -0.06}]}))
            try:
                out = A._risk({"id": "EV-X", "category": "rate decision", "materiality": "HIGH"}, ["IEF", "SPY"], c)
            finally:
                ST.ROOT = old
        self.assertEqual([r["instrument"] for r in out], ["IEF"])                 # only what the bots hold, never invented
        self.assertEqual([x["name"] for x in out[0]["fb42_scenarios"]], ["D1. Interest-rate shock"])
        self.assertEqual(A._risk({"id": "EV-Y", "category": "rate decision", "materiality": "HIGH"}, ["SPY"], c), [])

    def test_regime_uses_only_earlier_sessions(self):
        days, spy, _ = synthetic_bars(n=400)
        r = M.regime(spy, days[350])
        self.assertEqual(r["as_of"], days[349])                                  # no look-ahead
        self.assertTrue(0 <= r["vol20_percentile_1y"] <= 1)
        self.assertIsNone(M.regime(spy[:100], days[99]))                          # too little history: no label

    def test_note_categories_exist_in_the_vault_kit(self):
        cats = {p.stem for p in (Path(__file__).resolve().parents[1] / "vault-kit" / "Categories").glob("*.md")}
        import re
        src = (Path(__file__).resolve().parents[1] / "bot" / "news" / "notes.py").read_text()
        used = set(re.findall(r"\[\[([^\]]+)\]\]", " ".join(re.findall(r"cats=\(([^)]*)\)", src)) + " [[Research]]"))
        self.assertTrue(used and used <= cats, used - cats)


@unittest.skipIf(np is None, "needs numpy")
class Notes(unittest.TestCase):
    def test_offline_end_to_end_with_labelled_fixtures(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            N.BASE = root / "Company" / "Market Intelligence"
            N.EVENTS_DIR, N.COMP_DIR, N.BRIEF_DIR = N.BASE / "Events", N.BASE / "Companies", N.BASE / "Briefings"
            N.DASH = root / "Company" / "00 - Daily Market Intelligence.md"
            N.CATALYSTS_NOTE, N.EVAL_NOTE = N.BASE / "Upcoming Catalysts.md", N.BASE / "Forecast Evaluation.md"
            N.ROOT = root
            ctx = A.Context(api=None, tickers=TICKERS, now=datetime(2025, 11, 20, 23, 0, tzinfo=UTC), offline=True)
            ctx.holdings = {"_as_of": {}}
            ks = list(range(300, 880, 60))
            days, spy, stk = synthetic_bars(jumps=[(k, 0.06) for k in ks])
            ctx.bars = {"SPY": spy, "NVDA": stk, "XLK": spy}
            ctx.subs = {1045810: {"sic": "3674", "sicDescription": "Semiconductors & Related Devices",
                                  "filings": {"recent": {"form": ["8-K"] * len(ks), "items": ["2.02"] * len(ks),
                                                         "acceptanceDateTime": [days[k] + "T12:00:00.000Z" for k in ks]}}}}
            when = days[ks[-1]] + "T14:00:00+00:00"
            ev = {}
            A.ingest([news(40, "Example Semiconductor Q3 earnings beat estimates; raises guidance", ["NVDA"], when)], ctx, ev)
            e = next(iter(ev.values()))
            with tempfile.TemporaryDirectory() as td2:
                MEM.FILE = Path(td2) / "a.jsonl"
                A.analyse(e, ctx, MEM.log())
            self.assertIn(e["materiality"], ("HIGH", "MEDIUM"))
            self.assertEqual(e["analysis"]["event_study"]["n"], 9)
            self.assertEqual(e["analysis"]["companies"][0]["sector"], "Information Technology")
            N.event_note(e)
            N.company_notes(ev)
            status = {"last_refresh": "2025-11-20T23:00:00+00:00", "providers": {"alpaca_news": {"ok": False, "error": "offline test"}}}
            N.briefing(ev, status, {}, days[ks[-1]])
            N.dashboard(ev, status, {}, [], days[ks[-1]])
            note = (N.EVENTS_DIR / f"{e['id']}.md").read_text()
            for part in ("# MARKET INTELLIGENCE REPORT", "## PRICE MOVEMENT SCENARIOS", "Current verified price", "NOT QUALIFIED",
                         "## WHAT WOULD CHANGE THE CONCLUSION?", "## SOURCES AND CALCULATIONS"):
                self.assertIn(part, note)
            dash = N.DASH.read_text()
            self.assertIn("Not every source answered", dash)    # a failed provider is never hidden
            names = {p.stem for p in root.rglob("*.md")}
            import re
            for p in root.rglob("*.md"):
                body = p.read_text().split("---", 2)[-1]          # frontmatter categories are the vault's category notes
                for target in re.findall(r"\[\[([^\]|#]+)", body):
                    self.assertIn(target, names, f"{p.name} links to a missing note: {target}")


@unittest.skipIf(np is None, "needs numpy (bot.news.notes imports the analysis module)")
class CompanyNotesKeepLinked(unittest.TestCase):
    def test_company_note_linked_by_a_pruned_events_note_is_kept(self):
        # A LOW event leaves events.json after store.KEEP_LOW_DAYS but its note stays; the company note it links must
        # stay too, or the vault gets [[links]] to nothing (Checks red, 18-19 Dec 2026). An unlinked one still goes.
        saved = (N.EVENTS_DIR, N.COMP_DIR)
        try:
            with tempfile.TemporaryDirectory() as td:
                N.EVENTS_DIR, N.COMP_DIR = Path(td) / "Events", Path(td) / "Companies"
                N.EVENTS_DIR.mkdir()
                N.COMP_DIR.mkdir()
                (N.EVENTS_DIR / "EV-20261204-OLD-results-abc123.md").write_text(
                    "- [[Old Co (OLD)|Old Co (OLD)]]: CIK 1\nRelated: [[Old Co (OLD)]]\n", encoding="utf-8")
                (N.COMP_DIR / "Old Co (OLD).md").write_text("# Old Co (OLD)\n", encoding="utf-8")
                (N.COMP_DIR / "Stale Co (STL).md").write_text("# Stale Co (STL)\n", encoding="utf-8")
                self.assertEqual(N.company_notes({}), 0)
                self.assertTrue((N.COMP_DIR / "Old Co (OLD).md").exists())
                self.assertFalse((N.COMP_DIR / "Stale Co (STL).md").exists())
        finally:
            N.EVENTS_DIR, N.COMP_DIR = saved


if __name__ == "__main__":
    unittest.main()
