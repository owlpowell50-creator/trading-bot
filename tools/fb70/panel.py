"""panel.py - point-in-time company metrics at one formation month.

Inputs are BOT 1's repaired data only: FB69.1's per-filer v2.1 lists (shell values removed, values usable from the
day after they were first filed, identity periods) and FB40's monthly bars (split-adjusted closes, total-return index,
volume; licensed, never committed). The universe is FB69.1's v2.1 universe for that month (the 1,000 most traded
operating companies, point in time). Everything is read as known before the cutoff = the month's last day minus one.
"""
from __future__ import annotations

import json
from datetime import date, timedelta

import numpy as np

from tools import factor_data as FD
from tools.fb691 import build as B
from tools.fb70 import protocol as PR

LABELS = ["revenue", "cogs", "gross_profit", "net_income", "ocf", "capex", "assets", "liabilities", "equity",
          "equity_total", "shares_wad"]


def cut(lists: dict, cutoff: str) -> dict:
    return {k: [r for r in v if r[2] < cutoff] for k, v in (lists or {}).items()}


def cutoff_of(month: str) -> tuple:
    me = FD.month_end(month)
    return me, (me - timedelta(days=1)).isoformat()


class Prices:
    """FB40's monthly arrays with the lookups the panel needs. `upto` blanks every month after it (truncation)."""

    def __init__(self, P, upto: str = None):
        self.syms, self.M = [str(s) for s in P["symbols"]], [str(m) for m in P["months"]]
        self.meta = json.loads(str(P["meta"]))
        self.raw, self.spl, self.tot, self.vol = (np.array(P[k], np.float64, copy=True) for k in ("raw", "split", "all", "vol"))
        if upto is not None:
            k = self.M.index(upto)
            for a in (self.raw, self.spl, self.tot, self.vol):
                a[:, k + 1:] = np.nan
        with np.errstate(all="ignore"):
            self.F = self.raw / self.spl
            self.dv = self.raw * self.vol
        self.by_cik = {}
        for j, s in enumerate(self.syms):
            if s in self.meta:
                self.by_cik.setdefault(str(self.meta[s]["cik"]), []).append(j)

    def symbol_of(self, cik: str, t: int):
        """The filer's most traded symbol over the 3 months to t (FB40's one-symbol-per-filer rule)."""
        best = None
        for j in self.by_cik.get(str(cik), []):
            d3 = self.dv[j, max(t - 2, 0):t + 1]
            if np.isfinite(d3).all() and (best is None or d3.mean() > best[1]):
                best = (j, float(d3.mean()))
        return best[0] if best else None

    def ret(self, j: int, t: int, n: int):
        if t - n < 0:
            return None
        a, b = self.tot[j, t], self.tot[j, t - n]
        return float(a / b - 1) if np.isfinite(a) and np.isfinite(b) and b > 0 else None

    def factor(self, j: int, month: str):
        """Split factor (raw / split-adjusted close) at a month, or the first finite one in the 3 months after."""
        if month not in self.M:
            return None
        k = self.M.index(month)
        for i in range(k, min(k + 4, len(self.M))):
            if np.isfinite(self.F[j, i]) and self.F[j, i] > 0:
                return float(self.F[j, i])
        return None


def lists_at(rec: dict, cutoff: str, override: dict = None) -> dict:
    """The filer's v2.1 lists in force at the cutoff (an identity period list is resolved), cut to filed < cutoff."""
    if override is not None:
        return cut(override, cutoff)
    f = rec.get("v21") if rec.get("v21") is not None else rec.get("v2")
    return cut(B.facts_at(f, cutoff), cutoff)


def accession(rec: dict, label: str, end: str):
    for key in ("p21", "p2"):
        p = (rec or {}).get(key) or {}
        rows = p.get(label)
        if isinstance(rows, dict):
            rows = list(rows.items())
        for e, pv in rows or []:
            if e == end and pv and pv[0]:
                return pv[0], pv[1]
    return None, None


def _yr(lists, label, end, cutoff):
    r = FD._at(lists.get(label), end, cutoff) if end else None
    return r


