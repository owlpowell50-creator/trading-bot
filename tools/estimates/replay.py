"""Read the three paper accounts' real history and replay the missed days. GitHub only (the keys are secrets)."""
from __future__ import annotations

import json
import os
import urllib.parse
from datetime import date, datetime, timedelta, timezone

from bot import daytrade_live as DL
from bot import risk
from bot import skill_trader as SK
from bot.data import ROOT
from bot.learn.forecast import replay_side
from bot.reality import brokers as BR

OUT = ROOT / "state" / "estimates.json"
NY = DL.NY

# The day trader's orders went off after the 4 Dec 2026 session (state/strategy_config.json, ACT-day-trader-1).
ORDERS_OFF_FROM = "2026-12-07"
# Days with a real morning session under the rules now in force: the replay is checked against what really happened.
CHECK_DAYS = ["2026-11-30", "2026-12-03", "2026-12-04", "2026-12-08", "2026-12-10", "2026-12-11", "2026-12-14"]
DT_MISSED = {
    "2026-12-01": "GitHub started the morning job about two hours late, so no session ran",
    "2026-12-02": "GitHub started the morning job about an hour late; only the closing job ran",
}
LT_FIRST_MISSED_TRADE = "2026-12-09"     # core@v1 switched back on 03:37 UTC that day; its first run failed
COST_SIDE_DT = 3.17 / 2 / 1e4            # measured on the bot's own fills (state/costs.json, 14 Dec 2026)


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _t(b) -> datetime:
    return datetime.fromisoformat(b["t"].replace("Z", "+00:00"))


def clients() -> dict:
    env = os.environ
    out = {}
    for name, kn, k, s in (("long-term", "long-term", "APCA_API_KEY_ID", "APCA_API_SECRET_KEY"),
                           ("day-trader", "day-trader", "APCA_DT_KEY_ID", "APCA_DT_SECRET_KEY"),
                           ("themes", "long-term", "THEMES_APCA_KEY_ID", "THEMES_APCA_SECRET_KEY")):
        kk, ks = BR.KEYS[kn]
        out[name] = BR.ReadOnlyAlpaca(kn, env={kk: env.get(k), ks: env.get(s)})
    return out


class Data:
    """Bars, once per request. Prices live in memory only and are never saved (licensing)."""

    def __init__(self, api: BR.ReadOnlyAlpaca):
        self.api = api
        self.cache = {}

    def bars(self, symbols, start: str, end: str, timeframe="5Min", feed="iex", adjustment="raw") -> dict:
        key = (tuple(symbols), start, end, timeframe, feed, adjustment)
        if key not in self.cache:
            out, token = {}, None
            while True:
                q = {"symbols": ",".join(symbols), "timeframe": timeframe, "feed": feed, "adjustment": adjustment,
                     "start": start, "end": end, "limit": 10000}
                if token:
                    q["page_token"] = token
                r = self.api.get(BR.DATA, "/v2/stocks/bars", q) or {}
                for s, bs in (r.get("bars") or {}).items():
                    out.setdefault(s, []).extend(bs)
                token = r.get("next_page_token")
                if not token:
                    break
            self.cache[key] = out
        return self.cache[key]


class NewsApi:
    """The skill pack's news filter asks for headlines with no end time; in a replay that would show it later news.
    This stand-in serves only GET news and always ends the request at the replayed moment."""

    def __init__(self, api):
        self.api, self.until = api, None

    def call(self, method, path, body=None, data=False):
        if method != "GET" or not path.startswith("/v1beta1/news?") or body is not None:
            raise PermissionError("replay: only news may be read here")
        q = dict(urllib.parse.parse_qsl(path.split("?", 1)[1]))
        q["end"] = _iso(self.until)
        return self.api.get(BR.DATA, "/v1beta1/news", q)


def sessions(api) -> list:
    rows = api.get(BR.PAPER, "/v2/calendar", {"start": "2026-11-12", "end": datetime.now(NY).date().isoformat()}) or []
    now = datetime.now(NY)
    return [r for r in rows if r["date"] < now.date().isoformat() or now.strftime("%H:%M") >= "16:15"]


