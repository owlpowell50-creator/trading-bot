"""
history.py - the point-in-time replay of the Technical Market Analyst's signal rules (Financial Brain 45.0).

The rules (ta-signal@1, bot/technical/signal.py) were written and exercised on synthetic series only. Before any real
price is replayed, the protocol below - what is measured, the primary tests, the multiple-testing correction and the
"historically supported" bar - is appended to the hash-chained signal log (kind 'protocol', id TA-HISTORY-PROTOCOL-1).
The replay then runs the SAME analysis the live agent runs (analysis.analyze_pk = analyze_tf on the bars up to the date;
tests check the equality) at the close of the last session of every week, on daily bars up to that close and on weekly
bars completed by it. Outcomes use only later bars.

What a "supported" result would still NOT be: a validated edge. The universe is today's S&P 500 (companies that left the
index are missing; a member counts only from the date it was added), every window has now been looked at once, and the
owner has adopted nothing. A rule change is a new rule version with its own protocol (champion vs challenger).
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from statistics import pstdev

from ..data import ROOT
from ..opportunity import gate as GT
from ..opportunity import history as OH
from ..opportunity import indicators as I
from ..opportunity import ledger as OL
from . import analysis as A
from . import memory as M
from . import signal as S
from . import weekly as WK

PROTOCOL_ID = "TA-HISTORY-PROTOCOL-1"
OUT = ROOT / "state" / "technical" / "backtest.json"
NOTE = ROOT / "Company" / "Technical" / "Backtest of the technical signal rules v1.md"
H = (5, 20, 60)
SPLIT = "2021-01-01"
PROTOCOL = {
    "rule_version": S.VERSION,
    "rules": "bot/technical/signal.py decide(), unchanged, on bot/technical/analysis.py (the live agent's code path)",
    "universe": "index:sp500 = state/opportunity/universes/sp500.json (current members). A member counts only from its date_added; "
                "companies that LEFT the index are missing (survivorship bias, stated in every result)",
    "window": ["2016-01-01", "2026-11-27"],
    "cadence": "the close of the last session of each week (SPY's calendar); daily analysis on bars up to that close, weekly analysis on "
               "the weeks completed by it (the week of the date is complete because the date is its last session)",
    "data": "Alpaca daily bars, SIP feed, adjusted for splits and dividends (adjustment=all); weekly bars built by bot/technical/weekly.py",
    "eligibility": "at least 260 daily and 60 complete weekly bars, valid OHLC (indicators.check_bars), member of the index by the date",
    "signals": {
        "buy": "decide() for a stock nobody holds -> BUY CANDIDATE or NO TRADE",
        "sell_hold": "decide() as if the stock were held -> SELL / REDUCE CANDIDATE or HOLD (hypothetical holdings: measures the sell rule)",
        "daily_only": "decide() for a stock nobody holds with the weekly-trend condition switched off (research flag ignore_weekly); "
                      "split by the weekly view at the time: the timeframe-agreement test"},
    "outcomes": "BUY and daily-only candidates: bot.opportunity.ledger.evaluate (buy-stop entry within 5 sessions, stop, target 1, "
                "30-session time exit; gaps fill at the open; stop and target in one daily bar = AMBIGUOUS, excluded from R). "
                "Every signal: close-to-close return 5, 20 and 60 sessions after the signal close",
    "costs": "20 bp round trip (bot.opportunity.gate.cost_bp, swing horizon); every R figure is net of it; also reported at double costs",
    "benchmarks": "(a) the mean forward return of every eligible member on the same dates (the unconditional base rate), "
                  "(b) SPY over the same window",
    "regimes": "SPY at the signal close. trend: bull = close above a RISING 200-day average (rising over 20 sessions), bear = below a "
               "FALLING one, sideways = otherwise. volatility (method R1 of bot/learn/regime.py): 20-day realised volatility vs its own last "
               "252 values, high above the 80th percentile, low below the 20th, else normal",
    "split": f"design 2016-2020 / out-of-sample {SPLIT[:4]}-2026. The rules were fixed on synthetic data before this replay, so neither half "
             "was used to fit them; the split is a stability check",
    "statistics": "date-clustered: signals from the same week are averaged first (they share one market move), then a t-test across weeks; "
                  "95% interval of mean net R by bootstrap over calendar months (bot.opportunity.history._boot)",
    "primary_tests": [
        "P1 BUY: mean net R per triggered trade > 0",
        "P2 BUY: 20-session return minus the same-date universe mean > 0",
        "P3 BUY: 60-session return minus the same-date universe mean > 0",
        "P4 SELL/REDUCE (hypothetical holdings): 20-session return minus the same-date universe mean < 0",
        "P5 timeframe agreement: daily-only candidates, mean net R with the weekly trend bullish minus with it not bullish > 0",
        "P6 timeframe agreement: the same difference for the 20-session excess return > 0"],
    "multiple_testing": "Holm-Bonferroni over the six primary tests, family-wise error 5%. Everything else (years, regimes, sectors, "
                        "trigger types, holding periods) is DESCRIPTIVE and tests nothing",
    "supported_if": "BUY rules historically supported only if: at least 200 triggered trades with a result AND P1 and P2 reject after Holm "
                    "AND mean net R > 0 in BOTH halves AND mean net R > 0 at double costs. The weekly condition earns its place only if P5 "
                    "rejects after Holm. The sell rule is informative only if P4 rejects after Holm",
    "meaning": "historically supported is NOT validated: survivorship-biased universe, one look at every window, no owner adoption, no "
               "prospective record yet. Nothing here can change what a bot trades.",
}


# ------------------------------------------------------------------------------------------------------------ stats
def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e-300
        de = d * c
        h *= de
        if abs(de - 1.0) < 3e-12:
            break
    return h


def _ibeta(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lb) * _betacf(b, a, 1 - x) / b


def t_sf(t, df):
    """P(T > t) for Student's t with df degrees of freedom."""
    if df <= 0 or t is None or not math.isfinite(t):
        return None
    tail = 0.5 * _ibeta(df / 2.0, 0.5, df / (df + t * t))
    return tail if t > 0 else 1.0 - tail


