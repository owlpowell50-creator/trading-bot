"""
regime.py - Financial Brain 50.0: the market regime analyst.

Point in time: every measurement for a date D uses data dated on or before D only; FRED series (weekly or monthly) are
used only once they would have been published (a 7-day lag for weekly series, 35 days for the monthly Sahm rule).
Measurements (sources in brackets):
  trend           SPY total return vs its 200-day average and the average's 20-day slope [data/history.csv]
  volatility      20-day realised volatility, its percentile in the last 252 days (method R1 of bot/learn/regime.py), VIX [universe.csv]
  rates           10-year yield change over 63 sessions, 10y-3m curve [universe.csv ^TNX, ^IRX; FRED T10Y3M]
  credit          Moody's Baa minus 10-year (label), high-yield spread band (FRED BAMLH0A0HYM2, ICE: bands only); fund proxy [VWEHX, VFITX]
  liquidity       Chicago Fed NFCI (above 0 = tighter than average) [FRED]
  correlation     average pairwise 63-day correlation of ten sector funds [universe.csv]
  breadth         share of the ten sector funds above their own 200-day average
  inflation       commodity index (DBC) 126-day return together with the 10-year yield change
  recession       Sahm rule [FRED SAHM]
  sector stress   a sector fund 20% or more below its 252-day high while SPY is within 10% of its high
  change points   binary segmentation of weekly log-volatility (penalised by BIC), data up to D only
Classification is by documented thresholds, not a fitted model; a hidden Markov model is NOT used: with ~35 years of daily
data and regime spells of months, its states would be fitted to a handful of episodes and could not be validated.

Strategy sensitivity uses the bots' own backtest engine (bot.backtest.run with bot.strategies) and asset-class funds,
grouping each month's return by the regime known at the END of the previous month (no look-ahead).
"""
from __future__ import annotations

import bisect
import csv
import math
from collections import defaultdict
from statistics import pstdev

from .common import ROOT, jread, now, r

SECTORS = ["FSPTX", "FSELX", "VGENX", "VGHCX", "FSRBX", "FSUTX", "FSCPX", "FDFAX", "FSDPX", "VGSIX"]
LAG = {"BAMLH0A0HYM2": 7, "NFCI": 7, "T10Y3M": 2, "SAHM": 35, "ICSA": 7}
MAX_AGE = {"SAHM": 130}     # days; 35 for the weekly series. An older last value means the source stopped: unknown, not "unchanged"


def daily(symbols):
    out = defaultdict(dict)
    for f in ("history.csv", "universe.csv"):
        p = ROOT / "data" / f
        if not p.exists():
            continue
        with p.open() as fh:
            for row in csv.DictReader(fh):
                if row["symbol"] in symbols:                     # history.csv is read first and wins for symbols in both
                    v = row.get("adjclose") or row.get("close")
                    try:
                        out[row["symbol"]].setdefault(row["date"], float(v))
                    except (TypeError, ValueError):
                        pass
    return {k: dict(sorted(v.items())) for k, v in out.items()}


BAA_RULE = "Moody's Baa minus 10-year Treasury (monthly, last complete month) above 3.5 pp, or up 0.5 pp in 3 months"


def baa_label(spread, change_3m):
    return "stressed" if spread > 3.5 else "widening" if (change_3m or 0) > 0.5 else "calm"


