"""
ingest.py - turn the bots' own records into journal entries (idempotent: a source record becomes the same journal
id every time, so a re-run or a run after a crash adds only what is new).

Sources (all written by the bots themselves; nothing is invented):
    state/daytrade_live.json   trades (entries, exits, R, P&L) and skill_log (every skill-pack candidate, taken or
                               skipped, with the time machine's probabilities)
    state/costs.json           measured slippage per day trade
    state/runs.json            the long-term bot's decision each day (HOLD / TRADED / BLOCKED / HALTED / OFF)
    state/last_run.json        the latest long-term decision in full (weights, signal scores)
    state/alpaca_snapshot.json the long-term account's fills
    state/distributions.json   fund payouts the paper broker never credited

Records made before 4 Dec 2026 are backfilled: they carry only what the bots stored at the time, marked
`backfilled`, plus context computed from data published before the decision (the regime). Fields the bots did not
store are left empty with a note, never filled in after the fact.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from ..data import ROOT
from . import regime as RG
from .core import Log, journal, now_utc

NY = ZoneInfo("America/New_York")
STATE = ROOT / "state"
LIVE_FROM = "2026-12-04"            # records from this date are written by the live loop, not backfilled

# the rules in force on each date (git history: 1ef9def + 98f7b1a on 27 Nov changed the ORB rule)
ORB_PAIR_FROM = "2026-11-27"
EXPECT = {   # what each version's research said to expect per trade, written down before these trades were judged
    "orb@v0": {"avg_r": -0.021, "source": "H-001: 5,352 trades 2016-2026, -0.021R a trade (dead)"},
    "orb-pair@v1": {"avg_r": 0.027, "avg_r_backtest": 0.083, "p_stop_first": None,
                    "source": "H-006 / 19 - Scoreboard: +0.083R a trade over 2,368 trades 2016-2026, +0.027R deflated for 57 variants"},
    "skill-pack@v1": {"avg_r": None, "source": "H-007 testing: no validated expectation; the mechanical core replayed at -0.054R (H-033)"},
    "core@v1": {"cagr": 0.096, "worst_fall": -0.176, "source": "H-008: 1987-2026 about 9.6% a year, worst month-end fall -17.6%"},
}
THESIS = {
    "orb@v0": "Opening-range breakout on one ETF: a 5-minute close outside the 09:30-09:45 range starts a move that "
              "reaches 1.5x the range before the stop at the far side.",
    "orb-pair@v1": "SPY and QQQ breaking out of their 09:30-09:45 range the same way, with each one's 20-day trend, start "
                   "a move that reaches 3x the range more often than the far side of the range is hit.",
    "skill-pack@v1": "A 5-minute close above the 15-minute opening high in a large stock, checked by the news filter and "
                     "the time machine (past look-alike sessions), reaches 2R before the stop at mid-range.",
    "core@v1": "Over months, the asset classes with the best 3-, 6- and 12-month momentum keep outperforming T-bills; "
               "holding the top three above T-bills, risk-scaled, beats a fixed mix after costs.",
}


def _load(name, default=None):
    try:
        return json.loads((STATE / name).read_text())
    except Exception:  # noqa: BLE001
        return default


def _utc(day: str, hm: str) -> str:
    return f"{day}T{hm}:00Z"


def _et_to_utc(day: str, label: str) -> str:
    t = datetime.strptime(label.strip().upper(), "%I:%M %p").time()
    dt = datetime.combine(date.fromisoformat(day), t, tzinfo=NY).astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _ny_to_utc(day: str, hms: str) -> str:
    t = datetime.strptime(hms[:8], "%H:%M:%S").time()
    return datetime.combine(date.fromisoformat(day), t, tzinfo=NY).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def version_for(strategy: str, day: str) -> tuple[str, str]:
    if strategy.lower().startswith("skill"):
        return "skill-pack", "skill-pack@v1"
    if strategy.upper() == "ORB":
        return ("orb-pair", "orb-pair@v1") if day >= ORB_PAIR_FROM else ("orb", "orb@v0")
    return strategy.lower(), f"{strategy.lower()}@v1"


def instrument(sym: str) -> dict:
    etf = sym in ("SPY", "QQQ", "IWM", "DIA", "VOO", "IEFA", "IEF", "TLT", "VNQ", "GLDM", "PDBC", "SGOV")
    return {"ticker": sym, "id": f"US:{sym}", "asset_class": "ETF" if etf else "common stock", "venue": "US listed (Alpaca)"}


def _trade_id(t: dict) -> str:
    sid, _ = version_for(t.get("strategy", "ORB"), t["date"])
    return f"DT-{t['date']}-{sid}-{t['symbol']}-{t.get('entry_time', '').replace(':', '')}"


def _skill_id(x: dict) -> str:
    hm = datetime.strptime(x["time"].strip().upper(), "%I:%M %p").strftime("%H%M")
    return f"SK-{x['date']}-{x['symbol']}-{hm}"


def ingest_day_trades(J: Log, log=print) -> int:
    st = _load("daytrade_live.json", {}) or {}
    costs = {(c["date"], c["symbol"], c["side"]): c for c in (_load("costs.json", {}) or {}).get("trades", [])}
    days = {d["date"]: d["equity"] for d in st.get("days", [])}
    added = 0
    trades = st.get("trades", [])
    for i, t in enumerate(trades):
        sid, ver = version_for(t.get("strategy", "ORB"), t["date"])
        did = _trade_id(t)
        prev_days = [d for d in sorted(days) if d < t["date"]]
        same_day = [x for x in trades if x["date"] == t["date"]]
        reg = RG.classify(t["date"])
        dec = {
            "bot": "day-trader", "strategy": sid, "version": ver, "instrument": instrument(t["symbol"]),
            "action": "enter", "side": t["side"], "qty": t.get("qty"),
            "planned": {"stop": t.get("stop"), "target": t.get("target"), "risk_usd": t.get("risk")},
            "decision_ts": _utc(t["date"], t["entry_time"]) if t.get("entry_time") else None,
            "decision_ts_quality": "the fill time; the signal bar's time was not stored before 4 Dec 2026",
            "market_data_ts": None, "thesis": THESIS.get(ver), "expected": EXPECT.get(ver),
            "invalidation": ([f"stop {t['stop']}"] if t.get("stop") else ["stop at the far side of the opening range (level not stored)"])
                            + ["flat by 15:55 New York"],
            "evidence": _orb_evidence(st, t),
            "regime": reg, "regime_label": RG.label(reg),
            "portfolio": {"equity_prev_close": days[prev_days[-1]] if prev_days else (st.get("start_equity") or 100000.0),
                          "trades_that_day": len(same_day),
                          # the half-risk rule (24 Nov 2026) is about SPY and QQQ together, so only same-strategy trades count
                          "same_direction_before": sum(1 for x in same_day if x is not t and x["side"] == t["side"]
                                                       and x.get("strategy") == t.get("strategy")
                                                       and (x.get("entry_time") or "") < (t.get("entry_time") or ""))},
            "backfilled": t["date"] < LIVE_FROM, "source_index": i,
        }
        _, new = J.append("decision", did, dec, f"state/daytrade_live.json trades[{i}]")
        added += new
        if t.get("exit") is not None:
            c = costs.get((t["date"], t["symbol"], t["side"]))
            mins = None
            if t.get("entry_time") and t.get("exit_time"):
                d0 = datetime.fromisoformat(_utc(t["date"], t["entry_time"]).replace("Z", "+00:00"))
                d1 = datetime.fromisoformat(_utc(t.get("exit_date") or t["date"], t["exit_time"]).replace("Z", "+00:00"))
                mins = round((d1 - d0).total_seconds() / 60)
            out = {"status": "closed", "entry_price": t.get("entry"), "entry_ts": dec["decision_ts"],
                   "exit_price": t.get("exit"), "exit_ts": _utc(t.get("exit_date") or t["date"], t["exit_time"]) if t.get("exit_time") else None,
                   "exit_date": t.get("exit_date") or t["date"], "how": t.get("how"), "pnl_usd": t.get("pnl"), "r": t.get("r"),
                   "carried_overnight": bool(t.get("carried") or (t.get("exit_date") and t["exit_date"] != t["date"])),
                   "costs": ({k: c[k] for k in ("entry_bp", "exit_bp", "cost_r")} if c else None),
                   "holding_minutes": mins, "benchmark": "not applicable intraday: judged in R (risk units)"}
            _, new = J.append("outcome", f"{did}~OUT", out, f"state/daytrade_live.json trades[{i}]", ref=did)
            added += new
    return added


def _orb_entry(st: dict, t: dict) -> dict | None:
    if not str(t.get("strategy", "ORB")).upper().startswith("ORB"):
        return None
    return next((x for x in st.get("orb_log", []) if x.get("date") == t["date"] and x.get("symbol") == t["symbol"]
                 and x.get("decision") == "enter"), None)


def _orb_evidence(st: dict, t: dict) -> dict:
    ev = {"stored": [k for k in ("stop", "target", "risk") if t.get(k) is not None]}
    x = _orb_entry(st, t)
    if x:
        ev["orb"] = {"evidence": x.get("evidence"), "plan": x.get("plan"), "logged_at": f"{x['date']} {x.get('time')} New York"}
        ev["stored"].append("ORB decision log (opening ranges, breaks, trend line, plan)")
    return ev


def ingest_orb_skips(J: Log, log=print) -> int:
    """ORB pair decisions that did not become trades (skipped or blocked), with what the rule saw (from 7 Dec 2026)."""
    st = _load("daytrade_live.json", {}) or {}
    added = 0
    for i, x in enumerate(st.get("orb_log", [])):
        if x.get("decision") not in ("skip", "blocked", "shadow-enter"):
            continue
        tag = "SHADOW" if x["decision"] == "shadow-enter" else "SKIP"
        rid = f"DT-{tag}-{x['date']}-orb-pair-{x['symbol']}-{x.get('time', '').replace(':', '')}"
        dec = {"bot": "day-trader", "strategy": "orb-pair", "version": version_for("ORB", x["date"])[1],
               "instrument": instrument(x["symbol"]), "action": x["decision"],
               "skip_reason": None if x["decision"] == "shadow-enter" else x.get("why"), "shadow": x["decision"] == "shadow-enter",
               "side": ("LONG" if (x.get("plan") or {}).get("side") == "buy" else "SHORT") if x.get("plan") else None,
               "planned": x.get("plan"), "evidence": {"orb": {"evidence": x.get("evidence")}},
               "decision_ts": _ny_to_utc(x["date"], x.get("time") or "00:00:00"), "decision_ts_quality": "logged by the bot",
               "regime": None, "backfilled": False, "source_index": i}
        _, new = J.append("decision", rid, dec, f"state/daytrade_live.json orb_log[{i}]")
        added += new
    return added


def _bars_day(api, day: str) -> dict:
    """SPY and QQQ 5-minute bars of one session (IEX, as the live bot reads them), in the live bot's format."""
    import urllib.parse
    from datetime import datetime as _dt
    start = _dt.combine(date.fromisoformat(day), _dt.min.time(), tzinfo=NY).replace(hour=9, minute=30)
    q = urllib.parse.urlencode({"symbols": "SPY,QQQ", "timeframe": "5Min", "feed": "iex", "adjustment": "raw",
                                "start": start.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                "end": start.replace(hour=16).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "limit": 10000})
    r = api.call("GET", "/v2/stocks/bars?" + q, data=True)
    out = {}
    for s_, bs in (r.get("bars") or {}).items():
        out[s_] = [dict(b, hm=_dt.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY).strftime("%H:%M")) for b in bs]
    return out


