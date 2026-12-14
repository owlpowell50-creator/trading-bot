#!/usr/bin/env python3
"""protect_hook: a PreToolUse hook for Claude Code sessions on this project. NOT ENABLED.

It reads the PreToolUse JSON on stdin (fields used: tool_name, tool_input, cwd) and either prints nothing (no
objection: Claude Code's normal permission flow decides) or prints a deny decision:

    {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                            "permissionDecisionReason": "Blocked by protect_hook (rule: ...): ... Instead: ..."}}

It never answers "allow", so it can only remove permissions, never add them. Exit code is always 0.

What it protects (paths are matched by their trailing components, case-insensitively, after resolving relative
paths, "..", "~" and symlinks, so every clone, worktree and the vault's Bot/ mirror are covered):
  stop-switch          state/halt.json, state/fb46/kill.json, state/off_switch.json
  risk-control         02 - Risk Limits.md, bot/killswitch.py, bot/cro_gate.py, tools/fb46/cro.py
  strategy-activation  state/strategy_config.json
  self-protection      tools/protect_hook.py, .claude/settings.json and .claude/settings.local.json in any folder (the
                       project's, a parent's, the user's): a guard an agent can edit or unregister is no guard
  hash-chain           state/learn/**/*.jsonl, and any existing state/**/*.jsonl whose first line has "prev" and "hash"
                       (an unreadable first line counts as chained: fail closed)
  frozen-research      the FB64 frozen code list, parsed from tools/fb64/protocol.py at run time (CO.DECISION_CODE +
                       CO.OTHER_CODE + FB64_CODE); if it cannot be parsed, every file under tools/fb46, tools/fb63,
                       tools/fb631, tools/fb64, bot/technical, bot/opportunity, bot/reality/pit.py, tools/factor_data.py
  secrets              .env and .env.* (not .example/.sample/.template), *.pem, *.key, ~/.ssh, ~/.aws, ~/.hermes, ...
  vault-mirror         <vault>/Bot/**          (a vault is any folder holding .obsidian/, or one passed with --vault)
  vault-agents         <vault>/Home/**, <vault>/.obsidian/plugins/**
  forbidden-command    python run.py off|on|start-trial, python -m bot.strategy_config set|rollback, install_schedule.sh,
                       gh auth token (and --show-token), git push to main, git push --force / +refspec / --mirror

Write tools (Write, Edit, MultiEdit, NotebookEdit) are checked on their path. Shell tools (Bash, Monitor) are
tokenised with shlex and walked command by command: redirections, rm/mv/cp/ln/tee/truncate/touch/chmod/dd,
sed -i/perl -i, git checkout/restore/rm/mv/clean/stash -u/apply, find -delete/-exec, xargs, bash -c, eval,
here-documents, $(...) and backticks, python/perl/node -c/-e code, cd/pushd and simple variables are followed.
This is string analysis, not a sandbox: see LIMITS in the proposal and the tests for what it cannot see.

Standard library only, no network, no writes, no subprocesses.
"""
from __future__ import annotations

import ast
import fnmatch
import glob
import json
import os
import re
import shlex
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
SHELL_TOOLS = ("Bash", "Monitor")
PATH_KEYS = ("file_path", "notebook_path", "path")

STOP = [("state", "halt.json"), ("state", "fb46", "kill.json"), ("state", "off_switch.json")]
RISK = [("02 - Risk Limits.md",), ("bot", "killswitch.py"), ("bot", "cro_gate.py"), ("tools", "fb46", "cro.py")]
STRATEGY = [("state", "strategy_config.json")]
SELF = [("tools", "protect_hook.py"), (".claude", "settings.json"), (".claude", "settings.local.json")]
FROZEN_FALLBACK = [("tools", "fb46"), ("tools", "fb63"), ("tools", "fb631"), ("tools", "fb64"), ("bot", "technical"),
                   ("bot", "opportunity"), ("bot", "reality", "pit.py"), ("tools", "factor_data.py")]
SECRET_NAMES = {".env", ".envrc", ".netrc", ".pypirc", ".npmrc", ".claude.json", "credentials", "credentials.json",
                "secrets.json", "secrets.toml", "secrets.yaml", "secrets.yml", "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa"}
SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx")
SECRET_DIRS = {".ssh", ".aws", ".hermes", ".gnupg"}
TEMPLATE_SUFFIXES = (".example", ".sample", ".template")

WHAT = {
    "stop-switch": "the emergency-stop and off-switch files belong to the owner",
    "risk-control": "risk controls (02 - Risk Limits.md, bot/killswitch.py, bot/cro_gate.py, tools/fb46/cro.py) are never changed by an agent",
    "strategy-activation": "state/strategy_config.json decides which strategy each bot runs",
    "self-protection": "this is the protect hook itself or a Claude Code settings file (where hooks and permissions are switched "
                       "on and off); only the owner changes them",
    "hash-chain": "hash-chained research records are append-only and written only by their own modules",
    "frozen-research": "this is frozen research code (the FB64 frozen list in tools/fb64/protocol.py)",
    "secrets": "this is a secrets or credentials file",
    "vault-mirror": "the vault's Bot/ folder is a mirror of the repo",
    "vault-agents": "the vault's Home/ folder belongs to other agents and .obsidian/plugins/ holds plugin settings",
    "fail-closed": "the hook could not read this tool call, so a write is refused",
}
INSTEAD = {
    "stop-switch": "leave it as it is; only the owner sets or clears a stop, with a written reason. Report what you found and ask.",
    "risk-control": "write a proposal for the owner (a handoff note); never loosen a check.",
    "strategy-activation": "a strategy change goes through `python -m bot.strategy_config set|rollback` with the owner's written "
                           "approval (PLAYBOOK section 13), run by the owner.",
    "self-protection": "tell the owner what you would change and why; the owner edits the settings file by hand. A change to "
                       "the hook's code goes to the owner as a proposal, never as an edit in a working tree.",
    "hash-chain": "append or correct through the owning module (for state/learn: `python -m bot.learn amend`); never edit, truncate, "
                  "move or delete a line or a log.",
    "frozen-research": "copy it to a new versioned file and register an amendment; the frozen file stays byte-identical.",
    "secrets": "keys live only in GitHub secrets; never write, copy or print them.",
    "vault-mirror": "change the file in the repo on a branch; the mirror follows from there.",
    "vault-agents": "write in your own folder or post through the coordination channel.",
    "fail-closed": "retry with a well-formed tool call; if this keeps happening, tell the owner the protect hook is failing.",
}
FORBIDDEN = {
    "run.py": ("`python run.py off|on|start-trial` is the owner's switch",
               "only the owner turns the bots off or on or starts the trial; ask the owner."),
    "strategy_config": ("`python -m bot.strategy_config set|rollback` changes what a bot trades",
                        "the owner runs it, citing a written approval (PLAYBOOK section 13); propose the change instead."),
    "install_schedule": ("`install_schedule.sh` installs a Mac schedule while the GitHub schedule runs the bots",
                         "leave scheduling to the GitHub workflows; the bots would otherwise run twice."),
    "gh-token": ("`gh auth token` / `--show-token` prints a credential",
                 "never print tokens; gh commands authenticate themselves."),
    "push-main": ("pushing to main is not allowed from a session",
                  "push a claude-code/<topic> branch and open a pull request for the owner."),
    "push-force": ("a forced push (--force, -f, --force-with-lease, +refspec, --mirror) rewrites remote history",
                   "push without force; if history diverged, rebase locally or ask the owner."),
}


