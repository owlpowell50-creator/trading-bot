---
categories:
  - "[[Research]]"
tags: [volatility, options, research-only, findings]
protocol: 04ae4c2d34d3160c
verdict: insufficient evidence
generated: 2026-12-14T02:34:11Z
---

# Volatility premium: findings before any strategy

> [!important] Findings only
> The owner asked for findings before any options strategy is built. Nothing here trades, nothing is proposed for the paper accounts, and options sit outside the locked risk layer (long only, no leverage).

## Answer in four lines

- Implied vol was above the vol that followed most of the time: the VIX beat the next 30 days' realised S&P 500 vol by +4.1 pts on average in 1990-2020, positive on 86% of days, and similar since (+4.4 pts in 2021-22, +3.6 pts in 2023-Nov 2025).
- The gap turns sharply negative in crashes: as low as -72 pts (from 2020-02-20). Selling undefined-risk puts on the whole account earned steadily for years, then fell 28% peak to trough (2008); the worst single day was -10.9% (March 2020).
- Defined risk at our 1% risk limit removes the blow-up but also most of the return: the pre-chosen rule (V2) added 0.31% a year on top of cash over 1990-Nov 2025 (the overlay alone), worst fall -3.2%. SPY returned about 10% a year over the same years.
- The registered evaluation (protocol `04ae4c2d34d3160c`, 2007-Nov 2025, against SPY): **insufficient evidence**. Sharpe over cash 0.32, vs SPY's 0.53; status: not a candidate.

## 1. Crash tests first

Each row is the strategy or illustration started in 1990 and measured inside the window. The spreads are sized so one trade can lose at most 1% of equity. Option prices are **modelled** from the VIX (see Method).

### 2008 crisis (Sep-Dec 2008)

| | Return in window | Worst fall | Worst day | Kill switch would trip |
|---|---|---|---|---|
| V1 always | -2.64% | -3.07% | -0.51% | no |
| V2 implied high vs HAR | -0.62% | -1.67% | -0.57% | no |
| V3 V2 and curve not inverted | 0.30% | -0.77% | -0.39% | no |
| naked put, same contracts (illustration) | -3.47% | -6.35% | -1.69% | no |
| cash-secured put on the whole account (illustration) | -16.67% | -27.54% | -8.28% | 2% daily loss, 8% drawdown |

### 2008 full bear (Oct 2007-Mar 2009)

| | Return in window | Worst fall | Worst day | Kill switch would trip |
|---|---|---|---|---|
| V1 always | -3.18% | -4.45% | -0.60% | no |
| V2 implied high vs HAR | 0.98% | -2.47% | -0.57% | no |
| V3 V2 and curve not inverted | 0.89% | -1.27% | -0.50% | no |
| naked put, same contracts (illustration) | -2.76% | -6.35% | -1.69% | no |
| cash-secured put on the whole account (illustration) | -21.19% | -28.10% | -8.28% | 2% daily loss, 8% drawdown |

### 2020 Covid crash (Feb 19-Apr 30)

| | Return in window | Worst fall | Worst day | Kill switch would trip |
|---|---|---|---|---|
| V1 always | -0.63% | -0.92% | -0.47% | no |
| V2 implied high vs HAR | 0.27% | -0.09% | -0.03% | no |
| V3 V2 and curve not inverted | -0.77% | -0.83% | -0.29% | no |
| naked put, same contracts (illustration) | -2.11% | -4.86% | -2.22% | 2% daily loss |
| cash-secured put on the whole account (illustration) | -10.88% | -22.64% | -10.89% | 2% daily loss, 8% drawdown |

### 2022 bear market (Jan-Oct)

| | Return in window | Worst fall | Worst day | Kill switch would trip |
|---|---|---|---|---|
| V1 always | -0.48% | -1.09% | -0.49% | no |
| V2 implied high vs HAR | 0.83% | -0.45% | -0.19% | no |
| V3 V2 and curve not inverted | 1.07% | -0.45% | -0.23% | no |
| naked put, same contracts (illustration) | 0.71% | -1.22% | -0.57% | no |
| cash-secured put on the whole account (illustration) | 0.87% | -5.70% | -2.63% | 2% daily loss |

### Feb 2018 volatility spike

| | Return in window | Worst fall | Worst day | Kill switch would trip |
|---|---|---|---|---|
| V1 always | 0.14% | -0.60% | -0.33% | no |
| V2 implied high vs HAR | 0.10% | -0.02% | -0.02% | no |
| V3 V2 and curve not inverted | 0.10% | -0.02% | -0.02% | no |
| naked put, same contracts (illustration) | 0.15% | -0.95% | -0.61% | no |
| cash-secured put on the whole account (illustration) | 0.34% | -4.95% | -3.11% | 2% daily loss |

### Aug 2015 flash fall

