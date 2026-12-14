"""Live data updater for the Financial Brain vault (runs on the owner's Mac as a launchd agent).

Reads only: the Alpaca PAPER accounts (GET requests on an allow-list), GitHub Actions run lists and the public repo.
Writes only: its own data folder (~/Library/Application Support/FinancialBrain/live) and its own notes in the vault
(Live/ and the dashboard folders it mirrors into Bot/). It never places, changes or cancels an order, never changes a
strategy or a risk limit, and never stores a key or an account number. See tools/live/README.md.
"""
