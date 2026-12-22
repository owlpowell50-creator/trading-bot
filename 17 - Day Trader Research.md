---
type: research
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-22
tags:
  - type/research
  - department/trading
  - trading-bot
  - day-trading
  - research
---

# 17 - Day Trader Research

The live day trader's exact rules replayed on every session since 2016 for SPY and QQQ (5,516 symbol-days of real 5-minute prices), measured in R (1R = the planned risk on a trade, so +0.10 means each trade earns a tenth of what it risks, on average). Costs of 2 bp per round trip are included.

**Live rules:** 5,386 trades, 48% winners, average **-0.021R**, profit factor 0.96. Exits: 2,295 stops, 1,854 targets, 1,237 at the 15:55 close.

A change only counts if it improves **both** halves of the history (2016-2020 and 2021-now). Anything that helps in one half only is probably luck.

## Targets

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| 1.5x range (live) | 5386 | 48% | -0.021 | 0.96 | -0.074 | +0.021 | -191.4 |
| 1.0x range | 5386 | 54% | -0.049 | 0.89 | -0.087 | -0.018 | -266.4 |
| 2.0x range | 5386 | 44% | -0.007 | 0.99 | -0.065 | +0.038 | -170.8 |
| 3.0x range | 5386 | 42% | +0.007 | 1.01 | -0.048 | +0.052 | -127.8 |
| no target, hold to 15:55 | 5386 | 41% | +0.007 | 1.01 | -0.048 | +0.050 | -152.6 |

## Filters (on the live 1.5x target)

| Filter | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Trend: trade only with the 20-day average | 2911 | 50% | +0.026 | 1.06 | -0.038 | +0.077 | -67.7 |
| Trend: trade only with the 50-day average | 2901 | 49% | +0.004 | 1.01 | -0.043 | +0.044 | -78.3 |
| Skip wide ranges (range > 60% of daily ATR) | 5100 | 47% | -0.022 | 0.95 | -0.073 | +0.017 | -175.9 |
| Skip narrow ranges (range < 20% of daily ATR) | 4457 | 48% | -0.014 | 0.97 | -0.060 | +0.024 | -144.1 |
| Breakout before 10:30 only | 4806 | 48% | -0.014 | 0.97 | -0.063 | +0.023 | -142.6 |
| Breakout after 10:30 only | 580 | 45% | -0.078 | 0.82 | -0.151 | +0.004 | -63.8 |
| Trade with the gap (gap and breakout same way) | 2682 | 48% | -0.003 | 0.99 | -0.047 | +0.031 | -66.2 |
| Skip big gaps (over 1%) | 4736 | 47% | -0.030 | 0.94 | -0.082 | +0.014 | -195.9 |
| Skip high-volatility regimes (20-day vol > 25%) | 4551 | 48% | -0.021 | 0.96 | -0.071 | +0.020 | -158.8 |
| Only high-volatility regimes (20-day vol > 18%) | 1784 | 46% | -0.049 | 0.90 | -0.074 | -0.033 | -101.5 |
| Longs only | 2800 | 50% | +0.003 | 1.01 | -0.024 | +0.025 | -53.4 |
| Shorts only | 2586 | 45% | -0.047 | 0.91 | -0.129 | +0.017 | -154.7 |
| SPY and QQQ break the same way | 4336 | 52% | +0.065 | 1.15 | +0.013 | +0.106 | -38.9 |
| Against yesterday's move (mean reversion) | 2709 | 47% | -0.032 | 0.93 | -0.075 | +0.004 | -119.9 |
| With the 5-day move | 2680 | 49% | -0.001 | 1.00 | -0.048 | +0.039 | -83.8 |

Passes both halves: Trend: trade only with the 20-day average, Trend: trade only with the 50-day average, Skip narrow ranges (range < 20% of daily ATR), Breakout before 10:30 only, Trade with the gap (gap and breakout same way), Longs only, SPY and QQQ break the same way, With the 5-day move

