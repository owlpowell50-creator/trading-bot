"""python -m tools.volsurface surface | demo | levels | premium | note | verify

  surface   (GitHub Actions, needs the read-only APCA_DT_* keys) fetch SPY and QQQ chains, build the surfaces, write
            derived files, charts and the note; also reads both paper accounts' options level
  demo      the same pipeline on a synthetic chain (no network): proves the inversion and the charts
  levels    only the paper accounts' options level (GitHub Actions)
  premium   Part B: the one registered evaluation (refuses a second run of the same protocol)
  note      rewrite the vault notes from state/volsurface
  verify    the checks behind check_done.py volsurface
"""
from __future__ import annotations

import csv
import json
import math
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import bs, chain, charts, notes, surface

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "volsurface"
DATA = ROOT / "data" / "volsurface"
VAULT = ROOT / "Vol Surface"
UNDERLYINGS = ("SPY", "QQQ")
HISTORY_FIELDS = ("date", "underlying", "spot", "atm_iv_30d", "atm_iv_365d", "put_skew_30d", "term_slope_30_365",
                  "expiries", "contracts_used", "contracts_in", "alpaca_median_abs_diff", "source")


def ny_today(now: datetime | None = None) -> str:
    """The New York session date whose closing quotes a run reads: today, or the last weekday at a weekend."""
    now = now or datetime.now(timezone.utc)
    # US Eastern without a tz database: DST from the 2nd Sunday of March to the 1st Sunday of November
    y = now.year
    mar = date(y, 3, 8 + (6 - date(y, 3, 8).weekday()) % 7)
    nov = date(y, 11, 1 + (6 - date(y, 11, 1).weekday()) % 7)
    off = 4 if mar <= now.date() < nov else 5
    d = (now - timedelta(hours=off)).date()
    while d.weekday() >= 5:            # Saturday or Sunday: the quotes are the last weekday's (holidays not handled)
        d -= timedelta(days=1)
    return d.isoformat()


def synthetic_chain(s0=600.0, day="2026-12-14", r=0.04, q=0.013, seed=7):
    """A chain priced from a known smile iv(k, T) = 0.16 - 0.25 k + 0.6 k^2 + 0.02 sqrt(T), with half-spreads of
    2% (at least $0.01) and a few deliberately bad quotes, for tests and the demo."""
    import random
    rnd = random.Random(seed)
    d0 = date.fromisoformat(day)
    out = []
    for days in (7, 14, 30, 45, 63, 91, 182, 273, 365):
        e = (d0 + timedelta(days=days)).isoformat()
        T = days / 365
        F = s0 * math.exp((r - q) * T)
        for K in [round(s0 * (0.70 + 0.025 * i)) for i in range(25)]:
            k = math.log(K / F)
            iv = 0.16 - 0.25 * k + 0.6 * k * k + 0.02 * math.sqrt(T)
            for kind in ("call", "put"):
                p = bs.bs_price(s0, K, T, r, q, iv, kind)
                h = max(0.01, 0.02 * p)
                out.append({"symbol": f"X{e}{kind[0]}{K}", "type": kind, "strike": float(K), "expiry": e, "oi": 100.0,
                            "bid": round(max(0.0, p - h), 4), "ask": round(p + h, 4), "alpaca_iv": round(iv, 4),
                            "true_iv": iv})
    for c in rnd.sample(out, 12):      # bad quotes the checks must drop
        c["bid"], c["ask"] = c["ask"], c["bid"] * 0.5
    return out


def _write_surface(s: dict, source: str):
    u, d = s["underlying"], s["date"]
    DATA.joinpath(u).mkdir(parents=True, exist_ok=True)
    keep = {k: s[k] for k in ("underlying", "date", "spot", "contracts_in", "contracts_used", "dropped", "expiries",
                              "grid", "term_structure", "alpaca_iv_check")}
    keep["source"] = source
    keep["note"] = "derived numbers only (implied vols, forwards); no bid, ask or trade from the feed is stored"
    DATA.joinpath(u, f"{d}.json").write_text(json.dumps(keep, separators=(",", ":")) + "\n")
    # every contract's implied vol for the latest day only (overwritten daily, to keep the repository small)
    pts = [{k: p[k] for k in ("expiry", "days", "K", "k", "iv", "type", "delta")} for p in s["points"]]
    STATE.joinpath(f"points_latest_{u}.json").write_text(json.dumps({"date": d, "points": pts}, separators=(",", ":")) + "\n")
    hist = STATE / "surface_history.csv"
    rows = []
    if hist.exists():
        with hist.open() as f:
            rows = [r for r in csv.DictReader(f) if not (r["date"] == d and r["underlying"] == u)]
    sm = surface.summary(s)
    rows.append({k: (sm.get(k) if k != "source" else source) for k in HISTORY_FIELDS})
    rows.sort(key=lambda r: (r["date"], r["underlying"]))
    with hist.open("w", newline="") as f:
        w = csv.DictWriter(f, HISTORY_FIELDS)
        w.writeheader()
        w.writerows(rows)


def _charts(surfs: list, prefix: str = ""):
    cdir = VAULT / "charts"
    cdir.mkdir(parents=True, exist_ok=True)
    for s in surfs:
        (cdir / f"{prefix}{s['underlying']}-surface.svg").write_text(charts.surface_svg(s))
        (cdir / f"{prefix}{s['underlying']}-skew.svg").write_text(charts.skew_svg(s))
    (cdir / f"{prefix}term-structure.svg").write_text(charts.term_svg(surfs))
    (VAULT / f"{prefix}IV Surface.html").write_text(charts.surface_html(surfs))


