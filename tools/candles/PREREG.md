# Candlestick patterns and machine learning: pre-registration

Written 14 Dec 2026 before any forward return was computed (ticket 17 of the owner's backlog). Research only: nothing
here trades, changes a bot, a limit, the kill switch, the risk officer or the strategy config.

Owner's ask (14 Dec 2026): can machine learning recognise candlestick patterns, and does recognising them predict
anything? Recognition accuracy is not a trading edge; only patterns that beat the baseline out of sample go to the
strategy library.

## Prior work checked first

- Hypothesis ledger: no candlestick-pattern entry. Closest: H-053 Heikin-Ashi on SPY (dead, 9 Dec 2026), H-027/28/29
  (MACD, stochastic, RSI on daily closes, dead), H-046 FB45 chart signal (dead). `ledger.check` finds no match.
- Research-loop memory (`python -m tools.loop memory check ...`): not blocked, no similar experiment; the catalogue
  (58 entries) and library have no candlestick entry.
- Trade autopsy: no entry-time tag beat the base rate.
- Known bias carried into this test: the 2010-2025 ETF history has been studied by many earlier tests in this
  repository, including daily SPY/EEM chart rules over Sep 2018 - Nov 2025 (H-052..H-057).

## Data

`data/loop/prices.csv` (Yahoo daily OHLC on one adjusted basis; the adjusted close is the close). Universe: every
tradable ETF in `tools.loop.data.TRADABLE` except the cash-like BIL and SHY (58 ETFs; BIL is not in that list). A candle is dropped when its
high equals its low or a price is missing (stale quotes in early country-ETF data).

## Candle encoding

Each candle: upper-wick share, signed body share, lower-wick share of its own high-low range (the three absolute
values add to 1), and its range relative to the mean range of the 20 candles before it (log). A pattern of k candles
is the stacked vector of the last 3 candles. Two feature sets:
- `shares`: the stacked per-candle numbers only (12 numbers);
- `full`: `shares` + each candle's open/high/low/close placed in the 3-candle window's own high-low range (12) + the
  5-day return before each of the last 3 candles divided by its 20-day volatility (3). 27 numbers.

## Rule labels (frozen here)

Trend before the pattern: the close before the pattern's first candle against the close 5 days earlier (down if
lower, up if higher). "Long" body: |body share| >= 0.6. ATR = mean high-low range of the previous 20 candles.

| Pattern | Dir | Rule |
|---|---|---|
| doji | none | abs(body) <= 0.1 |
| hammer | bull | lower >= 0.6, abs(body) <= 0.3, upper <= 0.1, trend down |
| hanging_man | bear | hammer shape, trend up |
| inverted_hammer | bull | upper >= 0.6, abs(body) <= 0.3, lower <= 0.1, trend down |
| shooting_star | bear | inverted-hammer shape, trend up |
| bull_marubozu | bull | body >= 0.9 and range >= ATR |
| bear_marubozu | bear | body <= -0.9 and range >= ATR |
| bull_engulfing | bull | t-1 down, t up, O_t <= C_t-1, C_t >= O_t-1, body t larger, trend down |
| bear_engulfing | bear | mirror, trend up |
| bull_harami | bull | t-1 long down body, body t inside body t-1, trend down |
| bear_harami | bear | mirror, trend up |
| piercing | bull | t-1 long down, t up, O_t < C_t-1, C_t above the middle of body t-1 and below O_t-1, trend down |
| dark_cloud | bear | mirror, trend up |
| morning_star | bull | t-2 long down, abs(body t-1) <= 0.3, t up with C_t above the middle of body t-2, trend down |
| evening_star | bear | mirror, trend up |
| three_white_soldiers | bull | three up candles with long bodies, each close above the one before, each open inside the body before |
| three_black_crows | bear | mirror |

One class per candle for the classifiers, by priority: three-candle patterns, then two-candle, then hammer-family
shapes, then marubozu, then doji, else `none`. The forward test uses each pattern's own flag (a candle can carry two).

## Recognition (machine learning)

Multinomial logistic regression and a small neural network (one hidden layer of 64 ReLU units), both in numpy, both
with class-balanced loss, fixed seeds, trained on candles up to 2020-12-31 and scored on unseen candles from
2021-01-01 to 2025-11-28. Each model on both feature sets (4 recognition variants). Reported: accuracy, balanced
accuracy, macro F1, per-class recall and the confusion matrix. No return is used anywhere in recognition.

## Forward-return test (the real test)

- Signal on day t is known at the close of t. Entry at the open of t+1, exit at the close of t+h, h = 1, 5, 20.
- Baseline: random candles from the same period and regime. Cell = calendar year x market regime label on day t
  (`tools.regime.history("hmm")`, point in time; labels exist from 2010-01-04, so the test starts there). For each
  event, the baseline is the same ETF's mean forward return over every day of its cell.
- Excess = return - baseline. Tradable excess = direction x excess - round-trip cost. A bearish pattern is read the
  long-only way (step aside, then buy back), so its benefit is -excess - cost.
- Costs: the repository's convention, 10 bp per unit of turnover, so 20 bp per round trip at 1x and 40 bp at 2x.
  The measured paper fill cost (3.17 bp a round trip, state/costs.json, 7 fills) is shown for information only.
- Statistic: the mean over pattern dates of the date's average excess (events on one date share news).
- Significance, both must hold (the larger p counts):
  1. random-date test: 2,000 draws; for every pattern date a random date from the same year and regime, the same ETFs;
  2. Newey-West t on the date series with h lags.
- Trials: 17 patterns x 3 horizons x 2 label sources (rule labels; labels from the `full` neural network) = 102
  trading trials, declared on the evidence registry before the run (trial family `candles:patterns`), plus the 4
  recognition variants. Holm correction over all 102 in the selection period.
- Windows: selection 2010-01-04 to 2020-12-31; validation 2021-01-01 to 2022-12-31; holdout 2023-01-01 to
  2025-11-28, looked at once (logged to `state/learn/holdout.jsonl`); 2025-12-01 onward replay only, no rule chosen.
- Pass (strategy-library candidate) needs all of: Holm-adjusted p < 0.05 and tradable excess > 0 at 1x and 2x cost in
  selection; tradable excess > 0 with one-sided p < 0.05 in validation; the same in the holdout at 1x, and > 0 at 2x.
  Doji has no direction: it is tested for a signal only and can never pass.
- Cross-check: the event lab's market-model event study (`tools.eventlab.study.run`, SPY as the market, SPY's own
  events left out), CARs over the same horizons. Reported, not used to pass anything.
- What kills it: no pattern passes. Then the ledger proposal is "dead" for the family, written for claude-1.
