"""Prices, proxies, asset classification and portfolio inputs for the risk agent.

Data provider: Yahoo Finance daily bars already stored in the repo (data/history.csv, data/universe.csv),
refreshed by bot/data.py and tools/fetch_universe.py. `adjclose` is adjusted for splits and dividends, so
returns are total returns in US dollars. Nothing here downloads anything.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PRICE_FILES = [ROOT / "data" / "history.csv", ROOT / "data" / "universe.csv", ROOT / "data" / "indexes.csv",
               ROOT / "data" / "risk42_extra.csv"]   # PDBC, SGOV own history (tools/risk42/fetch_extra.py)
CASH = "CASH"

# A holding with no price file of its own is measured through a fund that tracks the same thing.
# Every proxy is reported next to the result; none is silent.
PROXIES: Dict[str, Tuple[str, str]] = {
    "VOO": ("SPY", "same index (S&P 500)"),
    "IVV": ("SPY", "same index (S&P 500)"),
    "SPLG": ("SPY", "same index (S&P 500)"),
    "FXAIX": ("VFINX", "same index (S&P 500), mutual fund"),
    "SWPPX": ("VFINX", "same index (S&P 500), mutual fund"),
    "VFIAX": ("VFINX", "same fund, Admiral share class"),
    "IEFA": ("EFA", "developed markets ex-US, near-identical index"),
    "VEA": ("EFA", "developed markets ex-US, similar index"),
    "PDBC": ("DBC", "same index family (DBIQ Optimum Yield diversified commodities); PDBC has no price file"),
    "SGOV": ("BIL", "0-3 month US T-bills; SGOV has no price file"),
    "SHV": ("BIL", "short US T-bills"),
    "USFR": ("BIL", "floating-rate Treasuries, T-bill-like"),
    "BND": ("VBMFX", "US aggregate bonds"),
    "AGG": ("VBMFX", "US aggregate bonds"),
    "VGIT": ("IEF", "intermediate Treasuries"),
    "VGLT": ("TLT", "long Treasuries"),
    "IAU": ("GLD", "gold bullion"),
    "XLK": ("FSPTX", "US technology sector fund"),
    "VGT": ("FSPTX", "US technology sector fund"),
    "SMH": ("FSELX", "semiconductor sector fund"),
    "SOXX": ("FSELX", "semiconductor sector fund"),
    "XLE": ("VGENX", "energy sector fund (VGENX also holds non-US energy)"),
    "XLU": ("FSUTX", "utilities sector fund"),
    "XLV": ("VGHCX", "health-care sector fund"),
    "XLF": ("FSRBX", "banks only, narrower than XLF"),
    "VUG": ("VIGRX", "same index (US large growth)"),
    "VTV": ("VIVAX", "same index (US large value)"),
    "VWO": ("VEIEX", "same index (emerging markets)"),
    "VXUS": ("VGTSX", "same index (total international)"),
    "VB": ("NAESX", "same index (US small caps)"),
    "VO": ("VIMSX", "same index (US mid caps)"),
    "TIP": ("VIPSX", "US TIPS"),
    "HYG": ("VWEHX", "US high-yield corporate bonds"),
    "JNK": ("VWEHX", "US high-yield corporate bonds"),
}

# Fund mandates (what each fund says it holds), not a look-through of current holdings.
# Fields: asset class, sector, region, currency exposure, size, style, liquidity tier.
TAXONOMY: Dict[str, Tuple[str, str, str, str, str, str, str]] = {
    "SPY": ("US equity", "Diversified", "US", "USD", "Large", "Blend", "very high"),
    "VFINX": ("US equity", "Diversified", "US", "USD", "Large", "Blend", "mutual fund (end of day)"),
    "QQQ": ("US equity", "Technology-heavy (Nasdaq-100)", "US", "USD", "Large", "Growth", "very high"),
    "VIGRX": ("US equity", "Diversified", "US", "USD", "Large", "Growth", "mutual fund (end of day)"),
    "VIVAX": ("US equity", "Diversified", "US", "USD", "Large", "Value", "mutual fund (end of day)"),
    "NAESX": ("US equity", "Diversified", "US", "USD", "Small", "Blend", "mutual fund (end of day)"),
    "VIMSX": ("US equity", "Diversified", "US", "USD", "Mid", "Blend", "mutual fund (end of day)"),
    "VEIPX": ("US equity", "Diversified (income)", "US", "USD", "Large", "Value", "mutual fund (end of day)"),
    "VDIGX": ("US equity", "Diversified (dividend growth)", "US", "USD", "Large", "Blend", "mutual fund (end of day)"),
    "FSPTX": ("US equity", "Technology", "US", "USD", "Large", "Growth", "mutual fund (end of day)"),
    "FSELX": ("US equity", "Semiconductors", "US", "USD", "Large", "Growth", "mutual fund (end of day)"),
    "VGENX": ("Global equity", "Energy", "Global", "USD + foreign", "Large", "Value", "mutual fund (end of day)"),
    "VGHCX": ("Global equity", "Health care", "Global", "USD + foreign", "Large", "Blend", "mutual fund (end of day)"),
    "FSRBX": ("US equity", "Banks", "US", "USD", "Mid", "Value", "mutual fund (end of day)"),
    "FSUTX": ("US equity", "Utilities", "US", "USD", "Large", "Value", "mutual fund (end of day)"),
    "FSCPX": ("US equity", "Consumer discretionary", "US", "USD", "Large", "Growth", "mutual fund (end of day)"),
    "FDFAX": ("US equity", "Consumer staples", "US", "USD", "Large", "Value", "mutual fund (end of day)"),
    "FSDPX": ("US equity", "Materials", "US", "USD", "Mid", "Value", "mutual fund (end of day)"),
    "VGPMX": ("Global equity", "Precious-metal miners", "Global", "USD + foreign", "Mid", "Value", "mutual fund (end of day)"),
    "EFA": ("Intl equity", "Diversified", "Developed ex-US", "EUR/JPY/GBP etc. (unhedged)", "Large", "Blend", "very high"),
    "VGTSX": ("Intl equity", "Diversified", "All ex-US", "Foreign (unhedged)", "Large", "Blend", "mutual fund (end of day)"),
    "VEIEX": ("Intl equity", "Diversified", "Emerging", "EM currencies (unhedged)", "Large", "Blend", "mutual fund (end of day)"),
    "VNQ": ("Real estate", "Real estate (REITs)", "US", "USD", "Mid", "Value", "high"),
    "VGSIX": ("Real estate", "Real estate (REITs)", "US", "USD", "Mid", "Value", "mutual fund (end of day)"),
    "IEF": ("Treasuries", "Government bonds 7-10y", "US", "USD", "-", "-", "very high"),
    "VFITX": ("Treasuries", "Government bonds intermediate", "US", "USD", "-", "-", "mutual fund (end of day)"),
    "TLT": ("Treasuries", "Government bonds 20y+", "US", "USD", "-", "-", "very high"),
    "VUSTX": ("Treasuries", "Government bonds long", "US", "USD", "-", "-", "mutual fund (end of day)"),
    "VBMFX": ("Bonds", "Aggregate bonds", "US", "USD", "-", "-", "mutual fund (end of day)"),
    "VIPSX": ("Bonds", "Inflation-linked Treasuries", "US", "USD", "-", "-", "mutual fund (end of day)"),
    "VWEHX": ("Bonds", "High-yield corporate credit", "US", "USD", "-", "-", "mutual fund (end of day)"),
    "GLD": ("Commodities", "Gold", "Global", "USD-priced", "-", "-", "very high"),
    "DBC": ("Commodities", "Diversified commodity futures (energy-heavy index)", "Global", "USD-priced", "-", "-", "high"),
    "BIL": ("Cash-like", "T-bills 1-3 months", "US", "USD", "-", "-", "very high"),
    CASH: ("Cash", "Cash", "US", "USD", "-", "-", "immediate"),
}

# Assumed normal half-spread (cost of one side of a trade) in basis points and the multiple seen in stress.
# These are assumptions for liquid funds, not measured spreads: the repo has no bid/ask data.
HALF_SPREAD_BPS = {"very high": 1.0, "high": 3.0, "mutual fund (end of day)": 0.0, "immediate": 0.0}
STRESS_SPREAD_MULT = 5.0
STRESS_NAV_DISCOUNT = {"Treasuries": 0.005, "Bonds": 0.02, "Commodities": 0.01, "Real estate": 0.01}


def classify(sym: str) -> Dict[str, str]:
    base = resolve(sym)[0]
    t = TAXONOMY.get(sym) or TAXONOMY.get(base)
    if not t:
        return {"asset_class": "Unclassified", "sector": "Unclassified", "region": "?", "currency": "?",
                "size": "?", "style": "?", "liquidity": "?", "basis": "not in the taxonomy; not guessed"}
    keys = ("asset_class", "sector", "region", "currency", "size", "style", "liquidity")
    return dict(zip(keys, t), basis="fund mandate (issuer description), not current holdings")


def resolve(sym: str) -> Tuple[str, Optional[str]]:
    """(series symbol to use, proxy note or None)."""
    s = sym.upper().strip()
    if s in PROXIES:
        return PROXIES[s][0], f"{s} measured with {PROXIES[s][0]}: {PROXIES[s][1]}"
    return s, None


_PRICES: Optional[pd.DataFrame] = None
_CLOSES: Optional[pd.DataFrame] = None


def _load():
    global _PRICES, _CLOSES
    if _PRICES is None:
        frames = []
        for i, f in enumerate(PRICE_FILES):
            if not f.exists():
                continue
            d = pd.read_csv(f, usecols=lambda c: c in ("symbol", "date", "close", "adjclose"))
            if "adjclose" not in d:             # index levels: no dividends to adjust
                d["adjclose"] = d["close"]
            d["src"] = i
            frames.append(d)
        d = pd.concat(frames)
        # Where both files hold a symbol, keep the file whose series ends later (fresher).
        last = d.groupby(["symbol", "src"]).date.max().reset_index()
        best = last.sort_values(["symbol", "date", "src"]).groupby("symbol").tail(1)
        d = d.merge(best[["symbol", "src"]], on=["symbol", "src"])
        d = d[(d.adjclose > 0) & d.adjclose.notna()]
        d["date"] = pd.to_datetime(d.date)
        _PRICES = d.pivot_table(index="date", columns="symbol", values="adjclose", aggfunc="last").sort_index()
        _CLOSES = d.pivot_table(index="date", columns="symbol", values="close", aggfunc="last").sort_index()
        _PRICES.attrs["files"] = {s: PRICE_FILES[int(r)].name for s, r in best.set_index("symbol").src.items()}
    return _PRICES, _CLOSES


def available() -> List[str]:
    return sorted(_load()[0].columns)


def prices(symbols: List[str]) -> pd.DataFrame:
    p, _ = _load()
    missing = [s for s in symbols if s not in p.columns]
    if missing:
        raise KeyError("no price data for " + ", ".join(missing))
    return p[symbols]


def last_close(sym: str) -> Tuple[str, float]:
    _, c = _load()
    s = c[sym].dropna()
    return s.index[-1].strftime("%Y-%m-%d"), float(s.iloc[-1])


def trailing_dividend_yield(sym: str, days: int = 365) -> float:
    """Dividends implied by the gap between close and adjusted close over the last year, over today's price."""
    p, c = _load()
    f = (p[sym] / c[sym]).dropna()
    close = c[sym].dropna()
    f = f[f.index >= f.index[-1] - pd.Timedelta(days=days + 5)]
    divs = 0.0
    for a, b in zip(f.index[:-1], f.index[1:]):
        if f[b] > f[a] * 1.0001:          # older prices scaled down => a payout went ex on day b
            divs += float(close[a]) * (1 - f[a] / f[b])
    return divs / float(close.iloc[-1])


