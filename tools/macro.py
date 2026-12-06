"""
tools/macro.py - recession watch for the home page: five public FRED series, saved to state/macro.json.

The vault's home page reads this file from the repo, so the lights show even when the
computer running Obsidian cannot reach FRED. Run by .github/workflows/macro.yml every weekday.

  10Y-3M curve (T10Y3M)            light on when inverted (below 0)
  Sahm rule (from UNRATE)          on at 0.5 pp or more
  Initial jobless claims (ICSA)    on when 20% or more above a year earlier
  High-yield spread (BAMLH0A0HYM2) on above 6 percentage points (licensed: only the light and derived bands are saved)
  Chicago Fed NFCI (NFCI)          on above 0 (tighter than average)
"""
from __future__ import annotations

import csv
import io
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "state" / "macro.json"
# Series whose owner forbids redistribution: FRED's FAQ says copyrighted series may not be shared beyond personal use without
# the owner's permission, and the repo is public. Their values are used inside this run only; the file keeps derived bands
# (and the warning light), never a value. The vault plugin fetches the series itself on the owner's computer (personal use).
LICENSED = {"BAMLH0A0HYM2": "ICE Data Indices, LLC: reproduction prohibited without ICE's prior written permission (FRED series notes); "
                            "values are not stored here, only derived bands"}


def hy_bands(rows):
    """Derived weekly bands for the high-yield spread: level band and whether it rose more than 1 pp over 13 weeks."""
    out = []
    for i, (d, v) in enumerate(rows):
        band = "above 6" if v > 6 else "5 to 6" if v > 5 else "below 5"
        out.append([d, band, bool(i >= 13 and v - rows[i - 13][1] > 1.0)])
    return out
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36 trading-bot macro job"


def fred(sid: str, start: str = "2000-01-01"):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}"
    last = None
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/csv"})
            with urllib.request.urlopen(req, timeout=40) as r:
                text = r.read().decode("utf-8", "replace")
            rows = [(d, float(v)) for d, v in list(csv.reader(io.StringIO(text)))[1:] if v not in (".", "")]
            if rows:
                return rows
            last = "empty"
        except Exception as e:  # noqa: BLE001
            last = e
        time.sleep(3 * (i + 1))
    raise RuntimeError(f"{sid}: {last}")


def weekly(rows):
    """Last observation of each ISO week (daily series are too long to ship)."""
    out = {}
    for d, v in rows:
        y, w, _ = datetime.strptime(d, "%Y-%m-%d").isocalendar()
        out[(y, w)] = (d, v)
    return [out[k] for k in sorted(out)]


def build():
    series, errors = {}, {}

    def add(sid, name, rows, warn, note, unit=""):
        if sid in LICENSED:      # empty dates/values keep the shape the vault plugin expects; the plugin then fetches the series itself
            series[sid] = {"name": name, "unit": unit, "dates": [], "values": [], "latest_date": rows[-1][0], "warn": bool(warn),
                           "note": f"{note} · light {'on' if warn else 'off'}", "licensed": LICENSED[sid], "bands": hy_bands(rows)}
            return
        series[sid] = {"name": name, "unit": unit, "dates": [d for d, _ in rows], "values": [round(v, 4) for _, v in rows],
                       "latest": rows[-1][1], "latest_date": rows[-1][0], "warn": bool(warn), "note": note}

    try:
        r = weekly(fred("T10Y3M")); v = r[-1][1]
        add("T10Y3M", "10Y-3M curve", r, v < 0, "inverted" if v < 0 else "positive", "pp")
    except Exception as e:  # noqa: BLE001
        errors["T10Y3M"] = str(e)
    try:
        u = fred("UNRATE", "1998-01-01")
        m3 = [None, None] + [(u[i][1] + u[i - 1][1] + u[i - 2][1]) / 3 for i in range(2, len(u))]
        sahm = []
        for i in range(len(u)):
            prior = [x for x in m3[max(0, i - 12):i] if x is not None]
            if m3[i] is not None and len(prior) >= 12 and u[i][0] >= "2000-01-01":
                sahm.append((u[i][0], m3[i] - min(prior)))
        add("SAHM", "Sahm rule", sahm, sahm[-1][1] >= 0.5, f"unemployment {u[-1][1]:.1f}%", "pp")
    except Exception as e:  # noqa: BLE001
        errors["SAHM"] = str(e)
    try:
        r = fred("ICSA"); yr = r[-53][1] if len(r) > 53 else None; chg = r[-1][1] / yr - 1 if yr else None
        add("ICSA", "Initial jobless claims", r, chg is not None and chg > 0.2, f"{chg:+.0%} on a year ago" if chg is not None else "")
    except Exception as e:  # noqa: BLE001
        errors["ICSA"] = str(e)
    try:
        r = weekly(fred("BAMLH0A0HYM2")); v = r[-1][1]
        add("BAMLH0A0HYM2", "High-yield credit spread", r, v > 6, "over Treasuries", "pp")
    except Exception as e:  # noqa: BLE001
        errors["BAMLH0A0HYM2"] = str(e)
    try:
        r = fred("NFCI"); v = r[-1][1]
        add("NFCI", "Chicago Fed financial conditions", r, v > 0, "tighter than average" if v > 0 else "looser than average")
    except Exception as e:  # noqa: BLE001
        errors["NFCI"] = str(e)
    return {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": "FRED, Federal Reserve Bank of St. Louis",
            "lights_on": sum(1 for s in series.values() if s["warn"]), "lights": len(series), "series": series, "errors": errors}


def main():
    d = build()
    if not d["series"]:
        print("no series could be downloaded:", d["errors"]); return 1
    OUT.write_text(json.dumps(d, separators=(",", ":")))
    print(f"{d['lights_on']} of {d['lights']} recession lights on; " + ", ".join(
        f"{k} {('light ' + ('on' if v['warn'] else 'off')) if k in LICENSED else format(v['latest'], '.2f')} ({v['latest_date']})" for k, v in d["series"].items()))
    if d["errors"]:
        print("could not download:", d["errors"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
