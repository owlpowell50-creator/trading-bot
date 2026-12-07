"""python -m tools.fb692 register | amend WHAT WHY yes|no | run [companyfacts.zip] | matrix | note | status | tests"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone


def main(argv):
    cmd = argv[0] if argv else "status"
    from tools.fb692 import registry as R
    if cmd == "register":
        print("registered entry", R.register_protocol(" ".join(argv[1:]))["seq"])
    elif cmd == "amend":
        print("amendment", R.amend(argv[1], argv[2], argv[3] == "yes")["seq"])
    elif cmd == "run":
        from pathlib import Path
        from tools.fb692 import run as RUN
        print(json.dumps(RUN.main(coverage_zip=Path(argv[1]) if len(argv) > 1 else None), default=str))
    elif cmd == "matrix":
        from tools.fb692 import interfaces as IF
        from tools.fb692.run import write
        m = IF.matrix()
        write("matrix.json", m)
        for r in m["consumers"]:
            print(f"{r['owner']:6} {r['consumer'][:45]:45} {r['dataset'][:32]:32} versioned={r['names_its_data_version']}")
    elif cmd == "note":
        from tools.fb692 import note as N
        N.cmd_note()
    elif cmd == "tests":
        import unittest
        r = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.loadTestsFromName("tests.test_fb692"))
        from tools.fb692.note import _j
        from tools.fb692.run import write
        prev = _j("tests.json")
        s = f"tests.test_fb692: {r.testsRun - len(r.failures) - len(r.errors)} of {r.testsRun} pass ({len(r.skipped)} skipped)"
        write("tests.json", dict(prev, fb692=s, recorded_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                 summary="; ".join(x for x in (s, prev.get("suite")) if x)))
        return 0 if r.wasSuccessful() else 1
    else:
        print(json.dumps(R.check(), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
