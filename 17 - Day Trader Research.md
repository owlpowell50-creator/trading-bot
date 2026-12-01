---
type: research
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-01
tags:
  - type/research
  - department/trading
  - trading-bot
  - day-trading
  - research
---

# 17 - Day Trader Research

The live day trader's exact rules replayed on every session since 2016 for SPY and QQQ (5,486 symbol-days of real 5-minute prices), measured in R (1R = the planned risk on a trade, so +0.10 means each trade earns a tenth of what it risks, on average). Costs of 2 bp per round trip are included.

**Live rules:** 5,356 trades, 47% winners, average **-0.022R**, profit factor 0.95. Exits: 2,285 stops, 1,842 targets, 1,229 at the 15:55 close.

A change only counts if it improves **both** halves of the history (2016-2020 and 2021-now). Anything that helps in one half only is probably luck.

## Targets

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| 1.5x range (live) | 5356 | 47% | -0.022 | 0.95 | -0.074 | +0.020 | -191.4 |
| 1.0x range | 5356 | 54% | -0.049 | 0.89 | -0.087 | -0.018 | -264.5 |
| 2.0x range | 5356 | 44% | -0.008 | 0.98 | -0.065 | +0.037 | -170.8 |
| 3.0x range | 5356 | 42% | +0.006 | 1.01 | -0.048 | +0.050 | -127.8 |
| no target, hold to 15:55 | 5356 | 41% | +0.006 | 1.01 | -0.048 | +0.049 | -152.6 |

## Filters (on the live 1.5x target)

| Filter | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Trend: trade only with the 20-day average | 2891 | 50% | +0.024 | 1.05 | -0.038 | +0.073 | -67.7 |
| Trend: trade only with the 50-day average | 2887 | 49% | +0.003 | 1.01 | -0.043 | +0.042 | -78.3 |
| Skip wide ranges (range > 60% of daily ATR) | 5073 | 47% | -0.023 | 0.95 | -0.073 | +0.017 | -175.9 |
| Skip narrow ranges (range < 20% of daily ATR) | 4433 | 48% | -0.015 | 0.97 | -0.060 | +0.022 | -144.1 |
| Breakout before 10:30 only | 4779 | 48% | -0.015 | 0.97 | -0.063 | +0.021 | -142.6 |
| Breakout after 10:30 only | 577 | 45% | -0.079 | 0.82 | -0.151 | +0.003 | -63.8 |
| Trade with the gap (gap and breakout same way) | 2667 | 48% | -0.004 | 0.99 | -0.047 | +0.030 | -66.2 |
| Skip big gaps (over 1%) | 4712 | 47% | -0.030 | 0.94 | -0.082 | +0.013 | -195.9 |
| Skip high-volatility regimes (20-day vol > 25%) | 4551 | 48% | -0.021 | 0.96 | -0.071 | +0.020 | -158.8 |
| Only high-volatility regimes (20-day vol > 18%) | 1754 | 46% | -0.052 | 0.90 | -0.074 | -0.038 | -101.5 |
| Longs only | 2784 | 50% | +0.002 | 1.00 | -0.024 | +0.024 | -53.4 |
| Shorts only | 2572 | 45% | -0.049 | 0.90 | -0.129 | +0.016 | -154.7 |
| SPY and QQQ break the same way | 4310 | 52% | +0.064 | 1.14 | +0.013 | +0.105 | -38.9 |
| Against yesterday's move (mean reversion) | 2697 | 47% | -0.034 | 0.93 | -0.075 | +0.000 | -119.9 |
| With the 5-day move | 2663 | 49% | -0.003 | 0.99 | -0.048 | +0.035 | -83.8 |

Passes both halves: Trend: trade only with the 20-day average, Trend: trade only with the 50-day average, Skip narrow ranges (range < 20% of daily ATR), Breakout before 10:30 only, Trade with the gap (gap and breakout same way), Skip high-volatility regimes (20-day vol > 25%), Longs only, SPY and QQQ break the same way, With the 5-day move

