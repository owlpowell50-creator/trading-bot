"""python -m tools.indexrebal <command>

  build        parse the committed wikitext into data/indexrebal/sp500_changes.csv
  ci           what the GitHub job runs; the stage is in state/indexrebal/ci_stage.txt (fetch | check | final | done)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "state" / "indexrebal" / "ci_stage.txt"


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "build":
        from . import wiki
        print(wiki.build())
        return 0
    if cmd == "ci":
        stage = STAGE.read_text().strip() if STAGE.exists() else "fetch"
        print("stage:", stage)
        if stage in ("fetch", "done"):      # done: the one evaluation has been recorded; a rerun would be a new protocol
            return 0
        from . import run
        return run.ci(stage)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
