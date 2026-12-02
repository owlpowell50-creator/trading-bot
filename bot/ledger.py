"""
ledger.py - the hypothesis ledger: every trading idea ever tested, with its verdict.

Research reads it before proposing or testing anything, so a dead idea is not tested twice.
Each idea gets at most MAX_REWRITES rule changes ("rewrites") after its first test; past that it is
dead whatever the next backtest says - this stops endless tweaking until something fits the past.
File: state/hypotheses.json (committed, read by the vault dashboard).
Every change also rewrites one Obsidian note per idea in Hypotheses/ (H-001.md ...), so the vault's
Hypotheses base, graph and backlinks stay in step:  python -m bot.ledger export
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / "state" / "hypotheses.json"
NOTES = ROOT / "Hypotheses"
MAX_REWRITES = 5
STATUSES = ("alive", "testing", "dead")


def _key(text: str) -> str:
    return " ".join(sorted(set(re.findall(r"[a-z0-9]+", text.lower())) - {"the", "a", "of", "and", "on", "with", "x"}))


def load(path: Path = PATH) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception:  # noqa: BLE001
        return {"max_rewrites": MAX_REWRITES, "entries": []}


def save(d: dict, path: Path = PATH):
    path.write_text(json.dumps(d, indent=1))


def find(d: dict, idea: str):
    k = _key(idea)
    for e in d["entries"]:
        if e.get("key") == k or e["idea"].lower() == idea.lower():
            return e
    return None


def check(idea: str, path: Path = PATH):
    """Before testing: (may_test, entry). A dead idea, or one out of rewrites, may not be re-tested."""
    d = load(path); e = find(d, idea)
    if e is None:
        return True, None
    if e["status"] == "dead" or e.get("rewrites", 0) >= MAX_REWRITES:
        return False, e
    return True, e


def record(idea: str, area: str, status: str, why: str, evidence: str = "", path: Path = PATH, rewrite: bool = False,
           variants: int | None = None):
    """variants: how many versions of the idea were tried before this verdict (for the luck haircut)."""
    assert status in STATUSES
    d = load(path); e = find(d, idea)
    if e is None:
        e = {"id": f"H-{len(d['entries']) + 1:03d}", "idea": idea, "key": _key(idea), "area": area, "rewrites": 0,
             "created": date.today().isoformat()}
        d["entries"].append(e)
    if rewrite:
        e["rewrites"] = e.get("rewrites", 0) + 1
        if e["rewrites"] > MAX_REWRITES:
            status, why = "dead", f"rewrite budget used ({MAX_REWRITES}) - {why}"
    e.update(status=status, why=why, evidence=evidence or e.get("evidence", ""), updated=date.today().isoformat())
    if variants:
        e["variants"] = int(variants)
    save(d, path)
    try:
        export_notes(path)
    except Exception as err:  # noqa: BLE001 - a note that cannot be written must never lose the verdict
        print(f"ledger: notes not exported ({err})")
    return e


# ------------------------------------------------------------------ Obsidian notes, one per idea
CALLOUT = {"dead": "failure", "alive": "success", "testing": "info"}
RELATED = {"day trader": ["17 - Day Trader Research", "12 - Live Day Trading"],
           "long-term": ["18 - Long-Term Research", "01 - How the Bot Works"]}
GENERATED = "generated: bot/ledger.py"


def _q(s) -> str:
    return json.dumps(str(s), ensure_ascii=False)          # a JSON string is a valid YAML string


def note_text(e: dict) -> str:
    st = e.get("status", "testing")
    rel = RELATED.get(e.get("area", ""), ["17 - Day Trader Research", "18 - Long-Term Research"])
    lines = ["---", "categories:", '  - "[[Hypotheses]]"', f"id: {e['id']}", f"idea: {_q(e['idea'])}", f"area: {_q(e.get('area', ''))}",
             f"status: {st}", f"rewrites: {e.get('rewrites', 0)}", f"created: {e.get('created', '')}", f"updated: {e.get('updated', '')}",
             f"why: {_q(e.get('why', ''))}"] + ([f"variants: {e['variants']}"] if e.get("variants") else []) + ["tags:", "  - hypotheses", GENERATED, "---", "",
             f"# {e['id']} {e['idea']}", "",
             f"> [!{CALLOUT.get(st, 'info')}] {st.capitalize()}" + (f" — {e['why']}" if e.get("why") else ""), "",
             f"**Evidence:** {e.get('evidence') or 'none recorded'}", "",
             f"**Area:** {e.get('area', '')} · **Rule changes used:** {e.get('rewrites', 0)} of {MAX_REWRITES} · "
             + (f"**Variants tried:** {e['variants']} · " if e.get("variants") else "") +
             f"**First tested:** {e.get('created', '')} · **Last updated:** {e.get('updated', '')}", "",
             "## Related", "", "- [[Every trading idea is logged before it is tested]]"]
    lines += [f"- [[{r}]]" for r in rel]
    lines += ["", "*Written by bot/ledger.py from state/hypotheses.json. Change the ledger, not this note.*", ""]
    return "\n".join(lines)


def export_notes(path: Path = PATH, out: Path | None = None) -> list[str]:
    """Write Hypotheses/H-xxx.md for every entry; remove notes of entries that no longer exist. Returns changed files."""
    out = out or (NOTES if Path(path) == PATH else Path(path).parent / "Hypotheses")
    out.mkdir(parents=True, exist_ok=True)
    d, changed, keep = load(path), [], set()
    for e in d["entries"]:
        f = out / f"{e['id']}.md"; keep.add(f.name); txt = note_text(e)
        if not f.exists() or f.read_text() != txt:
            f.write_text(txt); changed.append(f.name)
    for f in out.glob("H-*.md"):
        if f.name not in keep and GENERATED in f.read_text():
            f.unlink(); changed.append(f.name)
    return changed


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["export"]:
        ch = export_notes()
        print(f"ledger: {len(load()['entries'])} ideas, {len(ch)} notes written or removed")
    else:
        print("usage: python -m bot.ledger export")
