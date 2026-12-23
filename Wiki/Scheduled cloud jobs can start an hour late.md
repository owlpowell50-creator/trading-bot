---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: ".github/workflows/daytrade.yml, daily.yml; GitHub Actions runs 47115961095 and 47138482917 (3 Dec 2026); Actions run list for 14-18 Dec 2026; runs 51211302897 and 51266707847 (23 Dec 2026)"
updated: 2026-12-23
tags:
  - evergreen
---

# Scheduled cloud jobs can start an hour late

## Idea

GitHub Actions runs scheduled jobs on a best-effort basis. On 1 Dec 2026 the day trader's morning job started 66 minutes late, its time gate saw the wrong hour, and the day was skipped. The fix starts the job at 08:50 New York with two cron entries (12:50 and 13:50 UTC, so it works in both winter and summer time), accepts gate hours 8 or 9, and uses a concurrency group so two runs never overlap. The daily run also has a backup cron because GitHub skipped a scheduled run on 14 Nov.

An hour of slack was not enough on 2 Dec 2026, the first day of the 08:50 start:
- **Morning job:** the two morning runs began at 15:01 and 15:58 UTC (10:01 and 10:58 New York), against crons at 12:50 and 13:50 UTC. That is between 71 minutes and about 2 hours 10 minutes late (GitHub does not say which cron started which run). The hour gate (8 or 9) stopped both, so the day trader missed a second day in a row.
- **Close job:** the two close runs began at 20:24 and 21:22 UTC, against crons at 18:20 and 19:20, so 1 to 2 hours late. The first still reached the 15:55 New York flatten with 31 minutes to spare.

Delays of 1-2 hours are now normal around the US open. Source: GitHub Actions runs 46909475562, 46921145004 and 46962908984.

