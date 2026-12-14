"""check.py - the GO-LIVE CHECK: each criterion for each paper track, passed / failing / not yet measurable, with evidence.

    passed               the quarter is complete and the criterion met its (proposed or approved) threshold
    failing              the paper record already breaks the threshold, or the quarter ended without meeting it
    not yet measurable   the clock has not started, or the quarter is still running (shown with its progress)

A track is READY only when all eight criteria pass AND every threshold is approved by the owner. Ready means the
evidence package is built and the owner decides; nothing here or anywhere in tools/golive turns on real money.
Writes state/golive/status.json.
"""
from __future__ import annotations

import json
import math
import statistics as stt
from datetime import date

from . import approvals as A
from . import clock as K
from . import core as C
from . import rules as R

PASS, FAIL, NM = "passed", "failing", "not yet measurable"


def _crit(t: dict, status: str, value, evidence: list, progress: str = "") -> dict:
    return {"id": t["id"], "key": t["key"], "name": t["title"], "status": status, "value": value,
            "progress": progress, "evidence": [e for e in evidence if e]}


def expectation(st: dict, bot: str, version: str, before: str | None = None) -> dict | None:
    """The backtest expectation frozen for this version (the latest frozen on or before `before`)."""
    xs = [e for e in st.get("expectations", []) if e.get("kind") == "expectation" and e["data"].get("bot") == bot
          and e["data"].get("version") == version and (before is None or e["recorded_at"][:10] <= before)]
    return xs[-1] if xs else None


def _hard_limits() -> dict:
    try:
        from bot import risk_lock as RL
        return {"day-trader": float(RL.LIMITS["MAX_DRAWDOWN"]), "long-term": float(RL.LIMITS["MAX_DRAWDOWN_HALT_LONG_TERM"] or 0.25),
                "source": "bot/risk_lock.py"}
    except Exception:  # noqa: BLE001
        return {"day-trader": 0.08, "long-term": 0.25, "source": "fallback: bot/killswitch.py and 02 - Risk Limits.md values"}


def _maxdd(series: list) -> float:
    pk, worst = None, 0.0
    for _, v in series:
        pk = v if pk is None else max(pk, v)
        worst = min(worst, v / pk - 1)
    return worst


def combined_dd(st: dict, a: str, b: str) -> float | None:
    lt = dict(K.equity(st, "long-term")); dt = dict(K.equity(st, "day-trader"))
    x, y, rows = None, None, []
    for d in sorted(set(lt) | set(dt)):
        x, y = lt.get(d, x), dt.get(d, y)
        if x is not None and y is not None and a <= d <= b:
            rows.append((d, x + y))
    return _maxdd(rows) if rows else None


PREVIEW_FROM = "2026-12-01"     # the old fixed quarter's first day: previews of a not-started track start here


def _vm(x, v) -> bool:
    return v is None or x == v


