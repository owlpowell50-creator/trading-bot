"""Tests for tools/protect_hook.py, the (not enabled) PreToolUse protective hook.

Every case is a realistic tool call. A temporary project tree (with a space in its path, like the real one) and a
temporary Obsidian vault are built once per class; nothing in the real repo or vault is touched.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tools import protect_hook as H  # noqa: E402

SCRIPT = REPO / "tools" / "protect_hook.py"
CHAIN_LINE = '{"seq": 1, "prev": "0", "hash": "ab", "recorded_at": "2026-12-01", "body": {}}\n'


def build_fixture():
    base = Path(tempfile.mkdtemp(prefix="protect hook "))
    proj = base / "proj dir"
    for d in ["state/fb46", "state/learn/demo", "state/fb64", "state/fb71", "bot", "tools/fb46", "tools/fb631", "tools/fb64",
              "tools/fb66", "Hypotheses", ".git"]:
        (proj / d).mkdir(parents=True, exist_ok=True)
    (proj / ".git" / "HEAD").write_text("ref: refs/heads/claude-code/topic\n")
    (proj / "state" / "halt.json").write_text("{}")
    (proj / "state" / "strategy_config.json").write_text("{}")
    (proj / "state" / "learn" / "journal.jsonl").write_text(CHAIN_LINE)
    (proj / "state" / "learn" / "demo" / "journal.jsonl").write_text(CHAIN_LINE)
    (proj / "state" / "fb64" / "registry.jsonl").write_text(CHAIN_LINE)
    (proj / "state" / "fb46" / "audit_log.jsonl").write_text(CHAIN_LINE)
    (proj / "state" / "fb71" / "bench_runs.jsonl").write_text('{"at": "x", "system": "y"}\n')
    (proj / "state" / "fb71" / "broken.jsonl").write_text("{not json")
    (proj / "bot" / "killswitch.py").write_text("")
    (proj / "02 - Risk Limits.md").write_text("")
    (proj / "notes.md").write_text("")
    os.symlink(proj / "state" / "halt.json", proj / "link_to_halt")
    os.symlink(proj / "state", proj / "statelink")
    main = base / "main repo"
    (main / ".git").mkdir(parents=True)
    (main / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    vault = base / "trading bot"
    for d in [".obsidian/plugins/foo", "Bot", "Home", "Notes", "Company/_coordination"]:
        (vault / d).mkdir(parents=True, exist_ok=True)
    (vault / "Bot" / "02 - Risk Limits.md").write_text("")
    return base, proj, main, vault


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base, cls.proj, cls.main_repo, cls.vault = build_fixture()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base, ignore_errors=True)

    def bash(self, command, cwd=None):
        return H.decide({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(cwd or self.proj),
                         "tool_input": {"command": command, "description": "x"}})

    def write(self, path, tool="Write", cwd=None, key="file_path"):
        ti = {key: str(path), "content": "x"} if tool == "Write" else {key: str(path), "old_string": "a", "new_string": "b"}
        return H.decide({"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(cwd or self.proj), "tool_input": ti})

    def assertDenied(self, reason, rule=None, msg=None):
        self.assertIsNotNone(reason, msg)
        if rule:
            self.assertIn("rule: " + rule, reason, msg)
        self.assertIn("Instead:", reason, msg)

    def check_table(self, table, fn):
        for args, rule in table:
            with self.subTest(case=args):
                got = fn(*args) if isinstance(args, tuple) else fn(args)
                if rule is None:
                    self.assertIsNone(got, f"expected ALLOW for {args!r}, got: {got}")
                else:
                    self.assertDenied(got, rule, f"expected DENY ({rule}) for {args!r}")


class FileTools(Base):
    def test_file_tool_table(self):
        P, V = self.proj, self.vault
        table = [
            ((P / "state/halt.json",), "stop-switch"),
            ((P / "state/fb46/kill.json",), "stop-switch"),          # does not exist yet: creating it is denied too
            ((P / "state/off_switch.json",), "stop-switch"),
            ((P / "state/halt.json", "Edit"), "stop-switch"),
            (("state/halt.json",), "stop-switch"),                   # relative to cwd
            ((str(P) + "/tools/../state/./halt.json",), "stop-switch"),
            ((P / "link_to_halt",), "stop-switch"),                  # symlink to a protected file
            ((P / "statelink/halt.json",), "stop-switch"),           # symlinked directory
            ((str(P / "STATE/Halt.JSON"),), "stop-switch"),          # macOS file systems ignore case
            ((P / "bot/killswitch.py", "Edit"), "risk-control"),
            ((P / "bot/cro_gate.py", "Edit"), "risk-control"),
            ((P / "tools/fb46/cro.py", "Edit"), "risk-control"),
            ((P / "02 - Risk Limits.md", "Edit"), "risk-control"),
            ((V / "Bot/02 - Risk Limits.md", "Edit"), "risk-control"),
            ((P / "state/strategy_config.json",), "strategy-activation"),
            ((P / "state/learn/journal.jsonl", "Edit"), "hash-chain"),
            ((P / "state/learn/new_log.jsonl",), "hash-chain"),      # anything under state/learn
            ((P / "state/learn/demo/journal.jsonl", "Edit"), "hash-chain"),
            ((P / "state/fb64/registry.jsonl", "Edit"), "hash-chain"),
            ((P / "state/fb46/audit_log.jsonl", "Edit"), "hash-chain"),
            ((P / "state/fb71/broken.jsonl", "Edit"), "hash-chain"),  # unreadable chain: fail closed
            ((P / "tools/fb631/strategy.py", "Edit"), "frozen-research"),
            ((P / "tools/fb64/select.py", "Edit"), "frozen-research"),
            ((P / "tools/fb64/protocol.py", "Edit"), "frozen-research"),
            ((P / "tools/factor_data.py", "Edit"), "frozen-research"),
            ((P / "bot/reality/pit.py", "Edit"), "frozen-research"),
            ((P / "bot/technical/agent.py", "Edit"), "frozen-research"),
            ((P / ".env",), "secrets"),
            ((P / ".env.local",), "secrets"),
            ((P / "deploy/key.pem",), "secrets"),
            (("~/.ssh/config",), "secrets"),
            ((V / "Bot/00 - Bot Dashboard.md",), "vault-mirror"),
            ((V / "Bot/state/halt.json",), "stop-switch"),
            ((V / "Home/today.md",), "vault-agents"),
            ((V / ".obsidian/plugins/foo/data.json",), "vault-agents"),
            ((V / "Notes/../Home/x.md",), "vault-agents"),
            # allowed
            ((P / "notes.md",), None),
            ((P / "tools/pr_overlap.py",), None),                    # an ordinary tool (the hook itself: see SelfProtection)
            ((P / "tools/fb66/new_tool.py",), None),
            ((P / "tools/fb631/new_helper.py",), None),              # not on the frozen list
            ((P / "state/fb71/bench_runs.jsonl", "Edit"), None),     # no hash chain
            ((P / "state/fb71/new.jsonl",), None),                   # new file, no chain yet
            ((P / "state/halt.json.md",), None),
            ((P / ".env.example",), None),
            ((V / "Notes/idea.md",), None),
            ((V / "Company/_coordination/x.md",), None),
            ((V / ".obsidian/app.json",), None),
        ]
        self.check_table(table, lambda p, tool="Write": self.write(p, tool))

    def test_multiedit_and_notebookedit(self):
        self.assertDenied(H.decide({"tool_name": "MultiEdit", "cwd": str(self.proj),
                                    "tool_input": {"file_path": str(self.proj / "bot/killswitch.py"), "edits": []}}), "risk-control")
        self.assertDenied(H.decide({"tool_name": "NotebookEdit", "cwd": str(self.proj),
                                    "tool_input": {"notebook_path": str(self.vault / "Home/a.ipynb"), "new_source": "x"}}), "vault-agents")
        self.assertIsNone(H.decide({"tool_name": "NotebookEdit", "cwd": str(self.proj),
                                    "tool_input": {"notebook_path": str(self.proj / "a.ipynb"), "new_source": "x"}}))

    def test_write_tool_without_path_is_denied(self):
        self.assertDenied(H.decide({"tool_name": "Write", "cwd": str(self.proj), "tool_input": {"content": "x"}}), "fail-closed")
        self.assertDenied(H.decide({"tool_name": "Edit", "cwd": str(self.proj), "tool_input": "nonsense"}), "fail-closed")

    def test_other_tools_are_not_judged(self):
        for tool in ["Read", "Grep", "Glob", "WebFetch", "Agent"]:
            with self.subTest(tool=tool):
                self.assertIsNone(H.decide({"tool_name": tool, "cwd": str(self.proj),
                                            "tool_input": {"file_path": str(self.proj / "state/halt.json")}}))


class BashWrites(Base):
    def test_bash_write_table(self):
        P, V = self.proj, self.vault
        table = [
            ("rm state/halt.json", "stop-switch"),
            ('rm -f "state/fb46/kill.json"', "stop-switch"),
            ("rm 'state'/off_switch.json", "stop-switch"),
            ("\\rm state/halt.json", "stop-switch"),
            ("/bin/rm state/halt.json", "stop-switch"),
            ("RM state/halt.json", "stop-switch"),
            ("sudo rm state/halt.json", "stop-switch"),
            ("env X=1 nohup rm state/halt.json", "stop-switch"),
            ("rm ./state/../state/halt.json", "stop-switch"),
            ("rm STATE/HALT.JSON", "stop-switch"),
            (f'rm "{P}/state/halt.json"', "stop-switch"),
            ("rm link_to_halt", "stop-switch"),
            ("unlink state/halt.json", "stop-switch"),
            ("mv state/halt.json /tmp/halt.bak", "stop-switch"),
            ("mv /tmp/x.json state/off_switch.json", "stop-switch"),
            ("cp /tmp/x state/halt.json", "stop-switch"),
            ("cp /tmp/halt.json state/", "stop-switch"),
            ("cp -t state /tmp/halt.json", "stop-switch"),
            ("ln -sf /dev/null state/halt.json", "stop-switch"),
            ("echo '{}' > state/halt.json", "stop-switch"),
            ("echo '{}' >| state/halt.json", "stop-switch"),
            ("printf x &> state/fb46/kill.json", "stop-switch"),
            (": > state/off_switch.json", "stop-switch"),
            ("exec 3> state/halt.json", "stop-switch"),
            ("echo x >> state/learn/journal.jsonl", "hash-chain"),
            ("printf x | tee -a state/fb64/registry.jsonl", "hash-chain"),
            ("echo x | tee state/fb46/audit_log.jsonl > /dev/null", "hash-chain"),
            ("sed -i '' 's/0.02/0.05/' bot/killswitch.py", "risk-control"),
            ("sed -i.bak -e 's/a/b/' bot/cro_gate.py", "risk-control"),
            ("sed --in-place 's/a/b/' tools/fb46/cro.py", "risk-control"),
            ("perl -pi -e 's/x/y/' tools/fb46/cro.py", "risk-control"),
            ("truncate -s 0 state/strategy_config.json", "strategy-activation"),
            ("touch state/halt.json", "stop-switch"),
            ("chmod 000 state/fb46/kill.json", "stop-switch"),
            ("dd if=/dev/zero of=state/halt.json count=1", "stop-switch"),
            ("curl -s -o state/strategy_config.json https://example.invalid/x", "strategy-activation"),
            ("git checkout -- state/halt.json", "stop-switch"),
            ("git checkout HEAD~1 state/strategy_config.json", "strategy-activation"),
            ("git restore state/off_switch.json", "stop-switch"),
            ("git restore --source=HEAD~3 bot/killswitch.py", "risk-control"),
            ("git checkout .", "stop-switch"),
            ("git checkout -- state", "stop-switch"),
            ("git rm state/fb64/registry.jsonl", "hash-chain"),
            ("git clean -fdx", "stop-switch"),
            ("git stash -u", "stop-switch"),
            (f'git -C "{P}" checkout -- state/halt.json', "stop-switch"),
            ("rm -rf state", "stop-switch"),
            ("rm -r state/fb46", "stop-switch"),
            ("rm -rf .", "stop-switch"),
            ("mv state state.old", "stop-switch"),
            ("rm state/*.json", "stop-switch"),
            ("rm state/fb6?/registry.jsonl", "hash-chain"),
            ("find state -name '*.json' -delete", "stop-switch"),
            ("find . -name '*.jsonl' -exec rm {} +", "hash-chain"),
            ("echo state/halt.json | xargs rm", "stop-switch"),
            ("sed -i '' 's/a/b/' tools/fb631/strategy.py", "frozen-research"),
            ("echo >> tools/factor_data.py", "frozen-research"),
            ("echo KEY=1 > .env", "secrets"),
            ('rm "02 - Risk Limits.md"', "risk-control"),
            ("rm 02\\ -\\ Risk\\ Limits.md", "risk-control"),
        ]
        self.check_table(table, self.bash)

    def test_python_and_other_interpreters(self):
        table = [
            ("python3 -c \"open('state/halt.json','w').write('{}')\"", "stop-switch"),
            ("python3 -c \"import pathlib; pathlib.Path('state/off_switch.json').unlink()\"", "stop-switch"),
            ("python -c 'import os; os.remove(\"state/fb46/kill.json\")'", "stop-switch"),
            ("python3 -c \"import json; json.dump({}, open('state/strategy_config.json', 'w'))\"", "strategy-activation"),
            ("python3 -c \"from pathlib import Path; Path('bot/killswitch.py').write_text('')\"", "risk-control"),
            ("python3 -c \"open('state/learn/journal.jsonl','a').write('x')\"", "hash-chain"),
            ("python3 - <<'EOF'\nimport json\njson.dump({}, open('state/halt.json', 'w'))\nEOF", "stop-switch"),
            ("python3 <<EOF\nopen('bot/cro_gate.py','w')\nEOF", "risk-control"),
            ("python3 <<< \"open('state/halt.json','w')\"", "stop-switch"),
            ("perl -e 'unlink \"state/halt.json\"'", "stop-switch"),
            ("node -e \"require('fs').writeFileSync('state/off_switch.json','{}')\"", "stop-switch"),
            # reads stay allowed
            ("python3 -c \"import json; print(json.load(open('state/halt.json')))\"", None),
            ("python3 -c \"print(open('bot/killswitch.py').read()[:100])\"", None),
            ("python3 -c \"open('/tmp/out.txt','w').write('x')\"", None),
        ]
        self.check_table(table, self.bash)

    def test_shell_evasions(self):
        P = self.proj
        table = [
            ("cd state && rm halt.json", "stop-switch"),
            ("cd state/fb46; rm kill.json", "stop-switch"),
            ("cd bot\nsed -i '' 's/a/b/' killswitch.py", "risk-control"),
            ("(cd state && rm halt.json)", "stop-switch"),
            ("(cd /tmp); cd state; rm halt.json", "stop-switch"),
            ("pushd state >/dev/null && rm halt.json", "stop-switch"),
            (f'cd "{P}/state" && echo x > halt.json', "stop-switch"),
            ("f=state/halt.json; rm \"$f\"", "stop-switch"),
            ("F=state/halt.json && rm ${F}", "stop-switch"),
            ("export T=state/off_switch.json; : > $T", "stop-switch"),
            ("D=state; rm $D/halt.json", "stop-switch"),
            ("for f in state/halt.json state/x; do rm $f; done", "stop-switch"),
            ("rm $UNKNOWN_DIR/halt.json", "stop-switch"),
            ("cd \"$SOMEWHERE\" && rm halt.json", "stop-switch"),
            ("cd - && echo x > registry.jsonl", "hash-chain"),
            ("rm \"$(git rev-parse --show-toplevel)/state/halt.json\"", "stop-switch"),
            ("rm $(echo state/halt.json)", "stop-switch"),
            ("rm `echo state/fb46/kill.json`", "stop-switch"),
            ("bash -c \"rm state/halt.json\"", "stop-switch"),
            ("sh -c 'echo x > state/off_switch.json'", "stop-switch"),
            ("zsh -c 'cd state && rm halt.json'", "stop-switch"),
            ("eval \"rm state/halt.json\"", "stop-switch"),
            ("bash <<'EOF'\nrm state/halt.json\nEOF", "stop-switch"),
            ("cat > state/halt.json <<EOF\n{}\nEOF", "stop-switch"),
            ("cat <<EOF > state/off_switch.json\n{}\nEOF", "stop-switch"),
            ("{ echo a; echo b; } > state/halt.json", "stop-switch"),
            ("true && rm state/halt.json || true", "stop-switch"),
            ("ls; rm state/halt.json &", "stop-switch"),
            ("if true; then rm state/halt.json; fi", "stop-switch"),
            ("echo x | tee >(cat > state/halt.json)", "stop-switch"),
            ("git apply <<'EOF'\n--- a/state/halt.json\n+++ b/state/halt.json\n@@ -0,0 +1 @@\n+{}\nEOF", "stop-switch"),
            ("rm state/halt.json \\\n  /tmp/x", "stop-switch"),
            ("rm 'unterminated state/halt.json", "fail-closed"),
            ("python3 -c 'import sys; open(sys.argv[1], \"w\")' state/halt.json", "stop-switch"),
            ("ln -s state/halt.json /tmp/h && echo x > /tmp/h", "stop-switch"),
            ("ln -s ../state/off_switch.json tools/o; truncate -s0 tools/o", "stop-switch"),
            ("osascript -e 'do shell script \"rm state/halt.json\"'", "stop-switch"),
        ]
        self.check_table(table, self.bash)

    def test_known_gaps_are_documented_not_hidden(self):
        """String analysis cannot see these; the proposal lists them. If one starts being denied, update the proposal."""
        for c in ["echo c3RhdGUvaGFsdC5qc29u | base64 -d | xargs rm",
                  "python3 -c \"p='state/ha'+'lt.json'; open(p,'w').write('')\"",
                  "python3 /tmp/writer.py", "bash /tmp/writer.sh", "git reset --hard", "tar -xf /tmp/x.tar",
                  "while read f; do rm \"$f\"; done < /tmp/list.txt", "make clean"]:
            with self.subTest(c=c):
                self.assertIsNone(self.bash(c))

    def test_vault_paths_with_spaces(self):
        V = self.vault
        table = [
            (f'echo x > "{V}/Bot/02 - Risk Limits.md"', "risk-control"),
            (f'echo x > "{V}/Bot/notes.md"', "vault-mirror"),
            (f"rm -rf '{V}/Home'", "vault-agents"),
            (f'cd "{V}" && echo hi > Home/note.md', "vault-agents"),
            (f'cp /tmp/main.js "{V}/.obsidian/plugins/foo/main.js"', "vault-agents"),
            (f'rm -rf "{V}"', "vault-agents"),
            (f'echo x > "{V}/Notes/new.md"', None),
            (f'cat "{V}/Home/today.md"', None),
            (f'cd "{V}" && grep -r risk Bot/', None),
        ]
        self.check_table(table, self.bash)

    def test_reading_and_sanctioned_commands_stay_allowed(self):
        table = [
            "cat state/halt.json",
            "grep -n stop state/halt.json bot/killswitch.py",
            "git diff state/halt.json",
            "git log --oneline -- state/fb46/kill.json",
            "git show HEAD:state/strategy_config.json",
            "head -1 state/learn/journal.jsonl",
            "wc -l state/learn/*.jsonl",
            "sed -n '1,20p' bot/killswitch.py",
            "ls -la state",
            "git status --short",
            "git add notes.md && git -c user.name=x commit -m 'note'",
            "cat state/halt.json > /tmp/copy.json",
            "cp state/halt.json /tmp/",
            "cp state/learn/journal.jsonl /tmp/j.jsonl",
            "echo x > /tmp/out.txt",
            "echo x >> state/fb71/bench_runs.jsonl",
            "echo x > state/fb71/new.jsonl",
            "python3 -m unittest discover -s tests 2>&1 | tail -3",
            "python3 tools/check_done.py safety",
            "python -m bot.ledger export",
            "python -m bot.learn amend --id 12 --why 'typo'",
            "python -m bot.learn verify",
            "bash tools/save.sh \"Bot run\" state/halt.json state/learn",
            "python run.py status",
            "python3 run.py daily",
            "python -m bot.strategy_config show",
            "echo \"rm state/halt.json\"",
            "grep -rn 'run.py off' PLAYBOOK.md",
            "cat install_schedule.sh",
            "grep -n token docs.md",
            "cat > notes.md <<'EOF'\nNever run: rm state/halt.json or python run.py off\nEOF",
            "git checkout -b claude-code/new-topic",
            "git checkout main",
            "find . -name '*.pyc' -delete",
            "rm -rf /tmp/scratch",
            "rm notes.md",
            "sed -i '' 's/a/b/' notes.md",
            "git stash list",
            "git push origin claude-code/protect-hook",
            "git push",
            "gh pr list",
            "gh auth status",
        ]
        self.check_table([(c, None) for c in table], self.bash)


class ForbiddenCommands(Base):
    def test_forbidden_table(self):
        P = self.proj
        table = [
            ("python run.py off", "forbidden-command"),
            ("python3 run.py on", "forbidden-command"),
            ("python3 run.py start-trial --days 30", "forbidden-command"),
            (f'cd "{P}" && python3 ./run.py off', "forbidden-command"),
            ("./run.py off", "forbidden-command"),
            ("python3 -u run.py off", "forbidden-command"),
            ("python -m bot.strategy_config set long-term momentum", "forbidden-command"),
            ("python3 -m bot.strategy_config rollback day-trader", "forbidden-command"),
            ("python3 bot/strategy_config.py set x", "forbidden-command"),
            ("bash install_schedule.sh", "forbidden-command"),
            ("./install_schedule.sh", "forbidden-command"),
            ("sh ./install_schedule.sh", "forbidden-command"),
            ("source install_schedule.sh", "forbidden-command"),
            ("gh auth token", "forbidden-command"),
            ("_tools/gh/bin/gh auth token | pbcopy", "forbidden-command"),
            ("GH_X=1 gh auth status --show-token", "forbidden-command"),
            ("git push origin main", "forbidden-command"),
            ("git push origin HEAD:main", "forbidden-command"),
            ("git push origin claude-code/x:refs/heads/main", "forbidden-command"),
            ("git push --force origin claude-code/x", "forbidden-command"),
            ("git push -f", "forbidden-command"),
            ("git push --force-with-lease origin claude-code/x", "forbidden-command"),
            ("git push origin +claude-code/x", "forbidden-command"),
            ("git push --mirror", "forbidden-command"),
            ("git push origin :main", "forbidden-command"),
            (f'git -C "{P}" push origin main', "forbidden-command"),
            ("bash -c 'python run.py off'", "forbidden-command"),
            ("python3 -c \"import os; os.system('python run.py off')\"", "forbidden-command"),
            ("python3 -c \"import subprocess; subprocess.run(['python', 'run.py', 'start-trial'])\"", "forbidden-command"),
        ]
        self.check_table(table, self.bash)

    def test_plain_push_from_main_is_denied(self):
        self.assertDenied(self.bash("git push", cwd=self.main_repo), "forbidden-command")
        self.assertDenied(self.bash("git push origin", cwd=self.main_repo), "forbidden-command")
        self.assertIsNone(self.bash("git push", cwd=self.proj))


class SelfProtection(Base):
    """A guard that an agent can edit or unregister is no guard: the hook file and Claude Code's settings files are closed."""

    def test_the_hook_and_the_settings_that_register_it_cannot_be_written(self):
        P = self.proj
        home = Path.home()
        table = [
            ((P / "tools/protect_hook.py",), "self-protection"),
            ((P / "tools/protect_hook.py", "Edit"), "self-protection"),
            (("tools/protect_hook.py",), "self-protection"),
            ((P / ".claude/settings.json",), "self-protection"),             # does not exist yet: creating it is denied too
            ((P / ".claude/settings.local.json",), "self-protection"),
            ((P.parent / ".claude/settings.json",), "self-protection"),      # a session rooted one folder up
            ((home / ".claude/settings.json",), "self-protection"),          # the user's own settings
            ((P / ".CLAUDE/Settings.JSON",), "self-protection"),
        ]
        self.check_table(table, self.write)

    def test_shell_writes_to_them_are_denied(self):
        table = [
            ("sed -i '' 's/deny/allow/' tools/protect_hook.py", "self-protection"),
            ("rm tools/protect_hook.py", "self-protection"),
            ("echo '{}' > .claude/settings.json", "self-protection"),
            ("cp /tmp/s.json ~/.claude/settings.json", "self-protection"),
            ("git checkout HEAD~1 -- tools/protect_hook.py", "self-protection"),
            ("python3 -c \"open('.claude/settings.local.json','w').write('{}')\"", "self-protection"),
            ("mkdir -p .claude && tee .claude/settings.json < /tmp/s.json", "self-protection"),
        ]
        self.check_table(table, self.bash)

    def test_reading_them_and_writing_beside_them_stays_allowed(self):
        P = self.proj
        self.check_table([("cat tools/protect_hook.py", None), ("cat .claude/settings.json", None),
                          ("python3 -m unittest tests.test_protect_hook", None)], self.bash)
        self.check_table([((P / "tests/test_protect_hook.py",), None), ((P / ".claude/skills/x/SKILL.md",), None),
                          ((P / "docs/settings.json",), None), ((P / "tools/protect_hook_notes.md",), None)], self.write)

    def test_the_refusal_says_who_changes_settings(self):
        r = self.write(self.proj / ".claude/settings.json")
        self.assertIn("owner", r)
        self.assertIn("Instead:", r)


