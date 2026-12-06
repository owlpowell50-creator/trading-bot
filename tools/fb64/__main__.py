"""python -m tools.fb64 status | freeze | run A|B | freeze-eval | stage (pilot | evaluate | reaudit) | strip | report | improve | note"""
from __future__ import annotations

import hashlib
import json
import sys


def main(argv) -> int:
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "status":
        from . import status631 as S
        r = S.write()
        for i in r["issues"]:
            print(f"{i['status']:34} {i['issue']}")
        return 0
    if cmd == "freeze":
        from . import protocol as PR
        PR.seed_registry()
        b = PR.freeze()
        print(f"{PR.ID} frozen: config {b['config_sha256']}, commit {b['code_commit_at_freeze']}")
        return 0
    if cmd == "freeze-eval":
        from . import protocol as PR
        c = PR.check()
        if not c["ok"]:
            print(json.dumps(c, indent=1))
            return 1
        from . import report as RP
        PR.register("evaluation_config_frozen", {"cohort": "B", "protocol_check": c, "code_sha256": PR.code_hashes(),
                                                 "analysis_code": {f: hashlib.sha256((PR.ROOT / f).read_bytes()).hexdigest()
                                                                   for f in ("tools/fb64/report.py", "tools/fb64/improve.py", "tools/fb66/audit631.py",
                                                                             "tools/fb66/research.py")},
                                                 "analysis": "H-FB64-1 and the phase 8-9 reports as tools/fb64/report.py computes them at this hash",
                                                 "note": " ".join(argv[2:]) or "after the cohort A pilot"})
        print("evaluation configuration frozen for cohort B")
        return 0
    if cmd in ("run", "stage"):
        from . import pipeline as PL
        PL.env()
        if cmd == "stage":
            stage = (PL.PR.DATA / "STAGE").read_text().split()[0]
            if stage == "reaudit":
                from . import reaudit as RA
                print(json.dumps(RA.run(), indent=1, default=str))
                return 0
            cohort = {"pilot": "A", "evaluate": "B"}[stage]
        else:
            cohort = argv[2]
        r = PL.run(cohort)
        print(json.dumps({k: v for k, v in r.items() if k != "selection"}, indent=1, default=str))
        return 0
    if cmd == "strip":
        from . import pipeline as PL
        gone = PL.strip_licensed()
        print(f"{len(gone)} licensed price files removed from the commit (kept in the run's cache; hashes in the manifests)")
        return 0
    if cmd == "report":
        from . import report as RP
        r = RP.write()
        print(json.dumps(r["summary"], indent=1, default=str))
        return 0
    if cmd == "improve":
        from . import improve as IM
        r = IM.write()
        print(json.dumps(r["summary"], indent=1, default=str))
        return 0
    if cmd == "note":
        from . import note as NT
        print(NT.write())
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
