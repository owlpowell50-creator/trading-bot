---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/fixed-income
  - method
  - sector/financials
sources:
  - data/fb68/sec
  - data/fb64/cases/*/decision/decision.json
---

# A bond portfolio's loss from a rise in yields is about its duration times the change in yield
## Idea

A fixed-rate bond's price falls when market yields rise. To a first approximation the percentage price change equals minus
the bond's (modified) duration times the change in yield: a portfolio with a duration of 6 years loses about 6% for each
1 percentage point rise. Duration is roughly the weighted average time to the cash flows, so long maturities and low
coupons mean high duration. Mortgage-backed securities lengthen when rates rise, because fewer borrowers prepay.

Working backwards gives a check that needs no portfolio detail: an observed loss divided by the yield change is the
duration the portfolio behaved as if it had.

## Evidence from the Brain's data: banks' held-to-maturity securities at the end of 2022

The 10-year Treasury yields sealed in the FB64 and FB63.1 decision records (FRED DGS10, last observation before each
decision): 2021-06-30 1.49%, 2021-12-31 1.52%, 2022-03-31 2.35%, 2022-09-30 3.76%, 2023-03-31 3.55%, 2023-09-29 4.59%. The end-2022 value is not among them, so the yield change since the end of 2021 is bracketed by the
September 2022 and March 2023 observations.

| Bank | HTM amortised cost | HTM fair value | Price change | Implied duration (10-year yield change) | Unrealised loss / equity |
|---|---|---|---|---|---|
| [[SVB Financial Group (SIVB)]] | $91.33bn | $76.17bn | -16.6% | 7.4 to 8.2 years | -94.7% |
| [[JPMorgan Chase & Co (JPM)]] | $425.31bn | $388.65bn | -8.6% | 3.8 to 4.2 years | -12.5% |
| [[Bank Of America Corp (BAC)]] | $632.83bn | $524.27bn | -17.2% | 7.7 to 8.5 years | -39.7% |
| [[Wells Fargo & Company (WFC)]] | $297.06bn | $255.52bn | -14.0% | 6.2 to 6.9 years | -23.0% |
| [[Citigroup Inc (C)]] | $268.86bn | $243.65bn | -9.4% | 4.2 to 4.6 years | -12.5% |
| [[US Bancorp (USB)]] | $88.74bn | $77.87bn | -12.2% | 5.5 to 6.0 years | -21.4% |
| [[PNC Financial Services Group, Inc. (PNC)]] | $95.17bn | $90.28bn | -5.1% | 2.3 to 2.5 years | -10.7% |

SVB Financial's and Bank of America's held-to-maturity books lost a similar share of their value; at roughly the 2.0 to
2.2 point rise in the 10-year yield, both behaved like portfolios with a duration of about 7 to 8 years. The difference
that mattered was the last column: the size of the loss against equity, and whether depositors stayed (SVB failed on
10 March 2023; see [[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]]).

SVB's 2022 10-K splits its held-to-maturity book by contractual maturity (carrying amounts):

| Maturity | Carrying amount |
|---|---|
| within 1 year | $69.0m |
| 1 to 5 years | $736.0m |
| 5 to 10 years | $4.48bn |
| after 10 years | $86.04bn |

94.2% of it matures after ten years, the high-duration end.

## Pitfalls

- The implied duration uses the 10-year Treasury; mortgage-backed securities track mortgage rates and spreads, so treat it as
  an approximation, not a measurement of the portfolio.
- Held-to-maturity accounting keeps these losses out of earnings and regulatory capital (for most banks); they are real
  economic losses if the securities must be sold.
- Convexity makes the duration rule less accurate for large yield moves.

## Sources

- SEC companyfacts (`data/fb68/sec/`): held-to-maturity amortised cost and fair value, maturity buckets
- SVB closure date: FDIC, Failed Bank List, Silicon Valley Bank (fdic.gov/resources/resolutions/bank-failures/failed-bank-list/silicon-valley.html)
- 10-year Treasury yields: FRED series DGS10 as sealed in `data/fb64/cases/*/decision/decision.json` and `data/fb631/cases/*/decision/decision.json`

## Related

[[Banks are analysed through net interest income, credit losses and capital, not revenue and margins]] · [[Interest-rate changes reach every sector through a different channel]] · [[The yield curve inverted before each recession since 2000, and the date of a recession is known only months later]]
