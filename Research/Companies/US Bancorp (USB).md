---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 36104
ticker: USB
sic: "6021"
research_profile: BANK
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000036104.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000036104.json
---

# US Bancorp (USB)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000036104.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: US BANCORP \DE\; CIK 36104; SIC 6021 (National Commercial Banks); fiscal year ends 12-31
- ticker used here: USB; tickers on file now: USB, USB-PA, USB-PH, USB-PP, USB-PQ, USB-PR, USB-PS
- names on file over time: FIRST BANK SYSTEM INC (1994-08-15 to 1997-03-28). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **BANK** (SIC 6021 -> BANK)
- methods: [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]
- not computed on purpose: gross_margin (banks have no cost of goods; revenue is interest and fees); debt_to_ebitda (deposits and borrowings are a bank's raw material, not leverage in the industrial sense); ev_to_ebitda (enterprise value is not defined for a deposit-funded balance sheet)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-23)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $28.66bn | revenue | `Revenues` 0000036104-26-000011 |
| Net income | $7.57bn | net_income | `NetIncomeLoss` 0000036104-26-000011 |
| Operating cash flow | $7.97bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0000036104-26-000011 |
| Total assets | $692.35bn | assets | `Assets` 0000036104-26-000011 |
| Equity | $65.19bn | equity | `StockholdersEquity` 0000036104-26-000011 |
| Cash | $46.89bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0000036104-26-000011 |
| Free cash flow | $7.97bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0000036104-26-000011 |
| Total debt | $17.16bn | long-term debt (non-current) + current debt | `ShortTermBorrowings` 0000036104-26-000011 |
| Dividend payout | 41.8% | dividends paid / net income | `PaymentsOfDividendsCommonStock` 0000036104-26-000011; `NetIncomeLoss` 0000036104-26-000011 |
| Net interest income | $16.65bn | interest income - interest expense | `InterestIncomeExpenseNet` 0000036104-26-000011 |
| Provision for credit losses | $2.19bn | provision | `ProvisionForLoanLeaseAndOtherLosses` 0000036104-26-000011 |
| Deposits | $522.22bn | deposits | `Deposits` 0000036104-26-000011 |
| Loans | $383.73bn | loans | `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000036104-26-000011 |
| Loans / deposits | 73.5% | loans / deposits | `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000036104-26-000011; `Deposits` 0000036104-26-000011 |
| Equity / assets | 9.4% | equity / total assets (a simple leverage measure; not CET1) | `StockholdersEquity` 0000036104-26-000011; `Assets` 0000036104-26-000011 |
| Return on assets | 1.1% | net income / year-end total assets | `NetIncomeLoss` 0000036104-26-000011; `Assets` 0000036104-26-000011 |
| Return on equity | 11.6% | net income / year-end equity | `NetIncomeLoss` 0000036104-26-000011; `StockholdersEquity` 0000036104-26-000011 |
| Efficiency ratio | 59.0% | noninterest expense / (net interest income + noninterest income) | `NoninterestExpense` 0000036104-26-000011; `InterestIncomeExpenseNet` 0000036104-26-000011 |
| Provision / loans | 0.6% | provision / loans | `ProvisionForLoanLeaseAndOtherLosses` 0000036104-26-000011; `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000036104-26-000011 |
| Unrealised HTM gain (loss) / equity | -13.9% | (held-to-maturity fair value - amortised cost) / equity: losses the balance sheet does not show | `DebtSecuritiesHeldToMaturityExcludingAccruedInterestAfterAllowanceForCreditLoss` 0000036104-26-000011; `HeldToMaturitySecuritiesFairValue` 0000036104-26-000011 |
| Shares outstanding (cover page) | 1,553.7m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0000036104-26-000011 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31
- CET1 ratio: NOT IN XBRL: regulatory capital ratios are reported to bank supervisors (FR Y-9C, Call Reports) and in text, not as us-gaap facts

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Net interest income | $12.49bn | $14.73bn | $17.40bn | $16.29bn | $16.65bn |
| Provision | -$1.17bn | $1.98bn | $2.27bn | $2.24bn | $2.19bn |
| Net income | $7.96bn | $5.83bn | $5.43bn | $6.30bn | $7.57bn |
| Deposits | $456.08bn | $524.98bn | $512.31bn | $518.31bn | $522.22bn |
| Equity | $54.92bn | $50.77bn | $55.31bn | $58.58bn | $65.19bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Efficiency ratio of 59.0% is below the median of the 7 bank companies in this set (59.9%).
- Loans / deposits of 73.5% is above the median of the 6 bank companies in this set (57.7%).
- Held-to-maturity securities carried an unrealised loss equal to 13.9% of equity, which the balance sheet does not show (they are held at amortised cost).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] · [[Financial data defect registry]]