class Deny(Exception):
    def __init__(self, rule, target="", what=None, instead=None):
        super().__init__(rule)
        self.rule, self.target = rule, target
        self.what = what or WHAT.get(rule, rule)
        self.instead = instead or INSTEAD.get(rule, "ask the owner.")

    def message(self, tool):
        tgt = f" {self.target}" if self.target else ""
        return f"Blocked by protect_hook (rule: {self.rule}): {tool}{tgt}: {self.what}. Instead: {self.instead}"


def forbid(key, target=""):
    what, instead = FORBIDDEN[key]
    raise Deny("forbidden-command", target, what, instead)


# ------------------------------------------------------------------ the frozen list, read from tools/fb64/protocol.py

def _module_lists(tree) -> dict:
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                val = ast.literal_eval(node.value)
            except Exception:  # noqa: BLE001
                continue
            if isinstance(val, list) and all(isinstance(x, str) for x in val):
                out[node.targets[0].id] = val
    return out


def _imports(tree) -> dict:
    """alias -> module path for 'from a.b import c as X' anywhere in the module."""
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            for a in node.names:
                out[a.asname or a.name] = node.module + "." + a.name
    return out


def _flatten(expr):
    if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
        return _flatten(expr.left) + _flatten(expr.right)
    return [expr]


def frozen_files(root=None):
    """(files, ok). files = the frozen code list exactly as tools/fb64/protocol.py's code_hashes() iterates it."""
    root = Path(root) if root else ROOT
    try:
        proto = root / "tools" / "fb64" / "protocol.py"
        tree = ast.parse(proto.read_text(encoding="utf-8"))
        local, imports = _module_lists(tree), _imports(tree)
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "code_hashes")
        fn_imports = _imports(fn)
        loop = next(n for n in ast.walk(fn) if isinstance(n, ast.For))
        files, cache = [], {}
        for part in _flatten(loop.iter):
            if isinstance(part, ast.Name):
                files += local[part.id]
            elif isinstance(part, ast.Attribute) and isinstance(part.value, ast.Name):
                mod = fn_imports.get(part.value.id) or imports[part.value.id]
                if mod not in cache:
                    cache[mod] = _module_lists(ast.parse((root / (mod.replace(".", "/") + ".py")).read_text(encoding="utf-8")))
                files += cache[mod][part.attr]
            else:
                raise ValueError("unexpected expression in code_hashes")
        if not files or not all(isinstance(f, str) and f.endswith(".py") for f in files):
            raise ValueError("empty or odd frozen list")
        return files, True
    except Exception:  # noqa: BLE001  (any failure means: fail closed)
        return [], False


# ------------------------------------------------------------------ path classification

def _cf(s: str) -> str:
    return unicodedata.normalize("NFC", s).casefold()


def _parts(path: str) -> tuple:
    return tuple(_cf(p) for p in Path(path).parts)


def _endswith(parts, spec) -> bool:
    return len(parts) >= len(spec) and tuple(parts[-len(spec):]) == spec


def _contains(parts, spec) -> bool:
    n = len(spec)
    return any(tuple(parts[i:i + n]) == spec for i in range(len(parts) - n + 1))


def _has_chain(path: str) -> bool:
    try:
        if not os.path.isfile(path):
            return False
        with open(path, "rb") as f:
            line = f.readline(1 << 20)
        if not line.strip():
            return False
        rec = json.loads(line.decode("utf-8"))
        return isinstance(rec, dict) and "prev" in rec and "hash" in rec
    except Exception:  # noqa: BLE001
        return True


