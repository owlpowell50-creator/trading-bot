"""When may the long-term bot's daily run go ahead? Used by .github/workflows/daily.yml.

GitHub starts scheduled jobs hours late (Wiki: Scheduled cloud jobs can start an hour late), so the workflow has many
start times and this file turns whichever of them arrives in time into one run at the usual moment:

    python tools/daily_start.py wait    sleep until 15 minutes before the close (15:45 New York; 12:45 on a half day)
    python tools/daily_start.py gate    just before the bot runs: still in time, not run yet today, no order sent today

Both write skip=1 to GITHUB_OUTPUT when this start has nothing to do. Neither can place an order: the broker is read
through bot/reality/brokers.py, which only sends GET requests.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

NY = ZoneInfo("America/New_York")
BEFORE_CLOSE = 15          # minutes: the owner's rule of 9 Dec 2026, trade near the close
GRACE = 5                  # minutes after that a start may still go ahead
GATE_GRACE = 8             # the same for the last check, a little longer: that job may have queued behind another
MAX_WAIT = 340             # minutes: a GitHub job is stopped after 6 hours, so an earlier start leaves it to a later one


def close_time(day: str, root: Path = None):
    """The market's close on `day` in New York, or None when it is shut. The saved exchange calendar decides; outside
    its dates every weekday counts as a normal session (the broker still refuses orders when the market is shut)."""
    d = datetime.fromisoformat(day).replace(tzinfo=NY)
    try:
        s = {x["date"]: x["close"] for x in json.loads(((root or ROOT) / "state/reality/calendar.json").read_text())["sessions"]}
    except Exception:  # noqa: BLE001
        s = {}
    if s and min(s) <= day <= max(s):
        if day not in s:
            return None
        h, m = s[day].split(":")
        return d.replace(hour=int(h), minute=int(m))
    return d.replace(hour=16) if d.weekday() < 5 else None


def plan(now: datetime, root: Path = None, grace: int = GRACE) -> tuple:
    """(seconds to wait, None) or (0, why this start is skipped)."""
    ny = now.astimezone(NY)
    close = close_time(ny.date().isoformat(), root)
    if close is None:
        return 0, f"{ny:%a %d %b}: the market is shut today"
    go = close - timedelta(minutes=BEFORE_CLOSE)
    if ny > go + timedelta(minutes=grace):
        return 0, f"New York time {ny:%H:%M}: too late for today's {go:%H:%M} run"
    wait = max(0, int((go - ny).total_seconds()))
    if wait > MAX_WAIT * 60:
        return 0, f"New York time {ny:%H:%M}: too early for today's {go:%H:%M} run, a later start takes it"
    return wait, None


def already_ran(day: str, root: Path = None) -> bool:
    try:
        return json.loads(((root or ROOT) / "state/last_run.json").read_text()).get("date") == day
    except Exception:  # noqa: BLE001
        return False


def orders_today(now: datetime, api) -> int:
    start = now.astimezone(NY).replace(hour=0, minute=0, second=0, microsecond=0)
    from bot.reality import brokers as BR
    return len(api.get(BR.PAPER, "/v2/orders", {"status": "all", "limit": 50, "after": start.isoformat()}) or [])


def gate(now: datetime, manual: bool, api=None, root: Path = None):
    """Why the bot must not run now, or None. A manual start skips the clock and the record (as before), never the
    broker check: once an order went out today, nothing starts the bot again today, even if that run's record was lost.
    Any problem reading the orders stops the run, except refused or missing keys: those cannot trade, and the bot's own
    run turns them into a plain alert."""
    if not manual:
        _, why = plan(now, root, GATE_GRACE)
        if why:
            return why
        if already_ran(now.astimezone(NY).date().isoformat(), root):
            return "today's run already happened"
    try:
        if api is None:
            from bot.reality import brokers as BR
            api = BR.ReadOnlyAlpaca("long-term")
        n = orders_today(now, api)
    except Exception as e:  # noqa: BLE001
        if type(e).__name__ == "MissingKeys" or re.search(r"HTTP 40[13]\b", str(e)):
            return None
        raise
    return f"{n} order(s) already went to the account today: not trading twice" if n else None


def main(argv, env=None, now=None, sleep=time.sleep) -> int:
    env = os.environ if env is None else env
    manual = env.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
    now = now or datetime.now(NY)
    why = None
    if argv == ["wait"]:
        if not manual:
            secs, why = plan(now)
            if not why:
                print(f"New York time {now.astimezone(NY):%H:%M}: waiting {secs // 60} min.", flush=True)
                sleep(secs)
    elif argv == ["gate"]:
        why = gate(now, manual)
    else:
        print(__doc__)
        return 2
    print(f"Skipping: {why}." if why else "Going ahead.")
    if why and env.get("GITHUB_OUTPUT"):
        with open(env["GITHUB_OUTPUT"], "a") as f:
            f.write("skip=1\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
