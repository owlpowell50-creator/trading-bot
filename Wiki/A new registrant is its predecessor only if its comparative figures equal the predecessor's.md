---
categories:
  - "[[Evergreen]]"
created: 2026-12-08
source: "Financial Brain 69.2 (tools/fb692/chains.py overlap, state/fb692/identity.json and independent.json; registry amendment 1, 8 Dec 2026)"
tags:
  - evergreen
---

# A new registrant is its predecessor only if its comparative figures equal the predecessor's

## Idea

When a company reorganises under a new holding company, redomiciles or merges into a new parent, the SEC gives the new registrant a new CIK. A dataset keyed by CIK then has no history for it, and any rule that waits for the filer's own reports keeps it out for years. BlackRock's new parent (CIK 2012383, October 2024) sat out of FB69.1's repaired FB40 for 97 months; Bunge Global for 88, Apollo for 63.

The test that settles it is the new registrant's own first annual report. If its comparative figures for the years before the change equal what the old registrant first filed for those years, it is the same reporting entity under a new name. FB69.2 merges a predecessor only on that evidence. A name match is not enough: of 25 name-matched earlier registrants whose figures were compared and differed, none was merged (People Inc. and Match Group share a former name and are different entities).

## Why it matters

The equality has to tolerate tagging. BlackRock's predecessor tagged 2022 revenue with a different concept ($17.9 billion against $11.1 billion), while seven other year-label pairs matched to the dollar. The first rule (any label more than 5% apart means a different entity) rejected it. A separate-code re-check disagreed, and amendment 1 changed the rule: three or more labels that match exactly mean the same entity, with the odd pair recorded as a reporting difference. A real change of entity moves every statement, not one line.

The link uses the successor's later report as identity evidence only. No value from it enters a factor before it was filed. The truncation test shows the merged data is still point in time.

## Related

- [[First-filed early years of a SPAC successor belong to the shell]]
- [[Asking whether a company ever reported revenue looks into the future]]
- [[00 - Financial Brain 69.2 Identity Continuity and Coverage]]
