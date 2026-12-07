"""
eco.py - FB72-PROTOCOL-2: a bounded pilot of simulated strategy agents (an offline historical simulation; no agent can
place, simulate or schedule an order with a broker, paper or real).

Data: the DEVELOPMENT window only. Bars after 2021-01-08 are masked before anything is computed, so the 2021-07..2024-05
evaluation window (opened once for H72-14) and everything reserved after 2024-06-28 are physically out of reach.
The development window is not fresh: claude-3 has seen FB72 cycle 1's results and factor proxies on it. Results here
are DEVELOPMENT MEASUREMENTS; no survivor can claim independent evidence until a separately authorized evaluation on
unseen data.

Design (frozen in the registry before the run):
  population   11 economic agents (3 preregistered variants each), 1 combination agent, 20 random agents (3 seeds each),
               8 baselines (factor portfolios already seen: comparison only, never candidates), BOT 2's H71-0005 formal test
  resources    every agent: the same universe, $100,000 of virtual capital, the 50 top-scored stocks (equal weight, monthly,
               one-month hold; fewer than 20 eligible -> the universe that month), EXEC-2 costs, the same months
  adapt        each agent picks ONE variant on the selection period (holding 2017-01..2018-12) by a fixed rule
  survive      the chosen variant is judged on the survival period (holding 2019-01..2020-12) by eight fixed elimination
               criteria; random agents go through the identical procedure (the false-survival rate)
  combine      the combination agent averages the ranks of the ranking agents that pass the selection screen
  support      a survivor is STATISTICALLY SUPPORTED only after Holm and the deflated Sharpe ratio across every trial on
               this window (cycle 1's 16 included)
  advance      never inside FB72: advancement needs support, a drawdown inside the 8% paper kill switch, independent
               statistical and risk review, unseen data and the owner
  scale        a larger generation is justified only if economic agents beat random agents' survival rate by >= 20 points
               or at least one agent is statistically supported
"""
from __future__ import annotations

import gzip
import hashlib
import json
import random
import sys
import time
from datetime import datetime, time as dtime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import execution2 as EX, lab as LB, stats as ST

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "fb72" / "eco"
NY = ZoneInfo("America/New_York")
PROTOCOL_ID = "FB72-PROTOCOL-2"
ECO_CUTOFF = "2021-01-08"
SEL = ("2016-12", "2018-11")
SURV = ("2018-12", "2020-11")
TOP_N, MIN_N = 50, 20
N_RANDOM, N_PLACEBO = 20, 200
FB72_CYCLE1_TRIALS = 16
ELIM = {
    "X1_drawdown": "net maximum drawdown worse than 1.25 x the equal-weight universe's (survival period)",
    "X2_underperformance": "mean net excess below zero in BOTH the selection and the survival period",
    "X3_risk_exposure": "beta to the universe above 1.3, OR an average largest-sector share above 40%, OR the mean of the two "
                        "worst monthly excess returns below -8%",
    "X4_execution": "EXEC-2 cost above 30 bp per side on average, OR more than 2% of entries unfilled, OR a $1,000,000 book "
                    "needing more than one day at 10% of volume to exit on average",
    "X5_statistical_weakness": "survival-period gross excess t below 1.0 AND (for ranking agents) mean rank correlation t below 1.0",
    "X6_overfitting": "survival-period mean net excess below zero although the selection-period t was at least 1.5, OR the "
                      "survival-period gross excess below the median of 200 random reshuffles",
    "X7_data": "an input unavailable at formation, or a signal already seen on this window (contaminated): not run as a candidate",
    "X8_mechanism": "ranking agents: survival-period quintile returns ordered against the score (rank correlation of quintile "
                    "and mean return <= 0); event agents: survival-period gross excess below zero",
}
SUPPORT = {"holm_alpha": 0.05, "dsr_min": 0.95, "stat": "survival-period one-sided p: rank-correlation t (ranking agents) or gross "
           "excess t (event agents)"}
SCALE_RULE = "economic survival rate - random survival rate >= 20 points, or >= 1 statistically supported agent"


# ------------------------------------------------------------------------------------------------ agents
def A(aid, name, family, kind, mechanism, why_exists, why_persists, invalidation, data, variants, origin, lineage=""):
    return {"id": aid, "name": name, "family": family, "kind": kind, "mechanism": mechanism, "why_edge_could_exist": why_exists,
            "why_not_arbitraged_away": why_persists, "invalidation": invalidation, "data": data, "variants": variants,
            "origin": origin, "lineage": lineage, "construction": f"top {TOP_N} by score, equal weight, monthly, one-month hold; "
            f"fewer than {MIN_N} eligible -> universe", "benchmark": "equal-weight universe (gross)", "costs": "EXEC-2",
            "risk_constraints": "long only, no leverage, equal weight 2% per name, the X1-X4 elimination limits",
            "development_window": "formations 2016-12..2020-11 (selection 2016-12..2018-11, survival 2018-12..2020-11)"}


