# GitHub strategies check: pre-registration (written 9 Dec 2026, before any price was downloaded or any result computed)

Owner's ask (9 Dec 2026): "find a strategies on git hub and test them".
Research only. No orders, no paper or live trading, no change to any bot, kill switch, risk officer or strategy config.

## Where the strategies come from

Three public GitHub sources, chosen because they are popular, readable and publish exact rules:

| Source | Commit read | License | What happens to the code |
|---|---|---|---|
| [je-suis-tm/quant-trading](https://github.com/je-suis-tm/quant-trading) ("Python backtesting for 17+ strategies") | `611b73f2c3f5` | Apache-2.0 | The two scripts used are copied unchanged into `vendor/je-suis-tm/` with the license, read, never run as scripts. Rules re-written in `rules.py`; a test checks the port against the original functions. |
| [QuantConnect/Tutorials](https://github.com/QuantConnect/Tutorials), folder `04 Strategy Library` | `4a341890296f` | Apache-2.0 | The method pages of the four strategies used are copied into `vendor/quantconnect/` with the license. Rules re-written in `rules.py` (the originals run only inside QuantConnect's engine). |
| [handiko/RSI-2-Stock-Trading-Strategy](https://github.com/handiko/RSI-2-Stock-Trading-Strategy), [kernc/backtesting.py](https://github.com/kernc/backtesting.py) README | `0466c03c2bed`, `ca2e2611621e` | none stated / AGPL-3.0 | Read only, nothing copied (no license / copyleft). Both turned out to be ideas already dead in the ledger, so they are not tested. |

No install script, `setup.py` or notebook from any source was run. Downloads sat in a scratch folder outside the repo.

## Screening against what this repo already tested (done before any data was fetched)

PLAYBOOK section 2 says dead ideas are not retested, and the 525-strategy search (PR 38) and H-051 (PR 39) already
covered monthly trend, momentum, dual momentum, canary, leverage-with-trend and seasonality families.

| GitHub strategy | Decision | Why |
|---|---|---|
| je-suis-tm MACD oscillator (SMA crossover) | skip | H-027 MACD on daily closes: dead |
| je-suis-tm Awesome oscillator (5/34 median-price SMA crossover plus "saucer") | skip | its position is an SMA crossover: H-027 family, dead |
| je-suis-tm RSI pattern (RSI-14 30/70) | skip | H-029 RSI reversion on daily closes: dead |
| handiko RSI-2 with 200-day filter (Connors) | skip | H-029 names Connors RSI-2: dead |
| backtesting.py README SmaCross(10, 20) | skip | moving-average crossover, H-027 family, dead |
| QuantConnect Turn of the Month | skip | H-024 already testing (same rule) |
| QuantConnect Overnight Anomaly | skip | H-021 overnight drift: dead |
| QuantConnect Pre-Holiday Effect | skip | H-037: dead |
| QuantConnect Leveraged ETFs (2x S&P above 200-day average) | skip | covered by the strategy search's leverage-with-trend family |
| QuantConnect Paired Switching, Sector / Asset Class Momentum, Time Series Momentum | skip | covered by the strategy search (dual momentum, cross-asset and sector momentum, trend) |
| je-suis-tm Shooting Star | skip | short-only, and its signal reads the next day's high and close (look-ahead in the source) |
| je-suis-tm RSI head-and-shoulders, Bollinger W-bottom | skip | short-only / thresholds in absolute FX price units (0.0001) that mean nothing on an ETF |
| je-suis-tm Dual Thrust, London Breakout; QuantConnect intraday ETF momentum | skip | intraday breakouts, ORB family (H-001..H-005, H-034) dead |
| Pairs, options, ML, forex, futures, fundamentals strategies | skip | need data this repo does not have or are outside the bots' long-only ETF scope |
| **G1** je-suis-tm Parabolic SAR | **test** | not in the ledger |
| **G2** je-suis-tm Heikin-Ashi | **test** | not in the ledger |
| **G3** QuantConnect Option Expiration Week | **test** | not in the ledger |
| **G4** QuantConnect January Barometer | **test** | not in the ledger or the search (the search had Nov-Apr and January small caps, not this) |
| **G5** QuantConnect VIX Predicts Stock Index Returns | **test** | not in the ledger |
| **G6** QuantConnect Lunar Cycle | **test** | not in the ledger |

Six rules, each tested once with the source's own parameters. **No parameter is tuned.** N = 6 for every
multiple-testing correction.

## The six rules (long-only: the bots cannot short, so a source's short leg becomes cash)

- **G1 Parabolic SAR** (je-suis-tm, step 0.02, max 0.2, the source's own recursion): long SPY while the SAR is below the
  close, else cash.
- **G2 Heikin-Ashi** (je-suis-tm, stop at 3 units): buy one unit (1/3 of the account) on the source's bearish HA
  pattern, up to 3 units; sell all units on its bullish pattern. Exposure 0, 1/3, 2/3 or 1 of SPY.
- **G3 Option expiration week** (QuantConnect): long from the open of the first trading day of the week holding the
  monthly expiration (third Friday) to the open of the expiration day; cash otherwise. The source used OEF (S&P 100);
  here SPY, the bots' benchmark (OEF shown as a check if it downloads).
- **G4 January Barometer** (QuantConnect): hold SPY through January; if January's return is positive hold SPY to the
  end of the year, else T-bills (BIL) until next January.
- **G5 VIX predicts returns** (QuantConnect): each day compare the VIX close with its past 504 trading days (2 years).
  Go long SPY when it is above the 90th percentile; go to cash when it is below the 10th; otherwise keep the position.
  (Source used OEF and also shorted below the 10th percentile.)
- **G6 Lunar cycle** (QuantConnect): long emerging-market ETF EEM from the last quarter moon to the first quarter moon,
  cash from first quarter to last quarter (the source shorted in that half). Moon phases from the mean synodic month
  (29.530589 days from the new moon of 6 Jan 2000 18:14 UTC); error under a day.

## Timing, costs, data

- Daily bars from Yahoo (open, high, low, close, adjusted close), fetched by a GitHub workflow (the container cannot
  reach Yahoo). Returns use adjusted prices; adjusted open = open x adjclose / close.
- **No look-ahead:** a signal from bar t's close is traded at bar t+1's open (the sources traded at bar t's close,
  which needs the close before it exists). Calendar rules (G3, G4, G6) trade at the open on the known date.
  Shown as a sensitivity only: trading at bar t's close, as the sources did.
- Costs: 10 bp per side on every change of weight (same as the strategy search). Breaker: 20 bp.
- Cash earns the 13-week T-bill rate (^IRX / 252 per trading day).

## Windows

All three sources were written in 2018: je-suis-tm's two scripts are dated Feb 2018; QuantConnect's strategy pages
run their backtests to Aug 2018.

| Window | Dates | Use |
|---|---|---|
| Pre-publication | first available bar .. 31 Aug 2018 | shown only (what the authors could have seen) |
| **Post-publication (the test)** | **1 Sep 2018 .. 28 Nov 2025** | pass / fail |
| Excluded | 1 Dec 2025 .. today | owner's 9 Dec rule: replay and learn only, no new rules. Not computed. |

Overlap stated plainly: the test window overlaps windows other studies used (FB72 dev 2017-2020 and eval Jul 2021 -
May 2024 on stocks; H-051 Jan 2017 - Nov 2025 on small-value ETFs; the strategy search's report-only 2017-2025 on
mutual funds). None of the six rules was tuned on any of those, and none was seen by this repo before; their
parameters were fixed by their authors before Sep 2018. So the window is fresh for these rules, not for the market.

## Pass rule (every line must hold in the post-publication window)

1. CAGR after 10 bp costs above SPY buy-and-hold CAGR (same window, same open-to-open timing).
2. Sharpe ratio above SPY's, with a one-sided stationary block bootstrap p-value (mean block 20 days, 5,000 draws) of
   the Sharpe difference that survives Holm's correction across N = 6 (smallest p below 0.05 / 6 = 0.0083).
3. Worst fall no deeper than 25% (the long-term bot's halt level).
4. Still beats SPY's CAGR at 20 bp costs.
5. Beats SPY's CAGR in each half of the window (Sep 2018 - Mar 2022, Apr 2022 - Nov 2025).

A rule that passes all five is logged as **testing** for the owner to look at, nothing more. A rule that fails any
line is logged **dead** with the failing lines. Nothing is marked alive, no bot changes.

Also reported (never used to pass): pre-publication numbers and the drop after publication, VTI as a second
benchmark, exposure (share of days invested), trades per year, beta and alpha against SPY, worst year, the
at-the-close sensitivity, and EEM buy-and-hold for G6.
