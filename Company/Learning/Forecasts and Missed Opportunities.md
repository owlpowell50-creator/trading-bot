---
type: forecasts
categories:
  - "[[Research]]"
updated: 2026-12-23
tags:
  - financial-brain-39
  - learning
---

# Forecasts and Missed Opportunities

## The skill pack's time machine

Registered forecasts: 173; scored: 160 (a verdict needs 30). worse than the base rates.

| Forecast P(target first) | Forecasts | Mean forecast | Observed target first |
|---|---|---|---|
| 0.00-0.25 | 112 | 0.12 | 0.07 |
| 0.25-0.30 | 28 | 0.28 | 0.21 |
| 0.30-0.35 | 16 | 0.33 | 0.00 |
| 0.35-0.40 | 4 | 0.37 | 0.25 |

Brier score 0.5067 (base-rate reference 0.498), log loss 0.8905.

## Skipped candidates

Replayed: 176; with an outcome: 173; skipped average -0.321R (95% range [-0.482, -0.16]) vs taken 0.4R over 2 trades. too few outcomes to judge the filter.

Each skipped candidate is replayed from the open of the bar after its decision with the same stop and target, flat at 15:55, on IEX 5-minute bars. A skip is judged against the rule that made it, not against what happened next.

| Skip reason | Candidates | Average R if taken |
|---|---|---|
| news | 16 | +0.35 |
| time machine | 157 | -0.39 |

## Long-term bot

No return forecasts were registered before 4 Dec 2026: forecast evaluation is unavailable. Holdings theses are judged at the next month-end signal from the account's own fills.
