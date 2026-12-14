"""tools.tradelearn - the system learns from its own paper trades (owner request, 14 Dec 2026). Research only: it
reads the bots' records, writes its own logs and notes, and never places, cancels or changes an order, a strategy,
a limit, the kill switch or the off switch.

    record.py     one complete record per paper trade (signal, reason, entry, exit, size, slippage, the market regime
                  at entry, the outcome, rule checks), built from the learning journal (state/learn/journal.jsonl, which
                  bot.learn fills from the bots' own state files) into the hash-chained state/tradelearn/trades.jsonl.
                  Shadow entries and replayed skipped candidates are recorded too, in their own classes, never mixed
                  with paper fills.
    regime.py     the regime label at entry: a placeholder interface. It asks the market-regime module once one is on
                  main (PROVIDERS), otherwise uses the label the journal stored, otherwise bot.learn.regime (method R1).
    analyse.py    the weekly analysis: what winners had in common, what losers had in common, rule breaks, slippage
                  problems and regime effects, with permutation tests and a Holm correction; groups under 20 trades
                  get no verdict (PLAYBOOK section 12).
    proposals.py  findings become PROPOSED rule changes (hash-chained state/tradelearn/proposals.jsonl) with their
                  acceptance criteria written before any test. Each one goes through the same stages as any new
                  strategy: experiment memory and the ledger, the evidence pipeline (tools.evidence) on forward trades
                  only, the overfitting audit (tools.loop.overfit) and the version gate (tools.gate). A missing stage
                  is PENDING, never a pass. Passing every stage makes a proposal a candidate for Claude 3's and the
                  Auditor's review and the owner's approval; nothing here changes live behaviour.
    note.py       the weekly lessons note (Trade Lessons/<week> Trade Lessons.md) and the index note.
    dashboard.py  the open proposals and the watch list as a panel on the research loop dashboard.

    python -m tools.tradelearn record | weekly [--week 2026-W50] | gates | note | status | verify
"""
SOURCE = "tools/tradelearn (learn from paper trades, owner request 14 Dec 2026)"
