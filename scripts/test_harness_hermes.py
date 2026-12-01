#!/usr/bin/env python3
"""Unit tests for Number One in Hermes (scripts/harness_hermes.py and its
use in engineer.py; docs/design/hermes-harness.md, slice 2): the argv a
start builds, the hooks the seed writes, a session's mirror from state.db
read as Claude Code's transcript (the poll, the last words, the model),
the named session followed and a compaction's new id, the hook verb's turn
plumbing (and what it leaves alone: another session, the shadow day), a
clear into a new named session, the input box, a bare relaunch, and the
harness recorded at a start. Nothing is launched: herdr and the seat are
stood in, and state.db is a scratch one with the columns read.

    python3 scripts/test_harness_hermes.py
"""

import contextlib
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testguard  # noqa: E402,F401 - no test reaches the live journal
import engineer as E  # noqa: E402
import harness_hermes as H  # noqa: E402
import hermes_gateway as G  # noqa: E402

SID = "local-5684aa"
SID2 = "local-77bbcc"
SID3 = "local-88ccdd"
GW = "20261103_telegram_1"
SUB, SUB2, SUB3 = "20261104_132934_80af28", "20261104_134150_188c2f", "20261104_140000_aa11bb"
T0 = 1793709845.0
TESTDATA = os.path.join(HERE, "testdata", "hermes")
ASKS = os.path.join(HERE, "..", "lcars-ui", "test", "hermes_asks.json")


def fixture(path):
    with open(path) as f:
        return json.load(f)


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


def call(name, **args):
    return {"id": "toolu_1", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


# the check chat of 2026-11-03, cut down: the order, two terminal calls and
# their results (a refusal among them), the answer
ROWS = [
    ("user", "[No.1] who are you?", None),
    ("assistant", "Number One here. Running the checks.", [call("terminal", command="no1.py crew list")]),
    ("tool", '{"output": "..."}', None),
    ("tool", '{"error": "Number One\'s deny list: Bash(*.env*)"}', None),
    ("assistant", "", [call("tool_call", calls=[{"name": "mcp__fff__find_files",
                                                 "arguments": {"query": "no1_hermes_guard"}}])]),
    ("assistant", "Report: all three ran; the env file was refused.", None),
]


class Scratch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="hermes-test-")
        self.home = os.path.join(self.tmp, "no1")
        os.makedirs(self.home)
        self.state = os.path.join(self.tmp, "state")
        os.makedirs(self.state)
        self.db = sqlite3.connect(os.path.join(self.home, "state.db"))
        self.db.executescript("""
            CREATE TABLE sessions (id TEXT PRIMARY KEY, source TEXT, title TEXT, model TEXT,
                parent_session_id TEXT, started_at REAL, ended_at REAL, end_reason TEXT, created_source TEXT,
                model_config TEXT);
            CREATE UNIQUE INDEX t ON sessions(title) WHERE title IS NOT NULL;
            CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, role TEXT,
                content TEXT, tool_calls TEXT, timestamp REAL, finish_reason TEXT);""")
        self.patches = [mock.patch.object(H, "HERMES_HOME", self.home), mock.patch.object(E, "STATE", self.state),
                        mock.patch.object(E, "ROOT", os.path.join(self.tmp, "eng")),
                        mock.patch.dict(os.environ, {"LCARS_ENG_SPAWN": "0"})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.db.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def session(self, sid=SID, title="number-one", model="fable", parent=None, at=T0, rows=ROWS, source="local",
                config=None):
        # a compaction ends the parent with end_reason 'compression' (Hermes 0.22.6's rotation); a
        # subagent's child (source 'subagent', _delegate_from) leaves it running
        if parent and source != "subagent":
            self.db.execute("UPDATE sessions SET ended_at = ?, end_reason = 'compression' WHERE id = ?", (at, parent))
        self.db.execute("INSERT INTO sessions (id, source, title, model, parent_session_id, started_at, created_source, "
                        "model_config) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (sid, source, title, model, parent, at, "subagent" if source == "subagent" else "cli",
                         json.dumps(config) if config else None))
        self.add(sid, rows)

    def subagent(self, sid, parent=SID, at=T0 + 200, rows=(("assistant", '{"status": "done", "summary": "x"}', None),)):
        self.session(sid, title=f"Subagent: Research {sid[-6:]}", parent=parent, at=at, rows=list(rows),
                     source="subagent", config={"max_iterations": 250, "_delegate_from": parent})

    def add(self, sid, rows):
        for i, (role, text, calls) in enumerate(rows):
            self.db.execute("INSERT INTO messages (session_id, role, content, tool_calls, timestamp) VALUES "
                            "(?, ?, ?, ?, ?)", (sid, role, text, json.dumps(calls) if calls else None, T0 + i))
        self.db.commit()


class Argv(Scratch):
    def test_the_named_session_and_its_model(self):
        a = H.argv("fable", "number-one")
        self.assertEqual(a, ["-p", "no1", "chat", "--tui", "-m", "fable",
                             "--continue", "number-one", "--create-if-missing"])
        # --reasoning: refused by the TUI (hermes 0.22.6), the profile's effort instead
        for claude_only in ("--resume", "--session-id", "--settings", "--append-system-prompt-file", "--reasoning"):
            self.assertNotIn(claude_only, a)

    def test_hooks_call_the_verb(self):
        h = H.hooks("/usr/bin/python3 /x/engineer.py", "number-one")
        self.assertEqual(set(h), set(H.EVENTS))
        self.assertEqual(h["on_session_end"][0]["command"],
                         "/usr/bin/python3 /x/engineer.py hermes-hook number-one on_session_end")
        self.assertNotIn("agent_end", h, "Hermes has no agent_end: on_session_end is a turn's end")

    def test_the_gauges_hook_is_its_own_script(self):
        h = H.hooks("/usr/bin/python3 /x/engineer.py", "number-one", ctx="/usr/bin/python3 /x/no1_hermes_ctx.py /s")
        self.assertEqual(h[H.CTX_EVENT], [{"command": "/usr/bin/python3 /x/no1_hermes_ctx.py /s", "timeout": 10}])
        self.assertNotIn(H.CTX_EVENT, H.hooks("/usr/bin/python3 /x/engineer.py", "number-one"))

    def test_the_seed_writes_them(self):
        import no1_hermes_seed as S
        cs = dict(S.config_sets("no1", self.home))
        end = json.loads(cs["hooks.on_session_end"])[0]["command"]
        self.assertTrue(end.endswith(os.path.join(E.LIVE, "scripts/engineer.py") + " hermes-hook number-one "
                                     "on_session_end"), end)
        self.assertIn("hooks.pre_llm_call", cs)
        self.assertIn("hooks.pre_tool_call", cs, "the guard stays")
        ctx = json.loads(cs["hooks.post_api_request"])[0]["command"]
        self.assertEqual(ctx, f"/usr/bin/python3 {os.path.join(E.LIVE, 'scripts/no1_hermes_ctx.py')} {E.STATE}")

    def test_ids_and_titles(self):
        self.assertTrue(H.is_sid(SID) and H.is_sid(GW))
        self.assertFalse(H.is_sid("32ff08a1-2ea1-4864-bd70-1c3df62b9fcf") or H.is_sid("") or H.is_sid("../x"))
        self.assertEqual(H.next_title("number-one", 1793709845), "number-one-20261103-1244")
        self.assertEqual(H.next_title("number-one-20261103-1704-2", 1793796245), "number-one-20261104-1244")
        self.assertNotEqual(E.poll_key(H.mirror_path(SID, "/s")), E.poll_key(H.mirror_path(SID2, "/s")),
                            "every id starts local-: the key must not")


