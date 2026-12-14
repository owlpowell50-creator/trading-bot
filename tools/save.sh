#!/usr/bin/env bash
# tools/save.sh "commit message" path [path ...]
# Commit the given paths that exist (a missing optional file such as state/halt.json must not
# stop the others from being saved), then push, keeping whatever another job pushed first.
# Fails loudly - a run whose results could not be saved turns red and says why:
#   - lost a race with another job, or the network failed: tries again, 5 attempts in all;
#   - another job changed the same file (a conflict): retrying cannot fix that, so it stops at once,
#     names the files, and leaves the checkout clean. Nothing on the branch is overwritten.
set -euo pipefail
msg="$1"; shift
pause="${SAVE_RETRY_SLEEP:-5}"          # seconds; attempt N is followed by a wait of N times this
git config user.name "trading-bot"; git config user.email "trading-bot@users.noreply.github.com"
for p in "$@"; do
  if [ -e "$p" ]; then git add -A -- "$p"; else echo "save: $p does not exist (skipped)"; fi
done
if git diff --cached --quiet; then echo "save: nothing changed"; exit 0; fi
git commit -q -m "$msg"

fail() {   # one line GitHub shows at the top of the run page, then a red step
  echo "::error title=Save failed::\"$msg\" was NOT saved to the repository: $1"
  echo "save: FAILED - \"$msg\" was NOT saved: $1" >&2
  exit 1
}

out="$(mktemp)"; trap 'rm -f "$out"' EXIT
why="no attempt was made"
for i in 1 2 3 4 5; do
  if git pull --rebase --autostash -q >"$out" 2>&1; then
    if git push -q >"$out" 2>&1; then echo "save: pushed ($msg)"; exit 0; fi
    why="the push was refused"
  elif [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]; then
    files="$(git diff --name-only --diff-filter=U | paste -sd, -)"
    cat "$out"
    git rebase --abort || true
    fail "another job changed the same file(s) at the same time: ${files:-unknown}. Nothing was overwritten."
  else
    why="the latest version of the branch could not be fetched"
  fi
  echo "save: attempt $i failed ($why). git said:"; sed 's/^/    /' "$out"
  if [ "$i" -lt 5 ]; then sleep $((i * pause)); fi
done
fail "5 attempts failed; the last reason: $why (git's own words are in the log above)"
