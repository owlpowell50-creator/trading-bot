"""crossmarket.py - the pre-registered cross-market tests (Phase 4). Each relationship is TESTED, not assumed: an OLS
slope of the target on the driver with a moving-block bootstrap interval, the same slope in each regime (2016-2021 vs
2022-2026; CPI inflation above vs at or below 3%), rolling 36-month slopes to see when the sign changes, and a Holm
adjustment across every (test, target, lag) pair. A surviving result is an OBSERVED ASSOCIATION, never a cause."""
from __future__ import annotations

import math
import random

from tools.fb70 import protocol as PR

MIN_N = {"monthly": 60, "auction days": 40, "annual": 8}   # TreasuryDirect returns at most 250 auctions per type


def ols(x: list, y: list) -> tuple:
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    syy = sum((b - my) ** 2 for b in y)
    if sxx == 0:
        return None, None
    return sxy / sxx, (sxy / math.sqrt(sxx * syy) if syy > 0 else 0.0)


def bootstrap(x: list, y: list, block: int, reps: int, seed: int) -> list:
    n = len(x)
    rnd = random.Random(seed)
    out = []
    nb = math.ceil(n / block)
    for _ in range(reps):
        ix = []
        for _b in range(nb):
            s = rnd.randrange(0, n - block + 1)
            ix.extend(range(s, s + block))
        ix = ix[:n]
        b, _ = ols([x[i] for i in ix], [y[i] for i in ix])
        if b is not None:
            out.append(b)
    return sorted(out)


def _ci(bs: list, level: float) -> tuple:
    lo = bs[int((1 - level) / 2 * len(bs))]
    hi = bs[min(len(bs) - 1, int((1 + level) / 2 * len(bs)))]
    return lo, hi


def _p(bs: list) -> float:
    neg = sum(1 for b in bs if b <= 0) / len(bs)
    return min(1.0, 2 * min(neg, 1 - neg + sum(1 for b in bs if b == 0) / len(bs)))


def pairs(driver: dict, target: dict, lag: int, keys_next: dict = None) -> list:
    """[(key, x, y)]: driver at key, target at the key `lag` steps later (keys sorted)."""
    ks = sorted(target)
    pos = {k: i for i, k in enumerate(ks)}
    out = []
    for k in sorted(driver):
        if k not in pos:
            continue
        i = pos[k] + lag
        if i < len(ks):
            out.append((k, driver[k], target[ks[i]]))
    return out


def fit(rows: list, freq: str, seed: int) -> dict:
    n = len(rows)
    if n < MIN_N.get(freq, 60):
        return {"n": n, "insufficient": True}
    x, y = [r[1] for r in rows], [r[2] for r in rows]
    b, rho = ols(x, y)
    if b is None:
        return {"n": n, "insufficient": True}
    B = PR.BOOTSTRAP
    block = 2 if freq == "annual" else B["block"]
    bs = bootstrap(x, y, block, B["reps"], seed)
    lo, hi = _ci(bs, B["ci"])
    sd = (sum((a - sum(x) / n) ** 2 for a in x) / (n - 1)) ** 0.5
    return {"n": n, "slope": b, "corr": rho, "ci": (lo, hi), "p": _p(bs), "per_sd": b * sd, "from": rows[0][0], "to": rows[-1][0]}


def classify(full: dict, regimes: dict, expected: int) -> str:
    if full.get("insufficient"):
        return "INSUFFICIENT DATA"
    lo, hi = full["ci"]
    if lo <= 0 <= hi:
        return "NOT DETECTED"
    sign = 1 if full["slope"] > 0 else -1
    if sign != expected:
        return "OBSERVED ASSOCIATION, OPPOSITE TO EXPECTED"
    for split in regimes.values():
        for part in split.values():
            if part.get("insufficient"):
                continue
            if (1 if part["slope"] > 0 else -1) != sign:
                return "OBSERVED ASSOCIATION, REGIME-DEPENDENT"
            plo, phi = part["ci"]
            if plo <= 0 <= phi:
                return "OBSERVED ASSOCIATION, REGIME-DEPENDENT"
    return "OBSERVED ASSOCIATION, STABLE"


def rolling(rows: list, window: int) -> dict:
    if len(rows) < window + 12:
        return {"windows": 0}
    slopes = []
    for i in range(window, len(rows) + 1):
        b, _ = ols([r[1] for r in rows[i - window:i]], [r[2] for r in rows[i - window:i]])
        slopes.append((rows[i - 1][0], b))
    signs = [1 if b > 0 else -1 for _, b in slopes if b is not None]
    changes = sum(1 for a, b in zip(signs, signs[1:]) if a != b)
    flips = [slopes[i + 1][0] for i in range(len(signs) - 1) if signs[i] != signs[i + 1]]
    return {"windows": len(slopes), "sign_changes": changes, "share_positive": round(sum(1 for s in signs if s > 0) / len(signs), 3),
            "first_flips": flips[:6], "min": round(min(b for _, b in slopes), 6), "max": round(max(b for _, b in slopes), 6)}


