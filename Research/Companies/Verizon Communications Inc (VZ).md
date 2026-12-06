---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 732712
ticker: VZ
sic: "4813"
research_profile: COMMUNICATION
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/communication-services
  - type/company
sources:
  - data/fb68/sec/CIK0000732712.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000732712.json
---

# Verizon Communications Inc (VZ)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000732712.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: VERIZON COMMUNICATIONS INC; CIK 732712; SIC 4813 (Telephone Communications (No Radiotelephone)); fiscal year ends 12-31
- ticker used here: VZ; tickers on file now: VZ
- names on file over time: BELL ATLANTIC CORP (1994-06-30 to 2000-09-13). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **COMMUNICATION** (SIC 4813 -> COMMUNICATION)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-17)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $138.19bn | revenue | `Revenues` 0000732712-26-000007 |
| Net income | $17.17bn | net_income | `NetIncomeLoss` 0000732712-26-000007 |
| Operating cash flow | $37.14bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000732712-26-000007 |
| Total assets | $404.26bn | assets | `Assets` 0000732712-26-000007 |
| Equity | $105.74bn | equity | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0000732712-26-000007 |
| Cash | $19.05bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000732712-26-000007 |
| Free cash flow | $37.14bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000732712-26-000007 |
| Total debt | $158.15bn | DebtLongtermAndShorttermCombinedAmount | `DebtLongtermAndShorttermCombinedAmount` 0000732712-26-000007 |
| Net margin | 12.4% | net income / revenue | `NetIncomeLoss` 0000732712-26-000007; `Revenues` 0000732712-26-000007 |
| Operating margin | 21.2% | operating income / revenue | `OperatingIncomeLoss` 0000732712-26-000007; `Revenues` 0000732712-26-000007 |
| Revenue growth | 2.5% | revenue / prior-year revenue - 1 | `Revenues` 0000732712-26-000007; `Revenues` 0000732712-26-000007 |
| EBITDA | $47.61bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000732712-26-000007; `DepreciationAndAmortization` 0000732712-26-000007 |
| Debt / EBITDA | 3.32x | total debt / EBITDA | `DebtLongtermAndShorttermCombinedAmount` 0000732712-26-000007; `OperatingIncomeLoss` 0000732712-26-000007 |
| Interest coverage | 4.37x | operating income / interest expense | `OperatingIncomeLoss` 0000732712-26-000007; `InterestExpenseNonoperating` 0000732712-26-000007 |
| Operating cash flow / debt | 23.5% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000732712-26-000007; `DebtLongtermAndShorttermCombinedAmount` 0000732712-26-000007 |
| Long-term debt / equity | 1.50x | total debt / equity | `DebtLongtermAndShorttermCombinedAmount` 0000732712-26-000007; `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` 0000732712-26-000007 |
| Dividend payout | 66.9% | dividends paid / net income | `PaymentsOfDividends` 0000732712-26-000007; `NetIncomeLoss` 0000732712-26-000007 |
| Shares outstanding (cover page) | 4,217.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000732712-26-000007 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31
- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Capex / depreciation: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / operating cash flow: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / revenue: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $133.61bn | $136.84bn | $133.97bn | $134.79bn | $138.19bn |
| Net income | $22.07bn | $21.26bn | $11.61bn | $17.51bn | $17.17bn |
| Operating cash flow | $39.54bn | $37.14bn | $37.48bn | $36.91bn | $37.14bn |
| Capex | n/a | n/a | n/a | n/a | n/a |
| Long-term debt | $143.43bn | $140.68bn | $137.70bn | $121.38bn | $139.53bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +0.8% a year from fiscal 2021 to 2025 ($133.61bn to $138.19bn).
- Free cash flow was $37.14bn against net income of $17.17bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Communication Services sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[Financial data defect registry]]
