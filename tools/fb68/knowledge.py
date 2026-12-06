"""
Method and case notes (FB68 Parts 3, 6, 7, 11): hand-written explanations whose evidence tables are computed from the
Brain's SEC snapshots at generation time, so every number in them can be re-derived. Written to Research/Methods/.

    python -m tools.fb68 knowledge
"""
from __future__ import annotations

import json
from pathlib import Path

from . import metrics as M
from . import router as R

ROOT = M.ROOT
OUT = ROOT / "Research" / "Methods"


def money(v):
    from .notes import money as _m
    return _m(v)


def pct(v):
    return "n/a" if v is None else f"{v:.1%}"


def x(v):
    return "n/a" if v is None else f"{v:.2f}x"


def comp(cik, sic, as_of=None):
    S = M.Statements.load(cik, as_of) if as_of else M.Statements.load(cik)
    ys = S.fiscal_years()
    ok, _ = M.revenue_meaningful(S, ys[-1])
    return S, M.compute(S, R.classify(sic, {"revenue_meaningful": ok}))


def mv(m, k):
    return (m["metrics"].get(k) or {}).get("value")


def link(t):
    return f"[[{t}]]"


def company_link(ticker):
    p = ROOT / "state" / "fb68" / "companies.json"
    rows = json.loads(p.read_text())["rows"] if p.exists() else []
    for r in rows:
        if r["ticker"] == ticker:
            return f"[[{r['title']}]]"
    return ticker


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def fm(title, domain, extra_tags=(), sources=()):
    tags = [f"domain/{domain}", "method"] + list(extra_tags)
    return "\n".join(["---", "categories:", '  - "[[Research]]"', "type: method", "generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)",
                      "tags:"] + [f"  - {t}" for t in tags] + (["sources:"] + [f"  - {s}" for s in sources] if sources else []) + ["---", "", f"# {title}", ""])


# ------------------------------------------------------------------------------------------------ notes
def banks():
    t = "Banks are analysed through net interest income, credit losses and capital, not revenue and margins"
    rows = []
    for tk, cik in (("JPM", 19617), ("BAC", 70858), ("WFC", 72971), ("C", 831001), ("USB", 36104), ("PNC", 713676), ("SIVB", 719739)):
        S, m = comp(cik, "6021")
        rows.append([company_link(tk), m["fiscal_year"][:4], money(mv(m, "net_interest_income")), pct(mv(m, "provision_to_loans")), pct(mv(m, "loans_to_deposits")),
                     pct(mv(m, "equity_to_assets")), pct(mv(m, "efficiency_ratio")), pct(mv(m, "roe")), pct(mv(m, "htm_unrealized_loss_to_equity"))])
    S = M.Statements.load(719739)
    svb = []
    for y in S.fiscal_years()[-4:]:
        ha, hf, eq, dp = (S.get(k, y) for k in ("htm_amortized", "htm_fair", "equity", "deposits"))
        if ha and hf and eq:
            svb.append([y[:4], money(dp["value"] if dp else None), money(ha["value"]), money(hf["value"]), money(hf["value"] - ha["value"]), money(eq["value"]),
                        pct((hf["value"] - ha["value"]) / eq["value"])])
    body = f"""## Idea

A bank's revenue is the spread between what it earns on loans and securities and what it pays for deposits and borrowings,
plus fees. "Revenue" and "gross margin" in the industrial sense do not exist: there is no cost of goods, and a bank's debt
(deposits) is its raw material, not leverage to be compared with EBITDA. The questions are different: how much it earns on
its balance sheet (net interest income), what its loans cost it in losses (provisions), how it is funded (deposits, loans
to deposits), how much loss it can absorb (equity and regulatory capital), and how efficiently it runs (noninterest expense
against revenue).

## How the Brain computes it

`tools/fb68/metrics.py`, family `bank` (the router sends SIC 6020-6029, 6035-6036 and 6712 here): net interest income
(`InterestIncomeExpenseNet`, or interest income minus interest expense), provision for credit losses (including the CECL
concept `FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal`), loans / deposits, equity / assets,
efficiency ratio, return on assets and equity, and the unrealised gain or loss on held-to-maturity securities against
equity. The common equity tier 1 ratio is **not in SEC XBRL**: it is filed with bank supervisors and quoted in text, so the
Brain reports it as NOT IN XBRL instead of approximating it.

## Evidence from the Brain's data (latest 10-K of each)

{table(["Bank", "FY", "Net interest income", "Provision / loans", "Loans / deposits", "Equity / assets", "Efficiency", "ROE", "HTM gain (loss) / equity"], rows)}

Blank cells are concepts the bank did not file without a dimension (Wells Fargo's total loans, most banks' HTM fair value
in recent years); the company notes list each one.

## The case that shows why: SVB Financial Group

{table(["FY", "Deposits", "HTM at amortised cost", "HTM at fair value", "Unrealised gain (loss)", "Equity", "Loss / equity"], svb)}

Deposits tripled from 2019 to 2021 and most of the inflow was put into long-dated held-to-maturity securities. Held at
amortised cost, their fall in value when rates rose in 2022 never reached the income statement or equity: the unrealised
loss at the end of 2022 was close to all of the group's equity. Ordinary ratios looked normal (efficiency, ROE, provisions:
see the table above). The Federal Reserve's review names the structural mismatch between long-duration securities and
short-duration deposits and a reliance on uninsured deposits among the causes of the failure (federalreserve.gov, 28 April
2023). The HTM ratio is the one figure in the table that was extreme.

## Pitfalls

- Do not compute gross margin, EBITDA or debt / EBITDA for a bank (the router suppresses them).
- Equity / assets is a simple leverage measure, not a regulatory capital ratio.
- Unrealised losses on held-to-maturity securities are disclosed in the notes, not on the balance sheet.
- The FB64 engine could not analyse banks at all (Financials were ineligible); these metrics are research only and do not
  make the decision engine able to invest in banks.

## Sources

- SEC companyfacts for each bank (`data/fb68/sec/`), accession numbers in each company note
- Federal Reserve, Review of the Federal Reserve's Supervision and Regulation of Silicon Valley Bank (28 April 2023):
  https://www.federalreserve.gov/publications/review-of-the-federal-reserves-supervision-and-regulation-of-silicon-valley-bank.htm

## Related

{link('Financials sector research')} · {link('Interest-rate changes reach every sector through a different channel')} · {link('Insurers are analysed through underwriting results and reserves, not margins on revenue')} · {company_link('SIVB')}
"""
    return t, fm(t, "banking-insurance", ["sector/financials"], ["data/fb68/sec", "https://www.federalreserve.gov/publications/review-of-the-federal-reserves-supervision-and-regulation-of-silicon-valley-bank.htm"]) + body


