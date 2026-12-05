"""Risk engine: synchronized returns, covariance, risk contributions, VaR/ES, drawdowns, correlations,
clusters and factor exposures. Historical measurements only; nothing here is a forecast."""
from __future__ import annotations

import math
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from . import data as D

TD = 252
MKT = "SPY"
SECTOR_FUNDS = ["FSPTX", "FSELX", "VGENX", "VGHCX", "FSRBX", "FSUTX", "FSCPX", "FDFAX", "FSDPX", "VGPMX"]
CASHLIKE_VOL = 0.02   # annual vol below this = cash-like (T-bills, cash)
REPAIR_DISTRIBUTIONS = True   # FB46: use the proxy's return on days a fund's adjusted price missed a distribution


class MissingData(Exception):
    pass


def ledoit_wolf_corr(X: np.ndarray) -> (np.ndarray, float):
    """Ledoit-Wolf (2004) shrinkage of the correlation matrix toward the identity, on standardized returns.
    Keeps every asset's own variance exactly; only pulls noisy correlations toward zero."""
    n, p = X.shape
    Z = (X - X.mean(0)) / X.std(0)
    S = Z.T @ Z / n
    F = np.eye(p) * np.trace(S) / p
    d2 = ((S - F) ** 2).sum()
    b2 = sum(((np.outer(z, z) - S) ** 2).sum() for z in Z) / n ** 2
    k = 0.0 if d2 == 0 else min(b2, d2) / d2
    R = k * F + (1 - k) * S
    dg = np.sqrt(np.diag(R))
    return R / np.outer(dg, dg), float(k)


def drawdown(levels: pd.Series) -> dict:
    peak = levels.cummax()
    dd = levels / peak - 1
    t = dd.idxmin()
    p = levels[:t].idxmax()
    rec = levels[t:][levels[t:] >= levels[p]]
    return {"max_drawdown": float(dd.min()), "peak": p.strftime("%Y-%m-%d"), "trough": t.strftime("%Y-%m-%d"),
            "recovered": rec.index[0].strftime("%Y-%m-%d") if len(rec) else None}


def market_episodes(min_fall: float = 0.19) -> List[dict]:
    """S&P 500 (SPY total return) falls of at least `min_fall` from a high, peak to trough."""
    s = D.prices([MKT])[MKT].dropna()
    out, peak_d, peak_v, trough_d, trough_v, in_dd = [], s.index[0], s.iloc[0], None, None, False
    for d, v in s.items():
        if v >= peak_v:
            if in_dd and trough_v / peak_v - 1 <= -min_fall:
                out.append({"peak": peak_d, "trough": trough_d, "fall": trough_v / peak_v - 1})
            peak_d, peak_v, trough_d, trough_v, in_dd = d, v, d, v, False
        else:
            in_dd = True
            if v < trough_v:
                trough_d, trough_v = d, v
    if in_dd and trough_v / peak_v - 1 <= -min_fall:
        out.append({"peak": peak_d, "trough": trough_d, "fall": trough_v / peak_v - 1, "ongoing": True})
    return out


