"""
fetch_universe.py - daily history for the evolution ecosystem's wider market (runs on GitHub, which can reach Yahoo).

Long-history mutual funds stand in for sectors and styles before ETFs existed (total return via adjusted close).
Writes data/universe.csv: symbol,date,close,adjclose. Symbols that fail are reported, not invented.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bot.data import _fetch_yahoo  # noqa: E402

UNIVERSE = {
    # broad equity and styles
    "VFINX": "US large cap (S&P 500 fund)", "NAESX": "US small cap index fund", "VIMSX": "US mid cap index fund",
    "VIVAX": "US value index fund", "VIGRX": "US growth index fund", "VGTSX": "International stocks",
    "VEIEX": "Emerging markets", "QQQ": "Nasdaq-100", "VEIPX": "Equity income (dividends)", "VDIGX": "Dividend growth",
    # sectors (Fidelity / Vanguard sector funds back to the 1980s)
    "FSPTX": "Technology", "FSELX": "Semiconductors", "VGENX": "Energy", "VGHCX": "Health care", "FSRBX": "Banks",
    "FSUTX": "Utilities", "FSCPX": "Consumer discretionary", "FDFAX": "Consumer staples", "FCYIX": "Industrials",
    "FSDPX": "Materials", "VGSIX": "Real estate",
    # bonds and cash
    "VFITX": "Treasuries 5-10y", "VUSTX": "Treasuries 20y+", "VWEHX": "High-yield bonds", "VBMFX": "US bond market",
    "VIPSX": "Inflation-protected bonds",
    # commodities and gold
    "VGPMX": "Precious metals miners", "GC=F": "Gold futures", "CL=F": "Crude oil futures", "DBC": "Commodity index",
    # currencies (spot; no interest carry)
    "EURUSD=X": "Euro", "JPY=X": "Yen (USD/JPY)", "GBPUSD=X": "Pound", "AUDUSD=X": "Australian dollar", "DX-Y.NYB": "US dollar index",
    # signals only (not tradable)
    "^VIX": "VIX volatility index", "^TNX": "10-year Treasury yield", "^IRX": "3-month T-bill yield",
}


def main():
    out = Path(__file__).resolve().parents[1] / "data" / "universe.csv"
    ok, failed = 0, []
    with out.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["symbol", "date", "close", "adjclose"])
        for sym in UNIVERSE:
            try:
                rows = _fetch_yahoo(sym, 0)
            except RuntimeError as e:
                failed.append(sym); print(f"{sym}: FAILED {e}"); continue
            for d in sorted(rows):
                _, c, a = rows[d]
                w.writerow([sym, d, f"{c:.7g}", f"{a:.7g}"])
            ok += 1; print(f"{sym}: {len(rows)} days {min(rows)} .. {max(rows)}")
    print(f"{ok} symbols written, failed: {failed}")


if __name__ == "__main__":
    main()
