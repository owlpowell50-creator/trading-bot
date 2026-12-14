"""python -m tools.pairs run | status | screen"""
from __future__ import annotations

import json
import sys


def main(argv) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "run":
        from . import note, study
        res = study.run()
        note.write(res)
        print(json.dumps(study.status(), indent=1))
        return 0
    if cmd == "status":
        from . import study
        print(json.dumps(study.status(), indent=1))
        return 0
    if cmd == "screen":
        from . import data as PD, screen as S, universe as U
        D = PD.load(U.symbols())
        q = S.build_screen(D, [p for p in U.PAIRS if p[0] in D["logp"] and p[1] in D["logp"]])
        for nm, r in q.items():
            print(nm, "QUALIFIED" if r["qualified"] else "-", {k: round(v, 3) if isinstance(v, float) else v
                                                                for k, v in r.items() if k in ("eg_p", "johansen_trace_r0", "half_life")})
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