def cmd_surface(day: str | None = None) -> int:
    api = chain.ReadOnly()
    if not api.usable:
        print("volsurface: APCA_DT_KEY_ID / APCA_DT_SECRET_KEY are not set: no option data, nothing written", file=sys.stderr)
        return 2
    day = day or ny_today()
    last = (date.fromisoformat(day) + timedelta(days=400)).isoformat()
    STATE.mkdir(parents=True, exist_ok=True)
    surfs, errors = [], []
    for u in UNDERLYINGS:
        try:
            s0 = chain.spot(api, u)
            if not s0:
                raise RuntimeError("no spot price")
            ch = chain.option_chain(api, u, s0, day, last)
            s = surface.build(u, ch, s0, day)
            if not s["expiries"]:
                raise RuntimeError(f"no usable expiry out of {len(ch)} contracts ({s['dropped']})")
            _write_surface(s, "Alpaca indicative feed (delayed), mid prices, Black-Scholes inversion")
            surfs.append(s)
            print(f"volsurface: {u} spot {s0} contracts {len(ch)} used {s['contracts_used']} expiries {len(s['expiries'])}")
        except Exception as e:  # noqa: BLE001 - every failure is printed and fails the run
            errors.append(f"{u}: {e}")
    lv = levels()
    if surfs:
        (STATE / "surface_latest.json").write_text(json.dumps(
            {"date": day, "summaries": [surface.summary(s) for s in surfs], "errors": errors}, indent=1) + "\n")
        _charts(surfs)
    notes.write_surface_note(STATE, VAULT, lv)
    for e in errors:
        print(f"volsurface: ERROR {e}", file=sys.stderr)
    return 1 if errors else 0


def levels() -> dict:
    """Both paper accounts' options level, read only. The keys are the bots' own; nothing else is kept."""
    out = {"checked": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "accounts": {}}
    for name, env in (("day trader paper account", ("APCA_DT_KEY_ID", "APCA_DT_SECRET_KEY")),
                      ("long-term paper account", ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY"))):
        api = chain.ReadOnly(env=env)
        if not api.usable:
            out["accounts"][name] = {"error": f"{env[0]} is blank in this environment"}
            continue
        try:
            a = chain.options_level(api)
            lvl = a.get("options_approved_level")
            a["meaning"] = chain.LEVELS.get(int(lvl)) if lvl is not None and str(lvl).isdigit() else None
            out["accounts"][name] = a
        except Exception as e:  # noqa: BLE001
            out["accounts"][name] = {"error": str(e)[:200]}
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "options_levels.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


def cmd_demo() -> int:
    ch = synthetic_chain()
    s = surface.build("DEMO", ch, 600.0, "2026-12-14")
    errs = [abs(p["iv"] - c["true_iv"]) for p in s["points"] for c in ch
            if c["expiry"] == p["expiry"] and c["strike"] == p["K"] and c["type"] == p["type"]]
    print(f"demo: {s['contracts_used']} of {s['contracts_in']} contracts used; dropped {s['dropped']}")
    print(f"demo: max |iv - true iv| = {max(errs):.5f} over {len(errs)} contracts; forwards "
          f"{[x['forward'] for x in s['expiries'][:3]]}")
    return 0


def cmd_premium() -> int:
    from . import premium
    r = premium.run()
    notes.write_premium_note(r, VAULT)
    print(f"premium: protocol {r['protocol_id']} verdict {r['verdict']} ({r['status']})")
    return 0


def cmd_note() -> int:
    lv = json.loads((STATE / "options_levels.json").read_text()) if (STATE / "options_levels.json").exists() else None
    notes.write_surface_note(STATE, VAULT, lv)
    from . import premium
    r = premium.load()
    if r:
        notes.write_premium_note(r, VAULT)
    return 0


def verify() -> list:
    """Problems, empty when fine."""
    probs = []
    src = "\n".join(p.read_text() for p in Path(__file__).parent.glob("*.py") if p.name != "__main__.py")
    for bad in ("submit_order", "place_order", "cancel_order", 'method="POST"', 'method="DELETE"', "halt.json",
                "off_switch", "strategy_config"):
        if bad in src:
            probs.append(f"tools/volsurface mentions {bad!r}: it must stay research-only")
    for f in DATA.glob("*/*.json"):
        t = f.read_text()
        if '"bid"' in t or '"ask"' in t or '"bp"' in t or '"ap"' in t:
            probs.append(f"{f.relative_to(ROOT)} stores feed quotes; only derived numbers may be committed")
    lv = STATE / "options_levels.json"
    if lv.exists():
        t = lv.read_text()
        for k in ("account_number", "\"id\"", "cash\"", "equity\"", "buying_power", "portfolio_value"):
            if k in t:
                probs.append(f"options_levels.json holds {k}: only the options fields may be kept")
    pj = STATE / "premium.json"
    if pj.exists():
        r = json.loads(pj.read_text())
        if r.get("status", "").startswith("candidate") and "absent" in r.get("overfit_audit", ""):
            probs.append("premium.json calls a result a candidate while the overfitting audit is absent")
    return probs


def main(argv) -> int:
    cmd = argv[0] if argv else "verify"
    if cmd == "surface":
        return cmd_surface(argv[2] if len(argv) > 2 and argv[1] == "--date" else None)
    if cmd == "levels":
        print(json.dumps(levels(), indent=1))
        return 0
    if cmd == "demo":
        return cmd_demo()
    if cmd == "premium":
        return cmd_premium()
    if cmd == "note":
        return cmd_note()
    if cmd == "verify":
        p = verify()
        print("\n".join(p) if p else "volsurface: ok")
        return 1 if p else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