## Combinations that beat either filter alone in both halves

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Trend: trade only with the 20-day average + Skip narrow ranges (range < 20% of daily ATR) | 2429 | 50% | +0.032 | 1.07 | -0.035 | +0.087 | -62.6 |
| Trend: trade only with the 20-day average + Trade with the gap (gap and breakout same way) | 1678 | 52% | +0.065 | 1.15 | +0.016 | +0.106 | -26.6 |
| Trend: trade only with the 20-day average + SPY and QQQ break the same way | 2363 | 55% | +0.118 | 1.28 | +0.042 | +0.178 | -32.9 |
| Trend: trade only with the 50-day average + Skip narrow ranges (range < 20% of daily ATR) | 2396 | 49% | +0.008 | 1.02 | -0.041 | +0.049 | -66.1 |
| Trend: trade only with the 50-day average + Trade with the gap (gap and breakout same way) | 1642 | 52% | +0.052 | 1.11 | +0.009 | +0.087 | -25.0 |
| Trend: trade only with the 50-day average + SPY and QQQ break the same way | 2356 | 53% | +0.092 | 1.21 | +0.036 | +0.137 | -29.1 |
| Skip narrow ranges (range < 20% of daily ATR) + Breakout before 10:30 only | 3926 | 48% | -0.004 | 0.99 | -0.047 | +0.030 | -108.6 |
| Skip narrow ranges (range < 20% of daily ATR) + Trade with the gap (gap and breakout same way) | 2233 | 48% | -0.001 | 1.00 | -0.044 | +0.034 | -63.5 |
| Breakout before 10:30 only + Trade with the gap (gap and breakout same way) | 2395 | 49% | +0.007 | 1.01 | -0.028 | +0.033 | -44.5 |
| Trade with the gap (gap and breakout same way) + Longs only | 1573 | 51% | +0.033 | 1.07 | +0.004 | +0.057 | -25.7 |
| Trade with the gap (gap and breakout same way) + SPY and QQQ break the same way | 2164 | 53% | +0.094 | 1.22 | +0.052 | +0.126 | -23.1 |
| Trade with the gap (gap and breakout same way) + With the 5-day move | 1360 | 51% | +0.042 | 1.09 | +0.032 | +0.049 | -19.2 |
| SPY and QQQ break the same way + With the 5-day move | 2151 | 53% | +0.102 | 1.24 | +0.052 | +0.143 | -27.1 |

## The pair rule without hindsight

The 'SPY and QQQ break the same way' filter above peeks ahead: at SPY's breakout you may not yet know which way QQQ will go. Here each symbol is entered only after BOTH have broken out the same way, at the next bar after the later breakout - exactly what the live bot could do.

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Confirmed pair, target 1.5x range (live) | 4335 | 50% | -0.002 | 1.00 | -0.055 | +0.039 | -123.6 |
| Confirmed pair, target 1.0x range | 4335 | 56% | -0.033 | 0.92 | -0.077 | +0.001 | -185.7 |
| Confirmed pair, target 2.0x range | 4335 | 47% | +0.015 | 1.03 | -0.041 | +0.058 | -99.3 |
| Confirmed pair, target 3.0x range | 4335 | 44% | +0.024 | 1.05 | -0.031 | +0.066 | -95.6 |
| Confirmed pair, target no target, hold to 15:55 | 4335 | 43% | +0.024 | 1.05 | -0.033 | +0.067 | -110.6 |
| Confirmed pair + Trend: trade only with the 20-day average | 2382 | 53% | +0.051 | 1.12 | -0.024 | +0.110 | -61.8 |
| Confirmed pair + With the 5-day move | 2151 | 52% | +0.038 | 1.09 | -0.013 | +0.079 | -48.7 |
| Confirmed pair + Trade with the gap (gap and breakout same way) | 2164 | 51% | +0.024 | 1.06 | -0.018 | +0.057 | -52.1 |
| Confirmed pair + Skip narrow ranges (range < 20% of daily ATR) | 3618 | 49% | -0.001 | 1.00 | -0.049 | +0.037 | -109.4 |

