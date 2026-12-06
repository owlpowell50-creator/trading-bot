---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1756262
ticker: TMDX
sic: "3845"
research_profile: HEALTH_CARE
as_of: 2023-03-31
fiscal_year: 2022-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb631/cases/FB631-2023-03-31-S3/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001756262.json
---

# TransMedics Group, Inc. (TMDX)

> [!info] Built only from SEC filings filed on or before 2023-03-31 (source: `data/fb631/cases/FB631-2023-03-31-S3/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: TransMedics Group, Inc.; CIK 1756262; SIC 3845
- ticker used here: TMDX
- research profile: **HEALTH_CARE** (SIC 3845 -> HEALTH_CARE)

## Fiscal year ending 2022-12-31 (10-K filed 2023-02-27)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $93.5m | revenue | `Revenues` 0000950170-23-004652 |
| Net income | -$36.2m | net_income | `NetIncomeLoss` 0000950170-23-004652 |
| Operating cash flow | -$45.8m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000950170-23-004652 |
| Capital expenditure | $11.9m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-23-004652 |
| Total assets | $277.1m | assets | `Assets` 0000950170-23-004652 |
| Equity | $187.4m | equity | `StockholdersEquity` 0000950170-23-004652 |
| Cash | $201.2m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000950170-23-004652 |
| Free cash flow | -$57.7m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000950170-23-004652; `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-23-004652 |
| Total debt | $58.7m | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000950170-23-004652 |
| Net margin | -38.8% | net income / revenue | `NetIncomeLoss` 0000950170-23-004652; `Revenues` 0000950170-23-004652 |
| Gross margin | 69.8% | gross profit / revenue | `GrossProfit` 0000950170-23-004652; `Revenues` 0000950170-23-004652 |
| Operating margin | -33.6% | operating income / revenue | `OperatingIncomeLoss` 0000950170-23-004652; `Revenues` 0000950170-23-004652 |
| Revenue growth | 208.8% | revenue / prior-year revenue - 1 | `Revenues` 0000950170-23-004652; `Revenues` 0000950170-23-004652 |
| EBITDA | -$28.0m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000950170-23-004652; `DepreciationDepletionAndAmortization` 0000950170-23-004652 |
| Operating cash flow / debt | -78.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000950170-23-004652; `LongTermDebtNoncurrent` 0000950170-23-004652 |
| Long-term debt / equity | 0.31x | total debt / equity | `LongTermDebtNoncurrent` 0000950170-23-004652; `StockholdersEquity` 0000950170-23-004652 |
| Capex / depreciation | 3.42x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-23-004652; `DepreciationDepletionAndAmortization` 0000950170-23-004652 |
| Capex / operating cash flow | -26.0% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-23-004652; `NetCashProvidedByUsedInOperatingActivities` 0000950170-23-004652 |
| Capex / revenue | 12.7% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000950170-23-004652; `Revenues` 0000950170-23-004652 |
| R&D expense | $26.8m | rnd | `ResearchAndDevelopmentExpense` 0000950170-23-004652 |
| R&D / revenue | 28.7% | R&D / revenue | `ResearchAndDevelopmentExpense` 0000950170-23-004652; `Revenues` 0000950170-23-004652 |
| Shares outstanding (cover page) | 32.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000950170-23-004652 |

Not reported as a number, with the reason:

- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest

## Five fiscal years

| Item | 2018-12-29 | 2019-12-28 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|
| Revenue | $13.0m | $23.6m | $25.6m | $30.3m | $93.5m |
| Net income | -$23.8m | -$33.5m | -$28.7m | -$44.2m | -$36.2m |
| Operating cash flow | -$26.0m | -$32.3m | -$30.3m | -$28.9m | -$45.8m |
| Capex | $418,000 | $165,000 | $455,000 | $3.5m | $11.9m |
| Long-term debt | $33.7m | $34.1m | $34.7m | $35.2m | $58.7m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +63.7% a year from fiscal 2018 to 2022 ($13.0m to $93.5m).
- Free cash flow was -$57.7m against net income of -$36.2m: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- **PRIORITY_PICKS_SMALLER**: year ending 2020-12-31: the map picks Revenues 25,639,000; RevenueFromContractWithCustomerExcludingAssessedTax 28,356,000 (+10.6%); likely cause: total Revenues smaller than contract revenue: usually derivative losses or other non-contract items netted into the total (energy producers' commodity hedges, utilities' alternative revenue programs); check the income statement
- **PRIORITY_PICKS_SMALLER**: year ending 2021-12-31: the map picks Revenues 30,262,000; RevenueFromContractWithCustomerExcludingAssessedTax 31,385,000 (+3.7%); likely cause: total Revenues smaller than contract revenue: usually derivative losses or other non-contract items netted into the total (energy producers' commodity hedges, utilities' alternative revenue programs); check the income statement
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB631-2023-03-31-S3 | 2023-03-31 | NO TRADE | FB63.1 case | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] ·  · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
