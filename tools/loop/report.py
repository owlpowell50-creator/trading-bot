"""The cycle's outputs: the cycle note, the loop's home note and the dashboard file (state/loop/status.json).

Every number comes from the cycle's own results, the memory log or the repository's state files; a missing source is
written as a dash or "no data", never filled in.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict, List

from bot import risk_lock as RL

from . import data as D, library, memory as M

ROOT = Path(__file__).resolve().parents[2]
NOTES = ROOT / "Research Loop"
STATUS = ROOT / "state" / "loop" / "status.json"
HOME = NOTES / "00 - Research Loop.md"


def _pct(x, d=1):
    return "-" if x is None else f"{x:.{d}%}"


def _num(x, d=2):
    return "-" if x is None else f"{x:.{d}f}"


def _fm(title: str, kind: str) -> List[str]:
    return ["---", "categories:", '  - "[[Research]]"', f"type: {kind}", f"title: {json.dumps(title)}",
            "tags:", "  - research-loop", "generated: tools/loop/report.py (never edit by hand)", "---", ""]


# ------------------------------------------------------------------------------------------------- dashboard file
def accounts() -> dict:
    out = {"long-term": [], "day-trader": [], "benchmarks": {}, "source": {}}
    p = ROOT / "state" / "equity.csv"
    if p.exists():
        out["long-term"] = [[r["date"], float(r["equity"])] for r in csv.DictReader(p.open()) if r.get("equity")]
        out["source"]["long-term"] = "state/equity.csv"
    try:
        d = json.loads((ROOT / "state" / "daytrade_live.json").read_text())
        out["day-trader"] = [[x["date"], float(x["equity"])] for x in d.get("days", []) if x.get("equity")]
        out["source"]["day-trader"] = "state/daytrade_live.json"
    except Exception:  # noqa: BLE001
        pass
    try:
        b = json.loads((ROOT / "state" / "benchmarks.json").read_text())
        first = min([x[0] for x in out["long-term"][:1] + out["day-trader"][:1]] or ["9999"])
        for k, ser in (b.get("series") or {}).items():
            out["benchmarks"][k] = [x for x in ser if x[0] >= first]
        out["source"]["benchmarks"] = "state/benchmarks.json"
    except Exception:  # noqa: BLE001
        pass
    for k in ("long-term", "day-trader"):
        s = out[k]
        out[k + " return"] = None if len(s) < 2 else s[-1][1] / s[0][1] - 1
    for k, s in out["benchmarks"].items():
        out["benchmarks_return"] = out.get("benchmarks_return", {})
        out["benchmarks_return"][k] = None if len(s) < 2 else s[-1][1] / s[0][1] - 1
    return out


def agents(rep: dict) -> List[dict]:
    from .strategies import all_ids, load
    rows = []
    lib = library.summary()
    rows.append({"id": "library", "name": "Library", "role": "strategies from published research",
                 "online": lib["by_status"].get("implemented", 0) > 0, "detail": f"{lib['entries']} entries, "
                 f"{lib['by_status'].get('implemented', 0)} coded"})
    bad = []
    for s in all_ids():
        try:
            load(s)
        except Exception as e:  # noqa: BLE001
            bad.append(f"{s}: {e}")
    rows.append({"id": "coder", "name": "Coder", "role": "rules to strategy modules (library and plain English)",
                 "online": not bad, "detail": f"{len(all_ids())} modules import" if not bad else "; ".join(bad)[:200]})
    try:
        last = max(D._load(str(D.HISTORY))["SPY"])
        rows.append({"id": "backtester", "name": "Backtester", "role": "walk-forward, costs, holdout, regimes",
                     "online": not rep.get("errors"), "detail": f"prices to {last}; {len(rep.get('errors') or [])} errors this cycle"})
    except Exception as e:  # noqa: BLE001
        rows.append({"id": "backtester", "name": "Backtester", "role": "walk-forward, costs, holdout, regimes", "online": False, "detail": str(e)})
    rows.append({"id": "critic", "name": "Critic", "role": "post-mortems and patches",
                 "online": "stopped" not in rep, "detail": f"{len(rep.get('postmortems') or [])} post-mortems this cycle"})
    v = M.verify()
    rows.append({"id": "memory", "name": "Memory", "role": "every experiment ever run", "online": v["ok"],
                 "detail": f"log chain {'intact' if v['ok'] else 'BROKEN: ' + v['detail']}, {v['records']} records"})
    rp = RL.verify()
    st = RL.stops()
    rows.append({"id": "risk", "name": "Risk lock", "role": "read-only hard limits, checked every cycle", "online": not rp,
                 "detail": ("limits as approved" if not rp else "; ".join(rp)[:200]) +
                           (f"; bots stopped: {'; '.join(st['reasons'])[:120]}" if st.get("stopped") else "; no stop active")})
    return rows


def memory_map(lat: Dict[str, dict]) -> dict:
    nodes, edges = [], []
    for r in M.records(kind="experiment"):
        nid = f"{r['family']}@v{r['version']}"
        nodes.append({"id": nid, "family": r["family"], "version": r["version"], "status": r["status"],
                      "verdict": r["verdict"], "patches": r.get("patches", []), "protocol_id": r.get("protocol_id")})
        if r.get("parent"):
            edges.append([r["parent"].rsplit(":", 1)[0], nid])      # parent experiment id -> its node (family@vN)
    return {"nodes": nodes, "edges": edges}


def _hunt() -> dict:
    """The strategy hunt's counts and catalogue table for the "Strategy library" view."""
    from . import hunt, memory as M
    try:
        con = M.connect()
    except Exception:  # noqa: BLE001 - a missing memory shows as "not tested yet", never as an error
        con = None
    try:
        return {"counts": hunt.counts(con), "table": hunt.table(con), "frozen": (hunt.frozen() or {}).get("frozen_at")}
    finally:
        if con is not None:
            con.close()


