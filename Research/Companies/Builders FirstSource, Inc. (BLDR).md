---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1316835
ticker: BLDR
sic: "5211"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2025-03-31
fiscal_year: 2024-12-31
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb631/cases/FB631-2025-03-31-S2/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001316835.json
---

# Builders FirstSource, Inc. (BLDR)

> [!info] Built only from SEC filings filed on or before 2025-03-31 (source: `data/fb631/cases/FB631-2025-03-31-S2/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Builders FirstSource, Inc.; CIK 1316835; SIC 5211
- ticker used here: BLDR
- research profile: **CONSUMER_DISCRETIONARY** (SIC 5211 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2024-12-31 (10-K filed 2025-02-20)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $16.40bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-023953 |
| Net income | $1.08bn | net_income | `NetIncomeLoss` 0000950170-25-023953 |
| Operating cash flow | $1.87bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000950170-25-023953 |
| Capital expenditure | $380.6m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-25-023953 |
| Total assets | $10.58bn | assets | `Assets` 0000950170-25-023953 |
| Equity | $4.30bn | equity | `StockholdersEquity` 0000950170-25-023953 |
| Cash | $153.6m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000950170-25-023953 |
| Free cash flow | $1.49bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000950170-25-023953; `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-25-023953 |
| Total debt | $3.70bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0000950170-25-023953 |
| Net margin | 6.6% | net income / revenue | `NetIncomeLoss` 0000950170-25-023953; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-023953 |
| Gross margin | 32.8% | gross profit / revenue | `GrossProfit` 0000950170-25-023953; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-023953 |
| Operating margin | 9.7% | operating income / revenue | `OperatingIncomeLoss` 0000950170-25-023953; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-023953 |
| Revenue growth | -4.1% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-023953; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-023953 |
| EBITDA | $2.16bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000950170-25-023953; `DepreciationDepletionAndAmortization` 0000950170-25-023953 |
| Debt / EBITDA | 1.72x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0000950170-25-023953; `OperatingIncomeLoss` 0000950170-25-023953 |
| Interest coverage | 8.46x | operating income / interest expense | `OperatingIncomeLoss` 0000950170-25-023953; `InterestPaidNet` 0000950170-25-023953 |
| Operating cash flow / debt | 50.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000950170-25-023953; `LongTermDebtAndCapitalLeaseObligations` 0000950170-25-023953 |
| Long-term debt / equity | 0.86x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0000950170-25-023953; `StockholdersEquity` 0000950170-25-023953 |
| Inventory days | 40 days | inventory / cost of revenue x 365 | `InventoryNet` 0000950170-25-023953; `CostOfGoodsAndServicesSold` 0000950170-25-023953 |
| Receivable days | 26 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000950170-25-023953; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000950170-25-023953 |
| Shares outstanding (cover page) | 113.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000950170-25-023953 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2024-12-31

## Five fiscal years

| Item | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Revenue | $8.56bn | $19.89bn | $22.73bn | $17.10bn | $16.40bn |
| Net income | $313.5m | $1.73bn | $2.75bn | $1.54bn | $1.08bn |
| Operating cash flow | $260.1m | $1.74bn | $3.60bn | $2.31bn | $1.87bn |
| Capex | $112.1m | $227.9m | $340.2m | $476.3m | $380.6m |
| Long-term debt | $1.60bn | $2.93bn | $2.98bn | $3.18bn | $3.70bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +17.7% a year from fiscal 2020 to 2024 ($8.56bn to $16.40bn).
- Free cash flow was $1.49bn against net income of $1.08bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2025-03-31-S2 | 2025-03-31 | NO TRADE | FB63.1 case | NEGATIVE / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