AGENTS = {a["id"]: a for a in [
    A("E01", "Earnings-announcement return drift", "market expectations", "rank",
      "the stock's own 3-day reaction to its latest earnings release (8-K item 2.02), net of SPY, measures the surprise against "
      "expectations; prices underreact and drift the same way",
      "attention limits and slow updating by investors who anchor on old forecasts",
      "costly to trade in size after the jump; the drift is small per name",
      "no drift: the top-reaction stocks do not beat the universe and the score's rank correlation with next-month returns is <= 0",
      ["8k_items", "daily_bars"], {"base": {"recency": 63}, "r42": {"recency": 42}, "r84": {"recency": 84}},
      "BOT 3 (owner's question: reactions depend on expectations more than results)"),
    A("E02", "Standardized earnings surprise (10-Q)", "market expectations", "rank",
      "seasonal-random-walk surprise of quarterly net income; investors underreact to surprises",
      "same as E01 without analysts: a surprise against last year's quarter", "Q4 is missing; noisy without consensus",
      "no positive rank correlation with next-month returns", ["quarterly_fundamentals"],
      {"base": {"days": 61}, "d45": {"days": 45}, "d92": {"days": 92}}, "FB72 card H72-02 (specified in cycle 1, never tested)",
      "signal of H72-02; new construction (top 50, one month)"),
    A("E03", "Accrual reversal (BOT 2's H71-0005)", "earnings quality", "rank",
      "earnings far above operating cash flow (high accruals) fade next year; low-accrual firms are underpriced against them",
      "investors fixate on reported earnings (Sloan 1996)", "published long ago: may be priced",
      "no return difference after costs; or high-accrual firms' profits do not fall more", ["annual_fundamentals"],
      {"base": {"min_assets": 1e9, "scale": "assets"}, "all": {"min_assets": 0, "scale": "assets"}, "rev": {"min_assets": 1e9, "scale": "revenue"}},
      "BOT 2 FB71 handoff H71-0005 (M-0098)", "neighbour of H72-01 (cash conversion), a different signal"),
    A("E04", "Crash with intact fundamentals", "behavioral finance", "event",
      "a 3-month fall of 30% or more without revenue decline, negative cash flow or a distress 8-K overshoots",
      "forced selling and loss aversion", "the market may know bad news before the filings", "crashed stocks keep trailing",
      ["monthly_prices", "annual_fundamentals", "8k_items"], {"base": {"crash": -0.30}, "m25": {"crash": -0.25}, "m40": {"crash": -0.40}},
      "FB72 card H72-05 (specified in cycle 1, never tested)", "signal of H72-05; new construction"),
    A("E05", "Dividend initiation", "capital allocation", "event",
      "a first dividend is a costly signal of durable cash flow", "slow re-rating", "few events", "initiators do not beat the universe",
      ["annual_fundamentals"], {"base": {"mode": "two_years"}, "ocf": {"mode": "two_years_ocf"}, "one": {"mode": "one_year"}},
      "FB72 card H72-10 (specified in cycle 1, never tested)", "signal of H72-10; new construction"),
    A("E06", "Revenue acceleration with a weak price", "growth", "rank",
      "revenue growth speeding up while the stock lags: the market extrapolates the past slowdown",
      "investors anchor on trailing growth", "acceleration may be acquisitions or one-offs",
      "no positive rank correlation with next-month returns", ["annual_fundamentals", "monthly_prices"],
      {"base": {"mom_q": 0.5}, "q33": {"mom_q": 1 / 3}, "none": {"mom_q": 1.01}}, "inspired by BOT 1's FD-70 family F70-0001 (own definition)"),
    A("E07", "Gross-margin expansion", "quality", "rank",
      "a rising gross margin signals pricing power or cost advantage that the market prices slowly",
      "margin changes are buried in annual reports", "mix shifts and accounting reclassifications",
      "no positive rank correlation", ["annual_fundamentals"],
      {"base": {"min_rev_g": None, "min_delta": None}, "grow": {"min_rev_g": 0.0, "min_delta": None}, "big": {"min_rev_g": None, "min_delta": 0.02}},
      "inspired by BOT 1's FD-70 family F70-0007 (own definition)"),
    A("E08", "52-week-high proximity", "behavioral finance", "rank",
      "investors anchor on the 52-week high and underreact to news that pushes a price near it (George and Hwang 2004)",
      "anchoring is persistent", "overlaps momentum (whose 2017-2020 result was already seen: partial contamination)",
      "no positive rank correlation", ["daily_bars"], {"base": {"look": 252}, "l126": {"look": 126}, "l189": {"look": 189}},
      "BOT 3 (behavioral family)", "contamination: momentum proxy seen in cycle 1"),
    A("E09", "Short-term reversal", "mean reversion", "rank",
      "last month's losers rebound as liquidity providers are paid for absorbing flows",
      "market makers' inventory costs", "costs may eat it; FB72 H72-11 (weekly) was never tested",
      "no positive rank correlation of minus last month's return", ["monthly_prices", "daily_bars"],
      {"base": {"mode": "ret1"}, "ret10": {"mode": "ret10"}, "ind": {"mode": "ind"}}, "BOT 3 (mean-reversion family)",
      "relative of H72-11 (weekly, untested)"),
    A("E10", "Industry momentum", "industry relationships", "rank",
      "industries' news diffuses slowly across their members (Moskowitz and Grinblatt 1999)", "slow diffusion",
      "few independent industries", "no positive rank correlation", ["monthly_prices", "sic_sector"],
      {"base": {"look": 6}, "l3": {"look": 3}, "l12": {"look": 12}}, "BOT 3 (industry family)"),
    A("E11", "Recent spin-offs", "corporate restructuring", "event",
      "spun-off companies are sold by index and parent holders who did not choose them, then recover",
      "forced selling and neglect", "few events in the 1,000 most traded", "spin-offs do not beat the universe",
      ["sec_forms", "daily_bars"], {"base": {"lo": 3, "hi": 27}, "early": {"lo": 3, "hi": 15}, "late": {"lo": 15, "hi": 27}},
      "BOT 3 (owner's question: structural changes create information gaps)"),
]}
RANK_AGENTS = [a for a, x in AGENTS.items() if x["kind"] == "rank"]
BASELINES = {"VALUE": "book/price", "MOMENTUM": "12-1 month return", "QUALITY": "gross profit/assets", "INVESTMENT": "low asset growth",
             "SIZE": "small market value", "LOWVOL": "low 63-session volatility"}
ARCHIVED_BEFORE_TESTING = [
    {"id": "N01", "idea": "capital expenditure creates delayed opportunities for suppliers", "status": "NEEDS DATA",
     "why": "no dated supplier-customer links in approved sources (cycle 1's H72-07; request to BOT 1 sent)"},
    {"id": "N02", "idea": "investors misunderstand accounting changes (ASC 606/842 adoption effects)", "status": "NEEDS DATA",
     "why": "the cumulative-effect concepts were trimmed from the cached SEC facts; a free re-download is possible next cycle"},
    {"id": "N03", "idea": "tax-loss selling: December losers rebound in January (institutional incentives)", "status": "INSUFFICIENT HISTORY",
     "why": "four Januaries in the development window, two in the survival period: no statistical power"},
    {"id": "N04", "idea": "avoid heavy dilution", "status": "NOT REPEATED (failure library)",
     "why": "the share-count family failed in cycle 1 (H72-03 buybacks, DEV FAILED)"},
    {"id": "N05", "idea": "value only in some market regimes", "status": "CONTAMINATED",
     "why": "value's 2017-2020 result (-1.04%/month) was already seen; a regime split on the same window would be fitted to it"},
    {"id": "N06", "idea": "signals behave differently across environments", "status": "ANALYSIS, NOT AN AGENT",
     "why": "every agent is reported by SPY regime; a regime-switching agent would be fitted to two regimes"},
]


# ------------------------------------------------------------------------------------------------ data
def months(a, b):
    return LB.months(a, b)


def restrict(D) -> None:
    """Mask every bar after ECO_CUTOFF (and FB40 months after 2021-01) in place."""
    import numpy as np
    cutk = next((k for k, d in enumerate(D.D) if d > ECO_CUTOFF), len(D.D))
    for k in ("o", "h", "l", "c", "v", "raw", "all"):
        if k in D.B:
            D.B[k][:, cutk:] = np.nan
    D.D = D.D[:cutk]
    cut = [i for i, m in enumerate(D.L["M"]) if m > "2021-01"]
    if cut:
        for k in ("raw", "tot", "vol"):
            D.L[k][:, cut[0]:] = np.nan


def load():
    import numpy as np
    from tools.fb63 import quant as Q
    L = Q.load()
    cut = [i for i, m in enumerate(L["M"]) if m > "2021-01"]
    for k in ("raw", "tot", "vol"):
        L[k][:, cut[0]:] = np.nan
    D = LB.Data(L=L, formation_months=months("2016-12", "2020-12"))
    restrict(D)
    return D


class Filings:
    """Per filer: earnings-release acceptance times (8-K 2.02), first Form 10-12B, forms for delisting classes."""

    def __init__(self, sub: dict | None):
        r = ((sub or {}).get("filings") or {}).get("recent") or {}
        acc, forms, items = r.get("acceptanceDateTime") or [], r.get("form") or [], r.get("items") or []
        self.e202, self.forms, spin = [], [], []
        for a, f, it in zip(acc, forms, items):
            a = a or ""
            s = set(str(it or "").split(","))
            if f in ("8-K", "8-K/A") and "2.02" in s:
                self.e202.append(a)
            if f in ("10-12B", "10-12B/A"):
                spin.append(a[:10])
            self.forms.append((a[:10], f, s))
        self.e202.sort()
        self.spin_first = min(spin) if spin else None


