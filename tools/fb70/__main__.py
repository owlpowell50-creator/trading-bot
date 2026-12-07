"""python -m tools.fb70 register | data | scan | demo | handoff | foundation | note | status | tests | all"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone


def main(argv):
    cmd = argv[0] if argv else "status"
    from tools.fb70 import registry as R
    if cmd == "register":
        e = R.register_protocol(" ".join(argv[1:]))
        print("registered FB70-PROTOCOL-1 as entry", e["seq"])
    elif cmd == "amend":
        what, why, seen = argv[1], argv[2], argv[3] == "yes"
        print("amendment", R.amend(what, why, seen)["seq"])
    elif cmd == "data":
        from tools.fb70 import data as DA
        r = DA.fetch()
        print(json.dumps({"errors": r["errors"], "fred": len(r["fred"]), "etfs": len(r["monthly"]), "auctions": len(r["auctions"])}))
        if len(r["errors"]) > 3:
            return 1
    elif cmd == "scan":
        from tools.fb70 import scan as S
        print(json.dumps(S.run(), default=str))
    elif cmd == "demo":
        from tools.fb70 import demos as DM
        DM.run()
    elif cmd == "handoff":
        from tools.fb70 import handoff as H
        d = H.build()
        print(json.dumps({k: d[k] for k in ("to_bot2", "ready_for_bot3", "gather_evidence", "contract_violations", "ideas")}))
    elif cmd == "foundation":
        from tools.fb70 import foundation as F
        from tools.fb70.scan import write
        d = F.inspect()
        write("foundation.json", d)
        for r in d["systems"]:
            print(f"{r['status']:<45} {r['system']} ({r.get('age_days')} days)")
    elif cmd == "note":
        from tools.fb70 import note as N
        N.cmd_note()
    elif cmd == "tests":
        import unittest
        r = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.loadTestsFromName("tests.test_fb70"))
        from tools.fb70.scan import write
        s = f"tests.test_fb70: {r.testsRun - len(r.failures) - len(r.errors)} of {r.testsRun} pass ({len(r.skipped)} skipped)"
        prev = {}
        try:
            from tools.fb70.note import _j
            prev = _j("tests.json")
        except Exception:  # noqa: BLE001
            pass
        write("tests.json", dict(prev, recorded_at=datetime.now(timezone.utc).isoformat(timespec="seconds"), fb70=s,
                                 summary="; ".join(x for x in (s, prev.get("suite")) if x)))
        return 0 if r.wasSuccessful() else 1
    elif cmd == "all":
        for c in ("foundation", "scan", "demo", "handoff", "note"):
            rc = main([c])
            if rc:
                return rc
    elif cmd == "status":
        c = R.check()
        ideas = R.ideas()
        by = {}
        for v in ideas.values():
            by[v.get("status")] = by.get(v.get("status"), 0) + 1
        print(json.dumps({"registry": c, "ideas": by}, indent=1))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
