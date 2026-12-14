---
categories:
  - "[[Research]]"
type: research
updated: 2026-12-14
tags:
  - candlesticks
  - machine-learning
  - research-loop
---

# Candlestick patterns and machine learning

Owner's ask (14 Dec 2026, ticket 17): can machine learning recognise candlestick patterns, and does recognising them predict anything? Research only: nothing here trades or changes a bot.

> [!summary] Result
> **Recognition works; prediction does not.** No candlestick pattern beats random candles of the same year and regime after costs.
> The small neural network labels unseen candles (2021 to Nov 2025) with 86.8% accuracy (96.5% of the pattern candles found, but it also calls some plain candles patterns: always answering 'none' scores 75.7%); logistic regression on the same numbers gets 54.1%. Of 102 pattern x horizon x label-source tests, 5 had p < 0.05 in 2010-2020 before correction (about 5 expected by luck) and 0 directional ones survived Holm over all 102 trials. Protocol `5043d8f19a6c151f`, verdict **rejected**.

## How it was tested

- Pre-registered in `tools/candles/PREREG.md` (committed and pushed before the run).
- Data: daily OHLC of 58 ETFs (`data/loop/prices.csv`), from 2010-01-04 (the first day with a regime label).
- Candle as numbers: upper-wick, body and lower-wick shares of the day's range, and its size against the last 20 days; three candles stacked. The `full` set adds where each open/high/low/close sits in the 3-day range and the 5-day trend before each candle.
- 17 rule-based patterns with textbook thresholds (table in PREREG). Classifiers learn those labels.
- Forward test: entry at the next open, exit at the close 1, 5 or 20 days later. Baseline: the same ETF's average over every day of the same calendar year and market regime (`tools.regime`, HMM labels). Cost 20 bp a round trip (repository convention), double cost 40 bp. Bearish patterns are read long-only (step aside).
- p values: random-date test (2,000 draws, same ETFs, a random day of the same year and regime) and a Newey-West t over pattern dates; the larger counts.
- Trials counted: 102 trading tests (17 patterns x 3 horizons x rule or neural-network labels) declared on the evidence registry, plus 4 recognition variants.
- Windows: choose on 2010-2020, confirm on 2021-2022, holdout 2023 to 28 Nov 2025 looked at once (logged in `state/learn/holdout.jsonl`), Dec 2025 onward replay only.

## Recognition (unseen candles, 2021 to Nov 2025)

Always answering "none" would score 75.7%. Class-balanced training trades some plain accuracy for finding the rare patterns, so balanced accuracy is the fairer number.

| Model | Features | Accuracy | Balanced accuracy | Macro F1 | Accuracy on pattern candles |
|---|---|---|---|---|---|
| logistic regression | shares (12) | 39.4% | 72.9% | 0.32 | 72.3% |
| neural network (64) | shares (12) | 49.7% | 77.7% | 0.39 | 75.1% |
| logistic regression | full (27) | 54.1% | 85.9% | 0.40 | 84.0% |
| neural network (64) | full (27) | 86.8% | 96.8% | 0.69 | 96.5% |

Recall by class (neural network, full features):

| Class | Test candles | Recall | Precision |
|---|---|---|---|
| none | 54,119 | 83.7% | 100.0% |
| morning_star | 524 | 99.0% | 47.3% |
| evening_star | 634 | 97.9% | 57.3% |
| three_white_soldiers | 77 | 98.7% | 17.8% |
| three_black_crows | 46 | 97.8% | 14.5% |
| bull_engulfing | 890 | 96.9% | 55.9% |
| bear_engulfing | 1,128 | 95.9% | 62.6% |
| piercing | 165 | 98.2% | 38.7% |
| dark_cloud | 232 | 99.6% | 39.9% |
| bull_harami | 1,303 | 98.2% | 69.0% |
| bear_harami | 1,558 | 96.9% | 68.0% |
| hammer | 935 | 96.9% | 69.9% |
| hanging_man | 1,064 | 98.4% | 68.2% |
| inverted_hammer | 608 | 96.2% | 66.8% |
| shooting_star | 667 | 98.4% | 64.0% |
| bull_marubozu | 1,162 | 96.4% | 54.6% |
| bear_marubozu | 936 | 98.3% | 56.1% |
| doji | 5,466 | 94.4% | 79.3% |