def history(api, days: set) -> list:
    """[(New York date, end-of-day value)] as the broker recorded them."""
    h = api.get(BR.PAPER, "/v2/account/portfolio/history", {"period": "3M", "timeframe": "1D"}) or {}
    rows = {}
    for t, e in zip(h.get("timestamp") or [], h.get("equity") or []):
        d = datetime.fromtimestamp(t, timezone.utc).astimezone(NY).date().isoformat()
        if e and d in days:
            rows[d] = round(float(e), 2)
    return sorted(rows.items())


# ------------------------------------------------------------------------------------------------ day trader
def _hm_bars(raw, day: date, upto: datetime | None = None) -> list:
    out = []
    for b in raw:
        t = _t(b)
        n = t.astimezone(NY)
        if n.date() == day and "09:30" <= n.strftime("%H:%M") < "16:00" and (upto is None or t + timedelta(minutes=5) <= upto):
            out.append(dict(b, hm=n.strftime("%H:%M")))
    return out


def day_session(D: Data, news: NewsApi, day: date, equity: float, hist: dict) -> dict:
    """One day-trading session: the live polls (09:45-10:45 and, for the closing job, 14:20-15:00 New York) on completed
    IEX bars, as the bot reads them. ORB pair rule on SPY/QQQ plus the skill pack on its 30 stocks."""
    lo, hi = _iso(DL.at(day, "09:30")), _iso(DL.at(day, "16:00"))
    ix = D.bars(DL.SYMBOLS, lo, hi)
    sma_raw = D.bars(DL.SYMBOLS, (day - timedelta(days=DL.TREND_DAYS * 2 + 15)).isoformat(), (day - timedelta(days=1)).isoformat(),
                     "1Day", "sip", "all")
    sma = {s: sum(b["c"] for b in bs[-DL.TREND_DAYS:]) / DL.TREND_DAYS
           for s, bs in ((s, [b for b in bs if b["t"][:10] < day.isoformat()]) for s, bs in sma_raw.items()) if len(bs) >= DL.TREND_DAYS}
    stocks = {}
    for i in range(0, len(SK.WATCH), 15):
        stocks.update(D.bars(SK.WATCH[i:i + 15], lo, hi))
    entries, skips, sides, left = [], [], {}, DL.DAY_RISK_USD
    orb_done, seen, taken = set(), set(), 0
    polls = [DL.at(day, "09:50") + timedelta(minutes=5 * k) for k in range(12)] + \
            [DL.at(day, "14:20") + timedelta(minutes=5 * k) for k in range(8)]
    mods = SK.pack()
    for t in polls:
        now = t + timedelta(seconds=10)
        view = {s: _hm_bars(ix.get(s, []), day, now) for s in DL.SYMBOLS}
        for s in DL.SYMBOLS:
            if s in orb_done or not view.get(s) or now.strftime("%H:%M") >= "15:00":
                continue
            p = DL.plan_pair(view, s, equity, left, sma)
            if not p or "wait" in p:
                continue
            if "skip" not in p and p["side"] in sides.values():
                p = DL.plan_pair(view, s, equity, min(left, DL.TRADE_RISK_USD * DL.CORRELATED_RISK_FACTOR), sma) or {"skip": "half size"}
            orb_done.add(s)
            if "skip" in p:
                skips.append({"symbol": s, "strategy": "ORB", "why": p["skip"]})
                continue
            sides[s] = p["side"]
            left -= p["risk"]
            entries.append({"strategy": "ORB", "symbol": s, "side": "LONG" if p["side"] == "buy" else "SHORT", "qty": p["qty"],
                            "at": t.strftime("%H:%M"), "stop": p["stop"], "target": p["target"], "risk": p["risk"]})
        if not ("09:50" <= now.strftime("%H:%M") < SK.RULES["no_entries_after"]):
            continue
        news.until = now
        for s in SK.WATCH:
            if s in seen or taken >= SK.RULES["max_trades_per_day"]:
                continue
            today = [b for b in stocks.get(s, []) if _t(b) + timedelta(minutes=5) <= now]
            d = SK.evaluate(news, s, today, hist.get(s, []), day, now.astimezone(timezone.utc), equity, mods, left)
            if not d:
                continue
            seen.add(s)
            if "skip" in d:
                skips.append({"symbol": s, "strategy": "Skill pack", "why": d["skip"][:80]})
                continue
            taken += 1
            left -= d["risk"]
            entries.append({"strategy": "Skill pack", "symbol": s, "side": "LONG", "qty": d["qty"], "at": t.strftime("%H:%M"),
                            "stop": d["stop"], "target": d["target"], "risk": d["risk"]})
    score(D, day, entries)
    return {"date": day.isoformat(), "trades": entries, "skipped": skips, "pnl": round(sum(e["pnl"] or 0 for e in entries), 2)}


