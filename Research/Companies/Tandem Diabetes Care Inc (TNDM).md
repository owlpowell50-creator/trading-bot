---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1438133
ticker: TNDM
sic: "3841"
research_profile: HEALTH_CARE
as_of: 2019-12-31
fiscal_year: 2018-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-12-31-XLV/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001438133.json
---

# Tandem Diabetes Care Inc (TNDM)

> [!info] Built only from SEC filings filed on or before 2019-12-31 (source: `data/fb64/cases/FB64-B-2019-12-31-XLV/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: TANDEM DIABETES CARE INC; CIK 1438133; SIC 3841
- ticker used here: TNDM
- research profile: **HEALTH_CARE** (SIC 3841 -> HEALTH_CARE)

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $183.9m | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004469 |
| Net income | -$122.6m | net_income | `NetIncomeLoss` 0001564590-19-004469 |
| Operating cash flow | -$8.3m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001564590-19-004469 |
| Capital expenditure | $3.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004469 |
| Total assets | $206.3m | assets | `Assets` 0001564590-19-004469 |
| Equity | $131.3m | equity | `StockholdersEquity` 0001564590-19-004469 |
| Cash | $41.8m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001564590-19-004469 |
| Free cash flow | -$11.3m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001564590-19-004469; `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004469 |
| Net margin | -66.7% | net income / revenue | `NetIncomeLoss` 0001564590-19-004469; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004469 |
| Gross margin | 48.9% | gross profit / revenue | `GrossProfit` 0001564590-19-004469; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004469 |
| Operating margin | -24.3% | operating income / revenue | `OperatingIncomeLoss` 0001564590-19-004469; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004469 |
| Revenue growth | 70.9% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004469; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004469 |
| EBITDA | -$38.8m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001564590-19-004469; `DepreciationDepletionAndAmortization` 0001564590-19-004469 |
| Capex / depreciation | 0.51x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004469; `DepreciationDepletionAndAmortization` 0001564590-19-004469 |
| Capex / operating cash flow | -35.9% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004469; `NetCashProvidedByUsedInOperatingActivities` 0001564590-19-004469 |
| Capex / revenue | 1.6% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001564590-19-004469; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004469 |
| R&D expense | $29.2m | rnd | `ResearchAndDevelopmentExpense` 0001564590-19-004469 |
| R&D / revenue | 15.9% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001564590-19-004469; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001564590-19-004469 |
| Shares outstanding (cover page) | 57.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001564590-19-004469 |

Not reported as a number, with the reason:

- Total debt: UNAVAILABLE: no debt concepts filed
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Operating cash flow / debt: UNAVAILABLE: no debt or no operating cash flow
- Long-term debt / equity: UNAVAILABLE: debt or equity missing

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $49.7m | $72.8m | $84.2m | $107.6m | $183.9m |
| Net income | -$79.5m | -$72.4m | -$83.4m | -$73.0m | -$122.6m |
| Operating cash flow | -$61.4m | -$58.8m | -$61.2m | -$66.1m | -$8.3m |
| Capex | $4.4m | $5.8m | $8.9m | $5.7m | $3.0m |
| Long-term debt | $30.0m | $30.2m | $81.1m | $82.7m | n/a |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +38.7% a year from fiscal 2014 to 2018 ($49.7m to $183.9m).
- Free cash flow was -$11.3m against net income of -$122.6m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-12-31-XLV | 2019-12-31 | NO TRADE | G3 track record not validated | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] ·  · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
