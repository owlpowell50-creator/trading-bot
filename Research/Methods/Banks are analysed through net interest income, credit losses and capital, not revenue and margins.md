---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/banking-insurance
  - method
  - sector/financials
sources:
  - data/fb68/sec
  - https://www.federalreserve.gov/publications/review-of-the-federal-reserves-supervision-and-regulation-of-silicon-valley-bank.htm
---

# Banks are analysed through net interest income, credit losses and capital, not revenue and margins
## Idea

A bank's revenue is the spread between what it earns on loans and securities and what it pays for deposits and borrowings,
plus fees. "Revenue" and "gross margin" in the industrial sense do not exist: there is no cost of goods, and a bank's debt
(deposits) is its raw material, not leverage to be compared with EBITDA. The questions are different: how much it earns on
its balance sheet (net interest income), what its loans cost it in losses (provisions), how it is funded (deposits, loans
to deposits), how much loss it can absorb (equity and regulatory capital), and how efficiently it runs (noninterest expense
against revenue).

## How the Brain computes it

`tools/fb68/metrics.py`, family `bank` (the router sends SIC 6020-6029, 6035-6036 and 6712 here): net interest income
(`InterestIncomeExpenseNet`, or interest income minus interest expense), provision for credit losses (including the CECL
concept `FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal`), loans / deposits, equity / assets,
efficiency ratio, return on assets and equity, and the unrealised gain or loss on held-to-maturity securities against
equity. The common equity tier 1 ratio is **not in SEC XBRL**: it is filed with bank supervisors and quoted in text, so the
Brain reports it as NOT IN XBRL instead of approximating it.

## Evidence from the Brain's data (latest 10-K of each)

| Bank | FY | Net interest income | Provision / loans | Loans / deposits | Equity / assets | Efficiency | ROE | HTM gain (loss) / equity |
|---|---|---|---|---|---|---|---|---|
| [[JPMorgan Chase & Co (JPM)]] | 2025 | $95.44bn | 1.0% | 57.3% | 8.2% | 52.4% | 15.7% | -4.6% |
| [[Bank Of America Corp (BAC)]] | 2025 | $60.10bn | 0.5% | 58.1% | 8.9% | 61.7% | 10.1% | -26.5% |
| [[Wells Fargo & Company (WFC)]] | 2025 | $47.48bn | n/a | n/a | 8.4% | 65.5% | 11.8% | -17.8% |
| [[Citigroup Inc (C)]] | 2025 | $59.79bn | 1.3% | 52.2% | 8.0% | 64.7% | 6.7% | -4.9% |
| [[US Bancorp (USB)]] | 2025 | $16.65bn | 0.6% | 73.5% | 9.4% | 59.0% | 11.6% | -13.9% |
| [[PNC Financial Services Group, Inc. (PNC)]] | 2025 | $14.41bn | 0.2% | 74.2% | 10.6% | 59.9% | 11.5% | -3.5% |
| [[SVB Financial Group (SIVB)]] | 2022 | $4.49bn | 0.6% | 42.5% | 7.6% | 58.3% | 10.1% | -94.7% |

Blank cells are concepts the bank did not file without a dimension (Wells Fargo's total loans, most banks' HTM fair value
in recent years); the company notes list each one.

## The case that shows why: SVB Financial Group

| FY | Deposits | HTM at amortised cost | HTM at fair value | Unrealised gain (loss) | Equity | Loss / equity |
|---|---|---|---|---|---|---|
| 2019 | $61.76bn | $13.84bn | $14.12bn | $272.3m | $6.47bn | 4.2% |
| 2020 | $101.98bn | $16.59bn | $17.22bn | $625.0m | $8.22bn | 7.6% |
| 2021 | $189.20bn | $98.20bn | $97.23bn | -$975.0m | $16.24bn | -6.0% |
| 2022 | $173.11bn | $91.33bn | $76.17bn | -$15.16bn | $16.00bn | -94.7% |

Deposits tripled from 2019 to 2021 and most of the inflow was put into long-dated held-to-maturity securities. Held at
amortised cost, their fall in value when rates rose in 2022 never reached the income statement or equity: the unrealised
loss at the end of 2022 was close to all of the group's equity. Ordinary ratios looked normal (efficiency, ROE, provisions:
see the table above). The Federal Reserve's review names the structural mismatch between long-duration securities and
short-duration deposits and a reliance on uninsured deposits among the causes of the failure (federalreserve.gov, 28 April
2023). The HTM ratio is the one figure in the table that was extreme.

## Pitfalls

- Do not compute gross margin, EBITDA or debt / EBITDA for a bank (the router suppresses them).
- Equity / assets is a simple leverage measure, not a regulatory capital ratio.
- Unrealised losses on held-to-maturity securities are disclosed in the notes, not on the balance sheet.
- The FB64 engine could not analyse banks at all (Financials were ineligible); these metrics are research only and do not
  make the decision engine able to invest in banks.

## Sources

- SEC companyfacts for each bank (`data/fb68/sec/`), accession numbers in each company note
- Federal Reserve, Review of the Federal Reserve's Supervision and Regulation of Silicon Valley Bank (28 April 2023):
  https://www.federalreserve.gov/publications/review-of-the-federal-reserves-supervision-and-regulation-of-silicon-valley-bank.htm

## Related

[[Financials sector research]] · [[Interest-rate changes reach every sector through a different channel]] · [[Insurers are analysed through underwriting results and reserves, not margins on revenue]] · [[SVB Financial Group (SIVB)]]
