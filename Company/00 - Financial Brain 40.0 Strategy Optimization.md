---
type: dashboard
categories:
  - "[[Decisions]]"
  - "[[Bot docs]]"
  - "[[Research]]"
updated: 2026-12-05
tags:
  - financial-brain-40
  - strategy
---

# 00 - Financial Brain 40.0 Strategy Optimization

Paper money only. This page answers one question for each bot: is its strategy the best-supported choice, and what is it allowed to do on paper? The rules were written before the tests (record `FB40-PROTOCOL` in `state/learn/challengers.jsonl`): a strategy is activated only if it beats its baseline out of sample with a 95% luck-adjusted (deflated Sharpe) probability, stays inside the bot's risk limits, survives double costs and passes the independent risk review. **No strategy is guaranteed to make money, and no historical test can find a permanently optimal one.**

## Day-trading bot

| | |
|---|---|
| Active paper policy | **CASH / NO-TRADE paper policy; experimental shadow trials (no orders): orb-pair@v1, skill-pack@v1** |
| Since | 2026-12-04T21:31:54Z (ACT-day-trader-1) |
| Why | Financial Brain 40.0: no day-trading candidate met the pre-registered standard (FB40-PROTOCOL). Best out-of-sample deflated Sharpe 0.26 against the 0.95 bar; the live ORB pair rule failed the independent risk review (3 of 11 checks) and its walk-forward family track loses at double costs; the skill pack core loses on history. The ORB pair and the skill pack continue every session as experimental shadow trials (decisions journaled, no orders). |
| Risk limits | unchanged: kill switch 2% day / 8% drawdown / 1% per order (bot/killswitch.py), $500 a trade, $5,000 a day, combined limit 10% below both bots' peak, flat by 15:55, fresh-data rule, owner's off switch |
| Research status | 21 tracks compared on 2017-2026 (5-minute kernels, 29 trials for the luck adjustment); eligible: none |
| Paper record (orders actually filled) | 21 closed trades since 17 Nov 2026, -$1,701, average -0.03R: too few to judge |
| Experimental (shadow) record since 7 Dec 2026 | none yet |

### Validation evidence (walk-forward 2017-2026, same data and costs for every candidate)

| Candidate | Kind | Sharpe | Annual return (1x) | Worst fall (1x) | Deflated Sharpe | Sharpe at 2x costs | Positive years | Eligible |
|---|---|---|---|---|---|---|---|---|
| B2 live ORB pair rule (exact replay, in-sample) | current | +0.93 | +7.9% | -8.9% | 0.83 | 0.93 | 8/10 | no |
| RSI (walk-forward) | family | +0.44 | +2.7% | -13.2% | 0.261 | -0.187 | 7/10 | no |
| C5 breakout + trend confirmation | combination | +0.43 | +2.7% | -21.9% | 0.247 | 0.029 | 6/10 | no |
| ORB_PAIR (walk-forward) | family | +0.37 | +2.4% | -22.1% | 0.185 | -0.043 | 6/10 | no |
| ORB (walk-forward) | family | +0.34 | +4.8% | -29.1% | 0.161 | -0.072 | 6/10 | no |
| C2 ORB pair + VWAP trend (equal risk) | combination | +0.17 | +1.4% | -34.4% | 0.063 | -0.63 | 5/10 | no |
| GAP (walk-forward) | family | +0.16 | +0.9% | -22.6% | 0.058 | -0.226 | 7/10 | no |
| VWAP_TREND (walk-forward) | family | +0.14 | +0.9% | -21.1% | 0.052 | -0.552 | 6/10 | no |
| SKILL_CORE (walk-forward) | family | +0.06 | +0.1% | -25.0% | 0.03 | -0.438 | 5/10 | no |
| C1 ORB pair + volatility regime | combination | +0.02 | -0.1% | -25.6% | 0.023 | -0.209 | 4/10 | no |
| C6 ORB pair + trained regime filter (Type C) | model | -0.21 | -0.4% | -10.3% | 0.003 | -0.401 | 5/10 | no |
| VWAP_REVERT (walk-forward) | family | -0.25 | -1.0% | -13.6% | 0.002 | -0.603 | 2/10 | no |
| C4 VWAP mean reversion + cost filter | combination | -0.31 | -0.7% | -9.8% | 0.001 | -0.673 | 3/10 | no |
| C3 intraday momentum + volatility regime + ETFs only | combination | -0.46 | -1.4% | -15.4% | 0.0 | -1.269 | 1/10 | no |
| STOCHASTIC (walk-forward) | family | -0.56 | -10.0% | -74.0% | 0.0 | -2.139 | 3/10 | no |
| B3 live skill pack core (exact replay) | current | -0.80 | -15.5% | -84.9% | 0.0 | -0.803 | 3/10 | no |
| C7 all families, equal risk | combination | -1.13 | -8.6% | -60.6% | 0.0 | -3.423 | 0/10 | no |
| MACD (walk-forward) | family | -1.29 | -11.1% | -71.2% | 0.0 | -2.615 | 1/10 | no |
| INTRADAY_MOMENTUM (walk-forward) | family | -1.68 | -8.0% | -56.8% | 0.0 | -3.45 | 0/10 | no |
| RANDOM (walk-forward) | family | -2.43 | -11.1% | -69.6% | 0.0 | -4.283 | 0/10 | no |
| B0 no trade (cash) | baseline | 0.00 | 0.0% | 0.0% | — | — | — | baseline |

