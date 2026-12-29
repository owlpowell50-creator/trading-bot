---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 727
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

727 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 333 | 247/333 | 52/77 | 54/96 | 2.7% |
| company / one week | 260 | 167/260 | 32/71 | 32/76 | 6.1% |
| fund / next session | 361 | 292/361 | 0/0 | 48/94 | — |
| fund / one week | 272 | 148/272 | 0/0 | 38/76 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- fund / next session: the text's direction matched the price 48 of 94 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the text's direction matched the price 38 of 76 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