def insurers():
    t = "Insurers are analysed through underwriting results and reserves, not margins on revenue"
    rows = []
    for tk, cik in (("PGR", 80661), ("TRV", 86312), ("ALL", 899051), ("CB", 896159)):
        S, m = comp(cik, "6331")
        rows.append([company_link(tk), m["fiscal_year"][:4], money(mv(m, "premiums_earned")), pct(mv(m, "loss_ratio")), pct(mv(m, "expense_ratio_approx")),
                     pct(mv(m, "combined_ratio_approx")), money(mv(m, "investment_income")), x(mv(m, "claim_reserves_to_equity"))])
    S = M.Statements.load(899051)
    hist = []
    for y in S.fiscal_years()[-6:]:
        pe, li = S.get("premiums_earned", y), S.get("losses_incurred", y)
        ac, ou = S.get("acquisition_costs", y), S.get("other_underwriting", y)
        if pe and li:
            hist.append([y[:4], money(pe["value"]), pct(li["value"] / pe["value"]), pct((li["value"] + (ac or {"value": 0})["value"] + (ou or {"value": 0})["value"]) / pe["value"])])
    body = f"""## Idea

An insurer is paid first and learns its costs later. The income statement's "revenue" mixes premiums with investment
income, and the cost of what was sold (claims) is an estimate that keeps moving for years through reserve changes. So the
measures are the loss ratio (claims and claim expenses against premiums earned), the expense ratio, their sum the combined
ratio (below 100% means underwriting made money), the investment income earned on the float, and the size of the claim
reserves against equity (how much a reserve error would hurt).

## How the Brain computes it

`metrics.py` family `insurer` (SIC 6311-6399): loss ratio = `PolicyholderBenefitsAndClaimsIncurredNet` (or the
property-casualty claims concept) / `PremiumsEarnedNet`; expense ratio = (amortisation of deferred acquisition costs +
other underwriting expense) / premiums earned; combined ratio = their sum. Companies publish their own combined ratio
in text using their own expense definitions, so the Brain labels its figure **approximate** and keeps the inputs.

## Evidence from the Brain's data

{table(["Insurer", "FY", "Premiums earned", "Loss ratio", "Expense ratio (approx.)", "Combined (approx.)", "Investment income", "Reserves / equity"], rows)}

Allstate over six years (approximate combined ratio):

{table(["FY", "Premiums earned", "Loss ratio", "Combined (approx.)"], hist)}

A personal-lines insurer's combined ratio swings with catastrophe losses and with how fast premiums catch up with claim
inflation; a single year says little. The reserves-to-equity column shows the lever: a 5% error in reserves at 1.3x to
2.0x equity is 7% to 10% of equity.

## Pitfalls

- Gross margin and debt / EBITDA are meaningless for an insurer (the router suppresses them).
- Life insurers and health insurers use different concepts (policy benefits, medical cost ratios); this note covers
  property and casualty.
- Expense-ratio definitions differ between companies; compare an insurer with itself over time before comparing peers.

## Sources

- SEC companyfacts (`data/fb68/sec/`), accession numbers in each company note

## Related

{link('Financials sector research')} · {link('Banks are analysed through net interest income, credit losses and capital, not revenue and margins')}
"""
    return t, fm(t, "banking-insurance", ["sector/financials"], ["data/fb68/sec"]) + body


def reits():
    t = "A REIT's earnings are measured as funds from operations, not net income"
    rows = []
    for tk, cik in (("PLD", 1045609), ("O", 726728), ("SPG", 1063761), ("EQR", 906107), ("PSA", 1393311)):
        S, m = comp(cik, "6798")
        ni, ffo = mv(m, "net_income"), mv(m, "ffo")
        rows.append([company_link(tk), m["fiscal_year"][:4], money(ni), money(ffo), x(ffo / ni) if ni and ffo else "n/a", f"${mv(m, 'ffo_per_share'):.2f}" if mv(m, "ffo_per_share") else "n/a",
                     pct(mv(m, "dividends_to_ffo")), pct(mv(m, "debt_to_real_estate_gross")), x(mv(m, "debt_to_ebitda"))])
    body = f"""## Idea

GAAP depreciates buildings as if they lose value every year, while well-located real estate often holds or gains value.
Net income therefore understates what a property company earns, and a REIT's dividend regularly exceeds its net income.
Nareit's funds from operations (FFO) adds real estate depreciation back to net income and removes gains and losses on
property sales and impairments of real estate, so the measure is comparable from period to period. The SEC staff accepts
the Nareit definition as a supplemental performance measure.

## How the Brain computes it

`metrics.py` family `reit` (SIC 6798): FFO = net income to common + real estate depreciation and amortisation - gains on
sale of real estate + real estate impairments, from consolidated figures. Companies' own FFO also adjusts for joint
ventures and non-controlling interests, so the Brain's figure can differ from the reported one and is labelled
"consolidated". Payout is measured as dividends / FFO, never dividends / net income. Debt is read in three tagging shapes
(total debt; long-term plus current; notes plus secured debt plus credit lines), because REITs often tag their notes
rather than a total.

## Evidence from the Brain's data

{table(["REIT", "FY", "Net income", "FFO (consolidated)", "FFO / net income", "FFO / share", "Dividends / FFO", "Debt / real estate at cost", "Debt / EBITDA"], rows)}

FFO runs 1.1x to 3.8x net income in this set: dividends of 63% to 72% of FFO are covered, while the same dividends are
several times net income (the router suppresses a net-income payout ratio for REITs). Occupancy and same-store growth are
text disclosures, **not in XBRL**; the Brain names them as missing rather than estimating them.

## A data trap found here

Since lessor accounting changed (ASC 842, 2019), many REITs tag their rental revenue as `OperatingLeaseLeaseIncome`. The
shared revenue concept map (`tools/fb631/pitfund.LABELS`, `tools/factor_data.py`) does not hold it, so for Equity
Residential the newest revenue it finds is 2019: see {link('Financial data defect registry')}.

## Sources

- Nareit, Funds From Operations White Paper, 2018 restatement: https://www.reit.com/sites/default/files/2018-FFO-white-paper-(11-27-18).pdf
- Nareit glossary, FFO: https://reit.com/glossary-detail/funds-operation-ffo
- SEC companyfacts (`data/fb68/sec/`)

## Related

{link('Real Estate sector research')} · {link('Interest-rate changes reach every sector through a different channel')} · {link('Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income')} · {link("A landlord's revenue moved to a lease-income tag in 2019")}
"""
    return t, fm(t, "real-estate", ["sector/real-estate"], ["https://www.reit.com/sites/default/files/2018-FFO-white-paper-(11-27-18).pdf", "data/fb68/sec"]) + body


