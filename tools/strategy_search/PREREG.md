# Strategy search: pre-registration (written 9 Dec 2026, before any result was computed)

Owner's ask (9 Dec 2026): "research as many strategies and dont stop until you find the best more profitble one".
Research only. No orders, no paper or live trading, no change to any bot, kill switch or risk officer.

## Question

Which systematic, long-only (plus a few labelled long-short and leveraged variants) monthly strategy earns the most
after costs, judged on data that was not used to pick it, and is the result more than luck from the number of
strategies tried?

## Data and windows (chosen to avoid windows already used up)

| Set | Source | Assets | Warm-up | Selection | Holdout | Report only |
|---|---|---|---|---|---|---|
| A: long US history | Ken French data library, as shipped inside the `linearmodels` Python package (monthly, 1949-01 to 2017-03; not committed) | US market, 12 industries, 9 size x value and 9 size x momentum portfolios, SMB / HML / Mom factors, T-bill | 1949-1953 | 1954-01 .. 1989-12 | 1990-01 .. 2016-12 | none |
| B: tradable funds | `data/universe.csv` (fund adjusted closes already in the repo) | up to 23 mutual funds: US, small, international, emerging, bonds, high yield, TIPS, gold miners, REITs, 11 sectors | to 1987 | 1988-01 .. 2005-12 | 2006-01 .. 2016-12 | 2017-01 .. 2025-11 (used by FB72 and the ecosystem: shown, never selected on); Dec 2025 .. Nov 2026 (owner's 9 Dec rule: replay only) |

Set B's holdout overlaps the ecosystem's 1999-2026 walk-forward on the same funds, so it is "touched"; set A's
holdout is on instruments no earlier study in this repo used. Where the two disagree, set A carries more weight.

## Timing and costs

- Signals use only month-end data up to the end of month t-1; positions are held through month t.
- Trading cost: 10 bp per side on every change of weight (ETF-like). Breaker: 20 bp (double costs).
- Portfolio-internal turnover (set A only, yearly drag): size x momentum portfolios 1.0%, size x value 0.3%,
  industries and market 0.1%. Long-short factor sleeves: extra 1.0% a year. Leverage: borrowing at T-bill + 1%.
- Cash earns the T-bill rate (set A: RF; set B: ^IRX / 12).

## Ranking rule (the pick)

1. **Primary pick (the "most profitable usable" strategy)**: the highest annual return (CAGR) after costs in the
   selection window among trials whose selection-window worst fall is no deeper than 25% (the long-term bot's halt
   level). One pick per set.
2. Also shown, never picked: highest CAGR with no drawdown limit; highest Sharpe; highest CAGR with worst fall <= 8%
   (the kill-switch level).
3. The top five of the primary ranking are all carried into the holdout, to show how much the ranking fades.

## Pass rule for the pick (every line must hold)

1. Holdout CAGR above buy-and-hold of the market (set A: the market; set B: the S&P 500 fund VFINX).
2. Holdout worst fall no deeper than 25%.
3. Holdout mean monthly return above the benchmark's with a one-sided bootstrap p below 0.05.
4. Deflated Sharpe ratio of the pick on the selection window at least 0.95, counting every trial in that set.
5. Still beats the benchmark's CAGR in the holdout at double costs.

Also reported: the chance that the selection-window winner's edge over the benchmark is luck, from a block bootstrap
of all trials together (White's reality check, mean block 6 months, 2,000 draws); beta and alpha against the
benchmark; worst year; months to recover.

A pick that passes is a **candidate** for the owner to consider, nothing more. A pick that fails is reported as the
best found, with the failing lines named. No hypothesis is marked alive and no bot changes.

## Families (fixed before the run; the trial count is whatever these grids produce, all of it counted)

Set A: buy and hold of each portfolio; market trend filters (moving average and time-series momentum); industry
momentum (lookback, skip month, top K, absolute filter); industry low volatility; industry short- and long-term
reversal; style-portfolio momentum; seasonality (Nov-Apr, January small caps); volatility targeting; trend filter on
every buy-and-hold; factor sleeves (momentum, value, size) on the market; factor momentum; leveraged trend-filtered
market.

Set B: buy and hold of each fund; fixed mixes (60/40, permanent portfolio, inverse-volatility mixes); S&P trend
filters to cash or Treasuries; dual momentum (US / international / bonds); cross-asset momentum (lookback, top K,
absolute filter, equal or inverse-volatility weights); sector momentum; low-volatility selection; volatility
targeting; canary risk-on / risk-off; seasonality; short- and long-term reversal; trend filter on each fund; and three
reference rules already in the ledger (CORE H-008, technology trend H-025, growth momentum H-026), counted as trials.

## Round 2 addendum (written 9 Dec 2026 after round 1 results, before round 2 was computed)

Round 1 result: neither set's pick passed (see results.json). Round 2 tests the owner's literal approach, "keep
searching and take the most profitable one", as a mechanical procedure instead of a single pick, so its out-of-sample
record shows whether that approach works:

- **Walk-forward picker.** Every December, from all round-1 trials of the set (reference rules excluded), take the one
  with the highest CAGR over the trailing 120 months among those whose trailing worst fall is within 25%; hold it for
  the next 12 months; repeat. Costs as in round 1, plus the switching cost between picks.
- Judged on the same holdout windows, with the same five pass lines (line 4 uses a deflated Sharpe with N = round-1
  trials + 1). It is one more trial in each set.
- The selection rule was fixed after round-1 results were seen; this is stated next to every round 2 number.
