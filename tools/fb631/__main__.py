"""python -m tools.fb631 <stage>: freeze | check | strategy | strategy2 | diagnose | snapshot | decide | decide-one CASE [OUT] | outcome | simulate | audit | stage"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import cohort as CO


def main(argv) -> int:
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "freeze":
        return CO.freeze()
    if cmd == "check":
        print(json.dumps(CO.check_protocol(), indent=1))
        return 0
    if cmd == "strategy":
        CO.require_protocol()
        from . import backtest
        return backtest.run()
    if cmd == "strategy2":
        from . import diagnose
        return diagnose.strategy2()
    if cmd == "diagnose":
        from . import diagnose
        return diagnose.run()
    if cmd == "snapshot":
        from . import collect
        return collect.snapshot_all()
    if cmd == "decide":
        return CO.decide_all()
    if cmd == "decide-one":
        return CO.decide_one(argv[2], Path(argv[3]) if len(argv) > 3 else None)
    if cmd == "outcome":
        from . import collect
        return collect.outcome_all()
    if cmd == "simulate":
        from . import collect
        return collect.simulate_all()
    if cmd == "audit":
        from . import audit
        return audit.run_all("--no-reproduce" not in argv)
    if cmd == "stage":
        return main([argv[0], CO.STAGE.read_text().split()[0]])
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
