"""
forecast.py - scoring the bots' registered forecasts, and the skipped-candidate (opportunity) review.

The only probabilistic forecasts the bots make today are the skill pack's time machine: for each breakout it
states how often a 2R bracket hit the target first, the stop first, or neither by 15:55 in 42 past look-alike
sessions. Those are registered before the outcome (journal kind `forecast`) and scored here:
    multi-class Brier score (0 is perfect; always saying the sample's own base rates is the reference), log loss,
    and a calibration table of the target probability. Scores are shown only from 30 scored forecasts; below that
    the report gives the count and says it is too early.
The long-term bot registers no return forecasts before 4 Dec 2026, so its forecast evaluation is unavailable
until its first registered forecast reaches its horizon.

Opportunity review: every skipped skill-pack candidate (a predefined universe of 30 stocks, each with its decision
time) is replayed on that day's 5-minute bars after the decision: entry at the next bar's open, the same stop and
target, flat at 15:55. That gives the outcome the skip avoided or missed. It is judged against the rule that made
it, not against hindsight: a skip is "reasonable" when the rule called for it with the information then, and the
value of the filter is measured only over many candidates. Missing bars give "unknown", never a guess.
"""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from statistics import fmean
from zoneinfo import ZoneInfo

from .core import Log
from .tdist import t_critical

NY = ZoneInfo("America/New_York")
CLASSES = ("target", "stop", "neither")
MIN_SCORED = 30


def pairs(J: Log) -> list:
    out = []
    for r in J.load():
        if r["kind"] != "forecast":
            continue
        o = J.get(f"{r['id']}~OUT")
        if o and o["data"].get("outcome") in CLASSES:
            out.append((r, o))
    return out


def brier(p: dict, outcome: str) -> float:
    return sum((p.get(c, 0.0) - (1.0 if c == outcome else 0.0)) ** 2 for c in CLASSES)


def score(J: Log) -> dict:
    pr = pairs(J)
    n_reg = len([r for r in J.load() if r["kind"] == "forecast"])
    res = {"registered": n_reg, "scored": len(pr), "min_to_judge": MIN_SCORED}
    if not pr:
        res["verdict"] = "no forecast has an outcome yet"
        return res
    bs = [brier(f["data"]["probabilities"], o["data"]["outcome"]) for f, o in pr]
    base = {c: sum(1 for _, o in pr if o["data"]["outcome"] == c) / len(pr) for c in CLASSES}
    ref = fmean([brier(base, o["data"]["outcome"]) for _, o in pr])
    ll = fmean([-math.log(max(1e-6, f["data"]["probabilities"].get(o["data"]["outcome"], 0.0))) for f, o in pr])
    bins = [(0, .25), (.25, .30), (.30, .35), (.35, .40), (.40, 1.01)]
    cal = []
    for lo, hi in bins:
        sel = [(f, o) for f, o in pr if lo <= f["data"]["probabilities"]["target"] < hi]
        if sel:
            cal.append({"p_target": f"{lo:.2f}-{min(hi, 1):.2f}", "n": len(sel),
                        "mean_forecast": round(fmean([f["data"]["probabilities"]["target"] for f, _ in sel]), 3),
                        "observed_target_first": round(sum(1 for _, o in sel if o["data"]["outcome"] == "target") / len(sel), 3)})
    # paired bootstrap: is the forecast's Brier score lower than the base rates' on the same events?
    diffs = [brier(f["data"]["probabilities"], o["data"]["outcome"]) - brier(base, o["data"]["outcome"]) for f, o in pr]
    import random as _rnd
    rng = _rnd.Random(11)
    boots = [fmean([diffs[rng.randrange(len(diffs))] for _ in diffs]) for _ in range(2000)]
    p_better = sum(1 for b in boots if b >= 0) / len(boots)
    res.update(brier=round(fmean(bs), 4), brier_reference=round(ref, 4), log_loss=round(ll, 4),
               skill_score=round(1 - fmean(bs) / ref, 3) if ref > 0 else None, base_rates={k: round(v, 3) for k, v in base.items()},
               calibration=cal, p_not_better=round(p_better, 3),
               verdict=("too few scored forecasts to judge" if len(pr) < MIN_SCORED else
                        f"better than the base rates (bootstrap p {p_better:.2f})" if fmean(bs) < ref and p_better <= 0.05 else
                        f"not distinguishable from the base rates (Brier {fmean(bs):.3f} vs {ref:.3f}, bootstrap p {p_better:.2f})"
                        if fmean(bs) < ref else "worse than the base rates"))
    return res


