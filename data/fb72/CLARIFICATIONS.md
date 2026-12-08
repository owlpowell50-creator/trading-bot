# FB72 clarifications (append-only)

Statements that were wrong somewhere they cannot be edited (a commit message, a sent report). Each line is added, never changed. The same items are in `state/fb72/registry.jsonl` as `clarification` or `correction` records.

- 2026-12-08 · commit `6d872bd` says "X4 (execution) fired for every agent, random ones included". Correct: X4 fired for 30 of 33 population entries: all 21 random entries and 9 of 12 economic entries. It did not fire for E05, E08 and E11. Source: `data/fb72/eco/results.json`.