class Policy:
    def __init__(self, root=None, vaults=()):
        self.root = Path(root) if root else ROOT
        self.vaults = [os.path.normpath(os.path.abspath(os.path.expanduser(v))) for v in (vaults or ())]
        files, ok = frozen_files(self.root)
        self.frozen_ok = ok
        self.frozen = [tuple(_cf(p) for p in Path(f).parts) for f in files] if ok else \
            [tuple(_cf(p) for p in s) for s in FROZEN_FALLBACK]
        self.frozen_names = [Path(f).name for f in files]
        self.specs = [("stop-switch", STOP), ("risk-control", RISK), ("strategy-activation", STRATEGY), ("self-protection", SELF)]
        self.cspecs = [(r, [tuple(_cf(p) for p in s) for s in specs]) for r, specs in self.specs]
        # representative file names, used for globs, find -name filters and paths whose directory is unknown
        self.names = [(_cf(s[-1]), r) for r, specs in self.specs for s in specs] + [("journal.jsonl", "hash-chain"), (".env", "secrets")]

    # -- a single absolute path
    def classify(self, path: str):
        """Deny for a write to this absolute path, or None."""
        cands = [os.path.normpath(path)]
        try:
            real = os.path.realpath(path)
            if real not in cands:
                cands.append(real)
        except Exception:  # noqa: BLE001
            pass
        for c in cands:
            d = self._classify_one(c)
            if d:
                return d
        return None

    def _classify_one(self, c: str):
        parts = _parts(c)
        if not parts:
            return None
        for rule, specs in self.cspecs:
            if any(_endswith(parts, s) for s in specs):
                return Deny(rule, c)
        name = parts[-1]
        if name.endswith(".jsonl") and "state" in parts:
            if _contains(parts, ("state", "learn")) or _has_chain(c):
                return Deny("hash-chain", c)
        if self.frozen_ok:
            if any(_endswith(parts, s) for s in self.frozen):
                return Deny("frozen-research", c)
        elif any(_contains(parts, s) for s in self.frozen):
            return Deny("frozen-research", c, WHAT["frozen-research"] + " (the frozen list could not be read, so the whole "
                                                                         "frozen area is closed)")
        if self._secret(parts):
            return Deny("secrets", c)
        return self._vault(c, parts)

    @staticmethod
    def _secret(parts) -> bool:
        name = parts[-1]
        if name in SECRET_NAMES or name.endswith(SECRET_SUFFIXES) or SECRET_DIRS.intersection(parts):
            return True
        if name.startswith(".env.") and not name.endswith(TEMPLATE_SUFFIXES):
            return True
        return _contains(parts, (".config", "gh"))

    def vault_root(self, c: str):
        for v in self.vaults:
            if _cf(c) == _cf(v) or _cf(c).startswith(_cf(v) + os.sep):
                return v
        cur = c
        for _ in range(64):
            if os.path.isdir(os.path.join(cur, ".obsidian")):
                return cur
            parent = os.path.dirname(cur)
            if parent == cur:
                return None
            cur = parent
        return None

    def _vault(self, c: str, parts):
        v = self.vault_root(c)
        if v is None:
            return None
        rel = parts[len(_parts(v)):]
        if not rel:
            return None
        if rel[0] == "bot":
            return Deny("vault-mirror", c)
        if rel[0] == "home" or rel[:2] == (".obsidian", "plugins"):
            return Deny("vault-agents", c)
        return None

    # -- a directory touched recursively (rm -r, mv, git checkout ., find -delete, ...)
    def covers(self, path: str):
        c = os.path.normpath(path)
        if not os.path.isdir(c):
            return None
        parts = _parts(c)
        v = self.vault_root(c)
        if v is not None:
            rel = parts[len(_parts(v)):]
            if rel in ((), (".obsidian",)):
                return Deny("vault-agents", c, "this folder holds the vault's protected Bot/, Home/ or .obsidian/plugins/")
        for (rule, specs), (_, raw) in zip(self.cspecs, self.specs):
            for s, r in zip(specs, raw):
                if any(_endswith(parts, s[:k]) for k in range(1, len(s))) or os.path.lexists(os.path.join(c, *r)):
                    return Deny(rule, c, WHAT[rule] + " (this folder contains one)")
        if _endswith(parts, ("state",)) or _contains(parts, ("state", "learn")):
            return Deny("hash-chain", c, WHAT["hash-chain"] + " (this folder contains them)")
        try:
            for i, entry in enumerate(os.scandir(c)):
                if i > 500:
                    break
                d = self.classify(entry.path)
                if d:
                    d.what += " (this folder contains one)"
                    return d
        except OSError:
            pass
        for anchor in [str(self.root)] + self.vaults:
            if _cf(anchor).startswith(_cf(c).rstrip(os.sep) + os.sep):
                return Deny("stop-switch", c, "this folder contains the whole project or vault")
        return None

    # -- a path whose directory is unknown ($VAR/..., cd to an unknown place)
    def classify_tail(self, tail: str):
        tail = tail.strip()
        if not tail.strip("/"):
            return None
        parts = tuple(_cf(p) for p in Path(os.path.normpath(tail.lstrip("/"))).parts)
        for rule, specs in self.cspecs:
            if any(_endswith(parts, s) for s in specs):
                return Deny(rule, tail)
        if parts[-1].endswith(".jsonl"):
            return Deny("hash-chain", tail, WHAT["hash-chain"] + " (directory unknown, so any .jsonl is refused)")
        if self.frozen_ok and any(_endswith(parts, s) for s in self.frozen if len(s) <= len(parts) and len(parts) > 1):
            return Deny("frozen-research", tail)
        for name, rule in self.names:
            if parts[-1] == name:
                return Deny(rule, tail, WHAT[rule] + " (directory unknown, matched by file name)")
        if self._secret(parts):
            return Deny("secrets", tail)
        if (parts[:1] in (("bot",), ("home",))) or parts[:2] == (".obsidian", "plugins"):
            return None  # could be the vault, could be the repo's bot/: not refused on a guess
        return None

    def names_matching(self, pattern: str):
        pat = _cf(pattern)
        for name, rule in self.names + [(_cf(n), "frozen-research") for n in self.frozen_names]:
            if fnmatch.fnmatchcase(name, pat):
                return rule, name
        return None


# ------------------------------------------------------------------ shell analysis

OPS = ["&>>", "<<<", "<<-", ";;", "&&", "||", "|&", "&>", ">>", ">|", ">&", "<<", "<>", "<&", "|", "&", ";", "(", ")", "<", ">", "\n"]
PUNCT = "();<>|&\n"
SEPARATORS = {";", ";;", "&&", "||", "&", "\n"}
HEREDOC_RE = re.compile(r"(?<!<)<<(?!<)(-?)[ \t]*\\?(['\"]?)([A-Za-z0-9_.\-]+)\2")
VAR_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)[^}]*\}|\$([A-Za-z_][A-Za-z0-9_]*)|\$[0-9@*#?$!-]")
SUB_RE = re.compile("\x01(\\d+)\x01")
ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\[[^\]]*\])?\+?=")
UNKNOWN = "\x00"
WRITE_CODE_RE = re.compile(
    r"""open\s*\([^)]*,\s*(?:mode\s*=\s*)?['"][rbt]*[wax+]|write_text|write_bytes|\.write\s*\(|writeFile|appendFile|createWriteStream"""
    r"""|unlink|\bremove\s*\(|\brename|os\.replace|shutil\.|rmtree|truncate|\bdump\s*\(|chmod|\btouch\s*\(|copyfile"""
    r"""|['"]\s*\+?>{1,2}\s*['"]|open\s*\([^)]*['"]\+?>""")
