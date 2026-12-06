"""
bot/reality/level4.py - Financial Brain 58.0, level 4: the quote-aware simulator (execution.QuoteSimulator) checked
against the day trader's real paper fills.

For every filled order of the day trader's Alpaca PAPER account (GET /v2/orders, read-only), this GitHub job fetches
that order's own window of SIP quotes and trade prints (day-trader keys: the SIP plan) and predicts the fill without
looking at the broker's fill:
  market orders  (entries, end-of-day closes): the NBBO when the broker received the order (submitted_at)
  bracket exits  which leg came first (stop or take-profit) after the entry filled, and the exit price
The same orders are simulated at level 3 (1-minute bars with the stated costs) to compare the two levels on the same
fills. What this measures is agreement with Alpaca's PAPER fill engine, which fills against real quotes; it is not a
test against real-money executions (evidence level E is not authorized).

PRE-REGISTERED before the first run (6 Dec 2026, before any quote was fetched; not changed after seeing results):
  VALIDATED WITH HISTORICAL DATA only if all three hold:
   (a) market orders: median |level-4 price - paper fill| <= 2.0 bps
   (b) market orders: level 4's median absolute error <= level 3's on the same orders
   (c) brackets that exited through a leg: level 4 names the same first leg as the broker in >= 90% of them
  Otherwise the status stays TESTED WITH SYNTHETIC DATA and the misses are reported.
Saved: the paper orders' own facts (type, times, fill price: the account's records) and the derived errors. Quotes,
trades and bars are used inside the run; only their SHA-256 is kept (licensed data).
"""
from __future__ import annotations

import hashlib
import json
import statistics
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from ..data import ROOT
from . import brokers as BR
from .execution import LEVEL4_LABEL, QuoteSimulator, Simulator, bracket_exit, ts_ns

NY = ZoneInfo("America/New_York")
OUT = ROOT / "state" / "reality"
TOUCH = ("at the touch", "inside the spread", "better than the far side", "worse than the touch")
CRITERIA = {"market_median_abs_bps_max": 2.0, "level4_not_worse_than_level3": True, "bracket_first_leg_agreement_min": 0.90,
            "registered": "2026-12-06 (before the first run)"}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


# ---------------------------------------------------------------------------------------------------- reads
def orders(api, after: str = "2026-11-01T00:00:00Z") -> list[dict]:
    """Every order of the paper account (nested legs), oldest first."""
    out, seen, cur = [], set(), after
    for _ in range(40):
        page = api.get(BR.PAPER, "/v2/orders", {"status": "all", "limit": 500, "after": cur, "direction": "asc", "nested": "true"}) or []
        new = [o for o in page if o["id"] not in seen]
        if not new:
            break
        for o in new:
            seen.add(o["id"])
        out += new
        cur = new[-1]["submitted_at"]
        if len(page) < 500:
            break
    return out


def _pages(api, path: str, key: str, params: dict, max_pages: int = 30) -> list[dict]:
    out, token = [], None
    for _ in range(max_pages):
        q = dict(params)
        if token:
            q["page_token"] = token
        r = api.get(BR.DATA, path, q) or {}
        out += r.get(key) or []
        token = r.get("next_page_token")
        if not token:
            break
    return out


def quotes(api, symbol: str, start: datetime, end: datetime) -> list[dict]:
    return _pages(api, f"/v2/stocks/{symbol}/quotes", "quotes", {"start": _iso(start), "end": _iso(end), "limit": 10000, "feed": "sip", "sort": "asc"})


def trades(api, symbol: str, start: datetime, end: datetime) -> list[dict]:
    return _pages(api, f"/v2/stocks/{symbol}/trades", "trades", {"start": _iso(start), "end": _iso(end), "limit": 10000, "feed": "sip", "sort": "asc"})


def minute_bars(api, symbol: str, start: datetime, end: datetime) -> list[dict]:
    return _pages(api, f"/v2/stocks/{symbol}/bars", "bars", {"start": _iso(start), "end": _iso(end), "timeframe": "1Min", "limit": 10000,
                                                             "feed": "sip", "adjustment": "raw", "sort": "asc"})


