---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1692819
ticker: VST
sic: "4911"
research_profile: UTILITY
as_of: 2020-12-31
fiscal_year: 2019-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-12-31-XLU/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001692819.json
---

# Vistra Corp. (VST)

> [!info] Built only from SEC filings filed on or before 2020-12-31 (source: `data/fb64/cases/FB64-B-2020-12-31-XLU/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Vistra Corp.; CIK 1692819; SIC 4911
- ticker used here: VST
- research profile: **UTILITY** (SIC 4911 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-28)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $11.81bn | revenue | `Revenues` 0001692819-20-000005 |
| Net income | $928.0m | net_income | `NetIncomeLoss` 0001692819-20-000005 |
| Operating cash flow | $2.74bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001692819-20-000005 |
| Capital expenditure | $520.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001692819-20-000005 |
| Total assets | $26.62bn | assets | `Assets` 0001692819-20-000005 |
| Equity | $7.96bn | equity | `StockholdersEquity` 0001692819-20-000005 |
| Cash | $300.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001692819-20-000005 |
| Free cash flow | $2.22bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001692819-20-000005; `PaymentsToAcquirePropertyPlantAndEquipment` 0001692819-20-000005 |
| Total debt | $10.45bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0001692819-20-000005; `ShortTermBorrowings` 0001692819-20-000005 |
| Net margin | 7.9% | net income / revenue | `NetIncomeLoss` 0001692819-20-000005; `Revenues` 0001692819-20-000005 |
| Operating margin | 16.9% | operating income / revenue | `OperatingIncomeLoss` 0001692819-20-000005; `Revenues` 0001692819-20-000005 |
| Revenue growth | 29.1% | revenue / prior-year revenue - 1 | `Revenues` 0001692819-20-000005; `Revenues` 0001692819-20-000005 |
| EBITDA | $3.63bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001692819-20-000005; `DepreciationDepletionAndAmortization` 0001692819-20-000005 |
| Debt / EBITDA | 2.88x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0001692819-20-000005; `ShortTermBorrowings` 0001692819-20-000005 |
| Interest coverage | 2.50x | operating income / interest expense | `OperatingIncomeLoss` 0001692819-20-000005; `InterestExpense` 0001692819-20-000005 |
| Operating cash flow / debt | 26.2% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001692819-20-000005; `LongTermDebtAndCapitalLeaseObligations` 0001692819-20-000005 |
| Long-term debt / equity | 1.31x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0001692819-20-000005; `ShortTermBorrowings` 0001692819-20-000005 |
| Capex / depreciation | 0.32x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001692819-20-000005; `DepreciationDepletionAndAmortization` 0001692819-20-000005 |
| Capex / operating cash flow | 19.0% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001692819-20-000005; `NetCashProvidedByUsedInOperatingActivities` 0001692819-20-000005 |
| Capex / revenue | 4.4% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001692819-20-000005; `Revenues` 0001692819-20-000005 |
| Dividend payout | 26.2% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0001692819-20-000005; `NetIncomeLoss` 0001692819-20-000005 |
| Shares outstanding (cover page) | 487.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001692819-20-000005 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2017 | 2018 | 2019 |
|---|---|---|---|
| Revenue | $5.43bn | $9.14bn | $11.81bn |
| Net income | -$254.0m | -$54.0m | $928.0m |
| Operating cash flow | $1.39bn | $1.47bn | $2.74bn |
| Capex | $114.0m | $378.0m | $520.0m |
| Long-term debt | $4.38bn | $10.87bn | $10.10bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +47.5% a year from fiscal 2017 to 2019 ($5.43bn to $11.81bn).
- Free cash flow was $2.22bn against net income of $928.0m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 2.88x is below the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 2.50x is above the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- **PRIORITY_PICKS_SMALLER**: year ending 2018-12-31: the map picks Revenues 9,144,000,000; RevenueFromContractWithCustomerExcludingAssessedTax 9,797,000,000 (+7.1%); likely cause: total Revenues smaller than contract revenue: usually derivative losses or other non-contract items netted into the total (energy producers' commodity hedges, utilities' alternative revenue programs); check the income statement
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-12-31-XLU | 2020-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
