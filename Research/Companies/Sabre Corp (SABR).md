---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1597033
ticker: SABR
sic: "7370"
research_profile: SOFTWARE_INTERNET
as_of: 2019-12-31
fiscal_year: 2018-12-31
tags:
  - sector/information-technology
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-12-31-XLK/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001597033.json
---

# Sabre Corp (SABR)

> [!info] Built only from SEC filings filed on or before 2019-12-31 (source: `data/fb64/cases/FB64-B-2019-12-31-XLK/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Sabre Corp; CIK 1597033; SIC 7370
- ticker used here: SABR
- research profile: **SOFTWARE_INTERNET** (SIC 7370 -> SOFTWARE_INTERNET)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-15)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $3.87bn | revenue | `Revenues` 0001597033-19-000018 |
| Net income | $337.5m | net_income | `NetIncomeLoss` 0001597033-19-000018 |
| Operating cash flow | $724.8m | ocf | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001597033-19-000018 |
| Capital expenditure | $283.9m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001597033-19-000018 |
| Total assets | $5.81bn | assets | `Assets` 0001597033-19-000018 |
| Equity | $974.3m | equity | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0001597033-19-000018 |
| Cash | $509.3m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001597033-19-000018 |
| Free cash flow | $440.9m | ocf - capex | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001597033-19-000018; `PaymentsToAcquirePropertyPlantAndEquipment` 0001597033-19-000018 |
| Total debt | $3.43bn | DebtLongtermAndShorttermCombinedAmount | `DebtLongtermAndShorttermCombinedAmount` 0001597033-19-000018 |
| Net margin | 8.7% | net income / revenue | `NetIncomeLoss` 0001597033-19-000018; `Revenues` 0001597033-19-000018 |
| Gross margin | 27.8% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0001597033-19-000018; `CostOfRevenue` 0001597033-19-000018 |
| Operating margin | 14.5% | operating income / revenue | `OperatingIncomeLoss` 0001597033-19-000018; `Revenues` 0001597033-19-000018 |
| Revenue growth | 7.5% | revenue / prior-year revenue - 1 | `Revenues` 0001597033-19-000018; `Revenues` 0001597033-19-000018 |
| EBITDA | $865.6m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001597033-19-000018; `DepreciationDepletionAndAmortization` 0001597033-19-000018 |
| Debt / EBITDA | 3.96x | total debt / EBITDA | `DebtLongtermAndShorttermCombinedAmount` 0001597033-19-000018; `OperatingIncomeLoss` 0001597033-19-000018 |
| Interest coverage | 3.58x | operating income / interest expense | `OperatingIncomeLoss` 0001597033-19-000018; `InterestExpense` 0001597033-19-000018 |
| Operating cash flow / debt | 21.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivitiesContinuingOperations` 0001597033-19-000018; `DebtLongtermAndShorttermCombinedAmount` 0001597033-19-000018 |
| Long-term debt / equity | 3.52x | total debt / equity | `DebtLongtermAndShorttermCombinedAmount` 0001597033-19-000018; `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0001597033-19-000018 |
| Shares outstanding (cover page) | 275.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001597033-19-000018 |

Not reported as a number, with the reason:

- R&D expense: UNAVAILABLE: none of ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'] filed for 2018-12-31
- R&D / revenue: UNAVAILABLE: missing rnd (concepts ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'])

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $2.63bn | $2.96bn | $3.37bn | $3.60bn | $3.87bn |
| Net income | $69.2m | $545.5m | $242.6m | $242.5m | $337.5m |
| Operating cash flow | $387.7m | $529.2m | $699.4m | $678.0m | $724.8m |
| Capex | $227.2m | $286.7m | $327.6m | $316.4m | $283.9m |
| Long-term debt | $3.04bn | $3.17bn | $3.28bn | $3.40bn | $3.34bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +10.1% a year from fiscal 2014 to 2018 ($2.63bn to $3.87bn).
- Free cash flow was $440.9m against net income of $337.5m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-12-31-XLK | 2019-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Information Technology sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
