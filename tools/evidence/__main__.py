"""python -m tools.evidence verify [registry] | trials | bar | audit-foundations [--save]
(read-only: nothing is registered from the command line; --save writes state/loop/foundations_audit.json)"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import List

from . import bar, engine, registry


def main(argv: List[str]) -> int:
    cmd = argv[0] if argv else "verify"
    if cmd == "verify":
        out = registry.verify(Path(argv[1]) if len(argv) > 1 else registry.REGISTRY)
        print(json.dumps(out))
        return 0 if out["ok"] else 1
    if cmd == "trials":
        print(json.dumps(engine.global_trial_count(), indent=1))
        return 0
    if cmd == "bar":
        print(json.dumps({b: bar.default_criteria(b) for b in bar.BOTS}, indent=1))
        return 0
    if cmd == "audit-foundations":
        from . import foundations_audit as FA
        out = FA.run_all()
        txt = json.dumps(out, indent=1, default=float)
        if "--save" in argv:
            Path(__file__).resolve().parents[2].joinpath("state", "loop", "foundations_audit.json").write_text(txt)
        print(txt)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
