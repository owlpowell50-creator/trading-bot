---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 864749
ticker: TRMB
sic: "3829"
research_profile: INDUSTRIAL
as_of: 2022-09-30
fiscal_year: 2021-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2022-09-30-S2/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000864749.json
---

# Trimble Inc. (TRMB)

> [!info] Built only from SEC filings filed on or before 2022-09-30 (source: `data/fb631/cases/FB631-2022-09-30-S2/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: TRIMBLE INC.; CIK 864749; SIC 3829
- ticker used here: TRMB
- research profile: **INDUSTRIAL** (SIC 3829 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2021-12-31 (10-K filed 2022-02-23)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.66bn | revenue | `Revenues` 0000864749-22-000044 |
| Net income | $492.7m | net_income | `NetIncomeLoss` 0000864749-22-000044 |
| Operating cash flow | $750.5m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000864749-22-000044 |
| Capital expenditure | $46.1m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000864749-22-000044 |
| Total assets | $7.10bn | assets | `Assets` 0000864749-22-000044 |
| Equity | $3.94bn | equity | `StockholdersEquity` 0000864749-22-000044 |
| Cash | $325.7m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000864749-22-000044 |
| Free cash flow | $704.4m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000864749-22-000044; `PaymentsToAcquirePropertyPlantAndEquipment` 0000864749-22-000044 |
| Total debt | $1.29bn | DebtLongtermAndShorttermCombinedAmount | `DebtLongtermAndShorttermCombinedAmount` 0000864749-22-000044 |
| Net margin | 13.5% | net income / revenue | `NetIncomeLoss` 0000864749-22-000044; `Revenues` 0000864749-22-000044 |
| Gross margin | 55.6% | gross profit / revenue | `GrossProfit` 0000864749-22-000044; `Revenues` 0000864749-22-000044 |
| Operating margin | 15.3% | operating income / revenue | `OperatingIncomeLoss` 0000864749-22-000044; `Revenues` 0000864749-22-000044 |
| Revenue growth | 16.1% | revenue / prior-year revenue - 1 | `Revenues` 0000864749-22-000044; `Revenues` 0000864749-22-000044 |
| EBITDA | $602.3m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000864749-22-000044; `Depreciation` 0000864749-22-000044 |
| Debt / EBITDA | 2.15x | total debt / EBITDA | `DebtLongtermAndShorttermCombinedAmount` 0000864749-22-000044; `OperatingIncomeLoss` 0000864749-22-000044 |
| Interest coverage | 9.08x | operating income / interest expense | `OperatingIncomeLoss` 0000864749-22-000044; `InterestPaidNet` 0000864749-22-000044 |
| Operating cash flow / debt | 58.0% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000864749-22-000044; `DebtLongtermAndShorttermCombinedAmount` 0000864749-22-000044 |
| Long-term debt / equity | 0.33x | total debt / equity | `DebtLongtermAndShorttermCombinedAmount` 0000864749-22-000044; `StockholdersEquity` 0000864749-22-000044 |
| Capex / depreciation | 1.12x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000864749-22-000044; `Depreciation` 0000864749-22-000044 |
| Capex / operating cash flow | 6.1% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000864749-22-000044; `NetCashProvidedByUsedInOperatingActivities` 0000864749-22-000044 |
| Capex / revenue | 1.3% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000864749-22-000044; `Revenues` 0000864749-22-000044 |
| Inventory days | 82 days | inventory / cost of revenue x 365 | `InventoryNet` 0000864749-22-000044; `CostOfGoodsAndServicesSold` 0000864749-22-000044 |
| Receivable days | 62 days | receivables / revenue x 365 | `AccountsReceivableNetCurrent` 0000864749-22-000044; `Revenues` 0000864749-22-000044 |
| Remaining performance obligations (backlog) | $1.80bn | backlog | `RevenueRemainingPerformanceObligation` 0000864749-22-000044 |
| Shares outstanding (cover page) | 251.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000864749-22-000044 |

## Five fiscal years

| Item | 2017-12-29 | 2018-12-28 | 2020-01-03 | 2021-01-01 | 2021 |
|---|---|---|---|---|---|
| Revenue | $2.65bn | $3.13bn | $3.27bn | $3.15bn | $3.66bn |
| Net income | $118.4m | $282.8m | $514.3m | $389.9m | $492.7m |
| Operating cash flow | $429.7m | $486.7m | $585.0m | $672.0m | $750.5m |
| Capex | $43.7m | $67.6m | $69.0m | $56.8m | $46.1m |
| Long-term debt | $785.5m | $1.71bn | $1.62bn | $1.29bn | $1.29bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +8.4% a year from fiscal 2017 to 2021 ($2.65bn to $3.66bn).
- Free cash flow was $704.4m against net income of $492.7m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 2.15x is below the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 9.08x is above the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 55.6% is above the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2022-09-30-S2 | 2022-09-30 | NO TRADE | FB63.1 case | SUPPORTIVE / NEGATIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
