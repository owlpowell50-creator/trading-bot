---
categories:
  - "[[Research]]"
  - "[[Bot docs]]"
type: risk-scorecard
updated: 2026-12-24
tags:
  - risk
  - research-loop
generated: tools/risk (python -m tools.risk run; never edit by hand)
---

# Risk Scorecard

> [!info] Measurement only. Generated 2026-12-24T02:00:12Z from `state/risk/scorecard.json`; market data through 2026-12-23. It never changes a limit and never trades.

Five measures for every strategy, both paper bots and the two accounts together: volatility of log returns (daily and ×√252, with a rolling 60-day line), one-day VaR at 95% and 99% three ways (historical, parametric normal, Monte Carlo Student-t), CVaR beyond each VaR, max drawdown with its dates, recovery and the current drawdown, and beta against SPY from R = α + βRm + ε with a rolling 126-day beta.

## Portfolio table

Current period: the live paper record for the bots and the accounts, the replay since Dec 2025 for the loop strategies. Flags = beta / CVaR / drawdown against the backtest range (ok inside, OUT outside the 5th-95th percentile band, OUT! beyond anything the backtest saw, – not judged).

| Name | Kind | Days | Vol a year | VaR 95% | CVaR 95% | Max DD | Current DD | Beta | Flags | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| Long-term bot (paper) | bot | 20 | 17.0% | 2.10% | 2.29% | 7.0% | 2.6% | 0.42 | ok / ok / OUT | **outside range** |
| Day-trader bot (paper) | bot | 19 | 7.7% | 0.81% | 1.12% | 3.2% | 2.4% | -0.06 | ok / OUT! / OUT! | **outside range** |
| ORB rules, one-year replay (SPY and QQQ) | strategy | 251 | 2.9% | 0.25% | 0.29% | 4.2% | 3.1% | -0.03 | – / – / – | **not judged** |
| Both paper accounts together | portfolio | 13 | 12.3% | 1.15% | 1.27% | 3.1% | 0.8% | 0.23 | – / – / – | **not judged** |
| Asset growth (investment) v1 | strategy | 267 | 15.1% | 1.49% | 2.01% | 8.9% | 6.5% | 0.77 | ok / ok / ok | **inside range** |
| Variable-length moving-average rule v1 | strategy | 267 | 10.7% | 1.17% | 1.71% | 9.4% | 9.4% | 0.58 | ok / ok / ok | **inside range** |
| Country momentum (single-country ETFs) v3 (patched: market_below_200d, stretched) | strategy | 267 | 23.6% | 1.39% | 3.26% | 24.8% | 14.6% | 0.94 | OUT / OUT / OUT | **outside range** |
| Long-horizon country mean reversion v1 | strategy | 267 | 18.0% | 1.76% | 2.58% | 12.1% | 10.4% | 0.94 | ok / ok / ok | **inside range** |
| Credit leads stocks (HYG vs IEF) v1 | strategy | 267 | 11.0% | 1.13% | 1.70% | 10.2% | 9.7% | 0.58 | ok / ok / ok | **inside range** |
| Channel (Donchian) breakout v1 | strategy | 267 | 5.0% | 0.51% | 0.76% | 4.0% | 3.1% | 0.11 | ok / ok / ok | **inside range** |
| Gross profitability (quality) v1 | strategy | 267 | 17.0% | 1.62% | 2.36% | 13.7% | 10.5% | 0.98 | ok / ok / ok | **inside range** |
| Halloween indicator (sell in May) v1 | strategy | 267 | 10.3% | 1.03% | 1.65% | 8.1% | 3.6% | 0.56 | ok / ok / ok | **inside range** |
| 52-week-high momentum (sector ETFs) v1 | strategy | 267 | 13.0% | 1.28% | 1.95% | 9.0% | 7.1% | 0.48 | ok / ok / ok | **inside range** |
| Internal bar strength (SPY) v1 | strategy | 267 | 10.3% | 1.01% | 1.59% | 9.3% | 5.2% | 0.55 | OUT / ok / ok | **outside range** |
| Industries lead the stock market v2 (patched: high_vol) | strategy | 267 | 6.2% | 0.57% | 1.04% | 3.6% | 2.2% | 0.20 | ok / ok / ok | **inside range** |
| Intermediate-horizon momentum (12 to 7 months ago) v1 | strategy | 267 | 26.8% | 2.77% | 3.87% | 21.5% | 17.7% | 1.36 | ok / ok / ok | **inside range** |
| Low beta, long only (sector ETFs) v1 | strategy | 267 | 12.7% | 1.31% | 1.61% | 8.3% | 4.1% | 0.16 | ok / ok / ok | **inside range** |
| Volatility timing across stocks, bonds and gold v3 (patched: down_month, high_vol) | strategy | 267 | 2.4% | 0.25% | 0.41% | 2.8% | 0.3% | 0.07 | ok / ok / ok | **inside range** |
| Oil price changes predict stock returns v1 | strategy | 267 | 12.0% | 1.24% | 1.80% | 9.4% | 5.0% | 0.73 | ok / ok / ok | **inside range** |
| Post-earnings-announcement drift v1 | strategy | 267 | 12.6% | 1.08% | 1.75% | 8.0% | 6.0% | 0.60 | ok / ok / ok | **inside range** |
| Polaris Greystone manager's four-fund rotation v2 (patched: falling_knife) | strategy | 267 | 10.3% | 1.06% | 1.47% | 8.0% | 4.6% | 0.59 | ok / ok / ok | **inside range** |
| Polaris-style tactical stock and bond mix v4 (patched: below_200d, high_vol, market_below_200d) | strategy | 267 | 7.6% | 0.86% | 1.24% | 6.5% | 4.8% | 0.36 | ok / ok / ok | **inside range** |
| Risk parity (unlevered) v1 | strategy | 267 | 6.5% | 0.70% | 0.96% | 4.9% | 4.0% | 0.27 | ok / ok / ok | **inside range** |
| Same-calendar-month seasonality v2 (patched: stretched) | strategy | 267 | 12.8% | 1.14% | 1.87% | 8.5% | 4.0% | 0.68 | ok / ok / ok | **inside range** |
| Sector momentum with a market moving-average filter (SPDRs) v1 | strategy | 267 | 12.0% | 1.34% | 1.83% | 9.1% | 6.9% | 0.50 | ok / ok / ok | **inside range** |
| Bond duration timing on the yield-curve slope v1 | strategy | 267 | 4.2% | 0.41% | 0.58% | 5.0% | 2.6% | 0.02 | ok / ok / ok | **inside range** |
| Three moving averages (SPY) v1 | strategy | 267 | 9.2% | 0.94% | 1.41% | 4.8% | 4.5% | 0.43 | ok / ok / ok | **inside range** |
| Trend following on a broad ETF set v2 (patched: falling_knife) | strategy | 267 | 5.5% | 0.55% | 0.87% | 4.1% | 2.8% | 0.24 | ok / ok / ok | **inside range** |
| Time-series momentum across asset classes v1 | strategy | 267 | 8.7% | 0.92% | 1.39% | 11.3% | 10.9% | 0.26 | ok / ok / ok | **inside range** |
| Owner's rule E-956e9d7d v1 | strategy | 267 | 0.4% | 0.00% | 0.01% | 0.3% | 0.3% | 0.00 | ok / ok / ok | **inside range** |
| Short-term reversal when the VIX is high v1 | strategy | 267 | 8.6% | 0.45% | 1.18% | 5.3% | 0.3% | 0.39 | ok / ok / ok | **inside range** |
| Equity timing on the VIX term structure v1 | strategy | 267 | 12.9% | 1.25% | 1.84% | 9.7% | 5.0% | 0.83 | ok / ok / ok | **inside range** |
| Volatility-managed stock market exposure v3 (patched: below_200d, high_vol) | strategy | 267 | 9.6% | 0.93% | 1.59% | 9.1% | 4.8% | 0.48 | ok / ok / ok | **inside range** |

