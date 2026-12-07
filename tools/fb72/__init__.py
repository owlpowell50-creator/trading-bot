"""
Financial Brain 72.0 - PROJECT EVOLUTION (BOT 3, claude-3): strategy invention, critique, preregistered testing and
learning. Research only: nothing here places, changes or cancels an order, starts paper trading, changes a risk limit,
promotes a strategy or touches the owner's 30-day experiment.

  registry.py   hash-chained, append-only strategy registry (state/fb72/registry.jsonl): every hypothesis card,
                critique, priority score, specification version, preregistration, result, review, lesson and decision
  ideas.py      the hypothesis cards (ten questions each), their origin (BOT 3 / BOT 2 / BOT 1 evidence) and intake
                of BOT 1's and BOT 2's committed research
  critique.py   role-based adversarial review (one model in several labelled roles; not independent model runs)
  priority.py   the preregistered scoring rubric and the selection of at most five candidates
  memory.py     strategy intelligence memory: past dead ideas, lessons and failures retrieved before a new idea
  diagnose.py   why the CIO does not invest: the six-way classification of every frozen FB63.1 / FB64 decision
  specs.py      executable strategy definitions (signals, entry, exit, sizing, horizon) with frozen parameters
  lab.py        the historical lab (GitHub): point-in-time panel, next-open execution with costs, benchmarks,
                factor exposures, placebo, multiple testing; development and evaluation windows kept apart
  stats.py      Newey-West, deflated Sharpe, Holm, block bootstrap
  risk.py       the independent risk review (fixed thresholds, a veto the inventor cannot override)
  cycle.py      the bounded research loop (budget and stop conditions; not a running service)
  report.py     command center note and checkpoint
"""
VERSION = "fb72-1"