def inflation_high(cpi: dict, key: str):
    """Was CPI inflation above 3% as known at `key` (month or date): the CPI of two months before vs 12 months earlier."""
    m = key[:7]
    y, mo = int(m[:4]), int(m[5:])

    def back(k):
        yy, mm = y, mo - k
        while mm <= 0:
            yy, mm = yy - 1, mm + 12
        return f"{yy:04d}-{mm:02d}"
    a, b = cpi.get(back(2)), cpi.get(back(14))
    return None if a is None or b is None else (a / b - 1) > 0.03


def run_one(tid: str, target: str, lag: int, driver: dict, tgt: dict, cpi: dict, source: str, seed: int) -> dict:
    T = PR.TESTS[tid]
    freq = T.get("frequency", "monthly")
    expected = (T.get("expected_by_target") or {}).get(target, T["expected"])
    rows = pairs(driver, tgt, lag)
    full = fit(rows, freq, seed)
    cut = PR.REGIMES["period"][2]
    regimes = {}
    if freq != "annual":
        regimes["period"] = {PR.REGIMES["period"][0]: fit([r for r in rows if r[0][:7] < cut], freq, seed + 1),
                             PR.REGIMES["period"][1]: fit([r for r in rows if r[0][:7] >= cut], freq, seed + 2)}
        hi = [r for r in rows if inflation_high(cpi, r[0]) is True]
        lo = [r for r in rows if inflation_high(cpi, r[0]) is False]
        regimes["inflation"] = {"CPI > 3%": fit(hi, freq, seed + 3), "CPI <= 3%": fit(lo, freq, seed + 4)}
    out = {"test": tid, "question": T["question"], "target": target, "lag": lag, "expected_sign": expected,
           "frequency": freq, "n": full.get("n"), "source": source, "through": rows[-1][0] if rows else None}
    if not full.get("insufficient"):
        out.update({"slope": round(full["slope"], 6), "corr": round(full["corr"], 3), "ci": [round(full["ci"][0], 6), round(full["ci"][1], 6)],
                    "p": round(full["p"], 4), "effect_per_sd_of_driver": round(full["per_sd"], 5), "from": full["from"]})
    out["regimes"] = {k: {kk: ({"n": vv["n"], "insufficient": True} if vv.get("insufficient") else
                               {"n": vv["n"], "slope": round(vv["slope"], 6), "ci": [round(vv["ci"][0], 6), round(vv["ci"][1], 6)]})
                          for kk, vv in v.items()} for k, v in regimes.items()}
    out["rolling_36"] = rolling(rows, PR.ROLLING_MONTHS) if freq == "monthly" else {"windows": 0}
    out["class_before_holm"] = classify(full, regimes, expected)
    return out


def holm(rows: list) -> list:
    ps = sorted((r["p"], i) for i, r in enumerate(rows) if r.get("p") is not None)
    m = len(ps)
    adj, run = {}, 0.0
    for k, (p, i) in enumerate(ps):
        run = max(run, min(1.0, (m - k) * p))
        adj[i] = run
    for i, r in enumerate(rows):
        r["p_holm"] = round(adj[i], 4) if i in adj else None
        c = r["class_before_holm"]
        if c.startswith("OBSERVED") and (r["p_holm"] is None or r["p_holm"] > 1 - PR.BOOTSTRAP["ci"]):
            r["class"] = "NOT DETECTED"
            r["note"] = f"{c} before the adjustment; does not survive Holm across {m} tests"
        else:
            r["class"] = c
    return rows


def run_all(series: dict, targets: dict, extra_drivers: dict = None) -> dict:
    """series: FRED {id: {month: value}}; targets: {name: {key: return}}; extra_drivers: {id: {key: value}} (auction
    surprises, annual capex growth) with their own targets inside `targets`."""
    drivers = {}
    for tid, T in PR.TESTS.items():
        sid, how = T["driver"]
        s = (extra_drivers or {}).get(sid) if sid not in series else series.get(sid)
        if not s:
            drivers[tid] = {}
            continue
        ks = sorted(s)
        if how == "diff_bp":
            drivers[tid] = {ks[i]: (s[ks[i]] - s[ks[i - 1]]) * 100 for i in range(1, len(ks))}
        elif how == "pct":
            drivers[tid] = {ks[i]: s[ks[i]] / s[ks[i - 1]] - 1 for i in range(1, len(ks)) if s[ks[i - 1]]}
        else:
            drivers[tid] = dict(s)
    rows = []
    cpi = series.get("CPIAUCSL") or {}
    seed = PR.BOOTSTRAP["seed"]
    for tid, T in PR.TESTS.items():
        for tg in T["targets"]:
            for lag in T["lags"]:
                d, t = drivers.get(tid) or {}, targets.get(f"{tid}:{tg}") or targets.get(tg) or {}
                src = f"driver {T['driver'][0]} ({'FRED' if T['driver'][0] in PR.FRED else 'derived'}); target {tg}"
                if not d or not t:
                    rows.append({"test": tid, "question": T["question"], "target": tg, "lag": lag, "class_before_holm": "INSUFFICIENT DATA",
                                 "n": 0, "source": src, "why": "driver or target series not available"})
                    continue
                seed += 11
                rows.append(run_one(tid, tg, lag, d, t, cpi, src, seed))
    holm(rows)
    by = {}
    for r in rows:
        by.setdefault(r["test"], []).append(r)
    return {"rows": rows, "by_test": by, "classes": {c: sum(1 for r in rows if r["class"] == c) for c in PR.TEST_CLASSES},
            "tests": len(rows)}