def source_note(symbols: List[str]) -> Dict[str, dict]:
    p, _ = _load()
    out = {}
    for s in symbols:
        if s == CASH:
            continue
        x = p[s].dropna()
        out[s] = {"file": p.attrs["files"].get(s), "first": x.index[0].strftime("%Y-%m-%d"),
                  "last": x.index[-1].strftime("%Y-%m-%d"), "bars": int(len(x))}
    return out


# ---------------------------------------------------------------- portfolios

@dataclass
class Holding:
    ticker: str
    weight: float
    shares: Optional[float] = None
    value: Optional[float] = None
    cost_basis: Optional[float] = None


@dataclass
class Portfolio:
    name: str
    holdings: List[Holding]
    total_value: Optional[float] = None
    account: str = ""
    as_of: str = ""
    source: str = ""
    hypothetical: bool = False
    overlays: List[dict] = field(default_factory=list)   # e.g. option hedges (research only)
    notes: List[str] = field(default_factory=list)

    @property
    def weights(self) -> Dict[str, float]:
        out: Dict[str, float] = {}
        for h in self.holdings:
            out[h.ticker] = out.get(h.ticker, 0.0) + h.weight
        return out

    def validate(self, tol: float = 0.005) -> List[str]:
        errs = []
        seen = set()
        for h in self.holdings:
            if h.ticker in seen:
                errs.append(f"{h.ticker} is listed twice")
            seen.add(h.ticker)
            if not math.isfinite(h.weight):
                errs.append(f"{h.ticker}: weight is not a number")
            elif h.weight < 0:
                errs.append(f"{h.ticker}: negative weight {h.weight:.2%} (short positions are not supported)")
        tot = sum(h.weight for h in self.holdings if math.isfinite(h.weight))
        if abs(tot - 1) > tol:
            errs.append(f"weights including cash add up to {tot:.2%}, not 100%")
        if not self.holdings:
            errs.append("no holdings")
        return errs