def write(rep: dict, lat: Dict[str, dict], tracks: Dict[str, Dict[str, float]]):
    NOTES.mkdir(parents=True, exist_ok=True)
    (NOTES / "Cycles").mkdir(exist_ok=True)
    ag = agents(rep)
    mm = memory_map(lat)
    allpm = M.records(kind="postmortem")
    pms = ([p for p in allpm if p.get("patch")] + [p for p in allpm if not p.get("patch")])[:8][::-1]
    outcomes = {o["postmortem_id"]: o for o in M.records(kind="patch_outcome")}
    checks = []
    for f, r in sorted(lat.items()):
        s = r.get("results") or {}
        dg, df = (s.get("deflated_sharpe") or {}).get("global") or {}, (s.get("deflated_sharpe") or {}).get("family") or {}
        ho = ((s.get("split") or {}).get("holdout") or {})
        checks.append({"family": f, "version": r["version"], "verdict": r["verdict"], "trials_family": df.get("trials"),
                       "dsr_family": df.get("value"), "trials_global": dg.get("trials"), "dsr_global": dg.get("value"),
                       "pbo": (s.get("pbo") or {}).get("pbo"), "surface": (s.get("surface") or {}).get("shape"),
                       "holdout_sharpe": ho.get("strategy_sharpe"), "holdout_bench_sharpe": ho.get("benchmark_sharpe"),
                       "sharpe": (s.get("strategy") or {}).get("sharpe"), "cagr": (s.get("strategy") or {}).get("cagr"),
                       "worst_fall": (s.get("strategy") or {}).get("worst_fall"),
                       "bench_sharpe": (s.get("benchmark") or {}).get("sharpe"), "params": r.get("params"),
                       "reason": r.get("reason")})
    cur = rep["tested"][-1]["idea"] if rep.get("tested") else None
    status = {
        "generated": rep.get("finished"), "cycle": {k: (len(rep[k]) if isinstance(rep.get(k), list) else rep.get(k))
                                                   for k in ("started", "finished", "tested", "killed", "patched", "survivors",
                                                             "skipped", "errors", "stopped")},
        "agents": ag, "online": sum(1 for a in ag if a["online"]), "of": len(ag),
        "current": {"experiment": cur or "idle", "stage": "stopped" if rep.get("stopped") else ("cycle finished" if cur else "idle"),
                    "next": (rep.get("queue_after") or [None])[0]},
        "accounts": accounts(),
        "postmortems": [{"id": p["postmortem_id"], "family": p["family"], "version": p["version"], "pattern": p.get("pattern"),
                         "patch": (p.get("patch") or {}).get("text"), "survived": (outcomes.get(p["postmortem_id"]) or {}).get("survived"),
                         "text": p.get("text", "")[:1500]} for p in reversed(pms)],
        "memory_map": mm, "memory": rep.get("memory"), "trials": {"global": rep.get("trials"), "checks": checks},
        "portfolio": rep.get("portfolio"), "benchmarks_backtest": rep.get("benchmarks"),
        "rule": "research only: the loop proposes; nothing here trades or changes a bot",
    }
    status["hunt"] = _hunt()
    from . import overfit as OF
    status["overfit"] = OF.status_summary(OF.load_out())      # the last audit (python -m tools.loop overfit)
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    STATUS.write_text(json.dumps(status, indent=1, default=str) + "\n")
    day = (rep.get("finished") or rep["started"])[:10]
    (NOTES / "Cycles").mkdir(parents=True, exist_ok=True)
    note, k = NOTES / "Cycles" / f"Cycle {day}.md", 2
    while note.exists():                       # a second cycle on the same day gets its own note, never overwrites
        note, k = NOTES / "Cycles" / f"Cycle {day} ({k}).md", k + 1
    note.write_text(cycle_note(rep, day))
    HOME.write_text(home_note(rep, status, checks, pms, outcomes))
    from . import dashboard, hunt
    dashboard.write(status)
    try:
        con = M.connect()              # M is the module-level import; a local re-import here made M local to write() and crashed line 130
        hunt.note(con)
        con.close()
    except Exception as e:  # noqa: BLE001 - the note is a view; a failure is printed, the cycle's records stand
        print(f"strategy library note not written: {e}")


