"""bot/premarket - the weekday pre-market briefing (owner request, 14 Dec 2026). CONTEXT ONLY.

Runs before the US open in GitHub Actions (workflow premarket.yml) and writes:
  state/premarket/latest.json          everything the briefing found, for the vault home page panel
  state/premarket/history.jsonl        one short line per briefing
  Pre-Market/Briefing YYYY-MM-DD.md    the day's note; Pre-Market/00 - Pre-Market Briefing.md = the latest one
  $RUNNER_TEMP/premarket_alert.md      the price levels to watch, sent to the owner as a GitHub Issue assigned to him

Sections: trend across timeframes for every ETF and stock the bots trade, sector moves and a price/volume flow proxy,
breadth, key support and resistance, today's events with an impact flag, options positioning (context only), the
game plan read from the strategy config, the owner's approvals and the risk layer, and the alert levels.

It NEVER trades, changes a strategy, a risk limit, a stop or a switch: the only broker access is the GET-only,
path-allowlisted client in data.py. Missing data shows as NO DATA with the reason, never as a guess.
"""
