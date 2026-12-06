---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1041061
ticker: YUM
sic: "5812"
research_profile: CONSUMER_DISCRETIONARY
as_of: 2022-09-30
fiscal_year: 2021-12-31
tags:
  - sector/consumer-discretionary
  - type/company
sources:
  - data/fb631/cases/FB631-2022-09-30-S1/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001041061.json
---

# Yum Brands Inc (YUM)

> [!info] Built only from SEC filings filed on or before 2022-09-30 (source: `data/fb631/cases/FB631-2022-09-30-S1/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: YUM BRANDS INC; CIK 1041061; SIC 5812
- ticker used here: YUM
- research profile: **CONSUMER_DISCRETIONARY** (SIC 5812 -> CONSUMER_DISCRETIONARY)
- methods: [[Gross margin and inventory turns show a consumer company's pricing power]]

## Fiscal year ending 2021-12-31 (10-K filed 2022-02-23)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $6.58bn | revenue | `Revenues` 0001041061-22-000009 |
| Net income | $1.57bn | net_income | `NetIncomeLoss` 0001041061-22-000009 |
| Operating cash flow | $1.71bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001041061-22-000009 |
| Capital expenditure | $230.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001041061-22-000009 |
| Total assets | $5.97bn | assets | `Assets` 0001041061-22-000009 |
| Equity | -$8.37bn | equity | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0001041061-22-000009 |
| Cash | $486.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001041061-22-000009 |
| Free cash flow | $1.48bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001041061-22-000009; `PaymentsToAcquirePropertyPlantAndEquipment` 0001041061-22-000009 |
| Total debt | $11.25bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0001041061-22-000009; `DebtCurrent` 0001041061-22-000009 |
| Net margin | 23.9% | net income / revenue | `NetIncomeLoss` 0001041061-22-000009; `Revenues` 0001041061-22-000009 |
| Gross margin | 73.8% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0001041061-22-000009; `CostOfGoodsAndServicesSold` 0001041061-22-000009 |
| Operating margin | 32.5% | operating income / revenue | `OperatingIncomeLoss` 0001041061-22-000009; `Revenues` 0001041061-22-000009 |
| Revenue growth | 16.5% | revenue / prior-year revenue - 1 | `Revenues` 0001041061-22-000009; `Revenues` 0001041061-22-000009 |
| EBITDA | $2.30bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001041061-22-000009; `DepreciationDepletionAndAmortization` 0001041061-22-000009 |
| Debt / EBITDA | 4.88x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0001041061-22-000009; `DebtCurrent` 0001041061-22-000009 |
| Interest coverage | 3.88x | operating income / interest expense | `OperatingIncomeLoss` 0001041061-22-000009; `InterestExpenseDebt` 0001041061-22-000009 |
| Operating cash flow / debt | 15.2% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001041061-22-000009; `LongTermDebtAndCapitalLeaseObligations` 0001041061-22-000009 |
| Shares outstanding (cover page) | 289.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001041061-22-000009 |

Not reported as a number, with the reason:

- Long-term debt / equity: SUPPRESSED: negative equity (buybacks or losses): the ratio is meaningless
- Inventory days: UNAVAILABLE: missing inventory (concepts ['InventoryNet'])
- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2021-12-31

## Five fiscal years

| Item | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| Revenue | $5.88bn | $5.69bn | $5.60bn | $5.65bn | $6.58bn |
| Net income | $1.34bn | $1.54bn | $1.29bn | $904.0m | $1.57bn |
| Operating cash flow | $1.03bn | $1.18bn | $1.31bn | $1.30bn | $1.71bn |
| Capex | $318.0m | $234.0m | $196.0m | $160.0m | $230.0m |
| Long-term debt | $9.43bn | $9.75bn | $10.13bn | $10.27bn | $11.18bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.9% a year from fiscal 2017 to 2021 ($5.88bn to $6.58bn).
- Free cash flow was $1.48bn against net income of $1.57bn: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2022-09-30-S1 | 2022-09-30 | NO TRADE | FB63.1 case | SUPPORTIVE / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Consumer Discretionary sector research]] · [[Gross margin and inventory turns show a consumer company's pricing power]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
