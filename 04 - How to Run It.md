---
type: guide
department: trading
department_color: "#22C55E"
cssclasses:
  - dept-trading
tags:
  - type/guide
  - department/trading
  - trading-bot
---
# 04 - How to Run It

**You don't have to run anything.** The bots run by themselves on GitHub every market day, on paper money. Your Mac can be off.

To see how they're doing, open [[00 - Start Here]].

> [!danger] Don't start the bots on your Mac
> GitHub already runs them. A second copy on your Mac trades the same paper accounts, so every order could go out twice.
> Don't type `python3 run.py daily`, and don't put your Alpaca keys on the Mac.

## Check your Mac once

An older version of this page told you to install a daily schedule on the Mac. If you ever did, this removes it. If you didn't, it does nothing.

Open **Terminal** and paste:

```bash
launchctl unload ~/Library/LaunchAgents/com.tradingbot.daily.plist 2>/dev/null; rm -f ~/Library/LaunchAgents/com.tradingbot.daily.plist; echo "No Mac schedule"
```

## The bots' day (Chicago time)

| When | What happens |
|---|---|
| 7:30 AM | Research: the market briefing and a scan for ideas |
| 7:30 AM to 5 PM | A check every 15 minutes: accounts, prices, news and loss limits |
| 8:20 AM | The day trader's morning session |
| 9:30 AM | The long-term bot and the theme baskets. A late start can still trade until 2 PM |
| 1:15 PM | The day trader's afternoon session. It ends the day holding nothing |
| 3:30 PM | The day's report |

GitHub sometimes starts jobs hours late. Each job runs once a day however many starts arrive, and one that comes too late skips the day. The times are set in `tools/daily_start.py`.

## Your three buttons

They're on GitHub, under the project's **Actions** tab. Pick the name on the left, then **Run workflow**. Only you press these.

| Button | What it does |
|---|---|
| **Off switch** | Stops both bots from opening or changing a trade until you turn them back on |
| **Owner decision** | Approves or rejects an item on [[Approval List]], approves the eight pass marks for real money in one go, or restarts an account that its loss limit paused |
| **Trading bot daily run** | Runs the long-term bot now. It won't trade twice: it checks today's orders with the broker first |

To change a setting, edit the block at the top of [[02 - Risk Limits]].

## Safe to run on your Mac

If you keep a copy of the code on your Mac, these only read or calculate. They never send an order.

| Command | What it does |
|---|---|
| `python3 run.py signal` | Shows what the long-term bot would like to hold |
| `python3 run.py test` | Runs the self-tests. It takes a few minutes |
| `python3 run.py backtest` | Works through 1997 to today again and rewrites [[03 - Backtest Report]] on your Mac |

## Real money

The bots can't use real money, and nothing on this page turns it on. The checks that have to pass first are in [[00 - Go-Live Check]], and the decision is yours.

## Taxes in the US — read before going live

- **Which country taxes you decides `region`, not where you physically are.** On a student visa you can stay a "nonresident alien" for US tax for years, and Italy may still consider you resident. Sort this out first; it changes which ETFs you're allowed to hold sensibly.
- In a taxable US account: gains on holdings under 1 year are taxed as ordinary income, over 1 year at long-term rates, and dividends and interest every year. Losses offset gains and carry forward. Set your rates as `us_short_term_rate` / `us_long_term_rate`. If your income is low, your long-term rate may be 0%.
- In an IRA / Roth IRA: no tax on the bot's trades.

## Taxes in Italy — read before going live

- **IBKR is a foreign broker, so you're in the *regime dichiarativo*.** You report and pay tax yourself in your annual return (Modello Redditi: ETF gains in quadro RM, losses and ETC gains in quadro RT), and you declare the account in **quadro RW** (IVAFE on the value).
- **ETF gains are *redditi di capitale*, taxed at 26%. ETF losses are *redditi diversi*, which can't offset ETF gains.** A strategy that switches often realises gains every year and can't use its losses. That's why the backtest shows CORE at about **7.5%/yr after tax vs 9.8% before**, while buy-and-hold S&P 500 loses less to tax (it never sells).
- Gold here is an **ETC**, whose gains *can* be offset by banked losses. The backtest models this.
- Get a *commercialista* to confirm before you trade real money. The backtest's tax model is simplified.

## If something breaks

| What you see | What to do |
|---|---|
| A page says **Out of date** | That bot hasn't run since the date shown. Open [[00 - Start Here]] for today's numbers, and ask Claude why it stopped |
| **BLOCKED** (data problems) | Nothing. The prices were missing or looked wrong, so the bot refused to trade. It tries again on the next run |
| **HALTED** | The account fell past its loss limit. Read the last journal page, decide, then use **Owner decision** → `resume-long-term` or `resume-day-trader` |
| GitHub emails you that a run failed | Send it to Claude |
