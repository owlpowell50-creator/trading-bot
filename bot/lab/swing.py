"""The swing book: up to three small buys a day in the theme baskets' PAPER account, each held for three sessions.

It only buys names the baskets already hold, so the account's own guard (bot/theme_trader.check_account) keeps working,
and it only ever sells the shares it bought itself. On the baskets' rebalancing day it does nothing, and the baskets'
rebalance leaves its shares alone (theme_trader.run takes open_units() out of what it holds). No stop orders wait at the
broker, because an open stop would make the broker refuse the baskets' own orders in that name: a position is looked at
once a day and sold when its time is up or it has moved far enough.
"""
from __future__ import annotations

import json
import time
import urllib.parse
from datetime import date, datetime, timedelta, timezone

from . import SWING_DAYS, SWING_MAX_OPEN, SWING_STOP_ATR, SWING_STRATEGY, SWING_USD
from . import ideas as I
from . import learn as LN
from .day import outcome_text

PREFIX = "labsw"


def _open(log) -> list:
    done = {r["ref"] for r in log.load() if r["kind"] == "outcome"}
    return [r for r in log.load() if r["kind"] == "entry" and r["id"] not in done]


def open_units(root=None) -> dict:
    """{symbol: shares the swing book holds}, for the baskets' rebalance and the account's page."""
    out = {}
    for r in _open(LN.logs(root)["swing"]):
        out[r["data"]["symbol"]] = out.get(r["data"]["symbol"], 0.0) + float(r["data"]["qty"])
    return out


def off() -> bool:
    from .. import offswitch as OFF
    return bool(OFF.status())


def stops() -> str | None:
    """The risk officer's stop ends new swing trades (an unreadable file counts as on)."""
    from .. import offswitch as OFF
    p = OFF.FILE.parent / "fb46" / "kill.json"
    if p.exists():
        try:
            k = json.loads(p.read_text())
            tripped = k.get("tripped") if isinstance(k, dict) else True
        except ValueError:
            tripped = True
        if tripped:
            return "the risk officer's stop is on"
    return None


def basket_day(st: dict, today: str, month_end: bool) -> tuple:
    """(do the baskets rebalance today?, why the account is paused or None), from the baskets' own run just before this."""
    row = next((h for h in reversed(st.get("history") or []) if h["date"] == today), {})
    return bool(month_end or row.get("rebalanced")), st.get("loss_pause") or row.get("paused")


def _wait(api, oid, tries=10, pause=2.0):
    """The order once it is filled (market orders take a second or two), or its last state."""
    o = {}
    for k in range(tries):
        o = api("GET", f"/v2/orders/{oid}")
        if o.get("status") in ("filled", "canceled", "rejected", "expired"):
            break
        time.sleep(pause)
    return o


def _daily(data, syms, today: str) -> tuple:
    """({symbol: daily_stats}, [sessions before today])."""
    from ..theme_trader import DATA
    out, token, d = {}, None, date.fromisoformat(today)
    while True:
        q = {"symbols": ",".join(syms), "timeframe": "1Day", "feed": "sip", "adjustment": "split", "limit": 10000,
             "start": (d - timedelta(days=45)).isoformat(), "end": (d - timedelta(days=1)).isoformat()}
        if token:
            q["page_token"] = token
        r = data("GET", "/v2/stocks/bars?" + urllib.parse.urlencode(q), host=DATA)
        for s, bs in (r.get("bars") or {}).items():
            out.setdefault(s, []).extend(bs)
        token = r.get("next_page_token")
        if not token:
            break
    days = sorted({b["t"][:10] for b in out.get("SPY", [])})
    return {s: x for s, x in ((s, I.daily_stats(b)) for s, b in out.items()) if x}, days