class Model:
    """Everything measured for one portfolio. Raises MissingData instead of guessing."""

    def __init__(self, port: D.Portfolio, lookback_years: float = 10.0, end: Optional[str] = None,
                 min_obs: int = 500):
        errs = port.validate()
        if errs:
            raise ValueError("portfolio rejected: " + "; ".join(errs))
        self.port = port
        self.w = port.weights
        self.names = list(self.w)
        self.series, self.proxies = {}, []
        missing = []
        avail = set(D.available())
        for t in self.names:
            if t == D.CASH:
                continue
            s, note = D.resolve(t)
            if s not in avail:
                missing.append(t)
            self.series[t] = s
            if note:
                self.proxies.append(note)
        # a fund with its own (shorter) price file is spliced: its own returns where they exist, the proxy's elsewhere
        self.own = {t: t.upper() for t in self.series if t.upper() in D.PROXIES and t.upper() in avail}
        if missing:
            raise MissingData("no price history for " + ", ".join(missing) +
                              ". Give a fund that tracks the same thing (a proxy) or leave the analysis refused.")
        syms = sorted(set(self.series.values()) | {MKT})
        P = D.prices(syms).dropna(how="all")      # drop calendar days on which none of these trade
        end_ts = pd.Timestamp(end) if end else P.dropna().index[-1]
        P = P[P.index <= end_ts]
        full = P.dropna()
        if len(full) < min_obs:
            raise MissingData(f"only {len(full)} days where every holding has a price (need {min_obs})")
        start_ts = end_ts - pd.DateOffset(years=lookback_years)
        win = P[P.index > start_ts]
        sync = win.dropna()
        self.window = {"from": sync.index[0].strftime("%Y-%m-%d"), "to": sync.index[-1].strftime("%Y-%m-%d"),
                       "days": int(len(sync) - 1), "dropped_unsynchronized_days": int(len(win) - len(sync)),
                       "requested_years": lookback_years}
        if len(sync) < min_obs:
            raise MissingData(f"only {len(sync)} synchronized days in the lookback window (need {min_obs})")
        self.full_history = {"from": full.index[0].strftime("%Y-%m-%d"), "to": full.index[-1].strftime("%Y-%m-%d")}

        OWN = D.prices(sorted(set(self.own.values()))).reindex(P.index) if self.own else None
        self.replaced = {}

        def by_holding(px: pd.DataFrame) -> pd.DataFrame:
            r = px.pct_change().iloc[1:]
            out = pd.DataFrame({t: (r[s] if t != D.CASH else 0.0) for t, s in self.series.items()}, index=r.index)
            if OWN is not None:
                o = OWN.reindex(px.index).pct_change(fill_method=None).iloc[1:]
                for t, s in self.own.items():
                    # a day where the fund departs from its tracking proxy by more than 10 points is almost always a
                    # distribution the provider has not put into the adjusted price yet: use the proxy's return there
                    bad = ((o[s] - out[t]).abs() > 0.10) & REPAIR_DISTRIBUTIONS
                    self.replaced.setdefault(t, sorted(set(self.replaced.get(t, [])) | {d.strftime("%Y-%m-%d") for d in o.index[bad]}))
                    out[t] = o[s].where(o[s].notna() & ~bad, out[t])
            if D.CASH in self.w:
                out[D.CASH] = 0.0
            return out[self.names], r[MKT]

        self.R, self.m = by_holding(sync)
        self.Rfull, self.mfull = by_holding(full)
        wk = sync.resample("W-FRI").last().dropna()
        self.RW, self.mW = by_holding(wk)
        self.wvec = np.array([self.w[t] for t in self.names])
        self.splices = {}
        for t, s in self.own.items():
            own = OWN[s].dropna()
            both = pd.concat([own.pct_change(), P[self.series[t]].reindex(own.index).pct_change()], axis=1).dropna()
            both.columns = ["own", "proxy"]
            both = both[(both["own"] - both["proxy"]).abs() <= 0.10]      # distribution misses excluded from tracking stats
            d = both["own"] - both["proxy"]
            self.splices[t] = {"own_from": own.index[0].strftime("%Y-%m-%d"), "own_to": own.index[-1].strftime("%Y-%m-%d"),
                               "proxy": self.series[t], "overlap_days": int(len(both)),
                               "overlap_corr": float(both["own"].corr(both["proxy"])),
                               "tracking_error": float(d.std() * math.sqrt(TD)), "yearly_gap": float(d.mean() * TD)}
            self.proxies = [x for x in self.proxies if not x.startswith(t + " ")]
            sp = self.splices[t]
            sp["replaced_days"] = self.replaced.get(t, [])
            self.proxies.append(f"{t}: own prices {sp['own_from']} to {sp['own_to']}, {sp['proxy']} before that "
                                f"(daily correlation over the overlap {sp['overlap_corr']:.2f}, tracking error {sp['tracking_error']:.1%} a year)"
                                + (f"; {sp['proxy']}'s return used on {', '.join(sp['replaced_days'])} where the fund's adjusted price "
                                   "missed a distribution" if sp["replaced_days"] else ""))
        self.sources = D.source_note(sorted(set(self.series.values()) | {MKT}))
        self._stats()

    # ---------------------------------------------------------------- core statistics
    def _stats(self):
        R, w = self.R.values, self.wvec
        vol = R.std(0, ddof=1) * math.sqrt(TD)
        self.vol = pd.Series(vol, self.names)
        # Measurement of the current portfolio uses the sample covariance (it reproduces the realized
        # portfolio series exactly). The shrunk version (risky assets only) is for the optimizers.
        self.cov_sample = self.R.cov() * TD
        self.cov = self.cov_sample
        risky = vol >= CASHLIKE_VOL
        C = self.R.corr().fillna(0).values.copy()
        np.fill_diagonal(C, 1.0)
        self.shrinkage = 0.0
        if risky.sum() >= 2:
            Rc, k = ledoit_wolf_corr(R[:, risky])
            idx = np.where(risky)[0]
            C[np.ix_(idx, idx)] = Rc
            self.shrinkage = k
        C[vol <= 1e-12, :] = 0
        C[:, vol <= 1e-12] = 0
        self.corr_shrunk = pd.DataFrame(C, self.names, self.names)
        self.cov_shrunk = pd.DataFrame(C * np.outer(vol, vol), self.names, self.names)
        S = self.cov.values
        self.port_vol = float(math.sqrt(max(w @ S @ w, 0)))
        rp = self.R.values @ w
        self.rp = pd.Series(rp, self.R.index)
        self.port_vol_series = float(self.rp.std(ddof=1) * math.sqrt(TD))
        self.port_vol_shrunk = float(math.sqrt(max(w @ self.cov_shrunk.values @ w, 0)))
        mv = self.m.var(ddof=1)
        self.beta = pd.Series([np.cov(self.R[t], self.m, ddof=1)[0, 1] / mv for t in self.names], self.names)
        self.port_beta = float(self.beta.values @ w)
        self.mkt_vol = float(self.m.std(ddof=1) * math.sqrt(TD))
        down = self.m < 0
        dv = self.m[down].var(ddof=1)
        self.beta_down = pd.Series([np.cov(self.R[t][down], self.m[down], ddof=1)[0, 1] / dv for t in self.names], self.names)
        # stress: SPY more than 10% below its trailing one-year high
        lv = (1 + self.mfull).cumprod()
        ddm = (lv / lv.rolling(TD, min_periods=20).max() - 1).reindex(self.R.index)
        self.stress_days = ddm < -0.10
        self.calm_days = ddm > -0.05
        sd = self.stress_days
        self.beta_stress = pd.Series(
            [np.cov(self.R[t][sd], self.m[sd], ddof=1)[0, 1] / self.m[sd].var(ddof=1) if sd.sum() > 30 else np.nan
             for t in self.names], self.names)
        # risk contributions (Euler): sum to portfolio vol
        mrc = S @ w / self.port_vol if self.port_vol > 0 else np.zeros_like(w)
        self.mcr = pd.Series(mrc, self.names)
        self.rc = pd.Series(w * mrc, self.names)
        self.rc_pct = self.rc / self.port_vol if self.port_vol > 0 else self.rc * 0

    def var_es(self, value: Optional[float] = None) -> dict:
        rp = self.rp
        out = {}
        for h, lab in ((1, "1 day"), (21, "21 days (about a month)")):
            x = rp if h == 1 else np.log1p(rp).rolling(h).sum().dropna().pipe(np.expm1)
            for a in (0.95, 0.99):
                q = float(np.quantile(x, 1 - a))
                es = float(x[x <= q].mean())
                out[f"{lab} {int(a*100)}%"] = {"VaR": -q, "ES": -es,
                                               "VaR_$": -q * value if value else None, "ES_$": -es * value if value else None}
        sd = self.port_vol / math.sqrt(TD)
        out["parametric normal 1 day 95%"] = {"VaR": 1.6449 * sd, "ES": sd * math.exp(-1.6449 ** 2 / 2) / (0.05 * math.sqrt(2 * math.pi))}
        out["parametric normal 1 day 99%"] = {"VaR": 2.3263 * sd, "ES": sd * math.exp(-2.3263 ** 2 / 2) / (0.01 * math.sqrt(2 * math.pi))}
        return out

    def history(self) -> dict:
        """Constant weights, rebalanced daily, over the longest common history. Historical, not a forecast."""
        rp = pd.Series(self.Rfull.values @ self.wvec, self.Rfull.index)
        lv = (1 + rp).cumprod()
        yrs = len(rp) / TD
        irx = D.prices(["^IRX"])["^IRX"].reindex(rp.index).ffill() / 100 / TD
        ex = rp - irx.fillna(0)
        dd_win = drawdown((1 + self.rp).cumprod())
        return {"from": self.full_history["from"], "to": self.full_history["to"], "years": round(yrs, 1),
                "cagr": float(lv.iloc[-1] ** (1 / yrs) - 1), "vol": float(rp.std() * math.sqrt(TD)),
                "sharpe_historical": float(ex.mean() / ex.std() * math.sqrt(TD)) if ex.std() > 0 else None,
                "downside_dev": float(math.sqrt((np.minimum(rp, 0) ** 2).mean()) * math.sqrt(TD)),
                "full": drawdown(lv), "window": dd_win,
                "note": "constant weights rebalanced daily; risk-free = 13-week T-bill (^IRX); a record of the past, not a forecast"}

    # ---------------------------------------------------------------- correlations
    def risky(self) -> List[str]:
        return [t for t in self.names if self.vol[t] >= CASHLIKE_VOL]

    def correlations(self) -> dict:
        rk = self.risky()
        R = self.R[rk]
        down = self.m <= self.m.quantile(0.10)
        res = {"names": rk, "full": R.corr(), "shrunk": self.corr_shrunk.loc[rk, rk],
               "downside": R[down].corr(), "stress": R[self.stress_days].corr() if self.stress_days.sum() > 60 else None,
               "calm": R[self.calm_days].corr(), "n_down": int(down.sum()), "n_stress": int(self.stress_days.sum()),
               "n_calm": int(self.calm_days.sum())}
        roll = {}
        for i, a in enumerate(rk):
            for b in rk[i + 1:]:
                rc = R[a].rolling(63).corr(R[b]).dropna()
                roll[f"{a}/{b}"] = {"min": float(rc.min()), "max": float(rc.max()), "last": float(rc.iloc[-1]),
                                    "full": float(res["full"].loc[a, b]), "downside": float(res["downside"].loc[a, b]),
                                    "stress": float(res["stress"].loc[a, b]) if res["stress"] is not None else None}
        res["pairs"] = roll
        # correlation with the market in calm vs stress
        res["with_market"] = {t: {"full": float(self.R[t].corr(self.m)),
                                  "down_days": float(self.R[t][down].corr(self.m[down])),
                                  "stress": float(self.R[t][self.stress_days].corr(self.m[self.stress_days]))
                                  if self.stress_days.sum() > 60 else None} for t in rk}
        return res

    def clusters(self, threshold: float = 0.6) -> List[dict]:
        rk = self.risky()
        C = self.R[rk].corr().values
        groups = [[i] for i in range(len(rk))]

        def link(a, b):
            return float(np.mean([C[i, j] for i in a for j in b]))
        while len(groups) > 1:
            best, pair = -2, None
            for i in range(len(groups)):
                for j in range(i + 1, len(groups)):
                    l = link(groups[i], groups[j])
                    if l > best:
                        best, pair = l, (i, j)
            if best < threshold:
                break
            i, j = pair
            groups[i] = groups[i] + groups[j]
            del groups[j]
        out = []
        for g in groups:
            mem = [rk[i] for i in g]
            avg = float(np.mean([C[i, j] for i in g for j in g if i < j])) if len(g) > 1 else 1.0
            out.append({"members": mem, "avg_corr": avg, "weight": float(sum(self.w[t] for t in mem)),
                        "risk_share": float(self.rc_pct[mem].sum())})
        cash = [t for t in self.names if t not in rk]
        if cash:
            out.append({"members": cash, "avg_corr": None, "weight": float(sum(self.w[t] for t in cash)),
                        "risk_share": float(self.rc_pct[cash].sum()), "cash_like": True})
        return sorted(out, key=lambda c: -c["risk_share"])

    def vol_regimes(self) -> List[dict]:
        vix = D.prices(["^VIX"])["^VIX"].shift(1).reindex(self.R.index)
        out = []
        rk = self.risky()
        for lab, lo, hi in (("calm (VIX < 15)", 0, 15), ("normal (VIX 15-25)", 15, 25), ("stressed (VIX > 25)", 25, 1e9)):
            mask = (vix >= lo) & (vix < hi)
            n = int(mask.sum())
            if n < 20:
                out.append({"regime": lab, "days": n})
                continue
            c = self.R[rk][mask].corr().values
            off = c[np.triu_indices(len(rk), 1)] if len(rk) > 1 else np.array([np.nan])
            out.append({"regime": lab, "days": n, "port_vol": float(self.rp[mask].std() * math.sqrt(TD)),
                        "mkt_vol": float(self.m[mask].std() * math.sqrt(TD)),
                        "avg_pair_corr": float(np.nanmean(off)) if len(rk) > 1 else None})
        return out

    # ---------------------------------------------------------------- exposures
    def concentration(self) -> dict:
        w = pd.Series(self.w)
        hhi = float((w ** 2).sum())
        rcs = self.rc_pct.clip(lower=0)
        hhi_r = float((rcs ** 2).sum()) if rcs.sum() > 0 else float("nan")
        groups = {}
        for key in ("asset_class", "sector", "region", "currency", "size", "style"):
            agg: Dict[str, float] = {}
            for t, wt in self.w.items():
                k = D.classify(t)[key]
                agg[k] = agg.get(k, 0) + wt
            groups[key] = dict(sorted(agg.items(), key=lambda kv: -kv[1]))
        top = w.sort_values(ascending=False)
        return {"hhi": hhi, "effective_n": 1 / hhi, "hhi_risk": hhi_r, "effective_n_risk": 1 / hhi_r if hhi_r else None,
                "largest": [(t, float(x)) for t, x in top.items()], "groups": groups,
                "diversification_ratio": float((self.wvec * self.vol.values).sum() / self.port_vol) if self.port_vol else None}

    def factor_frame(self) -> pd.DataFrame:
        need = [MKT, "FSPTX", "FSELX", "VIGRX", "VIVAX", "NAESX", "VFINX", "VWEHX", "VFITX", "DBC", "^TNX", "DX-Y.NYB"] + SECTOR_FUNDS
        P = D.prices(sorted(set(need)))
        P = P[(P.index >= self.R.index[0] - pd.Timedelta(days=400)) & (P.index <= self.R.index[-1])]
        W = P.resample("W-FRI").last()
        r = W.pct_change()
        F = pd.DataFrame({
            "Market (SPY)": r[MKT],
            "Tech vs market": r["FSPTX"] - r[MKT],
            "Semis vs tech": r["FSELX"] - r["FSPTX"],
            "Growth vs value": r["VIGRX"] - r["VIVAX"],
            "Small vs large": r["NAESX"] - r["VFINX"],
            "Rates (+1pp 10y yield)": W["^TNX"].diff(),
            "Credit (HY vs Treasuries)": r["VWEHX"] - r["VFITX"],
            "Commodities (DBC)": r["DBC"],
            "US dollar (DXY)": r["DX-Y.NYB"],
        })
        M = P[SECTOR_FUNDS].resample("ME").last()
        mom = M.shift(1) / M.shift(12) - 1             # 12-1 month momentum, known at month end
        ls = pd.Series(np.nan, index=r.index)
        for d in r.index:
            prev = mom[mom.index < d - pd.Timedelta(days=6)]
            if len(prev) == 0 or prev.iloc[-1].isna().sum() > 3:
                continue
            sig = prev.iloc[-1].dropna().sort_values()
            ls[d] = r.loc[d, sig.index[-3:]].mean() - r.loc[d, sig.index[:3]].mean()
        F["Sector momentum (top 3 - bottom 3)"] = ls
        return F

    def factors(self) -> dict:
        F = self.factor_frame()
        Y = self.RW.copy()
        Y["PORTFOLIO"] = self.RW.values @ self.wvec
        df = Y.join(F, how="inner").dropna()
        X = np.column_stack([np.ones(len(df)), df[F.columns].values])
        out = {"weeks": int(len(df)), "from": df.index[0].strftime("%Y-%m-%d"), "to": df.index[-1].strftime("%Y-%m-%d"),
               "factors": list(F.columns), "loadings": {}}
        XtX = np.linalg.inv(X.T @ X)
        for t in list(self.risky()) + ["PORTFOLIO"]:
            y = df[t].values
            b = XtX @ X.T @ y
            e = y - X @ b
            s2 = e @ e / (len(y) - X.shape[1])
            se = np.sqrt(np.diag(XtX) * s2)
            r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean())) if y.std() > 0 else float("nan")
            out["loadings"][t] = {"beta": dict(zip(F.columns, b[1:].round(4).tolist())),
                                  "t": dict(zip(F.columns, (b[1:] / se[1:]).round(2).tolist())), "r2": float(r2),
                                  "resid_vol": float(math.sqrt(s2 * 52))}
        return out

    def liquidity(self, value: Optional[float]) -> dict:
        rows, tot_n, tot_s = [], 0.0, 0.0
        for t, wt in self.w.items():
            c = D.classify(t)
            hs = D.HALF_SPREAD_BPS.get(c["liquidity"], 10.0) / 1e4
            disc = D.STRESS_NAV_DISCOUNT.get(c["asset_class"], 0.0)
            n, s = wt * hs, wt * (hs * D.STRESS_SPREAD_MULT + disc)
            tot_n, tot_s = tot_n + n, tot_s + s
            rows.append({"ticker": t, "tier": c["liquidity"], "normal_cost": n, "stress_cost": s})
        return {"rows": rows, "normal_cost": tot_n, "stress_cost": tot_s,
                "normal_$": tot_n * value if value else None, "stress_$": tot_s * value if value else None,
                "note": "cost to sell everything once; half-spreads and stress discounts are assumptions (no bid/ask data in the repo)"}
