---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1647088
ticker: WSC
sic: "7350"
research_profile: GENERAL
as_of: 2022-03-31
fiscal_year: 2021-12-31
tags:
  - sector/industrials
  - type/company
sources:
  - data/fb631/cases/FB631-2022-03-31-S4/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001647088.json
---

# WillScot Mobile Mini Holdings Corp. (WSC)

> [!info] Built only from SEC filings filed on or before 2022-03-31 (source: `data/fb631/cases/FB631-2022-03-31-S4/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: WillScot Mobile Mini Holdings Corp.; CIK 1647088; SIC 7350
- ticker used here: WSC
- former SPAC or shell (combined): closing 2017-11-29, public 2017-12-05 (BOT 1 contract FD-691, `state/fb691/registry.json`). 9 reports whose period ended before the closing are shell reports and are not used for this company; earlier years come only from the company's own later reports (accounting predecessor) or stay blank. [[First-filed early years of a SPAC successor belong to the shell]]
- research profile: **GENERAL** (SIC 7350 -> GENERAL)

## Fiscal year ending 2021-12-31 (10-K filed 2022-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $1.89bn | revenue | `Revenues` 0001647088-22-000009 |
| Net income | $160.1m | net_income | `ProfitLoss` 0001647088-22-000009 |
| Operating cash flow | $539.9m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001647088-22-000009 |
| Capital expenditure | $30.5m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001647088-22-000009 |
| Total assets | $5.77bn | assets | `Assets` 0001647088-22-000009 |
| Equity | $2.00bn | equity | `StockholdersEquity` 0001647088-22-000009 |
| Cash | $12.7m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001647088-22-000009 |
| Free cash flow | $509.4m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001647088-22-000009; `PaymentsToAcquirePropertyPlantAndEquipment` 0001647088-22-000009 |
| Total debt | $2.69bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0001647088-22-000009 |
| Net margin | 8.5% | net income / revenue | `ProfitLoss` 0001647088-22-000009; `Revenues` 0001647088-22-000009 |
| Gross margin | 51.1% | gross profit / revenue | `GrossProfit` 0001647088-22-000009; `Revenues` 0001647088-22-000009 |
| Operating margin | 19.0% | operating income / revenue | `OperatingIncomeLoss` 0001647088-22-000009; `Revenues` 0001647088-22-000009 |
| Revenue growth | 38.6% | revenue / prior-year revenue - 1 | `Revenues` 0001647088-22-000009; `Revenues` 0001647088-22-000009 |
| EBITDA | $438.3m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001647088-22-000009; `DepreciationAndAmortization` 0001647088-22-000009 |
| Debt / EBITDA | 6.15x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0001647088-22-000009; `OperatingIncomeLoss` 0001647088-22-000009 |
| Interest coverage | 3.05x | operating income / interest expense | `OperatingIncomeLoss` 0001647088-22-000009; `InterestExpense` 0001647088-22-000009 |
| Operating cash flow / debt | 20.0% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001647088-22-000009; `LongTermDebtAndCapitalLeaseObligations` 0001647088-22-000009 |
| Long-term debt / equity | 1.35x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0001647088-22-000009; `StockholdersEquity` 0001647088-22-000009 |
| Capex / depreciation | 0.39x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001647088-22-000009; `DepreciationAndAmortization` 0001647088-22-000009 |
| Capex / operating cash flow | 5.6% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001647088-22-000009; `NetCashProvidedByUsedInOperatingActivities` 0001647088-22-000009 |
| Capex / revenue | 1.6% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001647088-22-000009; `Revenues` 0001647088-22-000009 |
| Shares outstanding (cover page) | 223.3m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001647088-22-000009 |

## Five fiscal years

| Item | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| Revenue | $445.9m | $751.4m | $1.06bn | $1.37bn | $1.89bn |
| Net income | -$147.7m | -$25.2m | -$11.1m | $70.7m | $160.1m |
| Operating cash flow | -$1.4m | $37.1m | $172.6m | $304.8m | $539.9m |
| Capex | $4.4m | $4.6m | $8.3m | $16.5m | $30.5m |
| Long-term debt | $624.9m | $1.67bn | $1.63bn | $2.45bn | $2.69bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +43.6% a year from fiscal 2017 to 2021 ($445.9m to $1.89bn).
- Free cash flow was $509.4m against net income of $160.1m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2022-03-31-S4 | 2022-03-31 | NO TRADE | FB63.1 case | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Industrials sector research]] ·  · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
