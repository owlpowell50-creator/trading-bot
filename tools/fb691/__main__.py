"""
python -m tools.fb691 <command>

  register      pre-register the correction rule and the evaluation plan (hash-chained, before any corrected result)
  sec           GitHub: SEC bulk archives -> classified facts of every listed filer (Actions cache)
  rederive      GitHub: the per-filer derivation again from the cached raw inputs (after an amendment)
  build         GitHub: reproduce FB40, build v1f / v2-spac / v2 / v2.1, truncation test, registry, changes, quality
  verify        GitHub: independent re-derivation from data.sec.gov for the pre-registered sample and controls
  evaluate      FB40's evaluation of the corrected tracks (a registered look at the 2017-2026 window)
  trust         the trust label of every value FB40 read for one filer:  trust CIK [YYYY-MM]
  demo N        the five demonstrations (1 NuScale, 2 recalculation verified, 3 amendment, 4 stale concept, 5 cross-bot)
  memory        the source-level failure memory (state/fb691/failure_memory.json)
  handoff       the Git handoff to BOT 2 and BOT 3 (data contract FD-691, state/fb691/handoff.json)
  note          regenerate the Obsidian note, the checkpoint and the registry notes
  status        one screen: what ran, what passed, what is pending
  selftest      offline tests on NuScale's real SEC records and synthetic data
"""
from __future__ import annotations

import json
import sys


def main(argv: list) -> int:
    cmd = argv[0] if argv else "status"
    if cmd == "sec":
        from tools.fb691 import secdata
        secdata.cmd_sec()
    elif cmd == "rederive":
        from tools.fb691 import secdata
        secdata.cmd_rederive()
    elif cmd == "build":
        from tools.fb691 import pipeline
        pipeline.cmd_build()
    elif cmd == "register":
        from tools.fb691 import registry
        print(json.dumps(registry.register_rule(), indent=1)[:2000])
    elif cmd == "verify":
        from tools.fb691 import verify
        verify.cmd_verify()
    elif cmd == "evaluate":
        from tools.fb691 import evaluate
        evaluate.cmd_evaluate()
    elif cmd == "trust":
        from tools.fb691 import trust
        trust.cmd_trust(argv[1:])
    elif cmd == "demo":
        from tools.fb691 import demo
        demo.cmd_demo(argv[1:])
    elif cmd == "memory":
        from tools.fb691 import memory
        memory.cmd_memory()
    elif cmd == "handoff":
        from tools.fb691 import handoff
        handoff.cmd_handoff()
    elif cmd == "note":
        from tools.fb691 import note
        note.cmd_note()
    elif cmd == "status":
        from tools.fb691 import note
        note.cmd_status()
    elif cmd == "selftest":
        import subprocess
        return subprocess.call([sys.executable, "-m", "pytest", "-q", "tests/test_fb691.py"])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
