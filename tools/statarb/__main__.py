"""python -m tools.statarb run | note | status | audit [metrics.py] | verify   (research only; never trades)

  run     the one registered experiment (tools/statarb/run.py) and the note
  note    rewrite the note from state/statarb/result.json
  status  the verdict and headline numbers of the last run
  audit   the risk scorecard's measures on the track (tools/risk/metrics.py, or a path to it)
  verify  the data files exist, the membership file is well formed, the result names a registered protocol
"""
from __future__ import annotations

import json
import sys

from . import report


def main(argv) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "run":
        from . import run as RN
        out = RN.run()
        if out.get("status") == "skipped":
            print(json.dumps(out, indent=1))
            return 0
        report.write(out)
        print(report.headline(out))
        return 0
    if cmd == "note":
        out = json.loads(report.RESULT.read_text())
        report.write(out)
        print("note written:", report.NOTE)
        return 0
    if cmd == "status":
        if not report.RESULT.exists():
            print("no run yet")
            return 0
        print(report.headline(json.loads(report.RESULT.read_text())))
        return 0
    if cmd == "audit":
        from . import audit
        out = audit.scorecard(argv[1] if len(argv) > 1 else None, argv[2] if len(argv) > 2 else "")
        report.write(json.loads(report.RESULT.read_text()))
        print(json.dumps({k: out[k] for k in ("beta_alpha", "drawdown")}, indent=1, default=str))
        return 0
    if cmd == "verify":
        probs = report.verify()
        print("ok" if not probs else "\n".join(probs))
        return 1 if probs else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
