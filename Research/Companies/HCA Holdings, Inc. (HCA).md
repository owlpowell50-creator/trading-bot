---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 860730
ticker: HCA
sic: "8062"
research_profile: HEALTH_CARE
as_of: 2017-03-31
fiscal_year: 2016-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb64/cases/FB64-A-2017-03-31-XLV/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000860730.json
---

# HCA Holdings, Inc. (HCA)

> [!info] Built only from SEC filings filed on or before 2017-03-31 (source: `data/fb64/cases/FB64-A-2017-03-31-XLV/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: HCA Holdings, Inc.; CIK 860730; SIC 8062
- ticker used here: HCA
- research profile: **HEALTH_CARE** (SIC 8062 -> HEALTH_CARE)

## Fiscal year ending 2016-12-31 (10-K filed 2017-02-22)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $41.49bn | revenue | `HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts` 0001193125-17-052253 |
| Net income | $2.89bn | net_income | `NetIncomeLoss` 0001193125-17-052253 |
| Operating cash flow | $5.65bn | ocf | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001193125-17-052253 |
| Capital expenditure | $2.76bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-052253 |
| Total assets | $33.76bn | assets | `Assets` 0001193125-17-052253 |
| Equity | -$7.30bn | equity | `StockholdersEquity` 0001193125-17-052253 |
| Cash | $646.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001193125-17-052253 |
| Free cash flow | $2.89bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001193125-17-052253; `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-052253 |
| Total debt | $31.38bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0001193125-17-052253; `LongTermDebtCurrent` 0001193125-17-052253 |
| Net margin | 7.0% | net income / revenue | `NetIncomeLoss` 0001193125-17-052253; `HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts` 0001193125-17-052253 |
| Revenue growth | 4.6% | revenue / prior-year revenue - 1 | `HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts` 0001193125-17-052253; `HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts` 0001193125-17-052253 |
| EBITDA | $8.48bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpense` 0001193125-17-052253; `DepreciationDepletionAndAmortization` 0001193125-17-052253 |
| Debt / EBITDA | 3.70x | total debt / EBITDA | `LongTermDebtNoncurrent` 0001193125-17-052253; `LongTermDebtCurrent` 0001193125-17-052253 |
| Interest coverage | 3.82x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpense` 0001193125-17-052253; `InterestExpense` 0001193125-17-052253 |
| Operating cash flow / debt | 18.0% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001193125-17-052253; `LongTermDebtNoncurrent` 0001193125-17-052253 |
| Capex / depreciation | 1.40x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-052253; `DepreciationDepletionAndAmortization` 0001193125-17-052253 |
| Capex / operating cash flow | 48.8% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-052253; `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001193125-17-052253 |
| Capex / revenue | 6.7% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001193125-17-052253; `HealthCareOrganizationPatientServiceRevenueLessProvisionForBadDebts` 0001193125-17-052253 |
| Shares outstanding (cover page) | 370.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001193125-17-052253 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- Long-term debt / equity: SUPPRESSED: negative equity (buybacks or losses): the ratio is meaningless
- R&D expense: UNAVAILABLE: none of ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'] filed for 2016-12-31
- R&D / revenue: UNAVAILABLE: missing rnd (concepts ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'])

## Five fiscal years

| Item | 2012 | 2013 | 2014 | 2015 | 2016 |
|---|---|---|---|---|---|
| Revenue | $33.01bn | $34.18bn | $36.92bn | $39.68bn | $41.49bn |
| Net income | $1.60bn | $1.56bn | $1.88bn | $2.13bn | $2.89bn |
| Operating cash flow | $4.17bn | $3.68bn | $4.45bn | $4.73bn | $5.65bn |
| Capex | $1.86bn | $1.94bn | $2.18bn | $2.38bn | $2.76bn |
| Long-term debt | $27.50bn | $27.59bn | $29.09bn | $30.25bn | $31.16bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +5.9% a year from fiscal 2012 to 2016 ($33.01bn to $41.49bn).
- Free cash flow was $2.89bn against net income of $2.89bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- **STALE_REVENUE**: newest revenue on the map ends 2014-12-31; net income is filed through 2016-12-31, and the newer year's revenue sits under a concept the map lacks (candidate: `us-gaap:HealthCareOrganizationPatientServiceRevenue`)
- **MISSING_REVENUE_CONCEPT**: revenue-like concept the map does not hold (candidate: `us-gaap:HealthCareOrganizationPatientServiceRevenue`)
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-A-2017-03-31-XLV | 2017-03-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] ·  · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
