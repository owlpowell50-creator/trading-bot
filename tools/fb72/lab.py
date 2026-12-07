"""
lab.py - the FB72 historical lab. Runs in GitHub Actions (data/fb72/STAGE on claude-3/fb72) with the FB40 and FB63.1
caches; saves derived numbers and holdings lists (symbols) only, never prices.

Stages (each refuses to run out of order):
  eligibility  qualification COUNTS for every specified strategy in both windows; no return is computed
  develop      the strategies in data/fb72/selection.json (recorded in the registry) on the development window only:
               base, preregistered variants, control arms, factor proxies, placebo, a second code path, a sample of
               fills through BOT 1's order-level simulator
  evaluate     the strategies in data/fb72/eval_prereg.json (recorded in the registry), base definition only, once each

Point in time: SEC values first filed before the formation month's last day minus one; FD-691 shell exclusions; prices to
the formation close; no bar after 2024-06-28 is loaded (FB64 cohort C stays untouched).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import random
import sys
import time
from datetime import date, datetime, time as dtime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

from . import specs as SP

ROOT = Path(__file__).resolve().parents[2]
NY = ZoneInfo("America/New_York")
OUT = ROOT / "data" / "fb72"
HARD = SP.PROTOCOL["windows"]["hard_data_cutoff"]
WIN = SP.PROTOCOL["windows"]
MIN_NAMES = SP.PROTOCOL["min_names"]
COST_SIDE, COST_STRESS = 0.0010, 0.0025
FIN = (6000, 6799)
NEG8K = {"1.03", "2.04", "2.06", "3.01", "4.02"}
FLOWS = ("revenue", "net_income", "ocf", "capex", "sbc", "dividends_paid", "buybacks", "gross_profit", "diluted_shares")
INST = ("assets", "liabilities", "equity", "debt_long", "debt_current", "receivables", "inventory")
N_PLACEBO = 300
SEC_FEE = 27.80e-6        # bot/reality/execution.DEFAULT_COSTS["sec_fee_rate"] (checked in the tests)

PARAMS = {  # base parameters; VARIANTS override them (both frozen in specs.py text before any test)
    "H72-01": {"top": 0.30, "H": 3}, "H72-18": {"top": 1 / 3, "H": 3}, "H72-02": {"top": 0.10, "H": 1},
    "H72-03": {"down": 0.02, "H": 3}, "H72-04": {"pts": 0.05, "H": 3}, "H72-05": {"crash": -0.30, "H": 3},
    "H72-05-control": {"crash": -0.30, "H": 3}, "H72-06": {"bottom": 1 / 3, "H": 6}, "H72-10": {"H": 3},
    "H72-11": {"bottom": 0.10, "H": "1w"}, "H72-13": {"top": 0.10, "H": 3}, "H72-14": {"H": 3}, "H72-15": {"lo": 3, "hi": 23, "H": 1},
}
VARIANTS = {
    "H72-01": {"top20": {"top": 0.20}, "top40": {"top": 0.40}}, "H72-02": {"top20": {"top": 0.20}, "top5": {"top": 0.05}},
    "H72-03": {"down1": {"down": 0.01}, "down4": {"down": 0.04}}, "H72-04": {"pts3": {"pts": 0.03}, "pts8": {"pts": 0.08}},
    "H72-05": {"m25": {"crash": -0.25}, "m40": {"crash": -0.40}}, "H72-06": {"bottom25": {"bottom": 0.25}, "bottom50": {"bottom": 0.50}},
    "H72-10": {"h6": {"H": 6}, "h1": {"H": 1}}, "H72-11": {"q20": {"bottom": 0.20}, "q5": {"bottom": 0.05}},
    "H72-13": {"top20": {"top": 0.20}, "top5": {"top": 0.05}}, "H72-14": {},
    "H72-15": {"m4_12": {"lo": 3, "hi": 11}, "m13_24": {"lo": 12, "hi": 23}},
}
CONTROLS = {"H72-01": "H72-18", "H72-05": "H72-05-control"}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def file_hash(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def lab_hash() -> str:
    h = hashlib.sha256()
    for f in ("lab.py", "specs.py", "stats.py"):
        h.update((Path(__file__).parent / f).read_bytes())
    return h.hexdigest()


def mdiff(a: str, b: str) -> int:
    """months from b to a ('YYYY-MM')."""
    return (int(a[:4]) - int(b[:4])) * 12 + int(a[5:7]) - int(b[5:7])


def month_end(m: str) -> date:
    y, mo = int(m[:4]), int(m[5:7])
    return (date(y + (mo == 12), mo % 12 + 1, 1) - timedelta(days=1))


def months(a: str, b: str) -> list:
    out, y, m = [], int(a[:4]), int(a[5:7])
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def sector(sic) -> str:
    try:
        s = int(sic)
    except (TypeError, ValueError):
        return "OTHER"
    if 6798 <= s <= 6798:
        return "XLRE"
    if FIN[0] <= s <= FIN[1]:
        return "XLF"
    from tools.fb63.fetch import sector_etf
    e = sector_etf(s)
    return "OTHER" if e == "SPY" else e


def is_fin(sic) -> bool:
    try:
        return FIN[0] <= int(sic) <= FIN[1]
    except (TypeError, ValueError):
        return False


# ------------------------------------------------------------------------------------------------ fundamentals
class Fin:
    """One filer's first-filed annual values, quarterly net income, cover share counts and 8-K items, indexed once so
    that each formation month only filters by filing date."""

    def __init__(self, cf: dict | None, sub: dict | None, shell_cut: str | None = None):
        import bisect
        from tools.fb63 import research as R
        self._bisect = bisect
        cf = cf or {}
        f = {k: R.series(cf, k, "annual") for k in FLOWS}
        ins = {k: R.series(cf, k, "instant") for k in INST}
        q = R.series(cf, "net_income", "quarter")
        cover = R.series(cf, "shares_outstanding", "instant")
        if shell_cut:                          # FD-691: never a value for a period that ended before the closing
            for dct in list(f.values()) + list(ins.values()) + [q, cover]:
                for e in [e for e in dct if e < shell_cut]:
                    del dct[e]
        self.ends = sorted({e for k in ("revenue", "ocf", "net_income") for e in f[k]})
        self.core_filed = {e: min([f[k][e]["filed"] for k in ("revenue", "ocf", "net_income") if e in f[k]]) for e in self.ends}
        self.f = {k: {e: (r["value"], r["filed"]) for e, r in v.items()} for k, v in f.items()}
        self.i = {}                            # instant value matched to each fiscal-year end (nearest within 20 days)
        for k, v in ins.items():
            items = [(date.fromisoformat(e), r["value"], r["filed"]) for e, r in v.items()]
            m = {}
            for e in self.ends:
                e0 = date.fromisoformat(e)
                best = None
                for d1, val, fl in items:
                    dd = abs((d1 - e0).days)
                    if dd <= 20 and (best is None or (dd, fl) < best[0]):
                        best = ((dd, fl), val, fl)
                if best:
                    m[e] = (best[1], best[2])
            self.i[k] = m
        byend = {e: r for e, r in q.items()}
        ends_q = sorted(byend)
        self.qd = []                           # (end, filed, available, diff vs the same quarter a year earlier)
        for e in ends_q:
            e0 = date.fromisoformat(e)
            p = next((e2 for e2 in ends_q if 345 <= (e0 - date.fromisoformat(e2)).days <= 385), None)
            if p is not None:
                self.qd.append((e, byend[e]["filed"], max(byend[e]["filed"], byend[p]["filed"]), byend[e]["value"] - byend[p]["value"]))
        self.cover = sorted((r["filed"], r["value"]) for r in cover.values())
        self.cover_f = [x[0] for x in self.cover]
        sub = sub or {}
        self.sic = sub.get("sic")
        r = (sub.get("filings") or {}).get("recent") or {}
        k8 = sorted(((a or "")[:10], set(str(it or "").split(","))) for a, fm, it in
                    zip(r.get("acceptanceDateTime") or [], r.get("form") or [], r.get("items") or []) if fm in ("8-K", "8-K/A"))
        self.k8d = [a for a, _ in k8]
        self.k8neg = [a for a, it in k8 if it & NEG8K]

    def years(self, X: str, d: date, n: int = 3) -> list:
        """The latest n consecutive fiscal years (330-400 days apart) whose report was filed before X; the latest must
        end within 456 days of d."""
        es = [e for e in self.ends if self.core_filed[e] < X]
        if not es or (d - date.fromisoformat(es[-1])).days > 456:
            return []
        out = [es[-1]]
        for e in reversed(es[:-1]):
            gap = (date.fromisoformat(out[-1]) - date.fromisoformat(e)).days
            if 330 <= gap <= 400:
                out.append(e)
                if len(out) == n:
                    break
            elif gap > 400:
                break
        return out

    def flow(self, k, e, X):
        r = self.f[k].get(e)
        return r[0] if r and r[1] < X else None

    def inst(self, k, e, X):
        r = self.i[k].get(e)
        return r[0] if r and r[1] < X else None

    def feats(self, X: str, d: date) -> dict | None:
        E = self.years(X, d, 3)
        if not E:
            return None
        out = {"n_years": len(E), "fy": E[0]}
        for t in range(3):
            for k in FLOWS:
                out[f"{k}{t}"] = self.flow(k, E[t], X) if t < len(E) else None
            for k in INST:
                out[f"{k}{t}"] = self.inst(k, E[t], X) if t < len(E) else None
            dl, dc = out[f"debt_long{t}"], out[f"debt_current{t}"]
            out[f"debt{t}"] = None if dl is None and dc is None else (dl or 0.0) + (dc or 0.0)
        n = self._bisect.bisect_left(self.cover_f, X)
        if n:
            out["cover0"] = self.cover[n - 1][1]
            lim = (date.fromisoformat(self.cover[n - 1][0]) - timedelta(days=330)).isoformat()
            k = self._bisect.bisect_left(self.cover_f, lim)
            out["cover1"] = self.cover[k - 1][1] if k else None
        else:
            out["cover0"] = out["cover1"] = None
        return out

    def sue(self, X: str, recent_days: int = 61):
        """Seasonal-random-walk surprise of the latest 10-Q quarter, if first filed in the `recent_days` before X:
        (NI_q - NI_q-4) / standard deviation of the 8 such differences before it."""
        diffs = [x for x in self.qd if x[2] < X]
        if len(diffs) < 9:
            return None
        e, filed, _, dlast = diffs[-1]
        if filed < (date.fromisoformat(X) - timedelta(days=recent_days)).isoformat():
            return None
        past = [x[3] for x in diffs[-9:-1]]
        m = sum(past) / len(past)
        sd = math.sqrt(sum((v - m) ** 2 for v in past) / (len(past) - 1))
        return dlast / sd if sd > 0 else None

    def _between(self, arr, lo, hi) -> bool:
        i = self._bisect.bisect_right(arr, lo)
        return i < len(arr) and arr[i] <= hi

    def neg8k(self, lo: str, hi: str) -> bool:
        return self._between(self.k8neg, lo, hi)

    def any8k(self, lo: str, hi: str) -> bool:
        return self._between(self.k8d, lo, hi)


def _r(a, b):
    try:
        return a / b if a is not None and b not in (None, 0) else None
    except ZeroDivisionError:
        return None


def topq(rows, key, q, highest=True):
    vals = [(r[key], r["j"]) for r in rows if r.get(key) is not None and math.isfinite(r[key])]
    if not vals:
        return set()
    vals.sort(key=lambda x: (-x[0], x[1]) if highest else (x[0], x[1]))
    k = max(1, int(round(q * len(vals))))
    return {j for _, j in vals[:k]}


# ------------------------------------------------------------------------------------------------ signals
def derive(P: list) -> None:
    """Ratios used by the signals, in place. P: [{j, f (feats), sic, mom, ret3, ...}]."""
    for r in P:
        f = r["f"] or {}
        g = f.get
        r["cc0"], r["cc1"], r["cc2"] = _r(g("ocf0"), g("assets0")), _r(g("ocf1"), g("assets1")), _r(g("ocf2"), g("assets2"))
        r["d_cc"] = r["cc0"] - r["cc1"] if None not in (r["cc0"], r["cc1"]) else None
        a0 = _r((g("net_income0") or 0) - (g("ocf0") or 0), g("assets0")) if None not in (g("net_income0"), g("ocf0")) else None
        a1 = _r((g("net_income1") or 0) - (g("ocf1") or 0), g("assets1")) if None not in (g("net_income1"), g("ocf1")) else None
        r["d_accr"] = a0 - a1 if None not in (a0, a1) else None
        r["rev_g"] = _r(g("revenue0"), g("revenue1")) - 1 if _r(g("revenue0"), g("revenue1")) is not None and (g("revenue1") or 0) > 0 else None
        fcf0 = g("ocf0") - (g("capex0") or 0) if g("ocf0") is not None else None
        fcf1 = g("ocf1") - (g("capex1") or 0) if g("ocf1") is not None else None
        r["fcf0"] = fcf0
        r["d_fcfa"] = _r(fcf0, g("assets0")) - _r(fcf1, g("assets1")) if None not in (_r(fcf0, g("assets0")), _r(fcf1, g("assets1"))) else None
        r["sbc_rev"] = _r(g("sbc0"), g("revenue0")) if (g("sbc0") or 0) > 0 and (g("revenue0") or 0) > 0 else None


def sig_H72_01(P, p):
    el = [r for r in P if not is_fin(r["sic"]) and (r["f"] or {}).get("n_years", 0) >= 2 and ((r["f"] or {}).get("ocf0") or 0) > 0
          and r["d_cc"] is not None and r["d_accr"] is not None and r["mom"] is not None]
    if not el:
        return set()
    top = topq(el, "d_cc", p["top"])
    med = sorted(r["mom"] for r in P if r["mom"] is not None)
    med = med[len(med) // 2] if med else 0
    return {r["j"] for r in el if r["j"] in top and r["d_accr"] < 0 and r["mom"] < med}


def sig_H72_18(P, p):
    el = [r for r in P if r["rev_g"] is not None and r["d_fcfa"] is not None]
    top = topq(el, "rev_g", p["top"])
    return {r["j"] for r in el if r["j"] in top and r["d_fcfa"] < 0}


def sig_H72_14(P, p):
    out = set()
    med = sorted(r["mom"] for r in P if r["mom"] is not None)
    med = med[len(med) // 2] if med else 0
    for r in P:
        f = r["f"] or {}
        if is_fin(r["sic"]) or f.get("n_years", 0) < 3 or None in (r["cc0"], r["cc1"], r["cc2"]) or r["mom"] is None:
            continue
        if not (r["cc0"] > r["cc1"] > r["cc2"]) or (f.get("ocf0") or 0) <= 0:
            continue
        w0 = None if f.get("receivables0") is None and f.get("inventory0") is None else (f.get("receivables0") or 0) + (f.get("inventory0") or 0)
        w1 = None if f.get("receivables1") is None and f.get("inventory1") is None else (f.get("receivables1") or 0) + (f.get("inventory1") or 0)
        x0, x1 = _r(w0, f.get("revenue0")), _r(w1, f.get("revenue1"))
        if x0 is None or x1 is None or (f.get("revenue0") or 0) <= 0 or (f.get("revenue1") or 0) <= 0:
            continue
        if x0 <= x1 and r["mom"] < med:
            out.add(r["j"])
    return out


def sig_H72_02(P, p):
    el = [r for r in P if r.get("sue") is not None]
    return topq(el, "sue", p["top"])


def sig_H72_03(P, p):
    out = set()
    for r in P:
        f = r["f"] or {}
        d0, d1, c0, c1 = f.get("diluted_shares0"), f.get("diluted_shares1"), f.get("cover0"), f.get("cover1")
        if None in (d0, d1, c0, c1) or d0 <= 0 or d1 <= 0:
            continue
        if not (0.5 * d0 <= c0 <= 2 * d0) or not (0.5 * d1 <= c1 <= 2 * d1):
            continue
        bb, fcf = f.get("buybacks0"), r["fcf0"]
        la0, la1 = _r(f.get("liabilities0"), f.get("assets0")), _r(f.get("liabilities1"), f.get("assets1"))
        if bb is None or bb <= 0 or fcf is None or bb > fcf or None in (la0, la1):
            continue
        if d0 / d1 - 1 <= -p["down"] and c0 < c1 and la0 - la1 <= 0.05:
            out.add(r["j"])
    return out


def sig_H72_04(P, p):
    out = set()
    for r in P:
        f = r["f"] or {}
        if is_fin(r["sic"]):
            continue
        l0, l1 = _r(f.get("debt0"), f.get("assets0")), _r(f.get("debt1"), f.get("assets1"))
        if None in (l0, l1, r["cc0"], r["cc1"]) or (f.get("ocf0") or 0) <= 0:
            continue
        if l1 >= 0.05 and l0 - l1 <= -p["pts"] and r["cc0"] >= r["cc1"]:
            out.add(r["j"])
    return out


def sig_H72_05(P, p, control=False):
    out = set()
    for r in P:
        if is_fin(r["sic"]) or r["ret3"] is None or r["ret3"] > p["crash"]:
            continue
        if control:
            out.add(r["j"])
            continue
        f = r["f"] or {}
        if r["rev_g"] is None or r["rev_g"] < 0 or (f.get("ocf0") or 0) <= 0 or r.get("neg8k"):
            continue
        out.add(r["j"])
    return out


def sig_H72_06(P, p):
    ind = {}
    for r in P:
        s2 = str(r["sic"] or "")[:2]
        if not s2:
            continue
        ind.setdefault(s2, []).append(r)
    agg = []
    for s2, rs in ind.items():
        ok = [(r["f"] or {}) for r in rs]
        ok = [f for f in ok if None not in (f.get("capex0"), f.get("capex1"), f.get("assets0"), f.get("assets1"))]
        if len(ok) < 5:
            continue
        A0, A1 = sum(f["assets0"] for f in ok), sum(f["assets1"] for f in ok)
        if A0 <= 0 or A1 <= 0:
            continue
        agg.append((sum(f["capex0"] for f in ok) / A0 - sum(f["capex1"] for f in ok) / A1, s2))
    if not agg:
        return set()
    agg.sort()
    k = max(1, int(round(p["bottom"] * len(agg))))
    pick = {s for _, s in agg[:k]}
    return {r["j"] for r in P if str(r["sic"] or "")[:2] in pick}


def sig_H72_10(P, p):
    out = set()
    for r in P:
        f = r["f"] or {}
        if f.get("n_years", 0) < 3:
            continue
        if (f.get("dividends_paid0") or 0) > 0 and not (f.get("dividends_paid1") or 0) > 0 and not (f.get("dividends_paid2") or 0) > 0:
            out.add(r["j"])
    return out


def sig_H72_13(P, p):
    return topq([r for r in P if r["sbc_rev"] is not None], "sbc_rev", p["top"])


def sig_H72_15(P, p):
    return {r["j"] for r in P if r.get("shell_age") is not None and p["lo"] <= r["shell_age"] <= p["hi"]}


SIGNALS = {"H72-01": sig_H72_01, "H72-18": sig_H72_18, "H72-14": sig_H72_14, "H72-02": sig_H72_02, "H72-03": sig_H72_03,
           "H72-04": sig_H72_04, "H72-05": sig_H72_05, "H72-05-control": lambda P, p: sig_H72_05(P, p, control=True),
           "H72-06": sig_H72_06, "H72-10": sig_H72_10, "H72-13": sig_H72_13, "H72-15": sig_H72_15}


# ------------------------------------------------------------------------------------------------ data
def load_registry_691():
    p = ROOT / "state" / "fb691" / "registry.json"
    ents = json.loads(p.read_text())["entries"] if p.exists() else []
    out = {}
    for e in ents:
        if str(e.get("kind", "")).startswith("combined") and e.get("merger_date"):
            out[int(e["cik"])] = {"closing": e["merger_date"], "op": (e.get("operating") or {}).get("op")}
    return out


class Data:
    """Everything the lab reads, with the hard cutoff applied. In tests every piece can be injected."""

    def __init__(self, L=None, SEC=None, B=None, shells=None, universe=None, formation_months=None):
        import numpy as np
        from tools.fb63 import quant as Q
        self.L = L or Q.load()
        M = self.L["M"]
        cut = [i for i, m in enumerate(M) if m > HARD[:7]]
        for k in ("raw", "tot", "vol"):
            if cut:
                self.L[k][:, cut[0]:] = np.nan            # nothing after June 2024
        self.universe_fn = universe or Q.universe_at
        self.shells = load_registry_691() if shells is None else shells
        self.FM = formation_months or months(WIN["development"]["formations"][0], "2024-05")
        self.tpos = {m: i for i, m in enumerate(M)}
        self.U, self.excluded = {}, {}
        for m in self.FM:
            t = self.tpos[m]
            keep, ex = [], 0
            for j, _ in self.universe_fn(self.L, t):
                sh = self.shells.get(int(self.L["cik_of"][j]))
                if sh and (mdiff(m, sh["closing"][:7]) < 3 or (sh.get("op") and month_end(m).isoformat() < sh["op"])):
                    ex += 1
                    continue
                keep.append(j)
            self.U[m], self.excluded[m] = keep, ex
        js = sorted({j for v in self.U.values() for j in v})
        self.js = js
        ciks = {int(self.L["cik_of"][j]) for j in js}
        if SEC is None:
            from tools.fb631 import backtest2 as B2
            SEC = B2.load_sec(ciks)
        self.SEC = SEC
        if B is None:
            from tools.fb631 import backtest2 as B2
            B = B2.load_bars(self.L, [self.L["syms"][j] for j in js], {self.L["syms"][j] for j in self.L["inactive"]})
        D = B["dates"]
        cutk = next((k for k, d in enumerate(D) if d > HARD), len(D))
        for k in ("o", "h", "l", "c", "v", "raw", "all"):
            if k in B and cutk < len(D):
                B[k][:, cutk:] = np.nan                    # nothing after 2024-06-28
        self.B = B
        self.D = D[:cutk]
        self.drow = {j: B["pos"].get(self.L["syms"][j]) for j in js}
        self.spy = B["pos"].get("SPY")
        last = {}
        for k, d in enumerate(self.D):
            last[d[:7]] = k
        self.fs = {m: last.get(m) for m in self.FM}         # formation session index per month
        self.fin = {}
        self.no_sec = 0
        for c in sorted(ciks):
            doc = SEC.get(c)
            if not doc or not doc.get("cf"):
                self.no_sec += 1
            sh = self.shells.get(c)
            self.fin[c] = Fin((doc or {}).get("cf"), (doc or {}).get("sub"), sh["closing"] if sh else None)
        log(f"lab data: {len(self.FM)} formation months, {len(js)} stocks, {len(ciks)} filers, {self.no_sec} without SEC facts, "
            f"FD-691 exclusions {sum(self.excluded.values())} stock-months")

    # -------------------------------------------------------------------------------------------- panel
    def panel(self, m: str) -> list:
        import numpy as np
        t = self.tpos[m]
        tot = self.L["tot"]
        X = (month_end(m) - timedelta(days=1)).isoformat()
        d = month_end(m)
        lo8 = (d - timedelta(days=183)).isoformat()
        P = []
        for j in self.U[m]:
            c = int(self.L["cik_of"][j])
            fin = self.fin[c]
            mom = tot[j, t - 1] / tot[j, t - 12] - 1 if t >= 12 and np.isfinite(tot[j, t - 1]) and np.isfinite(tot[j, t - 12]) and tot[j, t - 12] > 0 else None
            ret3 = tot[j, t] / tot[j, t - 3] - 1 if t >= 3 and np.isfinite(tot[j, t]) and np.isfinite(tot[j, t - 3]) and tot[j, t - 3] > 0 else None
            sh = self.shells.get(c)
            P.append({"j": j, "cik": c, "sic": fin.sic, "f": fin.feats(X, d), "mom": mom, "ret3": ret3,
                      "neg8k": fin.neg8k(lo8, d.isoformat()), "sue": fin.sue(X),
                      "shell_age": mdiff(m, sh["closing"][:7]) if sh else None,
                      "raw": float(self.L["raw"][j, t]) if np.isfinite(self.L["raw"][j, t]) else None,
                      "dv": _finite_mean(self.L["raw"][j, t - 2:t + 1] * self.L["vol"][j, t - 2:t + 1]) if t >= 2 else None})
        derive(P)
        return P

    # -------------------------------------------------------------------------------------------- returns
    def returns(self, m: str, nxt: str, rows: list):
        """Open-to-open total returns from the session after m's formation to the session after nxt's formation.
        Returns (r: {j: return}, unfilled: set of j)."""
        import numpy as np
        B = self.B
        a = self.fs[m] + 1
        b = self.fs[nxt] + 1
        if b >= len(self.D):
            raise RuntimeError(f"exit session after {nxt} is beyond the hard cutoff {HARD}")
        r, unf = {}, set()
        o, c, al = B["o"], B["c"], B["all"]
        for j in rows:
            jd = self.drow.get(j)
            if jd is None:
                unf.add(j)
                r[j] = 0.0
                continue
            ea = next((s for s in (a, a + 1, a + 2) if s < b and np.isfinite(o[jd, s]) and np.isfinite(c[jd, s]) and np.isfinite(al[jd, s]) and c[jd, s] > 0), None)
            if ea is None:
                unf.add(j)
                r[j] = 0.0
                continue
            va = o[jd, ea] * al[jd, ea] / c[jd, ea]
            if np.isfinite(o[jd, b]) and np.isfinite(al[jd, b]) and np.isfinite(c[jd, b]) and c[jd, b] > 0:
                vb = o[jd, b] * al[jd, b] / c[jd, b]
            else:                                      # stopped trading: last close, then cash
                seg = al[jd, ea:b]
                ok = np.where(np.isfinite(seg))[0]
                vb = seg[ok[-1]] if len(ok) else va
            r[j] = float(vb / va - 1)
        return r, unf

    def spy_ret(self, m, nxt):
        import numpy as np
        B, jd = self.B, self.spy
        a, b = self.fs[m] + 1, self.fs[nxt] + 1
        va = B["o"][jd, a] * B["all"][jd, a] / B["c"][jd, a]
        vb = B["o"][jd, b] * B["all"][jd, b] / B["c"][jd, b]
        return float(vb / va - 1) if np.isfinite(va) and np.isfinite(vb) else None

    def spy_regime(self, m):
        """SPY's month-end total-return index above or below its 10-month average (FB40 monthly bars)."""
        import numpy as np
        t = self.tpos[m]
        if "SPY" not in self.L["syms"] or t < 9:
            return None
        js = self.L["syms"].index("SPY")
        x = self.L["tot"][js, t - 9:t + 1]
        if not np.isfinite(x).all():
            return None
        return "above" if x[-1] >= x.mean() else "below"


