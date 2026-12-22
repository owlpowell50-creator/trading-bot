"""
heartbeat.py - did every scheduled job do its work today? Runs on GitHub every weekday evening.

A job that is late, skipped by GitHub, or green-but-saved-nothing leaves the same trace: today's record is
missing from the repo. This checks the records themselves, every stop switch, and any failed workflow run today,
and exits 1 with a short list if something is missing, so the workflow can open an Issue (email + GitHub app push).

It fails closed: a check it cannot make is a miss, never a pass. A run list that cannot be fetched, a state file
that cannot be read and a crash of this script all end in exit 1 with the reason written to heartbeat.md.

    python tools/heartbeat.py [YYYY-MM-DD]     (default: today in New York; before noon, the day before)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

NY = ZoneInfo("America/New_York")
SELF = "Heartbeat"
LIMIT = 500                                              # workflow runs fetched; hourly starts bring a busy day to about 290
FAILED = ("failure", "timed_out", "startup_failure")     # cancelled is not here: Checks and the day trader cancel by design
MISSING, UNREADABLE = "missing", "unreadable"


def _read(rel: str, root: Path = None) -> tuple:
    """(record, problem). problem is None, 'missing' or 'unreadable'; anything that is not a JSON object is unreadable."""
    p = (root or ROOT) / rel
    if not p.exists():
        return {}, MISSING
    try:
        d = json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return {}, UNREADABLE
    return (d, None) if isinstance(d, dict) else ({}, UNREADABLE)


def _rows(v) -> list:
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def _ny_date(ts: str):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(NY).date().isoformat()
    except (ValueError, AttributeError):
        return None


def failed_runs(runs: list, day: str) -> tuple[list, list]:
    """(failed, recovered): workflows whose latest run on the New York date `day` failed, and those that failed that day
    but succeeded on a later run. GitHub gives UTC times and the evening heartbeat often starts after midnight UTC, so
    each run's time is converted to a New York date first. The heartbeat's own runs are left out: counting them made
    one failure fail every later heartbeat (2-5 Dec 2026). A run that timed out or could not start counts as failed."""
    last, bad = {}, set()
    for x in runs:
        name, ts = x.get("name"), x.get("createdAt") or ""
        if not name or name == SELF or not ts:
            continue
        if _ny_date(ts) != day or x.get("conclusion") not in ("success",) + FAILED:
            continue
        if x["conclusion"] in FAILED:
            bad.add(name)
        if name not in last or ts > last[name]["createdAt"]:
            last[name] = x
    failed = sorted(n for n, x in last.items() if x["conclusion"] in FAILED)
    return failed, sorted(bad - set(failed))


def session_day(now: datetime) -> str:
    """The New York day this run is about. GitHub can start the evening run hours late (5:13 AM on 16 Dec 2026), so a run
    before noon checks the day before, not a day that has not traded yet."""
    return (now.astimezone(NY) - timedelta(hours=12)).date().isoformat()


def _gh_runs():      # main only: a test workflow on a side branch is not one of the bots' jobs
    return subprocess.run(["gh", "run", "list", "--branch", "main", "--limit", str(LIMIT), "--json", "name,conclusion,createdAt,event"],
                          capture_output=True, text=True, timeout=60)


def listed_runs(runner=None) -> tuple:
    """(runs, problem). problem is None only when the command ran, exited 0 and returned a non-empty JSON list."""
    try:
        r = (runner or _gh_runs)()
    except Exception as e:  # noqa: BLE001
        return [], f"{type(e).__name__}: {str(e)[:120]}"
    if getattr(r, "returncode", 1) != 0:
        return [], f"the command exited {getattr(r, 'returncode', '?')}"
    try:
        runs = json.loads(r.stdout or "")
    except Exception:  # noqa: BLE001
        return [], "the answer was not JSON"
    if not isinstance(runs, list) or not runs:
        return [], "no runs were returned"
    return _rows(runs), None


def reaches_back(runs: list, day: str) -> bool:
    """True when the list is known to hold every run of `day`: it is shorter than a full page (the whole history), or
    it has a run from before the day began."""
    return len(runs) < LIMIT or any((_ny_date(x.get("createdAt") or "") or day) < day for x in runs)


def checks(day: str, root: Path = None, runner=None) -> list:
    """[(text, ok)]. ok is True (done), False (a miss: fails the heartbeat) or None (shown, but a deliberate state that
    does not fail it). `root` and `runner` exist so the tests can use a temporary folder and a fake run list."""
    root = root or ROOT
    why = lambda p: f" - file {p}" if p else ""  # noqa: E731
    out = []
    runs, p_runs = _read("state/runs.json", root)
    out.append(("Long-term bot's daily run saved today's record (state/runs.json)" + why(p_runs),
                not p_runs and day in {r.get("date") for r in _rows(runs.get("runs"))}))
    dt, p_dt = _read("state/daytrade_live.json", root)
    out.append(("Day trader's close job saved today's report (state/daytrade_live.json)" + why(p_dt),
                not p_dt and day in {d.get("date") for d in _rows(dt.get("days"))}))
    macro, p_macro = _read("state/macro.json", root)
    out.append(("Recession data refreshed today (state/macro.json)" + why(p_macro),
                not p_macro and str(macro.get("generated", ""))[:10] >= day))
    out.append(_desk(day, root))

    # every stop. A missing file is the normal "not stopped" state; a file that cannot be read is treated as stopped.
    halt, p_halt = _read("state/halt.json", root)
    out.append(("Kill switch not tripped (state/halt.json)"
                + (" - file unreadable, treated as tripped" if p_halt == UNREADABLE else f": {halt.get('reason')}" if halt.get("halted") else ""),
                p_halt != UNREADABLE and not halt.get("halted")))
    out.append(("Long-term bot not halted by its drawdown rule (state/runs.json)" + why(p_runs), not p_runs and not runs.get("halted")))
    kill, p_kill = _read("state/fb46/kill.json", root)
    out.append(("Risk officer's stop not tripped (state/fb46/kill.json)"
                + (" - file unreadable, treated as tripped" if p_kill == UNREADABLE else f": {kill.get('reason')}" if kill.get("tripped") else ""),
                p_kill != UNREADABLE and not kill.get("tripped")))
    off, p_off = _read("state/off_switch.json", root)          # same reading as bot/offswitch.py: unreadable means OFF
    if p_off == MISSING or (not p_off and not off.get("off", True)):
        out.append(("Owner's off switch not set (state/off_switch.json)", True))
    elif p_off == UNREADABLE:
        out.append(("Owner's off switch (state/off_switch.json) - file unreadable: the bots treat it as OFF and have stopped trading", False))
    else:
        out.append((f"Owner's off switch is ON since {off.get('since', '?')}: {off.get('reason', 'no reason given')} "
                    "(state/off_switch.json; a deliberate pause, so this line does not fail the heartbeat)", None))

    listed, problem = listed_runs(runner)
    if problem:
        out.append((f"Workflow runs could not be listed ({problem}), so a failed run cannot be ruled out", False))
    else:
        failed, recovered = failed_runs(listed, day)
        covered = reaches_back(listed, day)
        out.append(("No workflow's latest run failed today (New York date)" + (f" (failed: {', '.join(failed)})" if failed else "")
                    + (f"; failed earlier but a later run succeeded: {', '.join(recovered)}" if recovered else "")
                    + ("" if covered else f"; not confirmed: the latest {LIMIT} workflow runs do not reach back to the start of the day"),
                    not failed and covered))
    return out


DESK_MISSES = "state/research_desk_misses.json"


def _desk(day: str, root: Path) -> tuple:
    """The research desk is a Claude cloud task, not a GitHub workflow. When its note is missing, the usual cause is the
    Claude account's usage limit (7 Dec 2026). A day recorded in DESK_MISSES with cause "usage-limit" is labelled as that
    and does not fail the heartbeat (Founder, 8 Dec 2026); anything else is still a miss."""
    if (root / "Research Desk" / f"Desk Note {day}.md").exists():
        return ("Research desk wrote today's note", True)
    misses, problem = _read(DESK_MISSES, root)
    rec = ((misses.get("days") or {}) if isinstance(misses.get("days"), dict) else {}).get(day)
    cause = rec.get("cause") if isinstance(rec, dict) else None
    if problem == UNREADABLE:
        return (f"Research desk wrote no note today, and {DESK_MISSES} is unreadable, so no cause can be taken from it", False)
    if cause == "usage-limit":
        return (f"Research desk wrote no note today: missed because the Claude account hit its usage limit ({DESK_MISSES}), "
                "not a broken task", None)
    if cause:
        return (f"Research desk wrote no note today (recorded cause: {cause}, {DESK_MISSES})", False)
    return ("Research desk wrote no note today. It is a Claude cloud task; the usual cause is the account's usage limit "
            "(as on 7 Dec 2026). Check the task's run history in the Claude app, and record a limit miss in "
            f"{DESK_MISSES} so it is labelled as one", False)


def _publish(text: str, root: Path) -> None:
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(text + "\n")
    Path(root / "heartbeat.md").write_text(text + "\n\nSee PLAYBOOK.md section 4 (fix a bug) and the workflow logs for the failing job.\n")


def _run(argv, root: Path, runner) -> int:
    from tools.scoreboard import HOLIDAYS      # imported here so a broken import is reported instead of killing the script
    day = argv[1] if len(argv) > 1 else session_day(datetime.now(NY))
    if datetime.fromisoformat(day).weekday() >= 5 or day in HOLIDAYS:
        print(f"{day}: market closed - nothing expected"); return 0
    res = checks(day, root, runner)
    icon = lambda ok: "❌" if ok is False else "⏸" if ok is None else "✅"  # noqa: E731
    text = "\n".join([f"## Heartbeat {day}"] + [f"- {icon(ok)} {t}" for t, ok in res])
    print(text)
    _publish(text, root)
    return 1 if any(ok is False for _, ok in res) else 0


def main(argv, root: Path = None, runner=None) -> int:
    root = root or ROOT
    try:
        return _run(argv, root, runner)
    except Exception as e:  # noqa: BLE001 - the workflow opens its Issue from heartbeat.md, so a crash must still write it
        text = ("## Heartbeat could not finish\n"
                f"- ❌ The heartbeat script itself failed ({type(e).__name__}: {str(e)[:200]}), so nothing was checked.")
        print(text)
        _publish(text, root)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
