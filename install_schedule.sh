#!/bin/bash
# Removes the daily schedule an older version of this script put on a Mac. It can no longer install one.
#
# The bots run on GitHub (.github/workflows/). A second schedule on a Mac trades the same paper accounts, so every
# order could go out twice. See "04 - How to Run It.md".
#   bash install_schedule.sh --remove
set -euo pipefail
LABEL="com.tradingbot.daily"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

if [[ "${1:-}" != "--remove" ]]; then
  echo "Nothing was installed. The bots already run on GitHub, and a second copy on this Mac could place every order twice." >&2
  echo "To remove an old schedule from this Mac: bash install_schedule.sh --remove" >&2
  exit 1
fi
launchctl unload "$PLIST" 2>/dev/null || true
rm -f "$PLIST"
echo "No Mac schedule: $LABEL is removed."
