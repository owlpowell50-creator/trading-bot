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
        from . import handoff, demos, graph, notes, dashboard
        print(handoff.write_all()); print(demos.build()); print(graph.build()); print(notes.build()); print(dashboard.write())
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
