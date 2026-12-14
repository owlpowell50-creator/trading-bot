"""Assemble one briefing. All network access goes through data.ReadOnly (GET, allowlisted paths)."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from . import analysis as A, data as D, events as E, gameplan as G, options as O, report as R, universe as U


def ny_today() -> date:
    return datetime.now(timezone.utc).astimezone(E.NY).date()


def session(api: D.ReadOnly, day: date, problems: list) -> tuple[bool, str | None, dict | None]:
    """(trading day?, reason if closed, the session's open/close) from the broker's calendar; weekdays if unreachable."""
    if api.usable:
        try:
            cal = D.calendar(api, day.isoformat(), day.isoformat())
            if cal and cal[0]["date"] == day.isoformat():
                c = cal[0]
                return True, None, c
            if cal is not None:
                return False, "US markets are closed today (exchange holiday or weekend, broker calendar).", None
        except Exception as e:  # noqa: BLE001
            problems.append(f"market calendar unreachable ({type(e).__name__}); assumed a session on weekdays")
    if day.weekday() > 4:
        return False, "Weekend: no US session.", None
    return True, None, None


def build(day: date | None = None, api: D.ReadOnly | None = None, offline: bool = False, risk: dict | None = None) -> dict:
    day = day or ny_today()
    api = api or D.ReadOnly()
    problems: list[str] = []
    traded = U.traded()
    syms = U.all_symbols()
    start = (day - timedelta(days=420)).isoformat()
    bars, src = {}, "files"
    live = api.usable and not offline
    if live:
        try:
            bars = D.bars_alpaca(api, syms, start, day.isoformat())
            src = "Alpaca daily bars (SIP, adjusted)"
        except Exception as e:  # noqa: BLE001
            problems.append(f"Alpaca daily bars failed ({type(e).__name__}: {str(e)[:120]}); fell back to repo price files")
            bars = {}
    if not bars:
        bars, srcs = D.bars_files(syms, day.isoformat())
        src = "repo price files (data/loop/prices.csv, data/history.csv): no volume, so no flow proxy"
        if not live:
            problems.append("no market-data keys or offline run: built from the repo's price files")
    missing = [s for s in syms if len(bars.get(s) or []) < 2]
    if missing:
        problems.append(f"no daily bars for {len(missing)} symbols: {', '.join(missing[:20])}{' ...' if len(missing) > 20 else ''}")
    through = max((v[-1]["date"] for v in bars.values() if v), default=None)
    if through and (day - date.fromisoformat(through)).days > 5:
        problems.append(f"price data ends {through}, more than 5 days before {day}: trends and levels are stale")

    trading_day, closed_reason, sess = (True, None, None)
    if live:
        trading_day, closed_reason, sess = session(api, day, problems)
    elif day.weekday() > 4:
        trading_day, closed_reason = False, "Weekend: no US session."
    if sess and sess.get("close") and sess["close"] < "16:00":
        problems.append(f"early close today at {sess['close']} New York")

    pm = {}
    if live and trading_day:
        try:
            pm = D.premarket(api, list(traded))
        except Exception as e:  # noqa: BLE001
            problems.append(f"pre-market quotes unavailable ({type(e).__name__})")

    trend = {}
    for s in syms:
        b = bars.get(s) or []
        c = b[-1]["c"] if b else None
        p = pm.get(s)
        pmo = None
        if p and c and str(p.get("at") or "")[:10] == day.isoformat():
            pmo = {"price": p["price"], "at": p["at"], "gap": round(p["price"] / c - 1, 4)}
        trend[s] = {"traded": traded.get(s), "close": c, "trends": A.trends(b) if b else {}, "premarket": pmo}
    trend = dict(sorted(trend.items(), key=lambda kv: (kv[1]["traded"] is None, list(traded).index(kv[0]) if kv[0] in traded else 0)))
    levels = {s: A.levels(bars.get(s) or []) for s in traded}
    alerts = []
    for s, lv in levels.items():
        if s in U.skill_pack() and s not in U.day_trader():
            continue                      # the skill pack's 30 stocks are a shadow watchlist: levels yes, alerts no
        wl = A.watch_levels(lv)
        if wl:
            alerts.append({"symbol": s, "close": lv["close"], **wl})

    eco = E.economic(day)
    if not eco.get("ok"):
        problems.append(eco.get("why"))
    ev = {"economic": eco, "earnings": E.earnings(day, set(traded)), "index": E.index_events(day)}

    op = {"vix_term": O.vix_term(D.series("^VIX", day.isoformat()), D.series("^VIX3M", day.isoformat())), "chains": []}
    if live:
        horizon = (day + timedelta(days=35)).isoformat()
        for u in U.OPTIONS_UNDERLYINGS:
            spot = trend.get(u, {}).get("close")
            if not spot:
                continue
            try:
                ch = D.option_chain(api, u, spot, day.isoformat(), horizon)
                op["chains"].append(O.summarize(u, ch, spot, day))
            except Exception as e:  # noqa: BLE001
                op["chains"].append({"underlying": u, "ok": False, "why": f"{type(e).__name__}: {str(e)[:120]}"})
    else:
        op["why"] = "option chains are fetched only in GitHub Actions, where the market-data keys are"

    try:
        gp = G.build(day, risk=risk)
    except Exception as e:  # noqa: BLE001 - an unreadable risk layer counts as stopped
        gp = {"bots": [], "grants": [], "allowed": f"No new orders: the risk layer could not be read ({type(e).__name__}: {e})",
              "stopped": True, "reasons": [str(e)], "notes": [], "limits": {}}
    b = {"date": day.isoformat(), "generated": R.now_iso(), "trading_day": trading_day, "closed_reason": closed_reason,
         "session": sess, "data_source": src, "data_through": through, "trend": trend,
         "sectors": A.sectors(bars, U.SECTORS), "breadth": A.breadth(bars, syms), "levels": levels, "events": ev,
         "options": op, "game_plan": gp, "regime": G.regime(), "alerts": alerts, "problems": problems,
         "context_only": R.CONTEXT_ONLY}
    b["headline"] = R.headline(b)
    return b
