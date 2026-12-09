"""Download daily adjusted closes for H-051 (runs in GitHub Actions, which can reach Yahoo).

Writes data/h051/prices.csv: symbol,date,close,adjclose. Symbols that fail are reported, not invented; the run fails
if a required symbol (IJS, VTI, BIL) is missing."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bot.data import _fetch_yahoo  # noqa: E402

SYMBOLS = ["IJS", "VTI", "BIL", "VBR", "IWN", "AVUV", "DFSVX", "VISVX", "SPY"]
REQUIRED = {"IJS", "VTI", "BIL"}
OUT = ROOT / "data" / "h051" / "prices.csv"


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    failed = []
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "date", "close", "adjclose"])
        for sym in SYMBOLS:
            try:
                rows = _fetch_yahoo(sym, 0)
            except RuntimeError as e:
                failed.append(sym)
                print(f"{sym}: FAILED {e}")
                continue
            for d in sorted(rows):
                _, c, a = rows[d]
                w.writerow([sym, d, f"{c:.7g}", f"{a:.7g}"])
            print(f"{sym}: {len(rows)} days {min(rows)} .. {max(rows)}")
    print(f"failed: {failed}")
    if REQUIRED & set(failed):
        print(f"required symbols missing: {sorted(REQUIRED & set(failed))}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
