---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 717423
ticker: MUR
sic: "1311"
research_profile: ENERGY_PRODUCER
as_of: 2021-12-31
fiscal_year: 2020-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb64/cases/FB64-B-2021-12-31-XLE/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000717423.json
---

# Murphy Oil Corp (MUR)

> [!info] Built only from SEC filings filed on or before 2021-12-31 (source: `data/fb64/cases/FB64-B-2021-12-31-XLE/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: MURPHY OIL CORP; CIK 717423; SIC 1311
- ticker used here: MUR
- research profile: **ENERGY_PRODUCER** (SIC 1311 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2020-12-31 (10-K filed 2021-02-26)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $1.97bn | revenue | `Revenues` 0000717423-21-000014 |
| Net income | -$1.15bn | net_income | `NetIncomeLoss` 0000717423-21-000014 |
| Operating cash flow | $802.7m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000717423-21-000014 |
| Total assets | $10.62bn | assets | `Assets` 0000717423-21-000014 |
| Equity | $4.21bn | equity | `StockholdersEquity` 0000717423-21-000014 |
| Cash | $310.6m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000717423-21-000014 |
| Free cash flow | $802.7m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000717423-21-000014 |
| Total debt | $2.79bn | LongTermDebt | `LongTermDebt` 0000717423-21-000014 |
| Net margin | -58.4% | net income / revenue | `NetIncomeLoss` 0000717423-21-000014; `Revenues` 0000717423-21-000014 |
| Operating margin | -69.2% | operating income / revenue | `OperatingIncomeLoss` 0000717423-21-000014; `Revenues` 0000717423-21-000014 |
| Revenue growth | -30.5% | revenue / prior-year revenue - 1 | `Revenues` 0000717423-21-000014; `Revenues` 0000717423-21-000014 |
| EBITDA | -$375.1m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000717423-21-000014; `DepreciationDepletionAndAmortization` 0000717423-21-000014 |
| Operating cash flow / debt | 28.8% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000717423-21-000014; `LongTermDebt` 0000717423-21-000014 |
| Long-term debt / equity | 0.66x | total debt / equity | `LongTermDebt` 0000717423-21-000014; `StockholdersEquity` 0000717423-21-000014 |
| Shares outstanding (cover page) | 153.6m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000717423-21-000014 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2020-12-31
- Gross margin: UNAVAILABLE: missing gross_profit (concepts ['GrossProfit'])
- Debt / EBITDA: UNAVAILABLE: debt or positive EBITDA missing
- Interest coverage: SUPPRESSED: operating loss: there is no operating profit to cover interest
- Capex / depreciation: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / operating cash flow: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / revenue: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Dividend payout: SUPPRESSED: a payout ratio on a loss is meaningless

## Five fiscal years

| Item | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---|---|---|---|---|
| Revenue | $1.81bn | $1.44bn | $1.79bn | $2.83bn | $1.97bn |
| Net income | -$276.0m | -$311.8m | $411.1m | $1.15bn | -$1.15bn |
| Operating cash flow | $600.8m | $613.4m | $749.4m | $1.49bn | $802.7m |
| Capex | $926.9m | $910.0m | $1.01bn | $1.34bn | n/a |
| Long-term debt | $2.78bn | $2.77bn | $2.78bn | $2.80bn | $2.79bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +2.1% a year from fiscal 2016 to 2020 ($1.81bn to $1.97bn).
- Free cash flow was $802.7m against net income of -$1.15bn: cash earnings exceeded accounting earnings.

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2021-12-31-XLE | 2021-12-31 | NO TRADE | G2 two negative lines | NEGATIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
