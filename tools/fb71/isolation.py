"""
Test isolation audit (FB71.2, Phase 1): which self-tests write inside the repository?

Background: on 7 Dec 2026 an FB71.1 self-test called the ten-perspective lab on MSFT with its default arguments; the
lab wrote state/fb71/lab/MSFT.json, a real research-state path, and the file was committed (bff65dc) and removed
again (f5c41e5). Incident record: state/fb71/incidents/INC-71-001.json.

This tool gives evidence instead of assurance. It runs the self-tests in a child process with a Python audit hook
(PEP 578) that records every file opened for writing, created, renamed or removed under the repository root, by the
test that was running, including Python child processes started by a test (the hook is installed through a
sitecustomize module on PYTHONPATH). It also hashes every file in the working tree before and after, which catches
writes by non-Python children and proves whether anything changed.

    python -m tools.fb71 isolation            # FB71's own test modules (fast; used by check_done)
    python -m tools.fb71 isolation all        # every test module (about two minutes); other bots' modules are reported, never changed

Nothing here edits a test or a record. The enforcing guard that makes BOT 2's own test modules fail on such a write
is tests/_isolation.py.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OWN = ["test_fb71", "test_fb68", "test_fb64", "test_fb66", "test_fb67", "test_titan", "test_technical"]  # BOT 2's test modules
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv"}

HOOK = r'''
import json, os, sys
_ROOT = os.environ.get("FB71_AUDIT_ROOT", "")
_LOG = os.environ.get("FB71_AUDIT_LOG", "")
_CUR = os.environ.get("FB71_AUDIT_CURRENT", "")
_W = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
_EV = {"os.remove", "os.rename", "os.mkdir", "os.rmdir", "os.truncate", "shutil.copyfile", "shutil.move", "shutil.rmtree", "sqlite3.connect", "os.symlink", "os.link"}
def _path(p):
    try:
        if isinstance(p, bytes):
            p = p.decode("utf-8", "replace")
        if isinstance(p, int) or p is None:
            return None
        return os.path.realpath(os.fspath(p))
    except Exception:
        return None
def _hook(event, args):
    if not _ROOT or not _LOG:
        return
    paths, how = [], event
    if event == "open":
        p, mode, flags = (list(args) + [None, None, None])[:3]
        w = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (mode is None and isinstance(flags, int) and (flags & _W))
        if not w:
            return
        paths, how = [p], "open:" + (mode if isinstance(mode, str) else "flags")
    elif event in ("os.remove", "os.rmdir") and len(args) > 1 and args[1] not in (None, -1):
        return                                 # relative to a directory handle (tempfile clean-up): not resolvable, and never under the repository by name
    elif event == "os.mkdir" and len(args) > 2 and args[2] not in (None, -1):
        return
    elif event == "os.rename" and len(args) > 3 and (args[2] not in (None, -1) or args[3] not in (None, -1)):
        return
    elif event in ("shutil.copyfile", "os.symlink", "os.link"):
        paths = [args[1]]                      # the destination; the source is only read
    elif event in ("os.rename", "shutil.move"):
        paths = [a for a in args[:2]]          # the source disappears and the destination appears
    elif event in _EV:
        paths = [args[0]]
    else:
        return
    for p in paths:
        rp = _path(p)
        if not rp or not rp.startswith(_ROOT + os.sep) or "__pycache__" in rp or rp.endswith(".pyc") or (os.sep + ".git" + os.sep) in rp:
            continue
        cur = ""
        try:
            with open(_CUR) as fh:
                cur = fh.read().strip()
        except Exception:
            pass
        try:
            fd = os.open(_LOG, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            os.write(fd, (json.dumps({"test": cur, "event": how, "path": rp[len(_ROOT) + 1:], "pid": os.getpid()}) + "\n").encode())
            os.close(fd)
        except Exception:
            pass
sys.addaudithook(_hook)
'''

CHILD = r'''
import os, sys, unittest
root, cur, mods = sys.argv[1], os.environ["FB71_AUDIT_CURRENT"], sys.argv[2:]
os.chdir(root)
sys.path.insert(0, root)
sys.path.insert(0, os.path.join(root, "tests"))
class R(unittest.TextTestResult):
    def startTest(self, test):
        fd = os.open(cur, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600); os.write(fd, test.id().encode()); os.close(fd)
        super().startTest(test)
    def stopTest(self, test):
        super().stopTest(test)
        fd = os.open(cur, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600); os.write(fd, b"(between tests)"); os.close(fd)
loader = unittest.defaultTestLoader
suite = loader.discover(os.path.join(root, "tests")) if not mods else unittest.TestSuite(loader.loadTestsFromName(m) for m in mods)
res = unittest.TextTestRunner(resultclass=R, verbosity=0, stream=open(os.devnull, "w")).run(suite)
print("RESULT", res.testsRun, len(res.failures), len(res.errors), len(res.skipped))
'''


def snapshot(root: Path = ROOT) -> dict:
    out = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith(".pyc"):
                continue
            p = Path(dp) / f
            try:
                out[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
            except OSError:
                pass
    return out


def tracked(root: Path = ROOT) -> set:
    o = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True).stdout
    return set(o.splitlines())


def audit(modules=None, timeout: int = 900, root: Path = ROOT) -> dict:
    """Run the given test modules (None = every module) under the audit hook; return the writes inside the repository.
    root: another checkout (a git worktree of an earlier commit) can be audited to reproduce what its tests did."""
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "sitecustomize.py").write_text(HOOK)
        (Path(td) / "child.py").write_text(CHILD)
        log, cur = Path(td) / "writes.jsonl", Path(td) / "current"
        cur.write_text("(import)")
        env = {**os.environ, "FB71_AUDIT_ROOT": os.path.realpath(root), "FB71_AUDIT_LOG": str(log), "FB71_AUDIT_CURRENT": str(cur),
               "PYTHONPATH": td + os.pathsep + os.environ.get("PYTHONPATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        before = snapshot(root)
        p = subprocess.run([sys.executable, str(Path(td) / "child.py"), str(root)] + list(modules or []), capture_output=True, text=True, env=env, timeout=timeout)
        after = snapshot(root)
        rows = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
    res = next((l.split()[1:] for l in p.stdout.splitlines() if l.startswith("RESULT")), None)
    tr = tracked(root)
    by = {}
    for r in rows:
        k = (r["test"], r["path"])
        by.setdefault(k, set()).add(r["event"])
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    rows_all = [{"test": t, "path": pth, "events": sorted(e for e in ev if not e.startswith("refused:")), "tracked": pth in tr,
                 "refused_by_the_guard": any(e.startswith("refused:") for e in ev),
                 "net_change": ("created" if pth not in before and pth in after else "deleted" if pth in before and pth not in after
                                else "content changed" if before.get(pth) != after.get(pth) else "none (absent or identical before and after)")}
                for (t, pth), ev in sorted(by.items())]
    writes = [w for w in rows_all if not w["refused_by_the_guard"]]
    refused = [w for w in rows_all if w["refused_by_the_guard"]]
    return {"modules": list(modules) if modules else "all", "tests_run": int(res[0]) if res else None, "failures": int(res[1]) if res else None,
            "errors": int(res[2]) if res else None, "skipped": int(res[3]) if res else None, "child_exit": p.returncode,
            "writes_inside_repository": writes, "attempts_refused_by_the_guard": refused, "tests_that_write": sorted({w["test"] for w in writes}),
            "tracked_files_touched": sorted({w["path"] for w in writes if w["tracked"]}),
            "working_tree_changed": [{"path": k, "change": "created" if k not in before else "deleted" if k not in after else "content changed", "tracked": k in tr} for k in changed],
            "stderr_tail": p.stderr[-400:] if p.returncode not in (0, 1) else ""}


def run(scope: str = "own", save: bool = True) -> dict:
    mods = None if scope == "all" else OWN
    a = audit(mods)
    a["scope"] = scope
    a["generated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    a["commit"] = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    a["method"] = "PEP 578 audit hook in the test process and its Python children (sitecustomize), plus SHA-256 of every working-tree file before and after"
    a["clean"] = not a["writes_inside_repository"] and not a["working_tree_changed"]
    if save:  # written after the audited child has exited, so this file is never part of what it measures
        d = ROOT / "state" / "fb71" / "incidents"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"isolation_audit_{scope}.json").write_text(json.dumps(a, indent=1) + "\n")
    return a


if __name__ == "__main__":
    o = run(sys.argv[1] if len(sys.argv) > 1 else "own")
    print(json.dumps({k: o[k] for k in ("scope", "tests_run", "failures", "errors", "clean", "tests_that_write", "tracked_files_touched", "working_tree_changed")}, indent=1))
