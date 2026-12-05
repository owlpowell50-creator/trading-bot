"""
factors_recompute.py - claude-2's independent re-scoring of the stock-factor verdict (H-040, H-041, H-042; finding F-008),
T-005 part 2 and handoff I-003.

Written from the protocol text (challengers log FB40-PROTOCOL-A1, factor_investing) and the claims in
state/fb40_factors_eval.json, WITHOUT importing the code under review (tools/fb40_factors.py, tools/fb40_longterm.py,
evolution/*). Input: the published monthly returns, state/fb40_factors.json (derived numbers only).

T-bills are rebuilt here from the repo's daily history (data/history.csv): the 13-week T-bill yield (^IRX) at the previous
month end / 12, with the T-bill fund BIL's total return as a cross-check. Statistics: Sharpe of monthly returns above
T-bills (sample sd, x sqrt 12), compound annual growth, worst fall, calendar years; plus tests the original did not
report: the Sharpe difference against SPY (Jobson-Korkie with Memmel's correction, and a 12-month block bootstrap), and
a deflated Sharpe computed from scratch.

    python review/factors_recompute.py state/fb40_factors.json data/history.csv [out.json]
"""
from __future__ import annotations

import csv
import json
import math
import random
import sys
from statistics import NormalDist

N_TRIALS = 40           # the long-term tracks compared so far (37 on 4 Dec) + these 3, as the protocol counts them
ND = NormalDist()


def month_ends(path, symbol, col):
    """{YYYY-MM: last value of the month} for one symbol of data/history.csv."""
    out = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            if r["symbol"] == symbol and r[col] not in ("", None):
                out[r["date"][:7]] = float(r[col])
    return out


def tbills(path, months):
    irx = month_ends(path, "^IRX", "close")
    bil = month_ends(path, "BIL", "adjclose")
    keys = sorted(irx)
    rf, rf_bil = [], []
    for m in months:
        prev = [k for k in keys if k < m]
        rf.append(irx[prev[-1]] / 100 / 12 if prev else None)
        pk = sorted(k for k in bil if k < m)
        rf_bil.append(bil[m] / bil[pk[-1]] - 1 if pk and m in bil else None)
    return rf, rf_bil


def stats(r, rf, months):
    pts = [(x, f, m) for x, f, m in zip(r, rf, months) if x is not None and f is not None]
    x = [p[0] for p in pts]
    ex = [p[0] - p[1] for p in pts]
    n = len(x)
    me = sum(ex) / n
    sd = math.sqrt(sum((v - me) ** 2 for v in ex) / (n - 1))
    eq, peak, dd = 1.0, 1.0, 0.0
    for v in x:
        eq *= 1 + v
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
    yrs = {}
    for v, _, m in pts:
        yrs[m[:4]] = yrs.get(m[:4], 1.0) * (1 + v)
    yr = {k: v - 1 for k, v in yrs.items()}
    skew = sum((v - me) ** 3 for v in ex) / n / sd ** 3
    kurt = sum((v - me) ** 4 for v in ex) / n / sd ** 4
    return {"months": n, "sharpe": me / sd * math.sqrt(12), "sr_monthly": me / sd, "cagr": eq ** (12 / n) - 1, "maxdd": dd,
            "worst_year": min(yr.values()), "positive_years": sum(v > 0 for v in yr.values()), "years": len(yr),
            "yearly": {k: round(v, 4) for k, v in sorted(yr.items())}, "skew": skew, "kurtosis": kurt, "excess": ex}


def jk_memmel(a, b):
    """Test H0: Sharpe(a) = Sharpe(b) for paired excess returns (Jobson-Korkie 1981, Memmel 2003). One-sided p for a > b."""
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a) / (n - 1))
    sb = math.sqrt(sum((x - mb) ** 2 for x in b) / (n - 1))
    rho = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (n - 1) / (sa * sb)
    sra, srb = ma / sa, mb / sb
    var = (2 - 2 * rho + 0.5 * (sra ** 2 + srb ** 2 - 2 * sra * srb * rho ** 2)) / n
    z = (sra - srb) / math.sqrt(var)
    return {"z": z, "p_a_better": 1 - ND.cdf(z), "corr": rho}


def block_bootstrap(a, b, reps=4000, block=12, seed=7):
    """Share of 12-month block resamples in which Sharpe(a) > Sharpe(b) (paired)."""
    rng = random.Random(seed)
    n = len(a)
    wins = 0

    def sr(v):
        m = sum(v) / len(v)
        s = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
        return m / s if s else 0.0
    for _ in range(reps):
        idx = []
        while len(idx) < n:
            s = rng.randrange(n)
            idx += [(s + k) % n for k in range(block)]
        idx = idx[:n]
        if sr([a[i] for i in idx]) > sr([b[i] for i in idx]):
            wins += 1
    return wins / reps


