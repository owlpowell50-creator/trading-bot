"""firm - the Quant Firm layer (paper only).

A governance layer that sits AROUND the two existing paper bots. It never sends, cancels or changes an order:
orders go only through the bots' own code (bot/live.py, bot/daytrade_live.py), past bot/killswitch.py and the
Financial Brain 46.0 risk officer (bot/cro_gate.py). The firm adds:

  guard.py      paper guard: refuses and stops if any Alpaca key or endpoint is not paper
  bus.py        the agents' message protocol (hash-chained, append-only)
  playbook.py   classic trading knowledge written down as numbered rules and checks
  research.py   continuous strategy testing on a small family registered before it runs
  review.py     post-trade review: every fill checked against the playbook; mistakes logged
  report.py     weekly report and the quarter scorecard against the S&P 500
  agents.py     the hierarchy: Owner > CIO > Risk (veto) > Research / Execution / Review
  lean_bridge.py  QuantConnect LEAN as a second backtest engine (scaffold; nothing paid, nothing live)

Hard rules (also in Quant Firm/00 - Firm Dashboard.md):
  - LIVE_TRADING = False is a constant. No function here can place an order.
  - The kill switch limits are read from bot/killswitch.py and never changed here.
  - Nothing here adopts a rule, changes a strategy or flips the off switch: the CIO only PROPOSES; the owner decides.
"""
LIVE_TRADING = False
