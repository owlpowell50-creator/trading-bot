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

## Why it matters

Anything time-critical needs slack, a backup trigger, and something that notices when a day was missed. A missed day should raise an alert, not just leave a gap in the record.

## Related

- [[A save step must fail loudly]]
- [[12 - Live Day Trading]]
