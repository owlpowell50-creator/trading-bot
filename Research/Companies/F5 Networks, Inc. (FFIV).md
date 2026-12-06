---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1048695
ticker: FFIV
sic: "3576"
research_profile: SOFTWARE_INTERNET
as_of: 2020-12-31
fiscal_year: 2020-09-30
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-12-31-XLK/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001048695.json
---

# F5 Networks, Inc. (FFIV)

> [!info] Built only from SEC filings filed on or before 2020-12-31 (source: `data/fb64/cases/FB64-B-2020-12-31-XLK/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: F5 NETWORKS, INC.; CIK 1048695; SIC 3576
- ticker used here: FFIV
- research profile: **SOFTWARE_INTERNET** (SIC 3576 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2020-09-30 (10-K filed 2020-11-19)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.35bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001048695-20-000041 |
| Net income | $307.4m | net_income | `NetIncomeLoss` 0001048695-20-000041 |
| Operating cash flow | $660.9m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001048695-20-000041 |
| Capital expenditure | $59.9m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001048695-20-000041 |
| Total assets | $4.68bn | assets | `Assets` 0001048695-20-000041 |
| Equity | $2.23bn | equity | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0001048695-20-000041 |
| Cash | $849.6m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001048695-20-000041 |
| Free cash flow | $601.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001048695-20-000041; `PaymentsToAcquirePropertyPlantAndEquipment` 0001048695-20-000041 |
| Total debt | $388.3m | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0001048695-20-000041; `LongTermDebtCurrent` 0001048695-20-000041 |
| Net margin | 13.1% | net income / revenue | `NetIncomeLoss` 0001048695-20-000041; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001048695-20-000041 |
| Gross margin | 82.6% | gross profit / revenue | `GrossProfit` 0001048695-20-000041; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001048695-20-000041 |
| Operating margin | 16.7% | operating income / revenue | `OperatingIncomeLoss` 0001048695-20-000041; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001048695-20-000041 |
| Revenue growth | 4.8% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001048695-20-000041; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001048695-20-000041 |
| EBITDA | $488.1m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001048695-20-000041; `DepreciationDepletionAndAmortization` 0001048695-20-000041 |
| Debt / EBITDA | 0.80x | total debt / EBITDA | `LongTermDebtNoncurrent` 0001048695-20-000041; `LongTermDebtCurrent` 0001048695-20-000041 |
| Interest coverage | 59.72x | operating income / interest expense | `OperatingIncomeLoss` 0001048695-20-000041; `InterestPaidNet` 0001048695-20-000041 |
| Operating cash flow / debt | 170.2% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001048695-20-000041; `LongTermDebtNoncurrent` 0001048695-20-000041 |
| Long-term debt / equity | 0.17x | total debt / equity | `LongTermDebtNoncurrent` 0001048695-20-000041; `LongTermDebtCurrent` 0001048695-20-000041 |
| R&D expense | $441.3m | rnd | `ResearchAndDevelopmentExpense` 0001048695-20-000041 |
| R&D / revenue | 18.8% | R&D / revenue | `ResearchAndDevelopmentExpense` 0001048695-20-000041; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001048695-20-000041 |
| Shares outstanding (cover page) | 61.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001048695-20-000041 |

## Five fiscal years

| Item | 2016-09-30 | 2017-09-30 | 2018-09-30 | 2019-09-30 | 2020-09-30 |
|---|---|---|---|---|---|
| Revenue | $2.00bn | $2.09bn | $2.16bn | $2.24bn | $2.35bn |
| Net income | $365.9m | $420.8m | $453.7m | $427.7m | $307.4m |
| Operating cash flow | $711.5m | $740.3m | $761.1m | $747.8m | $660.9m |
| Capex | $63.5m | $38.7m | $53.5m | $103.5m | $59.9m |
| Long-term debt | n/a | n/a | n/a | $0 | $369.0m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +4.2% a year from fiscal 2016 to 2020 ($2.00bn to $2.35bn).
- Free cash flow was $601.0m against net income of $307.4m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-12-31-XLK | 2020-12-31 | NO TRADE | G3 track record not validated | NEUTRAL / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
