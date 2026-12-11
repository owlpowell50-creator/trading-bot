---
type: forecast-evaluation
categories:
  - "[[Research]]"
assessments: 359
tags:
  - market-intelligence
  - financial-brain-43
---

# Forecast Evaluation

359 assessments recorded in `state/news/assessments.jsonl` (hash-chained; the original scenario is never rewritten). An outcome is added once each horizon has passed.

| Instrument kind / horizon | Outcomes | Inside the volatility band | Inside bear-bull | Direction as hinted | Median error vs base |
|---|---|---|---|---|---|
| company / next session | 157 | 110/157 | 29/40 | 26/48 | 2.4% |
| company / one week | 83 | 48/83 | 3/8 | 11/25 | 8.0% |
| fund / next session | 171 | 141/171 | 0/0 | 25/46 | — |
| fund / one week | 94 | 31/94 | 0/0 | 14/23 | — |

A one-standard-deviation band should contain roughly two outcomes in three if it is honest; far more means it is too wide, far fewer means too narrow. With few outcomes, none of these rates means much yet.

## Lessons proposed

- company / next session: the text's direction matched the price 26 of 48 times, no better than a coin: propose showing headline direction as context only for this group
- fund / next session: the text's direction matched the price 25 of 46 times, no better than a coin: propose showing headline direction as context only for this group
- fund / one week: the volatility band held only 31 of 94 outcomes (33%, expected about 68%): it is too narrow here; propose a longer or stress-weighted volatility window, tested on the next 20 outcomes

Proposals only: a change to the agent's method is tested on later outcomes before it is adopted, and the assessments it would change are never rewritten.

Related: [[00 - Daily Market Intelligence]]
