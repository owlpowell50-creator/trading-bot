---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb68/demos.py
tags:
  - type/case-study
---

# Demo 9 - Two banks compared with bank measures (JPMorgan, Bank of America)

**Question.** Compare JPMorgan and Bank of America with valid bank measures

**Method chosen by the router:** BANK

**Notes the retriever returned:** [[JPMorgan Chase & Co (JPM)]] · [[Bank Of America Corp (BAC)]] · [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] · [[Financials sector research]] · [[Interest-rate changes reach every sector through a different channel]]

## Result

| Bank | FY | Net interest income | Efficiency | ROE | Equity / assets | Loans / deposits | Provision / loans |
|---|---|---|---|---|---|---|---|
| JPM | 2025 | $95.44bn | 52.4% | 15.7% | 8.2% | 57.3% | 1.0% |
| BAC | 2025 | $60.10bn | 61.7% | 10.1% | 8.9% | 58.1% | 0.5% |

## Independent check

JPM NII reference $95.44bn vs engine $95.44bn: PASS; BAC NII reference $60.10bn vs engine $60.10bn: PASS

## Before and after

before: Financials were outside the Brain's engine and notes; after: bank measures computed, gross margin and debt / EBITDA suppressed

## Evidence still missing

CET1 and liquidity coverage ratios (regulatory filings, not XBRL)

## Related

[[00 - Financial Brain 68.0 Vault Intelligence Command Center]] · [[Why FB64 approved no investments]]