def cycle_note(rep: dict, day: str) -> str:
    L = _fm(f"Research loop cycle {day}", "research-loop-cycle")
    L += [f"# Research loop cycle {day}", ""]
    if rep.get("stopped"):
        L += [f"> [!danger] Stopped: {rep['stopped']}", ""] + [f"- {p}" for p in rep["risk_problems"]] + [""]
    L += [f"Started {rep['started']}, finished {rep.get('finished')}. Research only: nothing here trades.", "",
          "| | count |", "|---|---|", f"| tested | {len(rep['tested'])} |", f"| killed | {len(rep['killed'])} |",
          f"| patched (new versions) | {len(rep['patched'])} |", f"| survivors (candidates for review) | {len(rep['survivors'])} |",
          f"| skipped by memory | {len(rep['skipped'])} |", f"| errors | {len(rep['errors'])} |", "", "## Tested", ""]
    for t in rep["tested"]:
        L.append(f"- **{t['idea']}**: {t['verdict']}; CAGR {_pct(t['cagr'])}, Sharpe {_num(t['sharpe'])} (SPY {_num(t['bench_sharpe'])}), "
                 f"worst fall {_pct(t['worst_fall'])}, deflated Sharpe {_num(t['dsr_global'].get('value'), 3)} at "
                 f"{t['dsr_global'].get('trials')} trials; surface {t['surface']}; protocol `{t['protocol_id']}`")
    for s in rep["skipped"]:
        L.append(f"- skipped {s['idea']}: {s['why']}")
    for e in rep["errors"]:
        L.append(f"- ERROR {e['idea']}: {e['error']}")
    if rep["patched"]:
        L += ["", "## Patched", ""] + [f"- {p['family']} + `{p['patch']}`: {p.get('verdict')} (validation Sharpe "
                                        f"{_num(p.get('validation_sharpe_before'))} -> {_num(p.get('validation_sharpe_after'))})"
                                        for p in rep["patched"]]
    L += ["", "## Post-mortems", ""] + [p["text"] + "\n" for p in rep["postmortems"]] if rep["postmortems"] else []
    L += ["", f"Scoreboard and memory: [[00 - Research Loop]].", ""]
    return "\n".join(L)


