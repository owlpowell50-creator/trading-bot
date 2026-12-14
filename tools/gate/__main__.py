"""python -m tools.gate seed | daily | show [STRATEGY] | gate KEY | compare KEY | shadow start KEY | shadow run | sync |
                   promote KEY APPROVAL_ID | reject KEY --why "..." | rollback BOT KEY --why "..." | note | verify"""
from __future__ import annotations

import argparse
import json
import sys

from . import decisions as DC, gate as G, registry as R, seed as S, shadow as SH, view as V


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tools.gate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed")
    sub.add_parser("daily")
    s = sub.add_parser("show")
    s.add_argument("strategy", nargs="?")
    g = sub.add_parser("gate")
    g.add_argument("key")
    g.add_argument("--against")
    cp = sub.add_parser("compare", help="report only: a version vs the live one on the same days (records nothing)")
    cp.add_argument("key")
    cp.add_argument("--against")
    sh = sub.add_parser("shadow")
    sh.add_argument("action", choices=["start", "run"])
    sh.add_argument("key", nargs="?")
    sub.add_parser("sync")
    p = sub.add_parser("promote")
    p.add_argument("key")
    p.add_argument("approval_id")
    rj = sub.add_parser("reject")
    rj.add_argument("key")
    rj.add_argument("--why", required=True)
    rj.add_argument("--by", default="owner")
    rb = sub.add_parser("rollback")
    rb.add_argument("bot", choices=list(R.BOTS))
    rb.add_argument("key")
    rb.add_argument("--why", required=True)
    sub.add_parser("note")
    sub.add_parser("verify")
    a = ap.parse_args(argv)
    if a.cmd == "seed":
        print(json.dumps(S.seed(), indent=1))
    elif a.cmd == "daily":
        out = S.daily()
        V.note()
        print(json.dumps(out, indent=1, default=str))
    elif a.cmd == "show":
        for s_ in ([a.strategy] if a.strategy else R.strategies()):
            for h in R.history(s_):
                print(f"{h['key']:34s} {h['stage']:28s} spec {h['spec']['spec_hash'][:10]}  shadow days {h['shadow_days']}")
    elif a.cmd == "gate":
        r = G.evaluate(a.key, a.against)
        d = r["data"]
        print(f"{r['id']}: {a.key} vs {d['incumbent']}: {'PASS' if d['passed'] else 'FAIL'}" +
              ("" if d["passed"] else f" ({', '.join(d['failed'])})"))
    elif a.cmd == "compare":
        from . import tracks as TR
        c, inc = R.spec(a.key), R.spec(a.against or R.incumbent(R.spec(a.key)["bot"], R.spec(a.key)["strategy"]))
        x = G.compare(TR.daily(c["track"], G.OOS[1]), TR.daily(inc["track"], G.OOS[1]), TR.daily({"provider": "cash"}, G.OOS[1]))
        x.pop("_x")
        print(f"REPORT ONLY (no gate record, no trial): {a.key} vs {inc['key']}, {x['first']} to {x['last']}, {x['days']} days")
        print(json.dumps(x, indent=1))
    elif a.cmd == "shadow":
        if a.action == "start":
            if not a.key:
                ap.error("shadow start needs a KEY")
            print(SH.start(a.key)["id"])
        else:
            print(json.dumps(SH.run(file_fn=lambda k: DC.file(k)), default=str))
    elif a.cmd == "sync":
        print(json.dumps(DC.sync(), indent=1))
    elif a.cmd == "promote":
        print(DC.promote(a.key, a.approval_id)["data"])
    elif a.cmd == "reject":
        print(DC.reject(a.key, a.why, a.by)["id"])
    elif a.cmd == "rollback":
        r = DC.rollback(a.bot, a.key, a.why)
        print(f"{r['id']}: {a.bot} rolled back to {a.key} (was {r['data']['replaced']})")
    elif a.cmd == "note":
        print(V.note())
    elif a.cmd == "verify":
        v = R.verify()
        print(json.dumps(v, indent=1))
        return 0 if v["ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
