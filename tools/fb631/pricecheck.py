"""
pricecheck.py - is a large one-day price move real? (Financial Brain 63.1). Standard library only.

A large move is not a data error by itself. Each candidate move goes through stages; every stage's evidence is kept
and the price observations are never changed:

  1 bar integrity        prices positive, high/low contain open/close, volume present
  2 corporate actions    a split or a distribution on that day that explains the move (and whether the series was
                         supposed to be adjusted for it)
  3 second source        the other provider's close; its provenance is recorded (Yahoo and Alpaca's SIP both come from
                         the exchanges' consolidated data, so their agreement rules out a provider-side error but not an
                         error in the exchange print itself)
  4 volume               the day's volume against the 20-session median (real news moves trade heavily)
  5 bad-tick reversal    a move that reverses by 80% or more the next session on low volume
  6 stale catch-up       three or more identical closes before the move
  7 halt / reopening     missing sessions immediately before the move
  8 disclosure           SEC filings accepted between the previous close and the move's close
  9 market and sector    SPY and the sector fund the same day

Classification of the OBSERVATION:
  LIKELY DATA ERROR      integrity fails, or the second source disagrees by more than 2%, or the move matches a
                         distribution or split that an adjusted series should already contain, or a low-volume bad-tick
                         reversal with no second source
  CONFIRMED MARKET MOVE  the second source agrees within 0.5%, integrity holds, no corporate action explains it, and at
                         least one corroboration (volume >= 1.5x the median, a disclosure, or a same-direction market or
                         sector move of 3% or more); a recorded corporate action in an as-traded series is also a valid
                         observation (cause recorded)
  UNRESOLVED             anything else (for example no second source and no corroboration)
"""
from __future__ import annotations

import statistics as st
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional

VERSION = "fb631-pricecheck-1"
THRESHOLD = 0.25
AGREE, DISAGREE = 0.005, 0.02
SPLIT_RATIOS = (2.0, 3.0, 4.0, 5.0, 10.0, 1.5, 0.5, 1 / 3, 0.25, 0.2, 0.1)


def _ret(a, b):
    return b / a - 1 if a and b else None


