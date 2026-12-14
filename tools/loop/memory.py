"""Experiment memory: one SQLite database of every experiment the repository has run, and the loop's own log.

The loop's own records go to a hash-chained JSONL file, state/loop/experiments.jsonl (tools/fb46/common.py's chain,
the same one tools.evidence uses): entries are never rewritten, a correction is a new entry. The database,
state/loop/memory.sqlite, is REBUILT from that log and from every registry the repository already keeps, read-only.
The registries stay where they are, with their owners and their own hash chains (they are append-only and some are
frozen), so "merged" means: one store that holds all of them, not a move. The database is not committed (it is
rebuilt in seconds); the JSONL log is.

  source            file                                   what becomes a row
  loop              state/loop/experiments.jsonl           every loop experiment, post-mortem and patch
  ledger            state/hypotheses.json                  every hypothesis and its verdict (the registry of dead ideas)
  fb40 fb46 titan   via tools.research_index               competitions, lab tests, experiments, anomaly ideas,
  fb70 fb71 fb64                                           hypotheses and decision experiments, with trial counts
  evidence          state/evidence/registry.jsonl          pre-registered protocols and their results
  autopsy           state/autopsy/failures.jsonl           every losing trade's failure pattern
  yearsim           state/yearsim/lessons.jsonl            proposed lessons from the one-year replay
  tradelearn        state/tradelearn/proposals.jsonl       rule changes proposed from the bots' own paper trades
  strategy_search   state/strategy_search/results.json     the 525-strategy search (trial count)
  gh_strategies     state/gh_strategies/results.json       the GitHub strategies check

Status words in memory (one vocabulary): idea, testing, survivor (passed the pipeline; NOT adopted: only the owner
marks an idea alive), dead, inconclusive, promoted (only from an owner's grant on record), failure, lesson.

    python -m tools.loop memory build | counts | check "idea" | patterns
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

from tools.fb46 import common as _chain

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "state" / "loop"
LOG = STATE / "experiments.jsonl"
DB = STATE / "memory.sqlite"

SCHEMA = """
CREATE TABLE experiments (
  source TEXT, source_id TEXT, idea TEXT, family TEXT, version INTEGER, parent TEXT, params TEXT,
  period_start TEXT, period_end TEXT, status TEXT, verdict TEXT, reason TEXT, trials INTEGER, results TEXT,
  recorded_at TEXT, PRIMARY KEY (source, source_id));
CREATE TABLE failures (source TEXT, source_id TEXT, strategy TEXT, day TEXT, symbol TEXT, pattern TEXT, tags TEXT,
  result REAL, recorded_at TEXT, PRIMARY KEY (source, source_id));
CREATE TABLE postmortems (source_id TEXT PRIMARY KEY, family TEXT, version INTEGER, losing_trades INTEGER,
  pattern TEXT, patch TEXT, survived INTEGER, improved INTEGER, regime_breaks TEXT, recorded_at TEXT);
CREATE TABLE sources (source TEXT PRIMARY KEY, path TEXT, rows INTEGER, trials INTEGER, problem TEXT);
"""
LEDGER_STATUS = {"dead": "dead", "alive": "promoted", "testing": "testing"}
LOOP_STATUS = {"pass": "survivor", "rejected": "dead", "insufficient evidence": "inconclusive"}
RI_STATUS = {"rejected": "dead", "passed": "survivor", "tested": "inconclusive", "testing": "testing",
             "registered": "testing", "idea": "idea", "unknown": "inconclusive"}


# ----------------------------------------------------------------------------------------------------- the loop's log
def append(kind: str, body: dict, path: Path = LOG) -> dict:
    """Append one record (kind: experiment | postmortem | english | proposal | amendment) to the loop's chained log."""
    return _chain.chain_append(Path(path), dict(body, kind=kind))


def records(path: Path = LOG, kind: Optional[str] = None) -> List[dict]:
    rows = [r["body"] for r in _chain.chain_read(Path(path))]
    return [r for r in rows if kind is None or r.get("kind") == kind]


def verify(path: Path = LOG) -> dict:
    ok, msg = _chain.chain_verify(Path(path)) if Path(path).exists() else (True, "no log yet")
    return {"ok": bool(ok), "detail": msg, "records": len(_chain.chain_read(Path(path)))}