def backfill_orb_evidence(J: Log, api, log=print, limit: int = 40) -> int:
    """Fuller trade checks for ORB trades from before the decision log existed (lesson L-008): rebuild what the rule
    saw from that day's bars (both opening ranges, the first breaks, the 20-day trend line before that day) and
    check the entry against the version's rule. Written as `<trade>~ENTRY`, labelled as reconstructed; the decision
    and its review are never edited."""
    from .. import daytrade_live as DL
    todo = [r for r in J.load() if r["kind"] == "decision" and r["id"].startswith("DT-") and r["data"].get("action") == "enter"
            and str(r["data"].get("strategy", "")).startswith("orb") and not (r["data"].get("evidence") or {}).get("orb")
            and not J.get(f"{r['id']}~ENTRY")][:limit]
    added, cache = 0, {}
    for r in todo:
        d = r["data"]
        day, sym = r["id"][3:13], d["instrument"]["ticker"]
        try:
            if day not in cache:
                bars = _bars_day(api, day)
                sma = DL.daily_sma(api, date.fromisoformat(day))
                cache[day] = (bars, sma)
            bars, sma = cache[day]
        except Exception as e:  # noqa: BLE001 - reconstruction is research; it never blocks the run
            log(f"entry check {r['id']}: bars unavailable ({type(e).__name__})")
            continue
        ev = DL.orb_evidence(bars, sym, sma)
        mine, other = ev.get("mine") or {}, ev.get("other") or {}
        side = "buy" if d.get("side") == "LONG" else "sell"
        fill_hm = datetime.fromisoformat(d["decision_ts"].replace("Z", "+00:00")).astimezone(NY).strftime("%H:%M") if d.get("decision_ts") else None
        b1, b2 = mine.get("break") or {}, other.get("break") or {}
        checks = {}
        if d.get("version") == "orb@v0":
            sig = b1.get("bar")
            checks["first break of its own range, same side"] = bool(sig) and b1.get("side") == side
        else:
            sig = max(b1.get("bar") or "", b2.get("bar") or "") or None
            checks["SPY and QQQ broke the same way"] = b1.get("side") == b2.get("side") == side
            bar = next((b for b in bars.get(sym, []) if b["hm"] == sig), None)
            if bar is not None and ev.get("sma20"):
                checks["with the 20-day trend"] = (bar["c"] > ev["sma20"]) == (side == "buy")
            else:
                checks["with the 20-day trend"] = None
        if sig and fill_hm:
            h, m = int(sig[:2]), int(sig[3:])
            close = f"{(h * 60 + m + 5) // 60:02d}:{(h * 60 + m + 5) % 60:02d}"
            late = f"{(h * 60 + m + 15) // 60:02d}:{(h * 60 + m + 15) % 60:02d}"
            checks["filled within 10 minutes of the signal bar's close"] = close <= fill_hm <= late
        known = [v for v in checks.values() if v is not None]
        verdict = "follows its rule" if known and all(known) else ("does not follow its rule: " + ", ".join(
            k for k, v in checks.items() if v is False)) if known else "not checkable from the bars"
        J.append("entry_check", f"{r['id']}~ENTRY", {"reconstructed": True, "evidence": ev, "signal_bar": sig, "fill_ny": fill_hm,
                 "checks": checks, "verdict": verdict, "version": d.get("version"),
                 "source": "Alpaca IEX 5-minute bars and SIP daily bars, fetched by the learning job (after the fact)"},
                 "bot/learn/ingest.py backfill_orb_evidence", ref=r["id"])
        added += 1
    if todo:
        log(f"entry checks: {added} past ORB trades reconstructed from bars")
    return added


