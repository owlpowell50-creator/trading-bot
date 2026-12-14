---
categories:
  - "[[Research]]"
  - "[[Bot docs]]"
type: risk-scorecard
updated: 2026-12-14
tags:
  - risk
  - research-loop
generated: tools/risk (python -m tools.risk run; never edit by hand)
---

# Risk Scorecard

> [!info] Measurement only. Generated 2026-12-14T18:47:25Z from `state/risk/scorecard.json`; market data through 2026-12-09. It never changes a limit and never trades.

Five measures for every strategy, both paper bots and the two accounts together: volatility of log returns (daily and ×√252, with a rolling 60-day line), one-day VaR at 95% and 99% three ways (historical, parametric normal, Monte Carlo Student-t), CVaR beyond each VaR, max drawdown with its dates, recovery and the current drawdown, and beta against SPY from R = α + βRm + ε with a rolling 126-day beta.

## Portfolio table

Current period: the live paper record for the bots and the accounts, the replay since Dec 2025 for the loop strategies. Flags = beta / CVaR / drawdown against the backtest range (ok inside, OUT outside the 5th-95th percentile band, OUT! beyond anything the backtest saw, – not judged).

| Name | Kind | Days | Vol a year | VaR 95% | CVaR 95% | Max DD | Current DD | Beta | Flags | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| Long-term bot (paper) | bot | 18 | 18.0% | 2.12% | 2.29% | 7.0% | 2.5% | 0.42 | ok / ok / OUT | **outside range** |
| Day-trader bot (paper) | bot | 16 | 8.4% | 0.87% | 1.12% | 3.2% | 2.4% | -0.07 | ok / OUT! / OUT! | **outside range** |
| ORB rules, one-year replay (SPY and QQQ) | strategy | 251 | 2.9% | 0.25% | 0.29% | 4.2% | 3.1% | -0.03 | – / – / – | **not judged** |
| Both paper accounts together | portfolio | 11 | 13.5% | 1.17% | 1.27% | 3.1% | 0.8% | 0.23 | – / – / – | **not judged** |
| Variable-length moving-average rule v1 | strategy | 258 | 10.9% | 1.19% | 1.75% | 9.6% | 9.5% | 0.65 | ok / ok / ok | **inside range** |
| Country momentum (single-country ETFs) v3 (patched: market_below_200d, stretched) | strategy | 258 | 24.0% | 1.41% | 3.40% | 24.8% | 13.7% | 1.02 | OUT / OUT / OUT | **outside range** |
| Long-horizon country mean reversion v1 | strategy | 258 | 17.8% | 1.73% | 2.53% | 11.9% | 6.3% | 0.97 | ok / ok / ok | **inside range** |
| Channel (Donchian) breakout v1 | strategy | 258 | 5.1% | 0.52% | 0.80% | 3.9% | 3.3% | 0.13 | ok / ok / ok | **inside range** |
| Halloween indicator (sell in May) v1 | strategy | 258 | 9.7% | 1.01% | 1.60% | 8.0% | 4.7% | 0.53 | ok / ok / ok | **inside range** |
| 52-week-high momentum (sector ETFs) v1 | strategy | 258 | 12.8% | 1.25% | 1.88% | 7.3% | 4.7% | 0.47 | ok / ok / ok | **inside range** |
| Industries lead the stock market v2 (patched: high_vol) | strategy | 258 | 6.3% | 0.57% | 1.08% | 3.6% | 2.4% | 0.22 | ok / ok / ok | **inside range** |
| Intermediate-horizon momentum (12 to 7 months ago) v1 | strategy | 258 | 26.7% | 2.76% | 3.88% | 21.5% | 15.0% | 1.39 | OUT / ok / ok | **outside range** |
| Low beta, long only (sector ETFs) v1 | strategy | 258 | 12.3% | 1.24% | 1.50% | 8.3% | 1.4% | 0.13 | ok / ok / ok | **inside range** |
| Volatility timing across stocks, bonds and gold v3 (patched: down_month, high_vol) | strategy | 258 | 2.4% | 0.26% | 0.42% | 2.8% | 0.2% | 0.08 | ok / ok / ok | **inside range** |
| Oil price changes predict stock returns v1 | strategy | 258 | 11.5% | 1.24% | 1.76% | 9.3% | 6.1% | 0.73 | ok / ok / ok | **inside range** |
| Risk parity (unlevered) v1 | strategy | 258 | 6.5% | 0.70% | 0.95% | 4.9% | 3.3% | 0.28 | ok / ok / ok | **inside range** |
| Same-calendar-month seasonality v2 (patched: stretched) | strategy | 258 | 12.4% | 1.10% | 1.79% | 8.5% | 3.2% | 0.67 | ok / ok / ok | **inside range** |
| Sector momentum with a market moving-average filter (SPDRs) v1 | strategy | 258 | 11.6% | 1.22% | 1.75% | 6.8% | 3.2% | 0.49 | ok / ok / ok | **inside range** |
| Bond duration timing on the yield-curve slope v1 | strategy | 258 | 4.3% | 0.41% | 0.61% | 5.0% | 2.7% | 0.04 | ok / ok / ok | **inside range** |
| Trend following on a broad ETF set v2 (patched: falling_knife) | strategy | 258 | 5.5% | 0.53% | 0.88% | 4.1% | 2.1% | 0.25 | ok / ok / ok | **inside range** |
| Time-series momentum across asset classes v1 | strategy | 258 | 8.9% | 1.00% | 1.43% | 11.3% | 11.1% | 0.29 | ok / ok / ok | **inside range** |
| Volatility-managed stock market exposure v3 (patched: below_200d, high_vol) | strategy | 258 | 9.8% | 0.95% | 1.63% | 9.1% | 4.9% | 0.53 | ok / ok / ok | **inside range** |

