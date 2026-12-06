---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/derivatives
  - method
  - sector/utilities
sources:
  - data/fb68/sec
---

# Derivative gains and losses are hedging results, so they are read beside the exposure they offset
## Idea

Companies use derivatives (swaps, forwards, futures, options) mostly to offset an exposure they already have: a utility
fixes the price of the fuel and power it buys, an insurer hedges its bond portfolio, a manufacturer hedges commodity
inputs and currencies. The derivative's gain or loss is only half of the picture; the other half is the change in the
cost or value it protects. A gain on a fuel hedge comes with a higher fuel bill.

Accounting decides where the result appears. Designated cash-flow hedges park the result in other comprehensive income
until the hedged item hits earnings; fair-value hedges and undesignated derivatives run through earnings at once, so
earnings jump with market prices while the business has not changed. Research therefore asks three questions: what is
hedged, which accounting applies, and is the derivative line large against earnings.

## Evidence from the Brain's data: derivative gains (losses) recognised in income, fiscal years

| Company | Concept | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|---|
| [[American Electric Power Co Inc (AEP)]] | GainLossOnDerivativeInstrumentsNetPretax | $136.0m | $291.3m | $125.0m | $116.9m | $324.0m | $693.7m | -$323.0m | $151.0m | $478.0m |
| [[Dominion Energy, Inc (D)]] | DerivativeGainLossOnDerivativeNet | -$45.0m | -$26.0m | -$26.0m | — | — | — | — | — | — |
| [[Progressive Corp (PGR)]] | DerivativeGainLossOnDerivativeNet | $0 | $0 | $0 | $1.4m | $0 | $0 | — | — | — |
| [[Exxon Mobil Corp (XOM)]] | GainLossOnDerivativeInstrumentsNetPretax | -$99.0m | — | — | — | — | — | — | — | — |

The largest one-year swing in the table: AEP went from $693.7m in 2022 to -$323.0m in 2023.
Many companies file this line only in some years, or under a different concept, so blanks are common. A hedge result is
not an operating result of the year, which is why analysts exclude undesignated hedge results from "adjusted" earnings
and why the Brain treats the line as an explanation, not as evidence of profitability.

## Derivative positions on the balance sheet (latest 10-K)

| Company | Date | Derivative assets | Derivative liabilities | Equity |
|---|---|---|---|---|
| [[JPMorgan Chase & Co (JPM)]] | 2025-12-31 | $57.78bn | $46.33bn | $362.44bn |
| [[Citigroup Inc (C)]] | 2025-12-31 | $55.43bn | $58.21bn | $212.29bn |
| [[Wells Fargo & Company (WFC)]] | 2025-12-31 | $21.81bn | $13.62bn | $181.12bn |
| [[Caterpillar Inc (CAT)]] | 2021-12-31 | $342.0m | $130.0m | $16.52bn |
| [[Chevron Corp (CVX)]] | 2020-12-31 | $74.0m | $173.0m | $131.69bn |
| [[Intel Corp (INTC)]] | 2021-12-25 | $1.43bn | $392.0m | $95.39bn |

Balance-sheet derivative values are shown after netting agreements and collateral, so a dealer bank's are a small
fraction of the notional amounts it has traded; neither figure is a measure of risk on its own.

## Pitfalls

- A derivative gain is not free income: look for the offsetting cost or value change.
- Some companies file the hedge result under a different concept each year; check the concept before comparing years.
- Notional amounts overstate exposure; fair values after netting understate gross positions.

## Sources

- SEC companyfacts (`data/fb68/sec/`), concepts named in the table

## Related

[[Utility leverage is judged against the rate base and cash flow, not against industrial companies]] · [[Insurers are analysed through underwriting results and reserves, not margins on revenue]] · [[An oil producer's cash flow follows the commodity price, so leverage is tested at low prices]]
