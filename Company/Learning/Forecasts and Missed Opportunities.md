---
type: forecasts
categories:
  - "[[Research]]"
updated: 2026-12-10
tags:
  - financial-brain-39
  - learning
---

# Forecasts and Missed Opportunities

## The skill pack's time machine

Registered forecasts: 119; scored: 118 (a verdict needs 30). worse than the base rates.

| Forecast P(target first) | Forecasts | Mean forecast | Observed target first |
|---|---|---|---|
| 0.00-0.25 | 90 | 0.11 | 0.08 |
| 0.25-0.30 | 15 | 0.28 | 0.33 |
| 0.30-0.35 | 11 | 0.33 | 0.00 |
| 0.35-0.40 | 2 | 0.38 | 0.50 |

Brier score 0.5317 (base-rate reference 0.5316), log loss 0.897.

## Skipped candidates

Replayed: 129; with an outcome: 129; skipped average -0.239R (95% range [-0.429, -0.048]) vs taken 0.4R over 2 trades. too few outcomes to judge the filter.

Each skipped candidate is replayed from the open of the bar after its decision with the same stop and target, flat at 15:55, on IEX 5-minute bars. A skip is judged against the rule that made it, not against what happened next.

| Skip reason | Candidates | Average R if taken |
|---|---|---|
| news | 13 | +0.42 |
| time machine | 116 | -0.31 |

## Long-term bot

No return forecasts were registered before 4 Dec 2026: forecast evaluation is unavailable. Holdings theses are judged at the next month-end signal from the account's own fills.