4 outside their backtest range, 27 inside, 2 not judged.

Locked limits for reference (read-only, `bot/risk_lock.py`): day trader max drawdown 8%, daily loss 2%; long-term halt at 25% drawdown. This scorecard does not apply or change them.

## How the flags work

For beta, CVaR 95% and drawdown, the current value is measured on the latest 126 days (beta) or 252 days (CVaR, drawdown), or on the whole live record when it is shorter, never under 15 days. The backtest range is the same measure on every window of the same length in the backtest (stepped every 5 days): the band is its 5th to 95th percentile and the extremes its minimum and maximum. Same-length windows keep a short live record honest: 15 live days are compared with 15-day backtest windows, which are noisier. Under 60 days a flag says low confidence. Higher beta, CVaR or drawdown means more risk; a value below the band is flagged too, because a strategy that stops moving like its backtest has changed.

> [!warning] Read with care
> - The bots' live records are a few weeks long, so their flags are low confidence.
> - The day trader has been in no-trade mode since 4 Dec 2026; its reference is a one-year replay of the ORB rules (`state/yearsim`), not a backtest of what the account does now.
> - The loop strategies' current period is the Dec 2025 onward replay the owner allowed for learning only (9 Dec 2026). Nothing here selects or changes a rule.

## Cards

### Long-term bot (paper)

> [!warning] Risk: outside range
> - Beta vs SPY: inside: 0.42 over the latest 20 days; backtest band -0.21 to 1.04, extremes -0.68 to 1.39 · low confidence (under 60 days)
> - CVaR 95% (1 day): inside: 2.3% over the latest 20 days; backtest band 0.4% to 2.8%, extremes 0.1% to 4.1% · low confidence (under 60 days)
> - Max drawdown: **OUTSIDE** (higher): 7.0% over the latest 20 days; backtest band 0.6% to 5.9%, extremes 0.1% to 9.7% · low confidence (under 60 days)
>
> | live paper account | |
> |---|---|
> | Period | 2026-11-12 to 2026-12-23 (20 days) · low confidence |
> | Volatility (log returns) | 1.07% a day · 17.0% a year |
> | Rolling 60-day volatility, latest | – (under 60 days) |
> | VaR 95% (historical · parametric · Monte Carlo) | 2.10% · 1.88% · 1.89% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.25% · 2.59% · 2.64% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.29% · 2.32% · 2.37% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.29% · 2.94% · 3.07% |
> | Max drawdown | 7.0% (peak start of the record, low 2026-11-25, not recovered) |
> | Current drawdown | 2.6% (20 days below the peak at start of the record) |
> | Beta vs SPY · alpha a year (t) | 0.42 · -37.0% (-0.9) · R² 0.53 |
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
> - Beta vs SPY: inside: -0.06 over the latest 19 days; backtest band -0.11 to 0.10, extremes -0.14 to 0.13 · low confidence (under 60 days)
> - CVaR 95% (1 day): **BEYOND BACKTEST EXTREMES** (higher): 1.1% over the latest 19 days; backtest band 0.2% to 0.4%, extremes 0.2% to 0.4% · low confidence (under 60 days)
> - Max drawdown: **BEYOND BACKTEST EXTREMES** (higher): 3.2% over the latest 19 days; backtest band 0.2% to 1.3%, extremes 0.2% to 1.7% · low confidence (under 60 days)
>
> | live paper account | |
> |---|---|
> | Period | 2026-11-17 to 2026-12-23 (19 days) · low confidence |
> | Volatility (log returns) | 0.49% a day · 7.7% a year |
> | Rolling 60-day volatility, latest | – (under 60 days) |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.81% · 0.89% · 0.87% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.06% · 1.21% · 1.24% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.12% · 1.09% · 1.11% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.12% · 1.38% · 1.48% |
> | Max drawdown | 3.2% (peak 2026-11-19, low 2026-12-02, not recovered) |
> | Current drawdown | 2.4% (16 days below the peak at 2026-11-19) |
> | Beta vs SPY · alpha a year (t) | -0.06 · -29.2% (-1.0) · R² 0.06 |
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
> - Beta vs SPY: not judged (only 13 live days (needs 15))
> - CVaR 95% (1 day): not judged (only 13 live days (needs 15))
> - Max drawdown: not judged (only 13 live days (needs 15))
>
> | both live paper accounts | |
> |---|---|
> | Period | 2026-11-18 to 2026-12-23 (13 days) · low confidence |
> | Volatility (log returns) | 0.78% a day · 12.3% a year |
> | Rolling 60-day volatility, latest | – (under 60 days) |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.15% · 1.33% · 1.33% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.25% · 1.85% · 1.91% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.27% · 1.65% · 1.69% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.27% · 2.11% · 2.22% |
> | Max drawdown | 3.1% (peak start of the record, low 2026-11-25, not recovered) |
> | Current drawdown | 0.8% (13 days below the peak at start of the record) |
> | Beta vs SPY · alpha a year (t) | 0.23 · -13.1% (-0.3) · R² 0.37 |
> | Rolling 126-day beta, latest | – (under 126 days) |
>
> no combined backtest exists, so nothing is flagged against a range
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Asset growth (investment) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.69 over the latest 126 days; backtest band 0.00 to 1.12, extremes -0.03 to 1.17
> - CVaR 95% (1 day): inside: 2.0% over the latest 252 days; backtest band 0.1% to 5.6%, extremes 0.0% to 5.9%
> - Max drawdown: inside: 8.9% over the latest 252 days; backtest band 0.1% to 39.5%, extremes 0.1% to 39.7%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.95% a day · 15.1% a year |
> | Rolling 60-day volatility, latest | 18.5% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.49% · 1.48% · 1.44% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.18% · 2.12% · 2.31% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.01% · 1.88% · 1.99% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.16% · 2.44% · 2.89% |
> | Max drawdown | 8.9% (peak 2026-11-04, low 2026-11-20, not recovered) |
> | Current drawdown | 6.5% (33 days below the peak at 2026-11-04) |
> | Beta vs SPY · alpha a year (t) | 0.77 · +12.0% (1.3) · R² 0.62 |
> | Rolling 126-day beta, latest | 0.69 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.93% a day · 14.8% a year |
> | Rolling 60-day volatility, latest | 13.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.37% · 1.49% · 1.35% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.62% · 2.11% · 2.33% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.26% · 1.87% · 2.03% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 4.03% · 2.42% · 3.30% |
> | Max drawdown | 39.7% (peak 2020-01-17, low 2020-03-23, recovered 2020-11-24 after 172 trading days) |
> | Current drawdown | 0.0% |
> | Beta vs SPY · alpha a year (t) | 0.51 · +4.5% (1.8) · R² 0.47 |
> | Rolling 126-day beta, latest | 0.85 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Variable-length moving-average rule v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.52 over the latest 126 days; backtest band 0.00 to 0.85, extremes -0.03 to 0.87
> - CVaR 95% (1 day): inside: 1.8% over the latest 252 days; backtest band 0.3% to 2.6%, extremes 0.1% to 3.0%
> - Max drawdown: inside: 9.4% over the latest 252 days; backtest band 0.8% to 16.6%, extremes 0.2% to 16.7%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.68% a day · 10.7% a year |
> | Rolling 60-day volatility, latest | 13.3% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.17% · 1.12% · 1.07% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.82% · 1.57% · 1.76% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.71% · 1.40% · 1.51% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.88% · 1.80% · 2.28% |
> | Max drawdown | 9.4% (peak 2026-10-06, low 2026-12-23, not recovered) |
> | Current drawdown | 9.4% (54 days below the peak at 2026-10-06) |
> | Beta vs SPY · alpha a year (t) | 0.58 · -7.8% (-1.4) · R² 0.72 |
> | Rolling 126-day beta, latest | 0.52 |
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
> - Beta vs SPY: **OUTSIDE** (higher): 1.36 over the latest 126 days; backtest band 0.00 to 1.23, extremes -0.03 to 1.50
> - CVaR 95% (1 day): **OUTSIDE** (higher): 3.3% over the latest 252 days; backtest band 1.2% to 3.0%, extremes 0.3% to 3.4%
> - Max drawdown: **OUTSIDE** (higher): 24.8% over the latest 252 days; backtest band 6.1% to 18.8%, extremes 0.8% to 26.8%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 1.49% a day · 23.6% a year |
> | Rolling 60-day volatility, latest | 41.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.39% · 2.36% · 2.18% |
> | VaR 99% (historical · parametric · Monte Carlo) | 4.44% · 3.35% · 3.93% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 3.26% · 2.97% · 3.28% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 7.54% · 3.83% · 5.20% |
> | Max drawdown | 24.8% (peak 2026-08-17, low 2026-11-20, not recovered) |
> | Current drawdown | 14.6% (89 days below the peak at 2026-08-17) |
> | Beta vs SPY · alpha a year (t) | 0.94 · +8.6% (0.5) · R² 0.38 |
> | Rolling 126-day beta, latest | 1.36 |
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
> - Beta vs SPY: inside: 0.78 over the latest 126 days; backtest band 0.00 to 1.37, extremes -0.03 to 1.90
> - CVaR 95% (1 day): inside: 2.6% over the latest 252 days; backtest band 0.0% to 5.2%, extremes 0.0% to 5.6%
> - Max drawdown: inside: 12.1% over the latest 252 days; backtest band 0.1% to 34.9%, extremes 0.0% to 34.9%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 1.13% a day · 18.0% a year |
> | Rolling 60-day volatility, latest | 18.3% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.76% · 1.82% · 1.80% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.95% · 2.57% · 2.74% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.58% · 2.28% · 2.38% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.35% · 2.95% · 3.26% |
> | Max drawdown | 12.1% (peak 2026-08-25, low 2026-12-15, not recovered) |
> | Current drawdown | 10.4% (83 days below the peak at 2026-08-25) |
> | Beta vs SPY · alpha a year (t) | 0.94 · -0.7% (-0.1) · R² 0.66 |
> | Rolling 126-day beta, latest | 0.78 |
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