class Mirror(Scratch):
    def test_read_as_claude_code_s(self):
        self.session()
        p = E.transcript(SID)
        self.assertEqual(p, H.mirror_path(SID, self.state))
        with open(p) as f:
            evs = [e for ln in f for e in E.events_of(ln)]
        self.assertEqual([e["r"] for e in evs], ["me", "them", "tool", "tool", "them"])
        self.assertEqual(evs[0]["t"], "[No.1] who are you?")
        self.assertEqual(evs[2]["t"], "Bash: no1.py crew list")
        self.assertEqual(evs[3]["t"], "mcp__fff__find_files: no1_hermes_guard")
        self.assertEqual(evs[4]["t"], "Report: all three ran; the env file was refused.")
        self.assertIsNone(E.transcript("local-nosuch"))

    def test_only_grows_so_the_poll_s_offsets_hold(self):
        self.session()
        p = E.transcript(SID)
        size = os.path.getsize(p)
        evs, nxt = E.poll_forward(p, 0, size)
        self.assertEqual(nxt, size)
        self.assertTrue(all("k" in e and "at" in e for e in evs))
        self.assertEqual(E.transcript(SID), p)
        self.assertEqual(os.path.getsize(p), size, "a second sync with nothing new writes nothing")
        self.add(SID, [("user", "[crew] kim done", None), ("assistant", "Seen.", None)])
        E.transcript(SID)
        more, _ = E.poll_forward(p, nxt, os.path.getsize(p))
        self.assertEqual([e["t"] for e in more], ["[crew] kim done", "Seen."])

    def test_kept_when_state_db_cannot_be_read(self):
        self.session()
        p = E.transcript(SID)
        with mock.patch.object(H, "HERMES_HOME", os.path.join(self.tmp, "gone")):
            self.assertEqual(E.transcript(SID), p)

    def test_last_words_and_model(self):
        self.session()
        self.assertEqual(H.last_message(SID, wait=0), "Report: all three ran; the env file was refused.")
        self.assertEqual(E.last_words("number-one") if E.save("number-one", {"session": SID}) is None else "",
                         "Report: all three ran; the env file was refused.")
        self.assertEqual(E.model_used({"harness": "hermes", "session": SID}), "fable")
        self.assertEqual(E.model_used({"harness": "hermes", "session": SID, "model_seen": "opus"}), "opus",
                         "the hook's: a fallback's turn")
        self.assertEqual(E.context_tokens(E.transcript(SID)), 0, "no usage per message in state.db")
        self.assertEqual(E.ctx_of({"harness": "hermes", "session": SID}), 0, "no call recorded yet")
        f = E.model_fields(E.NO1, {"harness": "hermes", "session": SID})
        self.assertEqual((f["harness"], f["model"], f["model_used"]), ("hermes", "fable", "fable"))

    def test_last_words_wait_for_the_final_row(self):
        self.session(rows=ROWS[:2])
        self.assertEqual(H.last_message(SID, wait=0), "Number One here. Running the checks.")
        with mock.patch.object(H.time, "sleep", lambda s: self.add(SID, [("assistant", "Done.", None)])):
            self.assertEqual(H.last_message(SID, wait=5), "Done.")

    def test_title_followed_through_a_compaction(self):
        self.session()
        self.session(SID2, title=None, parent=SID, at=T0 + 100, rows=[])
        self.assertEqual(H.by_title("number-one"), SID2)
        self.assertEqual(H.lineage(SID2), [SID])
        self.assertIsNone(H.by_title("number-two"))

    def test_a_subagent_child_is_never_followed(self):
        # delegate_task files each subagent as a child of the live session: newer than any compaction
        self.session()
        self.subagent(SUB, at=T0 + 50)
        self.assertEqual(H.by_title("number-one"), SID)
        self.assertEqual(H.lineage(SUB), [])
        self.session(SID2, title=None, parent=SID, at=T0 + 100, rows=[])
        self.subagent(SUB2, parent=SID, at=T0 + 300)
        self.subagent(SUB3, parent=SID2, at=T0 + 400)
        self.assertEqual(H.by_title("number-one"), SID2)
        self.assertEqual(H.lineage(SID2), [SID])
        self.assertEqual(H.lineage(SUB3), [])


class Hook(Scratch):
    def setUp(self):
        super().setUp()
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one"})
        self.got = []

        def fake(verb, name):
            self.got.append((verb, name, json.loads(sys.stdin.read())))
            E.out({"ok": True})  # swallowed: pre_llm_call's stdout would join the message

        self.p = mock.patch.object(E, "cmd_hook", fake)
        self.p.start()

    def tearDown(self):
        self.p.stop()
        super().tearDown()

    def hook(self, event, sid=SID, **extra):
        return run_verb(E.cmd_hermes_hook, E.NO1, event,
                        stdin=json.dumps({"hook_event_name": event, "session_id": sid, "cwd": "/w", "extra": extra}))

    def test_a_turn_begins_and_ends_with_the_last_words(self):
        self.assertEqual(self.hook("pre_llm_call", turn_id="t1", model="fable"), (0, ""))
        self.assertEqual(self.hook("on_session_end", turn_id="t1", completed=True, model="fable"), (0, ""))
        self.assertEqual([g[:2] for g in self.got], [("turn-began", E.NO1), ("turn-ended", E.NO1)])
        end = self.got[1][2]
        self.assertEqual(end["last_assistant_message"], "Report: all three ran; the env file was refused.")
        self.assertEqual(end["transcript_path"], H.mirror_path(SID, self.state))
        self.assertFalse(end["stop_hook_active"])
        self.assertEqual(E.load(E.NO1)["model_seen"], "fable")

    def test_an_exit_s_reduced_shape_is_no_turn(self):
        self.hook("on_session_end", reason="exit")
        self.hook("on_session_start", model="fable")
        self.assertEqual(self.got, [])

    def test_another_session_is_left_alone(self):
        self.session(GW, title=None, rows=[("user", "hi from telegram", None)])
        self.assertEqual(self.hook("on_session_end", GW, turn_id="t9", completed=True), (0, ""))
        self.hook("pre_llm_call", GW)
        self.assertEqual(self.got, [])
        self.assertEqual(E.load(E.NO1)["session"], SID)

    def test_a_compaction_s_new_id_is_followed(self):
        self.session(SID2, title=None, parent=SID, at=T0 + 100, rows=[("assistant", "After.", None)])
        self.hook("on_session_end", SID2, turn_id="t2", completed=True)
        st = E.load(E.NO1)
        self.assertEqual(st["session"], SID2)
        self.assertEqual(st["past"][-1]["session"], SID)
        self.assertTrue(st["past"][-1]["compaction"])
        self.assertEqual(self.got[-1][2]["last_assistant_message"], "After.")
        # the part before it read back through the poll, its mirror's events
        r = json.loads(run_verb(E.cmd_poll, E.NO1, "-1", "-1", SID)[1])
        self.assertEqual((r["viewing"], r["session"]), (SID, SID2))
        self.assertIn("Report: all three ran; the env file was refused.", [e.get("t") for e in r["events"]])

    def test_the_gauge_counts_compressions_and_the_age(self):
        # the captain's gauge for Number One in Hermes (no1_gauge): the compression point, the
        # compressions since the fresh start, its age, and "handover due" at 2 or 24 h
        with open(os.path.join(self.home, "config.yaml"), "w") as f:
            f.write("model:\n  default: claude-opus-5-5[1m]\ncompression:\n  threshold_tokens: 300000\n")
        st = E.load(E.NO1)
        g = E.no1_gauge(E.NO1, st, now=T0 + 3600)
        self.assertEqual(g, {"ctx_mark": 300000, "ctx_compressed": 0, "ctx_since": T0, "ctx_due": ""})
        self.assertEqual(E.no1_gauge(E.NO1, st, now=T0 + 24 * 3600)["ctx_due"], "24 h since the fresh start")
        self.session(SID2, title=None, parent=SID, at=T0 + 100, rows=[])
        self.subagent(SUB, parent=SID2, at=T0 + 150)
        g = E.no1_gauge(E.NO1, dict(st, session=SID2), now=T0 + 3600)
        self.assertEqual((g["ctx_compressed"], g["ctx_since"], g["ctx_due"]), (1, T0, ""))
        self.session(SID3, title=None, parent=SID2, at=T0 + 200, rows=[])
        self.assertEqual(E.no1_gauge(E.NO1, dict(st, session=SID3), now=T0 + 3600)["ctx_due"],
                         "2 compressions since the fresh start")
        # a subagent's session is never a compression of Number One's
        self.assertEqual(E.no1_gauge(E.NO1, dict(st, session=SUB), now=T0 + 3600)["ctx_compressed"], 0)
        # in the poll; and no one else's, nor under Claude Code
        E.save(E.NO1, dict(st, session=SID3))
        r = json.loads(run_verb(E.cmd_poll, E.NO1)[1])
        self.assertEqual((r["ctx_mark"], r["ctx_compressed"]), (300000, 2))
        self.assertEqual(E.no1_gauge("obrien-x", st), {})
        self.assertEqual(E.no1_gauge(E.NO1, dict(st, harness="claude", session="32ff08a1-2ea1-4864-bd70-1c3df62b9fcf")), {})
        # the share and the window when no threshold_tokens is set
        with open(os.path.join(self.home, "config.yaml"), "w") as f:
            f.write("model:\n  default: claude-opus-5-5[1m]\ncompression:\n  threshold: 0.4\n")
        self.assertEqual(H.compression_point(), 400000)
        with open(os.path.join(self.home, "config.yaml"), "w") as f:
            f.write("model:\n  default: sonnet\n  context_length: 500000\n")
        self.assertEqual(H.compression_point(), 250000)
        os.unlink(os.path.join(self.home, "config.yaml"))
        self.assertEqual(H.compression_point(), 0)

    def test_a_subagent_s_hooks_are_not_number_one_s(self):
        # 2026-11-04: a subagent's turn end was filed as Number One's reply (its JSON answer), the
        # session moved to it, and Number One's own turns were dropped as another session's
        self.subagent(SUB)
        self.assertEqual(self.hook("pre_llm_call", SUB, turn_id="s1"), (0, ""))
        self.assertEqual(self.hook("on_session_end", SUB, turn_id="s1", completed=True), (0, ""))
        self.assertEqual(self.got, [])
        st = E.load(E.NO1)
        self.assertEqual(st["session"], SID)
        self.assertNotIn("past", st)
        self.hook("on_session_end", turn_id="t1", completed=True)
        self.assertEqual(self.got[-1][2]["last_assistant_message"], "Report: all three ran; the env file was refused.")

    def test_the_shadow_day_does_nothing(self):
        E.save(E.NO1, {"name": E.NO1, "session": "32ff08a1-2ea1-4864-bd70-1c3df62b9fcf"})
        self.assertEqual(self.hook("on_session_end", turn_id="t1", completed=True), (0, ""))
        self.assertEqual(self.got, [])
        self.assertNotIn("model_seen", E.load(E.NO1))

    def test_bad_input_and_a_bad_event(self):
        self.assertEqual(run_verb(E.cmd_hermes_hook, E.NO1, "pre_llm_call", stdin="not json"), (0, ""))
        self.assertEqual(run_verb(E.cmd_hermes_hook, E.NO1, "agent_end", stdin="{}")[0], 2)


