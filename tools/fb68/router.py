"""
The research router (FB68 Part 14): which analytical methods fit a company and a question, and which do not.

classify(sic, flags)  -> a research profile: the metric families to compute, the ones to avoid and why, the method notes
plan(question)        -> a decomposed research plan: entities, historical cutoff, intents, steps, metrics, methods to avoid

Profiles follow SEC SIC codes (the code the company itself registers) and are corrected by data: a biotech whose revenue
is under 1% of its operating expenses is routed as pre-revenue whatever its SIC says. The router decides methods only; it
never decides an investment.
"""
from __future__ import annotations

import re
from typing import Optional

PROFILES = {
    "BANK": {"families": ["bank", "payout"], "avoid": {"gross_margin": "banks have no cost of goods; revenue is interest and fees",
                                                       "debt_to_ebitda": "deposits and borrowings are a bank's raw material, not leverage in the industrial sense",
                                                       "ev_to_ebitda": "enterprise value is not defined for a deposit-funded balance sheet"},
             "methods": ["Banks are analysed through net interest income, credit losses and capital, not revenue and margins"], "sector": "financials"},
    "INSURER": {"families": ["insurer", "payout"], "avoid": {"gross_margin": "insurers price risk; the cost of claims is known only later",
                                                             "debt_to_ebitda": "claim reserves, not debt, are an insurer's main liability"},
                "methods": ["Insurers are analysed through underwriting results and reserves, not margins on revenue"], "sector": "financials"},
    "REIT": {"families": ["reit", "leverage"], "avoid": {"net_margin": "real estate depreciation makes net income understate cash earnings",
                                                         "pe_ratio": "use price / FFO; depreciation of property is not an economic cost in the same way",
                                                         "dividend_payout": "a REIT pays out more than its net income by design; payout is measured against FFO"},
             "methods": ["A REIT's earnings are measured as funds from operations, not net income"], "sector": "real-estate"},
    "UTILITY": {"families": ["margins", "growth", "leverage", "capital_intensity", "payout", "utility"],
                "avoid": {"leverage_vs_all_companies": "compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies"},
                "methods": ["Utility leverage is judged against the rate base and cash flow, not against industrial companies"], "sector": "utilities"},
    "MIDSTREAM": {"families": ["margins", "growth", "leverage", "capital_intensity", "payout"], "avoid": {},
                  "methods": ["Utility leverage is judged against the rate base and cash flow, not against industrial companies"], "sector": "energy"},
    "PRE_REVENUE_BIOTECH": {"families": ["runway", "rnd", "leverage"], "avoid": {"net_margin": "revenue is zero or negligible: a margin divides by nothing",
                                                                                   "revenue_growth": "growth from a near-zero base says nothing",
                                                                                   "pe_ratio": "losses: a price / earnings ratio is undefined"},
                            "methods": ["A pre-revenue company is analysed by cash runway, burn and dilution, not by margins"], "sector": "health-care"},
    "BIOPHARMA": {"families": ["margins", "growth", "rnd", "leverage", "payout"], "avoid": {},
                  "methods": ["A pre-revenue company is analysed by cash runway, burn and dilution, not by margins"], "sector": "health-care"},
    "HEALTH_CARE": {"families": ["margins", "growth", "rnd", "leverage", "capital_intensity"], "avoid": {}, "methods": [], "sector": "health-care"},
    "SEMICONDUCTOR": {"families": ["margins", "growth", "rnd", "capital_intensity", "working_capital", "leverage"], "avoid": {},
                      "methods": ["Semiconductor results swing with the inventory cycle, so margins are read over a cycle"], "sector": "information-technology"},
    "SOFTWARE_INTERNET": {"families": ["margins", "growth", "rnd", "leverage"], "avoid": {},
                          "methods": ["Share classes change who controls a company but not how its earnings are divided"], "sector": "information-technology"},
    "ENERGY_PRODUCER": {"families": ["margins", "growth", "leverage", "capital_intensity", "payout"], "avoid": {},
                        "methods": ["An oil producer's cash flow follows the commodity price, so leverage is tested at low prices"], "sector": "energy"},
    "INDUSTRIAL": {"families": ["margins", "growth", "leverage", "working_capital", "capital_intensity"], "avoid": {},
                   "methods": ["Order backlog and working capital show an industrial cycle before revenue does"], "sector": "industrials"},
    "MATERIALS": {"families": ["margins", "growth", "leverage", "capital_intensity", "working_capital"], "avoid": {},
                  "methods": ["An oil producer's cash flow follows the commodity price, so leverage is tested at low prices"], "sector": "materials"},
    "CONSUMER_STAPLES": {"families": ["margins", "growth", "working_capital", "payout", "leverage"], "avoid": {},
                         "methods": ["Gross margin and inventory turns show a consumer company's pricing power"], "sector": "consumer-staples"},
    "CONSUMER_DISCRETIONARY": {"families": ["margins", "growth", "working_capital", "leverage"], "avoid": {},
                               "methods": ["Gross margin and inventory turns show a consumer company's pricing power"], "sector": "consumer-discretionary"},
    "COMMUNICATION": {"families": ["margins", "growth", "capital_intensity", "leverage", "payout"], "avoid": {},
                      "methods": ["Share classes change who controls a company but not how its earnings are divided"], "sector": "communication-services"},
    "GENERAL": {"families": ["margins", "growth", "leverage", "capital_intensity"], "avoid": {}, "methods": [], "sector": None},
}

