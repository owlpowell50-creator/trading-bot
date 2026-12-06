---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 320187
ticker: NKE
sic: "3021"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2026-12-06
fiscal_year: 2026-05-31
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb68/sec/CIK0000320187.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000320187.json
---

# NIKE, Inc. (NKE)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000320187.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: NIKE, Inc.; CIK 320187; SIC 3021 (Rubber & Plastics Footwear); fiscal year ends 05-31
- ticker used here: NKE; tickers on file now: NKE
- names on file over time: NIKE INC (1995-01-20 to 2019-08-05). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **CONSUMER_DISCRETIONARY** (SIC 3021 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2026-05-31 (10-K filed 2026-07-15)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $46.40bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000320187-26-000088 |
| Net income | $3.11bn | net_income | `NetIncomeLoss` 0000320187-26-000088 |
| Operating cash flow | $2.87bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000320187-26-000088 |
| Capital expenditure | $684.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000320187-26-000088 |
| Total assets | $38.41bn | assets | `Assets` 0000320187-26-000088 |
| Equity | $14.87bn | equity | `StockholdersEquity` 0000320187-26-000088 |
| Cash | $7.56bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000320187-26-000088 |
| Free cash flow | $2.18bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000320187-26-000088; `PaymentsToAcquirePropertyPlantAndEquipment` 0000320187-26-000088 |
| Total debt | $7.94bn | LongTermDebt | `LongTermDebt` 0000320187-26-000088 |
| Net margin | 6.7% | net income / revenue | `NetIncomeLoss` 0000320187-26-000088; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000320187-26-000088 |
| Gross margin | 42.9% | gross profit / revenue | `GrossProfit` 0000320187-26-000088; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000320187-26-000088 |
| Revenue growth | 0.2% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000320187-26-000088; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000320187-26-000088 |
| EBITDA | $4.97bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestPaidNet` 0000320187-26-000088; `DepreciationDepletionAndAmortization` 0000320187-26-000088 |
| Debt / EBITDA | 1.60x | total debt / EBITDA | `LongTermDebt` 0000320187-26-000088; `InterestPaidNet` 0000320187-26-000088 |
| Interest coverage | 13.07x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestPaidNet` 0000320187-26-000088; `InterestPaidNet` 0000320187-26-000088 |
| Operating cash flow / debt | 36.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000320187-26-000088; `LongTermDebt` 0000320187-26-000088 |
| Long-term debt / equity | 0.53x | total debt / equity | `LongTermDebt` 0000320187-26-000088; `StockholdersEquity` 0000320187-26-000088 |
| Receivable days | 47 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000320187-26-000088; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000320187-26-000088 |
| Shares outstanding (cover page) | 855.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000320187-15-000113 |

Not reported as a number, with the reason:

- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- Inventory days: UNAVAILABLE: missing inventory (concepts ['InventoryNet'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2026-05-31

## Five fiscal years

| Item | 2022-05-31 | 2023-05-31 | 2024-05-31 | 2025-05-31 | 2026-05-31 |
|---|---|---|---|---|---|
| Revenue | $46.71bn | $51.22bn | $51.36bn | $46.31bn | $46.40bn |
| Net income | $6.05bn | $5.07bn | $5.70bn | $3.22bn | $3.11bn |
| Operating cash flow | $5.19bn | $5.84bn | $7.43bn | $3.70bn | $2.87bn |
| Capex | $758.0m | $969.0m | $812.0m | $430.0m | $684.0m |
| Long-term debt | $8.92bn | $8.93bn | $7.90bn | $7.96bn | $5.94bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -0.2% a year from fiscal 2022 to 2026 ($46.71bn to $46.40bn).
- Free cash flow was $2.18bn against net income of $3.11bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[Financial data defect registry]]
