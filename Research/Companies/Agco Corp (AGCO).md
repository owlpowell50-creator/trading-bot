---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 880266
ticker: AGCO
sic: "3523"
research_profile: INDUSTRIAL
as_of: 2022-09-30
fiscal_year: 2021-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2022-09-30-S3/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000880266.json
---

# Agco Corp (AGCO)

> [!info] Built only from SEC filings filed on or before 2022-09-30 (source: `data/fb631/cases/FB631-2022-09-30-S3/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: AGCO CORP /DE; CIK 880266; SIC 3523
- ticker used here: AGCO
- research profile: **INDUSTRIAL** (SIC 3523 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2021-12-31 (10-K filed 2022-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $11.14bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000880266-22-000006 |
| Net income | $897.0m | net_income | `NetIncomeLoss` 0000880266-22-000006 |
| Operating cash flow | $660.2m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000880266-22-000006 |
| Capital expenditure | $269.8m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000880266-22-000006 |
| Total assets | $9.18bn | assets | `Assets` 0000880266-22-000006 |
| Equity | $3.42bn | equity | `StockholdersEquity` 0000880266-22-000006 |
| Cash | $889.1m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000880266-22-000006 |
| Free cash flow | $390.4m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000880266-22-000006; `PaymentsToAcquirePropertyPlantAndEquipment` 0000880266-22-000006 |
| Total debt | $1.41bn | LongTermDebt | `LongTermDebt` 0000880266-22-000006 |
| Net margin | 8.1% | net income / revenue | `NetIncomeLoss` 0000880266-22-000006; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000880266-22-000006 |
| Gross margin | 23.1% | gross profit / revenue | `GrossProfit` 0000880266-22-000006; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000880266-22-000006 |
| Operating margin | 9.0% | operating income / revenue | `OperatingIncomeLoss` 0000880266-22-000006; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000880266-22-000006 |
| Revenue growth | 21.7% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000880266-22-000006; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000880266-22-000006 |
| EBITDA | $1.22bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000880266-22-000006; `Depreciation` 0000880266-22-000006 |
| Debt / EBITDA | 1.16x | total debt / EBITDA | `LongTermDebt` 0000880266-22-000006; `OperatingIncomeLoss` 0000880266-22-000006 |
| Interest coverage | 39.43x | operating income / interest expense | `OperatingIncomeLoss` 0000880266-22-000006; `InterestExpense` 0000880266-22-000006 |
| Operating cash flow / debt | 46.7% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000880266-22-000006; `LongTermDebt` 0000880266-22-000006 |
| Long-term debt / equity | 0.41x | total debt / equity | `LongTermDebt` 0000880266-22-000006; `StockholdersEquity` 0000880266-22-000006 |
| Capex / depreciation | 1.22x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000880266-22-000006; `Depreciation` 0000880266-22-000006 |
| Capex / operating cash flow | 40.9% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000880266-22-000006; `NetCashProvidedByUsedInOperatingActivities` 0000880266-22-000006 |
| Capex / revenue | 2.4% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000880266-22-000006; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000880266-22-000006 |
| Inventory days | 111 days | inventory / cost of revenue x 365 | `InventoryNet` 0000880266-22-000006; `CostOfGoodsAndServicesSold` 0000880266-22-000006 |
| Shares outstanding (cover page) | 74.5m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000880266-22-000006 |

Not reported as a number, with the reason:

- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2021-12-31

## Five fiscal years

| Item | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| Revenue | $8.31bn | $9.35bn | $9.04bn | $9.15bn | $11.14bn |
| Net income | $186.4m | $285.5m | $125.2m | $427.1m | $897.0m |
| Operating cash flow | $577.6m | $595.9m | $695.9m | $896.5m | $660.2m |
| Capex | $203.9m | $203.3m | $273.4m | $269.9m | $269.8m |
| Long-term debt | $1.62bn | $1.28bn | $1.19bn | $1.26bn | $1.41bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +7.6% a year from fiscal 2017 to 2021 ($8.31bn to $11.14bn).
- Free cash flow was $390.4m against net income of $897.0m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 1.16x is below the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 39.43x is above the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 23.1% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2022-09-30-S3 | 2022-09-30 | NO TRADE | FB63.1 case | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