SIC_RULES = [  # (lo, hi, profile), first match wins
    (6020, 6029, "BANK"), (6035, 6036, "BANK"), (6110, 6111, "BANK"), (6712, 6712, "BANK"),
    (6311, 6399, "INSURER"), (6798, 6798, "REIT"), (6500, 6553, "REIT"),
    (4911, 4911, "UTILITY"), (4931, 4932, "UTILITY"), (4939, 4941, "UTILITY"), (4923, 4924, "UTILITY"), (4950, 4991, "UTILITY"),
    (4922, 4922, "MIDSTREAM"), (4610, 4619, "MIDSTREAM"),
    (2833, 2836, "BIOPHARMA"), (8731, 8731, "BIOPHARMA"), (8000, 8099, "HEALTH_CARE"), (3841, 3851, "HEALTH_CARE"), (5047, 5047, "HEALTH_CARE"),
    (5122, 5122, "HEALTH_CARE"), (6324, 6324, "HEALTH_CARE"),
    (3674, 3674, "SEMICONDUCTOR"), (7370, 7379, "SOFTWARE_INTERNET"), (3570, 3579, "SOFTWARE_INTERNET"),
    (1300, 1389, "ENERGY_PRODUCER"), (2910, 2911, "ENERGY_PRODUCER"),
    (1000, 1099, "MATERIALS"), (1400, 1499, "MATERIALS"), (2600, 2699, "MATERIALS"), (2800, 2829, "MATERIALS"), (2860, 2899, "MATERIALS"),
    (3300, 3399, "MATERIALS"),
    (2000, 2099, "CONSUMER_STAPLES"), (2100, 2199, "CONSUMER_STAPLES"), (2840, 2844, "CONSUMER_STAPLES"), (5400, 5499, "CONSUMER_STAPLES"),
    (5331, 5331, "CONSUMER_STAPLES"), (5900, 5912, "CONSUMER_STAPLES"),
    (2300, 2399, "CONSUMER_DISCRETIONARY"), (3140, 3149, "CONSUMER_DISCRETIONARY"), (3020, 3021, "CONSUMER_DISCRETIONARY"), (3940, 3949, "CONSUMER_DISCRETIONARY"), (3711, 3711, "CONSUMER_DISCRETIONARY"), (5000, 5399, "CONSUMER_DISCRETIONARY"),
    (5500, 5899, "CONSUMER_DISCRETIONARY"), (5940, 5999, "CONSUMER_DISCRETIONARY"), (7000, 7099, "CONSUMER_DISCRETIONARY"), (5200, 5299, "CONSUMER_DISCRETIONARY"),
    (4800, 4899, "COMMUNICATION"), (2700, 2799, "COMMUNICATION"), (7800, 7899, "COMMUNICATION"),
    (3400, 3599, "INDUSTRIAL"), (3600, 3699, "INDUSTRIAL"), (3700, 3799, "INDUSTRIAL"), (3800, 3899, "INDUSTRIAL"), (1500, 1799, "INDUSTRIAL"),
    (4000, 4799, "INDUSTRIAL"), (8700, 8748, "INDUSTRIAL"),
]


