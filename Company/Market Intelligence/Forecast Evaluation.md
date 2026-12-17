---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 483
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

483 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 221 | 148/221 | 41/59 | 39/67 | 2.7% |
| company / one week | 157 | 92/157 | 18/40 | 26/48 | 6.3% |
| fund / next session | 228 | 177/228 | 0/0 | 36/66 | — |
| fund / one week | 171 | 87/171 | 0/0 | 24/46 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- company / one week: the text's direction matched the price 26 of 48 times, no better than a coin: propose showing headline direction as context only for this group
- fund / next session: the text's direction matched the price 36 of 66 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the text's direction matched the price 24 of 46 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
