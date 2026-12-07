---
categories:
  - "[[Research]]"
type: opportunity-scan
created: 2026-12-07
scan: SCAN-20261207T1509-day
horizon: day
universe: "watchlist:day-kernels"
qualified: 0
candidates: 0
generated: bot/opportunity
tags:
  - opportunity-scan
---

# Trading opportunity scan 2026-12-07 15:09 UTC

> [!info] NO QUALIFYING SETUPS: staying in cash is the recommendation

**Trading opportunity scan**

- **Date and time:** 2026-12-07T15:09:54Z (New York session of 2026-12-04 is the last completed one)
- **Universe:** `watchlist:day-kernels`, 34 securities
- **Trading horizon:** day
- **Market-data source:** Alpaca Market Data v2 (LIVE); fundamentals: SEC EDGAR companyfacts and submissions via the sec-data branch (tools/sec_fundamentals.py)
- **Price freshness:** 34 of 34 securities have the expected session
- **Strategy versions:** no rule fired
- **Candidates screened:** 34 · setups found 0 · rejected 0 · reported 0
- **Qualified candidates:** 0 qualified for paper orders, 0 research candidates (uncertain outcome probability)
- **Interpretation by a language model:** PENDING: no authorized model provider is configured; every statement below is a deterministic rule output

## NO QUALIFYING SETUPS

No setup passed the independent risk gate. Staying in cash is the recommendation.

## Market conditions

Regime method R1 as of 2026-12-04: volatility high, vol20 0.2677, trend down, strength range, rates flat, stress calm, drawdown_252 -0.0628, liquidity not classified (no volume data)

## Why these candidates qualified

Each reported setup met every condition of its rule on the last completed bar (listed in its record), passed every hard check of the risk gate (fresh price, identified and eligible instrument, liquidity, valid levels, costs, reward-to-risk after costs, position limits, data completeness, no earnings window in the holding period where that applies) and ranked in the top 5 after duplicate, share-class, sector and correlation checks. None has a validated edge: they are research candidates, not trade recommendations.

## Rejected alternatives

- none

## Missing information

- none reported by the data provider
- Earnings dates are estimated from each company's fiscal calendar (no confirmed calendar source is connected).
- No language-model interpretation: none is configured.

## Portfolio considerations

Sizing uses the day-trading paper account, state/daytrade_live.json 2026-12-04 ($98,285), at most $500 or 1% of equity at risk per setup (the kill switch's limit) and at most 100% of equity in one position. Overlap: at most 2 setups per sector and none with a 60-day return correlation above 0.85 to a higher-ranked one; symbols a bot already holds are rejected.

## Research limitations

- Technical indicators describe past prices; they are not evidence that a trade will work.
- No rule here has a validated edge or a calibrated success probability; the rank score is not a probability.
- The reward-to-risk threshold applies after costs to target 1. A target that is only an R-multiple projection (no market level beyond the entry) cannot pass a 2:1 threshold after costs: an assumed multiple is not evidence of room to run.
- Financial companies (SEC SIC 6000-6799) get no quality score: industrial cash-flow, margin and debt checks do not fit banks or insurers.
- Fundamentals are annual 10-K values (latest filing), not point in time; fine for today's scan, wrong for backtests (finding F-004).
- The agent places no orders. Both bots run the owner's no-trade / cash paper policy from 7 Dec 2026.

Records: `state/learn/opportunities.jsonl` · scan `SCAN-20261207T1509-day` · dashboard [[00 - Trading Opportunity Agent]]
