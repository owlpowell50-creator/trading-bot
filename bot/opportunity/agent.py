"""
agent.py - one scan of the Trading Opportunity Analyst (Financial Brain 41.0), start to finish.

  universe -> verified data (+ freshness) -> indicators -> rule setups -> independent risk gate -> explainable ranking
  -> duplicate and concentration handling -> up to N reported setups (never padded) -> immutable records -> report

Deterministic: no language model is used anywhere (none is configured for this repo). Written interpretation beyond the
rule text is marked PENDING in the report.
"""
from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta, timezone

from ..data import ROOT
from . import events as EV
from . import fundamentals as FU
from . import gate as GT
from . import indicators as I
from . import ledger as LG
from . import rank as RK
from . import setups as SU
from . import universe as UV
from .marketdata import NY

VERSION = "41.0"
STATE = ROOT / "state" / "opportunity"


def defaults():
    from ..killswitch import MAX_TRADE_RISK
    from ..daytrade_live import STALE_MIN, TRADE_RISK_USD
    try:
        from ..config import load
        cps = float(load().get("cost_bps", 10))
    except Exception:  # noqa: BLE001
        cps = 10.0
    return {"max_candidates": 5, "min_rr": 2.0, "min_price": 5.0,
            "min_dollar_volume": {"swing": 20e6, "long": 20e6, "day": 100e6}, "max_adv_fraction": 0.01,
            "risk_budget_usd": float(TRADE_RISK_USD), "kill_switch_risk_per_order": float(MAX_TRADE_RISK),
            "max_position_fraction": {"swing": 0.20, "long": 0.20, "day": 1.0},
            "risk_atr_band": {"swing": [0.5, 3.0], "long": [0.5, 8.0], "day": [0.05, 1.5]},
            "max_cost_fraction_of_risk": 0.10, "cost_bps_per_side": cps, "allow_short": False, "rules": None,
            "max_per_sector": 2, "max_corr": 0.85, "freshness_sessions": 0, "intraday_stale_minutes": float(STALE_MIN),
            "equity_fallback": 100000.0, "etfs": sorted(UV.ETFS), "lookback_days": 420}


# ------------------------------------------------------------------------------------------------ calendar
def _scan_mod():
    from ..skill_trader import pack
    return pack()[0]


def last_completed_session(now: datetime) -> str:
    sc = _scan_mod()
    ny = now.astimezone(NY)
    d = ny.date()
    if sc.trading_day(d)[0]:
        close = sc.session(d)[1]
        if ny.time() >= (datetime.combine(d, close) + timedelta(minutes=15)).time():
            return d.isoformat()
    d -= timedelta(days=1)
    while not sc.trading_day(d)[0]:
        d -= timedelta(days=1)
    return d.isoformat()


def sessions_after(day: str, n: int) -> str:
    """The date n NYSE sessions after `day` (for expiry and holding windows)."""
    sc = _scan_mod()
    d = date.fromisoformat(day)
    k = 0
    while k < n:
        d += timedelta(days=1)
        if sc.trading_day(d)[0]:
            k += 1
    return d.isoformat()


# ------------------------------------------------------------------------------------------------ context
def equity_for(horizon):
    try:
        if horizon == SU.DAY:
            st = json.loads((ROOT / "state" / "daytrade_live.json").read_text())
            return float(st["days"][-1]["equity"]), "day-trading paper account, state/daytrade_live.json " + st["days"][-1]["date"]
        r = json.loads((ROOT / "state" / "runs.json").read_text())["runs"][-1]
        return float(r["equity"]), "long-term paper account, state/runs.json " + r["date"]
    except Exception:  # noqa: BLE001
        return None, "no account record: the fallback equity is used for sizing"


def held_symbols():
    out = set()
    try:
        snap = json.loads((ROOT / "state" / "alpaca_snapshot.json").read_text())
        out |= {p["symbol"] for p in snap.get("positions", [])}
    except Exception:  # noqa: BLE001
        pass
    return out


