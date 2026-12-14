"""Merger arbitrage research (owner request 14 Dec 2026). Research only: nothing here places, changes or cancels an
order, and nothing here can loosen a limit (it reads them through bot.risk_lock).

  parse.py         text parsing of SEC merger filings (consideration, tickers, expected close, flags)
  sec.py           EDGAR access (GitHub Actions), with a gitignored download cache
  deals.py         the announced-deal dataset rules: episodes, terms, announcement, outcome, renegotiation
  stage_sec.py     Actions stage: -> data/mergerarb/deals.jsonl
  rules.py         the exact qualification rules, position limits and the rule grid (each grid point is a trial)
  sim.py           the daily simulation of the rules over per-deal prices (pure; runs where the prices are)
  stage_prices.py  Actions stage: Alpaca bars (cache only) -> derived per-deal metrics and return tracks
  evaluate.py      walk-forward choice to 2020, the evidence pipeline once, memory log, ledger, the note
  checks.py        the safety checks (python -m tools.mergerarb verify)
"""