def utilities():
    t = "Utility leverage is judged against the rate base and cash flow, not against industrial companies"
    rows = []
    for tk, cik, sic in (("AEP", 4904, "4911"), ("SO", 92122, "4911"), ("D", 715957, "4911"), ("DUK", 1326160, "4931"), ("NEE", 753308, "4911"),
                         ("VZ", 732712, "4813"), ("CAT", 18230, "3531"), ("HON", 773840, "3724"), ("META", 1326801, "7370"), ("NVDA", 1045810, "3674")):
        S, m = comp(cik, sic)
        rows.append([company_link(tk), m["profile"], m["fiscal_year"][:4], x(mv(m, "debt_to_ebitda")), x(mv(m, "interest_coverage")), pct(mv(m, "ocf_to_debt")),
                     x(mv(m, "capex_to_da")), pct(mv(m, "dividend_payout"))])
    rj = json.loads((ROOT / "state" / "fb68" / "rejections.json").read_text())
    hc = rj["high_challenges_by_sector"]
    util = hc.get("Utilities", {}).get("Leverage", 0)
    n_util = sum(1 for r in rj["rows"] if r["sector"] == "Utilities")
    body = f"""## Idea

A regulated electric utility borrows to build assets that its regulator lets it recover through rates, with a permitted
return on the equity part. Its cash flows are stable, its capital spending is large and continuous (capex well above
depreciation means the asset base, the rate base, is growing), and the business is designed to carry debt. A growth
company with the same debt / EBITDA has none of that protection: its EBITDA can fall by half in a bad year. So the same
ratio means different things. The test for a utility is whether its cash flow and interest cover support the debt and
whether regulators keep allowing recovery; the test is **not** whether it borrows more than an industrial company.

That is not a blanket exemption. High leverage is still a risk for a utility: interest cover near 2x leaves little room,
refinancing at higher rates passes through to customers only after a rate case, and disallowed costs (storms, wildfires,
failed projects) hit equity directly.

## How the Brain computes it

`metrics.py` families `leverage` and `capital_intensity`: total debt (largest of three tagging shapes), EBITDA (operating
income, or pre-tax income plus interest when no operating income line is filed, plus D&A), debt / EBITDA, interest
coverage, operating cash flow / debt (a public-data approximation of the funds-from-operations / debt ratio rating agencies
use), capex / depreciation and payout. The rate base and the allowed return on equity are set in regulatory proceedings and
are **not in XBRL**: reported as such.

## Evidence from the Brain's data

{table(["Company", "Profile", "FY", "Debt / EBITDA", "Interest cover", "OCF / debt", "Capex / D&A", "Dividend payout"], rows)}

Utilities in this set run 5x to 7x debt / EBITDA with interest cover of about 2.4x to 2.7x and capex up to twice
depreciation; the industrials sit near 3x, the platform and chip companies below 1x. In the FB64 decisions the CIO's
leverage challenge was HIGH on {util} of {n_util} utility cases: one threshold for every sector. FB65 recorded a
sector-aware leverage challenger (CH-4) and deferred it because it cannot change a decision while the track-record gate
blocks every buy; see {link('Why FB64 approved no investments')}.

## Pitfalls

- Several utilities tag capital expenditure under company-specific concepts; the Brain then reports capex / D&A as
  unavailable rather than guessing (NextEra and Dominion here).
- A pipeline company (SIC 4922) is routed as MIDSTREAM, not as a rate-regulated utility.
- Holding-company debt and subsidiary debt are combined in consolidated figures; regulators look at each subsidiary.

## Sources

- SEC companyfacts (`data/fb68/sec/`); FB64 rejection analysis (`state/fb68/rejections.json`)

## Related

{link('Utilities sector research')} · {link('Interest-rate changes reach every sector through a different channel')} · {link('Industrials sector research')}
"""
    return t, fm(t, "credit", ["sector/utilities"], ["data/fb68/sec", "state/fb68/rejections.json"]) + body


def pre_revenue():
    t = "A pre-revenue company is analysed by cash runway, burn and dilution, not by margins"
    rows = []
    for tk, cik, asof in (("INSM", 1104506, "2017-09-29"), ("MDGL", 1157601, "2024-03-15"), ("MRNA", 1682852, "2020-03-15"), ("JOBY", None, None)):
        if not cik:
            continue
        S, m = comp(cik, "2834", asof)
        rows.append([company_link(tk), asof, m["fiscal_year"][:4], "no" if not m["revenue_meaningful"] else "yes", money(mv(m, "revenue")), money(mv(m, "rnd_expense")),
                     money(mv(m, "cash_and_short_investments")), money(mv(m, "operating_cash_burn")), f"{mv(m, 'runway_years'):.1f}" if mv(m, "runway_years") else "n/a",
                     pct(mv(m, "share_count_growth"))])
    body = f"""## Idea

A company that has not yet sold a product has no revenue to put margins on. Revenue growth from a near-zero base, net
margin of -2,000% and price / earnings on a loss are numbers without meaning. What decides such a company's fate is how
long its cash lasts at the current burn (runway), what it spends the cash on (research and development), how much its
share count grows each time it raises money (dilution), and the binary events ahead (trial results, approval). These are
measurable from the filings; the probability of an approval is not.

## How the Brain computes it

`metrics.revenue_meaningful()` treats revenue as meaningless when none is filed for the year or when it is under 1% of
operating expenses; the router then replaces margins and growth with the `runway` family: cash and short-term investments,
operating cash burn (negative operating cash flow), runway = cash / burn, annualised growth of the weighted-average share
count, R&D expense. Interest cover is suppressed on an operating loss.

## Evidence from the Brain's data (each as known on the date shown)

{table(["Company", "As of", "FY", "Revenue meaningful", "Revenue", "R&D", "Cash + short-term inv.", "Operating burn", "Runway (years)", "Share growth / yr"], rows)}

Insmed on 29 September 2017 is the FB64 case whose decision engine crashed with a division by zero (`ZeroDivisionError`),
the zero-revenue failure FB63.1 had already recorded and BOT 3's cio-631.1 branch fixes. Read the right way, the filings showed about 1.1 years of cash at the 2016 burn and a
share count growing about 24% a year, which is the financing risk a margin cannot show. Madrigal before its 2024
approval shows the same shape with about two years of runway. Moderna's 2019 collaboration revenue was above the 1%
threshold, so it is analysed with margins, which are deeply negative: the threshold is a floor, not a judgement that such
revenue is a business.

## Pitfalls

- Runway uses the latest annual burn; burn usually rises before a launch.
- Cash on the balance sheet may already be committed (milestones, debt covenants).
- The share-count growth is historical; the next raise depends on the share price at the time.

## Sources

- SEC companyfacts snapshots (FB64 case snapshot for Insmed; `data/fb68/sec/` for the others)
- FB64 engine error: `data/fb64/cases/FB64-A-2017-09-29-XLV/decision/decision.json`

## Related

{link('Health Care sector research')} · {link('Why FB64 approved no investments')} · {link('Financial data defect registry')}
"""
    return t, fm(t, "valuation", ["sector/health-care"], ["data/fb64/cases/FB64-A-2017-09-29-XLV", "data/fb68/sec"]) + body