# ---------------------------------------------------------------------------------------------------- helpers
def fact(o: dict, parent: dict | None = None) -> dict:
    """The order's own facts as the paper account records them (no account number exists on an order)."""
    keep = ("id", "client_order_id", "symbol", "side", "type", "order_class", "qty", "filled_qty", "filled_avg_price", "limit_price",
            "stop_price", "status", "submitted_at", "filled_at", "time_in_force")
    f = {k: o.get(k) for k in keep}
    if parent:
        f["parent_id"] = parent["id"]
    return f


def signed_bps(side: str, sim: float, actual: float) -> float:
    """Positive = the simulation is WORSE for the trader than the paper fill."""
    return (sim - actual) / actual * 1e4 * (1 if side == "buy" else -1)


def touch_label(side: str, px: float, bid: float, ask: float) -> str:
    """Where a fill sits against the quote: at the touch (the ask for a buy, the bid for a sell), better, or worse."""
    touch = ask if side == "buy" else bid
    if abs(px - touch) < 0.005:
        return "at the touch"
    better = px < touch if side == "buy" else px > touch
    if better:
        return "inside the spread" if bid < px < ask else "better than the far side"
    return "worse than the touch"


def regular(bars: list[dict]) -> list[dict]:
    """Bars of the regular session only: bracket legs at the paper broker do not trigger outside it."""
    out = []
    for b in bars:
        t = ts_ns(b["t"]).astimezone(NY)
        if t.weekday() < 5 and (9, 30) <= (t.hour, t.minute) < (16, 0):
            out.append(b)
    return out


def level3_market(symbol: str, side: str, qty: float, at: str, bars: list[dict]) -> dict | None:
    sim = Simulator(level=3)
    sim.submit({"client_order_id": "L3", "symbol": symbol, "side": side, "qty": qty, "type": "market", "tif": "day"}, at)
    for b in bars:
        t0 = ts_ns(b["t"])
        f = sim.on_bar(symbol, {"t": _iso(t0), "end": _iso(t0 + timedelta(minutes=1)), "o": b["o"], "h": b["h"], "l": b["l"],
                                "c": b["c"], "v": b.get("v")})
        if f:
            o = sim.orders["SIM-L3"]
            return {"price": o["avg_fill"], "first_fill_at": f[0]["at"], "level": f[0]["level"]}
    return None


def last_close_before(bars: list[dict], at: datetime) -> float | None:
    c = [b for b in bars if ts_ns(b["t"]) + timedelta(minutes=1) <= at]
    return float(c[-1]["c"]) if c else None


# ---------------------------------------------------------------------------------------------------- the check
def market_row(api, o: dict, hashes: dict) -> dict:
    sym, side = o["symbol"], o["side"]
    t0 = ts_ns(o["submitted_at"])
    qty, actual = float(o["filled_qty"]), float(o["filled_avg_price"])
    tf = ts_ns(o["filled_at"]) if o.get("filled_at") else t0
    q = quotes(api, sym, t0 - timedelta(seconds=5), min(max(t0 + timedelta(seconds=5), tf + timedelta(seconds=2)), t0 + timedelta(seconds=60)))
    hashes[f"{o['id']} quotes"] = _sha(q)
    sim = QuoteSimulator(q)
    l4 = sim.market(side, qty, t0)
    bars = minute_bars(api, sym, t0 - timedelta(minutes=3), t0 + timedelta(minutes=4))
    hashes[f"{o['id']} 1Min"] = _sha(bars)
    l3 = level3_market(sym, side, qty, _iso(t0), bars)
    ideal = last_close_before(bars, t0)
    row = {"order": fact(o), "kind": "market", "paper_fill": actual,
           "paper_delay_s": (ts_ns(o["filled_at"]) - t0).total_seconds() if o.get("filled_at") else None,
           "level4": {k: l4.get(k) for k in ("filled", "price", "at", "nbbo", "spread", "vs_mid_bps", "quotes_walked", "beyond_displayed_size", "why")},
           "level3": l3, "idealized_last_close": ideal}
    if l4.get("filled"):
        row["level4_error_bps"] = signed_bps(side, l4["price"], actual)
        row["level4_exact_cent"] = abs(l4["price"] - actual) < 0.005
        row["paper_fill_vs_nbbo"] = touch_label(side, actual, l4["nbbo"]["bid"], l4["nbbo"]["ask"])
        at_fill = sim.nbbo_at(tf)                          # diagnosis: the quote when the paper engine actually filled
        if at_fill is not None and o.get("filled_at"):
            row["paper_fill_vs_nbbo_at_fill_time"] = touch_label(side, actual, float(at_fill["bp"]), float(at_fill["ap"]))
    if l3:
        row["level3_error_bps"] = signed_bps(side, l3["price"], actual)
    if ideal:
        row["idealized_error_bps"] = signed_bps(side, ideal, actual)
    return row


