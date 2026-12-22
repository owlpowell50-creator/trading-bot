"""Theme basket paper trader (EXPERIMENTAL). Owner's decision, 9 Dec 2026: "start trading them all".

The five QF-THEME-1 baskets failed the firm's gates (their backtest is flattered by hindsight), so the Skeptic's block
is overridden here by the owner, on paper only, and every record is marked experimental.

Money split: 20% of the account to each of the five baskets, equal weight inside each basket. Names held by several
baskets (NVDA, SPCX, SATS...) simply add up. Rebalanced to that target on the first run and on the last trading day of
each month, only where a holding is more than 1% of the account away from target.

Where it trades: its OWN Alpaca paper account, keys THEMES_APCA_KEY_ID / THEMES_APCA_SECRET_KEY. The long-term bot
rebalances its whole account to CORE and the day trader goes flat every day, so neither account can hold the baskets.
Guards, all before any order: the paper endpoint is hard-coded; keys that match the long-term or day-trader keys are
refused; an account holding anything outside the theme names is refused (it would be another bot's account).
Without those keys it keeps a simulated paper book from closing prices, so the record starts either way.
State: state/firm/themes_live.json. Notes: "Quant Firm/08 - Theme Baskets Live.md".
"""
from __future__ import annotations

import calendar
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from typing import Dict, Optional

from firm import themes
from . import config
from .data import ROOT

PAPER = "https://paper-api.alpaca.markets"
DATA = "https://data.alpaca.markets"
STATE = ROOT / "state" / "firm" / "themes_live.json"
NOTE = ROOT / "Quant Firm" / "08 - Theme Baskets Live.md"
START_CASH = 100_000.0
BAND = 0.01
SLEEVES = ["T1-musk-ecosystem", "T2-ai-compute-power", "T3-musk-plus-ai", "T4-us-grid", "T5-space"]


def target(tradable=None) -> Dict[str, float]:
    """Account weights: 20% per basket, equal weight inside it, summed across baskets."""
    w: Dict[str, float] = {}
    for b in SLEEVES:
        names = [s for s in themes.BASKETS[b] if tradable is None or s in tradable]
        for s in names:
            w[s] = w.get(s, 0.0) + (1 / len(SLEEVES)) / len(names)
    return w


class Client:
    def __init__(self, key: str, sec: str):
        self.h = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec, "Content-Type": "application/json"}

    def __call__(self, method, path, body=None, host=PAPER):
        req = urllib.request.Request(host + path, method=method, headers=self.h,
                                     data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                t = r.read().decode()
                return json.loads(t) if t else {}
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Alpaca {method} {path.split('?')[0]}: HTTP {e.code}") from None


def keys():
    k, s = os.environ.get("THEMES_APCA_KEY_ID", "").strip(), os.environ.get("THEMES_APCA_SECRET_KEY", "").strip()
    if not (k and s):
        return None
    others = {os.environ.get(n, "").strip() for n in ("APCA_API_KEY_ID", "APCA_DT_KEY_ID")} - {""}
    if k in others:
        raise RuntimeError("the theme keys are the same as another bot's keys: refusing (it would trade that bot's account)")
    return k, s


def check_account(api) -> dict:
    acct = api("GET", "/v2/account")
    if not str(acct.get("account_number", "")).startswith("PA"):
        raise RuntimeError("not a paper account: refusing")
    held = {p["symbol"] for p in api("GET", "/v2/positions")}
    foreign = held - set(themes.ALL)
    if foreign:
        raise RuntimeError(f"the theme account holds {len(foreign)} names outside the baskets: refusing (another bot's account?)")
    return acct


def last_closes(api, syms) -> Dict[str, float]:
    out = {}
    for i in range(0, len(syms), 50):
        part = ",".join(syms[i:i + 50])
        snap = api("GET", f"/v2/stocks/snapshots?symbols={part}&feed=iex", host=DATA)
        for s, v in (snap or {}).items():
            p = ((v or {}).get("latestTrade") or {}).get("p") or ((v or {}).get("dailyBar") or {}).get("c")
            if p:
                out[s] = float(p)
    return out


def month_end_today(api, today: str) -> bool:
    last = calendar.monthrange(int(today[:4]), int(today[5:7]))[1]      # the broker refuses a date like 31 February
    cal = api("GET", f"/v2/calendar?start={today}&end={today[:8]}{last}")
    days = [c["date"] for c in cal]
    return bool(days) and days[-1] == today


def loss_pause(st, equity: float) -> Optional[str]:
    """Why no order may go out, or None. The same limit as the long-term bot's halt (max_drawdown_halt in "02 - Risk Limits"):
    that far below its best value, the account sends no orders. A recovery does not lift it: only the owner resumes an account."""
    if st.get("loss_pause"):
        return st["loss_pause"]
    limit = float(config.load()["max_drawdown_halt"])
    peak = max([START_CASH, equity] + [float(h["account"]["equity"]) for h in st["history"]])
    fall = 1 - equity / peak
    return f"{fall:.1%} below its best value of ${peak:,.0f} (limit {limit:.0%})" if fall >= limit else None


def last_rebalance(st) -> Optional[str]:
    return st.get("last_rebalance") or max((h["date"] for h in st["history"] if h.get("rebalanced")), default=None)


def missed_month_end(api, today: str, last: Optional[str]) -> bool:
    """True when no run landed on the last trading day of the previous month (GitHub starts some days not at all), so
    that month's rebalance is still owed. The first run of the new month then makes it up, once."""
    if not last:
        return False
    end = date.fromisoformat(today[:8] + "01") - timedelta(days=1)
    days = [c["date"] for c in api("GET", f"/v2/calendar?start={end.isoformat()[:8]}01&end={end.isoformat()}")]
    return any(last < d <= end.isoformat() for d in days)


def load() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"experimental": True, "owner_decision": "2026-12-09: \"start trading them all\" (paper only)",
            "split": "20% per basket, equal weight inside", "started": None, "sim": {"cash": START_CASH, "units": {}},
            "sleeves": {}, "bench": {}, "history": [], "orders": []}


