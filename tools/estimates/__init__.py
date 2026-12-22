"""
tools/estimates - what the paper bots would have done on the days they missed (owner's request, 21 Dec 2026).

Three kinds of day, never mixed:
  real       the broker's own end-of-day account value (GET /v2/account/portfolio/history). A day the bot missed while its
             account simply held its positions is still a real value.
  estimate   the bot should have acted and did not run: its own rules, as they stood on that date, replayed on that
             date's prices, after costs, using nothing known later.
  orders-off the day trader's rules while its orders were switched off by the owner's policy (from 7 Dec 2026). Not a
             missed run: practice trades only.

Everything goes to state/estimates.json, its own file, labelled as estimated. No bot, scoreboard, ledger, gate or risk
rule reads it. Read-only: GET requests to Alpaca's paper and data hosts only (bot/reality/brokers.py refuses the rest).

  python -m tools.estimates collect    # in GitHub, where the keys live (Actions -> Estimated days)
  python -m tools.estimates draw       # the charts and the note, from state/estimates.json
"""