# ----------------------------------------------------------------------------------------------------- importers
def _rows_jsonl(p: Path) -> List[dict]:
    if not p.exists():
        return []
    out = []
    for line in p.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def _imp_loop(root: Path, log: Path):
    exps, pms = [], []
    for r in records(log):
        if r.get("kind") == "experiment":
            exps.append(("loop", r["experiment_id"], r.get("idea"), r.get("family"), r.get("version"), r.get("parent"),
                         json.dumps(r.get("params")), r.get("period", [None, None])[0], r.get("period", [None, None])[1],
                         r.get("status"), r.get("verdict"), r.get("reason"), r.get("trials"), json.dumps(r.get("results")),
                         r.get("recorded_at")))
        elif r.get("kind") == "postmortem":
            pms.append((r["postmortem_id"], r.get("family"), r.get("version"), r.get("losing_trades"), r.get("pattern"),
                        json.dumps(r.get("patch")), None, None, json.dumps(r.get("regime_breaks")), r.get("recorded_at")))
        elif r.get("kind") == "patch_outcome":
            pms.append(("outcome:" + r["postmortem_id"], r.get("family"), r.get("version"), None, r.get("pattern"),
                        json.dumps(r.get("patch")), int(bool(r.get("survived"))), int(bool(r.get("improved"))), None,
                        r.get("recorded_at")))
    return exps, pms


def _imp_ledger(root: Path):
    try:
        d = json.loads((root / "state" / "hypotheses.json").read_text())
    except Exception as e:  # noqa: BLE001
        return None, f"ledger unreadable: {type(e).__name__}"
    return [("ledger", h["id"], h.get("idea"), h.get("area") or h.get("bot"), None, None, None, None, None,
             LEDGER_STATUS.get(h.get("status"), "testing"), h.get("status"), h.get("why"), int(h.get("variants") or 1),
             json.dumps({"evidence": h.get("evidence")}), h.get("updated")) for h in d.get("entries", [])], None


def _imp_index(root: Path):
    try:
        from tools import research_index as RI
    except ImportError as e:
        return [], {}, [f"tools.research_index not importable: {e}"]
    ix = RI.build(root)
    rows = [(e["source"], str(e["id"]), e["title"], None, None, None, None, None, None, RI_STATUS.get(e["status"], "inconclusive"),
             e["source_status"], None, e["trials"], None, e["updated"]) for e in ix["entries"] if e["source"] != "ledger"]
    return rows, ix["trials"]["by_source"], ix["problems"]


def _imp_evidence(root: Path):
    out = []
    rows = _rows_jsonl(root / "state" / "evidence" / "registry.jsonl")
    done = {(r.get("body") or {}).get("protocol_id"): (r.get("body") or {}).get("verdict") for r in rows
            if (r.get("body") or {}).get("kind") == "result"}
    for r in rows:
        b = r.get("body") or {}
        if b.get("kind") == "protocol":
            sp = b.get("spec") or {}
            v = done.get(b["protocol_id"])
            out.append(("evidence", b["protocol_id"], sp.get("hypothesis"), (sp.get("trial_family") or {}).get("name"), None,
                        None, None, None, None, LOOP_STATUS.get(v, "testing") if v else "testing", v or "registered", None, (sp.get("trial_family") or {}).get("trials"),
                        None, r.get("recorded_at")))
        elif b.get("kind") == "result":
            continue                                    # the verdict is on the protocol's row
    return out


def _imp_failures(root: Path):
    out = []
    for r in _rows_jsonl(root / "state" / "autopsy" / "failures.jsonl"):
        d = r.get("data") or {}
        if r.get("kind") == "failure":
            out.append(("autopsy", r["id"], d.get("strategy"), d.get("date"), d.get("symbol"), d.get("pattern"),
                        json.dumps(d.get("tags")), d.get("r"), r.get("recorded_at")))
    return out


def _imp_lessons(root: Path):
    out = []
    for r in _rows_jsonl(root / "state" / "yearsim" / "lessons.jsonl"):
        d = r.get("data") or {}
        out.append(("yearsim", r["id"], d.get("title"), d.get("strategy"), None, None, None, None, None, "lesson",
                    d.get("status"), d.get("subcategory"), 0, None, r.get("recorded_at")))
    return out


def _imp_tradelearn(root: Path):
    """Rule changes proposed from the bots' own trades (tools/tradelearn): one row per proposal, its stage as status."""
    out, props = [], {}
    for r in _rows_jsonl(root / "state" / "tradelearn" / "proposals.jsonl"):
        d = r.get("data") or {}
        if r.get("kind") == "proposal":
            props[r["id"]] = [d, "idea", r.get("recorded_at")]
        elif r.get("kind") == "stage" and r.get("ref") in props and d.get("state") == "FAIL":
            props[r["ref"]][1] = "dead"
    for pid, (d, status, at) in props.items():
        out.append(("tradelearn", pid, d.get("rule_text"), d.get("strategy"), None, None, json.dumps(d.get("rule")), None, None,
                    status, None, json.dumps(d.get("finding")), 1, None, at))
    return out