4 outside their backtest range, 16 inside, 2 not judged.

Locked limits for reference (read-only, `bot/risk_lock.py`): day trader max drawdown 8%, daily loss 2%; long-term halt at 25% drawdown. This scorecard does not apply or change them.

## How the flags work

For beta, CVaR 95% and drawdown, the current value is measured on the latest 126 days (beta) or 252 days (CVaR, drawdown), or on the whole live record when it is shorter, never under 15 days. The backtest range is the same measure on every window of the same length in the backtest (stepped every 5 days): the band is its 5th to 95th percentile and the extremes its minimum and maximum. Same-length windows keep a short live record honest: 15 live days are compared with 15-day backtest windows, which are noisier. Under 60 days a flag says low confidence. Higher beta, CVaR or drawdown means more risk; a value below the band is flagged too, because a strategy that stops moving like its backtest has changed.

> [!warning] Read with care
> - The bots' live records are a few weeks long, so their flags are low confidence.
> - The day trader has been in no-trade mode since 4 Dec 2026; its reference is a one-year replay of the ORB rules (`state/yearsim`), not a backtest of what the account does now.
> - The loop strategies' current period is the Dec 2025 onward replay the owner allowed for learning only (9 Dec 2026). Nothing here selects or changes a rule.

## Errors

- loop:merger_arb_cash: ModuleNotFoundError: No module named 'tools.loop.strategies.merger_arb_cash'
- loop:merger_arb_hedged: ModuleNotFoundError: No module named 'tools.loop.strategies.merger_arb_hedged'
- loop:statarb:residual-ou: ModuleNotFoundError: No module named 'tools.loop.strategies.statarb:residual-ou'
- loop:cointegration: ModuleNotFoundError: No module named 'tools.loop.strategies.cointegration'

## Cards

### Long-term bot (paper)

> [!warning] Risk: outside range
> - Beta vs SPY: inside: 0.42 over the latest 18 days; backtest band -0.22 to 1.06, extremes -0.70 to 1.45 · low confidence (under 60 days)
> - CVaR 95% (1 day): inside: 2.3% over the latest 18 days; backtest band 0.4% to 2.7%, extremes 0.0% to 4.1% · low confidence (under 60 days)
> - Max drawdown: **OUTSIDE** (higher): 7.0% over the latest 18 days; backtest band 0.5% to 5.6%, extremes 0.0% to 9.7% · low confidence (under 60 days)
>
> | live paper account | |
> |---|---|
> | Period | 2026-11-12 to 2026-12-08 (18 days) · low confidence |
> | Volatility (log returns) | 1.13% a day · 18.0% a year |
> | Rolling 60-day volatility, latest | – (under 60 days) |
> | VaR 95% (historical · parametric · Monte Carlo) | 2.12% · 1.98% · 1.99% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.26% · 2.73% · 2.78% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.29% · 2.44% · 2.50% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.29% · 3.11% · 3.23% |
> | Max drawdown | 7.0% (peak start of the record, low 2026-11-25, not recovered) |
> | Current drawdown | 2.5% (18 days below the peak at start of the record) |
> | Beta vs SPY · alpha a year (t) | 0.42 · -37.1% (-0.8) · R² 0.53 |
> | Rolling 126-day beta, latest | – (under 126 days) |
>
> | CORE backtest 1997-06 to 2026-11-11 | |
> |---|---|
> | Period | 1997-06-02 to 2026-11-11 (7409 days) |
> | Volatility (log returns) | 0.66% a day · 10.5% a year |
> | Rolling 60-day volatility, latest | 9.1% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.04% · 1.04% · 1.00% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.90% · 1.49% · 1.68% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.57% · 1.32% · 1.43% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.50% · 1.71% · 2.15% |
> | Max drawdown | 17.6% (peak 2015-01-26, low 2016-01-20, recovered 2018-01-03 after 493 trading days) |
> | Current drawdown | 2.9% (10 days below the peak at 2026-10-28) |
> | Beta vs SPY · alpha a year (t) | 0.18 · +8.1% (4.5) · R² 0.12 |
> | Rolling 126-day beta, latest | 0.54 |
>
> fund payouts the paper broker never credits (state/distributions.json) are added back from their ex-date, so a payout is not measured as a loss (lesson L-003)
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Day-trader bot (paper)

> [!warning] Risk: outside range
> - Beta vs SPY: inside: -0.07 over the latest 16 days; backtest band -0.10 to 0.10, extremes -0.11 to 0.14 · low confidence (under 60 days)
> - CVaR 95% (1 day): **BEYOND BACKTEST EXTREMES** (higher): 1.1% over the latest 16 days; backtest band 0.2% to 0.4%, extremes 0.2% to 0.4% · low confidence (under 60 days)
> - Max drawdown: **BEYOND BACKTEST EXTREMES** (higher): 3.2% over the latest 16 days; backtest band 0.2% to 1.3%, extremes 0.2% to 1.5% · low confidence (under 60 days)
>
> | live paper account | |
> |---|---|
> | Period | 2026-11-17 to 2026-12-11 (16 days) · low confidence |
> | Volatility (log returns) | 0.53% a day · 8.4% a year |
> | Rolling 60-day volatility, latest | – (under 60 days) |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.87% · 0.98% · 0.97% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.07% · 1.33% · 1.36% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.12% · 1.20% · 1.21% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.12% · 1.51% · 1.57% |
> | Max drawdown | 3.2% (peak 2026-11-19, low 2026-12-02, not recovered) |
> | Current drawdown | 2.4% (13 days below the peak at 2026-11-19) |
> | Beta vs SPY · alpha a year (t) | -0.07 · -33.7% (-0.9) · R² 0.06 |
> | Rolling 126-day beta, latest | – (under 126 days) |
>
> | one-year ORB replay | |
> |---|---|
> | Period | 2025-12-09 to 2026-12-08 (251 days) |
> | Volatility (log returns) | 0.18% a day · 2.9% a year |
> | Rolling 60-day volatility, latest | 3.7% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.25% · 0.30% · 0.29% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.31% · 0.42% · 0.45% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.29% · 0.37% · 0.39% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 0.35% · 0.48% · 0.57% |
> | Max drawdown | 4.2% (peak 2026-03-02, low 2026-11-04, not recovered) |
> | Current drawdown | 3.1% (195 days below the peak at 2026-03-02) |
> | Beta vs SPY · alpha a year (t) | -0.03 · -0.2% (-0.1) · R² 0.02 |
> | Rolling 126-day beta, latest | -0.04 |
>
> the bot has been in no-trade mode since 4 Dec 2026; the reference is a one-year replay of the ORB rules, not a full backtest
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### ORB rules, one-year replay (SPY and QQQ)

