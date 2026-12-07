"""
ideas.py - the hypothesis cards of Financial Brain 72.0 and the intake of BOT 1's and BOT 2's committed research.

Every card starts from an economic observation, not an indicator, and answers the ten questions of the owner's spec.
Cards are written BEFORE any return of the strategy they describe is computed; they cite repository evidence only
(no invented data). Academic anomaly names are given as context ("known in the literature as ..."), not as proof.

Origins:
  BOT 3            claude-3's own hypothesis, from the approved inputs listed in DATA
  BOT 2 (Titan)    state/titan/questions.json (claude-2's research questions)
  BOT 2 (FB68)     Research/Methods notes and state/fb68/lessons.json (claude-2)
  BOT 1 (FD-691)   state/fb691/registry.json (claude-1's SPAC/shell registry)
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CREATED = "2026-12-07"

# What the lab can actually read, and what it cannot. A hypothesis that needs an unavailable input is not testable.
DATA = {
    "annual_fundamentals": {"available": True, "source": "SEC companyfacts, annual 10-K values, first filed, with filing dates (GitHub cache "
                            "fb631-sec: 1,929 FB40 universe filers; concepts of tools/factor_data.py + tools/fb63/research.C)"},
    "quarterly_fundamentals": {"available": True, "source": "the same companyfacts, 10-Q values with 80-100 day durations (Q4 is not reported "
                               "separately)"},
    "monthly_prices": {"available": True, "source": "FB40 monthly bars 2015-01..2026-11 (Alpaca SIP; delisted symbols where Alpaca maps them)"},
    "daily_bars": {"available": True, "source": "Alpaca SIP daily bars 2016-01..2026-11, Yahoo before 2016 (FB63.1 caches; never committed)"},
    "8k_items": {"available": True, "source": "EDGAR submissions: 8-K items with acceptance times (ownership forms, 424B2 and FWP dropped)"},
    "sic_sector": {"available": True, "source": "EDGAR SIC codes"},
    "spac_registry": {"available": True, "source": "BOT 1's FD-691 registry (state/fb691/registry.json): former shells, closing dates, shell values"},
    "treasury_yields": {"available": True, "source": "FRED DGS10 (public domain)"},
    "analyst_estimates": {"available": False, "source": "consensus earnings estimates are paid data (not bought: owner rule)"},
    "insider_transactions": {"available": False, "source": "EDGAR Form 4 is free but not parsed; ownership forms were dropped from the cached "
                             "submissions (a data requirement for BOT 1)"},
    "index_membership": {"available": False, "source": "no free point-in-time index membership history"},
    "supply_chain_links": {"available": False, "source": "BOT 2's Titan network documents today's links for one industry, not dated history"},
    "short_interest": {"available": False, "source": "not in any approved free source"},
    "historical_quotes": {"available": False, "source": "no stock-level NBBO history at universe scale (BOT 1's QuoteSimulator covers single orders)"},
}

Q = ("opportunity", "mechanism", "why_overlooked", "why_persist", "why_disappear", "qualifies", "observations", "horizon",
     "risks", "disproof")


def card(i, title, family, origin, data, overlap, a, sources=()):
    assert len(a) == 10
    return {"id": f"H72-{i:02d}", "title": title, "family": family, "origin": origin, "created": CREATED, "data_required": data,
            "known_overlap": overlap, "sources": list(sources), **dict(zip(Q, a))}


CARDS = [
    card(1, "Cash conversion inflection with weak price", "FUNDAMENTAL IMPROVEMENT", "BOT 2 (Titan Q1: improving fundamentals) + BOT 3",
         ["annual_fundamentals", "monthly_prices", "daily_bars"], ["accruals anomaly", "H-040 low accruals (dead)"],
         ["Firms whose operating cash flow per dollar of assets rose over the last fiscal year while their stock lagged the market.",
          "Cash flow is harder to manage than accrual earnings; a rise in cash conversion is real economic improvement. If investors "
          "anchor on reported EPS and on the stock's recent weakness, the improvement is priced slowly.",
          "Screens and headlines use EPS and price momentum; a cash-flow change sits in the cash-flow statement filed weeks later.",
          "Limited attention and the costs of holding unloved stocks; the information arrives once a year in the 10-K.",
          "If the market already prices cash conversion (it is a published anomaly) or if the improvement is working-capital noise.",
          "FB40 universe non-financial firms with two annual reports, positive operating cash flow this year.",
          "Change in OCF/assets year over year (top 30%), accruals (NI-OCF)/assets falling, 12-1 month return below the universe median.",
          "3 months (the information is annual; a quarter lets the market react without overlapping the next report).",
          "Working-capital timing (receivables collected early), one-off tax refunds, value-trap sectors in decline.",
          "Net-of-cost excess over the equal-weight universe not positive in development, or explained by value and quality exposure."],
         ["state/titan/questions.json n=1", "Research/Methods/Free cash flow can fall while revenue rises.md"]),
    card(2, "Earnings surprise drift without analyst forecasts", "EARNINGS EXPECTATIONS", "BOT 3",
         ["quarterly_fundamentals", "monthly_prices", "daily_bars"], ["post-earnings-announcement drift (well known)"],
         ["Stocks whose latest quarterly earnings beat the same quarter a year earlier by an unusual margin.",
          "Investors underreact to earnings news; a seasonal-random-walk surprise is a free proxy for 'better than expected'.",
          "Without consensus estimates the surprise is measured against last year, which many investors do not compute.",
          "Slow diffusion of information and limits to arbitrage in less-followed stocks.",
          "Widely documented and traded since the 1990s; likely arbitraged in liquid stocks.",
          "FB40 universe firms with at least 8 quarters of 10-Q net income.",
          "Standardised unexpected earnings: (NI_q - NI_q-4) / standard deviation of the last 8 such differences; top decile, filed in the last 2 months.",
          "1 month.", "Q4 is not reported separately (10-Q only), one-off items, small denominators.",
          "No positive excess in development after costs; a known factor, so novelty is low (a replication control)."]),
    card(3, "Buybacks funded by free cash flow", "CAPITAL ALLOCATION", "BOT 3",
         ["annual_fundamentals", "monthly_prices", "daily_bars"], ["net share issuance anomaly"],
         ["Companies shrinking their share count with buybacks they can pay for out of free cash flow, without levering up.",
          "Managers know their business best; repurchases funded internally signal confidence and discipline, while "
          "debt-funded or SBC-offsetting buybacks do not.",
          "Buyback headlines count dollars announced, not whether the share count fell or how it was funded.",
          "Investors discount announcements because many are never completed; the net-shrink test needs two annual reports.",
          "If buybacks mostly offset dilution or the signal is the known net-issuance factor.",
          "FB40 universe firms with share counts two years apart and a cash-flow statement.",
          "Shares outstanding down at least 2% year over year, buybacks <= free cash flow, liabilities/assets not up more than 5 points.",
          "3 months.", "Share counts per class (FB63.1 lesson), mature-company value exposure, leverage changes.",
          "No positive net excess in development, or the excess disappears against a size/value/quality regression."]),
    card(4, "Deleveraging with intact cash flow", "CAPITAL ALLOCATION", "BOT 3",
         ["annual_fundamentals", "monthly_prices", "daily_bars"], ["low leverage / distress anomalies"],
         ["Firms that paid down debt materially while operating cash flow held up.",
          "Lower leverage reduces distress risk; equity holders keep the gain, which the market may price late when investors "
          "still label the firm 'levered'.",
          "Credit improvement shows first in the balance sheet, not in earnings.",
          "Analysts and screens update leverage labels slowly.",
          "If deleveraging comes from asset sales of the best businesses or is forced by lenders.",
          "Non-financial FB40 universe firms with debt.",
          "(Debt)/assets down at least 5 points year over year, OCF > 0 and OCF/assets not falling.",
          "3 months.", "Asset sales, sector cycles (energy 2016-2017), rising-rate regimes.",
          "No positive net excess in development or a negative alpha after factors."]),
    card(5, "Price crash without fundamental damage", "TEMPORARY DISLOCATIONS", "BOT 3",
         ["annual_fundamentals", "8k_items", "monthly_prices", "daily_bars"], ["short-term reversal", "H-029 RSI reversion (dead, daily index)"],
         ["Stocks down 30% or more in three months while their latest reported business is still growing and generating cash and "
          "no distress filing has appeared.",
          "Forced or flow-driven selling (index changes, fund redemptions, sector panics) pushes prices below value; the reports say "
          "the business has not broken.",
          "Investors extrapolate the price fall and avoid catching falling knives; career risk discourages buying losers.",
          "Arbitrage capital is limited exactly when selling is forced.",
          "If the price fall anticipates bad news not yet filed (the market knows first).",
          "FB40 universe non-financial firms.",
          "3-month return <= -30%, latest annual revenue growth >= 0 and OCF > 0, no 8-K item 1.03/2.04/2.06/3.01/4.02 in 6 months.",
          "3 months.", "Value traps, fraud discovered later, continued sector collapse (2020, 2022).",
          "Net excess <= 0 in development, or no better than crashed stocks WITHOUT the fundamental filter (the filter adds nothing)."]),
    card(6, "Industry capital discipline", "INDUSTRY CAPITAL CYCLES", "BOT 3",
         ["annual_fundamentals", "sic_sector", "monthly_prices", "daily_bars"], ["asset-growth anomaly (industry level)"],
         ["Industries where companies collectively cut investment relative to their assets.",
          "Capital cycle: when an industry stops adding capacity, supply tightens and returns on capital recover; investors look at "
          "demand, not at the supply response.",
          "Industry capex is the sum of many filings; nobody adds it up in time.",
          "The cycle is slow (years) and investors chase the industries that are investing the most.",
          "If capex cuts mean the industry is dying (secular decline).",
          "SIC two-digit industries with at least 5 universe firms.",
          "Aggregate capex/assets change over the last fiscal year in the bottom third of industries; hold every universe firm in them.",
          "6 months.", "Energy and materials dominate the low-capex group; commodity prices drive returns.",
          "No positive net excess, or the excess is entirely one sector's commodity cycle."]),
    card(7, "Customer-supplier spillover", "INDUSTRY CAPITAL CYCLES", "BOT 2 (Titan Q5: semiconductor network) + BOT 3",
         ["supply_chain_links", "annual_fundamentals", "monthly_prices"], ["customer momentum"],
         ["Suppliers react with a lag to news about their large customers.", "Limited attention to economic links.",
          "Links are buried in 10-K customer disclosures.", "Attention constraints.", "Machine reading of links.",
          "Firms with disclosed major customers.", "Customer's last-month return predicts supplier's next-month return.",
          "1 month.", "Mis-mapped links.", "No lead-lag after costs."], ["state/titan/questions.json n=5"]),
    card(8, "Industry-relative cheap quality", "QUALITY AND VALUATION", "BOT 3",
         ["annual_fundamentals", "sic_sector", "monthly_prices", "daily_bars"], ["value", "quality", "H-040 quality+value+FCF (dead)"],
         ["Financially strong firms that are cheap relative to their own industry.",
          "Investors extrapolate industry gloom to every member; strong balance sheets survive and re-rate.",
          "Screens compare across the market, where whole industries look cheap.", "Industry rotation is slow.",
          "Duplicates the dead H-040 family within industries.", "Non-financial FB40 firms in industries with 5+ members.",
          "FCF yield top 30% within SIC2, GP/A >= industry median, leverage <= industry median.", "3 months.",
          "Value factor drawdowns (2018-2020).", "No excess beyond the value and quality factors."]),
    card(9, "Low leverage after rate shocks", "MARKET REGIMES", "BOT 2 (Titan Q2/Q3: rates and credit) + BOT 3",
         ["annual_fundamentals", "treasury_yields", "monthly_prices"], ["leverage", "duration"],
         ["Low-leverage firms beat high-leverage firms after a sharp rise in long yields.",
          "Refinancing costs hit levered firms first.", "Regime changes are rare and noticed late.",
          "Rate shocks are rare.", "Hedged or fixed-rate debt makes leverage irrelevant.",
          "Non-financial firms.", "Spread low-minus-high leverage tercile, in months after DGS10 rose > 1 point in 12 months.",
          "1 month.", "Few independent episodes (2018, 2022).",
          "No difference between regimes."], ["state/titan/questions.json n=2,3"]),
    card(10, "Dividend initiation or resumption", "EVENT-DRIVEN RESEARCH", "BOT 3",
          ["annual_fundamentals", "monthly_prices", "daily_bars"], ["dividend initiation drift"],
          ["Companies that start (or restart) paying dividends.",
           "A dividend commits cash every year; boards start one only when they expect durable cash flow (signalling).",
           "The first dividend is a small yield and gets little attention.", "Signalling is costly to fake.",
           "If initiations are timed to the cycle peak.", "Universe firms with two prior years of no dividends.",
           "PaymentsOfDividends > 0 in the latest fiscal year and zero or absent in the two before.", "3 months.",
           "Few events per year; sector clustering.", "No positive net excess in development."]),
    card(11, "Weekly reversal in liquid stocks without news", "MARKET MICROSTRUCTURE", "BOT 3",
          ["daily_bars", "8k_items"], ["short-term reversal (well known)", "H-022 gap fade (dead)", "H-029 RSI reversion (dead)"],
          ["Liquid stocks that fell the most in a week without any company filing.",
           "Liquidity providers demand a premium to absorb non-information selling; prices bounce back.",
           "It looks like information to most investors.", "Market makers need compensation.",
           "Spreads and electronic market making have shrunk the premium.", "The 500 most traded universe stocks.",
           "Bottom decile 5-day return, no 8-K in the window; buy next open, sell next week's open.", "1 week.",
           "Costs dominate; crashes cluster.", "Net-of-cost excess <= 0 (the execution test decides it)."]),
    card(12, "Deep pessimism with turning margins", "CONTRARIAN RESEARCH", "BOT 3",
          ["annual_fundamentals", "monthly_prices", "daily_bars"], ["long-term reversal", "value"],
          ["Stocks in the worst fifth over 12 months whose gross margin and revenue growth already turned up.",
           "Investors extrapolate bad news; the latest 10-K shows the turn before sentiment does.",
           "Losers are avoided; the turn is in one annual report.", "Career risk.",
           "If margins recover only temporarily.", "Non-financial FB40 firms.",
           "12-1 month return bottom 20%, gross margin up year over year, revenue growth higher than the year before.",
           "3 months.", "Overlaps H72-05; value traps.", "No positive net excess; or identical holdings to H72-05."]),
    card(13, "Stock compensation blind spot", "CAPITAL ALLOCATION", "BOT 3",
          ["annual_fundamentals", "monthly_prices", "daily_bars"], ["dilution", "accruals"],
          ["Firms paying the most in stock compensation relative to revenue underperform.",
           "Adjusted earnings exclude SBC; investors who use them understate costs and dilution.",
           "Company-defined 'adjusted EPS' is the headline.", "Framing persists.", "If SBC buys real talent and growth.",
           "Universe firms reporting SBC.", "SBC/revenue top decile (an avoid list).", "3 months.",
           "Tech concentration; growth-factor exposure.", "Top-SBC decile does not trail the universe."]),
    card(14, "Persistent cash conversion with clean working capital", "FUNDAMENTAL IMPROVEMENT", "Revision of H72-01 (critique)",
          ["annual_fundamentals", "monthly_prices", "daily_bars"], ["accruals anomaly"],
          ["Firms whose OCF/assets improved two years running while receivables and inventory did not grow faster than revenue.",
           "Removes the working-capital objection to H72-01: the improvement is in the business, not in the timing of collections.",
           "As H72-01.", "As H72-01.", "As H72-01.", "As H72-01 with three annual reports.",
           "OCF/assets up in each of the last two fiscal years, (receivables+inventory)/revenue not up, 12-1 return below median.",
           "3 months.", "Fewer qualifying firms.", "As H72-01, tested on data not used to design it."]),
    card(15, "Post-shell-merger structural drag (SPACs and reverse mergers)", "EVENT-DRIVEN RESEARCH", "BOT 1 (FD-691 SPAC registry) + BOT 3",
          ["spac_registry", "monthly_prices", "daily_bars"], ["IPO underperformance"],
          ["Companies that listed by merging into a shell (a SPAC or another reverse merger) trail the market in their first two years.",
           "Sponsor promote, warrants and earnouts dilute holders; projections in SPAC deals are not bound by IPO liability rules, so "
           "valuations are set on optimistic forecasts.",
           "Retail enthusiasm and thin coverage after closing.", "Structural dilution unwinds over the lock-up and earnout periods.",
           "If the 2021 boom is the whole effect (one cohort).",
           "Former shells of kind 'combined' in BOT 1's registry (8-K 5.06 or rename evidence), months 4-24 after closing, in the FB40 universe.",
           "Membership in that window (an avoid list); compared with the equal-weight universe.", "1 month (monthly membership).",
           "One boom-and-bust cohort; tiny development sample.", "No underperformance over the evaluation window."],
          ["state/fb691/registry.json"]),
    card(16, "Insider buying clusters", "CAPITAL ALLOCATION", "BOT 3",
          ["insider_transactions", "monthly_prices"], ["insider trading anomaly"],
          ["Several insiders buying shares with their own money in a short window.", "Insiders know more.",
           "Form 4 data is noisy.", "Legal limits on insider trading keep it rare.", "If buys are token purchases.",
           "Universe firms.", "Two or more open-market insider purchases in 30 days.", "3 months.", "Parsing errors.",
           "No excess return."]),
    card(17, "Index deletion rebound", "TEMPORARY DISLOCATIONS", "BOT 3",
          ["index_membership", "monthly_prices"], ["index effects"],
          ["Stocks deleted from a major index rebound after forced selling.", "Index funds must sell regardless of value.",
           "Known to practitioners.", "Forced flows.", "Pre-positioning by arbitrageurs.", "Deleted stocks.",
           "Deletion date.", "3 months.", "No dated membership history.", "No rebound."]),
    card(18, "Revenue growth without cash", "FUNDAMENTAL IMPROVEMENT", "BOT 2 (FB68 method note: Free cash flow can fall while revenue rises)",
          ["annual_fundamentals", "monthly_prices", "daily_bars"], ["accruals", "asset growth"],
          ["Fast-growing firms whose free cash flow fell trail the market (low-quality growth).",
           "Growth bought with working capital or capex does not produce owner cash.", "Investors reward revenue growth.",
           "Growth narratives persist.", "If investment is genuinely productive.", "Universe firms.",
           "Revenue growth top third and FCF/assets down (an avoid list; the mirror of H72-01).", "3 months.",
           "Growth-factor exposure.", "No underperformance."], ["Research/Methods/Free cash flow can fall while revenue rises.md"]),
    card(19, "Expectation gap versus analyst consensus", "EARNINGS EXPECTATIONS", "BOT 3",
          ["analyst_estimates", "monthly_prices"], ["earnings revisions"],
          ["Results far above consensus expectations.", "Analysts revise slowly.", "Anchoring.", "Herding.",
           "Better data vendors.", "Covered firms.", "Actual minus consensus EPS.", "1 month.", "Needs paid data.",
           "No drift."]),
]


def by_id() -> dict:
    return {c["id"]: c for c in CARDS}


def intake() -> dict:
    """What BOT 1 and BOT 2 have committed that the cards draw on (read-only; files only, no messages invented)."""
    out = {}
    q = ROOT / "state" / "titan" / "questions.json"
    if q.exists():
        qs = json.loads(q.read_text()).get("questions") or []
        out["bot2_titan_questions"] = [{"n": x.get("n"), "question": x.get("question")} for x in qs]
    m = ROOT / "Research" / "Methods"
    if m.exists():
        out["bot2_fb68_method_notes"] = sorted(p.name for p in m.glob("*.md"))
    r = ROOT / "state" / "fb691" / "registry.json"
    if r.exists():
        reg = json.loads(r.read_text())
        ent = reg.get("entries") or []
        out["bot1_fd691_registry"] = {"former_shells": len(ent), "with_closing_date": sum(1 for e in ent if e.get("merger_date"))}
    h = ROOT / "state" / "fb691" / "handoff.json"
    if h.exists():
        c = json.loads(h.read_text()).get("contract") or {}
        out["bot1_fd691_contract"] = {"id": c.get("id"), "version": c.get("version"), "availability_rules": c.get("availability_rules")}
    return out


def testable(c: dict) -> tuple:
    missing = [d for d in c["data_required"] if not DATA.get(d, {}).get("available")]
    return (not missing, missing)
