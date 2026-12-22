"""The day book: small bracket orders in the day trader's PAPER account, sent from inside its own session loop.

bot/daytrade_live.run() calls poll() after the SPY/QQQ rule has had its turn. Every order passes the same checks as that
rule's orders, in the same order: the combined drawdown limit, the kill switch, fresh data, the locked risk guard and the
risk officer. SPY and QQQ are left to that rule, a stock is traded once a day, and everything is closed by the session's
own 15:55 flatten. A fault in here is logged and swallowed: it must never stop the SPY/QQQ rule or the flatten.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import AFTERNOON, DAY_STRATEGY, DAY_USED_MAX, MAX_ENTRIES, MORNING, RISK_USD
from . import ideas as I
from . import learn as LN

PREFIX = "lab"


def session_of(hm: str) -> str | None:
    return "morning" if MORNING[0] <= hm < MORNING[1] else "afternoon" if AFTERNOON[0] <= hm < AFTERNOON[1] else None


def order_of(day: str, session: str) -> list:
    """The ideas of a session, starting with another one each day, so that none always picks first."""
    ids = list(I.MORNING if session == "morning" else I.AFTERNOON)
    k = datetime.fromisoformat(day).toordinal() % len(ids)
    return ids[k:] + ids[:k]


def choose(day: str, session: str, looks: dict, spy: dict, taken: set, tried: dict, trades: list, lessons: dict, room: int, factor=lambda side: 1.0) -> tuple:
    """(plans, passed). The trades every idea wants now that still has a try left this session. `taken` = stocks already
    traded today, `tried` = {idea: tries used this session}. `passed` = what a lesson made the lab skip."""
    out, passed, taken, tried = [], [], set(taken), dict(tried)
    for idea in order_of(day, session):
        for c in I.candidates(idea, looks, spy, day, session):
            if tried.get(idea, 0) >= LN.tries(idea, lessons) or len(out) >= room:
                break
            if c["symbol"] in taken:
                continue
            x = looks[c["symbol"]]
            tag = I.tags(c["side"], x, spy)
            d = LN.decide(idea, tag, lessons, f"{day}|{c['symbol']}")
            if d["skip"]:
                tried[idea] = tried.get(idea, 0) + 1
                passed.append({"idea": idea, "symbol": c["symbol"], "side": c["side"], "lessons": d["used"], "why": d["text"]})
                continue
            p = I.plan(c, x, RISK_USD * d["size"] * factor(c["side"]), LN.exit_rule(lessons))
            if not p:
                continue
            taken.add(c["symbol"])
            tried[idea] = tried.get(idea, 0) + 1
            out.append({**p, "idea": idea, "session": session, "tags": tag, "size": round(d["size"], 2), "lessons": d["used"], "lesson_text": d["text"],
                        "expect": LN.expected(trades, idea)})
    return out, passed


def order_body(p: dict, day: str) -> dict:
    cid = f"{PREFIX}-{day.replace('-', '')}-{p['idea']}-{p['symbol']}-{'L' if p['side'] == 'buy' else 'S'}-r{p['risk']:.0f}"
    return {"symbol": p["symbol"], "qty": str(p["qty"]), "side": p["side"], "type": "market", "time_in_force": "gtc", "order_class": "bracket",
            "client_order_id": cid, "take_profit": {"limit_price": f"{p['target']:.2f}"}, "stop_loss": {"stop_price": f"{p['stop']:.2f}"}}


def daily_looks(api, symbols, day) -> dict:
    """{symbol: daily_stats()} from the daily bars before `day` (unadjusted, like the 5-minute bars)."""
    import urllib.parse
    out, token = {}, None
    while True:
        q = {"symbols": ",".join(symbols), "timeframe": "1Day", "feed": "sip", "adjustment": "raw", "limit": 10000,
             "start": (day - timedelta(days=45)).isoformat(), "end": (day - timedelta(days=1)).isoformat()}
        if token:
            q["page_token"] = token
        r = api.call("GET", "/v2/stocks/bars?" + urllib.parse.urlencode(q), data=True)
        for s, bs in (r.get("bars") or {}).items():
            out.setdefault(s, []).extend(b for b in bs if b["t"][:10] < day.isoformat())
        token = r.get("next_page_token")
        if not token:
            return {s: d for s, d in ((s, I.daily_stats(b)) for s, b in out.items()) if d}


class DayLab:
    def __init__(self, api, day, log=print, logs=None):
        self.api, self.day, self.log = api, day, log
        self.logs = logs or LN.logs()
        self.daily, self.taken, self.tried, self.last_bar, self.sent, self.ready = {}, set(), {}, None, 0, False
        self.risks = {}                          # {symbol: (side, risk)} of today's lab trades, for the guard's total
        self.problem = None

    def orders_today(self) -> list:
        from ..daytrade_live import at
        after = at(self.day, "04:00").astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        rows = self.api.call("GET", f"/v2/orders?status=all&after={after}&limit=500&nested=true") or []
        return [o for o in rows if (o.get("client_order_id") or "").startswith(f"{PREFIX}-{self.day:%Y%m%d}-")]

    def prepare(self):
        from ..skill_trader import WATCH
        ok, probs = self.logs["day"].verify()
        ok2, probs2 = self.logs["lessons"].verify()
        if not (ok and ok2):
            raise RuntimeError("its records do not verify: " + "; ".join((probs + probs2)[:2]))
        self.symbols = [s for s in WATCH if s not in ("SPY", "QQQ")]
        self.daily = daily_looks(self.api, self.symbols + ["SPY"], self.day)
        for o in self.orders_today():                                   # a second job of the same day carries on, it never doubles
            _, _, rest = o["client_order_id"].split("-", 2)
            self.sent += 1
            self.taken.add(o["symbol"])
            idea = rest.rsplit(f"-{o['symbol']}-", 1)[0]
            side = "buy" if f"-{o['symbol']}-L-" in o["client_order_id"] else "sell"
            self.risks[o["symbol"]] = (side, float(o["client_order_id"].rsplit("-r", 1)[1]))
            when = datetime.fromisoformat((o.get("submitted_at") or o.get("created_at") or "")[:19] + "+00:00") if (o.get("submitted_at") or o.get("created_at")) else None
            from ..daytrade_live import NY
            s = session_of(when.astimezone(NY).strftime("%H:%M")) if when else None
            if s:
                self.tried[(s, idea)] = self.tried.get((s, idea), 0) + 1
        self.lessons = {k: v for k, v in LN.in_force(self.logs["lessons"]).items() if v.get("book") == "day"}
        self.trades = LN.closed(self.logs["day"])
        self.ready = True
        self.log(f"learning lab: {len(self.daily)} stocks ready, {len(self.lessons)} lessons in force, {self.sent} lab trades already today")

    def poll(self, now, equity, left, factor, guard, cro):
        """`left` = what risk_left() says is unused of the day's $5,000; factor(side) = the combined-risk factor (0 = blocked);
        guard(risk) = combined limit + kill switch; cro(plan) = locked guard + risk officer. The last two return (ok, why)."""
        from ..daytrade_live import DAY_RISK_USD, at, fresh
        from ..skill_trader import fetch_bars
        if self.problem:
            return
        session = session_of(now.strftime("%H:%M"))
        bar = now.replace(minute=now.minute - now.minute % 5, second=0, microsecond=0)
        if not session or bar == self.last_bar or (now - bar).total_seconds() < 5:
            return                                                     # once per finished 5-minute bar
        if not self.ready:
            try:
                self.prepare()
            except Exception as e:  # noqa: BLE001 - without its records or prices the lab sits the session out
                self.problem = f"{type(e).__name__}: {str(e)[:160]}"
                self.log(f"learning lab: sits this session out - {self.problem}")
                return
        self.last_bar = bar
        if self.sent >= MAX_ENTRIES:
            return
        raw = {}
        for i in range(0, len(self.symbols) + 1, 16):
            raw.update(fetch_bars(self.api, (["SPY"] + self.symbols)[i:i + 16], at(self.day, "09:30"), now, "iex"))
        looks = looks_from(raw, self.daily, now)
        spy = looks.pop("SPY", None)
        if not spy:
            self.log("learning lab: no market line from SPY yet")
            return
        used = {i: n for (s, i), n in self.tried.items() if s == session}
        plans, passed = choose(self.day.isoformat(), session, looks, spy, self.taken, used, self.trades, self.lessons, MAX_ENTRIES - self.sent, factor)
        for x in passed:
            self.tried[(session, x["idea"])] = self.tried.get((session, x["idea"]), 0) + 1
            self.logs["day"].append("passed", f"LD-PASS-{self.day}-{session}-{x['idea']}-{x['symbol']}", {"date": self.day.isoformat(), "session": session, **x}, "bot/lab/day.py")
            self.log(f"learning lab: {x['idea']} {x['symbol']} skipped because of a lesson")
        for p in plans:
            self.tried[(session, p["idea"])] = self.tried.get((session, p["idea"]), 0) + 1
            if DAY_RISK_USD - left + p["risk"] > DAY_USED_MAX:
                self.log(f"learning lab: {p['idea']} {p['symbol']} not sent - the lab's share of the day's risk is used")
                continue
            ok, why = guard(p["risk"])
            if ok:
                ok, age = fresh(p["bar"], self.day)
                why = f"the data was {age:.0f} minutes old"
            if ok:
                ok, why = cro(p)
            if not ok:
                self.log(f"learning lab: {p['idea']} {p['symbol']} blocked - {why}")
                continue
            body = order_body(p, self.day.isoformat())
            try:
                o = self.api.call("POST", "/v2/orders", body)
            except Exception as e:  # noqa: BLE001
                self.taken.add(p["symbol"])
                self.log(f"learning lab: {p['idea']} {p['symbol']} refused by the broker - {str(e)[:120]}")
                continue
            left -= p["risk"]
            self.sent += 1
            self.taken.add(p["symbol"])
            self.risks[p["symbol"]] = (p["side"], p["risk"])
            self.logs["day"].append("entry", f"LD-{self.day}-{p['idea']}-{p['symbol']}", entry_record(p, self.day.isoformat(), now, o.get("id"), body["client_order_id"]), "bot/lab/day.py")
            self.log(f"learning lab: {'LONG' if p['side'] == 'buy' else 'SHORT'} {p['qty']} {p['symbol']} at ~{p['ref']:.2f} ({p['idea']}), stop {p['stop']}, "
                     f"target {p['target']}, risk ${p['risk']:.0f}")


def looks_from(raw: dict, daily: dict, now) -> dict:
    """{symbol: look()} from the broker's 5-minute bars that are finished at `now`."""
    from ..daytrade_live import NY
    out, utc = {}, now.astimezone(timezone.utc)
    for s, bs in raw.items():
        done = []
        for b in sorted(bs, key=lambda b: b["t"]):
            t = datetime.fromisoformat(b["t"].replace("Z", "+00:00"))
            if t + timedelta(minutes=5) <= utc:
                done.append(dict(b, hm=t.astimezone(NY).strftime("%H:%M")))
        x = I.look(done, daily.get(s))
        if x:
            out[s] = x
    return out


