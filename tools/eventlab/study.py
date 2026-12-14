"""Event studies: abnormal returns (AR) and cumulative abnormal returns (CAR) around events, against a market model,
with significance tests. Research only; standard library only. The interface the index-rebalancing and merger-arbitrage
research codes against (agreed 14 Dec 2026; keep it stable):

    from tools.eventlab import study
    res = study.run(events, prices, market="SPY", estimation=(-250, -11), window=(-10, 10),
                    cars=[(-1, 1), (0, 5)], model="market", min_estimation=120)

events  list of {"id", "symbol", "date": "YYYY-MM-DD", "timing": "bmo" | "amc" | "during" | None, "group": optional}.
        Day 0 is the first trading day on or after `date`; "amc" (after the close) on a trading day moves day 0 to the
        next trading day, because nobody could trade on the news at that day's close.
prices  {symbol: {date: adjusted close}}; must hold the market symbol. The trading calendar is the market's dates.
model   "market": AR = r - (alpha + beta x r_market), alpha and beta by OLS on the estimation window
        "mean":   AR = r - the estimation window's mean return
        "raw":    AR = r - r_market (market-adjusted)
The estimation window must end before the event window starts (ValueError otherwise), so no return from the event
window ever enters the model; tests/test_eventlab.py changes later prices and checks earlier ARs do not move.

res["events"]    one row per kept event: id, symbol, group, date, day0, alpha, beta, sigma, n_est, ar {k: AR}, car {"a,b": CAR}
res["excluded"]  [{id, reason}]: no prices, day 0 outside the data, too few estimation days, missing event-window prices
res["aar"], res["caar"]  {k: mean AR}, {k: cumulative mean AR from the window start}
res["tests"]["a,b"]  n, mean_car, median_car, t_cs / p_cs (cross-sectional t), patell_z / p_patell (Patell 1976,
        standardised with the forecast-error correction), bmp_t / p_bmp (Boehmer, Musumeci and Poulsen 1991:
        robust to event-induced variance), corrado_z / p_corrado (Corrado 1989 rank test, multi-day form of Cowan
        1992), sign_z / p_sign (Cowan 1992 generalised sign test), pos_share, and, when events share dates,
        kp_t / p_kp (Kolari and Pynnonen 2010: BMP adjusted for the cross-correlation of clustered events)
res["clusters"]  how many events share a day 0 (clustering makes the plain tests too confident; read p_kp then)
res["contaminated"]  events with another event of the same symbol inside their estimation window
All p values are two-sided.

study.by_group(res) -> {group: the same aggregate keys}; study.events_csv(path) -> events; study.write(res, path).
"""
from __future__ import annotations

import csv
import json
import math
from bisect import bisect_left
from pathlib import Path
from statistics import median
from typing import Dict, Iterable, List, Optional, Tuple

MODELS = ("market", "mean", "raw")


# --- distributions (two-sided p values) ---------------------------------------------------------------------------

