---
type: forecasts
categories:
  - "[[Research]]"
updated: 2026-12-14
tags:
  - financial-brain-39
  - learning
---

# Forecasts and Missed Opportunities

## The skill pack's time machine

Registered forecasts: 147; scored: 137 (a verdict needs 30). worse than the base rates.

| Forecast P(target first) | Forecasts | Mean forecast | Observed target first |
|---|---|---|---|
| 0.00-0.25 | 102 | 0.11 | 0.08 |
| 0.25-0.30 | 21 | 0.28 | 0.29 |
| 0.30-0.35 | 11 | 0.33 | 0.00 |
| 0.35-0.40 | 3 | 0.38 | 0.33 |

Brier score 0.5344 (base-rate reference 0.5301), log loss 0.9112.

## Skipped candidates

Replayed: 150; with an outcome: 150; skipped average -0.237R (95% range [-0.418, -0.056]) vs taken 0.4R over 2 trades. too few outcomes to judge the filter.

Each skipped candidate is replayed from the open of the bar after its decision with the same stop and target, flat at 15:55, on IEX 5-minute bars. A skip is judged against the rule that made it, not against what happened next.

| Skip reason | Candidates | Average R if taken |
|---|---|---|
| news | 16 | +0.35 |
| time machine | 134 | -0.31 |

## Long-term bot

No return forecasts were registered before 4 Dec 2026: forecast evaluation is unavailable. Holdings theses are judged at the next month-end signal from the account's own fills.
