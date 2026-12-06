---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/corporate-finance
  - method
  - sector/industrials
sources:
  - data/fb68/sec
---

# Order backlog and working capital show an industrial cycle before revenue does
## Idea

Machinery makers sell to customers who order months ahead. Orders and backlog turn before revenue does, and inventory
builds when the factories keep producing into a slowdown. Reading the cycle means watching backlog and working capital,
not only revenue.

## A definitional trap

The standard XBRL backlog figure is the remaining performance obligation (`RevenueRemainingPerformanceObligation`, ASC 606):
contracted revenue not yet recognised. It is **not** the order backlog companies quote. Deere's figure in the table is small
because dealer orders are not performance obligations until shipped; Honeywell's includes long service contracts.
Compare a company's RPO with itself over time, never with another company's quoted backlog.

## Evidence from the Brain's data

| Company | Fiscal year end | Revenue | Remaining performance obligations | Inventory days |
|---|---|---|---|---|
| [[Caterpillar Inc (CAT)]] | 2020-12-31 | $41.75bn | $5.70bn | 143 |
| [[Caterpillar Inc (CAT)]] | 2021-12-31 | $50.97bn | $6.40bn | 144 |
| [[Caterpillar Inc (CAT)]] | 2022-12-31 | $59.43bn | $12.20bn | 144 |
| [[Caterpillar Inc (CAT)]] | 2023-12-31 | $67.06bn | $12.50bn | 141 |
| [[Caterpillar Inc (CAT)]] | 2024-12-31 | $64.81bn | $15.20bn | 153 |
| [[Caterpillar Inc (CAT)]] | 2025-12-31 | $67.59bn | $30.10bn | 148 |
| [[Deere & Co (DE)]] | 2020-11-01 | $35.54bn | $912.0m | n/a |
| [[Deere & Co (DE)]] | 2021-10-31 | $44.02bn | $1.06bn | n/a |
| [[Deere & Co (DE)]] | 2022-10-30 | $52.58bn | $1.22bn | n/a |
| [[Deere & Co (DE)]] | 2023-10-29 | $61.25bn | $1.49bn | n/a |
| [[Deere & Co (DE)]] | 2024-10-27 | $51.72bn | $1.75bn | n/a |
| [[Deere & Co (DE)]] | 2025-11-02 | $45.68bn | $1.81bn | n/a |
| [[Honeywell International Inc (HON)]] | 2020-12-31 | $32.64bn | $26.38bn | 74 |
| [[Honeywell International Inc (HON)]] | 2021-12-31 | $34.39bn | $27.68bn | 85 |
| [[Honeywell International Inc (HON)]] | 2022-12-31 | $35.47bn | $29.56bn | 90 |
| [[Honeywell International Inc (HON)]] | 2023-12-31 | $33.01bn | $31.78bn | 109 |
| [[Honeywell International Inc (HON)]] | 2024-12-31 | $34.72bn | $35.28bn | 101 |
| [[Honeywell International Inc (HON)]] | 2025-12-31 | $37.44bn | $37.48bn | 95 |

## How the Brain computes it

`metrics.py` profile INDUSTRIAL: margins, growth, leverage, working capital (inventory days, receivable days, RPO) and
capital intensity.

## Sources

- SEC companyfacts (`data/fb68/sec/`); ASC 606 remaining performance obligation disclosure

## Related

[[Industrials sector research]] · [[Semiconductor results swing with the inventory cycle, so margins are read over a cycle]]