### Credit leads stocks (HYG vs IEF) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.48 over the latest 126 days; backtest band -0.15 to 0.83, extremes -0.21 to 0.84
> - CVaR 95% (1 day): inside: 1.7% over the latest 252 days; backtest band 0.7% to 2.4%, extremes 0.6% to 2.6%
> - Max drawdown: inside: 10.2% over the latest 252 days; backtest band 2.9% to 22.2%, extremes 2.1% to 32.2%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.69% a day · 11.0% a year |
> | Rolling 60-day volatility, latest | 13.6% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.13% · 1.13% · 1.10% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.79% · 1.60% · 1.84% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.70% · 1.42% · 1.56% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.89% · 1.83% · 2.39% |
> | Max drawdown | 10.2% (peak 2026-10-06, low 2026-12-03, not recovered) |
> | Current drawdown | 9.7% (54 days below the peak at 2026-10-06) |
> | Beta vs SPY · alpha a year (t) | 0.58 · -5.3% (-0.9) · R² 0.68 |
> | Rolling 126-day beta, latest | 0.48 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.64% a day · 10.1% a year |
> | Rolling 60-day volatility, latest | 8.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.01% · 1.01% · 0.96% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.99% · 1.44% · 1.63% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.61% · 1.28% · 1.39% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.62% · 1.65% · 2.13% |
> | Max drawdown | 32.2% (peak 2021-11-18, low 2022-11-03, not recovered) |
> | Current drawdown | 5.2% (1010 days below the peak at 2021-11-18) |
> | Beta vs SPY · alpha a year (t) | 0.21 · +4.5% (2.1) · R² 0.17 |
> | Rolling 126-day beta, latest | 0.50 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Channel (Donchian) breakout v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.06 over the latest 126 days; backtest band -0.03 to 0.35, extremes -0.08 to 0.47
> - CVaR 95% (1 day): inside: 0.8% over the latest 252 days; backtest band 0.5% to 1.2%, extremes 0.4% to 1.4%
> - Max drawdown: inside: 4.0% over the latest 252 days; backtest band 2.6% to 10.2%, extremes 2.3% to 14.3%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.32% a day · 5.0% a year |
> | Rolling 60-day volatility, latest | 3.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.51% · 0.52% · 0.50% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.84% · 0.73% · 0.81% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.76% · 0.65% · 0.69% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.21% · 0.84% · 1.01% |
> | Max drawdown | 4.0% (peak 2026-02-27, low 2026-11-17, not recovered) |
> | Current drawdown | 3.1% (206 days below the peak at 2026-02-27) |
> | Beta vs SPY · alpha a year (t) | 0.11 · +0.5% (0.1) · R² 0.12 |
> | Rolling 126-day beta, latest | 0.06 |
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

