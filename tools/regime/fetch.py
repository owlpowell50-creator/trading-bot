"""Refresh the regime features' closes for the daily label (runs in GitHub Actions; the cloud container cannot reach
Yahoo). Same host and download code as the research loop's price job (tools/loop/fetch.py, query1.finance.yahoo.com,
in use since before 5 Dec 2026): no new data source. Writes data/regime/recent.csv with the last KEEP days of each
symbol; older days stay in data/history.csv and data/loop/prices.csv. A symbol that fails is reported and left out
(never invented); the run fails if SPY or the VIX pair is missing."""
from __future__ import annotations

import csv
import sys

from tools.loop.fetch import fetch

from .features import RECENT, SYMBOLS

KEEP = 400
REQUIRED = {"SPY", "^VIX", "^VIX3M"}


def main() -> int:
    rows, failed = [], []
    for s in SYMBOLS:
        try:
            got = fetch(s)
        except Exception as e:  # noqa: BLE001 - listed, never hidden
            failed.append(f"{s}: {e}")
            continue
        for d in sorted(got)[-KEEP:]:
            o, h, lo, c, a = got[d]
            rows.append({"symbol": s, "date": d, "close": round(c, 6), "adjclose": round(a, 6)})
    RECENT.parent.mkdir(parents=True, exist_ok=True)
    with RECENT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["symbol", "date", "close", "adjclose"])
        w.writeheader()
        w.writerows(rows)
    print(f"regime fetch: {len(rows)} rows, {len(SYMBOLS) - len(failed)} of {len(SYMBOLS)} symbols")
    for x in failed:
        print("  failed", x)
    missing = REQUIRED & {x.split(":")[0] for x in failed}
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
