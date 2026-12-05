"""
agent.py - the Technical Market Analyst (Financial Brain 45.0): one ticker, a watchlist, a sector or industry, or the
paper portfolio, analysed on daily AND weekly charts, with an explainable assessment, conditional levels and a record.

Reuses Financial Brain 41.0 (bot/opportunity): market data (Alpaca, verified), universes, calendar and freshness, SEC
fundamentals, costs and sizing, outcome evaluation. Reads, never writes: FB42's portfolio risk agent (tools/risk42,
optional: needs numpy and pandas), FB43's news output when it exists, the bots' strategy configuration (routing).
No language model is used: every sentence is generated from the calculations.
"""
from __future__ import annotations

import json
import urllib.parse
from datetime import date, datetime, timedelta, timezone

from ..data import ROOT
from ..opportunity import agent as OA
from ..opportunity import fundamentals as FU
from ..opportunity import indicators as I
from ..opportunity import universe as UV
from ..opportunity.marketdata import NY
from . import analysis as A
from . import memory as M
from . import signal as S
from . import weekly as WK

VERSION = "45.0"
STATE = ROOT / "state" / "technical"
FILTERS = {"all": None, "bullish-alignment": "weekly bullish / daily bullish", "bearish-alignment": "weekly bearish / daily bearish",
           "support-tests": "support", "resistance-breakouts": "breakout", "momentum-reversals": "reversal"}


def defaults():
    c = OA.defaults()
    c.update({"lookback_days": 1100})
    return c


def corporate_actions(provider, sym, start):
    """Splits and dividends from Alpaca (/v1/corporate-actions); prices are already adjusted for them."""
    api = getattr(provider, "api", None)
    if api is None:
        return {"note": f"{provider.label} data: no corporate-action feed"}
    try:
        q = {"symbols": sym, "types": "forward_split,reverse_split,cash_dividend", "start": start, "limit": 50}
        r = api.call("GET", "/v1/corporate-actions?" + urllib.parse.urlencode(q), data=True)
        ca = r.get("corporate_actions") or {}
        splits = [{"date": x.get("ex_date"), "ratio": f"{x.get('new_rate')}:{x.get('old_rate')}"} for k in ("forward_splits", "reverse_splits")
                  for x in ca.get(k, [])]
        divs = ca.get("cash_dividends", [])
        return {"splits": splits, "dividends": len(divs), "last_dividend": max((x.get("ex_date") for x in divs), default=None),
                "source": "Alpaca /v1/corporate-actions"}
    except Exception as e:  # noqa: BLE001 - informational
        return {"error": f"{type(e).__name__}: {str(e)[:80]}"}


def holdings():
    """The bots' paper positions only (owner's rule 11: never a personal brokerage account)."""
    out = {}
    try:
        snap = json.loads((ROOT / "state" / "alpaca_snapshot.json").read_text())
        for p in snap.get("positions", []):
            out[p["symbol"]] = {"account": "long-term paper (Alpaca)", "qty": p.get("qty"), "taken_at": snap.get("taken_at")}
    except Exception:  # noqa: BLE001
        pass
    return out


def risk_check(sym, notional):
    """FB42's advisory check (claude-3, tools/risk42). Optional: needs numpy, pandas and a price file for the symbol."""
    try:
        from tools.risk42.__main__ import check_trade
        from tools.risk42 import data as RD
        r = check_trade(sym, notional, RD.from_alpaca_snapshot())
        return {"source": "tools/risk42 check_trade (Financial Brain 42.0)", "vol_before": round(r["vol_before"], 4), "vol_after": round(r["vol_after"], 4),
                "beta_after": round(r["beta_after"], 3), "warnings": r["warnings"]}
    except Exception as e:  # noqa: BLE001
        return {"source": "tools/risk42", "unavailable": f"{type(e).__name__}: {str(e)[:90]}"}