def classify(sic, flags: Optional[dict] = None) -> dict:
    flags = flags or {}
    try:
        s = int(sic)
    except (TypeError, ValueError):
        s = None
    prof = "GENERAL"
    for lo, hi, p in SIC_RULES:
        if s is not None and lo <= s <= hi:
            prof = p
            break
    reasons = [f"SIC {sic} -> {prof}"]
    if prof in ("BIOPHARMA", "GENERAL", "SOFTWARE_INTERNET", "INDUSTRIAL") and flags.get("revenue_meaningful") is False:
        prof = "PRE_REVENUE_BIOTECH" if prof in ("BIOPHARMA", "GENERAL") else prof
        reasons.append("revenue is zero or under 1% of operating expenses: routed to cash runway and burn")
    p = dict(PROFILES[prof])
    if flags.get("revenue_meaningful") is False and "margins" in p["families"]:
        p["families"] = [f for f in p["families"] if f not in ("margins", "growth")] + ["runway"]
        p["avoid"] = {**p["avoid"], "margins": "revenue is zero or negligible"}
        reasons.append("margins and growth replaced by runway")
    return {"profile": prof, **p, "reasons": reasons}


# ------------------------------------------------------------------------------------------------ questions
INTENTS = [
    ("FCF_BRIDGE", r"free cash flow|fcf", "Why free cash flow moved: operating cash flow, capital expenditure, working capital, one-offs",
     ["revenue", "operating_cash_flow", "capital_expenditure", "free_cash_flow", "receivable_days", "inventory_days", "net_income"],
     ["compare compatible fiscal years only", "split the change into operating cash flow and capex", "look for working-capital build (receivables, inventory)",
      "check sector accounting (capitalised costs, leases)", "separate what the filings show from hypotheses"]),
    ("LEVERAGE_BY_SECTOR", r"debt|leverage|levered|borrow", "Is the debt load normal for this kind of business?",
     ["total_debt", "debt_to_ebitda", "interest_coverage", "ocf_to_debt", "capex_to_da"],
     ["identify the business model (regulated, cyclical, growth)", "compare with the sector, not with all companies",
      "test cash-flow stability and interest cover", "check refinancing exposure (current debt)"]),
    ("BANK_HEALTH", r"\bbank|deposit|loan book|net interest", "Bank condition: earnings, credit, funding, capital",
     ["net_interest_income", "provision_for_credit_losses", "loans_to_deposits", "equity_to_assets", "efficiency_ratio", "htm_unrealized_loss_to_equity", "roe"],
     ["net interest income and its trend", "credit costs (provision / loans)", "funding (deposits, loans / deposits)", "capital (equity / assets; CET1 is not in XBRL)",
      "unrealised losses on held-to-maturity securities"]),
    ("INSURER_UNDERWRITING", r"insur|underwrit|combined ratio|premium", "Underwriting profit and reserves",
     ["premiums_earned", "loss_ratio", "combined_ratio_approx", "investment_income", "claim_reserves_to_equity"],
     ["loss ratio and expense ratio", "combined ratio below or above 100%", "investment income on the float", "reserve size against equity"]),
    ("REIT_EARNINGS", r"\breit|ffo|funds from operations|property|real estate", "Real-estate earnings and leverage",
     ["ffo", "ffo_per_share", "dividends_to_ffo", "debt_to_real_estate_gross", "interest_coverage"],
     ["compute FFO from net income, real estate depreciation and gains on sale", "payout against FFO", "debt against property at cost"]),
    ("PRE_REVENUE", r"pre-revenue|pre revenue|no revenue|zero revenue|cash burn|runway|biotech", "A company without meaningful revenue",
     ["cash_and_short_investments", "operating_cash_burn", "runway_years", "share_count_growth", "rnd_expense"],
     ["do not compute revenue margins", "cash runway = cash / burn", "dilution from equity raises", "R&D as the main use of cash"]),
    ("SHARE_STRUCTURE", r"share class|class a|class b|diluted|weighted.average|shares outstanding|share count|dual.class|voting",
     "Which share count to use",
     ["shares_outstanding_cover"], ["weighted-average shares for per-share earnings", "period-end count for market value",
                                    "add every economic class; voting rights do not change the count", "diluted counts add options, warrants and convertibles"]),
    ("STALE_DATA", r"stale|out of date|missing year|truncat|concept", "Are the statements current?",
     [], ["latest fiscal year vs the latest 10-K filed", "revenue concept changes", "zero values picked over real ones"]),
    ("RATE_SHOCK", r"interest.rate|rate (rise|hike|change|shock)|rates rose|fed fund", "Cross-sector effects of a rate change",
     ["interest_coverage", "debt_to_ebitda", "net_interest_income", "htm_unrealized_loss_to_equity"],
     ["banks: margin and unrealised securities losses", "utilities and REITs: refinancing and valuation", "growth companies: discount rate"]),
    ("WHY_REJECTED", r"reject|no trade|why did the (cio|brain)|approved (zero|no)", "Why the CIO refused",
     [], ["read the sealed decision record; never re-decide", "name the decisive gate and its evidence", "keep the original decision"]),
    ("THESIS_EVIDENCE", r"thesis|evidence for|support(s|ing)? the", "Evidence for a historical thesis",
     ["revenue_growth", "net_margin", "free_cash_flow"], ["retrieve only what was public before the cutoff", "list supporting and contradicting evidence"]),
    ("COMPARE_PEERS", r"compare|versus|\bvs\b", "Compare companies in one industry",
     ["revenue_growth", "gross_margin", "operating_margin", "rnd_to_revenue", "capex_to_revenue"],
     ["same fiscal-year basis", "same accounting measure for both", "sector-appropriate metrics only"]),
]
SECTOR_WORDS = {"bank": "BANK", "regional bank": "BANK", "insurer": "INSURER", "insurance": "INSURER", "reit": "REIT", "utility": "UTILITY",
                "utilities": "UTILITY", "biotech": "PRE_REVENUE_BIOTECH", "semiconductor": "SEMICONDUCTOR", "chip": "SEMICONDUCTOR",
                "oil": "ENERGY_PRODUCER", "energy": "ENERGY_PRODUCER", "growth compan": "SOFTWARE_INTERNET"}