def sleeve_values(st, px):
    """Each basket's own paper value, started at $20,000 on day one and held/rebalanced like the account."""
    out = {}
    for b, sl in st["sleeves"].items():
        out[b] = sl["cash"] + sum(u * px.get(s, 0) for s, u in sl["units"].items())
    return out


def rebalance_sleeves(st, px, start=False):
    for b in SLEEVES:
        names = [s for s in themes.BASKETS[b] if s in px]
        sl = st["sleeves"].get(b) or {"cash": START_CASH / len(SLEEVES), "units": {}}
        val = sl["cash"] + sum(u * px.get(s, 0) for s, u in sl["units"].items())
        sl = {"cash": 0.0, "units": {s: val / len(names) / px[s] for s in names}}
        st["sleeves"][b] = sl


def run(today: Optional[str] = None, http=None) -> dict:
    today = today or datetime.now(timezone.utc).date().isoformat()
    st = load()
    k = keys()
    live = http or (Client(*k) if k else None)
    if http is None:
        from firm import equities
        dk = equities.data_keys()     # long-term pair, or the day trader's when the long-term key ID is blank
        if not all(dk):
            raise RuntimeError("no Alpaca paper keys for market data")
    data = http or Client(*dk)
    if live is not None and http is None:
        check_account(live)
    px = last_closes(data, sorted(set(themes.ALL) | {"SPY", "QQQ"}))
    tw = target(set(px))
    first = st["started"] is None
    due = first or month_end_today(data, today) or missed_month_end(data, today, last_rebalance(st))
    paused = None
    if not first:
        eq_now = float(live("GET", "/v2/account")["equity"]) if live is not None else (
            st["sim"]["cash"] + sum(u * px.get(s, 0) for s, u in st["sim"]["units"].items()))
        paused = loss_pause(st, eq_now)
        if paused:
            st["loss_pause"] = paused
        due = due and not paused                # still owed: missed_month_end makes it up once the pause ends
    if first:
        st["started"] = today
        st["bench"] = {"SPY": px.get("SPY"), "QQQ": px.get("QQQ")}
    if due:
        rebalance_sleeves(st, px)
        st["last_rebalance"] = today
    sent = []
    if live is not None:
        acct = check_account(live) if http is None else live("GET", "/v2/account")
        eq = float(acct["equity"])
        held = {p["symbol"]: float(p["market_value"]) for p in live("GET", "/v2/positions")}
        from .lab import swing                      # the learning trades share this account: the baskets leave their shares alone
        for s, q in swing.open_units(STATE.parents[2]).items():
            held[s] = max(0.0, held.get(s, 0.0) - q * px.get(s, 0.0))
        if due:
            orders = []
            for s in sorted(set(tw) | set(held)):
                diff = tw.get(s, 0) * eq - held.get(s, 0)
                if abs(diff) > BAND * eq:
                    orders.append((diff, s))
            for diff, s in sorted(orders):          # sells first, so the buys are paid for
                body = ({"symbol": s, "notional": f"{abs(diff):.2f}", "side": "sell", "type": "market", "time_in_force": "day"}
                        if diff < 0 else
                        {"symbol": s, "notional": f"{diff * 0.995:.2f}", "side": "buy", "type": "market", "time_in_force": "day"})
                # one order per name and day: a second run the same day is refused by the broker, never filled twice
                body["client_order_id"] = f"themes-{today.replace('-', '')}-{s}"
                try:
                    o = live("POST", "/v2/orders", body)
                    sent.append({"date": today, "symbol": s, "side": body["side"], "notional": body["notional"], "id": o.get("id"),
                                 "experimental": True})
                except RuntimeError as e:
                    sent.append({"date": today, "symbol": s, "side": body["side"], "error": str(e), "experimental": True})
        account = {"mode": "alpaca-paper (own account)", "equity": eq}
    else:
        sim = st["sim"]
        eq = sim["cash"] + sum(u * px.get(s, 0) for s, u in sim["units"].items())
        if due:
            sim["units"] = {s: w * eq * (1 - 0.001) / px[s] for s, w in tw.items()}
            sim["cash"] = eq - sum(u * px[s] for s, u in sim["units"].items())
        account = {"mode": "simulated paper book (no theme keys yet)", "equity": eq}
    st["orders"] += sent
    sv = sleeve_values(st, px)
    row = {"date": today, "account": account, "sleeves": {b: round(v, 2) for b, v in sv.items()},
           "spy": px.get("SPY"), "qqq": px.get("QQQ"), "rebalanced": due, "orders": len(sent),
           "paused": paused, "failed_orders": sum(1 for o in sent if o.get("error"))}
    st["history"] = [h for h in st["history"] if h["date"] != today] + [row]
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, indent=1))
    NOTE.write_text(note(st))
    return row


