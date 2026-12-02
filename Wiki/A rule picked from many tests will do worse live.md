---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "17 - Day Trader Research.md, state/orb_research.json, Evolution/05 - Research Findings.md"
tags:
  - evergreen
---

# A rule picked from many tests will do worse live

## Idea

Before the live day-trading rule was adopted, 57 variants of the opening-range rule (targets, filters, combinations, exits, other ETFs) were tested on the same 2016-2026 history. When the best of many variants is picked, part of its result is luck that will not repeat. The research note says it plainly: expect live results somewhat below the backtest's +0.084R per trade.

The survival ecosystem (December 2026) showed the same thing at scale. Of 16,391 simulated bots, the 20 best-looking ones picked with data up to 2016 made a median +12.2% a year before 2017 and +6.5% a year from 2017 to 2026, against +14.4% for the S&P 500 fund. Once all 16,391 tries were counted, none passed the deflated Sharpe bar. See [[05 - Research Findings]].

## Why it matters

Live results should be compared with a lowered expectation, not with the best backtest number. Every idea in the ledger should say how many variants were tried, so the luck in the winner can be estimated (a "deflated" result).

## Related

- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