> [!note] What this shows
> Wick and body shares alone are not enough: engulfing, harami, piercing and star patterns are defined by where one candle sits against the one before, and by the trend before it. With those numbers added the network learns the rules almost exactly, and logistic regression cannot, because the rules are AND-combinations of thresholds (not one straight line). That is a statement about copying a rule, not about markets.

Confusion matrix (neural network, full features; rows = rule label, columns = model label):

| true \ predicted | none | morning_ | evening_ | three_wh | three_bl | bull_eng | bear_eng | piercing | dark_clo | bull_har | bear_har | hammer | hanging_ | inverted | shooting | bull_mar | bear_mar | doji |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 45309 | 524 | 415 | 340 | 257 | 653 | 640 | 226 | 298 | 505 | 624 | 355 | 432 | 262 | 311 | 927 | 710 | 1331 |
| morning_star | 0 | 519 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 2 | 0 | 1 |
| evening_star | 1 | 0 | 621 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 3 | 0 | 2 | 3 |
| three_white_soldiers | 0 | 0 | 0 | 76 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| three_black_crows | 0 | 0 | 0 | 0 | 45 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| bull_engulfing | 1 | 11 | 0 | 0 | 0 | 862 | 0 | 8 | 0 | 0 | 0 | 5 | 0 | 2 | 0 | 1 | 0 | 0 |
| bear_engulfing | 3 | 0 | 10 | 0 | 0 | 0 | 1082 | 0 | 22 | 0 | 0 | 1 | 1 | 0 | 3 | 0 | 6 | 0 |
| piercing | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 162 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| dark_cloud | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 231 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| bull_harami | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 20 | 0 | 1279 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| bear_harami | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 25 | 0 | 1509 | 0 | 6 | 0 | 8 | 0 | 0 | 9 |
| hammer | 0 | 2 | 1 | 0 | 0 | 2 | 0 | 0 | 0 | 8 | 1 | 906 | 15 | 0 | 0 | 0 | 0 | 0 |
| hanging_man | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 10 | 0 | 1047 | 0 | 0 | 0 | 0 | 3 |
| inverted_hammer | 2 | 1 | 0 | 0 | 0 | 2 | 0 | 2 | 0 | 6 | 0 | 0 | 0 | 585 | 9 | 0 | 0 | 1 |
| shooting_star | 1 | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 3 | 656 | 0 | 0 | 1 |
| bull_marubozu | 0 | 12 | 0 | 11 | 0 | 18 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1120 | 0 | 0 |
| bear_marubozu | 1 | 0 | 3 | 0 | 8 | 0 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 920 | 0 |
| doji | 0 | 27 | 29 | 0 | 0 | 1 | 2 | 0 | 0 | 53 | 72 | 29 | 34 | 23 | 35 | 0 | 0 | 5161 |

## Does a pattern predict anything?

Rule labels. Tradable excess = direction x (return - baseline) - 20 bp, in basis points; p = the larger of the two tests (one-sided, tradable > 0). Holm over all 102 trials in 2010-2020.