def bracket_row(api, parent: dict, legs: list[dict], exit_order: dict | None, hashes: dict) -> dict:
    """Which leg comes first after the entry fill, by event time (level 4) and by 1-minute bars (level 3)."""
    sym = parent["symbol"]
    pos = "long" if parent["side"] == "buy" else "short"
    xside = "sell" if pos == "long" else "buy"
    stop = next((l for l in legs if l.get("type") in ("stop", "stop_limit")), None)
    tp = next((l for l in legs if l.get("type") == "limit"), None)
    t_in = ts_ns(parent["filled_at"])
    filled_leg = next((l for l in legs if float(l.get("filled_qty") or 0) > 0), None)
    actual_kind = ("stop" if filled_leg is stop else "target") if filled_leg else ("close order" if exit_order else "open")
    actual_exit = filled_leg or exit_order
    t_end = ts_ns(actual_exit["filled_at"]) + timedelta(minutes=5) if actual_exit and actual_exit.get("filled_at") else t_in + timedelta(hours=7)
    # a leg can fill only while it exists: up to its fill, cancellation, expiry or replacement (the bot's own close
    # cancels the legs first; on the days a position was carried overnight the legs were already gone)
    if filled_leg:                                     # the OCO partner is cancelled at the fill: the fill's window stands
        live_until = t_end
    else:
        ends = [ts_ns(l[k]) for l in legs for k in ("canceled_at", "expired_at", "replaced_at") if l.get(k)]
        live_until = min([t_end] + ends) if ends else t_end
    sp = float(stop["stop_price"]) if stop and stop.get("stop_price") else None
    tg = float(tp["limit_price"]) if tp and tp.get("limit_price") else None
    qty = float(parent["filled_qty"])
    bars = regular(minute_bars(api, sym, t_in - timedelta(minutes=1), t_end))
    hashes[f"{parent['id']} 1Min exit"] = _sha(bars)
    after = [b for b in bars if ts_ns(b["t"]) + timedelta(minutes=1) > t_in and ts_ns(b["t"]) <= live_until]
    # level 3: bars in order, stop assumed first when one bar reaches both
    l3 = None
    for b in [b for b in bars if t_in <= ts_ns(b["t"]) and ts_ns(b["t"]) + timedelta(minutes=1) <= live_until + timedelta(minutes=1)]:
        if sp is None:
            break
        r = bracket_exit(pos, sp, tg if tg is not None else (1e12 if pos == "long" else -1e12), b)
        if r:
            l3 = {"exit": r["reason"], "price": r["exit"], "ambiguous": r["ambiguous"], "bar": b["t"]}
            break
    # candidate minutes for each leg (bars exclude the same non-price prints as the trigger rule)
    cand = []
    for b in after:
        lo, hi = float(b["l"]), float(b["h"])
        hit_s = sp is not None and ((lo <= sp) if pos == "long" else (hi >= sp))
        hit_t = tg is not None and ((hi > tg) if pos == "long" else (lo < tg))
        if hit_s or hit_t:
            cand.append(ts_ns(b["t"]))
        if len(cand) >= 3:
            break
    tr, qs = [], []
    for c in cand:
        a, z = max(c - timedelta(seconds=1), t_in), c + timedelta(minutes=1)
        tr += trades(api, sym, a, z)
        qs += quotes(api, sym, a, z + timedelta(seconds=5))
    hashes[f"{parent['id']} exit prints"] = _sha(tr)
    hashes[f"{parent['id']} exit quotes"] = _sha(qs)
    l4 = None
    if sp is not None and cand:
        sim = QuoteSimulator(qs, tr)
        r = sim.bracket(pos, qty, sp, tg, t_in, min(cand[-1] + timedelta(minutes=1), live_until))
        if r.get("exit"):
            l4 = {"exit": r["exit"], "price": r["fill"].get("price"), "at": r["fill"].get("at"), "trigger_at": r.get("trigger_at"),
                  "other_leg_at": r.get("other_leg_at")}
    row = {"order": fact(parent), "legs": [fact(l, parent) for l in legs], "kind": "bracket exit", "position": pos,
           "stop": sp, "target": tg, "actual_exit": actual_kind,
           "actual_price": float(actual_exit["filled_avg_price"]) if actual_exit and actual_exit.get("filled_avg_price") else None,
           "actual_at": actual_exit.get("filled_at") if actual_exit else None, "level4": l4, "level3": l3,
           "candidate_minutes": [_iso(c) for c in cand], "legs_live_until": _iso(live_until)}
    if actual_kind in ("stop", "target"):
        row["level4_same_leg"] = bool(l4 and l4["exit"] == actual_kind)
        row["level3_same_leg"] = bool(l3 and l3["exit"] == actual_kind)
        if l4 and l4.get("price") and row["actual_price"]:
            row["level4_exit_error_bps"] = signed_bps(xside, l4["price"], row["actual_price"])
            if l4.get("trigger_at") and row["actual_at"]:
                row["paper_fill_after_level4_trigger_s"] = (ts_ns(row["actual_at"]) - ts_ns(l4["trigger_at"])).total_seconds()
        if l3 and row["actual_price"]:
            row["level3_exit_error_bps"] = signed_bps(xside, l3["price"], row["actual_price"])
    elif actual_kind == "close order":
        row["note"] = "neither leg filled before the bot's own close order: level 4 should find no leg before it"
        row["level4_same_leg"] = l4 is None or (l4.get("trigger_at") and actual_exit.get("filled_at") and ts_ns(l4["trigger_at"]) > ts_ns(actual_exit["filled_at"]))
        row["level3_same_leg"] = l3 is None or ts_ns(l3["bar"]) >= ts_ns(actual_exit["filled_at"]) - timedelta(minutes=1)
    return row


