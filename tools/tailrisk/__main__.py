"""python -m tools.tailrisk run [--no-variant] | status | verify"""
from __future__ import annotations

import json
import sys


def main(argv) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "run":
        from . import build
        res = build.run(variant="--no-variant" not in argv)
        print(res["verdict"])
        for f in res["flags"]:
            print(" flag:", f)
        print("proposal:", json.dumps(res["proposal"]["weights"]), "|", res["proposal"]["path"]["why"])
        return 0
    if cmd == "status":
        from . import report
        try:
            res = json.loads(report.LATEST.read_text())
        except (OSError, ValueError):
            print("no run yet: python -m tools.tailrisk run")
            return 1
        print(res["generated"], res["protocol"], "|", res["verdict"])
        print("proposal at", res["proposal"]["as_of"], "|", res["proposal"]["path"]["why"])
        return 0
    if cmd == "verify":
        from . import registry
        probs = registry.verify()
        print("\n".join(probs) or "ok: protocol registered and unchanged, log chain intact")
        return 1 if probs else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
