---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1828318
ticker: ENVX
sic: "3690"
research_profile: INDUSTRIAL
as_of: 2023-09-29
fiscal_year: 2023-01-01
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2023-09-29-S4/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001828318.json
---

# Enovix Corp (ENVX)

> [!info] Built only from SEC filings filed on or before 2023-09-29 (source: `data/fb631/cases/FB631-2023-09-29-S4/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Enovix Corp; CIK 1828318; SIC 3690
- ticker used here: ENVX
- former SPAC or shell (combined): closing 2021-07-13, public 2021-07-19 (BOT 1 contract FD-691, `state/fb691/registry.json`). 1 reports whose period ended before the closing are shell reports and are not used for this company; earlier years come only from the company's own later reports (accounting predecessor) or stay blank. [[First-filed early years of a SPAC successor belong to the shell]]
- research profile: **INDUSTRIAL** (SIC 3690 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2023-01-01 (10-K filed 2023-03-01)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $6.2m | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001828318-23-000071 |
| Net income | -$51.6m | net_income | `NetIncomeLoss` 0001828318-23-000071 |
| Operating cash flow | -$82.7m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001828318-23-000071 |
| Capital expenditure | $36.2m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001828318-23-000071 |
| Total assets | $440.6m | assets | `Assets` 0001828318-23-000071 |
| Equity | $356.4m | equity | `StockholdersEquity` 0001828318-23-000071 |
| Cash | $322.9m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001828318-23-000071 |
| Free cash flow | -$119.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001828318-23-000071; `PaymentsToAcquirePropertyPlantAndEquipment` 0001828318-23-000071 |
| Total debt | $0 | DebtLongtermAndShorttermCombinedAmount | `DebtLongtermAndShorttermCombinedAmount` 0001828318-23-000071 |
| Net margin | -832.3% | net income / revenue | `NetIncomeLoss` 0001828318-23-000071; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001828318-23-000071 |
| Gross margin | -274.7% | gross profit / revenue | `GrossProfit` 0001828318-23-000071; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001828318-23-000071 |
| Operating margin | -2128.0% | operating income / revenue | `OperatingIncomeLoss` 0001828318-23-000071; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001828318-23-000071 |
| EBITDA | -$124.6m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001828318-23-000071; `DepreciationDepletionAndAmortization` 0001828318-23-000071 |
| Long-term debt / equity | 0.00x | total debt / equity | `DebtLongtermAndShorttermCombinedAmount` 0001828318-23-000071; `StockholdersEquity` 0001828318-23-000071 |
| Capex / depreciation | 4.88x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001828318-23-000071; `DepreciationDepletionAndAmortization` 0001828318-23-000071 |
| Capex / operating cash flow | -43.8% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001828318-23-000071; `NetCashProvidedByUsedInOperatingActivities` 0001828318-23-000071 |
| Capex / revenue | 583.9% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001828318-23-000071; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001828318-23-000071 |
| Inventory days | 10 days | inventory / cost of revenue x 365 | `InventoryNet` 0001828318-23-000071; `CostOfGoodsAndServicesSold` 0001828318-23-000071 |
| Receivable days | 10 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001828318-23-000071; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001828318-23-000071 |
| Shares outstanding (cover page) | 157.8m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001828318-23-000071 |

Not reported as a number, with the reason:

- Revenue growth: UNAVAILABLE: fewer than two revenue years
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: UNAVAILABLE: no interest expense or operating income
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2023-01-01

## Five fiscal years

| Item | 2020 | 2022-01-02 | 2023-01-01 |
|---|---|---|---|
| Revenue | $0 | $0 | $6.2m |
| Net income | -$39.6m | -$125.9m | -$51.6m |
| Operating cash flow | -$20.1m | -$51.3m | -$82.7m |
| Capex | $27.0m | $43.6m | $36.2m |
| Long-term debt | n/a | n/a | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Free cash flow was -$119.0m against net income of -$51.6m: cash earnings fell short of accounting earnings.
- Gross margin of -274.7% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2023-09-29-S4 | 2023-09-29 | INSUFFICIENT EVIDENCE | FB63.1 case | INSUFFICIENT / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
