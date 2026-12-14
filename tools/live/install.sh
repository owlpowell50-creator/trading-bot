#!/bin/bash
# Installs (or updates) the Financial Brain live updater as a user launchd agent that starts at login.
#   bash tools/live/install.sh            install / update and (re)start
#   bash tools/live/install.sh --remove   stop it and remove the agent (data and notes are left in place)
# Copies tools/live into ~/Library/Application Support/FinancialBrain/live/app so the agent never depends on a
# checkout. Adds no key: the updater reads the paper keys the bots already use, if this Mac has them.
set -euo pipefail
LABEL=com.financialbrain.live
ROOT="$HOME/Library/Application Support/FinancialBrain/live"
APP="$ROOT/app"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
HERE="$(cd "$(dirname "$0")" && pwd)"
DOMAIN="gui/$(id -u)"
PY="${FB_LIVE_PYTHON:-/Library/Frameworks/Python.framework/Versions/3.13/bin/python3}"
[ -x "$PY" ] || PY=/usr/bin/python3

launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
if [ "${1:-}" = "--remove" ]; then rm -f "$PLIST"; echo "removed $LABEL (data kept in $ROOT)"; exit 0; fi

mkdir -p "$APP/tools/live" "$ROOT/logs" "$HOME/Library/LaunchAgents"
rm -f "$APP/tools/live/"*.py
cp "$HERE"/*.py "$APP/tools/live/"
: > "$APP/tools/__init__.py"
sed -e "s#@PYTHON@#$PY#g" -e "s#@APP@#$APP#g" -e "s#@ROOT@#$ROOT#g" "$HERE/launchd/$LABEL.plist.in" > "$PLIST"
plutil -lint "$PLIST" >/dev/null
for i in 1 2 3 4 5 6; do   # right after a bootout launchd may still be letting go of the old job
  launchctl bootstrap "$DOMAIN" "$PLIST" 2>/dev/null && break
  [ "$i" = 6 ] && { echo "launchctl bootstrap failed"; exit 1; }
  sleep 2
done
sleep 3
launchctl print "$DOMAIN/$LABEL" | grep -E "^\s*(state|pid) =" | head -2 || true
echo "installed $LABEL ($PY)"
echo "stop:    launchctl bootout $DOMAIN/$LABEL"
echo "restart: launchctl bootstrap $DOMAIN ~/Library/LaunchAgents/$LABEL.plist"
