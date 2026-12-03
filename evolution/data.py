"""
Market data for the ecosystem: one shared, point-in-time panel that every bot reads (no bot sees the future).

Sources (all real daily closes, total return where the source pays dividends):
  data/universe.csv  37 symbols downloaded from Yahoo on GitHub (tools/fetch_universe.py)
  data/history.csv   the bots' own long histories (used for EFA / IEF / TLT / GLD / VNQ only if missing above)

Prices are aligned on the US trading calendar (VFINX dates). An asset is tradable on day t only if it has a
price on t and at least WARMUP earlier days (so indicators exist); before that it is invisible to every bot.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WARMUP = 260

# tradable assets -> (asset class, description)
ASSETS = {
    "VFINX": ("broad", "US large cap (S&P 500 fund)"), "NAESX": ("broad", "US small cap"), "VIMSX": ("broad", "US mid cap"),
    "VIVAX": ("style", "US value"), "VIGRX": ("style", "US growth"), "VGTSX": ("broad", "International stocks"),
    "VEIEX": ("broad", "Emerging markets"), "QQQ": ("style", "Nasdaq-100"), "VEIPX": ("dividend", "Equity income"),
    "VDIGX": ("dividend", "Dividend growth"),
    "FSPTX": ("sector", "Technology"), "FSELX": ("sector", "Semiconductors"), "VGENX": ("sector", "Energy"),
    "VGHCX": ("sector", "Health care"), "FSRBX": ("sector", "Banks"), "FSUTX": ("sector", "Utilities"),
    "FSCPX": ("sector", "Consumer discretionary"), "FDFAX": ("sector", "Consumer staples"), "FSDPX": ("sector", "Materials"),
    "VGSIX": ("sector", "Real estate"),
    "VFITX": ("bond", "Treasuries 5-10y"), "VUSTX": ("bond", "Treasuries 20y+"), "VWEHX": ("bond", "High-yield bonds"),
    "VBMFX": ("bond", "US bond market"), "VIPSX": ("bond", "Inflation-protected bonds"),
    "VGPMX": ("commodity", "Precious metals miners"), "GC=F": ("commodity", "Gold futures"), "DBC": ("commodity", "Commodity index"),
    "EURUSD=X": ("fx", "Euro"), "JPY=X": ("fx", "US dollar vs yen"), "GBPUSD=X": ("fx", "Pound"), "AUDUSD=X": ("fx", "Australian dollar"),
    "DX-Y.NYB": ("fx", "US dollar index"),
}
SIGNALS = ["^VIX", "^TNX", "^IRX"]          # read by bots, never traded
# trading cost per unit of turnover (half spread + slippage), by asset class, in basis points
COST_BP = {"broad": 2.0, "style": 2.0, "dividend": 2.5, "sector": 4.0, "bond": 2.0, "commodity": 4.0, "fx": 1.0}


@dataclass
class Market:
    dates: list                 # T trading days
    symbols: list               # A tradable symbols
    prices: np.ndarray          # T x A total-return levels (nan before inception)
    rets: np.ndarray            # T x A daily returns (0 where unavailable)
    avail: np.ndarray           # T x A bool: tradable on day t
    cash: np.ndarray            # T daily T-bill return
    signals: dict               # name -> T array (VIX level, 10y yield, 3m yield), forward-filled, nan before start
    cls: list                   # asset class per symbol
    cost: np.ndarray            # A cost per unit turnover (fraction)
    dist: np.ndarray = None     # T x A distribution paid on day t as a fraction of price (adjusted vs price-only close)
    qualified: np.ndarray = None  # A bool: distributions taxed as qualified dividends (stock funds except real estate)

    @property
    def T(self):
        return len(self.dates)

    @property
    def A(self):
        return len(self.symbols)


def _read(path: Path, sym_col="symbol", date_col="date", val_col="adjclose"):
    out = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            try:
                out.setdefault(row[sym_col], {})[row[date_col]] = float(row[val_col])
            except (ValueError, KeyError):
                continue
    return out


def load(start: str = "1990-01-01", end: str | None = None) -> Market:
    uni = _read(ROOT / "data" / "universe.csv")
    cal = sorted(d for d in uni["VFINX"] if d >= start and (end is None or d <= end))
    idx = {d: i for i, d in enumerate(cal)}
    syms = [s for s in ASSETS if s in uni]
    T, A = len(cal), len(syms)
    P = np.full((T, A), np.nan)
    for j, s in enumerate(syms):
        for d, v in uni[s].items():
            i = idx.get(d)
            if i is not None and v > 0:
                P[i, j] = v
    # forward-fill gaps after inception (holidays of foreign markets etc.), never before it
    for j in range(A):
        col, last = P[:, j], np.nan
        for i in range(T):
            if np.isnan(col[i]):
                col[i] = last
            else:
                last = col[i]
    R = np.zeros((T, A))
    R[1:] = P[1:] / P[:-1] - 1
    R = np.nan_to_num(R, nan=0.0)
    R = np.clip(R, -0.5, 0.5)                                    # guard against bad prints
    first = np.array([np.argmax(~np.isnan(P[:, j])) if (~np.isnan(P[:, j])).any() else T for j in range(A)])
    avail = (np.arange(T)[:, None] >= first[None, :] + WARMUP) & ~np.isnan(P)
    sig = {}
    for s in SIGNALS:
        v = np.full(T, np.nan)
        for d, x in uni.get(s, {}).items():
            i = idx.get(d)
            if i is not None:
                v[i] = x
        last = np.nan
        for i in range(T):
            if np.isnan(v[i]):
                v[i] = last
            else:
                last = v[i]
        sig[s] = v
    irx = np.nan_to_num(sig["^IRX"], nan=3.0)
    cash = (1 + irx / 100.0) ** (1 / 252) - 1
    cls = [ASSETS[s][0] for s in syms]
    cost = np.array([COST_BP[c] / 1e4 for c in cls])
    # Distributions: Yahoo's "close" is price-only (split-adjusted), "adjclose" adds distributions back, so on a day
    # with a payment the two returns differ by the payment. Used only for taxes (prices above are total return).
    raw = _read(ROOT / "data" / "universe.csv", val_col="close")
    Pc = np.full((T, A), np.nan)
    for j, s in enumerate(syms):
        for d, v in raw.get(s, {}).items():
            i = idx.get(d)
            if i is not None and v > 0:
                Pc[i, j] = v
    with np.errstate(all="ignore"):
        rc = Pc[1:] / Pc[:-1] - 1
        dist = np.zeros((T, A))
        dist[1:] = np.where(np.isfinite(rc) & np.isfinite(R[1:]), (1 + R[1:]) / (1 + rc) - 1, 0.0)
    dist = np.clip(np.nan_to_num(dist), 0.0, 0.25)
    dist[dist < 1e-5] = 0.0                                       # rounding noise, not a payment
    qualified = np.array([c in ("broad", "style", "dividend", "sector") and s != "VGSIX" for s, c in zip(syms, cls)])
    return Market(cal, syms, P, R, avail, cash, sig, cls, cost, dist, qualified)