### Gross profitability (quality) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.89 over the latest 126 days; backtest band 0.00 to 1.12, extremes -0.03 to 1.16
> - CVaR 95% (1 day): inside: 2.4% over the latest 252 days; backtest band 0.2% to 5.4%, extremes 0.1% to 5.7%
> - Max drawdown: inside: 13.7% over the latest 252 days; backtest band 0.5% to 33.2%, extremes 0.1% to 33.2%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 1.07% a day · 17.0% a year |
> | Rolling 60-day volatility, latest | 21.5% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.62% · 1.72% · 1.67% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.86% · 2.44% · 2.72% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.36% · 2.16% · 2.36% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.61% · 2.79% · 3.48% |
> | Max drawdown | 13.7% (peak 2026-06-30, low 2026-11-20, not recovered) |
> | Current drawdown | 10.5% (122 days below the peak at 2026-06-30) |
> | Beta vs SPY · alpha a year (t) | 0.98 · -0.2% (0.0) · R² 0.79 |
> | Rolling 126-day beta, latest | 0.89 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 1.04% a day · 16.5% a year |
> | Rolling 60-day volatility, latest | 13.6% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.57% · 1.65% · 1.56% |
> | VaR 99% (historical · parametric · Monte Carlo) | 3.08% · 2.34% · 2.72% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.52% · 2.07% · 2.31% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 4.27% · 2.69% · 3.66% |
> | Max drawdown | 33.2% (peak 2020-02-19, low 2020-03-23, recovered 2020-06-08 after 53 trading days) |
> | Current drawdown | 0.7% (23 days below the peak at 2025-10-27) |
> | Beta vs SPY · alpha a year (t) | 0.62 · +7.2% (2.8) · R² 0.57 |
> | Rolling 126-day beta, latest | 0.99 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Halloween indicator (sell in May) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.56 over the latest 126 days; backtest band 0.02 to 0.77, extremes -0.02 to 0.81
> - CVaR 95% (1 day): inside: 1.7% over the latest 252 days; backtest band 0.6% to 4.1%, extremes 0.4% to 4.1%
> - Max drawdown: inside: 8.1% over the latest 252 days; backtest band 2.1% to 27.5%, extremes 1.7% to 27.5%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.65% a day · 10.3% a year |
> | Rolling 60-day volatility, latest | 17.0% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.03% · 1.05% · 0.99% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.87% · 1.49% · 1.70% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.65% · 1.32% · 1.43% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.91% · 1.71% · 2.20% |
> | Max drawdown | 8.1% (peak 2026-11-04, low 2026-12-15, not recovered) |
> | Current drawdown | 3.6% (33 days below the peak at 2026-11-04) |
> | Beta vs SPY · alpha a year (t) | 0.56 · -0.6% (-0.1) · R² 0.70 |
> | Rolling 126-day beta, latest | 0.56 |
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
> - Beta vs SPY: inside: 0.38 over the latest 126 days; backtest band 0.00 to 1.02, extremes -0.03 to 1.06
> - CVaR 95% (1 day): inside: 2.0% over the latest 252 days; backtest band 0.3% to 4.7%, extremes 0.1% to 5.0%
> - Max drawdown: inside: 9.0% over the latest 252 days; backtest band 0.8% to 30.7%, extremes 0.2% to 30.7%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.82% a day · 13.0% a year |
> | Rolling 60-day volatility, latest | 13.4% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.28% · 1.32% · 1.26% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.34% · 1.86% · 1.99% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.95% · 1.65% · 1.73% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.69% · 2.14% · 2.51% |
> | Max drawdown | 9.0% (peak 2026-08-19, low 2026-12-16, not recovered) |
> | Current drawdown | 7.1% (87 days below the peak at 2026-08-19) |
> | Beta vs SPY · alpha a year (t) | 0.48 · +2.1% (0.2) · R² 0.33 |
> | Rolling 126-day beta, latest | 0.38 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.91% a day · 14.4% a year |
> | Rolling 60-day volatility, latest | 12.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.36% · 1.44% · 1.33% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.59% · 2.05% · 2.29% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.21% · 1.82% · 1.97% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.81% · 2.35% · 3.15% |
> | Max drawdown | 30.7% (peak 2020-02-19, low 2020-03-23, recovered 2020-07-22 after 84 trading days) |
> | Current drawdown | 2.6% (23 days below the peak at 2025-10-27) |
> | Beta vs SPY · alpha a year (t) | 0.54 · +5.4% (2.4) · R² 0.56 |
> | Rolling 126-day beta, latest | 0.93 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Internal bar strength (SPY) v1

> [!warning] Risk: outside range
> - Beta vs SPY: **OUTSIDE** (higher): 0.62 over the latest 126 days; backtest band 0.22 to 0.48, extremes 0.00 to 0.63
> - CVaR 95% (1 day): inside: 1.6% over the latest 252 days; backtest band 0.6% to 3.0%, extremes 0.5% to 3.7%
> - Max drawdown: inside: 9.3% over the latest 252 days; backtest band 2.0% to 21.5%, extremes 1.5% to 21.8%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.65% a day · 10.3% a year |
> | Rolling 60-day volatility, latest | 16.4% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.01% · 1.06% · 0.99% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.58% · 1.49% · 1.67% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.59% · 1.32% · 1.44% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.68% · 1.71% · 2.25% |
> | Max drawdown | 9.3% (peak 2026-06-15, low 2026-11-20, not recovered) |
> | Current drawdown | 5.2% (132 days below the peak at 2026-06-15) |
> | Beta vs SPY · alpha a year (t) | 0.55 · -2.8% (-0.5) · R² 0.69 |
> | Rolling 126-day beta, latest | 0.62 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.68% a day · 10.7% a year |
> | Rolling 60-day volatility, latest | 6.0% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.79% · 1.07% · 0.99% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.05% · 1.53% · 1.76% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.59% · 1.35% · 1.49% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.95% · 1.75% · 2.42% |
> | Max drawdown | 21.8% (peak 2008-06-09, low 2008-10-10, recovered 2008-10-28 after 12 trading days) |
> | Current drawdown | 0.0% |
> | Beta vs SPY · alpha a year (t) | 0.37 · +4.7% (2.6) · R² 0.46 |
> | Rolling 126-day beta, latest | 0.18 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Industries lead the stock market v2 (patched: high_vol)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.13 over the latest 126 days; backtest band 0.00 to 0.63, extremes -0.03 to 0.74
> - CVaR 95% (1 day): inside: 1.1% over the latest 252 days; backtest band 0.1% to 1.3%, extremes 0.0% to 1.6%
> - Max drawdown: inside: 3.6% over the latest 252 days; backtest band 0.8% to 7.1%, extremes 0.0% to 7.9%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.39% a day · 6.2% a year |
> | Rolling 60-day volatility, latest | 5.5% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.57% · 0.62% · 0.57% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.31% · 0.88% · 0.98% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.04% · 0.78% · 0.84% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.71% · 1.01% · 1.32% |
> | Max drawdown | 3.6% (peak 2026-06-02, low 2026-06-10, recovered 2026-09-21 after 70 trading days) |
> | Current drawdown | 2.2% (54 days below the peak at 2026-10-06) |
> | Beta vs SPY · alpha a year (t) | 0.20 · +3.5% (0.7) · R² 0.24 |
> | Rolling 126-day beta, latest | 0.13 |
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