def news_context(sym, now=None):
    """Context from Financial Brain 43.0 (claude-1, bot/news): state/news/catalysts.json - recent headlines for the symbol and
    major scheduled macro releases in the next 7 days. Context only: news is never a trigger and never changes a signal."""
    p = ROOT / "state" / "news" / "catalysts.json"
    if not p.exists():
        return {"source": "Financial Brain 43.0 news agent", "note": "no state/news/catalysts.json in the repo"}
    try:
        d = json.loads(p.read_text())
        now = now or datetime.now(timezone.utc)
        soon = (now + timedelta(days=7)).isoformat()
        items = [{k: x.get(k) for k in ("headline", "category", "materiality", "published_at", "event_id")}
                 for x in d.get("watch_news", []) if x.get("symbol") == sym][:3]
        macro = [{k: x.get(k) for k in ("name", "at_ny", "note")} for x in d.get("upcoming", [])
                 if x.get("major") and now.isoformat() <= (x.get("at") or "") <= soon][:4]
        today = now.date().isoformat()
        dates = [{k: x.get(k) for k in ("date", "headline", "source")} for x in d.get("company_dates", [])
                 if x.get("symbol") == sym and (x.get("date") or "") >= today][:2]
        return {"source": "state/news/catalysts.json (Financial Brain 43.0)", "generated": d.get("generated"), "items": items, "macro_next_7_days": macro,
                "company_dates": dates,
                "note": "context only: news never triggers or changes a technical signal"}
    except Exception as e:  # noqa: BLE001
        return {"source": "state/news/catalysts.json", "error": f"{type(e).__name__}: {str(e)[:80]}"}


SUPPORTIVE, NEGATIVE, NEUTRAL, INSUFFICIENT = "SUPPORTIVE", "NEGATIVE", "NEUTRAL", "INSUFFICIENT"


def stance(sym, daily, now=None, held=False):
    """A one-word technical view for other agents (FB46's CIO pipeline asked for it), from the same analysis as a report:
    SUPPORTIVE  a BUY CANDIDATE, or both trends bullish with net bullish evidence of at least 2 families
    NEGATIVE    a SELL / REDUCE call, or both trends bearish
    INSUFFICIENT stale, invalid or short price history
    NEUTRAL     everything else
    The rules behind it (ta-signal@1) were NOT supported by their pre-registered replay (finding F-018): use the stance as a
    description of the chart, never as a signal with an edge. Pure: no network, no records, no notes."""
    now = now or datetime.now(timezone.utc)
    r = analyze_bars(sym, daily, now, held=held)
    sig = r.get("signal") or {}
    if not r.get("daily") or sig.get("reason") in ("stale data", "insufficient price history"):
        return {"symbol": sym, "stance": INSUFFICIENT, "assessment": r["assessment"], "evidence": [r.get("reason") or sig.get("reason") or "no analysis"],
                "rule_version": S.VERSION}
    w, d = r["weekly"]["trend"]["view"], r["daily"]["trend"]["view"]
    ev = sig.get("evidence") or {"families": [], "net": 0}
    if r["assessment"] == S.BUY or (w == d == "bullish" and ev.get("net", 0) >= 2):
        st = SUPPORTIVE
    elif r["assessment"] == S.SELL or (w == d == "bearish"):
        st = NEGATIVE
    else:
        st = NEUTRAL
    lines = [f"weekly trend {w}, daily trend {d} ({sig.get('alignment')})"] + [f"{f['family']}: {f['stance']} - {f['why']}" for f in ev["families"]]
    from . import history as HI
    return {"symbol": sym, "stance": st, "assessment": r["assessment"], "as_of": r["daily"]["as_of"], "close": r["daily"]["close"],
            "evidence": lines, "strength": ev.get("strength"), "rule_version": S.VERSION, "rule_history": HI.record_summary(),
            "note": "a description of the chart, not a forecast; the rule version has no measured edge"}


SPLIT_RATIOS = (2, 3, 4, 5, 8, 10, 1.5, 20)


def split_suspects(daily, n=260):
    """Adjustment check: an overnight jump that matches a split ratio within 3% (2:1, 3:1, 1:2 ...) in the last n bars
    suggests an UNADJUSTED split, which would corrupt every level and average. Reported as a data problem (no signal):
    a genuine 50% gap is rare, and treating it as suspect costs at most a missed signal."""
    out = []
    tail = daily[-n:]
    for a, b in zip(tail, tail[1:]):
        if a["c"] <= 0 or b["o"] <= 0:
            continue
        r = b["o"] / a["c"]
        for q in SPLIT_RATIOS:
            if abs(r * q - 1) < 0.03 or abs(r / q - 1) < 0.03:
                out.append(f"possible unadjusted split on {b['d']}: open/previous close {r:.3f} (~1:{q} or {q}:1); verify the adjustment")
                break
    return out


