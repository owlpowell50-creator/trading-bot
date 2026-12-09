"""python -m tools.h051 analyse | shadow | verify | selftest"""
from __future__ import annotations

import sys


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "verify"
    if cmd == "shadow":
        from tools.h051 import core, shadow
        for r in shadow.run(core.load()):
            print(r["kind"], r["applies_to"], r.get("signal", r.get("strategy_returns")))
        ok, msg = shadow.verify()
        print(msg)
        return 0 if ok else 1
    if cmd == "verify":
        from tools.h051 import shadow
        ok, msg = shadow.verify()
        print(msg)
        return 0 if ok else 1
    if cmd == "analyse":
        from tools.h051 import analysis
        analysis.main()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