## Combinations that beat either filter alone in both halves

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Trend: trade only with the 20-day average + Skip narrow ranges (range < 20% of daily ATR) | 2413 | 50% | +0.029 | 1.06 | -0.035 | +0.082 | -62.6 |
| Trend: trade only with the 20-day average + Trade with the gap (gap and breakout same way) | 1668 | 52% | +0.064 | 1.14 | +0.016 | +0.104 | -26.6 |
| Trend: trade only with the 20-day average + SPY and QQQ break the same way | 2345 | 54% | +0.116 | 1.28 | +0.042 | +0.175 | -32.9 |
| Trend: trade only with the 50-day average + Skip narrow ranges (range < 20% of daily ATR) | 2383 | 49% | +0.007 | 1.01 | -0.041 | +0.047 | -66.1 |
| Trend: trade only with the 50-day average + Trade with the gap (gap and breakout same way) | 1635 | 51% | +0.051 | 1.11 | +0.009 | +0.086 | -25.0 |
| Trend: trade only with the 50-day average + Skip high-volatility regimes (20-day vol > 25%) | 2453 | 50% | +0.012 | 1.02 | -0.032 | +0.049 | -56.3 |
| Trend: trade only with the 50-day average + SPY and QQQ break the same way | 2344 | 53% | +0.091 | 1.21 | +0.036 | +0.136 | -29.1 |
| Skip narrow ranges (range < 20% of daily ATR) + Breakout before 10:30 only | 3905 | 48% | -0.005 | 0.99 | -0.047 | +0.028 | -108.6 |
| Skip narrow ranges (range < 20% of daily ATR) + Trade with the gap (gap and breakout same way) | 2221 | 48% | -0.003 | 0.99 | -0.044 | +0.031 | -63.5 |
| Skip narrow ranges (range < 20% of daily ATR) + Skip high-volatility regimes (20-day vol > 25%) | 3798 | 48% | -0.013 | 0.97 | -0.056 | +0.024 | -123.8 |
| Breakout before 10:30 only + Trade with the gap (gap and breakout same way) | 2382 | 49% | +0.006 | 1.01 | -0.028 | +0.032 | -44.5 |
| Trade with the gap (gap and breakout same way) + Longs only | 1565 | 51% | +0.033 | 1.07 | +0.004 | +0.057 | -25.7 |
| Trade with the gap (gap and breakout same way) + SPY and QQQ break the same way | 2152 | 53% | +0.093 | 1.21 | +0.052 | +0.125 | -23.1 |
| Trade with the gap (gap and breakout same way) + With the 5-day move | 1354 | 51% | +0.041 | 1.09 | +0.032 | +0.048 | -19.2 |
| Skip high-volatility regimes (20-day vol > 25%) + SPY and QQQ break the same way | 3638 | 52% | +0.067 | 1.15 | +0.016 | +0.109 | -38.9 |
| SPY and QQQ break the same way + With the 5-day move | 2136 | 53% | +0.100 | 1.23 | +0.052 | +0.139 | -27.1 |

## The pair rule without hindsight

The 'SPY and QQQ break the same way' filter above peeks ahead: at SPY's breakout you may not yet know which way QQQ will go. Here each symbol is entered only after BOTH have broken out the same way, at the next bar after the later breakout - exactly what the live bot could do.

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Confirmed pair, target 1.5x range (live) | 4309 | 50% | -0.003 | 0.99 | -0.055 | +0.037 | -123.6 |
| Confirmed pair, target 1.0x range | 4309 | 56% | -0.033 | 0.92 | -0.077 | +0.001 | -185.7 |
| Confirmed pair, target 2.0x range | 4309 | 47% | +0.014 | 1.03 | -0.041 | +0.056 | -99.3 |
| Confirmed pair, target 3.0x range | 4309 | 44% | +0.022 | 1.05 | -0.031 | +0.064 | -95.6 |
| Confirmed pair, target no target, hold to 15:55 | 4309 | 43% | +0.022 | 1.04 | -0.033 | +0.066 | -110.6 |
| Confirmed pair + Trend: trade only with the 20-day average | 2364 | 53% | +0.049 | 1.11 | -0.024 | +0.106 | -61.8 |
| Confirmed pair + With the 5-day move | 2136 | 52% | +0.035 | 1.08 | -0.013 | +0.074 | -48.7 |
| Confirmed pair + Trade with the gap (gap and breakout same way) | 2152 | 51% | +0.023 | 1.05 | -0.018 | +0.055 | -52.1 |
| Confirmed pair + Skip narrow ranges (range < 20% of daily ATR) | 3598 | 49% | -0.002 | 0.99 | -0.049 | +0.035 | -109.4 |