| Pattern | h | Events 2010-20 | Signal 2010-20 | Tradable 2010-20 | p | Holm p | Tradable 2021-22 | p | Tradable holdout | p | Passed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| doji | 1d | 15,646 | +0.3 | n/a | 0.803 | n/a | n/a | n/a | n/a | n/a | no |
| doji | 5d | 15,646 | -1.6 | n/a | 0.790 | n/a | n/a | n/a | n/a | n/a | no |
| doji | 20d | 15,646 | -12.0 | n/a | 0.553 | n/a | n/a | n/a | n/a | n/a | no |
| hammer | 1d | 2,006 | +1.9 | -18.1 | 1.000 | 1.000 | -15.8 | 0.995 | -16.0 | 1.000 | no |
| hammer | 5d | 2,006 | -4.7 | -24.7 | 0.997 | 1.000 | +2.8 | 0.451 | +5.4 | 0.370 | no |
| hammer | 20d | 2,006 | +21.0 | +1.0 | 0.487 | 1.000 | +1.7 | 0.495 | +26.2 | 0.180 | no |
| hanging_man | 1d | 2,940 | +0.2 | -19.8 | 1.000 | 1.000 | -26.7 | 1.000 | -22.3 | 1.000 | no |
| hanging_man | 5d | 2,940 | +10.9 | -9.1 | 0.935 | 1.000 | -5.0 | 0.641 | -8.8 | 0.766 | no |
| hanging_man | 20d | 2,940 | +49.4 | +29.4 | 0.088 | 1.000 | +23.9 | 0.283 | -14.2 | 0.722 | no |
| inverted_hammer | 1d | 1,434 | -1.1 | -21.1 | 1.000 | 1.000 | -18.8 | 0.991 | -19.3 | 1.000 | no |
| inverted_hammer | 5d | 1,434 | +12.4 | -7.6 | 0.836 | 1.000 | +3.9 | 0.437 | +2.9 | 0.429 | no |
| inverted_hammer | 20d | 1,434 | +37.2 | +17.2 | 0.215 | 1.000 | +53.5 | 0.217 | +48.4 | 0.055 | no |
| shooting_star | 1d | 1,528 | +3.9 | -16.1 | 1.000 | 1.000 | -19.9 | 0.996 | -17.1 | 1.000 | no |
| shooting_star | 5d | 1,528 | +5.7 | -14.3 | 0.965 | 1.000 | -39.5 | 0.984 | -7.9 | 0.747 | no |
| shooting_star | 20d | 1,528 | +37.4 | +17.4 | 0.247 | 1.000 | -8.3 | 0.585 | +13.9 | 0.352 | no |
| bull_marubozu | 1d | 2,464 | -2.9 | -22.9 | 1.000 | 1.000 | -24.6 | 1.000 | -20.4 | 1.000 | no |
| bull_marubozu | 5d | 2,464 | -4.5 | -24.5 | 1.000 | 1.000 | -43.5 | 0.993 | -36.4 | 1.000 | no |
| bull_marubozu | 20d | 2,464 | -20.8 | -40.8 | 0.998 | 1.000 | -67.5 | 0.975 | -57.6 | 0.995 | no |
| bear_marubozu | 1d | 2,459 | +0.8 | -19.2 | 1.000 | 1.000 | -19.1 | 0.998 | -20.0 | 1.000 | no |
| bear_marubozu | 5d | 2,459 | -2.1 | -22.1 | 0.999 | 1.000 | -14.9 | 0.781 | -28.9 | 0.990 | no |
| bear_marubozu | 20d | 2,459 | -30.9 | -50.9 | 1.000 | 1.000 | -33.4 | 0.812 | -40.2 | 0.961 | no |
| bull_engulfing | 1d | 1,701 | -0.4 | -20.4 | 1.000 | 1.000 | -17.1 | 0.991 | -22.5 | 1.000 | no |
| bull_engulfing | 5d | 1,701 | -0.1 | -20.1 | 0.990 | 1.000 | -8.5 | 0.652 | -28.6 | 0.976 | no |
| bull_engulfing | 20d | 1,701 | +26.1 | +6.0 | 0.392 | 1.000 | -33.8 | 0.801 | -14.1 | 0.712 | no |
| bear_engulfing | 1d | 2,823 | -1.0 | -21.0 | 1.000 | 1.000 | -19.2 | 0.999 | -21.0 | 1.000 | no |
| bear_engulfing | 5d | 2,823 | +1.9 | -18.1 | 0.998 | 1.000 | -18.8 | 0.855 | -11.2 | 0.808 | no |
| bear_engulfing | 20d | 2,823 | +17.8 | -2.2 | 0.558 | 1.000 | -10.9 | 0.609 | +17.6 | 0.298 | no |
| bull_harami | 1d | 2,719 | +4.4 | -15.6 | 1.000 | 1.000 | -18.5 | 0.998 | -13.9 | 0.999 | no |
| bull_harami | 5d | 2,719 | +1.1 | -18.9 | 0.997 | 1.000 | -4.6 | 0.594 | -1.5 | 0.548 | no |
| bull_harami | 20d | 2,719 | +24.9 | +5.0 | 0.409 | 1.000 | +18.7 | 0.344 | +5.5 | 0.428 | no |
| bear_harami | 1d | 3,224 | +2.2 | -17.8 | 1.000 | 1.000 | -25.1 | 1.000 | -22.3 | 1.000 | no |
| bear_harami | 5d | 3,224 | +11.0 | -9.0 | 0.925 | 1.000 | -20.1 | 0.909 | -5.5 | 0.683 | no |
| bear_harami | 20d | 3,224 | +33.1 | +13.1 | 0.244 | 1.000 | -15.4 | 0.672 | +26.5 | 0.222 | no |
| piercing | 1d | 367 | -1.7 | -21.7 | 1.000 | 1.000 | +4.9 | 0.403 | -26.6 | 0.994 | no |
| piercing | 5d | 367 | -9.1 | -29.1 | 0.946 | 1.000 | +9.3 | 0.420 | -38.2 | 0.922 | no |
| piercing | 20d | 367 | +64.6 | +44.6 | 0.111 | 1.000 | -63.7 | 0.813 | -49.0 | 0.837 | no |
| dark_cloud | 1d | 474 | +2.2 | -17.8 | 1.000 | 1.000 | -10.8 | 0.897 | -19.9 | 0.991 | no |
| dark_cloud | 5d | 474 | -3.2 | -23.2 | 0.972 | 1.000 | -21.8 | 0.847 | +2.4 | 0.479 | no |
| dark_cloud | 20d | 474 | -16.3 | -36.3 | 0.920 | 1.000 | +34.5 | 0.294 | +79.4 | 0.024 | no |
| morning_star | 1d | 1,153 | +0.9 | -19.1 | 1.000 | 1.000 | -7.1 | 0.769 | -18.3 | 0.999 | no |
| morning_star | 5d | 1,153 | +5.3 | -14.7 | 0.924 | 1.000 | -43.2 | 0.931 | -1.6 | 0.537 | no |
| morning_star | 20d | 1,153 | +9.6 | -10.4 | 0.716 | 1.000 | +2.4 | 0.498 | -12.7 | 0.636 | no |
| evening_star | 1d | 1,212 | -0.4 | -20.4 | 1.000 | 1.000 | -13.8 | 0.975 | -27.9 | 1.000 | no |
| evening_star | 5d | 1,212 | +2.5 | -17.5 | 0.981 | 1.000 | -9.2 | 0.651 | -40.4 | 0.998 | no |
| evening_star | 20d | 1,212 | +29.0 | +9.0 | 0.360 | 1.000 | +102.0 | 0.079 | -21.5 | 0.773 | no |
| three_white_soldiers | 1d | 143 | -13.3 | -33.3 | 1.000 | 1.000 | -51.9 | 0.996 | -31.1 | 0.999 | no |
| three_white_soldiers | 5d | 143 | +4.9 | -15.1 | 0.789 | 1.000 | -45.9 | 0.838 | -27.8 | 0.883 | no |
| three_white_soldiers | 20d | 143 | +1.4 | -18.6 | 0.717 | 1.000 | -220.6 | 0.988 | -148.1 | 0.986 | no |
| three_black_crows | 1d | 92 | -10.3 | -30.3 | 1.000 | 1.000 | -74.7 | 0.988 | -36.7 | 0.997 | no |
| three_black_crows | 5d | 92 | -22.8 | -42.8 | 0.970 | 1.000 | -242.7 | 0.995 | -6.4 | 0.578 | no |
| three_black_crows | 20d | 92 | -20.0 | -40.0 | 0.827 | 1.000 | -190.2 | 0.922 | +40.6 | 0.356 | no |