| | Return in window | Worst fall | Worst day | Kill switch would trip |
|---|---|---|---|---|
| V1 always | -0.05% | -0.75% | -0.36% | no |
| V2 implied high vs HAR | -0.13% | -0.66% | -0.29% | no |
| V3 V2 and curve not inverted | 0.00% | -0.04% | -0.02% | no |
| naked put, same contracts (illustration) | 0.08% | -1.19% | -0.61% | no |
| cash-secured put on the whole account (illustration) | 0.32% | -5.95% | -3.13% | 2% daily loss |

### Aug 2024 carry unwind

| | Return in window | Worst fall | Worst day | Kill switch would trip |
|---|---|---|---|---|
| V1 always | 0.77% | -0.15% | -0.12% | no |
| V2 implied high vs HAR | 0.68% | -0.00% | 0.00% | no |
| V3 V2 and curve not inverted | 0.68% | -0.00% | 0.00% | no |
| naked put, same contracts (illustration) | 0.81% | -0.51% | -0.40% | no |
| cash-secured put on the whole account (illustration) | 1.32% | -2.81% | -1.99% | no |

### Apr 2025 tariff fall

| | Return in window | Worst fall | Worst day | Kill switch would trip |
|---|---|---|---|---|
| V1 always | 0.40% | -0.59% | -0.38% | no |
| V2 implied high vs HAR | 0.42% | -0.00% | 0.00% | no |
| V3 V2 and curve not inverted | 0.42% | -0.00% | 0.00% | no |
| naked put, same contracts (illustration) | 0.50% | -1.54% | -0.92% | no |
| cash-secured put on the whole account (illustration) | 0.79% | -7.81% | -4.53% | 2% daily loss |

Skew sensitivity (V1 and V2 with the put skew halved and 1.5x) is in `state/volsurface/premium.json`; it moves crash losses by tenths of a percent because the 1% cap binds.

## 2. The gap between implied and realised volatility

![[charts/vix-vs-realised.svg]]

| Window | Days | Mean VIX | Mean realised | Mean gap | Median gap | Gap > 0 | Worst 5% |
|---|---|---|---|---|---|---|---|
| fit (to 2020) | 7812 | 19.5% | 15.4% | +4.1 pts | +4.7 pts | 86% | -4.9 pts |
| validation 2021-22 | 503 | 22.6% | 18.2% | +4.4 pts | +4.6 pts | 80% | -4.8 pts |
| holdout 2023 to Nov 2025 | 730 | 17.2% | 13.6% | +3.6 pts | +4.3 pts | 88% | -4.9 pts |
| replay Dec 2025 on | 239 | 18.0% | 13.9% | +4.1 pts | +5.2 pts | 87% | -7.4 pts |

By VIX level (1990-Nov 2025): the gap is wider when the VIX is high, but so is its bad tail.

| VIX | Days | Mean gap | Gap > 0 | Worst 5% |
|---|---|---|---|---|
| 0-15 | 2934 | +2.8 pts | 86% | -3.0 pts |
| 15-20 | 2721 | +4.1 pts | 87% | -4.0 pts |
| 20-25 | 1803 | +4.5 pts | 83% | -7.0 pts |
| 25-30 | 853 | +5.5 pts | 84% | -4.8 pts |
| 30-40 | 526 | +6.5 pts | 89% | -10.5 pts |
| 40+ | 208 | +5.8 pts | 78% | -27.1 pts |

"Implied high relative to expected": expected = HAR forecast of next-month realised vol (fitted 1990-2020 only, R^2 0.4974); "high" = VIX minus forecast above its 1990-2020 median (+3.6 pts).

| Window | Gap when high | Gap when low |
|---|---|---|
| fit (to 2020) | +5.2 pts (3906 days) | +2.9 pts (3884 days) |
| validation 2021-22 | +5.1 pts (363 days) | +2.6 pts (140 days) |
| holdout 2023 to Nov 2025 | +5.0 pts (291 days) | +2.7 pts (439 days) |
| replay Dec 2025 on | +3.8 pts (150 days) | +4.6 pts (89 days) |

QQQ against the VXN (Nasdaq-100 implied vol, from 2001-01-23; descriptive, added after the registered run):

| Window | Days | Mean VXN | Mean realised | Mean gap | Gap > 0 | Worst 5% |
|---|---|---|---|---|---|---|
| fit (to 2020) | 5018 | 25.5% | 21.1% | +4.3 pts | 82% | -7.5 pts |
| validation 2021-22 | 503 | 27.8% | 24.5% | +3.3 pts | 72% | -7.0 pts |
| holdout 2023 to Nov 2025 | 730 | 21.1% | 18.5% | +2.6 pts | 81% | -8.8 pts |
| replay Dec 2025 on | 239 | 24.2% | 21.8% | +2.4 pts | 79% | -14.1 pts |

