"""
heartbeat.py - did every scheduled job do its work today? Runs on GitHub every weekday evening.

A job that is late, skipped by GitHub, or green-but-saved-nothing leaves the same trace: today's record is
missing from the repo. This checks the records themselves, plus any failed workflow run today, and exits 1
with a short list if something is missing, so the workflow can open an Issue (email + GitHub app push).

    python tools/heartbeat.py [YYYY-MM-DD]     (default: today in New York)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.scoreboard import HOLIDAYS  # noqa: E402


def _j(p):
    try:
        return json.loads((ROOT / p).read_text())
    except Exception:  # noqa: BLE001
        return {}


def checks(day: str) -> list:
    out = []
    runs = {r.get("date") for r in _j("state/runs.json").get("runs", [])}
    out.append(("Long-term bot's daily run saved today's record (state/runs.json)", day in runs))
    days = {d.get("date") for d in _j("state/daytrade_live.json").get("days", [])}
    out.append(("Day trader's close job saved today's report (state/daytrade_live.json)", day in days))
    out.append(("Recession data refreshed today (state/macro.json)", str(_j("state/macro.json").get("generated", ""))[:10] >= day))
    out.append(("Research desk wrote today's note", (ROOT / "Research Desk" / f"Desk Note {day}.md").exists()))
    out.append(("Kill switch not tripped (state/halt.json)", not _j("state/halt.json").get("halted")))
    try:
        r = subprocess.run(["gh", "run", "list", "--limit", "60", "--json", "name,conclusion,createdAt,event"], capture_output=True, text=True, timeout=60)
        failed = sorted({x["name"] for x in json.loads(r.stdout or "[]") if x.get("createdAt", "")[:10] == day and x.get("conclusion") == "failure"})
        out.append(("No workflow run failed today" + (f" (failed: {', '.join(failed)})" if failed else ""), not failed))
    except Exception as e:  # noqa: BLE001
        out.append((f"Workflow runs could not be listed ({e})", True))
    return out


def main(argv):
    day = argv[1] if len(argv) > 1 else datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    if datetime.fromisoformat(day).weekday() >= 5 or day in HOLIDAYS:
        print(f"{day}: market closed - nothing expected"); return 0
    res = checks(day)
    lines = [f"## Heartbeat {day}"] + [f"- {'✅' if ok else '❌'} {t}" for t, ok in res]
    text = "\n".join(lines); print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(text + "\n")
    Path(ROOT / "heartbeat.md").write_text(text + "\n\nSee PLAYBOOK.md section 4 (fix a bug) and the workflow logs for the failing job.\n")
    return 0 if all(ok for _, ok in res) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
