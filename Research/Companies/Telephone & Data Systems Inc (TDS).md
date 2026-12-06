---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1051512
ticker: TDS
sic: "4813"
research_profile: COMMUNICATION
as_of: 2018-12-31
fiscal_year: 2017-12-31
tags:
  - sector/communication-services
  - type/company
sources:
  - data/fb64/cases/FB64-B-2018-12-31-XLC/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001051512.json
---

# Telephone & Data Systems Inc (TDS)

> [!info] Built only from SEC filings filed on or before 2018-12-31 (source: `data/fb64/cases/FB64-B-2018-12-31-XLC/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: TELEPHONE & DATA SYSTEMS INC /DE/; CIK 1051512; SIC 4813
- ticker used here: TDS
- research profile: **COMMUNICATION** (SIC 4813 -> COMMUNICATION)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2017-12-31 (10-K filed 2018-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $5.04bn | revenue | `Revenues` 0001051512-18-000009 |
| Net income | $153.0m | net_income | `NetIncomeLoss` 0001051512-18-000009 |
| Operating cash flow | $776.0m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001051512-18-000009 |
| Capital expenditure | $685.0m | capex | `PaymentsToAcquireProductiveAssets` 0001051512-18-000009 |
| Total assets | $9.29bn | assets | `Assets` 0001051512-18-000009 |
| Equity | $4.27bn | equity | `StockholdersEquity` 0001051512-18-000009 |
| Cash | $619.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001051512-18-000009 |
| Free cash flow | $91.0m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001051512-18-000009; `PaymentsToAcquireProductiveAssets` 0001051512-18-000009 |
| Total debt | $2.46bn | DebtAndCapitalLeaseObligations | `DebtAndCapitalLeaseObligations` 0001051512-18-000009 |
| Net margin | 3.0% | net income / revenue | `NetIncomeLoss` 0001051512-18-000009; `Revenues` 0001051512-18-000009 |
| Gross margin | 76.3% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0001051512-18-000009; `CostOfGoodsSold` 0001051512-18-000009 |
| Operating margin | -2.1% | operating income / revenue | `OperatingIncomeLoss` 0001051512-18-000009; `Revenues` 0001051512-18-000009 |
| Revenue growth | -2.2% | revenue / prior-year revenue - 1 | `Revenues` 0001051512-18-000009; `Revenues` 0001051512-18-000009 |
| EBITDA | $712.0m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001051512-18-000009; `DepreciationDepletionAndAmortization` 0001051512-18-000009 |
| Debt / EBITDA | 3.45x | total debt / EBITDA | `DebtAndCapitalLeaseObligations` 0001051512-18-000009; `OperatingIncomeLoss` 0001051512-18-000009 |
| Operating cash flow / debt | 31.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001051512-18-000009; `DebtAndCapitalLeaseObligations` 0001051512-18-000009 |
| Long-term debt / equity | 0.58x | total debt / equity | `DebtAndCapitalLeaseObligations` 0001051512-18-000009; `StockholdersEquity` 0001051512-18-000009 |
| Capex / depreciation | 0.84x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquireProductiveAssets` 0001051512-18-000009; `DepreciationDepletionAndAmortization` 0001051512-18-000009 |
| Capex / operating cash flow | 88.3% | capex / operating cash flow | `PaymentsToAcquireProductiveAssets` 0001051512-18-000009; `NetCashProvidedByUsedInOperatingActivities` 0001051512-18-000009 |
| Capex / revenue | 13.6% | capex / revenue | `PaymentsToAcquireProductiveAssets` 0001051512-18-000009; `Revenues` 0001051512-18-000009 |
| Shares outstanding (cover page) | 49.8m shares | sum of the cover-page counts per class | `EntityCommonStockSharesOutstanding` 0001051512-10-000030 |

Not reported as a number, with the reason:

- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Dividend payout: UNAVAILABLE: no dividends or net income

## Five fiscal years

| Item | 2013 | 2014 | 2015 | 2016 | 2017 |
|---|---|---|---|---|---|
| Revenue | $4.90bn | $5.01bn | $5.21bn | $5.16bn | $5.04bn |
| Net income | $141.9m | -$136.0m | $219.0m | $43.0m | $153.0m |
| Operating cash flow | $494.6m | $395.0m | $790.0m | $782.0m | $776.0m |
| Capex | $883.8m | $799.0m | $801.0m | $636.0m | $685.0m |
| Long-term debt | $1.72bn | $1.94bn | $2.44bn | $2.43bn | $2.44bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +0.7% a year from fiscal 2013 to 2017 ($4.90bn to $5.04bn).
- Free cash flow was $91.0m against net income of $153.0m: cash earnings fell short of accounting earnings.

## Data coverage and known limits

- **SHARE_CLASSES**: UNRESOLVED: 2 classes and no trading symbol per class on this cover page: the class of TDS cannot be identified
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2018-12-31-XLC | 2018-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Communication Services sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
