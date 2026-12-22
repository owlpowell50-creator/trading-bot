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
    last = max(days)                                  # today's close is not in the history until tomorrow
    if last not in rows and last == datetime.now(NY).date().isoformat():
        rows[last] = round(float(api.account_summary()["equity"]), 2)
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


def trend_lines(D: Data, day: date) -> dict:
    """The 20-day averages as the bot would have read them before the open. Alpaca's adjusted closes are restated after
    every later dividend (SPY's of 18 Dec 2026 lowers all earlier ones), so the later restatement is divided out again:
    without this the replay took a SPY trade on 3 Dec that the bot had refused by 12 cents."""
    q = (DL.SYMBOLS, (day - timedelta(days=DL.TREND_DAYS * 2 + 15)).isoformat(), (day - timedelta(days=1)).isoformat(), "1Day", "sip")
    adj, raw = D.bars(*q, "all"), D.bars(*q, "raw")
    out = {}
    for s in DL.SYMBOLS:
        a = [b for b in adj.get(s, []) if b["t"][:10] < day.isoformat()]
        r = [b for b in raw.get(s, []) if b["t"][:10] < day.isoformat()]
        if len(a) >= DL.TREND_DAYS and r and r[-1]["t"][:10] == a[-1]["t"][:10]:
            out[s] = sum(b["c"] for b in a[-DL.TREND_DAYS:]) / DL.TREND_DAYS * r[-1]["c"] / a[-1]["c"]
    return out


def day_session(D: Data, news: NewsApi, day: date, equity: float, hist: dict) -> dict:
    """One day-trading session: the live polls (09:45-10:45 and, for the closing job, 14:20-15:00 New York) on completed
    IEX bars, as the bot reads them. ORB pair rule on SPY/QQQ plus the skill pack on its 30 stocks."""
    lo, hi = _iso(DL.at(day, "09:30")), _iso(DL.at(day, "16:00"))
    ix = D.bars(DL.SYMBOLS, lo, hi)
    sma = trend_lines(D, day)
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
def long_term(D: Data, api, days: list) -> dict:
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
    r = api.get(BR.DATA, "/v1/corporate-actions",     # listed by processing date, which can be days after the ex-date
                {"symbols": ",".join(sorted(units)), "start": day.isoformat(),
                 "end": (date.fromisoformat(after[-1]) + timedelta(days=30)).isoformat(), "limit": 1000}) or {}
    owed = sorted(({"symbol": x["symbol"], "ex_date": x["ex_date"], "rate": float(x["rate"]),
                    "amount": round(units[x["symbol"]] * float(x["rate"]), 2)}
                   for x in (r.get("corporate_actions") or {}).get("cash_dividends") or []
                   if day.isoformat() < x["ex_date"] <= after[-1]), key=lambda x: x["ex_date"])
    pts, shown = [], []
    for d in after:
        if not all(d in closes.get(s, {}) for s in units):
            raise RuntimeError(f"no closing price for every holding on {d}: not guessing")
        v = cash + sum(n * closes[s][d] for s, n in units.items())
        shown.append([d, round(v, 2)])
        pts.append([d, round(v + sum(x["amount"] for x in owed if x["ex_date"] <= d), 2)])
    # a fall of 8% or more in one day with no payout to explain it is a data fault until someone has looked
    for s in units:
        ds = [d for d in after]
        for x, y in zip(ds, ds[1:]):
            div = sum(o["rate"] for o in owed if o["symbol"] == s and o["ex_date"] == y)
            if abs((closes[s][y] + div) / closes[s][x] - 1) > 0.08:
                raise RuntimeError(f"{s} moved {(closes[s][y] + div) / closes[s][x] - 1:+.1%} on {y} with no payout listed: not guessing")
    return {"signal_date": sig["date"], "target": {syms[a]: round(w, 4) for a, w in sig["target"].items()}, "trades": trades,
            "cash_left": round(cash, 2), "points": pts, "points_broker_would_show": shown, "payouts_not_credited": owed}


def positions_8dec() -> dict:
    s = json.loads((ROOT / "state" / "alpaca_snapshot.json").read_text())
    if not s["taken_at"].startswith("2026-12-08") or [p["symbol"] for p in s["positions"]] != ["SGOV"]:
        raise RuntimeError("the 8 Dec account snapshot has been replaced; read it from git history")
    return {"SGOV": float(s["positions"][0]["qty"]), "cash": float(s["account"]["cash"])}


# ------------------------------------------------------------------------------------------------ all of it
def _state(name: str) -> dict:
    return json.loads((ROOT / "state" / name).read_text())


def ran_days() -> dict:
    """The sessions each bot really ran, from its own records."""
    st = _state("daytrade_live.json")
    dt = {x["date"] for k in ("skill_log", "orb_log", "trades") for x in st.get(k) or []} | {st.get("last_morning")}
    return {"long-term": {r["date"] for r in _state("runs.json")["runs"]}, "day-trader": dt - {None},
            "themes": {h["date"] for h in _state("firm/themes_live.json")["history"]}}


def orders_on_from(sessions: list) -> str | None:
    """First session the day trader's orders are on again after the owner's no-trade policy, or None while they are off."""
    c = _state("strategy_config.json")["bots"]["day-trader"]
    if c["mode"] == "no-trade":
        return None
    since = datetime.fromisoformat(c["since"].replace("Z", "+00:00"))
    return next((d for d in sessions if d >= ORDERS_OFF_FROM and DL.at(date.fromisoformat(d), "09:45") >= since), "9999-12-31")


def collect(log=print) -> dict:
    """Refresh the real history; replay only the days not replayed before, so an estimate never changes once written."""
    from . import chart
    api = clients()
    md = api["day-trader"]
    cal = sessions(md)
    days = [r["date"] for r in cal]
    half = {r["date"] for r in cal if r["close"] < "16:00"}
    D, news = Data(md), NewsApi(md)
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    real = {k: [list(x) for x in history(a, set(days))] for k, a in api.items()}
    for k, v in real.items():
        log(f"{k}: {len(v)} real days, {v[0]} .. {v[-1]}")
    ran = ran_days()
    back = min((d for d in ran["long-term"] if d >= LT_FIRST_MISSED_TRADE), default="9999")
    gap = [d for d in days if d < back]                 # until the long-term bot runs again
    lt = old.get("long_term") or {}
    if not lt or lt["points"][-1][0] != gap[-1]:
        lt = long_term(D, md, gap)
    log("long-term:", json.dumps(lt))
    on = orders_on_from(days)
    off = [d for d in days if d >= ORDERS_OFF_FROM and (on is None or d < on)]
    res = dict(old.get("day_trader") or {})
    missed = [d for d in days if "2026-11-16" < d and d not in ran["day-trader"] and d not in half]
    for d in sorted((set(missed) | set(off) | set(CHECK_DAYS)) - set(res)):
        dd = date.fromisoformat(d)
        before = [v for k, v in real["day-trader"] if k < d]
        res[d] = day_session(D, news, dd, before[-1], skill_history(D, dd))
        log(f"{d}: {json.dumps(res[d]['trades'])} | skipped {len(res[d]['skipped'])}")
    out = {"label": "ESTIMATED: replayed days are not results and never enter any record, score or gate",
           "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "sessions": days, "half_days": sorted(half),
           "real": real, "long_term": lt, "day_trader": dict(sorted(res.items())), "orders_off": off}
    owed = _state("distributions.json")["entries"]
    out["chart"] = chart.build(out, ran, owed)
    OUT.write_text(json.dumps(out, indent=1))
    return out