def score(D: Data, day: date, entries: list):
    """The learning journal's own replay: in at the next bar's open, the strategy's stop and target, flat 15:55; then the
    trading cost measured on the bot's real fills."""
    lo, hi = _iso(DL.at(day, "09:30")), _iso(DL.at(day, "16:00"))
    for e in entries:
        got = D.bars(DL.SYMBOLS, lo, hi) if e["symbol"] in DL.SYMBOLS else D.bars([e["symbol"]], lo, hi)
        r = replay_side(_hm_bars(got.get(e["symbol"], []), day), e["at"], e["side"], e["stop"], e["target"])
        if r["outcome"] == "unknown":
            e.update(outcome="unknown", pnl=None, r=None, why=r.get("why"))
            continue
        sign = 1 if e["side"] == "LONG" else -1
        gross = (r["exit"] - r["entry"]) * e["qty"] * sign
        cost = (r["exit"] + r["entry"]) * e["qty"] * COST_SIDE_DT
        e.update(outcome=r["outcome"], entry=round(r["entry"], 2), exit=round(r["exit"], 2), exit_at=r["exit_hm"],
                 pnl=round(gross - cost, 2), r=round((gross - cost) / e["risk"], 2))


def skill_history(D: Data, day: date) -> dict:
    """The 62 days of 5-minute SIP bars the skill pack loads before the open, cut at 09:00 New York on that day."""
    end = datetime(day.year, day.month, day.day, 9, 0, tzinfo=NY)
    start = end - timedelta(days=62)
    a, b = _iso(datetime(2026, 9, 28, tzinfo=NY)), _iso(datetime.now(NY) - timedelta(minutes=30))
    b = b[:11] + "00:00:00Z"
    out = {}
    for i in range(0, len(SK.WATCH), 5):
        for s, bs in D.bars(SK.WATCH[i:i + 5], a, b, feed="sip").items():
            out[s] = [x for x in bs if start <= _t(x) <= end]
    return out


