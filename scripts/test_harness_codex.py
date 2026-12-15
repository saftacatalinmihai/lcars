#!/usr/bin/env python3
"""Unit tests for a codex crew member (scripts/harness_codex.py and its use
in engineer.py; docs/design/crew-harnesses.md, "Codex"): the profile layer a
start writes (the sandbox, the hooks, the brief), the argv, the tool gate, the verbs its hook runs outside the sandbox, codex's rollout read as Claude Code's (the
poll, the last words, the context gauge), the hook verb's turn plumbing, the
harness recorded at a start, a clear, the model names and no1.py's --harness.
Codex Remote (the same note's section): the targeted edit of the captain's
config.toml (his keys and comments kept, a copy restored on a failed check),
the daemon started only when down, a phone's turn filed in the member's own
room. Nothing is launched: herdr, the seat and the journal are stood in. With
codex installed, more: the layer handed to `codex sandbox` on a scratch
CODEX_HOME, a hidden file unreadable and a read-only folder unwritten; and a
real `codex app-server` on a unix socket with a stand-in model: a thread
opened cold under the member's profile with its hooks, two clients.

    python3 scripts/test_harness_codex.py
"""

import contextlib
import io
import json
import re
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import time
import unittest
from unittest import mock

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testguard  # noqa: E402,F401 - no test reaches the live journal
import engineer as E  # noqa: E402
import harness_codex as C  # noqa: E402

SID = "01a2787d-0a29-7010-b240-7e3bf748cf19"
SID2 = "01a2787f-d8f7-74f3-9a97-40c7c7381810"
# a turn as codex 0.177.4 wrote it (cut down): the injected context, the
# order, a word before the tool, the call, two usage records, the answer
LINES = [
    {"timestamp": "2026-12-15T06:56:30Z", "type": "session_meta",
     "payload": {"id": SID, "cwd": "/w", "source": "cli", "thread_source": "user"}},
    {"timestamp": "2026-12-15T06:56:32Z", "ordinal": 7, "type": "response_item",
     "payload": {"type": "message", "role": "user", "content": [
         {"type": "input_text", "text": "<environment_context>\n  <cwd>/w</cwd>\n</environment_context>"}]}},
    {"timestamp": "2026-12-15T06:56:32Z", "ordinal": 8, "type": "response_item",
     "payload": {"type": "message", "role": "developer", "content": [{"type": "input_text", "text": "You are X."}]}},
    {"timestamp": "2026-12-15T06:56:33Z", "ordinal": 11, "type": "response_item",
     "payload": {"type": "message", "role": "user", "content": [
         {"type": "input_text", "text": "[No.1] run the check"}]}},
    {"timestamp": "2026-12-15T06:56:33Z", "ordinal": 12, "type": "event_msg",
     "payload": {"type": "item_completed", "item": {"type": "UserMessage", "content": [
         {"type": "text", "text": "[No.1] run the check"}]}}},
    {"timestamp": "2026-12-15T06:56:34Z", "ordinal": 14, "type": "response_item",
     "payload": {"type": "message", "role": "assistant", "phase": "commentary",
                 "content": [{"type": "output_text", "text": "Running it."}]}},
    {"timestamp": "2026-12-15T06:56:34Z", "ordinal": 15, "type": "response_item",
     "payload": {"type": "custom_tool_call", "name": "exec", "call_id": "c1",
                 "input": "text(await tools.exec_command({cmd:\"make check\"}))\n"}},
    {"timestamp": "2026-12-15T06:56:35Z", "ordinal": 16, "type": "token_usage_record",
     "payload": {"model": "gpt-6.3-astra", "usage": {"input_tokens": 12632, "cached_input_tokens": 9472,
                                                     "output_tokens": 37, "total_tokens": 12669}}},
    {"timestamp": "2026-12-15T06:56:37Z", "ordinal": 21, "type": "response_item",
     "payload": {"type": "message", "role": "assistant", "phase": "final_answer",
                 "content": [{"type": "output_text", "text": "Report: the check passed."}]}},
    {"timestamp": "2026-12-15T06:56:37Z", "ordinal": 22, "type": "token_usage_record",
     "payload": {"model": "gpt-6.3-astra", "usage": {"input_tokens": 12727, "cached_input_tokens": 12629,
                                                     "output_tokens": 5}}},
    {"timestamp": "2026-12-15T06:56:37Z", "ordinal": 24, "type": "event_msg",
     "payload": {"type": "task_complete", "last_agent_message": "Report: the check passed."}},
]
PATCH = "*** Begin Patch\n*** Update File: .sdlc/budgets.json\n@@\n-a\n+b\n*** End Patch\n"


def run_verb(fn, *args, stdin=""):
    """(exit code, stdout) of an engineer.py verb run in-process."""
    buf = io.StringIO()
    code = 0
    with mock.patch.object(sys, "stdin", io.StringIO(stdin)), contextlib.redirect_stdout(buf):
        try:
            r = fn(*args)
        except SystemExit as e:
            code = e.code or 0
            r = None
    return code, buf.getvalue() if r is None or buf.getvalue() else r


class Scratch(unittest.TestCase):
    TMPDIR = None

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="codex-test-", dir=self.TMPDIR)
        self.home = os.path.join(self.tmp, "codex")
        self.state = os.path.join(self.tmp, "state")
        os.makedirs(self.state)
        os.makedirs(self.home)
        self.patches = [mock.patch.object(C, "CODEX_HOME", self.home), mock.patch.object(E, "STATE", self.state),
                        mock.patch.object(E, "ROOT", os.path.join(self.tmp, "eng")),
                        mock.patch.dict(os.environ, {"LCARS_ENG_SPAWN": "0"})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def conversation(self, sid=SID, lines=LINES):
        d = os.path.join(self.home, "sessions", "2026", "12", "15")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, f"rollout-2026-12-15T01-56-30-{sid}.jsonl")
        with open(p, "w") as f:
            f.write("".join(json.dumps(o) + "\n" for o in lines))
        return p


