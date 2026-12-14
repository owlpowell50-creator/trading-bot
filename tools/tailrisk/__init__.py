"""Tail-risk-aware portfolio construction (owner request 14 Dec 2026). Research only: it proposes weights for the
dashboard and never trades, never files an approval and never changes a live allocation.

  optimize.py  minimum CVaR (Rockafellar-Uryasev LP) and mean-variance with CVXPY, inside bot.risk_lock's limits
  walk.py      monthly walk-forward: weights from the past 756 days only, judged on the month after, with costs
  measures.py  VaR, CVaR, drawdown (the risk scorecard's tools/risk/metrics.py when it is merged)
  registry.py  frozen protocol TRP-1 and the hash-chained log of runs and holdout looks (state/tailrisk/log.jsonl)
  proposal.py  the proposal and the (blocked) path to a live change: version gate + Claude 3/Auditor + owner approval
  report.py    state/tailrisk/latest.json, "Research Loop/Tail-Risk Portfolio.md" and .html, the dashboard card
  build.py     one run

  python -m tools.tailrisk run | status | verify
"""
