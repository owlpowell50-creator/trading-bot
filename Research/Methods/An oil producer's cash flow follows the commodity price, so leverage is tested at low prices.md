---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/commodities
  - method
  - sector/energy
sources:
  - data/fb68/sec
---

# An oil producer's cash flow follows the commodity price, so leverage is tested at low prices
## Idea

An oil and gas producer sells at a world price it does not set. Its operating cash flow rises and falls with that price,
while its spending to replace depleting reserves continues. A balance sheet that looks safe at high prices can be strained
at low ones, so debt is judged against cash flow in a bad year, not an average one.

## Evidence from the Brain's data: operating cash flow by year

| Company | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| [[Exxon Mobil Corp (XOM)]] | $30.34bn | $22.08bn | $30.07bn | $36.01bn | $29.72bn | $14.67bn | $48.13bn | $76.80bn | $55.37bn | $55.02bn | $51.97bn |
| [[Chevron Corp (CVX)]] | $19.46bn | $12.69bn | $20.34bn | $30.62bn | $27.31bn | $10.58bn | $29.19bn | $49.60bn | $35.61bn | $31.49bn | $33.94bn |
| [[Conocophillips (COP)]] | $7.57bn | $4.40bn | $7.08bn | $12.93bn | $11.10bn | $4.80bn | $17.00bn | $28.31bn | $19.96bn | $20.12bn | $19.80bn |

Operating cash flow fell by about half or more from 2019 to 2020 at all three, then tripled into 2022. Leverage measured in
2022 and leverage measured in 2020 describe the same companies very differently.

## How the Brain computes it

`metrics.py` profile ENERGY_PRODUCER (SIC 1300-1389, 2910-2911): margins, leverage, capital intensity and payout. The oil
majors file no operating income line, so EBIT is pre-tax income plus interest expense (stated in each metric's formula).

## Pitfalls

- Commodity hedges flow through revenue for some producers, which is why total revenue can be below contract revenue
  (see [[Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income]]).
- Reserve replacement and depletion are not in XBRL in a comparable form.

## Sources

- SEC companyfacts (`data/fb68/sec/`)

## Related

[[Energy sector research]] · [[Materials sector research]]
