---
type: checklist
categories:
  - "[[Bot docs]]"
  - "[[Decisions]]"
updated: 2026-12-03
source: "https://www.youtube.com/watch?v=LxdnVWoaNIc"
tags:
  - trading-bot
  - checklist
---

# 22 - Video Checklist

On 3 Dec 2026 the owner asked for the advice in the video *"Why ur Claude sucks at trading (The Mistakes everyone Makes)"* (Josh_Castell_, [YouTube](https://www.youtube.com/watch?v=LxdnVWoaNIc)) to be applied to these two bots. This note lists each point of that checklist in plain words and where it now lives in the setup, so it can be checked rather than remembered.

> [!info] Paper money only
> Nothing here switches on real money. The go-live decision stays with the owner after a full quarter on paper ([[19 - Scoreboard]], PLAYBOOK section 10).

| What the checklist asks for | Where it lives here | Status |
|---|---|---|
| Every strategy written down as a short card of rules (what it trades, when it gets in, where it gets out, how big, when it stays out) | The 5-rule cards in [[21 - Best Strategies]], one for each live strategy and each pick | ✅ 3 Dec 2026 |
| Test on data the strategy never saw before trusting it | Day trader: last 30% of history sealed, double costs, worst years ([[A rule must survive the try-to-kill-it tests before it trades]]). Survival ecosystems: walk-forward picks, a sealed decade 2017-2026 for long-term and 2023-2026 for day trading, deflated Sharpe for the number of things tried ([[11 - Family Ranking]]) | ✅ |
| Hard limits in code, not in a prompt | `bot/killswitch.py` (2% daily loss, 8% drawdown, 1% risk per order) runs before every day-trading order; `bot/combined.py` stops new day trades 10% below both bots' combined peak; `$500` a trade and `$5,000` a day in `bot/daytrade_live.py` ([[A kill switch belongs in code, not in a prompt]]) | ✅ |
| A loop that watches the market, not one-off scheduled prompts | The day trader is one long-running job that checks the market every 20 seconds from the open to 15:57 New York. The schedule only starts it, at several times, and day markers stop a second start from trading twice ([[Scheduled cloud jobs can start an hour late]]) | ✅ |
| An off switch the owner controls | `python run.py off "why"` / `python run.py on`, or GitHub → Actions → *Off switch* → Run workflow. While it is off neither bot opens or changes a position; open day trades are still closed at 15:55. Only the owner flips it (CLAUDE.md, PLAYBOOK rule 3). An unreadable switch file counts as off | ✅ live from the evening of 3 Dec 2026 (pushed after the day trader's close job, never mid-session); first trading day 4 Dec |
| Start small and keep things separate | Practice money; the two bots in separate paper accounts (the day trader refuses to run on the long-term account's keys); $500 risk a trade; the real-money gate needs a full quarter of paper results | ✅ |
| Blocked or skipped orders reach the owner | Every order the kill switch, the combined limit or the fresh-data rule blocks is written to an alert, and the day-trader workflow opens a GitHub Issue (a phone notification) titled *orders blocked or skipped - please review*. The long-term bot already opens one for BLOCKED, HALTED and OFF days | ✅ live from 3 Dec 2026 evening |
| Never trade on stale data | No day-trading order on a signal bar that closed more than 8 minutes earlier (`STALE_MIN`, both the ORB pair and the skill pack); the long-term bot refuses to rebalance on price data older than its limit (`data_max_age_days`) | ✅ live from 3 Dec 2026 evening |

## What was added on 3 Dec 2026

- `bot/offswitch.py`, `run.py off` / `run.py on`, `.github/workflows/offswitch.yml` (the owner's off switch).
- The fresh-data rule in `bot/daytrade_live.py` and `bot/skill_trader.py`.
- `state/dt_alert.md` → GitHub Issue steps in `.github/workflows/daytrade.yml` for both the morning and the close job.
- Self-tests: the switch's round trip and fail-safe, the morning session placing no order while off, `run.py off`/`on`, the 8-minute rule, the alert file (`tests/test_bot.py`, class `OffSwitchAndFreshData`).
- CLAUDE.md and PLAYBOOK: agents never flip the off switch.

## How to use the off switch from a phone

1. Open the repository in the GitHub app → **Actions** → **Off switch**.
2. **Run workflow** → choose `off` and type a reason → Run.
3. To resume: the same workflow with `on`.

The bots read the switch at their next run. It does not cancel anything by itself: the day trader still closes open trades at 15:55, and the long-term bot simply skips a rebalance that falls due while it is off (you get an alert).

Related: [[21 - Best Strategies]] · [[PLAYBOOK]] · [[12 - Live Day Trading]] · [[19 - Scoreboard]]
