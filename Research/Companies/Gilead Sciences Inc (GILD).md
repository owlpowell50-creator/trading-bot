---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 882095
ticker: GILD
sic: "2836"
research_profile: BIOPHARMA
as_of: 2020-06-30
fiscal_year: 2019-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb64/cases/FB64-B-2020-06-30-XLV/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000882095.json
---

# Gilead Sciences Inc (GILD)

> [!info] Built only from SEC filings filed on or before 2020-06-30 (source: `data/fb64/cases/FB64-B-2020-06-30-XLV/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: GILEAD SCIENCES INC; CIK 882095; SIC 2836
- ticker used here: GILD
- research profile: **BIOPHARMA** (SIC 2836 -> BIOPHARMA)
- methods: [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]]

## Fiscal year ending 2019-12-31 (10-K filed 2020-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $22.45bn | revenue | `Revenues` 0000882095-20-000006 |
| Net income | $5.39bn | net_income | `NetIncomeLoss` 0000882095-20-000006 |
| Operating cash flow | $9.14bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000882095-20-000006 |
| Capital expenditure | $825.0m | capex | `PaymentsToAcquireProductiveAssets` 0000882095-20-000006 |
| Total assets | $61.63bn | assets | `Assets` 0000882095-20-000006 |
| Equity | $22.52bn | equity | `StockholdersEquity` 0000882095-20-000006 |
| Cash | $11.63bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000882095-20-000006 |
| Free cash flow | $8.32bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000882095-20-000006; `PaymentsToAcquireProductiveAssets` 0000882095-20-000006 |
| Total debt | $24.59bn | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000882095-20-000006; `LongTermDebtCurrent` 0000882095-20-000006 |
| Net margin | 24.0% | net income / revenue | `NetIncomeLoss` 0000882095-20-000006; `Revenues` 0000882095-20-000006 |
| Gross margin | 79.2% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0000882095-20-000006; `CostOfGoodsAndServicesSold` 0000882095-20-000006 |
| Operating margin | 19.1% | operating income / revenue | `OperatingIncomeLoss` 0000882095-20-000006; `Revenues` 0000882095-20-000006 |
| Revenue growth | 1.5% | revenue / prior-year revenue - 1 | `Revenues` 0000882095-20-000006; `Revenues` 0000882095-20-000006 |
| EBITDA | $4.54bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000882095-20-000006; `Depreciation` 0000882095-20-000006 |
| Debt / EBITDA | 5.41x | total debt / EBITDA | `LongTermDebtNoncurrent` 0000882095-20-000006; `LongTermDebtCurrent` 0000882095-20-000006 |
| Interest coverage | 4.31x | operating income / interest expense | `OperatingIncomeLoss` 0000882095-20-000006; `InterestExpense` 0000882095-20-000006 |
| Operating cash flow / debt | 37.2% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000882095-20-000006; `LongTermDebtNoncurrent` 0000882095-20-000006 |
| Long-term debt / equity | 1.09x | total debt / equity | `LongTermDebtNoncurrent` 0000882095-20-000006; `LongTermDebtCurrent` 0000882095-20-000006 |
| Dividend payout | 59.8% | dividends paid / net income | `PaymentsOfDividends` 0000882095-20-000006; `NetIncomeLoss` 0000882095-20-000006 |
| R&D expense | $9.11bn | rnd | `ResearchAndDevelopmentExpense` 0000882095-20-000006 |
| R&D / revenue | 40.6% | R&D / revenue | `ResearchAndDevelopmentExpense` 0000882095-20-000006; `Revenues` 0000882095-20-000006 |
| Shares outstanding (cover page) | 1,263.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000882095-20-000006 |

## Five fiscal years

| Item | 2015 | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|---|
| Revenue | $32.64bn | $30.39bn | $26.11bn | $22.13bn | $22.45bn |
| Net income | $18.11bn | $13.50bn | $4.63bn | $5.46bn | $5.39bn |
| Operating cash flow | $21.25bn | $17.05bn | $11.90bn | $8.40bn | $9.14bn |
| Capex | $747.0m | $748.0m | $590.0m | $924.0m | $825.0m |
| Long-term debt | $21.07bn | $26.35bn | $30.80bn | $24.57bn | $22.09bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -8.9% a year from fiscal 2015 to 2019 ($32.64bn to $22.45bn).
- Free cash flow was $8.32bn against net income of $5.39bn: cash earnings exceeded accounting earnings.
- R&D / revenue of 40.6% is below the median of the 3 biopharma companies in this set (127.2%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2020-06-30-XLV | 2020-06-30 | NO TRADE | G3 track record not validated | NEUTRAL / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] · [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
