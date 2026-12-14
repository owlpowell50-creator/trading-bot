"""Which open pull requests touch the same file, and which are stale against main.

Input is the JSON printed by
    gh pr list --state open --json number,headRefName,baseRefName,files
read from a file, stdin, or (with --gh) from gh itself. Staleness needs, per pull request, the files
changed on main since its merge base: from a JSON file {"<number>": ["path", ...]} (--main-changes) or
from git (--git: git merge-base MAIN HEAD, then git diff --name-only BASE MAIN).

Anything that cannot be read (not JSON, a missing field, a failed command) is reported as UNKNOWN,
never as "no conflicts". Exit codes: 0 clean, 1 conflicts or stale pull requests, 2 unknown.
Read-only: never pushes, fetches, merges or edits a pull request.

    python3 tools/pr_overlap.py --input prs.json [--main-changes main.json | --git] [--json]
    gh pr list --state open --json number,headRefName,baseRefName,files | python3 tools/pr_overlap.py --input - --git
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from itertools import combinations
from typing import Callable, Dict, List, Optional, Tuple

Runner = Callable[[List[str]], Tuple[int, str]]
GH_ARGS = ["gh", "pr", "list", "--state", "open", "--json", "number,headRefName,baseRefName,files"]


def run(args: List[str]) -> Tuple[int, str]:
    """Default runner: run a command, return (exit code, stdout)."""
    p = subprocess.run(args, capture_output=True, text=True)
    return p.returncode, p.stdout


def parse_prs(text: Optional[str]) -> Tuple[Optional[List[dict]], Optional[str]]:
    """gh JSON -> [{number, head, base, files (sorted)}], or (None, reason)."""
    if text is None:
        return None, "no input"
    try:
        data = json.loads(text)
    except ValueError:
        return None, "input is not JSON"
    if not isinstance(data, list):
        return None, "input is not a JSON list of pull requests"
    out = []
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            return None, "entry %d is not an object" % i
        for key in ("number", "headRefName", "baseRefName", "files"):
            if key not in item:
                return None, "entry %d has no '%s' field" % (i, key)
        if not isinstance(item["number"], int) or isinstance(item["number"], bool):
            return None, "entry %d: 'number' is not an integer" % i
        if not isinstance(item["files"], list):
            return None, "pull request #%d: 'files' is not a list" % item["number"]
        paths = []
        for f in item["files"]:
            if not isinstance(f, dict) or not isinstance(f.get("path"), str):
                return None, "pull request #%d: a 'files' entry has no 'path'" % item["number"]
            paths.append(f["path"])
        out.append({"number": item["number"], "headRefName": item["headRefName"],
                    "baseRefName": item["baseRefName"], "files": sorted(set(paths))})
    return out, None


def overlaps(prs: List[dict]) -> List[Tuple[int, int, List[str]]]:
    """Pairs of pull requests (lower number first) that touch at least one same file."""
    res = []
    for a, b in combinations(sorted(prs, key=lambda p: p["number"]), 2):
        shared = sorted(set(a["files"]) & set(b["files"]))
        if shared:
            res.append((a["number"], b["number"], shared))
    return res


def parse_main_changes(text: str) -> Tuple[Optional[Dict[int, List[str]]], Optional[str]]:
    """{"<number>": [paths]} -> {number: sorted paths}, or (None, reason)."""
    try:
        data = json.loads(text)
    except ValueError:
        return None, "main-changes input is not JSON"
    if not isinstance(data, dict):
        return None, "main-changes input is not a JSON object"
    out = {}
    for k, v in data.items():
        try:
            n = int(k)
        except ValueError:
            return None, "main-changes key %r is not a pull request number" % k
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            return None, "main-changes for #%s is not a list of paths" % k
        out[n] = sorted(set(v))
    return out, None


def main_changes(prs: List[dict], runner: Runner, main_ref: str = "origin/main") -> Dict[int, List[str]]:
    """Files changed on main since each pull request's merge base, from git. A pull request whose git
    command fails is left out, so it shows as unknown."""
    out = {}
    for p in prs:
        try:
            code, base = runner(["git", "merge-base", main_ref, p["headRefName"]])
            if code != 0 or not base.strip():
                continue
            code, diff = runner(["git", "diff", "--name-only", base.strip(), main_ref])
        except Exception:  # noqa: BLE001 - any runner failure means unknown
            continue
        if code != 0:
            continue
        out[p["number"]] = sorted({line.strip() for line in diff.splitlines() if line.strip()})
    return out


def stale(prs: List[dict], main: Optional[Dict[int, List[str]]]) -> dict:
    """{stale: {number: files changed on both}, unknown: [numbers with no main-changes data]}."""
    main = main or {}
    res = {"stale": {}, "unknown": []}
    for p in sorted(prs, key=lambda x: x["number"]):
        if p["number"] not in main:
            res["unknown"].append(p["number"])
            continue
        both = sorted(set(p["files"]) & set(main[p["number"]]))
        if both:
            res["stale"][p["number"]] = both
    return res


def fetch_prs(runner: Runner) -> Tuple[Optional[str], Optional[str]]:
    try:
        code, out = runner(list(GH_ARGS))
    except Exception as e:  # noqa: BLE001
        return None, "gh could not run: %s" % e
    if code != 0:
        return None, "gh exited with code %d" % code
    return out, None


def report(text: Optional[str], main: Optional[Dict[int, List[str]]], fetch_error: Optional[str] = None,
           main_error: Optional[str] = None) -> dict:
    """status: 'conflicts' (overlap or stale found), 'clean' (all checked, none found), 'unknown'."""
    errors = [e for e in (fetch_error, main_error) if e]
    prs, err = (None, None) if fetch_error else parse_prs(text)
    if err:
        errors.append(err)
    if prs is None:
        return {"status": "unknown", "errors": errors, "overlaps": [], "stale": {}, "unknown_staleness": []}
    ov = overlaps(prs)
    st = stale(prs, main)
    if ov or st["stale"]:
        status = "conflicts"
    elif st["unknown"] or errors:
        status = "unknown"
    else:
        status = "clean"
    return {"status": status, "errors": errors, "pull_requests": len(prs),
            "overlaps": [{"a": a, "b": b, "files": f} for a, b, f in ov],
            "stale": st["stale"], "unknown_staleness": st["unknown"]}


def render(r: dict) -> str:
    lines = []
    if r["status"] == "unknown" and not r.get("pull_requests") and r["errors"]:
        lines.append("UNKNOWN: could not read the pull requests (%s). This is not 'no conflicts'."
                     % "; ".join(r["errors"]))
        return "\n".join(lines)
    lines.append("Open pull requests read: %d" % r["pull_requests"])
    for o in r["overlaps"]:
        lines.append("OVERLAP #%d and #%d: %s" % (o["a"], o["b"], ", ".join(o["files"])))
    for n, files in sorted(r["stale"].items()):
        lines.append("STALE #%d: changed on main since its merge base: %s" % (n, ", ".join(files)))
    if r["unknown_staleness"]:
        lines.append("UNKNOWN staleness for %s (no list of files changed on main)."
                     % ", ".join("#%d" % n for n in r["unknown_staleness"]))
    for e in r["errors"]:
        lines.append("UNKNOWN: %s" % e)
    if r["status"] == "clean":
        lines.append("No conflicts: no two open pull requests share a file and none is stale against main.")
    elif r["status"] == "unknown":
        lines.append("Result UNKNOWN: no overlaps found, but not every check could be made.")
    return "\n".join(lines)


def _read(path: str, stdin) -> Tuple[Optional[str], Optional[str]]:
    try:
        if path == "-":
            return (stdin or sys.stdin).read(), None
        with open(path, encoding="utf-8") as fh:
            return fh.read(), None
    except OSError as e:
        return None, "could not read %s: %s" % (path, e.strerror or e)


def main(argv: Optional[List[str]] = None, runner: Optional[Runner] = None, stdin=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--input", help="file with gh pr list JSON, or - for stdin")
    src.add_argument("--gh", action="store_true", help="run gh pr list itself")
    mc = ap.add_mutually_exclusive_group()
    mc.add_argument("--main-changes", help='JSON file {"<number>": [paths changed on main since merge base]}')
    mc.add_argument("--git", action="store_true", help="compute files changed on main with git")
    ap.add_argument("--main-ref", default="origin/main")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    a = ap.parse_args(argv)
    runner = runner or run

    text, fetch_error = (None, None)
    if a.gh:
        text, fetch_error = fetch_prs(runner)
    else:
        text, fetch_error = _read(a.input or "-", stdin)

    main_map, main_error = None, None
    if a.main_changes:
        raw, main_error = _read(a.main_changes, stdin)
        if raw is not None:
            main_map, main_error = parse_main_changes(raw)
    elif a.git and fetch_error is None:
        prs, _ = parse_prs(text)
        if prs is not None:
            main_map = main_changes(prs, runner, a.main_ref)

    r = report(text, main_map, fetch_error=fetch_error, main_error=main_error)
    print(json.dumps(r, indent=2, sort_keys=True) if a.json else render(r))
    return {"clean": 0, "conflicts": 1}.get(r["status"], 2)


if __name__ == "__main__":
    sys.exit(main())
