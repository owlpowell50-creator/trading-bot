---
type: dashboard
categories:
  - "[[Decisions]]"
  - "[[Bot docs]]"
  - "[[Research]]"
updated: 2026-12-24
tags:
  - financial-brain-40
  - strategy
---

# 00 - Financial Brain 40.0 Strategy Optimization

Paper money only. This page answers one question for each bot: is its strategy the best-supported choice, and what is it allowed to do on paper? The rules were written before the tests (record `FB40-PROTOCOL` in `state/learn/challengers.jsonl`): a strategy is activated only if it beats its baseline out of sample with a 95% luck-adjusted (deflated Sharpe) probability, stays inside the bot's risk limits, survives double costs and passes the independent risk review. **No strategy is guaranteed to make money, and no historical test can find a permanently optimal one.**

## Day-trading bot

| | |
|---|---|
| Active paper policy | **PAPER: orb-pair@v1, learning-lab@v1 (experimental: not validated); experimental shadow trials (no orders): skill-pack@v1** |
| Since | 2026-12-23T23:00:10Z (ACT-day-trader-3) |
| Why | Owner wants the day trader trading daily so that it learns. Adds the learning lab (bot/lab, exception OX-0002) beside the SPY/QQQ rule, which is unchanged. None of its ideas has passed the evidence tests. |
| Risk limits | unchanged: kill switch 2% day / 8% drawdown / 1% per order (bot/killswitch.py), $500 a trade, $5,000 a day, combined limit 10% below both bots' peak, flat by 15:55, fresh-data rule, owner's off switch |
| Research status | 21 tracks compared on 2017-2026 (5-minute kernels, 29 trials for the luck adjustment); eligible: none; 5 Dec addendum: 3 pairs (statistical arbitrage) tracks, N = 32, eligible: none |
| Paper record (orders actually filled) | 21 closed trades since 17 Nov 2026, -$1,701, average -0.03R: too few to judge |
| Experimental (shadow) record since 7 Dec 2026 | orb-pair@v1: 2 entries, average +1.16R; skill-pack@v1: 1 entries, average -1.00R |

### Validation evidence (walk-forward 2017-2026, same data and costs for every candidate)

| Candidate | Kind | Sharpe | Annual return (1x) | Worst fall (1x) | Deflated Sharpe | Sharpe at 2x costs | Positive years | Eligible |
|---|---|---|---|---|---|---|---|---|
| B2 live ORB pair rule (exact replay, in-sample) | current | +0.93 | +7.9% | -8.9% | 0.83 | 0.93 | 8/10 | no |
| C5 breakout + trend confirmation | combination | +0.45 | +2.9% | -21.9% | 0.272 | 0.053 | 6/10 | no |
| RSI (walk-forward) | family | +0.40 | +2.5% | -14.2% | 0.221 | -0.229 | 6/10 | no |
| ORB_PAIR (walk-forward) | family | +0.37 | +2.5% | -22.1% | 0.19 | -0.037 | 6/10 | no |
| ORB (walk-forward) | family | +0.33 | +4.7% | -29.2% | 0.158 | -0.08 | 6/10 | no |
| GAP (walk-forward) | family | +0.20 | +1.3% | -24.9% | 0.078 | -0.167 | 6/10 | no |
| C2 ORB pair + VWAP trend (equal risk) | combination | +0.17 | +1.4% | -34.2% | 0.062 | -0.63 | 5/10 | no |
| VWAP_TREND (walk-forward) | family | +0.13 | +0.9% | -21.1% | 0.051 | -0.556 | 6/10 | no |
| SKILL_CORE (walk-forward) | family | +0.06 | +0.1% | -24.9% | 0.031 | -0.435 | 5/10 | no |
| C1 ORB pair + volatility regime | combination | +0.06 | +0.1% | -24.9% | 0.03 | -0.176 | 4/10 | no |
| C6 ORB pair + trained regime filter (Type C) | model | -0.26 | -0.5% | -9.8% | 0.002 | -0.473 | 6/10 | no |
| VWAP_REVERT (walk-forward) | family | -0.28 | -1.2% | -14.8% | 0.001 | -0.646 | 2/10 | no |
| C4 VWAP mean reversion + cost filter | combination | -0.39 | -0.9% | -10.9% | 0.0 | -0.766 | 3/10 | no |
| C3 intraday momentum + volatility regime + ETFs only | combination | -0.47 | -1.4% | -15.4% | 0.0 | -1.267 | 1/10 | no |
| STOCHASTIC (walk-forward) | family | -0.55 | -9.8% | -73.9% | 0.0 | -2.123 | 3/10 | no |
| B3 live skill pack core (exact replay) | current | -0.80 | -15.5% | -84.9% | 0.0 | -0.804 | 3/10 | no |
| C7 all families, equal risk | combination | -1.04 | -8.0% | -57.5% | 0.0 | -3.328 | 1/10 | no |
| MACD (walk-forward) | family | -1.26 | -10.9% | -70.7% | 0.0 | -2.614 | 1/10 | no |
| RANDOM (walk-forward) | family | -1.67 | -8.9% | -61.0% | 0.0 | -3.496 | 1/10 | no |
| INTRADAY_MOMENTUM (walk-forward) | family | -1.68 | -8.0% | -56.7% | 0.0 | -3.437 | 0/10 | no |
| B0 no trade (cash) | baseline | 0.00 | 0.0% | 0.0% | — | — | — | baseline |

