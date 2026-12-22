"""python -m tools.golive status | check | drill | weekly [YYYY-MM-DD] | package | propose | dashboard | verify | pass-marks
                         | explain BOT YYYY-MM-DD "what happened" --by NAME
                         | expect BOT VERSION --unit U --mean X --sd Y --worst-dd Z --cost-bp C --source "..." --by NAME
"""
from __future__ import annotations

import argparse
import sys
from datetime import date

from . import approvals as A
from . import check as CK
from . import core as C
from . import dashboard as D
from . import drill as DR
from . import package as P
from . import records as RC
from . import weekly as W


def _check(today=None) -> dict:
    st = CK.build(today=today)
    CK.write(st)
    D.write(st)
    return st


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tools.golive")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("status", "check", "drill", "package", "propose", "dashboard", "verify", "pass-marks"):
        sub.add_parser(c)
    w = sub.add_parser("weekly"); w.add_argument("day", nargs="?")
    e = sub.add_parser("explain"); e.add_argument("bot"); e.add_argument("day"); e.add_argument("what"); e.add_argument("--by", required=True)
    x = sub.add_parser("expect"); x.add_argument("bot"); x.add_argument("version")
    for k in ("--unit", "--source", "--by"):
        x.add_argument(k, required=True)
    for k in ("--mean", "--sd", "--worst-dd", "--cost-bp"):
        x.add_argument(k, type=float, required=True)
    a = ap.parse_args(argv)

    if a.cmd in ("status", "check", "dashboard"):
        st = _check()
        for tr in st["tracks"]:
            print(f"{tr['bot']:<11} {tr.get('version') or '-':<16} {tr['verdict']}")
            for c in tr["criteria"]:
                print(f"   {D.ICON[c['status']]} {c['id']} {c['name']}: {c['status']} {c['progress']}")
        print(f"thresholds approved: {st['thresholds_all_approved']}; earliest decision {st['earliest_review']['review_on']}")
        return 0
    if a.cmd == "drill":
        return DR.main()
    if a.cmd == "weekly":
        rep = W.build(today=a.day or date.today().isoformat())
        md, js = W.write(rep)
        print(f"wrote {md.relative_to(C.ROOT)} and {js.relative_to(C.ROOT)}")
        return 0
    if a.cmd == "package":
        st = _check()
        out = P.build(st)
        print(out or "no track is READY: nothing to package (the check keeps running)")
        return 0
    if a.cmd == "propose":
        for r in A.propose():
            print(r)
        _check()
        return 0
    if a.cmd == "pass-marks":                 # read-only: the marks the owner's one-run approval still has to record
        print("\n".join(A.pass_marks_left()))
        return 0
    if a.cmd == "verify":
        v = RC.verify()
        print(v or "no go-live logs yet")
        return 0 if all(x["ok"] for x in v.values()) else 1
    if a.cmd == "explain":
        print(RC.explain(a.bot, a.day, a.what, a.by)["id"])
        return 0
    if a.cmd == "expect":
        print(RC.freeze_expectation(a.bot, a.version, a.unit, a.mean, a.sd, a.worst_dd, a.cost_bp, a.source, a.by)["id"])
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