## Exits and stops on the rule now live (pair confirmed + 20-day trend)

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Live rule now, target 1.5x range (live) | 2382 | 53% | +0.051 | 1.12 | -0.024 | +0.110 | -41.3 |
| Live rule now, target 1.5x range (live), stop at the range middle | 2381 | 41% | +0.023 | 1.04 | -0.068 | +0.094 | -94.5 |
| Live rule now, target 1.0x range | 2382 | 58% | +0.011 | 1.03 | -0.039 | +0.050 | -38.6 |
| Live rule now, target 1.0x range, stop at the range middle | 2381 | 46% | -0.032 | 0.94 | -0.091 | +0.015 | -124.6 |
| Live rule now, target 2.0x range | 2382 | 50% | +0.068 | 1.15 | -0.021 | +0.137 | -39.7 |
| Live rule now, target 2.0x range, stop at the range middle | 2381 | 38% | +0.047 | 1.07 | -0.063 | +0.133 | -89.0 |
| Live rule now, target 3.0x range | 2382 | 48% | +0.087 | 1.18 | +0.002 | +0.153 | -33.6 |
| Live rule now, target 3.0x range, stop at the range middle | 2381 | 36% | +0.079 | 1.12 | -0.037 | +0.170 | -79.5 |
| Live rule now, target no target, hold to 15:55 | 2382 | 47% | +0.091 | 1.19 | +0.012 | +0.152 | -39.9 |
| Live rule now, target no target, hold to 15:55, stop at the range middle | 2381 | 36% | +0.088 | 1.13 | -0.026 | +0.176 | -82.4 |

## The hours the live bot really trades

The rows above count every entry up to 15:05 New York. The live bot can act on only the first of these three groups. Measured on history already used to choose the rule, so it describes the gap and proves nothing new.

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| Entered before 10:45 (the live bot trades these) | 2142 | 48% | +0.093 | 1.19 | +0.019 | +0.148 | -29.5 |
| Entered 10:45 to 14:20 (no session running) | 234 | 47% | +0.042 | 1.11 | -0.122 | +0.228 | -14.0 |
| Entered 14:20 to 15:05 (close session, which never enters) | 6 | 33% | -0.254 | 0.23 | -0.059 | -0.642 | -1.7 |

## Adding more index ETFs

| Version | Trades | Win | Avg R | PF | Avg R 2016-20 | Avg R 2021-now | Worst run (R) |
|---|---|---|---|---|---|---|---|
| IWM on the live rule (SPY+QQQ confirm, IWM breaks too, 20-day trend, 3x target) | 917 | 46% | -0.003 | 0.99 | -0.009 | +0.001 | -22.8 |
| DIA on the live rule (SPY+QQQ confirm, DIA breaks too, 20-day trend, 3x target) | 947 | 45% | -0.028 | 0.94 | -0.106 | +0.042 | -60.6 |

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
| 2026 | 487 | -0.018 | -8.6 | 224 | +0.091 | +20.3 |

## Recommendation

**Live since 30 Nov 2026:** both SPY and QQQ must break out the same way, only with the 20-day trend, target 3x the opening range. 2,382 trades since 2016, average +0.087R (+0.002 in 2016-20, +0.153 in 2021-now), profitable in 9 of 11 calendar years. Chosen from the tests above, so expect live results somewhat below these numbers. The Bot Brain compares the two every day.

How it trades each day: [[12 - Live Day Trading]].

## Try to kill it (breaker tests on the live rule)

- Before 2023-09-08: 1667 trades, +0.058R avg, +97.3R total
- Last 30% of history (from 2023-09-08): 715 trades, +0.153R avg, +109.5R total
- Same, at double costs: 715 trades, +0.098R avg, +70.1R total
- 2020 at double costs: 215 trades, -0.010R avg, -2.2R total
- 2022 at double costs: 227 trades, +0.142R avg, +32.1R total

**Verdict: survived.** The rule was chosen with all of this history in view, so this is a robustness check, not a true holdout; the real sealed test is the live paper period since 30 Nov 2026. Result logged in the hypothesis ledger (state/hypotheses.json).

Back to [[12 - Live Day Trading]] · [[16 - Bot Brain]]
