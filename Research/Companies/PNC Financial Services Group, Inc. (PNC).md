---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 713676
ticker: PNC
sic: "6021"
research_profile: BANK
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000713676.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000713676.json
---

# PNC Financial Services Group, Inc. (PNC)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000713676.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: PNC FINANCIAL SERVICES GROUP, INC.; CIK 713676; SIC 6021 (National Commercial Banks); fiscal year ends 12-31
- ticker used here: PNC; tickers on file now: PNC
- names on file over time: PNC FINANCIAL SERVICES GROUP INC (2000-06-27 to 2011-11-10); PNC BANK CORP (1994-02-14 to 2000-02-11). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **BANK** (SIC 6021 -> BANK)
- methods: [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]
- not computed on purpose: gross_margin (banks have no cost of goods; revenue is interest and fees); debt_to_ebitda (deposits and borrowings are a bank's raw material, not leverage in the industrial sense); ev_to_ebitda (enterprise value is not defined for a deposit-funded balance sheet)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-20)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $23.10bn | revenue | `Revenues` 0000713676-26-000020 |
| Net income | $7.00bn | net_income | `ProfitLoss` 0000713676-26-000020 |
| Operating cash flow | $4.38bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000713676-26-000020 |
| Total assets | $573.57bn | assets | `Assets` 0000713676-26-000020 |
| Equity | $60.59bn | equity | `StockholdersEquity` 0000713676-26-000020 |
| Cash | $39.71bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000713676-26-000020 |
| Free cash flow | $4.38bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000713676-26-000020 |
| Total debt | $57.10bn | LongTermDebt | `LongTermDebt` 0000713676-26-000020 |
| Dividend payout | 37.7% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000713676-26-000020; `ProfitLoss` 0000713676-26-000020 |
| Net interest income | $14.41bn | interest income - interest expense | `InterestIncomeExpenseNet` 0000713676-26-000020 |
| Provision for credit losses | $660.0m | provision | `FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal` 0000713676-26-000020 |
| Deposits | $440.87bn | deposits | `Deposits` 0000713676-26-000020 |
| Loans | $327.07bn | loans | `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000713676-26-000020 |
| Loans / deposits | 74.2% | loans / deposits | `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000713676-26-000020; `Deposits` 0000713676-26-000020 |
| Equity / assets | 10.6% | equity / total assets (a simple leverage measure; not CET1) | `StockholdersEquity` 0000713676-26-000020; `Assets` 0000713676-26-000020 |
| Return on assets | 1.2% | net income / year-end total assets | `ProfitLoss` 0000713676-26-000020; `Assets` 0000713676-26-000020 |
| Return on equity | 11.5% | net income / year-end equity | `ProfitLoss` 0000713676-26-000020; `StockholdersEquity` 0000713676-26-000020 |
| Efficiency ratio | 59.9% | noninterest expense / (net interest income + noninterest income) | `NoninterestExpense` 0000713676-26-000020; `InterestIncomeExpenseNet` 0000713676-26-000020 |
| Provision / loans | 0.2% | provision / loans | `FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal` 0000713676-26-000020; `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000713676-26-000020 |
| Unrealised HTM gain (loss) / equity | -3.5% | (held-to-maturity fair value - amortised cost) / equity: losses the balance sheet does not show | `DebtSecuritiesHeldToMaturityExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000713676-26-000020; `HeldToMaturitySecuritiesFairValue` 0000713676-26-000020 |
| Shares outstanding (cover page) | 403.4m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000713676-26-000020 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31
- CET1 ratio: NOT IN XBRL: regulatory capital ratios are reported to bank supervisors (FR Y-9C, Call Reports) and in text, not as us-gaap facts

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Net interest income | $10.65bn | $13.01bn | $13.92bn | $13.50bn | $14.41bn |
| Provision | -$887.0m | $439.0m | $792.0m | $741.0m | $660.0m |
| Net income | $5.72bn | $6.11bn | $5.65bn | $5.95bn | $7.00bn |
| Deposits | $457.28bn | $436.28bn | $421.42bn | $426.74bn | $440.87bn |
| Equity | $55.70bn | $45.77bn | $51.10bn | $54.42bn | $60.59bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Efficiency ratio of 59.9% is at the median of the 7 bank companies in this set (59.9%).
- Loans / deposits of 74.2% is above the median of the 6 bank companies in this set (57.7%).
- Held-to-maturity securities carried an unrealised loss equal to 3.5% of equity, which the balance sheet does not show (they are held at amortised cost).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] · [[Financial data defect registry]]
