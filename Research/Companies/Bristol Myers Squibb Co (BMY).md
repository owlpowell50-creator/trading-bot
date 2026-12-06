---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 14272
ticker: BMY
sic: "2834"
research_profile: BIOPHARMA
as_of: 2019-06-28
fiscal_year: 2018-12-31
tags:
  - sector/health-care
  - type/company
sources:
  - data/fb64/cases/FB64-B-2019-06-28-XLV/snapshot/sec_companyfacts.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000014272.json
---

# Bristol Myers Squibb Co (BMY)

> [!info] Built only from SEC filings filed on or before 2019-06-28 (source: `data/fb64/cases/FB64-B-2019-06-28-XLV/snapshot/sec_companyfacts.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: BRISTOL MYERS SQUIBB CO; CIK 14272; SIC 2834
- ticker used here: BMY
- research profile: **BIOPHARMA** (SIC 2834 -> BIOPHARMA)
- methods: [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]]

## Fiscal year ending 2018-12-31 (10-K filed 2019-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $22.56bn | revenue | `Revenues` 0000014272-19-000047 |
| Net income | $4.92bn | net_income | `NetIncomeLoss` 0000014272-19-000047 |
| Operating cash flow | $5.94bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000014272-19-000047 |
| Capital expenditure | $951.0m | capex | `PaymentsToAcquirePropertyPlantAndEquipment` 0000014272-19-000047 |
| Total assets | $34.99bn | assets | `Assets` 0000014272-19-000047 |
| Equity | $14.03bn | equity | `StockholdersEquity` 0000014272-19-000047 |
| Cash | $6.91bn | cash | `CashAndCashEquivalentsAtCarryingValue` 0000014272-19-000047 |
| Free cash flow | $4.99bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000014272-19-000047; `PaymentsToAcquirePropertyPlantAndEquipment` 0000014272-19-000047 |
| Total debt | $6.89bn | LongTermDebt | `LongTermDebt` 0000014272-19-000047 |
| Net margin | 21.8% | net income / revenue | `NetIncomeLoss` 0000014272-19-000047; `Revenues` 0000014272-19-000047 |
| Gross margin | 71.0% | gross profit / revenue | `GrossProfit` 0000014272-19-000047; `Revenues` 0000014272-19-000047 |
| Revenue growth | 8.6% | revenue / prior-year revenue - 1 | `Revenues` 0000014272-19-000047; `Revenues` 0000014272-19-000047 |
| EBITDA | $6.79bn | pre-tax income + interest expense (no operating income line filed) + depreciation and amortisation | `InterestExpense` 0000014272-19-000047; `DepreciationDepletionAndAmortization` 0000014272-19-000047 |
| Debt / EBITDA | 1.02x | total debt / EBITDA | `LongTermDebt` 0000014272-19-000047; `InterestExpense` 0000014272-19-000047 |
| Interest coverage | 33.61x | pre-tax income + interest expense (no operating income line filed) / interest expense | `InterestExpense` 0000014272-19-000047; `InterestExpense` 0000014272-19-000047 |
| Operating cash flow / debt | 86.1% | operating cash flow / total debt (an approximation of the agencies' FFO / debt) | `NetCashProvidedByUsedInOperatingActivities` 0000014272-19-000047; `LongTermDebt` 0000014272-19-000047 |
| Long-term debt / equity | 0.49x | total debt / equity | `LongTermDebt` 0000014272-19-000047; `StockholdersEquity` 0000014272-19-000047 |
| Dividend payout | 53.1% | dividends paid / net income | `PaymentsOfDividends` 0000014272-19-000047; `NetIncomeLoss` 0000014272-19-000047 |
| R&D expense | $6.34bn | rnd | `ResearchAndDevelopmentExpense` 0000014272-19-000047 |
| R&D / revenue | 28.1% | R&D / revenue | `ResearchAndDevelopmentExpense` 0000014272-19-000047; `Revenues` 0000014272-19-000047 |
| Shares outstanding (cover page) | 1,632.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000014272-19-000047 |

Not reported as a number, with the reason:

- Operating margin: UNAVAILABLE: missing operating_income (concepts ['OperatingIncomeLoss'])

## Five fiscal years

| Item | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|
| Revenue | $15.88bn | $16.56bn | $19.43bn | $20.78bn | $22.56bn |
| Net income | $2.00bn | $1.56bn | $4.46bn | $1.01bn | $4.92bn |
| Operating cash flow | $3.15bn | $2.10bn | $3.06bn | $5.28bn | $5.94bn |
| Capex | $526.0m | $820.0m | $1.22bn | $1.05bn | $951.0m |
| Long-term debt | $7.24bn | $6.55bn | $5.72bn | $6.97bn | $5.65bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Revenue grew +9.2% a year from fiscal 2014 to 2018 ($15.88bn to $22.56bn).
- Free cash flow was $4.99bn against net income of $4.92bn: cash earnings exceeded accounting earnings.
- R&D / revenue of 28.1% is below the median of the 3 biopharma companies in this set (127.2%).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## The Brain's decisions on this company

| Case | Decision day | Decision | Decisive gate | Stances (fundamental / technical) |
|---|---|---|---|---|
| FB64-B-2019-06-28-XLV | 2019-06-28 | NO TRADE | G3 track record not validated | SUPPORTIVE / NEUTRAL |

These are the sealed historical decisions; nothing here re-decides them. See [[Why FB64 approved no investments]].

## Related

[[Health Care sector research]] · [[A pre-revenue company is analysed by cash runway, burn and dilution, not by margins]] · [[00 - Financial Brain 64.0 100-Decision Challenge]] · [[Financial data defect registry]]
