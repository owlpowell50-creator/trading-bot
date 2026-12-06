---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 80424
ticker: PG
sic: "2840"
research_profile: CONSUMER_STAPLES
as_of: 2026-12-06
fiscal_year: 2026-06-30
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb68/sec/CIK0000080424.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000080424.json
---

# PROCTER & GAMBLE Co (PG)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000080424.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: PROCTER & GAMBLE Co; CIK 80424; SIC 2840 (Soap, Detergents, Cleang Preparations, Perfumes, Cosmetics); fiscal year ends 06-30
- ticker used here: PG; tickers on file now: PG
- research profile: **CONSUMER_STAPLES** (SIC 2840 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2026-06-30 (10-K filed 2026-08-04)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $87.03bn | revenue | `Revenues` 0000080424-26-000103 |
| Net income | $16.05bn | net_income | `NetIncomeLoss` 0000080424-26-000103 |
| Operating cash flow | $19.56bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000080424-26-000103 |
| Capital expenditure | $4.41bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000080424-26-000103 |
| Total assets | $126.52bn | assets | `Assets` 0000080424-26-000103 |
| Equity | $54.31bn | equity | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0000080424-26-000103 |
| Cash | $9.94bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000080424-26-000103 |
| Free cash flow | $15.15bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000080424-26-000103; `PaymentsToAcquirePropertyPlantAndEquipment` 0000080424-26-000103 |
| Total debt | $29.30bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000080424-26-000103; `LongTermDebtCurrent` 0000080424-26-000103 |
| Net margin | 18.4% | net income / revenue | `NetIncomeLoss` 0000080424-26-000103; `Revenues` 0000080424-26-000103 |
| Gross margin | 50.2% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0000080424-26-000103; `CostOfGoodsAndServicesSold` 0000080424-26-000103 |
| Operating margin | 22.7% | operating income / revenue | `OperatingIncomeLoss` 0000080424-26-000103; `Revenues` 0000080424-26-000103 |
| Revenue growth | 3.3% | revenue / prior-year revenue - 1 | `Revenues` 0000080424-26-000103; `Revenues` 0000080424-26-000103 |
| EBITDA | $22.91bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000080424-26-000103; `DepreciationDepletionAndAmortization` 0000080424-26-000103 |
| Debt / EBITDA | 1.28x | total debt / EBITDA | `LongTermDebtNoncurrent` 0000080424-26-000103; `LongTermDebtCurrent` 0000080424-26-000103 |
| Interest coverage | 22.52x | operating income / interest expense | `OperatingIncomeLoss` 0000080424-26-000103; `InterestExpenseNonoperating` 0000080424-26-000103 |
| Operating cash flow / debt | 66.7% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000080424-26-000103; `LongTermDebtNoncurrent` 0000080424-26-000103 |
| Long-term debt / equity | 0.54x | total debt / equity | `LongTermDebtNoncurrent` 0000080424-26-000103; `LongTermDebtCurrent` 0000080424-26-000103 |
| Dividend payout | 63.8% | dividends paid / net income | `PaymentsOfDividends` 0000080424-26-000103; `NetIncomeLoss` 0000080424-26-000103 |
| Inventory days | 69 days | inventory / cost of revenue x 365 | `InventoryNet` 0000080424-26-000103; `CostOfGoodsAndServicesSold` 0000080424-26-000103 |
| Receivable days | 25 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000080424-26-000103; `Revenues` 0000080424-26-000103 |
| Shares outstanding (cover page) | 2,324.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000080424-26-000103 |

Not reported as a number, with the reason:

- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2026-06-30

## Five fiscal years

| Item | 2022-06-30 | 2023-06-30 | 2024-06-30 | 2025-06-30 | 2026-06-30 |
|---|---|---|---|---|---|
| Revenue | $80.19bn | $82.01bn | $84.04bn | $84.28bn | $87.03bn |
| Net income | $14.74bn | $14.65bn | $14.88bn | $15.97bn | $16.05bn |
| Operating cash flow | $16.72bn | $16.85bn | $19.85bn | $17.82bn | $19.56bn |
| Capex | $3.16bn | $3.06bn | $3.32bn | $3.77bn | $4.41bn |
| Long-term debt | $22.85bn | $24.38bn | $25.27bn | $25.00bn | $22.84bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.1% a year from fiscal 2022 to 2026 ($80.19bn to $87.03bn).
- Free cash flow was $15.15bn against net income of $16.05bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[Financial data defect registry]]