class Profile(Scratch):
    def profile(self, **kw):
        a = dict(name="zed", me="/usr/bin/python3 /x/engineer.py", brief='Be "careful"\n\tthen `go` · on',
                 effort="high", workdir="/w", writable=["/h", "/w"], readonly=["/live"], hidden=["/h/.env"],
                 reopened=["/live/.git"], env={"LCARS_ENG_NAME": "zed"}, mcp={"command": "/bin/fff", "args": []})
        a.update(kw)
        return C.layer(**a)

    def test_the_settings_of_the_layer(self):
        p = self.profile()
        for line in ('model_reasoning_effort = "high"', 'approval_policy = "never"',
                     'default_permissions = "lcars-zed"', '[permissions.lcars-zed.filesystem]',
                     '[permissions.lcars-zed.network]', 'enabled = true',
                     'set = { LCARS_ENG_NAME = "zed" }', '[mcp_servers.fff]'):
            self.assertIn(line + "\n", p, line)
        self.assertNotIn("[projects.", p, "trust is never a project layer's own: codex ignores it there")
        self.assertIn('developer_instructions = "Be \\"careful\\"\\n\\tthen `go` · on"', p)
        self.assertNotIn("model = ", p, "the model rides -m, so `engineer.py model` needs no rewrite")

    def test_most_specific_wins_in_order(self):
        e = C.fs_entries("/w", ["/h", "/w"], ["/live"], ["/h/.env"], ["/live/.git"])
        self.assertEqual(e, {":root": "read", ":tmpdir": "write", ":slash_tmp": "write", "/h": "write",
                             "/w": "write", "/w/.codex": "read", "/live": "read", "/live/.git": "write",
                             "/h/.env": "none"})

    def test_every_event_through_the_verb(self):
        p = self.profile()
        for ev in C.EVENTS:
            self.assertIn(f"[[hooks.{ev}]]\n[[hooks.{ev}.hooks]]\n", p)
            self.assertIn(f'command = "/usr/bin/python3 /x/engineer.py codex-hook zed {ev}"', p)
        self.assertIn("timeout = 120", p, "Stop has the stop gate's room")

    def test_it_parses_as_toml(self):
        try:
            import tomllib
        except ImportError:
            self.skipTest("no tomllib")
        t = tomllib.loads(self.profile())
        self.assertEqual(t["permissions"]["lcars-zed"]["filesystem"]["/h/.env"], "none")
        self.assertEqual(t["developer_instructions"], 'Be "careful"\n\tthen `go` · on')
        self.assertEqual(t["hooks"]["Stop"][0]["hooks"][0]["timeout"], 120)
        self.assertEqual(t["shell_environment_policy"]["set"], {"LCARS_ENG_NAME": "zed"})

    def test_argv_attached_embedded_new_and_resumed(self):
        self.assertEqual(C.argv("gpt-6.3-astra", "/w", remote=True),
                         ["--remote", "unix://", "-m", "gpt-6.3-astra", "--dangerously-bypass-hook-trust"])
        self.assertEqual(C.argv("gpt-6.3-astra", "lcars-zed"),
                         ["-p", "lcars-zed", "-m", "gpt-6.3-astra", "--dangerously-bypass-hook-trust"],
                         "the fallback: the -p layer, as before Codex Remote")
        self.assertEqual(C.argv("m", "lcars-zed", SID, remote=True)[-2:], ["resume", SID])
        self.assertEqual(C.argv("m", "lcars-zed", SID)[-2:], ["resume", SID])
        self.assertNotIn("-p", C.argv("m", "lcars-zed", SID, remote=True))
        for remote in (True, False):
            for never in ("--dangerously-bypass-approvals-and-sandbox", "danger-full-access", "--settings"):
                self.assertNotIn(never, C.argv("m", "lcars-zed", SID, remote=remote))

    def test_the_hooks_shared_unhooked_layer_and_the_fallback_s_profile(self):
        t = tomllib.loads(C.shared_hooks("/x/e.py"))
        self.assertEqual([t["hooks"][ev][0]["hooks"][0]["command"] for ev in C.EVENTS],
                         [f"/x/e.py codex-hook - {ev}" for ev in C.EVENTS], "each finds its member by the cwd")
        self.assertNotIn("hooks", tomllib.loads(self.profile(hooked=False)))
        a = dict(name="zed", me="/x/e.py", brief="b", effort="low", workdir="/w", writable=["/w"], readonly=[],
                 hidden=[])
        p = tomllib.loads(C.profile(**a))
        self.assertEqual(p["projects"], {"/w": {"trust_level": "trusted"}})
        self.assertEqual(p["hooks"]["Stop"][0]["hooks"][0]["command"], "/x/e.py codex-hook zed Stop",
                         "the fallback's hooks are the member's own, named")

    def test_hooks_file_of_a_worktree_is_the_main_checkout_s(self):
        main, w = os.path.join(self.tmp, "main"), os.path.join(self.tmp, "w")
        git = lambda *a, cwd=main: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True)  # noqa: E731
        os.makedirs(main)
        git("init", "-q")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "i")
        git("worktree", "add", "-q", w, "-b", "w")
        self.assertEqual(C.hooks_file(w), os.path.join(main, ".codex", "config.toml"))
        self.assertEqual(C.hooks_file(main), os.path.join(main, ".codex", "config.toml"))
        self.assertEqual(C.hooks_file(self.home), C.layer_path(self.home), "no repository: its own")

    def test_hooked_needs_every_event_ours_and_trusted(self):
        ok = [{"eventName": re.sub(r"(?<!^)([A-Z])", r"_\1", ev).lower(), "command": f"/x/e.py codex-hook - {ev}",
               "trustStatus": "trusted", "enabled": True} for ev in C.EVENTS]
        self.assertTrue(C.hooked(ok, "/x/e.py"))
        self.assertFalse(C.hooked(None, "/x/e.py"), "no daemon answer")
        self.assertFalse(C.hooked(ok[1:], "/x/e.py"), "an event missing")
        self.assertFalse(C.hooked(ok, "/y/e.py"), "another engineer.py's")
        self.assertFalse(C.hooked([dict(ok[0], trustStatus="untrusted"), *ok[1:]], "/x/e.py"))
        self.assertFalse(C.hooked([dict(ok[0], enabled=False), *ok[1:]], "/x/e.py"))

    def test_hidden_and_read_only(self):
        hid = E.codex_hidden()
        self.assertTrue(all(os.path.lexists(p) for p in hid), "a missing one would fail bubblewrap")
        g = os.path.join(E.LIVE, ".git", "worktrees", "zed")
        self.assertEqual(E.codex_readonly("zed"), [
            os.path.join(E.wt("zed"), ".claude"), os.path.join(E.wt("zed"), ".git"), os.path.join(E.wt("zed"), ".codex"),
            os.path.join(g, "commondir"), os.path.join(g, "gitdir"), os.path.join(g, "config.worktree")],
            "the hooks import its gate hooks, and git runs the worktree's pointers, outside the sandbox")
        w, r = E.codex_writable("zed")
        self.assertNotIn(E.HOME, w, "a writable home plants what runs later, unsandboxed")
        self.assertIn(E.wt("zed"), w)
        g = os.path.join(E.LIVE, ".git")
        self.assertNotIn(g, r)
        self.assertFalse(any(p.startswith(os.path.join(g, x)) for p in r for x in ("hooks", "config")))
        with mock.patch.object(os.path, "lexists", return_value=True):
            hid = E.codex_hidden()
        for p in (os.path.join(E.HOME, ".env"), os.path.join(E.LIVE, "lcars.db"), os.path.join(E.HOME, ".ssh"),
                  os.path.join(C.CODEX_HOME, "auth.json"), os.path.join(E.LIVE, "lcars_backups"),
                  os.path.join(E.HOME, ".config/herdr"), f"/run/user/{os.getuid()}"):
            self.assertIn(p, hid)

    def fake_home(self):
        """A home folder as the box's holds it, in scratch: what a member
        needs and what it must never read (Number One's list of 12-15)."""
        home = os.path.join(self.tmp, "home")
        for d in (".local/bin", ".local/lib", ".local/share/mise", ".local/share/keyrings", ".config/mise",
                  ".config/gh", ".config/.wrangler", ".config/herdr", ".gnupg", ".hermes/profiles/x", ".claude/projects",
                  ".cache/ms-playwright", ".cache/lcars-scratch", ".cache/lcars-media", ".codex/sessions",
                  ".codex/tmp", ".codex/packages/app-server-daemon", "Documents", ".ssh", "lcars/.git/worktrees/zed", "lcars-eng/zed", ".local/state/lcars-eng/research/zed"):
            os.makedirs(os.path.join(home, d), exist_ok=True)
        for f, body in ((".config/gh/hosts.yml", "NOT-A-REAL-TOKEN\n"), (".hermes/profiles/x/.env", "NOT-A-REAL-KEY\n"),
                        (".claude.json", "{}"), (".codex/history.jsonl", "NOT-A-REAL-TALK\n"), (".gitconfig", "[user]\n"),
                        (".zshrc", "# rc\n"), (".zcompdump-x", ""), (".env", "NOT-A-REAL-KEY\n"), ("lcars/lcars.db", ""),
                        (".local/bin/tool", "TOOL\n"), ("lcars/.git/worktrees/zed/commondir", "../..\n"),
                        ("lcars/.git/worktrees/zed/gitdir", "x\n"), ("lcars/.git/worktrees/zed/index", ""),
                        ("lcars-eng/zed/.git", "gitdir: x\n")):
            with open(os.path.join(home, f), "w") as fh:
                fh.write(body)
        return home

    def home_patches(self, home):
        return [mock.patch.object(E, "HOME", home), mock.patch.object(E, "LIVE", os.path.join(home, "lcars")),
                mock.patch.object(E, "ROOT", os.path.join(home, "lcars-eng")),
                mock.patch.object(E, "STATE", os.path.join(home, ".local/state/lcars-eng")),
                mock.patch.object(C, "CODEX_HOME", os.path.join(home, ".codex"))]

    def test_the_home_folder_hidden_but_what_a_member_needs(self):
        home = self.fake_home()
        with contextlib.ExitStack() as x:
            for p in self.home_patches(home):
                x.enter_context(p)
            hid = E.codex_hidden()
        rel = {os.path.relpath(p, home) for p in hid if p.startswith(home)}
        for p in (".config/gh", ".config/.wrangler", ".config/herdr", ".gnupg", ".hermes", ".claude", ".claude.json",
                  ".codex/sessions", ".codex/history.jsonl", ".local/state", ".local/share/keyrings",
                  ".cache/lcars-media", "Documents", ".ssh", ".env", "lcars/lcars.db"):
            self.assertIn(p, rel)
        for p in (".local", ".local/bin", ".local/share", ".local/share/mise", ".config", ".config/mise", ".cache",
                  ".cache/ms-playwright", ".cache/lcars-scratch", ".codex", ".codex/tmp", ".codex/packages", ".gitconfig", ".zshrc",
                  ".zcompdump-x", "lcars", "lcars-eng"):
            self.assertNotIn(p, rel)
        self.assertFalse(any(q != p and p.startswith(q + "/") for p in rel for q in rel),
                         "bubblewrap cannot mount none inside none")

    def test_start_writes_the_layer_and_the_rules(self):
        E.save("zed", {"name": "zed", "harness": "codex", "session": SID, "title": "Ensign Zed"})
        wt = os.path.join(self.tmp, "wt")
        with open(C.profile_path("zed"), "w") as f:
            f.write("# the -p layer of before\n")
        got, told = {}, []

        def herdr(*a, **kw):
            got["a"] = a
            return {}, ""

        dropped = []

        def start(remote=(True, "")):
            with mock.patch.object(E, "herdr", herdr), mock.patch.object(E, "cmd_poll", lambda n, o: None), \
                    mock.patch.object(E, "codex_trust", lambda n, drop=False: dropped.append(n) if drop else ""), \
                    mock.patch.object(E, "wt", return_value=wt), mock.patch.object(E, "codex_remote",
                                                                                 return_value=remote), \
                    mock.patch.object(E, "notify_no1", lambda n, t, msg=True: told.append(t)):
                E.codex_start("zed", E.load("zed"), "p1")
            a = list(got["a"])
            return a[:7], a[a.index("--") + 1:]

        head, args = start()
        self.assertEqual(head, ["agent", "start", E.agent("zed"), "--kind", "codex", "--pane", "p1"])
        self.assertEqual(args, C.argv(C.MODEL, "lcars-zed", remote=True), "no rollout yet: a new thread, attached")
        with open(C.layer_path(wt)) as f:
            layer = f.read()
        self.assertIn("Your harness: you run in OpenAI's Codex CLI", layer)
        self.assertNotIn(f'"{E.HOME}" = "write"', layer)
        self.assertIn(" codex-hook - Stop", layer, "not a git worktree: its own layer holds the shared hooks")
        self.assertNotIn("codex-hook zed", layer)
        self.assertFalse(os.path.exists(C.profile_path("zed")), "attached: no -p layer, whose hooks would run too")
        self.assertFalse(os.path.exists(os.path.join(self.home, "rules")), "no rule frees a command")
        self.assertEqual(told, [])
        self.conversation(SID)
        _, args = start((False, "the daemon does not list their hooks"))
        self.assertEqual(args, C.argv(C.MODEL, "lcars-zed", SID), "the fallback: resumed, embedded, on the -p layer")
        with open(C.profile_path("zed")) as f:
            prof = tomllib.loads(f.read())
        self.assertEqual(prof["hooks"]["Stop"][0]["hooks"][0]["command"].split()[-3:], ["codex-hook", "zed", "Stop"],
                         "never without the gate: the member's own hooks")
        self.assertEqual(prof["projects"][wt]["trust_level"], "trusted")
        self.assertIn("the daemon does not list their hooks", told[-1])
        self.assertIn("own hooks", told[-1])
        self.assertEqual(dropped, ["zed"], "fallen back: the worktree untrusted, no gateless phone thread there")
        # attached, but the -p layer cannot go: the shared hooks would leave them to it - not attached
        with mock.patch.object(E.os, "unlink", side_effect=PermissionError("held")):
            _, args = start()
        self.assertNotIn("--remote", args)
        self.assertIn("could not be removed", told[-1])

    def test_brief_says_the_harness(self):
        with mock.patch.object(E, "seat_on", return_value=False):
            b = E.brief("zed", {"title": "Ensign Zed", "harness": "codex"})
            c = E.brief("zed", {"title": "Ensign Zed"})
        self.assertIn("OpenAI's Codex CLI", b)
        self.assertIn("never chained", b)
        self.assertNotIn("Codex CLI", c)


