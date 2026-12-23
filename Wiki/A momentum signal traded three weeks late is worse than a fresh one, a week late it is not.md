---
categories:
  - "[[Evergreen]]"
created: 2026-12-23
source: "Research desk 2026-12-23, ledger H-103; data.build_series() 1997-06-20 to 2026-12-23; live CORE config (vol cap 22.3%, max 80% per asset, 10% band, 10 bp)"
tags:
  - evergreen
---

# A momentum signal traded three weeks late is worse than a fresh one, a week late it is not

## Idea

When the long-term bot misses its month-end rebalance and trades days later, it can either trade the stale month-end ranking or rank again on the latest close. On 22 Dec 2026 it traded the 30 Nov signal 15 trading days late.

The research desk replayed CORE from 1997 to 2026, delaying every rebalance by k trading days in both versions (test [[H-103]], 23 Dec 2026). Sharpe ratio over T-bills, full period:

| Delay (trading days) | Stale month-end signal | Fresh signal |
|---|---|---|
| 0 (on time) | 0.738 | — |
| 5 | 0.709 | 0.703 |
| 10 | 0.653 | 0.715 |
| 11-14 | 0.62-0.66 | 0.65-0.67 (worse in the second half every time) |
| 15 | 0.636 | 0.812 |
| 16-19 | 0.62-0.68 | 0.79-0.88 |

- **A week late:** the stale signal is as good as a fresh one. There is no reason to re-rank.
- **Three weeks late (15+ days):** the stale signal is clearly worse. It wins in neither half, the last 30%, or at double costs. By then the fresh ranking is close to an early copy of the next month-end signal, while the stale one is almost two months old by the end of its holding period.
- **Between 10 and 14 days:** mixed. Fresh is better before 2012 and worse after.
- **Delay itself costs money:** every delayed version, stale or fresh up to 14 days, has a lower Sharpe than trading on time (0.738).

This was 3 pre-registered delays plus 9 looked at afterwards, so the size of the gain is optimistic ([[A rule picked from many tests will do worse live]]). The jump at 15 days fits the story, but is not smooth.

## Why it matters

A missed rebalance is a choice, not a default. Trading a month-old ranking is the worst option tested. What to do when a signal is late is the owner's call: the desk only measures the options. On 22 Dec it happened not to matter, because a fresh ranking would have picked the same three holdings ([[16 - Bot Brain]] preview). It matters most for the long missed runs described in [[Scheduled cloud jobs can start an hour late]].

## Related

- [[Scheduled cloud jobs can start an hour late]]
- [[A rule picked from many tests will do worse live]]
- [[A decision made at the close cannot trade at that close]]
- [[18 - Long-Term Research]]
