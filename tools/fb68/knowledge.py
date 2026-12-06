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

- Nareit, Funds From Operations White Paper, 2018 restatement: www.reit.com/sites/default/files/2018-FFO-white-paper-(11-27-18).pdf
- Nareit glossary, FFO: reit.com/glossary-detail/funds-operation-ffo
- SEC companyfacts (`data/fb68/sec/`)

## Related

{link('Real Estate sector research')} · {link('Interest-rate changes reach every sector through a different channel')} · {link('Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income')} · {link("A landlord's revenue moved to a lease-income tag in 2019")}
"""
    return t, fm(t, "real-estate", ["sector/real-estate"], ["www.reit.com/sites/default/files/2018-FFO-white-paper-(11-27-18).pdf", "data/fb68/sec"]) + body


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

{company_link('SMR')} · {link('A backtest must use the numbers as first filed')} · {link('A ticker is an identity only on a date')} · {link('First-filed early years of a SPAC successor belong to the shell')} · {link("An SEC fact's fiscal-period tag describes the filing, not the figure")} · {link('Demo 4 - The reporting identity of a SPAC-born company (NuScale Power)')} · {link("Lesson - reporting identity - a SPAC successor's first filings describe the shell, not the company")}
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
officer rejected five FB64 candidate orders for risk of a few cents over $500 (the stop-rounding defect, fixed by BOT 3 in
cio-631.1, `tools/fb631/v2.py`, merged into main on 6 Dec 2026; FB64's records stay on the frozen cio-631).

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


# ------------------------------------------------------------------------------------------------ the six domains without a method note before (FB68 Part 6)
def _dur_series(S, concepts, last=8):
    out = {}
    for c in concepts:
        for end, r in S.dur.get(c, {}).items():
            out.setdefault(end[:4], (r["val"], c, r["accn"]))
    return dict(sorted(out.items())[-last:])


def fx():
    t = "A stronger dollar reaches a multinational through cash, revenue and transaction gains, each reported separately"
    co = (("CAT", 18230), ("DE", 315189), ("HON", 773840), ("PG", 80424), ("NKE", 320187), ("XOM", 34088))
    cash = ["EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents", "EffectOfExchangeRateOnCashAndCashEquivalents"]
    txn = ["ForeignCurrencyTransactionGainLossBeforeTax"]
    years = [str(y) for y in range(2019, 2026)]
    rows, neg22, n22, trows = [], 0, 0, []
    for tk, cik in co:
        S = M.Statements.load(cik)
        cs, ts = _dur_series(S, cash, 12), _dur_series(S, txn, 12)
        if any(y in cs for y in years):
            rows.append([company_link(tk)] + [money(cs[y][0]) if y in cs else "—" for y in years])
        if "2022" in cs:
            n22 += 1
            neg22 += cs["2022"][0] < 0
        if ts:
            trows.append([company_link(tk)] + [money(ts[y][0]) if y in ts else "—" for y in years])
    body = f"""## Idea

A US company that earns abroad is exposed to the dollar in three separate places, and the filings report each one on its
own line:

1. **Translation of foreign cash.** Cash held in euros or yen is worth fewer dollars when the dollar strengthens. The cash
   flow statement shows this as the "effect of exchange rate changes on cash", a reconciling line outside operating,
   investing and financing cash flow.
2. **Translation of revenue and profit.** Foreign sales convert into fewer dollars. This is inside revenue and is not a
   separate XBRL fact; companies describe it in the results discussion ("excluding currency, sales grew x%").
3. **Transaction gains and losses.** Receivables, payables and loans in a foreign currency are revalued through the income
   statement (`ForeignCurrencyTransactionGainLossBeforeTax`), net of any hedges.

So "currency hurt the company" is three different claims. The research step is to say which channel is meant and read the
matching line, and to compare growth "at constant currency" when the company gives it.

## Evidence from the Brain's data: effect of exchange rates on cash (fiscal years)

{table(["Company"] + years, rows)}

