---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 315189
ticker: DE
sic: "3523"
research_profile: INDUSTRIAL
as_of: 2026-12-06
fiscal_year: 2025-11-02
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb68/sec/CIK0000315189.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000315189.json
---

# Deere & Co (DE)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000315189.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: DEERE & CO; CIK 315189; SIC 3523 (Farm Machinery & Equipment); fiscal year ends 10-31
- ticker used here: DE; tickers on file now: DE
- research profile: **INDUSTRIAL** (SIC 3523 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2025-11-02 (10-K filed 2025-12-18)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $45.68bn | revenue | `Revenues` 0001104659-25-122321 |
| Net income | $5.03bn | net_income | `NetIncomeLoss` 0001104659-25-122321 |
| Operating cash flow | $7.46bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001104659-25-122321 |
| Capital expenditure | $1.36bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-25-122321 |
| Total assets | $106.00bn | assets | `Assets` 0001104659-25-122321 |
| Equity | $25.95bn | equity | `StockholdersEquity` 0001104659-25-122321 |
| Cash | $8.28bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001104659-25-122321 |
| Free cash flow | $6.10bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001104659-25-122321; `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-25-122321 |
| Total debt | $20.39bn | notes + secured debt + credit line + short-term borrowings (REIT-style tagging) | `SecuredDebt` 0001104659-25-122321; `DebtCurrent` 0001104659-25-122321 |
| Net margin | 11.0% | net income / revenue | `NetIncomeLoss` 0001104659-25-122321; `Revenues` 0001104659-25-122321 |
| Revenue growth | -11.7% | revenue / prior-year revenue - 1 | `Revenues` 0001104659-25-122321; `Revenues` 0001104659-25-122321 |
| EBITDA | $11.66bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpense` 0001104659-25-122321; `DepreciationDepletionAndAmortization` 0001104659-25-122321 |
| Debt / EBITDA | 1.75x | total debt / EBITDA | `SecuredDebt` 0001104659-25-122321; `DebtCurrent` 0001104659-25-122321 |
| Interest coverage | 2.97x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpense` 0001104659-25-122321; `InterestExpense` 0001104659-25-122321 |
| Operating cash flow / debt | 36.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001104659-25-122321; `SecuredDebt` 0001104659-25-122321 |
| Long-term debt / equity | 0.79x | total debt / equity | `SecuredDebt` 0001104659-25-122321; `DebtCurrent` 0001104659-25-122321 |
| Capex / depreciation | 0.61x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-25-122321; `DepreciationDepletionAndAmortization` 0001104659-25-122321 |
| Capex / operating cash flow | 18.2% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-25-122321; `NetCashProvidedByUsedInOperatingActivities` 0001104659-25-122321 |
| Capex / revenue | 3.0% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001104659-25-122321; `Revenues` 0001104659-25-122321 |
| Remaining performance obligations (backlog) | $1.81bn | backlog | `RevenueRemainingPerformanceObligation` 0001104659-25-122321 |
| Shares outstanding (cover page) | 270.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001104659-25-122321 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- Inventory days: UNAVAILABLE: missing cost_of_revenue (concepts ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'])
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])

## Five fiscal years

| Item | 2021-10-31 | 2022-10-30 | 2023-10-29 | 2024-10-27 | 2025-11-02 |
|---|---|---|---|---|---|
| Revenue | $44.02bn | $52.58bn | $61.25bn | $51.72bn | $45.68bn |
| Net income | $5.96bn | $7.13bn | $10.17bn | $7.10bn | $5.03bn |
| Operating cash flow | $7.73bn | $4.70bn | $8.59bn | $9.23bn | $7.46bn |
| Capex | $848.0m | $1.13bn | $1.50bn | $1.64bn | $1.36bn |
| Long-term debt | $32.89bn | n/a | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +0.9% a year from fiscal 2021 to 2025 ($44.02bn to $45.68bn).
- Free cash flow was $6.10bn against net income of $5.03bn: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 1.75x is below the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 2.97x is below the median of the 3 industrial companies in this set (6.05x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[Financial data defect registry]]