def classify(rows: List[dict], symbol: str, *, adjusted: bool, second: Optional[Dict[str, float]] = None,
             second_label: str = "", splits: List[dict] = (), dividends: List[dict] = (), filings: List[dict] = (),
             market: Optional[Dict[str, float]] = None, sector: Optional[Dict[str, float]] = None,
             threshold: float = THRESHOLD, since: Optional[str] = None) -> List[dict]:
    """rows: [{date, open, high, low, close, volume}] oldest first. second: {date: close} from another provider, on the
    same adjustment basis. market / sector: {date: close}. Returns one finding per move of `threshold` or more."""
    out = []
    sp = {s["date"]: s.get("ratio") for s in splits}
    dv = {d["date"]: d.get("amount") for d in dividends}
    for i in range(1, len(rows)):
        a, b = rows[i - 1], rows[i]
        if since and b["date"] < since:
            continue
        r = _ret(a["close"], b["close"])
        if r is None or abs(r) < threshold:
            continue
        stages, cause = {}, []
        ok_bar = all(b.get(k) is not None and b[k] > 0 for k in ("open", "high", "low", "close")) and \
            b["low"] <= min(b["open"], b["close"]) + 1e-9 and b["high"] >= max(b["open"], b["close"]) - 1e-9 and (b.get("volume") or 0) > 0
        stages["1 bar integrity"] = "pass" if ok_bar else "FAIL: inconsistent or missing bar values"
        ca = None
        if b["date"] in sp and sp[b["date"]]:
            implied = 1 / sp[b["date"]] - 1
            ca = f"split {sp[b['date']]:g}-for-1 recorded (implies {implied:+.1%})"
        elif b["date"] in dv and dv[b["date"]]:
            ca = f"distribution {dv[b['date']]:.4f} recorded (implies {-dv[b['date']] / a['close']:+.1%})"
        else:
            near = [x for x in SPLIT_RATIOS if abs((1 + r) * x - 1) < 0.02]
            if near:
                ca = f"no corporate action recorded, but the move matches a {near[0]:g}-for-1 split ratio"
        stages["2 corporate actions"] = ca or "none recorded or implied"
        sec_ok = None
        if second and b["date"] in second and a["date"] in second:
            r2 = _ret(second[a["date"]], second[b["date"]])
            gap = abs((1 + r) / (1 + r2) - 1) if r2 is not None else None
            sec_ok = None if gap is None else (gap <= AGREE, gap)
            stages["3 second source"] = (f"{second_label}: {r2:+.2%} vs {r:+.2%} (gap {gap:.2%})" if gap is not None else "no comparable value")
        else:
            stages["3 second source"] = "not available for these dates"
        vols = [x.get("volume") or 0 for x in rows[max(0, i - 20):i]]
        med = st.median(vols) if vols else 0
        rel = (b.get("volume") or 0) / med if med else None
        stages["4 volume"] = f"{rel:.1f}x the 20-session median" if rel is not None else "no volume history"
        rev = None
        if i + 1 < len(rows):
            r_next = _ret(b["close"], rows[i + 1]["close"])
            undo = -r_next / (r / (1 + r)) if r_next is not None and r else 0
            rev = undo >= 0.8 and (rows[i + 1].get("volume") or 0) <= med
        stages["5 bad-tick reversal"] = "yes: reversed next session on low volume" if rev else "no"
        prev = [x["close"] for x in rows[max(0, i - 3):i]]
        stale = len(prev) == 3 and len(set(prev)) == 1
        stages["6 stale catch-up"] = "yes: three identical closes before it" if stale else "no"
        gap_days = (date.fromisoformat(b["date"]) - date.fromisoformat(a["date"])).days
        halt = gap_days > 4
        stages["7 halt / reopening"] = f"yes: {gap_days} calendar days since the previous bar" if halt else "no"
        t0 = datetime.fromisoformat(a["date"] + "T20:00:00+00:00")
        t1 = datetime.fromisoformat(b["date"] + "T21:00:00+00:00")
        disc = [f for f in filings if f.get("acceptanceDateTime") and t0 - timedelta(hours=4) <= datetime.fromisoformat(f["acceptanceDateTime"].replace("Z", "+00:00")) <= t1]
        material = [f for f in disc if f.get("form") not in ("4", "144", "3", "5", "SC 13G", "SC 13G/A")]
        stages["8 disclosure"] = ("; ".join(f"{f['form']} {f.get('items') or ''} at {f['acceptanceDateTime'][:16]}" for f in material) or
                                  ("only ownership forms (" + ", ".join(f["form"] for f in disc) + ")" if disc else "no SEC filing that day"))
        ctx = []
        for lab, ser in (("SPY", market), ("sector", sector)):
            if ser and a["date"] in ser and b["date"] in ser:
                ctx.append((lab, _ret(ser[a["date"]], ser[b["date"]])))
        stages["9 market and sector"] = ", ".join(f"{k} {v:+.2%}" for k, v in ctx) or "no context series"
        corroborated = (rel is not None and rel >= 1.5) or bool(material) or any(v is not None and abs(v) >= 0.03 and (v > 0) == (r > 0) for _, v in ctx)
        # ---- decision
        if not ok_bar:
            cls, cause = "LIKELY DATA ERROR", ["the bar itself is inconsistent"]
        elif sec_ok is not None and not sec_ok[0] and sec_ok[1] > DISAGREE:
            cls = "LIKELY DATA ERROR"
            cause = [f"the second source disagrees by {sec_ok[1]:.1%}"]
            if ca and "distribution" in ca and adjusted:
                cause.append("the move is the size of a distribution the adjusted series should contain")
        elif ca and adjusted and ("recorded" in ca and "no corporate action" not in ca):
            cls, cause = "LIKELY DATA ERROR", [f"{ca}, but this series should already be adjusted for it"]
        elif ca and "matches a" in ca and not (sec_ok and sec_ok[0]):
            cls, cause = "LIKELY DATA ERROR", [ca]
        elif ca and not adjusted and "recorded" in ca:
            cls, cause = "CONFIRMED MARKET MOVE", [f"valid as-traded observation: {ca}"]
        elif rev and not (sec_ok and sec_ok[0]):
            cls, cause = "LIKELY DATA ERROR", ["bad-tick pattern: reversed on low volume, no second source"]
        elif sec_ok and sec_ok[0] and corroborated and not stale:
            cls = "CONFIRMED MARKET MOVE"
            cause = [f"{second_label} agrees"] + ([f"volume {rel:.1f}x median"] if rel and rel >= 1.5 else []) + \
                    ([f"disclosure: {stages['8 disclosure']}"] if material else []) + \
                    ([f"market/sector: {stages['9 market and sector']}"] if any(v is not None and abs(v) >= 0.03 for _, v in ctx) else []) + \
                    (["reopening after a gap"] if halt else [])
        else:
            cls = "UNRESOLVED"
            cause = ["second source agrees but nothing corroborates the move" if sec_ok and sec_ok[0] else "no second source and no conclusive evidence"]
            if stale:
                cause.append("stale closes before the move")
        out.append({"symbol": symbol, "date": b["date"], "move": r, "classification": cls, "cause": cause, "stages": stages,
                    "observation": {k: b.get(k) for k in ("open", "high", "low", "close", "volume")}, "previous_close": a["close"],
                    "series": "adjusted" if adjusted else "as traded", "version": VERSION})
    return out


def blocks_buy(findings: List[dict], since: str) -> List[dict]:
    """The findings a buy gate must stop on: a likely error or an unresolved move inside the lookback."""
    return [f for f in findings if f["date"] >= since and f["classification"] in ("LIKELY DATA ERROR", "UNRESOLVED")]
