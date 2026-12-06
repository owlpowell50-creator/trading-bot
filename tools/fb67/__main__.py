"""python -m tools.fb67 gate | evaluate | demo"""
from __future__ import annotations

import json
import sys


def demo() -> dict:
    """The full cycle on the NuScale development case, in the demo journal. The call is made today about 30 Sep 2025, so
    the journal records it as written long after its decision time: INVALID as a forecast, which is the guard working."""
    from tools.fb46.common import write_json
    from tools.fb66 import crossbot as X, research as R
    from tools.fb631 import strategy as ST
    from datetime import date
    from . import forecast as FC, evaluate as EV
    C = X.load_case63()
    cut = C["_decision_timestamp"]
    dz = R.dossier(str(C["cik"]), cut)
    ST.env_dir()
    ST.sessions()
    dec = ST.decide("cio-631", {k: v for k, v in C.items() if not k.startswith("_")}, quant=json.loads(X.QUANT_FROM.read_text())["cio-631"])
    r = FC.make(dec, dz, cut, ST.horizon_end(date.fromisoformat(C["date"])) + "T20:00:00Z", path=FC.DEMO, price_as_of=C["rows"][-1]["date"])
    ev = EV.evaluate(FC.DEMO)
    out = {"forecast": {k: r[k] for k in ("id", "recorded_at")} | {"valid": r["data"]["valid"], "problems": r["data"]["problems"],
                                                                     "outcome": r["data"]["outcome"]},
           "evaluation": ev, "label": "DEMONSTRATION on a development case: a historical dry run, never a prospective forecast"}
    write_json(FC.STATE / "demo" / "demo.json", out)
    return out


def main(argv) -> int:
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "gate":
        from . import gate as G
        r = G.write()
        print(json.dumps({k: r[k] for k in ("status", "met", "total", "blockers")}, indent=1))
        return 0
    if cmd == "evaluate":
        from tools.fb46.common import write_json
        from . import evaluate as EV, forecast as FC
        r = EV.evaluate(FC.JOURNAL)
        write_json(FC.STATE / "evaluation.json", r)
        print(json.dumps(r, indent=1, default=str))
        return 0
    if cmd == "demo":
        print(json.dumps(demo(), indent=1, default=str)[:3000])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
