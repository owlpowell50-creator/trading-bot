"""
bot/news/memory.py - the agent's research memory (Financial Brain 43.0).

Every scenario the agent publishes is written once to state/news/assessments.jsonl, a hash-chained log (the same
tamper-evident format as the learning journal, bot/learn/core.Log): the original is never rewritten when prices move.
When a horizon has passed, an outcome record is appended next to it: the realized price, whether it landed inside the
volatility band and inside the bear-bull range, the direction against the text's hint, and the error against the base
case. Accuracy is then summarized separately by kind of instrument and by horizon.
"""
from __future__ import annotations

from ..learn.core import Log
from .store import DIR

FILE = DIR / "assessments.jsonl"
HORIZONS = {"next session": 1, "one week": 5, "one month": 20}


def log() -> Log:
    return Log(FILE)


def record(L: Log, ev: dict, scen: dict, classification: str, made_at: str) -> bool:
    """One assessment per event and instrument; a second call never replaces the first."""
    if not scen.get("estimable") or not scen.get("current"):
        return False
    aid = f"AS-{ev['id']}-{scen['ticker']}"
    data = {"event_id": ev["id"], "instrument": scen["ticker"], "kind": "fund" if scen.get("is_fund") else "company",
            "category": ev.get("category"), "materiality": ev.get("materiality"), "made_at": made_at,
            "price_ref": scen["current"], "pre_event_close": (scen.get("observed") or {}).get("pre_event_close"),
            "direction_hint": ev.get("direction_hint"), "classification": classification,
            "vol_bands": scen.get("vol_bands"), "event_conditional": scen.get("event_conditional"),
            "note": "original assessment as published; outcomes are separate records and never edit it"}
    _, added = L.append("assessment", aid, data, "bot/news/analysis.py")
    return added


def evaluate(L: Log, bars: dict, made_by: str = "bot/news/memory.py") -> list[dict]:
    """Append an outcome for every assessment horizon that has passed and has a close to compare with."""
    recs = L.load()
    done = {r["id"] for r in recs if r["kind"] == "outcome"}
    new = []
    for r in recs:
        if r["kind"] != "assessment":
            continue
        a = r["data"]
        b = bars.get(a["instrument"]) or []
        dates = [x[0] for x in b]
        ref = a["price_ref"]["as_of_close"]
        if ref not in dates:
            continue
        i = dates.index(ref)
        for name, h in HORIZONS.items():
            oid = f"{r['id']}~H{h}"
            if oid in done or i + h >= len(b):
                continue
            p0, p1 = a["price_ref"]["price"], b[i + h][1]
            band = (a.get("vol_bands") or {}).get(name)
            ec = (a.get("event_conditional") or {}).get(name)
            hint = a.get("direction_hint")
            out = {"assessment": r["id"], "horizon": name, "sessions": h, "price_then": p0, "close": p1,
                   "close_date": b[i + h][0], "return": p1 / p0 - 1,
                   "inside_vol_band": (band["low"] <= p1 <= band["high"]) if band else None,
                   "inside_bear_bull": (min(ec["bear"], ec["bull"]) <= p1 <= max(ec["bear"], ec["bull"])) if ec else None,
                   "error_vs_base": (p1 / ec["base"] - 1) if ec else None,
                   "direction_matches_hint": ((p1 > p0) == (hint == "positive")) if hint in ("positive", "negative") else None,
                   "kind": a.get("kind"), "category": a.get("category")}
            L.append("outcome", oid, out, made_by, ref=r["id"])
            new.append(out)
    return new


def summary(L: Log) -> dict:
    """Coverage and hit rates by instrument kind and horizon (n kept, so small samples show as small)."""
    recs = [r["data"] for r in L.load() if r["kind"] == "outcome"]
    out = {}
    for o in recs:
        g = out.setdefault(f"{o['kind']} / {o['horizon']}", {"n": 0, "band_in": 0, "band_n": 0, "range_in": 0, "range_n": 0,
                                                             "dir_hit": 0, "dir_n": 0, "abs_err": []})
        g["n"] += 1
        if o["inside_vol_band"] is not None:
            g["band_n"] += 1; g["band_in"] += o["inside_vol_band"]
        if o["inside_bear_bull"] is not None:
            g["range_n"] += 1; g["range_in"] += o["inside_bear_bull"]
        if o["direction_matches_hint"] is not None:
            g["dir_n"] += 1; g["dir_hit"] += o["direction_matches_hint"]
        if o["error_vs_base"] is not None:
            g["abs_err"].append(abs(o["error_vs_base"]))
    for g in out.values():
        e = g.pop("abs_err")
        g["median_abs_error_vs_base"] = sorted(e)[len(e) // 2] if e else None
    return out
