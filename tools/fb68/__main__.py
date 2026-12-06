"""python -m tools.fb68 baseline-check | rejections | coverage | companies | knowledge | sectors | validate | contradictions | verdicts | lessons | licensing | benchmark | ask "question" | scorecard | demos | reproduce | dashboard | all"""
from __future__ import annotations

import json
import sys


def main(argv) -> int:
    cmd = argv[1] if len(argv) > 1 else ""
    from . import baseline as B, rejections as RJ, coverage as CV, notes as N, knowledge as K, sectors as SC, validate as V, contradictions as CT
    if cmd == "baseline-check":
        c = B.check_fb64()
        print(json.dumps(c, indent=1))
        return 0 if c["ok"] else 1
    if cmd in ("rejections", "all"):
        RJ.write(); print(RJ.write_note())
    if cmd in ("coverage", "all"):
        r = CV.run(); print(CV.write_note(), r["defects"])
    if cmd in ("companies", "all"):
        print(N.write())
    if cmd in ("knowledge", "all"):
        print(K.write()["written"], "method notes")
    if cmd in ("sectors", "all"):
        print(SC.write()["written"], "sector notes")
    if cmd in ("validate", "all"):
        r = V.run(); print({k: r[k] for k in ("cases", "agree", "differ", "unexplained")})
    if cmd in ("contradictions", "all"):
        r = CT.run(); print(CT.write_note(), {k: r[k] for k in ("found", "resolved", "unresolved")})
    if cmd in ("verdicts", "all"):
        from . import verdicts as VD
        r = VD.write(); print(VD.write_note(), r["primary"])
    if cmd in ("lessons", "all"):
        from . import lessons as LS
        print(LS.write())
    if cmd in ("licensing", "all"):
        from . import licensing as LC
        print(LC.write())
    if cmd == "benchmark":
        from . import benchmark as BM
        r = BM.run(); print(json.dumps(r["summary"], indent=1), r["numeric_summary"])
    if cmd == "ask":
        from . import retrieve as RT
        r = RT.atlas(" ".join(argv[2:]), RT.corpus())
        print(json.dumps({k: r[k] for k in ("plan", "entities", "notes", "warnings")}, indent=1))
    if cmd in ("demos", "all"):
        from . import demos as D
        print(D.write())
    if cmd in ("scorecard", "all"):
        from . import scorecard as S
        print(json.dumps(S.write()["summary"], indent=1))
    if cmd == "reproduce":
        from . import scorecard as S
        r = S.reproduce(); print(r)
        return 0 if r["identical"] else 1
    if cmd in ("dashboard", "all"):
        from . import dashboard as DB
        print(DB.write(), DB.write_checkpoint()["checkpoint"])
    if not cmd:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