> [!note] Risk: not judged
> - Beta vs SPY: not judged (no backtest range)
> - CVaR 95% (1 day): not judged (no backtest range)
> - Max drawdown: not judged (no backtest range)
>
> | one-year replay (learning only) | |
> |---|---|
> | Period | 2025-12-09 to 2026-12-08 (251 days) |
> | Volatility (log returns) | 0.18% a day · 2.9% a year |
> | Rolling 60-day volatility, latest | 3.7% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.25% · 0.30% · 0.29% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.31% · 0.42% · 0.44% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.29% · 0.37% · 0.39% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 0.35% · 0.48% · 0.57% |
> | Max drawdown | 4.2% (peak 2026-03-02, low 2026-11-04, not recovered) |
> | Current drawdown | 3.1% (195 days below the peak at 2026-03-02) |
> | Beta vs SPY · alpha a year (t) | -0.03 · -0.2% (-0.1) · R² 0.02 |
> | Rolling 126-day beta, latest | -0.04 |
>
> the replay is the only daily track of these rules, so there is no separate backtest range and nothing is flagged
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Both paper accounts together

> [!note] Risk: not judged
> - Beta vs SPY: not judged (only 11 live days (needs 15))
> - CVaR 95% (1 day): not judged (only 11 live days (needs 15))
> - Max drawdown: not judged (only 11 live days (needs 15))
>
> | both live paper accounts | |
> |---|---|
> | Period | 2026-11-18 to 2026-12-08 (11 days) · low confidence |
> | Volatility (log returns) | 0.85% a day · 13.5% a year |
> | Rolling 60-day volatility, latest | – (under 60 days) |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.17% · 1.46% · 1.46% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.25% · 2.02% · 2.09% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.27% · 1.81% · 1.85% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.27% · 2.31% · 2.43% |
> | Max drawdown | 3.1% (peak start of the record, low 2026-11-25, not recovered) |
> | Current drawdown | 0.8% (11 days below the peak at start of the record) |
> | Beta vs SPY · alpha a year (t) | 0.23 · -12.8% (-0.2) · R² 0.37 |
> | Rolling 126-day beta, latest | – (under 126 days) |
>
> no combined backtest exists, so nothing is flagged against a range
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Variable-length moving-average rule v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.63 over the latest 126 days; backtest band 0.00 to 0.85, extremes -0.03 to 0.87
> - CVaR 95% (1 day): inside: 1.8% over the latest 252 days; backtest band 0.3% to 2.6%, extremes 0.1% to 3.0%
> - Max drawdown: inside: 9.6% over the latest 252 days; backtest band 0.8% to 16.6%, extremes 0.2% to 16.7%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.69% a day · 10.9% a year |
> | Rolling 60-day volatility, latest | 13.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.19% · 1.14% · 1.09% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.86% · 1.60% · 1.79% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.75% · 1.42% · 1.53% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.88% · 1.83% · 2.31% |
> | Max drawdown | 9.6% (peak 2026-10-06, low 2026-12-01, not recovered) |
> | Current drawdown | 9.5% (45 days below the peak at 2026-10-06) |
> | Beta vs SPY · alpha a year (t) | 0.65 · -7.8% (-1.6) · R² 0.79 |
> | Rolling 126-day beta, latest | 0.63 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.61% a day · 9.7% a year |
> | Rolling 60-day volatility, latest | 10.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.01% · 0.98% · 0.95% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.93% · 1.39% · 1.57% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.61% · 1.23% · 1.36% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.59% · 1.59% · 2.10% |
> | Max drawdown | 17.8% (peak 2022-01-03, low 2023-03-13, recovered 2024-02-22 after 238 trading days) |
> | Current drawdown | 0.4% (21 days below the peak at 2025-10-29) |
> | Beta vs SPY · alpha a year (t) | 0.28 · +4.3% (2.3) · R² 0.34 |
> | Rolling 126-day beta, latest | 0.81 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Country momentum (single-country ETFs) v3 (patched: market_below_200d, stretched)

