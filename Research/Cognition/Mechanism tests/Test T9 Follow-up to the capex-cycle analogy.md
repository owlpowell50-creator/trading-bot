---
categories:
  - "[[Research]]"
type: mechanism test
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
id: "T9"
spec_hash: "57f97cbc7fee339c"
tags:
  - type/research
  - domain/quantitative
---

# Test T9 Follow-up to the capex-cycle analogy

> [!info] Registered before it ran: the specification below (hash `57f97cbc7fee339c`) was committed to git first and recorded in the registry at 2026-12-07T18:20:26+00:00 UTC. Fundamentals only, S&P 500 members today (survivorship), first-filed 10-K values.

## Specification

- **name:** Follow-up to the capex-cycle analogy: when the cloud spenders' capex growth slows sharply, does semiconductor revenue fall in that year or the next?
- **premise:** a capex boom ends in a supplier downturn: when the buyers' spending growth slows sharply, the suppliers' revenue falls
- **sample:** the T4 series (calendar years 2013-2025): spender capex growth and constant-set S&P 500 semiconductor revenue growth
- **measure:** slowdown years = capex growth at least 15 percentage points below the year before; for each, whether supplier revenue growth is below 0 in that year or the next
- **support:** at least 3 slowdown years AND supplier revenue fell after at least two thirds of them
- **falsify:** supplier revenue fell after one third of the slowdown years or fewer
- **insufficient:** fewer than 3 slowdown years: an anecdote, not a pattern
- **disclosure:** written after the analogy investigation had shown the 2021-2023 case (spender capex -5% and supplier revenue -10% in 2023); the test adds every other slowdown year in the series

## Results (every run on record)

| When (UTC) | Verdict | Result |
|---|---|---|
| 2026-12-07T18:20:26+00:00 | SUPPORTED | {"n": 5, "slowdown_years": 5, "supplier_fell_after": 4, "base_rate_any_two_year_window": 0.583, "share": 0.8} |
| 2026-12-07T18:26:11+00:00 | SUPPORTED | {"n": 4, "slowdown_years": 4, "supplier_fell_after": 3, "base_rate_any_two_year_window": 0.583, "share": 0.75} |

> [!warning] Correction (2026-12-07T18:26:11+00:00): the panel lists Alphabet under GOOG, so the first T4 and T9 runs silently skipped GOOGL (one of the five registered spenders); including it also showed that spender capex growth must be computed over companies reporting in both years (Alphabet's own filings start in 2013) Verdict SUPPORTED → SUPPORTED; the earlier result stays on record above.

## Hypotheses that depend on it

- [[H71-0006 When the cloud spenders' capex growth slows sharply, chip makers' revenue falls within a year]] (CHALLENGED)

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[A small sample cannot tell skill from luck]]
- [[Every trading idea is logged before it is tested]]