def entry_record(p: dict, day: str, now, order_id, cid) -> dict:
    usd = abs(p["target"] - p["ref"]) * p["qty"]
    return {"book": "day", "date": day, "at": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "session": p["session"], "idea": p["idea"], "symbol": p["symbol"],
            "side": p["side"], "qty": p["qty"], "ref": p["ref"], "stop": p["stop"], "target": p["target"], "risk": p["risk"], "bar": p["bar"],
            "atr": p["atr"], "exit_rule": p["exit_rule"], "why": p["why"] + ".", "expect": {**p["expect"], "win_usd": round(usd, 2), "lose_usd": p["risk"]}, "tags": p["tags"], "size": p["size"],
            "lessons": p["lessons"], "lesson_text": p["lesson_text"], "order_id": order_id, "client_order_id": cid, "strategy": DAY_STRATEGY}


# ------------------------------------------------------------------------------------------------ after the close
def outcome_text(e: dict, o: dict) -> str:
    """What happened next to what was expected, in one or two sentences."""
    how = {"target": "It reached its target", "stop": "It hit its stop", "close": "It was closed before the bell, short of both its target and its stop",
           "time": "Its three days were up", "drop": "It fell too far and was sold", "rise": "It rose far enough and was sold"}.get(o["how"], "It was closed")
    exp = e.get("expect") or {}
    text = f"{how}: {'-' if round(o['pnl']) < 0 else '+'}${abs(o['pnl']):,.0f}, {o['r']:+.1f} times the risk."
    if o.get("best_r") is not None and o["r"] <= 0 and o["best_r"] >= 0.7:
        text += f" It had been {o['best_r']:.1f} times its risk ahead first."
    if (exp.get("from_trades") or 0) >= 5:
        gap = o["r"] - exp["r"]
        text += f" That is {'about what' if abs(gap) < 0.3 else 'better than' if gap > 0 else 'worse than'} was expected."
    return text


