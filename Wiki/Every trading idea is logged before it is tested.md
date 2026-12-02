---
categories:
  - "[[Evergreen]]"
created: 2026-12-02
source: "state/hypotheses.json, bot/ledger.py"
tags:
  - evergreen
---

# Every trading idea is logged before it is tested

## Idea

Every idea the bots or the research desk consider goes into the hypothesis ledger (state/hypotheses.json) with a verdict: alive, testing or dead. Before anything is tested, `ledger.check()` says whether it may be: a dead idea is not tested again, and an idea gets at most 5 rule changes after its first test; after that it is dead whatever the next backtest says. On 2 Dec 2026 the ledger held 19 ideas: 2 alive, 1 testing, 16 dead. Each one has its own note in Hypotheses/.

## Why it matters

Without a memory, a research loop (human or AI) quietly re-tests ideas that already failed and keeps adjusting a rule until it happens to fit the past. The ledger turns "we tried that" into a checkable fact, and the rewrite budget puts a hard stop on curve-fitting.

## Related

- [[A rule picked from many tests will do worse live]]
- [[A rule must survive the try-to-kill-it tests before it trades]]
- [[Research runs as four independent angles, one of them a skeptic]]
- [[PLAYBOOK]]
