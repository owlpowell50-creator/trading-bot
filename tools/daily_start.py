"""When may each part of the bots' day go ahead? Used by daily.yml, day_research.yml, day_report.yml, firm-themes.yml,
daytrade.yml and watch.yml.

The owner's day (21 Dec 2026), in New York time (Chicago is an hour earlier):
    research  08:30         two hours before trading, for ideas
    trade     10:30         an hour after the open; never in the last hour, so a late start may still trade until 15:00
    themes    10:30         the theme baskets, in the same hours as `trade` (their orders: month's last trading day)
    morning   09:20         the day trader's opening session (its rule reads the 09:30-09:45 range; it ends at 10:45)
    close     14:15         the day trader's afternoon session, which ends flat at 15:55
    watch     08:30-18:00   checks every 15 minutes (tools/watch.py), 7:30 AM to 5 PM in Chicago; not once a day: each start
                            takes over when the one before it has used up its job time
    review    close + 30    16:30: go over the day's trades, record lessons, write the owner's report
GitHub starts scheduled jobs hours late (Wiki: Scheduled cloud jobs can start an hour late), so each workflow has many
start times and this file turns whichever of them arrives in time into one run:

    python tools/daily_start.py hold SLOT    a start that is many hours early: sleep until `wait` can take over (hold.yml)
    python tools/daily_start.py wait SLOT    sleep until the slot's time
    python tools/daily_start.py gate SLOT    just before the work: still in time, not done yet today, and for `trade`
                                             no order sent today

`wait` and `gate` write skip=1 to GITHUB_OUTPUT when this start has nothing to do. A start that comes too late on a day whose trading
check never happened turns red instead (exit 1), once per job and day: a missed day must not look like a good one. Neither can place an order: the broker is read
through bot/reality/brokers.py, which only sends GET requests.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

NY = ZoneInfo("America/New_York")
GATE_GRACE = 8             # minutes past the latest time for the last check: that job may have queued behind another
RECORD = {"trade": "state/last_run.json", "research": "state/day_research.json", "review": "state/day_report.json",
          "themes": "state/firm/themes_live.json", "morning": "state/daytrade_live.json", "close": "state/daytrade_live.json",
          "watch": "state/last_worked.json"}
NAMES = {"trade": "trading run of the long-term bot", "themes": "run of the theme baskets",
         "morning": "morning session of the day trader", "close": "afternoon session of the day trader"}
LAST_DAY = {"themes": lambda d: d["history"][-1]["date"], "morning": lambda d: d.get("last_morning"),
            "close": lambda d: d.get("last_close"), "watch": lambda d: None}          # where the record keeps its last day; else its "date"
MUST = ("trade", "themes", "morning", "close")            # a market day without one of these is a missed day
SETTLED = 60              # minutes after the latest start before a day is called missed: a late run saves its record at its end
JOBS = {"trade": ("wait", "run"), "themes": ("wait", "themes"), "morning": ("wait-morning", "morning"), "close": ("wait-close", "close")}
HOLDS = 2                  # hold jobs in a row before `wait` (hold.yml)
HANDOVER = 20              # minutes: `wait` takes over this much inside its own limit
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


def slot_times(slot: str, close: datetime) -> tuple:
    """(when the slot starts, the latest moment it may still start) on the day that ends at `close`."""
    at = lambda h, m: close.replace(hour=h, minute=m)  # noqa: E731
    if slot == "research":
        return at(8, 30), at(10, 15)
    if slot in ("trade", "themes"):
        return at(10, 30), close - timedelta(minutes=60)
    if slot == "morning":
        return at(9, 20), at(10, 30)
    if slot == "close":                       # late is still worth it: an open day trade must be closed
        return at(14, 15), close - timedelta(minutes=2)
    if slot == "watch":
        return at(8, 30), at(17, 30)
    if slot == "review":
        return close + timedelta(minutes=30), at(23, 50)
    raise ValueError(slot)


def plan(now: datetime, slot: str = "trade", root: Path = None, grace: int = 0) -> tuple:
    """(seconds to wait, None) or (0, why this start is skipped)."""
    ny = now.astimezone(NY)
    close = close_time(ny.date().isoformat(), root)
    if close is None:
        return 0, f"{ny:%a %d %b}: the market is shut today"
    go, latest = slot_times(slot, close)
    if go > latest:
        return 0, f"half day: the market shuts at {close:%H:%M}, before today's {slot}"
    if ny > latest + timedelta(minutes=grace):
        return 0, f"New York time {ny:%H:%M}: too late for today's {slot} ({go:%H:%M}, at the latest {latest:%H:%M})"
    wait = max(0, int((go - ny).total_seconds()))
    if wait > MAX_WAIT * 60:
        return 0, f"New York time {ny:%H:%M}: too early for today's {slot} at {go:%H:%M}, a later start takes it"
    return wait, None


def hold(now: datetime, slot: str, root: Path = None) -> int:
    """Seconds this hold job sleeps, so that `wait` starts within its own limit of the slot's next time. That is today's,
    or the next market day's once today's is too late. 0 when `wait` can take over now, or when no chain of jobs gets
    there (Friday evening): `wait` then says why it skips."""
    ny = now.astimezone(NY)
    for ahead in (0, 1):
        close = close_time((ny.date() + timedelta(days=ahead)).isoformat(), root)
        if close is None:
            continue
        go, latest = slot_times(slot, close)
        if go > latest or ny > latest:
            continue
        early = (go - ny).total_seconds() - (MAX_WAIT - HANDOVER) * 60
        return 0 if early <= 0 or early > HOLDS * MAX_WAIT * 60 else int(min(early, MAX_WAIT * 60))
    return 0


def already_ran(day: str, root: Path = None, slot: str = "trade") -> bool:
    try:
        rec = json.loads(((root or ROOT) / RECORD[slot]).read_text())
        return LAST_DAY.get(slot, lambda d: d.get("date"))(rec) == day
    except Exception:  # noqa: BLE001
        return False


def failed_today(day: str, slot: str, env, ask=None) -> bool:
    """Has this slot's work already turned a run red today? Then the owner has been told. Unknown counts as no."""
    def gh(path):
        return json.loads(subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=60, check=True).stdout)
    try:
        ask, repo = ask or gh, env["GITHUB_REPOSITORY"]
        wf = env["GITHUB_WORKFLOW_REF"].split("@")[0].rsplit("/", 1)[1]
        for r in ask(f"repos/{repo}/actions/workflows/{wf}/runs?status=failure&per_page=20")["workflow_runs"]:
            at = datetime.fromisoformat(r["run_started_at"].replace("Z", "+00:00")).astimezone(NY)
            if at.date().isoformat() == day and any(j["name"] in JOBS[slot] and j["conclusion"] == "failure"
                                                    for j in ask(f"repos/{repo}/actions/runs/{r['id']}/jobs")["jobs"]):
                return True
    except Exception as e:  # noqa: BLE001
        print(f"(could not read today's earlier runs: {type(e).__name__})")
    return False