def settle(api, day, log=print, trade_log=None) -> int:
    """Write the outcome of every finished lab trade from the broker's own fills. Returns how many were written."""
    from tools.daytrade_reconcile import fills as all_fills
    from ..skill_trader import fetch_bars
    from ..daytrade_live import NY, at
    L = trade_log or LN.logs()["day"]
    done = {r["ref"] for r in L.load() if r["kind"] == "outcome"}
    todo = [r for r in L.load() if r["kind"] == "entry" and r["id"] not in done]
    if not todo:
        return 0
    first = min(r["data"]["date"] for r in todo)
    fs = sorted(all_fills(api.call, first), key=lambda f: (f["transaction_time"], f["id"]))
    n = 0
    for r in todo:
        e = r["data"]
        ins = [f for f in fs if f.get("order_id") == e["order_id"]]
        q = sum(float(f["qty"]) for f in ins)
        if not q:
            if e["date"] < day.isoformat():
                L.append("outcome", f"{r['id']}~OUT", {"how": "unfilled", "pnl": 0.0, "r": None, "text": "The order was never filled, so there is nothing to learn from it."},
                         "bot/lab/day.py", ref=r["id"])
                n += 1
            continue
        px, t0 = sum(float(f["qty"]) * float(f["price"]) for f in ins) / q, ins[-1]["transaction_time"]
        need, val, t1 = q, 0.0, None
        for f in fs:                                                   # one lab trade per stock and day: the next opposite fills close it
            if f["symbol"] != e["symbol"] or f["transaction_time"] < t0 or (f["side"] == "buy") == (e["side"] == "buy") or need <= 1e-9:
                continue
            m = min(need, float(f["qty"]))
            need, val, t1 = need - m, val + m * float(f["price"]), f["transaction_time"]
        if need > 1e-9:
            log(f"learning lab: {e['symbol']} is not closed yet, its result is written later")
            continue
        out, sg = val / q, 1 if e["side"] == "buy" else -1
        pnl = (out - px) * q * sg
        per = abs(e["ref"] - e["stop"])
        how = "target" if (out - e["target"]) * sg >= -0.15 * per else "stop" if (out - e["stop"]) * sg <= 0.15 * per else "close"
        o = {"entry": round(px, 4), "entry_at": t0, "exit": round(out, 4), "exit_at": t1, "how": how, "pnl": round(pnl, 2), "r": round(pnl / e["risk"], 3),
             "slip_r": round((px - e["ref"]) * sg / per, 3)}
        try:
            a, b = (datetime.fromisoformat(x.replace("Z", "+00:00")) for x in (t0, t1))
            rest = fetch_bars(api, [e["symbol"]], a - timedelta(minutes=5), at(a.astimezone(NY).date(), "15:50"), "iex").get(e["symbol"], [])
            bs = [x for x in rest if x["t"] <= t1]
            after = [x for x in rest if x["t"] > t0]                      # whole bars after the entry, to the flatten
            if after and e.get("atr"):
                o["what_if"] = I.what_if(e["side"], px, e["atr"], after)
            hi, lo = max(x["h"] for x in bs), min(x["l"] for x in bs)
            best, worst = (hi, lo) if sg > 0 else (lo, hi)
            o.update(best_r=round(max(0, (best - px) * sg / per), 2), worst_r=round(min(0, (worst - px) * sg / per), 2), minutes=round((b - a).total_seconds() / 60))
        except Exception as x:  # noqa: BLE001 - the path is extra colour; the result stands without it
            log(f"learning lab: {e['symbol']} path not read ({type(x).__name__})")
        o["text"] = outcome_text(e, o)
        L.append("outcome", f"{r['id']}~OUT", o, "bot/lab/day.py", ref=r["id"])
        n += 1
    log(f"learning lab: {n} results written")
    return n


def after_close(api, day, log=print, root=None) -> None:
    """The close job's last step: results, lessons, the note. Nothing at all while the lab has never been switched on."""
    from . import allowed, note
    L = LN.logs(root)
    if not L["day"].load() and not L["swing"].load() and not (allowed("day") or allowed("swing")):
        return
    settle(api, day, log, L["day"])
    for book in ("day", "swing"):
        for r in LN.update(book, LN.closed(L[book]), day.isoformat(), L["lessons"]):
            log(f"learning lab: lesson {r['kind']}: {r['data']['text']}")
    note.write(day.isoformat(), root=root)


def realised(root=None) -> dict:
    """{date the trade closed: P&L} of the day book, for the pages that explain the account's moves."""
    out = {}
    for t in LN.closed(LN.logs(root)["day"]):
        d = (t.get("exit_at") or t["date"])[:10]
        out[d] = round(out.get(d, 0.0) + t["pnl"], 2)
    return out
