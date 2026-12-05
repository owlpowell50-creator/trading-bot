"""Command line for Financial Brain 63.0. See tools/fb63/__init__.py."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m tools.fb63")
    sp = ap.add_subparsers(dest="cmd", required=True)
    for c in ("snapshot", "outcome", "decide", "simulate", "audit", "verify", "probe"):
        sp.add_parser(c)
    a = sp.add_parser("report"); a.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "snapshot":
        from . import fetch
        return fetch.snapshot()
    if args.cmd == "probe":
        from . import fetch
        return fetch.probe_news()
    if args.cmd == "outcome":
        from . import fetch
        return fetch.outcome()
    if args.cmd == "decide":
        from . import decide
        return decide.main()
    if args.cmd == "simulate":
        from . import simulate
        return simulate.main()
    if args.cmd == "audit":
        from . import audit
        return audit.main()
    if args.cmd == "verify":
        from . import decide
        ok, why = decide.verify_decision()
        print(("OK " if ok else "FAILED ") + why)
        return 0 if ok else 1
    if args.cmd == "report":
        from . import report
        return report.main(Path(args.out))


if __name__ == "__main__":
    sys.exit(main())
