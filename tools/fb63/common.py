"""Shared constants and helpers for Financial Brain 63.0 (one historical decision, end to end). Standard library only.

Everything that decides what was knowable on the decision date lives here, so the fetch, the freeze, the decision, the
simulation and the audit all use one definition. The rules themselves are in data/fb63/preregistration.json.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "fb63"
PREREG = DIR / "preregistration.json"
SNAP = DIR / "snapshot"            # frozen information set: written once, never after the decision
DEC = DIR / "decision"             # immutable decision record
OUTC = DIR / "outcome"             # downloaded only after the decision commit
RES = DIR / "results"              # simulation, accounting, audit (derived)
STAGE = DIR / "STAGE"

CASE = "FB63-CASE-1"
D = date(2025, 9, 30)                                          # decision date (a Tuesday, a normal NYSE session)
TS = datetime(2025, 9, 30, 20, 30, tzinfo=timezone.utc)        # 16:30 New York: after the close
FACT_CUTOFF = D.isoformat()                                    # SEC values count only if first filed BEFORE this day
DAILY_MACRO_MAX = (D - timedelta(days=1)).isoformat()          # FRED daily series: published the next morning
WEEKLY_MACRO_MAX = (D - timedelta(days=12)).isoformat()        # weekly claims: week ending Saturday, out the next Thursday
MONTHLY_MACRO_MAX = "2025-07-01"                               # monthly series: July 2025 or earlier
HORIZON_END = date(2026, 9, 30)
ACCOUNT = 100_000.0
COST_BPS = 10.0
STOP_FRACTION = 0.85
TRADE_RISK_USD = 500.0
MAX_NOTIONAL = 10_000.0
SEED = "FB63-CASE-1|"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def order_key(ticker: str) -> str:
    """The pre-registered selection order: SHA-256 of 'FB63-CASE-1|' + ticker."""
    return sha256_text(SEED + ticker.upper())


def write_json(p: Path, obj, indent=1) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=indent, sort_keys=False, ensure_ascii=False, default=str) + "\n")
    os.replace(tmp, p)


def read_json(p: Path):
    return json.loads(Path(p).read_text())


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_ts(s: str) -> datetime:
    t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def read_csv(p: Path) -> list:
    import csv
    with open(p, newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        x = {"date": r["date"]}
        for k, v in r.items():
            if k != "date":
                x[k] = float(v) if v not in ("", None) else None
        out.append(x)
    return out


def write_csv(p: Path, rows: list, cols: list) -> None:
    import csv
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([("" if r.get(c) is None else (f"{r[c]:.6f}" if isinstance(r[c], float) else r[c])) for c in cols])
    os.replace(tmp, p)
