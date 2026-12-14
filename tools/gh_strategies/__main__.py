"""python -m tools.gh_strategies [run|status]: the GitHub strategies check (research only, never trades)."""
import json
import sys

from . import analysis


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "run":
        print(analysis.summary(analysis.main()))
    elif cmd == "status":
        if not analysis.OUT.exists():
            print("no results yet: python -m tools.gh_strategies run")
            return 1
        print(analysis.summary(json.loads(analysis.OUT.read_text())))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
