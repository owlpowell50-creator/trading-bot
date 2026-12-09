---
type: forecasts
categories:
  - "[[Research]]"
updated: 2026-12-09
tags:
  - financial-brain-39
  - learning
---

# Forecasts and Missed Opportunities

## The skill pack's time machine

Registered forecasts: 118; scored: 107 (a verdict needs 30). not distinguishable from the base rates (Brier 0.540 vs 0.543, bootstrap p 0.47).

| Forecast P(target first) | Forecasts | Mean forecast | Observed target first |
|---|---|---|---|
| 0.00-0.25 | 83 | 0.11 | 0.08 |
| 0.25-0.30 | 14 | 0.28 | 0.36 |
| 0.30-0.35 | 8 | 0.33 | 0.00 |
| 0.35-0.40 | 2 | 0.38 | 0.50 |

Brier score 0.5404 (base-rate reference 0.5428), log loss 0.9128.

## Skipped candidates

Replayed: 117; with an outcome: 117; skipped average -0.201R (95% range [-0.407, 0.005]) vs taken 0.4R over 2 trades. too few outcomes to judge the filter.

Each skipped candidate is replayed from the open of the bar after its decision with the same stop and target, flat at 15:55, on IEX 5-minute bars. A skip is judged against the rule that made it, not against what happened next.

| Skip reason | Candidates | Average R if taken |
|---|---|---|
| news | 12 | +0.43 |
| time machine | 105 | -0.27 |

## Long-term bot

No return forecasts were registered before 4 Dec 2026: forecast evaluation is unavailable. Holdings theses are judged at the next month-end signal from the account's own fills.