def evaluate_track(st: dict, tr: dict, today: str) -> list:
    T = C.TH
    if not tr.get("started"):
        # Not on the clock: every criterion is "not yet measurable". The same measurements are still shown, over the
        # days since 1 Dec 2026, as a preview that counts toward nothing, so problems show up before a quarter starts.
        last = max(K.record_days(st, tr["bot"]) or {PREVIEW_FROM})
        a = max(PREVIEW_FROM, tr.get("since") or PREVIEW_FROM) if tr.get("version") else PREVIEW_FROM
        b = max(a, min(today, last))
        pv = {**tr, "started": True, "start": a, "as_of": b, "complete": False, "days_done": len(C.trading_days(a, b)),
              "quarter_end": C.add_trading_days(a, T["quarter_days"]["value"]["trading_days"]), "review_on": "-"}
        out = []
        for c in evaluate_track(st, pv, today):
            ev = [tr["why"], f"Preview over {a} to {b}, counted toward no quarter (would be: {c['status']}):"] + c["evidence"][(1 if c["key"] == "quarter_days" else 0):]
            out.append({**c, "status": NM, "progress": f"clock not started · preview: {c['status']}", "preview_status": c["status"], "evidence": ev})
        return out
    bot, v, a, b, done = tr["bot"], tr["version"], tr["start"], tr["as_of"], tr["complete"]
    vn = v or "any strategy"
    n_need = T["quarter_days"]["value"]["trading_days"]
    out = [_crit(T["quarter_days"], PASS if done else NM, tr["days_done"],
                 [f"first approved paper trade {a}; {tr['days_done']} of {n_need} trading days to {b}",
                  f"quarter ends {tr['quarter_end']}, owner's review from {tr['review_on']}", tr.get("approval")],
                 f"day {tr['days_done']} of {n_need}")]

    # 2. minimum trades
    mt = T["min_trades"]["value"]
    if bot == "day-trader":
        trades = [t for t in K.dt_trades(st) if a <= t["date"] <= b and _vm(t["version"], v)]
        n, need, ok = len(trades), mt["day-trader"], len(trades) >= mt["day-trader"]
        ev = [f"{n} closed paper trades by {vn} since {a} (state/daytrade_live.json, matched to their journal decisions)"]
    else:
        decs = [r for r in K.lt_decisions(st, v) if a <= r["id"][3:13] <= b]
        sig = {}
        for r in decs:
            sd = ((r["data"].get("signal") or {}).get("date")) or r["id"][3:13]
            sig.setdefault(sd, False)
            sig[sd] = sig[sd] or r["data"].get("action") == "traded"
        n, need = len(sig), mt["long-term"]
        ok = n >= need and sum(sig.values()) >= mt["long-term_with_orders"]
        ev = [f"{n} month-end rebalance decisions by {vn} since {a}, {sum(sig.values())} with orders (state/learn/journal.jsonl)"]
    out.append(_crit(T["min_trades"], PASS if ok and done else FAIL if done else NM, n, ev, f"{n} of {need}"))

    # 3. out-of-sample consistency with the frozen backtest
    exp = expectation(st, bot, v, before=a)
    zmin = T["oos_consistency"]["value"]["z_min"]
    if not exp:
        out.append(_crit(T["oos_consistency"], FAIL, None,
                         [f"no backtest expectation for {vn} was frozen before its quarter began on {a} (python -m tools.golive expect): "
                          "this criterion cannot pass for this track; a new track needs one frozen first"]))
    else:
        e = exp["data"]
        if e["unit"] == "r_per_trade":
            xs = [float(t["r"]) for t in K.dt_trades(st) if a <= t["date"] <= b and _vm(t["version"], v) and t.get("r") is not None]
            min_n = mt["day-trader"]
        else:
            ser = [x for x in K.equity(st, bot) if a <= x[0] <= b]
            xs = [ser[i][1] / ser[i - 1][1] - 1 for i in range(1, len(ser))]
            min_n = 40
        if xs:
            m = stt.mean(xs)
            z = (m - e["mean"]) / (e["sd"] / math.sqrt(len(xs))) if e["sd"] else 0.0
        else:
            m, z = None, None
        st_ = FAIL if (z is not None and len(xs) >= min_n and z < zmin) else PASS if (done and z is not None and len(xs) >= min_n) else \
            FAIL if done else NM
        ev = [f"frozen {exp['recorded_at'][:10]} from {e.get('source')}: {e['mean']:+.5f} ± {e['sd']:.5f} per {e['unit'].replace('_', ' ')}",
              f"paper: {len(xs)} observations, mean {m:+.5f}, z = {z:+.2f} (needs ≥ {zmin}, from {min_n}+ observations)" if m is not None
              else "paper: no observations yet"]
        out.append(_crit(T["oos_consistency"], st_, None if z is None else round(z, 3), ev,
                         f"z {z:+.2f}, n {len(xs)}" if z is not None else "no data"))

    # 4. drawdown
    lim = _hard_limits()
    ser = [x for x in K.equity(st, bot) if a <= x[0] <= b]
    prior = [x for x in K.equity(st, bot) if x[0] < a]
    if prior:
        ser = [prior[-1]] + ser
    dd = _maxdd(ser) if ser else 0.0
    cdd = combined_dd(st, a, b)
    halted = bool((st.get("halt") or {}).get("halted")) if bot == "day-trader" else False
    kill = (st.get("cro_kill") or {})
    killed = bool(kill.get("tripped")) and (kill.get("at") or "")[:10] >= a
    bt = (exp or {}).get("data", {}).get("worst_dd")
    cap = bt * T["drawdown"]["value"]["backtest_worst_multiple"] if bt else None
    bad = []
    if -dd >= lim[bot]:
        bad.append(f"fell {dd:.1%}, at or beyond the hard limit -{lim[bot]:.0%}")
    if cdd is not None and cdd <= -0.10:
        bad.append(f"both bots together fell {cdd:.1%} (limit -10%)")
    if halted or killed:
        bad.append("a kill switch tripped during the quarter")
    if cap is not None and -dd > cap:
        bad.append(f"fell {dd:.1%}, beyond the backtest's worst -{cap:.1%}")
    st_ = FAIL if bad else (PASS if done and cap is not None else FAIL if done else NM)
    ev = [f"worst fall from the paper peak since {a}: {dd:.1%} (hard limit -{lim[bot]:.0%}, {lim['source']})",
          f"both bots together: {cdd:.1%} (limit -10%, bot/combined.py)" if cdd is not None else "",
          f"backtest worst: -{cap:.1%}" if cap is not None else "backtest worst: none frozen (needed to pass)",
          "kill switches: " + ("TRIPPED" if halted or killed else "never tripped in the quarter")] + bad
    out.append(_crit(T["drawdown"], st_, round(dd, 4), ev, f"{dd:.1%}"))

    # 5. missed runs and errors
    due = [d for d in C.trading_days(a, today) if d < today]
    have = K.record_days(st, bot)
    missed = [d for d in due if d not in have]
    errs = []
    if bot == "long-term":
        errs = [r["date"] for r in (st.get("runs") or {}).get("runs", []) if a <= r["date"] <= b
                and any(w in str(r.get("status", "")).upper() for w in ("ERROR", "FAIL", "SKIP"))]
        errs += [r["id"][3:13] for r in K.lt_decisions(st) if a <= r["id"][3:13] <= b and r["data"].get("problems")]
    expl = {e["data"].get("date") for e in st.get("explanations", []) if e.get("kind") == "explanation" and e["data"].get("bot") == bot}
    une = sorted({d for d in missed + errs if d not in expl})
    rv = T["runs"]["value"]
    bad = len(missed) > rv["max_missed_days"] or len(une) > rv["max_unexplained"]
    out.append(_crit(T["runs"], FAIL if bad else PASS if done else NM, {"missed": len(missed), "errors": len(errs), "unexplained": len(une)},
                     [f"{len(due)} trading days due since {a}; missed: {', '.join(missed) or 'none'}",
                      f"runs reporting an error: {', '.join(sorted(set(errs))) or 'none'}",
                      f"unexplained: {', '.join(une) or 'none'} (explain with python -m tools.golive explain)"],
                     f"{len(missed)} missed, {len(une)} unexplained"))

    # 6. kill-switch drills
    dr = [x for x in st.get("drills", []) if x.get("kind") == "drill"]
    inq = [x for x in dr if a <= x["data"]["at"][:10] <= b]
    last = dr[-1]["data"] if dr else None
    age = (date.fromisoformat(today) - date.fromisoformat(last["at"][:10])).days if last else None
    weeks = sorted({date.fromisoformat(d).isocalendar()[:2] for d in C.trading_days(a, b)})
    covered = {date.fromisoformat(x["data"]["at"][:10]).isocalendar()[:2] for x in inq if x["data"]["passed"]}
    gaps = [w for w in weeks if w not in covered and w != date.fromisoformat(today).isocalendar()[:2]]
    failed = [x["id"] for x in inq if not x["data"]["passed"]]
    kv = T["kill_drill"]["value"]
    bad = failed or (age is None or age > kv["max_age_days"]) or gaps
    out.append(_crit(T["kill_drill"], FAIL if bad else PASS if done else NM, {"drills": len(inq), "last_age_days": age},
                     [f"{len(inq)} drills in the quarter, failed: {', '.join(failed) or 'none'} (state/golive/drills.jsonl)",
                      f"latest drill {last['at'] if last else 'never'}: {'passed' if last and last['passed'] else 'FAILED' if last else '-'}, {age} days old (max {kv['max_age_days']})" if last else "no drill has run yet",
                      f"weeks without a passed drill: {', '.join(f'{y}-W{w:02d}' for y, w in gaps) or 'none'}"],
                     f"{len(inq)} drills, last {age} days ago" if last else "no drill yet"))

    # 7. costs and slippage
    cv = T["costs"]["value"]
    if bot == "day-trader":
        costs = st.get("costs") or {}
        model = float((exp or {}).get("data", {}).get("cost_bp") or costs.get("assumed_round_trip_bp") or 2.0)
        rows = [x for x in costs.get("trades", []) if a <= x.get("date", "") <= b and x.get("entry_bp") is not None]
        rts = [float(x["entry_bp"]) + float(x.get("exit_bp") or 0) for x in rows]
        avg = stt.mean(rts) if rts else None
        need = cv["min_measured"]["day-trader"]
        bad = avg is not None and len(rts) >= need and avg > model * cv["max_multiple"]
        st_ = FAIL if bad else PASS if (done and avg is not None and len(rts) >= need) else FAIL if done else NM
        out.append(_crit(T["costs"], st_, None if avg is None else round(avg, 2),
                         [f"model {model:g} bp a round trip; limit {model * cv['max_multiple']:g} bp",
                          f"measured {avg:.2f} bp over {len(rts)} trades since {a} (state/costs.json, tools/costs.py)" if avg is not None
                          else "no fills measured in the quarter yet", f"needs {need}+ measured trades"],
                         f"{avg:.2f} bp of {model * cv['max_multiple']:g}" if avg is not None else "no fills yet"))
    else:
        out.append(_crit(T["costs"], FAIL if done else NM, None,
                         ["the long-term bot does not yet record the price it decided at, so its slippage cannot be measured: "
                          "it needs a decision price on each order (bot/live.py) before this criterion can pass",
                          f"model {float((exp or {}).get('data', {}).get('cost_bp') or 10):g} bp a side (02 - Risk Limits.md cost_bps)"],
                         "not measured"))

    # 8. rule-following
    au = R.audit(st, bot, a, b, v)
    nv = len(au["violations"])
    bad = nv > 0
    out.append(_crit(T["rule_following"], FAIL if bad else PASS if (done and au["checked"]) else FAIL if done else NM,
                     {"checked": au["checked"], "compliant": au["compliant"], "overrides": au["override"], "skipped": au["skipped"],
                      "rule": au["rule"], "unverifiable": au["unverifiable"]},
                     [f"{au['compliant']} of {au['checked']} trades followed {vn} exactly since {a}",
                      f"overrides {au['override']}, skipped steps {au['skipped']}, rules broken {au['rule']}, unverifiable {au['unverifiable']}"]
                     + [f"{x['date']} {x['kind']}: {x['what']}" + (f" (explained: {x['explanation']})" if x.get("explanation") else "")
                        for x in au["violations"][:8]],
                     f"{au['compliant']}/{au['checked']} followed"))
    return out


