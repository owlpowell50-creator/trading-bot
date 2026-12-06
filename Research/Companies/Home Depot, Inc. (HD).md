---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 354950
ticker: HD
sic: "5211"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2026-12-06
fiscal_year: 2026-02-01
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb68/sec/CIK0000354950.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000354950.json
---

# Home Depot, Inc. (HD)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000354950.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: HOME DEPOT, INC.; CIK 354950; SIC 5211 (Retail-Lumber & Other Building Materials Dealers); fiscal year ends 01-31
- ticker used here: HD; tickers on file now: HD
- names on file over time: HOME DEPOT INC (1994-06-06 to 2019-07-01). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **CONSUMER_DISCRETIONARY** (SIC 5211 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2026-02-01 (10-K filed 2026-03-18)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $164.68bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-019436 |
| Net income | $14.16bn | net_income | `NetIncomeLoss` 0001628280-26-019436 |
| Operating cash flow | $16.32bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-019436 |
| Capital expenditure | $3.68bn | capex | `PaymentsToAcquireProductiveAssets` 0001628280-26-019436 |
| Total assets | $105.09bn | assets | `Assets` 0001628280-26-019436 |
| Equity | $12.81bn | equity | `StockholdersEquity` 0001628280-26-019436 |
| Cash | $1.39bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001628280-26-019436 |
| Free cash flow | $12.65bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-019436; `PaymentsToAcquireProductiveAssets` 0001628280-26-019436 |
| Total debt | $53.86bn | long-term debt (non-current) + current debt | `LongTermDebt` 0001628280-26-019436; `CommercialPaper` 0001628280-26-019436 |
| Net margin | 8.6% | net income / revenue | `NetIncomeLoss` 0001628280-26-019436; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-019436 |
| Gross margin | 33.3% | gross profit / revenue | `GrossProfit` 0001628280-26-019436; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-019436 |
| Operating margin | 12.7% | operating income / revenue | `OperatingIncomeLoss` 0001628280-26-019436; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-019436 |
| Revenue growth | 3.2% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-019436; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-019436 |
| EBITDA | $24.40bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001628280-26-019436; `DepreciationDepletionAndAmortization` 0001628280-26-019436 |
| Debt / EBITDA | 2.21x | total debt / EBITDA | `LongTermDebt` 0001628280-26-019436; `CommercialPaper` 0001628280-26-019436 |
| Interest coverage | 8.66x | operating income / interest expense | `OperatingIncomeLoss` 0001628280-26-019436; `InterestExpenseNonoperating` 0001628280-26-019436 |
| Operating cash flow / debt | 30.3% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-019436; `LongTermDebt` 0001628280-26-019436 |
| Long-term debt / equity | 4.20x | total debt / equity | `LongTermDebt` 0001628280-26-019436; `CommercialPaper` 0001628280-26-019436 |
| Inventory days | 86 days | inventory / cost of revenue x 365 | `InventoryNet` 0001628280-26-019436; `CostOfRevenue` 0001628280-26-019436 |
| Receivable days | 12 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001628280-26-019436; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001628280-26-019436 |
| Remaining performance obligations (backlog) | $1.10bn | backlog | `RevenueRemainingPerformanceObligation` 0001628280-26-019436 |
| Shares outstanding (cover page) | 996.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001628280-26-019436 |

## Five fiscal years

| Item | 2022-01-30 | 2023-01-29 | 2024-01-28 | 2025-02-02 | 2026-02-01 |
|---|---|---|---|---|---|
| Revenue | $151.16bn | $157.40bn | $152.67bn | $159.51bn | $164.68bn |
| Net income | $16.43bn | $17.11bn | $15.14bn | $14.81bn | $14.16bn |
| Operating cash flow | $16.57bn | $14.62bn | $21.17bn | $19.81bn | $16.32bn |
| Capex | $2.57bn | $3.12bn | $3.23bn | $3.48bn | $3.68bn |
| Long-term debt | $36.40bn | $41.15bn | $42.15bn | $51.37bn | $49.40bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.2% a year from fiscal 2022 to 2026 ($151.16bn to $164.68bn).
- Free cash flow was $12.65bn against net income of $14.16bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[Financial data defect registry]]