def analyze_bars(sym, daily, now, held=False, hypothetical=False, regime=None, equity=None, cfg=None, meta=None):
    """The analysis of one symbol from its completed daily bars. Pure apart from the calendar: used live and in tests."""
    cfg = cfg or defaults()
    expected = OA.last_completed_session(now)
    problems = I.check_bars(daily) + OA._gaps(daily) + split_suspects(daily)
    fresh = OA._fresh_daily(daily, expected, cfg)
    if problems:
        fresh = {"ok": False, "detail": "invalid bars: " + "; ".join(problems[:3])}
    weeks_all = WK.aggregate(daily)
    weeks = WK.completed(weeks_all)
    if len(daily) < 60 or len(weeks) < 30:
        return {"symbol": sym, "assessment": S.NOTRADE, "reason": f"only {len(daily)} daily bars: too short to analyse", "fresh": fresh,
                "data_problems": problems, "daily": None, "weekly": None}
    D = A.analyze_tf(daily, A.DAILY)
    W = A.analyze_tf(weeks, A.WEEKLY)
    ctx = {"held": held, "hypothetical": hypothetical, "fresh": fresh, "regime": regime, "equity": equity}
    sig = S.decide(sym, W, D, ctx, cfg)
    return {"symbol": sym, "assessment": sig["assessment"], "signal": sig, "daily": D, "weekly": W, "fresh": fresh, "data_problems": problems,
            "weekly_last_incomplete": None if weeks_all[-1]["complete"] else {"week": weeks_all[-1]["week"], "sessions": weeks_all[-1]["sessions"],
                                                                              "note": "the current week is not complete: excluded from confirmed weekly signals"},
            "held": held, "hypothetical": hypothetical, "expected_session": expected, "meta": meta or {}}


