---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1469367
ticker: RUN
sic: "1700"
research_profile: INDUSTRIAL
as_of: 2023-03-31
fiscal_year: 2022-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2023-03-31-S1/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001469367.json
---

# Sunrun Inc. (RUN)

> [!info] Built only from SEC filings filed on or before 2023-03-31 (source: `data/fb631/cases/FB631-2023-03-31-S1/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Sunrun Inc.; CIK 1469367; SIC 1700
- ticker used here: RUN
- research profile: **INDUSTRIAL** (SIC 1700 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2022-12-31 (10-K filed 2023-02-22)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.32bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001469367-23-000030 |
| Net income | $173.4m | net_income | `NetIncomeLoss` 0001469367-23-000030 |
| Operating cash flow | -$848.8m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001469367-23-000030 |
| Capital expenditure | $18.2m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001469367-23-000030 |
| Total assets | $19.27bn | assets | `Assets` 0001469367-23-000030 |
| Equity | $6.71bn | equity | `StockholdersEquity` 0001469367-23-000030 |
| Cash | $953.0m | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0001469367-23-000030 |
| Free cash flow | -$867.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001469367-23-000030; `PaymentsToAcquirePropertyPlantAndEquipment` 0001469367-23-000030 |
| Total debt | $8.40bn | LongTermDebt | `LongTermDebt` 0001469367-23-000030 |
| Net margin | 7.5% | net income / revenue | `NetIncomeLoss` 0001469367-23-000030; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001469367-23-000030 |
| Operating margin | -28.5% | operating income / revenue | `OperatingIncomeLoss` 0001469367-23-000030; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001469367-23-000030 |
| Revenue growth | 44.2% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001469367-23-000030; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001469367-23-000030 |
| EBITDA | -$635.0m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001469367-23-000030; `DepreciationDepletionAndAmortization` 0001469367-23-000030 |
| Operating cash flow / debt | -10.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001469367-23-000030; `LongTermDebt` 0001469367-23-000030 |
| Long-term debt / equity | 1.25x | total debt / equity | `LongTermDebt` 0001469367-23-000030; `StockholdersEquity` 0001469367-23-000030 |
| Capex / depreciation | 0.67x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001469367-23-000030; `DepreciationDepletionAndAmortization` 0001469367-23-000030 |
| Capex / operating cash flow | -2.1% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001469367-23-000030; `NetCashProvidedByUsedInOperatingActivities` 0001469367-23-000030 |
| Capex / revenue | 0.8% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001469367-23-000030; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001469367-23-000030 |
| Receivable days | 34 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0001469367-23-000030; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001469367-23-000030 |
| Shares outstanding (cover page) | 214.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001469367-23-000030 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Inventory days: UNAVAILABLE: missing cost_of_revenue (concepts ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'])
- Remaining performance obligations (backlog): UNAVAILABLE: none of ['RevenueRemainingPerformanceObligation'] filed for 2022-12-31

## Five fiscal years

| Item | 2018 | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|
| Revenue | $760.0m | $858.6m | $922.2m | $1.61bn | $2.32bn |
| Net income | $26.7m | $26.3m | -$173.4m | -$79.4m | $173.4m |
| Operating cash flow | -$62.5m | -$204.5m | -$318.0m | -$817.2m | -$848.8m |
| Capex | $5.0m | $25.3m | $3.1m | $8.6m | $18.2m |
| Long-term debt | $1.71bn | $2.22bn | $4.80bn | $6.50bn | $8.40bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +32.2% a year from fiscal 2018 to 2022 ($760.0m to $2.32bn).
- Free cash flow was -$867.0m against net income of $173.4m: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2023-03-31-S1 | 2023-03-31 | NO TRADE | FB63.1 case | NEUTRAL / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
