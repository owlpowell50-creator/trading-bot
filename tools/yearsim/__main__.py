"""python -m tools.yearsim run | daytrade --start D --end D | verify | status"""
from __future__ import annotations

import argparse
import json
import sys


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m tools.yearsim", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="replay the year, score every decision, record proposed lessons, write the note")
    d = sub.add_parser("daytrade", help="replay the day trader's year on real 5-minute bars (GitHub only: needs data keys)")
    d.add_argument("--start", default="2025-12-09")
    d.add_argument("--end", default="2026-12-08")
    sub.add_parser("verify", help="check the lessons log's hash chain")
    sub.add_parser("status", help="print the saved headline")
    a = ap.parse_args(argv)
    if a.cmd == "daytrade":
        from . import daytrade as DT
        st = DT.run(a.start, a.end)
        print(json.dumps(DT.summary(st), indent=1))
        return 0
    from . import report as R
    if a.cmd == "run":
        doc = R.run_all()
        print(R.headline(doc))
        return 0
    if a.cmd == "verify":
        ok, msg = R.verify()
        print(msg)
        return 0 if ok else 1
    if a.cmd == "status":
        doc = R.load()
        print(R.headline(doc) if doc else "no run yet: python -m tools.yearsim run")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