# ------------------------------------------------------------------------------------------------ opportunity review
def _bars_for(api, sym: str, day: str) -> list:
    from ..skill_trader import fetch_bars
    d = date.fromisoformat(day)
    start = datetime.combine(d, datetime.min.time(), tzinfo=NY).replace(hour=9, minute=30)
    end = start.replace(hour=16, minute=0)
    try:
        got = fetch_bars(api, [sym], start, end, "iex")
    except Exception:  # noqa: BLE001
        return []
    out = []
    for b in sorted(got.get(sym, []), key=lambda b: b["t"]):
        t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        out.append({"hm": t.strftime("%H:%M"), "o": float(b["o"]), "h": float(b["h"]), "l": float(b["l"]), "c": float(b["c"])})
    return out


def replay(bars: list, decision_hm: str, stop: float, target: float) -> dict:
    """Long bracket from the open of the bar that starts at the decision time; stop checked before target inside a
    bar (the cautious order); flat at the 15:55 bar's open."""
    k = next((i for i, b in enumerate(bars) if b["hm"] >= decision_hm), None)
    if k is None or not stop or not target:
        return {"outcome": "unknown", "why": "no bars after the decision" if k is None else "no stop or target"}
    entry = bars[k]["o"]
    risk = entry - stop
    if risk <= 0:
        return {"outcome": "unknown", "why": "the entry opened below the stop"}
    for b in bars[k:]:
        if b["hm"] >= "15:55":
            return {"outcome": "neither", "entry": entry, "exit": b["o"], "r": round((b["o"] - entry) / risk, 3), "exit_hm": b["hm"]}
        if b["o"] <= stop:
            return {"outcome": "stop", "entry": entry, "exit": b["o"], "r": round((b["o"] - entry) / risk, 3), "exit_hm": b["hm"]}
        if b["l"] <= stop:
            return {"outcome": "stop", "entry": entry, "exit": stop, "r": round((stop - entry) / risk, 3), "exit_hm": b["hm"]}
        if b["o"] >= target:
            return {"outcome": "target", "entry": entry, "exit": b["o"], "r": round((b["o"] - entry) / risk, 3), "exit_hm": b["hm"]}
        if b["h"] >= target:
            return {"outcome": "target", "entry": entry, "exit": target, "r": round((target - entry) / risk, 3), "exit_hm": b["hm"]}
    last = bars[-1]
    return {"outcome": "neither", "entry": entry, "exit": last["c"], "r": round((last["c"] - entry) / risk, 3), "exit_hm": last["hm"],
            "note": "bars ended before 15:55"}


def replay_side(bars: list, decision_hm: str, side: str, stop: float, target: float | None) -> dict:
    """replay() for either side: LONG (stop below, target above) or SHORT (stop above, target below). Entry at the open
    of the first bar starting at or after the decision; the stop is checked before the target inside a bar; flat at
    the 15:55 bar's open. A missing target means hold to 15:55 unless stopped."""
    if side in ("LONG", "buy"):
        return replay(bars, decision_hm, stop, target if target else 10 ** 9)
    k = next((i for i, b in enumerate(bars) if b["hm"] >= decision_hm), None)
    if k is None or not stop:
        return {"outcome": "unknown", "why": "no bars after the decision" if k is None else "no stop"}
    entry = bars[k]["o"]
    risk = stop - entry
    if risk <= 0:
        return {"outcome": "unknown", "why": "the entry opened above the stop"}
    tgt = target if target else -10 ** 9
    for b in bars[k:]:
        if b["hm"] >= "15:55":
            return {"outcome": "neither", "entry": entry, "exit": b["o"], "r": round((entry - b["o"]) / risk, 3), "exit_hm": b["hm"]}
        if b["o"] >= stop:
            return {"outcome": "stop", "entry": entry, "exit": b["o"], "r": round((entry - b["o"]) / risk, 3), "exit_hm": b["hm"]}
        if b["h"] >= stop:
            return {"outcome": "stop", "entry": entry, "exit": stop, "r": round((entry - stop) / risk, 3), "exit_hm": b["hm"]}
        if b["o"] <= tgt:
            return {"outcome": "target", "entry": entry, "exit": b["o"], "r": round((entry - b["o"]) / risk, 3), "exit_hm": b["hm"]}
        if b["l"] <= tgt:
            return {"outcome": "target", "entry": entry, "exit": tgt, "r": round((entry - tgt) / risk, 3), "exit_hm": b["hm"]}
    last = bars[-1]
    return {"outcome": "neither", "entry": entry, "exit": last["c"], "r": round((entry - last["c"]) / risk, 3), "exit_hm": last["hm"],
            "note": "bars ended before 15:55"}


