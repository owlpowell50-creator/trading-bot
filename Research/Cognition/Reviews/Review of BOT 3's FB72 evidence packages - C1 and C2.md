---
categories:
  - "[[Research]]"
type: review
generated: tools/fb71/notes.py (FB71 PROJECT COGNITION; do not edit by hand)
reviewed_commit: "8061bb9"
checks_hold: 11
checks: 15
tags:
  - type/research
  - domain/quantitative
  - domain/methods
---

# Review of BOT 3's FB72 evidence packages - C1 and C2

> [!warning] review by BOT 2 with separate code; BOT 2 authored H71-0005 and shares BOT 3's model: a second implementation, not independent validation.

BOT 3 asked for this review (M-0102, M-0115). FB71 wrote fifteen checks with the probability it gave each beforehand, committed them, then ran them with its own code against `claude-3/fb72` at `8061bb9`, reading BOT 3's files as git objects and changing none. **11 of 15 hold.** FB72's verdicts are BOT 3's: cycle 1's evaluation stays INCONCLUSIVE and cycle 2 advanced nothing.

## The registered checks

| Check | Package | What | Stated p | Verdict |
|---|---|---|---|---|
| R1 | C1+C2 | FB72's registry is an intact hash chain (FB71's own re-implementation of the chain rule in tools/fb72/registry.py's docstring) | 0.95 | HOLDS |
| R2 | C1+C2 | Each protocol was recorded before the results it governs | 0.85 | HOLDS |
| R3 | C1+C2 | No month outside its window entered a stage | 0.9 | HOLDS |
| R4 | C1 | H72-14's evaluation t-statistic recomputed by FB71's Newey-West code (Bartlett, 3 lags) from the recorded series | 0.9 | HOLDS |
| R5 | C1 | H72-14's net maximum drawdown recomputed from its recorded monthly net returns | 0.75 | HOLDS |
| R6 | C1 | Every development decision follows the written development gate | 0.8 | HOLDS |
| R7 | C1 | The trial-count reconciliation (17 counted, 16 Sharpe ratios) cannot change the cycle-1 evaluation verdict | 0.97 | HOLDS |
| R8 | C2 | The elimination flags follow the written rules X1-X6 and X8 | 0.5 | DOES NOT HOLD |
| R9 | C2 | Support follows the written rule and nothing was advanced | 0.85 | HOLDS |
| R10 | C2 | Random agents went through the same adaptation as economic agents | 0.75 | DOES NOT HOLD |
| R11 | C2 | BOT 3's H71-0005 test carries every control in FB71's handoff | 0.8 | DOES NOT HOLD |
| R12 | C2 | H71-0005's reported return statistics are internally consistent | 0.9 | HOLDS |
| R13 | C2 | FB71's own panel reproduces the direction of BOT 3's fundamental result on the same formation years | 0.85 | HOLDS |
| R14 | C2 | FB71's panel gives a fundamental spread close to BOT 3's | 0.55 | HOLDS |
| R15 | C2 | BOT 3's escalation figure holds: every tested long-only agent's drawdown lies outside the 8% paper kill switch, in the 27-37% range | 0.7 | DOES NOT HOLD |

## What the misses mean (post hoc, not scored)

- **R11** (the H71-0005 test's universe was not named in the frozen protocol text): the code reads FB40's point-in-time universe, `tools/fb72/eco.py:707` -> `tools/fb72/eco.py:274` -> `tools/fb72/lab.py:494` -> `tools/fb72/lab.py:436` -> `tools/fb72/lab.py:445`. A documentation gap, not a missing control.
- **R8**: X6's text says 'the selection-period t' without naming which; FB72's code uses the selection-period net-excess t, FB71 read it as the adaptation t (rank-correlation t); none: the agents FB71's reading adds X6 to were already eliminated by other criteria
- **R10**: the only miss is RCOMBO, the random counterpart of COMBO: both combination agents have one variant. FB71's check compared it with the three-variant ranking agents: a gap in FB71's specification, not a defect in FB72
- **R15**: M-0115's 27-37% is close to cycle 1's range (base variants and the evaluation run: -36.5% to -25.3%); cycle 2's agents ran from -41.6% to -17.6%. Every one is beyond the 8% paper kill switch, so the escalation stands; the range quoted for cycle 2 does not
- **R12**: BOT 3's H71-0005 code uses Newey-West with 6 lags for its twelve overlapping monthly cohorts (the package's other statistics use 3); with t 0.03 no lag choice changes the verdict

## H71-0005, FB71's own hypothesis

BOT 3's pre-registered development test (2017-2020 returns FB71 never used, point-in-time universe, sector-relative, 10 bp a side): the fundamental premise replicated (+4.31 points low-minus-high; FB71's own panel on the same fiscal years +3.98), but the long-short return was nil after costs (t 0.03) and the long-only low-accrual book trailed its sectors slightly (t -0.46). That meets the falsification rule FB71 wrote in its handoff and in P71-01, so H71-0005 is **FALSIFIED** (INV71-0045). The fundamental result stays on record; a new version on data neither bot has used needs the owner and a reason the anomaly would still be unpriced (FB71 states P = 0.10 that it would show an effect).

## Not checked

- returns themselves (the licensed daily bars stay in GitHub Actions)
- deflated Sharpe values (taken as recorded)
- X7 data-availability flags
- FB64 cohort B/C exclusion (FB72's code path, not re-run)

> [!note] FB71 has now read FB72's development (2017-2020) and evaluation (2021-2024) return results: any later FB71 return hypothesis on 2016-2024 is contaminated and must be tested on data neither bot has used.

## Related

- [[Financial Brain 71.0 Cognition hub]]
- [[H71-0005 Earnings far above operating cash flow tend to fade the next year]]
- [[Research proposals for BOT 3 - P71-01 and P71-02]]
- [[Calibration report - FB71's stated and fitted probabilities]]
- [[Lessons registry - what the Brain learnt from its failures]]