def company(rec: dict, lists: dict, px: Prices, j: int, t: int, cutoff: str, me: date) -> dict:
    """Metrics of one filer at one month, with every input's provenance and the issues that limit it."""
    out = {"issues": [], "inputs": {}}
    ni = FD._latest(lists.get("net_income"), cutoff)
    if ni is None:
        out["status"] = "MISSING"
        out["issues"].append("no annual net income filed before the cutoff")
        return out
    age = (me - date.fromisoformat(ni[0])).days
    if age > PR.STALE_DAYS:
        out["status"] = "STALE"
        out["issues"].append(f"latest annual report ended {ni[0]} ({age} days before the month end)")
        return out
    out["status"] = "OK"
    ends = [ni[0]]
    for k in (1, 2):
        if ends[-1] is None:
            ends.append(None)
            continue
        prev = (date.fromisoformat(ends[-1]) - timedelta(days=365)).isoformat()
        r = _yr(lists, "net_income", prev, cutoff) or _yr(lists, "revenue", prev, cutoff)
        ends.append(r[0] if r else None)
    out["fye"] = ends
    valid = [True]
    for k in (1, 2):
        if ends[k] is None:
            if ends[k - 1] is not None:
                out["issues"].append(f"no annual report for the year before {ends[k - 1]} (within 20 days): not a comparable year")
            valid.append(False)
            continue
        d = (date.fromisoformat(ends[k - 1]) - date.fromisoformat(ends[k])).days
        ok = PR.PERIOD_DAYS[0] <= d <= PR.PERIOD_DAYS[1]
        if not ok:
            out["issues"].append(f"fiscal year {ends[k]} -> {ends[k - 1]} is {d} days: not a comparable year")
        valid.append(ok and valid[-1])
    out["comparable_years"] = sum(valid) - 1

    def val(label, k):
        if k >= len(ends) or not ends[k] or not valid[k]:
            return None
        r = _yr(lists, label, ends[k], cutoff)
        if r is None:
            return None
        acc, concept = accession(rec, label, r[0])
        out["inputs"].setdefault(label, {})[k] = {"end": r[0], "value": r[1], "filed": r[2], "accession": acc, "concept": concept}
        return r[1]

    v = {lab: [val(lab, k) for k in range(3)] for lab in LABELS}
    for k in range(3):
        if v["gross_profit"][k] is None and v["revenue"][k] is not None and v["cogs"][k] is not None:
            v["gross_profit"][k] = v["revenue"][k] - v["cogs"][k]
        if v["liabilities"][k] is None and v["assets"][k] is not None and v["equity_total"][k] is not None:
            v["liabilities"][k] = v["assets"][k] - v["equity_total"][k]
    out["values"] = v
    m = {}
    rev, ni_, ocf, cap, A, L, gp = (v[x] for x in ("revenue", "net_income", "ocf", "capex", "assets", "liabilities", "gross_profit"))
    pos = lambda x: x is not None and x > 0  # noqa: E731
    m["rev_growth"] = [rev[k] / rev[k + 1] - 1 if rev[k] is not None and pos(rev[k + 1]) else None for k in (0, 1)]
    m["gross_margin"] = [gp[k] / rev[k] if gp[k] is not None and pos(rev[k]) else None for k in range(3)]
    m["net_margin"] = [ni_[k] / rev[k] if ni_[k] is not None and pos(rev[k]) else None for k in range(2)]
    m["fcf"] = [ocf[k] - (cap[k] or 0.0) if ocf[k] is not None else None for k in range(2)]
    m["accruals"] = [(ni_[k] - ocf[k]) / A[k] if ni_[k] is not None and ocf[k] is not None and pos(A[k]) else None for k in range(2)]
    m["leverage"] = [L[k] / A[k] if L[k] is not None and pos(A[k]) else None for k in range(2)]
    m["capex_to_revenue"] = [cap[k] / rev[k] if cap[k] is not None and pos(rev[k]) else None for k in range(3)]
    m["assets_growth"] = A[0] / A[1] - 1 if A[0] is not None and pos(A[1]) else None
    # dilution: diluted weighted-average shares at the two year ends, both put on today's share basis with FB40's split
    # factor at each date (a 2-for-1 split doubles the count and halves the factor: no dilution)
    sh = v["shares_wad"]
    if sh[0] and sh[1] and j is not None:
        f0, f1 = px.factor(j, ends[0][:7]), px.factor(j, ends[1][:7])
        m["diluted_shares_growth"] = (sh[0] * f0) / (sh[1] * f1) - 1 if f0 and f1 else None
        m["split_factor_change"] = (f1 / f0) if f0 and f1 else None
    else:
        m["diluted_shares_growth"] = None
    # value: FB40's market value rule (price x latest share count x split factor at the count's month; turnover check)
    m["earnings_yield"] = None
    shr = FD.shares_at(lists, cutoff, me)
    if shr and j is not None and np.isfinite(px.spl[j, t]):
        fac = px.factor(j, shr[0][:7])
        mcap = px.spl[j, t] * shr[1] * fac if fac else None
        if mcap and mcap > 0 and np.isfinite(px.dv[j, t]) and 0.003 <= px.dv[j, t] / mcap <= 3.0:
            m["market_value"] = float(mcap)
            m["earnings_yield"] = ni_[0] / mcap if ni_[0] is not None else None
            out["inputs"]["shares_for_value"] = {"end": shr[0], "value": shr[1], "filed": shr[2]}
    m["ret12"] = px.ret(j, t, 12) if j is not None else None
    out["metrics"] = m
    return out


