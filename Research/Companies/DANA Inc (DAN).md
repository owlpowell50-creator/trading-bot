---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 26780
ticker: DAN
sic: "3714"
research_profile: INDUSTRIAL
as_of: 2017-03-31
fiscal_year: 2016-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-03-31-XLI/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000026780.json
---

# DANA Inc (DAN)

> [!info] Built only from SEC filings filed on or before 2017-03-31 (source: `data/fb64/cases/FB64-A-2017-03-31-XLI/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: DANA Inc; CIK 26780; SIC 3714
- ticker used here: DAN
- research profile: **INDUSTRIAL** (SIC 3714 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2016-12-31 (10-K filed 2017-02-10)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $5.83bn | revenue | `SalesRevenueNet` 0000026780-17-000004 |
| Net income | $640.0m | net_income | `NetIncomeLoss` 0000026780-17-000004 |
| Operating cash flow | $384.0m | ocf | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0000026780-17-000004 |
| Capital expenditure | $322.0m | capex | `PaymentsToAcquireProductiveAssets` 0000026780-17-000004 |
| Total assets | $4.86bn | assets | `Assets` 0000026780-17-000004 |
| Equity | $1.16bn | equity | `StockholdersEquity` 0000026780-17-000004 |
| Cash | $707.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000026780-17-000004 |
| Free cash flow | $62.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0000026780-17-000004; `PaymentsToAcquireProductiveAssets` 0000026780-17-000004 |
| Total debt | $1.66bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0000026780-17-000004; `DebtCurrent` 0000026780-17-000004 |
| Net margin | 11.0% | net income / revenue | `NetIncomeLoss` 0000026780-17-000004; `SalesRevenueNet` 0000026780-17-000004 |
| Gross margin | 14.5% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `SalesRevenueNet` 0000026780-17-000004; `CostOfGoodsSold` 0000026780-17-000004 |
| Revenue growth | -3.9% | revenue / prior-year revenue - 1 | `SalesRevenueNet` 0000026780-17-000004; `SalesRevenueNet` 0000026780-17-000004 |
| EBITDA | $501.0m | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpense` 0000026780-17-000004; `Depreciation` 0000026780-17-000004 |
| Debt / EBITDA | 3.32x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0000026780-17-000004; `DebtCurrent` 0000026780-17-000004 |
| Interest coverage | 2.90x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpense` 0000026780-17-000004; `InterestExpense` 0000026780-17-000004 |
| Operating cash flow / debt | 23.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0000026780-17-000004; `LongTermDebtAndCapitalLeaseObligations` 0000026780-17-000004 |
| Long-term debt / equity | 1.44x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0000026780-17-000004; `DebtCurrent` 0000026780-17-000004 |
| Capex / depreciation | 1.86x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0000026780-17-000004; `Depreciation` 0000026780-17-000004 |
| Capex / operating cash flow | 83.9% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0000026780-17-000004; `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0000026780-17-000004 |
| Capex / revenue | 5.5% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0000026780-17-000004; `SalesRevenueNet` 0000026780-17-000004 |
| Inventory days | 47 days | inventory / cost of revenue x 365 | `InventoryNet` 0000026780-17-000004; `CostOfGoodsSold` 0000026780-17-000004 |
| Receivable days | 45 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000026780-17-000004; `SalesRevenueNet` 0000026780-17-000004 |
| Shares outstanding (cover page) | 144.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000026780-17-000004 |

Not reported as a number, with the reason:

- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2016-12-31

## Five fiscal years

| Item | 2012 | 2013 | 2014 | 2015 | 2016 |
|---|---|---|---|---|---|
| Revenue | $7.22bn | $6.77bn | $6.62bn | $6.06bn | $5.83bn |
| Net income | $300.0m | $244.0m | $319.0m | $159.0m | $640.0m |
| Operating cash flow | $339.0m | $577.0m | $510.0m | $406.0m | $384.0m |
| Capex | $164.0m | $209.0m | $234.0m | $260.0m | $322.0m |
| Long-term debt | $803.0m | $1.57bn | $1.59bn | $1.55bn | $1.59bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -5.2% a year from fiscal 2012 to 2016 ($7.22bn to $5.83bn).
- Free cash flow was $62.0m against net income of $640.0m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 3.32x is above the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 2.90x is below the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 14.5% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-03-31-XLI | 2017-03-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
