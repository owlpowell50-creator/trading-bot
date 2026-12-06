---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 26172
ticker: CMI
sic: "3510"
research_profile: INDUSTRIAL
as_of: 2019-06-28
fiscal_year: 2018-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-06-28-XLI/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000026172.json
---

# Cummins Inc (CMI)

> [!info] Built only from SEC filings filed on or before 2019-06-28 (source: `data/fb64/cases/FB64-B-2019-06-28-XLI/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: CUMMINS INC; CIK 26172; SIC 3510
- ticker used here: CMI
- research profile: **INDUSTRIAL** (SIC 3510 -> INDUSTRIAL)
- methods: [[Order backlog and working capital show an industrial cycle before revenue does]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-11)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $23.77bn | revenue | `Revenues` 0000026172-19-000009 |
| Net income | $2.19bn | net_income | `ProfitLoss` 0000026172-19-000009 |
| Operating cash flow | $2.38bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000026172-19-000009 |
| Capital expenditure | $709.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000026172-19-000009 |
| Total assets | $19.06bn | assets | `Assets` 0000026172-19-000009 |
| Equity | $7.35bn | equity | `StockholdersEquity` 0000026172-19-000009 |
| Cash | $1.30bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000026172-19-000009 |
| Free cash flow | $1.67bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000026172-19-000009; `PaymentsToAcquirePropertyPlantAndEquipment` 0000026172-19-000009 |
| Total debt | $1.64bn | DebtAndCapitalLeaseObligations | `DebtAndCapitalLeaseObligations` 0000026172-19-000009 |
| Net margin | 9.2% | net income / revenue | `ProfitLoss` 0000026172-19-000009; `Revenues` 0000026172-19-000009 |
| Gross margin | 24.1% | gross profit / revenue | `GrossProfit` 0000026172-19-000009; `Revenues` 0000026172-19-000009 |
| Operating margin | 11.7% | operating income / revenue | `OperatingIncomeLoss` 0000026172-19-000009; `Revenues` 0000026172-19-000009 |
| Revenue growth | 16.4% | revenue / prior-year revenue - 1 | `Revenues` 0000026172-19-000009; `Revenues` 0000026172-19-000009 |
| EBITDA | $3.40bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000026172-19-000009; `DepreciationDepletionAndAmortization` 0000026172-19-000009 |
| Debt / EBITDA | 0.48x | total debt / EBITDA | `DebtAndCapitalLeaseObligations` 0000026172-19-000009; `OperatingIncomeLoss` 0000026172-19-000009 |
| Interest coverage | 24.44x | operating income / interest expense | `OperatingIncomeLoss` 0000026172-19-000009; `InterestExpense` 0000026172-19-000009 |
| Operating cash flow / debt | 144.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000026172-19-000009; `DebtAndCapitalLeaseObligations` 0000026172-19-000009 |
| Long-term debt / equity | 0.22x | total debt / equity | `DebtAndCapitalLeaseObligations` 0000026172-19-000009; `StockholdersEquity` 0000026172-19-000009 |
| Capex / depreciation | 1.16x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000026172-19-000009; `DepreciationDepletionAndAmortization` 0000026172-19-000009 |
| Capex / operating cash flow | 29.8% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000026172-19-000009; `NetCashProvidedByUsedInOperatingActivities` 0000026172-19-000009 |
| Capex / revenue | 3.0% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000026172-19-000009; `Revenues` 0000026172-19-000009 |
| Inventory days | 76 days | inventory / cost of revenue x 365 | `InventoryNet` 0000026172-19-000009; `CostOfRevenue` 0000026172-19-000009 |
| Remaining performance obligations (backlog) | $710.0m | backlog | `RevenueRemainingPerformanceObligation` 0000026172-19-000009 |
| Shares outstanding (cover page) | 157.3m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000026172-19-000009 |

Not reported as a number, with the reason:

- Receivable days: UNAVAILABLE: missing receivables (concepts ['AccountsReceivableNetCurrent'])

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $19.22bn | $19.11bn | $17.51bn | $20.43bn | $23.77bn |
| Net income | $1.74bn | $1.47bn | $1.46bn | $994.0m | $2.19bn |
| Operating cash flow | $2.27bn | $2.06bn | $1.94bn | $2.28bn | $2.38bn |
| Capex | $743.0m | $744.0m | $531.0m | $506.0m | $709.0m |
| Long-term debt | $1.58bn | $1.58bn | $1.57bn | $1.59bn | $1.60bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +5.5% a year from fiscal 2014 to 2018 ($19.22bn to $23.77bn).
- Free cash flow was $1.67bn against net income of $2.19bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 0.48x is below the median of the 3 industrial companies in this set (2.70x).
- Interest coverage of 24.44x is above the median of the 3 industrial companies in this set (6.05x).
- Gross margin of 24.1% is below the median of the 3 industrial companies in this set (36.3%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-06-28-XLI | 2019-06-28 | NO TRADE | G3 track record not validated | SUPPORTIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
