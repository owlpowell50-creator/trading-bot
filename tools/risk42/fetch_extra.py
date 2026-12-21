"""Fetch daily history (Yahoo, adjusted close) for funds the risk agent otherwise measures through a proxy.

Runs on GitHub (the cloud workspace cannot reach Yahoo): .github/workflows/risk42_data.yml.
Writes data/risk42_extra.csv: symbol,date,close,adjclose. A symbol that fails is reported, never invented.
A recorded payout Yahoo has not put into the adjusted price yet is put in (tools/risk42/payouts.py).
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bot.data import _fetch_yahoo  # noqa: E402
from tools.risk42 import payouts  # noqa: E402

SYMBOLS = {"PDBC": "Invesco Optimum Yield Diversified Commodity (proxy DBC)", "SGOV": "iShares 0-3 Month Treasury Bond (proxy BIL)"}
OUT = Path(__file__).resolve().parents[2] / "data" / "risk42_extra.csv"


def main() -> int:
    rows, failed = [], []
    for s in SYMBOLS:
        try:
            got = _fetch_yahoo(s, 0)
            rows += [(s, d, c, a) for d, (o, c, a) in sorted(got.items())]
            print(f"{s}: {len(got)} days, {min(got)} to {max(got)}")
        except Exception as e:  # noqa: BLE001
            failed.append(f"{s}: {e}")
    if not rows:
        print("nothing downloaded:", failed)
        return 1
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "date", "close", "adjclose"])
        w.writerows(rows)
    for x in payouts.correct_file(OUT):
        print(x)
    for x in failed:
        print("FAILED", x)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
