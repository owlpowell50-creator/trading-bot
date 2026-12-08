#!/usr/bin/env python3
"""safe_write.py - conflict-aware writes to files that several chats (and the Founder) share in the vault.

Why: on 7 Dec 2026 (23:37 UTC) claude-3 wrote Daily/2026-12-08.md with a forced file commit and no check that the
note already existed. The tool replaced the file wholesale, so a note created by anyone else would have been lost
without a trace. This module makes that impossible for anyone who writes through it:

  create    exclusive create: refuses when the file exists (never replaces)
  append    adds a block and keeps every existing line in order (optionally before a trailing marker line such as
            '![[Daily.base]]'); creates the file when it does not exist
  replace   only by the file's recorded owner AND only with the sha256 of the version the caller read
            (--expect-sha256); a changed file refuses

Before any change to an existing file its previous bytes are copied to _shadow/ (never overwritten), and every write
is appended to WRITE_JOURNAL.jsonl (hash-chained). Ownership comes from TASK_OWNERSHIP.json: the most specific
`vault:` path among resources (policies: a session name, 'shared-append', anything else = nobody may write) and tasks.

It cannot stop a write made outside it (Obsidian, a raw file commit). It is the path the chats agree to use.

The same file is kept in the repo as tools/fb72/vaultsafe.py (tests: tests/test_fb72.py) and in the vault as
Company/_coordination/safe_write.py (self-test: python3 safe_write.py selftest). Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone

MODES = ("create", "append", "replace")
JOURNAL = "WRITE_JOURNAL.jsonl"
SHADOW = "_shadow"
GENESIS = "0" * 64
SHARED_APPEND = "shared-append"
FORBIDDEN_TOP = ("Bot",)                       # the GitHub mirror: overwritten every 15 minutes


class Refused(Exception):
    """The write was not made. The message says why and what to do instead."""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def norm(rel: str) -> str:
    rel = rel.replace("\\", "/")
    if rel.startswith("vault:"):
        rel = rel[len("vault:"):]
    if rel.startswith("/") or rel.startswith("~"):
        raise Refused("give a path relative to the vault, not an absolute one")
    parts = [x for x in rel.split("/") if x not in ("", ".")]
    if not parts or any(x == ".." for x in parts):
        raise Refused("the path must stay inside the vault")
    return "/".join(parts)


def resolve_owner(ownership: dict, rel: str) -> dict:
    """The most specific `vault:` claim covering rel. Resources set policy and win ties over tasks."""
    rel = norm(rel)
    best = None

    def covers(claim: str) -> int:
        if not claim.startswith("vault:"):
            return -1
        c = claim[len("vault:"):].rstrip("/")
        if rel == c or rel.startswith(c + "/"):
            return len(c)
        return -1
    for r in ownership.get("resources", []):
        for path in r.get("paths", []):
            n = covers(path)
            if n >= 0 and (best is None or n >= best["len"]):
                best = {"len": n, "owner": r.get("writer"), "basis": f"resource '{r.get('name')}' ({path})", "kind": "resource"}
    for t in ownership.get("tasks", []):
        if t.get("status") == "AVAILABLE":
            continue
        for path in t.get("files", []):
            n = covers(path)
            if n >= 0 and (best is None or n > best["len"]):
                best = {"len": n, "owner": t.get("owner"), "basis": f"task {t.get('id')} ({path})", "kind": "task"}
    if rel.split("/")[0] in FORBIDDEN_TOP:
        return {"owner": "nobody (GitHub mirror)", "basis": "Bot/ is overwritten from the repo", "policy": "forbidden"}
    if best is None:
        return {"owner": None, "basis": "no recorded claim", "policy": "unclaimed"}
    owner = best["owner"] or ""
    if owner == SHARED_APPEND:
        policy = SHARED_APPEND
    elif owner.startswith("claude-"):
        policy = "exclusive"
    else:
        policy = "forbidden"                    # 'owner only', 'nobody (...)': no chat writes
    return {"owner": owner, "basis": best["basis"], "policy": policy}


def check_allowed(own: dict, session: str, mode: str, exists: bool) -> None:
    pol = own["policy"]
    if pol == "forbidden":
        raise Refused(f"no chat writes this path ({own['owner']}; {own['basis']})")
    if pol == SHARED_APPEND:
        if mode == "replace" or (mode == "create" and exists):
            raise Refused(f"this path is shared and append-only ({own['basis']}): use --mode append")
        return
    if pol == "exclusive" and own["owner"] != session:
        raise Refused(f"{own['owner']} owns this path ({own['basis']}): send them a message or a handoff")
    if pol == "unclaimed" and mode != "create":
        raise Refused("nobody has claimed this path: claim it first, or use --mode create for a new file")


def merge_append(old: bytes, block: bytes, marker: str | None = None) -> bytes:
    """old with block added: at the end, or before the LAST line equal to marker. Every old line is kept in order."""
    o = old.decode("utf-8")
    b = block.decode("utf-8").strip("\n") + "\n"
    lines = o.split("\n")
    if marker:
        idx = [i for i, ln in enumerate(lines) if ln.strip() == marker.strip()]
        if idx:
            i = idx[-1]
            head = "\n".join(lines[:i]).rstrip("\n")
            tail = "\n".join(lines[i:])
            new = (head + "\n\n" if head else "") + b + "\n" + tail
            return _checked(o, new)
    new = o + ("" if o.endswith("\n") or not o else "\n") + ("\n" if o.strip() else "") + b
    return _checked(o, new)


def _checked(old: str, new: str) -> bytes:
    """Post-condition: the old non-empty lines are a subsequence of the new lines."""
    it = iter(new.split("\n"))
    for ln in (x for x in old.split("\n") if x.strip()):
        for cand in it:
            if cand == ln:
                break
        else:
            raise Refused("internal check failed: the append would drop or reorder an existing line; nothing was written")
    return new.encode("utf-8")


def _journal_path(coord_dir: str) -> str:
    return os.path.join(coord_dir, JOURNAL)


def journal_entries(coord_dir: str) -> list:
    p = _journal_path(coord_dir)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def journal_verify(coord_dir: str) -> dict:
    prev, bad = GENESIS, []
    ents = journal_entries(coord_dir)
    for e in ents:
        body = {k: v for k, v in e.items() if k != "hash"}
        h = sha((prev + json.dumps(body, sort_keys=True, ensure_ascii=False)).encode("utf-8"))
        if e.get("prev") != prev or e.get("hash") != h:
            bad.append(e.get("seq"))
        prev = e.get("hash")
    return {"entries": len(ents), "chain_intact": not bad, "broken_at": bad}


def _journal_append(coord_dir: str, rec: dict) -> dict:
    ents = journal_entries(coord_dir)
    prev = ents[-1]["hash"] if ents else GENESIS
    body = {"seq": len(ents) + 1, "prev": prev, **rec}
    body["hash"] = sha((prev + json.dumps(body, sort_keys=True, ensure_ascii=False)).encode("utf-8"))
    with open(_journal_path(coord_dir), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(body, ensure_ascii=False) + "\n")
    return body


def _shadow(coord_dir: str, rel: str, old: bytes, stamp: str) -> str:
    d = os.path.join(coord_dir, SHADOW)
    os.makedirs(d, exist_ok=True)
    # '.bak' keeps Obsidian from indexing a shadow copy of a note as a second note (it would show up in bases and the graph)
    name = f"{stamp.replace(':', '').replace('-', '')}__{sha(old)[:16]}__{rel.replace('/', '__')}.bak"
    path = os.path.join(d, name)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        with open(path, "rb") as fh:
            if fh.read() == old:
                return os.path.join(SHADOW, name)
        raise Refused("a different shadow copy with this name exists; nothing was written")
    with os.fdopen(fd, "wb") as fh:
        fh.write(old)
    return os.path.join(SHADOW, name)


def put(vault: str, coord_dir: str, session: str, rel: str, content: bytes, mode: str, expect_sha: str | None = None,
        marker: str | None = None, ownership: dict | None = None, before_write=None) -> dict:
    """Make one checked write. Raises Refused (nothing written) or returns the journal record.
    before_write: test hook called just before the final write (to simulate a concurrent edit)."""
    if mode not in MODES:
        raise Refused(f"mode must be one of {MODES}")
    rel = norm(rel)
    path = os.path.join(vault, *rel.split("/"))
    if os.path.islink(path) or os.path.isdir(path):
        raise Refused("the target is a link or a folder")
    if ownership is None:
        with open(os.path.join(coord_dir, "TASK_OWNERSHIP.json"), encoding="utf-8") as fh:
            ownership = json.load(fh)
    own = resolve_owner(ownership, rel)
    exists = os.path.exists(path)
    check_allowed(own, session, mode, exists)
    stamp = _now()
    old = None
    if exists:
        with open(path, "rb") as fh:
            old = fh.read()
    if mode == "create":
        if exists:
            raise Refused(f"the file already exists ({len(old)} bytes, sha256 {sha(old)[:16]}...). Nothing was written. "
                          "Use --mode append to add to it, or read it and use --mode replace --expect-sha256 if you own it.")
        new = content
    elif mode == "append":
        new = merge_append(old, content, marker) if exists else content
    else:
        if not exists:
            raise Refused("nothing to replace: the file does not exist (use --mode create)")
        if not expect_sha:
            raise Refused("replace needs --expect-sha256 of the version you read")
        if expect_sha != sha(old):
            raise Refused(f"the file changed since you read it (now sha256 {sha(old)[:16]}..., you expected "
                          f"{expect_sha[:16]}...). Nothing was written. Read it again.")
        new = content
    shadow = _shadow(coord_dir, rel, old, stamp) if exists else None
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if before_write:
        before_write()
    if not exists:
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            raise Refused("someone created the file while this write was being prepared; nothing was written")
        with os.fdopen(fd, "wb") as fh:
            fh.write(new)
    else:
        with open(path, "rb") as fh:
            if fh.read() != old:
                raise Refused("the file changed while this write was being prepared; nothing was written. Read it again.")
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".safe-write-")
        with os.fdopen(fd, "wb") as fh:
            fh.write(new)
        os.replace(tmp, path)
    return _journal_append(coord_dir, {"time": stamp, "session": session, "path": rel, "mode": mode, "owner": own["owner"],
                                       "policy": own["policy"], "before_sha256": sha(old) if old is not None else None,
                                       "after_sha256": sha(new), "before_bytes": len(old) if old is not None else None,
                                       "after_bytes": len(new), "shadow": shadow})


# ------------------------------------------------------------------------------------------------ self-test
def selftest(verbose: bool = True) -> int:
    """Regression tests for shared-file conflicts, in a throwaway folder. Returns the number of failures."""
    fails, ran = [], []

    def ok(name, cond):
        ran.append(name)
        if verbose:
            print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)

    def refused(fn):
        try:
            fn()
        except Refused:
            return True
        return False
    with tempfile.TemporaryDirectory() as d:
        vault, coord = os.path.join(d, "vault"), os.path.join(d, "vault", "Company", "_coordination")
        os.makedirs(coord)
        own = {"resources": [{"name": "Daily notes", "paths": ["vault:Daily/"], "writer": SHARED_APPEND},
                             {"name": "Risk limits", "paths": ["vault:Company/Risk.md"], "writer": "owner only"}],
               "tasks": [{"id": "T-1", "owner": "claude-3", "status": "COMPLETE", "files": ["vault:Company/"]},
                         {"id": "T-2", "owner": "claude-2", "status": "IN PROGRESS", "files": ["vault:Company/Two/"]}]}
        P = lambda s, rel, text, mode, **k: put(vault, coord, s, rel, text.encode(), mode, ownership=own, **k)  # noqa: E731
        R = lambda rel: open(os.path.join(vault, *rel.split("/")), encoding="utf-8").read()                    # noqa: E731
        # 1. the incident: a second create never replaces an existing daily note
        P("claude-1", "Daily/2026-12-08.md", "---\ntags: [daily]\n---\n## Notes\n\n- claude-1 entry\n\n![[Daily.base]]\n", "create")
        before = R("Daily/2026-12-08.md")
        ok("create refuses an existing file (the 7 Dec incident)", refused(lambda: P("claude-3", "Daily/2026-12-08.md", "MINE", "create")))
        ok("the existing note is untouched after the refusal", R("Daily/2026-12-08.md") == before)
        ok("replace is refused on a shared append-only path", refused(lambda: P("claude-3", "Daily/2026-12-08.md", "MINE", "replace", expect_sha=sha(before.encode()))))
        # 2. append keeps everything and goes before the trailing embed
        P("claude-3", "Daily/2026-12-08.md", "- claude-3 entry", "append", marker="![[Daily.base]]")
        after = R("Daily/2026-12-08.md")
        ok("append keeps the other chat's entry", "- claude-1 entry" in after and "- claude-3 entry" in after)
        ok("append lands before the trailing embed", after.index("- claude-3 entry") < after.index("![[Daily.base]]") and after.rstrip().endswith("![[Daily.base]]"))
        ok("append keeps every old line in order", [x for x in before.split("\n") if x.strip()] == [x for x in after.split("\n") if x.strip() and x != "- claude-3 entry"])
        P("claude-2", "Daily/2026-12-09.md", "- first entry of the day", "append")
        ok("append creates a missing file", R("Daily/2026-12-09.md").strip() == "- first entry of the day")
        # 3. ownership
        ok("another chat's folder is refused", refused(lambda: P("claude-3", "Company/Two/note.md", "x", "create")))
        ok("an owner-only path is refused for every chat", refused(lambda: P("claude-3", "Company/Risk.md", "x", "create")))
        ok("the GitHub mirror is refused", refused(lambda: P("claude-3", "Bot/00 - Bot Dashboard.md", "x", "create")))
        ok("a path outside the vault is refused", refused(lambda: P("claude-3", "../outside.md", "x", "create")))
        ok("an unclaimed path cannot be appended or replaced", refused(lambda: P("claude-1", "Notes/x.md", "x", "append")))
        # 4. replace needs ownership and the hash of the version read
        P("claude-3", "Company/Mine.md", "v1\n", "create")
        ok("replace without the expected hash is refused", refused(lambda: P("claude-3", "Company/Mine.md", "v2\n", "replace")))
        ok("replace with a stale hash is refused", refused(lambda: P("claude-3", "Company/Mine.md", "v2\n", "replace", expect_sha=sha(b"other"))))
        ok("replace by a non-owner is refused", refused(lambda: P("claude-1", "Company/Mine.md", "v2\n", "replace", expect_sha=sha(b"v1\n"))))
        rec = P("claude-3", "Company/Mine.md", "v2\n", "replace", expect_sha=sha(b"v1\n"))
        ok("replace by the owner with the right hash works", R("Company/Mine.md") == "v2\n")
        ok("the replaced version is kept in _shadow", rec["shadow"] and open(os.path.join(coord, rec["shadow"]), "rb").read() == b"v1\n")
        # 5. a concurrent edit between read and write is detected
        def sneak():
            with open(os.path.join(vault, "Company", "Mine.md"), "a", encoding="utf-8") as fh:
                fh.write("the Founder typed this meanwhile\n")
        ok("an edit made while the write is prepared stops it", refused(lambda: P("claude-3", "Company/Mine.md", "v3\n", "replace", expect_sha=sha(b"v2\n"), before_write=sneak)))
        ok("the concurrent edit survives", "the Founder typed this meanwhile" in R("Company/Mine.md"))
        # 6. journal
        j = journal_verify(coord)
        ok("every write is journalled and the chain verifies", j["chain_intact"] and j["entries"] == 5)
        lines = open(os.path.join(coord, JOURNAL), encoding="utf-8").read().split("\n")
        lines[0] = lines[0].replace("claude-1", "claude-9")
        open(os.path.join(coord, JOURNAL), "w", encoding="utf-8").write("\n".join(lines))
        ok("a tampered journal is detected", not journal_verify(coord)["chain_intact"])
    if verbose:
        print(f"{'ALL PASSED' if not fails else 'FAILED: ' + ', '.join(fails)} ({len(ran) - len(fails)} of {len(ran)})")
    return len(fails)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["selftest"]:
        return 1 if selftest() else 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