CTX = os.path.join(HERE, "no1_hermes_ctx.py")


def api_hook(sid, usage, model="claude-fable-5-1"):
    """post_api_request's stdin as Hermes's shell hook sends it
    (agent/shell_hooks.py _payload_fields; the usage as
    _usage_summary_for_api_request_hook builds it)."""
    return {"hook_event_name": "post_api_request", "tool_name": None, "tool_input": None, "session_id": sid,
            "cwd": "/srv/lcars-eng/number-one",
            "extra": {"task_id": "t1", "turn_id": "u1", "api_call_count": 3, "model": "fable",
                      "response_model": model, "provider": "claude-subscription-directsdk",
                      "api_mode": "anthropic_messages", "message_count": 41, "context_length": 1000000,
                      "usage": usage, "response": {"content": "..."}}}


def usage(inp, read, made, out=900):
    return {"input_tokens": inp, "output_tokens": out, "cache_read_tokens": read, "cache_write_tokens": made,
            "reasoning_tokens": 0, "request_count": 1, "prompt_tokens": inp + read + made,
            "total_tokens": inp + read + made + out}


class Gauge(Scratch):
    def hook(self, payload, args=None):
        p = subprocess.run([sys.executable, CTX, *(args if args is not None else [self.state])],
                           input=payload if isinstance(payload, str) else json.dumps(payload),
                           capture_output=True, text=True, timeout=20)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, "", ""), "an observer: silent, never failing")

    def test_the_hooks_payload_played_back_is_the_gauge(self):
        st = {"name": E.NO1, "harness": "hermes", "session": SID}
        self.assertEqual(E.ctx_of(st), 0, "a session with no call recorded")
        self.hook(api_hook(SID, usage(2, 140000, 1143)))
        self.assertEqual(E.ctx_of(st), 141145, "input + cache read + cache write, as Claude Code's gauge")
        rec = json.load(open(H.ctx_path(SID, self.state)))
        self.assertEqual((rec["prompt_tokens"], rec["model"]), (141145, "claude-fable-5-1"))
        self.hook(api_hook(SID, usage(5, 90000, 0)))
        self.assertEqual(E.ctx_of(st), 90005, "the last call's, not the largest")
        self.assertEqual(os.path.dirname(H.ctx_path(SID, self.state)),
                         os.path.dirname(H.mirror_path(SID, self.state)), "beside the mirror")
        self.assertEqual([n for n in os.listdir(os.path.dirname(H.ctx_path(SID, self.state))) if n.endswith(".tmp")],
                         [], "written whole: no temp file left")

    def test_nothing_to_record_writes_nothing(self):
        for payload in (api_hook(SID, None), api_hook(SID, usage(0, 0, 0)), api_hook(SID, {"prompt_tokens": "9"}),
                        api_hook("32ff08a1-2ea1-4864-bd70-1c3df62b9fcf", usage(1, 2, 3)), api_hook("", usage(1, 2, 3)),
                        "not json", "[]", ""):
            self.hook(payload)
        self.hook(api_hook(SID, usage(1, 2, 3)), args=[])  # no state directory named
        self.assertFalse(os.path.isdir(os.path.join(self.state, "hermes")) and
                         os.listdir(os.path.join(self.state, "hermes")))
        self.assertEqual(H.context_tokens(SID, self.state), 0)

    def test_a_compactions_new_id_starts_at_zero(self):
        self.hook(api_hook(SID, usage(3, 250000, 10)))
        st = {"name": E.NO1, "harness": "hermes", "session": SID2}
        self.assertEqual(E.ctx_of(st), 0, "never the parent's size from before the cut")
        self.hook(api_hook(SID2, usage(3, 30000, 400)))
        self.assertEqual(E.ctx_of(st), 30403)

    def test_a_broken_file_reads_zero(self):
        os.makedirs(os.path.dirname(H.ctx_path(SID, self.state)), exist_ok=True)
        with open(H.ctx_path(SID, self.state), "w") as f:
            f.write("{half")
        self.assertEqual(H.context_tokens(SID, self.state), 0)

    def test_crew_list_shows_it(self):
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one"})
        self.hook(api_hook(SID, usage(2, 120000, 0)))
        self.assertEqual(E.ctx_of(E.load(E.NO1)), 120002)


