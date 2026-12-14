"""Forward shadow log for H-051: append-only, hash-chained JSON lines in state/h051/shadow.jsonl.

At each run: (1) for every month that has ended since the last signal record, resolve the earlier signal record with
the realised returns; (2) write a signal record for the coming month, from month-end data only. A record written
after the month it applies to has started is marked late=true. Records are never edited. Research only: nothing in
the repo reads this log to trade."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from tools.h051 import core

LOG = core.ROOT / "state" / "h051" / "shadow.jsonl"
VEHICLE = "IJS"
TARGETS = (0.10,)  # the pre-registered volatility target (PREREG.md); 5% and 8% are descriptive only
GENESIS = "0" * 64


def _hash(rec: dict) -> str:
    body = {k: v for k, v in rec.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read(path: Path = LOG) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def verify(path: Path = LOG) -> tuple[bool, str]:
    prev = GENESIS
    for i, r in enumerate(read(path)):
        if r.get("seq") != i or r.get("prev_hash") != prev or r.get("hash") != _hash(r):
            return False, f"chain broken at record {i}"
        prev = r["hash"]
    return True, f"{len(read(path))} records, chain intact"


def _append(rec: dict, path: Path = LOG) -> dict:
    recs = read(path)
    rec = {"seq": len(recs), "prev_hash": recs[-1]["hash"] if recs else GENESIS, **rec}
    rec["hash"] = _hash(rec)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec


def complete_months(daily: pd.DataFrame, now: datetime) -> pd.PeriodIndex:
    """Months whose last day is before `now`'s month (the current month is never complete)."""
    cur = pd.Period(now.strftime("%Y-%m"), freq="M")
    idx = daily.index.to_period("M").unique()
    return idx[idx < cur]


def run(daily: pd.DataFrame, now: datetime | None = None, path: Path = LOG) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    done = complete_months(daily, now)
    if len(done) == 0:
        raise RuntimeError("no complete month in the price file")
    last = done[-1]  # last complete month: its month-end close is final
    monthly = core.month_ends(daily[daily.index.to_period("M") <= last])
    sig = core.signal(monthly)
    vol = core.vol63(daily[daily.index.to_period("M") <= last], VEHICLE)
    recs = read(path)
    written = []
    # 1. resolutions for signal records whose month has ended
    resolved = {r["applies_to"] for r in recs if r["kind"] == "resolution"}
    for r in recs:
        if r["kind"] != "signal" or r["applies_to"] in resolved:
            continue
        m = pd.Period(r["applies_to"], freq="M")
        if m > last:
            continue
        rets = monthly.pct_change().loc[m]
        out = {"kind": "resolution", "applies_to": r["applies_to"], "signal_seq": r["seq"],
               "recorded_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
               "returns": {s: round(float(rets[s]), 6) for s in (VEHICLE, core.SIGNAL, core.CASH)}}
        out["strategy_returns"] = {k: round(w * out["returns"][VEHICLE] + (1 - w) * out["returns"][core.CASH], 6)
                                   for k, w in r["weights"].items()}
        written.append(_append(out, path))
    # 2. the signal for the month after `last`
    nxt = last + 1
    if not any(r["kind"] == "signal" and r["applies_to"] == str(nxt) for r in read(path)):
        if pd.isna(sig.loc[last]):
            raise RuntimeError(f"no signal for {last}: fewer than {core.LOOKBACK} month-ends")
        on = bool(sig.loc[last])
        p = monthly[core.SIGNAL]
        w = {"plain": 1.0 if on else 0.0}
        for t in TARGETS:
            w[f"vol{int(t * 100)}"] = round(min(1.0, t / float(vol.loc[last])) if on else 0.0, 4)
        start = pd.Timestamp(nxt.start_time).tz_localize("UTC") + pd.Timedelta(hours=14, minutes=30)  # NY open, roughly
        rec = {"kind": "signal", "hypothesis": "H-051", "vehicle": VEHICLE, "applies_to": str(nxt),
               "as_of_month_end": str(daily[daily.index.to_period("M") == last].index[-1].date()),
               "recorded_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "late": bool(pd.Timestamp(now) >= start),
               "inputs": {"VTI_close": round(float(p.loc[last]), 4),
                          "VTI_10m_avg": round(float(p.iloc[-core.LOOKBACK:].mean()), 4),
                          f"{VEHICLE}_vol63": round(float(vol.loc[last]), 4)},
               "signal": "hold IJS" if on else "hold BIL (T-bills)", "weights": w,
               "note": "research only; no order is placed from this record"}
        written.append(_append(rec, path))
    return written
