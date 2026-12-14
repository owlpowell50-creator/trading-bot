"""The strategy hunt's catalogue (owner request 12 Dec 2026, "Strategy hunt: search everywhere, keep only what's real").

One entry per strategy, in the fields the owner listed. It extends the library (tools/loop/library.py): the
library's 18 first entries get the same fields through `normalise`, so `everything()` is one catalogue.

Copyright and access: citations (doi:/ssrn:/arxiv: identifiers or a plain description), our own summaries and our own
statement of the rules only. Free and legal access only; nothing was read behind a paywall. Forum and social-media
ideas are grade D and are ideas to test, never evidence.

`reported.checked` is True only where the claim was read today in the source's own abstract or a summary that quotes
its numbers (the `basis` says which); everything else is our reading from memory of the literature, marked unchecked.

Evidence grades (the owner's definitions):
  A  replicated in independent studies, works out of sample and after costs, has an economic rationale
  B  one solid study, plausible rationale, not yet replicated
  C  weak, small-sample, or practitioner-only claims
  D  social-media or marketing claims, untested
Grading inputs: Hou, Xue & Zhang (2020, RFS 33(5) 2019-2133): 64% of 447 anomalies insignificant with NYSE breakpoints
and value weights, 85% at t>3, liquidity 93% insignificant. Jensen, Kelly & Pedersen (2023, JF 78(5) 2465-2518): 153
factors in 13 themes, about 85% replicate; 10 of 13 themes above 75%, the exceptions are seasonality, leverage and
size. McLean & Pontiff (2016, JF 71(1) 5-32): 97 predictors earn about 26% less out of sample and 58% less after
publication. A grade is about the published evidence, not about our accounts: an A anomaly can still fail here.
"""
from __future__ import annotations

from typing import Dict, List

FAMILIES = ("momentum", "mean reversion", "trend", "carry", "value", "volatility", "event-driven", "calendar",
            "intraday", "other")
GRADES = ("A", "B", "C", "D")
FIELDS = ("id", "name", "family", "grade", "grade_why", "source", "also", "hypothesis", "counterparty", "rules",
          "universe", "holding", "rebalance", "sizing", "data", "data_free", "reported", "risks", "account",
          "limits_fit", "turnover", "status", "module", "overlap", "found_via")
TODAY = "2026-12-12"
UNCHECKED = "our reading of the literature; wording and numbers not checked against the source today"

COMMON_RISKS = {
    "decay": "published anomalies weaken after publication (McLean & Pontiff 2016: about -58% post-publication)",
    "crowding": "crowded by other funds; sharp unwinds when they all leave",
    "capacity": "small capacity; fine for our paper accounts' size",
    "regime": "regime dependent: long dry spells",
    "costs": "high turnover: costs and slippage eat a large share",
    "crash": "momentum crashes after bear-market rebounds (Daniel & Moskowitz 2016)",
    "long_short": "the published premium is long-short; the long-only ETF version keeps only part of it",
    "data_mining": "found by searching many rules; likely overfit (Harvey, Liu & Zhu 2016)",
}


def _p(authors, year, title, where, ident=None, pages=None):
    return {"authors": authors, "year": year, "title": title, "where": where, "pages": pages, "url": ident}


def C(id, name, family, grade, grade_why, source, hypothesis, counterparty, rules, universe, holding, rebalance, sizing,
      data, data_free, claim, sample, oos, risks, account, limits_fit, turnover, status, module=None, overlap=(),
      also=(), found_via="", checked=False, basis=UNCHECKED):
    return {"id": id, "name": name, "family": family, "grade": grade, "grade_why": grade_why, "source": source,
            "also": list(also), "hypothesis": hypothesis, "counterparty": counterparty, "rules": rules,
            "universe": universe, "holding": holding, "rebalance": rebalance, "sizing": sizing, "data": data,
            "data_free": data_free,
            "reported": {"claim": claim, "sample": sample, "out_of_sample": oos, "checked": checked, "basis": basis},
            "risks": [COMMON_RISKS.get(r, r) for r in risks], "account": account, "limits_fit": limits_fit,
            "turnover": turnover, "status": status, "module": module, "overlap": list(overlap), "found_via": found_via,
            "priority": 50}


LT, DT, NO = "long-term", "day trading", "neither"
LONG_ONLY = "fits: long-only ETFs, no leverage, per-ETF cap 80% (risk_lock)"
SINGLE = "fits, capped: one ETF at most 80% (risk_lock), the rest in cash"
HAVE = "yes: in the repository (data/history.csv, data/universe.csv)"
FETCHED = "yes: fetched free 12 Dec 2026 (data/loop/prices.csv, Yahoo daily OHLC via the GitHub job)"
INTRADAY = "free with the paper accounts' Alpaca data (minute bars); not yet stored for back-tests"
STOCKS = "free in part: stock prices via Alpaca/Yahoo; point-in-time fundamentals only from our SEC extracts (FB69)"
NOFREE = "not free (paid database)"