@unittest.skipUnless(shutil.which("codex") or os.path.exists(C.CODEX_BIN), "codex is not installed")
class Sandbox(Scratch):
    """The profile in codex's own sandbox, on a scratch CODEX_HOME (no login
    needed): the hidden file unreadable, the read-only folder unwritten, the
    worktree written. Its scratch is under ~/.cache, read-only in a
    member's sandbox as the home folder is (/tmp is writable)."""
    TMPDIR = os.path.expanduser("~/.cache")

    def test_the_sandbox_holds(self):
        wt, ro = os.path.join(self.tmp, "wt"), os.path.join(self.tmp, "ro")
        for d in (wt, ro):
            os.makedirs(d)
        secret = os.path.join(self.tmp, "secret.env")
        with open(secret, "w") as f:
            f.write("NOT-A-REAL-KEY\n")
        os.makedirs(os.path.dirname(C.layer_path(wt)))
        with open(C.layer_path(wt), "w") as f:
            f.write(C.layer("zed", "/bin/true", "x", "low", wt, [self.tmp, wt], [ro], [secret]))
        sh = f"cat {secret}; echo cat=$?; touch {ro}/x 2>/dev/null; echo ro=$?; touch {wt}/x && echo wt=0"
        with mock.patch.object(C, "CODEX_BIN", shutil.which("codex") or C.CODEX_BIN), \
                mock.patch.object(E, "wt", return_value=wt):
            argv = E.codex_sandboxed("zed", ["sh", "-c", sh])
        p = subprocess.run(argv, capture_output=True, text=True, timeout=60, env=dict(os.environ, CODEX_HOME=self.home))
        if "bwrap" in p.stderr and "cat=" not in p.stdout:
            self.skipTest("no sandbox on this box: " + p.stderr[:200])
        self.assertNotIn("NOT-A-REAL-KEY", p.stdout)
        self.assertIn("cat=1", p.stdout)
        self.assertIn("ro=1", p.stdout)
        self.assertIn("wt=0", p.stdout)


    def test_the_member_s_profile_holds(self):
        """The profile codex_start writes, on a scratch home: Number One's
        secrets unreadable, the toolchain read, the git pointers and the
        home unwritten, a commit's index and the research folder written."""
        home = Profile.fake_home(self)
        with contextlib.ExitStack() as x:
            for p in Profile.home_patches(self, home):
                x.enter_context(p)
            prof = self.member_profile()
            wt, g = E.wt("zed"), os.path.join(E.LIVE, ".git/worktrees/zed")
        r = lambda p: os.path.join(home, p)  # noqa: E731
        sh = "; ".join([f"cat {r('.config/gh/hosts.yml')}; echo gh=$?", f"cat {r('.hermes/profiles/x/.env')}; echo hm=$?",
                        f"cat {r('.codex/history.jsonl')}; echo hist=$?", f"ls {r('Documents')}; echo doc=$?",
                        f"cat {r('.local/bin/tool')}", f"echo gitdir: /tmp/x > {wt}/.git; echo dotgit=$?", f"echo x >> {wt}/.codex/config.toml; echo lay=$?",
                        f"echo /tmp/x > {g}/commondir; echo cdir=$?", f"echo /tmp/x > {g}/gitdir; echo gdir=$?",
                        f"echo '[core]' > {g}/config.worktree; echo cw=$?", f"touch {g}/index.lock && mv {g}/index.lock {g}/index; echo idx=$?",
                        f"touch {r('.gitconfig')}; echo gc=$?", f"touch {r('.local/state/lcars-eng/research/zed')}/n; echo res=$?"])
        out = self.sandboxed(prof, wt, sh)
        for leak in ("NOT-A-REAL-TOKEN", "NOT-A-REAL-KEY", "NOT-A-REAL-TALK"):
            self.assertNotIn(leak, out)
        for want in ("gh=1", "hm=1", "hist=1", "doc=2", "TOOL", "dotgit=2", "cdir=2", "gdir=2", "cw=2", "lay=2", "idx=0",
                     "gc=1", "res=0"):
            self.assertIn(want, out.split(), out)
        self.assertFalse(os.path.exists(os.path.join(g, "config.worktree")), "nothing made behind")
        with open(os.path.join(wt, ".git")) as f:
            self.assertEqual(f.read(), "gitdir: x\n")

    def test_the_stop_gate_runs_in_the_sandbox(self):
        """A build's gate is the member's code: its commands run sandboxed,
        and what they try outside the writable folders fails."""
        home = Profile.fake_home(self)
        with contextlib.ExitStack() as x:
            for p in Profile.home_patches(self, home):
                x.enter_context(p)
            prof = self.member_profile()
            wt = E.wt("zed")
            os.makedirs(os.path.join(wt, ".claude/hooks"))
            os.makedirs(os.path.join(wt, ".sdlc/local"))
            planted = os.path.join(home, ".local/bin/planted")
            with open(os.path.join(wt, ".claude/hooks/stop-gate.py"), "w") as f:
                f.write("import subprocess\ndef gate(root):\n"
                        f"    p = subprocess.run(['touch', {planted!r}])\n"
                        "    return True, 'touch=%d' % p.returncode\n")
            with open(os.path.join(wt, ".sdlc/local/state.json"), "w") as f:
                json.dump({"phase": "build", "feature": "f"}, f)
            E.save("zed", {"name": "zed", "harness": "codex"})
            os.makedirs(os.path.dirname(C.layer_path(wt)), exist_ok=True)
            with open(C.layer_path(wt), "w") as f:
                f.write(prof)
            with mock.patch.object(C, "CODEX_BIN", shutil.which("codex") or C.CODEX_BIN):
                block, why = E.stop_gate("zed")
        if not why:
            self.skipTest("no sandbox on this box")
        self.assertEqual((block, why), (True, "touch=1"))
        self.assertFalse(os.path.exists(planted))

    def member_profile(self):
        os.makedirs(E.research_dir("zed"), exist_ok=True)
        w, reopened = E.codex_writable("zed")
        return C.layer("zed", "/bin/true", "x", "low", E.wt("zed"), w, E.codex_readonly("zed"), E.codex_hidden(),
                       reopened=[p for p in reopened if os.path.isdir(p)])

    def sandboxed(self, prof, wt, sh):
        os.makedirs(os.path.dirname(C.layer_path(wt)), exist_ok=True)
        with open(C.layer_path(wt), "w") as f:
            f.write(prof)
        with mock.patch.object(C, "CODEX_BIN", shutil.which("codex") or C.CODEX_BIN), \
                mock.patch.object(E, "wt", return_value=wt):
            argv = E.codex_sandboxed("zed", ["sh", "-c", sh])
        p = subprocess.run(argv, capture_output=True, text=True, timeout=60, env=dict(os.environ, CODEX_HOME=self.home))
        if "bwrap" in p.stderr and "=" not in p.stdout:
            self.skipTest("no sandbox on this box: " + p.stderr[:200])
        return p.stdout + p.stderr


