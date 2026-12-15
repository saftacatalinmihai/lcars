#!/usr/bin/env python3
"""Unit tests for an agy crew member (scripts/harness_agy.py and its use in
engineer.py; docs/design/crew-harnesses.md): the argv and settings a start
builds, the hooks file, the tool gate, agy's transcript read as Claude
Code's (the poll, the last words, the context gauge), the hook verb's
turn plumbing, the harness recorded at a start, a clear, and no1.py's
--harness. Nothing is launched: herdr, the seat and the journal are stood in.

    python3 scripts/test_harness_agy.py
"""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testguard  # noqa: E402,F401 - no test reaches the live journal
import engineer as E  # noqa: E402
import harness_agy as A  # noqa: E402

SID = "32ff08a1-2ea1-4864-bd70-1c3df62b9fcf"
SID2 = "4dc0503b-42e5-40cf-a9cc-1738c12b0d6c"
# three steps as agy 1.4.12 wrote them (cut down): the captain's message,
# a tool call, the answer
LINES = [
    {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "status": "DONE",
     "created_at": "2026-11-03T09:15:44Z",
     "content": "<USER_REQUEST>\n[No.1] look at the short\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\nThe time\n"
                "</ADDITIONAL_METADATA>"},
    {"step_index": 1, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE",
     "created_at": "2026-11-03T09:15:45Z", "input_tokens": 6875, "cache_read_tokens": 1000, "output_tokens": 45,
     "tool_calls": [{"name": "run_command", "args": {"CommandLine": "ffprobe short.mp4", "toolSummary": "Probe it"}}]},
    {"step_index": 2, "source": "MODEL", "type": "GENERIC", "status": "DONE", "created_at": "2026-11-03T09:15:46Z",
     "content": "ffprobe output"},
    {"step_index": 3, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE",
     "created_at": "2026-11-03T09:15:50Z", "input_tokens": 7175, "cache_read_tokens": 0, "output_tokens": 83,
     "content": "Report: 0:00 a title card."},
]


def run_verb(fn, *args, stdin=""):
    """(exit code, stdout) of an engineer.py verb run in-process."""
    buf = io.StringIO()
    code = 0
    with mock.patch.object(sys, "stdin", io.StringIO(stdin)), contextlib.redirect_stdout(buf):
        try:
            fn(*args)
        except SystemExit as e:
            code = e.code or 0
    return code, buf.getvalue()


class Scratch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="agy-test-")
        self.agy = os.path.join(self.tmp, "agy")
        self.state = os.path.join(self.tmp, "state")
        os.makedirs(self.state)
        self.patches = [mock.patch.object(A, "AGY_HOME", self.agy), mock.patch.object(E, "STATE", self.state),
                        mock.patch.object(E, "ROOT", os.path.join(self.tmp, "eng")),
                        mock.patch.dict(os.environ, {"LCARS_ENG_SPAWN": "0"})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def conversation(self, sid=SID, lines=LINES):
        d = os.path.join(self.agy, "brain", sid, ".system_generated/logs")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "transcript_full.jsonl")
        with open(p, "w") as f:
            f.write("".join(json.dumps(o) + "\n" for o in lines))
        return p


