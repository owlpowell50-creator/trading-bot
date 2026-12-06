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
        L += ["## Data limits found in this sector", "", ("- " + "; ".join(f"{v} {k}" for k, v in dfx.most_common())) if dfx else "- none in the registry", "",
              "## Related", "", "[[Financial data defect registry]] · [[Why FB64 approved no investments]] · [[00 - Financial Brain 68.0 Vault Intelligence Command Center]]"]
        (OUT / f"{title}.md").write_text("\n".join(L) + "\n")
        out.append({"sector": sec, "companies": len(rows), "current": len(cur), "historical": len(hist)})
    return {"written": len(out), "sectors": out}
