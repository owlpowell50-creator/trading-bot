"""python -m tools.backlog status | verify | notes | post KIND [TICKET] --data FILE.json [--at ISO]"""
from __future__ import annotations

import argparse
import json
import sys

from . import ledger as L, notes as N


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tools.backlog", description=__doc__)
    sp = ap.add_subparsers(dest="cmd")
    sp.add_parser("status"); sp.add_parser("verify"); sp.add_parser("notes")
    p = sp.add_parser("post", help="append one event (the ledger's one writer only)")
    p.add_argument("kind", choices=L.KINDS); p.add_argument("ticket", nargs="?")
    p.add_argument("--data", required=True, help="JSON file, or - for stdin"); p.add_argument("--at")
    x = ap.parse_args(argv)
    cmd = x.cmd or "status"
    if cmd == "verify":
        probs = L.verify()
        print("backlog ledger OK: chain intact, one writer, tickets in the owner's order" if not probs else "\n".join(probs))
        return 1 if probs else 0
    if cmd == "notes":
        print(json.dumps(N.write(), indent=1)); return 0
    if cmd == "post":
        data = json.load(sys.stdin if x.data == "-" else open(x.data))
        try:
            ev = L.post(x.kind, x.ticket, data, at=x.at)
        except L.Refused as e:
            print(f"refused: {e}", file=sys.stderr); return 2
        print(f"#{ev['seq']} {ev['kind']} {ev['ticket'] or ''}"); return 0
    for t in L.tickets():
        r = t.get("report") or {}
        print(f"{t['id']} {t['title']:<32} {t['status']:<9} {('PR ' + str(r['pr'])) if r.get('pr') else '':<7}"
              f" evidence passed: {N._yesno(t)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