def plan(question: str, entities: Optional[list] = None) -> dict:
    q = question.lower()
    m = re.search(r"\b(as of|in|from|at the end of|before)\s+((19|20)\d\d)(-\d\d-\d\d)?", q)
    cutoff = (m.group(2) + (m.group(4) or "-12-31")) if m else None
    intents = [(n, t, mets, steps) for n, rx, t, mets, steps in INTENTS if re.search(rx, q)]
    profiles = sorted({p for w, p in SECTOR_WORDS.items() if w in q})
    avoid = {}
    for p in profiles:
        avoid.update(PROFILES[p]["avoid"])
    steps = ["identify the company and the security on the date (CIK, ticker valid then)"]
    if cutoff:
        steps.append(f"use only information public on or before {cutoff} (EDGAR acceptance time; notes by their own date)")
    for _, _, _, st in intents:
        steps += [s for s in st if s not in steps]
    steps.append("separate observations (filed numbers) from hypotheses; name what would invalidate the conclusion")
    return {"question": question, "historical_cutoff": cutoff, "intents": [n for n, *_ in intents] or ["GENERAL"],
            "titles": [t for _, t, _, _ in intents], "profiles": profiles,
            "metrics": sorted({x for _, _, mets, _ in intents for x in mets}), "avoid": avoid, "steps": steps,
            "methods": sorted({mm for p in profiles for mm in PROFILES[p]["methods"]}), "entities": entities or []}
