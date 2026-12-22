---
categories:
  - "[[Evergreen]]"
created: 2026-12-12
source: "GitHub Actions runs 48428958899, 48673244891 and 48896594295 (Reality checks, 9-11 Dec 2026), 49420305430 to 50423879465 (14-18 Dec, HTTP 401) and 50938093187 (22 Dec); state/reality/accounting_history.jsonl (lines 4-6 and their corrections 7-9); state/reality/forward_checks.jsonl (FIND-FC-01-1); bot/reality/fresh.py accounting_history and correct_accounting_history"
tags:
  - evergreen
---

# A reconciliation says nothing about a day the broker was not read

## Idea

A reconciliation compares the ledger with a broker file saved on disk. If today's read of the broker fails, yesterday's file is still there, and it still reconciles. The result looks like a fresh check of today, and it is a repeat of an old one.

On 9, 10 and 11 Dec 2026 the long-term paper account's key ID was empty in the daily Reality run. The fetch step said so (`long-term: BLOCKED`). The accounting step, a few lines later, compared the long-term ledger with the broker file read on 8 Dec at 23:07 UTC and wrote "long-term: RECONCILED" for each of the three sessions. The fresh-data check FC-01 counted all three as observed. The time of the comparison was recorded; the time of the broker read was not.

The repair is a rule about time, not about errors. A reconciliation counts for a session only if the broker was read **after that session closed** (21:00 UTC in winter, 18:00 UTC on a half day). The daily line now carries each ledger's broker read time. A ledger whose read is older than the close is left out of the line and listed under `not_observed` with the reason. The three false lines were not edited: a corrected line was appended for each session, and the last line of a session is the one judged.

**What happened next (14-22 Dec 2026).** The key was re-entered, and Alpaca refused it (HTTP 401). The code treated a missing key as "not read" but let a refused key raise, so the daily run stopped at its first line on all five scheduled runs of 14-18 Dec. Neither ledger was reconciled, no shadow decision could have been registered, and no check was judged. Since 22 Dec an account that cannot be read for any reason is marked not read, the other account and every other step still run and are saved, and the run then ends red so the failure is seen that day.

The same day showed a second way to book a reconciliation to the wrong day. GitHub often starts the 22:10 UTC job after midnight UTC. The run of 22 Dec at 00:45 UTC was booked to "the latest session whose date the clock has reached", which was 22 Dec, a session that had not opened. A run belongs to the last session that has **closed** when it runs.

## Why it matters

FC-01 needs 9 observed sessions of 10. With the three sessions counted it stood at 5 of 5 on 11 Dec and would have passed on 18 Dec. Counted honestly it has 2 observed and 5 left, so it can no longer pass: the best result is INCOMPLETE. It ended INCOMPLETE on 22 Dec with 2 of 10 sessions observed and no break seen. A check that passes on a day nobody looked is worse than no check, because the PASS would have been used to call the accounting prospectively validated.

The same mistake sat in the status line: "reconciled with fresh broker data" measured the age of the comparison (minutes) instead of the age of the read (three days).

When a job has a fetch step and a use step, the use step must know whether today's fetch worked. Passing the read time along with the data is the simplest way.

## Related

- [[A missing API key must turn a scheduled job red]]
- [[A trade ledger must be checked against the broker's fills]]
- [[A save step must fail loudly]]
- [[00 - PROJECT REALITY Command Center]]
- [[An auction's original term does not say what kind of security it is]]
