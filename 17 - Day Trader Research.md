---
type: research
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-06
tags:
  - type/research
  - department/trading
  - trading-bot
  - day-trading
  - research
---

# 17 - Day Trader Research

The live day trader's exact rules replayed on every session since 2016 for SPY and QQQ (5,494 symbol-days of real 5-minute prices), measured in R (1R = the planned risk on a trade, so +0.10 means each trade earns a tenth of what it risks, on average). Costs of 2 bp per round trip are included.

**Live rules:** 5,364 trades, 48% winners, average **-0.022R**, profit factor 0.96. Exits: 2,287 stops, 1,846 targets, 1,231 at the 15:55 close.

A change only counts if it improves **both** halves of the history (2016-2020 and 2021-now). Anything that helps in one half only is probably luck.

## Targets

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| 1.5x range (live) | 5364 | 48% | -0.022 | 0.96 | -0.074 | +0.020 | -191.4 |
| 1.0x range | 5364 | 54% | -0.049 | 0.89 | -0.087 | -0.018 | -265.1 |
| 2.0x range | 5364 | 44% | -0.008 | 0.98 | -0.065 | +0.037 | -170.8 |
| 3.0x range | 5364 | 42% | +0.006 | 1.01 | -0.048 | +0.051 | -127.8 |
| no target, hold to 15:55 | 5364 | 41% | +0.006 | 1.01 | -0.048 | +0.049 | -152.6 |

## Filters (on the live 1.5x target)

| Filter | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Trend: trade only with the 20-day average | 2898 | 50% | +0.024 | 1.05 | -0.038 | +0.074 | -67.7 |
| Trend: trade only with the 50-day average | 2889 | 49% | +0.004 | 1.01 | -0.043 | +0.043 | -78.3 |
| Skip wide ranges (range > 60% of daily ATR) | 5081 | 47% | -0.022 | 0.95 | -0.073 | +0.018 | -175.9 |
| Skip narrow ranges (range < 20% of daily ATR) | 4437 | 48% | -0.015 | 0.97 | -0.060 | +0.022 | -144.1 |
| Breakout before 10:30 only | 4787 | 48% | -0.015 | 0.97 | -0.063 | +0.022 | -142.6 |
| Breakout after 10:30 only | 577 | 45% | -0.079 | 0.82 | -0.151 | +0.003 | -63.8 |
| Trade with the gap (gap and breakout same way) | 2671 | 48% | -0.004 | 0.99 | -0.047 | +0.030 | -66.2 |
| Skip big gaps (over 1%) | 4719 | 47% | -0.030 | 0.94 | -0.082 | +0.014 | -195.9 |
| Skip high-volatility regimes (20-day vol > 25%) | 4551 | 48% | -0.021 | 0.96 | -0.071 | +0.020 | -158.8 |
| Only high-volatility regimes (20-day vol > 18%) | 1762 | 46% | -0.050 | 0.90 | -0.074 | -0.036 | -101.5 |
| Longs only | 2790 | 50% | +0.003 | 1.01 | -0.024 | +0.024 | -53.4 |
| Shorts only | 2574 | 45% | -0.048 | 0.91 | -0.129 | +0.016 | -154.7 |
| SPY and QQQ break the same way | 4318 | 52% | +0.065 | 1.15 | +0.013 | +0.105 | -38.9 |
| Against yesterday's move (mean reversion) | 2701 | 47% | -0.033 | 0.93 | -0.075 | +0.003 | -119.9 |
| With the 5-day move | 2669 | 49% | -0.002 | 0.99 | -0.048 | +0.036 | -83.8 |

Passes both halves: Trend: trade only with the 20-day average, Trend: trade only with the 50-day average, Skip narrow ranges (range < 20% of daily ATR), Breakout before 10:30 only, Trade with the gap (gap and breakout same way), Longs only, SPY and QQQ break the same way, With the 5-day move

## Combinations that beat either filter alone in both halves

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Trend: trade only with the 20-day average + Skip narrow ranges (range < 20% of daily ATR) | 2417 | 50% | +0.029 | 1.06 | -0.035 | +0.083 | -62.6 |
| Trend: trade only with the 20-day average + Trade with the gap (gap and breakout same way) | 1672 | 52% | +0.064 | 1.14 | +0.016 | +0.104 | -26.6 |
| Trend: trade only with the 20-day average + SPY and QQQ break the same way | 2352 | 54% | +0.116 | 1.28 | +0.042 | +0.175 | -32.9 |
| Trend: trade only with the 50-day average + Skip narrow ranges (range < 20% of daily ATR) | 2385 | 49% | +0.007 | 1.02 | -0.041 | +0.048 | -66.1 |
| Trend: trade only with the 50-day average + Trade with the gap (gap and breakout same way) | 1637 | 52% | +0.051 | 1.11 | +0.009 | +0.087 | -25.0 |
| Trend: trade only with the 50-day average + SPY and QQQ break the same way | 2346 | 53% | +0.091 | 1.21 | +0.036 | +0.137 | -29.1 |
| Skip narrow ranges (range < 20% of daily ATR) + Breakout before 10:30 only | 3909 | 48% | -0.005 | 0.99 | -0.047 | +0.029 | -108.6 |
| Skip narrow ranges (range < 20% of daily ATR) + Trade with the gap (gap and breakout same way) | 2223 | 48% | -0.002 | 1.00 | -0.044 | +0.032 | -63.5 |
| Breakout before 10:30 only + Trade with the gap (gap and breakout same way) | 2386 | 49% | +0.006 | 1.01 | -0.028 | +0.032 | -44.5 |
| Trade with the gap (gap and breakout same way) + Longs only | 1567 | 51% | +0.033 | 1.07 | +0.004 | +0.057 | -25.7 |
| Trade with the gap (gap and breakout same way) + SPY and QQQ break the same way | 2156 | 53% | +0.094 | 1.21 | +0.052 | +0.125 | -23.1 |
| Trade with the gap (gap and breakout same way) + With the 5-day move | 1356 | 51% | +0.041 | 1.09 | +0.032 | +0.048 | -19.2 |
| SPY and QQQ break the same way + With the 5-day move | 2142 | 53% | +0.100 | 1.23 | +0.052 | +0.139 | -27.1 |

