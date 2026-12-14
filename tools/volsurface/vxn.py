"""^VXN (Cboe Nasdaq-100 30-day implied vol) daily closes for the QQQ gap, through the research loop's Yahoo fetcher
(query1.finance.yahoo.com, used by bot/data.py and tools/loop/fetch.py; no new host). GitHub Actions only.
Writes data/volsurface/vxn.csv (date, close); refuses to replace a longer file with a shorter one."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "volsurface" / "vxn.csv"


def main() -> int:
    from tools.loop.fetch import fetch
    rows = fetch("^VXN")
    if len(rows) < 1000:
        print(f"vxn: only {len(rows)} rows returned: not written", file=sys.stderr)
        return 1
    if OUT.exists():
        with OUT.open() as f:
            old = sum(1 for _ in f) - 1
        if old > len(rows):
            print(f"vxn: the download ({len(rows)} rows) is shorter than the file ({old}): not written", file=sys.stderr)
            return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "close"])
        for d in sorted(rows):
            w.writerow([d, round(rows[d][3], 4)])
    print(f"vxn: {len(rows)} rows, {min(rows)} to {max(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