class Argv(Scratch):
    def test_the_slug_carries_the_effort(self):
        self.assertEqual(A.MODEL, os.environ.get("LCARS_AGY_MODEL") or "gemini-4-neon", "neon, unless overridden")
        self.assertEqual(A.MODELS[0], "gemini-4-neon")
        self.assertNotIn("gemini-4-argon", A.MODELS, "agy lists no argon since 12-01")
        self.assertEqual(A.slug("gemini-4-neon", "high"), "gemini-4-neon-high")
        self.assertEqual(A.slug("gemini-4-neon", "low"), "gemini-4-neon-low")
        self.assertEqual(A.slug(None, "medium"), A.MODEL + "-medium", "no model: the default")
        self.assertEqual(A.slug("gemini-4-neon", "max"), "gemini-4-neon-high", "an effort agy lacks: high")
        self.assertEqual(A.slug("gemini-4-carbon-medium", "high"), "gemini-4-carbon-medium", "a whole slug as it is")
        self.assertEqual(A.slug("gemini-4-hydrogen-xhigh", "low"), "gemini-4-hydrogen-xhigh", "a whole xhigh slug too")

    def test_xhigh_where_agy_has_it(self):
        self.assertEqual(A.slug("gemini-4-neon", "xhigh"), "gemini-4-neon-xhigh")
        self.assertEqual(A.slug("gemini-4-hydrogen", "xhigh"), "gemini-4-hydrogen-xhigh")
        for m in ("gemini-4-carbon", "claude-opus-5-5", "claude-sonnet-5-5"):
            self.assertEqual(A.slug(m, "xhigh"), m + "-high", f"{m} has no -xhigh slug")

    def test_model_ok(self):
        for m in (*A.MODELS, "claude-opus-5-5-low", "gemini-4-carbon-high", "gemini-4-neon-xhigh",
                  "gemini-4-hydrogen-xhigh"):
            self.assertTrue(A.model_ok(m), m)
        for m in ("opus", "gemini-4-neon-max", "gemini-4-carbon-xhigh", "claude-opus-5-5-xhigh",
                  "gemini-4-argon", "gemini-3.8-flash-low", "gemini-4-neon-xhigh-low", ""):
            self.assertFalse(A.model_ok(m), m)

    def test_argv_new_and_resumed(self):
        new = A.argv("gemini-4-neon-high", None, ["/r", "/m"], "/s.json")
        self.assertEqual(new, ["--model", "gemini-4-neon-high", "--settings", "/s.json", "--add-dir", "/r",
                               "--add-dir", "/m", "--remote-control"])
        res = A.argv("gemini-4-neon-high", SID, [], "/s.json")
        self.assertEqual(res[-2:], ["--conversation", SID])
        for claude_only in ("--resume", "--session-id", "--append-system-prompt-file", "--tools",
                            "--permission-mode", "--dangerously-skip-permissions"):
            self.assertNotIn(claude_only, new + res)

    def test_settings_deny_the_secrets_read_and_written(self):
        s = A.settings(*E.agy_denies())
        self.assertEqual(s["toolPermission"], "always-proceed")
        deny = s["permissions"]["deny"]
        self.assertIn(f"read_file({os.path.join(E.HOME, '.env')})", deny)
        self.assertIn(f"read_file({os.path.join(E.LIVE, 'lcars.db')})", deny)
        self.assertIn(f"write_file({os.path.join(E.HOME, '.env')})", deny)
        self.assertIn(f"write_file({E.LIVE})", deny)
        self.assertIn(f"read_file({os.path.join(E.HOME, '.config/lcars')})", deny)
        self.assertFalse(any("*" in d for d in deny), "agy's rules take a path, not a glob")
        self.assertNotIn("hooks", s, "--settings refuses hooks: they go in .agents/hooks.json")
        self.assertEqual(A.settings([], [], trusted=["/w"])["trustedWorkspaces"], ["/w"])
        self.assertNotIn("trustedWorkspaces", s)

    def test_hooks_file_names_every_event_through_the_verb(self):
        h = A.hooks("/usr/bin/python3 /x/engineer.py", "zed")[A.HOOK_NAME]
        self.assertEqual(set(h), {"SessionStart", "PreInvocation", "Stop", "PreToolUse"})
        self.assertEqual(h["Stop"][0]["command"], "/usr/bin/python3 /x/engineer.py agy-hook zed Stop")
        self.assertEqual(h["PreToolUse"][0]["matcher"], "*")
        self.assertEqual(h["PreToolUse"][0]["hooks"][0]["command"].split()[-2:], ["zed", "PreToolUse"])
        for ev in E.AGY_EVENTS:
            self.assertIn(ev, h)

    def test_rule_is_always_on(self):
        self.assertTrue(A.rule("You are X.\n").startswith("---\ntrigger: always_on\n---\n\nYou are X."))

    def test_brief_says_the_harness(self):
        with mock.patch.object(E, "seat_on", return_value=False):
            b = E.brief("zed", {"title": "Ensign Zed", "harness": "agy"})
            c = E.brief("zed", {"title": "Ensign Zed"})
        self.assertIn("Antigravity CLI", b)
        self.assertNotIn("Antigravity CLI", c)
        self.assertLess(len(A.rule(b).encode()), 24000, "agy cuts a rule file at 24 KB")