> [!success] Risk: inside range
> - Beta vs SPY: inside: 1.21 over the latest 126 days; backtest band 0.65 to 1.23, extremes -0.03 to 1.38
> - CVaR 95% (1 day): inside: 4.0% over the latest 252 days; backtest band 1.5% to 7.6%, extremes 0.1% to 7.8%
> - Max drawdown: inside: 21.5% over the latest 252 days; backtest band 5.4% to 40.4%, extremes 0.2% to 42.4%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 1.69% a day · 26.8% a year |
> | Rolling 60-day volatility, latest | 29.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 2.77% · 2.72% · 2.65% |
> | VaR 99% (historical · parametric · Monte Carlo) | 5.00% · 3.84% · 4.19% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 3.87% · 3.41% · 3.62% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 5.50% · 4.39% · 5.21% |
> | Max drawdown | 21.5% (peak 2026-10-05, low 2026-11-20, not recovered) |
> | Current drawdown | 17.7% (55 days below the peak at 2026-10-05) |
> | Beta vs SPY · alpha a year (t) | 1.36 · -4.3% (-0.3) · R² 0.62 |
> | Rolling 126-day beta, latest | 1.21 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 1.35% a day · 21.5% a year |
> | Rolling 60-day volatility, latest | 11.4% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.82% · 2.17% · 2.01% |
> | VaR 99% (historical · parametric · Monte Carlo) | 4.15% · 3.06% · 3.29% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 3.28% · 2.72% · 2.89% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 6.30% · 3.51% · 4.46% |
> | Max drawdown | 42.4% (peak 2008-09-29, low 2008-11-20, recovered 2009-12-11 after 266 trading days) |
> | Current drawdown | 1.9% (11 days below the peak at 2025-11-12) |
> | Beta vs SPY · alpha a year (t) | 0.93 · -1.0% (-0.4) · R² 0.76 |
> | Rolling 126-day beta, latest | 0.85 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Low beta, long only (sector ETFs) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.17 over the latest 126 days; backtest band 0.00 to 0.85, extremes -0.03 to 0.91
> - CVaR 95% (1 day): inside: 1.6% over the latest 252 days; backtest band 0.3% to 4.5%, extremes 0.1% to 4.8%
> - Max drawdown: inside: 8.3% over the latest 252 days; backtest band 0.8% to 28.7%, extremes 0.2% to 28.7%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.80% a day · 12.7% a year |
> | Rolling 60-day volatility, latest | 15.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.31% · 1.28% · 1.29% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.67% · 1.82% · 1.86% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.61% · 1.61% · 1.65% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.08% · 2.08% · 2.19% |
> | Max drawdown | 8.3% (peak 2026-02-27, low 2026-03-20, recovered 2026-08-19 after 104 trading days) |
> | Current drawdown | 4.1% (26 days below the peak at 2026-11-13) |
> | Beta vs SPY · alpha a year (t) | 0.16 · +7.3% (0.6) · R² 0.04 |
> | Rolling 126-day beta, latest | 0.17 |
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
> - Beta vs SPY: inside: 0.02 over the latest 126 days; backtest band -0.06 to 0.29, extremes -0.08 to 0.36
> - CVaR 95% (1 day): inside: 0.4% over the latest 252 days; backtest band 0.3% to 0.8%, extremes 0.3% to 0.9%
> - Max drawdown: inside: 2.8% over the latest 252 days; backtest band 1.6% to 5.8%, extremes 1.3% to 6.1%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.15% a day · 2.4% a year |
> | Rolling 60-day volatility, latest | 0.7% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.25% · 0.25% · 0.23% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.53% · 0.35% · 0.39% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.41% · 0.31% · 0.33% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 0.64% · 0.40% · 0.50% |
> | Max drawdown | 2.8% (peak 2026-02-25, low 2026-03-26, recovered 2026-09-03 after 111 trading days) |
> | Current drawdown | 0.3% (1 days below the peak at 2026-12-21) |
> | Beta vs SPY · alpha a year (t) | 0.07 · +0.2% (0.1) · R² 0.22 |
> | Rolling 126-day beta, latest | 0.02 |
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
> - Beta vs SPY: inside: 0.75 over the latest 126 days; backtest band 0.67 to 0.88, extremes 0.44 to 0.90
> - CVaR 95% (1 day): inside: 1.8% over the latest 252 days; backtest band 1.2% to 4.4%, extremes 0.8% to 4.6%
> - Max drawdown: inside: 9.4% over the latest 252 days; backtest band 4.3% to 34.7%, extremes 2.1% to 42.0%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.76% a day · 12.0% a year |
> | Rolling 60-day volatility, latest | 17.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.24% · 1.25% · 1.20% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.16% · 1.75% · 2.02% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.80% · 1.56% · 1.73% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.90% · 2.01% · 2.70% |
> | Max drawdown | 9.4% (peak 2026-01-27, low 2026-12-15, not recovered) |
> | Current drawdown | 5.0% (228 days below the peak at 2026-01-27) |
> | Beta vs SPY · alpha a year (t) | 0.73 · -8.8% (-2.4) · R² 0.90 |
> | Rolling 126-day beta, latest | 0.75 |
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

