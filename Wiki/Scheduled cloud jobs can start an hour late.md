---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: ".github/workflows/daytrade.yml, daily.yml"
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

## Why it matters

Anything time-critical needs slack, a backup trigger, and something that notices when a day was missed. A missed day should raise an alert, not just leave a gap in the record.

## Related

- [[A save step must fail loudly]]
- [[12 - Live Day Trading]]