def evaluate_shadows(J: Log, api, today: str | None = None, max_days: int = 30, log=print) -> int:
    """Outcome of every experimental (shadow) entry whose session has closed: the same replay as a skipped candidate,
    for the side the strategy chose. Recorded as `<decision id>~SHADOW`; never edits the decision."""
    today = today or datetime.now(timezone.utc).astimezone(NY).date().isoformat()
    cutoff = (date.fromisoformat(today) - timedelta(days=max_days)).isoformat()
    now_ny = datetime.now(timezone.utc).astimezone(NY)
    todo = []
    for r in J.load():
        if r["kind"] != "decision" or r["data"].get("action") != "shadow-enter" or J.get(f"{r['id']}~SHADOW"):
            continue
        day = r["id"][3:13] if r["id"].startswith("SK-") else r["id"][10:20] if r["id"].startswith("DT-SHADOW-") else None
        if not day or not (cutoff <= day <= today) or (day == now_ny.date().isoformat() and now_ny.hour < 16):
            continue
        todo.append((r, day))
    cache, added = {}, 0
    for r, day in todo:
        d = r["data"]
        sym = d["instrument"]["ticker"]
        if (sym, day) not in cache:
            cache[(sym, day)] = _bars_for(api, sym, day)
        bars = cache[(sym, day)]
        hm = datetime.fromisoformat(d["decision_ts"].replace("Z", "+00:00")).astimezone(NY).strftime("%H:%M")
        pl = d.get("planned") or {}
        side = d.get("side") or ("LONG" if pl.get("side") in (None, "buy") else "SHORT")
        res = replay_side(bars, hm, side, pl.get("stop"), pl.get("target")) if bars else {"outcome": "unknown", "why": "no bars returned"}
        res.update(strategy=d.get("version"), side=side, method="next bar open after the decision, the strategy's own stop and target, "
                   "flat 15:55 (IEX 5-minute bars); an experiment, not a fill")
        J.append("shadow_outcome", f"{r['id']}~SHADOW", res, "Alpaca IEX 5-minute bars (learning job)", ref=r["id"])
        added += 1
        fc = J.get(f"FC-{r['id']}")
        if fc and res["outcome"] in CLASSES and not J.get(f"FC-{r['id']}~OUT"):
            J.append("forecast_outcome", f"FC-{r['id']}~OUT", {"outcome": res["outcome"], "r": res.get("r"),
                     "source": "replay of the shadow entry"}, "bot/learn/forecast.py", ref=fc["id"])
    if todo:
        log(f"shadow outcomes: {added} experimental entries replayed")
    return added


def shadow_summary(J: Log, since: str = "2026-12-07") -> dict:
    out = {}
    for r in J.load():
        if r["kind"] != "shadow_outcome" or r["data"].get("r") is None:
            continue
        dec = J.get(r["ref"])
        day = (dec["data"].get("decision_ts") or "")[:10] if dec else ""
        if day < since:
            continue
        out.setdefault(r["data"].get("strategy") or "?", []).append(r["data"]["r"])
    return {k: {"trades": len(v), "avg_r": round(fmean(v), 3), "win_rate": round(sum(x > 0 for x in v) / len(v), 2)} for k, v in out.items()}


