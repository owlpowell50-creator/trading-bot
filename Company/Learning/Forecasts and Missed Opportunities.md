---
type: forecasts
categories:
  - "[[Research]]"
updated: 2026-12-31
tags:
  - financial-brain-39
  - learning
---

# Forecasts and Missed Opportunities

## The skill pack's time machine

Registered forecasts: 205; scored: 202 (a verdict needs 30). worse than the base rates.

| Forecast P(target first) | Forecasts | Mean forecast | Observed target first |
|---|---|---|---|
| 0.00-0.25 | 125 | 0.13 | 0.09 |
| 0.25-0.30 | 43 | 0.28 | 0.14 |
| 0.30-0.35 | 25 | 0.32 | 0.00 |
| 0.35-0.40 | 8 | 0.37 | 0.25 |
| 0.40-1.00 | 1 | 0.40 | 0.00 |

Brier score 0.5016 (base-rate reference 0.488), log loss 0.9214.

## Skipped candidates

Replayed: 222; with an outcome: 219; skipped average -0.345R (95% range [-0.487, -0.202]) vs taken 0.4R over 2 trades. too few outcomes to judge the filter.

Each skipped candidate is replayed from the open of the bar after its decision with the same stop and target, flat at 15:55, on IEX 5-minute bars. A skip is judged against the rule that made it, not against what happened next.

| Skip reason | Candidates | Average R if taken |
|---|---|---|
| news | 22 | +0.10 |
| time machine | 197 | -0.39 |

## Long-term bot

No return forecasts were registered before 4 Dec 2026: forecast evaluation is unavailable. Holdings theses are judged at the next month-end signal from the account's own fills.
