---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 665
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

665 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 320 | 234/320 | 51/76 | 52/93 | 2.7% |
| company / one week | 246 | 154/246 | 31/68 | 32/72 | 6.1% |
| fund / next session | 335 | 266/335 | 0/0 | 47/93 | — |
| fund / one week | 256 | 132/256 | 0/0 | 36/71 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- fund / next session: the text's direction matched the price 47 of 93 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the text's direction matched the price 36 of 71 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
