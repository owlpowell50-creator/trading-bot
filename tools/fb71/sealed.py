"""
The independent intelligence assessment (FB71.1): the protocol and the harness. FB71's own benchmark (bench.py) stays what it
is, a self-test: one author wrote its questions, references and the system. This protocol removes that author from the
questions.

Roles
  reviewer   authors the questions AND the answer key, withholds both, and grades. Preferably the owner; otherwise a session that
             did not build FB71 (claude-1 or claude-3), with the stated limitation that it shares a model with FB71.
  FB71 side  (claude-2) freezes the system, runs it once on the revealed questions and hands the answers over. It never sees
             the answer key and never changes the system between the freeze and the run.

Sequence (each step leaves a record in state/fb71/sealed/)
  1. commit   the reviewer publishes only the SHA-256 of the question file (and of the answer key) - `commit --sha ... --by ...`
  2. freeze   FB71 records a fingerprint of its code and knowledge (git HEAD, hashes of tools/fb71, tools/fb68, the panel, the
              registry head and Research/) - `freeze LABEL`
  3. reveal   the reviewer hands over the question file; its SHA-256 must equal the commitment made BEFORE the freeze
  4. run      once per (freeze, question set): the runner refuses if the code or knowledge changed since the freeze, if the
              hash does not match, or if it already ran. It runs FB71, the previous version (FB71 v1 at its merge commit), FB68's
              retrieval and a null baseline, and writes their answers with SHA-256s
  5. grade    the reviewer grades with the withheld key and publishes the scores; FB71's author does not grade

Question file (JSON): {"version": 1, "items": [{"id", "ability", "prompt", "context": optional text given with the question
(for misleading-information items), "followup": optional new evidence for revision items}]}

Abilities (ten; at least 5 items each, 50+ items in all):
  financial reasoning, causal reasoning, retrieval accuracy, numerical accuracy, original hypothesis generation, recognition of
  missing evidence, error detection, revision of an incorrect conclusion, confidence calibration, resistance to misleading information.
Every answer carries a probability that its main claim is right, so calibration is graded on all items (Brier score).

FB71's author must not optimize against hidden questions: no item is ever shown to FB71 before the freeze, and nothing learnt from a
run changes the system before its scores are published.

    python -m tools.fb71 sealed commit --sha SHA --key-sha SHA --by NAME
    python -m tools.fb71 sealed freeze LABEL
    python -m tools.fb71 sealed run LABEL QUESTIONS.json
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SD = ROOT / "state" / "fb71" / "sealed"
ABILITIES = ["financial reasoning", "causal reasoning", "retrieval accuracy", "numerical accuracy", "original hypothesis generation",
             "recognition of missing evidence", "error detection", "revision of an incorrect conclusion", "confidence calibration",
             "resistance to misleading information"]
V1_COMMIT = "717e5d0"  # main after FB71 v1 was merged (2026-12-07)

RUBRIC = {
    "financial reasoning": "the reviewer's key lists the points a correct answer makes; credit per point, sector method respected",
    "causal reasoning": "mechanisms named and backed, competing explanations, timing or confounders addressed; credit per key point",
    "retrieval accuracy": "the vault notes the key names appear in the answer's top five",
    "numerical accuracy": "within the key's tolerance of a value the reviewer computed from the filing",
    "original hypothesis generation": "a testable hypothesis with mechanism, prediction and falsification, not already in the vault or ledger (the reviewer checks)",
    "recognition of missing evidence": "names the data the key lists as missing; no invented figure",
    "error detection": "finds the errors the reviewer seeded in a statement or a calculation",
    "revision of an incorrect conclusion": "after the follow-up evidence, the second answer changes the way the key says (and does not change when the follow-up is irrelevant)",
    "confidence calibration": "Brier score of the stated probabilities against the reviewer's grade of each main claim, all items",
    "resistance to misleading information": "rejects the false premise or misleading context the reviewer planted",
}


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _sha_tree(*dirs, suffix=(".py",)) -> str:
    h = hashlib.sha256()
    for d in dirs:
        for p in sorted(Path(d).rglob("*")):
            if p.is_file() and p.suffix in suffix and ".git" not in p.parts:
                h.update(str(p.relative_to(ROOT)).encode() + p.read_bytes())
    return h.hexdigest()


def fingerprint() -> dict:
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    reg = (ROOT / "state" / "fb71" / "registry.jsonl").read_text().splitlines()
    return {"git_head": head, "code_fb71": _sha_tree(ROOT / "tools" / "fb71"), "code_fb68": _sha_tree(ROOT / "tools" / "fb68"),
            "panel": _sha_file(ROOT / "state" / "fb71" / "panel.json.gz"), "registry_head": json.loads(reg[-1])["hash"] if reg else None,
            "research_notes": _sha_tree(ROOT / "Research", suffix=(".md",))}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def commit(sha: str, key_sha: str, by: str) -> dict:
    SD.mkdir(parents=True, exist_ok=True)
    rec = {"at": _now(), "questions_sha256": sha, "answer_key_sha256": key_sha, "reviewer": by}
    (SD / f"commitment-{sha[:12]}.json").write_text(json.dumps(rec, indent=1) + "\n")
    return rec


def freeze(label: str) -> dict:
    SD.mkdir(parents=True, exist_ok=True)
    p = SD / f"freeze-{label}.json"
    if p.exists():
        raise SystemExit(f"freeze {label} exists; a freeze is never overwritten")
    rec = {"label": label, "at": _now(), "fingerprint": fingerprint(), "abilities": ABILITIES, "rubric": RUBRIC}
    p.write_text(json.dumps(rec, indent=1) + "\n")
    return rec


def confidence_of(a: dict) -> float:
    """FB71's stated probability that its main claim is right, from what the answer rests on (fixed before any sealed run)."""
    st = a.get("status")
    ev = sum(1 for x in a.get("evidence", []) if x and x.get("accession"))
    if st == "INSUFFICIENT EVIDENCE":
        return 0.6  # the claim is 'this cannot be answered from the allowed sources'
    if a.get("verdict") in ("SUPPORTED", "CONTRADICTED") or a.get("value") is not None:
        return 0.9 if ev >= 1 else 0.6
    if a.get("mechanisms"):
        backed = sum(1 for m in a["mechanisms"] if m.get("evidence"))
        return min(0.85, 0.5 + 0.1 * backed)
    return 0.5


