"""python -m tools.regime today | build | study [--register] | note | status | verify"""
from __future__ import annotations

import json
import sys

from . import FITS, LABELS, TODAY, WORDS, today


def verify() -> list:
    """Problems with the committed regime files (empty list = fine)."""
    import csv
    probs = []
    t = today()
    if not t:
        return ["state/regime/today.json is missing or unreadable"]
    if t.get("label") not in WORDS:
        probs.append(f"today's label {t.get('label')!r} is not one of {WORDS}")
    fits = json.loads(FITS.read_text()) if FITS.exists() else {}
    for r, f in fits.items():
        if not f["data_through"] < r:
            probs.append(f"fit {r} used data through {f['data_through']} (look-ahead)")
    with LABELS.open() as fh:
        rows = list(csv.DictReader(fh))
    for x in rows:
        if x["fit"] > x["date"]:
            probs.append(f"{x['date']} labelled by a later fit {x['fit']}")
            break
        if x["hmm"] not in WORDS or x["kmeans"] not in WORDS:
            probs.append(f"{x['date']} has an unknown word")
            break
    if rows and rows[-1]["date"] != t["date"]:
        probs.append("today.json and labels.csv end on different days")
    return probs


def main(argv) -> int:
    cmd = argv[1] if len(argv) > 1 else "today"
    if cmd in ("build", "today"):
        from . import build
        r = build.run()
        t = r["today"]
        print(f"{t['date']}: {t['label']} (HMM; K-Means: {t['kmeans_label']}); new fits: {', '.join(r['new_fits']) or 'none'}")
        from . import report
        report.write()
        return 0
    if cmd == "study":
        from . import study, report
        r = study.run(register="--register" in argv)
        report.write()
        print(f"{r['trials']} switching comparisons; passes: {r['passes'] or 'none'}; harness: "
              + json.dumps({k: v.get('verdict', v.get('error')) for k, v in r['evidence'].items()}))
        return 0
    if cmd == "note":
        from . import report
        report.write()
        return 0
    if cmd == "status":
        print(json.dumps(today(), indent=2))
        return 0
    if cmd == "verify":
        p = verify()
        print("\n".join(p) if p else "regime files: ok")
        return 1 if p else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
