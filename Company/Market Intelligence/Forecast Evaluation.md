---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 436
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

436 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 200 | 136/200 | 36/51 | 37/63 | 2.7% |
| company / one week | 143 | 82/143 | 16/35 | 23/43 | 6.3% |
| fund / next session | 212 | 171/212 | 0/0 | 33/62 | — |
| fund / one week | 157 | 74/157 | 0/0 | 21/40 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- company / one week: the text's direction matched the price 23 of 43 times, no better than a coin: propose showing headline direction as context only for this group
- fund / next session: the text's direction matched the price 33 of 62 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the volatility band held only 74 of 157 outcomes (47%, expected about 68%): it is too narrow here; propose a longer or stress-weighted volatility window, tested on the next 20 outcomes
- fund / one week: the text's direction matched the price 21 of 40 times, no better than a coin: propose showing headline direction as context only for this group

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