def evaluate_skips(J: Log, api, today: str | None = None, max_days: int = 30, log=print) -> int:
    """Replay every skipped candidate whose session has closed and that has no outcome yet (idempotent)."""
    today = today or datetime.now(timezone.utc).astimezone(NY).date().isoformat()
    cutoff = (date.fromisoformat(today) - timedelta(days=max_days)).isoformat()
    todo = [r for r in J.load() if r["kind"] == "decision" and r["id"].startswith("SK-") and r["data"]["action"] == "skip"
            and cutoff <= r["id"][3:13] <= today and not J.get(f"{r['id']}~OPP")]
    cache, added = {}, 0
    now_ny = datetime.now(timezone.utc).astimezone(NY)
    for r in todo:
        day, sym = r["id"][3:13], r["data"]["instrument"]["ticker"]
        if day == now_ny.date().isoformat() and now_ny.hour < 16:
            continue                                            # the session is not over: no outcome yet
        if (sym, day) not in cache:
            cache[(sym, day)] = _bars_for(api, sym, day)
        bars = cache[(sym, day)]
        ts = datetime.fromisoformat(r["data"]["decision_ts"].replace("Z", "+00:00")).astimezone(NY).strftime("%H:%M")
        pl = r["data"]["planned"]
        res = replay(bars, ts, pl.get("stop"), pl.get("target")) if bars else {"outcome": "unknown", "why": "no bars returned"}
        res.update(skip_reason=r["data"].get("skip_reason"), reasonable="yes: the written rule called for this skip with the "
                   "information available then" if r["data"].get("skip_reason") else "no rule recorded",
                   method="next bar open after the decision, same stop and target, flat 15:55 (IEX 5-minute bars)")
        J.append("opportunity", f"{r['id']}~OPP", res, "Alpaca IEX 5-minute bars (close job)", ref=r["id"])
        added += 1
        fc = J.get(f"FC-{r['id']}")
        if fc and res["outcome"] in CLASSES:
            J.append("forecast_outcome", f"FC-{r['id']}~OUT", {"outcome": res["outcome"], "r": res.get("r"),
                     "source": "replay of the skipped candidate"}, "bot/learn/forecast.py", ref=fc["id"])
    if todo:
        log(f"opportunity review: {added} skipped candidates replayed")
    return added


def opportunity_summary(J: Log) -> dict:
    opp = [r for r in J.load() if r["kind"] == "opportunity"]
    known = [r["data"] for r in opp if r["data"].get("outcome") in CLASSES and r["data"].get("r") is not None]
    taken = [o["data"]["r"] for o in [J.get(f"{r['id']}~OUT") for r in J.load() if r["kind"] == "decision"
             and r["data"].get("strategy") == "skill-pack" and r["id"].startswith("DT-")] if o and o["data"].get("r") is not None]
    by_reason = {}
    for x in known:
        by_reason.setdefault((x.get("skip_reason") or "?").split(":")[0], []).append(x["r"])

    def ci(v):
        if len(v) < 2:
            return None
        m = fmean(v)
        sd = (sum((a - m) ** 2 for a in v) / (len(v) - 1)) ** 0.5
        t = t_critical(len(v) - 1)          # Student-t: 1.96 is too narrow for small samples
        return [round(m - t * sd / len(v) ** 0.5, 3), round(m + t * sd / len(v) ** 0.5, 3)]
    return {"skipped_replayed": len(opp), "skipped_with_outcome": len(known), "unknown": len(opp) - len(known),
            "skipped_avg_r": round(fmean([x["r"] for x in known]), 3) if known else None,
            "skipped_ci95": ci([x["r"] for x in known]), "taken_n": len(taken),
            "taken_avg_r": round(fmean(taken), 3) if taken else None, "taken_ci95": ci(taken),
            "by_reason": {k: {"n": len(v), "avg_r": round(fmean(v), 3)} for k, v in sorted(by_reason.items())},
            "min_to_judge": MIN_SCORED,
            "verdict": ("too few outcomes to judge the filter" if len(known) < MIN_SCORED or len(taken) < 10 else
                        "the skipped candidates did worse than the taken ones" if fmean([x["r"] for x in known]) < fmean(taken)
                        else "the skipped candidates did as well or better than the taken ones")}