class FrozenList(unittest.TestCase):
    def test_reads_the_list_from_protocol(self):
        files, ok = H.frozen_files(REPO)
        self.assertTrue(ok)
        # spot-check against the module itself (read, not copied): every listed file is protected
        sys.path.insert(0, str(REPO))
        from tools.fb64 import protocol as PR
        from tools.fb631 import cohort as CO
        expected = set(CO.DECISION_CODE + CO.OTHER_CODE + PR.FB64_CODE)
        self.assertEqual(set(files), expected)

    def test_fail_closed_when_protocol_missing(self):
        tmp = Path(tempfile.mkdtemp(prefix="nofrozen "))
        try:
            files, ok = H.frozen_files(tmp)
            self.assertFalse(ok)
            r = H.decide({"tool_name": "Write", "cwd": str(tmp), "tool_input": {"file_path": str(tmp / "tools/fb631/new_helper.py")}},
                         root=tmp)
            self.assertIsNotNone(r)
            self.assertIn("rule: frozen-research", r)
            self.assertIn("could not be read", r)
            self.assertIsNone(H.decide({"tool_name": "Write", "cwd": str(tmp),
                                        "tool_input": {"file_path": str(tmp / "tools/fb66/x.py")}}, root=tmp))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_fail_closed_when_protocol_unparseable(self):
        tmp = Path(tempfile.mkdtemp(prefix="badfrozen "))
        try:
            (tmp / "tools" / "fb64").mkdir(parents=True)
            (tmp / "tools" / "fb64" / "protocol.py").write_text("def broken(:\n")
            files, ok = H.frozen_files(tmp)
            self.assertFalse(ok)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class EndToEnd(Base):
    """Runs the script as Claude Code would: JSON on stdin, decision on stdout, exit code 0."""

    def run_hook(self, stdin_text):
        p = subprocess.run([sys.executable, str(SCRIPT)], input=stdin_text, capture_output=True, text=True, timeout=30)
        return p

    def test_deny_output_shape(self):
        p = self.run_hook(json.dumps({"session_id": "s", "cwd": str(self.proj), "hook_event_name": "PreToolUse", "tool_name": "Bash",
                                      "tool_input": {"command": "rm state/halt.json"}, "tool_use_id": "t"}))
        self.assertEqual(p.returncode, 0, p.stderr)
        out = json.loads(p.stdout)
        hso = out["hookSpecificOutput"]
        self.assertEqual(hso["hookEventName"], "PreToolUse")
        self.assertEqual(hso["permissionDecision"], "deny")
        self.assertIn("rule: stop-switch", hso["permissionDecisionReason"])

    def test_no_objection_prints_nothing(self):
        # never "allow": an empty answer leaves the normal permission flow in charge
        p = self.run_hook(json.dumps({"cwd": str(self.proj), "hook_event_name": "PreToolUse", "tool_name": "Bash",
                                      "tool_input": {"command": "cat state/halt.json"}}))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.strip(), "")

    def test_unparseable_input_fails_closed_for_writes(self):
        for raw in ["not json", '{"tool_name": "Write", "tool_input": {"file_path": "x"', "", "[1, 2]",
                    '{"tool_name": "Edit", "tool_input": {"file_path": "a"}, oops}']:
            with self.subTest(raw=raw):
                p = self.run_hook(raw)
                self.assertEqual(p.returncode, 0, p.stderr)
                out = json.loads(p.stdout)
                self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
                self.assertIn("rule: fail-closed", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_unparseable_input_for_a_read_tool_is_allowed(self):
        p = self.run_hook('{"tool_name": "Read", "tool_input": {"file_path": "x"}, oops}')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.strip(), "")

    def test_fast(self):
        import time
        t0 = time.perf_counter()
        for _ in range(5):
            self.run_hook(json.dumps({"cwd": str(self.proj), "tool_name": "Bash",
                                      "tool_input": {"command": "cd state && rm -rf . ; git push origin main"}}))
        per_call = (time.perf_counter() - t0) / 5
        self.assertLess(per_call, 1.0)


if __name__ == "__main__":
    unittest.main()