In fiscal 2022, {neg22} of the {n22} companies reporting the line showed a negative effect on cash. Procter & Gamble's
fiscal year ends in June and Nike's in May, so their "2022" covers mostly calendar 2021-2022; comparing fiscal years
across companies needs that alignment first.

## Transaction gains and losses through the income statement

{table(["Company"] + years, trows) if trows else "No company in the set files the line."}

Transaction gains and losses change sign from year to year and between companies in the same year (2021: Caterpillar a
gain, Deere a loss), because they depend on each company's currency mix and hedging, not on the dollar alone.

## Pitfalls

- The cash line is not a profit or loss; excluding it from free cash flow is correct.
- Revenue "at constant currency" is a company calculation, not an XBRL fact: quote it from the filing text with the source.
- Hedging moves the effect between lines (into other comprehensive income for designated hedges).

## Sources

- SEC companyfacts snapshots in `data/fb68/sec/` (concepts named above, latest presentation filed per fiscal year)

## Related

{link('Interest-rate changes reach every sector through a different channel')} · {link("Gross margin and inventory turns show a consumer company's pricing power")} · {link("An oil producer's cash flow follows the commodity price, so leverage is tested at low prices")}
"""
    return t, fm(t, "fx", ["sector/industrials", "sector/consumer-staples"], ["data/fb68/sec"]) + body


def _dgs10():
    """10-year Treasury yields the FB64 and FB63.1 decision records sealed (FRED DGS10, last observation before each decision)."""
    import glob
    import re
    out = {}
    for p in sorted(glob.glob(str(ROOT / "data" / "fb64" / "cases" / "FB64-[AB]-*" / "decision" / "decision.json")) +
                    glob.glob(str(ROOT / "data" / "fb631" / "cases" / "*" / "decision" / "decision.json"))):
        d = json.loads(Path(p).read_text())
        dd = d.get("decision") or d
        a = ((dd.get("valuation") or {}).get("assumptions") or {}).get("built_as", "")
        m = re.search(r"10-year Treasury ([\d.]+)%", a)
        day = (d.get("decision_timestamp") or "")[:10]
        if m and day:
            out[day] = float(m.group(1))
    return dict(sorted(out.items()))


def fixed_income():
    t = "A bond portfolio's loss from a rise in yields is about its duration times the change in yield"
    y = _dgs10()
    banks = (("SIVB", 719739), ("JPM", 19617), ("BAC", 70858), ("WFC", 72971), ("C", 831001), ("USB", 36104), ("PNC", 713676))
    rows = []
    d21, d22a, d22b = y.get("2021-12-31"), y.get("2022-09-30"), y.get("2023-03-31")
    for tk, cik in banks:
        S = M.Statements.load(cik)
        ha, hf = S.get("htm_amortized", "2022-12-31"), S.get("htm_fair", "2022-12-31")
        eq = S.get("equity", "2022-12-31")
        if not (ha and hf and ha["value"]):
            rows.append([company_link(tk), "—", "—", "—", "—", "—"])
            continue
        loss = hf["value"] / ha["value"] - 1
        lo = -loss / ((d22a - d21) / 100) if d21 and d22a else None
        hi = -loss / ((d22b - d21) / 100) if d21 and d22b else None
        rng = f"{min(lo, hi):.1f} to {max(lo, hi):.1f} years" if lo and hi else "n/a"
        rows.append([company_link(tk), money(ha["value"]), money(hf["value"]), pct(loss), rng,
                     pct((hf["value"] - ha["value"]) / eq["value"]) if eq and eq["value"] else "—"])
    S = M.Statements.load(719739)
    buckets = []
    for lab, c in (("within 1 year", "HeldToMaturitySecuritiesDebtMaturitiesWithinOneYearNetCarryingAmount"),
                   ("1 to 5 years", "HeldToMaturitySecuritiesDebtMaturitiesAfterOneThroughFiveYearsNetCarryingAmount"),
                   ("5 to 10 years", "HeldToMaturitySecuritiesDebtMaturitiesAfterFiveThroughTenYearsNetCarryingAmount"),
                   ("after 10 years", "HeldToMaturitySecuritiesDebtMaturitiesAfterTenYearsNetCarryingAmount")):
        r = S.inst.get(c, {}).get("2022-12-31")
        if r:
            buckets.append([lab, money(r["val"]), r["val"]])
    tot = sum(b[2] for b in buckets)
    long_share = buckets[-1][2] / tot if tot and buckets and buckets[-1][0] == "after 10 years" else None
    buckets = [b[:2] for b in buckets]
    ylines = ", ".join(f"{k} {v:.2f}%" for k, v in y.items() if k >= "2021-06-30" and k <= "2023-09-30")
    body = f"""## Idea

