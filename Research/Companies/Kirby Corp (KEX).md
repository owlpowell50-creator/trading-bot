---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 56047
ticker: KEX
sic: "4400"
research_profile: INDUSTRIAL
as_of: 2019-12-31
fiscal_year: 2018-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-12-31-XLI/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000056047.json
---

# Kirby Corp (KEX)

> [!info] Built only from SEC filings filed on or before 2019-12-31 (source: `data/fb64/cases/FB64-B-2019-12-31-XLI/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: KIRBY CORP; CIK 56047; SIC 4400
- ticker used here: KEX
- research profile: **INDUSTRIAL** (SIC 4400 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.97bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001140361-19-003795 |
| Net income | $78.5m | net_income | `NetIncomeLoss` 0001140361-19-003795 |
| Operating cash flow | $347.0m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001140361-19-003795 |
| Capital expenditure | $301.9m | capex | `PaymentsToAcquireProductiveAssets` 0001140361-19-003795 |
| Total assets | $5.87bn | assets | `Assets` 0001140361-19-003795 |
| Equity | $3.21bn | equity | `StockholdersEquity` 0001140361-19-003795 |
| Cash | $7.8m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001140361-19-003795 |
| Free cash flow | $45.1m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001140361-19-003795; `PaymentsToAcquireProductiveAssets` 0001140361-19-003795 |
| Total debt | $1.41bn | LongTermDebt | `LongTermDebt` 0001140361-19-003795 |
| Net margin | 2.6% | net income / revenue | `NetIncomeLoss` 0001140361-19-003795; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001140361-19-003795 |
| Operating margin | 5.2% | operating income / revenue | `OperatingIncomeLoss` 0001140361-19-003795; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001140361-19-003795 |
| Revenue growth | 34.2% | revenue / prior-year revenue - 1 | `Revenues` 0001140361-18-010152; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001140361-19-003795 |
| EBITDA | $380.3m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001140361-19-003795; `DepreciationDepletionAndAmortization` 0001140361-19-003795 |
| Debt / EBITDA | 3.71x | total debt / EBITDA | `LongTermDebt` 0001140361-19-003795; `OperatingIncomeLoss` 0001140361-19-003795 |
| Interest coverage | 3.31x | operating income / interest expense | `OperatingIncomeLoss` 0001140361-19-003795; `InterestExpense` 0001140361-19-003795 |
| Operating cash flow / debt | 24.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001140361-19-003795; `LongTermDebt` 0001140361-19-003795 |
| Long-term debt / equity | 0.44x | total debt / equity | `LongTermDebt` 0001140361-19-003795; `StockholdersEquity` 0001140361-19-003795 |
| Capex / depreciation | 1.34x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0001140361-19-003795; `DepreciationDepletionAndAmortization` 0001140361-19-003795 |
| Capex / operating cash flow | 87.0% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0001140361-19-003795; `NetCashProvidedByUsedInOperatingActivities` 0001140361-19-003795 |
| Capex / revenue | 10.2% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0001140361-19-003795; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001140361-19-003795 |
| Receivable days | 51 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001140361-19-003795; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001140361-19-003795 |
| Remaining performance obligations (backlog) | $80.1m | backlog | `RevenueRemainingPerformanceObligation` 0001140361-19-003795 |
| Shares outstanding (cover page) | 59.9m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001140361-19-003795 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Inventory days: UNAVAILABLE: missing cost_of_revenue (concepts ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'])

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $2.57bn | $2.15bn | $1.77bn | $2.21bn | $2.97bn |
| Net income | $282.0m | $226.7m | $141.4m | $313.2m | $78.5m |
| Operating cash flow | $438.9m | $524.3m | $415.8m | $353.4m | $347.0m |
| Capex | $355.1m | $345.5m | $231.1m | $177.2m | $301.9m |
| Long-term debt | $600.0m | $774.8m | $722.8m | $992.4m | $1.41bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +3.7% a year from fiscal 2014 to 2018 ($2.57bn to $2.97bn).
- Free cash flow was $45.1m against net income of $78.5m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 3.71x is above the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 3.31x is below the median of the 3 industrial companies in this set (6.05x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-12-31-XLI | 2019-12-31 | NO TRADE | G3 track record not validated | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
