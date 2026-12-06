---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1163165
ticker: COP
sic: "2911"
research_profile: ENERGY_PRODUCER
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb68/sec/CIK0001163165.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001163165.json
---

# Conocophillips (COP)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0001163165.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: CONOCOPHILLIPS; CIK 1163165; SIC 2911 (Petroleum Refining); fiscal year ends 12-31
- ticker used here: COP; tickers on file now: COP
- names on file over time: CORVETTEPORSCHE CORP (2001-12-07 to 2001-12-07). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **ENERGY_PRODUCER** (SIC 2911 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-17)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $58.94bn | revenue | `Revenues` 0001163165-26-000009 |
| Net income | $7.99bn | net_income | `NetIncomeLoss` 0001163165-26-000009 |
| Operating cash flow | $19.80bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001163165-26-000009 |
| Total assets | $121.94bn | assets | `Assets` 0001163165-26-000009 |
| Equity | $64.49bn | equity | `StockholdersEquity` 0001163165-26-000009 |
| Cash | $6.50bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0001163165-26-000009 |
| Free cash flow | $19.80bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001163165-26-000009 |
| Total debt | $23.44bn | long-term debt (non-current) + current debt | `LongTermDebtAndCapitalLeaseObligations` 0001163165-26-000009; `DebtCurrent` 0001163165-26-000009 |
| Net margin | 13.6% | net income / revenue | `NetIncomeLoss` 0001163165-26-000009; `Revenues` 0001163165-26-000009 |
| Gross margin | 62.1% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0001163165-26-000009; `CostOfGoodsAndServicesSold` 0001163165-26-000009 |
| Revenue growth | 7.7% | revenue / prior-year revenue - 1 | `Revenues` 0001163165-26-000009; `Revenues` 0001163165-26-000009 |
| EBITDA | $25.33bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpenseDebt` 0001163165-26-000009; `DepreciationDepletionAndAmortization` 0001163165-26-000009 |
| Debt / EBITDA | 0.93x | total debt / EBITDA | `LongTermDebtAndCapitalLeaseObligations` 0001163165-26-000009; `DebtCurrent` 0001163165-26-000009 |
| Interest coverage | 11.76x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpenseDebt` 0001163165-26-000009; `InterestExpenseDebt` 0001163165-26-000009 |
| Operating cash flow / debt | 84.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001163165-26-000009; `LongTermDebtAndCapitalLeaseObligations` 0001163165-26-000009 |
| Long-term debt / equity | 0.36x | total debt / equity | `LongTermDebtAndCapitalLeaseObligations` 0001163165-26-000009; `DebtCurrent` 0001163165-26-000009 |
| Dividend payout | 50.0% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0001163165-26-000009; `NetIncomeLoss` 0001163165-26-000009 |
| Shares outstanding (cover page) | 1,222.3m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001163165-26-000009 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31
- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])
- Capex / depreciation: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / operating cash flow: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / revenue: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Revenue | $45.83bn | $78.49bn | $56.14bn | $54.74bn | $58.94bn |
| Net income | $8.08bn | $18.68bn | $10.96bn | $9.24bn | $7.99bn |
| Operating cash flow | $17.00bn | $28.31bn | $19.96bn | $20.12bn | $19.80bn |
| Capex | $5.32bn | $10.16bn | n/a | n/a | n/a |
| Long-term debt | $18.73bn | $16.23bn | $17.86bn | $23.29bn | $22.42bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +6.5% a year from fiscal 2021 to 2025 ($45.83bn to $58.94bn).
- Free cash flow was $19.80bn against net income of $7.99bn: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 0.93x is at the median of the 3 energy producer companies in this set (0.93x).
- Interest coverage of 11.76x is below the median of the 3 energy producer companies in this set (17.22x).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[Financial data defect registry]]
