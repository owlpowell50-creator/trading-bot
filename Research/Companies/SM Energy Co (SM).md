---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 893538
ticker: SM
sic: "1311"
research_profile: ENERGY_PRODUCER
as_of: 2019-12-31
fiscal_year: 2018-12-31
tags:
  - sector/energy
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-12-31-XLE/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000893538.json
---

# SM Energy Co (SM)

> [!info] Built only from SEC filings filed on or before 2019-12-31 (source: `data/fb64/cases/FB64-B-2019-12-31-XLE/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: SM Energy Co; CIK 893538; SIC 1311
- ticker used here: SM
- research profile: **ENERGY_PRODUCER** (SIC 1311 -> ENERGY_PRODUCER)
- methods: [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-21)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $2.07bn | revenue | `Revenues` 0000893538-19-000012 |
| Net income | $508.4m | net_income | `NetIncomeLoss` 0000893538-19-000012 |
| Operating cash flow | $720.6m | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000893538-19-000012 |
| Total assets | $6.35bn | assets | `Assets` 0000893538-19-000012 |
| Equity | $2.92bn | equity | `StockholdersEquity` 0000893538-19-000012 |
| Cash | $78.0m | cash | `CashAndCashEquivalentsAtCarryingValue` 0000893538-19-000012 |
| Free cash flow | $720.6m | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000893538-19-000012 |
| Total debt | $2.45bn | long-term debt (non-current) + current debt | `SeniorLongTermNotes` 0000893538-19-000012 |
| Net margin | 24.6% | net income / revenue | `NetIncomeLoss` 0000893538-19-000012; `Revenues` 0000893538-19-000012 |
| Gross margin | 76.4% | (revenue - cost of revenue) / revenue (no gross profit line filed) | `Revenues` 0000893538-19-000012; `CostOfGoodsAndServicesSold` 0000893538-19-000012 |
| Operating margin | 40.5% | operating income / revenue | `OperatingIncomeLoss` 0000893538-19-000012; `Revenues` 0000893538-19-000012 |
| Revenue growth | 83.0% | revenue / prior-year revenue - 1 | `Revenues` 0000893538-19-000012; `Revenues` 0000893538-19-000012 |
| EBITDA | $836.3m | operating income + depreciation and amortisation | `OperatingIncomeLoss` 0000893538-19-000012 |
| Debt / EBITDA | 2.93x | total debt / EBITDA | `SeniorLongTermNotes` 0000893538-19-000012; `OperatingIncomeLoss` 0000893538-19-000012 |
| Interest coverage | 5.20x | operating income / interest expense | `OperatingIncomeLoss` 0000893538-19-000012; `InterestExpense` 0000893538-19-000012 |
| Operating cash flow / debt | 29.4% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000893538-19-000012; `SeniorLongTermNotes` 0000893538-19-000012 |
| Long-term debt / equity | 0.84x | total debt / equity | `SeniorLongTermNotes` 0000893538-19-000012; `StockholdersEquity` 0000893538-19-000012 |
| Dividend payout | 2.2% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000893538-19-000012; `NetIncomeLoss` 0000893538-19-000012 |
| Shares outstanding (cover page) | 112.2m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000893538-19-000012 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2018-12-31
- Capex / depreciation: UNAVAILABLE: missing capex, da (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / operating cash flow: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])
- Capex / revenue: UNAVAILABLE: missing capex (concepts ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate'])

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $2.52bn | $1.56bn | $1.22bn | $1.13bn | $2.07bn |
| Net income | $666.1m | -$447.7m | -$757.7m | -$160.8m | $508.4m |
| Operating cash flow | $1.46bn | $990.8m | $552.8m | $515.4m | $720.6m |
| Capex | n/a | n/a | n/a | n/a | n/a |
| Long-term debt | $2.17bn | $2.32bn | $2.77bn | $2.77bn | $2.45bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew -4.9% a year from fiscal 2014 to 2018 ($2.52bn to $2.07bn).
- Free cash flow was $720.6m against net income of $508.4m: cash earnings exceeded accounting earnings.
- Debt / EBITDA of 2.93x is above the median of the 3 energy producer companies in this set (0.93x).
- Interest coverage of 5.20x is below the median of the 3 energy producer companies in this set (17.22x).

## Data coverage and known limits

- **PRIORITY_PICKS_SMALLER**: year ending 2017-12-31: the map picks Revenues 1,129,376,000; RevenueFromContractWithCustomerIncludingAssessedTax 1,253,783,000 (+11.0%); likely cause: excise or sales taxes: the larger figure includes taxes collected for governments; net revenue is usually the right base
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-12-31-XLE | 2019-12-31 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Energy sector research]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
