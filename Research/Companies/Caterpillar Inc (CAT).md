---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 18230
ticker: CAT
sic: "3531"
research_profile: INDUSTRIAL
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb68/sec/CIK0000018230.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000018230.json
---

# Caterpillar Inc (CAT)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000018230.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: CATERPILLAR INC; CIK 18230; SIC 3531 (Construction Machinery & Equip); fiscal year ends 12-31
- ticker used here: CAT; tickers on file now: CAT
- research profile: **INDUSTRIAL** (SIC 3531 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-13)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $67.59bn | revenue | `Revenues` 0000018230-26-000008 |
| Net income | $8.88bn | net_income | `ProfitLoss` 0000018230-26-000008 |
| Operating cash flow | $11.74bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000018230-26-000008 |
| Capital expenditure | $2.82bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000018230-26-000008 |
| Total assets | $98.58bn | assets | `Assets` 0000018230-26-000008 |
| Equity | $21.32bn | equity | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0000018230-26-000008 |
| Cash | $9.98bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000018230-26-000008 |
| Free cash flow | $8.92bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000018230-26-000008; `PaymentsToAcquirePropertyPlantAndEquipment` 0000018230-26-000008 |
| Total debt | $36.21bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000018230-26-000008; `ShortTermBorrowings` 0000018230-26-000008 |
| Net margin | 13.1% | net income / revenue | `ProfitLoss` 0000018230-26-000008; `Revenues` 0000018230-26-000008 |
| Gross margin | 33.8% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0000018230-26-000008; `CostOfRevenue` 0000018230-26-000008 |
| Operating margin | 16.5% | operating income / revenue | `OperatingIncomeLoss` 0000018230-26-000008; `Revenues` 0000018230-26-000008 |
| Revenue growth | 4.3% | revenue / prior-year revenue - 1 | `Revenues` 0000018230-26-000008; `Revenues` 0000018230-26-000008 |
| EBITDA | $13.41bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000018230-26-000008; `DepreciationDepletionAndAmortization` 0000018230-26-000008 |
| Debt / EBITDA | 2.70x | total debt / EBITDA | `LongTermDebtNoncurrent` 0000018230-26-000008; `ShortTermBorrowings` 0000018230-26-000008 |
| Interest coverage | 6.05x | operating income / interest expense | `OperatingIncomeLoss` 0000018230-26-000008; `InterestPaidNet` 0000018230-26-000008 |
| Operating cash flow / debt | 32.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000018230-26-000008; `LongTermDebtNoncurrent` 0000018230-26-000008 |
| Long-term debt / equity | 1.70x | total debt / equity | `LongTermDebtNoncurrent` 0000018230-26-000008; `ShortTermBorrowings` 0000018230-26-000008 |
| Capex / depreciation | 1.25x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000018230-26-000008; `DepreciationDepletionAndAmortization` 0000018230-26-000008 |
| Capex / operating cash flow | 24.0% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000018230-26-000008; `NetCashProvidedByUsedInOperatingActivities` 0000018230-26-000008 |
| Capex / revenue | 4.2% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000018230-26-000008; `Revenues` 0000018230-26-000008 |
| Inventory days | 148 days | inventory / cost of revenue x 365 | `InventoryNet` 0000018230-26-000008; `CostOfRevenue` 0000018230-26-000008 |
| Receivable days | 59 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000018230-26-000008; `Revenues` 0000018230-26-000008 |
| Remaining performance obligations (backlog) | $30.10bn | backlog | `RevenueRemainingPerformanceObligation` 0000018230-26-000008 |
| Shares outstanding (cover page) | 465.3m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000018230-26-000008 |

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $50.97bn | $59.43bn | $67.06bn | $64.81bn | $67.59bn |
| Net income | $6.49bn | $6.70bn | $10.33bn | $10.79bn | $8.88bn |
| Operating cash flow | $7.20bn | $7.77bn | $12.88bn | $12.04bn | $11.74bn |
| Capex | $1.09bn | $1.30bn | $1.60bn | $1.99bn | $2.82bn |
| Long-term debt | $26.03bn | $25.71bn | $24.47bn | $27.35bn | $30.70bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +7.3% a year from fiscal 2021 to 2025 ($50.97bn to $67.59bn).
- Free cash flow was $8.92bn against net income of $8.88bn: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 2.70x is at the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 6.05x is at the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 33.8% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[Financial data defect registry]]