A fixed-rate bond's price falls when market yields rise. To a first approximation the percentage price change equals minus
the bond's (modified) duration times the change in yield: a portfolio with a duration of 6 years loses about 6% for each
1 percentage point rise. Duration is roughly the weighted average time to the cash flows, so long maturities and low
coupons mean high duration. Mortgage-backed securities lengthen when rates rise, because fewer borrowers prepay.

Working backwards gives a check that needs no portfolio detail: an observed loss divided by the yield change is the
duration the portfolio behaved as if it had.

## Evidence from the Brain's data: banks' held-to-maturity securities at the end of 2022

The 10-year Treasury yields sealed in the FB64 and FB63.1 decision records (FRED DGS10, last observation before each
decision): {ylines}. The end-2022 value is not among them, so the yield change since the end of 2021 is bracketed by the
September 2022 and March 2023 observations.

{table(["Bank", "HTM amortised cost", "HTM fair value", "Price change", "Implied duration (10-year yield change)", "Unrealised loss / equity"], rows)}

SVB Financial's and Bank of America's held-to-maturity books lost a similar share of their value; at roughly the 2.0 to
2.2 point rise in the 10-year yield, both behaved like portfolios with a duration of about 7 to 8 years. The difference
that mattered was the last column: the size of the loss against equity, and whether depositors stayed (SVB failed on
10 March 2023; see [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]).

SVB's 2022 10-K splits its held-to-maturity book by contractual maturity (carrying amounts):

{table(["Maturity", "Carrying amount"], buckets)}

{pct(long_share)} of it matures after ten years, the high-duration end.

## Pitfalls

- The implied duration uses the 10-year Treasury; mortgage-backed securities track mortgage rates and spreads, so treat it as
  an approximation, not a measurement of the portfolio.
- Held-to-maturity accounting keeps these losses out of earnings and regulatory capital (for most banks); they are real
  economic losses if the securities must be sold.
- Convexity makes the duration rule less accurate for large yield moves.

## Sources

- SEC companyfacts (`data/fb68/sec/`): held-to-maturity amortised cost and fair value, maturity buckets
- SVB closure date: FDIC, Failed Bank List, Silicon Valley Bank (fdic.gov/resources/resolutions/bank-failures/failed-bank-list/silicon-valley.html)
- 10-year Treasury yields: FRED series DGS10 as sealed in `data/fb64/cases/*/decision/decision.json` and `data/fb631/cases/*/decision/decision.json`

## Related