HUNT: List[dict] = [
    # ------------------------------------------------------------------ momentum
    C("JT1993-XSMOM", "Cross-sectional stock momentum (12-1)", "momentum", "A",
      "replicated across decades, countries and asset classes; survives in HXZ and JKP (momentum theme)",
      _p("N. Jegadeesh, S. Titman", 1993, "Returns to buying winners and selling losers", "Journal of Finance 48(1)",
         "doi:10.1111/j.1540-6261.1993.tb04702.x", "65-91"),
      "Investors under-react to news, so past 12-month winners keep beating losers for months.",
      "slow-moving and disposition-prone investors who sell winners too early and hold losers",
      "Monthly: rank stocks by return from 12 months to 1 month ago; long the top decile (long-short in the paper).",
      "US stocks", "1-12 months", "monthly", "equal or value weight", "stock prices", STOCKS,
      "Winners beat losers by about 1% a month, 1965-1989.", "1965-1989", "yes: many later samples and markets",
      ["decay", "crash", "crowding", "long_short"], LT, LONG_ONLY, "high",
      "already tested: stock-momentum relatives in the ledger are dead (H-040/H-041 family); the ETF versions below are what our accounts can hold",
      overlap=["H-040", "H-041", "H-008 CORE"], found_via="classic anomaly literature; JKP momentum theme"),
    C("AMP2013-COUNTRY-MOM", "Country momentum (single-country ETFs)", "momentum", "A",
      "momentum replicated in country indexes, currencies, bonds and commodities (AMP 2013; JKP)",
      _p("C. S. Asness, T. J. Moskowitz, L. H. Pedersen", 2013, "Value and momentum everywhere", "Journal of Finance 68(3)",
         "doi:10.1111/jofi.12021", "929-985"),
      "Country stock markets that rose most over the past year keep outperforming for months (slow diffusion of macro news).",
      "global investors who rebalance slowly and home-biased locals",
      "Monthly: rank 18 single-country ETFs by 12-1 month return; hold the top third (6) in equal weights while each beats cash.",
      "18 iShares single-country ETFs", "1 month", "monthly", "equal weight; empty slots in cash",
      "daily adjusted closes", FETCHED,
      "Momentum earns positive returns in every asset class studied, including country equity indexes.",
      "1972-2011 (country indexes from the 1970s-80s)", "partly: across markets, not after 2011",
      ["decay", "crash", "long_short"], LT, LONG_ONLY, "medium", "implemented", "country_mom",
      also=[_p("Quantpedia", None, "Momentum effect in country equity indexes (free page)", "quantpedia.com, free strategy page")],
      found_via="Quantpedia free pages; QuantConnect strategy library ('Momentum Effect in Country Equity Indexes')"),
    C("GH2004-52WH", "52-week-high momentum (sector ETFs)", "momentum", "B",
      "one strong study (stocks), several confirmations in stocks; the sector-ETF version is not separately replicated",
      _p("T. J. George, C.-Y. Hwang", 2004, "The 52-week high and momentum investing", "Journal of Finance 59(5)",
         "doi:10.1111/j.1540-6261.2004.00695.x", "2145-2176"),
      "Traders anchor on the 52-week high and are reluctant to bid prices through it, so good news near the high is absorbed slowly.",
      "anchoring traders who sell near the high",
      "Monthly: hold the 3 sector SPDRs whose close is nearest their 52-week high, equal weight.",
      "9 sector SPDRs", "1 month", "monthly", "equal weight", "daily adjusted closes", FETCHED,
      "Nearness to the 52-week high explains a large part of momentum profits and does not reverse in the long run.",
      "1963-2001 (US stocks)", "no (one sample)", ["decay", "long_short"], LT, LONG_ONLY, "medium", "implemented", "high52",
      found_via="anomaly literature; QuantConnect library (momentum variants)"),
    C("KS2018-4.1.1-SECTOR-MA", "Sector momentum with a market moving-average filter (SPDRs)", "momentum", "B",
      "industry momentum replicated (Moskowitz & Grinblatt 1999 and later); the MA filter is practitioner",
      _p("Z. Kakushadze, J. A. Serur", 2018, "151 Trading Strategies, section 4.1.1", "SSRN preprint", "ssrn:3247865"),
      "Leading industries keep leading for months; the market filter steps aside in bear markets when momentum crashes.",
      "slow sector rotation by institutions", "Monthly: if SPY is above its 200-day average, hold the top 3 SPDRs by 6-month return; else cash.",
      "9 sector SPDRs", "1 month", "monthly", "equal weight", "daily adjusted closes", FETCHED,
      "Describes the rule; no back-test of its own.", "none", "no", ["decay", "crash", "regime"], LT, LONG_ONLY, "medium",
      "implemented", "sector_mom_ma", overlap=["H-048", "H-049 sector funds (dead)", "H-051 trend filter (dead)"],
      also=[_p("T. J. Moskowitz, M. Grinblatt", 1999, "Do industries explain momentum?", "Journal of Finance 54(4)",
               "doi:10.1111/0022-1082.00146", "1249-1290")],
      found_via="151 Trading Strategies; QuantConnect library ('Sector Momentum')"),
    C("NM2012-INTERMEDIATE-MOM", "Intermediate-horizon momentum (12 to 7 months ago)", "momentum", "B",
      "one strong study; later work disputes how much it differs from standard momentum",
      _p("R. Novy-Marx", 2012, "Is momentum really momentum?", "Journal of Financial Economics 103(3)",
         "doi:10.1016/j.jfineco.2011.05.003", "429-453"),
      "Returns from 12 to 7 months ago predict better than the most recent months.", "as for momentum",
      "Monthly: rank by return from month t-12 to t-7; long the top group.", "US stocks (paper); ETFs possible",
      "1 month", "monthly", "equal weight", "prices", FETCHED, "Intermediate past returns drive momentum profits.",
      "1926-2010", "partly (other asset classes in the paper)", ["decay", "long_short"], LT, LONG_ONLY, "medium",
      "implemented", "intermediate_mom",
      overlap=["AMP2013-COUNTRY-MOM", "KS2018-4.1.1-SECTOR-MA"], found_via="anomaly literature"),
    C("BSC2015-RISK-MANAGED-MOM", "Risk-managed momentum (volatility-scaled)", "momentum", "B",
      "one strong study, confirmed by Daniel & Moskowitz-style dynamic momentum; long-short stocks",
      _p("P. Barroso, P. Santa-Clara", 2015, "Momentum has its moments", "Journal of Financial Economics 116(1)",
         "doi:10.1016/j.jfineco.2014.11.010", "111-120"),
      "Momentum's own volatility predicts its crashes; scaling it down when volatile nearly removes the crashes.",
      "as for momentum", "Scale the momentum portfolio to a constant volatility using its last 6 months of daily returns.",
      "US stocks long-short", "1 month", "monthly", "volatility target 12%", "stock returns", STOCKS,
      "Sharpe ratio roughly doubles and crash risk largely disappears.", "1927-2011", "no",
      ["long_short", "decay"], LT, "partly: the scaling levers up in calm times; capped at 100% here", "high",
      "catalogued: needs a long-short stock momentum portfolio we do not hold",
      also=[_p("K. Daniel, T. J. Moskowitz", 2016, "Momentum crashes", "Journal of Financial Economics 122(2)",
               "doi:10.1016/j.jfineco.2015.12.002", "221-247")], found_via="anomaly literature"),
    C("HTV2007-INDUSTRY-LEAD", "Industries lead the stock market", "momentum", "B",
      "one study; out-of-sample evidence mixed", _p("H. Hong, W. Torous, R. Valkanov", 2007, "Do industries lead stock markets?",
      "Journal of Financial Economics 83(2)", "doi:10.1016/j.jfineco.2005.09.010", "367-396"),
      "Slow diffusion of information: returns of some industries (retail, metals, financials) predict the market a month ahead.",
      "investors who watch the market but not its parts", "Monthly: hold SPY when a regression of SPY on last month's industry returns predicts a positive excess return.",
      "SPY, sector SPDRs as signals", "1 month", "monthly", "100% or cash", "prices", FETCHED,
      "Many industries' returns predict the market up to two months ahead.", "1946-2002", "no",
      ["data_mining", "decay"], LT, SINGLE, "low", "implemented", "industry_lead",
      found_via="NBER/journals search"),
    C("MOP2012-TSMOM", "Time-series momentum across asset classes", "trend", "A",
      "replicated over a century (Hurst, Ooi & Pedersen 2017) and in many markets", None, "", "", "", "", "", "", "",
      "", HAVE, "", "", "", [], LT, LONG_ONLY, "low", "library entry"),  # placeholder replaced by normalise()
    # ------------------------------------------------------------------ trend
    C("HOP2017-TREND-BROAD", "Trend following on a broad ETF set", "trend", "A",
      "trend following positive in each decade since 1880 in the source; replicated by many managers' public track records",
      _p("B. Hurst, Y. H. Ooi, L. H. Pedersen", 2017, "A century of evidence on trend-following investing",
         "Journal of Portfolio Management 44(1)", "doi:10.3905/jpm.2017.44.1.015", "15-29"),
      "Under-reaction then over-reaction to news makes prices trend; trend followers are paid for providing 'crisis alpha'.",
      "investors who anchor on old prices, central banks and hedgers who trade for non-profit reasons",
      "Monthly: each of 24 ETFs held at 10% volatility / 24 while its 12-month return beats cash; scaled to 100% at most.",
      "24 ETFs: sectors, countries, bonds, credit, metals, commodities, REITs", "1 month", "monthly",
      "inverse volatility", "daily adjusted closes", FETCHED,
      "Trend following was profitable in every decade since 1880 and did best in big equity bear markets.",
      "1880-2016", "yes (long pre-sample history)", ["regime", "long_short", "crowding"], LT, LONG_ONLY, "medium",
      "implemented", "trend_broad", overlap=["H-061 tsmom 7 ETFs (dead)", "H-060 Faber (dead)"],
      found_via="AQR public research; Alpha Architect summary"),
    C("KS2018-3.13-3MA", "Three moving averages (SPY)", "trend", "C",
      "practitioner rule; the two-average version (BLL 1992) is in the literature but its edge faded after costs",
      _p("Z. Kakushadze, J. A. Serur", 2018, "151 Trading Strategies, section 3.13", "SSRN preprint", "ssrn:3247865"),
      "Requiring three averages to line up filters false trend changes.", "late trend followers",
      "Daily: hold SPY while short > medium > long averages.", "SPY", "weeks to months", "on signal change", "100% or cash",
      "daily closes", HAVE, "Describes the rule; no back-test.", "none", "no", ["data_mining", "regime"], LT, SINGLE, "low",
      "implemented", "three_ma", overlap=["BLL1992-VMA (dead, H-063)"], found_via="151 Trading Strategies"),
    C("FABER-200D-LEVERAGED", "SPY 200-day average with leveraged ETFs (TQQQ/UPRO)", "trend", "D",
      "forum and TradingView scripts; back-tests shown are simulated pre-inception leveraged returns",
      _p("Reddit r/LETFs and TradingView scripts", 2021, "TQQQ/UPRO 200-day moving-average rotation", "forum posts (ideas only)"),
      "Leverage in uptrends, cash in downtrends.", "volatility decay is paid by the holder",
      "Hold a 3x ETF while SPY is above its 200-day average (+4% band), cash below (-3% band).", "TQQQ, UPRO", "weeks-months",
      "daily", "100%", "prices", FETCHED, "Large simulated returns since the 1990s.", "simulated", "no",
      ["data_mining", "leverage decay in sideways markets"], NO, "does NOT fit: leveraged ETFs exceed the no-leverage limit",
      "low", "out of scope: leverage breaks the hard limits", overlap=["BLL1992-VMA (dead)"], found_via="Reddit r/LETFs; TradingView"),
    # ------------------------------------------------------------------ mean reversion
    C("BWG2000-COUNTRY-REV", "Long-horizon country mean reversion", "mean reversion", "B",
      "one strong study plus long-run reversal evidence (De Bondt & Thaler 1985); JKP long-term reversal is weaker",
      _p("R. Balvers, Y. Wu, E. Gilliland", 2000, "Mean reversion across national stock markets and parametric contrarian investment strategies",
         "Journal of Finance 55(2)", "doi:10.1111/0022-1082.00225", "745-772"),
      "Country markets that fell most over 3-5 years are cheap and recover as fear fades.",
      "investors who extrapolate past losses", "Yearly: hold the 4 single-country ETFs with the worst 36-month return.",
      "18 iShares country ETFs", "1 year", "yearly", "equal weight", "daily adjusted closes", FETCHED,
      "Significant mean reversion in relative national index prices, half-life about 3-3.5 years.", "1969-1996", "no",
      ["regime", "value trap: a country can stay cheap for a decade"], LT, LONG_ONLY, "low", "implemented", "country_reversal",
      found_via="QuantConnect library ('Mean Reversion Effect in Country Equity Indexes'); journals"),
    C("N2012-VIX-REVERSAL", "Short-term reversal when the VIX is high", "mean reversion", "B",
      "one strong study (liquidity provision); short-term reversal itself is replicated but cost-sensitive",
      _p("S. Nagel", 2012, "Evaporating liquidity", "Review of Financial Studies 25(7)", "doi:10.1093/rfs/hhs066", "2005-2039"),
      "Reversal profits are the pay for providing liquidity; they rise when the VIX is high and liquidity scarce.",
      "forced sellers who need liquidity in stress", "Daily: buy SPY after a 5-day fall beyond 3% while VIX is above its 1-year average; hold 5 days.",
      "SPY (VIX as signal)", "3-10 days", "daily", "100% or cash", "SPY and VIX closes", HAVE,
      "Returns of short-term reversal strategies are highly predictable with the VIX.", "1998-2010", "no",
      ["costs", "crash: buying into a crash"], LT, SINGLE, "high", "implemented", "vix_reversal",
      overlap=["H-029 RSI-2 (dead)"], also=[_p("B. N. Lehmann", 1990, "Fads, martingales, and market efficiency",
      "Quarterly Journal of Economics 105(1)", "doi:10.2307/2937816", "1-28")], found_via="anomaly literature"),
    C("KS2018-4.4-IBS", "Internal bar strength (SPY)", "mean reversion", "C",
      "practitioner rule with blog back-tests; no peer-reviewed replication found",
      _p("Z. Kakushadze, J. A. Serur", 2018, "151 Trading Strategies, section 4.4", "SSRN preprint", "ssrn:3247865"),
      "Closing near the day's low marks short-term selling pressure that reverts by the next day or two.",
      "intraday sellers who push the close down", "Daily: buy SPY at the close when IBS < 0.2, sell when IBS > 0.8.",
      "SPY", "1-5 days", "daily", "100% or cash", "daily high and low", FETCHED,
      "Describes the rule; no back-test.", "none", "no", ["costs", "decay"], DT + " / " + LT,
      "fits the long-term account (overnight holds); the day trader closes by the bell, so not there", "high", "implemented", "ibs",
      overlap=["H-029 RSI-2 (dead)"], found_via="151 Trading Strategies; QuantConnect forums"),
    C("GGR2006-PAIRS", "Pairs trading (distance method)", "mean reversion", "B",
      "replicated, but profits fell sharply after 2002 (Do & Faff 2010)",
      _p("E. Gatev, W. N. Goetzmann, K. G. Rouwenhorst", 2006, "Pairs trading: performance of a relative-value arbitrage rule",
         "Review of Financial Studies 19(3)", "doi:10.1093/rfs/hhj020", "797-827"),
      "Close substitutes drift apart temporarily and reconverge.", "uninformed traders who push one leg",
      "Pair stocks with the smallest price distance; short the winner and buy the loser when they diverge by 2 sd.",
      "US stocks or ETF pairs", "days-weeks", "daily", "dollar neutral", "prices", FETCHED,
      "Excess returns of about 11% a year, 1962-2002.", "1962-2002", "yes, but decaying", ["decay", "long_short", "costs"], NO,
      "does NOT fit: needs short selling", "high", "out of scope: short selling", found_via="QuantConnect library; journals"),
    C("CA2009-RSI2-TQQQ", "RSI(2) dip-buying on leveraged ETFs", "mean reversion", "D",
      "social-media back-tests only", _p("YouTube and Reddit posts", 2023, "RSI-2 on TQQQ", "social media (ideas only)"),
      "Oversold dips bounce.", "panicked sellers", "Buy TQQQ when RSI(2)<10.", "TQQQ", "days", "daily", "100%", "prices",
      FETCHED, "Large back-tested returns.", "simulated", "no", ["data_mining"], NO, "does NOT fit: leverage", "high",
      "out of scope: leverage; the unlevered RSI-2 is dead (H-029)", overlap=["H-029"], found_via="YouTube; Reddit"),
    # ------------------------------------------------------------------ value, quality, low risk
    C("FF1993-VALUE", "Value (book-to-market)", "value", "A",
      "replicated everywhere (JKP value theme), though weak in US large caps 2007-2020",
      _p("E. F. Fama, K. R. French", 1993, "Common risk factors in the returns on stocks and bonds",
         "Journal of Financial Economics 33(1)", "doi:10.1016/0304-405X(93)90023-5", "3-56"),
      "Cheap stocks earn more: either distress risk or investors over-extrapolate growth.", "growth chasers",
      "Hold the cheapest stocks by book-to-market; ETF form: IWD/VLUE over IWF.", "US stocks; value ETFs",
      "1 year", "yearly", "value weight", "fundamentals or style ETFs", FETCHED,
      "Size and value factors explain average returns.", "1963-1991", "yes", ["regime", "long_short", "crowding"], LT,
      LONG_ONLY, "low", "already tested: value relatives dead (H-051 small value; FB40 factor tests)",
      overlap=["H-051", "FB40"], found_via="JKP value theme; Robeco"),
    C("NM2013-GP", "Gross profitability (quality)", "value", "A",
      "replicated (JKP profitability/quality themes, AQR quality-minus-junk)",
      _p("R. Novy-Marx", 2013, "The other side of value: the gross profitability premium", "Journal of Financial Economics 108(1)",
         "doi:10.1016/j.jfineco.2013.01.003", "1-28"),
      "Profitable firms earn more; the market underprices durable profits.", "investors who buy cheap junk",
      "Hold stocks with the highest gross profits / assets; ETF form: QUAL.", "US stocks; QUAL", "1 year", "yearly",
      "value weight", "fundamentals", STOCKS, "Gross profitability predicts returns as well as book-to-market.",
      "1963-2010", "yes", ["long_short", "crowding"], LT, LONG_ONLY, "low",
      "blocked: the ETF (QUAL) starts 2013, too short for the 10-year track; the stock version needs FB69 fundamentals",
      also=[_p("C. S. Asness, A. Frazzini, L. H. Pedersen", 2019, "Quality minus junk", "Review of Accounting Studies 24(1)",
               "doi:10.1007/s11142-018-9470-2", "34-112")], overlap=["FB40 factors (none beat SPY)"],
      found_via="AQR public research; JKP"),
    C("FP2014-BAB-SECTORS", "Low beta, long only (sector ETFs)", "volatility", "A",
      "low-risk theme replicated (JKP, Robeco's century-long evidence); the long-only sector version keeps part of it",
      _p("A. Frazzini, L. H. Pedersen", 2014, "Betting against beta", "Journal of Financial Economics 111(1)",
         "doi:10.1016/j.jfineco.2013.10.005", "1-25"),
      "Investors who cannot borrow buy high-beta assets for leverage, so low-beta assets earn more per unit of risk.",
      "leverage-constrained investors bidding up high-beta stocks", "Monthly: hold the 3 lowest-beta sector SPDRs.",
      "9 sector SPDRs", "1 month", "monthly", "equal weight", "daily adjusted closes", FETCHED,
      "BAB earns significant risk-adjusted returns in US stocks, 20 international markets, bonds, credit and futures.",
      "1926-2012 (US stocks)", "yes (many markets)", ["long_short", "regime: lags in strong bull markets", "rate sensitivity"],
      LT, LONG_ONLY, "low", "implemented", "low_beta_sectors", overlap=["H-042 low-vol stocks (dead)"],
      also=[_p("M. Baker, B. Bradley, J. Wurgler", 2011, "Benchmarks as limits to arbitrage: understanding the low-volatility anomaly",
               "Financial Analysts Journal 67(1)", "doi:10.2469/faj.v67.n1.4", "40-54")],
      found_via="Robeco low-volatility research; AQR; QuantConnect ('Beta Factor in Country Equity Indexes')"),
    C("AHXZ2006-LOWVOL", "Low-volatility stocks", "volatility", "A", "replicated (JKP low risk)", None, "", "", "", "", "",
      "", "", "", HAVE, "", "", "", [], LT, LONG_ONLY, "low", "library entry"),
    C("CGS2008-ASSET-GROWTH", "Asset growth (investment)", "value", "A",
      "replicated (JKP investment theme; HXZ q-factor)",
      _p("M. J. Cooper, H. Gulen, M. J. Schill", 2008, "Asset growth and the cross-section of stock returns",
         "Journal of Finance 63(4)", "doi:10.1111/j.1540-6261.2008.01370.x", "1609-1651"),
      "Firms that grow assets fastest earn less: over-investment and over-optimism.", "investors who extrapolate growth",
      "Yearly: hold stocks with the lowest total-asset growth.", "US stocks", "1 year", "yearly", "equal weight",
      "fundamentals", STOCKS, "Low-growth firms beat high-growth firms by about 20% a year (equal weight).", "1968-2003",
      "yes", ["long_short", "decay"], LT, LONG_ONLY, "low", "blocked: needs the FB69 point-in-time stock universe wired into the loop",
      overlap=["FB70 detectors"], found_via="JKP; QuantConnect ('Asset Growth Effect')"),
    C("FF-SIZE", "Small-cap premium", "value", "C", "fails replication in JKP (size theme below 75%) and HXZ",
      _p("R. W. Banz", 1981, "The relationship between return and market value of common stocks", "Journal of Financial Economics 9(1)",
         "doi:10.1016/0304-405X(81)90018-0", "3-18"),
      "Small firms earn more for risk or illiquidity.", "large-cap investors", "Hold IWM over SPY.", "IWM", "1 year",
      "yearly", "100%", "prices", FETCHED, "Small firms had higher risk-adjusted returns, 1936-1975.", "1936-1975",
      "no: largely gone after 1981", ["decay"], LT, SINGLE, "low", "catalogued",
      overlap=["H-051 small value (dead)"], found_via="JKP; QuantConnect ('Small Capitalization Stocks Premium')"),
    # ------------------------------------------------------------------ carry
    C("KMPV2018-CARRY", "Carry across asset classes", "carry", "A",
      "replicated across asset classes in the source and in later work", _p("R. S. J. Koijen, T. J. Moskowitz, L. H. Pedersen, E. B. Vrugt",
      2018, "Carry", "Journal of Financial Economics 127(2)", "doi:10.1016/j.jfineco.2017.11.002", "197-225"),
      "Assets with high expected yield if prices stay unchanged earn more (compensation for crash risk).",
      "hedgers and funding-constrained investors", "Long high-carry, short low-carry futures in each asset class.",
      "futures and forwards", "1 month", "monthly", "risk weighted", "futures curves", NOFREE,
      "Carry predicts returns in every asset class studied.", "1983-2012", "yes (across classes)", ["crash", "long_short"], NO,
      "does NOT fit: futures and shorting", "medium", "out of scope: futures", found_via="AQR public research"),
    C("TERM-SPREAD-BONDS", "Bond duration timing on the yield-curve slope", "carry", "B",
      "term-premium predictability (Campbell & Shiller 1991; Cochrane & Piazzesi 2005) is well documented in-sample, weaker out of sample",
      _p("J. Y. Campbell, R. J. Shiller", 1991, "Yield spreads and interest rate movements: a bird's eye view",
         "Review of Economic Studies 58(3)", "doi:10.2307/2298008", "495-514"),
      "A steep curve pays a term premium for holding long bonds.", "short-horizon savers and hedgers",
      "Monthly: hold TLT when the 10-year minus 3-month yield is above its median, else SHY.", "TLT, SHY (^TNX, ^IRX signals)",
      "1 month", "monthly", "100%", "yields and bond ETF prices", HAVE, "Long yields' spread predicts excess bond returns.",
      "1952-1987", "partly", ["regime", "rate shocks"], LT, SINGLE, "low", "implemented", "term_spread",
      found_via="journals; Alpha Architect"),
    C("FX-CARRY", "Currency carry", "carry", "A", "replicated (Lustig, Roussanov & Verdelhan 2011 and many others)",
      _p("H. Lustig, N. Roussanov, A. Verdelhan", 2011, "Common risk factors in currency markets", "Review of Financial Studies 24(11)",
         "doi:10.1093/rfs/hhr068", "3731-3777"),
      "High-rate currencies earn their rate gap with crash risk.", "hedgers", "Long high-rate, short low-rate currencies.",
      "FX forwards", "1 month", "monthly", "equal", "rates and FX", "partly (FX in data/universe.csv; rates not)",
      "Carry earns a premium tied to global risk.", "1983-2009", "yes", ["crash", "long_short"], NO,
      "does NOT fit: FX forwards and shorting", "low", "out of scope: FX", found_via="QuantConnect ('Forex Carry Trade')"),
    # ------------------------------------------------------------------ volatility
    C("MM2017-VOLMAN", "Volatility-managed exposure", "volatility", "B", "debated: Cederburg et al. 2020 find it fails out of sample for most factors",
      None, "", "", "", "", "", "", "", "", HAVE, "", "", "", [], LT, SINGLE, "low", "library entry"),
    C("FKO2001-VOLTIMING", "Volatility timing across stocks, bonds and gold", "volatility", "B",
      "one strong study; related to risk parity (tested, dead)",
      _p("J. Fleming, C. Kirby, B. Ostdiek", 2001, "The economic value of volatility timing", "Journal of Finance 56(1)",
         "doi:10.1111/0022-1082.00327", "329-352"),
      "Covariances are predictable, so a minimum-variance mix rebalanced on fresh estimates earns more per unit of risk.",
      "static allocators", "Daily/monthly: minimum-variance weights of SPY, IEF, GLD from recent covariances.",
      "SPY, IEF, GLD", "1 month", "monthly", "minimum variance", "prices", HAVE,
      "Volatility timing beats static portfolios with the same target risk.", "1983-1997", "no",
      ["regime: bond-stock correlation flipped in 2022"], LT, LONG_ONLY, "low",
      "implemented", "min_var", overlap=["AFP2012-RP (dead)"], found_via="journals"),
    C("J2017-VIXTS-TIMING", "Equity timing on the VIX term structure", "volatility", "C",
      "practitioner rule; the related academic result (Johnson 2017) is about volatility assets, not stock timing",
      _p("T. L. Johnson", 2017, "Risk premia and the VIX term structure", "Journal of Financial and Quantitative Analysis 52(6)",
         "doi:10.1017/S0022109017000825", "2461-2490"),
      "An inverted VIX curve marks acute stress when stock returns are poor and volatile.", "hedgers paying for protection",
      "Daily: hold SPY while VIX / VIX3M is below 1; cash when inverted.", "SPY (VIX, VIX3M signals)", "days-months", "daily",
      "100% or cash", "VIX and VIX3M levels", FETCHED, "The slope of the VIX term structure predicts returns of volatility assets.",
      "2006-2014", "no", ["data_mining", "whipsaw"], LT, SINGLE, "medium", "implemented", "vix_ts",
      overlap=["H-056 VIX spike (dead)"], found_via="Quantpedia; QuantConnect ('VIX Predicts Stock Index Returns')"),
    C("VRP-OPTIONS", "Volatility risk premium (selling index options)", "volatility", "A",
      "replicated: implied volatility exceeds realised on average (Carr & Wu 2009 and many others)",
      _p("P. Carr, L. Wu", 2009, "Variance risk premiums", "Review of Financial Studies 22(3)", "doi:10.1093/rfs/hhn038", "1311-1341"),
      "Investors overpay for crash insurance.", "portfolio hedgers", "Sell index puts or straddles.", "SPX options",
      "1 month", "monthly", "notional", "option prices", NOFREE, "Variance risk premiums are strongly negative for index options.",
      "1996-2003", "yes", ["crash"], NO, "does NOT fit: options", "medium", "out of scope: options",
      found_via="QuantConnect ('Volatility Risk Premium Effect'); Reddit 'wheel'/0DTE posts"),
    C("WHEEL-0DTE", "The wheel and 0DTE iron condors", "volatility", "D", "social-media claims",
      _p("Reddit r/thetagang, YouTube", 2024, "Wheel strategy / 0DTE condors", "social media (ideas only)"),
      "Collect option premium.", "option buyers", "Sell puts, then calls; or daily condors.", "options", "days",
      "daily", "notional", "options", NOFREE, "Steady income claims.", "none", "no", ["crash"], NO,
      "does NOT fit: options", "high", "out of scope: options", found_via="Reddit; YouTube"),
    # ------------------------------------------------------------------ calendar and event
    C("HS2008-SEASONALITY", "Same-calendar-month seasonality", "calendar", "B",
      "replicated in stocks and across asset classes (Keloharju et al. 2016) but JKP's seasonality theme fails their 75% bar",
      _p("S. L. Heston, R. Sadka", 2008, "Seasonality in the cross-section of stock returns", "Journal of Financial Economics 87(2)",
         "doi:10.1016/j.jfineco.2007.02.003", "418-445"),
      "Assets that did well in the same calendar month in past years do well again (recurring flows).",
      "investors with recurring calendar needs (taxes, bonuses, window dressing)",
      "Monthly: hold the sectors/countries with the best average return in this calendar month over past years.",
      "sector or country ETFs", "1 month", "monthly", "equal", "prices", FETCHED,
      "Returns in the same calendar month persist for up to 20 years.", "1965-2002", "partly",
      ["data_mining", "decay"], LT, LONG_ONLY, "medium", "implemented", "seasonality",
      also=[_p("M. Keloharju, J. T. Linnainmaa, P. Nyberg", 2016, "Return seasonalities", "Journal of Finance 71(4)",
               "doi:10.1111/jofi.12398", "1557-1590")], found_via="QuantConnect ('Seasonality Effect based on Same-Calendar Month Returns')"),
    C("LM2015-PREFOMC", "Pre-FOMC announcement drift", "event-driven", "B",
      "strong original study, but the drift largely disappeared after 2015 (Kurov, Wolfe & Gilbert)",
      _p("D. O. Lucca, E. Moench", 2015, "The pre-FOMC announcement drift", "Journal of Finance 70(1)",
         "doi:10.1111/jofi.12196", "329-371"),
      "Stocks rise in the 24 hours before scheduled Fed announcements (resolution of uncertainty, risk-bearing).",
      "uncertain investors waiting for the Fed", "Hold SPY from the close two days before to the 2 pm announcement.",
      "SPY", "1 day", "8 times a year", "100%", "FOMC calendar and intraday prices",
      "free: FOMC dates from federalreserve.gov (approved host), intraday via Alpaca",
      "About 80% of the equity premium since 1994 was earned in the 24 hours before FOMC announcements.", "1994-2011",
      "no: after 2015 mean return fell from 0.445% to 0.092% (Kurov, Wolfe & Gilbert, 2011-2015 vs 2016-2019)",
      ["decay"], DT + " / " + LT, SINGLE, "low",
      "blocked: needs the FOMC calendar file (GitHub job from federalreserve.gov); queued",
      also=[_p("A. Kurov, M. H. Wolfe, T. Gilbert", 2021, "The disappearing pre-FOMC announcement drift", "Finance Research Letters (working paper read)")],
      found_via="journals; NY Fed staff report; Skidmore working paper", checked=True,
      basis="Kurov-Wolfe-Gilbert paper read 12 Dec 2026 (numbers quoted)"),
    C("CMVJ2019-FOMC-CYCLE", "FOMC-cycle even weeks", "calendar", "B", "one strong study; post-publication evidence thin",
      _p("A. Cieslak, A. Morse, A. Vissing-Jorgensen", 2019, "Stock returns over the FOMC cycle", "Journal of Finance 74(5)",
         "doi:10.1111/jofi.12818", "2201-2248"),
      "Since 1994 the equity premium was earned in even weeks of the FOMC cycle (informal Fed communication).",
      "investors surprised by Fed news", "Hold SPY in weeks 0, 2, 4, 6 after each FOMC meeting.", "SPY", "1 week",
      "weekly", "100% or cash", "FOMC calendar", "free: federalreserve.gov (approved host)",
      "The equity premium is earned entirely in even weeks of the FOMC cycle.", "1994-2016", "no", ["decay", "data_mining"],
      LT, SINGLE, "medium", "blocked: needs the FOMC calendar file; queued", found_via="journals"),
    C("ERSV2020-DASH-FOR-CASH", "Dash for cash (month-end liquidity needs)", "calendar", "B", "one strong study",
      _p("E. Etula, K. Rinne, M. Suominen, L. Vaittinen", 2020, "Dash for cash: monthly market impact of institutional liquidity needs",
         "Review of Financial Studies 33(1)", "doi:10.1093/rfs/hhz039", "75-111"),
      "Institutions sell before month-end payments, pushing prices down in the days before and up after.",
      "institutions that must raise cash on a schedule", "Avoid stocks around days -3 to 0 of month-end; hold in the first days.",
      "SPY", "days", "monthly", "100% or cash", "prices", HAVE, "Predictable return patterns around month-end payment dates.",
      "1926-2013 and 18 countries", "yes (international)", ["decay"], LT, SINGLE, "medium",
      "catalogued: not coded; the paper's exact payment-day windows were not checked, and it is a close relative of turn of the month (H-024 testing)", overlap=["H-024"],
      found_via="journals"),
    C("BT1989-PEAD", "Post-earnings-announcement drift", "event-driven", "A",
      "replicated for decades, but recent work finds it gone in large caps (Martineau 2022)",
      _p("V. L. Bernard, J. K. Thomas", 1989, "Post-earnings-announcement drift: delayed price response or risk premium?",
         "Journal of Accounting Research 27", "doi:10.2307/2491062", "1-36"),
      "Investors under-react to earnings surprises; prices drift in the surprise's direction for 60 days.",
      "investors anchored on old earnings", "Buy stocks with the largest standardised earnings surprise after the report; hold 60 days.",
      "US stocks", "60 days", "daily on reports", "equal", "earnings dates and surprises",
      "partly: our SEC extracts give reported earnings (seasonal random-walk surprise); consensus estimates are paid",
      "Drift of several percent over 60 days after extreme surprises.", "1974-1986", "yes, but decaying",
      ["decay", "long_short", "costs"], LT + " / " + DT, LONG_ONLY, "high",
      "blocked: needs a point-in-time earnings-surprise file from the SEC extracts; queued",
      found_via="anomaly literature; QuantConnect ('Standardized Unexpected Earnings')"),
    C("CMP2012-INSIDERS", "Opportunistic insider buying", "event-driven", "B", "one strong study plus older insider evidence (Lakonishok & Lee 2001)",
      _p("L. Cohen, C. Malloy, L. Pomorski", 2012, "Decoding inside information", "Journal of Finance 67(3)",
         "doi:10.1111/j.1540-6261.2012.01740.x", "1009-1043"),
      "Non-routine insider purchases carry information the market prices slowly.", "uninformed sellers",
      "Buy stocks after opportunistic (non-routine) insider buys; hold 1 month.", "US stocks", "1 month", "event",
      "equal", "SEC Form 4", "free: SEC EDGAR (approved host)", "Opportunistic trades earn about 82 bp a month (value weight).",
      "1986-2007", "no", ["decay", "capacity"], LT, LONG_ONLY, "medium",
      "blocked: Form 4 parser not built (BOT 3's data request); queued", found_via="journals; BOT 3 requests"),
    C("IPO-INDEX-ADD", "S&P 500 index additions", "event-driven", "C", "effect shrank to near zero after 2000s (Patel & Welch 2017)",
      _p("A. Shleifer", 1986, "Do demand curves for stocks slope down?", "Journal of Finance 41(3)",
         "doi:10.1111/j.1540-6261.1986.tb04518.x", "579-590"), "Index funds must buy additions.", "index funds",
      "Buy on announcement, sell on effective date.", "US stocks", "days", "event", "equal", "index change dates",
      "partly (press releases)", "Abnormal returns around inclusion.", "1966-1983", "no: faded", ["decay"], LT, LONG_ONLY,
      "medium", "catalogued", found_via="journals; arXiv 2612.11507 (index rebalancing forecasting)"),
    C("DJM2008-OIL", "Oil price changes predict stock returns", "other", "B", "one strong study with international evidence",
      _p("G. Driesprong, B. Jacobsen, B. Maat", 2008, "Striking oil: another puzzle?", "Journal of Financial Economics 89(2)",
         "doi:10.1016/j.jfineco.2007.07.008", "307-327"),
      "Investors under-react to oil price news, so a rise in oil predicts lower stock returns next month.",
      "investors who ignore slow-moving macro news", "Monthly: hold SPY unless oil rose more than its usual amount last month.",
      "SPY (oil as signal)", "1 month", "monthly", "100% or cash", "oil prices", HAVE + " (CL=F)",
      "Oil changes predict returns in many developed markets.", "1973-2003", "partly", ["decay", "regime"], LT, SINGLE, "low",
      "implemented", "oil_signal", found_via="QuantConnect ('Can Crude Oil Predict Equity Returns')"),
    C("GZ2012-CREDIT-LEAD", "Credit leads stocks (HYG vs IEF)", "other", "C",
      "practitioner rule; the academic link (credit spreads predict activity) is about the economy, not short-term stock timing",
      _p("S. Gilchrist, E. Zakrajsek", 2012, "Credit spreads and business cycle fluctuations", "American Economic Review 102(4)",
         "doi:10.1257/aer.102.4.1692", "1692-1720"),
      "Credit investors react to bad news first; stocks follow.", "slower equity investors",
      "Weekly: hold SPY while HYG beats IEF over the last 3 months; else cash or IEF.", "SPY, IEF (HYG signal)", "weeks",
      "weekly", "100%", "prices", FETCHED, "The excess bond premium predicts economic activity.", "1973-2010", "no",
      ["data_mining", "whipsaw"], LT, SINGLE, "medium", "implemented", "credit_lead", found_via="Alpha Architect; practitioner blogs"),
    C("GW2008-VALUATION-TIMING", "Market timing on valuation ratios (dividend yield, CAPE)", "value", "C",
      "fails out of sample (Goyal & Welch 2008)", _p("A. Goyal, I. Welch", 2008,
      "A comprehensive look at the empirical performance of equity premium prediction", "Review of Financial Studies 21(4)",
      "doi:10.1093/rfs/hhm014", "1455-1508"), "Cheap markets earn more.", "extrapolators",
      "Hold stocks when valuations are low.", "SPY", "years", "monthly", "100% or cash", "valuation data", "partly",
      "Most predictors fail out of sample.", "1871-2005", "no", ["regime"], LT, SINGLE, "low",
      "catalogued: the evidence is against it", found_via="journals"),
    # ------------------------------------------------------------------ intraday (day-trading account)
    C("BBBM2021-LETF-FLOWS", "Leveraged-ETF and option rebalancing flows into the close", "intraday", "B",
      "one recent study with a clear mechanism", _p("A. Barbon, H. Beckmeyer, A. Buraschi, M. Moerke", 2021,
      "Liquidity provision to leveraged ETFs and equity options rebalancing flows: evidence from end-of-day stock prices",
      "SSRN working paper 3925725 (Swiss Finance Institute RP 22-40)", "ssrn:3925725"),
      "Leveraged ETFs must buy after up days and sell after down days near the close; the predictable flow moves prices.",
      "leveraged-ETF sponsors forced to rebalance", "Intraday: trade in the direction of the day's return in the last 30 minutes when leveraged-ETF rebalancing demand is large.",
      "large-cap stocks, SPY", "30 minutes", "daily", "per risk budget", "minute bars and leveraged-ETF assets", INTRADAY,
      "End-of-day momentum and next-day reversal tied to rebalancing demand.", "2010s", "no",
      ["decay", "costs", "crowding"], DT, "fits the day trader's 1% risk per order; flat by the close", "high",
      "blocked: needs minute bars stored for back-tests (Alpaca, GitHub job); queued",
      overlap=["H-020 last half hour (dead)"], found_via="market-structure search; SSRN"),
    C("GHLZ2018-INTRADAY-MOM", "Market intraday momentum (first half-hour predicts last)", "intraday", "B",
      "two studies (Gao et al. 2018; Baltussen et al. 2021 link it to gamma hedging)", _p("L. Gao, Y. Han, S. Z. Li, G. Zhou", 2018,
      "Market intraday momentum", "Journal of Financial Economics 129(2)", "doi:10.1016/j.jfineco.2018.05.009", "394-414"),
      "Informed and late-informed traders split their trading between the open and the close.", "late-informed traders",
      "Buy SPY for the last half-hour when the first half-hour return is positive.", "SPY", "30 minutes", "daily", "100%",
      "minute bars", INTRADAY, "First half-hour return predicts last half-hour return.", "1993-2013", "partly",
      ["decay", "costs"], DT, "fits the day trader", "high", "already tested: H-020 dead",
      also=[_p("G. Baltussen, Z. Da, S. Lammers, M. Martens", 2021, "Hedging demand and market intraday momentum",
               "Journal of Financial Economics 142(1)", "doi:10.1016/j.jfineco.2021.04.029", "377-403")],
      overlap=["H-020"], found_via="market-structure research"),
    C("HKS2010-INTRADAY-PERIODICITY", "Intraday return periodicity", "intraday", "B", "one strong study",
      _p("S. L. Heston, R. A. Korajczyk, R. Sadka", 2010, "Intraday patterns in the cross-section of stock returns",
         "Journal of Finance 65(4)", "doi:10.1111/j.1540-6261.2010.01573.x", "1369-1407"),
      "A stock's return in a half-hour slot predicts its return in the same slot on following days (recurring flows).",
      "institutions trading at the same time every day", "Buy stocks that rose in this half-hour slot over past days.",
      "large-cap stocks", "30 minutes", "daily", "equal", "minute bars", INTRADAY,
      "Returns persist at daily frequency in the same half-hour, for up to 40 days.", "2001-2005", "no",
      ["costs", "decay"], DT, "fits the day trader", "high", "blocked: needs minute bars stored; queued", found_via="market-structure research"),
    C("ZA2023-ORB", "Opening-range breakout", "intraday", "C", "one practitioner study (SSRN), not peer-reviewed",
      _p("C. Zarattini, A. Aziz", 2023, "Can day trading really be profitable? Evidence of sustainable long-term profits from opening range breakout",
         "SSRN working paper 4416622", "ssrn:4416622"), "The first minutes' range break starts the day's trend.",
      "late traders", "Trade the break of the first 5-minute range with a stop at the opposite side.", "QQQ/stocks in play",
      "intraday", "daily", "1% risk", "minute bars", INTRADAY, "Large back-tested returns 2016-2023.", "2016-2023", "no",
      ["costs", "data_mining"], DT, "fits the day trader (it is its current rule set)", "high",
      "already tested: H-006 (the day trader's rules; 2025-26 replay -0.4%)", overlap=["H-006"], found_via="SSRN; YouTube"),
    C("GAP-FADE", "Fade large opening gaps (SPY)", "intraday", "C", "practitioner claims; mixed blog evidence",
      _p("Practitioner blogs", 2020, "Gap fade rules", "blogs (ideas only)"),
      "Overnight over-reaction partly reverses in the first hours.", "overnight news traders",
      "Buy SPY at the open after a gap down beyond x%, sell at the close.", "SPY", "intraday", "daily", "1% risk",
      "daily open and close", HAVE, "Positive average returns on large gap-downs.", "various", "no",
      ["costs", "data_mining"], DT, "fits the day trader", "medium",
      "catalogued: queued for the day-trader replay harness (tools/yearsim), not the daily-close pipeline",
      overlap=["H-045 overnight (dead)"], found_via="trading blogs; Reddit"),
    C("CLOSE-AUCTION-IMBALANCE", "Closing-auction imbalance", "intraday", "B", "studied in market-microstructure papers; data costly",
      _p("Market-structure literature", 2019, "NYSE/Nasdaq closing auction imbalance studies", "various journals"),
      "Published imbalances predict the auction price; liquidity providers are paid to take the other side.",
      "index funds and rebalancers forced to trade at the close", "Trade against or with the imbalance before the cross.",
      "large-cap stocks", "minutes", "daily", "small", "auction imbalance feeds", "not free: exchange imbalance data is paid",
      "Imbalances predict closing price moves.", "2010s", "no", ["capacity", "costs"], DT, "fits the day trader", "high",
      "blocked: paid data (proposal only, not signed up)", found_via="market-structure search"),
    # feasibility study, backlog ticket T-18 (owner request 14 Dec 2026); note Feasibility/Convertible Arbitrage.md
    C("AFLN2011-CONVARB", "Convertible arbitrage (long convertible bond, short the stock)", "other", "B",
      "several studies agree convertibles were issued cheap and a buy-and-delta-hedge factor explains the funds' returns; "
      "but the return pays for liquidity and leverage, and it crashed in 2005 and 2008",
      _p("V. Agarwal, W. Fung, Y. C. Loon, N. Y. Naik", 2011,
         "Risk and return in convertible arbitrage: evidence from the convertible bond market",
         "Journal of Empirical Finance 18(2)", "repec:eee:empfin:v:18:y:2011:i:2:p:175-194", "175-194"),
      "Issuers sell convertibles below fair value to raise money fast; an arbitrageur who buys the bond and shorts "
      "delta shares of the stock earns the cheapness, the coupon and the bond's long volatility, and passes the equity "
      "risk on to the stock market.",
      "issuers who need funding quickly and accept a discount; outright convertible buyers forced to sell in crises",
      "Buy a convertible bond trading below its model value (bond floor plus conversion option); short delta shares of "
      "the stock and re-hedge as delta moves; exit when the gap closes or the credit worsens.",
      "US convertible bonds (about 400 liquid issues) and their stocks", "months", "daily delta re-hedge",
      "per issue, levered 3-5x in practice",
      "convertible bond prices and terms (conversion ratio, call/put schedule, coupon), stock prices, borrow cost, credit spreads",
      "not free: daily bond prices only in TRACE history (FINRA Enhanced Historical Data, $2,000 set-up plus $2,000 a "
      "year, read 14 Dec 2026); terms free but unstructured in SEC filings; free proxy: convertible ETFs CWB (from "
      "Apr 2009) and ICVT (from Jun 2015) on Yahoo, not yet in data/loop/prices.csv",
      "A strategy that buys convertibles and hedges the equity risk explains much of convertible-arbitrage hedge fund "
      "returns, with out-of-sample support; the return is pay for funding issuers and for bearing crash and supply risk.",
      "1990s-2000s (US convertibles and hedge fund indices)", "partly: the paper's own out-of-sample tests",
      ["crowding", "capacity", "long_short",
       "credit: a convertible is corporate debt of usually unrated or high-yield issuers",
       "liquidity: dealer market; immediate sale cost about 10% in fall 2008 (Lewis, Munyan & Verwijmeren 2024)",
       "short side: borrow recall, buy-ins, short-sale bans (Sept 2008) and squeezes break the hedge",
       "leverage: funds deleveraged together in 2005 and 2008 (Mitchell & Pulvino 2012)"],
      NO, "does NOT fit: Alpaca's Trading API has no bonds and its Broker API bonds exclude convertibles; the stock "
      "leg is a short and the accounts are long only (risk_lock). VERDICT (T-18, 14 Dec 2026): not feasible on our "
      "accounts; testable with paid data, research only", "medium",
      "out of scope: no convertibles on Alpaca and needs a short; verdict 14 Dec 2026 (T-18): not feasible on our "
      "accounts, research test only with paid data (TRACE, $2,000 set-up + $2,000 a year), free ETF proxy testable now "
      "but research only",
      also=[_p("M. Mitchell, T. Pulvino", 2012, "Arbitrage crashes and the speed of capital",
               "Journal of Financial Economics 104(3)", "doi:10.1016/j.jfineco.2011.09.002", "469-490"),
            _p("C. Lewis, B. Munyan, P. Verwijmeren", 2024, "Convertible debt arbitrage crashes revisited",
               "Journal of Financial and Quantitative Analysis 59(4)", "doi:10.1017/S0022109023000583", "1926-1962"),
            _p("M. Mitchell, L. H. Pedersen, T. Pulvino", 2007, "Slow moving capital",
               "American Economic Review 97(2)", "doi:10.1257/aer.97.2.215", "215-220")],
      found_via="owner's backlog ticket T-18; London Business School and RePEc abstracts",
      checked=True, basis="AFLN 2011 abstract and the Mitchell & Pulvino and Lewis et al. abstracts read 14 Dec 2026; "
      "Mitchell, Pedersen & Pulvino 2007 from memory (unchecked)"),
    # feasibility study, backlog ticket T-19 (owner request 14 Dec 2026); note Feasibility/Capital Structure Arbitrage.md
    C("YU2006-CAPSTRUCT", "Capital structure arbitrage (credit vs equity of the same company)", "other", "B",
      "one solid study of the CDS-equity trade (Yu 2006) and a broader fixed-income arbitrage study that finds alpha "
      "(Duarte, Longstaff & Yu 2007); but single trades rarely converged and the two markets often stay apart "
      "(Kapadia & Pu 2012)",
      _p("F. Yu", 2006, "How profitable is capital structure arbitrage?", "Financial Analysts Journal 62(5)",
         "doi:10.2469/faj.v62.n5.4282", "47-62"),
      "A structural credit model (Merton / CreditGrades) turns a company's share price, share volatility and debt into "
      "a fair credit spread; when the market's CDS or bond spread is far from it, one of the two markets is wrong and "
      "the gap should close.",
      "slower or constrained investors in whichever market is out of line; protection buyers paying for liquidity",
      "Each day compute the model spread from the stock price, equity volatility and debt per share. If the market "
      "CDS spread is much wider than the model, sell protection and short delta shares; if much tighter, buy "
      "protection and buy delta shares. Exit on convergence, a time limit or a stop.",
      "US companies with liquid single-name CDS (about 250-500 names) or traded bonds, and their stocks", "weeks to months",
      "daily", "per name, equal weight, levered in practice",
      "single-name CDS spreads (or corporate bond prices), stock prices, equity volatility, debt per share, recovery rate",
      "not free: CDS history only from institutional vendors (S&P Global Markit, ICE; licence price not public, not "
      "quoted); bond trade history from FINRA TRACE Enhanced Historical Data ($2,000 set-up plus $2,000 a year, read "
      "14 Dec 2026); free: stock prices and debt from SEC filings (FB69), public single-name CDS trade prints since "
      "14 Feb 2022 (SEC security-based swap dissemination, no ready history), aggregate spreads on FRED (BAA10Y from "
      "1986; ICE BofA spreads only the last 3 years since Apr 2026); index proxy already in data/loop/prices.csv "
      "(HYG, LQD, IEF, SPY)",
      "Convergence trades on CDS vs equity were risky one by one, but an equal-weighted monthly index of them had a "
      "Sharpe ratio of 0.75 for speculative-grade names, uncorrelated with stock and bond factors.",
      "2001-2004, 261 North American companies, 135,759 daily CDS quotes", "no",
      ["crowding", "capacity", "long_short",
       "non-convergence: CDS and stock moved together weakly (correlation about -5% to -20%); single trades "
       "rarely converged and often had large drawdowns (Yu 2006)",
       "May 2005 GM/Ford: equity rose while credit fell on the downgrade; long-credit short-equity trades lost on both legs",
       "model risk: the fair spread depends on debt, volatility and recovery assumptions",
       "short side and leverage: needs a short stock or bought protection, and funding that is pulled in a crisis",
       "information flows from stocks to CDS, not the reverse (Hilscher, Pollet & Wilson 2015), so credit is rarely the "
       "leading signal"],
      NO, "does NOT fit: Alpaca has no CDS at all, its Trading API has no bonds, and every version needs a short or "
      "bought protection while the accounts are long only, no leverage (risk_lock). VERDICT (T-19, 14 Dec 2026): not "
      "feasible on our accounts; testable with paid data, research only", "medium",
      "out of scope: no CDS or bonds on Alpaca and needs a short; verdict 14 Dec 2026 (T-19): not feasible on our "
      "accounts, research test only with paid data (TRACE, $2,000 set-up + $2,000 a year; CDS licence price not public), "
      "the free index proxy is already catalogued as GZ2012-CREDIT-LEAD (coded, queued)",
      overlap=["GZ2012-CREDIT-LEAD", "AFLN2011-CONVARB"],
      also=[_p("J. Duarte, F. A. Longstaff, F. Yu", 2007,
               "Risk and return in fixed-income arbitrage: nickels in front of a steamroller?",
               "Review of Financial Studies 20(3)", "doi:10.1093/rfs/hhl026", "769-811"),
            _p("N. Kapadia, X. Pu", 2012, "Limited arbitrage between equity and credit markets",
               "Journal of Financial Economics 105(3)", "doi:10.1016/j.jfineco.2011.10.014", "542-564"),
            _p("J. Hilscher, J. M. Pollet, M. Wilson", 2015,
               "Are credit default swaps a sideshow? Evidence that information flows from equity to CDS markets",
               "Journal of Financial and Quantitative Analysis 50(3)", None, "543-567"),
            _p("W. R. Gebhardt, S. Hvidkjaer, B. Swaminathan", 2005,
               "Stock and bond market interaction: does momentum spill over?",
               "Journal of Financial Economics 75(3)", None, "651-690")],
      found_via="owner's backlog ticket T-19; RePEc/IDEAS abstracts",
      checked=True, basis="Yu 2006, Duarte, Longstaff & Yu 2007, Kapadia & Pu 2012 and Hilscher, Pollet & Wilson 2015 "
      "abstracts read 14 Dec 2026; Gebhardt et al. 2005 title only; the May 2005 GM/Ford episode from memory (unchecked)"),
]


