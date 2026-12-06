---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1751788
ticker: DOW
sic: "2821"
research_profile: MATERIALS
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/materials
  - type/company
sources:
  - data/fb68/sec/CIK0001751788.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001751788.json
---

# Dow Inc. (DOW)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001751788.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: DOW INC.; CIK 1751788; SIC 2821 (Plastic Materials, Synth Resins & Nonvulcan Elastomers); fiscal year ends 12-31
- ticker used here: DOW; tickers on file now: DOW
- names on file over time: Dow Holdings Inc. (2018-09-07 to 2019-02-12). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **MATERIALS** (SIC 2821 -> MATERIALS)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-03)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $39.97bn | revenue | `Revenues` 0001751788-26-000018 |
| Net income | -$2.44bn | net_income | `ProfitLoss` 0001751788-26-000018 |
| Operating cash flow | $1.03bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001751788-26-000018 |
| Capital expenditure | $2.48bn | capex | `PaymentsToAcquireProductiveAssets` 0001751788-26-000018 |
| Total assets | $58.54bn | assets | `Assets` 0001751788-26-000018 |
| Equity | $16.01bn | equity | `StockholdersEquity` 0001751788-26-000018 |
| Cash | $3.82bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001751788-26-000018 |
| Free cash flow | -$1.45bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001751788-26-000018; `PaymentsToAcquireProductiveAssets` 0001751788-26-000018 |
| Total debt | $17.85bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0001751788-26-000018 |
| Net margin | -6.1% | net income / revenue | `ProfitLoss` 0001751788-26-000018; `Revenues` 0001751788-26-000018 |
| Gross margin | 6.3% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0001751788-26-000018; `CostOfGoodsAndServicesSold` 0001751788-26-000018 |
| Revenue growth | -7.0% | revenue / prior-year revenue - 1 | `Revenues` 0001751788-26-000018; `Revenues` 0001751788-26-000018 |
| EBITDA | $1.19bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpenseDebt` 0001751788-26-000018; `DepreciationDepletionAndAmortization` 0001751788-26-000018 |
| Debt / EBITDA | 15.02x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0001751788-26-000018; `InterestExpenseDebt` 0001751788-26-000018 |
| Operating cash flow / debt | 5.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001751788-26-000018; `LongTermDebtAndCapitalLeaseObligations` 0001751788-26-000018 |
| Long-term debt / equity | 1.12x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0001751788-26-000018; `StockholdersEquity` 0001751788-26-000018 |
| Capex / depreciation | 0.87x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0001751788-26-000018; `DepreciationDepletionAndAmortization` 0001751788-26-000018 |
| Capex / operating cash flow | 240.2% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0001751788-26-000018; `NetCashProvidedByUsedInOperatingActivities` 0001751788-26-000018 |
| Capex / revenue | 6.2% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0001751788-26-000018; `Revenues` 0001751788-26-000018 |
| Inventory days | 64 days | inventory / cost of revenue x 365 | `InventoryNet` 0001751788-26-000018; `CostOfGoodsAndServicesSold` 0001751788-26-000018 |
| Receivable days | 43 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001751788-26-000018; `Revenues` 0001751788-26-000018 |
| Shares outstanding (cover page) | 717.5m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001751788-26-000018 |

Not reported as a number, with the reason:

- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2025-12-31

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $54.97bn | $56.90bn | $44.62bn | $42.96bn | $39.97bn |
| Net income | $6.41bn | $4.64bn | $660.0m | $1.20bn | -$2.44bn |
| Operating cash flow | $7.01bn | $7.47bn | $5.20bn | $2.91bn | $1.03bn |
| Capex | $1.50bn | $1.82bn | $2.36bn | $2.94bn | $2.48bn |
| Long-term debt | $14.51bn | $15.06bn | $14.91bn | $15.71bn | $17.85bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -7.7% a year from fiscal 2021 to 2025 ($54.97bn to $39.97bn).
- Free cash flow was -$1.45bn against net income of -$2.44bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Materials sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[Financial data defect registry]]