def _lab_line() -> str:
    from .lab import swing
    v = swing.pnl(root=STATE.parents[2])
    return f" Of that, {'-' if v < 0 else '+'}${abs(v):,.0f} came from the small learning trades ([[Learning Lab]]), not from the baskets; the baskets' own values are below." if v else ""


def note(st) -> str:
    h = st["history"][-1]
    b = st["bench"]
    pct = lambda a, z: f"{a / z - 1:+.1%}" if a and z else "n/a"  # noqa: E731
    lines = ["---", "tags: [firm, themes, experimental]", "---", "# Theme baskets, live paper record (EXPERIMENTAL)", "",
             f"Owner's decision {st['owner_decision']}. Started {st['started']}. Split: {st['split']}. "
             "Rebalanced on the last trading day of each month, or on the next run if that day was missed. These baskets failed the firm's gates; this is the honest "
             "forward test.", "", f"Account: {h['account']['mode']}, equity ${h['account']['equity']:,.0f} "
             f"({pct(h['account']['equity'], START_CASH)} since start) on {h['date']}." + _lab_line(), "",
             "| Basket | Value | Since start |", "|---|---|---|"]
    for k, v in h["sleeves"].items():
        lines.append(f"| {k} | ${v:,.0f} | {pct(v, START_CASH / len(SLEEVES))} |")
    lines += [f"| SPY | | {pct(h['spy'], b.get('SPY'))} |", f"| QQQ | | {pct(h['qqq'], b.get('QQQ'))} |", ""]
    if h.get("paused"):
        lines += ["", f"> [!danger] Paused: the account is {h['paused']}. No orders are sent until the owner resumes it.", ""]
    if h.get("failed_orders"):
        lines += ["", f"> [!warning] {h['failed_orders']} of {h['orders']} orders were refused on {h['date']}: "
                  + ", ".join(o["symbol"] for o in st["orders"] if o["date"] == h["date"] and o.get("error"))
                  + ". Those holdings are off target until the next rebalance.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    _row = run()
    print(json.dumps(_row, indent=1))
    sys.exit(1 if _row["failed_orders"] or _row["paused"] else 0)     # the record is saved; the red run opens an issue