def everything(library_catalog: List[dict]) -> List[dict]:
    """The full catalogue: HUNT entries plus the library entries brought up to the same fields. Placeholders in HUNT
    that mirror a library entry (source None) are merged into that entry."""
    lib = {e["id"]: e for e in library_catalog}
    out, seen = [], set()
    for h in HUNT:
        if h["source"] is None and h["id"] in lib:
            merged = normalise(lib[h["id"]])
            merged.update({k: h[k] for k in ("family", "grade", "grade_why", "account", "limits_fit", "turnover") if h.get(k)})
            out.append(merged)
        else:
            out.append(h)
        seen.add(h["id"])
    for e in library_catalog:
        if e["id"] not in seen:
            out.append(normalise(e))
    return out


_LIB_FIELDS = {
    "BLL1992-VMA": ("trend", "B", "replicated on the Dow 1897-1986 but later studies find the edge gone after costs (Sullivan, Timmermann & White 1999)"),
    "KS2018-3.15-CHANNEL": ("trend", "C", "practitioner rule; turtle-style track records only"),
    "BJ2002-HALLOWEEN": ("calendar", "B", "replicated across 37 markets in the source and later samples; JKP seasonality theme weak"),
    "AFP2012-RP": ("other", "B", "solid study; the long-only unlevered version is weaker"),
    "F2007-GTAA": ("trend", "C", "practitioner paper; one sample"),
    "A2012-GEM": ("momentum", "C", "practitioner paper (SSRN)"),
    "KS2018-4.1-SECTOR": ("momentum", "A", "industry momentum replicated"),
    "CA2009-RSI2": ("mean reversion", "C", "practitioner book"),
    "LS1988-TOM": ("calendar", "B", "replicated over 90 years in the source and abroad; may have weakened"),
    "KS2018-7.2-VIXBASIS": ("volatility", "B", "documented roll yield; futures only"),
    "KS2018-2-OPTIONS": ("other", "C", "describes payoffs"),
    "MOP2012-TSMOM": ("trend", "A", "replicated over a century and in many markets"),
    "MM2017-VOLMAN": ("volatility", "B", "debated: fails out of sample for many factors (Cederburg et al. 2020)"),
    "AHXZ2006-LOWVOL": ("volatility", "A", "low-risk theme replicated (JKP)"),
}


