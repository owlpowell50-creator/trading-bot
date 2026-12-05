"""Command line for Financial Brain 46.0. See tools/fb46/__init__.py."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .common import OUT, ROOT, write_json


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m tools.fb46")
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("audit"); a.add_argument("--vault"); a.add_argument("--save", action="store_true")
    sp.add_parser("dataq")
    sp.add_parser("crosscheck")
    a = sp.add_parser("gate"); a.add_argument("order", help="JSON order")
    a = sp.add_parser("kill"); a.add_argument("action", choices=["status", "check", "trip", "recover"]); a.add_argument("reason", nargs="?", default="")
    a.add_argument("--confirm", action="store_true"); a.add_argument("--by", default="owner")
    sp.add_parser("lab")
    sp.add_parser("leaderboard")
    sp.add_parser("jobs")
    a = sp.add_parser("cio"); a.add_argument("symbol")
    sp.add_parser("qa")
    a = sp.add_parser("report"); a.add_argument("--out", required=True); a.add_argument("--vault")
    args = ap.parse_args(argv)

    if args.cmd == "audit":
        from . import health as H
        jb = H.job_registry()
        comps = H.components(Path(args.vault) if args.vault else None, jb)
        for c in comps:
            print(f"{c['status']:15s} {c['component']}: {c['detail'][:200]}")
        if args.save:
            write_json(OUT / "health.json", {"components": comps, "jobs": jb})
    elif args.cmd == "dataq":
        from . import dataq as Q
        r = Q.run()
        print(json.dumps({"counts": r["counts"], "stale": r["stale_symbols"], "proxy_divergence": r["proxy_divergence"],
                          "failing": [s for s in r["series"] if s["status"] == "FAIL"]}, indent=1))
    elif args.cmd == "crosscheck":
        from . import dataq as Q
        from bot.news import sources as S
        syms = ["SPY", "QQQ", "VNQ", "PDBC", "SGOV", "IEF", "GLD"]
        rows = S.alpaca_bars(S.alpaca(), syms, (date.today() - timedelta(days=120)).isoformat())
        res = Q.crosscheck({k: [(x[0], x[1]) for x in v] for k, v in rows.items()})
        write_json(OUT / "crosscheck.json", {"checked": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                             "sources": "Yahoo (repo files) vs Alpaca SIP adjusted daily bars", "results": res})
        print(json.dumps(res, indent=1))
    elif args.cmd == "gate":
        from . import cro, dataq as Q
        print(json.dumps(cro.gate(json.loads(args.order), data_report=Q.run()), indent=1))
    elif args.cmd == "kill":
        from . import cro
        if args.action == "status":
            print(json.dumps(cro.kill_status(), indent=1))
        elif args.action == "check":
            t = cro.auto_triggers()
            print(json.dumps({"triggers": t}, indent=1))
            if t:
                print(json.dumps(cro.trip("; ".join(t), "CRO automatic check"), indent=1))
                sys.exit(2)
        elif args.action == "trip":
            print(json.dumps(cro.trip(args.reason or "manual stop", args.by), indent=1))
        else:
            print(json.dumps(cro.recover(args.reason, args.by, args.confirm), indent=1))
    elif args.cmd == "lab":
        from . import lab as L
        print(json.dumps({"registry": [{k: v for k, v in r.items() if k != "gates"} for r in L.registry()],
                          "example": {k: v for k, v in L.validate_example().items() if k in ("verdict", "reasons")}}, indent=1, default=str))
    elif args.cmd == "leaderboard":
        from . import leaderboard as LB
        print(json.dumps(LB.leaderboard(), indent=1, default=str))
    elif args.cmd == "jobs":
        from . import health as H
        for j in H.job_registry()["jobs"]:
            print(f"{j['id']} {j['status']:14s} {j['name']} | {j['last_run']} | next {j['next_run_utc']} | owner {j['owner']}")
    elif args.cmd == "cio":
        from . import cio
        out = cio.run(args.symbol)
        print(json.dumps({"decision": out["decision"], "risk": out["risk_review"]["payload"]["decision"],
                          "hash": out["journal_entry"]["hash"]}, indent=1, default=str))
    elif args.cmd == "qa":
        from . import qa
        print(json.dumps(qa.run(), indent=1, default=str))
    elif args.cmd == "report":
        from . import report
        report.build(Path(args.out), Path(args.vault) if args.vault else None)


if __name__ == "__main__":
    main()
