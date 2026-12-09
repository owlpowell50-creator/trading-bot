"""python -m tools.autopsy run | status | query [SQL] | precheck "idea" | verify"""
from __future__ import annotations

import argparse
import json
import sys

from tools.autopsy import core as A
from tools.autopsy import report as R


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m tools.autopsy", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="autopsy the day trader's one-year replay, append to the failure log, write the note")
    sub.add_parser("status", help="summary of the last run")
    q = sub.add_parser("query", help="SQL over the failure log (tables: failures, proposals)")
    q.add_argument("sql", nargs="?", default=A.DEFAULT_SQL)
    c = sub.add_parser("precheck", help="before writing a strategy: what the ledger and failure log already say")
    c.add_argument("idea")
    sub.add_parser("verify", help="check the failure log's hash chain")
    a = p.parse_args(argv)
    if a.cmd == "run":
        doc = A.run(write=True)
        R.write_note(doc)
        print(f"{doc['trades']} trades, {doc['losers']} losers; {doc['log']['added']} new log records; "
              f"proposals: {doc['log']['proposals'] or 'none'}; note: {R.NOTE.name}")
    elif a.cmd == "status":
        if not A.RESULT.exists():
            print("not run yet: python -m tools.autopsy run"); return 1
        d = json.loads(A.RESULT.read_text())
        print(f"{d['strategy']} {d['window'][0]}..{d['window'][1]}: {d['trades']} trades, {d['losers']} losers, avg {d['avg_r']:+.3f}R")
        for t in d["tags"]:
            print(f"  {t['tag']:<17} n={t['n_tagged']:<4} {t['avg_r_tagged']:+.3f}R vs {t['avg_r_untagged']:+.3f}R  "
                  f"Holm p={t['p_holm']:.2f}  {'CANDIDATE' if t['candidate'] else '-'}")
    elif a.cmd == "query":
        cols, rows = A.query(a.sql)
        print(" | ".join(cols))
        for r in rows:
            print(" | ".join(str(x) for x in r))
    elif a.cmd == "precheck":
        r = A.precheck(a.idea)
        print(r["verdict"])
        for m in r["ledger"][:8]:
            print(f"  ledger {m['id']} [{m['status']}] {m['idea'][:90]}  (shared: {', '.join(m['overlap'])})")
        for m in r["failure_log"]:
            print(f"  failure log {m['id']} [{m['status']}] {m['proposal']}")
    elif a.cmd == "verify":
        ok, msg = A.verify()
        print(msg)
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
