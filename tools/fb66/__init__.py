"""
tools/fb66 - Financial Brain 66.0, three-bot integration (BOT 2: research knowledge, retrieval and integration support).

  contracts.py   the shared data contracts between the three bots, with validators and adapters that read each bot's real
                 outputs (company identity, financial statements, availability times, security ids, price bars, strategy
                 inputs, risk outputs, audit results, research note ids, checkpoint manifests)
  research.py    point-in-time company research retrieval: everything the Brain knew about a company at a given moment,
                 each item with its source and the time it became available, nothing later
  crossbot.py    the cross-bot integration test: BOT 1 records -> BOT 2 dossier -> BOT 3 decision -> risk officer ->
                 execution simulation -> accounting -> independent audit -> research memory (development cases only)
  dashboard.py   the Validation Command Center and checkpoint 64-67: an aggregator that reads each bot's own files

Research only. Nothing here places, changes or cancels an order, changes a strategy, a risk limit, the kill switch or the
off switch, or touches the frozen FB63 / FB63.1 / FB64 evaluation cohorts.

  python -m tools.fb66 contracts      check every contract against the bots' real outputs (state/fb66/contracts.json)
  python -m tools.fb66 dossier CIK_OR_TICKER AS_OF
  python -m tools.fb66 crossbot       run the cross-bot integration test (state/fb66/crossbot.json)
  python -m tools.fb66 dashboard      write the Validation Command Center and checkpoint 64-67
"""