FIRST_CYCLE = {"tsmom": "H-061", "volmanaged": "H-062", "bll_ma": "H-063", "donchian": "H-064", "halloween": "H-065",
               "risk_parity": "H-066"}


def normalise(e: dict) -> dict:
    """A library entry with the hunt's fields filled in (library facts kept; only missing fields added)."""
    fam, grade, why = _LIB_FIELDS.get(e["id"], ("other", "C", "not graded"))
    out = dict(e)
    out.setdefault("family", fam)
    out.setdefault("grade", grade)
    out.setdefault("grade_why", why)
    out.setdefault("counterparty", "see hypothesis")
    out.setdefault("holding", "see rules")
    out.setdefault("rebalance", "see rules")
    out.setdefault("sizing", "see rules")
    out.setdefault("data_free", HAVE if "history.csv" in (e.get("data") or "") else e.get("data", ""))
    rep = dict(e.get("reported") or {})
    rep.setdefault("sample", "see source")
    rep.setdefault("out_of_sample", "not stated")
    out["reported"] = rep
    out.setdefault("risks", [COMMON_RISKS["decay"]])
    st = e.get("status", "")
    if st == "implemented" and e.get("module") in FIRST_CYCLE:
        out["status"] = st = f"already tested: research loop cycle 1, 12 Dec 2026 ({FIRST_CYCLE[e['module']]} dead)"
    out.setdefault("account", NO if st.startswith("out of scope") else LT)
    out.setdefault("limits_fit", "does NOT fit" if st.startswith("out of scope") else LONG_ONLY)
    out.setdefault("turnover", "medium")
    out.setdefault("found_via", "library (12 Dec 2026 build)")
    out.setdefault("also", e.get("also", []))
    out.setdefault("module", e.get("module"))
    out.setdefault("overlap", e.get("overlap", []))
    return out


def by_family(entries: List[dict]) -> Dict[str, Dict[str, int]]:
    out: Dict[str, Dict[str, int]] = {f: {g: 0 for g in GRADES} for f in FAMILIES}
    for e in entries:
        out[e["family"]][e["grade"]] += 1
    return out