### Post-earnings-announcement drift v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.54 over the latest 126 days; backtest band 0.00 to 1.01, extremes -0.03 to 1.15
> - CVaR 95% (1 day): inside: 1.8% over the latest 252 days; backtest band 0.0% to 5.3%, extremes 0.0% to 5.4%
> - Max drawdown: inside: 8.0% over the latest 252 days; backtest band 0.1% to 34.8%, extremes 0.0% to 34.8%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.79% a day · 12.6% a year |
> | Rolling 60-day volatility, latest | 17.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.08% · 1.24% · 1.22% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.97% · 1.77% · 1.93% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.75% · 1.57% · 1.69% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.89% · 2.03% · 2.49% |
> | Max drawdown | 8.0% (peak 2026-11-04, low 2026-11-20, not recovered) |
> | Current drawdown | 6.0% (33 days below the peak at 2026-11-04) |
> | Beta vs SPY · alpha a year (t) | 0.60 · +10.5% (1.3) · R² 0.55 |
> | Rolling 126-day beta, latest | 0.54 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.85% a day · 13.5% a year |
> | Rolling 60-day volatility, latest | 10.0% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.22% · 1.35% · 1.23% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.49% · 1.92% · 2.10% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.07% · 1.70% · 1.83% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.64% · 2.20% · 2.94% |
> | Max drawdown | 34.8% (peak 2020-02-19, low 2020-03-23, recovered 2020-12-17 after 188 trading days) |
> | Current drawdown | 0.0% |
> | Beta vs SPY · alpha a year (t) | 0.46 · +3.8% (1.6) · R² 0.46 |
> | Rolling 126-day beta, latest | 0.63 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Polaris Greystone manager's four-fund rotation v2 (patched: falling_knife)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.52 over the latest 126 days; backtest band -0.06 to 0.70, extremes -0.29 to 0.77
> - CVaR 95% (1 day): inside: 1.5% over the latest 252 days; backtest band 0.8% to 1.8%, extremes 0.6% to 2.0%
> - Max drawdown: inside: 8.0% over the latest 252 days; backtest band 2.8% to 13.1%, extremes 1.8% to 13.2%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.65% a day · 10.3% a year |
> | Rolling 60-day volatility, latest | 11.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.06% · 1.06% · 1.03% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.90% · 1.50% · 1.62% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.47% · 1.33% · 1.40% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.20% · 1.71% · 2.02% |
> | Max drawdown | 8.0% (peak 2026-02-25, low 2026-03-27, recovered 2026-08-04 after 88 trading days) |
> | Current drawdown | 4.6% (91 days below the peak at 2026-08-13) |
> | Beta vs SPY · alpha a year (t) | 0.59 · -3.3% (-0.7) · R² 0.78 |
> | Rolling 126-day beta, latest | 0.52 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.53% a day · 8.4% a year |
> | Rolling 60-day volatility, latest | 8.0% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.83% · 0.84% · 0.78% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.53% · 1.20% · 1.34% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.28% · 1.06% · 1.15% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.09% · 1.38% · 1.77% |
> | Max drawdown | 13.6% (peak 2021-11-09, low 2023-03-15, recovered 2024-03-01 after 242 trading days) |
> | Current drawdown | 0.5% (11 days below the peak at 2025-11-12) |
> | Beta vs SPY · alpha a year (t) | 0.20 · +3.9% (2.2) · R² 0.23 |
> | Rolling 126-day beta, latest | 0.62 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Polaris-style tactical stock and bond mix v4 (patched: below_200d, high_vol, market_below_200d)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.30 over the latest 126 days; backtest band 0.00 to 0.83, extremes -0.03 to 0.87
> - CVaR 95% (1 day): inside: 1.3% over the latest 252 days; backtest band 0.4% to 1.9%, extremes 0.0% to 2.3%
> - Max drawdown: inside: 6.5% over the latest 252 days; backtest band 1.3% to 10.5%, extremes 0.1% to 11.4%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.48% a day · 7.6% a year |
> | Rolling 60-day volatility, latest | 9.5% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.86% · 0.80% · 0.76% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.51% · 1.13% · 1.26% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.24% · 1.00% · 1.06% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.80% · 1.29% · 1.57% |
> | Max drawdown | 6.5% (peak 2026-01-12, low 2026-11-20, not recovered) |
> | Current drawdown | 4.8% (238 days below the peak at 2026-01-12) |
> | Beta vs SPY · alpha a year (t) | 0.36 · -6.0% (-1.2) · R² 0.55 |
> | Rolling 126-day beta, latest | 0.30 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.48% a day · 7.6% a year |
> | Rolling 60-day volatility, latest | 8.1% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.74% · 0.76% · 0.71% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.55% · 1.08% · 1.21% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.28% · 0.95% · 1.04% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.14% · 1.24% · 1.61% |
> | Max drawdown | 11.4% (peak 2018-10-01, low 2019-08-05, recovered 2020-01-13 after 111 trading days) |
> | Current drawdown | 0.6% (22 days below the peak at 2025-10-28) |
> | Beta vs SPY · alpha a year (t) | 0.17 · +4.2% (2.7) · R² 0.20 |
> | Rolling 126-day beta, latest | 0.53 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Risk parity (unlevered) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.20 over the latest 126 days; backtest band 0.06 to 0.42, extremes -0.09 to 0.47
> - CVaR 95% (1 day): inside: 1.0% over the latest 252 days; backtest band 0.6% to 2.1%, extremes 0.5% to 2.2%
> - Max drawdown: inside: 4.9% over the latest 252 days; backtest band 2.8% to 16.3%, extremes 2.4% to 16.3%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.41% a day · 6.5% a year |
> | Rolling 60-day volatility, latest | 6.6% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.70% · 0.66% · 0.66% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.13% · 0.94% · 0.99% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.96% · 0.83% · 0.87% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.33% · 1.07% · 1.19% |
> | Max drawdown | 4.9% (peak 2026-08-25, low 2026-11-20, not recovered) |
> | Current drawdown | 4.0% (83 days below the peak at 2026-08-25) |
> | Beta vs SPY · alpha a year (t) | 0.27 · +2.3% (0.5) · R² 0.40 |
> | Rolling 126-day beta, latest | 0.20 |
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
> | Max drawdown | 16.3% (peak 2020-02-21, low 2020-03-18, recovered 2020-07-21 after 86 trading days) |
> | Current drawdown | 0.6% (28 days below the peak at 2025-10-20) |
> | Beta vs SPY · alpha a year (t) | 0.20 · +4.0% (2.7) · R² 0.29 |
> | Rolling 126-day beta, latest | 0.21 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Same-calendar-month seasonality v2 (patched: stretched)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.72 over the latest 126 days; backtest band 0.00 to 1.02, extremes -0.03 to 1.06
> - CVaR 95% (1 day): inside: 1.9% over the latest 252 days; backtest band 0.0% to 5.1%, extremes 0.0% to 5.2%
> - Max drawdown: inside: 8.5% over the latest 252 days; backtest band 0.1% to 32.1%, extremes 0.0% to 32.1%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.81% a day · 12.8% a year |
> | Rolling 60-day volatility, latest | 18.6% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.14% · 1.29% · 1.24% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.23% · 1.84% · 2.03% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.87% · 1.63% · 1.74% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.88% · 2.10% · 2.63% |
> | Max drawdown | 8.5% (peak 2026-11-04, low 2026-11-20, not recovered) |
> | Current drawdown | 4.0% (33 days below the peak at 2026-11-04) |
> | Beta vs SPY · alpha a year (t) | 0.68 · +1.0% (0.1) · R² 0.68 |
> | Rolling 126-day beta, latest | 0.72 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.87% a day · 13.9% a year |
> | Rolling 60-day volatility, latest | 11.9% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.27% · 1.40% · 1.31% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.42% · 1.98% · 2.20% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.13% · 1.76% · 1.91% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.76% · 2.27% · 3.08% |
> | Max drawdown | 32.1% (peak 2020-02-12, low 2020-03-23, recovered 2020-08-24 after 107 trading days) |
> | Current drawdown | 2.1% (249 days below the peak at 2024-11-29) |
> | Beta vs SPY · alpha a year (t) | 0.46 · +2.8% (1.2) · R² 0.44 |
> | Rolling 126-day beta, latest | 0.79 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Sector momentum with a market moving-average filter (SPDRs) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.41 over the latest 126 days; backtest band 0.00 to 1.16, extremes -0.03 to 1.31
> - CVaR 95% (1 day): inside: 1.9% over the latest 252 days; backtest band 0.3% to 2.9%, extremes 0.1% to 3.2%
> - Max drawdown: inside: 9.1% over the latest 252 days; backtest band 0.8% to 20.3%, extremes 0.2% to 22.6%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.76% a day · 12.0% a year |
> | Rolling 60-day volatility, latest | 13.7% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.34% · 1.20% · 1.16% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.08% · 1.71% · 1.78% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.83% · 1.52% · 1.56% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.56% · 1.96% · 2.25% |
> | Max drawdown | 9.1% (peak 2026-10-29, low 2026-12-15, not recovered) |
> | Current drawdown | 6.9% (37 days below the peak at 2026-10-29) |
> | Beta vs SPY · alpha a year (t) | 0.50 · +4.5% (0.5) · R² 0.42 |
> | Rolling 126-day beta, latest | 0.41 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.80% a day · 12.6% a year |
> | Rolling 60-day volatility, latest | 13.6% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.31% · 1.27% · 1.17% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.38% · 1.80% · 2.00% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.03% · 1.60% · 1.70% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.26% · 2.07% · 2.65% |
> | Max drawdown | 22.6% (peak 2018-09-20, low 2018-12-24, recovered 2020-11-16 after 478 trading days) |
> | Current drawdown | 2.0% (23 days below the peak at 2025-10-27) |
> | Beta vs SPY · alpha a year (t) | 0.36 · +5.1% (2.1) · R² 0.32 |
> | Rolling 126-day beta, latest | 1.00 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Bond duration timing on the yield-curve slope v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: -0.04 over the latest 126 days; backtest band -0.14 to 0.03, extremes -0.26 to 0.07
> - CVaR 95% (1 day): inside: 0.6% over the latest 252 days; backtest band 0.1% to 0.8%, extremes 0.0% to 0.9%
> - Max drawdown: inside: 5.0% over the latest 252 days; backtest band 0.3% to 10.2%, extremes 0.1% to 12.9%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.26% a day · 4.2% a year |
> | Rolling 60-day volatility, latest | 4.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.41% · 0.44% · 0.44% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.69% · 0.62% · 0.64% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.58% · 0.55% · 0.57% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 0.75% · 0.70% · 0.76% |
> | Max drawdown | 5.0% (peak 2026-02-27, low 2026-10-05, not recovered) |
> | Current drawdown | 2.6% (206 days below the peak at 2026-02-27) |
> | Beta vs SPY · alpha a year (t) | 0.02 · -1.4% (-0.3) · R² 0.01 |
> | Rolling 126-day beta, latest | -0.04 |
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

