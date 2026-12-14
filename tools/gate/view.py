"""The version history per strategy: a card for the research-loop dashboard and the note "Research Loop/Version History.md".

Read only from state/gate/versions.jsonl and state/strategy_config.json; a missing source shows a dash.
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Optional

from . import registry as R, shadow as SH

ROOT = Path(__file__).resolve().parents[2]
NOTE = ROOT / "Research Loop" / "Version History.md"
COL = {"live": "#22c55e", "promoted": "#22c55e", "gate_passed": "#38bdf8", "shadow": "#38bdf8", "ready_for_approval": "#38bdf8",
       "proposed": "#f59e0b", "approved_waiting_engineering": "#f59e0b", "registered": "#94a3b8", "retired": "#94a3b8",
       "rolled_back": "#a78bfa", "gate_failed": "#ef4444", "shadow_failed": "#ef4444", "rejected": "#ef4444"}
LABEL = {"gate_failed": "gate failed", "gate_passed": "gate passed", "shadow_failed": "shadow failed",
         "ready_for_approval": "ready for approval", "proposed": "on approval list",
         "approved_waiting_engineering": "approved, needs engineering", "rolled_back": "restored by rollback"}


def _e(x) -> str:
    return html.escape(str(x))


def _f(x, pct=False):
    if x is None:
        return "–"
    return f"{x:+.1%}" if pct else f"{x:.2f}"


def rows(path: Optional[Path] = None, cfg_path: Optional[Path] = None) -> list:
    out = []
    for s in R.strategies(path):
        for h in R.history(s, path, cfg_path):
            sp = h["spec"]
            ev = sp.get("evidence") or {}
            gates = [e for e in h["events"] if e["kind"] == "gate" and e.get("candidate") == h["key"]]
            decs = [e for e in h["events"] if e["kind"] == "decision" and e.get("key") == h["key"]]
            sr = [e for e in h["events"] if e["kind"] == "shadow_result" and e.get("candidate") == h["key"]]
            g = gates[-1] if gates else None
            oos = (g or {}).get("facts", {}).get("oos") or {}
            why = (decs[-1]["why"] if decs else (sr[-1]["why"] if sr else (
                ("gate: " + ("passed" if g["passed"] else "failed " + ", ".join(g["failed"]))) if g else "")))
            out.append({"strategy": s, "key": h["key"], "version": h["version"], "stage": h["stage"],
                        "registered": sp.get("recorded_at", "")[:10], "spec_hash": sp["spec_hash"][:10],
                        "params": sp.get("params"), "period": sp.get("data_period"),
                        "pipeline": ev.get("verdict") or ("live rule" if sp.get("live_at_registration") else "–"),
                        "holdout_sharpe": (ev.get("holdout") or {}).get("strategy_sharpe"),
                        "gate": None if not g else ("pass" if g["passed"] else "fail"), "gate_vs": (g or {}).get("incumbent"),
                        "oos_diff": (oos or {}).get("sharpe_diff"),
                        "shadow_days": h["shadow_days"], "why": why,
                        "when": (decs[-1]["at"] if decs else (g["at"] if g else sp.get("recorded_at", "")))[:10]})
    return out


def card(path: Optional[Path] = None, cfg_path: Optional[Path] = None) -> str:
    """The dashboard card: one block per strategy, newest version first."""
    try:
        rs = rows(path, cfg_path)
    except Exception as e:  # noqa: BLE001 - the dashboard never breaks on this card
        return f'<div class="empty">Version history unavailable: {_e(type(e).__name__)}</div>'
    if not rs:
        return '<div class="empty">Version history: no versions registered yet (python -m tools.gate seed)</div>'
    live = {b: R.live_keys(b, cfg_path) for b in R.BOTS}
    head = " · ".join(f"{b}: {_e(', '.join(v) if v else 'cash / no-trade policy')}" for b, v in live.items())
    counts = {}
    for r in rs:
        counts[r["stage"]] = counts.get(r["stage"], 0) + 1
    kpi = "".join(f'<div><b style="color:{COL.get(k, "#94a3b8")}">{v}</b><span>{_e(LABEL.get(k, k))}</span></div>'
                  for k, v in sorted(counts.items(), key=lambda x: -x[1]))
    by = {}
    for r in rs:
        by.setdefault(r["strategy"], []).append(r)
    order = sorted(by, key=lambda s: (0 if any(x["stage"] in ("live", "shadow", "proposed", "ready_for_approval", "gate_passed")
                                                for x in by[s]) else 1, s))
    blocks = []
    for s in order:
        vs = sorted(by[s], key=lambda x: -x["version"])
        tr = "".join(
            f'<tr><td><b>v{r["version"]}</b></td><td><span style="color:{COL.get(r["stage"], "#94a3b8")}">● {_e(LABEL.get(r["stage"], r["stage"]))}</span></td>'
            f'<td>{_e(r["registered"])}</td><td title="{_e(r["params"])}"><code>{_e(r["spec_hash"])}</code></td>'
            f'<td>{_e(r["pipeline"])}</td><td>{_f(r["holdout_sharpe"])}</td>'
            f'<td>{_e(r["gate"] or "–")}{"" if not r["gate_vs"] else " vs " + _e(r["gate_vs"])}</td><td>{_f(r["oos_diff"])}</td>'
            f'<td>{r["shadow_days"] or "–"}</td><td>{_e(r["when"])}</td><td class="why">{_e(r["why"][:220])}</td></tr>' for r in vs)
        blocks.append(f'<details{" open" if vs[0]["stage"] in ("live", "shadow", "proposed") else ""}><summary><b>{_e(s)}</b> · '
                      f'{len(vs)} version{"s" if len(vs) > 1 else ""} · newest {_e(LABEL.get(vs[0]["stage"], vs[0]["stage"]))}</summary>'
                      f'<div class="table-wrap"><table><tr><th>ver</th><th>stage</th><th>frozen</th><th>spec</th><th>pipeline</th>'
                      f'<th>holdout Sharpe</th><th>gate</th><th>OOS Sharpe gain</th><th>shadow days</th><th>decided</th>'
                      f'<th>why</th></tr>{tr}</table></div></details>')
    shadows = SH.active(path)
    sh = "".join(f'<div><b>{_e(x["data"]["candidate"])}</b><span>shadow vs {_e(x["data"]["incumbent"])}: '
                 f'{SH.summary(x["data"]["candidate"], path)["days"]}/{x["data"]["min_days"]} days</span></div>' for x in shadows) \
        or '<div><b>none</b><span>in shadow now</span></div>'
    return (f'<div class="sub">Live on paper now: {head}. Every version is frozen with its rules, parameters, universe, data '
            f'period and evidence; any earlier live version is one command away (python -m tools.gate rollback).</div>'
            f'<div class="kpi">{kpi}</div><div class="kpi" style="margin-top:8px">{sh}</div>'
            f'<style>#version-history details{{border-bottom:1px solid #1e293b;padding:6px 0}} #version-history td.why{{max-width:420px}}</style>'
            f'{"".join(blocks)}')


def note(path: Optional[Path] = None, cfg_path: Optional[Path] = None, out: Path = NOTE) -> Path:
    rs = rows(path, cfg_path)
    live = {b: R.live_keys(b, cfg_path) for b in R.BOTS}
    lines = ["---", "categories:", '  - "[[Bot docs]]"', "type: version-history", "tags:", "  - version-gate", "---", "",
             "# Version History", "",
             "Generated by `python -m tools.gate note` from `state/gate/versions.jsonl` (hash chain). Do not edit by hand.", "",
             "> [!info] Live on paper", ">"]
    for b, v in live.items():
        lines.append(f"> - **{b}**: {', '.join(v) if v else 'cash / no-trade policy (no strategy version live)'}")
    lines += ["", "How a version moves: frozen spec → evidence pipeline → gate (beats the live version out of sample, after "
              "costs, same days, overfitting audit passed, trials counted) → shadow beside the live version → the owner's "
              "approval list → promoted. See [[PLAYBOOK]] section 34.", ""]
    by = {}
    for r in rs:
        by.setdefault(r["strategy"], []).append(r)
    for s in sorted(by):
        lines += [f"## {s}", "", "| ver | stage | frozen | spec | pipeline | holdout Sharpe | gate | shadow days | why |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for r in sorted(by[s], key=lambda x: x["version"]):
            why = (r["why"] or "").replace("|", "/")[:200]
            lines.append(f"| v{r['version']} | {LABEL.get(r['stage'], r['stage'])} | {r['registered']} | `{r['spec_hash']}` | "
                         f"{r['pipeline']} | {_f(r['holdout_sharpe'])} | {r['gate'] or '–'} | {r['shadow_days'] or '–'} | {why} |")
        lines.append("")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines))
    return out
