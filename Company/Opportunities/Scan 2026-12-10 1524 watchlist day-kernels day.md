---
categories:
  - "[[Research]]"
type: opportunity-scan
created: 2026-12-10
scan: SCAN-20261210T1524-day
horizon: day
universe: "watchlist:day-kernels"
qualified: 0
candidates: 1
generated: bot/opportunity
tags:
  - opportunity-scan
---

# Trading opportunity scan 2026-12-10 15:24 UTC

> [!info] 1 candidate setup(s) with UNCERTAIN outcome probability; 0 qualified for paper orders

**Trading opportunity scan**

- **Date and time:** 2026-12-10T15:24:32Z (New York session of 2026-12-09 is the last completed one)
- **Universe:** `watchlist:day-kernels`, 34 securities
- **Trading horizon:** day
- **Market-data source:** Alpaca Market Data v2 (LIVE); fundamentals: SEC EDGAR companyfacts and submissions via the sec-data branch (tools/sec_fundamentals.py)
- **Price freshness:** 34 of 34 securities have the expected session
- **Strategy versions:** orb-pair@v1
- **Candidates screened:** 34 · setups found 2 · rejected 1 · reported 1
- **Qualified candidates:** 0 qualified for paper orders, 1 research candidates (uncertain outcome probability)
- **Interpretation by a language model:** PENDING: no authorized model provider is configured; every statement below is a deterministic rule output

### Setup 1: QQQ - Day trader's ORB pair rule (SPY and QQQ break together, with the 20-day trend)

- **Ticker:** QQQ · **Company:** QQQ · **Identifier:** ETF / no SEC CIK · **Setup id:** `OPP-20261210-1524-QQQ-orb_pair-b300bc`
- **Direction:** short · **Horizon:** day · **Rule:** `orb-pair@v1`
- **Verified reference price:** 646.06 (close of 2026-12-10 10:15)
- **Entry trigger:** both SPY and QQQ closed below their 09:30-09:45 range; confirmed 10:15
- **Stop-loss:** 657.22 - far side of the opening range (the bot's rule)
- **Target 1:** 614.20 - 3x the opening-range height from the entry (the bot's rule)
- **Target 2:** none defensible
- **Reward-to-risk:** 2.85 to T1 before costs, 2.81 after costs
- **Estimated costs:** 2 bp round trip ($0.13 a share), included above
- **Planned size:** 44 shares, $28,427 position, $497 at risk if stopped (basis $98,281)
- **Technical evidence:** range 646.60-657.22; 20-day average 656.64
- **Fundamental evidence:** not available: ETF (no 10-K)
- **Main risks:** earnings dates unknown; 2026-12-10 CPI release (08:30 New York); gap risk: a stop is a plan, not a guarantee; ATR 2.6% of price a day
- **Invalidation:** price back inside the opening range
- **Signal expiration:** only at the confirming bar; flat by 15:55
- **Qualification status:** **CANDIDATE** - uncertain: no calibrated success probability exists for this rule; routing: routing closed: day-trader runs 'no-trade' (the owner's no-trade / cash paper policy since 7 Dec 2026); orb-pair@v1 is not an active strategy of day-trader
- **Rank score:** 63/100 (not a probability): signal validity 0.50, trend / regime fit 0.70, price-level quality 0.41, volatility 1.00, liquidity 1.00, transaction costs 0.88, reward-to-risk 0.60, fundamental risk 0.50, catalyst evidence 0.50, concentration 1.00, historical validation 0.00

## Market conditions

Regime method R1 as of 2026-12-09: volatility high, vol20 0.2572, trend down, strength range, rates flat, stress calm, drawdown_252 -0.0741, liquidity not classified (no volume data)

## Why these candidates qualified

Each reported setup met every condition of its rule on the last completed bar (listed in its record), passed every hard check of the risk gate (fresh price, identified and eligible instrument, liquidity, valid levels, costs, reward-to-risk after costs, position limits, data completeness, no earnings window in the holding period where that applies) and ranked in the top 5 after duplicate, share-class, sector and correlation checks. None has a validated edge: they are research candidates, not trade recommendations.

## Rejected alternatives

- portfolio: 1

- SPY orb_pair: portfolio: overlaps QQQ (60-day return correlation 0.96 > 0.85)

## Missing information

- none reported by the data provider
- Earnings dates are estimated from each company's fiscal calendar (no confirmed calendar source is connected).
- No language-model interpretation: none is configured.

## Portfolio considerations

Sizing uses the day-trading paper account, state/daytrade_live.json 2026-12-09 ($98,281), at most $500 or 1% of equity at risk per setup (the kill switch's limit) and at most 100% of equity in one position. Overlap: at most 2 setups per sector and none with a 60-day return correlation above 0.85 to a higher-ranked one; symbols a bot already holds are rejected.

## Research limitations

- Technical indicators describe past prices; they are not evidence that a trade will work.
- No rule here has a validated edge or a calibrated success probability; the rank score is not a probability.
- The reward-to-risk threshold applies after costs to target 1. A target that is only an R-multiple projection (no market level beyond the entry) cannot pass a 2:1 threshold after costs: an assumed multiple is not evidence of room to run.
- Financial companies (SEC SIC 6000-6799) get no quality score: industrial cash-flow, margin and debt checks do not fit banks or insurers.
- Fundamentals are annual 10-K values (latest filing), not point in time; fine for today's scan, wrong for backtests (finding F-004).
- The agent places no orders. Both bots run the owner's no-trade / cash paper policy from 7 Dec 2026.

Records: `state/learn/opportunities.jsonl` · scan `SCAN-20261210T1524-day` · dashboard [[00 - Trading Opportunity Agent]]