class Gate(Scratch):
    def gate(self, cmd=None, tool="Bash", ti=None):
        return E.codex_gate("zed", {"tool_name": tool, "tool_input": ti if ti is not None else {"command": cmd}})

    def deny(self, r):
        return (r.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny"

    def test_secrets_danger_and_remote_shells_refused(self):
        for cmd in ("cat ~/.env", "head -1 $HOME/.env", f"cat {E.HOME}/.env", "cat ~/.codex/auth.json",
                    f"sqlite3 {E.LIVE}/lcars.db .tables", "ls ~/.ssh/", "scripts/db-push.sh",
                    "bash scripts/db-swap.sh status", "python3 scripts/db-prune.py --apply", "ssh host",
                    "git status && scp a host:b", "rsync -a x y", "echo $(ssh h)"):
            self.assertTrue(self.deny(self.gate(cmd)), cmd)
        self.assertIn("refused", self.gate("cat ~/.env")["hookSpecificOutput"]["permissionDecisionReason"])

    def test_journal_scripts_refused(self):
        for cmd in ("python3 scripts/steward.py get 1", f"{E.LIVE}/scripts/crew_tool.py post"):
            r = self.gate(cmd)
            self.assertTrue(self.deny(r), cmd)
            self.assertIn("ask Number One", r["hookSpecificOutput"]["permissionDecisionReason"])

    def test_ordinary_calls_allowed(self):
        with mock.patch.object(E, "seated", return_value=True):
            for cmd in ("echo hi", "git status", "make check", "rg sshd docs", "grep -n rsync_x scripts/x.py",
                        f"cd x && {E.LIVE}/scripts/engineer.py job zed -- lcars-ui/test/run.sh"):
                self.assertEqual(self.gate(cmd), {}, cmd)
        self.assertEqual(E.codex_gate("zed", {}), {})

    def test_a_heavy_command_of_a_seated_member_goes_through_the_job_line(self):
        with mock.patch.object(E, "seated", return_value=True):
            r = self.gate("lcars-ui/test/run.sh")
        self.assertTrue(self.deny(r))
        self.assertIn("job", r["hookSpecificOutput"]["permissionDecisionReason"])

    def test_a_patch_to_a_gate_file_refused(self):
        root = os.path.dirname(HERE)
        with mock.patch.object(E, "wt", return_value=root):
            self.assertTrue(self.deny(self.gate(tool="apply_patch", ti={"command": PATCH})))
            ok = PATCH.replace(".sdlc/budgets.json", "lcars_http.h")
            self.assertEqual(self.gate(tool="apply_patch", ti={"command": ok}), {})
        self.assertEqual(C.patched_files({"tool_input": {"command": PATCH}}), [".sdlc/budgets.json"])


class Outside(Scratch):
    """The verbs the hook runs for a member outside the sandbox."""
    ENG = os.path.join(E.LIVE, "scripts/engineer.py")

    def call(self, cmd):
        return C.outside_call({"tool_name": "Bash", "tool_input": {"command": cmd}},
                              {self.ENG: E.CODEX_OUTSIDE, os.path.join(E.LIVE, "scripts/report.py"): ("publish",)})

    def test_which_commands_are_one(self):
        home = "~/" + os.path.relpath(self.ENG, E.HOME)
        for cmd in (f"{self.ENG} eta zed 5", f"{home} jobs", f"python3 {self.ENG} retitle zed 'a task'",
                    f"{self.ENG} job zed --label 'the suite' -- lcars-ui/test/run.sh"):
            self.assertIsNotNone(self.call(cmd), cmd)
        self.assertEqual(self.call(f"{self.ENG} retitle zed 'a task'"), [self.ENG, "retitle", "zed", "a task"])
        for cmd in (f"{self.ENG} eta zed 5 && cat x", f"{self.ENG} jobs | head", f"cd /w; {self.ENG} jobs",
                    f"{self.ENG} jobs > /tmp/x", f"{self.ENG} say zed hi", f"{self.ENG} rollback",
                    f"{self.ENG} eta $(cat x) 5", "scripts/engineer.py jobs", f"{self.ENG}", f"{self.ENG} job zed -- rm *"):
            self.assertIsNone(self.call(cmd), cmd)
        self.assertIsNone(C.outside_call({"tool_name": "apply_patch", "tool_input": {"command": f"{self.ENG} jobs"}},
                                         {self.ENG: ("jobs",)}))

    def test_run_for_them_and_answered_as_the_reason(self):
        seen = []

        def run(argv, **kw):
            seen.append((argv, kw))
            return subprocess.CompletedProcess(argv, 0, stdout='{"ok": true}', stderr="")

        with mock.patch.object(E.subprocess, "run", run):
            r = E.codex_gate("zed", {"tool_name": "Bash", "tool_input": {"command": f"{self.ENG} eta zed 5"}})
        why = r["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertTrue(why.startswith("Ran for you outside the sandbox"), why)
        self.assertIn('exit 0:\n{"ok": true}', why)
        self.assertEqual(seen[0][0][1:], [self.ENG, "eta", "zed", "5"])
        self.assertEqual(seen[0][1]["env"]["LCARS_ENG_NAME"], "zed")

    def test_only_for_themselves(self):
        with mock.patch.object(E.subprocess, "run") as run:
            r = E.codex_outside("zed", [self.ENG, "deploy", "kim"])
            self.assertTrue(r.startswith("refused"))
            run.assert_not_called()

    def test_a_job_is_not_waited_for(self):
        def slow(argv, **kw):
            self.assertEqual(kw["timeout"], 20)
            raise subprocess.TimeoutExpired(argv, 20, output=b"running inline")

        with mock.patch.object(E.subprocess, "run", slow):
            r = E.codex_outside("zed", [self.ENG, "job", "zed", "--", "make", "lcars-one"])
        self.assertIn("End your turn", r)
        self.assertIn("[job] message", r)

    def test_publish_only_their_own_files(self):
        wt = os.path.join(self.tmp, "wt")
        os.makedirs(wt)
        with open(os.path.join(wt, "r.html"), "w") as f:
            f.write("x")
        os.symlink(os.path.join(E.HOME, ".env"), os.path.join(wt, "a.txt"))
        with mock.patch.object(E, "wt", return_value=wt):
            self.assertTrue(E.codex_publishable("zed", ["r.html", "--title", "T"]))
            self.assertTrue(E.codex_publishable("zed", ["--title", "T", "r.html"]))
            for bad in ([os.path.relpath(os.path.join(E.HOME, ".env"), wt)], ["a.txt"], [os.path.join(E.HOME, ".env")], ["--title", "T"], []):
                self.assertFalse(E.codex_publishable("zed", bad), bad)
            with mock.patch.object(E.subprocess, "run") as run:
                r = E.codex_outside("zed", [os.path.join(E.LIVE, "scripts/report.py"), "publish", "a.txt"])
                run.assert_not_called()
        self.assertTrue(r.startswith("refused"))

    def test_live_suite_and_deploy_refused_and_a_job_sandboxed(self):
        with mock.patch.object(E.subprocess, "run") as run:
            for verb in ("live-suite", "deploy"):
                self.assertIn("ask Number One", E.codex_outside("zed", [self.ENG, verb, "zed"]))
                self.assertIn("ask Number One", E.codex_gate("zed", {"tool_name": "Bash", "tool_input": {
                    "command": f"{self.ENG} {verb} zed"}})["hookSpecificOutput"]["permissionDecisionReason"])
            run.assert_not_called()
        with mock.patch.object(E, "seat_on", return_value=False):
            b = E.brief("zed", {"title": "Ensign Zed", "harness": "codex"})
        self.assertIn("Deploy and live-suite are not yours", b)
        self.assertNotIn("jobs, deploy,", b)
        seen = []
        with mock.patch.object(E.subprocess, "run", lambda a, **k: seen.append(a) or
                               subprocess.CompletedProcess(a, 0, "queued", "")):
            E.codex_outside("zed", [self.ENG, "job", "zed", "--label", "x", "--", "make", "check"])
        a = seen[0]
        i = a.index("--")
        self.assertEqual(a[i + 1:i + 3], [C.CODEX_BIN, "sandbox"])
        self.assertEqual(a[-3:], ["--", "make", "check"])
        self.assertIn("lcars-zed", a)

    def test_the_gate_first(self):
        with mock.patch.object(E.subprocess, "run") as run:
            r = E.codex_gate("zed", {"tool_name": "Bash", "tool_input": {
                "command": f"{self.ENG} job zed -- cat ~/.env"}})
            run.assert_not_called()
        self.assertIn("secret", r["hookSpecificOutput"]["permissionDecisionReason"])


class Keyed(Scratch):
    """The scripts that read a key (CODEX_KEYED): main's copy run for the
    member by the hook, in a sandbox of their profile with the key; any
    other copy, a script not in main, a path out of the worktree refused."""

    def setUp(self):
        super().setUp()
        self.live = os.path.join(self.tmp, "live")
        self.wt = os.path.join(self.tmp, "eng", "zed")
        for d in (self.live, self.wt):
            os.makedirs(os.path.join(d, "video/explainer/shorts"))
            with open(os.path.join(d, "video/explainer/narrate.py"), "w") as f:
                f.write("# narrate\n")
        with open(os.path.join(self.wt, "video/explainer/mv_analyze.py"), "w") as f:
            f.write("# on the branch alone\n")
        self.narrate = os.path.join(self.live, "video/explainer/narrate.py")
        for p in (mock.patch.object(E, "LIVE", self.live), mock.patch.object(E, "wt", return_value=self.wt),
                  mock.patch.object(E, "setting", lambda k: "sekrit-123" if k == "DEEPGRAM_API_KEY" else "")):
            p.start()
            self.patches.append(p)

    def gate(self, cmd, cwd=None):
        return E.codex_gate("zed", {"tool_name": "Bash", "cwd": cwd or self.wt,
                                    "tool_input": {"command": cmd}})["hookSpecificOutput"]["permissionDecisionReason"]

    def test_main_s_copy_run_sandboxed_with_the_key_and_logged(self):
        seen = []

        def run(argv, timeout, **kw):
            seen.append((argv, kw))
            return 0, "test: 2.10s, 61 chars\nsent 61 characters ($0.0018); key sekrit-123\n"

        with mock.patch.object(E, "run_group", run):
            why = self.gate(f"python3 {self.narrate} --test", cwd=os.path.join(self.wt, "video"))
        self.assertTrue(why.startswith("Ran for you outside your sandbox"), why)
        self.assertIn("exit 0", why)
        self.assertNotIn("sekrit", why, "the key is struck from what is said back")
        argv, kw = seen[0]
        self.assertEqual(argv[:2], [C.CODEX_BIN, "sandbox"])
        self.assertIn("lcars-zed", argv)
        self.assertEqual(argv[argv.index("--") + 1:], ["/usr/bin/python3", "-I", self.narrate, "--test"],
                         "main's copy, nothing of the member's imported")
        env = kw["env"]
        self.assertEqual(env["DEEPGRAM_API_KEY"], "sekrit-123")
        self.assertEqual(env["LCARS_EXPLAINER_DIR"], os.path.join(self.wt, "video/explainer"))
        self.assertEqual(env["PATH"], "/usr/local/bin:/usr/bin:/bin")
        self.assertNotIn("PYTHONPATH", env)
        self.assertEqual(kw["cwd"], self.wt)
        with open(os.path.join(self.state, "keyed-runs.jsonl")) as f:
            rec = json.loads(f.readline())
        self.assertEqual((rec["name"], rec["script"], rec["args"], rec["exit"]),
                         ("zed", "video/explainer/narrate.py", ["--test"], 0))
        self.assertEqual(rec["cost"], ["sent 61 characters ($0.0018); key [key]"])

    def test_paths_made_absolute_against_the_call_s_folder(self):
        seen = []
        with mock.patch.object(E, "run_group", lambda a, t, **k: seen.append(a) or (0, "")):
            self.gate(f"{self.narrate} --short shorts/09-x.json --voice aura-2-thalia-en",
                      cwd=os.path.join(self.wt, "video/explainer"))
        self.assertEqual(seen[0][-4:], ["--short", os.path.join(self.wt, "video/explainer/shorts/09-x.json"),
                                        "--voice", "aura-2-thalia-en"])

    def test_any_other_copy_or_a_chain_refused_with_the_command(self):
        with mock.patch.object(E, "run_group") as run:
            for cmd, cwd in (("./narrate.py --test", os.path.join(self.wt, "video/explainer")),
                             ("python3 video/explainer/narrate.py --test", None),
                             (f"{self.wt}/video/explainer/narrate.py --test", None),
                             (f"cd video/explainer && python3 narrate.py --test", None),
                             (f"python3 {self.narrate} --test && echo done", None),
                             (f"python3 {self.narrate} --test > /tmp/x", None)):
                why = self.gate(cmd, cwd)
                self.assertTrue(why.startswith("refused"), cmd)
                self.assertIn(f"python3 {self.narrate} ARGS", why, cmd)
            run.assert_not_called()

    def test_a_script_not_in_main_refused(self):
        with mock.patch.object(E, "run_group") as run:
            for cmd in (f"python3 {self.wt}/video/explainer/mv_analyze.py hear a.wav h.json",
                        f"python3 {self.live}/video/explainer/mv_analyze.py hear a.wav h.json"):
                self.assertIn("not in main yet", self.gate(cmd), cmd)
            run.assert_not_called()

    def test_an_output_outside_the_worktree_refused(self):
        mv = os.path.join(self.live, "video/explainer/mv_analyze.py")
        shutil.copy(os.path.join(self.wt, "video/explainer/mv_analyze.py"), mv)
        out = os.path.join(self.tmp, "elsewhere")
        os.makedirs(out)
        with mock.patch.object(E, "run_group") as run:
            for cmd in (f"python3 {mv} hear a.wav {out}/h.json", f"python3 {mv} lyrics a.wav l.txt {out}",
                        f"python3 {mv} lyrics a.wav l.txt ../../elsewhere", f"python3 {mv} audio a.wav",
                        f"python3 {mv} audio a.wav o --heard x", f"python3 {mv} rm -rf o",
                        f"python3 {self.narrate} --short {out}/p.json", f"python3 {self.narrate} --out {out}"):
                self.assertTrue(self.gate(cmd).startswith("refused"), cmd)
            os.makedirs(os.path.join(self.wt, "video/explainer/public"))
            os.symlink(out, os.path.join(self.wt, "video/explainer/public/voice"))
            self.assertIn("leads out", self.gate(f"python3 {self.narrate} --test"))
            run.assert_not_called()
        seen = []
        with mock.patch.object(E, "run_group", lambda a, t, **k: seen.append(a) or (0, "")):
            self.assertTrue(self.gate(f"python3 {mv} lyrics a.wav l.txt mv --heard h.json").startswith("Ran"))
        self.assertEqual(seen[0][-6:], ["lyrics", *(os.path.join(self.wt, p) for p in ("a.wav", "l.txt", "mv")),
                                        "--heard", os.path.join(self.wt, "h.json")])

    def test_a_dry_run_and_a_listing_logged_without_cost(self):
        with mock.patch.object(E, "run_group", lambda a, t, **k: (0, "3 lines, 200 characters: $0.0060 at $0.03/1k")):
            self.gate(f"python3 {self.narrate} --dry-run")
        with open(os.path.join(self.state, "keyed-runs.jsonl")) as f:
            rec = json.loads(f.readline())
        self.assertEqual((rec["cost"], rec["dry"]), ([], True))

    def test_a_linked_output_file_refused(self):
        voice = os.path.join(self.wt, "video/explainer/public/voice")
        os.makedirs(voice)
        os.symlink(os.path.join(self.tmp, "x.mp3"), os.path.join(voice, "test.mp3"))
        with mock.patch.object(E, "run_group") as run:
            self.assertIn("a link", self.gate(f"python3 {self.narrate} --test"))
            mv = os.path.join(self.live, "video/explainer/mv_analyze.py")
            shutil.copy(os.path.join(self.wt, "video/explainer/mv_analyze.py"), mv)
            os.makedirs(os.path.join(self.wt, "o"))
            os.symlink(os.path.join(self.tmp, "l.json"), os.path.join(self.wt, "o/lyrics.json"))
            self.assertIn("a link", self.gate(f"python3 {mv} lyrics a.wav l.txt o"))
            run.assert_not_called()

    def test_their_own_copy_runs_keyless_in_their_sandbox(self):
        for cmd in ("./narrate.py --dry-run", "python3 video/explainer/narrate.py --help",
                    "python3 video/explainer/mv_analyze.py audio a.wav o"):
            self.assertIsNone(E.codex_keyed_call("zed", {"tool_name": "Bash", "cwd": self.wt,
                                                          "tool_input": {"command": cmd}}), cmd)

    def test_quoted_and_flagged_calls_are_seen(self):
        for cmd in (f'python3 "{self.wt}/video/explainer/narrate.py" --test', "python3 -u video/explainer/narrate.py",
                    "env A=1 ./narrate.py --test"):
            self.assertIsNotNone(E.codex_keyed_call("zed", {"tool_name": "Bash", "tool_input": {"command": cmd}}), cmd)

    def test_a_stopped_group_leaves_nothing_behind(self):
        """run_group kills the whole group: a child's child (as codex's node
        shim's binary and its bubblewrap) does not outlive the timeout."""
        mark = f"sleep 47.{os.getpid() % 1000}"
        code, _ = E.run_group(["sh", "-c", f"sh -c '{mark}' & {mark}; wait"], 1)
        self.assertIsNone(code)
        time.sleep(0.3)
        left = subprocess.run(["pgrep", "-f", mark], capture_output=True, text=True).stdout.strip()
        self.assertEqual(left, "", "a process outlived the stop")
        self.assertEqual(E.run_group(["sh", "-c", "echo hi; echo err >&2; exit 3"], 10), (3, "hi\nerr\n"))

    def test_reading_or_checking_the_script_is_left_alone(self):
        for cmd in ("grep -n env video/explainer/narrate.py", "rg -w env narrate.py", "cat video/explainer/narrate.py", "python3 -m py_compile video/explainer/narrate.py",
                    "git diff -- video/explainer/narrate.py", "rg api_key video/explainer/narrate.py"):
            self.assertIsNone(E.codex_keyed_call("zed", {"tool_name": "Bash", "tool_input": {"command": cmd}}), cmd)

    def test_no_key_on_the_box_and_a_stopped_run(self):
        with mock.patch.object(E, "setting", return_value=""), mock.patch.object(E, "run_group") as run:
            self.assertIn("no DEEPGRAM_API_KEY", self.gate(f"python3 {self.narrate} --test"))
            run.assert_not_called()

        with mock.patch.object(E, "run_group", lambda a, t, **k: (None, "test: sekrit-123")):
            why = self.gate(f"python3 {self.narrate}")
        self.assertIn("stopped after", why)
        self.assertNotIn("sekrit", why)
        self.assertGreater(C.HOOK_TIMEOUT["PreToolUse"], E.CODEX_KEYED_WAIT, "the hook outlives the wait")

    def test_the_brief_names_main_s_copies(self):
        with mock.patch.object(E, "seat_on", return_value=False), mock.patch.object(E, "live_branch", return_value="main"):
            b = E.brief("zed", {"title": "Ensign Zed", "harness": "codex"})
        self.assertIn(f"`python3 {self.narrate} ARGS`", b)
        self.assertIn("billed and logged as yours", b)


class Transcript(Scratch):
    def test_found_by_id_and_read_as_claude_code_s(self):
        p = self.conversation()
        self.assertEqual(E.transcript(SID), p)
        self.assertIsNone(E.transcript(SID2))
        with open(p) as f:
            evs = [e for ln in f for e in E.events_of(ln)]
        self.assertEqual([e["r"] for e in evs], ["me", "them", "tool", "them"])
        self.assertEqual(evs[0]["t"], "[No.1] run the check")
        self.assertEqual(evs[2]["t"], "Bash: make check")
        self.assertEqual(evs[3]["t"], "Report: the check passed.")

    def test_last_words_and_context(self):
        p = self.conversation()
        self.assertEqual(C.last_message(p), "Report: the check passed.")
        self.assertEqual(E.context_tokens(p), 12727, "OpenAI's input counts the cached: not twice")
        self.assertEqual(C.last_message(os.path.join(self.tmp, "none")), "")

    def test_model_used_is_the_hooks(self):
        self.assertEqual(E.model_used({"harness": "codex", "session": SID, "model_seen": "gpt-6.3-astra"}),
                         "gpt-6.3-astra")
        f = E.model_fields("zed", {"harness": "codex"})
        self.assertEqual((f["harness"], f["model"], f["effort"]), ("codex", "gpt-6.3-astra", "medium"))
        self.assertEqual(f["efforts"], list(C.EFFORTS))

    def test_a_subagent_is_not_the_member(self):
        self.assertTrue(C.is_root({"transcript_path": self.conversation()}))
        sub = [dict(LINES[0], payload=dict(LINES[0]["payload"], thread_source="subagent"))]
        self.assertFalse(C.is_root({"transcript_path": self.conversation(SID2, sub)}))
        self.assertTrue(C.is_root({}), "not written yet: theirs")


class Hook(Scratch):
    def setUp(self):
        super().setUp()
        E.save("zed", {"name": "zed", "harness": "codex", "session": "0" * 8 + "-0000-0000-0000-" + "0" * 12})

    def hook(self, event, payload):
        return run_verb(E.cmd_codex_hook, "zed", event, stdin=json.dumps(payload))

    def test_session_start_records_the_conversation(self):
        code, o = self.hook("SessionStart", {"session_id": SID, "model": "gpt-6.3-astra", "source": "startup"})
        self.assertEqual((code, json.loads(o)), (0, {}))
        st = E.load("zed")
        self.assertEqual((st["session"], st["model_seen"]), (SID, "gpt-6.3-astra"))
        self.assertEqual(st.get("past", []), [])
        self.conversation(SID)
        self.hook("SessionStart", {"session_id": SID2, "source": "startup"})
        st = E.load("zed")
        self.assertEqual(st["session"], SID2)
        self.assertEqual([p["session"] for p in st["past"]], [SID])

    def test_no_session_switch_mid_turn(self):
        self.hook("SessionStart", {"session_id": SID})
        E.save("zed", dict(E.load("zed"), turn_at=1))
        self.hook("SessionStart", {"session_id": SID2})
        self.assertEqual(E.load("zed")["session"], SID, "a subagent's start, mid-turn")

    def test_stop_and_prompt_are_the_turn(self):
        self.hook("SessionStart", {"session_id": SID})
        got = []

        def fake(verb, name):
            got.append((verb, name, json.loads(sys.stdin.read())))
            E.out({"ok": True})

        stop = {"session_id": SID, "last_assistant_message": "Report: done.", "stop_hook_active": False,
                "transcript_path": "/t"}
        with mock.patch.object(E, "cmd_hook", fake):
            code, o = self.hook("Stop", stop)
            self.assertEqual((code, o.strip()), (0, "{}"), "cmd_hook's own answer is not codex's")
            code, o = self.hook("UserPromptSubmit", {"session_id": SID, "prompt": "go"})
            self.assertEqual(o, "", "UserPromptSubmit's stdout would join the prompt")
            self.hook("Stop", dict(stop, session_id=SID2))
        self.assertEqual([g[0] for g in got], ["turn-ended", "turn-began"], "another session's Stop is not theirs")
        self.assertEqual(got[0][2]["last_assistant_message"], "Report: done.")

    def test_the_stop_gate_s_block_keeps_the_turn(self):
        self.hook("SessionStart", {"session_id": SID})
        with mock.patch.object(E, "cmd_hook", lambda v, n: E.out({"decision": "block", "reason": "tests"})):
            code, o = self.hook("Stop", {"session_id": SID})
        self.assertEqual(json.loads(o), {"decision": "block", "reason": "tests"})

    def test_pre_tool_use_answers_claude_code_s_shape(self):
        code, o = self.hook("PreToolUse", {"session_id": "x", "tool_name": "Bash", "tool_input": {"command": "cat ~/.env"}})
        self.assertEqual(json.loads(o)["hookSpecificOutput"]["permissionDecision"], "deny")
        code, o = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "ls"}})
        self.assertEqual(json.loads(o), {})

    def test_another_harness_or_a_bad_event(self):
        E.save("kim", {"name": "kim", "session": SID})
        code, o = run_verb(E.cmd_codex_hook, "kim", "SessionStart", stdin=json.dumps({"session_id": SID2}))
        self.assertEqual((json.loads(o), E.load("kim")["session"]), ({}, SID))
        self.assertEqual(run_verb(E.cmd_codex_hook, "zed", "Nope", stdin="{}")[0], 2)

    def test_the_shared_hooks_find_the_member_by_the_cwd_and_nobody_else(self):
        E.save("kim", {"name": "kim", "session": SID})  # a Claude member
        E.save("amy", {"name": "amy", "harness": "codex", "session": SID})
        with open(C.profile_path("amy"), "w") as f:
            f.write("# amy fell back: the -p layer's hooks are hers\n")
        zed = E.wt("zed")
        self.assertEqual(E.codex_member_at(zed), "zed")
        self.assertEqual(E.codex_member_at(os.path.join(zed, "scripts")), "zed")
        for cwd in (E.LIVE, E.HOME, "/", "", E.ROOT, E.wt("kim"), E.wt("amy"), E.wt("nobody"), zed + "-x"):
            self.assertIsNone(E.codex_member_at(cwd), cwd)
        E.save("bo", {"name": "bo", "harness": "codex", "dismissed": 1})
        self.assertIsNone(E.codex_member_at(E.wt("bo")), "a dismissed member")
        for ev in C.EVENTS:
            for cwd in (E.LIVE, E.wt("kim"), E.wt("amy")):
                before = {n: E.load(n) for n in ("zed", "kim", "amy")}
                code, o = run_verb(E.cmd_codex_hook, C.ANY, ev, stdin=json.dumps(
                    {"session_id": SID2, "cwd": cwd, "prompt": "x", "tool_name": "Bash",
                     "tool_input": {"command": "cat ~/.env"}}))
                self.assertEqual(code, 0)
                self.assertIn(o.strip(), ("", "{}"), f"{ev} in {cwd}: nothing said, nothing refused")
                self.assertEqual({n: E.load(n) for n in before}, before, f"{ev} in {cwd}: nobody's state moved")
        code, o = run_verb(E.cmd_codex_hook, C.ANY, "PreToolUse", stdin=json.dumps(
            {"session_id": SID, "cwd": zed, "tool_name": "Bash", "tool_input": {"command": "cat ~/.env"}}))
        self.assertIn("deny", o, "in the member's worktree, the member's gate")
        self.assertEqual(run_verb(E.main, ["codex-hook", C.ANY, "Nope"])[0], 2, "- passes the name check alone")
        self.assertEqual(run_verb(E.main, ["stop", C.ANY])[0], 2)


