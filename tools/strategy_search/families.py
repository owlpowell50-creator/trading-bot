"""Strategy families for the search. Each trial = (family, name, weights decided at month end).
Every grid here is counted as trials, whatever it returns. Research only."""
from __future__ import annotations

import numpy as np
import pandas as pd


# ------------------------------------------------------------------ helpers (all use data up to and including month t)
def cum(ret: pd.DataFrame, L: int, skip: int = 0) -> pd.DataFrame:
    """Return over months t-skip-L+1 .. t-skip; NaN if any month is missing."""
    lr = np.log1p(ret)
    return np.expm1(lr.rolling(L, min_periods=L).sum().shift(skip))


def blend_mom(ret: pd.DataFrame, Ls=(3, 6, 12)) -> pd.DataFrame:
    return sum(cum(ret, L) for L in Ls) / len(Ls)


def vol(ret: pd.DataFrame, L: int) -> pd.DataFrame:
    return ret.rolling(L, min_periods=L).std()


def price_index(ret: pd.DataFrame) -> pd.DataFrame:
    return (1 + ret.fillna(0)).cumprod().where(ret.notna().cumsum() > 0)


def sma_above(ret: pd.DataFrame, L: int) -> pd.DataFrame:
    p = price_index(ret)
    return (p > p.rolling(L, min_periods=L).mean()).where(p.rolling(L, min_periods=L).mean().notna())


def top_k(score: pd.DataFrame, k: int, ascending: bool = False, absolute: pd.DataFrame | None = None,
          weights: pd.DataFrame | None = None) -> pd.DataFrame:
    """Equal (or given) weights in the k best-scored columns. absolute: boolean frame; a pick failing it goes to cash."""
    r = score.rank(axis=1, ascending=ascending, method="first")
    sel = (r <= k) & score.notna()
    if absolute is not None:
        sel = sel & absolute.reindex_like(sel).fillna(False).astype(bool)
    if weights is None:
        w = sel.astype(float) / k
    else:
        raw = weights.where(sel, 0.0).fillna(0.0)
        tot = weights.where(r <= k).sum(axis=1)
        w = raw.div(tot.replace(0, np.nan), axis=0).fillna(0.0)
        # if some picks failed the absolute filter their share stays in cash
    return w


def single(idx, col: str, on: pd.Series | None = None, alt: str | None = None) -> pd.DataFrame:
    s = pd.Series(1.0, index=idx) if on is None else on.astype(float)
    w = pd.DataFrame({col: s})
    if alt is not None:
        w[alt] = 1.0 - s
    return w.fillna(0.0)


def vol_target(base: pd.DataFrame, ret: pd.DataFrame, target: float, L: int, cap: float) -> pd.DataFrame:
    port = (base.shift(1).reindex(ret.index).fillna(0) * ret.reindex(columns=base.columns).fillna(0)).sum(axis=1)
    v = port.rolling(L, min_periods=L).std() * np.sqrt(12)
    scale = (target / v).clip(upper=cap)
    return base.mul(scale, axis=0).dropna(how="all")


