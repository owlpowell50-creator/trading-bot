---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1352010
ticker: EPAM
sic: "7371"
research_profile: SOFTWARE_INTERNET
as_of: 2021-06-30
fiscal_year: 2020-12-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-06-30-XLK/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001352010.json
---

# EPAM Systems, Inc. (EPAM)

> [!info] Built only from SEC filings filed on or before 2021-06-30 (source: `data/fb64/cases/FB64-B-2021-06-30-XLK/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: EPAM Systems, Inc.; CIK 1352010; SIC 7371
- ticker used here: EPAM
- research profile: **SOFTWARE_INTERNET** (SIC 7371 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2020-12-31 (10-K filed 2021-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.66bn | revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001352010-21-000010 |
| Net income | $327.2m | net_income | `NetIncomeLoss` 0001352010-21-000010 |
| Operating cash flow | $544.4m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001352010-21-000010 |
| Capital expenditure | $68.8m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001352010-21-000010 |
| Total assets | $2.72bn | assets | `Assets` 0001352010-21-000010 |
| Equity | $1.98bn | equity | `StockholdersEquity` 0001352010-21-000010 |
| Cash | $1.32bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001352010-21-000010 |
| Free cash flow | $475.6m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001352010-21-000010; `PaymentsToAcquirePropertyPlantAndEquipment` 0001352010-21-000010 |
| Total debt | $25.0m | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0001352010-21-000010 |
| Net margin | 12.3% | net income / revenue | `NetIncomeLoss` 0001352010-21-000010; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001352010-21-000010 |
| Gross margin | 34.9% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001352010-21-000010; `CostOfRevenue` 0001352010-21-000010 |
| Operating margin | 14.3% | operating income / revenue | `OperatingIncomeLoss` 0001352010-21-000010; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001352010-21-000010 |
| Revenue growth | 15.9% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerExcludingAssessedTax` 0001352010-21-000010; `RevenueFromContractWithCustomerExcludingAssessedTax` 0001352010-21-000010 |
| EBITDA | $442.2m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001352010-21-000010; `DepreciationAndAmortization` 0001352010-21-000010 |
| Debt / EBITDA | 0.06x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0001352010-21-000010; `OperatingIncomeLoss` 0001352010-21-000010 |
| Interest coverage | 892.53x | operating income / interest expense | `OperatingIncomeLoss` 0001352010-21-000010; `InterestPaidNet` 0001352010-21-000010 |
| Operating cash flow / debt | 2174.3% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001352010-21-000010; `LongTermDebtAndCapitalLeaseObligations` 0001352010-21-000010 |
| Long-term debt / equity | 0.01x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0001352010-21-000010; `StockholdersEquity` 0001352010-21-000010 |
| Shares outstanding (cover page) | 56.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001352010-21-000010 |

Not reported as a number, with the reason:

- R&D expense: UNAVAILABLE: none of ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'] filed for 2020-12-31
- R&D / revenue: UNAVAILABLE: missing rnd (concepts ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'])

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $1.16bn | $1.45bn | $1.84bn | $2.29bn | $2.66bn |
| Net income | $99.3m | $72.8m | $240.3m | $261.1m | $327.2m |
| Operating cash flow | $167.2m | $192.8m | $292.2m | $287.5m | $544.4m |
| Capex | $29.3m | $29.8m | $37.6m | $99.3m | $68.8m |
| Long-term debt | $25.0m | $25.0m | $25.0m | $25.1m | $25.0m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +23.0% a year from fiscal 2016 to 2020 ($1.16bn to $2.66bn).
- Free cash flow was $475.6m against net income of $327.2m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-06-30-XLK | 2021-06-30 | NO TRADE | G3 track record not validated | SUPPORTIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