def _mean(x):
    return sum(x) / len(x) if x else None


def _sd(x):
    if len(x) < 2:
        return None
    m = _mean(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def cluster_means(pairs):
    """[(cluster, value)] -> one mean per cluster (signals from the same week share one market move)."""
    by = {}
    for k, v in pairs:
        if v is not None:
            by.setdefault(k, []).append(v)
    return [sum(v) / len(v) for v in by.values()]


def one_sample(pairs, alternative="greater"):
    cm = cluster_means(pairs)
    n = len(cm)
    out = {"observations": sum(1 for _, v in pairs if v is not None), "clusters": n, "mean_of_cluster_means": _r(_mean(cm), 5)}
    sd = _sd(cm)
    if n < 10 or not sd:
        return dict(out, t=None, df=None, p=None, note="fewer than 10 clusters: not tested")
    t = _mean(cm) / (sd / math.sqrt(n))
    p = t_sf(t, n - 1) if alternative == "greater" else t_sf(-t, n - 1)
    return dict(out, t=_r(t, 3), df=n - 1, p=_r(p, 6), alternative=alternative)


def two_sample(pa, pb, alternative="greater"):
    """Welch's test on cluster means: is group a's mean above group b's?"""
    a, b = cluster_means(pa), cluster_means(pb)
    out = {"a": {"observations": sum(1 for _, v in pa if v is not None), "clusters": len(a), "mean": _r(_mean(a), 5)},
           "b": {"observations": sum(1 for _, v in pb if v is not None), "clusters": len(b), "mean": _r(_mean(b), 5)}}
    if len(a) < 10 or len(b) < 10:
        return dict(out, t=None, df=None, p=None, note="fewer than 10 clusters in a group: not tested")
    va, vb = _sd(a) ** 2 / len(a), _sd(b) ** 2 / len(b)
    if va + vb == 0:
        return dict(out, t=None, df=None, p=None, note="no variance")
    t = (_mean(a) - _mean(b)) / math.sqrt(va + vb)
    df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    p = t_sf(t, df) if alternative == "greater" else t_sf(-t, df)
    return dict(out, difference=_r(_mean(a) - _mean(b), 5), t=_r(t, 3), df=_r(df, 1), p=_r(p, 6), alternative=alternative)


def holm(tests, alpha=0.05):
    """Holm-Bonferroni step-down over tests with a p value; untested ones never reject."""
    have = sorted([t for t in tests if t.get("p") is not None], key=lambda t: t["p"])
    m = len(tests)
    stop = False
    adj_prev = 0.0
    for k, t in enumerate(have):
        adj = min(1.0, max(adj_prev, (m - k) * t["p"]))
        adj_prev = adj
        t["p_holm"] = _r(adj, 6)
        if not stop and t["p"] <= alpha / (m - k):
            t["reject"] = True
        else:
            stop = True
            t["reject"] = False
    for t in tests:
        if t.get("p") is None:
            t["p_holm"], t["reject"] = None, False
    return tests


def _r(x, d=4):
    return round(x, d) if isinstance(x, (int, float)) and math.isfinite(x) else None


# --------------------------------------------------------------------------------------------------------- regimes
def spy_regimes(spy):
    """{date: {'trend': bull|bear|sideways, 'r1_trend': up|down, 'volatility': high|normal|low}} from SPY bars, point in time."""
    c = [b["c"] for b in spy]
    s200 = I.sma(c, 200)
    rets = [None] + [math.log(c[k] / c[k - 1]) for k in range(1, len(c))]
    vol = [None] * len(c)
    for k in range(21, len(c)):
        vol[k] = pstdev(rets[k - 19:k + 1]) * math.sqrt(252)
    out = {}
    for k in range(len(c)):
        if k < 220 or s200[k] is None or s200[k - 20] is None:
            continue
        rising, above = s200[k] > s200[k - 20], c[k] > s200[k]
        tr = "bull" if above and rising else ("bear" if not above and not rising else "sideways")
        past = [v for v in vol[max(0, k - 251):k + 1] if v is not None]
        vr = None
        if len(past) >= 120 and vol[k] is not None:
            pct = sum(1 for v in past if v <= vol[k]) / len(past)
            vr = "high" if pct > 0.8 else ("low" if pct < 0.2 else "normal")
        out[spy[k]["d"]] = {"trend": tr, "r1_trend": "up" if above else "down", "volatility": vr}
    return out


# ---------------------------------------------------------------------------------------------------------- replay
def register(L, when=None):
    return L.append("protocol", PROTOCOL_ID, PROTOCOL, "bot/technical history (written before the replay)", recorded_at=when)


def week_ends(spy):
    """The last session of every complete week in SPY's calendar."""
    wk = WK.completed(WK.aggregate(spy))
    return [w["d"] for w in wk]


def replay(daily: dict, members: dict, spy: list, start=None, end=None, cfg=None, log=print):
    """daily: {symbol: bars}; members: {symbol: {'sector', 'date_added'}}; spy: SPY bars. Returns the raw rows."""
    from .agent import defaults
    cfg = cfg or defaults()
    start, end = start or PROTOCOL["window"][0], end or PROTOCOL["window"][1]
    dates = [d for d in week_ends(spy) if start <= d <= end]
    dset = set(dates)
    reg = spy_regimes(spy)
    spy_ix = {b["d"]: k for k, b in enumerate(spy)}
    spy_fwd = {d: {n: (spy[spy_ix[d] + n]["c"] / spy[spy_ix[d]]["c"] - 1) for n in H if spy_ix[d] + n < len(spy)} for d in dates}
    rows = {"buy": [], "daily_only": [], "sell": [], "counts": {"stock_weeks": 0, "BUY": 0, "NO TRADE": 0, "SELL": 0, "HOLD": 0,
                                                                "skipped_invalid": 0, "skipped_not_member": 0},
            "universe": {}, "hold": {}, "spy_fwd": spy_fwd, "regime": {d: reg.get(d) for d in dates}, "dates": dates}
    fresh = {"ok": True, "detail": "history replay (bars up to the date)"}
    for n, sym in enumerate(sorted(daily)):
        bars = daily[sym]
        if sym == "SPY" and sym not in members:
            continue
        if len(bars) < S.MIN_DAILY or I.check_bars(bars):
            rows["counts"]["skipped_invalid"] += 1
            continue
        meta = members.get(sym, {})
        added = (meta.get("date_added") or "")[:10]
        dpk = A.pack(bars, A.DAILY)
        wks = WK.completed(WK.aggregate(bars))
        wpk = A.pack(wks, A.WEEKLY)
        wix = {w["d"]: j for j, w in enumerate(wks)}
        for i, b in enumerate(bars):
            d = b["d"]
            if d not in dset or i + 1 < S.MIN_DAILY:
                continue
            j = wix.get(d)
            if j is None or j + 1 < S.MIN_WEEKLY:
                continue
            if added and d < added:
                rows["counts"]["skipped_not_member"] += 1
                continue
            rows["counts"]["stock_weeks"] += 1
            fwd = {h: (bars[i + h]["c"] / b["c"] - 1) for h in H if i + h < len(bars)}
            u = rows["universe"].setdefault(d, {h: [0.0, 0] for h in H})
            for h, v in fwd.items():
                u[h][0] += v
                u[h][1] += 1
            D = A.analyze_pk(dpk, i)
            W = A.analyze_pk(wpk, j)
            rg = reg.get(d) or {}
            ctx = {"held": False, "hypothetical": False, "fresh": fresh, "regime": {"trend": rg.get("r1_trend"), "volatility": rg.get("volatility")},
                   "equity": 100000.0}
            sig = S.decide(sym, W, D, ctx, cfg)
            base = {"d": d, "sym": sym, "sector": meta.get("sector") or "?", "fwd": fwd, "weekly": W["trend"]["view"], "daily": D["trend"]["view"],
                    "regime": rg.get("trend"), "vol": rg.get("volatility")}
            later = bars[i + 1:i + 1 + S.EXPIRY + S.HOLD_MAX + 40]
            if sig["assessment"] == S.BUY:
                rows["counts"]["BUY"] += 1
                rows["buy"].append(dict(base, **_trade(sig, later)))
            else:
                rows["counts"]["NO TRADE"] += 1
            if sig["assessment"] == S.BUY:
                rows["daily_only"].append(dict(rows["buy"][-1], group="weekly bullish"))
            elif W["trend"]["view"] != "bullish" and D["trend"]["view"] == "bullish":
                so = S.decide(sym, W, D, dict(ctx, ignore_weekly=True), cfg)
                if so["assessment"] == S.BUY:
                    rows["daily_only"].append(dict(base, group="weekly not bullish", **_trade(so, later)))
            hs = S.decide(sym, W, D, dict(ctx, hypothetical=True), cfg)
            if hs["assessment"] == S.SELL:
                rows["counts"]["SELL"] += 1
                rows["sell"].append(dict(base, reason=hs["reason"]))
            else:
                rows["counts"]["HOLD"] += 1
                hh = rows["hold"].setdefault(d, {h: [0.0, 0] for h in H})
                for h, v in fwd.items():
                    hh[h][0] += v
                    hh[h][1] += 1
        if n % 50 == 0:
            log(f"  {n} symbols replayed; {rows['counts']['BUY']} buy, {rows['counts']['SELL']} sell candidates so far")
    return rows


def _trade(sig, later):
    lv = sig["levels"]
    st = lv["setup"]
    o = OL.evaluate(st, later, lv["cost_bp_round_trip"])
    fb = None
    if o["triggered"] and st["setup_type"] == "ta_breakout" and o.get("status", "").startswith("STOPPED"):
        fb = o.get("sessions_held") is not None and o["sessions_held"] <= 3
    return {"type": st["setup_type"].replace("ta_", ""), "status": o["status"], "triggered": o["triggered"], "net_r": o.get("net_r"),
            "cost_r": o.get("cost_r"), "mae_r": o.get("mae_r"), "mfe_r": o.get("mfe_r"), "held_sessions": o.get("sessions_held"),
            "fill_date": o.get("fill_date"), "rr_planned": lv["reward_risk_after_costs"], "risk_atr": lv["risk_atr"], "false_breakout": fb}


# --------------------------------------------------------------------------------------------------------- summary
def _excess(rows, uni, spy_fwd):
    for r in rows:
        u = uni.get(r["d"], {})
        r["ex"] = {h: (r["fwd"][h] - u[h][0] / u[h][1]) for h in H if h in r["fwd"] and u.get(h) and u[h][1]}
        r["ex_spy"] = {h: (r["fwd"][h] - spy_fwd[r["d"]][h]) for h in H if h in r["fwd"] and h in spy_fwd.get(r["d"], {})}


def _fwd_block(rs):
    out = {}
    for h in H:
        f = [r["fwd"][h] for r in rs if h in r["fwd"]]
        ex = [r["ex"][h] for r in rs if h in r.get("ex", {})]
        es = [r["ex_spy"][h] for r in rs if h in r.get("ex_spy", {})]
        if not f:
            continue
        out[str(h)] = {"n": len(f), "mean_return": _r(_mean(f)), "share_up": _r(sum(1 for x in f if x > 0) / len(f)),
                       "mean_excess_vs_universe": _r(_mean(ex)), "share_beating_universe": _r(sum(1 for x in ex if x > 0) / len(ex)) if ex else None,
                       "mean_excess_vs_spy": _r(_mean(es))}
    return out


def _trade_block(rs):
    tr = [r for r in rs if r.get("net_r") is not None]
    out = {"signals": len(rs), "triggered": sum(1 for r in rs if r.get("triggered")), "with_result": len(tr),
           "outcomes": {k: sum(1 for r in rs if r.get("status") == k) for k in sorted({r.get("status") for r in rs if r.get("status")})}}
    if not tr:
        return out
    nr = [r["net_r"] for r in tr]
    t1 = sum(1 for r in tr if r["status"].startswith("TARGET 1"))
    st = sum(1 for r in tr if r["status"].startswith("STOPPED"))
    lo, hi = OH._boot(nr, [r["d"][:7] for r in tr]) if len(tr) >= 20 else (None, None)
    srt = sorted(nr)
    dbl = [r["net_r"] - (r["cost_r"] or 0) for r in tr]
    seq = sorted(tr, key=lambda r: (r.get("fill_date") or r["d"], r["sym"]))
    cum = peak = dd = 0.0
    for r in seq:
        cum += r["net_r"]
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    months = {}
    for r in seq:
        months[(r.get("fill_date") or r["d"])[:7]] = months.get((r.get("fill_date") or r["d"])[:7], 0.0) + r["net_r"]
    mae = [r["mae_r"] for r in tr if r.get("mae_r") is not None]
    br = [r for r in rs if r.get("type") == "breakout" and r.get("triggered")]
    out.update({"mean_net_r": _r(_mean(nr)), "median_net_r": _r(srt[len(srt) // 2]), "ci95_mean_net_r": [_r(lo), _r(hi)] if lo is not None else None,
                "total_net_r": _r(sum(nr), 2), "win_share": _r(sum(1 for x in nr if x > 0) / len(nr)),
                "target1_before_stop_share": _r(t1 / (t1 + st)) if t1 + st else None, "mean_net_r_double_costs": _r(_mean(dbl)),
                "mean_cost_r": _r(_mean([r["cost_r"] or 0 for r in tr])), "mean_planned_reward_risk": _r(_mean([r["rr_planned"] for r in tr if r.get("rr_planned")])),
                "max_drawdown_r_sequential": _r(dd, 2), "worst_month_r": _r(min(months.values()), 2) if months else None,
                "mean_adverse_excursion_r": _r(_mean(mae)), "share_adverse_beyond_1r": _r(sum(1 for x in mae if x <= -1) / len(mae)) if mae else None,
                "false_breakouts": {"triggered_breakouts": len(br), "stopped_within_3_sessions": sum(1 for r in br if r.get("false_breakout")),
                                    "share": _r(sum(1 for r in br if r.get("false_breakout")) / len(br)) if br else None},
                "mean_sessions_held": _r(_mean([r["held_sessions"] for r in tr if r.get("held_sessions") is not None]), 1)})
    return out


def _by(rs, key, trades=True):
    groups = {}
    for r in rs:
        groups.setdefault(key(r) or "?", []).append(r)
    out = {}
    for k in sorted(groups):
        g = groups[k]
        tr = [r["net_r"] for r in g if r.get("net_r") is not None]
        ex = [r["ex"][20] for r in g if 20 in r.get("ex", {})]
        out[k] = {"signals": len(g), **({"trades": len(tr), "mean_net_r": _r(_mean(tr))} if trades else {}),
                  "mean_excess_20_vs_universe": _r(_mean(ex)), "n_20": len(ex)}
    return out


def summarize(rows, meta=None):
    uni, spy_fwd = rows["universe"], rows["spy_fwd"]
    for k in ("buy", "daily_only", "sell"):
        _excess(rows[k], uni, spy_fwd)
    buy, sell, do = rows["buy"], rows["sell"], rows["daily_only"]
    agree = [r for r in do if r["group"] == "weekly bullish"]
    disagree = [r for r in do if r["group"] == "weekly not bullish"]
    wk = lambda r: r["d"]                                          # noqa: E731 - the cluster key: one signal date = one week
    tests = [
        {"id": "P1", "test": PROTOCOL["primary_tests"][0], **one_sample([(wk(r), r["net_r"]) for r in buy], "greater")},
        {"id": "P2", "test": PROTOCOL["primary_tests"][1], **one_sample([(wk(r), r["ex"].get(20)) for r in buy], "greater")},
        {"id": "P3", "test": PROTOCOL["primary_tests"][2], **one_sample([(wk(r), r["ex"].get(60)) for r in buy], "greater")},
        {"id": "P4", "test": PROTOCOL["primary_tests"][3], **one_sample([(wk(r), r["ex"].get(20)) for r in sell], "less")},
        {"id": "P5", "test": PROTOCOL["primary_tests"][4], **two_sample([(wk(r), r["net_r"]) for r in agree], [(wk(r), r["net_r"]) for r in disagree])},
        {"id": "P6", "test": PROTOCOL["primary_tests"][5], **two_sample([(wk(r), r["ex"].get(20)) for r in agree],
                                                                           [(wk(r), r["ex"].get(20)) for r in disagree])}]
    holm(tests)
    tb = _trade_block(buy)
    early = _trade_block([r for r in buy if r["d"] < SPLIT])
    late = _trade_block([r for r in buy if r["d"] >= SPLIT])
    rej = {t["id"]: t["reject"] for t in tests}
    supported = bool(tb.get("with_result", 0) >= 200 and rej["P1"] and rej["P2"] and (early.get("mean_net_r") or -1) > 0
                     and (late.get("mean_net_r") or -1) > 0 and (tb.get("mean_net_r_double_costs") or -1) > 0)
    uni_all = {str(h): _r(sum(u[h][0] for u in uni.values()) / max(1, sum(u[h][1] for u in uni.values()))) for h in H}
    hold_all = {str(h): _r(sum(u[h][0] for u in rows["hold"].values()) / max(1, sum(u[h][1] for u in rows["hold"].values()))) for h in H}
    spy_all = {str(h): _r(_mean([v[h] for v in spy_fwd.values() if h in v])) for h in H}
    doc = {
        "rule_version": S.VERSION, "protocol": PROTOCOL_ID, "window": PROTOCOL["window"], "sample_weeks": len(rows["dates"]), **(meta or {}),
        "counts": rows["counts"],
        "buy": {"trades": tb, "forward": _fwd_block(buy), "by_trigger": _by(buy, lambda r: r["type"]),
                "design_2016_2020": early, f"out_of_sample_{SPLIT[:4]}_2026": late},
        "sell_hypothetical_holdings": {"signals": len(sell), "forward": _fwd_block(sell), "by_reason": _by(sell, lambda r: r["reason"], trades=False),
                                       "precision_20": _r(sum(1 for r in sell if r["ex"].get(20, 0) < 0) / max(1, sum(1 for r in sell if 20 in r["ex"]))),
                                       "mean_return_after_hold_calls": hold_all},
        "timeframe_agreement": {"weekly_bullish": {"trades": _trade_block(agree), "forward": _fwd_block(agree)},
                                "weekly_not_bullish": {"trades": _trade_block(disagree), "forward": _fwd_block(disagree)}},
        "by_year": _by(buy, lambda r: r["d"][:4]), "by_market_trend": _by(buy, lambda r: r["regime"]), "by_volatility": _by(buy, lambda r: r["vol"]),
        "by_sector": _by(buy, lambda r: r["sector"]),
        "sell_by_market_trend": _by(sell, lambda r: r["regime"], trades=False),
        "benchmarks": {"universe_mean_forward_return": uni_all, "spy_mean_forward_return": spy_all,
                       "note": "the universe mean is every eligible member at every sample date: what a buy signal must beat"},
        "tests": tests, "multiple_testing": PROTOCOL["multiple_testing"], "supported": supported,
        "weekly_condition_earns_its_place": rej["P5"], "sell_rule_informative": rej["P4"],
        "caveats": ["survivorship bias: today's S&P 500 members only (from their date added); companies that left the index are missing",
                    "every window has now been looked at once: a later rule version cannot reuse it as unseen data",
                    "daily bars cannot order a stop and a target touched on the same day: those trades are AMBIGUOUS and excluded from R",
                    "costs are a flat 20 bp round trip; no borrow, no taxes, no market impact beyond that",
                    "signals of the same week are averaged before testing; trades can overlap in time (the R drawdown is sequential, not a portfolio)"],
    }
    doc["headline"] = headline(doc)
    return doc


def headline(doc):
    tb = doc["buy"]["trades"]
    tests = {t["id"]: t for t in doc["tests"]}
    p = lambda k: (f"p {tests[k]['p']:.3g}, Holm {tests[k]['p_holm']:.3g}" if tests[k].get("p") is not None else "not tested")  # noqa: E731
    f20 = doc["buy"]["forward"].get("20", {})
    s = (f"{tb.get('signals', 0)} BUY candidates, {tb.get('with_result', 0)} trades with a result: mean {tb.get('mean_net_r')} R net of costs "
         f"({p('P1')}); 20-session excess over the same-date universe {f20.get('mean_excess_vs_universe')} ({p('P2')}). "
         f"{'Historically supported (not validated).' if doc['supported'] else 'NOT historically supported by the pre-registered bar.'} "
         f"Weekly condition {'adds' if doc['weekly_condition_earns_its_place'] else 'not shown to add'} value (P5: {p('P5')}); "
         f"sell rule {'informative' if doc['sell_rule_informative'] else 'not shown to be informative'} (P4: {p('P4')}).")
    return s


def record_summary(path=None):
    """The replay verdict stored with every live signal (so a signal always says how its rule version fared)."""
    p = path or OUT
    if not p.exists():
        return {"replay": None, "note": "no history replay yet"}
    b = json.loads(p.read_text())
    tb = b["buy"]["trades"]
    return {"replay": b["protocol"], "generated": b.get("generated"), "supported": b["supported"], "buy_mean_net_r": tb.get("mean_net_r"),
            "buy_trades": tb.get("with_result"), "buy_excess_20_vs_universe": b["buy"]["forward"].get("20", {}).get("mean_excess_vs_universe"),
            "weekly_condition_earns_its_place": b.get("weekly_condition_earns_its_place"), "sell_rule_informative": b.get("sell_rule_informative")}


def write(doc):
    doc["generated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1))
    NOTE.parent.mkdir(parents=True, exist_ok=True)
    NOTE.write_text(note(doc))
    return doc


def _tbl(d, cols):
    lines = ["| " + " | ".join(["group"] + [c[0] for c in cols]) + " |", "|" + "---|" * (len(cols) + 1)]
    for k, v in d.items():
        lines.append("| " + " | ".join([str(k)] + [str(v.get(c[1])) for c in cols]) + " |")
    return lines


def note(doc):
    tb = doc["buy"]["trades"]
    L = ["---", "categories:", '  - "[[Research]]"', "type: backtest", f"rule_version: {doc['rule_version']}", f"protocol: {doc['protocol']}",
         f"generated: {doc['generated']}", f"supported: {str(doc['supported']).lower()}", "---", "",
         f"# Backtest {doc['rule_version']}: the Technical Market Analyst's signal rules", "",
         "> [!warning] Research only", "> A point-in-time replay on today's S&P 500 members. Historically supported is not validated, and nothing here "
         "changes what a bot trades. The protocol was written to the signal log before the replay ran.", "",
         f"**Headline.** {doc['headline']}", "",
         f"Window {doc['window'][0]} to {doc['window'][1]}, {doc['sample_weeks']} weekly sample dates, {doc['counts']['stock_weeks']} stock-weeks "
         f"({doc.get('symbols_with_bars', '?')} symbols, data: {doc.get('provider', '?')}).", "",
         "## Pre-registered tests (Holm-Bonferroni, family-wise 5%)", "", "| id | test | clusters | mean | t | p | Holm p | rejects |", "|---|---|---|---|---|---|---|---|"]
    for t in doc["tests"]:
        mean = t.get("mean_of_cluster_means", t.get("difference"))
        cl = t.get("clusters", f"{t.get('a', {}).get('clusters')} vs {t.get('b', {}).get('clusters')}")
        L.append(f"| {t['id']} | {t['test'][3:]} | {cl} | {mean} | {t.get('t')} | {t.get('p')} | {t.get('p_holm')} | {'yes' if t['reject'] else 'no'} |")
    L += ["", "## BUY candidates as trades", "",
          f"- {tb.get('signals')} signals, {tb.get('triggered')} triggered, {tb.get('with_result')} with a result; outcomes {tb.get('outcomes')}",
          f"- mean {tb.get('mean_net_r')} R net (95% interval {tb.get('ci95_mean_net_r')}), median {tb.get('median_net_r')}, win share {tb.get('win_share')}, "
          f"target 1 before the stop {tb.get('target1_before_stop_share')}",
          f"- at double costs {tb.get('mean_net_r_double_costs')} R; mean cost {tb.get('mean_cost_r')} R; planned reward-to-risk {tb.get('mean_planned_reward_risk')}",
          f"- worst sequential drawdown {tb.get('max_drawdown_r_sequential')} R, worst month {tb.get('worst_month_r')} R; mean adverse excursion "
          f"{tb.get('mean_adverse_excursion_r')} R ({tb.get('share_adverse_beyond_1r')} beyond 1 R)",
          f"- false breakouts (stopped within 3 sessions): {tb.get('false_breakouts')}",
          f"- design 2016-2020: {doc['buy']['design_2016_2020'].get('mean_net_r')} R on {doc['buy']['design_2016_2020'].get('with_result')} trades; "
          f"out of sample {SPLIT[:4]}-2026: {doc['buy'][f'out_of_sample_{SPLIT[:4]}_2026'].get('mean_net_r')} R on "
          f"{doc['buy'][f'out_of_sample_{SPLIT[:4]}_2026'].get('with_result')}", "",
          "## Holding periods (close to close after the signal)", "", "| sessions | BUY mean | BUY minus universe | BUY minus SPY | SELL minus universe | universe | SPY |",
          "|---|---|---|---|---|---|---|"]
    for h in ("5", "20", "60"):
        b, s_ = doc["buy"]["forward"].get(h, {}), doc["sell_hypothetical_holdings"]["forward"].get(h, {})
        L.append(f"| {h} | {b.get('mean_return')} | {b.get('mean_excess_vs_universe')} | {b.get('mean_excess_vs_spy')} | {s_.get('mean_excess_vs_universe')} | "
                 f"{doc['benchmarks']['universe_mean_forward_return'].get(h)} | {doc['benchmarks']['spy_mean_forward_return'].get(h)} |")
    ta = doc["timeframe_agreement"]
    L += ["", "## Does the weekly chart add anything? (daily-only candidates split by the weekly trend)", "",
          f"- weekly bullish: {ta['weekly_bullish']['trades'].get('with_result')} trades, mean {ta['weekly_bullish']['trades'].get('mean_net_r')} R, "
          f"20-session excess {ta['weekly_bullish']['forward'].get('20', {}).get('mean_excess_vs_universe')}",
          f"- weekly not bullish: {ta['weekly_not_bullish']['trades'].get('with_result')} trades, mean {ta['weekly_not_bullish']['trades'].get('mean_net_r')} R, "
          f"20-session excess {ta['weekly_not_bullish']['forward'].get('20', {}).get('mean_excess_vs_universe')}", "",
          "## Stability (descriptive, tests nothing)", "", "### By year", ""]
    cols = [("signals", "signals"), ("trades", "trades"), ("mean net R", "mean_net_r"), ("20-session excess", "mean_excess_20_vs_universe")]
    L += _tbl(doc["by_year"], cols) + ["", "### By market trend (SPY vs its 200-day average)", ""] + _tbl(doc["by_market_trend"], cols)
    L += ["", "### By volatility (method R1)", ""] + _tbl(doc["by_volatility"], cols) + ["", "### By trigger", ""] + _tbl(doc["buy"]["by_trigger"], cols)
    L += ["", "### By sector", ""] + _tbl(doc["by_sector"], cols)
    L += ["", "## Caveats", ""] + [f"- {c}" for c in doc["caveats"]]
    L += ["", "## Related", "", "- [[Trend-aligned chart buy signals did not beat the average stock]]", "- [[00 - Technical Analysis Command Center]]", "- [[00 - Trading Opportunity Agent]]", "- [[02 - Risk Limits]]", ""]
    return "\n".join(L)


def main(a):
    """python -m bot.technical history: the protocol first (if not yet recorded), then the replay on verified data."""
    from datetime import date
    from ..opportunity import universe as UV
    L = M.log(False)
    prot = L.get(PROTOCOL_ID)
    if prot is None:
        rec, _ = register(L)
        print(f"protocol {PROTOCOL_ID} recorded at {rec['recorded_at']} (before any replay)", flush=True)
    else:
        print(f"protocol {PROTOCOL_ID} already recorded at {prot['recorded_at']}", flush=True)
    if a.register_only:
        return 0
    from .__main__ import _provider
    uni = UV.resolve(a.universe)
    members = {m["symbol"]: {"sector": m.get("sector"), "date_added": m.get("date_added")} for m in uni["members"]}
    prov = _provider()
    syms = sorted(set(members) | {"SPY"})
    daily = prov.daily_bars(syms, "2015-01-01", datetime.now(timezone.utc))
    spy = daily.get("SPY") or []
    if len(spy) < 500:
        print("SPY history unavailable: nothing replayed"); return 3
    print(f"replaying {len(daily)} symbols, {date.today()}", flush=True)
    rows = replay({k: v for k, v in daily.items() if k in members}, members, spy, log=lambda m: print(m, flush=True))
    doc = summarize(rows, {"universe": a.universe, "symbols_with_bars": len([k for k in daily if k in members]), "provider": prov.name})
    doc = write(doc)
    L.append("history_result", f"TA-HISTORY-RESULT-{doc['generated'][:10]}", {k: doc[k] for k in ("headline", "counts", "tests", "supported",
             "weekly_condition_earns_its_place", "sell_rule_informative")}, "bot/technical history", ref=PROTOCOL_ID)
    print(doc["headline"])
    print(json.dumps({"buy": doc["buy"]["trades"], "tests": doc["tests"]}, indent=1)[:6000])
    return 0
