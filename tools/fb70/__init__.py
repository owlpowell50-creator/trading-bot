"""Financial Brain 70.0 PROJECT DISCOVERY (BOT 1): an anomaly scanner, causal and cross-market research records and an
append-only idea registry that turn BOT 1's point-in-time data into research QUESTIONS for BOT 2 and BOT 3.

Research only: nothing here places an order, reads a broker account, changes a strategy or starts paper trading. An
anomaly is a question worth investigating, never a signal; a cross-market association is an observation, never a cause.

Modules
  protocol.py     every threshold, test and budget, registered (hash-chained) before any result is looked at
  evidence.py     the seven evidence classes and the availability rules every claim must pass
  panel.py        point-in-time company metrics at a cutoff (FB69.1 v2.1 values, FB40's monthly bars, FB40's universe)
  detectors.py    the anomaly detectors (pure functions of the panel)
  artifacts.py    the checks that explain an anomaly away (acquisition, fiscal-year change, recent combination, ...)
  causal.py       causal relationship records (cause -> mechanism -> affected, with alternatives and tests)
  crossmarket.py  pre-registered cross-market tests with regime splits and multiple-testing control
  prioritize.py   research priority from evidence components and an explicit research budget
  registry.py     the versioned, hash-chained idea registry (market memory; no rediscovery without new evidence)
  generate.py     anomalies -> structured research candidates
  data.py         GitHub only: FRED, sector ETF bars, Treasury auctions -> derived monthly/daily series (not committed)
  independent.py  separate code that recomputes the demonstrations from data.sec.gov and Alpaca daily bars
  demos.py        the five demonstrations
  handoff.py      contract FD-70 for BOT 2 and BOT 3
  foundation.py   Phase 1: the state of the data foundation the scanner rests on
  note.py         the command center note and the checkpoint
"""
VERSION = "fb70-1"