### Three moving averages (SPY) v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.36 over the latest 126 days; backtest band 0.00 to 0.83, extremes -0.03 to 0.85
> - CVaR 95% (1 day): inside: 1.4% over the latest 252 days; backtest band 0.3% to 1.9%, extremes 0.1% to 2.2%
> - Max drawdown: inside: 4.8% over the latest 252 days; backtest band 0.8% to 10.5%, extremes 0.2% to 12.6%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.58% a day · 9.2% a year |
> | Rolling 60-day volatility, latest | 9.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.94% · 0.93% · 0.88% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.51% · 1.32% · 1.46% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.41% · 1.17% · 1.26% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.45% · 1.51% · 1.91% |
> | Max drawdown | 4.8% (peak 2026-10-06, low 2026-11-05, not recovered) |
> | Current drawdown | 4.5% (54 days below the peak at 2026-10-06) |
> | Beta vs SPY · alpha a year (t) | 0.43 · +0.8% (0.1) · R² 0.52 |
> | Rolling 126-day beta, latest | 0.36 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.51% a day · 8.1% a year |
> | Rolling 60-day volatility, latest | 10.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.83% · 0.81% · 0.75% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.69% · 1.15% · 1.33% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.35% · 1.02% · 1.12% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.21% · 1.33% · 1.81% |
> | Max drawdown | 15.8% (peak 2010-04-23, low 2012-07-24, recovered 2013-07-18 after 246 trading days) |
> | Current drawdown | 0.4% (21 days below the peak at 2025-10-29) |
> | Beta vs SPY · alpha a year (t) | 0.20 · +4.6% (2.8) · R² 0.24 |
> | Rolling 126-day beta, latest | 0.81 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Trend following on a broad ETF set v2 (patched: falling_knife)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.18 over the latest 126 days; backtest band -0.02 to 0.37, extremes -0.05 to 0.41
> - CVaR 95% (1 day): inside: 0.9% over the latest 252 days; backtest band 0.3% to 1.1%, extremes 0.1% to 1.1%
> - Max drawdown: inside: 4.1% over the latest 252 days; backtest band 1.2% to 8.9%, extremes 0.2% to 8.9%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.34% a day · 5.5% a year |
> | Rolling 60-day volatility, latest | 4.5% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.55% · 0.55% · 0.53% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.00% · 0.78% · 0.85% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.87% · 0.69% · 0.73% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.35% · 0.90% · 1.09% |
> | Max drawdown | 4.1% (peak 2026-02-27, low 2026-03-20, recovered 2026-08-12 after 99 trading days) |
> | Current drawdown | 2.8% (83 days below the peak at 2026-08-25) |
> | Beta vs SPY · alpha a year (t) | 0.24 · +1.4% (0.4) · R² 0.47 |
> | Rolling 126-day beta, latest | 0.18 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.25% a day · 3.9% a year |
> | Rolling 60-day volatility, latest | 4.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.37% · 0.39% · 0.36% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.69% · 0.55% · 0.63% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.61% · 0.49% · 0.54% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.07% · 0.64% · 0.86% |
> | Max drawdown | 8.9% (peak 2020-02-20, low 2020-03-19, recovered 2021-02-08 after 224 trading days) |
> | Current drawdown | 0.0% |
> | Beta vs SPY · alpha a year (t) | 0.11 · +2.4% (3.2) · R² 0.31 |
> | Rolling 126-day beta, latest | 0.30 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Time-series momentum across asset classes v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.16 over the latest 126 days; backtest band -0.08 to 0.66, extremes -0.24 to 0.79
> - CVaR 95% (1 day): inside: 1.4% over the latest 252 days; backtest band 0.8% to 1.9%, extremes 0.5% to 2.0%
> - Max drawdown: inside: 11.3% over the latest 252 days; backtest band 3.8% to 15.1%, extremes 2.6% to 18.5%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.55% a day · 8.7% a year |
> | Rolling 60-day volatility, latest | 8.5% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.92% · 0.90% · 0.86% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.71% · 1.27% · 1.33% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.39% · 1.13% · 1.16% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.92% · 1.45% · 1.65% |
> | Max drawdown | 11.3% (peak 2026-08-14, low 2026-11-24, not recovered) |
> | Current drawdown | 10.9% (90 days below the peak at 2026-08-14) |
> | Beta vs SPY · alpha a year (t) | 0.26 · -2.4% (-0.3) · R² 0.22 |
> | Rolling 126-day beta, latest | 0.16 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.57% a day · 9.1% a year |
> | Rolling 60-day volatility, latest | 6.3% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.87% · 0.91% · 0.87% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.68% · 1.30% · 1.49% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.37% · 1.15% · 1.26% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.25% · 1.49% · 1.97% |
> | Max drawdown | 18.5% (peak 2015-01-26, low 2016-01-20, recovered 2018-01-22 after 505 trading days) |
> | Current drawdown | 0.1% (28 days below the peak at 2025-10-20) |
> | Beta vs SPY · alpha a year (t) | 0.09 · +6.1% (2.9) · R² 0.04 |
> | Rolling 126-day beta, latest | 0.38 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Owner's rule E-956e9d7d v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.00 over the latest 126 days; backtest band 0.00 to 0.23, extremes -0.03 to 0.72
> - CVaR 95% (1 day): inside: 0.0% over the latest 252 days; backtest band 0.0% to 3.9%, extremes 0.0% to 4.0%
> - Max drawdown: inside: 0.3% over the latest 252 days; backtest band 0.0% to 22.6%, extremes 0.0% to 22.6%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.02% a day · 0.4% a year |
> | Rolling 60-day volatility, latest | 0.7% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.00% · 0.03% · 0.02% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.01% · 0.04% · 0.05% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.01% · 0.04% · 0.04% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 0.12% · 0.05% · 0.08% |
> | Max drawdown | 0.3% (peak 2026-12-21, low 2026-12-23, not recovered) |
> | Current drawdown | 0.3% (1 days below the peak at 2026-12-21) |
> | Beta vs SPY · alpha a year (t) | 0.00 · +3.3% (8.9) · R² 0.00 |
> | Rolling 126-day beta, latest | 0.00 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.35% a day · 5.5% a year |
> | Rolling 60-day volatility, latest | 0.2% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.02% · 0.56% · 0.52% |
> | VaR 99% (historical · parametric · Monte Carlo) | 0.19% · 0.80% · 0.91% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 0.39% · 0.71% · 0.77% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.69% · 0.91% · 1.22% |
> | Max drawdown | 22.6% (peak 2020-02-21, low 2020-03-23, recovered 2023-10-10 after 894 trading days) |
> | Current drawdown | 0.0% |
> | Beta vs SPY · alpha a year (t) | 0.09 · +0.4% (0.4) · R² 0.12 |
> | Rolling 126-day beta, latest | 0.00 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Short-term reversal when the VIX is high v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.43 over the latest 126 days; backtest band 0.00 to 0.66, extremes -0.01 to 0.73
> - CVaR 95% (1 day): inside: 1.2% over the latest 252 days; backtest band 0.1% to 4.6%, extremes 0.0% to 5.0%
> - Max drawdown: inside: 5.3% over the latest 252 days; backtest band 0.6% to 26.9%, extremes 0.0% to 28.7%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.54% a day · 8.6% a year |
> | Rolling 60-day volatility, latest | 13.5% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.45% · 0.82% · 0.77% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.37% · 1.18% · 1.36% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.18% · 1.04% · 1.16% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 1.96% · 1.36% · 1.86% |
> | Max drawdown | 5.3% (peak 2026-11-11, low 2026-11-20, recovered 2026-12-01 after 6 trading days) |
> | Current drawdown | 0.3% (1 days below the peak at 2026-12-21) |
> | Beta vs SPY · alpha a year (t) | 0.39 · +13.1% (2.2) · R² 0.49 |
> | Rolling 126-day beta, latest | 0.43 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.76% a day · 12.1% a year |
> | Rolling 60-day volatility, latest | 5.4% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.77% · 1.23% · 1.15% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.69% · 1.74% · 1.99% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.99% · 1.55% · 1.71% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 4.09% · 2.00% · 2.70% |
> | Max drawdown | 28.7% (peak 2008-09-08, low 2009-03-09, recovered 2012-12-31 after 961 trading days) |
> | Current drawdown | 0.0% |
> | Beta vs SPY · alpha a year (t) | 0.47 · -0.9% (-0.5) · R² 0.60 |
> | Rolling 126-day beta, latest | 0.19 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Equity timing on the VIX term structure v1

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.84 over the latest 126 days; backtest band 0.18 to 0.88, extremes 0.07 to 0.89
> - CVaR 95% (1 day): inside: 1.9% over the latest 252 days; backtest band 1.2% to 3.0%, extremes 0.8% to 3.2%
> - Max drawdown: inside: 9.7% over the latest 252 days; backtest band 4.4% to 21.8%, extremes 2.2% to 29.8%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.81% a day · 12.9% a year |
> | Rolling 60-day volatility, latest | 18.8% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.25% · 1.30% · 1.26% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.26% · 1.85% · 2.06% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.84% · 1.64% · 1.78% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.06% · 2.12% · 2.67% |
> | Max drawdown | 9.7% (peak 2026-10-06, low 2026-12-15, not recovered) |
> | Current drawdown | 5.0% (54 days below the peak at 2026-10-06) |
> | Beta vs SPY · alpha a year (t) | 0.83 · +0.4% (3.1) · R² 1.00 |
> | Rolling 126-day beta, latest | 0.84 |
>
> | backtest 2007-07-03 to 2025-11-28 | |
> |---|---|
> | Period | 2007-07-03 to 2025-11-28 (4633 days) |
> | Volatility (log returns) | 0.85% a day · 13.5% a year |
> | Rolling 60-day volatility, latest | 10.3% |
> | VaR 95% (historical · parametric · Monte Carlo) | 1.42% · 1.36% · 1.28% |
> | VaR 99% (historical · parametric · Monte Carlo) | 2.52% · 1.92% · 2.16% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 2.11% · 1.70% · 1.84% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 3.23% · 2.21% · 2.84% |
> | Max drawdown | 34.9% (peak 2007-07-19, low 2009-03-09, recovered 2010-03-23 after 262 trading days) |
> | Current drawdown | 0.4% (21 days below the peak at 2025-10-29) |
> | Beta vs SPY · alpha a year (t) | 0.54 · +2.6% (1.4) · R² 0.65 |
> | Rolling 126-day beta, latest | 0.82 |
>
> Measurement only: this card never changes a limit and never trades. Source: `state/risk/scorecard.json`.