def _taken_trade(st: dict, x: dict) -> dict | None:
    for t in st.get("trades", []):
        if t["date"] == x["date"] and t["symbol"] == x["symbol"] and t.get("strategy", "").lower().startswith("skill"):
            return t
    return None


def ingest_skill_decisions(J: Log, log=print) -> int:
    st = _load("daytrade_live.json", {}) or {}
    added = 0
    for i, x in enumerate(st.get("skill_log", [])):
        if not x.get("date") or not x.get("time"):
            continue
        sid = _skill_id(x)
        ts = _et_to_utc(x["date"], x["time"])
        taken = x.get("skip") is None and x.get("qty")
        act = ("shadow-enter" if x.get("shadow") else "enter") if taken else "skip"
        dec = {"bot": "day-trader", "strategy": "skill-pack", "version": "skill-pack@v1", "instrument": instrument(x["symbol"]),
               "action": act, "side": "LONG", "skip_reason": x.get("skip"), "shadow": bool(x.get("shadow")),
               "planned": {"entry": x.get("price"), "stop": x.get("stop"), "target": x.get("target"), "risk_usd": x.get("risk"),
                           "qty": x.get("qty")},
               "decision_ts": ts, "market_data_ts": ts, "decision_ts_quality": "the breakout bar's time as logged",
               "thesis": THESIS["skill-pack@v1"],
               "evidence": {"or_high": x.get("or_high"), "or_low": x.get("or_low"), "news": x.get("news"),
                            "time_machine": {"verdict": x.get("verdict"), "p_target": x.get("p_target"), "p_stop": x.get("p_stop"),
                                             "avg_r": x.get("avg_r"), "sessions": x.get("sessions"),
                                             "hist_trades": x.get("hist_trades"), "hist_avg_r": x.get("hist_avg_r")}},
               "backfilled": x["date"] < LIVE_FROM, "source_index": i}
        _, new = J.append("decision", sid, dec, f"state/daytrade_live.json skill_log[{i}]")
        added += new
        if x.get("p_target") is not None and x.get("p_stop") is not None:
            pt, ps = float(x["p_target"]), float(x["p_stop"])
            fc = {"forecaster": "skill-pack time machine", "target_variable": "first exit of a 2R bracket placed at the breakout "
                  "(stop at mid-range, flat by 15:55): target / stop / neither", "horizon": "same session, to 15:55 New York",
                  "probabilities": {"target": round(pt, 4), "stop": round(ps, 4), "neither": round(max(0.0, 1 - pt - ps), 4)},
                  "registered_at": ts, "decision": sid}
            _, new = J.append("forecast", f"FC-{sid}", fc, f"state/daytrade_live.json skill_log[{i}]", ref=sid)
            added += new
        t = _taken_trade(st, x) if taken else None
        if t and t.get("how"):
            res = {"hit target": "target", "stopped out": "stop"}.get(t["how"], "neither")
            _, new = J.append("forecast_outcome", f"FC-{sid}~OUT", {"outcome": res, "how": t["how"], "r": t.get("r"),
                                                                   "source": "the trade's own exit", "trade": _trade_id(t)},
                              "state/daytrade_live.json trades", ref=f"FC-{sid}")
            added += new
    return added


