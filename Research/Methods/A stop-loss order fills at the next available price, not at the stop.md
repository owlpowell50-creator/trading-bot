---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/trading
  - method
sources:
  - data/fb64/cases/*/results/simulation.json
---

# A stop-loss order fills at the next available price, not at the stop
## Idea

A stop-loss is an instruction to sell at market once the price trades at or below a level. If the price opens below the
stop (after news overnight or over a weekend), the sale fills at that lower open, not at the stop. The planned loss is the
distance to the stop; the realised loss can be much larger. FB63.1's execution rule models this: the exit price is the
lower of the session's open and the stop, minus 10 basis points of cost.

Position sizing has its own trap: rounding the share count up can push the planned risk over the limit. The FB46 risk
officer rejected five FB64 candidate orders for risk of a few cents over $500 (the stop-rounding defect, fixed by BOT 3 in
cio-631.1, `tools/fb631/v2.py`, merged into main on 6 Dec 2026; FB64's records stay on the frozen cio-631).

## Evidence from the Brain's data (FB63.1 and FB64 candidate orders that hit their stop)

61 candidate orders were stopped out; 9 filled more than 0.15% below the stop (the cost alone is 0.10%).
The largest gaps:

| Case | Exit day | Fill vs stop |
|---|---|---|
| FB64-B-2019-12-31-XLK | 2020-02-26 | -9.6% |
| FB631-2023-09-29-S4 | 2023-10-03 | -5.5% |
| FB631-2024-09-30-S2 | 2025-02-28 | -5.5% |
| FB631-2024-09-30-S4 | 2025-03-04 | -3.6% |
| FB64-B-2019-12-31-XLV | 2020-03-16 | -2.7% |
| FB64-A-2017-03-31-XLY | 2017-06-13 | -2.0% |

These are derived figures from BOT 3's simulation records (no raw price is stored in the repo).

## Sources

- `tools/fb631/strategy.trade` (the written execution rule); `data/fb64/cases/*/results/simulation.json`
- FB64 risk vetoes: `state/fb68/rejections.json`

## Related

[[Why FB64 approved no investments]] · [[A big one-day move confirmed by a second source is news, not a data error]]