{link('Banks are analysed through net interest income, credit losses and capital, not revenue and margins')} · {link('Interest-rate changes reach every sector through a different channel')} · {link('The yield curve inverted before each recession since 2000, and the date of a recession is known only months later')}
"""
    return t, fm(t, "fixed-income", ["sector/financials"], ["data/fb68/sec", "data/fb64/cases/*/decision/decision.json"]) + body


def derivatives():
    t = "Derivative gains and losses are hedging results, so they are read beside the exposure they offset"
    co = (("AEP", 4904, "GainLossOnDerivativeInstrumentsNetPretax"), ("DUK", 1326160, "GainLossOnDerivativeInstrumentsNetPretax"),
          ("SO", 92122, "DerivativeGainLossOnDerivativeNet"), ("D", 715957, "DerivativeGainLossOnDerivativeNet"),
          ("PGR", 80661, "DerivativeGainLossOnDerivativeNet"), ("ALL", 899051, "DerivativeGainLossOnDerivativeNet"),
          ("CAT", 18230, "DerivativeInstrumentsNotDesignatedAsHedgingInstrumentsGainLossNet"),
          ("XOM", 34088, "GainLossOnDerivativeInstrumentsNetPretax"), ("NUE", 73309, "DerivativeInstrumentsNotDesignatedAsHedgingInstrumentsGainLossNet"))
    years = [str(y) for y in range(2017, 2026)]
    rows, swings = [], []
    for tk, cik, c in co:
        try:
            S = M.Statements.load(cik)
        except FileNotFoundError:
            continue
        sr = _dur_series(S, [c], 12)
        if not any(y in sr for y in years):
            continue
        rows.append([company_link(tk), c] + [money(sr[y][0]) if y in sr else "—" for y in years])
        ks = [y for y in years if y in sr]
        for a, b in zip(ks, ks[1:]):
            if int(b) == int(a) + 1:
                swings.append((abs(sr[b][0] - sr[a][0]), tk, a, sr[a][0], b, sr[b][0]))
    bal = []
    for tk, cik in (("JPM", 19617), ("C", 831001), ("WFC", 72971), ("CAT", 18230), ("CVX", 93410), ("INTC", 50863)):
        S = M.Statements.load(cik)
        a = sorted(S.inst.get("DerivativeAssets", {}).items())
        l = sorted(S.inst.get("DerivativeLiabilities", {}).items())
        eq = S.get("equity", a[-1][0]) if a else None
        if a and l:
            bal.append([company_link(tk), a[-1][0][:10], money(a[-1][1]["val"]), money(l[-1][1]["val"]), money(eq["value"]) if eq else "—"])
    body = f"""## Idea

Companies use derivatives (swaps, forwards, futures, options) mostly to offset an exposure they already have: a utility
fixes the price of the fuel and power it buys, an insurer hedges its bond portfolio, a manufacturer hedges commodity
inputs and currencies. The derivative's gain or loss is only half of the picture; the other half is the change in the
cost or value it protects. A gain on a fuel hedge comes with a higher fuel bill.

Accounting decides where the result appears. Designated cash-flow hedges park the result in other comprehensive income
until the hedged item hits earnings; fair-value hedges and undesignated derivatives run through earnings at once, so
earnings jump with market prices while the business has not changed. Research therefore asks three questions: what is
hedged, which accounting applies, and is the derivative line large against earnings.

## Evidence from the Brain's data: derivative gains (losses) recognised in income, fiscal years

{table(["Company", "Concept"] + years, rows)}

{(lambda w: f"The largest one-year swing in the table: {w[1]} went from {money(w[3])} in {w[2]} to {money(w[5])} in {w[4]}." if w else "")(max(swings) if swings else None)}
Many companies file this line only in some years, or under a different concept, so blanks are common. A hedge result is
not an operating result of the year, which is why analysts exclude undesignated hedge results from "adjusted" earnings
and why the Brain treats the line as an explanation, not as evidence of profitability.

## Derivative positions on the balance sheet (latest 10-K)

{table(["Company", "Date", "Derivative assets", "Derivative liabilities", "Equity"], bal)}

Balance-sheet derivative values are shown after netting agreements and collateral, so a dealer bank's are a small
fraction of the notional amounts it has traded; neither figure is a measure of risk on its own.

## Pitfalls

- A derivative gain is not free income: look for the offsetting cost or value change.
- Some companies file the hedge result under a different concept each year; check the concept before comparing years.
- Notional amounts overstate exposure; fair values after netting understate gross positions.

## Sources

- SEC companyfacts (`data/fb68/sec/`), concepts named in the table

## Related