def _finite_mean(x):
    import numpy as np
    x = x[np.isfinite(x)]
    return float(x.mean()) if len(x) else None


def months_back(m: str, n: int) -> list:
    y, mo = int(m[:4]), int(m[5:7])
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{mo:02d}")
        y, mo = (y - 1, 12) if mo == 1 else (y, mo - 1)
    return out[::-1]


# ------------------------------------------------------------------------------------------------ eligibility
def window_formations(name: str) -> list:
    a, b = WIN[name]["formations"]
    return months(a, b)


def cohorts_for(D: Data, panels: dict, sid: str, params: dict, fms: list) -> dict:
    fn = SIGNALS[sid]
    return {m: sorted(fn(panels[m], params)) for m in fms}


def eligibility(D: Data, sids: list) -> dict:
    dev, ev = window_formations("development"), window_formations("evaluation")
    panels = {}
    for m in dev + ev:
        panels[m] = D.panel(m)
    out = {}
    for sid in sids:
        if sid == "H72-11":
            out[sid] = weekly_counts(D, dev, ev)
            continue
        p = PARAMS[sid]
        co = cohorts_for(D, panels, sid, p, dev + ev)
        nd = [len(co[m]) for m in dev]
        ne = [len(co[m]) for m in ev]
        out[sid] = {"dev_observations": sum(nd), "eval_observations": sum(ne), "dev_months": len(dev), "eval_months": len(ev),
                    "dev_months_with_min_names": sum(1 for n in nd if n >= MIN_NAMES),
                    "eval_months_with_min_names": sum(1 for n in ne if n >= MIN_NAMES),
                    "dev_median_names": sorted(nd)[len(nd) // 2], "eval_median_names": sorted(ne)[len(ne) // 2]}
    cov = {"universe_median_dev": sorted(len(D.U[m]) for m in dev)[len(dev) // 2],
           "universe_median_eval": sorted(len(D.U[m]) for m in ev)[len(ev) // 2],
           "fd691_excluded_stock_months": sum(D.excluded.values()), "filers": len(D.fin), "filers_without_sec_facts": D.no_sec,
           "with_feats_dev": sum(1 for m in dev for r in panels[m] if r["f"]) / max(1, sum(len(panels[m]) for m in dev))}
    return {"counts": out, "coverage": cov, "note": "counts only: no return was computed in this stage"}


# ------------------------------------------------------------------------------------------------ weekly (H72-11)
def weeks(D: Data, fms: list) -> list:
    """(formation session index, month the week belongs to): the last session of each week inside the window's
    holding months."""
    from datetime import date as _d
    first, last = months(fms[0], fms[-1])[0], fms[-1]
    hold_lo, hold_hi = month_after(first), month_after(last)
    out = []
    for k in range(5, len(D.D) - 1):
        d0, d1 = _d.fromisoformat(D.D[k]), _d.fromisoformat(D.D[k + 1])
        if d1.isocalendar()[1] != d0.isocalendar()[1] or (d1 - d0).days > 3:
            if hold_lo <= D.D[k][:7] <= hold_hi:
                out.append(k)
    return out


def month_after(m: str) -> str:
    y, mo = int(m[:4]), int(m[5:7])
    return f"{y + (mo == 12):04d}-{mo % 12 + 1:02d}"


def week_universe(D: Data, k: int) -> list:
    """The 500 most traded stocks of the latest month-end universe formed before session k."""
    m = max(mm for mm in D.FM if D.fs.get(mm) is not None and D.fs[mm] < k)
    t = D.tpos[m]
    dv = [(_finite_mean(D.L["raw"][j, t - 2:t + 1] * D.L["vol"][j, t - 2:t + 1]), j) for j in D.U[m]]
    dv = [x for x in dv if x[0] is not None]
    dv.sort(reverse=True)
    return [j for _, j in dv[:500]]


def week_pick(D: Data, k: int, U: list, frac: float) -> list:
    import numpy as np
    al = D.B["all"]
    rows = []
    for j in U:
        jd = D.drow.get(j)
        if jd is None or not np.isfinite(al[jd, k]) or not np.isfinite(al[jd, k - 5]) or al[jd, k - 5] <= 0:
            continue
        fin = D.fin[int(D.L["cik_of"][j])]
        if fin.any8k(D.D[k - 5], D.D[k]):
            continue
        rows.append({"j": j, "r5": float(al[jd, k] / al[jd, k - 5] - 1)})
    return sorted(topq(rows, "r5", frac, highest=False))


def weekly_counts(D: Data, dev: list, ev: list) -> dict:
    out = {}
    for name, fms in (("dev", dev), ("eval", ev)):
        n = [len(week_pick(D, k, week_universe(D, k), PARAMS["H72-11"]["bottom"])) for k in weeks(D, fms)]
        out[f"{name}_observations"] = sum(n)
        out[f"{name}_weeks"] = len(n)
    return {"dev_observations": out["dev_observations"], "eval_observations": out["eval_observations"],
            "dev_weeks": out["dev_weeks"], "eval_weeks": out["eval_weeks"], "unit": "stock-weeks"}


def weekly_run(D: Data, fms: list, frac: float, cost_side: float) -> list:
    """Monthly series of a weekly strategy: weekly open-to-open returns compounded within each holding month."""
    import numpy as np
    B = D.B
    ks = weeks(D, fms)
    rows = []
    prev = set()
    for i, k in enumerate(ks[:-1]):
        k2 = ks[i + 1]
        U = week_universe(D, k)
        pick = week_pick(D, k, U, frac)
        a, b = k + 1, k2 + 1
        if b >= len(D.D):
            break

        def ret(j):
            jd = D.drow.get(j)
            if jd is None or not np.isfinite(B["o"][jd, a]) or not np.isfinite(B["o"][jd, b]):
                return 0.0
            va = B["o"][jd, a] * B["all"][jd, a] / B["c"][jd, a]
            vb = B["o"][jd, b] * B["all"][jd, b] / B["c"][jd, b]
            return float(vb / va - 1) if np.isfinite(va) and np.isfinite(vb) and va > 0 else 0.0
        bench = sum(ret(j) for j in U) / len(U) if U else 0.0
        if len(pick) >= MIN_NAMES:
            g = sum(ret(j) for j in pick) / len(pick)
            w = set(pick)
            turn = len(w ^ prev) / max(1, len(w))
            prev = w
        else:
            g, turn = bench, 0.0
        rows.append({"month": D.D[a][:7], "gross": g, "bench": bench, "cost": turn * cost_side, "names": len(pick)})
    by = {}
    for r in rows:
        x = by.setdefault(r["month"], {"gross": 1.0, "net": 1.0, "bench": 1.0, "names": []})
        x["gross"] *= 1 + r["gross"]
        x["net"] *= 1 + r["gross"] - r["cost"]
        x["bench"] *= 1 + r["bench"]
        x["names"].append(r["names"])
    return [{"month": m, "gross": v["gross"] - 1, "net": v["net"] - 1, "bench": v["bench"] - 1,
             "names": sum(v["names"]) / len(v["names"])} for m, v in sorted(by.items())]


# ------------------------------------------------------------------------------------------------ portfolio engine
def run_portfolio(D: Data, co: dict, fms: list, H: int, R: dict, cost_side: float, U_of=None) -> list:
    """Calendar-time portfolio of overlapping cohorts. co: {m: [j]}; R: {m: {j: return over the month after m}};
    returns one row per holding month (the month after each formation in fms)."""
    U_of = U_of or (lambda m: D.U[m])
    rows, prev_w = [], {}
    for i, m in enumerate(fms):
        active = [fms[k] for k in range(max(0, i - H + 1), i + 1)]
        w = {}
        slices, empty = [], 0
        for c in active:
            names = co.get(c) or []
            if len(names) < MIN_NAMES:
                names, is_empty = U_of(m), True        # fallback: the current universe (excess 0 by construction)
                empty += 1
            else:
                is_empty = False
            share = 1 / len(active)
            for j in names:
                w[j] = w.get(j, 0.0) + share / len(names)
            slices.append((names, is_empty))
        Rm = R[m]
        gross = sum(wj * Rm.get(j, 0.0) for j, wj in w.items())
        keys = set(w) | set(prev_w)
        traded = sum(abs(w.get(j, 0.0) - prev_w.get(j, 0.0)) for j in keys)
        sold = sum(max(0.0, prev_w.get(j, 0.0) - w.get(j, 0.0)) for j in keys)
        cost = traded * cost_side + sold * SEC_FEE
        U = U_of(m)
        bench = sum(Rm.get(j, 0.0) for j in U) / len(U) if U else 0.0
        rows.append({"form": m, "month": month_after(m), "gross": gross, "cost": cost, "net": gross - cost, "bench": bench,
                     "names": len(w), "cohorts": len(active), "empty_cohorts": empty, "weights": w, "traded": traded})
        prev_w = w
    if rows:                                           # selling everything at the window's end
        last = rows[-1]
        last["cost"] += sum(last["weights"].values()) * cost_side
        last["net"] = last["gross"] - last["cost"]
    return rows


def factor_series(D: Data, panels: dict, fms: list, R: dict) -> dict:
    """Long-short proxies in the same universe: top 30% minus bottom 30%, equal weight, one month, gross."""
    out = {k: [] for k in ("SMB", "HML", "MOM", "QMJ", "CMA")}
    for m in fms:
        P = panels[m]
        for r in P:
            f = r["f"] or {}
            sh = f.get("cover0") if f.get("cover0") and f.get("diluted_shares0") and 0.5 * f["diluted_shares0"] <= f["cover0"] <= 2 * f["diluted_shares0"] else f.get("diluted_shares0")
            r["mcap"] = r["raw"] * sh if r.get("raw") and sh else None
            r["bm"] = _r(f.get("equity0"), r["mcap"]) if r.get("mcap") else None
            r["gpa"] = _r(f.get("gross_profit0"), f.get("assets0"))
            r["ag"] = _r(f.get("assets0"), f.get("assets1")) - 1 if _r(f.get("assets0"), f.get("assets1")) is not None else None
        Rm = R[m]

        def ls(key, high_minus_low=True):
            hi = topq(P, key, 0.3, True)
            lo = topq(P, key, 0.3, False)
            if len(hi) < MIN_NAMES or len(lo) < MIN_NAMES:
                return None
            a = sum(Rm.get(j, 0.0) for j in hi) / len(hi)
            b = sum(Rm.get(j, 0.0) for j in lo) / len(lo)
            return a - b if high_minus_low else b - a
        out["SMB"].append(ls("mcap", False))
        out["HML"].append(ls("bm"))
        out["MOM"].append(ls("mom"))
        out["QMJ"].append(ls("gpa"))
        out["CMA"].append(ls("ag", False))
    return out


def placebo(D: Data, co: dict, fms: list, H: int, R: dict, n: int = N_PLACEBO, seed: int = 72) -> list:
    """Mean gross excess of random portfolios with the strategy's cohort sizes."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        rc = {}
        for m in fms:
            k = len(co.get(m) or [])
            U = D.U[m]
            rc[m] = rng.sample(U, k) if MIN_NAMES <= k <= len(U) else []
        rows = run_portfolio(D, rc, fms, H, R, 0.0)
        out.append(sum(r["gross"] - r["bench"] for r in rows) / len(rows))
    return out


def second_path(D: Data, co: dict, fms: list, H: int) -> list:
    """Audit path: month-end close to month-end close from FB40's monthly total-return index (a different price source
    and timing), the same cohorts, no costs. Used only to check the main engine, never as the result."""
    import numpy as np
    tot = D.L["tot"]
    R2 = {}
    for m in fms:
        t = D.tpos[m]
        R2[m] = {}
        for c in fms:
            for j in co.get(c) or []:
                if j not in R2[m]:
                    v0, v1 = tot[j, t], tot[j, t + 1] if t + 1 < tot.shape[1] else np.nan
                    R2[m][j] = float(v1 / v0 - 1) if np.isfinite(v0) and np.isfinite(v1) and v0 > 0 else 0.0
        for j in D.U[m]:
            if j not in R2[m]:
                v0, v1 = tot[j, t], tot[j, t + 1]
                R2[m][j] = float(v1 / v0 - 1) if np.isfinite(v0) and np.isfinite(v1) and v0 > 0 else 0.0
    return run_portfolio(D, co, fms, H, R2, 0.0)


def sim_check(D: Data, co: dict, fms: list, n_orders: int = 40, seed: int = 72) -> dict:
    """A sample of entry fills through BOT 1's order-level simulator (bot/reality/execution.Simulator, level 2) on the
    daily bar after the formation: its cost per fill versus the lab's base assumption."""
    from bot.reality.execution import Simulator
    from tools.fb631.strategy import decision_time
    rng = random.Random(seed)
    pairs = [(m, j) for m in fms for j in (co.get(m) or [])]
    if not pairs:
        return {"orders": 0}
    pick = rng.sample(pairs, min(n_orders, len(pairs)))
    sim = Simulator(level=2, strategy="FB72 lab cross-check")
    bps, part = [], []
    for i, (m, j) in enumerate(pick):
        jd = D.drow.get(j)
        k = D.fs[m]
        if jd is None or k + 1 >= len(D.D):
            continue
        B = D.B
        bar = {x: float(B[x][jd, k + 1]) for x in ("o", "h", "l", "c", "v")}
        if not all(math.isfinite(v) for v in bar.values()) or bar["o"] <= 0:
            continue
        per_name = 100_000 / max(MIN_NAMES, len(co[m]))
        qty = math.floor(per_name / bar["o"])
        if qty <= 0:
            continue
        at = decision_time(date.fromisoformat(D.D[k])).isoformat()
        sim.submit({"client_order_id": f"fb72-x-{i}", "symbol": D.L["syms"][j], "side": "buy", "qty": qty, "type": "market",
                    "tif": "day"}, at)
        nd = date.fromisoformat(D.D[k + 1])
        t0 = datetime.combine(nd, dtime(9, 30), NY).astimezone(timezone.utc).isoformat()
        t1 = datetime.combine(nd, dtime(16, 0), NY).astimezone(timezone.utc).isoformat()
        fills = sim.on_bar(D.L["syms"][j], {"t": t0, "end": t1, **bar})
        for f in fills:
            if f["order_id"] == f"SIM-fb72-x-{i}":
                bps.append((f["price"] / f["reference_price"] - 1) * 1e4)
                part.append(f["qty"] / bar["v"] if bar["v"] else 0)
    return {"orders": len(bps), "mean_cost_bps_per_side": (sum(bps) / len(bps)) if bps else None,
            "max_cost_bps": max(bps) if bps else None, "max_participation": max(part) if part else None,
            "lab_base_bps_per_side": COST_SIDE * 1e4, "level": 2,
            "note": "BOT 1's level-2 assumptions (labelled assumptions, not observed spreads); the lab's 10 bp base is the higher"}


# ------------------------------------------------------------------------------------------------ evaluation of one strategy
def summarise(D: Data, sid: str, rows: list, sign: int, factors: dict | None, plac: list | None, n_trials: int,
              trial_srs: list | None, halves=None, stress_rows=None, spy=None, panels=None, co=None, R=None) -> dict:
    from . import stats as ST
    ex = [r["net"] - r["bench"] for r in rows]
    exg = [r["gross"] - r["bench"] for r in rows]
    res = {"id": sid, "months": len(rows), "first_month": rows[0]["month"] if rows else None, "last_month": rows[-1]["month"] if rows else None,
           "sign_predicted": sign, "net_excess": ST.nw_t(ex), "gross_excess": ST.nw_t(exg),
           "empty_months": sum(1 for r in rows if r["empty_cohorts"] == r["cohorts"]),
           "avg_names": sum(r["names"] for r in rows) / len(rows) if rows else None,
           "turnover_per_month": (sum(r.get("traded", 0.0) for r in rows) / 2 / len(rows)) if rows else None,
           "series": [{"month": r["month"], "gross": r["gross"], "net": r["net"], "bench": r["bench"], "names": r["names"],
                       "empty": r["empty_cohorts"] == r["cohorts"]} for r in rows],
           "cost_drag_per_month": sum(r["cost"] for r in rows) / len(rows) if rows else None,
           "net_return_mean": sum(r["net"] for r in rows) / len(rows) if rows else None,
           "bench_return_mean": sum(r["bench"] for r in rows) / len(rows) if rows else None,
           "max_drawdown_net": ST.max_drawdown([r["net"] for r in rows]), "max_drawdown_bench": ST.max_drawdown([r["bench"] for r in rows]),
           "worst_month_excess": min(ex) if ex else None, "bootstrap_net_excess": ST.block_bootstrap(ex),
           "deflated_sharpe": ST.deflated_sharpe(ex if sign > 0 else [-x for x in ex], n_trials,
                                                 (_var(trial_srs) if trial_srs and len(trial_srs) > 1 else None))}
    res["p_one_sided"] = ST.one_sided_p(res["net_excess"].get("t"), sign)
    if spy:
        res["vs_spy"] = ST.nw_t([r["net"] - s for r, s in zip(rows, spy) if s is not None])
        res["spy_return_mean"] = sum(s for s in spy if s is not None) / max(1, sum(1 for s in spy if s is not None))
    if halves:
        res["halves"] = {f"{a}..{b}": ST.nw_t([e for e, r in zip(ex, rows) if a <= r["month"] <= b]) for a, b in halves}
    by_year = {}
    for e, r in zip(ex, rows):
        by_year.setdefault(r["month"][:4], []).append(e)
    res["by_year"] = {y: {"mean": sum(v) / len(v), "months": len(v)} for y, v in sorted(by_year.items())}
    beta = ST.ols([r["net"] for r in rows], {"universe": [r["bench"] for r in rows]})
    res["beta_to_universe"] = (beta.get("coef") or {}).get("universe", {}).get("b")
    if factors:
        res["factor_regression"] = ST.ols(ex, factors)
    if plac is not None:
        res["placebo"] = {"draws": len(plac), "percentile": ST.percentile_of(sum(exg) / len(exg), plac),
                          "placebo_mean": sum(plac) / len(plac), "placebo_p05": sorted(plac)[int(0.05 * len(plac))],
                          "placebo_p95": sorted(plac)[int(0.95 * len(plac)) - 1]}
    if stress_rows:
        res["stress_25bp"] = ST.nw_t([r["net"] - r["bench"] for r in stress_rows])
    if panels and co and R:
        res.update(breakdowns(D, rows, panels, co, R))
    return res


def _var(xs):
    x = [v for v in xs if v is not None]
    if len(x) < 2:
        return None
    m = sum(x) / len(x)
    return sum((v - m) ** 2 for v in x) / (len(x) - 1)


def breakdowns(D: Data, rows: list, panels: dict, co: dict, R: dict) -> dict:
    """Sector concentration, sector-neutral excess, liquidity halves and market regime."""
    from . import stats as ST
    secs, neutral, regime = [], [], {"above": [], "below": [], None: []}
    liq_hi, liq_lo = [], []
    for r in rows:
        m = r["form"]
        sic = {x["j"]: x["sic"] for x in panels[m]}
        dv = {x["j"]: x["dv"] for x in panels[m]}
        w = r["weights"]
        share = {}
        for j, wj in w.items():
            share[sector(sic.get(j))] = share.get(sector(sic.get(j)), 0) + wj
        tw = sum(w.values()) or 1
        secs.append(max(share.values()) / tw if share else None)
        Rm = R[m]
        su = {}
        for j in D.U[m]:
            su.setdefault(sector(sic.get(j)), []).append(Rm.get(j, 0.0))
        sm = {k: sum(v) / len(v) for k, v in su.items()}
        neutral.append(sum(wj * (Rm.get(j, 0.0) - sm.get(sector(sic.get(j)), 0.0)) for j, wj in w.items()) / tw)
        regime[D.spy_regime(m)].append(r["net"] - r["bench"])
        names = co.get(m) or []
        med = sorted(v for v in dv.values() if v is not None)
        med = med[len(med) // 2] if med else 0
        hi = [j for j in names if (dv.get(j) or 0) >= med]
        lo = [j for j in names if (dv.get(j) or 0) < med]
        if len(hi) >= 5:
            liq_hi.append(sum(Rm.get(j, 0.0) for j in hi) / len(hi) - r["bench"])
        if len(lo) >= 5:
            liq_lo.append(sum(Rm.get(j, 0.0) for j in lo) / len(lo) - r["bench"])
    s = [x for x in secs if x is not None]
    return {"avg_largest_sector_share": sum(s) / len(s) if s else None, "sector_neutral_gross_excess": ST.nw_t(neutral),
            "regime": {k or "unknown": ST.nw_t(v) for k, v in regime.items() if v},
            "liquidity_newest_cohort": {"above_median_dollar_volume": ST.nw_t(liq_hi), "below_median": ST.nw_t(liq_lo)}}


# ------------------------------------------------------------------------------------------------ stages
def returns_for(D: Data, fms: list, co_all: list) -> dict:
    R = {}
    nxt = {m: months_after_in(D, m) for m in fms}
    for m in fms:
        need = set(D.U[m])
        for co in co_all:
            for c in co.values():
                need |= set(c)
        R[m], _ = D.returns(m, nxt[m], sorted(need))
    return R


def months_after_in(D: Data, m: str) -> str:
    n = month_after(m)
    if n not in D.fs or D.fs[n] is None:
        raise RuntimeError(f"no formation session for {n}")
    return n


def develop(D: Data, selected: list) -> dict:
    from . import stats as ST
    fms = window_formations("development")
    panels = {m: D.panel(m) for m in fms}
    plan = []
    for sid in selected:
        plan.append((sid, "base", PARAMS[sid]))
        for v, over in VARIANTS.get(sid, {}).items():
            plan.append((sid, v, {**PARAMS[sid], **over}))
        if sid in CONTROLS:
            plan.append((CONTROLS[sid], "control", PARAMS[CONTROLS[sid]]))
    cos = {}
    for sid, v, p in plan:
        if sid != "H72-11":
            cos[(sid, v)] = cohorts_for(D, panels, sid, p, fms)
    log(f"develop: {len(plan)} signal definitions; computing returns")
    R = returns_for(D, fms, list(cos.values()))
    spy = [D.spy_ret(m, months_after_in(D, m)) for m in fms]
    fac = factor_series(D, panels, fms, R)
    raw = {}
    for sid, v, p in plan:
        if sid == "H72-11":
            rows = weekly_run(D, fms, p["bottom"], COST_SIDE)
            raw[(sid, v)] = {"rows": [{**r, "empty_cohorts": 0, "cohorts": 1, "cost": r["gross"] - r["net"], "weights": {}} for r in rows]}
            continue
        rows = run_portfolio(D, cos[(sid, v)], fms, p["H"], R, COST_SIDE)
        raw[(sid, v)] = {"rows": rows}
    n_trials = len(plan)
    srs = []
    for k, x in raw.items():
        mo = ST.moments([r["net"] - r["bench"] for r in x["rows"]])
        srs.append(mo.get("sr"))
    res = {"window": "development", "formations": [fms[0], fms[-1]], "n_trials": n_trials, "trial_definitions": [f"{s}:{v}" for s, v, _ in plan],
           "strategies": {}, "factors": {k: ST.nw_t(v) for k, v in fac.items()}}
    for sid, v, p in plan:
        rows = raw[(sid, v)]["rows"]
        sign = SP.SPECS.get(sid, {}).get("sign", -1 if sid in SP.AVOID else 1)
        full = v == "base" or v == "control"
        co = cos.get((sid, v))
        plac = placebo(D, co, fms, p["H"], R) if (full and co) else None
        stress = run_portfolio(D, co, fms, p["H"], R, COST_STRESS) if (full and co) else None
        s = summarise(D, sid, rows, sign, fac if full else None, plac, n_trials, srs, WIN["development"]["halves"], stress,
                      spy, panels if (full and co) else None, co, R)
        if full and co:
            p2 = second_path(D, co, fms, p["H"])
            a = [r["gross"] - r["bench"] for r in rows]
            b = [r["gross"] - r["bench"] for r in p2]
            s["audit_second_path"] = {"corr_monthly_excess": _corr(a, b), "mean_main": sum(a) / len(a), "mean_second": sum(b) / len(b),
                                      "same_sign": (sum(a) > 0) == (sum(b) > 0),
                                      "what": "month-end close to close from FB40's monthly index, no costs, same cohorts"}
            s["execution_sample"] = sim_check(D, co, fms)
            s["unfilled_entries"] = unfilled_count(D, co, fms)
            s["holdings"] = {m: [D.L["syms"][j] for j in co.get(m) or []] for m in fms}
        res["strategies"][f"{sid}:{v}"] = s
    return res


def unfilled_count(D: Data, co: dict, fms: list) -> dict:
    n, u = 0, 0
    for m in fms:
        names = co.get(m) or []
        if len(names) < MIN_NAMES:
            continue
        _, unf = D.returns(m, months_after_in(D, m), names)
        n += len(names)
        u += len(unf)
    return {"entries": n, "unfilled": u, "share": u / n if n else None}


def _corr(a, b):
    n = min(len(a), len(b))
    if n < 3:
        return None
    a, b = a[:n], b[:n]
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((x - mb) ** 2 for x in b)
    if va <= 0 or vb <= 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def evaluate(D: Data, plan: list, n_trials: int, trial_srs: list) -> dict:
    from . import stats as ST
    fms = window_formations("evaluation")
    panels = {m: D.panel(m) for m in fms}
    cos = {sid: cohorts_for(D, panels, sid, PARAMS[sid], fms) for sid in plan if sid != "H72-11"}
    R = returns_for(D, fms, list(cos.values()))
    spy = [D.spy_ret(m, months_after_in(D, m)) for m in fms]
    fac = factor_series(D, panels, fms, R)
    res = {"window": "evaluation", "formations": [fms[0], fms[-1]], "n_trials_counted": n_trials, "strategies": {},
           "factors": {k: ST.nw_t(v) for k, v in fac.items()}}
    halves = [[month_after(fms[0]), "2022-12"], ["2023-01", month_after(fms[-1])]]
    for sid in plan:
        sign = SP.SPECS[sid]["sign"]
        p = PARAMS[sid]
        if sid == "H72-11":
            rows = [{**r, "empty_cohorts": 0, "cohorts": 1, "cost": r["gross"] - r["net"], "weights": {}} for r in weekly_run(D, fms, p["bottom"], COST_SIDE)]
            res["strategies"][sid] = summarise(D, sid, rows, sign, None, None, n_trials, trial_srs, halves)
            continue
        co = cos[sid]
        rows = run_portfolio(D, co, fms, p["H"], R, COST_SIDE)
        stress = run_portfolio(D, co, fms, p["H"], R, COST_STRESS)
        plac = placebo(D, co, fms, p["H"], R)
        s = summarise(D, sid, rows, sign, fac, plac, n_trials, trial_srs, halves, stress, spy, panels, co, R)
        p2 = second_path(D, co, fms, p["H"])
        a = [r["gross"] - r["bench"] for r in rows]
        b = [r["gross"] - r["bench"] for r in p2]
        s["audit_second_path"] = {"corr_monthly_excess": _corr(a, b), "mean_main": sum(a) / len(a), "mean_second": sum(b) / len(b),
                                  "same_sign": (sum(a) > 0) == (sum(b) > 0)}
        s["execution_sample"] = sim_check(D, co, fms)
        s["unfilled_entries"] = unfilled_count(D, co, fms)
        s["holdings"] = {m: [D.L["syms"][j] for j in co.get(m) or []] for m in fms}
        res["strategies"][sid] = s
    return res


# ------------------------------------------------------------------------------------------------ guards and CLI
def _registry_has(kind: str, body_hash: str) -> bool:
    from . import registry as RG
    return any(r["kind"] == kind and r["body"].get("file_hash") == body_hash for r in RG.load())


def _strip(res: dict) -> dict:
    for s in res.get("strategies", {}).values():
        s.pop("weights", None)
    return res


def _write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    holdings = {k: v.pop("holdings") for k, v in obj.get("strategies", {}).items() if "holdings" in v}
    p.write_text(json.dumps(obj, indent=1, sort_keys=True, default=float))
    if holdings:
        with gzip.open(p.with_name(p.stem + "_holdings.json.gz"), "wt") as fh:
            json.dump(holdings, fh)


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    stage = argv[0] if argv else ""
    sys.path.insert(0, str(ROOT))
    lh = lab_hash()
    if stage == "eligibility":
        from . import registry as RG
        if not any(r["kind"] == "protocol" and r["body"].get("lab_hash") == lh for r in RG.load()):
            raise SystemExit("refused: the lab and specs are not frozen in the registry (protocol record with this lab hash)")
        D = Data()
        sids = sorted(SP.SPECS)
        out = eligibility(D, sids)
        out.update({"stage": "eligibility", "lab_hash": lh, "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        _write(OUT / "eligibility.json", out)
        return 0
    if stage == "develop":
        sel = OUT / "selection.json"
        if not sel.exists() or not _registry_has("selection", file_hash(sel)):
            raise SystemExit("refused: data/fb72/selection.json is not the selection recorded in the registry")
        body = json.loads(sel.read_text())
        if body.get("lab_hash") != lh:
            raise SystemExit("refused: the lab changed after the selection was frozen")
        if (OUT / "dev" / "results.json").exists():
            raise SystemExit("refused: the development results exist; a re-run needs an amendment record")
        D = Data()
        res = develop(D, body["development"])
        res.update({"stage": "develop", "lab_hash": lh, "selection_hash": file_hash(sel),
                    "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        _write(OUT / "dev" / "results.json", _strip(res))
        return 0
    if stage == "evaluate":
        pre = OUT / "eval_prereg.json"
        if not pre.exists() or not _registry_has("preregistration", file_hash(pre)):
            raise SystemExit("refused: data/fb72/eval_prereg.json is not the evaluation preregistration in the registry")
        body = json.loads(pre.read_text())
        if body.get("lab_hash") != lh:
            raise SystemExit("refused: the lab changed after the evaluation was preregistered")
        if (OUT / "eval" / "results.json").exists():
            raise SystemExit("refused: the evaluation window was already opened once")
        D = Data()
        res = evaluate(D, body["strategies"], body["n_trials"], body.get("trial_srs") or [])
        res.update({"stage": "evaluate", "lab_hash": lh, "prereg_hash": file_hash(pre),
                    "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        _write(OUT / "eval" / "results.json", _strip(res))
        return 0
    raise SystemExit("usage: python -m tools.fb72.lab eligibility|develop|evaluate")


if __name__ == "__main__":
    raise SystemExit(main())
