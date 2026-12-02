---
type: bot-brain
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-02
tags:
  - type/bot-note
  - trading-bot
  - brain
---
# 16 - Bot Brain

> [!abstract] What the bot is thinking — 2026-12-02 (prices through 2026-12-02)
> The bot reviews itself after every daily run: it previews the next rebalance, measures how close each decision is to flipping, checks volatility, stress and the day trader, and flags anything unusual. It never trades from here.

## Thoughts

- if the month ended today I would hold real estate 36%, cash 33%, commodities 31%
- that would mean cash 1% → 33%; commodities 24% → 31% at the next rebalance (1 Jan)
- US stocks would get in after a 0.1% rise (others unchanged)
- foreign stocks would get in after a 0.5% rise (others unchanged)
- 7-10y Treasuries would get in after a 3.2% rise (others unchanged)
- portfolio volatility 6.0% against a cap of 22.3%
- S&P 500 is +1.0% vs its 200-day average and -5.1% from its 1-year high
- live account -2.8% from its high
- worst stress scenario for today's holdings: credit crisis -16.6%
- since 2026-11-12 the live account is -2.8% with US stocks -2.4%; in the 40-year backtest, 12-day stretches with a similar market move left the bot between -2.6% and +1.6% (middle -0.4%) - today's result is worse than most
- tracking: live -2.8% vs -2.8% for the rules' own mix over the same days (gap -0.0%)
- tail risk of today's holdings (history since 1987): a 1-in-20 bad day loses -1.0%, a 1-in-20 bad month -3.6%; the average of the worst 1% of months is -14.9%
- after the next rebalance the 1-in-20 bad month would be -4.1% (worst 1% of months -16.3%)
- where the risk comes from: real estate 51%, commodities 49% of the portfolio's swings (last year of data)
- unrealised P&L -601 USD: commodities -596, real estate -4, cash -2
- day trader last 8 sessions: 16 closed trades, 7 winners, avg R -0.29
- skill pack looked at 90 breakouts; most common decision: time machine (81)
- day trader under the current rules: 2 trades, average -1.03R vs +0.15R expected - far too few trades to judge yet

## Alerts

- 🟠 US stocks is within 0.1% of entering the portfolio
- 🟠 foreign stocks is within 0.5% of entering the portfolio

## If the month ended today

| Asset | Score (avg 3/6/12-month return) | Held now | Would hold | Move that flips it |
|---|---|---|---|---|
| commodities | +13.9% (beats T-bills) | 24% | 31% | 10.5% fall → drop out |
| real estate | +5.7% (beats T-bills) | 36% | 36% | 3.6% fall → drop out |
| US stocks | +1.8% | 0% | 0% | 0.1% rise → get in |
| foreign stocks | +1.4% | 0% | 0% | 0.5% rise → get in |
| 7-10y Treasuries | -1.2% | 0% | 0% | 3.2% rise → get in |
| 20y+ Treasuries | -2.4% | 0% | 0% | 4.4% rise → get in |
| gold | -12.0% | 0% | 0% | 15.8% rise → get in |
| cash (T-bills) | +1.9% | 1% | 33% | — |

*Flip moves assume the other assets stand still; the score is the average of the 3-, 6- and 12-month returns, and the bot holds up to three assets that beat T-bills.*

## Volatility

| Asset | 1 month | 3 months | 1 year |
|---|---|---|---|
| US stocks | 31% | 20% | 15% |
| foreign stocks | 25% | 17% | 17% |
| 7-10y Treasuries | 8% | 7% | 5% |
| 20y+ Treasuries | 13% | 12% | 10% |
| real estate | 19% | 16% | 14% |
| gold | 32% | 25% | 30% |
| commodities | 20% | 19% | 21% |

Portfolio volatility now **6.0%**, planned **6.7%**, cap 22.3%.

## Stress test on today's holdings

| Scenario | One-month loss |
|---|---|
| Credit crisis | -16.6% |
| Equity crash | -12.4% |
| Everything falls | -9.5% |
| Rate shock | -2.9% |
| Inflation shock | -1.9% |

*Scenarios from [[26 - Stress Scenario Library]].*

## Day trader

- Sessions reviewed: 2026-11-20, 2026-11-23, 2026-11-24, 2026-11-25, 2026-11-30
- Closed trades 16, winners 7, P&L $-2,805.61, average R -0.29
- Skill pack decisions: time machine (81), news (9)

---

[[00 - Bot Dashboard]] · [[12 - Live Day Trading]] · [[15 - Crisis Simulation]] · [[39 - The Monthly Rebalance, Step by Step]] · [[18 - Daily Risk Dashboard and Checks]]