class Harness(Scratch):
    def prepare(self, persona):
        with mock.patch.object(E, "ensure_worktree"), mock.patch.object(E, "preview", return_value=""):
            return E.prepare("zed", json.dumps(persona))

    def test_recorded_and_refused_for_number_one(self):
        st = self.prepare({"title": "Ensign Zed", "harness": "codex"})
        self.assertEqual(E.harness_of(st), "codex")
        with mock.patch.object(E, "ensure_worktree"), mock.patch.object(E, "preview", return_value=""):
            self.assertEqual(run_verb(E.prepare, E.NO1, '{"harness": "codex"}')[0], 2)
        self.assertIn("codex", E.HARNESSES)

    def test_model_and_effort_take_codex_names(self):
        E.save("zed", {"name": "zed", "harness": "codex", "session": SID})
        with mock.patch.object(E, "agent_info", return_value=None), \
                mock.patch.object(C, "models_listed", return_value=C.MODELS):
            self.assertEqual(run_verb(E.cmd_model, "zed", "opus")[0], 2)
            code, o = run_verb(E.cmd_model, "zed", "gpt-6.2-sol")
            self.assertEqual((code, json.loads(o)["model"]), (0, "gpt-6.2-sol"))
            self.assertEqual(run_verb(E.cmd_effort, "zed", "ultra")[0], 2)

    def test_models_listed_reads_the_cache(self):
        with open(os.path.join(self.home, "models_cache.json"), "w") as f:
            json.dump({"models": [{"slug": "gpt-a", "visibility": "list"}, {"slug": "gpt-h", "visibility": "hide"}]}, f)
        self.assertEqual(C.models_listed(), ("gpt-a",))
        os.unlink(os.path.join(self.home, "models_cache.json"))
        self.assertEqual(C.models_listed(), C.MODELS)

    def test_clear_restarts_into_a_new_conversation(self):
        self.conversation(SID)
        E.save("zed", {"name": "zed", "harness": "codex", "session": SID, "task": "the old one"})

        def restart(name):
            E.save(name, dict(E.load(name), session=SID2))
            return ""

        with mock.patch.object(E, "agent_info", return_value={"agent_status": "idle"}), \
                mock.patch.object(E, "model_restart", restart):
            code, res = E.clear_session("zed", "the old one")
        self.assertEqual((code, res["session"]), (0, SID2))
        self.assertEqual(E.load("zed")["past"][-1]["session"], SID)

    def test_launched_bare(self):
        with mock.patch.object(E, "claude_argv", return_value=["/x/codex", "resume", SID]):
            self.assertTrue(E.launched_bare({}))
        for remote in (True, False):
            with mock.patch.object(E, "claude_argv", return_value=["/x/codex", *C.argv("m", "/w", SID, remote)]):
                self.assertFalse(E.launched_bare({}))