def run(spec, provider, now=None, mode="all", held_override=None, hypothetical=False, cfg=None, sec=None, record=True, demo=False, write_notes=True):
    """Analyse every symbol of a universe spec (or 'portfolio'); record each signal; write the notes."""
    cfg = {**defaults(), **(cfg or {})}
    now = now or datetime.now(timezone.utc)
    when = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    held = holdings()
    if spec == "portfolio":
        uni = {"spec": "portfolio", "kind": "portfolio", "members": [{"symbol": s, "etf": s in UV.ETFS} for s in held],
               "limitations": ["the bots' Alpaca paper positions only (state/alpaca_snapshot.json)"]}
    else:
        uni = UV.resolve(spec)
    syms = [m["symbol"] for m in uni["members"]]
    meta = {m["symbol"]: m for m in uni["members"]}
    expected = OA.last_completed_session(now)
    start = (date.fromisoformat(expected) - timedelta(days=cfg["lookback_days"])).isoformat()
    daily = provider.daily_bars(syms, start, now)
    try:
        assets = provider.assets()
    except Exception:  # noqa: BLE001
        assets = {}
    sec = sec if sec is not None else FU.load()
    try:
        from ..learn import regime as RG
        regime = RG.classify(now.astimezone(NY).date().isoformat())
    except Exception as e:  # noqa: BLE001
        regime = {"note": f"regime unavailable: {type(e).__name__}"}
    eq, eq_src = OA.equity_for("swing")
    results = []
    for s in syms:
        bars = daily.get(s) or []
        is_held = (held_override if held_override is not None else s in held)
        if not bars:
            results.append({"symbol": s, "assessment": S.NOTRADE, "reason": "no daily bars from the provider", "fresh": {"ok": False, "detail": "no data"}})
            continue
        r = analyze_bars(s, bars, now, held=is_held, hypothetical=hypothetical, regime=regime, equity=eq, cfg=cfg, meta=meta.get(s))
        a = assets.get(s) or {}
        if assets and (not a or a.get("status") != "active") and r.get("signal"):
            r["assessment"] = S.NOTRADE
            r["signal"] = dict(r["signal"], assessment=S.NOTRADE, reason="instrument not identified as an active asset at the broker", levels=None,
                               steps=r["signal"]["steps"] + ["6. Identity: no active Alpaca asset for this symbol -> NO TRADE"])
        rec = sec.get(s) if not meta[s].get("etf") else None
        fm = FU.metrics(rec, now.astimezone(NY).date().isoformat()) if rec else {"available": False, "why": "ETF or not in the SEC warehouse"}
        r["identity"] = {"symbol": s, "name": a.get("name") or (rec or {}).get("name"), "exchange": a.get("exchange"), "alpaca_asset_id": a.get("id"),
                         "status": a.get("status"), "cik": (rec or {}).get("cik"), "currency": "USD", "provider": provider.name, "label": provider.label,
                         "fetched_at": when, "adjustment": "splits and dividends (Alpaca adjustment=all); the latest bar equals the traded close"}
        r["fundamentals"] = {k: fm.get(k) for k in ("available", "why", "name", "revenue_growth", "operating_margin", "fcf_margin", "debt_to_assets",
                                                     "latest_period_end", "stale")}
        r["quality"] = FU.quality(fm)
        r["regime"] = regime
        r["routing"] = {"bot": "long-term", "detail": OA.routing({"horizon": "swing", "rule_version": S.VERSION, "setup_type": "ta", "direction": "long"}, cfg)["detail"],
                        "day_trader": "not routed: daily and weekly bars cannot validate an intraday entry; the day trader keeps its own intraday rules"}
        if r["assessment"] == S.BUY:
            r["risk_agent"] = risk_check(s, r["signal"]["levels"]["sizing"]["position_usd"])
        r["news"] = news_context(s, now)
        r["equity_basis"] = {"usd": eq, "source": eq_src}
        results.append(r)
    results = filter_mode(results, mode)
    for r in results:                                   # after the filter: one corporate-action request per reported ticker only
        r["corporate_actions"] = corporate_actions(provider, r["symbol"], (date.fromisoformat(expected) - timedelta(days=730)).isoformat()) if r.get("daily") else None
    out = {"version": VERSION, "time": when, "spec": spec, "mode": mode, "provider": {"name": provider.name, "label": provider.label},
           "expected_session": expected, "count": len(syms), "results": results, "demo": demo, "regime": regime}
    if record:
        from . import history as HI
        rule_history = HI.record_summary()
        L = M.log(demo)
        prev = {}
        if record == "changes":
            for x in L.load():
                if x["kind"] == "analysis":
                    prev[x["data"]["symbol"]] = x["data"]
        for r in results:
            if not r.get("daily"):
                continue
            sig = r["signal"]
            p = prev.get(r["symbol"])
            same = p and p["assessment"] == r["assessment"] and p.get("alignment") == sig.get("alignment")
            age = (date.fromisoformat(r["daily"]["as_of"]) - date.fromisoformat(p["as_of"])).days if p else None
            if record == "changes" and same and (age == 0 or (r["assessment"] != S.BUY and age < 7)):
                r["id"] = None
                r["recorded"] = f"not recorded: unchanged since {p['as_of']} (scheduled runs record changes, BUY candidates and a weekly refresh)"
                continue
            D, W = r["daily"], r["weekly"]
            sid = M.signal_id(r["symbol"], when, D["as_of"], r["assessment"])
            r["id"] = sid
            data = {"symbol": r["symbol"], "time": when, "as_of": D["as_of"], "assessment": r["assessment"], "rule_version": S.VERSION,
                    "held": r["held"], "hypothetical": r["hypothetical"], "reference_price": D["close"], "alignment": sig.get("alignment"),
                    "steps": sig["steps"], "evidence": sig.get("evidence"), "levels": sig.get("levels"),
                    "invalidation_price": _inval_price(sig), "forecast_horizon": "5, 20 and 60 sessions (observations); trades up to 30 sessions",
                    "data_version": {"provider": r["identity"]["provider"], "label": r["identity"]["label"], "daily_bars": D["bars"], "weekly_bars": W["bars"],
                                     "last_bar": D["as_of"], "fetched_at": when},
                    "indicators": strip(r, full=r["assessment"] != S.NOTRADE), "identity": r["identity"], "regime": regime, "rule_history": rule_history, "demo": demo}
            L.append("analysis", sid, data, "bot/technical analyze")
        out["log"] = str(L.path.relative_to(ROOT)) if L.path.is_relative_to(ROOT) else str(L.path)
        if not demo:
            STATE.mkdir(parents=True, exist_ok=True)
            (STATE / "latest.json").write_text(json.dumps({"time": when, "spec": spec, "mode": mode, "signals": [
                {"symbol": r["symbol"], "assessment": r["assessment"], "id": r.get("id"), "alignment": (r.get("signal") or {}).get("alignment"),
                 "entry": ((r.get("signal") or {}).get("levels") or {}).get("setup", {}).get("entry", {}).get("price") if r["assessment"] == S.BUY else None}
                for r in results], "note": "For the other agents and the bots' records. No bot trades from this file."}, indent=1))
    if write_notes:
        from . import report as RP
        many = len(results) > 40                         # a sector or index scan: notes for candidates only; the dashboard lists every ticker
        out["notes"] = [RP.write_report(r, out, demo=demo) for r in results if r.get("daily") and (not many or r["assessment"] != S.NOTRADE)]
        RP.write_dashboard(demo=demo)
    return out