**Changed on 3 Dec 2026** (`.github/workflows/daytrade.yml`, `bot/daytrade_live.py`). The repo is public, so waiting in Actions costs nothing.
- **Morning:** five start times between 07:05 and 08:50 New York (11:20, 12:05, 12:50, 13:05 and 13:50 UTC cover winter and summer time).
  - Any start from 07:00 to 10:59 New York proceeds.
  - The first run to arrive writes `last_morning` in `state/daytrade_live.json`, and any later trigger that day exits after reading only the clock.
  - A late start still trades the rest of the window to 10:45. It cannot double-trade (today's orders are matched by their IDs at the broker) or chase a breakout that has already passed.
- **Close:** three start times from 12:20 New York.
  - It opens no new trades before 14:20, its old start time, so the live entry window is exactly what it was.
  - After a checked flatten it writes `last_close`, so a later trigger exits.
  - A close run that crashes before the flatten leaves no mark, so the next trigger still flattens.
- **Tests:** a second morning trigger exits, a close run after a checked flatten exits, and there are no entries before 14:20 in the close job.

**First day, 3 Dec 2026:** the morning run started at 13:27 UTC (08:27 New York, the 11:20 UTC cron about 2 hours late) and traded the session: one ORB pair trade (QQQ long) and one skill-pack trade (V long). Later triggers queued behind it. One of them started at 10:45 New York and did **not** see the day marker, because a queued run checks out the commit from when it was queued, not the newest one, so it read the state from before the morning session saved it. It did no harm (10:45 had passed, so it opened nothing, and its state commit turned out empty when rebased), but the marker only works if the run reads fresh state. Both day-trader jobs now check out `main` itself (`ref: main`).

**The daily run on 10 Dec 2026** (`.github/workflows/daily.yml`, crons at 19:20 and 19:40 UTC, trading window 13:00-15:50 New York):
- The two runs began at 20:42 and 20:54 UTC (15:42 and 15:54 New York), so 62 to 94 minutes late.
- The first run reached its self-tests and stopped there (see [[A check on live data must not block the trading run]]).
- The backup run arrived 4 minutes after the window closed. It printed "outside the 13:00-15:50 window: skipping this slot" and ended **green**.
- The result was a missed day that looks like a success in the Actions list (run 48645240922). A late backup run can hide a failure instead of covering for it.

**A whole weekday can be lost, 15 Dec 2026.** Up to 21:50 UTC, GitHub had started none of the weekday crons that fall on 15 Dec, for any workflow. That includes the day trader's eight triggers (11:20-19:20 UTC), the daily run's two (19:20 and 19:40), the pre-market briefing, the opportunity scan, the news agent, the trading desk and the version gate. The research loop ran only because it was started by hand. The crons that do run arrived from the *previous* evening, and the delays grew over the week:
- FB46 health (cron 22:13 UTC): about 1 hour late on 9-12 Dec, about 12 hours late for 13 Dec (it ran 14 Dec at 09:58), and about 18 hours late for 14 Dec (it ran 15 Dec at 16:00).
- Vol surface (21:30), risk scorecard (21:50), market regime (22:30) and go-live check (22:40) for 14 Dec all ran between 15:32 and 16:13 UTC on 15 Dec, 17-18 hours late.

Extra cron lines do not help when the scheduler itself is that far behind: all of them were for the same day. The cause is not confirmed. The workflow files parse and all 58 workflows are `active`, so the repository did not switch them off. Source: `gh api repos/.../actions/runs` and `.../workflows/<file>/runs`, read 15 Dec 2026 21:45-22:00 UTC.

**Late runs land outside their windows, 16 Dec 2026.** The weekday crons for 15 Dec did run eventually, but between 05:01 and 10:12 UTC on 16 Dec, 11 to 18 hours late:
- The day trader's morning jobs ran at 00:01-01:48 New York, its close jobs at 03:04-03:57, and the daily run at 03:56 and 03:59. Each one found itself outside its trading window and ended **green** without trading.
- The crons for 16 Dec were about 9 hours late. The four morning triggers that had arrived by 21:40 UTC started between 20:17 and 21:38 UTC, after the US close. Each exited with "not this trigger's hour".

So 15 and 16 Dec were both missed days, and the Actions list shows only green day-trader runs for them.

**A late check reads the wrong day.** The 15 Dec Heartbeat (cron 23:20 UTC) ran at 10:12 UTC on 16 Dec. It took *16 Dec* in New York as its date, and at 05:12 New York nothing for that day could have run yet. It reported the desk note as missing, even though the 15 Dec note had been committed at 22:08 UTC, while it never checked 15 Dec at all (Issue #98). A watchdog must check the day it was scheduled for, not the day it happens to start.

Source: `gh api repos/.../actions/runs` and job steps for runs 49723006685, 49758408248, 49895070940 and 49772288271, read 16 Dec 2026 21:40-22:00 UTC.

**A third day, 17 Dec 2026.** The delay shrank to about 5-6 hours, still far past every window:
- The five day-trader morning runs started at 17:13-18:40 UTC (12:13-13:40 New York), after the 10:45 cut-off. Each printed "not this trigger's hour" and ended green.
- The only close run by 21:45 UTC started at 21:15 UTC (16:16 New York), after the 15:55 flatten time.
- The daily run's crons for 16 Dec ran at 00:57 and 01:02 UTC on 17 Dec; none for 17 Dec had started by 21:45 UTC.
- The 16 Dec Heartbeat ran at 03:15 UTC (22:15 New York, still 16 Dec), so this time it checked the right day and correctly flagged the missing runs (Issue #102).

Three missed days in a row, every one green in the Actions list. Source: `gh api repos/.../actions/runs` and logs of runs 50110907054 and 50159484005, read 17 Dec 2026 21:45 UTC.

**A fourth day, 18 Dec 2026.** The delay stayed at about 5 hours:
- The day trader's five morning runs started at 16:46-18:26 UTC (11:47-13:26 New York), after the 10:45 cut-off; each printed "not this trigger's hour (daylight-saving twin)" and ended green. The only close run by 21:44 UTC started at 21:09 UTC (16:10 New York).
- The daily run's crons for 17 Dec ran at 22:52 and 23:03 UTC on 17 Dec (17:52 and 18:03 New York) and skipped "outside the 13:00-15:50 window"; none for 18 Dec had started by 21:44 UTC.
- The 17 Dec Heartbeat ran at 02:20 UTC (21:20 New York, still 17 Dec) and flagged both missing reports (Issue #106).

Four missed weekdays in a row (15-18 Dec), all green in the Actions list. Source: `gh api repos/.../actions/runs` and logs of runs 50341828710, 50388977645, 50177323117 and 50208585177, read 18 Dec 2026 21:44 UTC.

**A fifth day, Mon 21 Dec 2026: the delay grew to about 8 hours.**
- **Morning runs:** GitHub ran no day-trader morning trigger before 20:15 UTC (15:15 New York). The four that came, at 20:15, 20:59, 21:18 and 21:37 UTC, each printed "not this trigger's hour (daylight-saving twin), exiting" and ended green.
- **Daily run:** none for 21 Dec had started by 21:45 UTC.
- **Weekend:** the quiet weekend did not clear the backlog. Few jobs are scheduled then (Trade lessons, FB46 health, Quant Firm stock research), yet the delay was longer on Monday than on Friday.

That makes five missed weekdays in a row (15-18 and 21 Dec). Source: `gh api repos/.../actions/runs` and logs of runs 50889392030, 50897768769, 50901492938 and 50905055098, read 21 Dec 2026 21:45 UTC.

**Changed on 21 Dec 2026** (`tools/daily_start.py`; the owner's working day for the bots, in Chicago time). Six workflows have a start every hour. The first to arrive within 5 hours 40 minutes of its time waits for it; the others stop.
- **7:30 AM research** (`day_research.yml`): starts the news, pre-market and opportunity jobs. Not after 9:15 AM.
- **9:30 AM trading** (`daily.yml`): a late start may still trade until 2 PM, never in the last hour.
- **9:30 AM theme baskets** (`firm-themes.yml`, before 15:45 New York): the same hours as trading. They only place orders on the last trading day of a month; on other days the run records their value.
- **8:20 and 1:15 PM day trader** (`daytrade.yml`): its two sessions, with the entry windows they always had (to 9:45 AM, and from 1:20 PM). The morning may start until 9:30 AM, the afternoon until the close, because an open trade must still be closed.
- **3:30 PM review and report** (`day_report.yml`): late is better than never, until 10:50 PM.
- **7:30 AM to 5 PM checks** (`watch.yml`, `tools/watch.py`): every 15 minutes, in jobs of up to 5 hours 25 minutes. The next start waits its turn and takes over, so with any steady delay up to 14 hours the whole day is covered; a day on which GitHub starts nothing has no checks. The time each bot last worked is in `state/last_worked.json`.
- **A missed day is red** (`tools/daily_start.py` `missed`): when a start comes more than an hour after the latest time and the trading check never happened, that run fails with *Missed trading day*. It is said once per session and day; holidays, half days for the day trader and the owner's off switch are not misses.
- **Only one trades:** one trading job at a time, on the newest `main` (a queued run otherwise reads the commit from when it was queued), and none once an order has gone to the account that day, even if the first run's record was lost.
- **An early start is held, not wasted** (`hold.yml`, `tools/daily_start.py` `hold`): on 22 Dec GitHub sent each job one start around 1 AM in Chicago, 8 to 9 hours early, and all of them gave up; the next ones came after 8:39 AM, so research was missed by two minutes and the day trader's morning breakouts had passed. GitHub drops most hourly starts, it does not only delay them. Now two hold jobs in a row keep a start alive for up to 16 hours and 40 minutes, also from the evening before; the holding jobs only sleep and have no broker keys. A missed day is still reported first.
- **Holidays and half days** come from the exchange calendar in `state/reality/calendar.json`.
- **Not solved:** if GitHub starts nothing at all in time, as on 15 Dec, the day is still missed. A start from outside GitHub's scheduler (the *Run workflow* button) begins within seconds.

**The hold jobs worked on their first full day, 23 Dec 2026.** GitHub started the day trader at 00:44 UTC (18:44 New York the evening before, about 14 hours early). The two hold jobs kept that start alive until 09:00 UTC, the wait job took over, and the morning session began at 14:20 UTC (09:20 New York) and ran to 10:45 (run 51211302897). It was the first morning session to start before the open since the scheduler delays began on 15 Dec. The long-term bot also checked in on time (14:01 UTC start), with no rebalance due. Two side effects:
- **Spare starts show as cancelled.** Later starts queued behind the session in the `daytrade` concurrency group, and GitHub cancelled them ("cancelled" in the Actions list, runs 51266707847 and 51354338119). Nothing was missed: the morning and close sessions each ran once.
- **The record shows whether the session ran, not whether it traded.** It ran but made no trade: QQQ broke up at 10:00 and SPY did not confirm before 10:45. The pair rule needs both, so the day trader stayed flat.

Source: `gh api repos/.../actions/runs/<id>/jobs` and the morning job's log, read 23 Dec 2026 21:45 UTC.

## Why it matters

Anything time-critical needs slack, a backup trigger, and something that notices when a day was missed. A missed day should raise an alert, not just leave a gap in the record.

## Related

- [[A save step must fail loudly]]
- [[A check on live data must not block the trading run]]
- [[A close is refused while bracket legs still hold the shares]]
- [[12 - Live Day Trading]]