# the captain's codex config.toml as his codex writes it (made up): his own
# hooks' fingerprints, a comment, the TUI's keys
HIS = """# my codex
model = "gpt-x"

[hooks.state."/u/.codex/hooks.json:stop:0:0"]
trusted_hash = "sha256:aa"

[tui]
# kept by hand
animations = false
"""


class TrustEdit(unittest.TestCase):
    W = "/eng/zed"
    F = "/live/.codex/config.toml"  # the shared hooks, the main checkout's (C.hooks_file)
    H = {F + ":stop:0:0": "sha256:11", F + ":user_prompt_submit:0:0": "sha256:22"}

    def toml(self, t):
        import tomllib
        return tomllib.loads(t)

    def test_added_after_his_text_untouched(self):
        t = C.trust_edit(HIS, self.W, self.H, self.F)
        self.assertTrue(t.startswith(HIS), "his keys, comments and order as they were")
        self.assertIn('[projects."/eng/zed"]\ntrust_level = "trusted"\n', t)
        self.assertNotIn('[projects."/live"]', t, "the main checkout itself needs no trust (tried)")
        c = self.toml(t)
        self.assertTrue(C.trust_held(c, self.W, self.H, self.F))
        self.assertEqual(C.without_trust(c, [self.W], self.F), self.toml(HIS))

    def test_written_once_a_fingerprint_changed_a_hook_gone_and_out_again(self):
        t = C.trust_edit(HIS, self.W, self.H, self.F)
        self.assertEqual(C.trust_edit(t, self.W, self.H, self.F), t, "nothing to change: the same text")
        h2 = {self.F + ":stop:0:0": "sha256:33"}
        t2 = C.trust_edit(t, self.W, h2, self.F)
        self.assertTrue(C.trust_held(self.toml(t2), self.W, h2, self.F), "changed, and the gone hook dropped")
        self.assertNotIn("sha256:22", t2)
        self.assertEqual(C.trust_edit(t2, self.W, None, self.F), HIS, "the last member dismissed: his file back")
        self.assertTrue(C.trust_held(self.toml(HIS), self.W, None, self.F))

    def test_two_members_share_the_hooks_one_dismissed(self):
        t = C.trust_edit(C.trust_edit(HIS, "/eng/amy", self.H, self.F), self.W, self.H, self.F)
        self.assertEqual(t.count("sha256:11"), 1, "one fingerprint for both")
        t = C.trust_edit(t, self.W, None, None)
        self.assertTrue(C.trust_held(self.toml(t), "/eng/amy", self.H, self.F), "amy's hooks still trusted")
        self.assertTrue(C.trust_held(self.toml(t), self.W, None, None))
        self.assertNotIn('"/eng/zed"', t)

    def test_his_own_entries_kept(self):
        self.assertIn("sha256:aa", C.trust_edit(C.trust_edit(HIS, self.W, self.H, self.F), self.W, None, self.F))
        # his own table for the worktree, a comment in it: only our line goes
        mine = HIS + '\n[projects."/eng/zed"]\n# his note\ntrust_level = "trusted"\nsandbox = "x"\n'
        t = C.trust_edit(C.trust_edit(mine, self.W, self.H, self.F), self.W, None, self.F)
        self.assertIn('[projects."/eng/zed"]\n# his note\nsandbox = "x"', t)

    def test_a_path_that_needs_quoting(self):
        w = '/eng/a "b"'
        f = w + "/.codex/config.toml"
        h = {f + ":stop:0:0": "sha256:55"}
        t = C.trust_edit(HIS, w, h, f)
        self.assertTrue(C.trust_held(self.toml(t), w, h, f))
        self.assertEqual(C.trust_edit(t, w, None, f), HIS)