class World:
    """The data an agent may read at a formation month, with the extras the ecosystem adds to lab.Data.panel."""

    def __init__(self, D):
        import bisect
        self.D = D
        self.bis = bisect
        self.dpos = {d: k for k, d in enumerate(D.D)}
        self.filings = {}
        for c in D.fin:
            doc = D.SEC.get(c) if hasattr(D.SEC, "get") else None
            self.filings[c] = Filings((doc or {}).get("sub"))
        self.panels, self.cost_cache = {}, {}

    def session_on_or_after(self, d: str) -> int | None:
        i = self.bis.bisect_left(self.D.D, d)
        return i if i < len(self.D.D) else None

    def ear(self, cik: int, k: int, recency: int):
        """Latest earnings-release reaction known at session k (close before to close after, minus SPY)."""
        import numpy as np
        al = self.D.B["all"]
        f = self.filings.get(cik)
        if not f or not f.e202:
            return None
        best = None
        for a in reversed(f.e202):
            try:
                dt = datetime.fromisoformat(a.replace("Z", "+00:00")).astimezone(NY)
            except ValueError:
                continue
            d0 = self.session_on_or_after(dt.date().isoformat())
            if d0 is None:
                continue
            if dt.time() >= dtime(16, 0) and self.D.D[d0] == dt.date().isoformat():
                d0 += 1
            if d0 + 1 > k or d0 - 1 < 0:
                continue
            if d0 < k - recency:
                break
            best = d0
            break
        if best is None:
            return None
        jd = self._jd(cik)
        sp = self.D.spy
        if jd is None or sp is None:
            return None
        a0, a1 = al[jd, best - 1], al[jd, best + 1]
        s0, s1 = al[sp, best - 1], al[sp, best + 1]
        if not all(np.isfinite([a0, a1, s0, s1])) or a0 <= 0 or s0 <= 0:
            return None
        return float(a1 / a0 - s1 / s0)

    def _jd(self, cik):
        return self._cik_jd.get(cik) if hasattr(self, "_cik_jd") else None

    def panel(self, m: str) -> list:
        """lab.Data.panel plus ret1, ret10, hi52 (126/189/252), vol63, EAR (42/63/84), SUE (45/61/92), spin age."""
        if m in self.panels:
            return self.panels[m]
        import numpy as np
        D = self.D
        P = D.panel(m)
        t, k = D.tpos[m], D.fs[m]
        X = (LB.month_end(m) - LB.timedelta(days=1)).isoformat()
        tot, al = D.L["tot"], D.B["all"]
        self._cik_jd = {int(D.L["cik_of"][r["j"]]): D.drow.get(r["j"]) for r in P}
        for r in P:
            j, jd = r["j"], D.drow.get(r["j"])
            r["jd"] = jd
            r["ret1"] = float(tot[j, t] / tot[j, t - 1] - 1) if np.isfinite(tot[j, t]) and np.isfinite(tot[j, t - 1]) and tot[j, t - 1] > 0 else None
            if jd is not None and k >= 252:
                seg = al[jd, k - 251:k + 1]
                cur = al[jd, k]
                for look in (126, 189, 252):
                    s = seg[-look:]
                    r[f"hi{look}"] = float(cur / np.nanmax(s)) if np.isfinite(cur) and np.isfinite(s).sum() > look * 0.8 else None
                r["ret10"] = float(cur / al[jd, k - 10] - 1) if np.isfinite(cur) and np.isfinite(al[jd, k - 10]) and al[jd, k - 10] > 0 else None
                lr = np.diff(np.log(seg[-64:]))
                lr = lr[np.isfinite(lr)]
                r["vol63"] = float(lr.std()) if len(lr) > 40 else None
            else:
                for x in ("hi126", "hi189", "hi252", "ret10", "vol63"):
                    r[x] = None
            fin = D.fin[r["cik"]]
            for days in (45, 61, 92):
                r[f"sue{days}"] = fin.sue(X, days)
            for rec in (42, 63, 84):
                r[f"ear{rec}"] = self.ear(r["cik"], k, rec) if jd is not None else None
            sf = self.filings.get(r["cik"]).spin_first if self.filings.get(r["cik"]) else None
            r["spin_age"] = LB.mdiff(m, sf[:7]) if sf else None
        self.panels[m] = P
        return P

    def cost(self, m: str, j: int, weight: float) -> dict:
        key = (m, j, round(weight, 6))
        if key not in self.cost_cache:
            jd = self.D.drow.get(j)
            self.cost_cache[key] = EX.name_costs(self.D.B, jd, self.D.fs[m], weight) if jd is not None else None
        return self.cost_cache[key]


# ------------------------------------------------------------------------------------------------ scores
def _q(vals, q):
    v = sorted(x for x in vals if x is not None)
    return v[min(len(v) - 1, int(q * len(v)))] if v else None


def scores(aid: str, P: list, p: dict, W: World, m: str) -> dict:
    """{j: score} for one agent, variant parameters p, formation month m. Higher = more attractive."""
    S = {}
    if aid == "E01":
        for r in P:
            v = r.get(f"ear{p['recency']}")
            if v is not None:
                S[r["j"]] = v
    elif aid == "E02":
        for r in P:
            v = r.get(f"sue{p['days']}")
            if v is not None:
                S[r["j"]] = v
    elif aid == "E03":
        for r in P:
            f = r["f"] or {}
            if LB.is_fin(r["sic"]) or (f.get("assets0") or 0) < p["min_assets"] or None in (f.get("net_income0"), f.get("ocf0")):
                continue
            den = f.get("assets0") if p["scale"] == "assets" else f.get("revenue0")
            if not den or den <= 0:
                continue
            S[r["j"]] = -(f["net_income0"] - f["ocf0"]) / den
    elif aid == "E04":
        q = LB.sig_H72_05(P, {"crash": p["crash"]})
        S = {r["j"]: -r["ret3"] for r in P if r["j"] in q}
    elif aid == "E05":
        for r in P:
            f = r["f"] or {}
            d0, d1, d2 = f.get("dividends_paid0") or 0, f.get("dividends_paid1") or 0, f.get("dividends_paid2") or 0
            if p["mode"] == "one_year":
                ok = f.get("n_years", 0) >= 2 and d0 > 0 and not d1 > 0
            else:
                ok = f.get("n_years", 0) >= 3 and d0 > 0 and not d1 > 0 and not d2 > 0
                if p["mode"] == "two_years_ocf":
                    ok = ok and (f.get("ocf0") or 0) > 0
            if ok:
                S[r["j"]] = d0 / (f.get("assets0") or 1)
    elif aid == "E06":
        med = _q([r["mom"] for r in P], p["mom_q"]) if p["mom_q"] <= 1 else None
        for r in P:
            f = r["f"] or {}
            if LB.is_fin(r["sic"]) or f.get("n_years", 0) < 3 or r["mom"] is None:
                continue
            r0, r1, r2 = f.get("revenue0"), f.get("revenue1"), f.get("revenue2")
            if not r0 or not r1 or not r2 or r1 <= 0 or r2 <= 0:
                continue
            acc = (r0 / r1 - 1) - (r1 / r2 - 1)
            if acc > 0 and (med is None or r["mom"] < med):
                S[r["j"]] = acc
    elif aid == "E07":
        for r in P:
            f = r["f"] or {}
            g0, g1, v0, v1 = f.get("gross_profit0"), f.get("gross_profit1"), f.get("revenue0"), f.get("revenue1")
            if None in (g0, g1, v0, v1) or v0 <= 0 or v1 <= 0:
                continue
            d = g0 / v0 - g1 / v1
            if p["min_rev_g"] is not None and v0 / v1 - 1 < p["min_rev_g"]:
                continue
            if p["min_delta"] is not None and d < p["min_delta"]:
                continue
            S[r["j"]] = d
    elif aid == "E08":
        for r in P:
            v = r.get(f"hi{p['look']}")
            if v is not None:
                S[r["j"]] = v
    elif aid == "E09":
        if p["mode"] == "ret1":
            S = {r["j"]: -r["ret1"] for r in P if r.get("ret1") is not None}
        elif p["mode"] == "ret10":
            S = {r["j"]: -r["ret10"] for r in P if r.get("ret10") is not None}
        else:
            ind = {}
            for r in P:
                if r.get("ret1") is not None:
                    ind.setdefault(str(r["sic"] or "")[:2], []).append(r["ret1"])
            mean = {k: sum(v) / len(v) for k, v in ind.items()}
            S = {r["j"]: -(r["ret1"] - mean[str(r["sic"] or "")[:2]]) for r in P if r.get("ret1") is not None}
    elif aid == "E10":
        import numpy as np
        D = W.D
        t, look = D.tpos[m], p["look"]
        tot = D.L["tot"]
        ind = {}
        for r in P:
            j = r["j"]
            a, b = tot[j, t - 1 - look], tot[j, t - 1]
            if np.isfinite(a) and np.isfinite(b) and a > 0:
                ind.setdefault(str(r["sic"] or "")[:2], []).append(float(b / a - 1))
        isc = {k: sum(v) / len(v) for k, v in ind.items() if len(v) >= 5}
        S = {r["j"]: isc[str(r["sic"] or "")[:2]] + 1e-6 * (r["mom"] or 0) for r in P if str(r["sic"] or "")[:2] in isc}
    elif aid == "E11":
        S = {r["j"]: -r["spin_age"] for r in P if r.get("spin_age") is not None and p["lo"] <= r["spin_age"] <= p["hi"]}
    elif aid == "VALUE":
        S = {r["j"]: r["bm"] for r in P if r.get("bm") is not None}
    elif aid == "MOMENTUM":
        S = {r["j"]: r["mom"] for r in P if r.get("mom") is not None}
    elif aid == "QUALITY":
        S = {r["j"]: r["gpa"] for r in P if r.get("gpa") is not None}
    elif aid == "INVESTMENT":
        S = {r["j"]: -r["ag"] for r in P if r.get("ag") is not None}
    elif aid == "SIZE":
        S = {r["j"]: -r["mcap"] for r in P if r.get("mcap")}
    elif aid == "LOWVOL":
        S = {r["j"]: -r["vol63"] for r in P if r.get("vol63") is not None}
    elif aid.startswith("R"):
        rng = random.Random(f"{aid}:{p['seed']}:{m}")
        S = {r["j"]: rng.random() for r in P}
    else:
        raise KeyError(aid)
    return S