Neural-network labels give the same picture (they are almost the same candles). Their five lowest selection p values:

- hanging_man 20d: tradable +25.3 bp, p 0.110, Holm p 1.000
- piercing 20d: tradable +30.9 bp, p 0.122, Holm p 1.000
- bear_harami 20d: tradable +15.0 bp, p 0.213, Holm p 1.000
- inverted_hammer 20d: tradable +15.2 bp, p 0.225, Holm p 1.000
- hammer 20d: tradable +13.8 bp, p 0.286, Holm p 1.000

> [!note] The 20-day column is mostly the trend filter
> At 20 days, bullish patterns (which need a falling week before them) and bearish ones (a rising week) both lean the way the pattern says, and the doji, which has no trend rule, does not. That is the known one-week reversal of the trend filter, not the candle shape, and none of it survives the count of tries.

> [!warning] Signal versus tradable
> Even where a pattern moves the average a little (the Signal column, before costs), the move is a few basis points a day, smaller than one round trip. Recognising a pattern is easy; the information in it is too small to pay for trading it.

## Cross-check: event study (event lab, market model vs SPY)

Mean cumulative abnormal return in 2010-2020 and its BMP p value (close-to-close, day 0 = the day after the pattern; SPY's own patterns left out). Reported only, not used to pass anything. Read the p values as too small: BMP treats every event as independent, but many patterns fall on the same day across correlated ETFs, and the clustered (Kolari-Pynnonen) version did not compute for these samples. The random-date test above keeps that clustering.

| Pattern | CAR 1d | p | CAR 5d | p | CAR 20d | p |
|---|---|---|---|---|---|---|
| doji | +0.4 | 0.963 | -1.8 | 0.011 | -9.7 | <0.001 |
| hammer | -6.0 | <0.001 | -16.4 | 0.001 | -11.2 | 0.064 |
| hanging_man | -1.5 | 0.021 | -2.4 | 0.068 | -26.3 | <0.001 |
| inverted_hammer | +5.0 | 0.002 | +7.5 | 0.387 | +22.5 | 0.095 |
| shooting_star | +1.8 | 0.160 | +2.1 | 0.849 | -0.5 | 0.588 |
| bull_marubozu | -5.7 | <0.001 | -2.8 | 0.059 | -0.5 | 0.045 |
| bear_marubozu | +1.3 | 0.782 | +0.3 | 0.943 | -3.7 | 0.299 |
| bull_engulfing | -1.2 | 0.238 | +8.6 | 0.396 | +18.3 | 0.360 |
| bear_engulfing | -0.2 | 0.051 | -5.1 | 0.020 | -9.5 | 0.062 |
| bull_harami | +2.1 | 0.344 | -0.4 | 0.898 | +10.6 | 0.329 |
| bear_harami | +0.4 | 0.582 | -0.4 | 0.596 | -7.9 | 0.014 |
| piercing | -10.0 | 0.097 | -8.7 | 0.773 | -9.8 | 0.723 |
| dark_cloud | -2.6 | 0.503 | -7.5 | 0.170 | +10.5 | 0.977 |
| morning_star | +0.1 | 0.814 | -1.7 | 0.863 | -6.6 | 0.611 |
| evening_star | +0.8 | 0.999 | -3.7 | 0.493 | -12.9 | 0.028 |
| three_white_soldiers | -3.4 | 0.453 | +8.8 | 0.102 | +9.1 | 0.539 |
| three_black_crows | +12.0 | 0.012 | +6.3 | 0.168 | -16.4 | 0.899 |

## Decisions made without the owner

- Universe: the loop's tradable ETFs minus BIL and SHY (cash-like); ETFs only, because the S&P 500 stock file (PR 67) has closes but no open/high/low.
- Start 2010-01-04, because the regime labels the baseline needs start there.
- Costs: the repository's 10 bp per side (20 bp round trip), not the 3 bp measured on 7 paper fills, so a pattern has to clear the same bar as every other idea.
- Class-balanced training; epochs chosen on 2020 candles with a model fitted to 2019 (labels only, no returns).
- numpy only (no scikit-learn or torch), so it runs on the owner's Mac and in GitHub.
- Before the registered run, a dry run printed the 1-day selection-period numbers (2010-2020) to check the machinery; nothing was changed after it.

## What happens next

- Ledger: a verdict proposal for claude-1 is in `state/candles/ledger_proposal.json` (this thread does not write the ledger).
- Strategy library: nothing goes in.
- Rerun: `python -m tools.candles run` refuses a second look at the holdout; a new version is a new trial.

Related: [[00 - Research Loop]] · [[Strategy Library]] · [[Candlestick recognition is not a trading edge]]