class Researchers(Scratch):
    """Number One's delegate_task subagents (slice 4): the delegations its
    session sent, each child's state, the record kept when Hermes prunes,
    the call's chip marked in the poll and a child read through `past`."""
    G0, G1 = "Inventory the first half of TODO.md into a notes file.", "Inventory the design notes."
    K0, K1 = "20261104_163742_adcfbb", "20261104_163742_4fa4c4"

    def setUp(self):
        super().setUp()
        self.db.executescript("ALTER TABLE messages ADD COLUMN tool_call_id TEXT;"
                              "ALTER TABLE messages ADD COLUMN tool_name TEXT;")
        self.session(rows=[("user", "[No.1] the inventory, please", None)])
        d = {"id": "call_a", "type": "function", "function": {"name": "delegate_task", "arguments": json.dumps(
            {"tasks": [{"goal": self.G0, "context": "..."}, {"goal": self.G1, "context": "..."}]})}}
        ls = {"id": "call_b", "type": "function", "function": {"name": "delegate_task", "arguments": '{"action": "list"}'}}
        self.row(SID, "assistant", "Sending two researchers.", [d, ls], T0 + 10)
        self.row(SID, "tool", json.dumps({"status": "dispatched", "delegation_id": "deleg_28e07cf6",
                                          "goals": [self.G0, self.G1]}), None, T0 + 10.2, "call_a")
        self.row(SID, "tool", '{"running": 2}', None, T0 + 10.3, "call_b")
        self.row(SID, "assistant", "They are at work.", None, T0 + 11)
        # the children, in the order Hermes started them (not the goals'): K1 still running
        for k, g, at in ((self.K1, self.G1, T0 + 10.6), (self.K0, self.G0, T0 + 10.5)):
            self.db.execute("INSERT INTO sessions (id, source, title, model, parent_session_id, started_at, model_config) "
                            "VALUES (?, 'subagent', ?, 'sonnet', ?, ?, ?)",
                            (k, "Subagent: " + g[:20] + "…", SID, at, json.dumps({"_delegate_from": SID})))
            self.row(k, "user", g, None, at)
        w = {"id": "w1", "type": "function", "function": {"name": "write_file", "arguments": json.dumps(
            {"path": "/srv/x/notes/A1-todo.md", "content": "# A1"})}}
        self.row(self.K0, "assistant", "", [w], T0 + 40)
        self.row(self.K0, "assistant", "Done: 80 items in A1-todo.md.", None, T0 + 70)
        self.db.execute("UPDATE sessions SET ended_at = ? WHERE id = ?", (T0 + 70, self.K0))
        self.db.commit()
        self.live = os.path.join(self.home, "cache", "delegation", "live", "deleg_28e07cf6")
        os.makedirs(self.live)
        self.manifest("running", "running")
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one"})

    def row(self, sid, role, text, calls, at, tcid=None):
        self.db.execute("INSERT INTO messages (session_id, role, content, tool_calls, timestamp, tool_call_id, tool_name) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)", (sid, role, text, json.dumps(calls) if calls else None, at,
                                                         tcid, "delegate_task" if tcid else None))
        self.db.commit()

    def manifest(self, s0, s1):
        # Hermes 0.22.6 sets the tasks' statuses only once the whole batch is in
        with open(os.path.join(self.live, "manifest.json"), "w") as f:
            json.dump({"delegation_id": "deleg_28e07cf6", "model": "sonnet", "tasks": [
                {"index": 0, "goal": self.G0, "status": s0, "model": "sonnet"},
                {"index": 1, "goal": self.G1, "status": s1, "model": "sonnet"}]}, f)

    def test_each_child_its_own_state_time_and_file(self):
        [d] = H.delegations(SID, self.state)
        self.assertEqual((d["id"], d["parent"], d["nth"], d["state"], d["model"]),
                         ("deleg_28e07cf6", SID, 0, "running", "sonnet"))
        a, b = d["tasks"]
        self.assertEqual((a["goal"], a["sid"], a["state"], a["start"], a["end"], a["file"]),
                         (self.G0, self.K0, "done", T0 + 10.5, T0 + 70, "/srv/x/notes/A1-todo.md"))
        self.assertEqual((b["goal"], b["sid"], b["state"], b["end"], b["file"]), (self.G1, self.K1, "running", 0, ""))
        # the batch in: one failed, so the delegation is done and its record final
        self.db.execute("UPDATE sessions SET ended_at = ? WHERE id = ?", (T0 + 90, self.K1))
        self.db.commit()
        self.manifest("completed", "failed")
        [d] = H.delegations(SID, self.state)
        self.assertEqual((d["state"], [t["state"] for t in d["tasks"]]), ("done", ["done", "failed"]))
        # pruned by Hermes (the folder after 7 days, the sessions): the record stands in
        shutil.rmtree(self.live)
        self.db.execute("DELETE FROM sessions WHERE source = 'subagent'")
        self.db.commit()
        self.assertEqual(H.delegations(SID, self.state), [d])
        os.unlink(H.db_path(self.home))
        self.assertEqual(H.delegations(SID, self.state), [d])
        self.assertEqual(H.researcher(self.K1, self.state)[1]["goal"], self.G1)
        self.assertEqual(H.researcher("20261104_000000_ffffff", self.state), (None, None))
        self.assertEqual(H.delegations("32ff08a1-2ea1-4864-bd70-1c3df62b9fcf", self.state), [])

    def test_the_chip_marked_and_a_child_read_through_the_poll(self):
        r = json.loads(run_verb(E.cmd_poll, E.NO1)[1])
        self.assertEqual([x["id"] for x in r["delegs"]], ["deleg_28e07cf6"])
        agents = [e for e in r["events"] if e.get("n") == "Agent"]
        # the dispatch is the card's; the list call answers no delegation
        self.assertEqual([e.get("d") for e in agents], ["deleg_28e07cf6", None])
        # a child, polled live: its brief, its words; no rooms, no cards of its own
        code, o = run_verb(E.cmd_poll, E.NO1, "-1", "-1", self.K0)
        r = json.loads(o)
        self.assertEqual((code, r["viewing"], r["researcher"]["deleg"], r["researcher"]["state"]),
                         (0, self.K0, "deleg_28e07cf6", "done"))
        self.assertEqual([e["r"] for e in r["events"]], ["me", "tool", "them"])
        self.assertNotIn("delegs", r)
        self.assertNotIn("room", r["events"][0])
        # one no record names is no conversation to read
        code, o = run_verb(E.cmd_poll, E.NO1, "-1", "-1", "20261104_000000_ffffff")
        self.assertEqual(code, 2)