def missed(now: datetime, slot: str, why, root: Path = None) -> bool:
    """True when this start is too late and today's trading check never happened. The day trader sits out half days, and
    nothing is missed while the owner's off switch is on."""
    ny = now.astimezone(NY)
    if slot not in MUST or not why or already_ran(ny.date().isoformat(), root, slot):
        return False
    if "too late" not in (plan(now, slot, root, SETTLED)[1] or ""):
        return False
    if slot == "morning" and close_time(ny.date().isoformat(), root).hour < 16:
        return False
    return not ((root or ROOT) / "state/off_switch.json").exists()


def orders_today(now: datetime, api) -> int:
    start = now.astimezone(NY).replace(hour=0, minute=0, second=0, microsecond=0)
    from bot.reality import brokers as BR
    return len(api.get(BR.PAPER, "/v2/orders", {"status": "all", "limit": 50, "after": start.isoformat()}) or [])


def gate(now: datetime, manual: bool, api=None, root: Path = None, slot: str = "trade"):
    """Why the bot must not run now, or None. A manual start skips the clock and the record (as before), never the
    broker check: once an order went out today, nothing starts the bot again today, even if that run's record was lost.
    Any problem reading the orders stops the run, except refused or missing keys: those cannot trade, and the bot's own
    run turns them into a plain alert."""
    if not manual:
        _, why = plan(now, slot, root, GATE_GRACE)
        if why:
            return why
        if already_ran(now.astimezone(NY).date().isoformat(), root, slot):
            return f"today's {slot} already happened"
    if slot != "trade":
        return None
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
    # the Run workflow button starts at once; a starter outside GitHub sets timed=yes and gets the scheduled behaviour
    manual = env.get("GITHUB_EVENT_NAME") == "workflow_dispatch" and env.get("TIMED") != "yes"
    now = now or datetime.now(NY)
    why = None
    slot = argv[1] if len(argv) == 2 else None
    if slot in RECORD and argv[0] == "hold":
        ny = now.astimezone(NY)
        if missed(now, slot, plan(now, slot)[1]) and not failed_today(ny.date().isoformat(), slot, env):
            print("Not holding: today's miss is still to be reported, and `wait` does that.")
            return 0
        secs = hold(now, slot)
        print(f"New York time {ny:%H:%M}: holding {secs // 60} min for the next {slot}.", flush=True)
        sleep(secs)
        return 0
    if slot in RECORD and argv[0] == "wait":
        if not manual:
            secs, why = plan(now, slot)
            if not why:
                print(f"New York time {now.astimezone(NY):%H:%M}: waiting {secs // 60} min.", flush=True)
                sleep(secs)
    elif slot in RECORD and argv[0] == "gate":
        why = gate(now, manual, slot=slot)
    else:
        print(__doc__)
        return 2
    print(f"Skipping: {why}." if why else "Going ahead.")
    if why and env.get("GITHUB_OUTPUT"):
        with open(env["GITHUB_OUTPUT"], "a") as f:
            f.write("skip=1\n")
    if not manual and missed(now, slot, why):
        ny = now.astimezone(NY)
        if not failed_today(ny.date().isoformat(), slot, env):
            print(f"::error title=Missed trading day::No {NAMES[slot]} today ({ny:%a %d %b}): GitHub started no run in time.")
            return 1
        print("Today's miss was already reported by an earlier run.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
