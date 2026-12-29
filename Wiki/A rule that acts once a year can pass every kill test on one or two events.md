---
categories:
  - "[[Evergreen]]"
created: 2026-12-29
source: "Research desk 29 Dec 2026, test of H-107 (January skip for CORE) on data/history.csv, 30 May 1997 to 29 Dec 2026"
tags:
  - evergreen
---

# A rule that acts once a year can pass every kill test on one or two events

## Idea

The kill tests compare Sharpe ratios over whole periods: both halves, the last 30%, double costs. A rule that changes the portfolio only once a year can pass all of them even when only one or two years carry the result. Every period that contains the lucky year passes, and the years where the rule changed nothing add nothing against it.

[[H-107]] is the example. It skips CORE's December rebalance. On 29 Dec 2026 it beat CORE in all six tests written down before the run:

| Sharpe over T-bills | CORE | Skip |
|---|---|---|
| Full period | 0.749 | 0.778 |
| First half | 0.826 | 0.838 |
| Second half | 0.668 | 0.717 |
| Last 30% | 0.702 | 0.781 |
| Double costs | 0.705 | 0.736 |

The detail shows how thin that is:
- The picks differed in only 13 of 29 Januaries. Skipping won 10 and lost 3.
- January 2019 alone, the month after the late-2018 sell-off, was worth +6.8 points.
- Without that one month, the yearly return gain falls from 0.34 to 0.09 point.

## Why it matters

For calendar and once-a-year rules, a pass on the standard tests is not enough. Before reading the result, count the events where the rule actually changed something, and check what is left after removing the best one. Ten wins out of 13 is about a 5% chance under pure luck (one-sided sign test). That is weak evidence for a rule chosen from two variants after reading about January reversals. Such a rule stays *testing* until more years arrive, and only the owner adopts rules.

## Related

- [[A small sample cannot tell skill from luck]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[A rule picked from many tests will do worse live]]
- [[Published calendar effects in SPY are too weak to beat holding it]]
- [[Buffers that slow CORE's entries or exits have not beaten its plain month-end picks]]
