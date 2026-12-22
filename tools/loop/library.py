"""The strategy library: strategies from published finance research, with citations and the owner's-project summaries.

Copyright: only citations, our own plain-English summaries and our own statement of the rules are stored here; no
text, table or figure of any paper or book is copied. Read the sources at the links.

Every entry:
  id            library id (cited by the strategy module's LIBRARY_ID)
  source        authors, year, title, where published, section, pages, link (doi:... or ssrn:..., resolved by
                doi.org and the SSRN abstract page); `page_note` says what was checked
  hypothesis    why it should work, in plain English (our summary)
  rules         the rules as we code them (the module's RULES is the exact, parameterised version)
  universe      what it trades in our accounts
  data          what it needs, and whether the repository has it
  reported      what the source itself reports (headline claim), with `checked` saying whether we verified the wording
  fit           does it fit our accounts and data (US ETFs and large caps, daily or intraday Alpaca bars, free data)
  status        implemented (module) | already tested (ledger id) | blocked (why) | out of scope (why)
  priority      lower runs first

On "151 Trading Strategies": the authors' preprint is on SSRN (abstract 3247865) and arXiv (1912.04492, a Spanish
translation). The 2018 Palgrave/Springer edition is marked RETRACTED by the publisher "due to copyright issues regarding
the images" (checked 12 Dec 2026 on the publisher's site); we cite section numbers of the preprint and the original
papers those sections point to, and we do not rely on the book's figures. Page numbers are given only where checked.
"""
from __future__ import annotations

from typing import Dict, List

KS = {"authors": "Z. Kakushadze, J. A. Serur", "year": 2018, "title": "151 Trading Strategies",
      "where": "SSRN preprint 3247865 (Palgrave edition retracted by the publisher over image copyright)",
      "url": "ssrn:3247865"}
NOT_CHECKED = "abstract-level claim written from our reading; wording and figures not yet checked against the paper"


def _ks(section: str, title: str) -> dict:
    return dict(KS, section=f"{section} {title}", pages=None, page_note="section number from the preprint's contents; page not checked")


def _paper(authors, year, title, where, pages, url, section="whole paper") -> dict:
    return {"authors": authors, "year": year, "title": title, "where": where, "section": section, "pages": pages,
            "page_note": "journal pages of the published article", "url": url}