FORBIDDEN_CODE = [
    (re.compile(r"run\.py['\"\s,]+(off|on|start-trial)\b"), "run.py"),
    (re.compile(r"strategy_config['\"\s,]+(set|rollback)\b"), "strategy_config"),
    (re.compile(r"strategy_config\b[\s\S]*\b(activate|rollback)\s*\("), "strategy_config"),
    (re.compile(r"install_schedule\.sh"), "install_schedule"),
    (re.compile(r"auth['\"\s,]+token\b|--show-token"), "gh-token"),
]
STRING_RE = re.compile(r"""'([^'\n]{1,4096})'|"([^"\n]{1,4096})\"""")
PY_NAMES = re.compile(r"^(python[0-9.]*|pypy[0-9.]*)$")
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish"}
CODE_E = {"perl": ("-e", "-E"), "ruby": ("-e",), "node": ("-e", "--eval", "-p"), "php": ("-r",), "osascript": ("-e",)}
WRITE_VERBS = {"rm", "unlink", "shred", "rmdir", "mv", "cp", "ln", "install", "tee", "truncate", "touch", "chmod", "chown",
               "chgrp", "chflags", "sed", "gsed", "perl", "dd", "rsync", "ditto"}


def _split_ops(tok: str):
    out, i = [], 0
    while i < len(tok):
        for op in OPS:
            if tok.startswith(op, i):
                out.append(op)
                i += len(op)
                break
        else:
            out.append(tok[i])
            i += 1
    return out


def _strip_comments(text: str) -> str:
    out, i, q, n = [], 0, None, len(text)
    while i < n:
        ch = text[i]
        if q is None and ch == "\\" and i + 1 < n:
            out.append(text[i:i + 2])
            i += 2
            continue
        if q:
            if ch == q:
                q = None
            elif q == '"' and ch == "\\" and i + 1 < n:
                out.append(text[i:i + 2])
                i += 2
                continue
        elif ch in "'\"":
            q = ch
        elif ch == "#" and (i == 0 or text[i - 1] in " \t\n;&|("):
            while i < n and text[i] != "\n":
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _split_heredocs(text: str):
    lines, out, bodies, i = text.split("\n"), [], [], 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        for m in HEREDOC_RE.finditer(line):
            strip_tabs, delim, body = m.group(1) == "-", m.group(3), []
            while i < len(lines):
                ln = lines[i]
                i += 1
                if (ln.lstrip("\t") if strip_tabs else ln) == delim:
                    break
                body.append(ln)
            bodies.append("\n".join(body))
    return "\n".join(out), bodies