## Exits and stops on the rule now live (pair confirmed + 20-day trend)

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Live rule now, target 1.5x range (live) | 2364 | 53% | +0.049 | 1.11 | -0.024 | +0.106 | -41.3 |
| Live rule now, target 1.5x range (live), stop at the range middle | 2363 | 41% | +0.020 | 1.03 | -0.068 | +0.090 | -94.5 |
| Live rule now, target 1.0x range | 2364 | 58% | +0.010 | 1.03 | -0.039 | +0.048 | -38.9 |
| Live rule now, target 1.0x range, stop at the range middle | 2363 | 46% | -0.033 | 0.94 | -0.091 | +0.012 | -125.7 |
| Live rule now, target 2.0x range | 2364 | 50% | +0.065 | 1.14 | -0.021 | +0.133 | -39.7 |
| Live rule now, target 2.0x range, stop at the range middle | 2363 | 38% | +0.044 | 1.07 | -0.063 | +0.129 | -89.0 |
| Live rule now, target 3.0x range | 2364 | 48% | +0.084 | 1.18 | +0.002 | +0.149 | -33.6 |
| Live rule now, target 3.0x range, stop at the range middle | 2363 | 36% | +0.076 | 1.11 | -0.037 | +0.165 | -79.5 |
| Live rule now, target no target, hold to 15:55 | 2364 | 47% | +0.088 | 1.18 | +0.012 | +0.148 | -39.9 |
| Live rule now, target no target, hold to 15:55, stop at the range middle | 2363 | 35% | +0.084 | 1.12 | -0.026 | +0.171 | -82.4 |

## Adding more index ETFs

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| IWM on the live rule (SPY+QQQ confirm, IWM breaks too, 20-day trend, 3x target) | 909 | 46% | -0.006 | 0.99 | -0.009 | -0.004 | -22.8 |
| DIA on the live rule (SPY+QQQ confirm, DIA breaks too, 20-day trend, 3x target) | 941 | 45% | -0.030 | 0.94 | -0.106 | +0.040 | -60.6 |

## By year: original rules vs the rules now live

| Year | Original trades | Original avg R | Original total R | Now-live trades | Now-live avg R | Now-live total R |
|---|---|---|---|---|---|---|
| 2016 | 401 | -0.095 | -38.2 | 184 | -0.117 | -21.4 |
| 2017 | 498 | -0.112 | -55.6 | 201 | -0.098 | -19.7 |
| 2018 | 498 | -0.041 | -20.5 | 223 | +0.146 | +32.6 |
| 2019 | 498 | -0.046 | -23.0 | 222 | +0.019 | +4.2 |
| 2020 | 500 | -0.079 | -39.7 | 215 | +0.030 | +6.5 |
| 2021 | 502 | +0.083 | +41.5 | 236 | +0.179 | +42.4 |
| 2022 | 500 | +0.021 | +10.3 | 227 | +0.169 | +38.3 |
| 2023 | 498 | -0.007 | -3.6 | 224 | +0.157 | +35.2 |
| 2024 | 504 | -0.003 | -1.3 | 212 | +0.119 | +25.1 |
| 2025 | 500 | +0.049 | +24.6 | 214 | +0.202 | +43.2 |
| 2026 | 457 | -0.029 | -13.2 | 206 | +0.058 | +12.0 |

## Recommendation

**Live since 30 Nov 2026:** both SPY and QQQ must break out the same way, only with the 20-day trend, target 3x the opening range. 2,364 trades since 2016, average +0.084R (+0.002 in 2016-20, +0.149 in 2021-now), profitable in 9 of 11 calendar years. Chosen from the tests above, so expect live results somewhat below these numbers. The Bot Brain compares the two every day.

Plain-English summary: [[13 - The Live Rules and the Evidence]].

## Try to kill it (breaker tests on the live rule)

- Before 2023-08-22: 1654 trades, +0.057R avg, +93.8R total
- Last 30% of history (from 2023-08-22): 710 trades, +0.147R avg, +104.6R total
- Same, at double costs: 710 trades, +0.092R avg, +65.1R total
- 2020 at double costs: 215 trades, -0.010R avg, -2.2R total
- 2022 at double costs: 227 trades, +0.142R avg, +32.1R total

**Verdict: survived.** The rule was chosen with all of this history in view, so this is a robustness check, not a true holdout; the real sealed test is the live paper period since 30 Nov 2026. Result logged in the hypothesis ledger (state/hypotheses.json).

Back to [[12 - Live Day Trading]] · [[16 - Bot Brain]]
