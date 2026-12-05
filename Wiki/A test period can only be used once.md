---
categories:
  - "[[Evergreen]]"
created: 2026-12-04
source: "state/learn/holdout.jsonl, state/learn/challengers.jsonl, Company/Learning/Champion vs Challenger.md"
tags:
  - evergreen
---

# A test period can only be used once

## Idea

Data kept aside to test a rule is evidence only the first time anyone looks at it with that rule family in mind. After a look, every later choice is quietly shaped by what was seen, so a second test on the same years is no longer independent. The live ORB pair rule shows the cost: it was chosen in the 27 Nov 2026 research on all of 2016-2026, so the independent risk review of 4 Dec 2026 found no untouched years left to validate it. Its record also rests on 2021-2026: Sharpe -0.24 in 2016-2020 and about 1.25 after.

The learning system therefore registers every look at a test period (including exploratory ones) in `state/learn/holdout.jsonl`, opens the test period only when a challenger has already passed validation, and cannot recommend a challenger whose test period was used before. For the live rule, acceptance criteria were written on 4 Dec 2026 for the sessions from 7 Dec 2026: new data is the only clean test left.

## Why it matters

A backtest that looks good on years already used for choosing says little. Before reading a test result, ask who has looked at those years before, and treat a reused test as a second in-sample result.

## Related

- [[A rule picked from many tests will do worse live]]
- [[A small sample cannot tell skill from luck]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[L-009]]
- [[A backtest must use the numbers as first filed]]