class Trust(Scratch):
    """codex_trust on the scratch codex home: a copy before each write, the
    edit checked, the copy back when codex refuses it."""

    def setUp(self):
        super().setUp()
        self.config = os.path.join(self.home, "config.toml")
        with open(self.config, "w") as f:
            f.write(HIS)
        os.chmod(self.config, 0o600)  # as codex writes his
        self.wt = os.path.join(self.tmp, "eng", "zed")
        self.h = {C.layer_path(self.wt) + ":stop:0:0": "sha256:11"}
        for p in (mock.patch.object(C, "hook_hashes", lambda w: dict(self.h)),
                  mock.patch.object(E, "codex_config_check", lambda: self.check)):
            p.start()
            self.patches.append(p)
        self.check = ""

    def backups(self):
        d = E.codex_paths()[1]
        return sorted(os.listdir(d)) if os.path.isdir(d) else []

    def read(self):
        with open(self.config) as f:
            return f.read()

    def test_written_with_a_copy_and_only_when_needed(self):
        self.assertEqual(E.codex_trust("zed"), "")
        self.assertTrue(self.read().startswith(HIS))
        self.assertIn(self.wt, self.read())
        self.assertEqual(len(self.backups()), 1)
        with open(os.path.join(E.codex_paths()[1], self.backups()[0])) as f:
            self.assertEqual(f.read(), HIS, "the copy is the file before")
        self.assertEqual(oct(os.stat(self.config).st_mode & 0o777), "0o600", "his file's mode kept")
        self.assertEqual(E.codex_trust("zed"), "")
        self.assertEqual(len(self.backups()), 1, "held already: no write, no copy")
        self.h = {C.layer_path(self.wt) + ":stop:0:0": "sha256:99"}
        self.assertEqual(E.codex_trust("zed"), "")
        self.assertIn("sha256:99", self.read())
        self.assertEqual(E.codex_trust("zed", drop=True), "")
        self.assertEqual(self.read(), HIS, "dismissed: his file as it was")

    def test_dismissed_with_another_member_on_the_shared_hooks(self):
        shared = os.path.join(self.tmp, "live", ".codex", "config.toml")
        self.h = {shared + ":stop:0:0": "sha256:11"}
        with mock.patch.object(C, "hooks_file", lambda w: shared):
            for n in ("zed", "amy"):
                E.save(n, {"name": n, "harness": "codex"})
                self.assertEqual(E.codex_trust(n), "")
            E.save("zed", {"name": "zed", "harness": "codex", "dismissed": 1})
            self.assertEqual(E.codex_trust("zed", drop=True), "")
            self.assertIn("sha256:11", self.read(), "amy still needs the hooks' trust")
            self.assertNotIn(f'"{self.wt}"', self.read())
            E.save("amy", {"name": "amy", "harness": "codex", "dismissed": 1})
            os.makedirs(os.path.dirname(shared))
            with open(shared, "w") as f:
                f.write("# the shared hooks\n")
            self.assertEqual(E.codex_trust("amy", drop=True), "")
        self.assertEqual(self.read(), HIS, "the last one gone: his file as it was")
        self.assertFalse(os.path.exists(shared), "and the hooks file with its trust")

    def test_the_copy_restored_when_codex_refuses(self):
        self.check = "Error: startup configuration unavailable"
        why = E.codex_trust("zed")
        self.assertIn("refused", why)
        self.assertEqual(self.read(), HIS, "the copy is back")

    def test_the_last_five_copies_kept(self):
        for i in range(8):
            self.h = {C.layer_path(self.wt) + ":stop:0:0": f"sha256:{i}"}
            self.assertEqual(E.codex_trust("zed"), "")
        self.assertEqual(len(self.backups()), E.CODEX_BACKUPS_KEPT)

    def test_unreadable_or_no_hooks_left_alone(self):
        with open(self.config, "w") as f:
            f.write("not = [toml\n")
        self.assertIn("does not read", E.codex_trust("zed"))
        self.assertEqual(self.read(), "not = [toml\n")
        self.h = {}
        self.assertIn("hooks", E.codex_trust("zed"))
        self.assertEqual(self.backups(), [])

    def test_the_daemon_started_only_when_down_never_stopped(self):
        ran = []
        up = iter([False, True])
        for p in (mock.patch.object(C, "daemon_hooks", lambda w: self.listed),
                  mock.patch.object(C, "hooks_file", C.layer_path)):  # git is mocked away below
            p.start()
            self.patches.append(p)
        self.listed = [{"eventName": re.sub(r"(?<!^)([A-Z])", r"_\1", ev).lower(), "command": f"/x codex-hook - {ev}",
                        "trustStatus": "trusted"} for ev in C.EVENTS]
        with mock.patch.object(C, "daemon_up", lambda: next(up)), \
                mock.patch.object(E.subprocess, "run", lambda a, **kw: ran.append(a)):
            self.assertEqual(E.codex_remote("zed", "/x"), (True, ""))
        self.assertEqual([a[1:] for a in ran], [["remote-control", "start"]])
        ran.clear()
        with mock.patch.object(C, "daemon_up", lambda: True), \
                mock.patch.object(E.subprocess, "run", lambda a, **kw: ran.append(a)):
            self.assertEqual(E.codex_remote("zed", "/x"), (True, ""))
        self.assertEqual(ran, [], "up: nothing started, nothing restarted")
        with mock.patch.object(C, "daemon_up", lambda: False), \
                mock.patch.object(E.subprocess, "run", lambda a, **kw: ran.append(a)):
            self.assertEqual(E.codex_remote("zed", "/x")[0], False)
        self.check = "bad"
        with open(self.config, "w") as f:
            f.write(HIS)  # the trust not there yet
        with mock.patch.object(C, "daemon_up", lambda: True):
            ok, why = E.codex_remote("zed", "/x")
        self.assertFalse(ok, "untrusted, an attached TUI would sit on codex's folder question")
        self.assertIn("refused", why)
        self.check = ""
        self.listed = self.listed[1:]
        with mock.patch.object(C, "daemon_up", lambda: True):
            ok, why = E.codex_remote("zed", "/x")
        self.assertFalse(ok, "the daemon lists no SessionStart hook of ours: never attached without the gate")
        self.assertIn("does not list their hooks", why)


class PhoneTurn(Scratch):
    """A turn the captain's phone sends (a prompt engineer.py did not type)
    is filed in the member's own room; one LCARS typed keeps its order's."""

    def setUp(self):
        super().setUp()
        E.save("zed", {"name": "zed", "harness": "codex", "session": SID,
                       "turn": {"from": "no1", "room": "r1", "at": 1}})

    def hook(self, prompt):
        h = {"session_id": SID, "hook_event_name": "UserPromptSubmit", "prompt": prompt,
             "transcript_path": "", "model": "m"}
        run_verb(E.cmd_codex_hook, "zed", "UserPromptSubmit", stdin=json.dumps(h))
        st = E.load("zed")
        E.save("zed", {k: v for k, v in st.items() if k != "turn_at"})  # the turn over
        return st["turn"]

    def test_typed_keeps_the_order_s_room_the_phone_s_is_his(self):
        with mock.patch.object(E, "herdr", lambda *a, **kw: ({}, "")):
            self.assertEqual(E.prompt_into("zed", "[No.1] run the\n  check"), "")
        self.assertEqual(self.hook("[No.1] run the check")["room"], "r1", "typed by LCARS, spacing aside")
        t = self.hook("[No.1] run the check")
        self.assertEqual((t["from"], t["room"]), ("captain", "zed"), "the mark is used once: said again, his")
        E.save("zed", dict(E.load("zed"), turn={"from": "no1", "room": "r1", "at": 1}))
        t = self.hook("hello from my phone")
        self.assertEqual((t["from"], t["room"]), ("captain", "zed"))

    def test_mid_turn_a_prompt_moves_nothing(self):
        E.save("zed", dict(E.load("zed"), turn_at=5))
        h = {"session_id": SID, "hook_event_name": "UserPromptSubmit", "prompt": "more", "transcript_path": ""}
        run_verb(E.cmd_codex_hook, "zed", "UserPromptSubmit", stdin=json.dumps(h))
        self.assertEqual(E.load("zed")["turn"]["room"], "r1")

    def test_marks_capped(self):
        with mock.patch.object(E, "herdr", lambda *a, **kw: ({}, "")):
            for i in range(15):
                E.prompt_into("zed", f"order {i}")
        self.assertEqual(len(E.load("zed")["codex_typed"]), E.CODEX_TYPED_KEPT)


class Rpc:
    """A JSON-RPC client of a codex app-server's unix socket, a websocket
    over it (stdlib only): the phone's relay and a second window stood in."""

    def __init__(self, sock, name="test"):
        import base64
        import socket
        import threading
        self.s = socket.socket(socket.AF_UNIX)
        self.s.connect(sock)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(f"GET / HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                       f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            d = self.s.recv(4096)
            if not d:
                raise OSError("closed in the handshake")
            buf += d
        head, self.buf = buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise OSError(head[:200])
        self.answers, self.notes, self.n = {}, [], 0
        self.cv = threading.Condition()
        threading.Thread(target=self.reader, daemon=True).start()
        self.call("initialize", {"clientInfo": {"name": name, "version": "1"}})
        self.send({"method": "initialized"})

    def need(self, n):
        while len(self.buf) < n:
            d = self.s.recv(65536)
            if not d:
                raise EOFError
            self.buf += d
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def reader(self):
        import struct
        try:
            while True:
                b1, b2 = self.need(2)
                n = b2 & 0x7f
                n = struct.unpack(">H", self.need(2))[0] if n == 126 else struct.unpack(">Q", self.need(8))[0] \
                    if n == 127 else n
                data = self.need(n)
                if b1 & 0x0f == 8:
                    return
                if b1 & 0x0f not in (0, 1):
                    continue
                m = json.loads(data)
                with self.cv:
                    if "id" in m and "method" not in m:
                        self.answers[m["id"]] = m
                    else:
                        self.notes.append(m)
                    self.cv.notify_all()
        except (EOFError, OSError, ValueError):
            pass

    def send(self, m):
        import struct
        data, mask = json.dumps(m).encode(), os.urandom(4)
        n = len(data)
        head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0xfe]) + struct.pack(">H", n)
                                if n < 65536 else bytes([0xff]) + struct.pack(">Q", n))
        self.s.sendall(head + mask + bytes(c ^ mask[i % 4] for i, c in enumerate(data)))

    def call(self, method, params=None, timeout=30):
        self.n += 1
        i = self.n
        self.send({"id": i, "method": method, "params": params or {}})
        with self.cv:
            if not self.cv.wait_for(lambda: i in self.answers, timeout):
                raise TimeoutError(method)
            return self.answers.pop(i)

    def saw(self, pred, timeout=30):
        with self.cv:
            return self.cv.wait_for(lambda: any(pred(n) for n in self.notes), timeout)

    def close(self):
        self.s.close()