{link('Utility leverage is judged against the rate base and cash flow, not against industrial companies')} · {link('Insurers are analysed through underwriting results and reserves, not margins on revenue')} · {link("An oil producer's cash flow follows the commodity price, so leverage is tested at low prices")}
"""
    return t, fm(t, "derivatives", ["sector/utilities"], ["data/fb68/sec"]) + body


def portfolio():
    t = "Diversified, volatility-scaled portfolios gave up little return for much smaller drawdowns in the Brain's backtests"
    bt = json.loads((ROOT / "state" / "backtest_results.json").read_text())
    rows = [[k, pct(v["cagr"]), pct(v["vol"]), f"{v['sharpe']:.2f}", pct(v["max_dd"]), v.get("description", "")[:90]]
            for k, v in bt["strategies"].items()]
    lt = json.loads((ROOT / "state" / "fb40_longterm.json").read_text())
    b = lt["benchmark"]
    elig = sum(1 for r in lt["rows"] if r.get("eligible"))
    e2 = sum(1 for r in lt["rows"] if not r.get("E2_luck_adjusted"))
    e3 = sum(1 for r in lt["rows"] if not r.get("E3_beats_benchmark"))
    body = f"""## Idea

A portfolio's risk is not the sum of its holdings' risks: assets that do not fall together offset each other, so a mix
can have lower volatility and shallower drawdowns than its parts. Two portfolio rules exploit this: spreading across
asset classes, and sizing each holding by the inverse of its volatility (so a volatile asset gets a smaller weight)
with the whole portfolio scaled to a volatility target. The price is usually some return in strong equity markets.

The Brain's own bots apply the same idea to risk budgets: the FB46 risk officer limits each order to the smaller of
$500 and 1% of equity at its stop, and limits correlated same-direction positions together to 1.5 times that (`$750`);
the kill switch stops trading at a 2% daily loss or an 8% drawdown (`bot/killswitch.py`).

## Evidence from the Brain's data: the long-term bot's backtests ({bt['start']} to {bt['end']}, {bt['cost_bps']} bp costs)

{table(["Strategy", "CAGR", "Volatility", "Sharpe", "Max drawdown", "Rule"], rows)}

The diversified, inverse-volatility portfolio (CORE) earned about the S&P 500's annual return with about half its
volatility and less than a third of its worst drawdown. In the separate FB40 walk-forward study (1999-2026, {lt['n_trials']}
trials), buying and holding the S&P 500 fund returned {pct(b['cagr'])} a year with a worst drawdown of {pct(b['maxdd'])}; {elig} of the {len(lt['rows'])}
tested portfolios passed every eligibility test: {e2} failed the luck-adjusted test (E2, the result after allowing for the
number of trials) and {e3} did not beat the benchmark (E3). Smaller drawdowns were common; a reliable excess return was not.

## Pitfalls

- These are backtests: the rules were chosen knowing history, and {lt['n_trials']} trials inflate the best result
  ({link('A rule picked from many tests will do worse live')}).
- Correlations rise in crises, so diversification is weakest when it is needed most.
- Volatility targeting reacts after volatility rises; it does not prevent a fast crash.

## Sources

- `state/backtest_results.json` (long-term bot backtest, generated {bt['generated']}); `state/fb40_longterm.json`
- Risk limits: `tools/fb46/cro.py`, `bot/killswitch.py`

## Related

