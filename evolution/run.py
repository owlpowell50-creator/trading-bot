"""
Run the ecosystem:  python -m evolution.run [--population 10000] [--seed 7] [--resume] [--null 2000]

Evolution era 1995-2016 (a census every 2 years: deaths, selection, births); sealed holdout 2017-end:
research candidates are frozen at the start of 2017 and nothing more is bred, so 2017+ is never used to choose.
Checkpoints after every census in evolution/runs/<seed>/ ; --resume continues an interrupted run.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from . import data, engine, features

RUNS = Path(__file__).resolve().parent / "runs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--population", type=int, default=10_000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--max-active", type=int, default=15_000)
    ap.add_argument("--max-births", type=int, default=3_000)
    ap.add_argument("--max-total", type=int, default=80_000)
    ap.add_argument("--hours", type=float, default=4.0)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--null", type=int, default=2000, help="size of the random-trading control group (0 = skip)")
    a = ap.parse_args()
    t0 = time.time()
    m = data.load(); F = features.Features(m); features.build_ml(F)
    print(f"market: {m.A} assets, {m.T} days {m.dates[0]}..{m.dates[-1]}; features {time.time() - t0:.0f}s", flush=True)
    out = RUNS / str(a.seed); out.mkdir(parents=True, exist_ok=True)
    lim = engine.Limits(max_active=a.max_active, max_births=a.max_births, max_total=a.max_total, max_seconds=a.hours * 3600)
    ck = out / "checkpoint.pkl"
    if a.resume and ck.exists():
        e = engine.Ecosystem.load(ck, m, F); e.lim = lim
        print(f"resumed at {m.dates[e.t] if e.t < m.T else 'the end (run already finished)'} with {e.bots.n} bots", flush=True)
    else:
        e = engine.Ecosystem(m, F, seed=a.seed, limits=lim)
        e.seed_population(a.population)
    e.run(checkpoint_dir=out)
    if a.null and not (out / "null.pkl").exists():
        n = engine.Ecosystem(m, F, seed=a.seed + 1000, end="2016-12-30", null=True, limits=engine.Limits(max_active=a.null, max_births=0))
        n.seed_population(a.null)
        n.run(verbose=False)
        n.save(out / "null.pkl")
        print(f"control group: {a.null} random traders done", flush=True)
    (out / "run.json").write_text(json.dumps({"seed": a.seed, "population": a.population, "wall_s": round(time.time() - t0), "bots": int(e.bots.n),
                                              "limits": lim.__dict__}, indent=1))
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
