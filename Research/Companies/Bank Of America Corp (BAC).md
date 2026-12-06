---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 70858
ticker: BAC
sic: "6021"
research_profile: BANK
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000070858.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000070858.json
---

# Bank Of America Corp (BAC)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000070858.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: BANK OF AMERICA CORP /DE/; CIK 70858; SIC 6021 (National Commercial Banks); fiscal year ends 12-31
- ticker used here: BAC; tickers on file now: BAC, BML-PG, BML-PL, BAC-PB, BAC-PK, BAC-PE, BAC-PL, BAC-PM, BAC-PN, BAC-PO, BAC-PP, BAC-PQ, BAC-PS, BACRP, BML-PH, BML-PJ, MER-PK
- names on file over time: BANKAMERICA CORP/DE/ (1998-10-30 to 1999-04-23); NATIONSBANK CORP (1994-05-13 to 1998-09-28). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **BANK** (SIC 6021 -> BANK)
- methods: [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]
- not computed on purpose: gross_margin (banks have no cost of goods; revenue is interest and fees); debt_to_ebitda (deposits and borrowings are a bank's raw material, not leverage in the industrial sense); ev_to_ebitda (enterprise value is not defined for a deposit-funded balance sheet)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-25)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $113.10bn | revenue | `Revenues` 0000070858-26-000157 |
| Net income | $30.51bn | net_income | `NetIncomeLoss` 0000070858-26-000157 |
| Operating cash flow | $12.61bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000070858-26-000157 |
| Total assets | $3,411.74bn | assets | `Assets` 0000070858-26-000157 |
| Equity | $303.24bn | equity | `StockholdersEquity` 0000070858-26-000157 |
| Cash | $231.84bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000070858-26-000157 |
| Free cash flow | $12.61bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000070858-26-000157 |
| Total debt | $338.22bn | LongTermDebt + short-term borrowings | `LongTermDebt` 0000070858-26-000157; `CommercialPaper` 0000070858-26-000157 |
| Net interest income | $60.10bn | interest income - interest expense | `InterestIncomeExpenseNet` 0000070858-26-000157 |
| Provision for credit losses | $5.59bn | provision | `FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal` 0000070858-26-000157 |
| Deposits | $2,018.73bn | deposits | `Deposits` 0000070858-26-000157 |
| Loans | $1,172.50bn | loans | `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000070858-26-000157 |
| Loans / deposits | 58.1% | loans / deposits | `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000070858-26-000157; `Deposits` 0000070858-26-000157 |
| Equity / assets | 8.9% | equity / total assets (a simple leverage measure; not CET1) | `StockholdersEquity` 0000070858-26-000157; `Assets` 0000070858-26-000157 |
| Return on assets | 0.9% | net income / year-end total assets | `NetIncomeLoss` 0000070858-26-000157; `Assets` 0000070858-26-000157 |
| Return on equity | 10.1% | net income / year-end equity | `NetIncomeLoss` 0000070858-26-000157; `StockholdersEquity` 0000070858-26-000157 |
| Efficiency ratio | 61.7% | noninterest expense / (net interest income + noninterest income) | `NoninterestExpense` 0000070858-26-000157; `InterestIncomeExpenseNet` 0000070858-26-000157 |
| Provision / loans | 0.5% | provision / loans | `FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal` 0000070858-26-000157; `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000070858-26-000157 |
| Unrealised HTM gain (loss) / equity | -26.5% | (held-to-maturity fair value - amortised cost) / equity: losses the balance sheet does not show | `DebtSecuritiesHeldToMaturityExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000070858-26-000157; `HeldToMaturitySecuritiesFairValue` 0000070858-26-000157 |
| Shares outstanding (cover page) | 7,176.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000070858-26-000157 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31
- Dividend payout: UNAVAILABLE: no dividends or net income
- CET1 ratio: NOT IN XBRL: regulatory capital ratios are reported to bank supervisors (FR Y-9C, Call Reports) and in text, not as us-gaap facts

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Net interest income | $42.93bn | $52.46bn | $56.93bn | $56.06bn | $60.10bn |
| Provision | -$4.17bn | $2.46bn | $4.72bn | $5.93bn | $5.59bn |
| Net income | $31.98bn | $27.53bn | $26.30bn | $26.97bn | $30.51bn |
| Deposits | $2,064.45bn | $1,930.34bn | $1,923.83bn | $1,965.47bn | $2,018.73bn |
| Equity | $270.07bn | $273.20bn | $290.21bn | $293.96bn | $303.24bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Efficiency ratio of 61.7% is above the median of the 7 bank companies in this set (59.9%).
- Loans / deposits of 58.1% is above the median of the 6 bank companies in this set (57.7%).
- Held-to-maturity securities carried an unrealised loss equal to 26.5% of equity, which the balance sheet does not show (they are held at amortised cost).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] · [[Financial data defect registry]]
