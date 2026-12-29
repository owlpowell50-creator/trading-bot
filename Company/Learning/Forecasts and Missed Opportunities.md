---
type: forecasts
categories:
  - "[[Research]]"
updated: 2026-12-29
tags:
  - financial-brain-39
  - learning
---

# Forecasts and Missed Opportunities

## The skill pack's time machine

Registered forecasts: 184; scored: 173 (a verdict needs 30). worse than the base rates.

| Forecast P(target first) | Forecasts | Mean forecast | Observed target first |
|---|---|---|---|
| 0.00-0.25 | 119 | 0.12 | 0.08 |
| 0.25-0.30 | 31 | 0.28 | 0.19 |
| 0.30-0.35 | 17 | 0.33 | 0.00 |
| 0.35-0.40 | 6 | 0.37 | 0.17 |

Brier score 0.5154 (base-rate reference 0.5065), log loss 0.8977.

## Skipped candidates

Replayed: 190; with an outcome: 187; skipped average -0.308R (95% range [-0.465, -0.152]) vs taken 0.4R over 2 trades. too few outcomes to judge the filter.

Each skipped candidate is replayed from the open of the bar after its decision with the same stop and target, flat at 15:55, on IEX 5-minute bars. A skip is judged against the rule that made it, not against what happened next.

| Skip reason | Candidates | Average R if taken |
|---|---|---|
| news | 18 | +0.20 |
| time machine | 169 | -0.36 |

## Long-term bot

No return forecasts were registered before 4 Dec 2026: forecast evaluation is unavailable. Holdings theses are judged at the next month-end signal from the account's own fills.