def _imp_summaries(root: Path):
    out, trials = [], {}
    for name, rel, key in (("strategy_search", "state/strategy_search/results.json", "trials_total"),
                           ("gh_strategies", "state/gh_strategies/results.json", "n_tests")):
        try:
            d = json.loads((root / rel).read_text())
        except Exception:  # noqa: BLE001
            continue
        n = d.get(key)
        n = n if isinstance(n, int) else (sum(v for v in n.values() if isinstance(v, int)) if isinstance(n, dict) else None)
        trials[name] = n
        out.append((name, name, f"{name} (see its note)", None, None, None, None, None, None, "dead", "summary",
                    "every pick of this search is in the ledger", n, None, d.get("generated")))
    return out, trials


def build(root: Path = ROOT, db: Optional[Path] = None, log: Optional[Path] = None) -> dict:
    """Rebuild the database from the log and every registry. Returns the counts and any problem (never hidden)."""
    root = Path(root)
    db = Path(db or (root / "state" / "loop" / "memory.sqlite"))
    log = Path(log or (root / "state" / "loop" / "experiments.jsonl"))
    db.parent.mkdir(parents=True, exist_ok=True)
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    problems, src = [], []
    exps, pms = _imp_loop(root, log)
    led, p = _imp_ledger(root)
    if p:
        problems.append(p)
    ix_rows, ix_trials, ix_prob = _imp_index(root)
    problems += ix_prob
    ev = _imp_evidence(root)
    sums, sum_trials = _imp_summaries(root)
    ins = "INSERT OR REPLACE INTO experiments VALUES (" + ",".join("?" * 15) + ")"
    for name, rows in (("loop", exps), ("ledger", led or []), ("index", ix_rows), ("evidence", ev),
                       ("yearsim", _imp_lessons(root)), ("tradelearn", _imp_tradelearn(root)), ("summaries", sums)):
        con.executemany(ins, rows)
    con.executemany("INSERT OR REPLACE INTO failures VALUES (?,?,?,?,?,?,?,?,?)", _imp_failures(root))
    con.executemany("INSERT OR REPLACE INTO postmortems VALUES (?,?,?,?,?,?,?,?,?,?)", pms)
    for s, path in (("loop", "state/loop/experiments.jsonl"), ("ledger", "state/hypotheses.json"),
                    ("evidence", "state/evidence/registry.jsonl"), ("autopsy", "state/autopsy/failures.jsonl"),
                    ("yearsim", "state/yearsim/lessons.jsonl"), ("tradelearn", "state/tradelearn/proposals.jsonl")):
        n = con.execute("SELECT COUNT(*) FROM failures WHERE source=?" if s == "autopsy" else
                        "SELECT COUNT(*) FROM experiments WHERE source=?", (s,)).fetchone()[0]
        t = None if s == "autopsy" else con.execute("SELECT COALESCE(SUM(trials),0) FROM experiments WHERE source=?", (s,)).fetchone()[0]
        src.append((s, path, n, t, None if (root / path).exists() else "missing"))
    for s, t in ix_trials.items():
        if s == "ledger":
            continue
        n = con.execute("SELECT COUNT(*) FROM experiments WHERE source=?", (s,)).fetchone()[0]
        src.append((s, f"via tools.research_index", n, t, None if t is not None else "missing or unreadable"))
    for s, t in sum_trials.items():
        src.append((s, f"state/{s}/results.json", 1, t, None))
    con.executemany("INSERT OR REPLACE INTO sources VALUES (?,?,?,?,?)", src)
    con.commit()
    out = counts(con)
    out["problems"] = problems
    con.close()
    return out


def connect(db: Path = DB, root: Path = ROOT) -> sqlite3.Connection:
    if not Path(db).exists():
        build(root, db)
    return sqlite3.connect(db)


def counts(con: sqlite3.Connection) -> dict:
    by = dict(con.execute("SELECT status, COUNT(*) FROM experiments GROUP BY status").fetchall())
    loop = dict(con.execute("SELECT status, COUNT(*) FROM experiments WHERE source='loop' GROUP BY status").fetchall())
    return {"rows": con.execute("SELECT COUNT(*) FROM experiments").fetchone()[0], "by_status": by, "loop": loop,
            "failures": con.execute("SELECT COUNT(*) FROM failures").fetchone()[0],
            "postmortems": con.execute("SELECT COUNT(*) FROM postmortems WHERE source_id NOT LIKE 'outcome:%'").fetchone()[0],
            "sources": [dict(zip(("source", "path", "rows", "trials", "problem"), r)) for r in con.execute("SELECT * FROM sources")]}


