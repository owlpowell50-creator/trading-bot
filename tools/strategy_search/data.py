"""Monthly return panels for the strategy search (research only; reads data, never trades).

Set A: Ken French data library (monthly 1949-2017) as shipped inside the `linearmodels` package. Not committed.
Set B: fund adjusted closes already in data/universe.csv.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FUNDS_ASSET = ["VFINX", "NAESX", "VGTSX", "VEIEX", "VUSTX", "VFITX", "VBMFX", "VWEHX", "VGPMX", "VGSIX", "VGENX",
               "VIPSX"]
FUNDS_SECTOR = ["FSPTX", "FSELX", "FSUTX", "FDFAX", "FSDPX", "FSCPX", "FSRBX", "VGENX", "VGHCX", "VGPMX", "VGSIX"]
FUNDS_STYLE = ["VIGRX", "VIVAX", "VIMSX", "VDIGX", "VEIPX"]
FUNDS = sorted(set(FUNDS_ASSET + FUNDS_SECTOR + FUNDS_STYLE))


def french() -> dict:
    """Total monthly returns (decimal). Columns: MKT, 12 industries, 9 SV, 9 SM, CASH; factors separately."""
    try:
        from linearmodels.datasets import french as fr
    except ImportError as err:  # fail loudly: the set cannot run without its data
        raise SystemExit("set A needs the linearmodels package (pip install linearmodels): " + str(err))
    d = fr.load()
    d.index = pd.PeriodIndex(pd.to_datetime(d.pop("dates")), freq="M")
    rf = d["RF"]
    r = pd.DataFrame({"MKT": d["MktRF"] + rf})
    inds = ["NoDur", "Durbl", "Manuf", "Enrgy", "Chems", "BusEq", "Telcm", "Utils", "Shops", "Hlth", "Money", "Other"]
    sv = [f"S{s}V{v}" for s in (1, 3, 5) for v in (1, 3, 5)]
    sm = [f"S{s}M{v}" for s in (1, 3, 5) for v in (1, 3, 5)]
    for c in inds + sv + sm:
        r[c] = d[c]
    r["CASH"] = rf
    drag = {c: 0.001 for c in ["MKT"] + inds}
    drag.update({c: 0.003 for c in sv})
    drag.update({c: 0.010 for c in sm})
    drag["CASH"] = 0.0
    return {"ret": r.astype(float), "factors": d[["SMB", "HML", "Mom"]].astype(float), "inds": inds, "sv": sv, "sm": sm,
            "drag": drag, "bench": "MKT", "daily": None}


def funds() -> dict:
    u = pd.read_csv(ROOT / "data" / "universe.csv", parse_dates=["date"])
    px = u[u.symbol.isin(FUNDS)].pivot(index="date", columns="symbol", values="adjclose").sort_index()
    irx = u[u.symbol == "^IRX"].set_index("date")["close"].sort_index()
    px = px[px.index >= "1985-01-01"]
    m = px.resample("ME").last()
    ret = m.pct_change()
    # a fund's first month (no prior close) and anything before it stays NaN
    first = px.apply(lambda s: s.first_valid_index())
    for c in ret.columns:
        ret.loc[ret.index <= first[c] + pd.offsets.MonthEnd(0), c] = np.nan
    ir = irx.resample("ME").last().reindex(ret.index).ffill()
    ret["CASH"] = (ir.shift(1) / 100.0 / 12.0).fillna(0.0)
    ret.index = ret.index.to_period("M")
    m.index = m.index.to_period("M")
    return {"ret": ret.astype(float), "daily": px, "month_px": m, "bench": "VFINX",
            "drag": {c: 0.0 for c in ret.columns}, "factors": None}