class Data:
    def __init__(self):
        self.px = daily({"SPY", "^VIX", "^TNX", "^IRX", "VWEHX", "VFITX", "DBC", "VUSTX", *SECTORS})
        self.dates = list(self.px["SPY"])
        m = jread(ROOT / "state" / "macro.json").get("series", {})
        self.fred = {k: list(zip(v.get("dates", []), v.get("values", []))) for k, v in m.items()}
        # full Moody's series only inside the GitHub run (licensed: never committed); otherwise the committed derived labels
        full = (jread(ROOT / "data" / "titan_credit_history.json") or {}).get("series", {})
        pub = (jread(ROOT / "state" / "titan" / "credit_history.json") or {}).get("series", {})
        self.credit = {k: v.get("monthly", {}) for k, v in full.items() if v.get("monthly")}
        self.credit_labels = (pub.get("BAA10Y") or {}).get("labels", {})
        self.hy_bands = (m.get("BAMLH0A0HYM2") or {}).get("bands") or []

    def credit_at(self, sid, d, months_back=0):
        """A monthly average is known once its month has ended: on date d the latest usable month is the one before d's month."""
        ms = [m for m in sorted(self.credit.get(sid, {})) if m < d[:7]]
        if len(ms) <= months_back:
            return None
        m = ms[-1 - months_back]
        return m, self.credit[sid][m]

    def hy_band_at(self, d):
        """The high-yield band PUBLISHED by date d (week date + lag), from the derived bands in state/macro.json."""
        from datetime import date, timedelta
        cut = (date.fromisoformat(d) - timedelta(days=LAG["BAMLH0A0HYM2"])).isoformat()
        rows = [b for b in (getattr(self, "hy_bands", None) or []) if b[0] <= cut]
        return tuple(rows[-1]) if rows and not _too_old(rows[-1][0], d, 35) else None

    def credit_label_at(self, d):
        """The derived Baa label of the last complete month before d's month (point in time, like credit_at)."""
        ms = [m for m in sorted(getattr(self, "credit_labels", {}) or {}) if m < d[:7]]
        return (ms[-1], self.credit_labels[ms[-1]]) if ms and not _too_old(ms[-1] + "-28", d, 40) else None

    def upto(self, sym, d, n=None):
        s = self.px.get(sym, {})
        if not hasattr(self, "_keys"):
            self._keys = {}
        ks = self._keys.get(sym)
        if ks is None:
            ks = self._keys[sym] = list(s)
        i = bisect.bisect_right(ks, d)
        ks = ks[max(0, i - n):i] if n else ks[:i]
        return [s[k] for k in ks], ks

    def fred_at(self, key, d):
        """The latest value that had been PUBLISHED by date d (observation date + lag)."""
        from datetime import date, timedelta
        cut = (date.fromisoformat(d) - timedelta(days=LAG.get(key, 7))).isoformat()
        vals = [(x, v) for x, v in self.fred.get(key, []) if x <= cut and v is not None]
        return vals[-1] if vals and not _too_old(vals[-1][0], d, MAX_AGE.get(key, 35)) else None


def _too_old(seen, d, days):
    from datetime import date
    return (date.fromisoformat(d) - date.fromisoformat(seen)).days > days


def _vol(c, n=20):
    rets = [math.log(c[i] / c[i - 1]) for i in range(len(c) - n, len(c))]
    return pstdev(rets) * math.sqrt(252)


def measure(D: Data, d):
    out = {"as_of": d}
    c, ks = D.upto("SPY", d, 400)
    if len(c) < 260:
        return dict(out, note="not enough history")
    out["data_through"] = ks[-1]
    s200 = sum(c[-200:]) / 200
    s200_20 = sum(c[-220:-20]) / 200
    out["trend"] = {"spy_vs_200d": r(c[-1] / s200 - 1), "200d_slope_20d": r(s200 / s200_20 - 1), "ret_63d": r(c[-1] / c[-64] - 1),
                    "drawdown_252d": r(c[-1] / max(c[-252:]) - 1)}
    vols = [_vol(c[:len(c) - k]) for k in range(0, 252, 5)]
    v = vols[0]
    out["volatility"] = {"realised_20d": r(v), "percentile_252d": r(sum(1 for x in vols if x <= v) / len(vols), 3)}
    vix, _ = D.upto("^VIX", d, 1)
    out["volatility"]["vix"] = r(vix[-1], 2) if vix else None
    tnx, _ = D.upto("^TNX", d, 64)
    irx, _ = D.upto("^IRX", d, 1)
    out["rates"] = {"ten_year": r(tnx[-1], 3) if tnx else None, "change_63d_pp": r(tnx[-1] - tnx[0], 3) if len(tnx) >= 60 else None,
                    "curve_10y_3m_pp": r(tnx[-1] - irx[-1], 3) if tnx and irx else None}
    # licensed series (ICE high-yield, Moody's Baa): only labels leave this function, never a value (public repo)
    out["credit"] = {}
    hb = D.hy_band_at(d) if hasattr(D, "hy_band_at") else None
    if hb:
        out["credit"].update(hy_band=hb[1], hy_widening=hb[2], hy_date=hb[0])
    baa, baa3 = D.credit_at("BAA10Y", d), D.credit_at("BAA10Y", d, 3)
    if baa:
        out["credit"].update(baa_label=baa_label(baa[1], baa[1] - baa3[1] if baa3 else None), baa_month=baa[0])
    else:
        lab = D.credit_label_at(d) if hasattr(D, "credit_label_at") else None
        if lab:
            out["credit"].update(baa_label=lab[1], baa_month=lab[0])
    a, _ = D.upto("VWEHX", d, 64)
    b, _ = D.upto("VFITX", d, 64)
    if len(a) >= 60 and len(b) >= 60:
        out["credit"]["hy_minus_treasuries_63d"] = r((a[-1] / a[0]) - (b[-1] / b[0]))
    nf = D.fred_at("NFCI", d)
    out["liquidity"] = {"nfci": nf[1] if nf else None, "nfci_date": nf[0] if nf else None}
    sa = D.fred_at("SAHM", d)
    out["recession"] = {"sahm": sa[1] if sa else None, "sahm_date": sa[0] if sa else None}
    rets, above, stress = [], 0, []
    for s in SECTORS:
        x, _ = D.upto(s, d, 260)
        if len(x) < 220:
            continue
        rets.append([x[i] / x[i - 1] - 1 for i in range(len(x) - 63, len(x))])
        above += x[-1] > sum(x[-200:]) / 200
        if x[-1] / max(x[-252:]) - 1 <= -0.20 and out["trend"]["drawdown_252d"] > -0.10:
            stress.append(s)
    cors = []
    for i in range(len(rets)):
        for j in range(i + 1, len(rets)):
            cors.append(_corr(rets[i], rets[j]))
    out["correlation"] = {"avg_pairwise_63d": r(sum(cors) / len(cors), 3) if cors else None, "funds": len(rets)}
    out["breadth"] = {"share_above_200d": r(above / len(rets), 3) if rets else None}
    dbc, _ = D.upto("DBC", d, 127)
    out["inflation"] = {"commodities_126d": r(dbc[-1] / dbc[0] - 1) if len(dbc) >= 120 else None}
    out["sector_stress"] = stress
    return out


