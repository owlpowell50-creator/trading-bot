---
type: research
categories:
  - "[[Research]]"
updated: 2026-12-22
tags:
  - trading-bot
  - simulation
---

# Three Bots 2019 to 2024

A training simulation on past prices, 22 Dec 2026 (owner request). Three Opus 5.6 bots started with $150,000 each on 2 January 2019 and traded forward to 31 December 2024 with dates and names hidden. A bot that closed more than 10% below its value at the start of the year would have died. No live or paper account was touched.

> [!warning] Training, not evidence
> A fresh Opus 5.6 dated the disguised prices exactly, and two of the three bots suspected the period. It is one run per bot, on years already used in earlier tests. Nothing here supports adopting a rule.

| Year | Long-term | Themes | Day trader | S&P 500 |
|---|---|---|---|---|
| 2019 | +11.2% | +16.7% | -9.0% | +31.2% |
| 2020 | +8.3% | +7.6% | +15.3% | +18.3% |
| 2021 | +15.5% | +20.5% | -2.3% | +28.7% |
| 2022 | -8.9% | -8.4% | +4.3% | -18.2% |
| 2023 | +7.4% | +2.7% | -8.5% | +26.2% |
| 2024 | +21.4% | +16.4% | -6.3% | +24.9% |
| End value | $247,778 | $248,487 | $137,504 | $386,600 |
| Deaths | 0 | 0 | 0 | 6 under the same rule |

## Lessons the bots wrote

- **Size decides survival.** All three cut positions by formula: room left before the 10% line, divided by how wild the market is.
- **The 10% line is expensive.** After a scare a bot stays small until the year resets, and misses the rebound.
- **Labels are not diversification.** Six themes, or bonds plus gold plus stocks, can turn out to be one bet.
- **Costs decide day trading.** The day trader paid $78,161 in costs and lost $12,496.
- **A first-year backtest overstates.** The day trader's study-year Sharpe was 2 to 3; traded, it was about zero.

## Files

- `state/blindsim/results.json`, `equity.csv`, `reviews_*.json` (71 monthly reviews per bot), `notebook_*.md`
- `tools/blindsim/`: `fetch.py` and `build.py` (prices; exchange data is never committed), `server.py` (the blind market and its rules), `client.py` (what a bot sees), `verify.py` (recomputes the accounts from their trades)

Related: [[23 - One-Year Learning Simulation]]
