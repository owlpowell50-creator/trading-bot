"""
tools/fb67 - Financial Brain 67.0, prospective shadow testing (BOT 2). Shadow RESEARCH only: no orders, simulated or
real, no change to any holding.

  forecast.py   a research forecast = BOT 2's dossier + a research model's call, registered BEFORE its outcome exists through
                PROJECT REALITY's prediction journal (bot/reality/forward.predict: evidence dated after the call or a record
                written more than 5 minutes late is marked invalid, never hidden); outcomes are new records (resolve)
  gate.py       the readiness gate: the 12 requirements of the FB67 specification, each read from live state; any critical
                one missing = BLOCKED. Nothing here starts a schedule or a forward experiment: that needs the owner's
                START_FORWARD_EXPERIMENT grant in bot/reality/approvals.py
  evaluate.py   the prospective evaluation framework: directional accuracy with its interval, calibration (Brier) where a
                probability was given, forecast error, benchmark-relative result, coverage, missing outcomes, rule
                compliance, model stability, data integrity. Shadow accuracy is not trading profitability.

  python -m tools.fb67 gate          readiness (state/fb67/readiness.json)
  python -m tools.fb67 evaluate      evaluation of the production journal (state/fb67/evaluation.json)
  python -m tools.fb67 demo          the whole cycle on the NuScale development case in state/fb67/demo/ (historical dry run:
                                     it is recorded late, so the journal marks it INVALID as a forecast, by design)
"""