def params_of(aid: str, v: str) -> dict:
    if aid in AGENTS:
        return AGENTS[aid]["variants"][v]
    if aid.startswith("R"):
        return {"seed": int(v[1:])}
    return {}


def side_cost(W, m: str, j: int, w: float) -> float:
    """Cost per side for one trade: EXEC-2 (the preregistered model) or, in amendment 1's post-hoc sensitivity, EXEC-1
    (cycle 1's flat 10 bp)."""
    if getattr(W, "cost_mode", "exec2") == "flat10":
        return EX.FLOOR
    cc = W.cost(m, j, w)
    return cc["base"]["per_side"] if cc else 2 * EX.FLOOR


def picks(S: dict) -> list:
    return [j for j, _ in sorted(S.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_N]]


# ------------------------------------------------------------------------------------------------ returns
def month_returns(W: World, m: str, nxt: str, rows: list, mode: str = "open") -> tuple:
    """Total return per stock over the holding month under an execution timing: 'open' (next session's open), 'close'
    (next session's close), 'open+1' (the open one session later). Returns (r, unfilled, stopped {j: last day})."""
    import numpy as np
    D, B = W.D, W.D.B
    a, b = D.fs[m] + 1, D.fs[nxt] + 1
    shift = 1 if mode == "open+1" else 0
    a, b = a + shift, b + shift
    if b >= len(D.D):
        raise RuntimeError(f"exit after {nxt} is beyond the ecosystem cutoff {ECO_CUTOFF}")
    px = B["c"] if mode == "close" else B["o"]
    c, al = B["c"], B["all"]
    r, unf, stop = {}, set(), {}
    for j in rows:
        jd = D.drow.get(j)
        if jd is None:
            r[j] = 0.0
            unf.add(j)
            continue
        ea = next((s for s in (a, a + 1, a + 2) if s < b and np.isfinite(px[jd, s]) and np.isfinite(c[jd, s]) and c[jd, s] > 0 and np.isfinite(al[jd, s])), None)
        if ea is None:
            r[j] = 0.0
            unf.add(j)
            continue
        va = px[jd, ea] * al[jd, ea] / c[jd, ea]
        if np.isfinite(px[jd, b]) and np.isfinite(c[jd, b]) and c[jd, b] > 0 and np.isfinite(al[jd, b]):
            vb = px[jd, b] * al[jd, b] / c[jd, b]
        else:
            seg = al[jd, ea:b]
            ok = np.where(np.isfinite(seg))[0]
            vb = seg[ok[-1]] if len(ok) else va
            stop[j] = D.D[ea + (ok[-1] if len(ok) else 0)]
        r[j] = float(vb / va - 1)
    return r, unf, stop


# ------------------------------------------------------------------------------------------------ portfolios and statistics
def run_agent(W: World, P_of, sid: str, p: dict, fms: list, R: dict, kind: str) -> dict:
    """Monthly rows for one agent variant over fms (continuous), EXEC-2 costs, the universe in empty months."""
    D = W.D
    rows, prev = [], {}
    for m in fms:
        P = P_of(m)
        S = scores(sid, P, p, W, m)
        pk = picks(S)
        empty = len(pk) < MIN_N
        names = D.U[m] if empty else pk
        w = {j: 1 / len(names) for j in names} if names else {}
        Rm, U = R[m]["r"], D.U[m]
        gross = sum(wj * Rm.get(j, 0.0) for j, wj in w.items())
        cost = 0.0
        for j in set(w) | set(prev):
            dw = abs(w.get(j, 0.0) - prev.get(j, 0.0))
            if dw > 0:
                cost += dw * side_cost(W, m, j, max(w.get(j, 0.0), prev.get(j, 0.0)))
            cost += max(0.0, prev.get(j, 0.0) - w.get(j, 0.0)) * LB.SEC_FEE
        bench = sum(Rm.get(j, 0.0) for j in U) / len(U) if U else 0.0
        rows.append({"form": m, "month": LB.month_after(m), "gross": gross, "cost": cost, "net": gross - cost, "bench": bench,
                     "names": len(names), "empty": empty, "picks": pk, "scores": S, "w": w})
        prev = w
    return {"rows": rows}


def spearman(x: list, y: list) -> float | None:
    import numpy as np
    if len(x) < 10:
        return None
    rx = np.argsort(np.argsort(x)).astype(float)
    ry = np.argsort(np.argsort(y)).astype(float)
    if rx.std() == 0 or ry.std() == 0:
        return None
    return float(np.corrcoef(rx, ry)[0, 1])


def ic_series(rows: list, R: dict) -> list:
    out = []
    for r in rows:
        S = r["scores"]
        Rm, unf = R[r["form"]]["r"], R[r["form"]]["unfilled"]
        ks = [j for j in S if j not in unf and j in Rm]
        out.append(spearman([S[j] for j in ks], [Rm[j] for j in ks]) if len(ks) >= 30 else None)
    return out