# ------------------------------------------------------------------ set A: long US history
def set_a(P: dict) -> list:
    R = P["ret"]
    idx = R.index
    inds, sv, sm = P["inds"], P["sv"], P["sm"]
    T = []
    add = lambda fam, name, w: T.append((fam, name, w))  # noqa: E731
    assets = ["MKT"] + inds + sv + sm
    for a in assets:
        add("buy-hold", f"hold {a}", single(idx, a))
    add("buy-hold", "equal-weight 12 industries", pd.DataFrame(1 / 12, index=idx, columns=inds))
    for L in (3, 4, 5, 6, 8, 10, 12):
        add("market trend", f"MKT above {L}m average else cash", single(idx, "MKT", sma_above(R[["MKT"]], L)["MKT"]))
    for L in (1, 3, 6, 9, 12):
        add("market trend", f"MKT {L}m return above cash else cash",
            single(idx, "MKT", (cum(R[["MKT"]], L)["MKT"] > cum(R[["CASH"]], L)["CASH"])))
    I = R[inds]
    for L in (1, 3, 6, 9, 12):
        for skip in (0, 1):
            if L == 1 and skip == 1:
                continue
            sc = cum(I, L, skip)
            for k in (1, 2, 3, 4, 6):
                for ab in (False, True):
                    absf = sc.gt(cum(R[["CASH"]], L, skip)["CASH"], axis=0) if ab else None
                    add("industry momentum", f"top {k} industries by {L}m return skip {skip}{' abs' if ab else ''}",
                        top_k(sc, k, absolute=absf))
    for L in (12, 36):
        for k in (3, 4, 6):
            add("industry low vol", f"lowest-vol {k} industries ({L}m)", top_k(vol(I, L), k, ascending=True))
    for L in (1, 36, 60):
        for k in (2, 3, 4, 6):
            sc = cum(I, L, 1 if L > 1 else 0)
            add("industry reversal", f"bottom {k} industries by {L}m return", top_k(sc, k, ascending=True))
    S = R[sv + sm]
    for L in (3, 6, 12):
        for k in (1, 2, 3, 5):
            for ab in (False, True):
                sc = cum(S, L, 1 if L == 12 else 0)
                absf = sc.gt(cum(R[["CASH"]], L)["CASH"], axis=0) if ab else None
                add("style momentum", f"top {k} of 18 style portfolios by {L}m{' abs' if ab else ''}", top_k(sc, k, absolute=absf))
    nov_apr = pd.Series(idx.month.isin([10, 11, 12, 1, 2, 3]), index=idx)  # decided at end of Oct..Mar = held Nov..Apr
    for a in ("MKT", "S1V5", "S1V3"):
        add("seasonality", f"{a} Nov-Apr else cash", single(idx, a, nov_apr))
    jan = pd.Series(idx.month == 12, index=idx)
    add("seasonality", "small (S1V3) in January else MKT", pd.DataFrame({"S1V3": jan.astype(float), "MKT": 1 - jan.astype(float)}))
    for tgt in (0.10, 0.12, 0.15, 0.20):
        for L in (6, 12):
            for cap in (1.0, 1.5):
                add("vol target", f"MKT vol target {int(tgt*100)}% ({L}m) cap {cap}x",
                    vol_target(single(idx, "MKT"), R, tgt, L, cap))
    mkt_tr = sma_above(R[["MKT"]], 10)["MKT"]
    for a in assets:
        add("trend overlay", f"{a} while MKT above 10m average", single(idx, a, mkt_tr))
        add("trend overlay", f"{a} while own price above 10m average", single(idx, a, sma_above(R[[a]], 10)[a]))
    for f in ("Mom", "HML", "SMB"):
        for s in (0.5, 1.0):
            w = single(idx, "MKT")
            w[f"LS_{f}"] = s
            add("factor sleeve", f"MKT + {s}x {f} long-short", w)
    Fct = P["factors"]
    for L in (6, 12):
        sc = cum(Fct, L)
        w = (sc > 0).astype(float).where(sc.notna(), 0.0) / 3
        w.columns = [f"LS_{c}" for c in w.columns]
        w["MKT"] = 1.0
        add("factor momentum", f"MKT + factors with positive {L}m return", w)
    best_ind = top_k(cum(I, 12, 1), 3)
    for L in (6, 10, 12):
        tr = sma_above(R[["MKT"]], L)["MKT"].astype(float)
        add("combo", f"top 3 industries 12-1m while MKT above {L}m average", best_ind.mul(tr, axis=0))
        for a in ("S1V5", "S5M5", "S3M5", "S1M5"):
            add("combo", f"{a} while MKT above {L}m average", single(idx, a, sma_above(R[["MKT"]], L)["MKT"]))
    for lev in (1.25, 1.5, 2.0):
        for L in (10, 12):
            w = single(idx, "MKT", sma_above(R[["MKT"]], L)["MKT"]) * lev
            add("leverage", f"{lev}x MKT while above {L}m average", w)
        add("leverage", f"{lev}x MKT buy-hold", single(idx, "MKT") * lev)
    return T


