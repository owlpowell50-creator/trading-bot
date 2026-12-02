---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "tools/save.sh, Research Desk/Desk Note 2026-12-01.md"
tags:
  - evergreen
---

# A save step must fail loudly

## Idea

On 1 Dec 2026 the day trader's close job saved nothing. Its `git add` listed state/halt.json, a file that only exists after a halt. When one listed path is missing, git stages nothing, and `2>/dev/null || true` hid the error, so the step still showed green. The research desk found it the same evening. The fix, tools/save.sh, adds only the paths that exist, retries the push five times, and ends the run with an error if it still cannot save.

## Why it matters

A silent failure is worse than a crash because nobody looks for it. Every automated step should either succeed or turn red.

## Related

- [[Scheduled cloud jobs can start an hour late]]
- [[Research runs as four independent angles, one of them a skeptic]]
- [[Before the open, a price change must use the last full session]]
