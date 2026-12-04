---
type: bot-brain
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
generated: trading-bot
updated: 2026-12-04
tags:
  - type/bot-note
  - trading-bot
  - brain
---
# 16 - Bot Brain

> [!abstract] What the bot is thinking — 2026-12-04 (prices through 2026-12-04)
> The bot reviews itself after every daily run: it previews the next rebalance, measures how close each decision is to flipping, checks volatility, stress and the day trader, and flags anything unusual. It never trades from here.

## Thoughts

- if the month ended today I would hold real estate 36%, cash 33%, commodities 31%
- that would mean cash 1% → 33%; commodities 18% → 31% at the next rebalance (1 Jan)
- foreign stocks would get in after a 0.6% rise (others unchanged)
- US stocks would get in after a 1.4% rise (others unchanged)
- 7-10y Treasuries would get in after a 2.5% rise (others unchanged)
- portfolio volatility 5.9% against a cap of 22.3%
- S&P 500 is -0.3% vs its 200-day average and -6.3% from its 1-year high
- live account -8.0% from its high
- worst stress scenario for today's holdings: credit crisis -16.1%
- since 2026-11-12 the live account is -8.0% with US stocks -3.6%; in the 40-year backtest, 15-day stretches with a similar market move left the bot between -3.6% and +1.9% (middle -0.8%) - today's result is worse than most
- tracking: live -8.0% vs -3.2% for the rules' own mix over the same days (gap -4.9%)
- tail risk of today's holdings (history since 1987): a 1-in-20 bad day loses -1.0%, a 1-in-20 bad month -3.8%; the average of the worst 1% of months is -14.7%
- after the next rebalance the 1-in-20 bad month would be -4.0% (worst 1% of months -16.4%)
- where the risk comes from: real estate 72%, commodities 28% of the portfolio's swings (last year of data)
- unrealised P&L -5,837 USD: commodities -6,500, cash +15, real estate +648
- day trader last 9 sessions: 18 closed trades, 9 winners, avg R -0.10
- skill pack looked at 102 breakouts; most common decision: time machine (90)
- day trader under the current rules: 3 trades, average -0.45R vs +0.027R expected (deflated for 57 variants tested) - far too few trades to judge yet

## Alerts

- 🟠 foreign stocks is within 0.6% of entering the portfolio
- 🟠 US stocks is within 1.4% of entering the portfolio
- 🟠 live long-term account is -8.0% below its high — the backtest's worst was −17.6% at month-end and −14% to −29% depending on the rebalance day (see 18 - Long-Term Research)
- 🟠 live result -8.0% is in the worst 5% of similar stretches in the backtest - check execution
- 🟠 live account is -4.9% away from what the rules' mix returned since 2026-11-12 - look for a missed trade, odd fills or idle cash

## If the month ended today

| Asset | Score (avg 3/6/12-month return) | Held now | Would hold | Move that flips it |
|---|---|---|---|---|
| commodities | +11.6% (beats T-bills) | 18% | 31% | 8.6% fall → drop out |
| real estate | +6.9% (beats T-bills) | 38% | 36% | 4.7% fall → drop out |
| foreign stocks | +1.3% | 0% | 0% | 0.6% rise → get in |
| US stocks | +0.6% | 0% | 0% | 1.4% rise → get in |
| 7-10y Treasuries | -0.6% | 0% | 0% | 2.5% rise → get in |
| 20y+ Treasuries | -1.2% | 0% | 0% | 3.2% rise → get in |
| gold | -10.0% | 0% | 0% | 13.3% rise → get in |
| cash (T-bills) | +1.9% | 1% | 33% | — |

*Flip moves assume the other assets stand still; the score is the average of the 3-, 6- and 12-month returns, and the bot holds up to three assets that beat T-bills.*

## Volatility

| Asset | 1 month | 3 months | 1 year |
|---|---|---|---|
| US stocks | 31% | 20% | 15% |
| foreign stocks | 23% | 17% | 17% |
| 7-10y Treasuries | 8% | 7% | 5% |
| 20y+ Treasuries | 13% | 12% | 10% |
| real estate | 16% | 16% | 14% |
| gold | 30% | 26% | 30% |
| commodities | 16% | 19% | 21% |

Portfolio volatility now **5.9%**, planned **6.6%**, cap 22.3%.

## Stress test on today's holdings

| Scenario | One-month loss |
|---|---|
| Credit crisis | -16.1% |
| Equity crash | -12.4% |
| Everything falls | -9.5% |
| Rate shock | -3.1% |
| Inflation shock | -2.8% |

*Scenarios from [[26 - Stress Scenario Library]].*

## Day trader

- Sessions reviewed: 2026-11-23, 2026-11-24, 2026-11-25, 2026-11-30, 2026-12-03
- Closed trades 18, winners 9, P&L $-1,724.83, average R -0.10
- Skill pack decisions: time machine (90), news (11), bought (1)

---

[[00 - Bot Dashboard]] · [[12 - Live Day Trading]] · [[15 - Crisis Simulation]] · [[39 - The Monthly Rebalance, Step by Step]] · [[18 - Daily Risk Dashboard and Checks]]
