---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 1091667
ticker: CHTR
sic: "4841"
research_profile: COMMUNICATION
as_of: 2021-06-30
fiscal_year: 2020-12-31
tags:
  - sector/communication-services
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-06-30-XLC/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0001091667.json
---

# Charter Communications, Inc. (CHTR)

> [!info] Built only from SEC filings filed on or before 2021-06-30 (source: `data/fb64/cases/FB64-B-2021-06-30-XLC/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: CHARTER COMMUNICATIONS, INC. /MO/; CIK 1091667; SIC 4841
- ticker used here: CHTR
- research profile: **COMMUNICATION** (SIC 4841 -> COMMUNICATION)
- methods: [[Share classes change who controls a company but not how its earnings are divided]]

## Fiscal year ending 2020-12-31 (10-K filed 2021-01-29)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $48.10bn | revenue | `Revenues` 0001091667-21-000022 |
| Net income | $3.22bn | net_income | `NetIncomeLoss` 0001091667-21-000022 |
| Operating cash flow | $14.56bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001091667-21-000022 |
| Capital expenditure | $7.42bn | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0001091667-21-000022 |
| Total assets | $144.21bn | assets | `Assets` 0001091667-21-000022 |
| Equity | $23.80bn | equity | `StockholdersEquity` 0001091667-21-000022 |
| Cash | $998.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0001091667-21-000022 |
| Free cash flow | $7.15bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001091667-21-000022; `PaymentsToAcquirePropertyPlantAndEquipment` 0001091667-21-000022 |
| Total debt | $82.75bn | LongTermDebt | `LongTermDebt` 0001091667-21-000022 |
| Net margin | 6.7% | net income / revenue | `NetIncomeLoss` 0001091667-21-000022; `Revenues` 0001091667-21-000022 |
| Operating margin | 17.5% | operating income / revenue | `OperatingIncomeLoss` 0001091667-21-000022; `Revenues` 0001091667-21-000022 |
| Revenue growth | 5.1% | revenue / prior-year revenue - 1 | `Revenues` 0001091667-21-000022; `Revenues` 0001091667-21-000022 |
| EBITDA | $18.11bn | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0001091667-21-000022; `DepreciationAmortizationAndAccretionNet` 0001091667-21-000022 |
| Debt / EBITDA | 4.57x | total debt / EBITDA | `LongTermDebt` 0001091667-21-000022; `OperatingIncomeLoss` 0001091667-21-000022 |
| Interest coverage | 2.17x | operating income / interest expense | `OperatingIncomeLoss` 0001091667-21-000022; `InterestPaidNet` 0001091667-21-000022 |
| Operating cash flow / debt | 17.6% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0001091667-21-000022; `LongTermDebt` 0001091667-21-000022 |
| Long-term debt / equity | 3.48x | total debt / equity | `LongTermDebt` 0001091667-21-000022; `StockholdersEquity` 0001091667-21-000022 |
| Capex / depreciation | 0.76x | capex / depreciation (above 1: the asset base, for a utility the rate base, grows) | `PaymentsToAcquirePropertyPlantAndEquipment` 0001091667-21-000022; `DepreciationAmortizationAndAccretionNet` 0001091667-21-000022 |
| Capex / operating cash flow | 50.9% | capex / operating cash flow | `PaymentsToAcquirePropertyPlantAndEquipment` 0001091667-21-000022; `NetCashProvidedByUsedInOperatingActivities` 0001091667-21-000022 |
| Capex / revenue | 15.4% | capex / revenue | `PaymentsToAcquirePropertyPlantAndEquipment` 0001091667-21-000022; `Revenues` 0001091667-21-000022 |
| Shares outstanding (cover page) | 112.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001091667-16-000396 |

Not reported as a number, with the reason:

- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Dividend payout: UNAVAILABLE: no dividends or net income

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $29.00bn | $41.58bn | $43.63bn | $45.76bn | $48.10bn |
| Net income | $3.52bn | $9.89bn | $1.23bn | $1.67bn | $3.22bn |
| Operating cash flow | $8.04bn | $11.95bn | $11.77bn | $11.75bn | $14.56bn |
| Capex | $5.33bn | $8.68bn | $9.12bn | $7.20bn | $7.42bn |
| Long-term debt | $59.72bn | $68.19bn | $69.54bn | $75.58bn | $81.74bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +13.5% a year from fiscal 2016 to 2020 ($29.00bn to $48.10bn).
- Free cash flow was $7.15bn against net income of $3.22bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-06-30-XLC | 2021-06-30 | NO TRADE | G3 track record not validated | SUPPORTIVE / SUPPORTIVE |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Communication Services sector research]] · [[Share classes change who controls a company but not how its earnings are divided]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