def live_plugin(state):
    """scripts/no1_hermes_live (the profile's lcars-live plugin), loaded as
    Hermes loads it, its files under `state`."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lcars_live", os.path.join(HERE, "no1_hermes_live", "__init__.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.STATE = state
    m.WRITE_EVERY = 3600  # written at a sentence's end only: what the test sees is the rule's
    return m


class Live(Scratch):
    """Number One's reply as Hermes streams it (voice-live-narration.md,
    section 11): the plugin's file, H.live and the poll's `live`."""

    def setUp(self):
        super().setUp()
        self.session(rows=ROWS[:1])
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one"})
        self.p = live_plugin(self.state)
        hooks = {}
        self.p.register(type("Ctx", (), {"register_hook": lambda _s, n, f: hooks.__setitem__(n, f)})())
        self.assertEqual(set(hooks), {"pre_llm_call", "on_stream_delta", "on_stream_end"})

    def poll(self):
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "working"}):
            return json.loads(run_verb(E.cmd_poll, E.NO1)[1])

    def test_one_name_for_the_file(self):
        self.assertEqual(self.p.live_path(SID, self.state), H.live_path(SID, self.state))

    def test_written_at_a_sentence_s_end_and_read_by_the_poll(self):
        self.assertIsNone(self.p.on_pre_llm_call(session_id=SID, turn_id="t1", user_message="room:: main\n[spoken] status?"))
        self.p.on_stream_delta(session_id=SID, turn_id="t1", iteration=3, delta="Twelve shorts are done", kind="text")
        self.assertFalse(os.path.exists(H.live_path(SID, self.state)))
        self.p.on_stream_delta(session_id=SID, turn_id="t1", iteration=3, delta="hidden", kind="reasoning")
        self.p.on_stream_delta(session_id=SID, turn_id="t1", iteration=3, delta=". Let me", kind="text")
        lv = self.poll()["live"]
        self.assertEqual((lv["t"], lv["q"], lv["turn"]), ("Twelve shorts are done. Let me", "room:: main\n[spoken] status?", "t1"))
        self.assertTrue(lv["id"].startswith("t1:3:"))
        # another session's stream is not Number One's
        self.p.on_stream_delta(session_id=SID2, turn_id="x", iteration=1, delta="Other.", kind="text")
        self.assertEqual(self.poll()["live"]["t"], "Twelve shorts are done. Let me")
        # the next call of the turn is a stream of its own
        self.p.on_stream_delta(session_id=SID, turn_id="t1", iteration=4, delta="Here it is.", kind="text")
        lv2 = self.poll()["live"]
        self.assertNotEqual(lv2["id"], lv["id"])
        self.assertEqual(lv2["t"], "Here it is.")

    def test_gone_once_ended_or_its_row_is_written(self):
        self.p.on_stream_delta(session_id=SID, turn_id="t1", iteration=1, delta="Looking now.", kind="text")
        self.assertIn("live", self.poll())
        # the end hook late (a thread of its own): the row stamped after the stream began is enough
        import time
        self.db.execute("INSERT INTO messages (session_id, role, content, tool_calls, timestamp) VALUES (?, ?, ?, ?, ?)",
                        (SID, "assistant", "Looking now.", None, time.time() + 1))
        self.db.commit()
        r = self.poll()
        self.assertNotIn("live", r)
        self.assertEqual(r["events"][-1]["t"], "Looking now.")
        # a delta after the end is not read; nor is an ended stream
        self.p.on_stream_delta(session_id=SID, turn_id="t2", iteration=1, delta="Next one.", kind="text")
        self.p.on_stream_end(session_id=SID, turn_id="t2", iteration=1, final_text="Next one, whole.", finished=True)
        self.p.on_stream_delta(session_id=SID, turn_id="t2", iteration=1, delta=" More.", kind="text")
        with open(H.live_path(SID, self.state)) as f:
            self.assertEqual(json.load(f)["t"], "Next one, whole.")
        self.assertNotIn("live", self.poll())

    def test_stale_or_broken_reads_none(self):
        self.p.on_stream_delta(session_id=SID, turn_id="t1", iteration=1, delta="Looking now.", kind="text")
        import time
        self.assertIsNone(H.live(SID, self.state, now=time.time() + H.LIVE_FRESH_S + 5))
        with open(H.live_path(SID, self.state), "w") as f:
            f.write("{not json")
        self.assertIsNone(H.live(SID, self.state))
        self.assertIsNone(H.live("32ff08a1-2ea1-4864-bd70-1c3df62b9fcf", self.state))
        # an earlier conversation read is never live
        self.assertNotIn("live", json.loads(run_verb(E.cmd_poll, E.NO1, "-1", "-1", "local-old")[1] or "{}"))

    def test_idle_says_how_long_the_text_has_been_still(self):
        # a sentence before a tool call has nothing after it for the seconds
        # the call goes on (real streams of 5 Nov: 2.2 s and 6.5 s): only
        # `idle` tells the page it is whole
        self.p.on_stream_delta(session_id=SID, turn_id="t1", iteration=1, delta="Checking the job.", kind="text")
        with open(H.live_path(SID, self.state)) as f:
            at = json.load(f)["at"]
        self.assertEqual(H.live(SID, self.state, now=at + 2.5)["idle"], 2.5)
        # a clock a hair behind the writer's is no negative wait
        self.assertEqual(H.live(SID, self.state, now=at - 1)["idle"], 0)
        self.assertIn("idle", self.poll()["live"])

    def test_a_failed_attempt_s_retry_is_a_new_stream(self):
        self.p.on_stream_delta(session_id=SID, turn_id="t1", iteration=1, delta="Half a", kind="text")
        self.p.on_stream_end(session_id=SID, turn_id="t1", iteration=1, final_text="", finished=False)
        self.p.on_stream_delta(session_id=SID, turn_id="t1", iteration=1, delta="Again.", kind="text")
        self.assertEqual(self.poll()["live"]["t"], "Again.")


class Start(Scratch):
    def setUp(self):
        super().setUp()
        with open(os.path.join(self.home, "SOUL.md"), "w") as f:
            f.write("You are Number One.\n")

    def test_starts_the_named_session_and_records_its_id(self):
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": "32ff08a1-2ea1-4864-bd70-1c3df62b9fcf"})
        seen = []
        with mock.patch.object(E, "herdr", lambda *a, **k: (seen.append(a), ({}, None))[1]), \
                mock.patch.object(E, "cmd_poll", lambda *a: None):
            E.hermes_start(E.NO1, E.load(E.NO1), "w2:p1")
        a = seen[0]
        self.assertEqual(a[:6], ("agent", "start", "eng-number-one", "--kind", "hermes", "--pane"))
        self.assertEqual(a[a.index("--") + 1:], tuple(H.argv(E.NO1_MODEL, "number-one")))
        st = E.load(E.NO1)
        self.assertEqual((st["session"], st["hermes_title"]), (SID, "number-one"))

    def test_a_launch_with_no_session_fails_with_the_tuis_words(self):
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "hermes_title": "number-one"})
        pane = mock.Mock(stdout="$ hermes -p no1 chat --tui ...\n"
                                "Unsupported --tui options: --reasoning. No session was started.\n$ \n")
        with mock.patch.object(E, "herdr", lambda *a, **k: ({}, None)), \
                mock.patch.object(E, "HERMES_START_WAIT", 0), \
                mock.patch.object(E, "run", return_value=pane) as r, \
                mock.patch.object(E, "cmd_poll", lambda *a: self.fail("polled a start that failed")):
            code, o = run_verb(E.hermes_start, E.NO1, E.load(E.NO1), "w2:p1")
        self.assertNotEqual(code, 0)
        self.assertIn("Unsupported --tui options: --reasoning", json.loads(o)["error"])
        self.assertEqual(r.call_args[0][0][1:3], "agent read".split())

    def test_refused_on_an_unseeded_profile(self):
        os.unlink(os.path.join(self.home, "SOUL.md"))
        code, o = run_verb(E.hermes_start, E.NO1, {"harness": "hermes"}, "w2:p1")
        self.assertEqual(code, 3)
        self.assertIn("no1_hermes_seed.py", json.loads(o)["error"])

    def clearing(self, start, status="idle"):
        """A clear through the real session_restart: the tab closed and
        seat-start run, `start` standing in for the second (its exit
        status), an agent on duty until the close. hermes_switch must not
        be reached from this process: the start's own runs in seat-start.
        Returns (exit, answer, the commands run)."""
        up, calls = [True], []

        def run(argv, **kw):
            calls.append(argv[2:])
            code = start(E.load(E.NO1)["hermes_title"])
            up[0] = code == 0
            return subprocess.CompletedProcess(argv, code, json.dumps({"error": "no room"}) if code else "{}", "")

        def closed(name):
            calls.append(["close"])
            up[0] = False
        with mock.patch.object(E, "agent_info", lambda n: {"agent_status": status} if up[0] else None), \
                mock.patch.object(E, "seat_close", closed), mock.patch.object(E.subprocess, "run", run), \
                mock.patch.object(E, "hermes_switch", lambda n: self.fail("a clear went through hermes_switch")):
            code, res = E.clear_session(E.NO1, "handover")
        return code, res, calls

    def test_clear_is_a_new_named_session(self):
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one",
                       "task": "slice 2", "model": "opus"})

        def start(title):  # the start's own: Hermes makes the titled session
            self.assertFalse(H.is_sid(E.load(E.NO1)["session"]), "no session recorded until it is made")
            self.session(SID2, title=title, at=T0 + 50, rows=[])
            E.hermes_follow(E.NO1, title, wait=0)
            return 0

        code, res, calls = self.clearing(start)
        self.assertEqual((code, res["session"], res["cleared"]), (0, SID2, True))
        self.assertEqual(calls, [["close"], ["seat-start", E.NO1]])
        st = E.load(E.NO1)
        self.assertTrue(st["hermes_title"].startswith("number-one-2"), st["hermes_title"])
        self.assertEqual(st["session"], SID2)
        self.assertEqual(st["model"], "opus")
        self.assertEqual(st["past"][-1], dict(st["past"][-1], name="handover", session=SID))
        self.assertNotIn("task", st)
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "working"}):
            self.assertEqual(E.clear_session(E.NO1, "x")[0], 3)

    def test_a_model_restart_stays_in_place(self):
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID})
        with mock.patch.object(E, "hermes_switch", return_value="") as sw, \
                mock.patch.object(E, "session_restart", side_effect=AssertionError("restarted")):
            self.assertEqual(E.model_restart(E.NO1), "")
        sw.assert_called_once_with(E.NO1)

    def assert_as_before(self, st):
        self.assertEqual((st["session"], st["hermes_title"], st["task"]), (SID, "number-one", "slice 2"))
        self.assertNotIn("past", st)
        self.assertTrue(E.hermes_ours(st, SID), "the running session's hooks still count")

    def test_a_clear_that_sees_no_session_says_so(self):
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one",
                       "task": "slice 2"})
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "idle"}), \
                mock.patch.object(E, "session_restart", return_value=""), \
                mock.patch.object(E, "seat_reopen", return_value="") as again:
            code, res = E.clear_session(E.NO1, "handover")
        self.assertEqual((code, res["cleared"], res["session"]), (1, False, SID))
        self.assertIn("no session titled", res["error"])
        again.assert_called_once_with(E.NO1)
        self.assert_as_before(E.load(E.NO1))

    def test_a_failed_start_resumes_the_old_session(self):
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one",
                       "task": "slice 2"})
        titles = []

        def start(title):  # the new title refused; the old one resumes
            titles.append(title)
            return 0 if title == "number-one" else 1

        code, res, calls = self.clearing(start)
        self.assertEqual((code, res["cleared"], res["error"]), (1, False, "not cleared: no room"))
        self.assertEqual(titles[1:], ["number-one"])
        self.assertEqual(calls.count(["seat-start", E.NO1]), 2)
        self.assert_as_before(E.load(E.NO1))

        code, res, _ = self.clearing(lambda title: 1)
        self.assertIn("did not start again: no room", res["error"])
        self.assert_as_before(E.load(E.NO1))

    def test_a_clear_refused_at_the_restart_touches_nothing(self):
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one",
                       "task": "slice 2"})
        # idle at the clear's check, a turn begun by the restart's
        seen = iter([{"agent_status": "idle"}] * 2 + [{"agent_status": "working"}])
        with mock.patch.object(E, "agent_info", lambda n: next(seen)), \
                mock.patch.object(E, "seat_close", side_effect=AssertionError("closed")), \
                mock.patch.object(E, "seat_reopen", side_effect=AssertionError("started")):
            code, res = E.clear_session(E.NO1, "handover")
        self.assertEqual((code, res["error"]), (1, "not cleared: not idle"))
        self.assert_as_before(E.load(E.NO1))


class Screen(Scratch):
    def test_input_box(self):
        lines = [" ─ ready │ fable high │ 44.9k/1M", " no1 ❯ [No.1] carry on"]
        self.assertEqual(E.hermes_box(lines), "[No.1] carry on")
        self.assertEqual(E.hermes_box([" no1 ❯"]), "")
        self.assertEqual(E.hermes_box(["nothing here"]), "")

    def test_a_bare_relaunch_is_seen(self):
        py = os.path.join(E.HOME, ".hermes/tools/python/bin/python3")
        ours = [py, H.HERMES_BIN, *H.argv("fable", "number-one")]
        with mock.patch.object(E, "claude_argv", return_value=ours):
            self.assertFalse(E.launched_bare({"pane_id": "p"}))
        with mock.patch.object(E, "claude_argv", return_value=[py, H.HERMES_BIN, "--resume", SID]):
            self.assertTrue(E.launched_bare({"pane_id": "p"}), "herdr's restore: the default profile")
        # the launcher as 0.22.6 runs it: python3 -I -c <bootstrap naming hermes_cli.main> ARGS
        boot = "import os\nfrom hermes_cli.main import main\nsys.exit(main())\n"
        live = [py, "-I", "-c", boot, *H.argv("fable", "number-one")]
        self.assertTrue(E.is_hermes(live) and E.is_hermes([a.encode() for a in live]))
        self.assertFalse(E.is_hermes(["/usr/bin/claude", "--resume", SID]) or E.is_hermes(["bash"]))
        with mock.patch.object(E, "claude_argv", return_value=live):
            self.assertFalse(E.launched_bare({"pane_id": "p"}))


class Harness(Scratch):
    def prepare(self, name, persona):
        with mock.patch.object(E, "ensure_worktree"), mock.patch.object(E, "preview", return_value=""):
            return run_verb(E.prepare, name, json.dumps(persona))

    def test_number_one_s_alone(self):
        self.assertEqual(self.prepare(E.NO1, {"harness": "hermes"})[0], 0)
        self.assertEqual(E.harness_of(E.load(E.NO1)), "hermes")
        self.assertEqual(self.prepare(E.NO1, {"harness": "agy"})[0], 2)
        self.assertEqual(self.prepare("zed", {"harness": "hermes"})[0], 2)

    def test_switching_keeps_the_claude_conversation(self):
        claude = "32ff08a1-2ea1-4864-bd70-1c3df62b9fcf"
        E.save(E.NO1, {"name": E.NO1, "session": claude})
        with mock.patch.object(E, "transcript", lambda s: "/t" if s == claude else None):
            self.prepare(E.NO1, {"harness": "hermes"})
        st = E.load(E.NO1)
        self.assertEqual(st["past"][-1]["session"], claude)
        self.assertNotEqual(st["session"], claude)

    def test_model_takes_the_plugin_s_names(self):
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID})
        with mock.patch.object(E, "agent_info", return_value=None):
            self.assertEqual(run_verb(E.cmd_model, E.NO1, "gemini-4-argon")[0], 2)
            code, o = run_verb(E.cmd_model, E.NO1, "opus")
        self.assertEqual((code, json.loads(o)["model"]), (0, "opus"))

    def test_switch_cmds_only_what_differs(self):
        self.assertEqual(H.alias("claude-opus-5-5[1m]"), "opus")
        self.assertEqual(H.alias("claude-fable-5-1"), "fable")
        self.assertEqual(H.alias("gpt-9"), "")
        self.assertEqual(H.switch_cmds("high", "xhigh"), ["/reasoning high"])
        self.assertEqual(H.switch_cmds("xhigh", "xhigh"), [])
        # a word outside the list is never typed, and the model never is
        self.assertEqual(H.switch_cmds("high; rm", "low"), [])
        self.assertNotIn("/model", json.dumps(H.switch_cmds("max", None)))

    def test_gateway_argv_only_what_the_script_takes(self):
        a = H.gateway_argv("model", SID, "fable")
        self.assertEqual(a[1:5], ["--run-module", "cProfile", "-o", os.devnull])
        self.assertEqual(a[-3:], ["model", SID, "fable"])
        self.assertTrue(a[5].endswith("scripts/hermes_gateway.py") and os.path.isfile(a[5]))
        self.assertIsNone(H.gateway_argv("model", SID, "--fable"))
        self.assertIsNone(H.gateway_argv("model", "-rf", "fable"))
        self.assertEqual(H.gateway_argv("answer", SID)[-2:], ["answer", SID])
        self.assertIsNone(H.gateway_argv("rm", SID))

    def test_runs_reads_the_gateway_s_claude_children(self):
        proc = os.path.join(self.tmp, "proc")

        def child(pid, ppid, args, comm="claude"):
            os.makedirs(os.path.join(proc, str(pid)))
            with open(os.path.join(proc, str(pid), "stat"), "w") as f:
                f.write(f"{pid} ({comm} x) S {ppid} 1 1")
            with open(os.path.join(proc, str(pid), "cmdline"), "wb") as f:
                f.write(b"\0".join(a.encode() for a in args) + b"\0")
        child(11, 7, ["/usr/bin/claude", "-p", "--model", "claude-fable-5-1[1m]", "--input-format", "x",
                      "--effort", "xhigh"])
        child(12, 7, ["/usr/bin/python3", "inert_mcp.py"])
        child(13, 8, ["/usr/bin/claude", "-p", "--model", "claude-opus-5-5[1m]"])  # another parent
        child(14, 7, ["/usr/bin/claude", "--resume", "x"])  # no -p: no model call
        os.makedirs(os.path.join(proc, "self"))
        self.assertEqual(H.runs(7, proc), [{"pid": 11, "model": "claude-fable-5-1[1m]", "effort": "xhigh"}])
        self.assertEqual(H.flag(["--effort=low"], "--effort"), "low")
        self.assertEqual(H.runs(7, os.path.join(self.tmp, "none")), [])

    def agent_log(self, *lines):
        os.makedirs(os.path.join(self.tmp, "logs"), exist_ok=True)
        with open(os.path.join(self.tmp, "logs", "agent.log"), "w") as f:
            f.write("\n".join(lines) + "\n")

    TURN = "07:34:41 INFO [{s}] agent.turn_context: conversation turn: session={s} model={m} provider=x platform=cli"
    REFUSED = "07:34:46 ERROR agent.chat_completion_helpers: Streaming failed: status 429: You've reached your Fable limit. Switch to another model"
    FELL = "07:34:46 INFO [{s}] agent.chat_completion_helpers: Fallback activated: {m} → opus (x)"

    def test_last_turn_reads_who_answered(self):
        m = "claude-fable-5-1[1m]"
        self.agent_log(self.TURN.format(s=SID, m=m), self.REFUSED, self.FELL.format(s=SID, m=m))
        self.assertEqual(H.last_turn(SID, self.tmp),
                         {"model": m, "fell_to": "opus", "why": "You've reached your Fable limit"})
        # a later turn that held starts clean; another session's are not it
        self.agent_log(self.TURN.format(s=SID, m=m), self.REFUSED, self.FELL.format(s=SID, m=m),
                       self.TURN.format(s=SID, m=m), self.TURN.format(s="local-other", m="sonnet"),
                       self.REFUSED, self.FELL.format(s="local-other", m="sonnet"))
        self.assertEqual(H.last_turn(SID, self.tmp), {"model": m, "fell_to": "", "why": ""})
        self.assertIsNone(H.last_turn("local-none", self.tmp))
        self.assertIsNone(H.last_turn(SID, os.path.join(self.tmp, "gone")))

    def test_model_fields_say_who_answered(self):
        st = {"name": E.NO1, "harness": "hermes", "session": SID, "model": "fable"}
        with mock.patch.object(H, "last_turn", return_value=None), \
                mock.patch.object(H, "session", return_value={"model": "claude-opus-5-5[1m]"}):
            f = E.model_fields(E.NO1, st)
            self.assertEqual((f["model"], f["model_asked"], f["efforts"]), ("opus", "fable", list(H.EFFORTS)))
        # the turn started on fable and fell to opus: opus answered, and why is said
        fell = {"model": "claude-fable-5-1[1m]", "fell_to": "opus", "why": "You've reached your Fable limit"}
        with mock.patch.object(H, "last_turn", return_value=fell):
            f = E.model_fields(E.NO1, st)
        self.assertEqual((f["model"], f["model_fallback"], f["model_why"]), ("opus", "opus", fell["why"]))
        with mock.patch.object(H, "last_turn", return_value=dict(fell, fell_to="", why="")):
            f = E.model_fields(E.NO1, st)
        self.assertEqual((f["model"], f["model_fallback"]), ("fable", ""))

    def test_the_model_is_committed_through_the_gateway(self):
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "model": "fable",
                       "effort_set": "high", "effort_sid": SID})
        calls, typed = [], []
        answer = {"ok": True, "status": "", "model": "claude-fable-5-1[1m]", "revision": 46}

        def gateway(argv, **kw):
            calls.append((argv, kw.get("env", {}).get("HERMES_HOME")))
            return subprocess.CompletedProcess(argv, 0, json.dumps(answer) + "\n", "")
        idle = {"agent_status": "done"}
        with mock.patch.object(E, "agent_info", return_value=idle), \
                mock.patch.object(E.subprocess, "run", side_effect=gateway), \
                mock.patch.object(E, "spawn") as spawn, \
                mock.patch.object(E, "herdr", side_effect=lambda *a, **k: (typed.append(a), ("", ""))[1]), \
                mock.patch.object(E, "submit_if_left"), mock.patch.object(E, "screen_shows", return_value=True):
            self.assertEqual(E.hermes_switch(E.NO1), "")
            self.assertEqual(calls[0][0][-3:], ["model", SID, "fable"])
            self.assertEqual(calls[0][1], H.HERMES_HOME)
            spawn.assert_called_once_with("model-check", E.NO1)
            st = E.load(E.NO1)
            self.assertEqual((st["model_set"], st["model_sid"]), ("fable", SID))
            # never /model typed; the level given again after the commit
            self.assertFalse([a for a in typed if "/model" in " ".join(map(str, a))])
            self.assertIn(("agent", "prompt", E.agent(E.NO1), "/reasoning " + E.NO1_EFFORT), typed)
            self.assertEqual(st["effort_set"], E.NO1_EFFORT)
            # committed once per session: a second switch does not call the gateway
            calls.clear()
            self.assertEqual(E.hermes_switch(E.NO1), "")
            self.assertEqual(calls, [])
            # a turn holding it is "not idle" (the turn's end retries); a refusal is said
            st = E.load(E.NO1)
            st["model"] = "opus"
            E.save(E.NO1, st)
            answer = {"ok": False, "error": "busy"}
            self.assertEqual(E.hermes_switch(E.NO1), "not idle")
            answer = {"ok": False, "error": "model_resolution_failed"}
            self.assertIn("refused", E.hermes_switch(E.NO1))
            self.assertEqual(E.load(E.NO1)["model_set"], "fable")

    def model_check(self, turn):
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "model": "fable"})
        old = {"pid": 5, "model": "claude-opus-5-5[1m]", "effort": "xhigh"}
        seq = [[old], [old], [old, {"pid": 9, "model": "claude-fable-5-1[1m]", "effort": "xhigh"}]]
        told = []
        with mock.patch.object(E, "gateway_pid", return_value=7), \
                mock.patch.object(H, "runs", side_effect=lambda gw: seq.pop(0) if len(seq) > 1 else seq[0]), \
                mock.patch.object(H, "last_turn", return_value=turn), \
                mock.patch.object(E.time, "sleep"), mock.patch.object(E, "no1_send", side_effect=told.append):
            code, o = run_verb(E.cmd_model_check, E.NO1, "60")
        return code, json.loads(o), told

    def test_model_check_a_run_on_fable_is_not_a_turn_on_it(self):
        # 11-05: the argv said fable, the Fable limit refused it, opus answered
        fell = {"model": "claude-fable-5-1[1m]", "fell_to": "opus", "why": "You've reached your Fable limit"}
        code, r, told = self.model_check(fell)
        self.assertEqual((code, r["argv"], r["taken"], r["fell_to"]), (0, "claude-fable-5-1[1m]", False, "opus"))
        self.assertEqual(len(told), 1)
        self.assertIn("ran on opus: You've reached your Fable limit", told[0])

    def test_model_check_a_turn_that_held(self):
        code, r, told = self.model_check({"model": "claude-fable-5-1[1m]", "fell_to": "", "why": ""})
        self.assertEqual((code, r["taken"], told), (0, True, []))

    def test_effort_takes_hermes_levels_and_switches_in_place(self):
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID})
        typed = []
        idle = {"agent_status": "done"}
        with mock.patch.object(E, "agent_info", return_value=idle), \
                mock.patch.object(E, "herdr", side_effect=lambda *a, **k: (typed.append(a), ("", ""))[1]), \
                mock.patch.object(E, "submit_if_left"), mock.patch.object(E, "seat_close") as close, \
                mock.patch.object(H, "session", return_value={"model": "claude-fable-5-1"}), \
                mock.patch.object(E, "hermes_commit_model", return_value=""), \
                mock.patch.object(E, "screen_shows", return_value=True):
            self.assertEqual(run_verb(E.cmd_effort, E.NO1, "ultra")[0], 2)
            code, o = run_verb(E.cmd_effort, E.NO1, "max")
        self.assertEqual((code, json.loads(o).get("applied")), (0, True))
        self.assertIn(("agent", "prompt", E.agent(E.NO1), "/reasoning max"), typed)
        close.assert_not_called()  # never a restart
        st = E.load(E.NO1)
        self.assertEqual((st["effort_set"], st["effort_sid"]), ("max", SID))
        # mid-turn: recorded, nothing typed until the turn's end
        typed.clear()
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "working"}), \
                mock.patch.object(E, "herdr", side_effect=lambda *a, **k: (typed.append(a), ("", ""))[1]):
            code, o = run_verb(E.cmd_effort, E.NO1, "low")
        self.assertEqual((json.loads(o)["pending"], typed), (True, []))


class Ask(unittest.TestCase):
    """`ask_of`, the gateway's open question read as the poll's `ask`
    (no1-questions-in-chat, AC-1): the scratch Hermes's snapshots, and
    nothing for a shape it does not know (the page then falls back to the
    screen's card)."""

    def snap(self, kind):
        return fixture(os.path.join(TESTDATA, "resume-" + kind + ".json"))

    def test_the_fixtures_read_as_the_page_s_asks(self):
        asks = fixture(ASKS)["asks"]
        for kind in ("clarify", "approval"):
            self.assertEqual(G.ask_of(self.snap(kind)), asks[kind], kind)

    def test_a_locked_answer_marks_its_question_done(self):
        s = self.snap("clarify")
        s["open_requests"][0]["params"]["answers"] = {"q0": "main"}
        done = [q["done"] for q in G.ask_of(s)["questions"]]
        self.assertEqual(done, [True, False, False])

    def test_an_unknown_shape_is_no_ask(self):
        s = self.snap("clarify")
        del s["open_requests"][0]["params"]["questions"][1]["qid"]
        self.assertIsNone(G.ask_of(s), "a missing qid")
        s = self.snap("clarify")
        s["open_requests"][0]["params"]["questions"] = {"q0": "?"}
        self.assertIsNone(G.ask_of(s), "questions not a list")
        s = self.snap("clarify")
        s["open_requests"][0]["method"] = "elicit"
        self.assertIsNone(G.ask_of(s), "an unknown method")
        s = self.snap("approval")
        del s["prompts"][0]["execution_generation"]
        self.assertIsNone(G.ask_of(s), "an approval with no generation")
        s = self.snap("approval")
        s["prompts"][0]["kind"] = "secret"
        self.assertIsNone(G.ask_of(s), "an unknown prompt")
        self.assertIsNone(G.ask_of({"prompts": [], "open_requests": []}), "nothing open")
        self.assertIsNone(G.ask_of({}), "an old gateway")

    def test_always_is_never_offered(self):
        s = self.snap("approval")
        s["prompts"][0]["choices"] = ["always", "deny"]
        self.assertEqual(G.ask_of(s)["choices"], ["deny"])
        s["prompts"][0]["choices"] = ["allow_once"]
        self.assertIsNone(G.ask_of(s), "no choice it knows: the screen's card, never a dead one")


class PollAsk(Scratch):
    """The poll's `ask` (no1-questions-in-chat, AC-1): Number One in
    Hermes, blocked, asks the gateway (stood in: never a live one) and
    keeps its answer 15 s; anything else, or any failure, is the screen
    alone."""

    SCREEN = "Which branch takes the fix?\n  1. main"

    def setUp(self):
        super().setUp()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID})
        self.gw, self.answer = [], {"ok": True, "ask": fixture(ASKS)["asks"]["clarify"]}

    def run_(self, argv, **kw):
        if argv[0] == E.HERDR:
            return subprocess.CompletedProcess(argv, 0, self.SCREEN + "\n", "")
        self.assertIn(H.GATEWAY_SCRIPT, argv, "only herdr and the gateway are run")
        self.gw.append(argv)
        if isinstance(self.answer, Exception):
            raise self.answer
        out = self.answer if isinstance(self.answer, str) else json.dumps(self.answer)
        return subprocess.CompletedProcess(argv, 0, out + "\n", "")

    def poll(self, name=E.NO1, status="blocked"):
        with mock.patch.object(E, "agent_info", return_value={"agent_status": status}), \
                mock.patch.object(E, "run", side_effect=self.run_), \
                mock.patch.object(E, "git_info", return_value={}):
            return json.loads(run_verb(E.cmd_poll, name)[1])

    def keep(self):
        return os.path.join(self.state, "no1-ask.json")

    def test_blocked_on_a_clarify_carries_the_ask(self):
        r = self.poll()
        self.assertEqual(r["ask"], fixture(ASKS)["asks"]["clarify"])
        self.assertEqual(r["screen"], self.SCREEN)
        self.assertEqual(self.gw[0][-2:], ["show", SID])

    def test_a_failure_is_no_ask_and_the_screen_as_today(self):
        for answer in ({"ok": False, "error": "no gateway"}, {"ok": True, "ask": "?"}, "junk",
                       OSError("gone"), subprocess.TimeoutExpired("x", 120)):
            self.answer = answer
            if os.path.exists(self.keep()):
                os.remove(self.keep())
            r = self.poll()
            self.assertNotIn("ask", r, answer)
            self.assertEqual(r["screen"], self.SCREEN)

    def test_claude_code_never_runs_it(self):
        E.save(E.NO1, {"name": E.NO1, "session": SID})
        E.save("tester", {"name": "tester", "session": SID})
        for name in (E.NO1, "tester"):
            self.assertNotIn("ask", self.poll(name))
        self.assertEqual(self.gw, [])

    def test_kept_fifteen_seconds_and_taken_away_when_not_blocked(self):
        self.poll()
        self.assertEqual(self.poll()["ask"]["id"], "srq-0a1b2c3d4e5f")
        self.assertEqual(len(self.gw), 1, "a second poll within 15 s runs it once")
        k = fixture(self.keep())
        k["at"] -= 16
        with open(self.keep(), "w") as f:
            json.dump(k, f)
        self.poll()
        self.assertEqual(len(self.gw), 2)
        # another session's keep is not this one's
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID2})
        self.poll()
        self.assertEqual(self.gw[-1][-1], SID2)
        self.assertNotIn("ask", self.poll(status="working"))
        self.assertFalse(os.path.exists(self.keep()))
        self.assertEqual(len(self.gw), 3)

    def test_the_show_has_a_short_timeout(self):
        seen = []
        with mock.patch.object(E, "run", side_effect=lambda a, **kw: seen.append(kw["timeout"]) or self.run_(a)):
            E.ask_fields(E.NO1, E.load(E.NO1), {"agent_status": "blocked"})
        self.assertEqual(seen, [5], "a hung gateway never stalls a blocked poll")

    # engineer.py's `answer` (AC-3): the body whole to the gateway's answer
    # op, its outcome as the exit code, the ask's keep gone; anyone but
    # Number One in Hermes refused with nothing run.
    BODY = '{"kind": "clarify", "id": "srq-0a1b2c3d4e5f", "qid": "q0", "answer": "a new branch"}'

    def answer_(self, name=E.NO1):
        self.stdin = []
        run_ = self.run_
        with mock.patch.object(E, "run", side_effect=lambda a, **kw: self.stdin.append(kw["inp"]) or run_(a)):
            code, text = run_verb(E.cmd_answer, name, stdin=self.BODY)
        return code, json.loads(text)

    def test_the_body_whole_and_the_exit_codes(self):
        for answer, code in (({"ok": True, "status": "ok"}, 0), ({"ok": False, "error": "already answered"}, 3),
                             ({"ok": False, "error": "no gateway"}, 1), ("junk", 1)):
            self.answer = answer
            self.assertEqual(self.answer_()[0], code, answer)
        self.assertEqual(self.stdin[-1], self.BODY)
        self.assertEqual(self.gw[-1][-2:], ["answer", SID])
        with mock.patch.object(E, "run", return_value=subprocess.CompletedProcess([], 2, "", "never always")):
            self.assertEqual(run_verb(E.cmd_answer, E.NO1, stdin="{}")[0], 2, "the script's refusal is bad")

    def test_the_keep_taken_away(self):
        self.poll()
        self.answer = {"ok": True, "status": "ok"}
        self.answer_()
        self.poll()
        self.assertEqual(len(self.gw), 3, "the poll after an answer asks the gateway again")

    def test_an_answer_during_a_show_is_never_overwritten(self):
        real = E.hermes_gateway

        def show(op, sid, **kw):
            if op == "show":
                self.answer_()  # the answer's POST lands while the poll's show runs
            return real(op, sid, **kw)
        with mock.patch.object(E, "hermes_gateway", side_effect=show):
            self.poll()
        self.poll()
        self.assertEqual(len(self.gw), 3, "the show that began before the answer is not kept")

    def test_a_show_begun_while_the_answer_runs_is_not_kept(self):
        real = E.hermes_gateway

        def answer(op, sid, **kw):
            if op == "answer":
                self.poll()  # a poll after the first cut, before Hermes took the answer
            return real(op, sid, **kw)
        with mock.patch.object(E, "hermes_gateway", side_effect=answer):
            self.answer_()
        self.poll()
        self.assertEqual(len(self.gw), 3, "the show begun mid-answer is not kept")

    def test_a_gateway_dead_before_its_line_says_why(self):
        with mock.patch.object(E, "run", return_value=subprocess.CompletedProcess([], 1, "", "ImportError: tui_gateway\n")):
            self.assertEqual(E.hermes_gateway("show", SID), {"ok": False, "error": "ImportError: tui_gateway"})

    def test_anyone_else_refused_with_nothing_run(self):
        E.save("tester", {"name": "tester", "harness": "hermes", "session": SID})
        E.save(E.NO1, {"name": E.NO1, "session": SID})
        for name in ("tester", E.NO1):
            self.assertEqual(self.answer_(name)[0], 2)
        self.assertEqual(self.gw, [])


