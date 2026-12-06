---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 773840
ticker: HON
sic: "3724"
research_profile: INDUSTRIAL
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb68/sec/CIK0000773840.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000773840.json
---

# Honeywell International Inc (HON)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000773840.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: HONEYWELL INTERNATIONAL INC; CIK 773840; SIC 3724 (Aircraft Engines & Engine Parts); fiscal year ends 12-31
- ticker used here: HON; tickers on file now: HON
- names on file over time: ALLIEDSIGNAL INC (1994-11-07 to 1999-11-12); ALLIED SIGNAL INC (1994-06-23 to 1994-08-15). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **INDUSTRIAL** (SIC 3724 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-17)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $37.44bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000773840-26-000013 |
| Net income | $4.73bn | net_income | `NetIncomeLoss` 0000773840-26-000013 |
| Operating cash flow | $6.41bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000773840-26-000013 |
| Capital expenditure | $986.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000773840-26-000013 |
| Total assets | $73.68bn | assets | `Assets` 0000773840-26-000013 |
| Equity | $13.90bn | equity | `StockholdersEquity` 0000773840-26-000013 |
| Cash | $12.49bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000773840-26-000013 |
| Free cash flow | $5.42bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000773840-26-000013; `PaymentsToAcquirePropertyPlantAndEquipment` 0000773840-26-000013 |
| Total debt | $34.94bn | long-term debt (non-current) + current debt | `LongTermDebt` 0000773840-26-000013; `ShortTermBorrowings` 0000773840-26-000013 |
| Net margin | 12.6% | net income / revenue | `NetIncomeLoss` 0000773840-26-000013; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000773840-26-000013 |
| Gross margin | 36.9% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000773840-26-000013; `CostOfGoodsAndServicesSold` 0000773840-26-000013 |
| Operating margin | 21.7% | operating income / revenue | `OperatingIncomeLoss` 0000773840-26-000013; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000773840-26-000013 |
| Revenue growth | 7.8% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000773840-26-000013; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000773840-26-000013 |
| EBITDA | $9.52bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000773840-26-000013; `DepreciationDepletionAndAmortization` 0000773840-26-000013 |
| Debt / EBITDA | 3.67x | total debt / EBITDA | `LongTermDebt` 0000773840-26-000013; `ShortTermBorrowings` 0000773840-26-000013 |
| Interest coverage | 6.25x | operating income / interest expense | `OperatingIncomeLoss` 0000773840-26-000013; `InterestPaidNet` 0000773840-26-000013 |
| Operating cash flow / debt | 18.3% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000773840-26-000013; `LongTermDebt` 0000773840-26-000013 |
| Long-term debt / equity | 2.51x | total debt / equity | `LongTermDebt` 0000773840-26-000013; `ShortTermBorrowings` 0000773840-26-000013 |
| Capex / depreciation | 0.71x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000773840-26-000013; `DepreciationDepletionAndAmortization` 0000773840-26-000013 |
| Capex / operating cash flow | 15.4% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000773840-26-000013; `NetCashProvidedByUsedInOperatingActivities` 0000773840-26-000013 |
| Capex / revenue | 2.6% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000773840-26-000013; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000773840-26-000013 |
| Inventory days | 95 days | inventory / cost of revenue x 365 | `InventoryNet` 0000773840-26-000013; `CostOfGoodsAndServicesSold` 0000773840-26-000013 |
| Receivable days | 74 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000773840-26-000013; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000773840-26-000013 |
| Remaining performance obligations (backlog) | $37.48bn | backlog | `RevenueRemainingPerformanceObligation` 0000773840-26-000013 |
| Shares outstanding (cover page) | 635.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000773840-26-000013 |

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $34.39bn | $35.47bn | $33.01bn | $34.72bn | $37.44bn |
| Net income | $5.54bn | $4.97bn | $5.66bn | $5.71bn | $4.73bn |
| Operating cash flow | $6.04bn | $5.27bn | $5.34bn | $6.10bn | $6.41bn |
| Capex | $895.0m | $766.0m | $741.0m | $871.0m | $986.0m |
| Long-term debt | $16.06bn | $16.85bn | $18.36bn | $27.27bn | $29.05bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.1% a year from fiscal 2021 to 2025 ($34.39bn to $37.44bn).
- Free cash flow was $5.42bn against net income of $4.73bn: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 3.67x is above the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 6.25x is above the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 36.9% is above the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[Financial data defect registry]]
