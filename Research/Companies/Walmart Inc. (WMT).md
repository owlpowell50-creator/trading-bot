---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 104169
ticker: WMT
sic: "5331"
research_profile: CONSUMER_STAPLES
as_of: 2026-12-06
fiscal_year: 2026-01-31
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb68/sec/CIK0000104169.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000104169.json
---

# Walmart Inc. (WMT)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000104169.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Walmart Inc.; CIK 104169; SIC 5331 (Retail-Variety Stores); fiscal year ends 01-31
- ticker used here: WMT; tickers on file now: WMT
- names on file over time: WAL MART STORES INC (1994-02-14 to 2018-01-30). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **CONSUMER_STAPLES** (SIC 5331 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2026-01-31 (10-K filed 2026-03-13)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $713.16bn | revenue | `Revenues` 0000104169-26-000055 |
| Net income | $21.89bn | net_income | `NetIncomeLoss` 0000104169-26-000055 |
| Operating cash flow | $41.56bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000104169-26-000055 |
| Capital expenditure | $26.64bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000104169-26-000055 |
| Total assets | $284.67bn | assets | `Assets` 0000104169-26-000055 |
| Equity | $99.62bn | equity | `StockholdersEquity` 0000104169-26-000055 |
| Cash | $10.73bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000104169-26-000055 |
| Free cash flow | $14.92bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000104169-26-000055; `PaymentsToAcquirePropertyPlantAndEquipment` 0000104169-26-000055 |
| Total debt | $42.34bn | notes + secured debt + credit line + short-term borrowings (REIT-style tagging) | `UnsecuredDebt` 0000104169-26-000055; `LongTermDebtCurrent` 0000104169-26-000055 |
| Net margin | 3.1% | net income / revenue | `NetIncomeLoss` 0000104169-26-000055; `Revenues` 0000104169-26-000055 |
| Gross margin | 24.9% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0000104169-26-000055; `CostOfRevenue` 0000104169-26-000055 |
| Operating margin | 4.2% | operating income / revenue | `OperatingIncomeLoss` 0000104169-26-000055; `Revenues` 0000104169-26-000055 |
| Revenue growth | 4.7% | revenue / prior-year revenue - 1 | `Revenues` 0000104169-26-000055; `Revenues` 0000104169-26-000055 |
| EBITDA | $44.03bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000104169-26-000055; `DepreciationAmortizationAndAccretionNet` 0000104169-26-000055 |
| Debt / EBITDA | 0.96x | total debt / EBITDA | `UnsecuredDebt` 0000104169-26-000055; `LongTermDebtCurrent` 0000104169-26-000055 |
| Interest coverage | 12.87x | operating income / interest expense | `OperatingIncomeLoss` 0000104169-26-000055; `InterestExpenseDebt` 0000104169-26-000055 |
| Operating cash flow / debt | 98.2% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000104169-26-000055; `UnsecuredDebt` 0000104169-26-000055 |
| Long-term debt / equity | 0.43x | total debt / equity | `UnsecuredDebt` 0000104169-26-000055; `LongTermDebtCurrent` 0000104169-26-000055 |
| Dividend payout | 34.3% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000104169-26-000055; `NetIncomeLoss` 0000104169-26-000055 |
| Inventory days | 40 days | inventory / cost of revenue x 365 | `InventoryNet` 0000104169-26-000055; `CostOfRevenue` 0000104169-26-000055 |
| Shares outstanding (cover page) | 7,972.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000104169-26-000055 |

Not reported as a number, with the reason:

- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2026-01-31

## Five fiscal years

| Item | 2022-01-31 | 2023-01-31 | 2024-01-31 | 2025-01-31 | 2026-01-31 |
|---|---|---|---|---|---|
| Revenue | $572.75bn | $611.29bn | $648.12bn | $680.99bn | $713.16bn |
| Net income | $13.67bn | $11.68bn | $15.51bn | $19.44bn | $21.89bn |
| Operating cash flow | $24.18bn | $28.84bn | $35.73bn | $36.44bn | $41.56bn |
| Capex | $13.11bn | $16.86bn | $20.61bn | $23.78bn | $26.64bn |
| Long-term debt | $34.86bn | $34.65bn | $36.13bn | $33.40bn | $34.62bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +5.6% a year from fiscal 2022 to 2026 ($572.75bn to $713.16bn).
- Free cash flow was $14.92bn against net income of $21.89bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[Financial data defect registry]]
