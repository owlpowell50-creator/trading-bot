---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1145197
ticker: PODD
sic: "3841"
research_profile: HEALTH_CARE
as_of: 2021-12-31
fiscal_year: 2020-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-12-31-XLV/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001145197.json
---

# Insulet Corp (PODD)

> [!info] Built only from SEC filings filed on or before 2021-12-31 (source: `data/fb64/cases/FB64-B-2021-12-31-XLV/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: INSULET CORP; CIK 1145197; SIC 3841
- ticker used here: PODD
- research profile: **HEALTH_CARE** (SIC 3841 -> HEALTH_CARE)

## Fiscal year ending 2020-12-31 (10-K filed 2021-02-24)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $904.4m | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001145197-21-000009 |
| Net income | $6.8m | net_income | `NetIncomeLoss` 0001145197-21-000009 |
| Operating cash flow | $84.0m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001145197-21-000009 |
| Capital expenditure | $129.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001145197-21-000009 |
| Total assets | $1.87bn | assets | `Assets` 0001145197-21-000009 |
| Equity | $603.6m | equity | `StockholdersEquity` 0001145197-21-000009 |
| Cash | $907.2m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001145197-21-000009 |
| Free cash flow | -$45.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001145197-21-000009; `PaymentsToAcquirePropertyPlantAndEquipment` 0001145197-21-000009 |
| Total debt | $1.06bn | LongTermDebt | `LongTermDebt` 0001145197-21-000009 |
| Net margin | 0.8% | net income / revenue | `NetIncomeLoss` 0001145197-21-000009; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001145197-21-000009 |
| Gross margin | 64.4% | gross profit / revenue | `GrossProfit` 0001145197-21-000009; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001145197-21-000009 |
| Operating margin | 5.7% | operating income / revenue | `OperatingIncomeLoss` 0001145197-21-000009; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001145197-21-000009 |
| Revenue growth | 22.5% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001145197-21-000009; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001145197-21-000009 |
| EBITDA | $106.9m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001145197-21-000009; `DepreciationDepletionAndAmortization` 0001145197-21-000009 |
| Debt / EBITDA | 9.91x | total debt / EBITDA | `LongTermDebt` 0001145197-21-000009; `OperatingIncomeLoss` 0001145197-21-000009 |
| Interest coverage | 1.07x | operating income / interest expense | `OperatingIncomeLoss` 0001145197-21-000009; `InterestExpense` 0001145197-21-000009 |
| Operating cash flow / debt | 7.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001145197-21-000009; `LongTermDebt` 0001145197-21-000009 |
| Long-term debt / equity | 1.75x | total debt / equity | `LongTermDebt` 0001145197-21-000009; `StockholdersEquity` 0001145197-21-000009 |
| Capex / depreciation | 2.33x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001145197-21-000009; `DepreciationDepletionAndAmortization` 0001145197-21-000009 |
| Capex / operating cash flow | 153.6% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001145197-21-000009; `NetCashProvidedByUsedInOperatingActivities` 0001145197-21-000009 |
| Capex / revenue | 14.3% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001145197-21-000009; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001145197-21-000009 |
| R&D expense | $146.8m | rnd | `ResearchAndDevelopmentExpense` 0001145197-21-000009 |
| R&D / revenue | 16.2% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001145197-21-000009; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001145197-21-000009 |
| Shares outstanding (cover page) | 66.1m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001145197-21-000009 |

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $367.0m | $463.8m | $563.8m | $738.2m | $904.4m |
| Net income | -$28.9m | -$26.8m | $3.3m | $11.6m | $6.8m |
| Operating cash flow | $15.9m | $41.3m | $35.9m | $98.4m | $84.0m |
| Capex | $22.1m | $73.8m | $157.4m | $163.7m | $129.0m |
| Long-term debt | $332.8m | $566.2m | $592.0m | $887.9m | $1.04bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +25.3% a year from fiscal 2016 to 2020 ($367.0m to $904.4m).
- Free cash flow was -$45.0m against net income of $6.8m: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-12-31-XLV | 2021-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] ·  · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
