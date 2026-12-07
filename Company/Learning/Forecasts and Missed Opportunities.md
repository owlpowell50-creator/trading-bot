---
type: forecasts
categories:
  - "[[Research]]"
updated: 2026-12-07
tags:
  - financial-brain-39
  - learning
---

# Forecasts and Missed Opportunities

## The skill pack's time machine

Registered forecasts: 107; scored: 97 (a verdict needs 30). not distinguishable from the base rates (Brier 0.539 vs 0.553, bootstrap p 0.35).

| Forecast P(target first) | Forecasts | Mean forecast | Observed target first |
|---|---|---|---|
| 0.00-0.25 | 77 | 0.11 | 0.09 |
| 0.25-0.30 | 12 | 0.27 | 0.42 |
| 0.30-0.35 | 7 | 0.33 | 0.00 |
| 0.35-0.40 | 1 | 0.39 | 1.00 |

Brier score 0.5387 (base-rate reference 0.5527), log loss 0.9097.

## Skipped candidates

Replayed: 106; with an outcome: 106; skipped average -0.147R (95% range [-0.37, 0.076]) vs taken 0.4R over 2 trades. too few outcomes to judge the filter.

Each skipped candidate is replayed from the open of the bar after its decision with the same stop and target, flat at 15:55, on IEX 5-minute bars. A skip is judged against the rule that made it, not against what happened next.

| Skip reason | Candidates | Average R if taken |
|---|---|---|
| news | 11 | +0.56 |
| time machine | 95 | -0.23 |

## Long-term bot

No return forecasts were registered before 4 Dec 2026: forecast evaluation is unavailable. Holdings theses are judged at the next month-end signal from the account's own fills.
