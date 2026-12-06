---
categories:
  - "[[Research]]"
type: demonstration
generated: tools/fb68/demos.py
tags:
  - type/case-study
---

# Demo 7 - A contradiction between two research sources (Flowserve)

**Question.** Identify a contradiction between two of the Brain's research sources (Flowserve 2019 revenue)

**Method chosen by the router:** contradiction detector

**Notes the retriever returned:** [[Flowserve Corp (FLS)]] · [[Contradictions in the Brain's research]] · [[Which revenue figure is the revenue: totals, contract revenue, excise taxes and lease income]] · [[A zero in a revenue tag can hide the real revenue under another concept]] · [[A stronger dollar reaches a multinational through cash, revenue and transaction gains, each reported separately]]

## Result

| Source | Values |
|---|---|
| BOT 3 sealed fundamental table | {"revenue": 0.0, "net_income": 253668000.0, "ocf": 312741000.0} |
| FB68 metrics engine, same snapshot | {"revenue": 3944850000, "net_income": 253668000, "ocf": 312741000} |

## Independent check

resolution: ZERO_REVENUE_PICKED: BOT 3's table took the 0-valued concept; FB68 skips a zero when another concept has the figure; severity HIGH; owner BOT 3 and BOT 1 (shared concept map); the sealed decision stays as it is

## Before and after

before: nothing compared BOT 3's sealed tables with an independent reading; after: 110 tables compared, 2 differences, both explained

## Evidence still missing

an owner decision on the shared concept map

## Related

[[00 - Financial Brain 68.0 Vault Intelligence Command Center]] · [[Why FB64 approved no investments]]
