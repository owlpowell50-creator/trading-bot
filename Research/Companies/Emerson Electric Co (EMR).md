---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 32604
ticker: EMR
sic: "3600"
research_profile: INDUSTRIAL
as_of: 2023-09-29
fiscal_year: 2022-09-30
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2023-09-29-S1/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000032604.json
---

# Emerson Electric Co (EMR)

> [!info] Built only from SEC filings filed on or before 2023-09-29 (source: `data/fb631/cases/FB631-2023-09-29-S1/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: EMERSON ELECTRIC CO; CIK 32604; SIC 3600
- ticker used here: EMR
- research profile: **INDUSTRIAL** (SIC 3600 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2022-09-30 (10-K filed 2022-11-14)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $19.63bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000032604-22-000041 |
| Net income | $3.23bn | net_income | `NetIncomeLoss` 0000032604-22-000041 |
| Operating cash flow | $2.92bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000032604-22-000041 |
| Capital expenditure | $531.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000032604-22-000041 |
| Total assets | $35.67bn | assets | `Assets` 0000032604-22-000041 |
| Equity | $10.36bn | equity | `StockholdersEquity` 0000032604-22-000041 |
| Cash | $1.80bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000032604-22-000041 |
| Free cash flow | $2.39bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000032604-22-000041; `PaymentsToAcquirePropertyPlantAndEquipment` 0000032604-22-000041 |
| Total debt | $9.29bn | notes + secured debt + credit line + short-term borrowings (REIT-style tagging) | `NotesPayable` 0000032604-22-000041; `LongTermDebtCurrent` 0000032604-22-000041 |
| Net margin | 16.5% | net income / revenue | `NetIncomeLoss` 0000032604-22-000041; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000032604-22-000041 |
| Gross margin | 41.7% | gross profit / revenue | `GrossProfit` 0000032604-22-000041; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000032604-22-000041 |
| Revenue growth | 7.6% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0000032604-22-000041; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000032604-22-000041 |
| Operating cash flow / debt | 31.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000032604-22-000041; `NotesPayable` 0000032604-22-000041 |
| Long-term debt / equity | 0.90x | total debt / equity | `NotesPayable` 0000032604-22-000041; `LongTermDebtCurrent` 0000032604-22-000041 |
| Capex / depreciation | 0.51x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000032604-22-000041; `DepreciationDepletionAndAmortization` 0000032604-22-000041 |
| Capex / operating cash flow | 18.2% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000032604-22-000041; `NetCashProvidedByUsedInOperatingActivities` 0000032604-22-000041 |
| Capex / revenue | 2.7% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000032604-22-000041; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000032604-22-000041 |
| Inventory days | 70 days | inventory / cost of revenue x 365 | `InventoryNet` 0000032604-22-000041; `CostOfGoodsAndServicesSold` 0000032604-22-000041 |
| Receivable days | 56 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000032604-22-000041; `RevenueFromContractWithCustomerExcludingAssessedTax` 0000032604-22-000041 |
| Remaining performance obligations (backlog) | $8.10bn | backlog | `RevenueRemainingPerformanceObligation` 0000032604-22-000041 |
| Shares outstanding (cover page) | 591.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000032604-22-000041 |

Not reported as a number, with the reason:

- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- EBITDA: UNAVAILABLE: no operating income
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: UNAVAILABLE: no interest expense or operating income

## Five fiscal years

| Item | 2018-09-30 | 2019-09-30 | 2020-09-30 | 2021-09-30 | 2022-09-30 |
|---|---|---|---|---|---|
| Revenue | $17.41bn | $18.37bn | $16.79bn | $18.24bn | $19.63bn |
| Net income | $2.20bn | $2.31bn | $1.97bn | $2.30bn | $3.23bn |
| Operating cash flow | $2.89bn | $3.01bn | $3.08bn | $3.58bn | $2.92bn |
| Capex | $617.0m | $594.0m | $538.0m | $581.0m | $531.0m |
| Long-term debt | $3.14bn | $4.28bn | $6.33bn | $5.79bn | $8.26bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +3.0% a year from fiscal 2018 to 2022 ($17.41bn to $19.63bn).
- Free cash flow was $2.39bn against net income of $3.23bn: cash earnings fell short of accounting earnings.
- Gross margin of 41.7% is above the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2023-09-29-S1 | 2023-09-29 | NO TRADE | FB63.1 case | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