def pre_quarter(st: dict, today: str) -> dict:
    """What the record shows before any clock runs: useful early warnings (not part of any verdict)."""
    a = C.trading_days("2026-12-01", today)
    out = {}
    for bot in C.BOTS:
        have = K.record_days(st, bot)
        due = [d for d in a if d < today]
        out[bot] = {"missed_since_1_dec": [d for d in due if d not in have],
                    "last_record": max(have) if have else None}
    dr = [x for x in st.get("drills", []) if x.get("kind") == "drill"]
    out["last_drill"] = {"at": dr[-1]["data"]["at"], "passed": dr[-1]["data"]["passed"]} if dr else None
    return out


def build(st: dict | None = None, today: str | None = None, approved=None) -> dict:
    st = st if st is not None else C.load_state()
    today = today or date.today().isoformat()
    props = A.proposals()
    ths = [{**t, "fingerprint": C.fingerprint(t), "approval": A.threshold_status(t, props)} for t in C.THRESHOLDS]
    all_approved = all(t["approval"]["state"] == "approved" for t in ths)
    tracks = []
    for tr in K.tracks(st, today, approved):
        crit = evaluate_track(st, tr, today)
        ok = all(c["status"] == PASS for c in crit)
        tr = {**tr, "criteria": crit, "counts": {s: sum(1 for c in crit if c["status"] == s) for s in (PASS, FAIL, NM)},
              "ready": ok and all_approved,
              "verdict": ("READY: evidence package built; waiting for the owner's decision" if ok and all_approved else
                          "All criteria pass, but some thresholds are not yet approved by the owner" if ok else
                          "Not ready: a criterion is failing" if any(c["status"] == FAIL for c in crit) else
                          "Quarter running: on track so far" if tr.get("started") else "Clock not started")}
        tracks.append(tr)
    return {"generated": today, "thresholds": ths, "thresholds_all_approved": all_approved,
            "approval_list_available": A.available(), "tracks": tracks, "pre_quarter": pre_quarter(st, today),
            "earliest_review": K.earliest_review(today),
            "rule": "The owner decides on real money after a full quarter of paper results. No agent switches to real money, "
                    "opens or connects a real-money account, or changes a risk limit."}


def write(res: dict) -> None:
    C.G.mkdir(parents=True, exist_ok=True)
    C.STATUS.write_text(json.dumps(res, indent=1, default=str) + "\n")
    C.THRESHOLDS_FILE.write_text(json.dumps({"status": "PROPOSED until approved on the owner's approval list",
                                             "written": "2026-12-14", "thresholds": res["thresholds"]}, indent=1, default=str) + "\n")
