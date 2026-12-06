---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 753308
ticker: NEE
sic: "4911"
research_profile: UTILITY
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/utilities
  - type/company
sources:
  - data/fb68/sec/CIK0000753308.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000753308.json
---

# NextEra Energy Inc (NEE)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000753308.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: NEXTERA ENERGY INC; CIK 753308; SIC 4911 (Electric Services); fiscal year ends 12-31
- ticker used here: NEE; tickers on file now: NEE, NEE-PN, NEE-PS, NEE-PT, NEE-PU, NEE-PV, NEE-PW
- names on file over time: FPL GROUP INC (1994-02-28 to 2010-05-21). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **UTILITY** (SIC 4911 -> UTILITY)
- methods: [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]]
- not computed on purpose: leverage_vs_all_companies (compare a regulated utility's leverage with utilities and with its cash flow and interest cover, not with industrial companies)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-13)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $25.80bn | revenue | `RevenueFromContractWithCustomerIncludingAssessedTax` 0000753308-26-000015 |
| Net income | $6.83bn | net_income | `NetIncomeLoss` 0000753308-26-000015 |
| Operating cash flow | $12.48bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000753308-26-000015 |
| Total assets | $212.72bn | assets | `Assets` 0000753308-26-000015 |
| Equity | $54.61bn | equity | `StockholdersEquity` 0000753308-26-000015 |
| Cash | $2.81bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000753308-26-000015 |
| Free cash flow | $12.48bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000753308-26-000015 |
| Total debt | $93.06bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000753308-26-000015; `LongTermDebtCurrent` 0000753308-26-000015 |
| Net margin | 26.5% | net income / revenue | `NetIncomeLoss` 0000753308-26-000015; `RevenueFromContractWithCustomerIncludingAssessedTax` 0000753308-26-000015 |
| Operating margin | 32.1% | operating income / revenue | `OperatingIncomeLoss` 0000753308-26-000015; `RevenueFromContractWithCustomerIncludingAssessedTax` 0000753308-26-000015 |
| Revenue growth | 9.8% | revenue / prior-year revenue - 1 | `RevenueFromContractWithCustomerIncludingAssessedTax` 0000753308-26-000015; `RevenueFromContractWithCustomerIncludingAssessedTax` 0000753308-26-000015 |
| EBITDA | $14.86bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000753308-26-000015; `DepreciationAndAmortization` 0000753308-26-000015 |
| Debt / EBITDA | 6.26x | total debt / EBITDA | `LongTermDebtNoncurrent` 0000753308-26-000015; `LongTermDebtCurrent` 0000753308-26-000015 |
| Interest coverage | 2.37x | operating income / interest expense | `OperatingIncomeLoss` 0000753308-26-000015; `InterestPaidNet` 0000753308-26-000015 |
| Operating cash flow / debt | 13.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000753308-26-000015; `LongTermDebtNoncurrent` 0000753308-26-000015 |
| Long-term debt / equity | 1.70x | total debt / equity | `LongTermDebtNoncurrent` 0000753308-26-000015; `LongTermDebtCurrent` 0000753308-26-000015 |
| Dividend payout | 68.5% | dividends paid / net income | `PaymentsOfDividends` 0000753308-26-000015; `NetIncomeLoss` 0000753308-26-000015 |
| Shares outstanding (cover page) | 2,083.5m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000753308-26-000015 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31
- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Capex / depreciation: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / operating cash flow: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / revenue: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Rate base: NOT IN XBRL: a utility's rate base is set by its regulators and disclosed in text, not as a us-gaap fact
- Allowed ROE: NOT IN XBRL: the allowed return on equity is in rate orders, not in XBRL

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $18.80bn | $23.00bn | $24.80bn | $23.50bn | $25.80bn |
| Net income | $3.57bn | $4.15bn | $7.31bn | $6.95bn | $6.83bn |
| Operating cash flow | $7.55bn | $8.26bn | $11.30bn | $13.26bn | $12.48bn |
| Capex | n/a | n/a | n/a | n/a | n/a |
| Long-term debt | $50.96bn | $55.26bn | $61.41bn | $72.39bn | $89.56bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +8.2% a year from fiscal 2021 to 2025 ($18.80bn to $25.80bn).
- Free cash flow was $12.48bn against net income of $6.83bn: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 6.26x is above the median of the 5 utility companies in this set (5.50x).
- Interest coverage of 2.37x is below the median of the 5 utility companies in this set (2.45x).

## Data coverage and known limits

- **PRIORITY_PICKS_SMALLER**: year ending 2018-12-31: the map picks RevenueFromContractWithCustomerIncludingAssessedTax 15,400,000,000; RegulatedAndUnregulatedOperatingRevenue 16,727,000,000 (+8.6%); likely cause: the picked contract revenue leaves out revenue outside ASC 606 (alternative revenue programs, leases, derivatives): total operating revenue is larger
- **PRIORITY_PICKS_SMALLER**: year ending 2023-12-31: the map picks RevenueFromContractWithCustomerIncludingAssessedTax 24,800,000,000; RegulatedAndUnregulatedOperatingRevenue 28,114,000,000 (+13.4%); likely cause: the picked contract revenue leaves out revenue outside ASC 606 (alternative revenue programs, leases, derivatives): total operating revenue is larger
- **PRIORITY_PICKS_SMALLER**: year ending 2024-12-31: the map picks RevenueFromContractWithCustomerIncludingAssessedTax 23,500,000,000; RegulatedAndUnregulatedOperatingRevenue 24,753,000,000 (+5.3%); likely cause: the picked contract revenue leaves out revenue outside ASC 606 (alternative revenue programs, leases, derivatives): total operating revenue is larger
- **PRIORITY_PICKS_SMALLER**: year ending 2025-12-31: the map picks RevenueFromContractWithCustomerIncludingAssessedTax 25,800,000,000; RegulatedAndUnregulatedOperatingRevenue 27,412,000,000 (+6.2%); likely cause: the picked contract revenue leaves out revenue outside ASC 606 (alternative revenue programs, leases, derivatives): total operating revenue is larger
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-12-31-XLU | 2019-12-31 | NO TRADE | G3 track record not validated | NEGATIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Utilities sector research]] · [[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
