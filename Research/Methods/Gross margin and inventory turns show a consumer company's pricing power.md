---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/equities
  - method
  - sector/consumer-staples
sources:
  - data/fb68/sec
---

# Gross margin and inventory turns show a consumer company's pricing power
## Idea

A consumer company with pricing power holds its gross margin when its costs rise; one without it absorbs the cost or loses
volume. Inventory days show the other side: goods that sit longer are goods that will be discounted. A grocer and a
branded goods maker live at very different gross margins (about 25% against about 50% here), so compare each company with
its own history and with direct peers.

## Evidence from the Brain's data

| Company | Fiscal year end | Revenue | Gross margin | Inventory days |
|---|---|---|---|---|
| [[Walmart Inc. (WMT)]] | 2022-01-31 | $572.75bn | 25.1% | 48 |
| [[Walmart Inc. (WMT)]] | 2023-01-31 | $611.29bn | 24.1% | 45 |
| [[Walmart Inc. (WMT)]] | 2024-01-31 | $648.12bn | 24.4% | 41 |
| [[Walmart Inc. (WMT)]] | 2025-01-31 | $680.99bn | 24.9% | 40 |
| [[Walmart Inc. (WMT)]] | 2026-01-31 | $713.16bn | 24.9% | 40 |
| [[PROCTER & GAMBLE Co (PG)]] | 2022-06-30 | $80.19bn | 47.4% | 60 |
| [[PROCTER & GAMBLE Co (PG)]] | 2023-06-30 | $82.01bn | 47.9% | 60 |
| [[PROCTER & GAMBLE Co (PG)]] | 2024-06-30 | $84.04bn | 51.4% | 63 |
| [[PROCTER & GAMBLE Co (PG)]] | 2025-06-30 | $84.28bn | 51.2% | 67 |
| [[PROCTER & GAMBLE Co (PG)]] | 2026-06-30 | $87.03bn | 50.2% | 69 |
| [[Home Depot, Inc. (HD)]] | 2022-01-30 | $151.16bn | 33.6% | 80 |
| [[Home Depot, Inc. (HD)]] | 2023-01-29 | $157.40bn | 33.5% | 87 |
| [[Home Depot, Inc. (HD)]] | 2024-01-28 | $152.67bn | 33.4% | 75 |
| [[Home Depot, Inc. (HD)]] | 2025-02-02 | $159.51bn | 33.4% | 81 |
| [[Home Depot, Inc. (HD)]] | 2026-02-01 | $164.68bn | 33.3% | 86 |
| [[NIKE, Inc. (NKE)]] | 2022-05-31 | $46.71bn | 46.0% | n/a |
| [[NIKE, Inc. (NKE)]] | 2023-05-31 | $51.22bn | 43.5% | n/a |
| [[NIKE, Inc. (NKE)]] | 2024-05-31 | $51.36bn | 44.6% | n/a |
| [[NIKE, Inc. (NKE)]] | 2025-05-31 | $46.31bn | 42.7% | n/a |
| [[NIKE, Inc. (NKE)]] | 2026-05-31 | $46.40bn | 42.9% | n/a |

Walmart and Procter & Gamble file no gross profit line; the Brain computes gross margin as (revenue - cost of revenue) /
revenue and says so in the metric's formula. Nike files cost of sales under a concept the engine does not read, so its
inventory days are unavailable rather than estimated.

## Sources

- SEC companyfacts (`data/fb68/sec/`)

## Related

[[Consumer Staples sector research]] · [[Consumer Discretionary sector research]]