{link("Momentum across asset classes is the long-term bot's edge")} · {link('Macro and crash filters have not beaten the plain momentum rule')} · {link('Position size is set by the risk budget and the distance to the stop, not by conviction')}
"""
    return t, fm(t, "portfolio", [], ["state/backtest_results.json", "state/fb40_longterm.json"]) + body


def risk_sizing():
    t = "Position size is set by the risk budget and the distance to the stop, not by conviction"
    import glob
    rs = []
    for p in sorted(glob.glob(str(ROOT / "data" / "fb64" / "cases" / "FB64-[AB]-*" / "decision" / "decision.json"))):
        d = json.loads(Path(p).read_text())
        o = (d.get("decision") or {}).get("order") or {}
        if o.get("qty") and o.get("price") and o.get("stop"):
            rs.append((o["qty"] * (o["price"] - o["stop"]), o["qty"], o["price"], o["stop"], d["case"], o.get("sizing_rule", "")))
    rs.sort()
    over = [r for r in rs if r[0] > 500]
    vals = [r[0] for r in rs]
    med = sorted(vals)[len(vals) // 2] if vals else None
    rows = [[r[4], r[1], f"${r[2]:,.2f}", f"${r[3]:,.2f}", f"${r[0]:,.2f}"] for r in over]
    rule = rs[0][5] if rs else ""
    body = f"""## Idea

Fixed-fractional sizing starts from how much the account may lose if the trade is wrong, not from how good the idea
looks. With a risk budget R per trade and a stop at distance (entry - stop), the position is R / (entry - stop) shares.
A wider stop means fewer shares for the same risk. The FB63-FB64 CIO uses R = $500 (the smaller of $500 and 1% of
equity) and a 15% stop, which gives a notional of about $3,333 ("{rule}").

Two practical details matter. Share counts are whole numbers, and the stop is rounded to the cent after the share count is
fixed, so the realised risk can land a few cents either side of R. And a stop is not a guaranteed exit: a gap through it
makes the actual loss larger than R ({link('A stop-loss order fills at the next available price, not at the stop')}).

## Evidence from the Brain's data: the {len(rs)} FB64 candidate orders

Planned risk per order (shares x (entry - stop)): lowest ${min(vals):,.2f}, median ${med:,.2f}, highest ${max(vals):,.2f}.
{len(over)} orders came out above the $500 limit after rounding, and the FB46 risk officer rejected them:

{table(["Case", "Shares", "Entry", "Stop", "Planned risk"], rows)}

That is the stop-rounding defect: correct risk control (the limit held), wrong sizing arithmetic upstream. BOT 3's
cio-631.1 (`tools/fb631/v2.py`, merged into main on 6 Dec 2026) sizes from the rounded stop; FB64's records stay on the
frozen cio-631, and in none of these cases was the veto the decisive reason for no buy ([[Research verdicts for the FB64 decisions]]).

## Pitfalls

- Sizing from conviction ("this one is a strong buy, double it") concentrates risk in the trades the model likes most,
  which are not reliably the ones that work ({link('A small sample cannot tell skill from luck')}).
- Round the stop first, then size; or size with a margin under the limit.
- Risk per trade is not portfolio risk: correlated positions share one budget ({link("Diversified, volatility-scaled portfolios gave up little return for much smaller drawdowns in the Brain's backtests")}).

## Sources

- FB64 candidate orders: `data/fb64/cases/*/decision/decision.json` (`order`, `risk_review`)
- Limits: `tools/fb46/cro.py`, `bot/killswitch.py` (1% risk per order)

## Related