### Volatility-managed stock market exposure v3 (patched: below_200d, high_vol)

> [!success] Risk: inside range
> - Beta vs SPY: inside: 0.53 over the latest 126 days; backtest band 0.00 to 0.81, extremes -0.03 to 0.83
> - CVaR 95% (1 day): inside: 1.6% over the latest 252 days; backtest band 0.5% to 1.8%, extremes 0.0% to 2.2%
> - Max drawdown: inside: 9.1% over the latest 252 days; backtest band 1.7% to 10.1%, extremes 0.0% to 12.3%
>
> | replay since Dec 2025 (learning only) | |
> |---|---|
> | Period | 2025-12-01 to 2026-12-23 (267 days) |
> | Volatility (log returns) | 0.60% a day · 9.6% a year |
> | Rolling 60-day volatility, latest | 15.4% |
> | VaR 95% (historical · parametric · Monte Carlo) | 0.93% · 0.98% · 0.94% |
> | VaR 99% (historical · parametric · Monte Carlo) | 1.78% · 1.39% · 1.58% |
> | CVaR 95% (historical · parametric · Monte Carlo) | 1.59% · 1.23% · 1.34% |
> | CVaR 99% (historical · parametric · Monte Carlo) | 2.82% · 1.59% · 2.08% |
> | Max drawdown | 9.1% (peak 2026-10-06, low 2026-11-20, not recovered) |
> | Current drawdown | 4.8% (54 days below the peak at 2026-10-06) |
> | Beta vs SPY · alpha a year (t) | 0.48 · -2.1% (-0.4) · R² 0.60 |
> | Rolling 126-day beta, latest | 0.53 |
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
