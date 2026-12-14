"""The quant-foundations audit (14 Dec 2026): before-and-after numbers for every formula fixed against the book, and
the yield-curve regime test. Research only; reads the repository's price files; writes nothing unless asked.

  python -m tools.evidence audit-foundations          print the before/after tables and the curve test (JSON)

Fixes measured here (each is a reporting formula; no strategy, limit or recorded registry line is changed):

  F1  risk review Sharpe over cash     bot.learn.evaluate.risk_review computed its Sharpe-type checks (Sharpe at double
                                       costs, holdout deflated Sharpe, development vs later years) on RAW returns while
                                       the harness's headline Sharpe is over cash (BIL). Now the harness passes the
                                       excess series. Stricter, never looser: cash earned 0-5% a year.
  F2  CAGR years off by one day        bot/backtest.py metrics() and bot/research.py used len(equity) / 252 years; the
                                       equity list holds the starting value plus one value per daily return, so it is
                                       (len - 1) / 252.
  F3  95% ranges on small samples      bot/learn/report.py and bot/learn/forecast.py used 1.96 for every sample size;
                                       Student-t with n - 1 degrees of freedom now.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional

from bot.learn import evaluate as _E

from . import bar, foundations as F, stats as S


def _review_values(rr: dict) -> Dict[str, str]:
    keep = ("transaction costs (double)", "model risk / overfitting", "development vs later years")
    return {c["check"]: {"pass": c["pass"], "detail": c["detail"]} for c in rr["checks"] if c["check"] in keep}


def f1_risk_review(only: Optional[List[str]] = None) -> List[dict]:
    """For each loop family's latest version: the three Sharpe-type risk-review checks on raw returns (before) and
    over cash (after), on the same walk-forward track the pipeline evaluated."""
    from tools.loop import foundations as QF, pipeline as P
    out = []
    for fam, rec in sorted(QF.latest_versions().items()):
        sid = fam.split(":", 1)[1]
        if only and sid not in only:
            continue
        t = QF.loop_track(rec)
        dates, r, c, b = t["dates"], t["r"], t["cash"], t["spy"]
        rx = [x - y for x, y in zip(r, c)]
        m = P.load(sid)
        T = P.build_tracks(m, rec.get("patches") or [])
        W = P.walk_forward(m, T)
        crit = bar.default_criteria("long-term")
        sp = S.oos_split(dates)
        meta = {"symbols": sorted(m.UNIVERSE), "min_symbols": 1, "selection": "walk-forward", "selected_through": bar.DEV_END,
                "n_trials": len(T["runs"]), "max_drawdown_limit": crit["worst_fall_limit"], "dsr_min": crit["dsr_family_min"],
                "worst_year_limit": crit["worst_year_limit"], "extra_cost_series": W["costs"]}
        before = _E.risk_review(r, b, dates, sp, meta)
        after = _E.risk_review(r, b, dates, sp, meta, cand_excess=rx)
        out.append({"track": f"{sid} v{rec['version']}", "verdict_recorded": rec.get("verdict"),
                    "before": _review_values(before), "after": _review_values(after),
                    "review_pass_before": before["pass"], "review_pass_after": after["pass"]})
    return out


def f2_cagr() -> dict:
    from bot import backtest as BT, data as BD, strategies as ST
    s = BD.build_series()
    r = BT.run(s, ST.by_name("CORE", 0.119, 0.60), start="1997-06-01", end="2025-11-28", cost_bps=10.0)
    e = r.equity
    before_years, after_years = len(e) / 252.0, (len(e) - 1) / 252.0
    return {"track": "CORE back-test 1997-06 to 2025-11-28 (bot/backtest.py)", "points": len(e),
            "years_before": before_years, "years_after": after_years,
            "cagr_before": (e[-1] / e[0]) ** (1 / before_years) - 1, "cagr_after": (e[-1] / e[0]) ** (1 / after_years) - 1}


def f3_t_interval(samples=((0.4, 1.1, 5), (0.15, 1.0, 12), (0.1, 1.0, 30), (0.05, 1.0, 250))) -> List[dict]:
    """The 95% range of an average R both ways for typical journal sample sizes (avg, sd, n)."""
    out = []
    for avg, sd, n in samples:
        z = F.mean_ci(avg, sd, n)
        t = F.mean_ci(avg, sd, n, use_t=True)
        out.append({"avg_r": avg, "sd": sd, "n": n, "before_1.96": z, "after_t": t, "t_value": F.t_critical(n - 1),
                    "width_ratio": (t[1] - t[0]) / (z[1] - z[0])})
    return out


# ------------------------------------------------------------------------------------------------ yield-curve regime test
def curve_study(build_end: str = "2020-12-31", oos_end: str = "2025-11-28") -> dict:
    """Is the yield curve's shape (10-year minus 3-month Treasury yield, ^TNX - ^IRX, yesterday's close) a useful regime
    feature? Labels fixed in advance by tools.pricing.bonds.curve_shape (inverted < 0 <= flat <= 0.5 pt < normal).
    Measured on S&P 500 total-return days (VFINX before SPY exists, as data/universe.csv holds them), separately on
    1980 to build_end (the build period) and on the years after it up to oos_end (no rule is chosen on them; nothing
    after 2025-11-28 is used). Reports, per label: days, annualised mean, volatility, Sharpe over the 3-month bill,
    and the next-252-day return and worst fall, plus Welch's t for the daily mean of 'inverted' against the rest."""
    from tools.loop import data as D
    from tools.pricing import bonds as BD
    allp = D._load(str(D.UNIVERSE))
    tnx, irx = allp.get("^TNX", {}), allp.get("^IRX", {})
    eq = allp.get("VFINX", {})
    try:
        spy = D.prices([D.BENCHMARK], "1993-01-01", oos_end)[D.BENCHMARK]
    except Exception:  # noqa: BLE001
        spy = {}
    days = sorted(d for d in set(eq) | set(spy) if "1980-01-01" <= d <= oos_end)
    lvl = {d: (spy.get(d) if d >= "1993-02-01" and d in spy else eq.get(d)) for d in days}
    out = {"feature": "10-year minus 3-month Treasury yield (^TNX - ^IRX), percentage points, previous close",
           "labels": {"inverted": "< 0", "flat": "0 to 0.5", "normal": "> 0.5"}, "periods": {}}
    rows = []
    last_t = last_i = None
    prev = None
    for d in days:
        if prev is not None and lvl.get(d) and lvl.get(prev) and last_t is not None and last_i is not None:
            # one source only on any given pair of days: the switch day itself is skipped
            if (d >= "1993-02-01") == (prev >= "1993-02-01"):
                rows.append((d, lvl[d] / lvl[prev] - 1, BD.curve_shape(BD.curve_slope(last_t, last_i)), last_i))
        if d in tnx:
            last_t = tnx[d]
        if d in irx:
            last_i = irx[d]
        prev = d
    idx = {d: k for k, (d, *_ ) in enumerate(rows)}
    for name, a, z in (("build 1980-2020", "1980-01-01", build_end), ("after the build period, 2021-2025-11", "2021-01-01", oos_end)):
        sel = [x for x in rows if a <= x[0] <= z]
        per = {}
        for lab in ("inverted", "flat", "normal"):
            xs = [x for x in sel if x[2] == lab]
            if len(xs) < 20:
                per[lab] = {"days": len(xs)}
                continue
            r = [x[1] for x in xs]
            bill = [x[3] / 100 / 252 for x in xs]
            fwd, dds = [], []
            for x in xs[::5]:
                k = idx[x[0]]
                nxt = rows[k + 1:k + 253]
                if len(nxt) == 252:
                    e = p = 1.0
                    w = 0.0
                    for y in nxt:
                        e *= 1 + y[1]
                        p = max(p, e)
                        w = min(w, e / p - 1)
                    fwd.append(e - 1)
                    dds.append(w)
            per[lab] = {"days": len(xs), "mean_annual": F.mean(r) * 252, "vol_annual": F.stdev(r) * math.sqrt(252),
                        "sharpe_over_bill": F.sharpe_from_returns(r, bill),
                        "next_year_return_median": F.percentile(fwd, 0.5) if fwd else None,
                        "next_year_worst_fall_median": F.percentile(dds, 0.5) if dds else None,
                        "next_year_samples": len(fwd)}
        inv = [x[1] for x in sel if x[2] == "inverted"]
        rest = [x[1] for x in sel if x[2] != "inverted"]
        welch = None
        if len(inv) > 20 and len(rest) > 20:
            va, vb = F.stdev(inv, 1) ** 2, F.stdev(rest, 1) ** 2
            se = math.sqrt(va / len(inv) + vb / len(rest))
            tt = (F.mean(inv) - F.mean(rest)) / se
            welch = {"t": tt, "p_normal": F.p_two_sided(tt), "note": "daily returns overlap in regimes that last months: "
                     "the effective sample is far smaller than the day count, so this p value is optimistic"}
        out["periods"][name] = {"from": a, "to": z, "days": len(sel), "by_shape": per, "inverted_vs_rest_daily_mean": welch}
    return out


def run_all(only: Optional[List[str]] = None) -> dict:
    return {"F1_risk_review_over_cash": f1_risk_review(only), "F2_cagr_years": f2_cagr(),
            "F3_t_intervals": f3_t_interval(), "yield_curve_regime": curve_study()}