Returns are on 1x notional per position (the live sizing differs); Sharpe ratios compare across rows. The live ORB pair rule's exact replay is in-sample (chosen on this history from 57 variants), so it cannot count as out-of-sample evidence. Still blocked: liquidity-aware sizing (every symbol is a large, liquid ETF or stock; no volume-capacity model in the kernels).

### Statistical arbitrage: the blocked comparison, tested 5 Dec 2026

Intraday pairs on the same 5-minute bars and costs, rules and pairs written before the data was built (FB40-PROTOCOL-A1): 16 pairs x 12 variants, the 10 best on earlier data re-picked each year. Luck adjustment counts every day-trading track so far (N = 32).

| Candidate | Sharpe | Annual return | Worst fall | Deflated Sharpe | Sharpe at 2x costs | Positive years | Eligible |
|---|---|---|---|---|---|---|---|
| S2 stock pairs (walk-forward) | -0.41 | -1.0% | -9.8% | 0.0 | -1.252 | 3/10 | no |
| S3 all pairs (walk-forward) | -0.44 | -1.0% | -9.5% | 0.0 | -1.324 | 3/10 | no |
| S1 ETF pairs (walk-forward) | -0.70 | -0.8% | -7.8% | 0.0 | -1.389 | 2/10 | no |

Every pair x variant together: -2.88 bp a trade after costs; 14% of the 192 combinations made money. Verdict: dead ([[H-039]]).

**Entry checks reconstructed from bars:** 19 of 19 past ORB trades followed their rule.

### Recent mistakes (from the post-trade reviews)

- 2026-11-24 SPY orb@v0: execution - position carried overnight
- 2026-11-24 SPY orb@v0: risk - risk-limit violation
- 2026-12-04 COST skill-pack@v1: execution - slippage

## Long-term investment bot

| | |
|---|---|
| Active paper policy | **PAPER: core@v1 (experimental: not validated)** |
| Since | 2026-12-09T03:37:03Z (ACT-long-term-2) |
| Why | Owner's instruction to paper-trade the top-3 momentum rotation on the long-term account during the Quant Firm quarter. Experimental: CORE does not meet the FB40 standard (deflated Sharpe 0.855 for its family vs 0.95). Account was 8.19% below its peak when switched; its halt stays at 25%. |
| Risk limits | unchanged: 25% drawdown halt, at most 80% in one fund, 10% no-trade band, owner's off switch |
| Research status | 37 tracks on 1999-01-29 to 2026-12-01 (37 trials); eligible: none; 5 Dec addendum: 3 stock-factor tracks on 2017-01 to 2026-11, N = 40, eligible: none |
| Paper record | **-2.04% counting the fund payouts the paper account never credited**; broker equity -8.09% on 2026-12-24 (since 12 Nov 2026; S&P 500 price index -2.86% to 2026-12-23) |
| Experimental shadow NAV | core@v1: -0.14% since 2026-12-07 (1 days; simulated from closing prices) |
| Investment theses | judged at each month-end from the account's own fills (3 judged so far) |

### Benchmark comparison (out of sample, 1999-2026, monthly)

