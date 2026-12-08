"""
python -m tools.fb71 <command>

  start                 measure the starting capabilities (Phase 1) -> state/fb71/start.json
  run [N]               one bounded research-loop run from the approved queue (N = investigation budget)
  ask "question"        answer a hard question from computed evidence
  idea "text"           critique an idea: defects, duplicates, originality
  tests                 run every registered mechanism test without recording (read-only check)
  bench dev|heldout     the frozen reasoning benchmark (held-out runs once; a second run is refused)
  handoffs              BOT 1 intake, BOT 3 test specifications, data requests
  demos | graph | notes | dashboard
  all                   handoffs, demos, graph, notes, dashboard (no loop run, no benchmark)
  lessons               harvest new failures into lessons and show the registry's lessons by kind (FB71.1)
  challenge | causal    run any registered challenge or causal chain not yet run (the loop does this too)
  calibration           stated probabilities, out-of-time calibration, forward journal
  lab TICKER            the ten-perspective research lab on one company
  proposals             formal research proposals for BOT 3
  sealed commit|freeze|run   the independent assessment harness (see tools/fb71/sealed.py)
  fb72review            the review of BOT 3's FB72 packages (run once by the loop; this shows the result)
  verify                registry chain, frozen benchmark, policy self-check
"""
from __future__ import annotations

import json
import sys


def main(argv):
    cmd = argv[0] if argv else "verify"
    if cmd == "start":
        from . import start
        print(json.dumps(start.measure(), indent=1, default=str)[:4000])
    elif cmd == "run":
        from . import loop
        r = loop.run(int(argv[1]) if len(argv) > 1 else None)
        print(json.dumps({k: r[k] for k in ("stopped", "used", "registry")}, indent=1))
        for d in r["investigations"]:
            print(f"{d['id']} {d['kind']}: {str(d['conclusion'])[:200]}")
    elif cmd == "ask":
        from . import qa
        a = qa.answer(" ".join(argv[1:]))
        print(json.dumps({k: v for k, v in a.items() if k != "evidence"}, indent=1, default=str)[:6000])
    elif cmd == "idea":
        from . import qa
        print(json.dumps(qa.idea("Idea: " + " ".join(argv[1:])), indent=1, default=str))
    elif cmd == "tests":
        from . import mechanisms as MT
        for t in MT.TESTS:
            r = MT.run(t)
            print(t, r["verdict"], {k: v for k, v in r["result"].items() if isinstance(v, (int, float)) and not isinstance(v, bool)})
    elif cmd == "bench":
        from . import benchrun
        split = argv[1] if len(argv) > 1 else "dev"
        for s, r in benchrun.run(split).items():
            print(s, split, r["mean_score"], r["by_kind"], f"{r['items_fully_passed']}/{r['items']}")
    elif cmd == "handoffs":
        from . import handoff
        print(handoff.write_all())
    elif cmd in ("demos", "graph", "notes", "dashboard"):
        mod = __import__(f"tools.fb71.{cmd}", fromlist=["x"])
        print(getattr(mod, "write" if cmd == "dashboard" else "build")())
    elif cmd == "all":
        from . import handoff, demos, graph, notes, dashboard, calibration, proposals, lessons
        from .registry import Registry
        print(lessons.harvest(Registry())); print(handoff.write_all()); print(calibration.build()); print(proposals.build())
        print(demos.build()); print(graph.build()); print(notes.build()); print(dashboard.write())
    elif cmd == "lessons":
        from . import lessons
        from .registry import Registry
        r = Registry()
        print(lessons.harvest(r)); print(json.dumps(lessons.summary(r), indent=1))
    elif cmd in ("challenge", "causal"):
        from . import loop
        r = loop.run(None)
        print(r["stopped"]); [print(d["id"], d["kind"], str(d["conclusion"])[:200]) for d in r["investigations"]]
    elif cmd == "calibration":
        from . import calibration
        print(json.dumps(calibration.build(), indent=1))
    elif cmd == "lab":
        from . import perspectives
        from .registry import Registry
        o = perspectives.lab(argv[1].upper(), Registry())
        print(o["label"]); print(o["reading"])
        for k, v in o["perspectives"].items():
            print(f"  {k}: {v['stance']}: {v['claim'][:160]}")
    elif cmd == "proposals":
        from . import proposals
        print(proposals.build())
    elif cmd == "sealed":
        from . import sealed
        sub = argv[1] if len(argv) > 1 else ""
        if sub == "commit":
            a = dict(zip(argv[2::2], argv[3::2]))
            print(sealed.commit(a["--sha"], a.get("--key-sha", ""), a["--by"]))
        elif sub == "freeze":
            print(json.dumps(sealed.freeze(argv[2]), indent=1)[:1500])
        elif sub == "run":
            print(sealed.run(argv[2], argv[3]))
        else:
            print(sealed.__doc__)
    elif cmd == "fb72review":
        from pathlib import Path
        p = Path(__file__).resolve().parents[2] / "state" / "fb71" / "fb72_review.json"
        if not p.exists():
            print("not run yet: fetch claude-3/fb72 (see tools/fb71/fb72review.py) and run the loop")
        else:
            d = json.loads(p.read_text())
            print(f"{d['reviewed_commit'][:7]}: {len(d['holds'])} of {len(d['checks'])} checks hold; not holding: {d['does_not_hold']}; could not run: {d['could_not_run']}")
            for c, r in d["checks"].items():
                print(f"  {c} {r['verdict']} (p {r['p']}): {r['name'][:110]}")
    elif cmd == "verify":
        from . import bench, policy
        from .registry import Registry
        out = {"registry": Registry().verify(), "benchmark_frozen": bench.check_frozen(), "policy": {k: policy.describe()[k] for k in ("version", "scheduler")}}
        print(json.dumps(out, indent=1))
        if not (out["registry"]["intact"] and out["benchmark_frozen"]):
            sys.exit(1)
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main(sys.argv[1:])
