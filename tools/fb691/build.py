"""
build.py - FB40's universe, composites and portfolios (tools/factor_data.build, line for line) with the FB69.1
corrections as switches. tools/factor_data.py is frozen decision code (FB64-PROTOCOL-1) and is only imported.

  v1       factor_data.build exactly (checked: same tracks on the same inputs, in tests and in GitHub on the real caches)
  v2-spac  the identity repair only: values a shell presented are not used for the operating company (the first-filed
           rule applies to the registrant's own presentations); the shell's months of trading under the successor's
           ticker are not the successor's (masked before the first full month after the closing); a filer is in the
           universe only once its combination was public; a blank check that never combined is never in it
  v2       v2-spac plus point-in-time operating status (FB40's universe asks for revenue and total assets in the filer's
           SEC data: v1 checked that over ALL time, a look-ahead; v2 asks that both were public before the formation
           date, or an IPO prospectus was) and a point-in-time version of v1's delisted-ticker window
  v2.1     v2 plus the Phase 7 data fixes: revenue from concepts verified as the filer's own total (stale-concept
           repair) and share counts consistent with the diluted average (multi-class repair)

Inputs (data): {"facts": {cik: lists the composites use, or [[valid_from, lists], ...] for a filer whose identity
changed more than once}, "facts_v1": {cik: v1 lists} (for v1's delisted-ticker window, kept the same in every variant),
"info": {cik: {"kind": continuous | combined | shell, "periods": [{"from": evidence date, "frm": first month of the
filer's own trading, "op": date it became a known operating company}]}}}. Everything a formation month uses was public
before its cutoff; the one exception is documented in the FB69.1 note (a shell's status before an 8-K 5.06 when no SPAC
name or SIC code shows it) and measured by the truncation test.
"""
from __future__ import annotations

import bisect
import json
from datetime import date, timedelta

import numpy as np

from tools import factor_data as FD

VARIANTS = ("v1", "v2-spac", "v2", "v2.1")
NAMES = list(FD.COMPOSITES) + ["EW universe (all 1,000)"]


def _month_add(m: str, days: int) -> str:
    return (date.fromisoformat(m + "-01") + timedelta(days=days)).isoformat()[:7]


def prepare(P, data: dict, variant: str):
    """Price arrays with the variant's masks, and the per-symbol eligibility inputs."""
    syms, M = [str(s) for s in P["symbols"]], [str(m) for m in P["months"]]
    meta = json.loads(str(P["meta"]))
    raw, spl, tot, vol, vwap = (np.array(P[k], np.float64, copy=True) for k in ("raw", "split", "all", "vol", "vwap"))
    facts_v1 = data.get("facts_v1") or data["facts"]
    info = data.get("info") or {}
    cik_of = {j: meta[s]["cik"] for j, s in enumerate(syms) if s in meta}
    inactive = {j for j, s in enumerate(syms) if s in meta and meta[s]["status"] != "active"}
    masked, pit_hi = 0, {}
    for j in inactive:                    # factor_data.build's window around the matched filer's filings (unchanged)
        fl = [r[2] for k, v in (facts_v1.get(cik_of[j]) or {}).items() for r in v]
        if not fl:
            continue
        lo, hi = min(fl)[:7], max(fl)[:7]
        lo = (date.fromisoformat(lo + "-01") - timedelta(days=730)).isoformat()[:7]
        hi = (date.fromisoformat(hi + "-01") + timedelta(days=456)).isoformat()[:7]
        out_ = np.array([not (lo <= m <= hi) for m in M])
        masked += int((out_ & np.isfinite(raw[j])).sum())
        for a_ in (raw, spl, tot, vol, vwap):
            a_[j, out_] = np.nan
        pit_hi[j] = sorted(fl)
    return dict(syms=syms, M=M, meta=meta, raw=raw, spl=spl, tot=tot, vol=vol, vwap=vwap, cik_of=cik_of,
                inactive=inactive, masked=masked, pit_hi=pit_hi)


def period_at(x: dict, cutoff: str):
    """The filer's identity period in force at a formation date: the latest one whose evidence was public before it."""
    best = None
    for p in x.get("periods") or []:
        if (p.get("from") or "")[:10] < cutoff:
            best = p
    return best


def start_index(variant: str, x: dict, cutoff: str, M: list) -> tuple:
    """(first month index whose trading is the filer's own, reason if not eligible) at one formation date, from what
    was public before the cutoff: the month after the closing for a former shell; the month the filer became a known
    operating company otherwise (v2, v2.1). v1: (0, None)."""
    if variant == "v1":
        return 0, None
    kind = x.get("kind", "continuous")
    if kind == "shell":
        return None, "shell (no combination)"
    p = period_at(x, cutoff)
    if p is None:
        return None, ("combination not yet public" if kind == "combined" else "not yet a known operating company")
    if variant in ("v2", "v2.1") and not (p.get("op") and p["op"] < cutoff):
        return None, "not yet a known operating company"
    if kind == "combined":
        m0 = p.get("frm") or "0000-00"        # the registrant's own trading starts the month after the closing
    elif variant in ("v2", "v2.1"):
        m0 = p["op"][:7]                       # no closing to date it: trading before it was a known operating company
    else:                                      # (a new holding company's predecessor, a spin-off) is not counted
        m0 = "0000-00"
    if m0 > M[-1]:
        return None, "not yet a known operating company"
    return bisect.bisect_left(M, m0), None