class Answer(unittest.TestCase):
    """hermes_gateway.py's `answer` (no1-questions-in-chat, AC-3) against
    a stand-in client recording every call (`attach` patched: never a live
    gateway): one resume, then exactly the request the scratch Hermes took
    (replies.json's `sent`); a bad answer refused before attach."""

    R = fixture(os.path.join(TESTDATA, "replies.json"))
    SID = R["sent"]["approval.respond"][0]["session_id"]

    def gateway(self, replies):
        calls, test = [], self

        class Client:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *a):
                return False

            async def rpc(self, method, **params):
                calls.append((method, params))
                got = {"status": "resumed"} if method == "session.resume" else replies.pop(0)
                if "error" in got:
                    raise ValueError(got["error"])  # the client's GatewayRPCError: its str the reason
                return got

        async def attach(home):
            test.assertNotEqual(str(home), os.path.expanduser("~/.hermes/profiles/no1"))
            return Client()
        return calls, attach

    def answer(self, body, replies=(), sid=None):
        calls, attach = self.gateway(list(replies))
        out = io.StringIO()
        with mock.patch.object(G, "attach", side_effect=attach) as a, \
                mock.patch.dict(os.environ, {"HERMES_HOME": "/nonexistent/hermes-test"}), \
                mock.patch.object(sys, "stdin", io.StringIO(body if isinstance(body, str) else json.dumps(body))), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()) as err:
            code = G.main(["answer", sid or self.SID])
        return code, (json.loads(out.getvalue()) if out.getvalue() else None), calls, a.called, err.getvalue()

    def test_each_answer_is_one_resume_and_its_request(self):
        for method, sent in self.R["sent"].items():
            for req, got in zip(sent, self.R["got"][method]):
                if method == "clarify.lock":
                    body = {"kind": "clarify", "id": req["request_id"], "qid": req["question_id"],
                            "answer": req["answer"]}
                else:
                    body = {"kind": "approval", "id": req["prompt_id"], "gen": req["execution_generation"],
                            "choice": req["choice"]}
                code, r, calls, _, _ = self.answer(body, [got])
                self.assertEqual((code, r["ok"]), (0, True), body)
                self.assertEqual(calls, [("session.resume", {"session_id": self.SID}), (method, req)])

    def test_a_stale_question_is_said_never_resent(self):
        for method, got in (("clarify.lock", self.R["stale"]["clarify.lock"]),
                            ("approval.respond", self.R["stale"]["approval.respond"]),
                            ("clarify.lock", {"status": "already_resolved"})):
            body = ({"kind": "clarify", "id": "srq-0a1b2c3d4e5f", "qid": "q0", "answer": "main"}
                    if method == "clarify.lock" else
                    {"kind": "approval", "id": "5f4e3d2c1b0a49388776655443322110", "gen": 1, "choice": "once"})
            code, r, calls, _, _ = self.answer(body, [got])
            self.assertEqual(r, {"ok": False, "error": "already answered"}, got)
            self.assertEqual([c[0] for c in calls], ["session.resume", method], "sent once")

    def test_refused_before_attach(self):
        ok = {"kind": "approval", "id": "5f4e3d2c1b0a49388776655443322110", "gen": 1, "choice": "deny"}
        lock = {"kind": "clarify", "id": "srq-0a1b2c3d4e5f", "qid": "q0", "answer": "main"}
        for bad in (dict(ok, choice="always"), dict(ok, choice="allow"), dict(ok, gen="1"), dict(ok, gen=True),
                    dict(ok, kind="secret"), dict(ok, id="../x"), dict(lock, qid="q 0"), dict(lock, qid=None),
                    dict(lock, id=""), dict(lock, answer=3), dict(lock, answer=["a", 1]), "junk", [], ""):
            code, r, calls, attached, err = self.answer(bad)
            self.assertEqual((code, r, calls, attached), (2, None, [], False), bad)
        self.assertIn("never always", err)
        self.assertEqual(self.answer(lock, sid="bad id")[0], 2)


if __name__ == "__main__":
    unittest.main()