def routing(setup, cfg):
    """Can this setup become a simulated paper order? Only if the target bot runs paper orders AND lists this rule as active."""
    from .. import strategy_config as SC
    bot = "day-trader" if setup["horizon"] == SU.DAY else "long-term"
    try:
        c = SC.get(bot)
    except Exception as e:  # noqa: BLE001
        return {"bot": bot, "allowed": False, "short_allowed": False, "detail": f"strategy configuration unreadable: {e}"}
    active = c.get("active") or []
    ok = c.get("mode") == "paper" and setup["rule_version"] in active
    short_ok = setup["setup_type"] == "orb_pair" or (cfg["allow_short"] and bot == "day-trader")
    why = (f"{bot} runs '{c.get('mode')}'" + (" (the owner's no-trade / cash paper policy since 7 Dec 2026)" if c.get("mode") != "paper" else "")
           + (f"; {setup['rule_version']} is not an active strategy of {bot}" if setup["rule_version"] not in active else ""))
    return {"bot": bot, "allowed": ok, "short_allowed": short_ok, "detail": "routing open" if ok else "routing closed: " + why}


def validation_for(rule):
    """Validation status of a rule: owner-adopted ledger hypothesis (alive) + the history replay's base rate."""
    v = {"validated": False, "historical_score": 0.0, "calibrated": None}
    try:
        val = json.loads((STATE / "validation.json").read_text()).get(rule) or {}
    except Exception:  # noqa: BLE001
        val = {}
    hid = val.get("hypothesis")
    status = None
    if hid:
        try:
            hyp = {h["id"]: h for h in json.loads((ROOT / "state" / "hypotheses.json").read_text())["hypotheses"]}
            status = (hyp.get(hid) or {}).get("status")
        except Exception:  # noqa: BLE001
            status = None
    br = val.get("base_rate")
    v["historical_score"] = float(val.get("historical_score", 0.0))
    v["validated"] = status == "alive"
    parts = [f"ledger {hid}: {status}" if hid else "no ledger hypothesis yet for this rule"]
    if br:
        parts.append(f"history replay {br['window']}: {br['triggered']} triggered, target 1 first {br['t1_first_rate']:.0%} of resolved, "
                     f"average {br['avg_net_r']:+.2f}R after costs ({br['note']})")
    else:
        parts.append("no historical base rate computed")
    parts.append("only the owner adopts a rule")
    v["detail"] = "; ".join(parts)
    return v


def _fresh_daily(bars, expected, cfg):
    last = bars[-1]["d"] if bars else None
    ok = last is not None and last >= expected
    return {"ok": ok, "detail": f"last completed session {last}, expected {expected}" + ("" if ok else " (stale or missing)"), "last_bar": last}


def _fresh_intraday(bars, now, cfg):
    if not bars:
        return {"ok": False, "detail": "no intraday bars today"}
    t = datetime.fromisoformat(bars[-1]["t"].replace("Z", "+00:00")) + timedelta(minutes=5) if "t" in bars[-1] else None
    if t is None:
        return {"ok": True, "detail": "offline bars (no timestamp)"}
    age = (now - t).total_seconds() / 60
    ok = age <= cfg["intraday_stale_minutes"]
    return {"ok": ok, "detail": f"newest bar closed {age:.1f} min ago (limit {cfg['intraday_stale_minutes']:.0f})", "last_bar": bars[-1]["hm"]}


def _gaps(bars, n=60):
    """Calendar gaps longer than 5 days inside the last n bars (missing sessions)."""
    out = []
    tail = bars[-n:]
    for a, b in zip(tail, tail[1:]):
        g = (date.fromisoformat(b["d"]) - date.fromisoformat(a["d"])).days
        if g > 5:
            out.append(f"gap of {g} days before {b['d']}")
    return out


def _corr(a, b, n=60):
    ra = [math.log(a[k] / a[k - 1]) for k in range(len(a) - n, len(a))]
    rb = [math.log(b[k] / b[k - 1]) for k in range(len(b) - n, len(b))]
    ma, mb = sum(ra) / n, sum(rb) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in ra))
    sb = math.sqrt(sum((x - mb) ** 2 for x in rb))
    return sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / (sa * sb) if sa and sb else 0.0