CATALOG: List[dict] = [
    {"id": "MOP2012-TSMOM", "name": "Time-series momentum across asset classes",
     "source": _paper("T. J. Moskowitz, Y. H. Ooi, L. H. Pedersen", 2012, "Time series momentum",
                      "Journal of Financial Economics 104(2)", "228-250", "doi:10.1016/j.jfineco.2011.11.003"),
     "also": [_ks("4.6", "Multi-asset trend following"), _ks("10.4", "Trend following (futures)")],
     "hypothesis": "An asset's own past-year return predicts its next month's return: trends persist for months because "
                   "investors under-react to news and then over-react, so holding what has risen over the past year and "
                   "avoiding what has fallen earns a premium across stocks, bonds, commodities and currencies.",
     "rules": "Monthly: each asset whose 12-month return beats cash is held, sized to equal volatility; others in cash.",
     "universe": "SPY, EFA, IEF, TLT, GLD, DBC, VNQ (long or cash)", "data": "daily adjusted closes (in data/history.csv)",
     "reported": {"claim": "Significant time-series momentum in each of 58 futures and forward contracts; a diversified "
                           "portfolio earns substantial abnormal returns with little exposure to standard factors and does "
                           "best in extreme markets.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes: liquid ETFs, monthly, daily bars", "status": "implemented", "module": "tsmom", "priority": 1,
     "overlap": ["H-008 CORE (absolute and relative momentum, alive)", "H-060 Faber timing (dead)"]},
    {"id": "MM2017-VOLMAN", "name": "Volatility-managed stock market exposure",
     "source": _paper("A. Moreira, T. Muir", 2017, "Volatility-managed portfolios", "Journal of Finance 72(4)", "1611-1644",
                      "doi:10.1111/jofi.12513"),
     "hypothesis": "Volatility clusters but expected returns do not rise as much as risk when volatility jumps, so holding "
                   "less stock after a volatile month and more after a calm one improves return per unit of risk.",
     "rules": "Monthly: hold SPY at target volatility / last month's realised volatility, at most 100%; rest in cash.",
     "universe": "SPY", "data": "daily adjusted closes (in data/history.csv)",
     "reported": {"claim": "Portfolios that take less risk when volatility is high produce large alphas, higher Sharpe "
                           "ratios and large utility gains for mean-variance investors, across many factors.",
                  "checked": False, "basis": NOT_CHECKED},
     "fit": "yes", "status": "implemented", "module": "volmanaged", "priority": 2, "overlap": []},
    {"id": "BLL1992-VMA", "name": "Variable-length moving-average rule",
     "source": _paper("W. Brock, J. Lakonishok, B. LeBaron", 1992, "Simple technical trading rules and the stochastic "
                      "properties of stock returns", "Journal of Finance 47(5)", "1731-1764", "doi:10.1111/j.1540-6261.1992.tb04681.x"),
     "also": [_ks("3.12", "Two moving averages")],
     "hypothesis": "Prices trend for long enough that being invested while the short average is above the long one and "
                   "out while it is below avoids part of the deep falls at a small cost in missed gains.",
     "rules": "Daily: hold SPY while its 1-day (price) average is more than 1% above the 200-day average; cash below.",
     "universe": "SPY", "data": "daily adjusted closes (in data/history.csv)",
     "reported": {"claim": "On the Dow Jones index 1897-1986, returns on buy days were higher and less volatile than on "
                           "sell days; the authors note the gains might not survive transaction costs.",
                  "checked": False, "basis": NOT_CHECKED},
     "fit": "yes", "status": "implemented", "module": "bll_ma", "priority": 3,
     "overlap": ["H-010 crash brake below the 100/150/200-day average as a CORE overlay (dead)", "H-027 MACD (dead)"]},
    {"id": "KS2018-3.15-CHANNEL", "name": "Channel (Donchian) breakout",
     "source": _ks("3.15", "Channel"),
     "hypothesis": "A close above the highest close of recent months starts a trend often enough that riding breakouts "
                   "and leaving on a break of the recent low pays for the false starts.",
     "rules": "Daily: buy an ETF on a close above its 100-day high, sell on a close below its 50-day low; equal risk.",
     "universe": "SPY, EFA, IEF, TLT, GLD, DBC, VNQ", "data": "daily adjusted closes (in data/history.csv)",
     "reported": {"claim": "The section describes the rule; it reports no back-test of its own.", "checked": False,
                  "basis": NOT_CHECKED},
     "fit": "yes", "status": "implemented", "module": "donchian", "priority": 4, "overlap": ["H-052 Parabolic SAR (dead)"]},
    {"id": "BJ2002-HALLOWEEN", "name": "Halloween indicator (sell in May)",
     "source": _paper("S. Bouman, B. Jacobsen", 2002, "The Halloween indicator, 'Sell in May and go away': another puzzle",
                      "American Economic Review 92(5)", "1618-1635", "doi:10.1257/000282802762024683"),
     "hypothesis": "Stock returns from November to April have been much higher than from May to October in most markets, "
                   "possibly linked to summer holidays; holding stocks only in the winter half keeps most of the return "
                   "with half the time at risk.",
     "rules": "Hold SPY from the end of October to the end of April; cash from the end of April to the end of October.",
     "universe": "SPY", "data": "daily adjusted closes (in data/history.csv)",
     "reported": {"claim": "Returns are significantly lower from May to October than November to April in 36 of 37 "
                           "markets, strongest in Europe, and long-lived in the UK.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes", "status": "implemented", "module": "halloween", "priority": 5,
     "overlap": ["H-024 turn of the month (testing)", "H-037 pre-holiday (dead)", "H-055 January Barometer (dead)"]},
    {"id": "AFP2012-RP", "name": "Risk parity (unlevered)",
     "source": _paper("C. S. Asness, A. Frazzini, L. H. Pedersen", 2012, "Leverage aversion and risk parity",
                      "Financial Analysts Journal 68(1)", "47-59", "doi:10.2469/faj.v68.n1.1"),
     "hypothesis": "Investors who cannot borrow overweight risky assets, so safer assets earn more per unit of risk; a "
                   "portfolio that gives each asset class the same risk earns a better Sharpe ratio than a stock-heavy one.",
     "rules": "Monthly: weight each asset class by the inverse of its recent volatility, adding up to 100%.",
     "universe": "SPY, EFA, IEF, TLT, GLD, DBC, VNQ", "data": "daily adjusted closes (in data/history.csv)",
     "reported": {"claim": "Risk parity portfolios had higher Sharpe ratios than the market and 60/40 portfolios, which "
                           "the authors explain by leverage aversion.", "checked": False, "basis": NOT_CHECKED},
     "fit": "partly: the paper levers the portfolio; our accounts do not borrow", "status": "implemented",
     "module": "risk_parity", "priority": 6, "overlap": ["H-030 Rip Van Winkle fixed mixes (dead)"]},
    # --- already in the ledger: the memory stops these from being re-tested
    {"id": "F2007-GTAA", "name": "Tactical asset allocation with a 10-month average",
     "source": _paper("M. T. Faber", 2007, "A quantitative approach to tactical asset allocation",
                      "Journal of Wealth Management 9(4)", "69-79", "doi:10.3905/jwm.2007.674809"),
     "hypothesis": "Holding each asset class only while it is above its 10-month average avoids most of the deep bear markets.",
     "rules": "Monthly: equal-weight five asset classes, each only while its close is above its 10-month average.",
     "universe": "SPY, EFA, IEF, VNQ, DBC", "data": "in data/history.csv",
     "reported": {"claim": "Equity-like returns with bond-like volatility and drawdowns over 1973-2005.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes", "status": "already tested: H-060 dead", "ledger": "H-060", "priority": 90, "overlap": ["H-060"]},
    {"id": "A2012-GEM", "name": "Dual momentum (global equities momentum)",
     "source": {"authors": "G. Antonacci", "year": 2012, "title": "Risk premia harvesting through dual momentum",
                "where": "SSRN working paper 2042750", "section": "whole paper", "pages": None, "page_note": "page not checked",
                "url": "ssrn:2042750"},
     "also": [_ks("4.1.2", "Dual-momentum sector rotation")],
     "hypothesis": "Relative momentum (which market) plus absolute momentum (is it beating cash) keeps the trend's gains and dodges bear markets.",
     "rules": "Monthly: the better of US and foreign stocks by 12-month return while it beats T-bills, else bonds.",
     "universe": "SPY, EFA, IEF", "data": "in data/history.csv",
     "reported": {"claim": "Higher return and lower drawdown than either market alone.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes", "status": "already tested: H-059 dead", "ledger": "H-059", "priority": 91, "overlap": ["H-059"]},
    {"id": "KS2018-4.1-SECTOR", "name": "Sector momentum rotation",
     "source": _ks("4.1", "Sector momentum rotation"),
     "also": [_paper("T. J. Moskowitz, M. Grinblatt", 1999, "Do industries explain momentum?", "Journal of Finance 54(4)",
                     "1249-1290", "doi:10.1111/0022-1082.00146")],
     "hypothesis": "Industries that led over the past months keep leading for a while.",
     "rules": "Monthly: hold the top sector funds by 6-12 month return.", "universe": "sector ETFs",
     "data": "sector ETFs are not in data/history.csv (sector mutual funds are, in data/universe.csv)",
     "reported": {"claim": "Industry momentum explains much of individual-stock momentum.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes", "status": "already tested: H-048, H-049 dead", "ledger": "H-049", "priority": 92, "overlap": ["H-048", "H-049"]},
    {"id": "KS2018-4.1.1-SECTOR-MA", "name": "Sector momentum rotation with a moving-average filter",
     "source": _ks("4.1.1", "Sector momentum rotation with MA filter"),
     "hypothesis": "As 4.1, but only while the broad market is above its long average.",
     "rules": "As 4.1, in cash while SPY is below its long average.", "universe": "sector ETFs",
     "data": "sector ETF prices: to be fetched by the GitHub data job (not in the repository)",
     "reported": {"claim": "Describes the rule; no back-test of its own.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes once the data exists", "status": "blocked: sector ETF prices not in the repository", "priority": 20,
     "overlap": ["H-049 (dead)", "H-051 market trend filter (dead)"]},
    {"id": "CA2009-RSI2", "name": "Short-term RSI(2) pullbacks",
     "source": {"authors": "L. Connors, C. Alvarez", "year": 2009, "title": "Short Term Trading Strategies That Work",
                "where": "TradingMarkets (book)", "section": "RSI(2) chapter", "pages": None, "page_note": "page not checked",
                "url": None},
     "hypothesis": "Very oversold days in an uptrend bounce back within days.", "rules": "Buy SPY when RSI(2) < 10 above the 200-day average; sell above the 5-day average.",
     "universe": "SPY", "data": "in data/history.csv",
     "reported": {"claim": "Positive average returns on oversold buys in uptrends.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes", "status": "already tested: H-029 dead", "ledger": "H-029", "priority": 93, "overlap": ["H-029"]},
    {"id": "LS1988-TOM", "name": "Turn of the month",
     "source": _paper("J. Lakonishok, S. Smidt", 1988, "Are seasonal anomalies real? A ninety-year perspective",
                      "Review of Financial Studies 1(4)", "403-425", "doi:10.1093/rfs/1.4.403"),
     "hypothesis": "Returns cluster around the turn of the month (pay-day flows).", "rules": "Hold SPY from the last trading day to the third of the next month.",
     "universe": "SPY", "data": "in data/history.csv",
     "reported": {"claim": "Turn-of-the-month, pre-holiday and end-of-December returns are persistently high.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes", "status": "already tested: H-024 (testing; forward shadow)", "ledger": "H-024", "priority": 94, "overlap": ["H-024", "H-037"]},
    # --- need data we do not have, or instruments our accounts cannot hold
    {"id": "KS2018-4.4-IBS", "name": "ETF mean reversion on the internal bar strength",
     "source": _ks("4.4", "Mean-reversion (ETFs)"),
     "hypothesis": "An ETF that closes near the day's low tends to rise the next day.",
     "rules": "Buy when (close - low) / (high - low) is low, sell when it is high.", "universe": "liquid ETFs",
     "data": "needs daily HIGH and LOW: data/history.csv has closes only; Alpaca daily bars have them (GitHub data job)",
     "reported": {"claim": "Describes the rule; no back-test of its own.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes once the data exists", "status": "blocked: needs daily high and low", "priority": 21, "overlap": ["H-029 RSI-2 (dead)"]},
    {"id": "KS2018-3.14-PIVOT", "name": "Support and resistance (pivot points)",
     "source": _ks("3.14", "Support and resistance"),
     "hypothesis": "Yesterday's high, low and close set levels where today's price tends to turn.",
     "rules": "Pivot = (high + low + close) / 3; trade the levels derived from it.", "universe": "SPY",
     "data": "needs daily HIGH and LOW (not in the repository)",
     "reported": {"claim": "Describes the rule; no back-test of its own.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes once the data exists", "status": "blocked: needs daily high and low", "priority": 22, "overlap": []},
    {"id": "KS2018-3.13-3MA", "name": "Three moving averages",
     "source": _ks("3.13", "Three moving averages"),
     "hypothesis": "Requiring three averages to line up filters out false trend changes.",
     "rules": "Long while the short, medium and long averages are in rising order.", "universe": "SPY",
     "data": "in data/history.csv", "reported": {"claim": "Describes the rule; no back-test of its own.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes", "status": "queued: a later cycle (close relative of BLL1992-VMA, counted in the same family)", "priority": 10,
     "overlap": ["BLL1992-VMA"]},
    {"id": "AHXZ2006-LOWVOL", "name": "Low-volatility anomaly",
     "source": _paper("A. Ang, R. J. Hodrick, Y. Xing, X. Zhang", 2006, "The cross-section of volatility and expected returns",
                      "Journal of Finance 61(1)", "259-299", "doi:10.1111/j.1540-6261.2006.00836.x"),
     "also": [_ks("3.4", "Low-volatility anomaly")],
     "hypothesis": "The most volatile stocks earn less than the least volatile ones.",
     "rules": "Hold the least volatile fifth of large US stocks, monthly.", "universe": "large US stocks",
     "data": "stock universe and prices", "reported": {"claim": "Stocks with high idiosyncratic volatility have very low average returns.", "checked": False, "basis": NOT_CHECKED},
     "fit": "yes", "status": "already tested: H-042 dead", "ledger": "H-042", "priority": 95, "overlap": ["H-042"]},
    {"id": "KS2018-7.2-VIXBASIS", "name": "VIX futures basis",
     "source": _ks("7.2", "VIX futures basis trading"),
     "hypothesis": "VIX futures in contango drift down to spot.", "rules": "Short VIX futures in contango, long in backwardation.",
     "universe": "VIX futures", "data": "VIX futures curve (not free)",
     "reported": {"claim": "Describes the rule.", "checked": False, "basis": NOT_CHECKED},
     "fit": "no: futures and short volatility are outside the paper accounts' scope", "status": "out of scope: futures", "priority": 99, "overlap": []},
    {"id": "KS2018-2-OPTIONS", "name": "Option strategies (chapter 2: spreads, straddles, condors...)",
     "source": _ks("2", "Options"), "hypothesis": "Various payoff shapes.", "rules": "See the chapter.",
     "universe": "options", "data": "option chains (not free historically)",
     "reported": {"claim": "Describes payoffs; no back-tests.", "checked": False, "basis": NOT_CHECKED},
     "fit": "no: the paper accounts trade ETFs and stocks only", "status": "out of scope: options", "priority": 99, "overlap": []},
    # --- the owner's request of 22 Dec 2026: use Polaris's strategies in the long-term bot
    {"id": "ERICKSON2017-ROTATION", "name": "Polaris Greystone manager's four-fund rotation",
     "source": {"authors": "M. Erickson (Polaris Greystone Financial Group)", "year": 2017,
                "title": "Building A Better Tactical Portfolio", "where": "Seeking Alpha article 4079932 (practitioner article)",
                "section": "model rules", "pages": None, "page_note": "rules read 22 Dec 2026", "url": "seekingalpha:4079932"},
     "family": "momentum", "grade": "C", "grade_why": "practitioner article, one back-test sample; the author calls it an illustration, not a recommended strategy",
     "hypothesis": "Of stocks at home, stocks abroad, long Treasuries and short Treasuries, dropping last quarter's weakest avoids the worst of each bear market while always keeping bonds.",
     "rules": "Monthly: hold the best 3 of the 4 funds by 3-month return, a third each; trade only when the list changes.",
     "universe": "SPY (for IWV), EFA, TLT, SHY", "data": "daily adjusted closes (in the repository)",
     "reported": {"claim": "8.83% a year against 8.45% for MSCI World, worst fall -15.96% against -54.03%.", "checked": True,
                  "basis": "figures read on the article's page 22 Dec 2026; the author's own back-test", "sample": "Jan 2003 to May 2017", "out_of_sample": "no"},
     "fit": "yes: four liquid ETFs, monthly", "status": "implemented", "module": "polaris_rotation", "priority": 51,
     "overlap": ["H-008 CORE (same idea, seven assets and a cash hurdle)", "QF-POLARIS-1 (the firm's stock side, failed 9 Dec 2026)"],
     "found_via": "owner's request, 22 Dec 2026"},
    {"id": "POLARIS-13F-TACTICAL", "name": "Polaris-style tactical stock and bond mix",
     "source": {"authors": "Polaris Wealth Advisory Group (SEC filer 1582968)", "year": 2023, "title": "42 quarterly 13F reports, June 2013 to September 2023",
                "where": "SEC EDGAR; our reconstruction of the pattern", "section": "holdings by type of fund", "pages": None,
                "page_note": "filings read 22 Dec 2026; no written rule exists in public sources", "url": "sec-cik:1582968"},
     "family": "trend", "grade": "D", "grade_why": "our reconstruction from holdings, not a published rule; no reported record",
     "hypothesis": "Keeping most money in stocks but cutting them, and swapping risky credit for Treasuries, while the market is below its long average loses less in long bear markets.",
     "rules": "Monthly: 80% stocks and 20% credit while SPY is above its long average, else about half stocks and half Treasuries; stocks tilt to the stronger of growth and value.",
     "universe": "IWF, IWD, LQD, HYG, IEF", "data": "daily adjusted closes (in the repository)",
     "reported": {"claim": "None: the firm published no back-test.", "checked": True, "basis": "no public record found 22 Dec 2026", "sample": "none", "out_of_sample": "no"},
     "fit": "yes: five liquid ETFs, monthly", "status": "implemented", "module": "polaris_tactical", "priority": 52,
     "overlap": ["H-059 dual momentum (dead)", "H-060 Faber timing across five assets (dead)", "H-076 sector momentum with a market filter (dead)", "QF-POLARIS-1 (failed 9 Dec 2026)"],
     "found_via": "owner's request, 22 Dec 2026"},
]


def full() -> List[dict]:
    """The whole catalogue: these entries plus the strategy hunt's (tools/loop/catalogue.py), in one schema."""
    from . import catalogue
    return catalogue.everything(CATALOG)


def by_id() -> Dict[str, dict]:
    return {e["id"]: e for e in full()}


def implemented() -> List[dict]:
    return sorted([e for e in full() if e["status"] == "implemented"], key=lambda e: e.get("priority", 50))


def summary() -> dict:
    out: Dict[str, int] = {}
    for e in full():
        k = e["status"].split(":")[0]
        out[k] = out.get(k, 0) + 1
    return {"entries": len(full()), "by_status": out}
