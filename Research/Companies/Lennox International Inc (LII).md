---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1069202
ticker: LII
sic: "3585"
research_profile: INDUSTRIAL
as_of: 2024-03-28
fiscal_year: 2023-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2024-03-28-S2/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001069202.json
---

# Lennox International Inc (LII)

> [!info] Built only from SEC filings filed on or before 2024-03-28 (source: `data/fb631/cases/FB631-2024-03-28-S2/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: LENNOX INTERNATIONAL INC; CIK 1069202; SIC 3585
- ticker used here: LII
- research profile: **INDUSTRIAL** (SIC 3585 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2023-12-31 (10-K filed 2024-02-13)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $4.98bn | revenue | `Revenues` 0001628280-24-004446 |
| Net income | $590.1m | net_income | `NetIncomeLoss` 0001628280-24-004446 |
| Operating cash flow | $736.2m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001628280-24-004446 |
| Capital expenditure | $250.2m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-24-004446 |
| Total assets | $2.80bn | assets | `Assets` 0001628280-24-004446 |
| Equity | $285.3m | equity | `StockholdersEquity` 0001628280-24-004446 |
| Cash | $60.7m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001628280-24-004446 |
| Free cash flow | $486.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001628280-24-004446; `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-24-004446 |
| Total debt | $1.31bn | DebtAndCapitalLeaseObligations | `DebtAndCapitalLeaseObligations` 0001628280-24-004446 |
| Net margin | 11.8% | net income / revenue | `NetIncomeLoss` 0001628280-24-004446; `Revenues` 0001628280-24-004446 |
| Gross margin | 31.1% | gross profit / revenue | `GrossProfit` 0001628280-24-004446; `Revenues` 0001628280-24-004446 |
| Operating margin | 15.9% | operating income / revenue | `OperatingIncomeLoss` 0001628280-24-004446; `Revenues` 0001628280-24-004446 |
| Revenue growth | 5.6% | revenue / prior-year revenue - 1 | `Revenues` 0001628280-24-004446; `Revenues` 0001628280-24-004446 |
| EBITDA | $876.1m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001628280-24-004446; `DepreciationAndAmortization` 0001628280-24-004446 |
| Debt / EBITDA | 1.49x | total debt / EBITDA | `DebtAndCapitalLeaseObligations` 0001628280-24-004446; `OperatingIncomeLoss` 0001628280-24-004446 |
| Interest coverage | 15.28x | operating income / interest expense | `OperatingIncomeLoss` 0001628280-24-004446; `InterestExpense` 0001628280-24-004446 |
| Operating cash flow / debt | 56.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001628280-24-004446; `DebtAndCapitalLeaseObligations` 0001628280-24-004446 |
| Long-term debt / equity | 4.57x | total debt / equity | `DebtAndCapitalLeaseObligations` 0001628280-24-004446; `StockholdersEquity` 0001628280-24-004446 |
| Capex / depreciation | 2.91x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-24-004446; `DepreciationAndAmortization` 0001628280-24-004446 |
| Capex / operating cash flow | 34.0% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-24-004446; `NetCashProvidedByUsedInOperatingActivities` 0001628280-24-004446 |
| Capex / revenue | 5.0% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001628280-24-004446; `Revenues` 0001628280-24-004446 |
| Inventory days | 74 days | inventory / cost of revenue x 365 | `InventoryNet` 0001628280-24-004446; `CostOfGoodsAndServicesSold` 0001628280-24-004446 |
| Shares outstanding (cover page) | 35.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001628280-24-004446 |

Not reported as a number, with the reason:

- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2023-12-31

## Five fiscal years

| Item | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|
| Revenue | $3.81bn | $3.63bn | $4.19bn | $4.72bn | $4.98bn |
| Net income | $408.7m | $356.3m | $464.0m | $497.1m | $590.1m |
| Operating cash flow | $396.1m | $612.4m | $515.5m | $302.3m | $736.2m |
| Capex | $105.6m | $78.5m | $106.8m | $101.1m | $250.2m |
| Long-term debt | $849.3m | $970.7m | $1.23bn | $814.2m | $1.14bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +7.0% a year from fiscal 2019 to 2023 ($3.81bn to $4.98bn).
- Free cash flow was $486.0m against net income of $590.1m: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 1.49x is below the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 15.28x is above the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 31.1% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2022-03-31-S2 | 2022-03-31 | NO TRADE | FB63.1 case | SUPPORTIVE / NEUTRAL |
| FB631-2024-03-28-S2 | 2024-03-28 | NO TRADE | FB63.1 case | SUPPORTIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
