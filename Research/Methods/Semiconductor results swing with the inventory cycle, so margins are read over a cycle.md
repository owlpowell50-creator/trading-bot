---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/industry
  - method
  - sector/information-technology
sources:
  - data/fb68/sec
---

# Semiconductor results swing with the inventory cycle, so margins are read over a cycle
## Idea

Chip demand moves in cycles: customers build inventory when supply is short and stop ordering when they have too much.
Memory makers sell a near-commodity and feel it most; their gross margin can go negative at the bottom. Designers with a
dominant product feel it less. A single year's margin therefore says little: read margins across a full cycle, look at
inventory days for the turn, and remember that capital spending (for manufacturers) is committed years ahead.

## Evidence from the Brain's data: gross margin by fiscal year

| Company | FY2019 | FY2020 | FY2021 | FY2022 | FY2023 | FY2024 | FY2025 | FY2026 |
|---|---|---|---|---|---|---|---|---|
| [[Nvidia Corp (NVDA)]] | 61.2% | 62.0% | 62.3% | 64.9% | 56.9% | 72.7% | 75.0% | 71.1% |
| [[Intel Corp (INTC)]] | 61.7% | 58.6% | 56.0% | 55.4% | 42.6% | 40.0% | 32.7% | 34.8% |
| [[Advanced Micro Devices Inc (AMD)]] | 37.8% | 42.6% | 44.5% | 48.2% | 44.9% | 46.1% | 49.4% | 49.5% |
| [[Micron Technology Inc (MU)]] | 45.7% | 30.6% | 37.6% | 45.2% | -9.1% | 22.4% | 39.8% | 80.7% |

Micron's gross margin went from about 45% to below zero within one fiscal year; Intel's fell by about half over six
years as it moved into manufacturing for others; NVIDIA's rose with data-centre demand. Fiscal years end in different
months (Micron in late August or early September, NVIDIA in late January), so compare cycles, not calendar years.

## How the Brain computes it

`metrics.py` families `margins`, `rnd`, `capital_intensity`, `working_capital` for SIC 3674: gross margin (gross profit,
or revenue minus cost of revenue), R&D / revenue, capex / revenue, inventory days.

## Sources

- SEC companyfacts (`data/fb68/sec/`)

## Related

[[Information Technology sector research]] · [[Order backlog and working capital show an industrial cycle before revenue does]]