def _shift(d, days):
    from datetime import date, timedelta
    return (date.fromisoformat(d) + timedelta(days=days)).isoformat()


def _corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else 0.0


def classify(m):
    """Documented thresholds -> labels, each with the rule that produced it."""
    if "trend" not in m:
        return {"labels": {}, "note": m.get("note")}
    t, v, rt, cr, lq = m["trend"], m["volatility"], m["rates"], m["credit"], m["liquidity"]
    L = {}
    L["trend"] = ("strong uptrend" if t["spy_vs_200d"] > 0.03 and t["200d_slope_20d"] > 0 else "downtrend" if t["spy_vs_200d"] < -0.03 and t["200d_slope_20d"] < 0
                  else "sideways / transition", "SPY vs 200-day average beyond +-3% with the average's slope agreeing")
    L["volatility"] = ("high" if v["percentile_252d"] > 0.8 else "low" if v["percentile_252d"] < 0.2 else "normal", "R1: 20-day vol percentile in 252 days")
    if rt["change_63d_pp"] is not None:
        L["rates"] = ("rising" if rt["change_63d_pp"] > 0.4 else "falling" if rt["change_63d_pp"] < -0.4 else "stable", "10-year yield change over 63 sessions beyond 0.4 pp")
    if cr.get("baa_spread") is not None:                                 # one consistent series since 1986 (Moody's Baa minus 10-year)
        L["credit"] = (baa_label(cr["baa_spread"], cr.get("baa_change_3m")), BAA_RULE)
    elif cr.get("baa_label"):                                            # derived label (Moody's values are licensed: never saved)
        L["credit"] = (cr["baa_label"], BAA_RULE)
    elif cr.get("hy_band"):                                              # ICE high-yield spread: derived weekly band (tools/macro.py)
        L["credit"] = ("stressed" if cr["hy_band"] == "above 6" else "widening" if cr.get("hy_widening") else "calm", "HY spread above 6, or up 1 pp in 13 weeks")
    elif cr.get("hy_minus_treasuries_63d") is not None:                 # the FRED spread in the repo starts Dec 2023: long-history proxy
        x = cr["hy_minus_treasuries_63d"]
        L["credit"] = ("stressed" if x < -0.08 else "widening" if x < -0.03 else "calm",
                       "proxy without a credit series (before Dec 2023, or while they are paused): high-yield fund minus Treasuries over 63 sessions below -3% (widening) or -8% (stressed)")
    if lq.get("nfci") is not None:
        L["liquidity"] = ("tight" if lq["nfci"] > 0 else "loose", "NFCI above 0 = tighter than average")
    c = m["correlation"]["avg_pairwise_63d"]
    if c is not None:
        L["correlation"] = ("high" if c > 0.75 else "low" if c < 0.45 else "normal", "average pairwise 63-day correlation of ten sector funds")
    infl = m["inflation"]["commodities_126d"]
    if infl is not None and rt["change_63d_pp"] is not None:
        L["inflation"] = ("inflation shock" if infl > 0.20 and rt["change_63d_pp"] > 0.4 else "no shock", "commodities +20% in 126 days with yields rising")
    if m["recession"]["sahm"] is not None:
        L["recession"] = ("triggered" if m["recession"]["sahm"] >= 0.5 else "not triggered", "Sahm rule >= 0.5")
    if m["sector_stress"]:
        L["sector stress"] = (", ".join(m["sector_stress"]), "a sector fund 20% below its 252-day high while SPY is within 10% of its high")
    return {"labels": {k: v[0] for k, v in L.items()}, "rules": {k: v[1] for k, v in L.items()}}