def ingest_long_term(J: Log, log=print) -> int:
    added = 0
    runs = (_load("runs.json", {}) or {}).get("runs", [])
    last = _load("last_run.json", {}) or {}
    for r in runs:
        rid = f"LT-{r['date']}"
        dec = {"bot": "long-term", "strategy": "core", "version": "core@v1", "action": r["status"].lower(),
               "equity": r.get("equity"), "equity_with_payouts": r.get("equity_with_distributions"),
               "thesis": THESIS["core@v1"], "expected": EXPECT["core@v1"], "horizon": "one month (the next month-end signal)",
               "backfilled": r["date"] < LIVE_FROM}
        if last.get("date") == r["date"]:
            dec.update({"weights_before": last.get("weights_before"), "weights_target": last.get("weights_target"),
                        "weights_after": last.get("weights_after"), "signal": last.get("signal"), "headline": last.get("headline"),
                        "orders": last.get("orders"), "problems": last.get("problems"), "data_through": last.get("data_through"),
                        "strategy_policy": last.get("strategy"), "shadow_signal": last.get("shadow_signal"),
                        "decision_ts": f"{r['date']}T{last.get('time', '00:00')}:00Z"})
            sig = (last.get("signal") or {}).get("scores") or {}
            held = [a for a, w in (last.get("weights_after") or {}).items() if w > 0.01 and a != "CASH"]
            if sig:
                ranked = sorted(sig, key=lambda a: -sig[a])
                dec["holdings_thesis"] = [{"asset": a, "score": round(sig[a], 4), "rank": ranked.index(a) + 1,
                                           "beats_cash": sig[a] > sig.get("CASH", 0),
                                           "invalidation": "drops out of the top 3 or below T-bills at the next month-end signal"}
                                          for a in held]
        else:
            dec["note"] = "only the status and equity were stored for this day"
        _, new = J.append("decision", rid, dec, "state/runs.json" + (" + state/last_run.json" if "signal" in dec else ""))
        added += new
    snap = _load("alpaca_snapshot.json", {}) or {}
    for o in snap.get("orders", []):
        fid = f"LT-FILL-{o['id']}"
        _, new = J.append("fill", fid, {"bot": "long-term", "symbol": o["symbol"], "side": o["side"],
                                        "qty": float(o.get("filled_qty") or 0), "price": float(o.get("filled_avg_price") or 0),
                                        "filled_at": o.get("filled_at"), "submitted_at": o.get("submitted_at"),
                                        "notional_requested": o.get("notional"), "type": o.get("type")}, "state/alpaca_snapshot.json")
        added += new
    for e in (_load("distributions.json", {}) or {}).get("entries", []):
        _, new = J.append("corporate_action", f"CA-{e['symbol']}-{e['ex_date']}", dict(e, note="paid by the fund, never credited "
                          "by Alpaca's paper account; reporting only"), "state/distributions.json")
        added += new
    return added


