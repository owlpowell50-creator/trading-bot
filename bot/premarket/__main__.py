"""python -m bot.premarket run [--offline] [--date YYYY-MM-DD] | show | selftest"""
from __future__ import annotations

import json
import os
import sys
from datetime import date
from pathlib import Path

from . import brief as B, report as R


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0] if a else "run"
    day = None
    if "--date" in a:
        day = date.fromisoformat(a[a.index("--date") + 1])
    if cmd == "run":
        b = B.build(day=day, offline="--offline" in a)
        tmp = os.environ.get("RUNNER_TEMP")
        paths = R.write(b, Path(tmp) if tmp else None)
        print(f"pre-market briefing {b['date']}: {b['headline']}")
        for p in b["problems"]:
            print(f"  problem: {p}")
        print("wrote: " + ", ".join(str(p) for p in paths))
        return 0
    if cmd == "show":
        p = R.STATE / "latest.json"
        if not p.exists():
            print("no briefing yet"); return 1
        print(json.dumps(json.loads(p.read_text())["home"], indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
