---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1326160
ticker: DUK
sic: "4931"
research_profile: UTILITY
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb68/sec/CIK0001326160.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001326160.json
---

# Duke Energy CORP (DUK)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001326160.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: Duke Energy CORP; CIK 1326160; SIC 4931 (Electric & Other Services Combined); fiscal year ends 12-31
- ticker used here: DUK; tickers on file now: DUK, DUKB, DUK-PA, DUKU
- names on file over time: Duke Energy Holding Corp. (2005-07-01 to 2006-04-03); Deer Holding Corp. (2005-05-09 to 2005-06-22). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **UTILITY** (SIC 4931 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $31.74bn | revenue | `RevenueFromContractWithCustomerIncludingAssessedTax` 0001326160-26-000014 |
| Net income | $4.97bn | net_income | `NetIncomeLoss` 0001326160-26-000014 |
| Operating cash flow | $12.33bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001326160-26-000014 |
| Capital expenditure | $14.02bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001326160-26-000014 |
| Total assets | $195.74bn | assets | `Assets` 0001326160-26-000014 |
| Equity | $51.84bn | equity | `StockholdersEquity` 0001326160-26-000014 |
| Cash | $245.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001326160-26-000014 |
| Free cash flow | -$1.69bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001326160-26-000014; `PaymentsToAcquirePropertyPlantAndEquipment` 0001326160-26-000014 |
| Total debt | $89.84bn | DebtAndCapitalLeaseObligations | `DebtAndCapitalLeaseObligations` 0001326160-26-000014 |
| Net margin | 15.7% | net income / revenue | `NetIncomeLoss` 0001326160-26-000014; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001326160-26-000014 |
| Operating margin | 27.2% | operating income / revenue | `OperatingIncomeLoss` 0001326160-26-000014; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001326160-26-000014 |
| Revenue growth | 5.6% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerIncludingAssessedTax` 0001326160-26-000014; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001326160-26-000014 |
| EBITDA | $16.33bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001326160-26-000014; `DepreciationDepletionAndAmortization` 0001326160-26-000014 |
| Debt / EBITDA | 5.50x | total debt / EBITDA | `DebtAndCapitalLeaseObligations` 0001326160-26-000014; `OperatingIncomeLoss` 0001326160-26-000014 |
| Interest coverage | 2.37x | operating income / interest expense | `OperatingIncomeLoss` 0001326160-26-000014; `InterestExpense` 0001326160-26-000014 |
| Operating cash flow / debt | 13.7% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001326160-26-000014; `DebtAndCapitalLeaseObligations` 0001326160-26-000014 |
| Long-term debt / equity | 1.73x | total debt / equity | `DebtAndCapitalLeaseObligations` 0001326160-26-000014; `StockholdersEquity` 0001326160-26-000014 |
| Capex / depreciation | 1.82x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001326160-26-000014; `DepreciationDepletionAndAmortization` 0001326160-26-000014 |
| Capex / operating cash flow | 113.7% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001326160-26-000014; `NetCashProvidedByUsedInOperatingActivities` 0001326160-26-000014 |
| Capex / revenue | 44.2% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001326160-26-000014; `RevenueFromContractWithCustomerIncludingAssessedTax` 0001326160-26-000014 |
| Shares outstanding (cover page) | 777.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001326160-26-000014 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Dividend payout: UNAVAILABLE: no dividends or net income
- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $24.49bn | $28.68bn | $28.67bn | $30.05bn | $31.74bn |
| Net income | $3.91bn | $2.55bn | $2.84bn | $4.52bn | $4.97bn |
| Operating cash flow | $8.29bn | $5.93bn | $9.88bn | $12.33bn | $12.33bn |
| Capex | $9.71bn | $11.37bn | $12.60bn | $12.28bn | $14.02bn |
| Long-term debt | $60.45bn | $65.87bn | $72.45bn | $76.34bn | $80.11bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +6.7% a year from fiscal 2021 to 2025 ($24.49bn to $31.74bn).
- Free cash flow was -$1.69bn against net income of $4.97bn: cash earnings fell short of accounting earnings.
- Debt / EBITDA of 5.50x is at the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 2.37x is below the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- **PRIORITY_PICKS_SMALLER**: year ending 2023-12-31: the map picks RevenueFromContractWithCustomerIncludingAssessedTax 28,674,000,000; RegulatedAndUnregulatedOperatingRevenue 29,060,000,000 (+1.3%); likely cause: the picked contract revenue leaves out revenue outside ASC 606 (alternative revenue programs, leases, derivatives): total operating revenue is larger
- **PRIORITY_PICKS_SMALLER**: year ending 2024-12-31: the map picks RevenueFromContractWithCustomerIncludingAssessedTax 30,050,000,000; RegulatedAndUnregulatedOperatingRevenue 30,357,000,000 (+1.0%); likely cause: the picked contract revenue leaves out revenue outside ASC 606 (alternative revenue programs, leases, derivatives): total operating revenue is larger
- **PRIORITY_PICKS_SMALLER**: year ending 2025-12-31: the map picks RevenueFromContractWithCustomerIncludingAssessedTax 31,741,000,000; RegulatedAndUnregulatedOperatingRevenue 32,237,000,000 (+1.6%); likely cause: the picked contract revenue leaves out revenue outside ASC 606 (alternative revenue programs, leases, derivatives): total operating revenue is larger
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[Financial data defect registry]]
