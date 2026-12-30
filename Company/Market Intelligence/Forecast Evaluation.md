---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 749
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

749 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 355 | 262/355 | 52/77 | 58/103 | 2.7% |
| company / one week | 310 | 217/310 | 36/76 | 36/90 | 5.6% |
| fund / next session | 391 | 322/391 | 0/0 | 55/104 | — |
| fund / one week | 328 | 204/328 | 0/0 | 46/91 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- fund / next session: the text's direction matched the price 55 of 104 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the text's direction matched the price 46 of 91 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