def semis():
    t = "Semiconductor results swing with the inventory cycle, so margins are read over a cycle"
    rows, cols = [], None
    for tk, cik in (("NVDA", 1045810), ("INTC", 50863), ("AMD", 2488), ("MU", 723125)):
        S = M.Statements.load(cik)
        ys = S.fiscal_years()[-8:]
        gm = []
        for y in ys:
            g, rv, cr = S.get("gross_profit", y), S.get("revenue", y), S.get("cost_of_revenue", y)
            v = g["value"] / rv["value"] if g and rv and rv["value"] else ((rv["value"] - cr["value"]) / rv["value"] if rv and cr and rv["value"] else None)
            gm.append(pct(v))
        rows.append([company_link(tk)] + gm)
        cols = cols or [y[:4] for y in ys]
    body = f"""## Idea

Chip demand moves in cycles: customers build inventory when supply is short and stop ordering when they have too much.
Memory makers sell a near-commodity and feel it most; their gross margin can go negative at the bottom. Designers with a
dominant product feel it less. A single year's margin therefore says little: read margins across a full cycle, look at
inventory days for the turn, and remember that capital spending (for manufacturers) is committed years ahead.

## Evidence from the Brain's data: gross margin by fiscal year

{table(["Company"] + [f"FY{c}" for c in (cols or [])], rows)}

Micron's gross margin went from about 45% to below zero within one fiscal year; Intel's fell by about half over six
years as it moved into manufacturing for others; NVIDIA's rose with data-centre demand. Fiscal years end in different
months (Micron in late August or early September, NVIDIA in late January), so compare cycles, not calendar years.

## How the Brain computes it

`metrics.py` families `margins`, `rnd`, `capital_intensity`, `working_capital` for SIC 3674: gross margin (gross profit,
or revenue minus cost of revenue), R&D / revenue, capex / revenue, inventory days.

## Sources

- SEC companyfacts (`data/fb68/sec/`)

## Related

{link('Information Technology sector research')} · {link('Order backlog and working capital show an industrial cycle before revenue does')}
"""
    return t, fm(t, "industry", ["sector/information-technology"], ["data/fb68/sec"]) + body


def oil():
    t = "An oil producer's cash flow follows the commodity price, so leverage is tested at low prices"
    rows, cols = [], None
    for tk, cik in (("XOM", 34088), ("CVX", 93410), ("COP", 1163165)):
        S = M.Statements.load(cik)
        ys = S.fiscal_years()[-11:]
        rows.append([company_link(tk)] + [money((S.get("ocf", y) or {}).get("value")) for y in ys])
        cols = cols or [y[:4] for y in ys]
    body = f"""## Idea

An oil and gas producer sells at a world price it does not set. Its operating cash flow rises and falls with that price,
while its spending to replace depleting reserves continues. A balance sheet that looks safe at high prices can be strained
at low ones, so debt is judged against cash flow in a bad year, not an average one.

## Evidence from the Brain's data: operating cash flow by year

{table(["Company"] + cols, rows)}

Operating cash flow fell by about half or more from 2019 to 2020 at all three, then tripled into 2022. Leverage measured in
2022 and leverage measured in 2020 describe the same companies very differently.

## How the Brain computes it

`metrics.py` profile ENERGY_PRODUCER (SIC 1300-1389, 2910-2911): margins, leverage, capital intensity and payout. The oil
majors file no operating income line, so EBIT is pre-tax income plus interest expense (stated in each metric's formula).

## Pitfalls

- Commodity hedges flow through revenue for some producers, which is why total revenue can be below contract revenue
  (see {link('Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income')}).
- Reserve replacement and depletion are not in XBRL in a comparable form.

## Sources

- SEC companyfacts (`data/fb68/sec/`)

## Related

{link('Energy sector research')} · {link('Materials sector research')}
"""
    return t, fm(t, "commodities", ["sector/energy"], ["data/fb68/sec"]) + body


def industrial():
    t = "Order backlog and working capital show an industrial cycle before revenue does"
    rows = []
    for tk, cik in (("CAT", 18230), ("DE", 315189), ("HON", 773840)):
        S = M.Statements.load(cik)
        for y in S.fiscal_years()[-6:]:
            b, rv, inv, cr = S.get("backlog", y), S.get("revenue", y), S.get("inventory", y), S.get("cost_of_revenue", y)
            rows.append([company_link(tk), y, money(rv["value"] if rv else None), money(b["value"] if b else None),
                         f"{inv['value'] / cr['value'] * 365:.0f}" if inv and cr and cr["value"] else "n/a"])
    body = f"""## Idea

Machinery makers sell to customers who order months ahead. Orders and backlog turn before revenue does, and inventory
builds when the factories keep producing into a slowdown. Reading the cycle means watching backlog and working capital,
not only revenue.

## A definitional trap

The standard XBRL backlog figure is the remaining performance obligation (`RevenueRemainingPerformanceObligation`, ASC 606):
contracted revenue not yet recognised. It is **not** the order backlog companies quote. Deere's figure in the table is small
because dealer orders are not performance obligations until shipped; Honeywell's includes long service contracts.
Compare a company's RPO with itself over time, never with another company's quoted backlog.

## Evidence from the Brain's data

{table(["Company", "Fiscal year end", "Revenue", "Remaining performance obligations", "Inventory days"], rows)}

## How the Brain computes it

`metrics.py` profile INDUSTRIAL: margins, growth, leverage, working capital (inventory days, receivable days, RPO) and
capital intensity.

## Sources

- SEC companyfacts (`data/fb68/sec/`); ASC 606 remaining performance obligation disclosure

## Related

{link('Industrials sector research')} · {link('Semiconductor results swing with the inventory cycle, so margins are read over a cycle')}
"""
    return t, fm(t, "corporate-finance", ["sector/industrials"], ["data/fb68/sec"]) + body


