#!/usr/bin/env bash
# tools/save.sh "commit message" path [path ...]
# Commit the given paths that exist (a missing optional file such as state/halt.json must not
# stop the others from being saved), then push with retries. Fails loudly - a run whose results
# could not be saved turns red instead of passing silently.
set -euo pipefail
msg="$1"; shift
git config user.name "trading-bot"; git config user.email "trading-bot@users.noreply.github.com"
for p in "$@"; do
  if [ -e "$p" ]; then git add -A -- "$p"; else echo "save: $p does not exist (skipped)"; fi
done
if git diff --cached --quiet; then echo "save: nothing changed"; exit 0; fi
git commit -q -m "$msg"
for i in 1 2 3 4 5; do
  if git pull --rebase --autostash -q && git push -q; then echo "save: pushed ($msg)"; exit 0; fi
  echo "save: push attempt $i failed, retrying"; sleep $((i * 5))
done
echo "save: FAILED to push after 5 attempts" >&2
exit 1
