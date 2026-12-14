"""Market regime detection (owner request 14 Dec 2026). Research and description only: nothing here trades, and no
bot reads a regime to trade. Regime-based switching is a strategy change and goes through the version gate and the
owner's approval.

Features (features.py): returns, volatility, trend, breadth, credit spreads (HYG vs IEF) and the VIX term structure.
Models (models.py): K-Means and a Gaussian hidden Markov model, fitted on past data only and re-fitted every quarter
(build.py). Words: calm uptrend, sideways, volatile, crash.

The stable interface for other tools (standard library only, reads the committed files):

    from tools import regime
    regime.today()                      # {"date", "label", "model", "probabilities", "features", ...} or None
    regime.history(method="hmm")        # {date: word}, point in time (each day's word uses data up to that day)
    regime.label_on("2020-03-16")       # the word for one day (or the last day before it), or None

The study (study.py) tests whether strategies behave differently by regime and whether switching beats always-on.
"""
from __future__ import annotations

import csv
import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, Optional

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "regime"
LABELS = STATE / "labels.csv"
TODAY = STATE / "today.json"
FITS = STATE / "fits.json"
STUDY = STATE / "study.json"
WORDS = ("calm uptrend", "sideways", "volatile", "crash")


def today(path: Path = TODAY) -> Optional[dict]:
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


@lru_cache(maxsize=4)
def _rows(path: str):
    with open(path) as f:
        return tuple(csv.DictReader(f))


def history(method: str = "hmm", start: Optional[str] = None, end: Optional[str] = None,
            path: Path = LABELS) -> Dict[str, str]:
    if method not in ("hmm", "kmeans"):
        raise ValueError("method is 'hmm' or 'kmeans'")
    if not Path(path).exists():
        return {}
    return {r["date"]: r[method] for r in _rows(str(path))
            if (start is None or r["date"] >= start) and (end is None or r["date"] <= end)}


def label_on(day: str, method: str = "hmm", path: Path = LABELS) -> Optional[str]:
    h = history(method, end=day, path=path)
    return h[max(h)] if h else None
