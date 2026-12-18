---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 519
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

519 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 246 | 166/246 | 46/68 | 41/72 | 2.7% |
| company / one week | 173 | 103/173 | 21/45 | 28/53 | 6.3% |
| fund / next session | 256 | 190/256 | 0/0 | 36/71 | — |
| fund / one week | 186 | 94/186 | 0/0 | 26/50 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- company / one week: the text's direction matched the price 28 of 53 times, no better than a coin: propose showing headline direction as context only for this group
- fund / next session: the text's direction matched the price 36 of 71 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the text's direction matched the price 26 of 50 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
