---
categories:
  - "[[Evergreen]]"
created: 2026-12-24
source: "state/hypotheses.json H-104 (research desk 2026-12-24, data/history.csv via bot.data.build_series, 1997-05-30 to 2026-12-24)"
tags:
  - evergreen
---

# Weighting the last month heavily makes asset-class momentum worse, not faster

## Idea

A momentum score that gives the most recent month a large weight reacts faster, but on the long-term bot's 7 asset classes it buys noise. Over 1997-2026 it turned over twice as much and did worse than the plain 3/6/12-month average in every period tested. The plain average is not just a slow version of a better signal.

## Why it matters

On 24 Dec 2026 the desk tested Keller's 13612W score from Vigilant Asset Allocation, (12×r1 + 4×r3 + 2×r6 + r12)/4, in place of CORE's 3/6/12-month average ([[H-104]]). It used the live settings: top 3, vol cap 22.3%, at most 80% per asset, 10% band and 10 bp costs.

| Sharpe over T-bills | CORE (3/6/12) | 13612W |
|---|---|---|
| Full period | 0.750 | 0.566 |
| First half (to 12 Mar 2012) | 0.822 | 0.689 |
| Second half | 0.675 | 0.440 |
| Last 30% (from 8 Feb 2018) | 0.709 | 0.507 |
| Full period at 20 bp | 0.706 | 0.468 |

- **Turnover** went from 2.29 to 4.92 a year. The worst fall went from -17.6% to -27.3%.
- **2008:** 13612W made +5.4%, against +20.3% for CORE. It was faster and better only in 2020 (+16.6% against +10.1%).
- **A milder version** gave 1, 3, 6 and 12 months equal weight. It changed the picks in only 10% of months, and it still did worse in the second half (0.624) and the last 30% (0.664).
- **Use:** check this result before proposing any "faster" momentum score for CORE, and before reading a sharp one-month rebound as a reason to change the rule.

## Related

- [[Momentum across asset classes is the long-term bot's edge]]
- [[Macro and crash filters have not beaten the plain momentum rule]]
- [[A fast-reverting signal is only an edge if it out-earns its turnover]]
- [[A rule picked from many tests will do worse live]]
