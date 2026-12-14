"""GitHub Actions stage: Alpaca daily bars for the deal targets (and the acquirers of stock deals), read only with the
market-data keys, kept in the gitignored download cache (exchange data is never committed). Saved instead, all DERIVED:

  data/mergerarb/deal_metrics.jsonl   per deal: the symbol used and how it was found, the price check, the entry day,
                                      the entry spread and its annualised value, the premium over the unaffected price,
                                      the outcome and the universe trade's return (no prices)
  data/mergerarb/tracks.json          the daily net return of every grid point of the rules (and the research-only
                                      hedged variant), with costs and exposure, plus every trade
  data/mergerarb/event_study.json     the targets' and acquirers' abnormal returns around the announcement (derived)
  data/mergerarb/prices_summary.json  counts: deals with prices, symbol sources, price-check failures

Alpaca's SIP history starts in 2016, so the back-test uses deals whose first filing is from 1 Mar 2016 on.
"""
from __future__ import annotations

import bisect
import gzip
import json
import math
import re
import sys
import time
import urllib.parse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional

from . import parse as P
from . import rules as R
from . import sec as S
from . import sim as SIM

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "mergerarb"
BARS = S.CACHE / "bars"
FIRST = "2016-03-01"
CAL_START = "2015-01-02"


def log(*a):
    print(*a, flush=True)


class Api:
    def __init__(self):
        from bot.daytrade_live import Alpaca
        self.a = Alpaca()

    def data(self, path):
        for k in range(6):
            try:
                return self.a.call("GET", path, data=True)
            except Exception as e:  # noqa: BLE001
                if k == 5 or ("HTTP 4" in str(e) and "429" not in str(e)):
                    raise
                time.sleep(2 + 3 * k)

    def trading(self, path):
        return self.a.call("GET", path)


def bars(api: Api, sym: str, start: str, end: str, adj: str) -> List[dict]:
    key = BARS / f"{re.sub(r'[^A-Za-z0-9.]', '_', sym)}_{start}_{end}_{adj}.json.gz"
    got = S._gz_read(key)
    if got is not None:
        return json.loads(got)
    q = {"symbols": sym, "timeframe": "1Day", "adjustment": adj, "feed": "sip", "start": f"{start}T00:00:00Z",
         "end": f"{end}T23:59:59Z", "limit": 10000, "sort": "asc", "asof": "-"}
    out, token = [], None
    while True:
        if token:
            q["page_token"] = token
        try:
            r = api.data("/v2/stocks/bars?" + urllib.parse.urlencode(q)) or {}
        except Exception as e:  # noqa: BLE001 - asof '-' refused: the default symbol mapping, and say so
            if q.get("asof") and "asof" in str(e).lower():
                q.pop("asof")
                continue
            raise
        out += [{"d": b["t"][:10], "c": b["c"], "v": b.get("v", 0)} for b in (r.get("bars") or {}).get(sym, [])]
        token = r.get("next_page_token")
        if not token:
            break
    S._gz_write(key, json.dumps(out))
    return out


def norm(s: str) -> str:
    return " ".join(sorted(P._tokens(s or "")))


def asset_index(api: Api) -> Dict[str, List[dict]]:
    """Alpaca's active AND inactive US equities by normalised name (a fallback when the filing gives no symbol)."""
    key = S.CACHE / "alpaca_assets.json.gz"
    got = S._gz_read(key)
    if got is None:
        assets = []
        for st in ("active", "inactive"):
            assets += [{k: a.get(k) for k in ("symbol", "name", "status", "exchange")}
                       for a in api.trading(f"/v2/assets?status={st}&asset_class=us_equity")]
        got = json.dumps(assets)
        S._gz_write(key, got)
    idx: Dict[str, List[dict]] = {}
    for a in json.loads(got):
        idx.setdefault(norm(a.get("name")), []).append(a)
    return idx


def calendar(api: Api, end: str):
    spy = bars(api, "SPY", CAL_START, end, "all")
    bil = bars(api, "BIL", CAL_START, end, "all")
    days = [b["d"] for b in spy]
    bm = {b["d"]: b["c"] for b in bil}
    cash = [None]
    for i in range(1, len(days)):
        a, b = bm.get(days[i - 1]), bm.get(days[i])
        cash.append(b / a - 1 if a and b else 0.0)
    spyc = [b["c"] for b in spy]
    return days, cash, spyc


