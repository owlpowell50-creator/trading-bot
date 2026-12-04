---
type: audit
categories:
  - "[[Bot docs]]"
  - "[[Research]]"
updated: 2026-12-04
tags:
  - financial-brain-40
  - audit
---

# Strategy Audit (Financial Brain 40.0)

What the two paper bots ran before the Financial Brain 40.0 decision, with the evidence for each. Numbers come from the files named in [[00 - Financial Brain 40.0 Strategy Optimization]]; nothing missing is filled in.

| Strategy | Bot | Status | Horizon | Universe |
|---|---|---|---|---|
| ORB pair rule (orb-pair@v1) | day trader | active on paper until the FB 40.0 decision | intraday, flat by 15:55 | SPY and QQQ |
| Skill pack (skill-pack@v1) | day trader | paper trial until the FB 40.0 decision | intraday, flat by 15:55 | 30 large US stocks, long only |
| Momentum rotation (core@v1) | long-term | active on paper until the FB 40.0 decision | monthly | 7 asset-class ETFs + T-bills |

## ORB pair rule (orb-pair@v1)

- **Hypothesis:** when both index ETFs leave their 09:30-09:45 range the same way, with their 20-day trend, the move tends to continue
- **Exact rules:** both close a 5-minute bar outside the range on the same side, each on that side of its 20-day average; stop at the far side; target 3x the range; $500 risk, half on a second same-direction trade, at most 2x the account; no entries after 15:00
- **Historical:** 2016-2026: +0.083R a trade over 2,368 trades before luck adjustment (+0.027R after, 57 variants tried); exact replay Sharpe 0.93
- **Out of sample:** the family's walk-forward track 2017-2026: Sharpe 0.37 (this test), 0.22 / 0.07 (3 Dec ecosystem, two seeds)
- **Costs:** 2 bp a round trip in tests; measured live costs in 19 - Scoreboard
- **Drawdown:** exact replay -8.9% at 1x notional; live sizing -7.5% (3 Dec)
- **Known weaknesses:** chosen on all of 2016-2026 (no untouched years left); lost in 2016-2020; negative at double costs as a walk-forward track
- **Validation status:** independent risk review: does not pass (3 of 11 checks); deflated Sharpe 0.83 even in-sample

## Skill pack (skill-pack@v1)

- **Hypothesis:** a breakout above the opening high, filtered by news and a 42-session replay, tends to run
- **Exact rules:** 5-minute close above the 09:30-09:45 high between 09:50 and 10:45; news check; time machine must lean to the target; stop at mid-range, target 2R, $500 risk, at most 3 trades a day
- **Historical:** mechanical core 2016-2026: 8,110 trades at -0.054R
- **Out of sample:** exact replay of the core 2017-2026: Sharpe -0.80 (filters cannot be replayed)
- **Costs:** 4 bp a round trip in tests
- **Drawdown:** core replay -84.9%
- **Known weaknesses:** the core loses on history; the filters have one scored forecast
- **Validation status:** not validated (L-005)

## Momentum rotation (core@v1)

- **Hypothesis:** asset classes with the best 3-, 6- and 12-month momentum keep outperforming T-bills
- **Exact rules:** month-end: rank 7 ETFs by the average of 3/6/12-month returns, hold the top 3 that beat T-bills, inverse-volatility weights, volatility capped at 22.34%, at most 80% in one ETF, 10% no-trade band, halt at a 25% drawdown
- **Historical:** 1987-2026 backtest 9.6% a year, worst month-end fall -17.6% (in-sample, H-008)
- **Out of sample:** family walk-forward 1999-2026: Sharpe 0.61, 7.9% a year, worst fall -16.9%; 2017-2026: 7.8% a year vs 13.9% for the S&P 500
- **Costs:** 2 bp per unit of turnover in tests
- **Drawdown:** -16.9% (family, out of sample)
- **Known weaknesses:** trailed the S&P 500 in the last decade; deflated Sharpe 0.855 (below 0.95); paper equity misses fund payouts (L-003)
- **Validation status:** not validated at the 95% bar; best risk-adjusted family within the 25% limit together with the technology family

## Risk controls (unchanged by Financial Brain 40.0)

- Day trader: kill switch 2% daily loss, 8% drawdown, 1% risk per order (bot/killswitch.py, halts until a person resets it); $500 a trade and $5,000 a day; combined limit 10% below both bots' peak; flat by 15:55; no order on data over 8 minutes old; the owner's off switch.
- Long-term: 25% drawdown halt; at most 80% in one fund; 10% no-trade band; skips a rebalance on stale data; the off switch.

## Market data and tools

| Source | Used for | Access |
|---|---|---|
| Alpaca paper API | orders, fills, account (two paper accounts) | GitHub secrets |
| Alpaca market data (IEX 5-minute, SIP daily) | the day trader's bars; kernels 2016-2026 (research-data branch) | GitHub secrets |
| Yahoo via GitHub workflows | data/history.csv (the long-term bot), data/universe.csv (37 funds, 1990s-2026) | public |
| FRED (state/macro.json) | high-yield spread and macro series | public |
| SEC EDGAR (owner's warehouse.db on the Mac) | fundamentals with filing dates since 2009; prices only since Nov 2024 | local |

Evaluation tools: tools/orb_research.py (ORB variants); evolution/ (long-term and day-trading survival ecosystems, walk-forward family ranking); tools/learn_challengers.py and bot/learn/evaluate.py (criteria first, holdout register, risk review); tools/fb40_daytrade.py and tools/fb40_longterm.py (this competition); tools/scoreboard.py (paper verdict and go-live gate).

Trade journals and learning memory: `state/learn/` (Financial Brain 39.0); mistakes and lessons in [[Lesson Registry]].