## The pair rule without hindsight

The 'SPY and QQQ break the same way' filter above peeks ahead: at SPY's breakout you may not yet know which way QQQ will go. Here each symbol is entered only after BOTH have broken out the same way, at the next bar after the later breakout - exactly what the live bot could do.

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Confirmed pair, target 1.5x range (live) | 4317 | 50% | -0.002 | 0.99 | -0.055 | +0.038 | -123.6 |
| Confirmed pair, target 1.0x range | 4317 | 56% | -0.033 | 0.92 | -0.077 | +0.001 | -185.7 |
| Confirmed pair, target 2.0x range | 4317 | 47% | +0.014 | 1.03 | -0.041 | +0.056 | -99.3 |
| Confirmed pair, target 3.0x range | 4317 | 44% | +0.023 | 1.05 | -0.031 | +0.064 | -95.6 |
| Confirmed pair, target no target, hold to 15:55 | 4317 | 43% | +0.022 | 1.04 | -0.033 | +0.066 | -110.6 |
| Confirmed pair + Trend: trade only with the 20-day average | 2371 | 53% | +0.049 | 1.11 | -0.024 | +0.107 | -61.8 |
| Confirmed pair + With the 5-day move | 2142 | 52% | +0.035 | 1.08 | -0.013 | +0.075 | -48.7 |
| Confirmed pair + Trade with the gap (gap and breakout same way) | 2156 | 51% | +0.024 | 1.05 | -0.018 | +0.056 | -52.1 |
| Confirmed pair + Skip narrow ranges (range < 20% of daily ATR) | 3602 | 49% | -0.002 | 1.00 | -0.049 | +0.035 | -109.4 |

## Exits and stops on the rule now live (pair confirmed + 20-day trend)

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Live rule now, target 1.5x range (live) | 2371 | 53% | +0.049 | 1.11 | -0.024 | +0.107 | -41.3 |
| Live rule now, target 1.5x range (live), stop at the range middle | 2370 | 41% | +0.020 | 1.03 | -0.068 | +0.089 | -94.5 |
| Live rule now, target 1.0x range | 2371 | 58% | +0.010 | 1.03 | -0.039 | +0.048 | -39.6 |
| Live rule now, target 1.0x range, stop at the range middle | 2370 | 46% | -0.034 | 0.94 | -0.091 | +0.012 | -127.1 |
| Live rule now, target 2.0x range | 2371 | 50% | +0.065 | 1.14 | -0.021 | +0.132 | -39.7 |
| Live rule now, target 2.0x range, stop at the range middle | 2370 | 38% | +0.043 | 1.07 | -0.063 | +0.126 | -89.0 |
| Live rule now, target 3.0x range | 2371 | 48% | +0.084 | 1.18 | +0.002 | +0.148 | -33.6 |
| Live rule now, target 3.0x range, stop at the range middle | 2370 | 36% | +0.074 | 1.11 | -0.037 | +0.162 | -79.5 |
| Live rule now, target no target, hold to 15:55 | 2371 | 47% | +0.088 | 1.18 | +0.012 | +0.147 | -39.9 |
| Live rule now, target no target, hold to 15:55, stop at the range middle | 2370 | 35% | +0.083 | 1.12 | -0.026 | +0.168 | -82.4 |

## Adding more index ETFs

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| IWM on the live rule (SPY+QQQ confirm, IWM breaks too, 20-day trend, 3x target) | 911 | 46% | -0.005 | 0.99 | -0.009 | -0.002 | -22.8 |
| DIA on the live rule (SPY+QQQ confirm, DIA breaks too, 20-day trend, 3x target) | 942 | 45% | -0.030 | 0.94 | -0.106 | +0.039 | -60.6 |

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
| 2026 | 465 | -0.024 | -10.9 | 213 | +0.055 | +11.8 |

## Recommendation

**Live since 30 Nov 2026:** both SPY and QQQ must break out the same way, only with the 20-day trend, target 3x the opening range. 2,371 trades since 2016, average +0.084R (+0.002 in 2016-20, +0.148 in 2021-now), profitable in 9 of 11 calendar years. Chosen from the tests above, so expect live results somewhat below these numbers. The Bot Brain compares the two every day.

Plain-English summary: [[13 - The Live Rules and the Evidence]].

## Try to kill it (breaker tests on the live rule)

- Before 2023-08-28: 1658 trades, +0.060R avg, +99.9R total
- Last 30% of history (from 2023-08-28): 713 trades, +0.138R avg, +98.3R total
- Same, at double costs: 713 trades, +0.082R avg, +58.8R total
- 2020 at double costs: 215 trades, -0.010R avg, -2.2R total
- 2022 at double costs: 227 trades, +0.142R avg, +32.1R total

**Verdict: survived.** The rule was chosen with all of this history in view, so this is a robustness check, not a true holdout; the real sealed test is the live paper period since 30 Nov 2026. Result logged in the hypothesis ledger (state/hypotheses.json).

Back to [[12 - Live Day Trading]] · [[16 - Bot Brain]]