def from_alpaca_snapshot(path: Path = ROOT / "state" / "alpaca_snapshot.json") -> Portfolio:
    d = json.loads(path.read_text())
    eq = float(d["account"]["equity"])
    cash = float(d["account"]["cash"])
    hs = [Holding(p["symbol"], float(p["market_value"]) / eq, float(p["qty"]), float(p["market_value"]),
                  float(p["avg_entry_price"]) * float(p["qty"])) for p in d["positions"]]
    hs.append(Holding(CASH, cash / eq, None, cash, None))
    return Portfolio("Long-term paper account (Alpaca paper)", hs, eq, "long-term paper", d["taken_at"][:16] + " UTC",
                     "state/alpaca_snapshot.json (Alpaca paper API, written by the long-term bot)")


def from_daytrade_state(path: Path = ROOT / "state" / "daytrade_live.json") -> Portfolio:
    d = json.loads(path.read_text())
    last = d["days"][-1]
    return Portfolio("Day-trading paper account (Alpaca paper, separate account)", [Holding(CASH, 1.0, None, last["equity"])],
                     float(last["equity"]), "day-trading paper", last["date"] + " close",
                     "state/daytrade_live.json (end-of-day equity; the day trader closes every position by 15:55 New York)",
                     notes=["Flat overnight by design, so it holds only cash between sessions. From 7 Dec it is on the "
                            "no-trade paper policy (state/strategy_config.json)."])


