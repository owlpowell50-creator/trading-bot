"""python -m tools.loop <command>

  cycle [N]                 one loop cycle: N new ideas (default 2), post-mortems, patches, portfolio, report
  status                    the memory counts and the scoreboard, from the files (no test runs)
  library                   the strategy library (the full catalogue, with grade and family)
  hunt status|shortlist|sources|watch|note|verify   the strategy hunt (watch = arXiv, GitHub only): counts, the frozen top-20, sources checked,
                            the Strategy Library note, the hunt logs' hash chains
  memory build|counts|check "idea"|patterns
  english "rule"            read a plain-English rule and say back how it was read (nothing is coded yet)
  confirm E-xxxxxxxx --by "the owner's words, with the date"     code a rule the owner confirmed
  overfit [--draws N] [--only a,b] [--workers N]   the overfitting audit (noise, holdout once, tries, PBO, regime
                            change): state/loop/overfit.json, the note and the dashboard's Overfitting check panel
  overfit show|looks|verify the verdicts, the holdout look log, its hash chain
  risk                      the locked risk limits, where each lives, and the drift check
  verify                    the memory log's hash chain and the risk lock (exit 1 on any problem)
  foundations [--show]      error bars, autocorrelation, volatility drag, fat tails and Kelly for every tested strategy,
                            core@v1 and SPY (state/loop/foundations.json, note, dashboard card); --show prints the table
"""
from __future__ import annotations

import json
import sys


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "cycle":
        from . import cycle
        rep = cycle.run(int(rest[0]) if rest else cycle.MAX_NEW)
        print(json.dumps({k: rep[k] if not isinstance(rep.get(k), list) else len(rep[k]) for k in
                          ("started", "finished", "tested", "killed", "patched", "survivors", "skipped", "errors")}, indent=1))
        for e in rep["errors"]:
            print("ERROR", e["idea"], e["error"])
        return 1 if rep.get("stopped") or rep["errors"] else 0
    if cmd == "status":
        from . import cycle, memory as M
        M.build()
        for f, r in sorted(cycle.latest_versions().items()):
            print(f"{f:28} v{r['version']}  {r['verdict']:22}  {r['reason'][:90]}")
        print(json.dumps(M.counts(M.connect())["loop"]))
        return 0
    if cmd == "library":
        from . import library
        for e in sorted(library.full(), key=lambda e: (e["family"], e["grade"], e["id"])):
            print(f"{e['id']:30} {e['family']:15} {e['grade']}  {e['status'][:40]:40} {e['name']}")
        return 0
    if cmd == "hunt":
        from . import hunt, memory as M
        sub = rest[0] if rest else "status"
        con = M.connect() if M.DB.exists() else None
        if sub == "shortlist":
            fz = hunt.frozen()
            for r in (fz or {}).get("shortlist", []):
                print(f"{r['rank']:2} {r['id']:30} {r['grade']} {r['score']['total']:2} {r['module'] or '-':18} {r['why'][:80]}")
            if not fz:
                print("no frozen shortlist yet (hunt.freeze() writes state/loop/hunt_shortlist.json)")
        elif sub == "sources":
            for s_ in hunt.sources():
                print(f"{s_['ideas']:3}  {s_['kind']:16} {s_['name']}")
        elif sub == "watch":
            print(json.dumps(hunt.watch(), indent=1))
        elif sub == "note":
            print(hunt.note(con))
        elif sub == "verify":
            v = hunt.verify()
            print(json.dumps(v, indent=1))
            return 0 if all(x["ok"] for x in v.values()) else 1
        else:
            print(json.dumps({k: v for k, v in hunt.counts(con).items() if k != "by_family_grade"}, indent=1))
        return 0
    if cmd == "memory":
        from . import memory as M
        sub = rest[0] if rest else "counts"
        if sub == "build":
            print(json.dumps(M.build(), indent=1, default=str))
        elif sub == "check":
            print(json.dumps(M.check(" ".join(rest[1:])), indent=1))
        elif sub == "patterns":
            print(json.dumps(M.patterns(), indent=1))
        else:
            print(json.dumps(M.counts(M.connect()), indent=1, default=str))
        return 0
    if cmd == "english":
        from . import english as E
        try:
            r = E.request(" ".join(rest))
        except E.NotUnderstood as e:
            print("NOT UNDERSTOOD:", e)
            return 2
        print(r["request_id"], "AWAITING CONFIRMATION\n" + r["restatement"])
        return 0
    if cmd == "confirm":
        from . import english as E
        if "--by" not in rest:
            print("confirm needs --by \"the owner's words, with the date\"")
            return 2
        i = rest.index("--by")
        print(json.dumps(E.confirm(rest[0], " ".join(rest[i + 1:])), indent=1))
        return 0
    if cmd == "overfit":
        from . import overfit as OF
        sub = rest[0] if rest and not rest[0].startswith("--") else "run"
        if sub == "verify":
            v = OF.verify()
            print(json.dumps(v, indent=1))
            return 0 if v["ok"] else 1
        if sub == "looks":
            for x in OF.looks():
                print(f"{x['family']:28} look {x['look_number']}  v{x['version'] or '-'}  {x['at']}{'' if x['time_known'] else ' (latest possible time)'}"
                      f"  {'formal' if x['formal'] else 'informal'}  {x['by']}")
            return 0
        if sub == "show":
            d = OF.load_out() or {}
            for f, r in sorted((d.get("strategies") or {}).items()):
                print(f"{f:28} v{r.get('version') or '-'}  {r['verdict']}")
            return 0
        opt = lambda k, dflt: rest[rest.index(k) + 1] if k in rest else dflt
        out = OF.run(int(opt("--draws", OF.DRAWS)), [x for x in opt("--only", "").split(",") if x] or None,
                     int(opt("--workers", 0)) or None)
        from . import cycle, dashboard
        try:
            st = json.loads(cycle.STATUS.read_text())
        except (OSError, ValueError):
            st = {}
        st["overfit"] = OF.status_summary(out)
        cycle.STATUS.write_text(json.dumps(st, indent=1, default=str) + "\n")
        dashboard.write(st)
        for f, r in sorted(out["strategies"].items()):
            print(f"{f:28} v{r.get('version') or '-'}  {r['verdict']}")
        print(json.dumps({k: out["loop_wide"].get(k) for k in ("rules", "winner", "winner_sharpe", "bar_global")}, default=str))
        return 0
    if cmd == "risk":
        from bot import risk_lock as RL
        for k, v in RL.LIMITS.items():
            print(f"{k:30} {v!s:14} {RL.SOURCES[k]}")
        p = RL.verify()
        print("drift check:", "ok" if not p else "; ".join(p))
        return 1 if p else 0
    if cmd == "foundations":
        from . import foundations as QF
        if "--show" in rest:
            print(QF.show())
            return 0
        data = QF.build()
        QF.save(data)
        from . import dashboard, report
        try:
            dashboard.write(json.loads(report.STATUS.read_text()))
        except (OSError, ValueError) as e:
            print("dashboard not rewritten:", e)
        print(QF.show(data))
        return 0
    if cmd == "verify":
        from bot import risk_lock as RL
        from . import memory as M
        v, p = M.verify(), RL.verify()
        print("memory log:", v)
        print("risk lock:", p or "ok")
        return 0 if v["ok"] and not p else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