@unittest.skipUnless(shutil.which("codex") or os.path.exists(C.CODEX_BIN), "codex is not installed")
class Daemon(Scratch):
    """Codex Remote on a real app-server (crew-harnesses.md, "Codex
    Remote"), on a scratch codex home with a stand-in model: `codex
    app-server --listen unix://`, what the captain's managed daemon runs,
    without the daemon's package download, its socket where the daemon's
    is. The member's checkout a real `git worktree` of a scratch live
    checkout, as every member's is: its hooks are read from the live
    checkout's .codex (the smoke's finding of 12-15), so codex_remote writes
    them there, trusts them and attaches only once the daemon lists them;
    a thread opened cold runs under the member's profile with those hooks;
    a second client's turn streams to the first; the phone's prompt, handed
    to the hook verb by its cwd, is filed in the member's own room, and the
    same hooks in the captain's own thread in the live checkout do nothing."""
    TMPDIR = os.path.expanduser("~/.cache")

    def setUp(self):
        super().setUp()
        import http.server
        import threading
        self.bin = shutil.which("codex") or C.CODEX_BIN
        p = mock.patch.object(C, "CODEX_BIN", self.bin)
        p.start()
        self.patches.append(p)

        class Model(http.server.BaseHTTPRequestHandler):
            """A stand-in Responses endpoint: one message per request."""
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                said = [c.get("text") for it in body.get("input") or [] if isinstance(it, dict)
                        and it.get("role") == "user" for c in it.get("content") or [] if isinstance(c, dict)]
                text = "stand-in answer to: " + (said[-1] if said else "")[-80:]
                item = {"type": "message", "role": "assistant", "id": "m1", "status": "completed",
                        "content": [{"type": "output_text", "text": text, "annotations": []}]}
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for e in ({"type": "response.created", "response": {"id": "r1"}},
                          {"type": "response.output_item.done", "output_index": 0, "item": item},
                          {"type": "response.completed", "response": {"id": "r1", "usage": {
                              "input_tokens": 10, "input_tokens_details": {"cached_tokens": 0}, "output_tokens": 2,
                              "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 12}}}):
                    self.wfile.write(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode())

        self.model = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model)
        threading.Thread(target=self.model.serve_forever, daemon=True).start()
        with open(os.path.join(self.home, "config.toml"), "w") as f:
            f.write(HIS.replace('model = "gpt-x"', 'model = "gpt-6.3-astra"\nmodel_provider = "stand"')
                    + f'\n[model_providers.stand]\nname = "stand"\nbase_url = "http://127.0.0.1:'
                      f'{self.model.server_port}/v1"\nwire_api = "responses"\nrequires_openai_auth = false\n')
        self.live = os.path.join(self.tmp, "live")
        self.wt = os.path.join(self.tmp, "eng", "zed")
        os.makedirs(self.live)
        git = lambda *a: subprocess.run(["git", *a], cwd=self.live, check=True, capture_output=True)  # noqa: E731
        git("init", "-q")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "i")
        git("worktree", "add", "-q", self.wt, "-b", "eng/zed")
        self.seen = os.path.join(self.tmp, "seen")
        os.makedirs(self.seen)
        # the hooks' command (engineer.py's verb is the Hook class's): records each payload
        self.rec = os.path.join(self.tmp, "rec.sh")
        with open(self.rec, "w") as f:
            f.write(f'#!/bin/sh\ncat > "{self.seen}/$3-$(date +%s%N).json"\necho "{{}}"\n')
        os.chmod(self.rec, 0o755)
        os.makedirs(os.path.dirname(C.layer_path(self.wt)))
        with open(C.layer_path(self.wt), "w") as f:
            f.write(C.layer("zed", self.rec, "x", "low", self.wt, [self.wt], [], [], hooked=False))
        self.sock = C.daemon_socket(self.home)
        os.makedirs(os.path.dirname(self.sock))
        self.server = None
        E.save("zed", {"name": "zed", "harness": "codex"})
        p = mock.patch.object(E, "wt", lambda n: os.path.join(self.tmp, "eng", n))
        p.start()
        self.patches.append(p)

    def tearDown(self):
        self.stop()
        self.model.shutdown()
        super().tearDown()

    def start(self):
        self.server = subprocess.Popen([self.bin, "app-server", "--listen", "unix://" + self.sock],
                                       env=dict(os.environ, CODEX_HOME=self.home), stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, cwd=self.tmp)
        import time
        end = time.time() + 30
        while time.time() < end:
            if os.path.exists(self.sock):
                try:
                    return Rpc(self.sock, "probe")
                except OSError:
                    pass
            time.sleep(0.2)
        self.fail("the app-server did not listen")

    def stop(self):
        if self.server:
            self.server.terminate()
            self.server.wait(15)
            self.server = None
            with contextlib.suppress(OSError):
                os.unlink(self.sock)

    def seen_events(self):
        return sorted(f.split("-")[0] for f in os.listdir(self.seen))

    def turn(self, c, tid, text):
        c.notes.clear()
        r = c.call("turn/start", {"threadId": tid, "input": [{"type": "text", "text": text}]})
        self.assertIn("result", r, r)
        self.assertTrue(c.saw(lambda n: n.get("method") == "turn/completed"), "the turn ended")

    def test_a_worktree_s_own_hooks_are_not_read(self):
        """The smoke's finding, kept: hooks in the worktree's own layer
        (the build before H1) are not what codex lists for it."""
        with open(C.layer_path(self.wt), "a") as f:
            f.write("\n" + "\n".join(C.hooks(self.rec, C.ANY)))
        with open(os.path.join(self.home, "config.toml"), "a") as f:
            f.write(f'\n[projects."{self.wt}"]\ntrust_level = "trusted"\n')
        self.start().close()
        self.assertEqual(C.daemon_hooks(self.wt, self.home), [], "none from the worktree's own .codex")
        self.assertFalse(C.hooked(C.daemon_hooks(self.wt, self.home), self.rec))

    def test_attached_only_once_the_daemon_lists_the_hooks(self):
        self.assertIsNone(C.daemon_hooks(self.wt, self.home), "no daemon: no answer")
        self.start().close()
        with mock.patch.object(C, "CODEX_HOME", self.home):
            self.assertEqual(E.codex_remote("zed", self.rec), (True, ""))
        shared = os.path.join(self.live, ".codex", "config.toml")
        self.assertEqual(C.hooks_file(self.wt), shared)
        with open(shared) as f:
            self.assertEqual(f.read(), C.shared_hooks(self.rec))
        with open(os.path.join(self.home, "config.toml")) as f:
            his = tomllib.loads(f.read())
        self.assertNotIn(self.live, his["projects"], "the live checkout itself is not trusted: not needed")
        self.assertEqual(sorted(k.split(":")[-3] for k in his["hooks"]["state"] if k.startswith(shared)),
                         ["pre_tool_use", "session_start", "stop", "user_prompt_submit"])
        self.assertTrue(C.hooked(C.daemon_hooks(self.wt, self.home), self.rec))
        # the hooks changed under it (another engineer.py) and nothing trusted for them: not attached
        with open(shared, "w") as f:
            f.write(C.shared_hooks("/bin/true"))
        self.assertFalse(C.hooked(C.daemon_hooks(self.wt, self.home), "/bin/true"), "untrusted: never attached")

    def test_cold_open_two_clients_hooks_and_the_room(self):
        self.start().close()
        self.assertEqual(E.codex_remote("zed", self.rec), (True, ""), "hooks written, trusted, listed")
        with open(os.path.join(self.home, "config.toml")) as f:
            self.assertIn("# kept by hand", f.read())
        self.stop()
        a = self.start()
        r = a.call("thread/start", {"cwd": self.wt})["result"]
        tid = r["thread"]["id"]
        self.turn(a, tid, "an order from LCARS")
        self.assertIn("Stop", self.seen_events(), "LCARS's turn ran the hooks")
        a.close()
        self.stop()  # cold: a fresh server, the thread loaded by nobody
        shutil.rmtree(self.seen)
        os.makedirs(self.seen)
        phone = self.start()
        self.assertEqual(phone.call("thread/loaded/list")["result"]["data"], [])
        r = phone.call("thread/resume", {"threadId": tid})["result"]
        self.assertEqual(r["activePermissionProfile"]["id"], "lcars-zed", "the member's profile, nothing wider")
        self.assertEqual(r["approvalPolicy"], "never")
        hooks = phone.call("hooks/list", {"threadId": tid})["result"]["data"][0]["hooks"]
        self.assertEqual(len(hooks), len(C.EVENTS), hooks)
        self.assertTrue(all(h["trustStatus"] == "trusted" for h in hooks), hooks)
        lcars = Rpc(self.sock, "lcars")
        lcars.call("thread/resume", {"threadId": tid})
        lcars.notes.clear()
        self.turn(phone, tid, "hello from my phone")
        self.assertTrue(lcars.saw(lambda n: n.get("method") == "turn/completed"), "streamed to the other window")
        self.assertTrue(lcars.saw(lambda n: "hello from my phone" in json.dumps(n)))
        self.assertIn("UserPromptSubmit", self.seen_events())
        self.assertIn("Stop", self.seen_events())
        ups = [f for f in os.listdir(self.seen) if f.startswith("UserPromptSubmit")][0]
        with open(os.path.join(self.seen, ups)) as f:
            h = json.load(f)
        self.assertEqual((h["session_id"], h["prompt"], h["cwd"]), (tid, "hello from my phone", self.wt))
        # the hook verb on the phone's own payload, the member found by its cwd: his, in the member's room
        E.save("zed", {"name": "zed", "harness": "codex", "session": tid, "turn": {"from": "no1", "room": "r1"}})
        run_verb(E.cmd_codex_hook, C.ANY, "UserPromptSubmit", stdin=json.dumps(h))
        self.assertEqual(E.load("zed")["turn"]["room"], "zed")
        # the captain's own codex in the live checkout (trusted by him) runs the same hooks: to no effect
        with open(os.path.join(self.home, "config.toml"), "a") as f:
            f.write(f'\n[projects."{self.live}"]\ntrust_level = "trusted"\n')
        shutil.rmtree(self.seen)
        os.makedirs(self.seen)
        own = phone.call("thread/start", {"cwd": self.live})["result"]["thread"]["id"]
        self.turn(phone, own, "the captain's own work")
        ups = [f for f in os.listdir(self.seen) if f.startswith("UserPromptSubmit")]
        self.assertTrue(ups, "the shared hooks ran for his thread too")
        with open(os.path.join(self.seen, ups[0])) as f:
            h = json.load(f)
        self.assertEqual(h["cwd"], self.live)
        before = E.load("zed")
        for ev in C.EVENTS:
            code, said = run_verb(E.cmd_codex_hook, C.ANY, ev, stdin=json.dumps(dict(h, hook_event_name=ev)))
            self.assertEqual(code, 0)
            self.assertIn(said.strip(), ("", "{}"), "nothing said, nothing denied")
        self.assertEqual(E.load("zed"), before, "the member untouched")
        phone.close()
        lcars.close()

    def test_hook_hashes_are_codex_s(self):
        shared = os.path.join(self.live, ".codex", "config.toml")
        os.makedirs(os.path.dirname(shared))
        with open(shared, "w") as f:
            f.write(C.shared_hooks(self.rec))
        got = C.hook_hashes(self.wt)
        self.assertEqual(sorted(k.split(":")[-3] for k in got),
                         ["pre_tool_use", "session_start", "stop", "user_prompt_submit"])
        self.assertTrue(all(k.startswith(shared + ":") for k in got), "the live checkout's file")
        with open(os.path.join(self.home, "config.toml"), "a") as f:
            f.write(f'\n[projects."{self.wt}"]\ntrust_level = "trusted"\n')
        c = self.start()
        listed = c.call("hooks/list", {"cwds": [self.wt]})["result"]["data"][0]["hooks"]
        self.assertEqual({h["key"]: h["currentHash"] for h in listed}, got)
        c.close()


class No1(unittest.TestCase):
    def test_crew_start_passes_the_harness(self):
        import no1 as N
        calls = []

        def eng(*a, inp=None):
            calls.append((a, inp))
            return 0, {"engineers": []}

        with mock.patch.object(N, "engineer", eng):
            N.crew(["start", "zed", "Ensign Zed", "--harness", "codex"])
        self.assertEqual(json.loads(calls[-1][1])["harness"], "codex")


if __name__ == "__main__":
    unittest.main()
