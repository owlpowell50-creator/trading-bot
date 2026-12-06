---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 92122
ticker: SO
sic: "4911"
research_profile: UTILITY
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb68/sec/CIK0000092122.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000092122.json
---

# Southern Co (SO)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000092122.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: SOUTHERN CO; CIK 92122; SIC 4911 (Electric Services); fiscal year ends 12-31
- ticker used here: SO; tickers on file now: SO, SOJC, SONN, SOJD, SOJE, SOJF, SOMN
- research profile: **UTILITY** (SIC 4911 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-19)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $29.55bn | revenue | `Revenues` 0000092122-26-000006 |
| Net income | $4.34bn | net_income | `NetIncomeLoss` 0000092122-26-000006 |
| Operating cash flow | $9.80bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000092122-26-000006 |
| Capital expenditure | $12.74bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000092122-26-000006 |
| Total assets | $155.72bn | assets | `Assets` 0000092122-26-000006 |
| Equity | $36.02bn | equity | `StockholdersEquity` 0000092122-26-000006 |
| Cash | $1.64bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000092122-26-000006 |
| Free cash flow | -$2.94bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000092122-26-000006; `PaymentsToAcquirePropertyPlantAndEquipment` 0000092122-26-000006 |
| Total debt | $66.37bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0000092122-26-000006; `ShortTermBorrowings` 0000092122-26-000006 |
| Net margin | 14.7% | net income / revenue | `NetIncomeLoss` 0000092122-26-000006; `Revenues` 0000092122-26-000006 |
| Operating margin | 24.7% | operating income / revenue | `OperatingIncomeLoss` 0000092122-26-000006; `Revenues` 0000092122-26-000006 |
| Revenue growth | 10.6% | revenue / prior-year revenue - 1 | `Revenues` 0000092122-26-000006; `Revenues` 0000092122-26-000006 |
| EBITDA | $13.31bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000092122-26-000006; `DepreciationAmortizationAndAccretionNet` 0000092122-26-000006 |
| Debt / EBITDA | 4.98x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0000092122-26-000006; `ShortTermBorrowings` 0000092122-26-000006 |
| Interest coverage | 2.71x | operating income / interest expense | `OperatingIncomeLoss` 0000092122-26-000006; `InterestPaidNet` 0000092122-26-000006 |
| Operating cash flow / debt | 14.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000092122-26-000006; `LongTermDebtAndCapitalLeaseObligations` 0000092122-26-000006 |
| Long-term debt / equity | 1.84x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0000092122-26-000006; `ShortTermBorrowings` 0000092122-26-000006 |
| Capex / depreciation | 2.11x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000092122-26-000006; `DepreciationAmortizationAndAccretionNet` 0000092122-26-000006 |
| Capex / operating cash flow | 129.9% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000092122-26-000006; `NetCashProvidedByUsedInOperatingActivities` 0000092122-26-000006 |
| Capex / revenue | 43.1% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000092122-26-000006; `Revenues` 0000092122-26-000006 |
| Dividend payout | 69.5% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000092122-26-000006; `NetIncomeLoss` 0000092122-26-000006 |
| Shares outstanding (cover page) | 1,119.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000092122-26-000006 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $23.11bn | $29.28bn | $25.25bn | $26.72bn | $29.55bn |
| Net income | $2.31bn | $3.43bn | $3.98bn | $4.40bn | $4.34bn |
| Operating cash flow | $6.17bn | $6.30bn | $7.55bn | $9.79bn | $9.80bn |
| Capex | $7.59bn | $7.92bn | $9.10bn | $8.96bn | $12.74bn |
| Long-term debt | $50.12bn | $50.66bn | $57.21bn | $58.77bn | $65.65bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +6.3% a year from fiscal 2021 to 2025 ($23.11bn to $29.55bn).
- Free cash flow was -$2.94bn against net income of $4.34bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 4.98x is below the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 2.71x is above the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- **PRIORITY_PICKS_SMALLER**: year ending 2018-12-31: the map picks Revenues 23,495,000,000; RevenueFromContractWithCustomerIncludingAssessedTax 25,241,000,000 (+7.4%); likely cause: excise or sales taxes: the larger figure includes taxes collected for governments; net revenue is usually the right base
- **PRIORITY_PICKS_SMALLER**: year ending 2019-12-31: the map picks Revenues 21,419,000,000; RevenueFromContractWithCustomerIncludingAssessedTax 22,596,000,000 (+5.5%); likely cause: excise or sales taxes: the larger figure includes taxes collected for governments; net revenue is usually the right base
- **PRIORITY_PICKS_SMALLER**: year ending 2020-12-31: the map picks Revenues 20,375,000,000; RevenueFromContractWithCustomerIncludingAssessedTax 21,097,000,000 (+3.5%); likely cause: excise or sales taxes: the larger figure includes taxes collected for governments; net revenue is usually the right base
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-12-31-XLU | 2021-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