def consumer():
    t = "Gross margin and inventory turns show a consumer company's pricing power"
    rows = []
    for tk, cik, sic in (("WMT", 104169, "5331"), ("PG", 80424, "2840"), ("HD", 354950, "5211"), ("NKE", 320187, "3021")):
        S = M.Statements.load(cik)
        for y in S.fiscal_years()[-5:]:
            g, rv, cr, inv = S.get("gross_profit", y), S.get("revenue", y), S.get("cost_of_revenue", y), S.get("inventory", y)
            gm = g["value"] / rv["value"] if g and rv else ((rv["value"] - cr["value"]) / rv["value"] if rv and cr else None)
            rows.append([company_link(tk), y, money(rv["value"] if rv else None), pct(gm), f"{inv['value'] / cr['value'] * 365:.0f}" if inv and cr else "n/a"])
    body = f"""## Idea

A consumer company with pricing power holds its gross margin when its costs rise; one without it absorbs the cost or loses
volume. Inventory days show the other side: goods that sit longer are goods that will be discounted. A grocer and a
branded goods maker live at very different gross margins (about 25% against about 50% here), so compare each company with
its own history and with direct peers.

## Evidence from the Brain's data

{table(["Company", "Fiscal year end", "Revenue", "Gross margin", "Inventory days"], rows)}

Walmart and Procter & Gamble file no gross profit line; the Brain computes gross margin as (revenue - cost of revenue) /
revenue and says so in the metric's formula. Nike files cost of sales under a concept the engine does not read, so its
inventory days are unavailable rather than estimated.

## Sources

- SEC companyfacts (`data/fb68/sec/`)

## Related

{link('Consumer Staples sector research')} · {link('Consumer Discretionary sector research')}
"""
    return t, fm(t, "equities", ["sector/consumer-staples"], ["data/fb68/sec"]) + body


def shares():
    t = "Share classes change who controls a company but not how its earnings are divided"
    rec = []
    for case in ("FB64-B-2018-12-31-XLK", "FB64-B-2019-06-28-XLC", "FB64-B-2018-12-31-XLC", "FB64-B-2018-12-31-XLB"):
        p = ROOT / "data" / "fb64" / "cases" / case / "results" / "shares_recheck.json"
        if p.exists():
            d = json.loads(p.read_text())
            cls = "; ".join(f"{c['class'].replace('Member', '')}: {c['shares'] / 1e6:,.1f}m" + (f" ({c['trading_symbol']})" if c.get("trading_symbol") else "")
                            for c in d["classes"] if c.get("shares"))
            rec.append([case, d.get("status"), cls, (d.get("why") or "")[:90]])
    gw = []
    for tk, cik in (("GOOGL", 1652044), ("META", 1326801)):
        S = M.Statements.load(cik)
        for y in S.fiscal_years()[-3:]:
            b, d = S.get("shares_basic", y), S.get("shares_diluted", y)
            gw.append([company_link(tk), y[:4], f"{b['value'] / 1e9:.3f}bn" if b else "n/a", f"{d['value'] / 1e9:.3f}bn" if d else "n/a",
                       pct(d["value"] / b["value"] - 1) if b and d else "n/a"])
    body = f"""## Idea

Many companies issue more than one class of common stock. The classes usually differ in votes (Alphabet's Class B has ten
votes, Class C none; News Corp's Class A has no vote), not in their claim on earnings, so per-share earnings and market
value use **all** economic classes added together. Three counts answer three questions:

- **weighted-average basic shares**: the denominator of earnings per share for a period (shares outstanding over the year);
- **weighted-average diluted shares**: basic plus the shares options, warrants, restricted units and convertibles would add;
- **period-end shares outstanding** (the 10-K cover page, at a stated date): the count for market value on that date.

A company buying back stock has period-end shares below its weighted average; one issuing stock (a biotech raising money)
has them above. Using a weighted average for market value, or a cover-page count for EPS, is a period mismatch.

Exceptions to "classes share earnings equally" exist and must be read in the filing: Up-C structures (some classes carry
votes only, the economics sit in exchangeable partnership units), tracking stocks, and SPAC founder shares with
earn-out conditions.

## Evidence from the Brain's data

Weighted-average shares (SEC companyfacts):

{table(["Company", "FY", "Basic", "Diluted", "Dilution"], gw)}

SEC companyfacts drops facts that carry a dimension, and a per-class cover-page count is dimensional: for Alphabet and
Meta the cover-page count is **not in companyfacts at all**; it is in each 10-K's own XBRL instance. BOT 3's shares recheck
reads those instances; the FB64 cases it could not resolve:

{table(["Case", "Status", "Classes on the cover page", "Why unresolved"], rec)}

"Unresolved" there means the cover page lists several classes without a trading symbol per class, so the Brain cannot tell
which class its ticker is and therefore which price to multiply by which count. Thirteen FB63.1 and FB64 cases have this
problem ({link('Financial data defect registry')}).

## What the Brain supports today

| Denominator | Supported | Source |
|---|---|---|
| EPS (basic, diluted) | yes | `WeightedAverageNumberOf...` in companyfacts |
| Market value, one class | yes | dei cover page in companyfacts |
| Market value, several classes | only where the 10-K instance gives a symbol per class (BOT 3's shares recheck) | 10-K XBRL instance |
| Up-C, tracking stock, earn-out shares | no: read the filing | text |

## Sources

- SEC companyfacts (`data/fb68/sec/`); BOT 3 shares recheck (`data/fb64/cases/*/results/shares_recheck.json`)

## Related

{link('A SPAC merger is a reverse recapitalisation: the target becomes the company and its history')} · {link('Communication Services sector research')} · {link('Per-class share counts are missing from SEC companyfacts')}
"""
    return t, fm(t, "accounting", [], ["data/fb68/sec", "data/fb64/cases/*/results/shares_recheck.json"]) + body