# ------------------------------------------------------------------------------------------------ the scan
def scan(spec, horizon, provider, now=None, cfg=None, sec=None, demo=False, record=True, write_notes=True, log=print):
    cfg = {**defaults(), **(cfg or {})}
    now = now or datetime.now(timezone.utc)
    scan_time = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    uni = UV.resolve(spec)
    members = uni["members"]
    syms = [m["symbol"] for m in members]
    meta = {m["symbol"]: m for m in members}
    expected = last_completed_session(now)
    start = (date.fromisoformat(expected) - timedelta(days=cfg["lookback_days"])).isoformat()
    res = {"version": VERSION, "scan_id": f"SCAN-{scan_time.replace(':', '').replace('-', '')[:13]}-{horizon}", "time": scan_time,
           "universe": {"spec": spec, "kind": uni["kind"], "count": len(syms), "limitations": uni["limitations"]}, "horizon": horizon,
           "provider": {"name": provider.name, "label": provider.label}, "config": {k: cfg[k] for k in
           ("max_candidates", "min_rr", "min_price", "min_dollar_volume", "risk_budget_usd", "max_position_fraction", "allow_short", "rules",
            "max_per_sector", "max_corr", "freshness_sessions", "cost_bps_per_side")},
           "expected_session": expected, "demo": demo, "model_interpretation": "PENDING: no authorized model provider is configured; "
           "every statement below is a deterministic rule output"}
    try:
        assets = provider.assets()
    except Exception as e:  # noqa: BLE001
        assets, res["assets_error"] = {}, f"{type(e).__name__}: {str(e)[:100]}"
    daily = provider.daily_bars(syms, start, now)
    intraday = {}
    ny = now.astimezone(NY)
    if horizon == SU.DAY:
        sc = _scan_mod()
        sess = sc.session(ny.date())
        if not sess or ny.strftime("%H:%M") < "09:45" or ny.strftime("%H:%M") >= "16:00":
            res["market"] = "closed or before the opening range is complete: no intraday setups are possible now"
        else:
            intraday = provider.intraday_bars(syms, ny.date(), now)
    sec = sec if sec is not None else FU.load()
    res["fundamentals_source"] = FU.SOURCE if sec else "SEC warehouse file not present: fundamentals UNKNOWN"
    try:
        from ..learn import regime as RG
        reg = RG.classify(ny.date().isoformat())
    except Exception as e:  # noqa: BLE001
        reg = {"note": f"regime unavailable: {type(e).__name__}"}
    res["regime"] = reg
    equity, eq_src = equity_for(horizon)
    res["equity_basis"] = {"usd": equity or cfg["equity_fallback"], "source": eq_src}
    held = held_symbols()
    counts = {"screened": len(syms), "with_data": 0, "fresh": 0, "setups_found": 0, "rejected": 0, "candidates": 0, "qualified": 0}
    found, problems = [], {}
    ctxs, cands = {}, []
    for s in syms:
        bars = daily.get(s) or []
        if not bars:
            problems[s] = "no daily bars from the provider"
            continue
        counts["with_data"] += 1
        dp = I.check_bars(bars) + _gaps(bars)
        if len(bars) < 252:
            dp.append(f"only {len(bars)} sessions (need 252)")
        fr = _fresh_daily(bars, expected, cfg)
        if horizon == SU.DAY:
            fr = _fresh_intraday(intraday.get(s) or [], now, cfg)
        if fr["ok"]:
            counts["fresh"] += 1
        if len(bars) < 60:
            problems[s] = "; ".join(dp)
            continue
        pk = I.daily_pack(bars)
        i = len(bars) - 1
        snap = I.snapshot(pk, i)
        rec = sec.get(s) if not meta[s].get("etf") else None
        fm = FU.metrics(rec, ny.date().isoformat()) if rec else {"available": False, "why": "ETF (no 10-K)" if meta[s].get("etf") else "not in the SEC warehouse"}
        fq = FU.quality(fm)
        ctxs[s] = {"pk": pk, "i": i, "snap": snap, "rec": rec, "fm": fm, "fq": fq, "fr": fr, "dp": dp}
        if horizon == SU.SWING:
            cands += SU.swing_setups(s, pk, i, allow_short=cfg["allow_short"], rules=cfg["rules"])
        elif horizon == SU.LONG:
            q = SU.quality_trend(s, pk, i, fm, fq)
            cands += [q] if q else []
        elif horizon == SU.DAY and intraday.get(s):
            ov = SU.orb_vwap(s, intraday[s], _scan_mod(), ny.strftime("%H:%M"), avg_daily_volume=pk["avgvol20"][i])
            cands += [ov] if ov else []
    if horizon == SU.DAY and intraday and all(intraday.get(x) for x in ("SPY", "QQQ")) and all(x in ctxs for x in ("SPY", "QQQ")):
        sma = {x: sum(ctxs[x]["pk"]["c"][-20:]) / 20 for x in ("SPY", "QQQ")}
        try:
            cands += [c for c in SU.orb_pair({x: intraday[x] for x in ("SPY", "QQQ")}, sma, equity or cfg["equity_fallback"],
                                             ny.date().isoformat()) if c["symbol"] in ctxs]
        except Exception as e:  # noqa: BLE001
            problems["orb_pair"] = f"{type(e).__name__}: {e}"
    for c in cands:
        s = c["symbol"]
        x = ctxs[s]
        rec, fm, fq, snap = x["rec"], x["fm"], x["fq"], x["snap"]
        counts["setups_found"] += 1
        hold_end = sessions_after(expected, max(1, c["expiry"]["sessions"] + c["hold_sessions"]))
        first = ny.date().isoformat() if horizon == SU.DAY else sessions_after(expected, 1)      # the window starts at the next session
        ew = FU.earnings_window(rec, first, hold_end) if rec else {"known": False, "why": "no SEC record (ETF): earnings dates unknown"}
        evs = EV.between(first, hold_end)
        rt = routing(c, cfg)
        val = validation_for(c["rule_version"])
        ctx = {"fresh": x["fr"], "asset": assets.get(s), "cik": (rec or {}).get("cik") or meta[s].get("cik"), "data_problems": x["dp"],
               "dvol20": snap["dollar_volume20"], "avgvol20": snap["avg_volume20"], "atr": snap["atr14"], "earnings": ew, "events": evs,
               "validation": val, "routing": rt, "held": held, "equity": equity or cfg["equity_fallback"]}
        g = GT.review(c, ctx, cfg)
        cat = {"earnings_overlap": bool(ew.get("overlaps")), "recent_filings": FU.disclosures(rec, ny.date().isoformat()) if rec else []}
        comp = RK.components(c, g, snap, reg, fq, val, cat, 0)
        found.append({"setup": c, "gate": g, "snapshot": snap, "fundamentals": {k: fm.get(k) for k in (
            "available", "why", "name", "cik", "sic_desc", "revenue_growth", "operating_margin", "fcf_margin", "accruals_to_assets",
            "debt_to_assets", "current_ratio", "roe", "latest_period_end", "stale", "last_annual_filing", "provenance") if k in fm},
            "quality": fq, "valuation": FU.valuation(fm, snap["close"]) if horizon == SU.LONG else None, "earnings": ew, "events": evs,
            "catalysts": cat, "components": comp, "score": RK.score(comp), "routing": rt, "validation": val,
            "sector": meta[s].get("sector") or ("ETF" if meta[s].get("etf") else (rec or {}).get("sic_desc")),
            "cik": ctx["cik"], "closes": x["pk"]["c"][-61:]})
    # duplicates: one setup per symbol (the best), one share class per company, sector cap, correlation overlap
    found.sort(key=lambda x: -x["score"])
    kept, by_cik, by_sector = [], {}, {}
    for f in found:
        st = f["gate"]["status"]
        if st == GT.REJECTED:
            continue
        s = f["setup"]["symbol"]
        why = None
        if any(k["setup"]["symbol"] == s for k in kept):
            why = "duplicate: a higher-ranked setup on the same symbol is already selected"
        elif f["cik"] and f["cik"] in by_cik and by_cik[f["cik"]] != s:
            why = f"duplicate share class of {by_cik[f['cik']]} (same SEC CIK)"
        elif f["sector"] and by_sector.get(f["sector"], 0) >= cfg["max_per_sector"]:
            why = f"sector cap: already {cfg['max_per_sector']} setups in {f['sector']}"
        else:
            for k in kept:
                c = _corr(f["closes"], k["closes"]) if len(f["closes"]) >= 61 and len(k["closes"]) >= 61 else 0.0
                if c > cfg["max_corr"]:
                    why = f"overlaps {k['setup']['symbol']} (60-day return correlation {c:.2f} > {cfg['max_corr']})"
                    break
        if why:
            f["gate"]["status"] = GT.REJECTED
            f["gate"]["reasons"].append("portfolio: " + why)
            continue
        if len(kept) < cfg["max_candidates"]:
            f["components"]["concentration"] = 1.0 if by_sector.get(f["sector"], 0) == 0 else 0.5
            f["score"] = RK.score(f["components"])
            kept.append(f)
            if f["cik"]:
                by_cik[f["cik"]] = s
            if f["sector"]:
                by_sector[f["sector"]] = by_sector.get(f["sector"], 0) + 1
        else:
            f["not_reported"] = "ranked below the top " + str(cfg["max_candidates"])
    kept.sort(key=lambda x: -x["score"])
    counts["rejected"] = sum(1 for f in found if f["gate"]["status"] == GT.REJECTED)
    counts["candidates"] = sum(1 for f in kept if f["gate"]["status"] == GT.CANDIDATE)
    counts["qualified"] = sum(1 for f in kept if f["gate"]["status"] == GT.QUALIFIED)
    res["counts"] = counts
    res["data_problems"] = problems
    res["provider_calls"] = len(getattr(provider, "calls", []))
    res["reported"] = kept
    res["rejected"] = [f for f in found if f["gate"]["status"] == GT.REJECTED]
    res["unreported"] = [f for f in found if f.get("not_reported")]
    res["decision"] = ("NO QUALIFYING SETUPS: staying in cash is the recommendation" if not kept else
                       f"{len(kept)} candidate setup(s) with UNCERTAIN outcome probability; {counts['qualified']} qualified for paper orders")
    reject_reasons = {}
    for f in res["rejected"]:
        for r in f["gate"]["reasons"]:
            key = r.split(":")[0]
            reject_reasons[key] = reject_reasons.get(key, 0) + 1
    res["reject_reasons"] = dict(sorted(reject_reasons.items(), key=lambda x: -x[1]))
    if record:
        L = LG.log(demo)
        LG.record_scan(L, res["scan_id"], {k: res[k] for k in ("version", "time", "universe", "horizon", "provider", "config", "expected_session",
                       "counts", "decision", "reject_reasons", "regime", "equity_basis", "fundamentals_source", "data_problems", "demo")}
                       | {"reported": [], "market": res.get("market")}, f"bot/opportunity scan ({provider.label})")
        ids = []
        for f in found:
            sid = LG.setup_id(f["setup"], scan_time)
            f["id"] = sid
            data = {"setup": f["setup"], "decision": f["gate"]["status"], "reported": f in kept, "rank_score": f["score"], "components": f["components"],
                    "gate": {k: f["gate"][k] for k in ("checks", "reasons", "reward_risk", "reward_risk_after_costs", "reward_risk_t2",
                                                         "cost_bp_round_trip", "sizing", "probability")},
                    "market_data": {"provider": provider.name, "label": provider.label, "snapshot": f["snapshot"]},
                    "fundamentals": f["fundamentals"], "earnings": f["earnings"], "events": f["events"]["events"], "validation": f["validation"],
                    "routing": f["routing"], "confidence": f["gate"]["probability"],
                    "risk_class": "research candidate" if f["gate"]["status"] != GT.QUALIFIED else "qualified for paper",
                    "decision_audit": LG.decision_audit(f["setup"]), "scan": res["scan_id"], "demo": demo}
            LG.record_setup(L, sid, data, res["scan_id"], "bot/opportunity scan")
            if f in kept:
                ids.append(sid)
        res["recorded_ids"] = ids
        res["log"] = str(L.path.relative_to(ROOT)) if L.path.is_relative_to(ROOT) else str(L.path)
        if not demo:
            _handoff(res)
    if write_notes:
        from . import report as RP
        res["note"] = RP.write_scan(res, demo=demo)
        RP.write_dashboard(demo=demo)
    return res


def _handoff(res):
    """The latest scan's candidates for each bot (they are informational: the bots never trade from this file)."""
    STATE.mkdir(parents=True, exist_ok=True)
    for bot, horizons in (("day_trader", (SU.DAY,)), ("long_term", (SU.SWING, SU.LONG))):
        if res["horizon"] not in horizons:
            continue
        items = [{"id": f.get("id"), "symbol": f["setup"]["symbol"], "rule": f["setup"]["rule_version"], "direction": f["setup"]["direction"],
                  "entry": f["setup"]["entry"]["price"], "stop": f["setup"]["stop"]["price"], "target1": f["setup"]["target1"]["price"],
                  "status": f["gate"]["status"], "routing": routing(f["setup"], defaults())["detail"]} for f in res["reported"]]
        (STATE / f"handoff_{bot}.json").write_text(json.dumps({"scan": res["scan_id"], "time": res["time"], "horizon": res["horizon"],
            "note": "Research candidates for the bot's records. No bot trades from this file; a rule trades only after the owner adopts it "
                    "and activates it with bot.strategy_config.", "items": items}, indent=1))
