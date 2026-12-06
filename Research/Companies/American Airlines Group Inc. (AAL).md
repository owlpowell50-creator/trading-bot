---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 6201
ticker: AAL
sic: "4512"
research_profile: INDUSTRIAL
as_of: 2020-12-31
fiscal_year: 2019-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-12-31-XLI/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000006201.json
---

# American Airlines Group Inc. (AAL)

> [!info] Built only from SEC filings filed on or before 2020-12-31 (source: `data/fb64/cases/FB64-B-2020-12-31-XLI/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: American Airlines Group Inc.; CIK 6201; SIC 4512
- ticker used here: AAL
- research profile: **INDUSTRIAL** (SIC 4512 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-19)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $45.77bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000006201-20-000023 |
| Net income | $1.69bn | net_income | `NetIncomeLoss` 0000006201-20-000023 |
| Operating cash flow | $3.81bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000006201-20-000023 |
| Capital expenditure | $4.27bn | capex | `PaymentsToAcquireProductiveAssets` 0000006201-20-000023 |
| Total assets | $59.99bn | assets | `Assets` 0000006201-20-000023 |
| Equity | -$118.0m | equity | `StockholdersEquity` 0000006201-20-000023 |
| Cash | $290.0m | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000006201-20-000023 |
| Free cash flow | -$453.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000006201-20-000023; `PaymentsToAcquireProductiveAssets` 0000006201-20-000023 |
| Total debt | $23.64bn | long-term debt (non-current) + current debt | `LongTermDebt` 0000006201-20-000023; `LongTermDebtCurrent` 0000006201-20-000023 |
| Net margin | 3.7% | net income / revenue | `NetIncomeLoss` 0000006201-20-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000006201-20-000023 |
| Operating margin | 6.7% | operating income / revenue | `OperatingIncomeLoss` 0000006201-20-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000006201-20-000023 |
| Revenue growth | 2.8% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000006201-20-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000006201-20-000023 |
| EBITDA | $5.67bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000006201-20-000023; `DepreciationDepletionAndAmortization` 0000006201-20-000023 |
| Debt / EBITDA | 4.17x | total debt / EBITDA | `LongTermDebt` 0000006201-20-000023; `LongTermDebtCurrent` 0000006201-20-000023 |
| Interest coverage | 2.80x | operating income / interest expense | `OperatingIncomeLoss` 0000006201-20-000023; `InterestExpense` 0000006201-20-000023 |
| Operating cash flow / debt | 16.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000006201-20-000023; `LongTermDebt` 0000006201-20-000023 |
| Capex / depreciation | 1.64x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0000006201-20-000023; `DepreciationDepletionAndAmortization` 0000006201-20-000023 |
| Capex / operating cash flow | 111.9% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0000006201-20-000023; `NetCashProvidedByUsedInOperatingActivities` 0000006201-20-000023 |
| Capex / revenue | 9.3% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0000006201-20-000023; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000006201-20-000023 |
| Shares outstanding (cover page) | 426.1m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000006201-20-000023 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Long-term debt / equity: SUPPRESSED: negative equity (buybacks or losses): the ratio is meaningless
- Inventory days: UNAVAILABLE: missing inventory, cost_of_revenue (concepts ['InventoryNet'])
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2019-12-31

## Five fiscal years

| Item | 2015 | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|---|
| Revenue | $40.99bn | $40.14bn | $42.62bn | $44.54bn | $45.77bn |
| Net income | $7.61bn | $2.58bn | $1.28bn | $1.41bn | $1.69bn |
| Operating cash flow | $6.25bn | $6.52bn | $4.74bn | $3.53bn | $3.81bn |
| Capex | $6.15bn | $5.73bn | $5.97bn | $3.75bn | $4.27bn |
| Long-term debt | $18.33bn | $22.49bn | $21.82bn | $20.57bn | $20.90bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.8% a year from fiscal 2015 to 2019 ($40.99bn to $45.77bn).
- Free cash flow was -$453.0m against net income of $1.69bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 4.17x is above the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 2.80x is below the median of the 3 industrial companies in this set (6.05x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-12-31-XLI | 2020-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