def facts_at(f, cutoff: str):
    """A filer's lists, or for a filer whose identity changed more than once, the lists of the period in force."""
    if isinstance(f, list):
        cur = {}
        for frm, lists in f:
            if (frm or "")[:10] < cutoff:
                cur = lists
        return cur
    return f or {}


def pit_window_ok(variant: str, X, j: int, cutoff: str, month: str) -> bool:
    """v2: a delisted ticker counts only with a filing in the ~15 months before, as known at the cutoff (v1 used the
    filer's LAST filing ever to draw that window)."""
    if variant not in ("v2", "v2.1") or j not in X["pit_hi"]:
        return True
    fl = X["pit_hi"][j]
    k = bisect.bisect_left(fl, cutoff)
    return k > 0 and _month_add(fl[k - 1][:7], 456) >= month


def build(P, data: dict, variant: str = "v1", log=print, audit: set = None, only: set = None):
    """factor_data.build with the variant's switches. Returns tracks, diagnostics and, per formation month, the
    universe and each composite's holdings by filer (CIK), plus audit rows for the filers in `audit`.
    only: formation months (YYYY-MM) to compute the selection for (no returns) - the truncation test."""
    assert variant in VARIANTS, variant
    X = prepare(P, data, variant)
    syms, M, raw, spl, tot, vol = X["syms"], X["M"], X["raw"], X["spl"], X["tot"], X["vol"]
    S, T = len(syms), len(M)
    facts, info, cik_of, inactive = data["facts"], data.get("info") or {}, X["cik_of"], X["inactive"]
    spy = syms.index("SPY")
    with np.errstate(all="ignore"):
        ret = np.full((S, T), np.nan)
        ret[:, 1:] = tot[:, 1:] / tot[:, :-1] - 1
        dv = raw * vol
        F = raw / spl
    t0 = M.index(FD.START_RETURNS) - 1
    R = {k: np.full(T, np.nan) for k in NAMES}
    R["SPY"] = np.where(np.arange(T) > t0, ret[spy], np.nan)
    prev_w = {k: {} for k in NAMES}
    diag = {"masked_months_outside_filings": X["masked"], "universe": {},
            "inactive_in_universe": {}, "scored": {k: {} for k in FD.COMPOSITES}, "holdings": {k: {} for k in FD.COMPOSITES},
            "value_inputs_dropped_turnover_check": 0, "turnover": {k: [] for k in NAMES}, "excluded": {}}
    sel, rows = {}, []
    for t in range(t0, T - 1):
        if only is not None and M[t] not in only:
            continue
        me = FD.month_end(M[t])
        cutoff = (me - timedelta(days=1)).isoformat()
        cand, excl, start = {}, {}, {}
        for j in cik_of:
            if t < 2 or not np.isfinite(raw[j, t]) or raw[j, t] < FD.MIN_PRICE:
                continue
            d3 = dv[j, t - 2:t + 1]
            if not np.isfinite(d3).all() or not np.isfinite(tot[j, t]):
                continue
            c = cik_of[j]
            s0, why = start_index(variant, info.get(c) or {}, cutoff, M)
            if why is None and t - 2 < s0:
                why = "fewer than 3 months of its own trading"
            if why is None and not pit_window_ok(variant, X, j, cutoff, M[t]):
                why = "no filing in the 15 months before (delisted-ticker window, point in time)"
            if why is not None:
                excl[why] = excl.get(why, 0) + 1
                continue
            start[j] = s0
            a = float(d3.mean())
            if c not in cand or a > cand[c][1]:
                cand[c] = (j, a)
        uni = sorted(cand.values(), key=lambda x: -x[1])[:FD.UNIVERSE_N]
        U = [j for j, _ in uni]
        y = M[t + 1][:4]
        diag["universe"][y] = max(diag["universe"].get(y, 0), len(U))
        diag["inactive_in_universe"][y] = max(diag["inactive_in_universe"].get(y, 0), sum(1 for j in U if j in inactive))
        for k, v in excl.items():
            diag["excluded"][k] = diag["excluded"].get(k, 0) + v
        X_ = {}
        for j in U:
            f = facts_at(facts.get(cik_of[j]), cutoff)
            x = FD.fundamentals(f, cutoff, me) or {}
            sh = FD.shares_at(f, cutoff, me)
            if x and sh:
                sm = M.index(sh[0][:7]) if sh[0][:7] in M else None
                fac = None
                if sm is not None:
                    for k in range(sm, min(sm + 4, T)):
                        if np.isfinite(F[j, k]) and F[j, k] > 0:
                            fac = F[j, k]
                            break
                mcap = spl[j, t] * sh[1] * fac if fac else None
                if mcap and mcap > 0 and 0.003 <= dv[j, t] / mcap <= 3.0:
                    x["ep"] = x["ni"] / mcap
                    x["bp"] = x["equity"] / mcap if x.get("equity") is not None else None
                    x["fcfp"] = x["fcf"] / mcap if x.get("fcf") is not None else None
                elif mcap:
                    diag["value_inputs_dropped_turnover_check"] += 1
            past = ret[j, t - 11:t + 1]
            own = t - 11 >= start[j] + 1 if start[j] > 0 else True    # every return between two of its own month-ends
            x["vol12"] = float(np.std(past, ddof=1)) if own and np.isfinite(past).all() else None
            X_[j] = x
        n_hold = int(round(FD.TOP_SHARE * len(U)))
        targets, scores = {}, {}
        for name, inputs in FD.COMPOSITES.items():
            ok = [j for j in U if all(X_[j].get(k) is not None and np.isfinite(X_[j][k]) for k, _ in inputs)]
            diag["scored"][name][y] = max(diag["scored"][name].get(y, 0), len(ok))
            if len(ok) < 50:
                targets[name] = {}
                continue
            score = np.mean([FD.pct_rank([sgn * X_[j][k] for j in ok]) for k, sgn in inputs], axis=0)
            order = np.argsort(-score, kind="mergesort")
            top = [ok[i] for i in order[:min(n_hold, len(ok))]]
            targets[name] = {j: 1.0 / len(top) for j in top}
            diag["holdings"][name][y] = len(top)
            scores[name] = {ok[i]: (float(score[i]), int(r + 1), len(ok)) for r, i in enumerate(order)}
        targets["EW universe (all 1,000)"] = {j: 1.0 / len(U) for j in U} if U else {}
        sel[M[t]] = {"U": [int(cik_of[j]) for j in U],
                     "top": {name: sorted(int(cik_of[j]) for j in targets[name]) for name in FD.COMPOSITES},
                     "excluded": excl}
        if audit:
            in_u = {cik_of[j]: j for j in U}
            for c in audit:
                j = in_u.get(c)
                if j is None:
                    continue
                x = X_[j]
                rows.append({"month": M[t], "cik": int(c), "symbol": syms[j], "inputs": _round(x),
                             "scores": {name: {"percentile": round(scores[name][j][0], 4), "rank": scores[name][j][1],
                                               "of": scores[name][j][2], "top": j in targets[name]}
                                        for name in FD.COMPOSITES if name in scores and j in scores[name]}})
        if only is not None:
            continue
        for name in NAMES:
            w = targets[name]
            if not w:
                continue
            pw = prev_w[name]
            turn = sum(abs(w.get(j, 0.0) - pw.get(j, 0.0)) for j in set(w) | set(pw))
            r_next = {j: (ret[j, t + 1] if np.isfinite(ret[j, t + 1]) else 0.0) for j in w}
            R[name][t + 1] = sum(w[j] * r_next[j] for j in w) - FD.COST * turn
            grown = {j: w[j] * (1 + r_next[j]) for j in w}
            tot_ = sum(grown.values())
            prev_w[name] = {j: v / tot_ for j, v in grown.items()} if tot_ > 0 else {}
            diag["turnover"][name].append(turn)
        if t % 12 == 0:
            log(f"{variant} {M[t]}: universe {len(U)} ({sum(1 for j in U if j in inactive)} later delisted)", flush=True)
    diag["turnover"] = {k: round(float(np.mean(v)), 3) if v else None for k, v in diag["turnover"].items()}
    if variant == "v1":
        diag.pop("excluded")
    out_months = M[t0 + 1:]
    return {"months": out_months, "tracks": {k: [None if not np.isfinite(v) else round(float(v), 6) for v in R[k][t0 + 1:]]
                                               for k in list(R)}, "diagnostics": diag, "selection": sel, "audit": rows}


PRICE_DERIVED = {"ep", "bp", "fcfp", "vol12"}


def _round(x: dict) -> dict:
    """Audit inputs: SEC-derived ratios as values; price-derived inputs only as present/absent (the bars are licensed;
    their cross-sectional percentiles are in the scores)."""
    out = {}
    for k, v in x.items():
        if k in PRICE_DERIVED:
            out[k] = None if v is None else "present"
        elif isinstance(v, float):
            out[k] = round(v, 6) if np.isfinite(v) else None
        else:
            out[k] = v
    return out