Returns are on 1x notional per position (the live sizing differs); Sharpe ratios compare across rows. The live ORB pair rule's exact replay is in-sample (chosen on this history from 57 variants), so it cannot count as out-of-sample evidence. Blocked: statistical arbitrage (no pair-spread kernel exists; it needs a new kernel built from the raw bars in the GitHub research job (the bars are not in this workspace)); liquidity-aware sizing (every symbol is a large, liquid ETF or stock; no volume-capacity model in the kernels).

**Entry checks reconstructed from bars:** 19 of 19 past ORB trades followed their rule.

### Recent mistakes (from the post-trade reviews)

- 2026-11-24 SPY orb@v0: execution - position carried overnight
- 2026-11-24 SPY orb@v0: risk - risk-limit violation
- 2026-12-04 COST skill-pack@v1: execution - slippage

## Long-term investment bot

| | |
|---|---|
| Active paper policy | **CASH paper policy (T-bill fund); experimental shadow trials (no orders): core@v1** |
| Since | 2026-12-04T21:31:54Z (ACT-long-term-1) |
| Why | Financial Brain 40.0: no long-term candidate met the pre-registered standard. Best out-of-sample deflated Sharpe 0.870 (technology family) and 0.855 for the live rule's family against the 0.95 bar; the S&P 500 fund fell 51% (outside the 25% limit). The bot holds its T-bill cash fund; the momentum rotation continues as an experimental shadow portfolio (simulated from closing prices, no orders). |
| Risk limits | unchanged: 25% drawdown halt, at most 80% in one fund, 10% no-trade band, owner's off switch |
| Research status | 37 tracks on 1999-01-29 to 2026-12-01 (37 trials); eligible: none |
| Paper record | broker equity -8.05% on 2026-12-04; -2.30% counting payouts the paper account never credited (since 12 Nov 2026; S&P 500 -3.89% to 2026-12-04) |
| Experimental shadow NAV | starts at the next daily run |
| Investment theses | judged at each month-end from the account's own fills (1 judged so far) |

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

Blocked: single-stock factor investing (quality, value, quality at a reasonable price, earnings quality, free cash flow, return on capital, leverage, revenue growth): the owner's point-in-time warehouse has SEC fundamentals filed since 2009 for 4,110 companies, but prices only from 4 Nov 2024 (two years), no delisted companies (survivorship bias) and no historical index membership (warehouse.db data_limitations). A two-year, survivorship-biased test cannot meet E1 and would not be comparable with the 28-year fund tracks. Fund-based proxies (value, growth, dividend, multi-factor, defensive, compounder, large-cap) are in the family tracks instead.

## Improvement history (every activation is kept)

| When | Bot | Event | Policy | Why |
|---|---|---|---|---|
| 2026-12-04 21:31 | day-trader | activation | no-trade  | Financial Brain 40.0: no day-trading candidate met the pre-registered standard (FB40-PROTOCOL). Best out-of-sample deflated Sharpe 0.26 agai |
| 2026-12-04 21:31 | long-term | activation | cash  | Financial Brain 40.0: no long-term candidate met the pre-registered standard. Best out-of-sample deflated Sharpe 0.870 (technology family) a |

Rollback: `python -m bot.strategy_config rollback <day-trader|long-term> --why "..."` restores the previous policy and records that too.

## Simulation readiness

| Component | Status | Detail |
|---|---|---|
| Paper broker, day trader | OPERATIONAL | Alpaca paper account (separate keys, GitHub secrets); last session 2026-12-04; orders only to the paper endpoint (tested) |
| Paper broker, long-term | OPERATIONAL | Alpaca paper account; last snapshot — |
| Scheduler | OPERATIONAL | GitHub Actions: daily run, day-trader morning and close jobs, research jobs (a few runs arrive late) |
| Intraday market data | OPERATIONAL in GitHub only | Alpaca IEX 5-minute bars and SIP daily bars need the data key, which exists only as a GitHub secret; this workspace cannot fetch them |
| Daily fund data | OPERATIONAL | data/history.csv and data/universe.csv (Yahoo, refreshed by workflows) |
| Point-in-time fundamentals | BLOCKED for strategy tests | the owner's warehouse has SEC facts since 2009 but stock prices only since 4 Nov 2024 and no delisted companies |
| Shadow (experimental) trials | READY - first records after the 4 Dec push | day trader: decisions logged each session and replayed on bars by the close job; long-term: simulated NAV from daily closes |
| AI inference provider | NOT USED | both bots are fixed rules; no language model makes trading decisions |
| Model training (Type C) | IMPLEMENTED as research | a logistic filter retrained yearly (state/learn/models); it failed its test and is not deployed |

Related: [[Strategy Audit (Financial Brain 40.0)]] · [[00 - Financial Brain 39.0 Trading Learning Command Center]] · [[Champion vs Challenger]] · [[21 - Best Strategies]] · [[19 - Scoreboard]] · [[A test period can only be used once]]