# ------------------------------------------------------------------------------------------------ long-term bot
def long_term(D: Data, api, real: dict, days: list) -> dict:
    """core@v1 on 9 Dec 2026: the target the bot had already recorded on 8 Dec, sized by its own order planner, bought at
    15:45 New York (its trading time from that day), after its own assumed cost of 10 bp a side; then held."""
    from bot.config import US_INSTRUMENTS, load
    cfg = load()
    sig = json.loads((ROOT / "state" / "last_run.json").read_text())["shadow_signal"]
    if sig["strategy"] != "core@v1" or sig["date"] != "2026-11-30":
        raise RuntimeError("the recorded 8 Dec signal is not the one expected; not guessing")
    day = date.fromisoformat(LT_FIRST_MISSED_TRADE)
    syms = {a: US_INSTRUMENTS[a]["symbol"] for a in US_INSTRUMENTS}
    held = positions_8dec()
    q = sorted({syms[a] for a in sig["target"]} | {"SGOV"})
    px = {}
    for s, bs in D.bars(q, _iso(DL.at(day, "15:45")), _iso(DL.at(day, "15:55")), feed="sip").items():
        px[s] = float(sorted(bs, key=lambda b: b["t"])[0]["o"])
    cash = held["cash"]
    values = {"CASH": held["SGOV"] * px["SGOV"] + cash}
    equity = values["CASH"]
    tgt, _ = risk.clamp_weights(sig["target"], cfg["max_single_asset"])
    _, orders, _ = risk.plan_orders(values, tgt, equity, 0.0, cfg["min_trade_value"])
    if risk.pre_trade_checks(orders, values, equity, list(US_INSTRUMENTS)):
        raise RuntimeError("the bot's own pre-trade checks would have stopped these orders")
    c = float(cfg["cost_bps"]) / 1e4
    units, trades = {"SGOV": held["SGOV"]}, []
    for o in orders:
        s = syms[o["asset"]]
        if o["side"] == "SELL":
            n = min(units[s], round(units[s] * o["value"] / (units[s] * px[s]), 6))
            units[s] -= n
            cash += n * px[s] * (1 - c)
        else:
            spend = o["value"] * 0.995
            n = spend / (px[s] * (1 + c))
            units[s] = units.get(s, 0.0) + n
            cash -= spend
        trades.append({"date": day.isoformat(), "symbol": s, "side": o["side"], "value": round(n * px[s], 2)})
    after = [d for d in days if d >= day.isoformat()]
    closes = {s: {b["t"][:10]: float(b["c"]) for b in bs}
              for s, bs in D.bars(sorted(units), after[0], _iso(datetime.now(NY) - timedelta(minutes=30)), "1Day", "sip").items()}
    pts, idle = [], []
    for d in after:
        if not all(d in closes.get(s, {}) for s in units):
            raise RuntimeError(f"no closing price for every holding on {d}: not guessing")
        pts.append([d, round(cash + sum(n * closes[s][d] for s, n in units.items()), 2)])
        idle.append([d, round(held["cash"] + held["SGOV"] * closes["SGOV"][d], 2)])
    r = api.get(BR.DATA, "/v1/corporate-actions", {"symbols": ",".join(sorted(units)), "start": day.isoformat(), "end": after[-1],
                                                   "limit": 1000}) or {}
    owed = [{"symbol": x["symbol"], "ex_date": x["ex_date"], "amount": round(units[x["symbol"]] * float(x["rate"]), 2)}
            for x in (r.get("corporate_actions") or {}).get("cash_dividends") or [] if x["ex_date"] > day.isoformat()]
    return {"signal_date": sig["date"], "target": {syms[a]: round(w, 4) for a, w in sig["target"].items()}, "trades": trades,
            "cash_left": round(cash, 2), "points": pts, "idle_check": idle, "payouts_not_credited": owed}


def positions_8dec() -> dict:
    s = json.loads((ROOT / "state" / "alpaca_snapshot.json").read_text())
    if not s["taken_at"].startswith("2026-12-08") or [p["symbol"] for p in s["positions"]] != ["SGOV"]:
        raise RuntimeError("the 8 Dec account snapshot has been replaced; read it from git history")
    return {"SGOV": float(s["positions"][0]["qty"]), "cash": float(s["account"]["cash"])}


# ------------------------------------------------------------------------------------------------ all of it
def collect(log=print) -> dict:
    api = clients()
    md = api["day-trader"]
    cal = sessions(md)
    days = [r["date"] for r in cal]
    half = {r["date"] for r in cal if r["close"] < "16:00"}
    D, news = Data(md), NewsApi(md)
    real = {k: history(a, set(days)) for k, a in api.items()}
    for k, v in real.items():
        log(f"{k}: {len(v)} real days, {v[0]} .. {v[-1]}")
    lt = long_term(D, md, dict(real["long-term"]), days)
    log("long-term:", json.dumps(lt))
    dt_real = dict(real["day-trader"])
    st = json.loads((ROOT / "state" / "daytrade_live.json").read_text())
    ran = {d["date"] for d in st["days"]}
    todo = sorted(set(DT_MISSED) | {d for d in days if d >= ORDERS_OFF_FROM} | set(CHECK_DAYS))
    res = {}
    for d in todo:
        if d in half:
            continue
        before = [v for k, v in sorted(dt_real.items()) if k < d]
        dd = date.fromisoformat(d)
        res[d] = day_session(D, news, dd, before[-1], skill_history(D, dd))
        log(f"{d}: {json.dumps(res[d]['trades'])} | skipped {len(res[d]['skipped'])}")
    out = {"label": "ESTIMATED: replayed days are not results and never enter any record, score or gate",
           "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "sessions": days, "half_days": sorted(half),
           "real": {k: [list(x) for x in v] for k, v in real.items()}, "long_term": lt, "day_trader": res,
           "day_trader_ran": sorted(ran)}
    OUT.write_text(json.dumps(out, indent=1))
    return out