def _inval_price(sig):
    lv = sig.get("levels")
    if lv and sig["assessment"] == S.BUY:
        return lv["setup"]["stop"]["price"]
    inv = sig.get("invalidation")
    try:
        return float(str(inv).split(" ")[0]) if inv and inv[0].isdigit() else None
    except ValueError:
        return None


def strip(r, full=True):
    """The numbers worth keeping in the record (no raw series). Full for BUY / HOLD / SELL; a compact snapshot for NO TRADE
    (trend views, nearest zones, moving-average stack, the momentum vote) so the log stays small enough for git."""
    def tf(x):
        return {"as_of": x["as_of"], "close": x["close"], "trend": x["trend"], "trendlines": x["trendlines"],
                "moving_averages": x["moving_averages"], "momentum": x["momentum"], "support": x["support"], "resistance": x["resistance"],
                "inside": x["inside"], "volume_zones": x["volume_zones"]}

    def zone(z):
        return {k: z.get(k) for k in ("low", "high", "timeframe", "role", "tests", "last_test")}

    def small(x):
        t, ma, mo = x["trend"], x["moving_averages"], x["momentum"]
        return {"as_of": x["as_of"], "close": x["close"], "compact": True,
                "trend": {"view": t["view"], "reference_ma": t.get("reference_ma"), "ma": t.get("ma"), "ma_slope_pct": t.get("ma_slope_pct"),
                          "structure": {"label": (t.get("structure") or {}).get("label")}},
                "support": [zone(z) for z in x["support"][:1]], "resistance": [zone(z) for z in x["resistance"][:1]],
                "moving_averages": {"alignment": ma.get("alignment"), "extension_atr": ma.get("extension_atr"),
                                    "cross": (ma.get("cross") or {}).get("state")},
                "momentum": {"family_vote": mo["family_vote"], "rows": [{"indicator": q.get("indicator"), "value": q.get("value")} for q in mo["rows"]],
                             "atr": mo["volatility"].get("atr")}}
    f = tf if full else small
    return {"daily": f(r["daily"]), "weekly": f(r["weekly"])}


def filter_mode(results, mode):
    if mode in (None, "all"):
        return results
    out = []
    for r in results:
        if not r.get("daily"):
            continue
        sig, D = r["signal"], r["daily"]
        al = sig.get("alignment") or ""
        trig = sig.get("trigger") or {}
        if mode == "bullish-alignment" and al == "weekly bullish / daily bullish":
            out.append(r)
        elif mode == "bearish-alignment" and al == "weekly bearish / daily bearish":
            out.append(r)
        elif mode == "support-tests" and (trig.get("type") == "pullback" or (D["support"] and D["close"] - D["support"][0]["high"] <= (D["momentum"]["volatility"]["atr"] or 0))):
            out.append(r)
        elif mode == "resistance-breakouts" and trig.get("type") == "breakout":
            out.append(r)
        elif mode == "momentum-reversals" and (D["momentum"].get("divergence") or _hist_flip(D)):
            out.append(r)
        elif mode == "approaching-resistance" and D["resistance"] and D["resistance"][0]["low"] - D["close"] <= (D["momentum"]["volatility"]["atr"] or 0):
            out.append(r)
        elif mode == "improving-momentum" and _improving(D):
            out.append(r)
    order = {S.BUY: 0, S.SELL: 1, S.HOLD: 2, S.NOTRADE: 3}
    return sorted(out, key=lambda r: (order.get(r["assessment"], 9), -(r["signal"].get("evidence") or {}).get("net", 0)))


def _hist_flip(D):
    pk, i = D["_pk"], D["_i"]
    h = pk["macd_hist"]
    return i >= 3 and None not in (h[i], h[i - 3]) and (h[i] > 0) != (h[i - 3] > 0)


def _improving(D):
    rows = {x["indicator"]: x for x in D["momentum"]["rows"]}
    return sum(1 for x in rows.values() if x["change"] == "rising") >= 2 and D["momentum"]["family_vote"] != "bearish"


FILTERS.update({"approaching-resistance": "resistance within 1 ATR", "improving-momentum": "two of three momentum readings rising"})
