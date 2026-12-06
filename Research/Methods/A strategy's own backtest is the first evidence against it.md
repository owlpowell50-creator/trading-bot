---
categories:
  - "[[Research]]"
type: method
generated: tools/fb68/knowledge.py (text written by BOT 2; tables computed)
tags:
  - domain/quantitative
  - method
sources:
  - state/fb68/rejections.json
---

# A strategy's own backtest is the first evidence against it
## Idea

Before an investment approach is allowed to trade, its own history, tested exactly as it would have traded and using only
trades closed before the decision day, is the first evidence for or against it. FB63 set the bar: at least 24 formation
months, a positive mean excess return over SPY, t of at least 2, and a positive mean in both halves of the record. A
record that is too short is not evidence of an edge; a record that is long enough and negative is evidence against one.

Two statistical points matter. Overlapping one-year holding periods are not independent, so counting trades overstates the
evidence; the test averages each formation month first. And a positive first half followed by a negative second half is a
warning that the edge, if it ever existed, decayed: the both-halves rule catches that.

## Evidence from the Brain's data: the CIO approach on every FB64 decision day

| Decision day | Track record as sealed |
|---|---|
| 2017-03-31 | NO VALIDATED EDGE: 0 formation months with closed trades before 2017-03-31 (minimum 24) |
| 2017-09-29 | NO VALIDATED EDGE: 5 formation months with closed trades before 2017-09-29 (minimum 24) |
| 2018-12-31 | NO VALIDATED EDGE: 21 formation months with closed trades before 2018-12-31 (minimum 24) |
| 2019-06-28 | NO VALIDATED EDGE under the pre-registered bar: 1314 cio-631 backtest trades closed before 2019-06-28 in 25 formation months (2017-03..2019-04): mean excess over SPY -3.50% per trade, t = -2.12, halve |
| 2019-12-31 | NO VALIDATED EDGE under the pre-registered bar: 1503 cio-631 backtest trades closed before 2019-12-31 in 32 formation months (2017-03..2019-11): mean excess over SPY -4.23% per trade, t = -2.32, halve |
| 2020-06-30 | NO VALIDATED EDGE under the pre-registered bar: 2308 cio-631 backtest trades closed before 2020-06-30 in 36 formation months (2017-03..2020-05): mean excess over SPY -0.85% per trade, t = -0.86, halve |
| 2020-12-31 | NO VALIDATED EDGE under the pre-registered bar: 2375 cio-631 backtest trades closed before 2020-12-31 in 43 formation months (2017-03..2020-11): mean excess over SPY -3.79% per trade, t = -2.56, halve |
| 2021-06-30 | NO VALIDATED EDGE under the pre-registered bar: 2486 cio-631 backtest trades closed before 2021-06-30 in 50 formation months (2017-03..2021-05): mean excess over SPY -5.81% per trade, t = -3.56, halve |
| 2021-12-31 | NO VALIDATED EDGE under the pre-registered bar: 2829 cio-631 backtest trades closed before 2021-12-31 in 55 formation months (2017-03..2021-11): mean excess over SPY -4.99% per trade, t = -3.26, halve |

From mid-2019 on, the record was long enough and negative every time. That is why the Brain approved no investment:
[[Why FB64 approved no investments]].

## Sources

- `tools/fb631/strategy.validated_edge`; FB64 decision records; `state/fb68/rejections.json`

## Related

[[00 - Financial Brain 64.0 100-Decision Challenge]] · [[A backtest must use the numbers as first filed]]
