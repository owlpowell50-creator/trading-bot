---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "evolution/engine.py, tests/test_evolution.py"
tags:
  - evergreen
---

# A checkpoint must be saved after the step it records

## Idea

The survival ecosystem saved its checkpoint at each census before moving its day counter forward. A run that resumed from that checkpoint repeated the census day: one more day of returns and costs, a second round of eliminations and a second round of births. It came to light on 2 Dec 2026, when the container restarted during the seed-11 and 100,000-bot runs and the resumed 2013 census reported 307 deaths instead of 247. The existing resume test missed it because it only resumed from the save at the very end of a run, which happened after the counter moved.

## Why it matters

A resume bug quietly changes results without crashing, and it only shows up when a long job is interrupted. The fix is to advance the counter, then save. The test that proves it simulates a crash right after the first census and checks that the resumed run ends identical to an unbroken one. It fails on the old code. The 16,391-bot seed-7 run was never resumed, so its results are unaffected.

## Related

- [[A save step must fail loudly]]
- [[A rule picked from many tests will do worse live]]
