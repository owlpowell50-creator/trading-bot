"""
Sector research notes (FB68 Part 7): one per GICS-style sector, linking every company note in it, with a peer table
computed from the company index, the FB64 record for the sector, and the data limits the registry found. The framework
text (what drives the sector and which measures fit) is written by BOT 2; every number is computed.

    python -m tools.fb68 sectors
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from statistics import median

from . import notes as N

ROOT = N.ROOT
OUT = ROOT / "Research" / "Sectors"

FRAME = {
    "information-technology": ("Technology companies are valued on growth and on the margins that scale brings, but the sector mixes very "
                               "different economics: software with near-zero marginal cost, chip makers with multi-billion-dollar plants and an inventory "
                               "cycle, hardware makers with thin margins. Research spending is the main investment and is expensed, so reported earnings "
                               "understate investment.", ["gross margin over a cycle", "R&D / revenue", "capex / revenue (manufacturers)", "free cash flow conversion",
                                                          "inventory days (hardware and chips)", "share-based compensation"],
                               ["Semiconductor results swing with the inventory cycle, so margins are read over a cycle", "Free cash flow can fall while revenue rises"]),
    "health-care": ("Health care spans pre-revenue biotechs that live on financing, large pharmaceutical companies whose value depends on patents "
                    "and pipelines, hospital operators and device makers with industrial economics. Approval and reimbursement decisions are binary "
                    "events no filing ratio can forecast.", ["cash runway and burn (pre-revenue)", "R&D / revenue", "gross margin (products)",
                                                             "revenue concentration and patent expiries (text)", "leverage for operators"],
                    ["A pre-revenue company is analysed by cash runway, burn and dilution, not by margins", "A revenue concept the shared map does not know makes the latest year look years old"]),
    "financials": ("Banks and insurers are balance sheets: a bank earns a spread and bears credit and interest-rate risk, an insurer is paid "
                   "first and learns its costs later. Revenue, gross margin and debt / EBITDA do not apply. The FB64 decision engine excluded the "
                   "sector because it has no bank or insurer metrics; the measures here are research knowledge, not a validated decision method.",
                   ["net interest income, provision / loans, loans / deposits, equity / assets, efficiency (banks)",
                    "loss, expense and combined ratios, investment income, reserves / equity (insurers)", "unrealised securities losses against equity"],
                   ["Banks are analysed through net interest income, credit losses and capital, not revenue and margins",
                    "Insurers are analysed through underwriting results and reserves, not margins on revenue", "Interest-rate changes reach every sector through a different channel"]),
    "energy": ("Producers sell at prices they do not set; cash flow follows oil and gas prices while reserves deplete and must be replaced. "
               "Refiners earn a margin between crude and products; pipelines earn fees. Leverage must be judged at low commodity prices.",
               ["operating cash flow through the cycle", "capex / operating cash flow", "debt / EBITDA at trough prices", "hedging in revenue"],
               ["An oil producer's cash flow follows the commodity price, so leverage is tested at low prices",
                "Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income"]),
    "industrials": ("Machinery, aerospace, transport and building products: operating leverage on fixed plants, order cycles that lead revenue, "
                    "working capital that swells in a slowdown, and long service contracts.", ["orders and remaining performance obligations",
                                                                                                "inventory and receivable days", "operating margin through the cycle", "capex / depreciation"],
                    ["Order backlog and working capital show an industrial cycle before revenue does", "Free cash flow can fall while revenue rises"]),
    "consumer-discretionary": ("Retailers, restaurants, autos, apparel and leisure depend on household spending that falls in downturns. Pricing "
                               "power shows in gross margin; inventory shows whether goods are selling.", ["gross margin", "inventory days",
                                                                                                         "same-store sales (text)", "leverage including leases"],
                               ["Gross margin and inventory turns show a consumer company's pricing power"]),
    "consumer-staples": ("Food, beverages, household goods and grocers sell necessities: steadier demand, pricing power tested by input-cost "
                         "inflation, and taxes collected on sales that can sit inside or outside revenue.", ["gross margin stability", "inventory days",
                                                                                                             "dividend payout", "excise taxes in revenue"],
                         ["Gross margin and inventory turns show a consumer company's pricing power",
                          "Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income"]),
    "utilities": ("Regulated electric, gas and water utilities earn an allowed return on a rate base that grows with their capital spending. "
                  "They carry high debt by design against stable, regulated cash flows; the risks are regulatory decisions, refinancing costs and "
                  "disallowed costs. Pipelines registered under utility codes are routed as midstream.", ["debt / EBITDA and interest cover against "
                                                                                                          "utility peers", "operating cash flow / debt", "capex / depreciation (rate base growth)",
                                                                                                          "dividend payout", "rate base and allowed ROE (text, not XBRL)"],
                  ["Utility leverage is judged against the rate base and cash flow, not against industrial companies", "Interest-rate changes reach every sector through a different channel"]),
    "real-estate": ("REITs own property and must distribute most of their taxable income. Depreciation makes net income understate earnings, so "
                    "the sector reports funds from operations; leverage and refinancing drive the risk. The FB64 decision engine excluded REITs.",
                    ["FFO and FFO per share", "dividends / FFO", "debt / real estate at cost", "debt / EBITDA", "occupancy (text, not XBRL)"],
                    ["A REIT's earnings are measured as funds from operations, not net income", "Interest-rate changes reach every sector through a different channel"]),
    "materials": ("Chemicals, metals, mining and paper sell near-commodities with cyclical prices and high fixed costs, so margins and cash flow "
                  "swing with the cycle and capital intensity is high.", ["gross margin through the cycle", "capex / operating cash flow", "leverage at "
                                                                                                                                             "trough earnings", "inventory days"],
                  ["An oil producer's cash flow follows the commodity price, so leverage is tested at low prices", "Free cash flow can fall while revenue rises"]),
    "communication-services": ("Advertising platforms, media and telecom networks: platforms have high margins and little debt, networks have heavy "
                               "capital spending and debt, and several companies have multiple share classes that separate votes from economics.",
                               ["operating margin", "capex / revenue (networks)", "debt / EBITDA (networks)", "share classes and the count for market value"],
                               ["Share classes change who controls a company but not how its earnings are divided", "Interest-rate changes reach every sector through a different channel"]),
}
SECTOR_NAME = {k: v.replace(" sector research", "") for k, v in N.SECTOR_NOTE.items()}
FB64_SECTOR = {"information-technology": "Information Technology", "health-care": "Health Care", "energy": "Energy", "industrials": "Industrials",
               "consumer-discretionary": "Consumer Discretionary", "consumer-staples": "Consumer Staples", "utilities": "Utilities", "materials": "Materials",
               "communication-services": "Communication Services"}
SHOW = {"BANK": ["net_interest_income", "loans_to_deposits", "equity_to_assets", "efficiency_ratio", "roe"],
        "INSURER": ["premiums_earned", "loss_ratio", "combined_ratio_approx", "investment_income"],
        "REIT": ["ffo", "ffo_per_share", "dividends_to_ffo", "debt_to_ebitda"],
        "PRE_REVENUE_BIOTECH": ["cash_and_short_investments", "operating_cash_burn", "runway_years"],
        "UTILITY": ["revenue", "debt_to_ebitda", "interest_coverage", "ocf_to_debt", "capex_to_da"]}
DEFAULT = ["revenue", "revenue_growth", "gross_margin", "net_margin", "debt_to_ebitda"]


# Cross-domain connections (FB68 Part 9): each target note holds evidence for the reason given; a missing note is skipped.
FX_T = "A stronger dollar reaches a multinational through cash, revenue and transaction gains, each reported separately"
FI_T = "A bond portfolio's loss from a rise in yields is about its duration times the change in yield"
DV_T = "Derivative gains and losses are hedging results, so they are read beside the exposure they offset"
RS_T = "Position size is set by the risk budget and the distance to the stop, not by conviction"
YC_T = "The yield curve inverted before each recession since 2000, and the date of a recession is known only months later"
RATES = "Interest-rate changes reach every sector through a different channel"
CONNECT = {
    "utilities": [(RATES, "interest-rate risk: refinancing cost before rate relief, interest cover of AEP and Duke"),
                  ("Utility leverage is judged against the rate base and cash flow, not against industrial companies", "credit analysis, regulated returns and debt capacity against utility peers"),
                  ("Free cash flow can fall while revenue rises", "Duke, Southern and AEP: revenue up 5-11% in 2025 while higher capital spending pushed free cash flow down"),
                  (DV_T, "fuel and power hedges: AEP's derivative result swung from a gain in 2022 to a loss in 2023"),
                  (FI_T, "how far bond values fell when 10-year yields rose about 2 points in 2022, the rise utilities refinance into"),
                  ("Lesson - sector methods - an industrial leverage threshold misjudges a regulated utility", "the FB64 failure: 7 of 9 utility cases flagged on an industrial threshold"),
                  ("Demo 2 - Utility leverage against the right peers (Southern Co)", "a worked example against utility medians")],
    "health-care": [("A pre-revenue company is analysed by cash runway, burn and dilution, not by margins", "cash burn, R&D, financing and dilution for clinical-stage companies"),
                    ("Lesson - pre-revenue analysis - a company without revenue needs runway, burn and dilution, not margins", "zero-revenue analysis: the Insmed engine crash and its replay"),
                    ("Demo 1 - Pre-revenue biotech without revenue ratios (Insmed 2017)", "runway computed as of a historical date"),
                    ("Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income", "hospital patient-service revenue and the provision for bad debts"),
                    ("Lesson - stale concepts - a revenue concept missing from the map makes current statements look years old", "HCA's statements looked two years stale to the engine"),
                    ("Demo 3 - Stale financials from a changed reporting concept (HCA, Equity Residential)", "the staleness detected and explained")],
    "financials": [("Banks are analysed through net interest income, credit losses and capital, not revenue and margins", "bank measures: net interest income, provisions, deposits, capital"),
                   ("Insurers are analysed through underwriting results and reserves, not margins on revenue", "insurer measures: loss and combined ratios, reserves, float income"),
                   (FI_T, "held-to-maturity losses and implied duration of seven banks' securities books at the end of 2022"),
                   (RATES, "the same rate rise helps net interest income and hurts securities values"),
                   (YC_T, "the yield curve as a credit-cycle signal, used point in time"),
                   ("Demo 9 - Two banks compared with bank measures (JPMorgan, Bank of America)", "a like-for-like bank comparison"),
                   ("Demo 8 - Cross-sector effects of the 2022 rate increases", "net interest income and funding costs in 2022")],
    "real-estate": [("A REIT's earnings are measured as funds from operations, not net income", "FFO instead of net income; payout against FFO"),
                    ("A landlord's revenue moved to a lease-income tag in 2019", "the reporting change behind Equity Residential's stale revenue"),
                    (RATES, "refinancing cost and property values move with rates"),
                    ("Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income", "lease income is revenue for a landlord")],
    "energy": [("An oil producer's cash flow follows the commodity price, so leverage is tested at low prices", "commodity-price leverage tests"),
               (DV_T, "commodity hedges and where their results are reported"),
               (FX_T, "Exxon's exchange-rate effects on cash"),
               ("Lesson - extreme moves - a large one-day move is data until a second source confirms it", "Ovintiv's March 2020 moves were confirmed as market moves before its FB64 decision (2020-06-30)")],
    "industrials": [("Order backlog and working capital show an industrial cycle before revenue does", "backlog and working capital lead revenue"),
                    (FX_T, "Caterpillar, Deere and Honeywell report exchange-rate effects on cash and transaction gains"),
                    (DV_T, "Caterpillar's undesignated hedge results"),
                    ("A zero in a revenue tag can hide the real revenue under another concept", "Flowserve's zero revenue tag stopped an FB64 decision"),
                    ("Demo 6 - Evidence for a historical thesis, as known on the day (Cummins, 2019-06-28)", "an industrial thesis with only the evidence known on the day"),
                    ("Demo 7 - A contradiction between two research sources (Flowserve)", "two sources disagreeing on one company")],
    "consumer-staples": [("Gross margin and inventory turns show a consumer company's pricing power", "pricing power through gross margin and inventory turns"),
                         (FX_T, "Procter & Gamble's exchange-rate effects (fiscal year ending June)"),
                         ("Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income", "excise taxes inside beverage revenue (Boston Beer: the two revenue concepts differ by 6.9% for 2016)"),
                         (RS_T, "Tyson's FB64 order was vetoed a few cents over the risk limit")],
    "consumer-discretionary": [("Gross margin and inventory turns show a consumer company's pricing power", "margins and inventory in retail and apparel"),
                               (FX_T, "Nike's exchange-rate effects (fiscal year ending May)"),
                               ("Lesson - extreme moves - a large one-day move is data until a second source confirms it", "GameStop's 2021 moves the price check could not confirm")],
    "materials": [(DV_T, "Nucor's undesignated hedge results"),
                  ("Lesson - extreme moves - a large one-day move is data until a second source confirms it", "Howmet's unresolved move on 2020-03-24")],
    "communication-services": [("Share classes change who controls a company but not how its earnings are divided", "dual-class control at Alphabet and Meta"),
                               ("Per-class share counts are missing from SEC companyfacts", "why per-class counts cannot be read from companyfacts"),
                               ("Lesson - share counts - per-class counts and several registrants make a cover page ambiguous", "the FB63.1 and FB64 share-count failures"),
                               (RATES, "for a company with little debt, rates are a valuation question, not a solvency one")],
    "information-technology": [("Semiconductor results swing with the inventory cycle, so margins are read over a cycle", "chip margins read over a cycle"),
                               ("Free cash flow can fall while revenue rises", "why free cash flow and revenue can move apart"),
                               ("Research verdicts for the FB64 decisions", "EPAM 2021 was one of four cases supportive on two research lines")],
}


def _exists(t):
    return any((ROOT / d / f"{t}.md").exists() for d in ("Research/Methods", "Research/Lessons", "Research/Demonstrations", "Research/Investigations", "Wiki"))


def write() -> dict:
    idx = json.loads(N.INDEX.read_text())["rows"]
    rj = json.loads((ROOT / "state" / "fb68" / "rejections.json").read_text())
    reg = json.loads((ROOT / "state" / "fb68" / "data_defects.json").read_text())
    by = defaultdict(list)
    for r in idx:
        by[r["sector"]].append(r)
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for sec, title in N.SECTOR_NOTE.items():
        text, measures, methods = FRAME[sec]
        rows = sorted(by.get(sec, []), key=lambda r: r["title"])
        cur = [r for r in rows if r["source"] == "FB68"]
        hist = [r for r in rows if r["source"] != "FB68"]
        L = ["---", "categories:", '  - "[[Research]]"', "type: sector", "generated: tools/fb68/sectors.py (framework written by BOT 2; tables computed)",
             "tags:", f"  - sector/{sec}", "  - type/sector", "---", "", f"# {title}", "", "## What drives the sector", "", text, "",
             "Measures that fit: " + "; ".join(measures) + ".", "", "Methods: " + " · ".join(f"[[{m}]]" for m in methods), ""]
        if cur:
            profs = Counter(r["profile"] for r in cur)
            L += ["## Companies with current statements (latest 10-K)", ""]
            for prof, _ in profs.most_common():
                ks = SHOW.get(prof, DEFAULT)
                pr = [r for r in cur if r["profile"] == prof]
                L += [f"Profile **{prof}**:", "", "| Company | FY | " + " | ".join(N.LABEL.get(k, k) for k in ks) + " |", "|---|---|" + "---|" * len(ks)]
                for r in pr:
                    L += [f"| [[{r['title']}]] | {r['fiscal_year'][:7]} | " + " | ".join(N.fmt(k, r["metrics"].get(k)) for k in ks) + " |"]
                med = {k: median([r["metrics"][k] for r in pr if r["metrics"].get(k) is not None]) for k in ks if any(r["metrics"].get(k) is not None for r in pr)}
                L += [f"| median ({len(pr)}) | | " + " | ".join(N.fmt(k, med.get(k)) if k in med else "n/a" for k in ks) + " |", ""]
        if hist:
            L += ["## Companies the Brain studied at a past date (FB63.1 and FB64 cases)", "",
                  ", ".join(f"[[{r['title']}]] ({r['as_of']})" for r in hist), ""]
        fb = FB64_SECTOR.get(sec)
        if fb:
            rr = [r for r in rj["rows"] if r["sector"] == fb]
            L += ["## The FB64 record for the sector", "",
                  f"- {len(rr)} decisions: " + "; ".join(f"{v} {k}" for k, v in Counter(r["protocol_decision"] for r in rr).most_common()),
                  "- decisive gates: " + "; ".join(f"{v} {k}" for k, v in Counter(r["decisive_gate"] for r in rr).most_common()),
                  "- fundamental stance: " + "; ".join(f"{v} {k}" for k, v in Counter((r["stances"] or {}).get("fundamental") for r in rr).most_common()),
                  "- HIGH research challenges: " + (", ".join(f"{k} {v}" for k, v in rj["high_challenges_by_sector"].get(fb, {}).items()) or "none"), ""]
        elif sec in ("financials", "real-estate"):
            L += ["## The FB64 record for the sector", "", "- no case: the FB64 decision engine has no bank, insurer or REIT metrics and the protocol made the "
                  "sector ineligible (14 strata in cohort B, 4 in cohort A). These research measures do not change that until a decision method "
                  "using them is built and tested.", ""]
        dfx = Counter(d["kind"] for r in reg["rows"] if any(x["cik"] == r["cik"] for x in rows) for d in r["defects"])
        conn = [(t, why) for t, why in CONNECT.get(sec, []) if _exists(t)]
        if conn:
            L += ["## Connected concepts", ""] + [f"- [[{t}]]: {why}" for t, why in conn] + [""]
        L += ["## Data limits found in this sector", "", ("- " + "; ".join(f"{v} {k}" for k, v in dfx.most_common())) if dfx else "- none in the registry", "",
              "## Related", "", "[[Financial data defect registry]] · [[Why FB64 approved no investments]] · [[00 - Financial Brain 68.0 Vault Intelligence Command Center]]"]
        (OUT / f"{title}.md").write_text("\n".join(L) + "\n")
        out.append({"sector": sec, "companies": len(rows), "current": len(cur), "historical": len(hist)})
    return {"written": len(out), "sectors": out}
