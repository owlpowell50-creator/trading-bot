---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 909832
ticker: COST
sic: "5331"
research_profile: CONSUMER_STAPLES
as_of: 2025-03-31
fiscal_year: 2024-09-01
tags:
  - sector/consumer-staples
  - type/company
sources:
  - data/fb631/cases/FB631-2025-03-31-S1/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000909832.json
---

# Costco Wholesale Corp (COST)

> [!info] Built only from SEC filings filed on or before 2025-03-31 (source: `data/fb631/cases/FB631-2025-03-31-S1/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: COSTCO WHOLESALE CORP /NEW; CIK 909832; SIC 5331
- ticker used here: COST
- research profile: **CONSUMER_STAPLES** (SIC 5331 -> CONSUMER_STAPLES)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2024-09-01 (10-K filed 2024-10-09)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $254.45bn | revenue | `Revenues` 0000909832-24-000049 |
| Net income | $7.37bn | net_income | `NetIncomeLoss` 0000909832-24-000049 |
| Operating cash flow | $11.34bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000909832-24-000049 |
| Capital expenditure | $4.71bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000909832-24-000049 |
| Total assets | $69.83bn | assets | `Assets` 0000909832-24-000049 |
| Equity | $23.62bn | equity | `StockholdersEquity` 0000909832-24-000049 |
| Cash | $9.91bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000909832-24-000049 |
| Free cash flow | $6.63bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000909832-24-000049; `PaymentsToAcquirePropertyPlantAndEquipment` 0000909832-24-000049 |
| Total debt | $5.90bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000909832-24-000049; `LongTermDebtCurrent` 0000909832-24-000049 |
| Net margin | 2.9% | net income / revenue | `NetIncomeLoss` 0000909832-24-000049; `Revenues` 0000909832-24-000049 |
| Gross margin | 12.6% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0000909832-24-000049; `CostOfGoodsAndServicesSold` 0000909832-24-000049 |
| Operating margin | 3.6% | operating income / revenue | `OperatingIncomeLoss` 0000909832-24-000049; `Revenues` 0000909832-24-000049 |
| Revenue growth | 5.0% | revenue / prior-year revenue - 1 | `Revenues` 0000909832-24-000049; `Revenues` 0000909832-24-000049 |
| EBITDA | $11.52bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000909832-24-000049; `DepreciationDepletionAndAmortization` 0000909832-24-000049 |
| Debt / EBITDA | 0.51x | total debt / EBITDA | `LongTermDebtNoncurrent` 0000909832-24-000049; `LongTermDebtCurrent` 0000909832-24-000049 |
| Interest coverage | 54.94x | operating income / interest expense | `OperatingIncomeLoss` 0000909832-24-000049; `InterestExpense` 0000909832-24-000049 |
| Operating cash flow / debt | 192.3% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000909832-24-000049; `LongTermDebtNoncurrent` 0000909832-24-000049 |
| Long-term debt / equity | 0.25x | total debt / equity | `LongTermDebtNoncurrent` 0000909832-24-000049; `LongTermDebtCurrent` 0000909832-24-000049 |
| Dividend payout | 122.7% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000909832-24-000049; `NetIncomeLoss` 0000909832-24-000049 |
| Inventory days | 31 days | inventory / cost of revenue x 365 | `InventoryNet` 0000909832-24-000049; `CostOfGoodsAndServicesSold` 0000909832-24-000049 |
| Shares outstanding (cover page) | 443.1m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000909832-24-000049 |

Not reported as a number, with the reason:

- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2024-09-01

## Five fiscal years

| Item | 2020-08-30 | 2021-08-29 | 2022-08-28 | 2023-09-03 | 2024-09-01 |
|---|---|---|---|---|---|
| Revenue | $166.76bn | $195.93bn | $226.95bn | $242.29bn | $254.45bn |
| Net income | $4.00bn | $5.01bn | $5.84bn | $6.29bn | $7.37bn |
| Operating cash flow | $8.86bn | $8.96bn | $7.39bn | $11.07bn | $11.34bn |
| Capex | $2.81bn | $3.59bn | $3.89bn | $4.32bn | $4.71bn |
| Long-term debt | $7.51bn | $6.69bn | $6.48bn | $5.38bn | $5.79bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +11.1% a year from fiscal 2020 to 2024 ($166.76bn to $254.45bn).
- Free cash flow was $6.63bn against net income of $7.37bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2025-03-31-S1 | 2025-03-31 | NO TRADE | FB63.1 case | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Staples sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