def idx_on_or_after(days: List[str], d: str) -> int:
    i = bisect.bisect_left(days, d)
    if i >= len(days):    # beyond the calendar: extrapolate in trading days
        extra = (date.fromisoformat(d) - date.fromisoformat(days[-1])).days * 252 // 365
        return len(days) - 1 + max(extra, 1)
    return i


def panel_from_bars(days, raw, adj, i0, i1) -> dict:
    """Arrays over calendar indices i0..i1: raw close, total return (from adjusted closes), dollar volume."""
    rc = {b["d"]: b["c"] for b in raw}
    rv = {b["d"]: b["v"] for b in raw}
    ac = {b["d"]: b["c"] for b in adj}
    close, ret, dvol = [], [], []
    for i in range(i0, i1 + 1):
        d = days[i]
        c = rc.get(d)
        close.append(c)
        dvol.append(c * rv[d] if c is not None and rv.get(d) is not None else None)
        a, ap = ac.get(d), ac.get(days[i - 1]) if i > 0 else None
        ret.append(a / ap - 1 if a and ap else None)
    last = max((k for k in range(len(close)) if close[k] is not None), default=None)
    return {"close": close, "ret": ret, "dvol": dvol, "last_rel": last}


def event_study(events: List[dict], prices: Dict[str, Dict[str, float]], market: str = "SPY") -> dict:
    """tools.eventlab when it is there (the sibling thread's event-study tool); else a market-model fallback here:
    OLS on days -250..-11, CAR over (-1, 1) and (0, 5), cross-sectional t."""
    try:
        from tools.eventlab import study
        res = study.run(events, prices, market=market, estimation=(-250, -11), window=(-10, 10), cars=[(-1, 1), (0, 5)],
                        model="market", min_estimation=120)
        groups = study.by_group(res)
        return {"engine": "tools.eventlab", "tests": res.get("tests"), "caar": res.get("caar"),
                "by_group": {g: (v.get("tests") if isinstance(v, dict) else None) for g, v in (groups or {}).items()},
                "n_events": len(res.get("events") or []), "excluded": len(res.get("excluded") or [])}
    except ImportError:
        pass
    mk = prices[market]
    mdays = sorted(mk)
    pos = {d: i for i, d in enumerate(mdays)}

    def rets(series, i):
        a, b = series.get(mdays[i - 1]), series.get(mdays[i])
        return b / a - 1 if a and b else None
    out = {}
    for ev in events:
        s = prices.get(ev["symbol"])
        if not s:
            continue
        j0 = bisect.bisect_left(mdays, ev["date"])
        if j0 >= len(mdays) or j0 - 250 < 1:
            continue
        xs, ys = [], []
        for k in range(j0 - 250, j0 - 10):
            x, y = rets(mk, k), rets(s, k)
            if x is not None and y is not None:
                xs.append(x)
                ys.append(y)
        if len(xs) < 120:
            continue
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        vx = sum((x - mx) ** 2 for x in xs)
        beta = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / vx if vx > 0 else 0.0
        alpha = my - beta * mx
        for a, b in ((-1, 1), (0, 5)):
            car, ok = 0.0, True
            for k in range(j0 + a, j0 + b + 1):
                if k >= len(mdays):
                    ok = False
                    break
                x, y = rets(mk, k), rets(s, k)
                if x is None or y is None:
                    ok = False
                    break
                car += y - alpha - beta * x
            if ok:
                out.setdefault(f"{ev.get('group')}|{a},{b}", []).append(car)
    res = {}
    for k, v in sorted(out.items()):
        n = len(v)
        m = sum(v) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)) if n > 1 else None
        res[k] = {"n": n, "mean_car": m, "median_car": sorted(v)[n // 2], "t": (m / (sd / math.sqrt(n))) if sd else None,
                  "pos_share": sum(1 for x in v if x > 0) / n}
    return {"engine": "fallback market model (tools.eventlab not on this branch)", "results": res}


def run(smoke: bool = False) -> int:
    t_start = time.time()
    src = OUT / ("deals_smoke.jsonl" if smoke else "deals.jsonl")
    deals = [json.loads(l) for l in src.open()]
    api = Api()
    end = (date.today() - timedelta(days=1)).isoformat()
    days, cash, spyc = calendar(api, end)
    log(f"calendar {days[0]}..{days[-1]} ({len(days)} days); {len(deals)} deal records")
    names = asset_index(api)
    from bot import risk_lock as RL
    mtr = float(RL.LIMITS["MAX_TRADE_RISK"])
    panels, metrics, counts = [], [], {}
    ev_events, ev_prices = [], {"SPY": {d: c for d, c in zip(days, spyc)}}

    def bump(k):
        counts[k] = counts.get(k, 0) + 1
    for d in deals:
        if d["excluded"] or d["first_filing"]["date"] < FIRST:
            continue
        tf = d.get("terms_first") or {}
        kind = None
        if tf.get("type") == "cash" and tf.get("cash"):
            kind, cash_px = "cash", tf["cash"]
        elif tf.get("type") in ("stock", "mixed") and tf.get("ratio") and not tf.get("collar") and (d.get("acquirer") or {}).get("ticker"):
            kind, cash_px = "hedged", (tf.get("cash") or 0.0) if tf["type"] == "mixed" else 0.0
        else:
            bump("not a cash deal or a fixed-ratio stock deal with a known acquirer")
            continue
        t0 = d["first_filing"]["date"]
        ann = d["announcement"]["date"]
        od = d["outcome"].get("completed_date") or d["outcome"].get("date")
        stop = (date.fromisoformat(t0) + timedelta(days=900)).isoformat()
        wend = min(end, ((date.fromisoformat(od) + timedelta(days=45)).isoformat() if od else stop))
        if wend < t0:
            wend = min(end, stop)
        wstart = (date.fromisoformat(ann) - timedelta(days=400)).isoformat()
        i0, i1 = idx_on_or_after(days, wstart), min(idx_on_or_after(days, wend), len(days) - 1)
        sig = idx_on_or_after(days, t0)
        if sig >= len(days) - 1:
            bump("first filing after the price data")
            continue
        cands = []
        if d.get("target_ticker"):
            cands.append((d["target_ticker"], "filing text"))
        for a in names.get(norm(d.get("target_name")), [])[:3]:
            if a["symbol"] not in [c[0] for c in cands]:
                cands.append((a["symbol"], "Alpaca asset name"))
        chosen = None
        for sym, how in cands:
            raw = bars(api, sym, days[i0], days[i1], "raw")
            if not raw:
                continue
            adj = bars(api, sym, days[i0], days[i1], "all")
            pn = panel_from_bars(days, raw, adj, i0, i1)
            c_sig = next((pn["close"][k - i0] for k in range(sig + 1, min(sig + 6, i1 + 1)) if pn["close"][k - i0]), None)
            if c_sig is None:
                continue
            if kind == "cash":
                ok = R.SYMBOL_BAND[0] <= c_sig / cash_px <= R.SYMBOL_BAND[1]
            else:
                ok = True
            if ok:
                chosen = (sym, how, pn, raw, adj)
                break
        if not chosen:
            bump("no symbol passed the price check" if cands else "no symbol")
            metrics.append({"deal_id": d["deal_id"], "kind": kind, "symbol": None, "candidates": [c[0] for c in cands],
                            "why": "no symbol passed the price check" if cands else "no symbol"})
            continue
        sym, how, pn, raw, adj = chosen
        bump(f"symbol from {how}")
        p = {"id": d["deal_id"], "kind": kind, "signal_i": sig, "i0": i0, "close": pn["close"], "ret": pn["ret"],
             "dvol": pn["dvol"], "cash": cash_px, "outcome": d["outcome"]["status"], "flags": d.get("flags_first") or {},
             "equity_value": (d["shares_outstanding"] * cash_px) if (d.get("shares_outstanding") and kind == "cash") else None}
        ai = idx_on_or_after(days, ann)
        ua = pn["close"][ai - 5 - i0] if 0 <= ai - 5 - i0 < len(pn["close"]) else None
        p["unaffected"] = ua
        ec = d.get("expected_close_first")
        p["exp_close_i"] = idx_on_or_after(days, ec) if ec else None
        p["term_i"] = idx_on_or_after(days, d["outcome"]["date"]) if d["outcome"]["status"] in ("broken", "terminated_then_acquired") else None
        last_abs = i0 + pn["last_rel"] if pn["last_rel"] is not None else None
        p["last_i"] = last_abs if (last_abs is not None and last_abs < i1 - 3 and last_abs < len(days) - 8) else None
        if kind == "hedged":
            asym = d["acquirer"]["ticker"]
            araw = bars(api, asym, days[i0], days[i1], "raw")
            aadj = bars(api, asym, days[i0], days[i1], "all")
            if not araw:
                bump("hedged: no acquirer bars")
                continue
            ap = panel_from_bars(days, araw, aadj, i0, i1)
            p["acq_close"], p["acq_ret"], p["ratio"] = ap["close"], ap["ret"], tf["ratio"]
            s_sig = SIM.spread_at(p, sig + 1)
            if s_sig is None or not (-0.15 <= s_sig <= 0.6):
                bump("hedged: implied spread outside -15%..60% (wrong symbol or ratio)")
                continue
        panels.append(p)
        # the universe trade: enter at the first close after the first filing, no filters, the same exits
        e_i = sig + 1
        c_e = pn["close"][e_i - i0] if e_i - i0 < len(pn["close"]) else None
        sp = SIM.spread_at(p, e_i)
        prem = (cash_px / ua - 1) if (kind == "cash" and ua) else None
        metrics.append({"deal_id": d["deal_id"], "kind": kind, "symbol": sym, "symbol_source": how,
                        "first_filing": t0, "announcement": ann, "entry": days[e_i] if c_e else None,
                        "entry_spread": sp, "premium_vs_unaffected": prem, "outcome": d["outcome"]["status"],
                        "days_first_filing_to_outcome": d.get("days_first_filing_to_outcome"),
                        "expected_close": ec, "regulatory_high": R.regulatory_high(p["flags"]),
                        "delisted_in_window": p["last_i"] is not None})
        ev_key = f"{sym}@{d['deal_id']}"
        ev_prices[ev_key] = {b["d"]: b["c"] for b in adj}
        ev_events.append({"id": d["deal_id"], "symbol": ev_key, "date": ann, "timing": None,
                          "group": f"{kind}:{'broken' if d['outcome']['status'] in ('broken', 'broken_inferred') else 'other'}"})
        if smoke and len(panels) >= 40:
            break
    log(f"panels: {len(panels)} ({sum(1 for p in panels if p['kind'] == 'cash')} cash, "
        f"{sum(1 for p in panels if p['kind'] == 'hedged')} hedged); counts {counts}")
    # universe trades (no filters, no capital limit): the per-deal facts the owner asked for
    uni = {"min_spread": -1.0, "max_spread": 10.0, "reg": "all", "min_adv": 0.0, "universe": True}
    out = {"built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "calendar": [days[0], days[-1]],
           "rules": {"grid": R.GRID, "params_default": R.PARAMS, "cost_bps": R.COST_BPS, "max_trade_risk": mtr},
           "dates": days[1:], "variants": {}, "hedged": {}, "universe": {}}
    for kind in ("cash", "hedged"):
        ps = [p for p in panels if p["kind"] == kind]
        u = SIM.simulate(days, cash, ps, uni, max_trade_risk=1e-6, max_gross=1e9)
        out["universe"][kind] = {"stats": SIM.deal_stats(u["trades"]), "trades": u["trades"], "skipped": u["skipped"]}
        for prm in R.grid_points():
            res = SIM.simulate(days, cash, ps, prm, max_trade_risk=mtr)
            tgt = out["variants"] if kind == "cash" else out["hedged"]
            tgt[R.label(prm)] = {"returns": [round(x, 10) for x in res["returns"]], "costs": [round(x, 10) for x in res["costs"]],
                                 "exposure": [round(x, 5) for x in res["exposure"]], "trades": res["trades"],
                                 "skipped": res["skipped"], "deal_stats": SIM.deal_stats(res["trades"]),
                                 "track": SIM.track_stats(res["returns"])}
    name = "_smoke" if smoke else ""
    (OUT / f"tracks{name}.json").write_text(json.dumps(out))
    with open(OUT / f"deal_metrics{name}.jsonl", "w") as fh:
        for m in metrics:
            fh.write(json.dumps(m, sort_keys=True) + "\n")
    try:
        es = event_study(ev_events, ev_prices)
    except Exception as e:  # noqa: BLE001 - reported, not hidden
        es = {"error": f"{type(e).__name__}: {e}"}
    if not smoke:
        (OUT / "event_study.json").write_text(json.dumps(es, indent=1, sort_keys=True))
    summ = {"built_at": out["built_at"], "deals_in": len(deals), "panels": len(panels), "counts": counts,
            "universe_cash": out["universe"]["cash"]["stats"], "universe_hedged": out["universe"]["hedged"]["stats"],
            "seconds": round(time.time() - t_start),
            "licensing": "Alpaca bars stay in the Actions cache; only derived spreads, returns and counts are saved"}
    (OUT / f"prices{name}_summary.json").write_text(json.dumps(summ, indent=1, sort_keys=True))
    log(json.dumps(summ, indent=1)[:3000])
    log(json.dumps(es)[:2000])
    return 0


if __name__ == "__main__":
    sys.exit(run("smoke" in sys.argv))