{link('A kill switch belongs in code, not in a prompt')} · {link('Why FB64 approved no investments')}
"""
    return t, fm(t, "risk", [], ["data/fb64/cases/*/decision/decision.json"]) + body


NBER = [("2001-03", "2001-11", "2001-11-26"), ("2007-12", "2009-06", "2008-12-01"), ("2020-02", "2020-04", "2020-06-08")]


def curve_history():
    t = "The yield curve inverted before each recession since 2000, and the date of a recession is known only months later"
    mac = json.loads((ROOT / "state" / "macro.json").read_text())
    s = mac["series"]["T10Y3M"]
    pts = list(zip(s["dates"], s["values"]))
    eps, cur = [], None
    for d, v in pts:
        if v is None:
            continue
        if v < 0 and cur is None:
            cur = [d, d, v]
        elif v < 0:
            cur[1], cur[2] = d, min(cur[2], v)
        elif cur is not None:
            eps.append(cur)
            cur = None
    if cur:
        eps.append(cur)
    # merge inversions separated by under 13 weeks of positive readings
    merged = []
    for e in eps:
        if merged and (date_of(e[0]) - date_of(merged[-1][1])).days < 91:
            merged[-1][1], merged[-1][2] = e[1], min(merged[-1][2], e[2])
        else:
            merged.append(list(e))
    rows = []
    for a, b, lo in merged:
        nxt = next((n for n in NBER if n[0] >= a[:7]), None)
        lead = ((int(nxt[0][:4]) - int(a[:4])) * 12 + int(nxt[0][5:7]) - int(a[5:7])) if nxt else None
        rows.append([a, b, f"{lo:+.2f}", f"{nxt[0]} (announced {nxt[2]})" if nxt else "none dated by NBER as of the data",
                     (f"{lead} month" + ("s" if lead != 1 else "")) if lead is not None else "—"])
    longest = max(merged, key=lambda e: (date_of(e[1]) - date_of(e[0])).days)
    deepest = min(merged, key=lambda e: e[2])
    last = pts[-1]
    body = f"""## Idea

When short-term Treasury yields rise above long-term yields (an inverted curve), markets are pricing future rate cuts,
usually because they expect weaker growth. The spread between the 10-year and the 3-month Treasury yield (FRED series
T10Y3M) inverted before each of the three US recessions since 2000. Two cautions come with that history: the lead time
varies by more than a year, and the official recession dates are fixed by the NBER's Business Cycle Dating Committee
months after the fact, so a historical decision may never use a recession date before its announcement.

## Evidence from the Brain's data: inversion episodes, weekly T10Y3M {s['dates'][0]} to {last[0]}

{table(["Inversion began", "Last inverted week", "Deepest (pp)", "Next NBER peak (announced)", "Lead to peak"], rows)}

Episodes separated by fewer than 13 weeks of positive readings are merged. The latest reading is {last[1]:+.2f} pp on {last[0]}.
The longest episode began on {longest[0]} and lasted {(date_of(longest[1]) - date_of(longest[0])).days // 7} weeks; the deepest began on {deepest[0]} ({deepest[2]:+.2f} pp).
Lead to peak counts from the first inverted week. As of the data, the NBER has dated no recession after the episode that
began on {merged[-1][0]}, so that episode tests the rule rather than confirming it.

## Point-in-time use

- The NBER announced the March 2001 peak on 26 November 2001, the December 2007 peak on 1 December 2008 and the February 2020
  peak on 8 June 2020. A replay that "knows" a recession started before those dates leaks future information.
- The curve itself is known daily, without revision, so it can be used as of any date.
- The Brain's macro panel treats the curve as context, not as a trading rule ({link('Recession lights are context, not trading rules')}).

## Sources

- FRED series T10Y3M, as stored in `state/macro.json` (source {mac['source']}, generated {mac['generated'][:10]})
- NBER, US Business Cycle Expansions and Contractions, and Business Cycle Dating Committee announcements (nber.org/research/business-cycle-dating)

## Related

{link('Interest-rate changes reach every sector through a different channel')} · {link("A bond portfolio's loss from a rise in yields is about its duration times the change in yield")} · {link('Macro and crash filters have not beaten the plain momentum rule')}
"""
    return t, fm(t, "financial-history", [], ["state/macro.json", "nber.org/research/data/us-business-cycle-expansions-and-contractions"]) + body


def date_of(s):
    from datetime import date as _d
    return _d.fromisoformat(s[:10])


NOTES = [banks, insurers, reits, utilities, pre_revenue, semis, oil, industrial, consumer, shares, spac, deadlines, which_revenue, rates, fcf, stops, track_record, fx, fixed_income, derivatives, portfolio, risk_sizing, curve_history]


def write() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    done = []
    for f in NOTES:
        t, text = f()
        (OUT / f"{t}.md").write_text(text)
        done.append(t)
    return {"written": len(done), "titles": done}