# ------------------------------------------------------------------ set B: tradable funds
def set_b(P: dict) -> list:
    from .data import FUNDS_ASSET, FUNDS_SECTOR, FUNDS_STYLE
    R = P["ret"]
    idx = R.index
    D = P["daily"]
    T = []
    add = lambda fam, name, w: T.append((fam, name, w))  # noqa: E731

    def dsma(col, n):
        s = D[col]
        ma = s.rolling(n, min_periods=n).mean()
        sig = (s > ma).where(ma.notna())
        out = sig.resample("ME").last()
        out.index = out.index.to_period("M")
        return out.reindex(idx)

    def dvol(cols, n):
        v = np.log(D[cols]).diff().rolling(n, min_periods=int(n * 0.8)).std() * np.sqrt(252)
        v = v.resample("ME").last()
        v.index = v.index.to_period("M")
        return v.reindex(idx)

    funds = sorted(set(FUNDS_ASSET + FUNDS_SECTOR + FUNDS_STYLE))
    for a in funds:
        add("buy-hold", f"hold {a}", single(idx, a))
    mixes = {"60/40 VFINX/VUSTX": {"VFINX": .6, "VUSTX": .4}, "60/40 VFINX/VFITX": {"VFINX": .6, "VFITX": .4},
             "permanent portfolio": {"VFINX": .25, "VUSTX": .25, "VGPMX": .25, "CASH": .25},
             "40/30/15/15 stocks/long/mid/gold": {"VFINX": .3, "VUSTX": .4, "VFITX": .15, "VGPMX": .15},
             "global 4: US/intl/bonds/REIT": {"VFINX": .25, "VGTSX": .25, "VBMFX": .25, "VGSIX": .25},
             "80/20 VFINX/VUSTX": {"VFINX": .8, "VUSTX": .2}}
    for n, m in mixes.items():
        add("fixed mix", n, pd.DataFrame({k: v for k, v in m.items() if k != "CASH"}, index=idx))
    for cols in (["VFINX", "VUSTX"], ["VFINX", "VFITX"], ["VFINX", "VUSTX", "VGPMX", "VGSIX"], ["VFINX", "VGTSX", "VUSTX", "VWEHX"]):
        iv = 1 / dvol(cols, 63)
        add("fixed mix", f"inverse-vol {'/'.join(cols)}", iv.div(iv.sum(axis=1), axis=0))
    for n in (50, 100, 150, 200, 250):
        for alt in (None, "VFITX"):
            add("S&P trend", f"VFINX above {n}d average else {alt or 'cash'}", single(idx, "VFINX", dsma("VFINX", n), alt))
    for L in (3, 6, 9, 12):
        for bond in ("VFITX", "VBMFX", "VUSTX"):
            us, intl = cum(R[["VFINX"]], L)["VFINX"], cum(R[["VGTSX"]], L)["VGTSX"]
            cash = cum(R[["CASH"]], L)["CASH"]
            best_eq = np.where(us >= intl, "VFINX", "VGTSX")
            eq_ret = np.maximum(us, intl)
            w = pd.DataFrame(0.0, index=idx, columns=["VFINX", "VGTSX", bond])
            ok = pd.Series(eq_ret > cash, index=idx) & us.notna() & intl.notna()
            w.loc[ok & (best_eq == "VFINX"), "VFINX"] = 1.0
            w.loc[ok & (best_eq == "VGTSX"), "VGTSX"] = 1.0
            w.loc[~ok & us.notna(), bond] = 1.0
            add("dual momentum", f"GEM {L}m, bonds {bond}", w)
    A = [c for c in FUNDS_ASSET if c != "VIPSX"]
    RA = R[A]
    cashc = R[["CASH"]]
    scores = {f"{L}m": cum(RA, L) for L in (1, 3, 6, 9, 12)}
    scores["3/6/12m avg"] = blend_mom(RA)
    ivA = 1 / dvol(A, 63)
    for sn, sc in scores.items():
        L = int(sn.split("m")[0]) if sn[0].isdigit() and "/" not in sn else 12
        cret = cum(cashc, L)["CASH"]
        for k in (1, 2, 3, 4):
            for ab in (False, True):
                absf = sc.gt(cret, axis=0) if ab else None
                for wt in ("equal", "inverse-vol"):
                    add("cross-asset momentum", f"top {k} of 11 asset funds by {sn}{' abs' if ab else ''} {wt}",
                        top_k(sc, k, absolute=absf, weights=None if wt == "equal" else ivA))
    S = R[FUNDS_SECTOR]
    for L in (3, 6, 9, 12):
        sc = cum(S, L)
        cret = cum(cashc, L)["CASH"]
        for k in (1, 2, 3):
            for ab in (False, True):
                add("sector momentum", f"top {k} of 11 sector funds by {L}m{' abs' if ab else ''}",
                    top_k(sc, k, absolute=sc.gt(cret, axis=0) if ab else None))
    for n in (63, 252):
        for k in (3, 5):
            add("low volatility", f"lowest-vol {k} sector funds ({n}d)", top_k(dvol(FUNDS_SECTOR, n), k, ascending=True))
    vfin = single(idx, "VFINX")
    for tgt in (0.10, 0.15, 0.20):
        for L in (6, 12):
            for cap in (1.0, 1.5):
                add("vol target", f"VFINX vol target {int(tgt*100)}% ({L}m) cap {cap}x", vol_target(vfin, R, tgt, L, cap))
    canary = (blend_mom(R[["VEIEX", "VBMFX"]]) > 0).all(axis=1) & blend_mom(R[["VEIEX", "VBMFX"]]).notna().all(axis=1)
    for k in (1, 2, 3):
        risk_on = top_k(scores["3/6/12m avg"], k)
        defensive = top_k(blend_mom(R[["VFITX", "VBMFX", "VUSTX"]]), 1)
        w = risk_on.mul(canary.astype(float), axis=0).add(defensive.mul(1 - canary.astype(float), axis=0), fill_value=0)
        add("canary", f"canary (EM + bonds momentum): top {k} risky else best bond fund", w.fillna(0))
    nov_apr = pd.Series(idx.month.isin([10, 11, 12, 1, 2, 3]), index=idx)
    add("seasonality", "VFINX Nov-Apr else cash", single(idx, "VFINX", nov_apr))
    add("seasonality", "VFINX Nov-Apr else VFITX", single(idx, "VFINX", nov_apr, "VFITX"))
    add("seasonality", "NAESX Nov-Apr else cash", single(idx, "NAESX", nov_apr))
    for k in (1, 2, 3):
        add("reversal", f"bottom {k} asset funds by 1m", top_k(cum(RA, 1), k, ascending=True))
        add("reversal", f"bottom {k} asset funds by 36m (skip 12)", top_k(cum(RA, 24, 12), k, ascending=True))
    for a in funds:
        add("trend overlay", f"{a} while above its 200d average", single(idx, a, dsma(a, 200)))
    # reference rules already in the ledger, counted as trials
    core = ["VFINX", "VGTSX", "VFITX", "VUSTX", "VGSIX", "VGPMX"]
    sc = blend_mom(R[core])
    absf = sc.gt(blend_mom(cashc)["CASH"], axis=0)
    add("reference", "CORE-like (H-008): top 3 of 6 by 3/6/12m, beat T-bills, inverse-vol",
        top_k(sc, 3, absolute=absf, weights=1 / dvol(core, 63)))
    add("reference", "Tech trend (H-025): FSPTX above 250d average else VFITX", single(idx, "FSPTX", dsma("FSPTX", 250), "VFITX"))
    g = ["FSPTX", "FSELX", "VIGRX"]
    sg = cum(R[g], 9)
    add("reference", "Growth momentum (H-026): top 2 of FSPTX/FSELX/VIGRX by 9m, positive", top_k(sg, 2, absolute=sg > 0))
    return T