def long_term_evaluations(J: Log) -> int:
    """At the thesis horizon (a rebalance), judge the previous holdings from real fills: what each earned while held
    and against T-bills. Never before the horizon: a monthly thesis is not scored after two days."""
    fills = sorted([r["data"] for r in J.load() if r["kind"] == "fill" and r["data"]["bot"] == "long-term"],
                   key=lambda f: f["filled_at"] or "")
    if not fills:
        return 0
    by_day = {}
    for f in fills:
        by_day.setdefault(f["filled_at"][:10], []).append(f)
    days = sorted(by_day)
    added = 0
    for a, b in zip(days, days[1:]):
        buys = {f["symbol"]: f for f in by_day[a] if f["side"] == "buy"}
        sells = {f["symbol"]: f for f in by_day[b] if f["side"] == "sell"}
        rows = []
        for sym, f in buys.items():
            if sym in sells:
                ret = sells[sym]["price"] / f["price"] - 1
                rows.append({"symbol": sym, "held": f"{a} to {b}", "return": round(ret, 4), "result": "sold at the rebalance"})
            else:
                rows.append({"symbol": sym, "held": f"{a} onward", "return": None, "result": "still held: thesis still open"})
        _, new = J.append("evaluation", f"LT-EVAL-{b}", {"bot": "long-term", "horizon_reached": b, "positions": rows,
                                                         "rule": "judged at the next rebalance, from the account's own fills"},
                          "state/alpaca_snapshot.json fills", ref=f"LT-{a}" if J.get(f"LT-{a}") else None)
        added += new
    return added


def run(J: Log | None = None, log=print) -> dict:
    J = J or journal()
    if J.load() is not None and J.torn:
        log(f"journal: torn last line moved aside to {J.repair()}")
    n = {"day_trades": ingest_day_trades(J, log), "orb_skips": ingest_orb_skips(J, log),
         "skill_decisions": ingest_skill_decisions(J, log), "long_term": ingest_long_term(J, log)}
    n["long_term_evaluations"] = long_term_evaluations(J)
    n["total_records"] = len(J.load())
    n["at"] = now_utc()
    return n