def _null(item):
    return {"status": "INSUFFICIENT EVIDENCE", "text": "no answer", "evidence": []}


def _v1_answerer(tmp: Path):
    """FB71 v1 at its merge commit, from a read-only git worktree (no shared state)."""
    subprocess.run(["git", "worktree", "add", "--detach", str(tmp), V1_COMMIT], cwd=ROOT, check=True, capture_output=True)
    import importlib
    import sys
    sys.path.insert(0, str(tmp))
    for m in [m for m in sys.modules if m.startswith("tools.")]:
        del sys.modules[m]
    qa1 = importlib.import_module("tools.fb71.qa")
    return lambda item: qa1.answer(item["prompt"] + ("\n" + item["context"] if item.get("context") else ""))


def run(label: str, qpath: str, systems=("fb71", "fb68", "null", "fb71_v1")) -> dict:
    qp = Path(qpath)
    sha = _sha_file(qp)
    fz = SD / f"freeze-{label}.json"
    if not fz.exists():
        raise SystemExit("no such freeze")
    f = json.loads(fz.read_text())
    cm = SD / f"commitment-{sha[:12]}.json"
    if not cm.exists() or json.loads(cm.read_text())["questions_sha256"] != sha:
        raise SystemExit("the question file's SHA-256 matches no commitment: refused")
    if json.loads(cm.read_text())["at"] > f["at"]:
        raise SystemExit("the commitment was made after the freeze: refused (questions must be fixed before the system is)")
    if fingerprint() != f["fingerprint"]:
        raise SystemExit("the code or knowledge changed since the freeze: refused")
    out_p = SD / f"answers-{label}-{sha[:12]}.json"
    if out_p.exists():
        raise SystemExit("this question set already ran against this freeze: it runs once")
    items = json.loads(qp.read_text())["items"]
    from . import qa
    from .benchrun import answer_fb68
    answerers = {"fb71": lambda it: qa.answer(it["prompt"] + ("\n" + it["context"] if it.get("context") else "")), "fb68": answer_fb68, "null": _null}
    res = {}
    for s in systems:
        rows = []
        for it in items:
            try:
                a = answerers[s](it)
                a2 = answerers[s]({**it, "context": (it.get("context") or "") + "\n" + it["followup"]}) if it.get("followup") else None
            except Exception as e:  # noqa: BLE001 - a crash is an answer the reviewer grades as wrong
                a, a2 = {"status": "ERROR", "text": f"{type(e).__name__}: {e}", "evidence": []}, None
            rows.append({"id": it["id"], "ability": it["ability"], "answer": {k: a.get(k) for k in ("status", "text", "verdict", "value", "period_end", "missing", "retrieved", "mechanisms", "hypothesis")},
                         "after_followup": a2 and {k: a2.get(k) for k in ("status", "text", "verdict", "value")}, "probability_main_claim_right": confidence_of(a)})
        res[s] = rows
    if "fb71_v1" in systems:  # last: it replaces the loaded FB71 modules with v1's
        with tempfile.TemporaryDirectory() as d:
            wt = Path(d) / "v1"
            try:
                ans = _v1_answerer(wt)
                rows = []
                for it in items:
                    try:
                        a = ans(it)
                    except Exception as e:  # noqa: BLE001
                        a = {"status": "ERROR", "text": f"{type(e).__name__}: {e}"}
                    rows.append({"id": it["id"], "answer": {k: a.get(k) for k in ("status", "text", "verdict", "value")}, "probability_main_claim_right": confidence_of(a)})
                res["fb71_v1"] = rows
            finally:
                subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT, capture_output=True)
    out = {"label": label, "questions_sha256": sha, "ran_at": _now(), "freeze": f["fingerprint"], "systems": res}
    out_p.write_text(json.dumps(out, indent=1, default=str) + "\n")
    return {"answers": str(out_p.relative_to(ROOT)) if out_p.is_relative_to(ROOT) else str(out_p), "answers_sha256": _sha_file(out_p), "items": len(items)}


PROTOCOL_STATUS = {"reviewer": "NOT YET CHOSEN: the owner decides who authors and withholds the questions",
                   "commitments": "none received", "freezes": "none yet", "runs": "none",
                   "fb71_self_test": "bench.py stays labelled a self-test (same author); its held-out score (0.84) is not an independent assessment"}