def run(api, limit: int | None = None) -> dict:
    allo = orders(api)
    by_id = {o["id"]: o for o in allo}
    hashes, rows, skipped = {}, [], []
    filled = [o for o in allo if float(o.get("filled_qty") or 0) > 0 and o.get("filled_avg_price")]
    closes = [o for o in filled if o.get("order_class") in (None, "", "simple") and o["type"] == "market"]
    for o in filled[: limit or len(filled)]:
        if o["type"] != "market":
            continue
        try:
            rows.append(market_row(api, o, hashes))
        except Exception as e:                            # noqa: BLE001 - one order's data gap is reported, not fatal
            skipped.append({"order": o["id"], "why": f"{type(e).__name__}: {str(e)[:160]}"})
    for p in [o for o in filled if o.get("order_class") == "bracket"][: limit or 10_000]:
        legs = p.get("legs") or []
        t_in = ts_ns(p["filled_at"])
        exit_order = None
        if not any(float(l.get("filled_qty") or 0) > 0 for l in legs):
            later = [c for c in closes if c["symbol"] == p["symbol"] and c["side"] != p["side"] and ts_ns(c["submitted_at"]) > t_in]
            exit_order = min(later, key=lambda c: ts_ns(c["submitted_at"])) if later else None
        try:
            rows.append(bracket_row(api, p, legs, exit_order, hashes))
        except Exception as e:                            # noqa: BLE001
            skipped.append({"order": p["id"], "why": f"{type(e).__name__}: {str(e)[:160]}"})
    res = {"built": now(), "label": LEVEL4_LABEL, "criteria": CRITERIA, "orders_seen": len(allo), "filled": len(filled),
           "rows": rows, "skipped": skipped, "data_sha256": hashes,
           "data": "Alpaca SIP quotes, trades and 1-minute bars for each order's window (used in the run; not saved)",
           "what_is_compared": "Alpaca's paper fill engine (fills against real quotes); not real-money execution"}
    res["summary"] = summarize(rows)
    return res