def spac():
    t = "A SPAC merger is a reverse recapitalisation: the target becomes the company and its history"
    st = json.loads((ROOT / "state" / "fb64" / "status_631.json").read_text()) if (ROOT / "state" / "fb64" / "status_631.json").exists() else {}
    sp = st.get("spac") or {}
    ff, lb = sp.get("first_filed") or {}, sp.get("latest_before_decision") or {}
    body = f"""## Idea

In most SPAC mergers the private target, not the listed shell, is the accounting acquirer. The deal is accounted for as a
reverse recapitalisation: the target's historical financial statements become the registrant's, the SPAC's net assets
(mostly cash) are added at historical cost, and no goodwill is recorded. The SEC staff's reporting manual says reports after
a reverse acquisition or recapitalisation should be prepared as if the accounting acquirer had been the registrant all
along, because it is the registrant's predecessor.

The data consequence: the registrant's CIK carries two histories. Before the merger it filed as an empty shell; after it,
the same CIK reports the operating company's past years. A database that reads values in the order they were filed will
mix the shell's tiny numbers with the operating company's.

## The case: NuScale Power (FB63.0)

The FB63.0 case decision used NuScale's fiscal 2021 net income as first filed under that CIK, {ff.get('value', 3202748):,} USD, which
the SPAC shell had filed for itself. The operating company's fiscal 2021 net income, as re-presented under the same CIK
(accession {lb.get('accession', '0001822966-24-000039')}), was {lb.get('value', -102493000):,} USD. FB63.1 fixed this by using, for each year, the
latest presentation filed before the decision and never a value the shell filed before the combination (BOT 3,
`tools/fb631/continuity.py`); FB64 verified it independently (`state/fb64/status_631.json`).

## How to check a SPAC-born company

1. Find the combination: an 8-K with item 2.01, often a Form 8-K12B or a name change, and the S-4 / proxy.
2. Treat every value filed for periods before the combination by the shell as the shell's, not the company's.
3. Use the operating company's re-presented history (the post-merger 10-K comparatives).
4. Expect share classes and earn-out shares created by the deal (see {link('Share classes change who controls a company but not how its earnings are divided')}).

## Sources

- SEC Financial Reporting Manual, Topic 12 (reverse acquisitions and reverse recapitalisations): https://www.sec.gov/corpfin/cf-manual/topic-12
- Deloitte Roadmap, SPAC considerations D.5 (presentation for reverse recapitalisations, by analogy to ASC 805-40-45-1 and 45-2)
- `state/fb64/status_631.json` (SPAC contamination: FIXED AND INDEPENDENTLY VERIFIED)

## Related

{company_link('SMR')} · {link('A backtest must use the numbers as first filed')} · {link('A ticker is an identity only on a date')}
"""
    return t, fm(t, "accounting", ["domain/private-markets"], ["https://www.sec.gov/corpfin/cf-manual/topic-12", "state/fb64/status_631.json"]) + body


def deadlines():
    t = "SEC filing deadlines bound every earnings-date estimate"
    rep = json.loads((ROOT / "state" / "fb64" / "report.json").read_text())
    rows = []
    for co in ("A", "B"):
        e = rep[f"cohort_{co}"]["earnings_dates"]
        rows.append([co, e.get("with_estimate_and_report"), e.get("median_abs_error_days"), e.get("within_7_days"), e.get("within_14_days"), e.get("worst")])
    body = f"""## Idea

A company's next results date is not known until it announces it, but it is bounded: a 10-K is due 60, 75 or 90 days
after the fiscal year end (large accelerated, accelerated, non-accelerated filers) and a 10-Q 40 or 45 days after the
quarter end. A late filer can file Form 12b-25 (NT 10-K or NT 10-Q) within one business day of the due date and gains 15
calendar days for a 10-K or 5 for a 10-Q. An NT filing is itself news: it usually signals an accounting or audit problem.

So a historical estimate of the next report date has a hard upper bound in the rules, and a point-in-time test may use
only what was announced before the decision. A confirmed date announced after the decision must not be used to make an
old estimate look right.

## Evidence from the Brain's data (FB64, estimates sealed before the outcome, checked against EDGAR afterwards)

{table(["Cohort", "Cases checked", "Median miss (days)", "Within 7 days", "Within 14 days", "Worst miss (days)"], rows)}

The method (same quarter last year + 364 days) is accurate for regular filers. The worst miss, 160 days for
FB64-B-2018-12-31-XLP, was an estimate of 7 August 2019 for a company whose latest filing deadline in the same record was
31 March 2019: the estimator skipped a quarter. A cap at the filing deadline would have caught it; that is recorded for BOT 3
(`tools/fb631/events.py`), not changed here.

## Sources

- SEC, Form 10-Q and 10-K deadlines: https://www.sec.gov/answers/form10q.htm
- PwC Viewpoint, Form 12b-25 extension periods (15 calendar days for 10-K, 5 for 10-Q)
- FB64 earnings checks: `data/fb64/cases/*/results/earnings_check.json`, `state/fb64/report.json`

## Related

{link('00 - Financial Brain 64.0 100-Decision Challenge')} · {link('A ticker is an identity only on a date')}
"""
    return t, fm(t, "methods", [], ["https://www.sec.gov/answers/form10q.htm", "state/fb64/report.json"]) + body