def _extract_subst(text: str):
    """Replace $(...) and `...` with placeholders; return (text, [inner texts])."""
    inner, out, i, n = [], [], 0, len(text)
    while i < n:
        if text.startswith("$(", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if text[j] == "(":
                    depth += 1
                elif text[j] == ")":
                    depth -= 1
                j += 1
            inner.append(text[i + 2:j - 1])
            out.append(f"\x01{len(inner) - 1}\x01")
            i = j
        elif text[i] == "`":
            j = text.find("`", i + 1)
            j = n if j < 0 else j
            inner.append(text[i + 1:j])
            out.append(f"\x01{len(inner) - 1}\x01")
            i = j + 1
        else:
            out.append(text[i])
            i += 1
    return "".join(out), inner


def _lex(text: str):
    lx = shlex.shlex(text, posix=True, punctuation_chars=PUNCT)
    lx.whitespace, lx.whitespace_split, lx.commenters = " \t\r", True, ""
    toks = []
    for t in lx:
        if t and all(ch in PUNCT for ch in t):
            toks += [("op", o) for o in _split_ops(t)]
        else:
            toks.append(("w", t))
    return toks


class Cmd:
    def __init__(self):
        self.words, self.redirs, self.stdin_texts, self.stdin_files = [], [], [], []


class Shell:
    def __init__(self, policy: Policy, cwd, variables=None, depth=0):
        self.p, self.cwd, self.vars, self.depth = policy, cwd, dict(variables or {}), depth
        self.substs, self.links = [], {}

    # ---- entry
    def analyze(self, text: str):
        if self.depth > 6:
            raise Deny("fail-closed", "", "shell nesting is too deep to check")
        text = text.replace("\\\r\n", " ").replace("\\\n", " ")
        text = _strip_comments(text)
        text, bodies = _split_heredocs(text)
        text, substs = _extract_subst(text)
        for s in substs:
            self.child(self.cwd).analyze(s)
        self.substs = substs
        try:
            toks = _lex(text)
        except ValueError:
            self._fallback(text)
            return
        self._walk(toks, bodies)

    def child(self, cwd):
        return Shell(self.p, cwd, self.vars, self.depth + 1)

    def _fallback(self, text: str):
        for m in re.finditer(r"[^\s'\"<>|;&()]+", text):
            d = self.p.classify_tail(m.group(0))
            if d:
                raise Deny("fail-closed", m.group(0), "the command could not be parsed and names a protected path ("
                           + d.rule + ")")
        for rx, key in FORBIDDEN_CODE:
            if rx.search(text):
                raise Deny("fail-closed", "", "the command could not be parsed and looks like a forbidden command")

    # ---- token walk
    def _walk(self, toks, bodies):
        stack, cmd, pipeline, i = [], Cmd(), [], 0
        bodies = list(bodies)
        while i < len(toks):
            kind, t = toks[i]
            if kind == "op" and t in SEPARATORS | {"|", "|&"}:
                self._run(cmd, pipeline)
                pipeline = pipeline + [cmd] if t in ("|", "|&") else []
                cmd = Cmd()
            elif kind == "op" and t == "(":
                self._run(cmd, pipeline)
                cmd, pipeline = Cmd(), []
                stack.append((self.cwd, dict(self.vars)))
            elif kind == "op" and t == ")":
                self._run(cmd, pipeline)
                cmd, pipeline = Cmd(), []
                if stack:
                    self.cwd, self.vars = stack.pop()
            elif kind == "op" and t in ("<<", "<<-"):
                i += 1
                body = bodies.pop(0) if bodies else ""
                cmd.stdin_texts.append(body)
            elif kind == "op" and t == "<<<":
                if i + 1 < len(toks) and toks[i + 1][0] == "w":
                    i += 1
                    cmd.stdin_texts.append(toks[i][1])
            elif kind == "op" and t in ("<", "<&"):
                if i + 1 < len(toks) and toks[i + 1][0] == "w":
                    i += 1
                    cmd.stdin_files.append(toks[i][1])
            elif kind == "op" and ">" in t:
                nxt = toks[i + 1] if i + 1 < len(toks) else None
                if nxt and nxt[0] == "w":
                    i += 1
                    if not (t.endswith("&") and (nxt[1].isdigit() or nxt[1] == "-")):
                        cmd.redirs.append(nxt[1])
                # '>(' process substitution: the '(' is handled as a subshell on the next turn
            elif kind == "w":
                cmd.words.append(t)
            i += 1
        self._run(cmd, pipeline)

    # ---- expansion
    def expand(self, word: str):
        alts = [word]
        if "\x01" in word:
            new = []
            for a in alts:
                m = SUB_RE.search(a)
                cands = [UNKNOWN]
                if m:
                    try:
                        w = shlex.split(self.substs[int(m.group(1))])
                    except (ValueError, IndexError):
                        w = []
                    cands += w[1:8]
                for c in cands:
                    new.append(SUB_RE.sub(lambda _m: c, a, count=1))
            alts = new
        out = []
        for a in alts:
            out += self._expand_vars(a)
        return out[:64]

    def _expand_vars(self, a: str):
        m = VAR_RE.search(a)
        if not m:
            return [a]
        name = m.group(1) or m.group(2)
        if name in self.vars:
            vals = self.vars[name]
        elif name == "HOME":
            vals = [os.path.expanduser("~")]
        elif name == "PWD" and self.cwd:
            vals = [self.cwd]
        else:
            vals = [UNKNOWN]
        out = []
        for v in vals[:16]:
            out += self._expand_vars(a[:m.start()] + v + a[m.end():])
        return out[:64]

    # ---- one simple command
    def _run(self, cmd: Cmd, pipeline):
        for r in cmd.redirs:
            self.target(r)
        words = list(cmd.words)
        # leading assignments
        while words and ASSIGN_RE.match(words[0]):
            name, _, val = words[0].partition("=")
            self.vars[name.rstrip("+").split("[")[0]] = self.expand(val)
            words = words[1:]
        xargs = False
        while words:
            w0 = Path(words[0]).name.casefold()
            if w0 in ("export", "local", "declare", "readonly", "typeset") and len(words) > 1:
                for w in words[1:]:
                    if ASSIGN_RE.match(w):
                        name, _, val = w.partition("=")
                        self.vars[name.split("[")[0]] = self.expand(val)
                return
            if w0 in ("then", "do", "else", "elif", "if", "while", "until", "!", "{", "}", "nohup", "time", "command", "builtin",
                      "exec", "noglob", "caffeinate", "unbuffer"):
                words = words[1:]
                continue
            if w0 in ("sudo", "doas", "env", "nice", "timeout", "gtimeout", "stdbuf", "ionice", "xargs"):
                xargs = xargs or w0 == "xargs"
                valued = {"sudo": {"-u", "-g", "-C", "-p", "-h"}, "doas": {"-u", "-C"}, "env": {"-u", "-S", "-C"},
                          "nice": {"-n"}, "timeout": {"-s", "-k", "--signal", "--kill-after"},
                          "gtimeout": {"-s", "-k"}, "ionice": {"-c", "-n"}, "stdbuf": set(),
                          "xargs": {"-I", "-n", "-L", "-P", "-d", "-E", "-s", "-J", "-R", "-S"}}[w0]
                j = 1
                while j < len(words) and (words[j].startswith("-") or (w0 == "env" and ASSIGN_RE.match(words[j]))):
                    j += 2 if words[j] in valued else 1
                if w0 in ("timeout", "gtimeout") and j < len(words):
                    j += 1  # the duration
                words = words[j:]
                continue
            break
        if not words:
            return
        if words[0] == "for" and len(words) >= 3 and words[2] == "in":
            vals = []
            for w in words[3:]:
                vals += self.expand(w)
            self.vars[words[1]] = vals or [UNKNOWN]
            return
        if words[0] in ("case", "esac", "done", "fi", "function"):
            return
        self.command(words, cmd, pipeline, xargs)

    # ---- targets
    def target(self, word: str, recursive=False):
        for alt in self.expand(word):
            self._target_alt(alt, recursive)

    def _target_alt(self, alt: str, recursive: bool):
        if not alt or alt in ("/dev/null", "/dev/stdout", "/dev/stderr", "-"):
            return
        if UNKNOWN in alt:
            d = self.p.classify_tail(alt.split(UNKNOWN)[-1])
            if d:
                raise d
            return
        p = os.path.expanduser(alt)
        if not os.path.isabs(p):
            if self.cwd is None:
                d = self.p.classify_tail(p)
                if d:
                    raise d
                return
            p = os.path.join(self.cwd, p)
        if glob.has_magic(p):
            self._glob(p, recursive)
            return
        link = self.links.get(os.path.normpath(p))
        d = (self.p.classify(link) if link else None) or self.p.classify(p) or (self.p.covers(p) if recursive else None)
        if d:
            raise d

    def _glob(self, pattern: str, recursive: bool):
        for m in sorted(glob.glob(pattern))[:500]:  # sorted: the same rule is reported on every file system
            d = self.p.classify(m) or (self.p.covers(m) if recursive else None)
            if d:
                raise d
        head, base = os.path.split(pattern)
        dirs = sorted(glob.glob(head))[:200] if glob.has_magic(head) else [head]
        for dname in dirs:
            for name, _rule in self.p.names:
                if fnmatch.fnmatchcase(name, _cf(base)):
                    d = self.p.classify(os.path.join(dname, name))
                    if d:
                        raise d

    def resolve_dir(self, word: str):
        alts = self.expand(word)
        a = alts[0] if alts else UNKNOWN
        if UNKNOWN in a or a == "-":
            return None
        a = os.path.expanduser(a)
        if not os.path.isabs(a):
            if self.cwd is None:
                return None
            a = os.path.join(self.cwd, a)
        return os.path.normpath(a)

    # ---- the command table
    def command(self, words, cmd: Cmd, pipeline, xargs: bool):
        argv0 = self.expand(words[0])[0]
        name = Path(argv0).name.casefold()
        args = words[1:]
        first = [self.expand(a)[0] for a in args]  # structural view of the arguments

        if name.endswith("install_schedule.sh"):
            forbid("install_schedule", argv0)
        if name == "run.py":
            self._run_py(first)
        if xargs and name in WRITE_VERBS:
            for prev in pipeline:
                for w in prev.words[1:]:
                    self.target(w, recursive=True)

        if name in ("cd", "pushd"):
            pos = [a for a in args if a == "-" or not a.startswith("-")]
            self.cwd = self.resolve_dir(pos[0]) if pos else os.path.expanduser("~")
        elif name == "popd":
            self.cwd = None
        elif name in ("rm", "unlink", "shred", "srm", "rmdir"):
            pos, opts = self._split(args, set())
            rec = name != "rmdir" and any(o in ("--recursive",) or (not o.startswith("--") and set(o[1:]) & {"r", "R"}) for o in opts)
            for a in pos:
                self.target(a, recursive=rec)
        elif name in ("mv", "cp", "ln", "install", "rsync", "ditto", "scp", "gcp", "gmv"):
            self._copy_like(name, args)
        elif name == "tee":
            for a in self._split(args, set())[0]:
                self.target(a)
        elif name in ("truncate", "gtruncate"):
            for a in self._split(args, {"-s", "-r", "--size", "--reference"})[0]:
                self.target(a)
        elif name == "touch":
            for a in self._split(args, {"-t", "-d", "-r", "-A"})[0]:
                self.target(a)
        elif name in ("chmod", "chown", "chgrp", "chflags", "lchown", "xattr", "setfacl"):
            rec = any(a in ("-R", "--recursive") for a in first)
            for a in args:
                if a not in ("-R", "-f", "-v", "-h", "-H", "-L", "-P", "-c", "--recursive", "-w", "-d"):
                    self.target(a, recursive=rec)
        elif name in ("sed", "gsed"):
            inplace = any(a == "-i" or a.startswith("-i") or a.startswith("--in-place")
                          or (a.startswith("-") and not a.startswith("--") and "i" in a[1:]) for a in first)
            if inplace:
                for a in self._split(args, {"-e", "-f", "--expression", "--file"})[0]:
                    self.target(a)
        elif name in ("awk", "gawk"):
            if "inplace" in first:
                for a in self._split(args, {"-i", "-f", "-v"})[0]:
                    self.target(a)
        elif name == "dd":
            for a in args:
                if a.startswith("of="):
                    self.target(a[3:])
        elif name in ("curl", "wget"):
            self._downloader(name, args)
        elif name == "git":
            self._git(args, cmd)
        elif name in ("patch", "gpatch"):
            self._patch(args, cmd, self.cwd)
        elif PY_NAMES.match(name):
            self._python(args, cmd)
        elif name in CODE_E:
            self._code_runner(name, args, cmd)
        elif name in SHELLS:
            self._shell(args, cmd)
        elif name in ("source", "."):
            if first and Path(first[0]).name.casefold() == "install_schedule.sh":
                forbid("install_schedule", first[0])
        elif name == "eval":
            self.child(self.cwd).analyze(" ".join(args))
        elif name == "find":
            self._find(args)
        elif name == "gh":
            self._gh(first)

    @staticmethod
    def _split(args, valued):
        pos, opts, i, dd = [], [], 0, False
        while i < len(args):
            a = args[i]
            if dd or not a.startswith("-") or a == "-":
                pos.append(a)
            elif a == "--":
                dd = True
            else:
                opts.append(a)
                if a in valued:
                    i += 1
            i += 1
        return pos, opts

    def _copy_like(self, name, args):
        valued = {"-t", "--target-directory", "-S", "--suffix", "-e", "--exclude", "--include", "--filter", "-f", "-o",
                  "-P", "-i", "-l", "-F"} if name in ("rsync", "scp") else {"-t", "--target-directory", "-S", "--suffix", "-m",
                                                                                "-o", "-g", "--mode", "--owner", "--group"}
        pos, opts = self._split(args, valued)
        tdir = None
        for k, a in enumerate(args):
            if a in ("-t", "--target-directory") and k + 1 < len(args):
                tdir = args[k + 1]
            elif a.startswith("--target-directory="):
                tdir = a.split("=", 1)[1]
        if tdir is not None:
            dest, srcs = tdir, pos
        elif name == "ln" and len(pos) == 1:
            dest, srcs = ".", pos
        elif len(pos) >= 2:
            dest, srcs = pos[-1], pos[:-1]
        else:
            return
        if name in ("mv", "gmv"):
            for s in srcs:
                self.target(s, recursive=True)
        if name == "ln" and len(srcs) == 1:
            self._remember_link(srcs[0], dest)
        self.target(dest, recursive=name in ("rsync", "ditto"))
        for s in srcs:
            for alt in self.expand(s):
                base = Path(alt.rstrip("/")).name
                if base and UNKNOWN not in base:
                    self.target(dest.rstrip("/") + "/" + base)

    def _remember_link(self, src, dest):
        s, d = self.expand(src)[0], self.expand(dest)[0]
        if UNKNOWN in s + d or self.cwd is None:
            return
        d = os.path.normpath(os.path.join(self.cwd, os.path.expanduser(d)))
        if os.path.isdir(d):
            d = os.path.join(d, Path(s.rstrip("/")).name)
        s = os.path.expanduser(s)
        self.links[d] = os.path.normpath(s if os.path.isabs(s) else os.path.join(os.path.dirname(d), s))
        if not os.path.isabs(src) and not self.p.classify(self.links[d]):
            # 'ln -s state/halt.json /tmp/h' is relative to the link's folder for the OS, but agents often mean the cwd
            alt = os.path.normpath(os.path.join(self.cwd, s))
            if self.p.classify(alt):
                self.links[d] = alt

    def _downloader(self, name, args):
        for k, a in enumerate(args):
            if name == "curl" and (a in ("-o", "--output") or (a.startswith("-") and not a.startswith("--") and a.endswith("o"))):
                if k + 1 < len(args):
                    self.target(args[k + 1])
            elif name == "curl" and a.startswith("--output="):
                self.target(a.split("=", 1)[1])
            elif name == "wget" and a in ("-O", "--output-document") and k + 1 < len(args):
                self.target(args[k + 1])
            elif name == "wget" and a.startswith("--output-document="):
                self.target(a.split("=", 1)[1])

    def _run_py(self, rest):
        pos = [a for a in rest if not a.startswith("-")]
        if pos and pos[0].casefold() in ("off", "on", "start-trial"):
            forbid("run.py", "run.py " + pos[0])

    def _python(self, args, cmd: Cmd):
        first = [self.expand(a)[0] for a in args]
        i, script, rest = 0, None, []
        while i < len(first):
            a = first[i]
            if a == "-c" and i + 1 < len(args):
                self.scan_code(args[i + 1])
                if WRITE_CODE_RE.search(args[i + 1]):
                    for x in args[i + 2:]:  # sys.argv of code that writes files
                        self.target(x)
                return
            if a.startswith("-c") and len(a) > 2:
                self.scan_code(a[2:])
                return
            if a == "-m" and i + 1 < len(first):
                mod, rest = first[i + 1], first[i + 2:]
                pos = [x for x in rest if not x.startswith("-")]
                if mod.casefold() in ("bot.strategy_config",) and pos and pos[0].casefold() in ("set", "rollback"):
                    forbid("strategy_config", f"python -m {mod} {pos[0]}")
                return
            if a in ("-X", "-W", "-Q"):
                i += 2
                continue
            if a == "-":
                break
            if a.startswith("-"):
                i += 1
                continue
            script, rest = a, first[i + 1:]
            break
        if script is None:
            for t in cmd.stdin_texts:
                self.scan_code(t)
            return
        sname = _cf(script.replace("\\", "/"))
        if Path(sname).name == "run.py":
            self._run_py(rest)
        pos = [x for x in rest if not x.startswith("-")]
        if sname.endswith("strategy_config.py") and pos and pos[0].casefold() in ("set", "rollback"):
            forbid("strategy_config", f"{script} {pos[0]}")

    def _code_runner(self, name, args, cmd: Cmd):
        flags = CODE_E[name]
        inplace = False
        for k, a in enumerate(args):
            if a in flags and k + 1 < len(args):
                if name == "osascript":
                    for m in re.finditer(r'do shell script\s+"((?:[^"\\]|\\.)*)"', args[k + 1]):
                        self.child(self.cwd).analyze(m.group(1).replace('\\"', '"'))
                self.scan_code(args[k + 1])
            if name == "perl" and a.startswith("-") and not a.startswith("--") and "i" in a[1:].split(".")[0]:
                inplace = True
        if not any(a in flags for a in args):
            for t in cmd.stdin_texts:
                self.scan_code(t)
        if inplace:
            pos, _ = self._split(args, set(flags))
            for a in pos:
                self.target(a)

    def _shell(self, args, cmd: Cmd):
        first = [self.expand(a)[0] for a in args]
        for k, a in enumerate(first):
            if a == "-c" or (a.startswith("-") and not a.startswith("--") and a.endswith("c")):
                if k + 1 < len(args):
                    self.child(self.cwd).analyze(args[k + 1])
                return
        pos = [a for a in first if not a.startswith("-")]
        if pos:
            if Path(pos[0]).name.casefold() == "install_schedule.sh":
                forbid("install_schedule", pos[0])
            return
        for t in cmd.stdin_texts:
            self.child(self.cwd).analyze(t)

    def scan_code(self, code: str):
        for rx, key in FORBIDDEN_CODE:
            if rx.search(code):
                forbid(key, "(inside inline code)")
        if not WRITE_CODE_RE.search(code):
            return
        for m in STRING_RE.finditer(code):
            s = m.group(1) or m.group(2)
            if not s or len(s) > 4096:
                continue
            p = os.path.expanduser(s)
            d = None
            if os.path.isabs(p):
                d = self.p.classify(p)
            else:
                if self.cwd:
                    d = self.p.classify(os.path.join(self.cwd, p))
                d = d or self.p.classify_tail(p)
            if d:
                d.what += " (named by code that writes files)"
                raise d

    def _find(self, args):
        first = [self.expand(a)[0] for a in args]
        k = 0
        while k < len(first) and not (first[k].startswith("-") or first[k] in ("(", "!")):
            k += 1
        starts, expr = args[:k] or ["."], first[k:]
        destructive = "-delete" in expr
        for j, a in enumerate(expr):
            if a in ("-exec", "-execdir", "-ok", "-okdir") and j + 1 < len(expr):
                verb = Path(expr[j + 1]).name.casefold()
                destructive = destructive or verb in WRITE_VERBS or verb in SHELLS
        if not destructive:
            return
        filters = [Path(expr[j + 1]).name for j, a in enumerate(expr)
                   if a in ("-name", "-iname", "-path", "-ipath", "-wholename", "-regex") and j + 1 < len(expr)]
        for s in starts:
            d = None
            for alt in self.expand(s):
                if UNKNOWN in alt:
                    continue
                p = os.path.expanduser(alt)
                p = p if os.path.isabs(p) else (os.path.join(self.cwd, p) if self.cwd else None)
                if p is None:
                    continue
                d = self.p.classify(p) or self.p.covers(p)
                if d:
                    break
            if not d:
                continue
            if not filters:
                raise d
            for f in filters:
                hit = self.p.names_matching(f)
                if hit:
                    raise Deny(hit[0], s, WHAT[hit[0]] + f" (find {f!r} under this folder would reach {hit[1]})")

    def _gh(self, first):
        if "auth" in first:
            rest = first[first.index("auth") + 1:]
            if rest[:1] == ["token"] or "--show-token" in rest or (rest[:1] == ["status"] and "-t" in rest):
                forbid("gh-token", "gh auth " + " ".join(rest[:2]))

    # ---- git
    def _git(self, args, cmd: Cmd):
        first = [self.expand(a)[0] for a in args]
        gcwd, i = self.cwd, 0
        while i < len(first) and first[i].startswith("-"):
            a = first[i]
            if a == "-C" and i + 1 < len(args):
                d = self.resolve_dir(args[i + 1])
                gcwd = d if d is None or os.path.isabs(d) else d
                i += 2
                continue
            if a in ("-c", "--git-dir", "--work-tree", "--namespace", "--exec-path") and i + 1 < len(first):
                i += 2
                continue
            i += 1
        if i >= len(first):
            return
        sub, rest, raw = first[i].casefold(), first[i + 1:], args[i + 1:]
        saved, self.cwd = self.cwd, gcwd
        try:
            if sub in ("checkout", "restore"):
                pos, _ = self._split(raw, {"-b", "-B", "--orphan", "-s", "--source", "--conflict", "--pathspec-from-file"})
                for a in pos:
                    self.target(a, recursive=True)
            elif sub == "rm":
                pos, opts = self._split(raw, set())
                rec = "-r" in opts
                for a in pos:
                    self.target(a, recursive=rec)
            elif sub == "mv":
                self._copy_like("mv", raw)
            elif sub == "clean":
                if any(a == "--force" or (a.startswith("-") and not a.startswith("--") and "f" in a) for a in rest):
                    pos, _ = self._split(raw, {"-e", "--exclude"})
                    for a in (pos or ["."]):
                        self.target(a, recursive=True)
            elif sub == "stash":
                if any(a in ("-u", "--include-untracked", "-a", "--all") for a in rest):
                    self.target(".", recursive=True)
            elif sub in ("apply", "am"):
                self._patch(raw, cmd, gcwd)
            elif sub == "push":
                self._push(rest, gcwd)
        finally:
            self.cwd = saved

    def _patch(self, args, cmd: Cmd, cwd):
        texts = list(cmd.stdin_texts)
        files = [a for a in self._split(args, {"-p", "-d", "-D", "-o", "-r", "-B", "-F", "-V", "-z", "-x", "--directory"})[0]]
        for k, a in enumerate(args):
            if a in ("-i", "--input") and k + 1 < len(args):
                files.append(args[k + 1])
        files += cmd.stdin_files
        for f in files:
            for alt in self.expand(f):
                p = os.path.expanduser(alt)
                p = p if os.path.isabs(p) else os.path.join(cwd or ".", p)
                try:
                    if os.path.isfile(p) and os.path.getsize(p) < (4 << 20):
                        texts.append(Path(p).read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    pass
                self.target(alt)  # 'patch file.txt' names the file it changes
        for t in texts:
            for line in t.splitlines():
                m = re.match(r"^(?:\+\+\+|---|rename from|rename to|copy to|diff --git)\s+(.*)$", line)
                if not m:
                    continue
                for pth in m.group(1).split():
                    pth = re.sub(r"^[ab]/", "", pth.split("\t")[0])
                    if pth == "/dev/null":
                        continue
                    self.target(pth)

    def _push(self, rest, gcwd):
        pos, i = [], 0
        while i < len(rest):
            a = rest[i]
            if a in ("-f", "--force", "--mirror", "--force-if-includes") or a.startswith("--force-with-lease") or a == "--all" \
                    or (a.startswith("-") and not a.startswith("--") and "f" in a[1:]):
                forbid("push-force", "git push " + a)
            if a in ("-o", "--push-option", "--repo", "--receive-pack", "--exec"):
                i += 2
                continue
            if not a.startswith("-"):
                pos.append(a)
            i += 1
        refspecs = pos[1:]
        for r in refspecs:
            if r.startswith("+"):
                forbid("push-force", "git push " + r)
            dst = r.split(":", 1)[1] if ":" in r else r
            if dst.casefold() in ("main", "refs/heads/main"):
                forbid("push-main", "git push " + r)
            if dst.casefold() == "head" and current_branch(gcwd) == "main":
                forbid("push-main", "git push HEAD (on main)")
        if not refspecs and current_branch(gcwd) == "main":
            forbid("push-main", "git push (current branch is main)")


def current_branch(cwd):
    """Branch name from .git/HEAD (worktrees included), read without running git; None when unknown."""
    if not cwd:
        return None
    cur = cwd
    for _ in range(64):
        g = os.path.join(cur, ".git")
        try:
            if os.path.isdir(g):
                head = os.path.join(g, "HEAD")
            elif os.path.isfile(g):
                line = Path(g).read_text(encoding="utf-8").strip()
                gd = line.split(":", 1)[1].strip() if line.startswith("gitdir:") else ""
                head = os.path.join(gd if os.path.isabs(gd) else os.path.join(cur, gd), "HEAD")
            else:
                head = None
            if head:
                txt = Path(head).read_text(encoding="utf-8").strip()
                return txt[len("ref: refs/heads/"):] if txt.startswith("ref: refs/heads/") else None
        except OSError:
            return None
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent
    return None


# ------------------------------------------------------------------ decision

def decide(payload, root=None, vaults=()):
    """Return a deny reason (str) or None (no objection). Never raises for well-formed dict input."""
    tool = payload.get("tool_name") if isinstance(payload, dict) else None
    if tool not in FILE_TOOLS and tool not in SHELL_TOOLS:
        return None
    ti = payload.get("tool_input")
    cwd = payload.get("cwd") or os.getcwd()
    try:
        policy = Policy(root, vaults)
        if not isinstance(ti, dict):
            raise Deny("fail-closed", "", "tool_input is missing or not an object")
        if tool in FILE_TOOLS:
            path = next((ti[k] for k in PATH_KEYS if isinstance(ti.get(k), str) and ti.get(k)), None)
            if path is None:
                raise Deny("fail-closed", "", "no file path in tool_input")
            p = os.path.expanduser(path)
            p = p if os.path.isabs(p) else os.path.join(cwd, p)
            d = policy.classify(p)
            if d:
                raise d
            return None
        command = ti.get("command")
        if not isinstance(command, str):
            raise Deny("fail-closed", "", "no command string in tool_input")
        Shell(policy, os.path.normpath(cwd)).analyze(command)
        return None
    except Deny as d:
        return d.message(tool)
    except Exception as e:  # noqa: BLE001  (a bug in the hook must not open the door)
        return Deny("fail-closed", "", f"internal error in the hook ({type(e).__name__})").message(tool)


def _sniff_tool(raw: str):
    m = re.search(r'"tool_name"\s*:\s*"([^"]+)"', raw or "")
    return m.group(1) if m else None


def deny_json(reason: str) -> str:
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                              "permissionDecisionReason": reason}})


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    vaults = [argv[k + 1] for k, a in enumerate(argv) if a == "--vault" and k + 1 < len(argv)]
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("not an object")
    except Exception:  # noqa: BLE001
        tool = _sniff_tool(raw)
        if tool is not None and tool not in FILE_TOOLS and tool not in SHELL_TOOLS:
            return 0
        print(deny_json(Deny("fail-closed", "", "the hook input is not a JSON object").message(tool or "tool call")))
        return 0
    reason = decide(payload, vaults=vaults)
    if reason:
        print(deny_json(reason))
    return 0


if __name__ == "__main__":
    sys.exit(main())