class Gate(Scratch):
    def gate(self, name, **args):
        return E.agy_gate("zed", {"toolCall": {"name": name, "args": args}})

    def test_secrets_refused_in_every_form(self):
        for cmd in ("cat ~/.env", "head -1 $HOME/.env", f"cat {E.HOME}/.env", "cat ${HOME}/.env",
                    f"sqlite3 {E.LIVE}/lcars.db .tables", "cp ~/lcars/lcars.db-wal /tmp",
                    f"ls {E.HOME}/.config/lcars/", "scripts/db-push.sh", "bash scripts/db-swap.sh status",
                    "python3 scripts/db-prune.py --apply"):
            self.assertEqual(self.gate("run_command", CommandLine=cmd)["decision"], "deny", cmd)
        self.assertEqual(self.gate("read_file", Path=os.path.join(E.HOME, ".env"))["decision"], "deny")
        self.assertIn("refused", self.gate("read_file", Path=os.path.join(E.HOME, ".env"))["reason"])

    def test_journal_scripts_refused(self):
        # an agy engineer has no way to the captain's entries either (no
        # crew_settings there): every run of the three scripts refused
        for cmd in ("python3 scripts/steward.py get 1", "python ~/lcars/scripts/no1.py journal list",
                    f"{E.LIVE}/scripts/crew_tool.py post", "./scripts/steward.py get 1",
                    f"/usr/bin/python3 {E.wt('zed')}/scripts/no1.py journal"):
            r = self.gate("run_command", CommandLine=cmd)
            self.assertEqual(r["decision"], "deny", cmd)
            self.assertIn("ask Number One", r["reason"])
        for cmd in ("python3 scripts/test_no1.py", "python3 scripts/test_steward.py"):
            self.assertEqual(self.gate("run_command", CommandLine=cmd), {"decision": "allow"}, cmd)
        self.assertEqual(self.gate("view_file", AbsolutePath=f"{E.wt('zed')}/scripts/steward.py"), {"decision": "allow"})

    def test_ordinary_calls_allowed(self):
        with mock.patch.object(E, "seated", return_value=True):
            for cmd in ("echo hi", "git status", "make check", "ffprobe short.mp4"):
                self.assertEqual(self.gate("run_command", CommandLine=cmd), {"decision": "allow"}, cmd)
        self.assertEqual(self.gate("read_file", Path="/media/reports/x.mp4"), {"decision": "allow"})
        self.assertEqual(E.agy_gate("zed", {}), {"decision": "allow"})

    def test_a_gate_file_write_refused_as_protect_gates_refuses_it(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with mock.patch.object(E, "wt", return_value=root):
            for tool, arg in (("write_to_file", "TargetFile"), ("replace_file_content", "TargetFile"),
                              ("write_file", "Path")):
                r = self.gate(tool, **{arg: os.path.join(root, ".sdlc/budgets.json")})
                self.assertEqual(r["decision"], "deny", tool)
                self.assertIn("gate configuration", r["reason"])
            self.assertEqual(self.gate("write_to_file", TargetFile=".claude/hooks/x.py")["decision"], "deny")
            self.assertEqual(self.gate("write_to_file", TargetFile=os.path.join(root, "lcars_http.h")),
                             {"decision": "allow"})
            self.assertEqual(self.gate("read_file", Path=os.path.join(root, ".sdlc/budgets.json")),
                             {"decision": "allow"})
        with mock.patch.object(E, "wt", return_value="/nonexistent"):  # a branch with no hook
            self.assertEqual(self.gate("write_to_file", TargetFile="/w/.sdlc/budgets.json"), {"decision": "allow"})

    def test_a_heavy_command_of_a_seated_member_goes_through_the_job_line(self):
        with mock.patch.object(E, "seated", return_value=True):
            r = self.gate("run_command", CommandLine="lcars-ui/test/run.sh")
        self.assertEqual(r["decision"], "deny")
        self.assertIn("job", r["reason"])
        with mock.patch.object(E, "seated", return_value=False):
            self.assertEqual(self.gate("run_command", CommandLine="lcars-ui/test/run.sh")["decision"], "allow")


class Transcript(Scratch):
    def test_found_by_id_and_read_as_claude_code_s(self):
        p = self.conversation()
        self.assertEqual(E.transcript(SID), p)
        self.assertIsNone(E.transcript(SID2))
        with open(p) as f:
            evs = [e for ln in f for e in E.events_of(ln)]
        self.assertEqual([e["r"] for e in evs], ["me", "tool", "them"])
        self.assertEqual(evs[0]["t"], "[No.1] look at the short")
        self.assertEqual(evs[1]["t"], "Bash: ffprobe short.mp4")
        self.assertEqual(evs[1]["a"], "Probe it")
        self.assertEqual(evs[2]["t"], "Report: 0:00 a title card.")

    def test_poll_keys_and_times(self):
        p = self.conversation()
        evs, nxt = E.poll_forward(p, 0, os.path.getsize(p))
        self.assertEqual(nxt, os.path.getsize(p))
        self.assertTrue(all("k" in e and "at" in e for e in evs))

    def test_last_words_and_context(self):
        p = self.conversation()
        self.assertEqual(A.last_message(p), "Report: 0:00 a title card.")
        self.assertEqual(E.context_tokens(p), 7175)
        self.assertEqual(A.last_message(os.path.join(self.tmp, "none")), "")

    def test_model_used_is_the_hooks(self):
        self.assertEqual(E.model_used({"harness": "agy", "session": SID, "model_seen": "gemini-4-neon-high"}),
                         "gemini-4-neon-high")
        f = E.model_fields("zed", {"harness": "agy"})
        self.assertEqual((f["harness"], f["model"], f["effort"]), ("agy", "gemini-4-neon", "high"))
        self.assertEqual(E.model_fields("zed", {})["harness"], "claude")


class Hook(Scratch):
    def setUp(self):
        super().setUp()
        E.save("zed", {"name": "zed", "harness": "agy", "session": "0" * 8 + "-0000-0000-0000-" + "0" * 12})

    def hook(self, event, payload):
        return run_verb(E.cmd_agy_hook, "zed", event, stdin=json.dumps(payload))

    def test_session_start_records_the_conversation(self):
        code, o = self.hook("SessionStart", {"conversationId": SID, "modelName": "gemini-4-neon-high"})
        self.assertEqual((code, json.loads(o)), (0, {}))
        st = E.load("zed")
        self.assertEqual((st["session"], st["model_seen"]), (SID, "gemini-4-neon-high"))
        self.assertEqual(st.get("past", []), [], "a placeholder with no transcript is no conversation")
        self.conversation(SID)
        self.hook("SessionStart", {"conversationId": SID2})
        st = E.load("zed")
        self.assertEqual(st["session"], SID2)
        self.assertEqual([p["session"] for p in st["past"]], [SID])

    def test_another_event_never_moves_the_session(self):
        self.hook("SessionStart", {"conversationId": SID})
        self.hook("Stop", {"conversationId": SID2, "transcriptPath": ""})
        self.assertEqual(E.load("zed")["session"], SID, "a subagent's id is not the conversation")

    def test_stop_is_turn_ended_with_the_last_words(self):
        p = self.conversation()
        got = []

        def fake(verb, name):
            got.append((verb, name, json.loads(sys.stdin.read())))
            E.out({"ok": True})  # its own answer is swallowed: agy reads ours

        with mock.patch.object(E, "cmd_hook", fake):
            code, o = self.hook("Stop", {"conversationId": SID, "transcriptPath": p, "terminationReason": "NO_TOOL_CALL"})
            self.assertEqual((code, o.strip()), (0, "{}"))
            self.hook("PreInvocation", {"conversationId": SID, "invocationNum": 0})
            self.hook("PreInvocation", {"conversationId": SID, "invocationNum": 3})
        self.assertEqual(got[0][:2], ("turn-ended", "zed"))
        self.assertEqual(got[0][2]["last_assistant_message"], "Report: 0:00 a title card.")
        self.assertEqual(got[0][2]["transcript_path"], p)
        self.assertFalse(got[0][2]["stop_hook_active"])
        self.assertEqual([g[0] for g in got], ["turn-ended", "turn-began"], "only a turn's first call begins it")

    def test_pre_tool_use_answers_a_decision(self):
        code, o = self.hook("PreToolUse", {"toolCall": {"name": "run_command", "args": {"CommandLine": "cat ~/.env"}}})
        self.assertEqual(json.loads(o)["decision"], "deny")
        code, o = self.hook("PreToolUse", {"toolCall": {"name": "run_command", "args": {"CommandLine": "ls"}}})
        self.assertEqual(json.loads(o), {"decision": "allow"})

    def test_a_claude_member_or_a_bad_event(self):
        E.save("kim", {"name": "kim", "session": SID})
        code, o = run_verb(E.cmd_agy_hook, "kim", "SessionStart", stdin=json.dumps({"conversationId": SID2}))
        self.assertEqual((json.loads(o), E.load("kim")["session"]), ({}, SID))
        code, _ = run_verb(E.cmd_agy_hook, "zed", "Nope", stdin="{}")
        self.assertEqual(code, 2)


class Harness(Scratch):
    def prepare(self, persona):
        with mock.patch.object(E, "ensure_worktree"), mock.patch.object(E, "preview", return_value=""):
            return E.prepare("zed", json.dumps(persona))

    def test_recorded_at_a_start_and_switched_with_its_own_conversation(self):
        st = self.prepare({"title": "Ensign Zed", "harness": "agy"})
        self.assertEqual(E.harness_of(st), "agy")
        first = st["session"]
        self.conversation(first)
        st = self.prepare({})
        self.assertEqual((E.harness_of(st), st["session"]), ("agy", first), "a start with none keeps it")
        st = self.prepare({"harness": "claude"})
        self.assertNotEqual(st["session"], first)
        self.assertEqual(st["past"][-1]["session"], first)

    def test_refusals(self):
        with mock.patch.object(E, "ensure_worktree"), mock.patch.object(E, "preview", return_value=""):
            self.assertEqual(run_verb(E.prepare, "zed", '{"harness": "gemini"}')[0], 2)
            self.assertEqual(run_verb(E.prepare, E.NO1, '{"harness": "agy"}')[0], 2)
        self.assertEqual(run_verb(E.verb_start, "zed", "{}", "--harnes", "agy")[0], 2)

    def test_start_flag_reaches_the_persona(self):
        seen = []
        with mock.patch.object(E, "seated", return_value=False), \
                mock.patch.object(E, "cmd_start", lambda n, inp: seen.append(json.loads(inp))):
            E.verb_start("zed", '{"title": "Ensign Zed"}', "--harness", "agy")
        self.assertEqual(seen, [{"title": "Ensign Zed", "harness": "agy"}])

    def test_model_takes_agy_names(self):
        E.save("zed", {"name": "zed", "harness": "agy", "session": SID})
        with mock.patch.object(E, "agent_info", return_value=None):
            self.assertEqual(run_verb(E.cmd_model, "zed", "opus")[0], 2)
            code, o = run_verb(E.cmd_model, "zed", "gemini-4-hydrogen-xhigh")
        self.assertEqual((code, json.loads(o)["model"]), (0, "gemini-4-hydrogen-xhigh"))

    def test_clear_restarts_into_a_new_conversation(self):
        self.conversation(SID)
        E.save("zed", {"name": "zed", "harness": "agy", "session": SID, "task": "the old one"})

        def restart(name):  # the new session's SessionStart, as agy would
            E.save(name, dict(E.load(name), session=SID2))
            return ""

        with mock.patch.object(E, "agent_info", return_value={"agent_status": "idle"}), \
                mock.patch.object(E, "model_restart", restart):
            code, res = E.clear_session("zed", "the old one")
        self.assertEqual((code, res["session"], res["cleared"]), (0, SID2, True))
        st = E.load("zed")
        self.assertEqual(st["past"][-1], dict(st["past"][-1], name="the old one", session=SID))
        self.assertNotIn("task", st)
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "working"}):
            self.assertEqual(E.clear_session("zed", "x")[0], 3)


class No1(unittest.TestCase):
    def test_crew_start_passes_the_harness(self):
        import no1 as N
        calls = []

        def eng(*a, inp=None):
            calls.append((a, inp))
            return 0, {"engineers": []}

        with mock.patch.object(N, "engineer", eng):
            N.crew(["start", "zed", "Ensign Zed", "--harness", "agy"])
        self.assertEqual(calls[-1][0], ("start", "zed"))
        self.assertEqual(json.loads(calls[-1][1])["harness"], "agy")
        self.assertEqual(json.loads(calls[-1][1])["title"], "Ensign Zed")


if __name__ == "__main__":
    unittest.main()
