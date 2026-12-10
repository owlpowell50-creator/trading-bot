---
type: overview
categories:
  - "[[Bot docs]]"
  - "[[Research]]"
updated: 2026-12-10
tags:
  - financial-brain-39
  - learning
---

# 00 - Financial Brain 39.0 Self-Improving Trading Intelligence

The learning system of the two paper bots (owner's request, 4 Dec 2026). It records every decision and outcome in a journal that cannot be edited, reviews each closed trade, files what the records teach as lessons with a stage, tests proposed changes against the live rule with rules written down first, and reports. **It never trades, never changes a strategy, a risk limit or the kill switch, and never approves anything: the owner does.**

> [!warning] Paper money only
> No real-money trading, no live brokerage execution, and the 30-day paper experiment is not started (it needs the owner's authorization).

## How it fits together

```mermaid
flowchart LR
  A[Bots' records<br/>state/*.json] --> B[Journal<br/>append-only, hash-chained]
  B --> C[Post-trade review<br/>15 questions, RV1]
  C --> D[Lesson registry<br/>10 stages]
  D --> E[Challenger version<br/>never overwrites]
  E --> F[Walk-forward test<br/>criteria first, holdout register]
  F --> G[Independent risk review]
  G --> H{Owner decides}
  B --> I[Forecast scoring<br/>skipped-candidate replay]
  I --> D
```

## The three kinds of learning

| Kind | What it means here | Status |
|---|---|---|
| A. Memory | Lessons stored with scope, evidence and stage, and retrieved for a bot, strategy, symbol and regime (`python -m bot.learn lessons`); every review lists the lessons on file | implemented: 12 lessons |
| B. Strategy improvement | A change is a new version with a parent; it is tested as a challenger against the champion and can only be recommended | implemented: 10 versions, 4 challenger evaluations |
| C. Model training | Fitting a model's weights to data | **research only, not deployed**: one logistic filter for the ORB pair, retrained yearly on earlier days (`state/learn/models/`), failed its out-of-sample test ([[L-011]]); the bots are fixed rules. Notes and JSON do not change weights. See `bot/learn/training.py` |

## Safeguards against learning the wrong thing

- **Records cannot be rewritten.** Each line carries the hash of the one before; `python -m bot.learn verify` finds any edit or deletion (now: intact). Corrections are amendments on top of the original.
- **Decision quality is judged apart from the outcome.** A stop-out inside the plan is a non-error; a win that broke a rule is a mistake.
- **Small samples get no verdict.** Groups under 20 trades and forecasts under 30 show counts and ranges only.
- **Criteria before results.** A challenger's acceptance criteria are written to the log before it is measured; validation decides whether the holdout is opened at all; every look at the holdout is registered, and a second look in the same family can no longer count as independent evidence.
- **Luck is priced in.** Searched candidates are judged by a deflated Sharpe that accounts for how many were tried.
- **No change after a loss without evidence.** Reviews point at lessons, never straight at the strategy.
- **Knowledge transfer is never automatic.** A lesson moves to the other bot only with its own validation.
- **Dead ideas stay dead.** Rejected ideas are kept as negative knowledge so they are not retried by accident.
- **The owner approves.** APPROVED lessons and champion versions require an owner approval record; the code refuses otherwise.
- **Synthetic stays synthetic.** Demonstration fixtures live in `state/learn/demo/`, never in the real journal.

## Where things are

| What | Where |
|---|---|
| Journal, lessons, versions, challengers, holdout register | `state/learn/*.jsonl` |
| Code | `bot/learn/` (stdlib only), `tools/learn_challengers.py` (research) |
| Notes | [[00 - Financial Brain 39.0 Trading Learning Command Center]], [[Lesson Registry]], [[Post-Trade Reviews]], [[Champion vs Challenger]], [[Forecasts and Missed Opportunities]], [[Research Queue]], [[Demonstrations]] |
| Checkpoint | `Company/_registry/expansion_checkpoint_39.json` |

## Commands

```bash
python -m bot.learn run            # what the workflows call after each session
python -m bot.learn verify         # check every log's hash chain
python -m bot.learn lessons --bot day-trader --strategy orb-pair
python -m bot.learn demo           # rebuild demonstrations A-H
python -m tools.learn_challengers  # champion vs challenger on the day-trading kernels (needs numpy)
```

## Limits

- Before 4 Dec 2026 the bots stored only fills for ORB trades, so most entries cannot be checked against their rule (L-008).
- The long-term bot registered no return forecasts before 4 Dec 2026; its theses are judged at month-ends from its fills.
- The day-trading history 2016-2026 was already used to choose the live rule, so it cannot validate that rule again: only sessions from 7 Dec 2026 can (L-009).
- Regime liquidity is not classified (no volume in the daily data).