def which_revenue():
    t = "Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income"
    d = json.loads((ROOT / "state" / "fb68" / "data_defects.json").read_text())
    rows = []
    for r in d["rows"]:
        for x_ in r["defects"]:
            if x_["kind"] in ("PRIORITY_PICKS_SMALLER", "ZERO_REVENUE_PICKED", "STALE_REVENUE"):
                rows.append([r["symbol"], r["source"], x_["kind"], x_["detail"][:140], (x_.get("likely_cause") or "")[:90]])
    seen, uniq = set(), []
    for r in rows:
        if (r[0], r[2]) not in seen:
            seen.add((r[0], r[2]))
            uniq.append(r)
    body = f"""## Idea

"Revenue" in XBRL is several concepts that can all be right at once and still differ: total `Revenues`, revenue from
contracts with customers (ASC 606, with or without assessed taxes), regulated and unregulated operating revenue, operating
lease income for landlords, and older concepts such as `SalesRevenueNet`. They differ for real reasons:

- **taxes collected for governments**: ASC 606-10-32-2A lets a company exclude sales and some excise taxes from revenue;
  a brewer's revenue "including assessed tax" is larger than its net revenue (Boston Beer here);
- **items outside ASC 606**: commodity derivative gains and losses, alternative revenue programmes, leases. An oil
  producer's total revenue can be below its contract revenue because hedge losses are netted in (Murphy, SM Energy,
  Ovintiv); a utility's contract revenue is below its total operating revenue (NextEra, Duke);
- **lessor accounting**: since ASC 842 (2019), landlords tag rent as `OperatingLeaseLeaseIncome`;
- **a tag that is simply wrong**: Flowserve's 10-Ks tagged `Revenues` as 0 next to the real $3.9bn of contract revenue.

A concept map that takes "the first concept in priority order" therefore makes silent choices. The Brain's shared map
(BOT 3 `pitfund.LABELS` = BOT 1 `factor_data.py` FLOW) picked the 0 for Flowserve, which made FB64's 2020 Flowserve decision
INSUFFICIENT EVIDENCE, and lacks the lease-income and hospital revenue concepts, which froze Equity Residential's revenue at
2019 and HCA's at 2014.

## Evidence from the Brain's data (registry, 155 snapshots)

{table(["Company", "Snapshot", "Finding", "Detail", "Likely cause (hypothesis for review)"], uniq[:20])}

## Rule the FB68 engine uses

Take the first concept in priority order, but skip a zero when another revenue concept has a value for the same period,
and add lease-income and hospital revenue concepts at the end of the list. Each pick names its concept. Differences are
reported for review; nothing is changed automatically in BOT 1's or BOT 3's code.

## Sources

- Deloitte Roadmap, revenue recognition 6.7 (ASC 606-10-32-2A sales and similar taxes)
- `state/fb68/data_defects.json` (the full registry)

## Related

{link('Financial data defect registry')} · {link('A revenue concept the shared map does not know makes the latest year look years old')} · {link("A REIT's earnings are measured as funds from operations, not net income")} · {link('A zero in a revenue tag can hide the real revenue under another concept')}
"""
    return t, fm(t, "accounting", [], ["state/fb68/data_defects.json"]) + body


def rates():
    t = "Interest-rate changes reach every sector through a different channel"
    rows = []
    for tk, cik, sic, k in (("SIVB", 719739, "6022", "htm_unrealized_loss_to_equity"), ("JPM", 19617, "6021", "net_interest_income"),
                            ("AEP", 4904, "4911", "interest_coverage"), ("DUK", 1326160, "4931", "interest_coverage"), ("O", 726728, "6798", "debt_to_ebitda"),
                            ("PLD", 1045609, "6798", "debt_to_ebitda"), ("META", 1326801, "7370", "interest_coverage"), ("MDGL", 1157601, "2834", "cash_and_short_investments")):
        S, m = comp(cik, sic)
        v = mv(m, k)
        fmtv = pct(v) if k.endswith("equity") else money(v) if k in ("net_interest_income", "cash_and_short_investments") else x(v)
        rows.append([company_link(tk), m["profile"], k.replace("_", " "), fmtv, m["fiscal_year"][:4]])
    body = f"""## Idea

A change in interest rates is one event with different mechanisms by sector, so the analysis starts by naming the channel:

| Sector | Main channel | What to measure |
|---|---|---|
| Banks | asset yields vs deposit costs; value of fixed-rate securities | net interest income trend; unrealised losses on HTM and AFS securities against equity; deposit outflows |
| Insurers | reinvestment yield on the float; value of bond portfolios | investment income; unrealised losses (mostly AFS, through equity) |
| Utilities | refinancing cost; allowed returns reset only at rate cases | interest cover; current debt to refinance; time to next rate case |
| REITs | refinancing cost; cap rates (property values) | debt / EBITDA; debt maturities; FFO sensitivity |
| Long-duration growth companies | discount rate on distant cash flows | little debt; valuation, not solvency |
| Pre-revenue companies | cost and availability of equity funding | runway; share issuance |

## Evidence from the Brain's data (latest 10-K; SVB's last)

{table(["Company", "Profile", "Channel measure", "Value", "FY"], rows)}

SVB's 2022 10-K showed unrealised held-to-maturity losses of about 95% of equity ({link('Banks are analysed through net interest income, credit losses and capital, not revenue and margins')});
the utilities' interest cover near 2.4x to 2.6x leaves little room for higher refinancing costs before rate relief; the REITs
carry about 5x debt / EBITDA; Meta's interest cover is above 70x, so for it rates are a valuation question, not a solvency one.

## Pitfalls

- The same rate move can help a bank's income (higher asset yields) while hurting its capital (securities values).
- Fixed-rate debt delays the effect until refinancing; read maturity schedules in the notes (text, not XBRL).

## Sources

- SEC companyfacts (`data/fb68/sec/`); Federal Reserve SVB review (28 April 2023)

## Related

{link('Utility leverage is judged against the rate base and cash flow, not against industrial companies')} · {link("A REIT's earnings are measured as funds from operations, not net income")} · {link('A pre-revenue company is analysed by cash runway, burn and dilution, not by margins')}
"""
    return t, fm(t, "macro", [], ["data/fb68/sec"]) + body


