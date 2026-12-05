"""Financial Brain 44.0: trade performance and mistake analysis (research only, paper accounts only).

    python -m tools.trade_review review [--bot day-trader|long-term] [--last 20]
    python -m tools.trade_review mistakes | missed | rules | versions | effectiveness
    python -m tools.trade_review report --out <vault note> [--json state/trade_review.json]

Reads the bots' own records: broker round trips (state/daytrade_reconcile.json, rebuilt from Alpaca paper fills),
the trade ledger (state/daytrade_live.json) and the learning journal (state/learn/journal.jsonl: decisions,
entry checks, reviews, skipped-candidate records). It never places or changes an order, never edits the
hash-chained journal, and never changes a bot's rules: proposed rules are candidates for the owner.
"""