def run(today: str, api, data, log=print, trade_log=None, lessons=None, rebalancing: bool = False, buy: bool = True,
        paused: str | None = None) -> dict:
    """One look a day: sell what is due, then buy today's picks. `api` = the themes account, `data` = market data."""
    from firm import themes
    from ..theme_trader import last_closes
    L = trade_log or LN.logs()["swing"]
    ok, probs = L.verify()
    if not ok:
        raise RuntimeError("the swing book's records do not verify: " + "; ".join(probs[:2]))
    res = {"bought": [], "sold": [], "why_none": None}
    if off():                                                   # his switch means nothing is opened or changed
        res["why_none"] = "the owner's off switch is on"
    elif paused:                                                # the account's own loss limit: it sends no orders until the owner resumes it
        res["why_none"] = f"the theme account is paused, {paused}"
    elif rebalancing:
        res["why_none"] = "the baskets rebalance today, so the learning trades wait a day"
    if res["why_none"]:
        log(f"swing lab: {res['why_none']}")
        return res
    names = [s for s in themes.ALL if s not in ("QQQ", "SPY")]
    daily, days = _daily(data, names + ["SPY"], today)
    px = last_closes(data, sorted(set(names) | {"SPY"}))
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    held = {p["symbol"]: float(p["qty"]) for p in api("GET", "/v2/positions")}
    sold = set()
    for r in _open(L):                                          # selling its own shares only lowers risk, so no stop holds it back
        e, s = r["data"], r["data"]["symbol"]
        if s not in px or e["date"] == today:
            continue
        kept = sum(1 for d in days if d > e["date"]) + 1          # sessions since the entry day, today included
        move = px[s] / e["entry"] - 1
        how = "time" if kept >= SWING_DAYS else "drop" if move <= -SWING_STOP_ATR * e["atr"] else "rise" if move >= 1.5 * SWING_STOP_ATR * e["atr"] else None
        if not how:
            continue
        q = min(float(e["qty"]), held.get(s, 0.0))
        if q <= 0:
            log(f"swing lab: {s} is no longer in the account, so it cannot be sold")
            continue
        o = api("POST", "/v2/orders", {"symbol": s, "qty": f"{q:.6f}".rstrip("0").rstrip("."), "side": "sell", "type": "market", "time_in_force": "day",
                                       "client_order_id": f"{PREFIX}-{today.replace('-', '')}-out-{e['idea']}-{s}"})
        o = _wait(api, o["id"])
        sold.add(s)
        fq = float(o.get("filled_qty") or 0)
        if fq < q - 1e-6:
            log(f"swing lab: the sale of {s} is {o.get('status')}, looked at again tomorrow")
            continue
        held[s] = held.get(s, 0.0) - fq
        out = float(o["filled_avg_price"])
        pnl = (out - e["entry"]) * float(e["qty"])
        d = {"exit": round(out, 4), "exit_at": o.get("filled_at") or stamp, "how": how, "pnl": round(pnl, 2), "r": round(pnl / e["risk"], 3), "best_r": None, "sessions": kept}
        d["text"] = outcome_text(e, d)
        L.append("outcome", f"{r['id']}~OUT", d, "bot/lab/swing.py", ref=r["id"])
        res["sold"].append({"symbol": s, "pnl": d["pnl"], "text": d["text"]})
        log(f"swing lab: sold {s} ({how}): {d['text']}")
    why = stops() if buy else "the owner's exception for them is not in force"
    if why:
        res["why_none"] = why
        log(f"swing lab: no new trades, {why}")
        return res
    ls = {k: v for k, v in LN.in_force(lessons or LN.logs()["lessons"]).items() if v.get("book") == "swing"}
    trades, mine = LN.closed(L), {r["data"]["symbol"] for r in _open(L)}
    room = SWING_MAX_OPEN - len(mine)
    done_today = {r["data"]["idea"] for r in L.load() if r["kind"] == "entry" and r["data"]["date"] == today}
    pool = {s: d for s, d in daily.items() if s in px and s in held and s != "SPY" and s not in mine and s not in sold}
    spy = {"prev": daily["SPY"]["prev"], "sma": daily["SPY"]["sma"], "day": px["SPY"] / daily["SPY"]["prev"] - 1} if "SPY" in daily and "SPY" in px else None
    if spy is None:
        res["why_none"] = "no market line from SPY"
        return res
    k = date.fromisoformat(today).toordinal() % len(I.SWING)
    for idea in list(I.SWING[k:] + I.SWING[:k]):
        if room <= 0 or idea in done_today:
            continue
        for c in I.swing_candidates(idea, pool, today)[:3]:
            s = c["symbol"]
            tag = I.tags("buy", {"last": px[s], "sma": daily[s]["sma"]}, spy)
            tag.pop("side")                                            # it only ever buys
            dec = LN.decide(idea, tag, ls, f"{today}|{s}")
            if dec["skip"]:
                L.append("passed", f"LS-PASS-{today}-{idea}-{s}", {"date": today, "idea": idea, "symbol": s, "lessons": dec["used"], "why": dec["text"]}, "bot/lab/swing.py")
                break
            usd = round(SWING_USD * dec["size"], 2)
            cid = f"{PREFIX}-{today.replace('-', '')}-in-{idea}-{s}"
            try:
                o = api("POST", "/v2/orders", {"symbol": s, "notional": f"{usd:.2f}", "side": "buy", "type": "market", "time_in_force": "day", "client_order_id": cid})
            except RuntimeError as e:
                log(f"swing lab: {idea} {s} refused by the broker - {e}")
                continue
            o = _wait(api, o["id"])
            q = float(o.get("filled_qty") or 0)
            if not q:
                log(f"swing lab: {idea} {s} is {o.get('status')} and not filled")
                break
            entry, atr = float(o["filled_avg_price"]), daily[s]["atr"]
            risk = round(SWING_STOP_ATR * atr * entry * q, 2)
            rec = {"book": "swing", "date": today, "at": o.get("filled_at") or stamp, "idea": idea, "symbol": s, "side": "buy", "qty": q, "entry": entry, "atr": round(atr, 5),
                   "risk": risk, "why": c["why"] + ".", "expect": {**LN.expected(trades, idea), "win_usd": round(1.5 * risk, 2), "lose_usd": risk},
                   "tags": tag, "size": round(dec["size"], 2), "lessons": dec["used"], "lesson_text": dec["text"], "order_id": o.get("id"), "client_order_id": cid, "strategy": SWING_STRATEGY}
            L.append("entry", f"LS-{today}-{idea}-{s}", rec, "bot/lab/swing.py")
            pool.pop(s)
            room -= 1
            res["bought"].append({"symbol": s, "idea": idea, "usd": round(entry * q, 2)})
            log(f"swing lab: bought ${entry * q:,.0f} of {s} ({idea}), sold again within {SWING_DAYS} sessions")
            break
    return res


def pnl(px: dict | None = None, root=None) -> float:
    """What the swing book has made: finished trades, plus the open ones when prices are given."""
    L = LN.logs(root)["swing"]
    return round(sum(t["pnl"] for t in LN.closed(L)) + sum((px[r["data"]["symbol"]] - r["data"]["entry"]) * r["data"]["qty"]
                                                           for r in _open(L) if px and r["data"]["symbol"] in px), 2)