def fcf():
    t = "Free cash flow can fall while revenue rises"
    best = []
    idx = json.loads((ROOT / "state" / "fb68" / "companies.json").read_text())["rows"]
    for r in idx:
        if r["source"] != "FB68" or r["profile"] in ("BANK", "INSURER", "REIT", "PRE_REVENUE_BIOTECH"):
            continue
        S = M.Statements.load(r["cik"])
        ys = S.fiscal_years()
        for a, b in zip(ys[-6:], ys[-5:]):
            ra, rb, oa, ob, ca, cb = (S.get(k, y) for k, y in (("revenue", a), ("revenue", b), ("ocf", a), ("ocf", b), ("capex", a), ("capex", b)))
            if all((ra, rb, oa, ob, ca, cb)) and rb["value"] > ra["value"] * 1.05:
                fa, fb_ = oa["value"] - ca["value"], ob["value"] - cb["value"]
                if fb_ < fa and fa > 0:
                    best.append((fb_ / fa - 1, r, a, b, ra, rb, oa, ob, ca, cb))
    best.sort(key=lambda z: z[0])
    rows = []
    for d, r, a, b, ra, rb, oa, ob, ca, cb in best[:6]:
        rows.append([f"[[{r['title']}]]", f"{a[:4]}->{b[:4]}", pct(rb["value"] / ra["value"] - 1), money(oa["value"] - ca["value"]), money(ob["value"] - cb["value"]),
                     money(ob["value"] - oa["value"]), money(-(cb["value"] - ca["value"]))])
    body = f"""## Idea

Free cash flow is operating cash flow minus capital expenditure. Revenue growth reaches it only through operating cash
flow, and two things can take it away on the way: working capital (receivables and inventory growing with sales, or faster)
and investment (capex rising ahead of future capacity). A rising top line with falling free cash flow is therefore a
question with a structured answer: split the change into the part from operating cash flow and the part from capex,
then look inside operating cash flow at working capital, before reaching for a story.

## Evidence from the Brain's data: the largest cases in the research set

Companies whose revenue grew more than 5% in a year while free cash flow fell, ranked by the fall:

{table(["Company", "Years", "Revenue growth", "FCF before", "FCF after", "Change from operating cash flow", "Change from capex"], rows)}

The last two columns add up to the change in free cash flow. Where most of it comes from capex, the next question is what
the capex buys (capacity, AI data centres, a new plant) and whether it is recurring; where it comes from operating cash flow,
the next question is working capital (see each company note's receivable and inventory days) and one-off items in the
cash flow statement.

## Method the router applies (`router.plan`, intent FCF_BRIDGE)

1. Identify the company and the fiscal years (same fiscal-year basis).
2. Revenue, operating cash flow and capex for both years, each from its filing.
3. Split the change in FCF into operating cash flow and capex.
4. Working capital: receivable and inventory days.
5. Sector accounting: capitalised costs, leases, regulated assets.
6. Observations (filed numbers) apart from hypotheses (causes the filings do not state).

## Sources

- SEC companyfacts (`data/fb68/sec/`)

## Related

{link('Order backlog and working capital show an industrial cycle before revenue does')} · {link('Semiconductor results swing with the inventory cycle, so margins are read over a cycle')}
"""
    return t, fm(t, "corporate-finance", [], ["data/fb68/sec"]) + body


def stops():
    t = "A stop-loss order fills at the next available price, not at the stop"
    gaps = []
    for base in (ROOT / "data" / "fb64" / "cases", ROOT / "data" / "fb631" / "cases"):
        for p in sorted(base.glob("*/results/simulation.json")):
            s = json.loads(p.read_text())
            o = s.get("counterfactual_candidate_order") or {}
            dec = json.loads((p.parent.parent / "decision" / "decision.json").read_text())
            order = (dec.get("decision") or {}).get("order") or {}
            if o.get("reason") == "stop" and order.get("stop") and o.get("exit_price"):
                gaps.append((o["exit_price"] / order["stop"] - 1, p.parent.parent.name, o["exit"]))
    gaps.sort()
    n = len(gaps)
    worse = [g for g in gaps if g[0] < -0.0015]
    rows = [[c, e, pct(g)] for g, c, e in gaps[:6]]
    body = f"""## Idea

A stop-loss is an instruction to sell at market once the price trades at or below a level. If the price opens below the
stop (after news overnight or over a weekend), the sale fills at that lower open, not at the stop. The planned loss is the
distance to the stop; the realised loss can be much larger. FB63.1's execution rule models this: the exit price is the
lower of the session's open and the stop, minus 10 basis points of cost.

Position sizing has its own trap: rounding the share count up can push the planned risk over the limit. The FB46 risk
officer rejected five FB64 candidate orders for risk of a few cents over $500 (the stop-rounding defect, fixed on BOT 3's
cio-631.1 branch, not yet merged).

## Evidence from the Brain's data (FB63.1 and FB64 candidate orders that hit their stop)

{n} candidate orders were stopped out; {len(worse)} filled more than 0.15% below the stop (the cost alone is 0.10%).
The largest gaps:

{table(["Case", "Exit day", "Fill vs stop"], rows)}

These are derived figures from BOT 3's simulation records (no raw price is stored in the repo).

## Sources

- `tools/fb631/strategy.trade` (the written execution rule); `data/fb64/cases/*/results/simulation.json`
- FB64 risk vetoes: `state/fb68/rejections.json`

## Related

{link('Why FB64 approved no investments')} · {link('A big one-day move confirmed by a second source is news, not a data error')}
"""
    return t, fm(t, "trading", [], ["data/fb64/cases/*/results/simulation.json"]) + body


def track_record():
    t = "A strategy's own backtest is the first evidence against it"
    rj = json.loads((ROOT / "state" / "fb68" / "rejections.json").read_text())
    tr = rj["track_record_by_date"]
    rows = [[d, v[0][:200]] for d, v in tr.items() if v and v[0] != "None"]
    body = f"""## Idea

Before an investment approach is allowed to trade, its own history, tested exactly as it would have traded and using only
trades closed before the decision day, is the first evidence for or against it. FB63 set the bar: at least 24 formation
months, a positive mean excess return over SPY, t of at least 2, and a positive mean in both halves of the record. A
record that is too short is not evidence of an edge; a record that is long enough and negative is evidence against one.

Two statistical points matter. Overlapping one-year holding periods are not independent, so counting trades overstates the
evidence; the test averages each formation month first. And a positive first half followed by a negative second half is a
warning that the edge, if it ever existed, decayed: the both-halves rule catches that.

## Evidence from the Brain's data: the CIO approach on every FB64 decision day

{table(["Decision day", "Track record as sealed"], rows)}

From mid-2019 on, the record was long enough and negative every time. That is why the Brain approved no investment:
{link('Why FB64 approved no investments')}.

## Sources

- `tools/fb631/strategy.validated_edge`; FB64 decision records; `state/fb68/rejections.json`

## Related

{link('00 - Financial Brain 64.0 100-Decision Challenge')} · {link('A backtest must use the numbers as first filed')}
"""
    return t, fm(t, "quantitative", [], ["state/fb68/rejections.json"]) + body


NOTES = [banks, insurers, reits, utilities, pre_revenue, semis, oil, industrial, consumer, shares, spac, deadlines, which_revenue, rates, fcf, stops, track_record]


def write() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    done = []
    for f in NOTES:
        t, text = f()
        (OUT / f"{t}.md").write_text(text)
        done.append(t)
    return {"written": len(done), "titles": done}