def change_points(D: Data, d, years=6, max_cp=4):
    """Binary segmentation of weekly log realised volatility (mean shifts), BIC penalty; data up to d only."""
    c, ks = D.upto("SPY", d, 252 * years + 30)
    if len(c) < 300:
        return []
    weeks, wk = [], []
    for i in range(25, len(c), 5):
        weeks.append(math.log(max(_vol(c[:i + 1]), 1e-4)))
        wk.append(ks[i])
    x = weeks
    n = len(x)
    var = pstdev(x) ** 2 or 1e-9
    pen = 2 * math.log(n) * var

    def cost(a, b):
        seg = x[a:b]
        mu = sum(seg) / len(seg)
        return sum((v - mu) ** 2 for v in seg)

    segs, cps = [(0, n)], []
    for _ in range(max_cp):
        best = None
        for a, b in segs:
            if b - a < 16:
                continue
            base = cost(a, b)
            for k in range(a + 8, b - 8):
                gain = base - cost(a, k) - cost(k, b)
                if best is None or gain > best[0]:
                    best = (gain, k, a, b)
        if not best or best[0] < pen:
            break
        _, k, a, b = best
        segs.remove((a, b))
        segs += [(a, k), (k, b)]
        cps.append(k)
    out = []
    for k in sorted(cps):
        before = sum(x[max(0, k - 26):k]) / len(x[max(0, k - 26):k])
        after = sum(x[k:k + 26]) / len(x[k:k + 26])
        out.append({"week_of": wk[k], "vol_before": r(math.exp(before), 3), "vol_after": r(math.exp(after), 3)})
    return out


def analogues(D: Data, d, k=3):
    """Nearest past month-ends (at least a year before d) in standardized measurement space, with what followed them
    (63-session SPY return), all known by d."""
    feats = lambda m: [m["trend"]["spy_vs_200d"], m["trend"]["ret_63d"], m["volatility"]["realised_20d"], m["volatility"]["percentile_252d"],  # noqa: E731
                       m["correlation"]["avg_pairwise_63d"] or 0, m["breadth"]["share_above_200d"] or 0]
    cur = measure(D, d)
    if "trend" not in cur:
        return []
    ends = sorted({x[:7] for x in D.dates if "2000-01" <= x[:7] <= _shift(d, -400)[:7]})
    cands = []
    for mth in ends:
        last = [x for x in D.dates if x[:7] == mth][-1]
        m = measure(D, last)
        if "trend" in m:
            cands.append((last, feats(m)))
    X = [f for _, f in cands]
    mu = [sum(c) / len(c) for c in zip(*X)]
    sd = [pstdev(c) or 1 for c in zip(*X)]
    z = lambda f: [(a - b) / s for a, b, s in zip(f, mu, sd)]  # noqa: E731
    zc = z(feats(cur))
    scored = sorted(((math.sqrt(sum((a - b) ** 2 for a, b in zip(z(f), zc))), dte) for dte, f in cands))[:k]
    out = []
    for dist, dte in scored:
        c, ks = D.upto("SPY", _shift(dte, 100))
        i = ks.index(dte)
        fwd = c[i + 63] / c[i] - 1 if i + 63 < len(c) and ks[i + 63] <= d else None
        out.append({"date": dte, "distance": r(dist, 2), "spy_next_63_sessions": r(fwd)})
    return out