> [!warning] Risk: outside range
> - Beta vs SPY: **OUTSIDE** (higher): 1.47 over the latest 126 days; backtest band 0.00 to 1.23, extremes -0.03 to 1.50
> - CVaR 95% (1 day): **OUTSIDE** (higher): 3.4% over the latest 252 days; backtest band 1.2% to 3.0%, extremes 0.3% to 3.4%
> - Max drawdown: **OUTSIDE** (higher): 24.8% over the latest 252 days; backtest band 6.1% to 18.8%, extremes 0.8% to 26.8%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 1.51% a day · 24.0% a year |
> | Rolling 60-day volatility, latest | 42.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.41% · 2.39% · 2.21% |
> | VaR 99% (historical · parametric · Monte Carlo) | 4.46% · 3.39% · 3.98% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 3.40% · 3.01% · 3.32% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 7.54% · 3.89% · 5.25% |
> | Max drawdown | 24.8% (peak 2026-08-17, low 2026-11-20, not recovered) |
> | Current drawdown | 13.7% (80 days below the peak at 2026-08-17) |
> | Beta vs SPY · alpha a year (t) | 1.02 · +10.9% (0.6) · R² 0.41 |
> | Rolling 126-day beta, latest | 1.47 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.89% a day · 14.1% a year |
> | Rolling 60-day volatility, latest | 12.1% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.44% · 1.43% · 1.36% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.74% · 2.02% · 2.27% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.27% · 1.79% · 1.96% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.51% · 2.32% · 3.07% |
> | Max drawdown | 33.1% (peak 2018-01-26, low 2019-08-26, not recovered) |
> | Current drawdown | 15.6% (1971 days below the peak at 2018-01-26) |
> | Beta vs SPY · alpha a year (t) | 0.28 · +2.3% (0.8) · R² 0.16 |
> | Rolling 126-day beta, latest | 0.70 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Long-horizon country mean reversion v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.82 over the latest 126 days; backtest band 0.00 to 1.37, extremes -0.03 to 1.90
> - CVaR 95% (1 day): inside: 2.5% over the latest 252 days; backtest band 0.0% to 5.2%, extremes 0.0% to 5.6%
> - Max drawdown: inside: 11.9% over the latest 252 days; backtest band 0.1% to 34.9%, extremes 0.0% to 34.9%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 1.12% a day · 17.8% a year |
> | Rolling 60-day volatility, latest | 17.5% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.73% · 1.78% · 1.76% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.88% · 2.53% · 2.71% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.53% · 2.24% · 2.35% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.27% · 2.90% · 3.21% |
> | Max drawdown | 11.9% (peak 2026-08-25, low 2026-11-20, not recovered) |
> | Current drawdown | 6.3% (74 days below the peak at 2026-08-25) |
> | Beta vs SPY · alpha a year (t) | 0.97 · +5.0% (0.5) · R² 0.66 |
> | Rolling 126-day beta, latest | 0.82 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 1.05% a day · 16.7% a year |
> | Rolling 60-day volatility, latest | 17.7% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.69% · 1.69% · 1.59% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.88% · 2.39% · 2.65% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.56% · 2.12% · 2.30% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 4.13% · 2.74% · 3.63% |
> | Max drawdown | 38.9% (peak 2014-09-05, low 2016-01-20, recovered 2017-09-01 after 409 trading days) |
> | Current drawdown | 2.9% (11 days below the peak at 2025-11-12) |
> | Beta vs SPY · alpha a year (t) | 0.44 · +2.5% (0.8) · R² 0.28 |
> | Rolling 126-day beta, latest | 1.07 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Channel (Donchian) breakout v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.09 over the latest 126 days; backtest band -0.03 to 0.35, extremes -0.08 to 0.47
> - CVaR 95% (1 day): inside: 0.8% over the latest 252 days; backtest band 0.5% to 1.2%, extremes 0.4% to 1.4%
> - Max drawdown: inside: 3.9% over the latest 252 days; backtest band 2.6% to 10.2%, extremes 2.3% to 14.3%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.32% a day · 5.1% a year |
> | Rolling 60-day volatility, latest | 4.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.52% · 0.53% · 0.51% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.85% · 0.75% · 0.81% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.80% · 0.66% · 0.70% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.21% · 0.85% · 1.02% |
> | Max drawdown | 3.9% (peak 2026-02-27, low 2026-11-17, not recovered) |
> | Current drawdown | 3.3% (197 days below the peak at 2026-02-27) |
> | Beta vs SPY · alpha a year (t) | 0.13 · +0.5% (0.1) · R² 0.14 |
> | Rolling 126-day beta, latest | 0.09 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.38% a day · 6.1% a year |
> | Rolling 60-day volatility, latest | 6.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.64% · 0.61% · 0.58% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.08% · 0.87% · 0.95% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.92% · 0.77% · 0.83% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.34% · 1.00% · 1.22% |
> | Max drawdown | 15.3% (peak 2021-08-03, low 2022-11-03, recovered 2024-07-11 after 421 trading days) |
> | Current drawdown | 1.6% (28 days below the peak at 2025-10-20) |
> | Beta vs SPY · alpha a year (t) | 0.08 · +3.8% (2.7) · R² 0.06 |
> | Rolling 126-day beta, latest | 0.16 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Halloween indicator (sell in May) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.47 over the latest 126 days; backtest band 0.02 to 0.77, extremes -0.02 to 0.81
> - CVaR 95% (1 day): inside: 1.6% over the latest 252 days; backtest band 0.6% to 4.1%, extremes 0.4% to 4.1%
> - Max drawdown: inside: 8.0% over the latest 252 days; backtest band 2.1% to 27.5%, extremes 1.7% to 27.5%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.61% a day · 9.7% a year |
> | Rolling 60-day volatility, latest | 14.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.01% · 0.99% · 0.94% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.59% · 1.41% · 1.61% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.60% · 1.25% · 1.35% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.68% · 1.61% · 2.07% |
> | Max drawdown | 8.0% (peak 2026-11-04, low 2026-11-20, not recovered) |
> | Current drawdown | 4.7% (24 days below the peak at 2026-11-04) |
> | Beta vs SPY · alpha a year (t) | 0.53 · -0.8% (-0.1) · R² 0.67 |
> | Rolling 126-day beta, latest | 0.47 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.73% a day · 11.6% a year |
> | Rolling 60-day volatility, latest | 6.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.01% · 1.17% · 1.08% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.18% · 1.66% · 1.88% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.86% · 1.47% · 1.60% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.52% · 1.90% · 2.55% |
> | Max drawdown | 28.5% (peak 2007-10-29, low 2009-03-09, recovered 2010-11-04 after 420 trading days) |
> | Current drawdown | 5.3% (196 days below the peak at 2025-02-19) |
> | Beta vs SPY · alpha a year (t) | 0.42 · +1.2% (0.6) · R² 0.53 |
> | Rolling 126-day beta, latest | 0.22 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### 52-week-high momentum (sector ETFs) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.43 over the latest 126 days; backtest band 0.00 to 1.02, extremes -0.03 to 1.06
> - CVaR 95% (1 day): inside: 1.9% over the latest 252 days; backtest band 0.3% to 4.7%, extremes 0.1% to 5.0%
> - Max drawdown: inside: 7.3% over the latest 252 days; backtest band 0.8% to 30.7%, extremes 0.2% to 30.7%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.81% a day · 12.8% a year |
> | Rolling 60-day volatility, latest | 12.0% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.25% · 1.28% · 1.24% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.27% · 1.83% · 1.95% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.88% · 1.62% · 1.70% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.64% · 2.09% · 2.45% |
> | Max drawdown | 7.3% (peak 2026-08-19, low 2026-11-20, not recovered) |
> | Current drawdown | 4.7% (78 days below the peak at 2026-08-19) |
> | Beta vs SPY · alpha a year (t) | 0.47 · +5.5% (0.5) · R² 0.30 |
> | Rolling 126-day beta, latest | 0.43 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.91% a day · 14.4% a year |
> | Rolling 60-day volatility, latest | 12.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.36% · 1.44% · 1.33% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.59% · 2.05% · 2.29% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.21% · 1.82% · 1.97% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.82% · 2.35% · 3.15% |
> | Max drawdown | 30.7% (peak 2020-02-19, low 2020-03-23, recovered 2020-07-22 after 84 trading days) |
> | Current drawdown | 2.6% (23 days below the peak at 2025-10-27) |
> | Beta vs SPY · alpha a year (t) | 0.54 · +5.4% (2.4) · R² 0.56 |
> | Rolling 126-day beta, latest | 0.93 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Industries lead the stock market v2 (patched: high_vol)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.20 over the latest 126 days; backtest band 0.00 to 0.63, extremes -0.03 to 0.74
> - CVaR 95% (1 day): inside: 1.1% over the latest 252 days; backtest band 0.1% to 1.3%, extremes 0.0% to 1.6%
> - Max drawdown: inside: 3.6% over the latest 252 days; backtest band 0.8% to 7.1%, extremes 0.0% to 7.9%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.40% a day · 6.3% a year |
> | Rolling 60-day volatility, latest | 6.7% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.57% · 0.63% · 0.59% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.33% · 0.90% · 0.99% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.08% · 0.79% · 0.85% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.71% · 1.03% · 1.34% |
> | Max drawdown | 3.6% (peak 2026-06-02, low 2026-06-10, recovered 2026-09-21 after 70 trading days) |
> | Current drawdown | 2.4% (45 days below the peak at 2026-10-06) |
> | Beta vs SPY · alpha a year (t) | 0.22 · +3.6% (0.7) · R² 0.27 |
> | Rolling 126-day beta, latest | 0.20 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.33% a day · 5.3% a year |
> | Rolling 60-day volatility, latest | 6.7% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.42% · 0.52% · 0.49% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.27% · 0.75% · 0.85% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.89% · 0.66% · 0.71% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.61% · 0.86% · 1.11% |
> | Max drawdown | 7.9% (peak 2019-03-21, low 2019-08-05, recovered 2020-01-16 after 114 trading days) |
> | Current drawdown | 0.4% (21 days below the peak at 2025-10-29) |
> | Beta vs SPY · alpha a year (t) | 0.08 · +4.2% (3.6) · R² 0.10 |
> | Rolling 126-day beta, latest | 0.42 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Intermediate-horizon momentum (12 to 7 months ago) v1

