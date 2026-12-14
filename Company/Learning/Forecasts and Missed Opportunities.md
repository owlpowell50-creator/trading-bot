---
type: forecasts
categories:
  - "[[Research]]"
updated: 2026-12-11
tags:
  - financial-brain-39
  - learning
---

# Forecasts and Missed Opportunities

## The skill pack's time machine

Registered forecasts: 137; scored: 119 (a verdict needs 30). worse than the base rates.

| Forecast P(target first) | Forecasts | Mean forecast | Observed target first |
|---|---|---|---|
| 0.00-0.25 | 91 | 0.11 | 0.08 |
| 0.25-0.30 | 15 | 0.28 | 0.33 |
| 0.30-0.35 | 11 | 0.33 | 0.00 |
| 0.35-0.40 | 2 | 0.38 | 0.50 |

Brier score 0.5311 (base-rate reference 0.5291), log loss 0.896.

## Skipped candidates

Replayed: 132; with an outcome: 132; skipped average -0.256R (95% range [-0.443, -0.069]) vs taken 0.4R over 2 trades. too few outcomes to judge the filter.

Each skipped candidate is replayed from the open of the bar after its decision with the same stop and target, flat at 15:55, on IEX 5-minute bars. A skip is judged against the rule that made it, not against what happened next.

| Skip reason | Candidates | Average R if taken |
|---|---|---|
| news | 15 | +0.23 |
| time machine | 117 | -0.32 |

## Long-term bot

No return forecasts were registered before 4 Dec 2026: forecast evaluation is unavailable. Holdings theses are judged at the next month-end signal from the account's own fills.