def sensitivity(D: Data, through=None):
    """Monthly returns of the bots' strategies (their own backtest engine) and asset proxies, grouped by the regime known at
    the end of the previous month. Descriptive: differences are reported with t statistics, not acted on."""
    from bot import backtest as BT, data as BD, strategies as ST
    s = BD.build_series()
    series = {}
    for name in ("CORE", "SPY", "60/40", "GEM"):
        try:
            res = BT.run(s, ST.by_name(name), start="1997-06-01")
            series[f"{name} (bot engine)"] = dict(res.monthly())
        except Exception as e:  # noqa: BLE001
            series[f"{name} (bot engine)"] = {"error": f"{type(e).__name__}: {e}"}
    for sym, label in (("VUSTX", "long Treasuries (duration)"), ("VWEHX", "high-yield bonds (liquidity / credit)")):
        p = D.px.get(sym, {})
        mo = {}
        for k in sorted(p):
            mo[k[:7]] = p[k]
        ks = sorted(mo)
        series[label] = {b: mo[b] / mo[a] - 1 for a, b in zip(ks, ks[1:])}
    months = sorted({m for v in series.values() if "error" not in v for m in v})
    months = [m for m in months if "1998-01" <= m <= (through or "2026-11")]
    lab = {}
    for m in months:
        prev = [x for x in D.dates if x[:7] < m]
        if not prev:
            continue
        cl = classify(measure(D, prev[-1]))["labels"]
        lab[m] = cl
    out = {}
    for name, ser in series.items():
        if "error" in ser:
            out[name] = {"error": ser["error"]}
            continue
        res = {}
        for dim in ("trend", "volatility", "rates", "credit"):
            groups = defaultdict(list)
            for m, cl in lab.items():
                if m in ser and dim in cl:
                    groups[cl[dim]].append(ser[m])
            res[dim] = {g: {"months": len(v), "mean_monthly": r(sum(v) / len(v)), "t": r((sum(v) / len(v)) / (pstdev(v) / math.sqrt(len(v))), 2) if len(v) > 2 and pstdev(v) else None}
                        for g, v in sorted(groups.items())}
        out[name] = res
    return {"months": len(lab), "first": months[0] if months else None, "last": months[-1] if months else None, "by_strategy": out,
            "rule": "each month's return is grouped by the regime measured at the previous month-end (no look-ahead)"}


def assess(d=None, with_sensitivity=False, D=None):
    D = D or Data()
    d = d or D.dates[-1]
    m = measure(D, d)
    cl = classify(m)
    cp = change_points(D, d)
    an = analogues(D, d)
    unc = []
    if m.get("data_through") and m["data_through"] < d:
        unc.append(f"SPY data ends {m['data_through']}")
    lbl = cl["labels"]
    if "liquidity" not in lbl:
        unc.append("liquidity is not classified: the Chicago Fed index is not being refreshed (tools/macro.py)")
    if lbl.get("trend") == "sideways / transition":
        unc.append("trend is between thresholds: a small move changes the label")
    if m["volatility"]["percentile_252d"] and 0.7 < m["volatility"]["percentile_252d"] <= 0.8:
        unc.append("volatility percentile close to the high threshold")
    vuln = []
    held = [p["symbol"] for p in jread(ROOT / "state" / "alpaca_snapshot.json").get("positions", [])]
    if "VNQ" in held and lbl.get("rates") == "rising":
        vuln.append("VNQ (real estate) held while 10-year yields rise")
    if "PDBC" in held and lbl.get("inflation") == "no shock" and (m["inflation"]["commodities_126d"] or 0) < -0.1:
        vuln.append("PDBC (commodities) held while commodities fall")
    change = []
    if lbl.get("trend") == "downtrend":
        change.append(f"SPY back above its 200-day average by 3% ({m['trend']['spy_vs_200d']:+.1%} now) with the average rising")
    if lbl.get("volatility") == "high":
        change.append("20-day volatility below the 80th percentile of the last year")
    res = {"timestamp": now(), "as_of": d, "measurements": m, "classification": cl, "change_points": cp, "analogues": an, "uncertainty": unc,
           "portfolio_vulnerabilities": vuln or ["none flagged by the documented rules"], "what_would_change_it": change,
           "sources": ["data/history.csv (SPY, Yahoo)", "data/universe.csv (VIX, ^TNX, ^IRX, sector funds, VWEHX, VFITX, DBC)",
                       "state/macro.json (SAHM from BLS; NFCI and the BAMLH0A0HYM2 bands paused since Dec 2026 and unused once 5 weeks old) with publication lags",
                       "state/titan/credit_history.json: derived labels of Moody's Baa minus 10-year monthly averages (paused after Nov 2026; then the fund proxy)"],
           "method": "documented thresholds per dimension; change points by binary segmentation; analogues by nearest month-ends; no fitted switching model"}
    if with_sensitivity:
        res["strategy_sensitivity"] = sensitivity(D)
    return res