def quintile_order(rows: list, R: dict) -> float | None:
    """Rank correlation of quintile number with the mean return of each score quintile (averaged over months)."""
    sums, n = [0.0] * 5, [0] * 5
    for r in rows:
        S, Rm, unf = r["scores"], R[r["form"]]["r"], R[r["form"]]["unfilled"]
        ks = sorted((j for j in S if j not in unf and j in Rm), key=lambda j: S[j])
        if len(ks) < 50:
            continue
        for qi in range(5):
            part = ks[qi * len(ks) // 5:(qi + 1) * len(ks) // 5]
            sums[qi] += sum(Rm[j] for j in part) / len(part)
            n[qi] += 1
    if min(n) == 0:
        return None
    return spearman([1, 2, 3, 4, 5] * 2, [s / k for s, k in zip(sums, n)] * 2)


def placebo(W: World, rows: list, R: dict, kind: str, seed: str, n: int = N_PLACEBO) -> list:
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        ex = []
        for r in rows:
            Rm, U = R[r["form"]]["r"], W.D.U[r["form"]]
            k = len(r["picks"])
            if k < MIN_N:
                ex.append(0.0)
                continue
            pool = list(r["scores"]) if kind == "rank" else U
            pick = rng.sample(pool, min(k, len(pool)))
            ex.append(sum(Rm.get(j, 0.0) for j in pick) / len(pick) - r["bench"])
        out.append(sum(ex) / len(ex))
    return out


def seg(rows, fms):
    s = set(fms)
    return [r for r in rows if r["form"] in s]


def summary(W: World, sid: str, kind: str, rows: list, R: dict, factors: dict | None = None, fms_all=None, full=False,
            seed="x", Ralt=None) -> dict:
    ex = [r["net"] - r["bench"] for r in rows]
    exg = [r["gross"] - r["bench"] for r in rows]
    out = {"months": len(rows), "net_excess": ST.nw_t(ex), "gross_excess": ST.nw_t(exg), "empty_months": sum(r["empty"] for r in rows),
           "avg_names": sum(r["names"] for r in rows) / len(rows) if rows else None,
           "cost_per_month": sum(r["cost"] for r in rows) / len(rows) if rows else None}
    if kind == "rank":
        ic = ic_series(rows, R)
        out["ic"] = ST.nw_t([x for x in ic if x is not None])
    if not full:
        return out
    out["quintile_order"] = quintile_order(rows, R) if kind == "rank" else None
    out["placebo_percentile"] = ST.percentile_of(sum(exg) / len(exg), placebo(W, rows, R, kind, seed))
    out["max_drawdown_net"] = ST.max_drawdown([r["net"] for r in rows])
    out["max_drawdown_universe"] = ST.max_drawdown([r["bench"] for r in rows])
    out["worst_two_months_excess"] = (sum(sorted(ex)[:2]) / 2) if len(ex) >= 2 else None
    b = ST.ols([r["net"] for r in rows], {"universe": [r["bench"] for r in rows]})
    out["beta_to_universe"] = (b.get("coef") or {}).get("universe", {}).get("b")
    out["vol_monthly"] = ST.moments([r["net"] for r in rows]).get("sd")
    if factors:
        out["factor_regression"] = ST.ols(ex, factors)
    secs, costs, liq, parts = [], [], [], []
    for r in rows:
        if r["empty"]:
            continue
        P = {x["j"]: x for x in W.panel(r["form"])}
        share = {}
        for j in r["w"]:
            s = LB.sector((P.get(j) or {}).get("sic"))
            share[s] = share.get(s, 0) + r["w"][j]
        secs.append(max(share.values()))
        for j, wj in r["w"].items():
            cc = W.cost(r["form"], j, wj)
            if cc:
                costs.append(side_cost(W, r["form"], j, wj))
                if cc.get("adv"):
                    liq.append(1_000_000 * wj / (0.1 * cc["adv"]))
                    parts.append(cc["base"]["participation"] or 0)
    out["avg_largest_sector_share"] = sum(secs) / len(secs) if secs else None
    out["exec"] = {"label": EX.LABEL, "avg_cost_per_side": sum(costs) / len(costs) if costs else None,
                   "avg_days_to_exit_1m_at_10pct_volume": sum(liq) / len(liq) if liq else None,
                   "max_participation_100k": max(parts) if parts else None}
    ent = sum(len(r["picks"]) for r in rows if not r["empty"])
    unf = sum(len(set(r["picks"]) & R[r["form"]]["unfilled"]) for r in rows if not r["empty"])
    stops = [(r["form"], j) for r in rows if not r["empty"] for j in r["picks"] if j in R[r["form"]]["stopped"]]
    out["exec"]["unfilled_share"] = unf / ent if ent else None
    out["exec"]["stopped_holdings"] = len(stops)
    perf = 0
    adj = list(exg)
    for i, r in enumerate(rows):
        if r["empty"]:
            continue
        for j in r["picks"]:
            if j in R[r["form"]]["stopped"]:
                cik = int(W.D.L["cik_of"][j])
                cls = EX.delisting_class(W.filings[cik].forms if cik in W.filings else [], R[r["form"]]["stopped"][j])
                if cls == "PERFORMANCE":
                    perf += 1
                    v = R[r["form"]]["r"][j]
                    adj[i] += ((1 + v) * (1 + EX.DELIST_RETURN) - 1 - v) / len(r["picks"])
    out["exec"]["performance_delistings"] = perf
    out["exec"]["gross_excess_with_delisting_returns"] = sum(adj) / len(adj) if adj else None
    if Ralt:
        for mode, RA in Ralt.items():
            out["exec"][f"gross_excess_fill_{mode}"] = sum(
                (sum(RA[r["form"]]["r"].get(j, 0.0) for j in r["w"]) / len(r["w"]) if r["w"] else 0.0) -
                sum(RA[r["form"]]["r"].get(j, 0.0) for j in W.D.U[r["form"]]) / len(W.D.U[r["form"]]) for r in rows) / len(rows)
    regime = {}
    for r, e in zip(rows, ex):
        regime.setdefault(W.D.spy_regime(r["form"]) or "unknown", []).append(e)
    out["regime"] = {k: {"mean": sum(v) / len(v), "n": len(v)} for k, v in regime.items()}
    dd = out["max_drawdown_net"]
    out["kill_switch_exposure"] = (0.08 / abs(dd)) if dd else None
    return out


def eliminate(s_sel: dict, s_sur: dict, kind: str) -> list:
    """The fixed criteria X1-X8 (X7 is applied before the run). Returns the list of criteria that fire."""
    fired = []
    if s_sur["max_drawdown_net"] is not None and s_sur["max_drawdown_universe"] is not None and \
            s_sur["max_drawdown_net"] < 1.25 * s_sur["max_drawdown_universe"]:
        fired.append("X1_drawdown")
    if (s_sel["net_excess"]["mean"] or 0) < 0 and (s_sur["net_excess"]["mean"] or 0) < 0:
        fired.append("X2_underperformance")
    if (s_sur.get("beta_to_universe") or 0) > 1.3 or (s_sur.get("avg_largest_sector_share") or 0) > 0.40 or \
            (s_sur.get("worst_two_months_excess") or 0) < -0.08:
        fired.append("X3_risk_exposure")
    e = s_sur.get("exec") or {}
    if (e.get("avg_cost_per_side") or 0) > 0.003 or (e.get("unfilled_share") or 0) > 0.02 or (e.get("avg_days_to_exit_1m_at_10pct_volume") or 0) > 1.0:
        fired.append("X4_execution")
    gt = s_sur["gross_excess"].get("t")
    it = (s_sur.get("ic") or {}).get("t")
    if (gt is None or gt < 1.0) and (kind != "rank" or it is None or it < 1.0):
        fired.append("X5_statistical_weakness")
    st = s_sel["net_excess"].get("t")
    if ((s_sur["net_excess"]["mean"] or 0) < 0 and st is not None and st >= 1.5) or (s_sur.get("placebo_percentile") is not None and s_sur["placebo_percentile"] < 0.5):
        fired.append("X6_overfitting")
    if kind == "rank":
        if s_sur.get("quintile_order") is None or s_sur["quintile_order"] <= 0:
            fired.append("X8_mechanism")
    elif (s_sur["gross_excess"]["mean"] or 0) < 0:
        fired.append("X8_mechanism")
    return fired


def choose(variants: dict, kind: str) -> str:
    """Fixed adaptation rule: the variant with the highest selection-period rank-correlation t (ranking agents) or gross
    excess t (event agents); ties and missing values go to the base."""
    best, bv = "base", -1e9
    for v, s in variants.items():
        x = ((s.get("ic") or {}).get("t") if kind == "rank" else s["gross_excess"].get("t"))
        x = -1e9 if x is None else x
        if x > bv + 1e-12 or (abs(x - bv) <= 1e-12 and v == "base"):
            best, bv = v, x
    return best


# ------------------------------------------------------------------------------------------------ BOT 2's H71-0005 formal test
def h71_0005(W: World, fms: list, R: dict) -> dict:
    """Accrual quintiles of the 10-Ks that became available each month (non-financial, assets >= $1bn), held 12 months;
    long-short (low minus high accruals) and long-only low-accrual, sector-relative, 10 bp per side; plus the fundamental
    mechanism check (next-year change in net income / assets by quintile, only years whose next 10-K was filed before the
    cutoff)."""
    D = W.D
    cohorts, mech = {}, {q: [] for q in range(5)}
    seen = {}
    for m in fms:
        P = W.panel(m)
        rows = []
        for r in P:
            f = r["f"] or {}
            if LB.is_fin(r["sic"]) or (f.get("assets0") or 0) < 1e9 or None in (f.get("net_income0"), f.get("ocf0")):
                continue
            rows.append((r, (f["net_income0"] - f["ocf0"]) / f["assets0"]))
        if len(rows) < 50:
            cohorts[m] = ([], [])
            continue
        acc = sorted(a for _, a in rows)
        b20, b80 = acc[len(acc) // 5], acc[4 * len(acc) // 5]
        cuts = [acc[len(acc) * qi // 5] for qi in range(1, 5)]
        first = not seen
        new = [(r, a) for r, a in rows if seen.get(r["cik"]) != r["f"]["fy"]]
        for r, _ in rows:
            seen[r["cik"]] = r["f"]["fy"]
        if first:                               # no earlier month to tell which 10-Ks are newly available
            cohorts[m] = ([], [])
            continue
        lo = [r["j"] for r, a in new if a <= b20]
        hi = [r["j"] for r, a in new if a >= b80]
        cohorts[m] = (lo, hi)
        for r, a in new:
            fin = D.fin[r["cik"]]
            fy = r["f"]["fy"]
            nxt = [e for e in fin.ends if 330 <= (LB.date.fromisoformat(e) - LB.date.fromisoformat(fy)).days <= 400]
            if not nxt:
                continue
            e1 = nxt[0]
            n1, a1 = fin.flow("net_income", e1, ECO_CUTOFF), fin.inst("assets", e1, ECO_CUTOFF)
            if n1 is None or not a1:
                continue
            q = min(4, sum(1 for x in cuts if a >= x))
            mech[q].append(n1 / a1 - r["f"]["net_income0"] / r["f"]["assets0"])
    sector_of = {}
    rows_ls, rows_lo, prev_ls, prev_lo = [], [], {}, {}
    for i, m in enumerate(fms):
        active = [fms[k] for k in range(max(0, i - 11), i + 1) if cohorts[fms[k]][0] and cohorts[fms[k]][1]]
        Rm = R[m]["r"]
        P = {x["j"]: x for x in W.panel(m)}
        sec_ret = {}
        for j in D.U[m]:
            s = LB.sector((P.get(j) or {}).get("sic"))
            sec_ret.setdefault(s, []).append(Rm.get(j, 0.0))
        sec_mean = {k: sum(v) / len(v) for k, v in sec_ret.items()}

        def rel(j):
            s = sector_of.get(j)
            if s is None:
                s = LB.sector((P.get(j) or {}).get("sic"))
                sector_of[j] = s
            return Rm.get(j, 0.0) - sec_mean.get(s, 0.0)
        w_ls, w_lo = {}, {}
        for c in active:
            lo, hi = cohorts[c]
            for j in lo:
                w_ls[j] = w_ls.get(j, 0) + 1 / len(active) / len(lo)
                w_lo[j] = w_lo.get(j, 0) + 1 / len(active) / len(lo)
            for j in hi:
                w_ls[j] = w_ls.get(j, 0) - 1 / len(active) / len(hi)
        g_ls = sum(w * rel(j) for j, w in w_ls.items())
        g_lo = sum(w * rel(j) for j, w in w_lo.items())
        c_ls = 0.001 * sum(abs(w_ls.get(j, 0) - prev_ls.get(j, 0)) for j in set(w_ls) | set(prev_ls))
        c_lo = 0.001 * sum(abs(w_lo.get(j, 0) - prev_lo.get(j, 0)) for j in set(w_lo) | set(prev_lo))
        rows_ls.append(g_ls - c_ls)
        rows_lo.append(g_lo - c_lo)
        prev_ls, prev_lo = w_ls, w_lo
    med = {q: (sorted(v)[len(v) // 2] if v else None) for q, v in mech.items()}
    ls, lo = ST.nw_t(rows_ls, lags=6), ST.nw_t(rows_lo, lags=6)
    fund = med[4] is not None and med[0] is not None and (med[0] - med[4]) >= 0.01
    verdict = ("RETURN EFFECT IN DEVELOPMENT" if (ls.get("t") or 0) >= 2.0 and (lo.get("mean") or 0) > 0 else "NO RETURN EFFECT IN DEVELOPMENT")
    return {"id": "H71-0005 formal test", "long_short_sector_relative_net": ls, "long_only_low_accrual_sector_relative_net": lo,
            "mechanism_next_year_change_in_roa_median_by_quintile": {f"Q{q + 1}{' (low)' if q == 0 else ' (high)' if q == 4 else ''}": med[q] for q in range(5)},
            "mechanism_counts": {f"Q{q + 1}": len(mech[q]) for q in range(5)},
            "fundamental_mechanism_replicated": fund, "return_verdict": verdict,
            "rules": {"fundamental": "low-quintile median change - high-quintile median change >= 1 point (BOT 2's expected observation)",
                      "return": "long-short sector-relative net t >= 2.0 and long-only low-accrual sector-relative net mean > 0"},
            "confirmatory_look": "PENDING: needs data FB71 and claude-3 have not used, authorized by the owner",
            "contamination": "claude-3 has seen cycle 1's H72-01 (cash conversion) and H72-18 results on this window"}


# ------------------------------------------------------------------------------------------------ the run
def run(W: World) -> dict:
    D = W.D
    sel, sur = months(*SEL), months(*SURV)
    fms = sel + sur
    log = LB.log
    log(f"eco: panels for {len(fms)} months")
    for m in fms:
        W.panel(m)
    # every agent's picks, to know which returns are needed
    plan = []
    for aid, a in AGENTS.items():
        for v, p in a["variants"].items():
            plan.append(("agent", aid, v, p, a["kind"]))
    for i in range(1, N_RANDOM + 1):
        for s in range(3):
            plan.append(("random", f"R{i:02d}", f"s{s}", {"seed": s}, "rank"))
    for b in BASELINES:
        plan.append(("baseline", b, "base", {}, "rank"))
    log(f"eco: {len(plan)} agent definitions; returns under three fill timings")
    R, Ralt = {}, {"close": {}, "open+1": {}}
    for m in fms:
        nxt = LB.month_after(m)
        need = set(D.U[m])
        P = W.panel(m)
        need |= {r["j"] for r in P}
        r0, u0, s0 = month_returns(W, m, nxt, sorted(need), "open")
        R[m] = {"r": r0, "unfilled": u0, "stopped": s0}
        for mode in Ralt:
            r1, u1, s1 = month_returns(W, m, nxt, sorted(need), mode)
            Ralt[mode][m] = {"r": r1, "unfilled": u1, "stopped": s1}
    fac = LB.factor_series(D, {m: W.panel(m) for m in fms}, fms, {m: R[m]["r"] for m in fms})
    fac_sur = {k: v[len(sel):] for k, v in fac.items()}
    res = {"agents": {}, "random": {}, "baselines": {}, "factors_survival": {k: ST.nw_t(v) for k, v in fac_sur.items()}}
    P_of = W.panel
    runs = {}
    for typ, aid, v, p, kind in plan:
        runs[(aid, v)] = run_agent(W, P_of, aid, p, fms, R, kind)["rows"]
    log("eco: summaries")
    sel_srs = []
    for typ, aid, v, p, kind in plan:
        rows = runs[(aid, v)]
        s_sel = summary(W, aid, kind, seg(rows, sel), R)
        bucket = res["agents"] if typ == "agent" else res["random"] if typ == "random" else res["baselines"]
        bucket.setdefault(aid, {"kind": kind, "variants": {}})["variants"][v] = {"selection": s_sel}
        if typ == "agent":
            ne = s_sel["net_excess"]
            if ne.get("sd"):
                sel_srs.append(ne["mean"] / ne["sd"])
    for bucket in (res["agents"], res["random"]):
        for aid, x in bucket.items():
            ch = choose({v: y["selection"] for v, y in x["variants"].items()}, x["kind"])
            x["chosen"] = ch
            rows = seg(runs[(aid, ch)], sur)
            x["survival"] = summary(W, aid, x["kind"], rows, R, fac_sur, full=True, seed=f"{aid}:{ch}", Ralt=Ralt)
            x["eliminated_by"] = eliminate(x["variants"][ch]["selection"], x["survival"], x["kind"])
            x["survived"] = not x["eliminated_by"]
            x["holdings"] = {r["form"]: [D.L["syms"][j] for j in r["picks"]] for r in runs[(aid, ch)]}
    for b, x in res["baselines"].items():
        x["survival"] = summary(W, b, "rank", seg(runs[(b, "base")], sur), R, fac_sur, full=True, seed=f"{b}:base", Ralt=Ralt)
        x["full"] = summary(W, b, "rank", runs[(b, "base")], R)
    # combination agents (economic and random), defined by the fixed screen on the selection period
    for label, bucket in (("COMBO", res["agents"]), ("RCOMBO", res["random"])):
        members = [aid for aid, x in bucket.items() if x["kind"] == "rank" and
                   ((x["variants"][x["chosen"]]["selection"].get("ic") or {}).get("mean") or -1) > 0 and
                   (x["variants"][x["chosen"]]["selection"]["gross_excess"].get("mean") or -1) > 0]
        rows = []
        if len(members) >= 2:
            for m in fms:
                P = W.panel(m)
                ranks = {}
                for aid in members:
                    S = scores(aid, P, params_of(aid, bucket[aid]["chosen"]), W, m)
                    ks = sorted(S, key=lambda j: S[j])
                    for i, j in enumerate(ks):
                        ranks.setdefault(j, []).append(i / max(1, len(ks) - 1))
                Sc = {j: sum(v) / len(v) for j, v in ranks.items() if len(v) >= max(1, len(members) // 2)}
                rows.append(Sc)
            crow = []
            prevw = {}
            for m, Sc in zip(fms, rows):
                pk = picks(Sc)
                empty = len(pk) < MIN_N
                names = D.U[m] if empty else pk
                w = {j: 1 / len(names) for j in names}
                Rm = R[m]["r"]
                gross = sum(wj * Rm.get(j, 0.0) for j, wj in w.items())
                cost = 0.0
                for j in set(w) | set(prevw):
                    dw = abs(w.get(j, 0.0) - prevw.get(j, 0.0))
                    if dw > 0:
                        cost += dw * side_cost(W, m, j, max(w.get(j, 0.0), prevw.get(j, 0.0)))
                    cost += max(0.0, prevw.get(j, 0.0) - w.get(j, 0.0)) * LB.SEC_FEE
                bench = sum(Rm.get(j, 0.0) for j in D.U[m]) / len(D.U[m])
                crow.append({"form": m, "month": LB.month_after(m), "gross": gross, "cost": cost, "net": gross - cost, "bench": bench,
                             "names": len(names), "empty": empty, "picks": pk, "scores": Sc, "w": w})
                prevw = w
            s_sel = summary(W, label, "rank", seg(crow, sel), R)
            s_sur = summary(W, label, "rank", seg(crow, sur), R, fac_sur, full=True, seed=label, Ralt=Ralt)
            x = {"kind": "rank", "members": members, "variants": {"base": {"selection": s_sel}}, "chosen": "base", "survival": s_sur,
                 "holdings": {r["form"]: [D.L["syms"][j] for j in r["picks"]] for r in crow}}
            runs[(label, "base")] = crow
            x["eliminated_by"] = eliminate(s_sel, s_sur, "rank")
            x["survived"] = not x["eliminated_by"]
            bucket[label] = x
        else:
            bucket[label] = {"kind": "rank", "members": members, "formed": False, "survived": False,
                             "eliminated_by": ["not formed: fewer than two ranking agents passed the selection screen"]}
    # statistical support across the economic population
    n_trials = FB72_CYCLE1_TRIALS + sum(len(a["variants"]) for a in AGENTS.values()) + (1 if res["agents"]["COMBO"].get("survival") else 0) + 1
    ps = {}
    for aid, x in res["agents"].items():
        if not x.get("survival"):
            continue
        t = (x["survival"].get("ic") or {}).get("t") if x["kind"] == "rank" else x["survival"]["gross_excess"].get("t")
        ps[aid] = ST.one_sided_p(t, 1) if t is not None else None
    H = ST.holm(ps)
    var = None
    if len(sel_srs) > 1:
        mu = sum(sel_srs) / len(sel_srs)
        var = sum((x - mu) ** 2 for x in sel_srs) / (len(sel_srs) - 1)
    for aid, x in res["agents"].items():
        if not x.get("survival"):
            continue
        ser = [r["net"] - r["bench"] for r in seg(runs[(aid, x["chosen"])], sur)] if (aid, x["chosen"]) in runs else None
        x["deflated_sharpe"] = ST.deflated_sharpe(ser, n_trials, var).get("dsr") if ser else None
        x["holm"] = H.get(aid)
        x["supported"] = bool(x["survived"] and (H.get(aid) or {}).get("reject") and (x["deflated_sharpe"] or 0) >= SUPPORT["dsr_min"])
        x["advancement"] = {"advanced": False, "blocked_by": [
            "not statistically supported" if not x["supported"] else None,
            "drawdown outside the 8% paper kill switch" if (x["survival"].get("max_drawdown_net") or 0) < -0.08 else None,
            "no fresh evaluation data authorized (the 2021-2024 window is spent; after 2024-06-28 is reserved)",
            "needs independent statistical validation (BOT 2 / auditor), independent risk review and the owner"]}
        x["advancement"]["blocked_by"] = [b for b in x["advancement"]["blocked_by"] if b]
    res["h71_0005"] = h71_0005(W, fms, R)
    econ = [x for k, x in res["agents"].items() if k in AGENTS]
    rnd = [x for k, x in res["random"].items() if k != "RCOMBO"]
    surv_e = sum(x["survived"] for x in econ) / len(econ)
    surv_r = sum(x["survived"] for x in rnd) / len(rnd)
    res["population"] = {"economic_agents": len(econ), "economic_survivors": sum(x["survived"] for x in econ), "random_agents": len(rnd),
                         "random_survivors": sum(x["survived"] for x in rnd), "economic_survival_rate": surv_e, "random_survival_rate": surv_r,
                         "supported": [k for k, x in res["agents"].items() if x.get("supported")], "trials_counted_on_this_window": n_trials,
                         "scale_next_generation": bool(surv_e - surv_r >= 0.20 or any(x.get("supported") for x in res["agents"].values())),
                         "scale_rule": SCALE_RULE}
    for bucket in (res["agents"], res["random"], res["baselines"]):
        for x in bucket.values():
            for v in (x.get("variants") or {}).values():
                v.pop("rows", None)
    return res


def spread_diagnostics(W: World, fms: list) -> dict:
    """Amendment 1: is the 21-session Abdi-Ranaldo estimate a spread or noise? Median estimated half spread by
    dollar-volume decile, and its rank correlation with volatility and with dollar volume (all universe names, the
    survival-period formations). No quotes exist here: this is a plausibility check, not a calibration."""
    import numpy as np
    rows = []
    for m in fms:
        k = W.D.fs[m]
        for j in W.D.U[m]:
            jd = W.D.drow.get(j)
            if jd is None:
                continue
            c = EX.name_costs(W.D.B, jd, k, 0.02)
            if c["spread"] is None or not c["adv"] or c["vol_daily"] is None:
                continue
            rows.append((c["adv"], c["spread"] / 2, c["vol_daily"]))
    if not rows:
        return {}
    adv = np.array([r[0] for r in rows])
    hs = np.array([r[1] for r in rows])
    vol = np.array([r[2] for r in rows])
    order = np.argsort(adv)
    dec = {}
    for d in range(10):
        part = order[d * len(order) // 10:(d + 1) * len(order) // 10]
        dec[f"D{d + 1}{' (least traded)' if d == 0 else ' (most traded)' if d == 9 else ''}"] = {
            "median_half_spread_bp": float(np.median(hs[part]) * 1e4), "median_adv_musd": float(np.median(adv[part]) / 1e6),
            "median_daily_vol": float(np.median(vol[part]))}
    return {"name_months": len(rows), "by_dollar_volume_decile": dec,
            "rank_corr_with_volatility": spearman(list(hs), list(vol)), "rank_corr_with_dollar_volume": spearman(list(hs), list(adv)),
            "label": EX.LABEL + "; plausibility only"}


def eco_hash() -> str:
    h = hashlib.sha256()
    for f in ("eco.py", "execution2.py", "lab.py", "stats.py"):
        h.update((Path(__file__).parent / f).read_bytes())
    return h.hexdigest()


def protocol_body() -> dict:
    return {"id": PROTOCOL_ID, "eco_hash": eco_hash(), "windows": {"selection": SEL, "survival": SURV, "data_cutoff": ECO_CUTOFF},
            "construction": {"top_n": TOP_N, "min_names": MIN_N, "hold": "one month", "capital": 100_000},
            "agents": {k: {kk: vv for kk, vv in a.items()} for k, a in AGENTS.items()}, "baselines": BASELINES,
            "random_agents": N_RANDOM, "placebo_draws": N_PLACEBO, "elimination": ELIM, "support": SUPPORT, "scale_rule": SCALE_RULE,
            "archived_before_testing": ARCHIVED_BEFORE_TESTING, "execution": EX.__doc__,
            "adaptation_rule": "the variant with the highest selection-period rank-correlation t (ranking) or gross excess t (events)",
            "combination_rule": "average percentile rank of the ranking agents whose chosen variant had a positive mean rank "
                                "correlation and positive gross excess in the selection period (at least two)",
            "h71_0005": "BOT 2's spec: non-financial, assets >= $1bn, accruals = (net income - operating cash flow) / assets from "
                        "the latest 10-K available at formation, quintiles of newly available 10-Ks, 12-month hold, sector-relative, "
                        "10 bp per side; fundamental check on next-year change in net income / assets",
            "no_orders": "no agent can reach a broker: the module imports no broker client and writes only data/fb72/eco/"}


def sensitivity() -> int:
    """Amendment 1 (post hoc): the same pilot with cycle 1's flat 10 bp per side, plus the spread diagnostics."""
    from . import registry as RG
    h = eco_hash()
    if not any(r["kind"] == "protocol" and r["body"].get("id") == PROTOCOL_ID + "-A1" and r["body"].get("eco_hash") == h for r in RG.load()):
        raise SystemExit("refused: amendment 1 with this code hash is not frozen in the registry")
    if (OUT / "sensitivity_flat10.json").exists():
        raise SystemExit("refused: the sensitivity already ran")
    t0 = time.time()
    W = World(load())
    W.cost_mode = "flat10"
    res = run(W)
    res["spread_diagnostics"] = spread_diagnostics(W, months(*SURV))
    for b in ("agents", "random"):
        for x in res[b].values():
            x.pop("holdings", None)
            x["label"] = "POST-HOC SENSITIVITY: cannot survive, be supported or advance"
    res.update({"protocol": PROTOCOL_ID + "-A1", "eco_hash": h, "cost_model": "EXEC-1: flat 10 bp per side + SEC fee",
                "label": "POST-HOC SENSITIVITY (amendment 1, recorded after the pilot's results)",
                "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": round(time.time() - t0)})
    (OUT / "sensitivity_flat10.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float))
    return 0


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if argv and argv[0] == "sens":
        return sensitivity()
    if not argv or argv[0] != "run":
        print("usage: python -m tools.fb72.eco run | sens")
        return 2
    from . import registry as RG
    h = eco_hash()
    if not any(r["kind"] == "protocol" and r["body"].get("id") == PROTOCOL_ID and r["body"].get("eco_hash") == h for r in RG.load()):
        raise SystemExit(f"refused: {PROTOCOL_ID} with this code hash is not frozen in the registry")
    if (OUT / "results.json").exists():
        raise SystemExit("refused: the pilot already ran; a re-run needs an amendment record")
    t0 = time.time()
    W = World(load())
    res = run(W)
    res.update({"protocol": PROTOCOL_ID, "eco_hash": h, "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "seconds": round(time.time() - t0)})
    OUT.mkdir(parents=True, exist_ok=True)
    hold = {}
    for b in ("agents", "random"):
        for k, x in res[b].items():
            if "holdings" in x:
                hold[f"{b}:{k}"] = x.pop("holdings")
    (OUT / "results.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float))
    with gzip.open(OUT / "holdings.json.gz", "wt") as fh:
        json.dump(hold, fh)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
