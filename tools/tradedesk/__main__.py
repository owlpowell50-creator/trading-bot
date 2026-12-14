"""python -m tools.tradedesk status | step [ROLE|all] [--no-safety] | verify | view | roles | act ... | signoff ..."""
from __future__ import annotations

import argparse
import json
import sys

from . import agents, queue as Q, roles as R, view


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tools.tradedesk", description=__doc__)
    sp = ap.add_subparsers(dest="cmd")
    sp.add_parser("status"); sp.add_parser("verify"); sp.add_parser("view"); sp.add_parser("roles")
    s = sp.add_parser("step"); s.add_argument("role", nargs="?", default="all", choices=["all", *R.ORDER])
    s.add_argument("--no-safety", action="store_true", help="auditor: skip the check_done safety run")
    a = sp.add_parser("act", help="a session acting in a role writes one event to that role's outbox")
    a.add_argument("role", choices=R.ORDER); a.add_argument("kind", choices=Q.KINDS)
    a.add_argument("--actor", required=True, help="who is acting: claude-1, claude-2, claude-3, a reviewer's name")
    a.add_argument("--type", choices=sorted(R.ROUTES)); a.add_argument("--ticket"); a.add_argument("--ref")
    a.add_argument("--subject", default=""); a.add_argument("--body", default="{}", help="JSON object")
    g = sp.add_parser("signoff"); g.add_argument("ticket"); g.add_argument("--actor", required=True); g.add_argument("--note", default="")
    x = ap.parse_args(argv)
    cmd = x.cmd or "status"
    if cmd == "roles":
        for r in R.ORDER:
            m = R.ROLES[r]
            print(f"{m['title']:<13} {m['holder']:<9} {m['job']}\n{'':23}writes state/desk/outbox/{r}.jsonl; opens "
                  f"{', '.join(m['opens'])}; never: {'; '.join(m['never'])}")
        return 0
    if cmd == "verify":
        p = Q.verify()
        print("desk queue OK: one writer per outbox, chains intact, every event passed its gates" if not p else "\n".join(p))
        return 1 if p else 0
    if cmd == "step":
        if x.role == "all":
            out = agents.run_all(run_safety=not x.no_safety)
        elif x.role == "auditor":
            out = {"auditor": agents.auditor(run_safety=not x.no_safety)}
        else:
            out = {x.role: agents.STEPS[x.role]()}
        st = Q.state()
        for r in out:
            print(f"{R.ROLES[r]['title']:<13} {st['reports'][r]['subject']}")
        view.write()
        return 0
    if cmd == "view":
        s = view.write()
        print(f"wrote {view.HTML_OUT.relative_to(R.ROOT)}, {view.NOTE_OUT.relative_to(R.ROOT)} "
              f"({s['counts']['open']} open tickets)")
        return 0
    try:
        if cmd == "act":
            ev = Q.post(x.role, x.kind, actor=x.actor, ticket=x.ticket, type=x.type, subject=x.subject,
                        body=json.loads(x.body), ref=x.ref)
            print(json.dumps(ev, indent=1)); view.write(); return 0
        if cmd == "signoff":
            ev = agents.signoff(x.ticket, x.actor, note=x.note)
            print(f"{x.ticket} signed off; opened {ev['ticket']} for the risk manager"); view.write(); return 0
    except Q.Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    s = view.build()
    for r in s["roles"]:
        lr = r["last_report"]
        print(f"{r['title']:<13} [{r['health']}] {r['doing']}\n{'':16}last: {lr['subject'] if lr else 'no run yet'}")
    print(f"\n{s['counts']['open']} open tickets; queue {'intact' if s['queue_ok'] else 'PROBLEMS'}")
    for t in s["open"]:
        print(f"  {t['id']} {t['type']:<12} {t['from']} -> {t['to']} [{t['status']}] {t['subject']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