def p_normal(z: Optional[float]) -> Optional[float]:
    if z is None or z != z:
        return None
    return math.erfc(abs(z) / math.sqrt(2))


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (Numerical Recipes, 3rd ed., 6.4)."""
    fpmin, eps = 1e-300, 3e-15
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > fpmin else fpmin)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > fpmin else fpmin)
        c = 1 + aa / c
        c = c if abs(c) > fpmin else fpmin
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > fpmin else fpmin)
        c = 1 + aa / c
        c = c if abs(c) > fpmin else fpmin
        de = d * c
        h *= de
        if abs(de - 1) < eps:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1 - math.exp(lbt) * _betacf(b, a, 1 - x) / b


def p_t(t: Optional[float], df: float) -> Optional[float]:
    if t is None or t != t or df <= 0:
        return None
    return betainc(df / 2, 0.5, df / (df + t * t))


# --- small helpers ----------------------------------------------------------------------------------------------------

def _mean(x: List[float]) -> Optional[float]:
    return sum(x) / len(x) if x else None


def _sd(x: List[float]) -> Optional[float]:
    if len(x) < 2:
        return None
    m = sum(x) / len(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def _ranks(vals: List[float]) -> List[float]:
    """Ranks 1..n with ties averaged."""
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    r = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def key(w: Tuple[int, int]) -> str:
    return f"{w[0]},{w[1]}"


# --- the study ----------------------------------------------------------------------------------------------------

def _returns(series: Dict[str, float], cal: List[str]) -> List[Optional[float]]:
    out = [None]
    for a, b in zip(cal, cal[1:]):
        pa, pb = series.get(a), series.get(b)
        out.append(pb / pa - 1 if pa and pb else None)
    return out


def _day0(cal: List[str], date: str, timing: Optional[str]) -> Optional[int]:
    i = bisect_left(cal, date)
    if i >= len(cal):
        return None
    if timing == "amc" and cal[i] == date:
        i += 1
    return i if i < len(cal) else None


def run(events: Iterable[dict], prices: Dict[str, Dict[str, float]], market: str = "SPY",
        estimation: Tuple[int, int] = (-250, -11), window: Tuple[int, int] = (-10, 10),
        cars: Iterable[Tuple[int, int]] = ((-1, 1), (0, 5)), model: str = "market", min_estimation: int = 120) -> dict:
    events = list(events)
    cars = [tuple(c) for c in cars]
    if model not in MODELS:
        raise ValueError(f"model must be one of {MODELS}")
    e1, e2 = estimation
    w1, w2 = window
    if not (e1 < e2 < w1 <= w2):
        raise ValueError(f"the estimation window {estimation} must end before the event window {window} starts")
    for c in cars:
        if not (w1 <= c[0] <= c[1] <= w2):
            raise ValueError(f"CAR window {c} must lie inside the event window {window}")
    if market not in prices:
        raise ValueError(f"prices must include the market symbol {market}")
    cal = sorted(prices[market])
    rm = _returns(prices[market], cal)
    rcache: Dict[str, List[Optional[float]]] = {}
    kept, excluded = [], []
    by_sym: Dict[str, List[int]] = {}
    seen = set()
    for ev in events:
        for f in ("id", "symbol", "date"):
            if not ev.get(f):
                raise ValueError(f"event {ev} has no {f}")
        if ev["id"] in seen:
            raise ValueError(f"duplicate event id {ev['id']}")
        seen.add(ev["id"])
        if ev.get("timing") not in (None, "", "bmo", "amc", "during"):
            raise ValueError(f"event {ev['id']}: timing must be bmo, amc, during or empty")
        s = ev["symbol"]
        if s not in prices:
            excluded.append({"id": ev["id"], "reason": f"no prices for {s}"})
            continue
        if s not in rcache:
            rcache[s] = _returns(prices[s], cal)
        r = rcache[s]
        d0 = _day0(cal, ev["date"], ev.get("timing") or None)
        if d0 is None or d0 + w2 >= len(cal) or d0 + e1 < 1:
            excluded.append({"id": ev["id"], "reason": "the event window or estimation window falls outside the data"})
            continue
        est = [(r[d0 + k], rm[d0 + k]) for k in range(e1, e2 + 1) if r[d0 + k] is not None and rm[d0 + k] is not None]
        n = len(est)
        if n < max(min_estimation, 10):
            excluded.append({"id": ev["id"], "reason": f"{n} estimation days, fewer than {min_estimation}"})
            continue
        ys, xs = [a for a, _ in est], [b for _, b in est]
        mx = sum(xs) / n
        sxx = sum((x - mx) ** 2 for x in xs)
        if model == "market":
            my = sum(ys) / n
            if sxx <= 0:
                excluded.append({"id": ev["id"], "reason": "market returns constant in the estimation window"})
                continue
            beta = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
            alpha = my - beta * mx
            dof = n - 2
        elif model == "mean":
            alpha, beta, dof = sum(ys) / n, 0.0, n - 1
        else:
            alpha, beta, dof = 0.0, 1.0, n - 1
        resid = [y - alpha - beta * x for x, y in zip(xs, ys)]
        sigma = math.sqrt(sum(e * e for e in resid) / dof) if dof > 0 else 0.0
        if sigma <= 0:
            excluded.append({"id": ev["id"], "reason": "zero residual variance in the estimation window"})
            continue
        ar, sar = {}, {}
        for k in range(w1, w2 + 1):
            ri, mi = r[d0 + k], rm[d0 + k]
            if ri is None or mi is None:
                ar[k] = sar[k] = None
                continue
            a = ri - alpha - beta * mi
            if model == "market":
                c = 1 + 1 / n + (mi - mx) ** 2 / sxx
            elif model == "mean":
                c = 1 + 1 / n
            else:
                c = 1.0
            ar[k], sar[k] = a, a / (sigma * math.sqrt(c))
        car = {}
        for c in cars:
            vals = [ar[k] for k in range(c[0], c[1] + 1)]
            car[key(c)] = None if any(v is None for v in vals) else sum(vals)
        if all(v is None for v in car.values()):
            excluded.append({"id": ev["id"], "reason": "prices missing inside every CAR window"})
            continue
        # rank-test inputs: the estimation residuals and the event-window ARs, ranked together
        comb = [(k, y - alpha - beta * x) for k in range(e1, e2 + 1)
                for y, x in [(r[d0 + k], rm[d0 + k])] if y is not None and x is not None]
        comb += [(k, ar[k]) for k in range(w1, w2 + 1) if ar[k] is not None]
        rk = _ranks([v for _, v in comb])
        m = len(comb)
        u = {k: rr / (m + 1) - 0.5 for (k, _), rr in zip(comb, rk)}
        rec = {"id": ev["id"], "symbol": s, "group": ev.get("group"), "date": ev["date"], "timing": ev.get("timing"),
               "day0": cal[d0], "alpha": alpha, "beta": beta, "sigma": sigma, "n_est": n, "ar": ar, "car": car,
               "_sar": sar, "_u": u, "_pos": sum(1 for e in resid if e > 0) / n, "_dof": dof,
               "_resid": {cal[d0 + k]: y - alpha - beta * x for k in range(e1, e2 + 1)
                          for y, x in [(r[d0 + k], rm[d0 + k])] if y is not None and x is not None},
               "_d0i": d0}
        kept.append(rec)
        by_sym.setdefault(s, []).append(d0)
    contaminated = []
    for rec in kept:
        others = [i for i in by_sym[rec["symbol"]] if i != rec["_d0i"]]
        if any(rec["_d0i"] + e1 <= i <= rec["_d0i"] + e2 for i in others):
            contaminated.append(rec["id"])
    params = {"market": market, "estimation": list(estimation), "window": list(window), "cars": [list(c) for c in cars],
              "model": model, "min_estimation": min_estimation, "calendar": [cal[0], cal[-1]] if cal else None}
    res = {"params": params, "excluded": excluded, "contaminated": contaminated, "_detail": kept}
    res.update(_aggregate(kept, params))
    res["events"] = [{k: v for k, v in rec.items() if not k.startswith("_")} for rec in kept]
    return res


def _aggregate(kept: List[dict], params: dict) -> dict:
    w1, w2 = params["window"]
    e1, e2 = params["estimation"]
    aar, caar, run_c = {}, {}, 0.0
    for k in range(w1, w2 + 1):
        vals = [rec["ar"][k] for rec in kept if rec["ar"][k] is not None]
        aar[k] = _mean(vals)
        run_c += aar[k] or 0.0
        caar[k] = run_c if vals else None
    days0: Dict[str, int] = {}
    for rec in kept:
        days0[rec["day0"]] = days0.get(rec["day0"], 0) + 1
    clusters = {"events": len(kept), "distinct_day0": len(days0),
                "events_sharing_a_day0": sum(v for v in days0.values() if v > 1), "largest_cluster": max(days0.values(), default=0)}
    rbar = _avg_cross_corr(kept) if clusters["events_sharing_a_day0"] else None
    tests = {}
    for c in params["cars"]:
        kk = key(c)
        L = c[1] - c[0] + 1
        rows = [rec for rec in kept if rec["car"].get(kk) is not None]
        n = len(rows)
        cars = [rec["car"][kk] for rec in rows]
        t = {"n": n, "mean_car": _mean(cars), "median_car": median(cars) if cars else None,
             "pos_share": (sum(1 for x in cars if x > 0) / n) if n else None}
        sd = _sd(cars)
        t["t_cs"] = (t["mean_car"] / (sd / math.sqrt(n))) if sd else None
        t["p_cs"] = p_t(t["t_cs"], n - 1)
        scar = [sum(rec["_sar"][k] for k in range(c[0], c[1] + 1)) / math.sqrt(L) for rec in rows]
        var = sum(rec["_dof"] / (rec["_dof"] - 2) for rec in rows if rec["_dof"] > 2)
        t["patell_z"] = (sum(scar) / math.sqrt(var)) if var > 0 else None
        t["p_patell"] = p_normal(t["patell_z"])
        sds = _sd(scar)
        t["bmp_t"] = (_mean(scar) / (sds / math.sqrt(n))) if sds else None
        t["p_bmp"] = p_t(t["bmp_t"], n - 1)
        if rbar is not None and t["bmp_t"] is not None and n > 1:
            adj = (1 - rbar) / (1 + (n - 1) * rbar)
            t["kp_t"] = t["bmp_t"] * math.sqrt(adj) if adj > 0 else None
            t["p_kp"] = p_t(t["kp_t"], n - 1)
            t["avg_cross_corr"] = rbar
        # Corrado / Cowan rank test over the relative days of estimation + event window
        days = list(range(e1, e2 + 1)) + list(range(w1, w2 + 1))
        ubar = {}
        for k in days:
            vals = [rec["_u"][k] for rec in rows if k in rec["_u"]]
            if vals:
                ubar[k] = sum(vals) / len(vals)
        su = math.sqrt(sum(v * v for v in ubar.values()) / len(ubar)) if ubar else 0.0
        inwin = [ubar[k] for k in range(c[0], c[1] + 1) if k in ubar]
        t["corrado_z"] = (sum(inwin) / (math.sqrt(len(inwin)) * su)) if su > 0 and inwin else None
        t["p_corrado"] = p_normal(t["corrado_z"])
        # generalised sign test
        if n:
            p_hat = sum(rec["_pos"] for rec in rows) / n
            w = sum(1 for x in cars if x > 0)
            den = math.sqrt(n * p_hat * (1 - p_hat))
            t["sign_z"] = (w - n * p_hat) / den if den > 0 else None
        else:
            t["sign_z"] = None
        t["p_sign"] = p_normal(t["sign_z"])
        tests[kk] = t
    return {"aar": aar, "caar": caar, "tests": tests, "clusters": clusters}


def _avg_cross_corr(kept: List[dict], max_pairs: int = 20000) -> Optional[float]:
    """Average correlation of the estimation-window residuals between pairs of events, on their common dates
    (Kolari and Pynnonen 2010). Up to max_pairs pairs, taken in a fixed order (deterministic)."""
    import itertools
    vals = []
    for a, b in itertools.islice(itertools.combinations(kept, 2), max_pairs):
        common = sorted(set(a["_resid"]) & set(b["_resid"]))
        if len(common) < 30:
            continue
        x = [a["_resid"][d] for d in common]
        y = [b["_resid"][d] for d in common]
        mx, my = sum(x) / len(x), sum(y) / len(y)
        sx = math.sqrt(sum((v - mx) ** 2 for v in x))
        sy = math.sqrt(sum((v - my) ** 2 for v in y))
        if sx > 0 and sy > 0:
            vals.append(sum((p - mx) * (q - my) for p, q in zip(x, y)) / (sx * sy))
    return sum(vals) / len(vals) if vals else None


def by_group(res: dict) -> Dict[str, dict]:
    groups: Dict[str, List[dict]] = {}
    for rec in res["_detail"]:
        groups.setdefault(rec.get("group") or "", []).append(rec)
    return {g: _aggregate(rows, res["params"]) for g, rows in sorted(groups.items())}


def events_csv(path) -> List[dict]:
    """Events from a CSV with columns id, symbol, date, and optionally timing and group."""
    out = []
    with open(path) as f:
        for r in csv.DictReader(f):
            out.append({"id": r["id"], "symbol": r["symbol"], "date": r["date"], "timing": (r.get("timing") or None),
                        "group": (r.get("group") or None)})
    return out


def public(res: dict) -> dict:
    return {k: v for k, v in res.items() if not k.startswith("_")}


def write(res: dict, path) -> None:
    """path.json (everything public) and path.csv (one row per event: CARs and the model)."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.with_suffix(".json").write_text(json.dumps(public(res), indent=1, sort_keys=True, default=str) + "\n")
    ks = [key(tuple(c)) for c in res["params"]["cars"]]
    with p.with_suffix(".csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "symbol", "group", "date", "day0", "alpha", "beta", "sigma", "n_est"] + [f"car_{k}" for k in ks])
        for e in res["events"]:
            w.writerow([e["id"], e["symbol"], e.get("group") or "", e["date"], e["day0"], f"{e['alpha']:.6g}",
                        f"{e['beta']:.6g}", f"{e['sigma']:.6g}", e["n_est"]] +
                       ["" if e["car"].get(k) is None else f"{e['car'][k]:.6g}" for k in ks])
