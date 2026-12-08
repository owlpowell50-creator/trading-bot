"""
Test isolation guard for BOT 2's test modules (FB71.2, after incident INC-71-001).

A test must never write inside the repository: research records, generated notes and state live there. With the guard
on, any attempt by the test process to open a file for writing, create, rename or remove a path under the repository
root raises IsolationError at the call that tried it, before the file system is touched. Temporary directories
(outside the repository) are free, and reading is free.

    import _isolation
    setUpModule, tearDownModule = _isolation.module_guard(__name__)

The guard uses a Python audit hook (PEP 578). A hook cannot be removed once installed, so it only enforces while one
of the guarded modules is running: other bots' test modules, which run in the same process under `python run.py
test`, are never failed by it. (What they write is reported by `python -m tools.fb71 isolation all`.)
IsolationError is a BaseException on purpose: production code that catches Exception cannot swallow it, and every
attempt is also kept in a list that tearDownModule checks, so a swallowed attempt still fails the module.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
_W = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
_ONE = {"os.remove", "os.rmdir", "os.mkdir", "os.truncate", "sqlite3.connect"}
STATE = {"installed": False, "enforce": 0, "violations": [], "module": None}


class IsolationError(BaseException):
    pass


def _inside(p) -> str | None:
    try:
        if isinstance(p, bytes):
            p = p.decode("utf-8", "replace")
        if p is None or isinstance(p, int):
            return None
        rp = os.path.realpath(os.fspath(p))
    except Exception:  # noqa: BLE001
        return None
    if not rp.startswith(ROOT + os.sep) or "__pycache__" in rp or rp.endswith(".pyc") or (os.sep + ".git" + os.sep) in rp:
        return None
    return rp[len(ROOT) + 1:]


def _hook(event, args):
    if not STATE["enforce"]:
        return
    paths = []
    if event == "open":
        p, mode, flags = (list(args) + [None, None, None])[:3]
        if (isinstance(mode, str) and any(c in mode for c in "wax+")) or (mode is None and isinstance(flags, int) and (flags & _W)):
            paths = [p]
    elif event in ("os.remove", "os.rmdir"):
        if len(args) > 1 and args[1] not in (None, -1):
            return  # relative to a directory handle: tempfile's own clean-up
        paths = [args[0]]
    elif event == "os.mkdir":
        if len(args) > 2 and args[2] not in (None, -1):
            return
        paths = [args[0]]
    elif event in ("os.rename", "shutil.move"):
        paths = list(args[:2])
    elif event in ("shutil.copyfile", "os.symlink", "os.link"):
        paths = [args[1]]
    elif event in _ONE:
        paths = [args[0]]
    for p in paths:
        rel = _inside(p)
        if rel:
            STATE["violations"].append({"module": STATE["module"], "event": event, "path": rel})
            _report(event, rel)
            raise IsolationError(f"a test tried to write inside the repository: {event} {rel} (use a temporary directory; see tests/_isolation.py)")


def _report(event, rel) -> None:
    """Under `python -m tools.fb71 isolation`, tell the audit that this attempt was refused (so it is not counted as a write)."""
    log, cur = os.environ.get("FB71_AUDIT_LOG"), os.environ.get("FB71_AUDIT_CURRENT")
    if not log:
        return
    try:
        import json
        test = ""
        if cur:
            fd = os.open(cur, os.O_RDONLY)
            test = os.read(fd, 4096).decode().strip()
            os.close(fd)
        fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        os.write(fd, (json.dumps({"test": test, "event": "refused:" + event, "path": rel, "pid": os.getpid()}) + "\n").encode())
        os.close(fd)
    except Exception:  # noqa: BLE001 - reporting is best effort; the refusal itself does not depend on it
        pass


def install() -> None:
    if not STATE["installed"]:
        sys.addaudithook(_hook)
        STATE["installed"] = True


def module_guard(name: str):
    """Returns (setUpModule, tearDownModule) for a test module."""
    def setUpModule():
        install()
        STATE["module"] = name
        STATE["enforce"] += 1

    def tearDownModule():
        STATE["enforce"] = max(0, STATE["enforce"] - 1)
        mine = [v for v in STATE["violations"] if v["module"] == name]
        STATE["violations"][:] = [v for v in STATE["violations"] if v["module"] != name]
        if mine:
            raise AssertionError(f"{name}: {len(mine)} attempted write(s) inside the repository: " + "; ".join(f"{v['event']} {v['path']}" for v in mine[:5]))
    return setUpModule, tearDownModule


class expected_violation:
    """For the guard's own regression test: the attempts made inside this block are expected and not counted."""
    def __enter__(self):
        self.n = len(STATE["violations"])
        return self

    def __exit__(self, *exc):
        self.caught = STATE["violations"][self.n:]
        del STATE["violations"][self.n:]
        return False