COV = {"ar": "AccountsReceivableNetCurrent", "inv": "InventoryNet", "ap": "AccountsPayableCurrent", "sbc": "ShareBasedCompensation",
       "buyback": "PaymentsForRepurchaseOfCommonStock", "acq": "PaymentsToAcquireBusinessesNetOfCashAcquired",
       "ltd": "LongTermDebt", "due1": "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths",
       "due2": "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo"}


def coverage_metrics(row: dict, cutoff: str, x: dict) -> dict:
    """Amendment 3: FB69.2's first-filed coverage values for the company's own fiscal years (the same ends as its FB40
    values), each filed before the cutoff; a missing concept stays missing. Inputs carry their accession."""
    if not row or x.get("status") != "OK":
        return {}
    ends = x.get("fye") or []
    inputs = {}

    def at(key, k):
        if k >= len(ends) or not ends[k]:
            return None
        e0 = date.fromisoformat(ends[k])
        for r in ((row.get(COV[key]) or {}).get("first") or []):
            if r[2] < cutoff and abs((date.fromisoformat(r[0]) - e0).days) <= 20:
                inputs.setdefault(key, {})[k] = {"end": r[0], "value": r[1], "filed": r[2], "accession": r[3], "concept": COV[key]}
                return r[1]
        return None
    v = x.get("values") or {}
    rev, cogs = v.get("revenue") or [None] * 3, v.get("cogs") or [None] * 3
    m = {}
    for k in (0, 1):
        R, C = rev[k], cogs[k]
        ar, inv, ap = at("ar", k), at("inv", k), at("ap", k)
        dso = ar / R * 365 if ar is not None and R and R > 0 else None
        dio = inv / C * 365 if inv is not None and C and C > 0 else None
        dpo = ap / C * 365 if ap is not None and C and C > 0 else None
        m[f"dso_{k}"], m[f"dio_{k}"], m[f"dpo_{k}"] = dso, dio, dpo
        m[f"ccc_{k}"] = dso + dio - dpo if None not in (dso, dio, dpo) else None
    sbc, bb, acq = at("sbc", 0), at("buyback", 0), at("acq", 0)
    m["sbc"], m["buybacks"], m["acquisitions"] = sbc, bb, acq
    m["sbc_to_revenue"] = sbc / rev[0] if sbc is not None and rev[0] and rev[0] > 0 else None
    m["buybacks_to_revenue"] = bb / rev[0] if bb is not None and rev[0] and rev[0] > 0 else None
    m["acquisitions_to_prior_revenue"] = acq / rev[1] if acq is not None and rev[1] and rev[1] > 0 else None
    ltd, d1, d2 = at("ltd", 0), at("due1", 0), at("due2", 0)
    A = (v.get("assets") or [None])[0]
    m["debt_due_24m_share"] = (d1 + d2) / ltd if None not in (ltd, d1, d2) and ltd > 0 else None
    m["debt_to_assets"] = ltd / A if ltd is not None and A and A > 0 else None
    x.setdefault("inputs", {}).update({f"cov:{k}": v_ for k, v_ in inputs.items()})
    return {k: (round(v_, 4) if isinstance(v_, float) else v_) for k, v_ in m.items()}