def home_note(rep: dict, status: dict, checks: List[dict], pms: List[dict], outcomes: dict) -> str:
    mem = rep.get("memory") or {}
    loop = mem.get("loop") or {}
    tr = rep.get("trials") or {}
    L = _fm("Research Loop", "research-loop")
    L += ["# Research Loop (Financial Brain 73.0)", "",
          "> [!info] Research only. The loop tests ideas from published research and the owner's confirmed rules, writes "
          "post-mortems, patches losers as new versions and remembers everything. It proposes; it never trades, never "
          "changes a bot or a limit, and never marks an idea alive. Promotion needs Claude 3's and the Auditor's review "
          "and the owner's grant.", "",
          f"Updated {status['generated']}. Agents online: **{status['online']}/{status['of']}**.", "",
          "| agent | online | detail |", "|---|---|---|"]
    L += [f"| {a['name']} | {'yes' if a['online'] else '**no**'} | {a['detail']} |" for a in status["agents"]]
    L += ["", "## Experiment memory", "",
          f"Loop experiments: tested {sum(loop.values())}, dead {loop.get('dead', 0)}, survivors {loop.get('survivor', 0)}, "
          f"inconclusive {loop.get('inconclusive', 0)}, promoted 0. Whole memory: {mem.get('rows')} experiments and ideas "
          f"from every registry, {mem.get('failures')} failure records, {mem.get('postmortems')} post-mortems.", "",
          "| source | rows | trials |", "|---|---|---|"]
    L += [f"| {s['source']} | {s['rows']} | {'-' if s['trials'] is None else s['trials']} |" for s in rep.get("memory_sources") or []]
    L += ["", "## Scoreboard (latest version of each idea, 2007-07 to 2025-11, net of costs)", "",
          "| idea | v | verdict | CAGR | Sharpe | SPY Sharpe | worst fall | deflated Sharpe (family) | (global) | PBO | surface | holdout Sharpe |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in checks:
        L.append(f"| {c['family']} | {c['version']} | {c['verdict']} | {_pct(c['cagr'])} | {_num(c['sharpe'])} | {_num(c['bench_sharpe'])} | "
                 f"{_pct(c['worst_fall'])} | {_num(c['dsr_family'], 3)} at {c['trials_family']} | {_num(c['dsr_global'], 3)} at "
                 f"{c['trials_global']} | {_num(c['pbo'], 2)} | {c['surface']} | {_num(c['holdout_sharpe'])} |")
    L += ["", f"Repository-wide trial count used for the deflated Sharpe ratio: {tr.get('total')} "
          f"({'complete' if tr.get('complete') else 'INCOMPLETE'}). Pass bar: deflated Sharpe at least 0.95 at both counts, "
          "plus every other criterion of the evidence bar (tools/evidence).", "",
          "## Parameter surfaces", ""]
    for c in checks:
        sid, v = c["family"].split(":", 1)[1], c["version"]
        f = NOTES / "charts" / f"{sid}-v{v}-surface.svg"
        if f.exists():
            L.append(f"![{sid} v{v}](charts/{f.name})")
    pf = rep.get("portfolio") or {}
    L += ["", "## Portfolio", ""]
    if pf.get("built"):
        L.append(f"Members {', '.join(pf['members'])}; weights " + ", ".join(f"{k} {v:.0%}" for k, v in pf["weights"].items()) +
                 f"; CAGR {_pct(pf['stats']['cagr'])}, Sharpe {_num(pf['stats']['sharpe'])}, worst fall {_pct(pf['stats']['worst_fall'])}.")
    else:
        L.append(f"No portfolio: {pf.get('why', 'no survivors')}.")
    bm = rep.get("benchmarks") or {}
    if bm:
        L.append(f"Benchmarks over the same window: SPY CAGR {_pct(bm['SPY']['cagr'])}, Sharpe {_num(bm['SPY']['sharpe'])}, "
                 f"worst fall {_pct(bm['SPY']['worst_fall'])}; 60/40 CAGR {_pct(bm['60/40 SPY/IEF']['cagr'])}, Sharpe "
                 f"{_num(bm['60/40 SPY/IEF']['sharpe'])}, worst fall {_pct(bm['60/40 SPY/IEF']['worst_fall'])}.")
    ca = rep.get("correlations_all_tested")
    if ca:
        L += ["", "Correlation of daily returns, every tested idea (information only):", "",
              "| | " + " | ".join(n.split(":")[1] for n in ca["names"]) + " |", "|---" * (len(ca["names"]) + 1) + "|"]
        for a in ca["names"]:
            L.append(f"| {a.split(':')[1]} | " + " | ".join(f"{ca['corr'][a][b]:.2f}" for b in ca["names"]) + " |")
    L += ["", "## Latest post-mortems", ""]
    for p in reversed(pms[-5:]):
        o = outcomes.get(p["postmortem_id"])
        L.append(p.get("text", ""))
        if o:
            L.append(f"\n**Did the patch survive?** {'yes' if o.get('survived') else 'no'}: v{o.get('version')} "
                     f"{o.get('verdict_after')}; validation Sharpe {_num(o.get('validation_sharpe_before'))} -> "
                     f"{_num(o.get('validation_sharpe_after'))}.")
        L.append("")
    pt = rep.get("patterns") or {}
    L += ["## What the failures teach (across strategies)", ""]
    for p in pt.get("patches", []):
        L.append(f"- patch `{p['patch']}`: tried {p['tried']}, improved the validation years {p['improved']}, survived {p['survived']}")
    if pt.get("regimes_that_lose"):
        L.append("- regimes in which strategies lost money: " + "; ".join(f"{k} ({v} strateg{'y' if v == 1 else 'ies'})" for k, v in list(pt["regimes_that_lose"].items())[:8]))
    L += ["", "## Memory map", "", "```mermaid", "graph LR"]
    for n in status["memory_map"]["nodes"]:
        L.append(f'  {n["id"].replace(":", "_").replace("@", "_")}["{n["id"]} {n["verdict"]}"]')
    for a, b in status["memory_map"]["edges"]:
        L.append(f'  {a.replace(":", "_").replace("@", "_")} --> {b.replace(":", "_").replace("@", "_")}')
    L += ["```", "", "## Library", "", "| id | strategy | source | status |", "|---|---|---|---|"]
    for e in library.CATALOG:
        s = e["source"]
        L.append(f"| {e['id']} | {e['name']} | {s['authors']} ({s['year']}), {s.get('section')} | {e['status']} |")
    L += ["", "How it works: PLAYBOOK section 29 and `tools/loop/__init__.py`. Cycles: `Research Loop/Cycles/`.", ""]
    return "\n".join(L)
