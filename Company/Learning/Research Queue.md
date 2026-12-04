---
type: queue
categories:
  - "[[Research]]"
updated: 2026-12-04
tags:
  - financial-brain-39
  - learning
---

# Research Queue

Ranked by expected research value (impact: execution and risk 3, strategy and research 2, other 1) times the reliability of the evidence (logged runs or trades 3, otherwise 2). Not by the size of the last loss.

| # | Problem | Status | Impact | Reliability | Next step |
|---|---|---|---|---|---|
| 1 | L-001: An open day trade must be closed, and checked, before 16:00: four were carried overnight | HYPOTHESIS PROPOSED | high | 3 | pass when 10 sessions in a row with a position open at 15:55 are closed by the first close job |
| 2 | L-009: The live ORB pair rule has no untouched history left: only new sessions can validate it | UNDER INVESTIGATION | medium | 3 | PC-orb-pair@v1@from-2026-12-07: first review at 100 trades |
| 3 | L-010: The best of a large search mostly fades out of sample | OUT-OF-SAMPLE TESTED | medium | 3 | out of sample 2021-2022 (holdout sealed) |
| 4 | L-012: No day-trading or long-term candidate cleared the 95% luck-adjusted bar | OUT-OF-SAMPLE TESTED | medium | 3 | out of sample, both bots |
| 5 | Most entries cannot be checked against their rule (no stored signal evidence) | fix proposed | medium | 3 | L-008: log every ORB decision with its evidence |
| 6 | L-004: A leftover cash weight must add to the cash fund, not replace it | HYPOTHESIS PROPOSED | medium | 2 | tests.test_bot.BrainWeights passes; first live check at the next daily run after the push |
| 7 | L-005: The skill pack's mechanical core loses money on history; its filters are unproven | BACKTESTED | medium | 2 | needs 100 scored time-machine forecasts before any verdict |
| 8 | Score the time machine: too few forecasts with outcomes | collecting | medium | 2 | 2 of 30 scored forecasts; the close job replays skipped candidates daily |
| 9 | L-008: Day-trading decisions must store their evidence at decision time | HYPOTHESIS PROPOSED | low | 2 | the first session after the change logs every SPY/QQQ decision |