def summarize(rows: list[dict]) -> dict:
    mk = [r for r in rows if r["kind"] == "market" and "level4_error_bps" in r]
    both = [r for r in mk if "level3_error_bps" in r]
    br = [r for r in rows if r["kind"] == "bracket exit" and r["actual_exit"] in ("stop", "target")]
    closes = [r for r in rows if r["kind"] == "bracket exit" and r["actual_exit"] == "close order"]
    med = lambda xs: statistics.median(xs) if xs else None
    s = {"market_orders": len(mk),
         "level4_median_abs_bps": med([abs(r["level4_error_bps"]) for r in mk]),
         "level4_mean_signed_bps": statistics.mean([r["level4_error_bps"] for r in mk]) if mk else None,
         "level4_exact_to_the_cent": sum(1 for r in mk if r.get("level4_exact_cent")),
         "level3_median_abs_bps_same_orders": med([abs(r["level3_error_bps"]) for r in both]),
         "level4_median_abs_bps_same_orders": med([abs(r["level4_error_bps"]) for r in both]),
         "idealized_median_abs_bps": med([abs(r["idealized_error_bps"]) for r in mk if "idealized_error_bps" in r]),
         "paper_fill_vs_nbbo_at_submission": {k: sum(1 for r in mk if r.get("paper_fill_vs_nbbo") == k) for k in TOUCH},
         "paper_fill_vs_nbbo_at_fill_time": {k: sum(1 for r in mk if r.get("paper_fill_vs_nbbo_at_fill_time") == k) for k in TOUCH},
         "paper_delay_s_median": med([r["paper_delay_s"] for r in mk if r.get("paper_delay_s") is not None]),
         "paper_delay_s_max": max([r["paper_delay_s"] for r in mk if r.get("paper_delay_s") is not None], default=None),
         "bracket_exits_through_a_leg": len(br),
         "level4_same_first_leg": sum(1 for r in br if r.get("level4_same_leg")),
         "level3_same_first_leg": sum(1 for r in br if r.get("level3_same_leg")),
         "level3_ambiguous_bars": sum(1 for r in br if (r.get("level3") or {}).get("ambiguous")),
         "closed_by_the_bot_before_any_leg": len(closes),
         "level4_agrees_no_leg_before_close": sum(1 for r in closes if r.get("level4_same_leg")),
         "level4_exit_median_abs_bps": med([abs(r["level4_exit_error_bps"]) for r in br if "level4_exit_error_bps" in r]),
         "level3_exit_median_abs_bps": med([abs(r["level3_exit_error_bps"]) for r in br if "level3_exit_error_bps" in r]),
         "paper_stop_fill_after_print_s_median": med([r["paper_fill_after_level4_trigger_s"] for r in br
                                                      if r["actual_exit"] == "stop" and "paper_fill_after_level4_trigger_s" in r])}
    a = s["level4_median_abs_bps"] is not None and s["level4_median_abs_bps"] <= CRITERIA["market_median_abs_bps_max"]
    b = (s["level4_median_abs_bps_same_orders"] is not None and s["level3_median_abs_bps_same_orders"] is not None
         and s["level4_median_abs_bps_same_orders"] <= s["level3_median_abs_bps_same_orders"])
    c = bool(br) and s["level4_same_first_leg"] / len(br) >= CRITERIA["bracket_first_leg_agreement_min"]
    s["criteria_met"] = {"a_market_median_abs_bps": a, "b_not_worse_than_level3": b, "c_first_leg_agreement": c}
    s["status"] = ("VALIDATED WITH HISTORICAL DATA (against the paper broker's fills)" if a and b and c else
                   "TESTED WITH SYNTHETIC DATA (the historical comparison did not meet every pre-registered criterion)")
    return s