_ROW = re.compile(r"^\s*\|?\s*([A-Za-z][A-Za-z0-9.^=-]{0,9}|cash)\s*\|\s*([0-9.,]*)\s*%?\s*\|\s*([0-9.,]*)\s*\|\s*([0-9.,$]*)\s*\|?\s*$", re.I)


def from_markdown(path: Path) -> Portfolio:
    """Owner's manual input: a table 'Ticker | Allocation % | Shares | Cost Basis' plus optional lines
    'Total value: 12345' and 'Account: <name>'. Rows with an empty allocation are skipped."""
    text = Path(path).read_text()
    hs, total, account, notes, source, as_of = [], None, "", [], "", ""
    for line in text.splitlines():
        for key, store in (("note", notes), ):
            m = re.match(r"^\s*-?\s*note\s*:\s*(.+)$", line, re.I)
            if m:
                notes.append(m.group(1).strip())
        m = re.match(r"^\s*-?\s*source\s*:\s*(.+)$", line, re.I)
        if m:
            source = m.group(1).strip()
        m = re.match(r"^\s*-?\s*as of\s*:\s*(.+)$", line, re.I)
        if m:
            as_of = m.group(1).strip()
        m = re.match(r"^\s*-?\s*total value\s*:\s*\$?\s*([0-9.,]+)", line, re.I)
        if m:
            total = float(m.group(1).replace(",", ""))
        m = re.match(r"^\s*-?\s*account\s*:\s*(.+)$", line, re.I)
        if m:
            account = m.group(1).strip()
        m = _ROW.match(line)
        if m and m.group(1).lower() not in ("ticker",) and m.group(2):
            num = lambda x: float(x.replace(",", "").replace("$", "")) if x and x.strip("$,. ") else None
            t = m.group(1).upper()
            hs.append(Holding(CASH if t == "CASH" else t, num(m.group(2)) / 100, num(m.group(3)), None, num(m.group(4))))
    p = Portfolio(f"Owner input ({Path(path).name})", hs, total, account or "owner input", as_of or "not given",
                  source or Path(path).name, notes=notes)
    if total:
        for h in hs:
            h.value = h.weight * total
    return p