> [!warning] Risk: outside range
> - Beta vs SPY: **OUTSIDE** (higher): 1.33 over the latest 126 days; backtest band 0.65 to 1.23, extremes -0.03 to 1.38
> - CVaR 95% (1 day): inside: 3.9% over the latest 252 days; backtest band 1.5% to 7.6%, extremes 0.1% to 7.8%
> - Max drawdown: inside: 21.5% over the latest 252 days; backtest band 5.4% to 40.4%, extremes 0.2% to 42.4%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 1.68% a day · 26.7% a year |
> | Rolling 60-day volatility, latest | 28.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 2.76% · 2.70% · 2.60% |
> | VaR 99% (historical · parametric · Monte Carlo) | 5.01% · 3.80% · 4.17% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 3.88% · 3.38% · 3.58% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 5.50% · 4.35% · 5.19% |
> | Max drawdown | 21.5% (peak 2026-10-05, low 2026-11-20, not recovered) |
> | Current drawdown | 15.0% (46 days below the peak at 2026-10-05) |
> | Beta vs SPY · alpha a year (t) | 1.39 · +0.5% (0.0) · R² 0.61 |
> | Rolling 126-day beta, latest | 1.33 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 1.35% a day · 21.5% a year |
> | Rolling 60-day volatility, latest | 11.4% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.82% · 2.17% · 2.01% |
> | VaR 99% (historical · parametric · Monte Carlo) | 4.21% · 3.07% · 3.29% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 3.28% · 2.72% · 2.89% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 6.31% · 3.51% · 4.46% |
> | Max drawdown | 42.4% (peak 2008-09-29, low 2008-11-20, recovered 2009-12-11 after 266 trading days) |
> | Current drawdown | 1.9% (11 days below the peak at 2025-11-12) |
> | Beta vs SPY · alpha a year (t) | 0.94 · -1.0% (-0.4) · R² 0.76 |
> | Rolling 126-day beta, latest | 0.85 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Low beta, long only (sector ETFs) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.09 over the latest 126 days; backtest band 0.00 to 0.85, extremes -0.03 to 0.91
> - CVaR 95% (1 day): inside: 1.5% over the latest 252 days; backtest band 0.3% to 4.5%, extremes 0.1% to 4.8%
> - Max drawdown: inside: 8.3% over the latest 252 days; backtest band 0.8% to 28.7%, extremes 0.2% to 28.7%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.78% a day · 12.3% a year |
> | Rolling 60-day volatility, latest | 13.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.24% · 1.23% · 1.24% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.62% · 1.75% · 1.77% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.50% · 1.55% · 1.57% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.77% · 2.01% · 2.06% |
> | Max drawdown | 8.3% (peak 2026-02-27, low 2026-03-20, recovered 2026-08-19 after 104 trading days) |
> | Current drawdown | 1.4% (17 days below the peak at 2026-11-13) |
> | Beta vs SPY · alpha a year (t) | 0.13 · +10.7% (0.9) · R² 0.02 |
> | Rolling 126-day beta, latest | 0.09 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.80% a day · 12.7% a year |
> | Rolling 60-day volatility, latest | 8.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.15% · 1.27% · 1.19% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.13% · 1.81% · 2.08% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.85% · 1.60% · 1.78% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.34% · 2.07% · 2.84% |
> | Max drawdown | 28.7% (peak 2020-02-18, low 2020-03-23, recovered 2020-10-09 after 140 trading days) |
> | Current drawdown | 0.0% |
> | Beta vs SPY · alpha a year (t) | 0.42 · +5.1% (2.3) · R² 0.43 |
> | Rolling 126-day beta, latest | 0.29 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Volatility timing across stocks, bonds and gold v3 (patched: down_month, high_vol)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.03 over the latest 126 days; backtest band -0.06 to 0.29, extremes -0.08 to 0.36
> - CVaR 95% (1 day): inside: 0.4% over the latest 252 days; backtest band 0.3% to 0.8%, extremes 0.3% to 0.9%
> - Max drawdown: inside: 2.8% over the latest 252 days; backtest band 1.6% to 5.8%, extremes 1.3% to 6.1%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.15% a day · 2.4% a year |
> | Rolling 60-day volatility, latest | 1.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.26% · 0.25% · 0.24% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.53% · 0.35% · 0.39% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.42% · 0.31% · 0.34% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 0.64% · 0.41% · 0.50% |
> | Max drawdown | 2.8% (peak 2026-02-25, low 2026-03-26, recovered 2026-09-03 after 111 trading days) |
> | Current drawdown | 0.2% (7 days below the peak at 2026-11-30) |
> | Beta vs SPY · alpha a year (t) | 0.08 · +0.1% (0.1) · R² 0.24 |
> | Rolling 126-day beta, latest | 0.03 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.24% a day · 3.8% a year |
> | Rolling 60-day volatility, latest | 3.3% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.38% · 0.38% · 0.36% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.75% · 0.54% · 0.61% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.60% · 0.48% · 0.52% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 0.95% · 0.62% · 0.80% |
> | Max drawdown | 6.1% (peak 2009-11-25, low 2010-05-20, recovered 2010-11-05 after 118 trading days) |
> | Current drawdown | 0.1% (1 days below the peak at 2025-11-26) |
> | Beta vs SPY · alpha a year (t) | 0.02 · +2.9% (3.3) · R² 0.01 |
> | Rolling 126-day beta, latest | 0.12 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Oil price changes predict stock returns v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.74 over the latest 126 days; backtest band 0.67 to 0.88, extremes 0.44 to 0.90
> - CVaR 95% (1 day): inside: 1.8% over the latest 252 days; backtest band 1.2% to 4.4%, extremes 0.8% to 4.6%
> - Max drawdown: inside: 9.3% over the latest 252 days; backtest band 4.3% to 34.7%, extremes 2.1% to 42.0%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.73% a day · 11.5% a year |
> | Rolling 60-day volatility, latest | 16.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.24% · 1.20% · 1.15% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.90% · 1.69% · 1.95% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.76% · 1.50% · 1.67% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.82% · 1.93% · 2.62% |
> | Max drawdown | 9.3% (peak 2026-01-27, low 2026-11-20, not recovered) |
> | Current drawdown | 6.1% (219 days below the peak at 2026-01-27) |
> | Beta vs SPY · alpha a year (t) | 0.73 · -9.1% (-2.4) · R² 0.89 |
> | Rolling 126-day beta, latest | 0.74 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.99% a day · 15.8% a year |
> | Rolling 60-day volatility, latest | 10.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.50% · 1.59% · 1.45% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.90% · 2.25% · 2.56% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.44% · 2.00% · 2.18% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 4.16% · 2.58% · 3.50% |
> | Max drawdown | 45.4% (peak 2007-10-09, low 2009-03-09, recovered 2012-09-13 after 888 trading days) |
> | Current drawdown | 0.5% (21 days below the peak at 2025-10-29) |
> | Beta vs SPY · alpha a year (t) | 0.77 · +0.2% (0.3) · R² 0.96 |
> | Rolling 126-day beta, latest | 0.87 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Risk parity (unlevered) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.21 over the latest 126 days; backtest band 0.06 to 0.42, extremes -0.09 to 0.47
> - CVaR 95% (1 day): inside: 1.0% over the latest 252 days; backtest band 0.6% to 2.1%, extremes 0.5% to 2.3%
> - Max drawdown: inside: 4.9% over the latest 252 days; backtest band 2.8% to 16.3%, extremes 2.4% to 16.3%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.41% a day · 6.5% a year |
> | Rolling 60-day volatility, latest | 6.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.70% · 0.66% · 0.66% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.14% · 0.93% · 0.99% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.95% · 0.83% · 0.87% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.33% · 1.07% · 1.19% |
> | Max drawdown | 4.9% (peak 2026-08-25, low 2026-11-20, not recovered) |
> | Current drawdown | 3.3% (74 days below the peak at 2026-08-25) |
> | Beta vs SPY · alpha a year (t) | 0.28 · +3.5% (0.7) · R² 0.39 |
> | Rolling 126-day beta, latest | 0.21 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.47% a day · 7.5% a year |
> | Rolling 60-day volatility, latest | 6.0% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.72% · 0.75% · 0.70% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.21% · 1.07% · 1.16% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.09% · 0.94% · 1.00% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.76% · 1.22% · 1.53% |
> | Max drawdown | 16.3% (peak 2020-02-21, low 2020-03-18, recovered 2020-07-22 after 87 trading days) |
> | Current drawdown | 0.6% (28 days below the peak at 2025-10-20) |
> | Beta vs SPY · alpha a year (t) | 0.20 · +4.0% (2.7) · R² 0.29 |
> | Rolling 126-day beta, latest | 0.21 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Same-calendar-month seasonality v2 (patched: stretched)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.69 over the latest 126 days; backtest band 0.00 to 1.02, extremes -0.03 to 1.06
> - CVaR 95% (1 day): inside: 1.8% over the latest 252 days; backtest band 0.0% to 5.1%, extremes 0.0% to 5.2%
> - Max drawdown: inside: 8.5% over the latest 252 days; backtest band 0.1% to 32.1%, extremes 0.0% to 32.1%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.78% a day · 12.4% a year |
> | Rolling 60-day volatility, latest | 16.7% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.10% · 1.25% · 1.18% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.04% · 1.77% · 1.94% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.79% · 1.57% · 1.66% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.68% · 2.03% · 2.52% |
> | Max drawdown | 8.5% (peak 2026-11-04, low 2026-11-20, not recovered) |
> | Current drawdown | 3.2% (24 days below the peak at 2026-11-04) |
> | Beta vs SPY · alpha a year (t) | 0.67 · +2.9% (0.4) · R² 0.66 |
> | Rolling 126-day beta, latest | 0.69 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.87% a day · 13.9% a year |
> | Rolling 60-day volatility, latest | 11.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.27% · 1.40% · 1.31% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.42% · 1.98% · 2.20% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.14% · 1.76% · 1.91% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.76% · 2.27% · 3.08% |
> | Max drawdown | 32.1% (peak 2020-02-12, low 2020-03-23, recovered 2020-08-24 after 107 trading days) |
> | Current drawdown | 2.1% (249 days below the peak at 2024-11-29) |
> | Beta vs SPY · alpha a year (t) | 0.46 · +2.8% (1.2) · R² 0.44 |
> | Rolling 126-day beta, latest | 0.79 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Sector momentum with a market moving-average filter (SPDRs) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.42 over the latest 126 days; backtest band 0.00 to 1.16, extremes -0.03 to 1.31
> - CVaR 95% (1 day): inside: 1.7% over the latest 252 days; backtest band 0.3% to 2.9%, extremes 0.1% to 3.2%
> - Max drawdown: inside: 6.8% over the latest 252 days; backtest band 0.8% to 20.4%, extremes 0.2% to 22.6%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.73% a day · 11.6% a year |
> | Rolling 60-day volatility, latest | 11.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.22% · 1.15% · 1.11% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.93% · 1.64% · 1.73% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.75% · 1.45% · 1.51% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.44% · 1.89% · 2.19% |
> | Max drawdown | 6.8% (peak 2026-10-29, low 2026-11-20, not recovered) |
> | Current drawdown | 3.2% (28 days below the peak at 2026-10-29) |
> | Beta vs SPY · alpha a year (t) | 0.49 · +9.3% (1.0) · R² 0.39 |
> | Rolling 126-day beta, latest | 0.42 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.80% a day · 12.6% a year |
> | Rolling 60-day volatility, latest | 13.6% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.31% · 1.27% · 1.17% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.38% · 1.80% · 2.00% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.03% · 1.60% · 1.70% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.26% · 2.07% · 2.66% |
> | Max drawdown | 22.6% (peak 2018-09-20, low 2018-12-24, recovered 2020-11-16 after 478 trading days) |
> | Current drawdown | 2.0% (23 days below the peak at 2025-10-27) |
> | Beta vs SPY · alpha a year (t) | 0.36 · +5.1% (2.1) · R² 0.32 |
> | Rolling 126-day beta, latest | 1.00 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Bond duration timing on the yield-curve slope v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: -0.01 over the latest 126 days; backtest band -0.14 to 0.03, extremes -0.26 to 0.07
> - CVaR 95% (1 day): inside: 0.6% over the latest 252 days; backtest band 0.1% to 0.8%, extremes 0.0% to 0.9%
> - Max drawdown: inside: 5.0% over the latest 252 days; backtest band 0.3% to 10.2%, extremes 0.1% to 12.9%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.27% a day · 4.3% a year |
> | Rolling 60-day volatility, latest | 5.5% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.41% · 0.45% · 0.44% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.69% · 0.63% · 0.67% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.61% · 0.56% · 0.58% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 0.86% · 0.72% · 0.80% |
> | Max drawdown | 5.0% (peak 2026-02-27, low 2026-10-05, not recovered) |
> | Current drawdown | 2.7% (197 days below the peak at 2026-02-27) |
> | Beta vs SPY · alpha a year (t) | 0.04 · -1.6% (-0.4) · R² 0.02 |
> | Rolling 126-day beta, latest | -0.01 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.17% a day · 2.7% a year |
> | Rolling 60-day volatility, latest | 3.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.25% · 0.28% · 0.26% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.55% · 0.39% · 0.45% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.44% · 0.35% · 0.38% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 0.74% · 0.45% · 0.61% |
> | Max drawdown | 13.1% (peak 2020-08-04, low 2022-06-14, recovered 2025-03-10 after 685 trading days) |
> | Current drawdown | 0.1% (1 days below the peak at 2025-11-26) |
> | Beta vs SPY · alpha a year (t) | -0.03 · +2.4% (3.8) · R² 0.04 |
> | Rolling 126-day beta, latest | -0.03 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Trend following on a broad ETF set v2 (patched: falling_knife)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.19 over the latest 126 days; backtest band -0.02 to 0.37, extremes -0.05 to 0.41
> - CVaR 95% (1 day): inside: 0.9% over the latest 252 days; backtest band 0.3% to 1.1%, extremes 0.1% to 1.1%
> - Max drawdown: inside: 4.1% over the latest 252 days; backtest band 1.2% to 8.9%, extremes 0.2% to 8.9%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.34% a day · 5.5% a year |
> | Rolling 60-day volatility, latest | 4.3% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.53% · 0.55% · 0.52% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.00% · 0.78% · 0.85% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.88% · 0.69% · 0.73% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.35% · 0.90% · 1.10% |
> | Max drawdown | 4.1% (peak 2026-02-27, low 2026-03-20, recovered 2026-08-12 after 99 trading days) |
> | Current drawdown | 2.1% (74 days below the peak at 2026-08-25) |
> | Beta vs SPY · alpha a year (t) | 0.25 · +2.4% (0.6) · R² 0.46 |
> | Rolling 126-day beta, latest | 0.19 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.25% a day · 3.9% a year |
> | Rolling 60-day volatility, latest | 4.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.37% · 0.39% · 0.36% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.69% · 0.55% · 0.63% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.61% · 0.49% · 0.54% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.07% · 0.64% · 0.87% |
> | Max drawdown | 8.9% (peak 2020-02-20, low 2020-03-19, recovered 2021-02-08 after 224 trading days) |
> | Current drawdown | 0.0% |
> | Beta vs SPY · alpha a year (t) | 0.11 · +2.4% (3.2) · R² 0.31 |
> | Rolling 126-day beta, latest | 0.30 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Time-series momentum across asset classes v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.20 over the latest 126 days; backtest band -0.08 to 0.66, extremes -0.24 to 0.80
> - CVaR 95% (1 day): inside: 1.4% over the latest 252 days; backtest band 0.8% to 1.9%, extremes 0.5% to 2.0%
> - Max drawdown: inside: 11.3% over the latest 252 days; backtest band 3.8% to 15.1%, extremes 2.6% to 18.5%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.56% a day · 8.9% a year |
> | Rolling 60-day volatility, latest | 9.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.00% · 0.92% · 0.88% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.71% · 1.29% · 1.35% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.43% · 1.15% · 1.18% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.92% · 1.48% · 1.66% |
> | Max drawdown | 11.3% (peak 2026-08-14, low 2026-11-24, not recovered) |
> | Current drawdown | 11.1% (81 days below the peak at 2026-08-14) |
> | Beta vs SPY · alpha a year (t) | 0.29 · -2.5% (-0.3) · R² 0.24 |
> | Rolling 126-day beta, latest | 0.20 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.57% a day · 9.1% a year |
> | Rolling 60-day volatility, latest | 6.3% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.88% · 0.91% · 0.87% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.68% · 1.30% · 1.49% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.37% · 1.15% · 1.26% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.25% · 1.49% · 1.97% |
> | Max drawdown | 18.5% (peak 2015-01-26, low 2016-01-20, recovered 2018-01-22 after 505 trading days) |
> | Current drawdown | 0.1% (28 days below the peak at 2025-10-20) |
> | Beta vs SPY · alpha a year (t) | 0.09 · +6.1% (2.9) · R² 0.04 |
> | Rolling 126-day beta, latest | 0.38 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Volatility-managed stock market exposure v3 (patched: below_200d, high_vol)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.65 over the latest 126 days; backtest band 0.00 to 0.81, extremes -0.03 to 0.83
> - CVaR 95% (1 day): inside: 1.6% over the latest 252 days; backtest band 0.5% to 1.8%, extremes 0.0% to 2.2%
> - Max drawdown: inside: 9.1% over the latest 252 days; backtest band 1.7% to 10.1%, extremes 0.0% to 12.3%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-09 (258 days) |
> | Volatility (log returns) | 0.62% a day · 9.8% a year |
> | Rolling 60-day volatility, latest | 15.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.95% · 1.00% · 0.95% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.82% · 1.41% · 1.60% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.63% · 1.25% · 1.36% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.82% · 1.62% · 2.12% |
> | Max drawdown | 9.1% (peak 2026-10-06, low 2026-11-20, not recovered) |
> | Current drawdown | 4.9% (45 days below the peak at 2026-10-06) |
> | Beta vs SPY · alpha a year (t) | 0.53 · -1.9% (-0.3) · R² 0.66 |
> | Rolling 126-day beta, latest | 0.65 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.49% a day · 7.8% a year |
> | Rolling 60-day volatility, latest | 7.4% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.80% · 0.78% · 0.74% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.68% · 1.11% · 1.25% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.32% · 0.98% · 1.08% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.07% · 1.28% · 1.67% |
> | Max drawdown | 12.3% (peak 2007-10-09, low 2008-01-22, recovered 2009-08-21 after 400 trading days) |
> | Current drawdown | 0.4% (21 days below the peak at 2025-10-29) |
> | Beta vs SPY · alpha a year (t) | 0.19 · +4.0% (2.5) · R² 0.23 |
> | Rolling 126-day beta, latest | 0.47 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

Related: [[00 - Research Loop]] · [[02 - Risk Limits]] · [[Strategy Library]] · [[A short live record must be compared with backtest windows of the same length]]
