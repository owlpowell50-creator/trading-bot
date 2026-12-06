"""python -m tools.fb66 contracts | dossier COMPANY AS_OF [--save] | crossbot [--save] | dashboard"""
from __future__ import annotations

import json
import sys


def main(argv) -> int:
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "contracts":
        from . import contracts as K
        r = K.check_all(save=True)
        for c, x in r["contracts"].items():
            print(f"{c} {r['summary'][c]:7} {x['name']}: " + "; ".join(f"{s['source']} {'ok' if s['ok'] else 'FAIL'} ({s['checked']})" for s in x["sources"]))
        return 0 if all(v == "PASS" for v in r["summary"].values()) else 1
    if cmd == "dossier" and len(argv) >= 4:
        from . import research as R
        d = R.dossier(argv[2], argv[3], save="--save" in argv)
        print(json.dumps(d, indent=1, default=str))
        return 0 if (d.get("identity") or {}).get("status", "").startswith("RESOLVED") else 1
    if cmd == "crossbot":
        from . import crossbot as X
        r = X.run(save="--save" in argv)
        print(json.dumps(r["summary"], indent=1))
        return 0 if r["summary"]["result"] in ("PASS", "PASS WITH BLOCKERS") else 1
    if cmd == "dashboard":
        from . import dashboard as D
        print(json.dumps(D.write(), indent=1, default=str)[:4000])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