Passive benchmark: S&P 500 fund bought and held: Sharpe 0.48, 8.4% a year, worst fall -51%.

| Candidate | Sharpe | Annual return | Worst fall | Deflated Sharpe | vs S&P 500 a year (p) | Worst year | Eligible |
|---|---|---|---|---|---|---|---|
| tech (family walk-forward) | +0.63 | +9.2% | -21.5% | 0.870 | +0.3% (0.44) | -14.9% | no |
| livecore (family walk-forward) | +0.61 | +7.9% | -16.9% | 0.855 | -1.1% (0.66) | -8.2% | no |
| momentum (family walk-forward) | +0.61 | +8.3% | -24.4% | 0.849 | -0.7% (0.64) | -14.6% | no |
| growth (family walk-forward) | +0.60 | +9.2% | -29.4% | 0.836 | +0.4% (0.41) | -27.4% | no |
| P3 equal-weight 7 asset classes (the live rule's universe) | +0.58 | +7.1% | -31.6% | 0.809 | -1.9% (0.85) | -17.0% | no |
| P2 60/40 (S&P 500 fund / 5-10y Treasuries) | +0.56 | +6.8% | -30.4% | 0.778 | -2.2% (0.97) | -19.6% | no |
| semis (family walk-forward) | +0.55 | +7.7% | -19.2% | 0.772 | -1.2% (0.68) | -15.5% | no |
| macro (family walk-forward) | +0.52 | +6.9% | -22.4% | 0.710 | -2.0% (0.90) | -18.4% | no |
| multifactor (family walk-forward) | +0.51 | +7.3% | -36.0% | 0.704 | -1.6% (0.85) | -26.7% | no |
| quant (family walk-forward) | +0.49 | +6.5% | -24.9% | 0.665 | -2.4% (0.90) | -17.5% | no |
| P1 S&P 500 fund (buy and hold) | +0.48 | +8.4% | -51.0% | 0.649 | +0.0% (0.50) | -37.0% | no |
| compounder (family walk-forward) | +0.48 | +6.7% | -33.6% | 0.646 | -2.2% (0.97) | -24.4% | no |
| portopt (family walk-forward) | +0.47 | +5.2% | -21.1% | 0.628 | -3.9% (0.98) | -15.2% | no |
| macd (family walk-forward) | +0.46 | +6.4% | -17.5% | 0.598 | -2.5% (0.86) | -16.1% | no |

### Stock-picking factors: the blocked comparison, tested 5 Dec 2026 (2017-01 to 2026-11)

Rules written before the data was built (FB40-PROTOCOL-A1): each month the 1,000 most traded US common stocks (price at least $5, delisted ones included where they match an SEC filer), the top 20% by each composite, equal weight, 20 bp per unit of turnover; SEC values used only after their first filing. Compared over the same months; luck adjustment N = 40; looks at this window: 2.

Benchmark over these months: S&P 500 fund, Sharpe 0.79, 14.4% a year, worst fall -24%.

| Candidate | Sharpe | Annual return | Worst fall | Deflated Sharpe | vs S&P 500 a year (p) | Worst year | Eligible |
|---|---|---|---|---|---|---|---|
| F1 quality + value + free cash flow | +0.54 | +12.0% | -32.8% | 0.307 | -1.3% (0.65) | -13.5% | no |
| F2 growth + profitability + resilience | +0.63 | +13.6% | -33.0% | 0.407 | +0.0% (0.49) | -26.1% | no |
| F3 low volatility | +0.52 | +9.1% | -22.2% | 0.282 | -5.0% (0.96) | -7.9% | no |
| P1 S&P 500 fund (buy and hold) | +0.79 | +14.4% | -24.0% | 0.610 | +0.0% (0.50) | -18.2% | reference |
| P2 60/40 (S&P 500 fund / 5-10y Treasuries) | +0.72 | +9.4% | -18.9% | 0.518 | -5.3% (1.00) | -14.8% | reference |
| livecore (family walk-forward): the long-term rule's family | +0.55 | +7.8% | -14.3% | 0.321 | -6.7% (0.96) | -8.2% | reference |
| tech (family walk-forward): best long-term family on 4 Dec | +0.97 | +15.4% | -15.6% | 0.788 | +0.6% (0.44) | -14.9% | reference |
| EW universe (all 1,000) | +0.51 | +10.8% | -28.2% | 0.276 | -2.6% (0.87) | -20.8% | reference |
| SPY (Alpaca, dividends reinvested) | +0.80 | +14.4% | -23.9% | 0.611 | -0.0% (0.52) | -18.2% | reference |

Limits of this test:
- 10 years (2017-01 to 2026-11), not the 28 years of the fund tracks: a shorter test, dominated by one long rally led by the largest US companies
- survivorship reduced, not removed: 349 delisted stocks matched an SEC filer by name; 696 delisted listings did not match and are missing; delisted stocks in the universe in January 2017: 78 of 1,000
- delisting returns are only what the last trades show (no CRSP-style delisting returns)
- dividends enter through Alpaca's adjusted prices; SPY is the same adjusted series
- market value needs shares outstanding from SEC filings; 787 stock-months had a share count inconsistent with trading volume (often a second share class) and lost their value inputs
- banks and others without gross profit cannot be scored on F1 or F2 (they stay in the universe)

## Improvement history (every activation is kept)

| When | Bot | Event | Policy | Why |
|---|---|---|---|---|
| 2026-12-04 21:31 | day-trader | activation | no-trade  | Financial Brain 40.0: no day-trading candidate met the pre-registered standard (FB40-PROTOCOL). Best out-of-sample deflated Sharpe 0.26 agai |
| 2026-12-04 21:31 | long-term | activation | cash  | Financial Brain 40.0: no long-term candidate met the pre-registered standard. Best out-of-sample deflated Sharpe 0.870 (technology family) a |
| 2026-12-09 03:37 | long-term | activation | paper core@v1 | Owner's instruction to paper-trade the top-3 momentum rotation on the long-term account during the Quant Firm quarter. Experimental: CORE do |
| 2026-12-22 00:34 | day-trader | activation | paper orb-pair@v1 | Owner wants the day trader placing paper orders in market hours. This reverses the 4 Dec 2026 no-trade paper policy for the SPY/QQQ opening- |
| 2026-12-23 23:00 | day-trader | activation | paper orb-pair@v1, learning-lab@v1 | Owner wants the day trader trading daily so that it learns. Adds the learning lab (bot/lab, exception OX-0002) beside the SPY/QQQ rule, whic |

Rollback: `python -m bot.strategy_config rollback <day-trader|long-term> --why "..."` restores the previous policy and records that too.

## Simulation readiness

| Component | Status | Detail |
|---|---|---|
| Paper broker, day trader | OPERATIONAL | Alpaca paper account (separate keys, GitHub secrets); last session 2026-12-23; orders only to the paper endpoint (tested) |
| Paper broker, long-term | OPERATIONAL | Alpaca paper account; last snapshot — |
| Scheduler | OPERATIONAL | GitHub Actions: daily run, day-trader morning and close jobs, research jobs (a few runs arrive late) |
| Intraday market data | OPERATIONAL in GitHub only | Alpaca IEX 5-minute bars and SIP daily bars need the data key, which exists only as a GitHub secret; this workspace cannot fetch them |
| Daily fund data | OPERATIONAL | data/history.csv and data/universe.csv (Yahoo, refreshed by workflows) |
| Point-in-time fundamentals | OPERATIONAL in GitHub (5 Dec 2026) | SEC first-filed annual values for every filer, delisted ones included, and Alpaca monthly bars for active and delisted stocks (tools/factor_data.py, Actions cache only); survivorship reduced, not removed: delisted stocks enter only when their name matches an SEC filer. The owner's warehouse still has prices only from 4 Nov 2024 |
| Shadow (experimental) trials | READY - first records after the 4 Dec push | day trader: decisions logged each session and replayed on bars by the close job; long-term: simulated NAV from daily closes |
| AI inference provider | NOT USED | both bots are fixed rules; no language model makes trading decisions |
| Model training (Type C) | IMPLEMENTED as research | a logistic filter retrained yearly (state/learn/models); it failed its test and is not deployed |

Related: [[Strategy Audit (Financial Brain 40.0)]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]] · [[Champion vs Challenger]] · [[21 - Best Strategies]] · [[19 - Scoreboard]] · [[A test period can only be used once]]