def build_panel(P_or_px, D: dict, month: str, universe: list, overrides: dict = None, upto: str = None) -> dict:
    """{cik: company metrics + identity} for every filer in the month's universe."""
    px = P_or_px if isinstance(P_or_px, Prices) else Prices(P_or_px, upto=upto)
    me, cutoff = cutoff_of(month)
    t = px.M.index(month)
    filers = D["filers"]
    out = {}
    for c in universe:
        c = str(c)
        rec = filers.get(c) or {}
        j = px.symbol_of(c, t)
        lists = lists_at(rec, cutoff, (overrides or {}).get(c))
        x = company(rec, lists, px, j, t, cutoff, me)
        if D.get("coverage") is not None:
            x["cov"] = coverage_metrics(D["coverage"].get(c), cutoff, x)
        ident = rec.get("ident") or {}
        x["cik"], x["symbol"] = c, (px.syms[j] if j is not None else None)
        ent = rec.get("entity")
        x["name"] = ident.get("name") or (ent.get("name") if isinstance(ent, dict) else ent)
        x["sic"] = str(ident.get("sic") or "") or None
        x["industry"] = (x["sic"] or "")[:2] or None
        info = ((overrides or {}).get("__info__") or {}).get(c) or rec.get("info") or {}
        per = B.period_at(info, cutoff) if info.get("periods") else None
        x["identity"] = {"kind": info.get("kind"), "period_from": (per or {}).get("from"),
                         "own_trading_from": (per or {}).get("frm"), "operating_from": (per or {}).get("op")}
        out[c] = x
    return {"month": month, "cutoff": cutoff, "month_end": me.isoformat(), "universe": len(universe), "companies": out}


def universe(P, D: dict, month: str, trunc: dict = None) -> list:
    """FB69.1's v2.1 universe of the month (point in time; with `trunc`, from the data as known at its cutoff)."""
    filers = D["filers"]
    me, cut_ = cutoff_of(month)
    if trunc is None:
        f = {c: filers[c].get("v21") or filers[c]["v2"] for c in filers}
        info = {c: filers[c]["info"] for c in filers}
        f1 = {c: filers[c]["v1"] for c in filers}
        Pm = P
    else:
        f = {c: (trunc.get(c) or {}).get("v21") if "v21" in (trunc.get(c) or {}) else cut(B.facts_at(filers[c].get("v21") or filers[c]["v2"], cut_), cut_)
             for c in filers}
        info = {c: trunc[c]["info"] for c in trunc if (trunc.get(c) or {}).get("info")}     # as FB69.1's truncation test
        f1 = {c: cut(filers[c]["v1"], cut_) for c in filers}
        Pm = truncate(P, month)
    r = B.build(Pm, {"facts": f, "facts_v1": f1, "info": info}, "v2.1", log=lambda *a, **k: None, only={month})
    return [str(c) for c in r["selection"][month]["U"]]


def truncate(P, month: str) -> dict:
    M = [str(m) for m in P["months"]]
    k = M.index(month)
    out = {"symbols": P["symbols"], "months": P["months"], "meta": P["meta"]}
    for a in ("raw", "split", "all", "vol", "vwap"):
        x = np.array(P[a], np.float64, copy=True)
        x[:, k + 1:] = np.nan
        out[a] = x
    return out