QQQ in the crashes: 2008 crisis (Sep-Dec 2008): mean gap -4.5 pts; 2008 full bear (Oct 2007-Mar 2009): mean gap +0.6 pts; 2020 Covid crash (Feb 19-Apr 30): mean gap -8.1 pts; 2022 bear market (Jan-Oct): mean gap -0.4 pts; Feb 2018 volatility spike: mean gap -0.5 pts; Aug 2015 flash fall: mean gap +3.8 pts; Aug 2024 carry unwind: mean gap -1.2 pts; Apr 2025 tariff fall: mean gap -5.4 pts.

## 3. The registered evaluation

![[charts/premium-equity.svg]]

Protocol `04ae4c2d34d3160c` in `state/evidence/registry.jsonl`, family `volpremium` (3 variants).

- Verdict: **insufficient evidence**; status **not a candidate**. Overfitting audit: absent (PR 68 not merged): fail closed, nothing in this family is a candidate.
  - min_track_record_confidence: the track has 4655 days; its Sharpe ratio needs 7325 to be told from zero at 95% confidence
  - dsr_family_min: deflated Sharpe at 3 family trial(s) >= threshold (value 0.6766782469736206, threshold 0.95)
  - dsr_global_min: deflated Sharpe at 665 global trial(s) >= threshold (value 0.033924075662099096, threshold 0.95)
  - sharpe_gain_vs_benchmark_min: Sharpe minus the benchmark's Sharpe >= threshold (value -0.2140664623758618, threshold 0.1)
  - sharpe_diff_ci_level: lower end of the 95% block-bootstrap interval of the Sharpe difference > 0 (value -0.5982238939088668, threshold 0.0)
  - risk_review_must_pass: failed liquidity
- Probability of backtest overfitting across the 3 variants: 0.84127
- Trials counted: 665 repository-wide.

| Variant, cash (BIL) included, 2007-Nov 2025 | Total | A year | Worst fall | Worst day |
|---|---|---|---|---|
| V1 always | 34.0% | 1.60% | -3.2% | -0.90% |
| V2 implied high vs HAR | 31.9% | 1.51% | -2.3% | -0.90% |
| V3 V2 and curve not inverted | 29.7% | 1.42% | -2.1% | -0.51% |

## 4. Which options levels the paper accounts support

See [[00 - Vol Surface]] for the levels read from both paper accounts. Alpaca's levels: 0 disabled; 1 covered calls and cash-secured puts; 2 adds buying calls and puts; 3 adds call and put spreads ([docs](https://docs.alpaca.markets/docs/options-trading-overview)); Alpaca enabled level 3 on paper ([changelog](https://docs.alpaca.markets/us/changelog/multi-leg-level-3-options-trading-in-paper)). A defined-risk put spread needs level 3. Raising a level, or turning options on, is an account change that waits for the owner, and the locked risk layer would also need the owner's change (it allows long stock and ETF positions only).

## 5. What the data could not show, and what would

- Real historical option quotes are not free. Everything in sections 1 and 3 uses modelled prices from the VIX with an assumed skew; real crash-day quotes were wider and the skew steeper, which would most likely make the spread seller's results worse.
- ORATS near-end-of-day history (every strike, NBBO, from 2007) costs $599 one time, $99 a month after ([orats.com](https://orats.com/near-eod-data)). Cboe DataShop sells end-of-day quotes per symbol ([datashop](https://datashop.cboe.com/option-quotes-end-of-day-with-calcs)). Not bought: spending waits for the owner, and licensed data could not be committed to this public repository.
- The daily surface from Part A starts collecting real SPY and QQQ skew from 14 Dec 2026. After a few months it can check the skew assumption here (ATM about 0.87 x VIX, slope 4.4).

## Live check of the price model

On 2026-12-11 (VIX 23.25), the real SPY surface from Part A against the model used above:

| 30-day | Real (SPY, Alpaca indicative) | Model |
|---|---|---|
| ATM implied vol | 20.3% (0.87 x VIX) | 20.2% (0.87 x VIX) |
| Strike 90% of forward minus ATM | +8.8 pts | +10.2 pts |

One day is not a calibration; the surface history will be.

## Proposed next steps (none started)

1. Leave Part B at findings. At the 1% risk limit the premium added 0.31% a year on top of cash (modelled), which does not clear the evidence bar or come near SPY.
2. Ledger proposal for claude-1 (only claude-1 writes the ledger): "Sell 1-month SPX put spreads when the VIX is above a HAR forecast": dead at our limits (modelled prices); the gap itself is real.
3. Keep the surface running for context, and re-check the skew assumption after three months of data.

> [!warning] Known biases
> Modelled option prices; the gap statistics were printed once before the protocol was registered (rules were not changed after); 2007-2025 is studied history; SPX options are European and cash-settled while the accounts could only use SPY/QQQ options (American, early assignment).

Related: [[00 - Vol Surface]] · [[00 - Research Loop]]