def deflated_sharpe(st, n_trials=N_TRIALS):
    """Bailey & Lopez de Prado (2014): probability the true Sharpe exceeds the best of n_trials skill-less trials.
    SR0 from the expected maximum of n_trials standard normals scaled by the null sd of a monthly Sharpe estimate
    (1/sqrt(T)); non-normal returns enter through skew and kurtosis."""
    T, sr = st["months"], st["sr_monthly"]
    g = 0.5772156649
    emax = (1 - g) * ND.inv_cdf(1 - 1 / n_trials) + g * ND.inv_cdf(1 - 1 / (n_trials * math.e))
    sr0 = emax / math.sqrt(T)
    den = math.sqrt(max(1e-12, 1 - st["skew"] * sr + (st["kurtosis"] - 1) / 4 * sr ** 2))
    return {"sr0_annual": sr0 * math.sqrt(12), "dsr": ND.cdf((sr - sr0) * math.sqrt(T - 1) / den),
            "psr_vs_zero": ND.cdf(sr * math.sqrt(T - 1) / den)}


def main(path, hist, out=None):
    F = json.load(open(path))
    months = F["months"]
    rf, rf_bil = tbills(hist, months)
    names = list(F["tracks"])
    res = {"input": path, "window": [months[0], months[-1]], "months": len(months),
           "tbill_cagr": {"irx": (math.prod(1 + x for x in rf if x is not None) ** (12 / sum(x is not None for x in rf)) - 1),
                          "bil": (math.prod(1 + x for x in rf_bil if x is not None) ** (12 / sum(x is not None for x in rf_bil)) - 1)},
           "missing_months": {k: [m for m, v in zip(months, F["tracks"][k]) if v is None] for k in names}, "tracks": {}}
    st = {k: stats(F["tracks"][k], rf, months) for k in names}
    st_bil = {k: stats(F["tracks"][k], rf_bil, months) for k in names}
    spy = F["tracks"]["SPY"]
    for k in names:
        s = st[k]
        row = {x: (round(v, 4) if isinstance(v, float) else v) for x, v in s.items() if x != "excess"}
        row["sharpe_with_bil_cash"] = round(st_bil[k]["sharpe"], 4)
        row.update({("deflated_" + a): round(b, 4) for a, b in deflated_sharpe(s).items()})
        if k != "SPY":
            pair = [(a, b, f) for a, b, f in zip(F["tracks"][k], spy, rf) if a is not None and b is not None and f is not None]
            ea, eb = [a - f for a, b, f in pair], [b - f for a, b, f in pair]
            row["vs_spy"] = {"sharpe_diff": round(s["sharpe"] - st["SPY"]["sharpe"], 4), "cagr_diff": round(s["cagr"] - st["SPY"]["cagr"], 4),
                             **{a: round(b, 4) for a, b in jk_memmel(ea, eb).items()}, "bootstrap_share_better": round(block_bootstrap(ea, eb), 4)}
            row["vs_ew_universe_cagr_diff"] = round(s["cagr"] - st["EW universe (all 1,000)"]["cagr"], 4)
        res["tracks"][k] = row
    if out:
        json.dump(res, open(out, "w"), indent=1)
    return res


if __name__ == "__main__":
    r = main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    print(f"window {r['window']} ({r['months']} months); T-bills a year: ^IRX {r['tbill_cagr']['irx']:.4f}, BIL {r['tbill_cagr']['bil']:.4f}; missing {r['missing_months']}")
    for k, t in r["tracks"].items():
        v = t.get("vs_spy", {})
        print(f"{k[:40]:40s} SR {t['sharpe']:+.3f} (BIL cash {t['sharpe_with_bil_cash']:+.3f})  CAGR {t['cagr']:+.4f}  DD {t['maxdd']:+.4f}  "
              f"worstY {t['worst_year']:+.4f}  yrs+ {t['positive_years']}/{t['years']}  DSR {t['deflated_dsr']:.3f}"
              + (f"  vs SPY: dSR {v['sharpe_diff']:+.3f} p(better) JK {v['p_a_better']:.3f} boot {v['bootstrap_share_better']:.3f}  vs EW {t['vs_ew_universe_cagr_diff']:+.4f}" if v else ""))