# ----------------------------------------------------------------------------------------------------- before a test
STOP = set("a an the of on in at to for and or with by from is are be it its this that than as into after before over "
           "under per vs versus using use does do when what which hold buy sell daily monthly".split())


def _words(t: str) -> set:
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", str(t).lower()) if w not in STOP and len(w) > 1}


def check(idea: str, family: Optional[str] = None, version: int = 1, con: Optional[sqlite3.Connection] = None,
          threshold: float = 0.5) -> dict:
    """Before anything is tested. Blocks:
      - the same family and version already tested by the loop (a rerun is a new version, never the same one again);
      - a family whose versions are all dead and whose patch budget is used up (critic.MAX_VERSION);
      - an idea whose words match a DEAD entry anywhere in memory at `threshold` or more, unless it is a patched
        version of a loop family (the patch is what is new, and it counts as a trial).
    Warns (does not block) on a weaker match, and lists the patches that never helped before (known mistakes)."""
    from . import critic
    own = con is None
    con = con or connect()
    want = _words(idea)
    hits = []
    for src, sid, text, status in con.execute("SELECT source, source_id, idea, status FROM experiments WHERE idea IS NOT NULL"):
        have = _words(text)
        if len(want) < 2 or not have:
            continue
        sc = len(want & have) / len(want)
        if sc >= 0.3 and len(want & have) >= 2:
            hits.append({"source": src, "id": sid, "status": status, "score": round(sc, 2), "idea": str(text)[:160]})
    hits.sort(key=lambda h: -h["score"])
    block = None
    if family:
        same = con.execute("SELECT source_id, status FROM experiments WHERE source='loop' AND family=? AND version=?",
                           (family, version)).fetchall()
        if same:
            block = f"{family} v{version} was already tested ({same[0][0]}, {same[0][1]}): a rerun must be a new version"
        vers = con.execute("SELECT version, status FROM experiments WHERE source='loop' AND family=?", (family,)).fetchall()
        if not block and vers and all(s == "dead" for _, s in vers) and max(v for v, _ in vers) >= critic.MAX_VERSION:
            block = f"{family}: every version up to v{critic.MAX_VERSION} is dead and the patch budget is used up"
    dead = [h for h in hits if h["status"] == "dead" and h["score"] >= threshold and h["source"] != "loop"]
    if not block and dead and version == 1:
        block = f"matches a dead idea: {dead[0]['source']} {dead[0]['id']} ({dead[0]['score']:.0%} of the words): {dead[0]['idea']}"
    known = [p for p in patterns(con)["patches"] if p["tried"] >= 2 and p["improved"] == 0]
    if own:
        con.close()
    return {"blocked": block is not None, "why": block, "similar": hits[:8],
            "known_mistakes": [f"patch '{p['patch']}' was tried {p['tried']} times and never improved the validation years" for p in known]}


def patterns(con: Optional[sqlite3.Connection] = None) -> dict:
    """What the post-mortems teach across strategies: which patches helped, which regimes break things."""
    own = con is None
    con = con or connect()
    patches: Dict[str, dict] = {}
    for pid, fam, pat, patch, surv, imp in con.execute(
            "SELECT source_id, family, pattern, patch, survived, improved FROM postmortems WHERE source_id LIKE 'outcome:%'"):
        name = (json.loads(patch) or {}).get("name") if patch else None
        p = patches.setdefault(name or "?", {"patch": name or "?", "tried": 0, "improved": 0, "survived": 0, "families": []})
        p["tried"] += 1
        p["improved"] += int(imp or 0)
        p["survived"] += int(surv or 0)
        if fam not in p["families"]:
            p["families"].append(fam)
    regimes: Dict[str, int] = {}
    for (rb,) in con.execute("SELECT regime_breaks FROM postmortems WHERE regime_breaks IS NOT NULL"):
        for k in json.loads(rb) or []:
            k = str(k).split(":")[0]
            regimes[k] = regimes.get(k, 0) + 1
    fail = dict(con.execute("SELECT pattern, COUNT(*) FROM failures GROUP BY pattern ORDER BY 2 DESC").fetchall())
    if own:
        con.close()
    return {"patches": sorted(patches.values(), key=lambda p: -p["tried"]), "regimes_that_lose": regimes,
            "failure_patterns": fail}
