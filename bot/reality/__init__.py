"""
bot/reality - PROJECT REALITY (Financial Brain 55.0-62.0): the infrastructure that makes the Brain's research, paper
trades, accounting and performance claims checkable.

  ledger.py     59  append-only transaction ledger, deterministic accounting, reconciliation, attribution;
                56  corporate actions applied to holdings (splits, dividends, ticker changes, mergers, spin-offs,
                    delistings), each at most once
  execution.py  58  paper order state machine and execution simulator (market, limit, stop, stop-limit; partial fills,
                    expiry, cancellation, rejection; spread, slippage, fees, gaps, participation), realism levels 1-3
  pit.py        55  point-in-time evidence: every timestamp kept apart, conservative availability, "as of" queries
  secmaster.py  56  issuers versus securities, ticker history, delisted securities kept in history
  approvals.py  61  enforceable, auditable approvals (hash-chained); actions that need one refuse without it
  replay.py     60  decision records, replay with only the information available then, counterfactuals
  forward.py    62  evidence levels A-E, shadow forecasts, paper-testing readiness, reality scorecard
  audit.py          the verified starting state of every capability (Phase 1), re-runnable
  brokers.py        read-only access to the bots' paper accounts (GET only, paper host only)

Status words, never used interchangeably:
  IMPLEMENTED                  code exists and runs
  TESTED WITH SYNTHETIC DATA   deterministic fixtures with independent reference calculations pass
  VALIDATED WITH HISTORICAL DATA  checked against real past records (for example the bots' own paper fills)
  PROSPECTIVELY VALIDATED      checked on records made after the method was frozen
  OPERATIONAL                  runs unattended on a real scheduler with real data
  BLOCKED                      a dependency is missing; the reason is stated
Nothing in this package can place a real-money order.
"""
STATUSES = ("IMPLEMENTED", "TESTED WITH SYNTHETIC DATA", "VALIDATED WITH HISTORICAL DATA", "PROSPECTIVELY VALIDATED",
            "OPERATIONAL", "BLOCKED")
