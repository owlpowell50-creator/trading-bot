---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 313143
ticker: HAE
sic: "3841"
research_profile: HEALTH_CARE
as_of: 2018-12-31
fiscal_year: 2018-03-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb64/cases/FB64-B-2018-12-31-XLV/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000313143.json
---

# Haemonetics Corp (HAE)

> [!info] Built only from SEC filings filed on or before 2018-12-31 (source: `data/fb64/cases/FB64-B-2018-12-31-XLV/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: HAEMONETICS CORP; CIK 313143; SIC 3841
- ticker used here: HAE
- research profile: **HEALTH_CARE** (SIC 3841 -> HEALTH_CARE)

## Fiscal year ending 2018-03-31 (10-K filed 2018-05-23)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $903.9m | revenue | `SalesRevenueGoodsNet` 0000313143-18-000020 |
| Net income | $45.6m | net_income | `NetIncomeLoss` 0000313143-18-000020 |
| Operating cash flow | $220.3m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000313143-18-000020 |
| Capital expenditure | $74.8m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000313143-18-000020 |
| Total assets | $1.24bn | assets | `Assets` 0000313143-18-000020 |
| Equity | $752.4m | equity | `StockholdersEquity` 0000313143-18-000020 |
| Cash | $180.2m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000313143-18-000020 |
| Free cash flow | $145.6m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000313143-18-000020; `PaymentsToAcquirePropertyPlantAndEquipment` 0000313143-18-000020 |
| Total debt | $253.7m | long-term debt (non-current) + current debt | `LongTermDebtNoncurrent` 0000313143-18-000020; `LongTermDebtCurrent` 0000313143-18-000020 |
| Net margin | 5.0% | net income / revenue | `NetIncomeLoss` 0000313143-18-000020; `SalesRevenueGoodsNet` 0000313143-18-000020 |
| Gross margin | 45.6% | gross profit / revenue | `GrossProfit` 0000313143-18-000020; `SalesRevenueGoodsNet` 0000313143-18-000020 |
| Operating margin | 6.2% | operating income / revenue | `OperatingIncomeLoss` 0000313143-18-000020; `SalesRevenueGoodsNet` 0000313143-18-000020 |
| Revenue growth | 2.0% | revenue / prior-year revenue - 1 | `SalesRevenueGoodsNet` 0000313143-18-000020; `SalesRevenueGoodsNet` 0000313143-18-000020 |
| EBITDA | $145.4m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000313143-18-000020; `DepreciationAndAmortization` 0000313143-18-000020 |
| Debt / EBITDA | 1.74x | total debt / EBITDA | `LongTermDebtNoncurrent` 0000313143-18-000020; `LongTermDebtCurrent` 0000313143-18-000020 |
| Interest coverage | 7.33x | operating income / interest expense | `OperatingIncomeLoss` 0000313143-18-000020; `InterestPaidNet` 0000313143-18-000020 |
| Operating cash flow / debt | 86.9% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000313143-18-000020; `LongTermDebtNoncurrent` 0000313143-18-000020 |
| Long-term debt / equity | 0.34x | total debt / equity | `LongTermDebtNoncurrent` 0000313143-18-000020; `LongTermDebtCurrent` 0000313143-18-000020 |
| Capex / depreciation | 0.84x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0000313143-18-000020; `DepreciationAndAmortization` 0000313143-18-000020 |
| Capex / operating cash flow | 33.9% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0000313143-18-000020; `NetCashProvidedByUsedInOperatingActivities` 0000313143-18-000020 |
| Capex / revenue | 8.3% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0000313143-18-000020; `SalesRevenueGoodsNet` 0000313143-18-000020 |
| R&D expense | $39.2m | rnd | `ResearchAndDevelopmentExpense` 0000313143-18-000020 |
| R&D / revenue | 4.3% | R&D / revenue | `ResearchAndDevelopmentExpense` 0000313143-18-000020; `SalesRevenueGoodsNet` 0000313143-18-000020 |
| Shares outstanding (cover page) | 52.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000313143-18-000020 |

## Five fiscal years

| Item | 2014-03-29 | 2015-03-28 | 2016-04-02 | 2017-04-01 | 2018-03-31 |
|---|---|---|---|---|---|
| Revenue | $938.5m | $910.4m | $908.8m | $886.1m | $903.9m |
| Net income | $35.1m | $16.9m | -$55.6m | -$26.3m | $45.6m |
| Operating cash flow | $139.5m | $127.2m | $121.9m | $159.7m | $220.3m |
| Capex | $73.6m | $122.2m | $102.4m | $76.1m | $74.8m |
| Long-term debt | $392.1m | $406.4m | $364.5m | $253.6m | $59.4m |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -0.9% a year from fiscal 2014 to 2018 ($938.5m to $903.9m).
- Free cash flow was $145.6m against net income of $45.6m: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2018-12-31-XLV | 2018-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] ·  · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
