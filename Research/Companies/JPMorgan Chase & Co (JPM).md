---
categories:
  - "[[Research]]"
type: company
generated: tools/fb68/notes.py
cik: 19617
ticker: JPM
sic: "6021"
research_profile: BANK
as_of: 2026-12-06
fiscal_year: 2025-12-31
tags:
  - sector/financials
  - type/company
sources:
  - data/fb68/sec/CIK0000019617.json.gz
  - https://data.sec.gov/api/xbrl/companyfacts/CIK0000019617.json
---

# JPMorgan Chase & Co (JPM)

> [!info] Built only from SEC filings filed on or before 2026-12-06 (source: `data/fb68/sec/CIK0000019617.json.gz`). Every figure names its XBRL concept and its filing. Research, not a recommendation; nothing here is an investment decision.

## Identity

- SEC name: JPMORGAN CHASE & CO; CIK 19617; SIC 6021 (National Commercial Banks); fiscal year ends 12-31
- ticker used here: JPM; tickers on file now: JPM, JPM-PC, AMJB, JPM-PD, JPM-PJ, JPM-PK, JPM-PL, JPM-PM, VYLD
- names on file over time: J P MORGAN CHASE & CO (2001-02-08 to 2011-10-06); CHASE MANHATTAN CORP /DE/ (1996-10-17 to 2000-11-21); CHEMICAL BANKING CORP (1994-02-02 to 1996-03-28). A name, like a ticker, identifies the company only on a date: [[A ticker is an identity only on a date]]
- research profile: **BANK** (SIC 6021 -> BANK)
- methods: [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]
- not computed on purpose: gross_margin (banks have no cost of goods; revenue is interest and fees); debt_to_ebitda (deposits and borrowings are a bank's raw material, not leverage in the industrial sense); ev_to_ebitda (enterprise value is not defined for a deposit-funded balance sheet)

## Fiscal year ending 2025-12-31 (10-K filed 2026-02-13)

| Metric | Value | How | Source |
|---|---|---|---|
| Revenue | $182.45bn | revenue | `Revenues` 0001628280-26-008131 |
| Net income | $57.05bn | net_income | `NetIncomeLoss` 0001628280-26-008131 |
| Operating cash flow | -$147.78bn | ocf | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-008131 |
| Total assets | $4,424.90bn | assets | `Assets` 0001628280-26-008131 |
| Equity | $362.44bn | equity | `StockholdersEquity` 0001628280-26-008131 |
| Cash | $343.34bn | cash | `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` 0001628280-26-008131 |
| Free cash flow | -$147.78bn | ocf - capex | `NetCashProvidedByUsedInOperatingActivities` 0001628280-26-008131 |
| Total debt | $64.78bn | long-term debt (non-current) + current debt | `ShortTermBorrowings` 0001628280-26-008131 |
| Dividend payout | 29.1% | dividends paid / net income | `PaymentsOfDividends` 0001628280-26-008131; `NetIncomeLoss` 0001628280-26-008131 |
| Net interest income | $95.44bn | interest income - interest expense | `InterestIncomeExpenseNet` 0001628280-26-008131 |
| Provision for credit losses | $14.21bn | provision | `ProvisionForLoanLeaseAndOtherLosses` 0001628280-26-008131 |
| Deposits | $2,559.32bn | deposits | `Deposits` 0001628280-26-008131 |
| Loans | $1,467.66bn | loans | `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0001628280-26-008131 |
| Loans / deposits | 57.3% | loans / deposits | `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0001628280-26-008131; `Deposits` 0001628280-26-008131 |
| Equity / assets | 8.2% | equity / total assets (a simple leverage measure; not CET1) | `StockholdersEquity` 0001628280-26-008131; `Assets` 0001628280-26-008131 |
| Return on assets | 1.3% | net income / year-end total assets | `NetIncomeLoss` 0001628280-26-008131; `Assets` 0001628280-26-008131 |
| Return on equity | 15.7% | net income / year-end equity | `NetIncomeLoss` 0001628280-26-008131; `StockholdersEquity` 0001628280-26-008131 |
| Efficiency ratio | 52.4% | noninterest expense / (net interest income + noninterest income) | `NoninterestExpense` 0001628280-26-008131; `InterestIncomeExpenseNet` 0001628280-26-008131 |
| Provision / loans | 1.0% | provision / loans | `ProvisionForLoanLeaseAndOtherLosses` 0001628280-26-008131; `FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss` 0001628280-26-008131 |
| Unrealised HTM gain (loss) / equity | -4.6% | (held-to-maturity fair value - amortised cost) / equity: losses the balance sheet does not show | `DebtSecuritiesHeldToMaturityExcludingAccruedInterestAfterAllowanceForCreditLoss` 0001628280-26-008131; `HeldToMaturitySecuritiesFairValue` 0001628280-26-008131 |
| Shares outstanding (cover page) | 2,697.0m shares | sum of the 10-K cover-page counts per class (dated after the fiscal year end) | `EntityCommonStockSharesOutstanding` 0001628280-26-008131 |

Not reported as a number, with the reason:

- Capital expenditure: UNAVAILABLE: none of ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireRealEstate', 'PaymentsForCapitalImprovements'] filed for 2025-12-31
- CET1 ratio: NOT IN XBRL: regulatory capital ratios are reported to bank supervisors (FR Y-9C, Call Reports) and in text, not as us-gaap facts

## Five fiscal years

| Item | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Net interest income | $52.31bn | $66.71bn | $89.27bn | $92.58bn | $95.44bn |
| Provision | -$9.26bn | $6.39bn | $9.32bn | $10.68bn | $14.21bn |
| Net income | $48.33bn | $37.68bn | $49.55bn | $58.47bn | $57.05bn |
| Deposits | $2,462.30bn | $2,340.18bn | $2,400.69bn | $2,406.03bn | $2,559.32bn |
| Equity | $294.13bn | $292.33bn | $327.88bn | $344.76bn | $362.44bn |

## What the numbers show

Observations from the figures above; they are not forecasts or recommendations.

- Efficiency ratio of 52.4% is below the median of the 7 bank companies in this set (59.9%).
- Loans / deposits of 57.3% is below the median of the 6 bank companies in this set (57.7%).
- Held-to-maturity securities carried an unrealised loss equal to 4.6% of equity, which the balance sheet does not show (they are held at amortised cost).

## Data coverage and known limits

- the defect registry (`state/fb68/data_defects.json`) found no revenue-concept, zero-value, staleness or share-class problem in this snapshot
- figures are as filed in 10-K XBRL; segment and dimensional detail (for example revenue by share class or by region) is not in SEC companyfacts

## Related

[[Financials sector research]] · [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] · [[Financial data defect registry]]
