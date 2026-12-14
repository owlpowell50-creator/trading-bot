---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "17 - Day Trader Research.md, state/orb_research.json, Evolution/05 - Research Findings.md, state/learn/challengers.jsonl, state/h051/results.json"
tags:
  - evergreen
---

# A rule picked from many tests will do worse live

## Idea

Before the live day-trading rule was adopted, 57 variants of the opening-range rule (targets, filters, combinations, exits, other ETFs) were tested on the same 2016-2026 history. When the best of many variants is picked, part of its result is luck that will not repeat. The research note says it plainly: expect live results somewhat below the backtest's +0.084R per trade.

The survival ecosystem (December 2026) showed the same thing at scale. Of 16,391 simulated bots, the 20 best-looking ones picked with data up to 2016 made a median +12.2% a year before 2017 and +6.5% a year from 2017 to 2026, against +14.4% for the S&P 500 fund. Once all 16,391 tries were counted, none passed the deflated Sharpe bar. See [[05 - Research Findings]].

The learning system's first challenger run (4 Dec 2026) measured it once more, without opening the sealed years. Of 5,242 day-trading kernel and symbol combinations, the 20 with the best 2016-2020 Sharpe averaged 1.29 there and 0.11 in 2021-2022; 6 of the 20 lost money. The very best (a gap-and-go rule on AAPL, Sharpe 1.70, deflated Sharpe 0.65 after 5,242 tries) kept 13% of its Sharpe once it was chosen. See [[Champion vs Challenger]] and lesson [[L-010]].

The strategy search of 9 Dec 2026 tried it on data no earlier study here had used. Of 290 strategies on the Ken French US history, the one with the best 1954-1989 return (within a 25% worst fall) made 13.5% a year there and 7.8% in 1990-2016, below the market's 9.4%. Of 233 fund strategies, the 1988-2005 winner made 20.5% a year, then 7.1% in 2006-2016 against 7.6% for the S&P 500 fund; for funds, a strategy's rank in the first period told almost nothing about its rank in the second (rank correlation 0.07). Re-picking the best backtest every year did no better. See [[24 - Strategy Search]].

The search's best after-the-fact candidate then failed too. Small-cap value with a 10-month market trend filter made 15.2% a year in 1990-2016 on the index portfolio, and 9.5% a year on the IJS ETF in 2008-2016, ahead of the market. On the next nine years it had not been chosen on (Jan 2017 - Nov 2025) it made 4.3% a year against 14.6% for the total US market, and lost to simply holding the same fund. See [[25 - Small-Cap Value Check]].

## Why it matters

Live results should be compared with a lowered expectation, not with the best backtest number. Every idea in the ledger should say how many variants were tried, so the luck in the winner can be estimated (a "deflated" result).

## Related

- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[A test period can only be used once]]
