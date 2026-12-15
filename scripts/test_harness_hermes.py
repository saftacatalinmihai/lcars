#!/usr/bin/env python3
"""Unit tests for Number One in Hermes (scripts/harness_hermes.py and its
use in engineer.py; docs/design/hermes-harness.md, slice 2): the argv a
start builds, the hooks the seed writes, the API server's client
(no1-hermes-api: a say, a session made, the mirror from .../messages read
as Claude Code's transcript, the ask and the answer, a crash's run
settled, the key kept to the client) against a stand-in API playing
recordings (testdata/hermes/api-*.json) or a scratch state.db's rows
(and state.db itself where it is still read: a streamed reply, the
researchers),
the hook verb's turn plumbing, the served model and a fallback's words
it records and says once, the compressions it counts (and what it leaves
alone: another session, the shadow day), the model and effort riding the
next say, a
clear into a new named session, a say and the flusher through the API
(and nobody else reaching it), a bare relaunch, and the harness recorded
at a start. Nothing is launched: herdr, the seat and the
API are stood in, and state.db is a scratch one with the columns read.

    python3 scripts/test_harness_hermes.py
"""

import contextlib
import glob
import io
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testguard  # noqa: E402,F401 - no test reaches the live journal
import engineer as E  # noqa: E402
import harness_hermes as H  # noqa: E402

SID = "local-5684aa"
SID2 = "local-77bbcc"
GW = "20261103_telegram_1"
SUB = "20261104_132934_80af28"
T0 = 1793709845.0
TESTDATA = os.path.join(HERE, "testdata", "hermes")
ASKS = os.path.join(HERE, "..", "lcars-ui", "test", "hermes_asks.json")
# the bearer in every recording and scratch .env: a placeholder, never a real key
KEY = "test-key-0123456789abcdef"
AID = "api_1796728895_0a1b2c3d"
RUN = "run_bf9901a2b3c4"


def fixture(path):
    with open(path) as f:
        return json.load(f)


def api_fixture(name):
    return fixture(os.path.join(TESTDATA, "api-" + name + ".json"))


class StandIn:
    """Hermes's API server stood in for on loopback ($LCARS_HERMES_API): a
    route's answers played in order, the last repeated (`play`); else a
    session and its rows read from a scratch state.db as the API gives them
    (a row's tool calls a list, newest first); else a 404. Every request
    kept in `seen` ({method, path, auth, key, body}); `drop` connections cut
    before any answer."""

    def __init__(self, db=None):
        self.db, self.plays, self.seen, self.drop = db, {}, [], 0
        stand = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b""
                stand.seen.append({"method": self.command, "path": self.path,
                                   "body": json.loads(raw) if raw else None,
                                   "auth": self.headers.get("Authorization"),
                                   "key": self.headers.get("Idempotency-Key")})
                if stand.drop:
                    stand.drop -= 1
                    self.close_connection = True
                    return
                status, obj = stand.answer(self.command, self.path)
                out = obj.encode() if isinstance(obj, str) else json.dumps(obj).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)
            do_POST = do_PATCH = do_GET

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.srv.serve_forever, args=(0.05,), daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def stop(self):
        self.srv.shutdown()
        self.srv.server_close()

    def play(self, method, path, *answers):
        self.plays[(method, path)] = list(answers)

    def answer(self, method, path):
        q = self.plays.get((method, path.split("?")[0]))
        if q:
            return q.pop(0) if len(q) > 1 else q[0]
        m = re.match(r"^/api/sessions/([^/?]+)(/messages)?", path)
        if method == "GET" and m and self.db:
            return self.from_db(m.group(1), m.group(2))
        return 404, {"error": {"message": "not found", "code": "not_found"}}

    def from_db(self, sid, messages):
        c = sqlite3.connect(self.db)
        c.row_factory = sqlite3.Row
        try:
            s = c.execute("SELECT id, source, title, model FROM sessions WHERE id = ?", (sid,)).fetchone()
            rows = [dict(r) for r in c.execute("SELECT * FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT 500",
                                               (sid,))] if s and messages else []
        finally:
            c.close()
        if not s:
            return 404, {"error": {"message": "Session not found", "code": "session_not_found"}}
        if not messages:
            return 200, {"object": "hermes.session", "session": dict(s)}
        for r in rows:
            r.update(tool_calls=json.loads(r["tool_calls"]) if r["tool_calls"] else None, display_kind=None)
        return 200, {"object": "list", "session_id": sid, "data": rows}


def dead_url():
    """A loopback port nothing listens on: a refused connection."""
    with socket.socket() as so:
        so.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{so.getsockname()[1]}"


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
                parent_session_id TEXT, started_at REAL, ended_at REAL);
            CREATE UNIQUE INDEX t ON sessions(title) WHERE title IS NOT NULL;
            CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, role TEXT,
                content TEXT, tool_calls TEXT, timestamp REAL, finish_reason TEXT);""")
        with open(os.path.join(self.home, ".env"), "w") as f:
            f.write(f"API_SERVER_ENABLED=true\nAPI_SERVER_HOST=127.0.0.1\nAPI_SERVER_KEY={KEY}\n")
        self.api = StandIn(os.path.join(self.home, "state.db"))
        self.patches = [mock.patch.object(H, "HERMES_HOME", self.home), mock.patch.object(E, "STATE", self.state),
                        mock.patch.object(E, "ROOT", os.path.join(self.tmp, "eng")),
                        mock.patch.dict(os.environ, {"LCARS_ENG_SPAWN": "0", "LCARS_HERMES_API": self.api.url})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.api.stop()
        self.db.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def session(self, sid=SID, title="number-one", model="fable", parent=None, at=T0, rows=ROWS, source="local"):
        self.db.execute("INSERT INTO sessions (id, source, title, model, parent_session_id, started_at) "
                        "VALUES (?, ?, ?, ?, ?, ?)", (sid, source, title, model, parent, at))
        self.add(sid, rows)

    def subagent(self, sid, parent=SID, at=T0 + 200, rows=(("assistant", '{"status": "done", "summary": "x"}', None),)):
        self.session(sid, title=f"Subagent: Research {sid[-6:]}", parent=parent, at=at, rows=list(rows),
                     source="subagent")

    def add(self, sid, rows):
        for i, (role, text, calls) in enumerate(rows):
            self.db.execute("INSERT INTO messages (session_id, role, content, tool_calls, timestamp) VALUES "
                            "(?, ?, ?, ?, ?)", (sid, role, text, json.dumps(calls) if calls else None, T0 + i))
        self.db.commit()


class Argv(Scratch):
    def test_an_api_session_resumed(self):
        # the TUI attached to the session the API made; the says carry the model
        a = H.argv(AID)
        self.assertEqual(a, ["-p", "no1", "chat", "--tui", "--resume", AID])
        # --reasoning: refused by the TUI (hermes 0.22.6), the profile's effort instead
        for gone in ("--continue", "-m", "--session-id", "--settings", "--reasoning"):
            self.assertNotIn(gone, a)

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

    def test_kept_when_the_api_is_down(self):
        self.session()
        p = E.transcript(SID)
        size = os.path.getsize(p)
        self.add(SID, [("assistant", "Later.", None)])
        with mock.patch.dict(os.environ, {"LCARS_HERMES_API": dead_url()}):
            self.assertEqual(E.transcript(SID), p)
        with mock.patch.object(H, "HERMES_HOME", os.path.join(self.tmp, "gone")):  # no key
            self.assertEqual(E.transcript(SID), p)
        self.api.play("GET", f"/api/sessions/{SID}/messages", (503, {}))
        self.assertEqual(E.transcript(SID), p)
        self.api.play("GET", f"/api/sessions/{SID}/messages", (200, "<html>not json"))
        self.assertEqual(E.transcript(SID), p)
        self.assertEqual(os.path.getsize(p), size, "the mirror as it was")

    def test_last_words_and_model(self):
        self.session()
        self.assertEqual(E.last_words("number-one") if E.save("number-one", {"session": SID}) is None else "",
                         "Report: all three ran; the env file was refused.")
        self.assertEqual(E.model_used({"harness": "hermes", "session": SID}), "", "no turn ended yet")
        self.assertEqual(E.model_used({"harness": "hermes", "session": SID, "model_seen": "opus"}), "opus",
                         "the hook's: a fallback's turn")
        self.assertEqual(E.context_tokens(E.transcript(SID)), 0, "no usage per message in state.db")
        self.assertEqual(E.ctx_of({"harness": "hermes", "session": SID}), 0, "no call recorded yet")
        f = E.model_fields(E.NO1, {"harness": "hermes", "session": SID, "model_seen": "fable"})
        self.assertEqual((f["harness"], f["model"], f["model_used"]), ("hermes", "fable", "fable"))

    # the API's rows (no1-hermes-api, AC-4): the recordings played
    def rows(self, rec, part="messages"):
        self.api.play("GET", f"/api/sessions/{AID}", (200, rec["session"]))
        self.api.play("GET", f"/api/sessions/{AID}/messages", (200, rec[part]))
        return H.sync(AID, self.state)

    def lines(self):
        with open(H.mirror_path(AID, self.state)) as f:
            return [json.loads(ln) for ln in f]

    def pos(self):
        with open(H.mirror_path(AID, self.state) + ".pos") as f:
            return json.load(f)

    def want(self, rows, model="claude-fable-5-1[1m]"):
        """The lines the mirror holds for the API's rows: each shown row as_claude, a hidden one skipped."""
        lines = (H.as_claude(r, model) for r in rows if r.get("display_kind") != "hidden")
        return [x for x in lines if x]

    def test_one_recorded_conversation_line_for_line(self):
        rec = api_fixture("messages")
        p = self.rows(rec)
        self.assertEqual(p, H.mirror_path(AID, self.state))
        self.assertEqual(self.lines(), self.want(rec["messages"]["data"]))
        with open(p) as f:
            evs = [e for ln in f for e in E.events_of(ln)]
        self.assertEqual([(e["r"], e["t"]) for e in evs],
                         [("me", "[No.1] status of the build?"), ("them", "Checking the build."),
                          ("tool", "Bash: make check"),
                          ("them", "The build is clean."), ("me", "and the tests?"), ("tool", "mcp__fff__grep: run.sh"),
                          ("them", "Running them now.")])
        self.assertEqual([x["path"] for x in self.api.seen],
                         [f"/api/sessions/{AID}", f"/api/sessions/{AID}/messages?order=latest&limit=500"])
        size = os.path.getsize(p)
        self.assertEqual(H.sync(AID, self.state), p)
        self.assertEqual(os.path.getsize(p), size, "a second sync appends nothing")
        self.assertEqual(self.pos()["id"], 9)

    def test_a_legacy_pos_is_its_id(self):
        os.makedirs(os.path.join(self.state, "hermes"))
        with open(H.mirror_path(AID, self.state) + ".pos", "w") as f:
            f.write("4")
        rec = api_fixture("messages")
        self.rows(rec)
        self.assertEqual(self.lines(), self.want(rec["messages"]["data"][4:]))

    def test_a_compaction_s_copies_skipped(self):
        rec = api_fixture("messages-compacted")
        self.rows(rec, "before")
        n = len(self.lines())
        self.rows(rec, "after")
        turn = [r for r in rec["after"]["data"] if r["id"] >= 14]
        self.assertEqual(self.lines()[n:], self.want(turn), "the turn's own rows alone")
        self.assertEqual(self.pos()["id"], 17)
        self.rows(rec, "after")
        self.assertEqual(len(self.lines()), n + len(self.want(turn)))

    def test_a_word_said_twice_is_mirrored_twice(self):
        rec = api_fixture("messages")
        data = rec["messages"]["data"][:4]
        self.rows(rec)
        more = [dict(data[0], id=10 + i, content=t, display_kind=None, timestamp=data[0]["timestamp"] + 60 + i)
                for i, t in enumerate(("yes", "yes"))]
        rec["messages"]["data"] = rec["messages"]["data"] + more
        self.rows(rec)
        self.assertEqual([x["message"]["content"] for x in self.lines()[-2:]], ["yes", "yes"])

    def test_pos_keys_capped(self):
        rec = api_fixture("messages")
        one = rec["messages"]["data"][3]
        rec["messages"]["data"] = [dict(one, id=i, content=f"line {i}") for i in range(1, 251)]
        self.rows(rec)
        self.assertEqual(len(self.lines()), 250)
        self.assertEqual((self.pos()["id"], len(self.pos()["keys"])), (250, 200))

    def test_an_answer_for_another_session_takes_nothing(self):
        # a past session a compaction rotated: Hermes answers its tip's rows,
        # which are the tip's own mirror's (AC-4: each row once)
        rec = api_fixture("messages")
        rec["messages"]["session_id"] = "api_1796728895_ffffffff"
        self.assertIsNone(self.rows(rec), "no mirror made")
        os.makedirs(os.path.dirname(H.mirror_path(AID, self.state)), exist_ok=True)
        open(H.mirror_path(AID, self.state), "w").close()
        self.assertEqual(self.rows(rec), H.mirror_path(AID, self.state))
        self.assertEqual(self.lines(), [], "a mirror kept as it was")

    def test_a_long_gap_paged_back(self):
        # more than a page of rows since the last sync (one long turn, no
        # poll): paged back until the last id taken, nothing between lost
        rec = api_fixture("messages")
        one = rec["messages"]["data"][3]
        rec["messages"]["data"] = [dict(one, id=i, content=f"line {i}") for i in range(1, 11)]
        self.rows(rec)
        page = lambda ids: (200, {"object": "list", "session_id": AID, "data": [dict(one, id=i, content=f"line {i}")
                                                                               for i in ids]})
        self.api.play("GET", f"/api/sessions/{AID}", (200, rec["session"]))
        self.api.play("GET", f"/api/sessions/{AID}/messages", page(range(611, 1111)), page(range(111, 611)),
                      page(range(1, 111)))
        self.api.seen.clear()
        H.sync(AID, self.state)
        self.assertEqual([x["message"]["content"][0]["text"] for x in self.lines()],
                         [f"line {i}" for i in range(1, 1111)])
        self.assertEqual([x["path"].split("?")[1] for x in self.api.seen[1:]],
                         ["order=latest&limit=500", "order=latest&limit=500&offset=500",
                          "order=latest&limit=500&offset=1000"])
        # bounded: a gap past PAGES pages stops there
        self.api.play("GET", f"/api/sessions/{AID}/messages", page(range(5000, 5500)))
        self.api.seen.clear()
        H.sync(AID, self.state)
        self.assertEqual(len(self.api.seen), 1 + H.PAGES)

    def test_a_row_on_two_pages_mirrored_once(self):
        # rows written between two pages shift the window: page 2 begins
        # with rows page 1 held, each mirrored once (AC-4, R2-4)
        rows = [{"id": i, "role": "user", "content": f"word {i}", "timestamp": T0 + i} for i in range(1, 5)]
        out, pos = H.new_rows(rows[2:] + rows[1:], {"id": 1, "keys": []})
        self.assertEqual(([r["id"] for r in out], pos["id"], len(pos["keys"])), ([2, 3, 4], 4, 3))

    def test_down_leaves_the_mirror(self):
        rec = api_fixture("messages")
        p = self.rows(rec)
        before, pos = self.lines(), self.pos()
        rec["messages"]["data"].append(dict(rec["messages"]["data"][3], id=20, content="Later."))
        for answer in ((500, {}), (401, {"error": {"code": "invalid_api_key"}}), (200, "not json"),
                       (200, {"data": "?"})):
            self.api.play("GET", f"/api/sessions/{AID}/messages", answer)
            self.assertEqual(H.sync(AID, self.state), p, answer)
        with mock.patch.dict(os.environ, {"LCARS_HERMES_API": dead_url()}):
            self.assertEqual(H.sync(AID, self.state), p)
        self.assertEqual((self.lines(), self.pos()), (before, pos))
        self.assertIsNone(H.sync("api_1796728895_ffffffff", self.state), "no such session, no mirror")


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

    def test_the_last_words_wait_for_the_final_row(self):
        # at a turn's end the final row may reach .../messages a moment after on_session_end
        self.db.execute("DELETE FROM messages WHERE id > 2")
        self.db.commit()
        with mock.patch.object(E.time, "sleep", lambda s: self.add(SID, [("assistant", "Done.", None)])):
            self.hook("on_session_end", turn_id="t1", completed=True)
        self.assertEqual(self.got[-1][2]["last_assistant_message"], "Done.")
        self.add(SID, [("user", "[No.1] and?", None)])
        slept = []
        with mock.patch.object(E.time, "sleep", slept.append), \
                mock.patch.object(E.time, "time", lambda: T0 + sum(slept)):
            self.assertEqual(E.last_words(E.NO1, wait=5.0), "Done.", "a say after it: the words before it")
        self.assertEqual(sum(slept), 5.0, "at most five seconds")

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

    # the hooks' payloads as T1's scratch gateway sent them (kill.md, round 3), the text made up
    LIMIT = {"model": "fable", "provider": "claude-subscription-directsdk", "status_code": 429, "reason": "rate_limit",
             "retryable": True, "error": {"type": "ClaudeAPIError",
                                          "message": "Native API error: You've reached your Fable limit"}}

    def fallback_turn(self, sid=SID, told=None):
        told = [] if told is None else told
        with mock.patch.object(E, "no1_send", side_effect=told.append):
            self.hook("pre_llm_call", sid, turn_id="t1", model="fable")
            self.hook("api_request_error", sid, **self.LIMIT)
            self.hook("on_session_end", sid, turn_id="t1", completed=True, model="opus")
        return told

    def test_a_fallback_turn_said_once(self):
        st = E.load(E.NO1)
        E.save(E.NO1, dict(st, model="fable"))
        told = self.fallback_turn()
        f = E.model_fields(E.NO1, E.load(E.NO1))
        self.assertEqual((f["model"], f["model_asked"], f["model_fallback"], f["model_why"]),
                         ("opus", "fable", "opus", "You've reached your Fable limit"))
        self.assertEqual(told, ["[ops] the model check: fable asked for, your turn ran on opus: "
                                "You've reached your Fable limit"])
        self.fallback_turn(told=told)
        self.assertEqual(len(told), 1, "a second such turn: no second note")
        # a turn that held: no fallback, the why cleared at its start, and the next fall said again
        with mock.patch.object(E, "no1_send", side_effect=told.append):
            self.hook("pre_llm_call", turn_id="t2", model="fable")
            self.assertEqual(E.model_fields(E.NO1, E.load(E.NO1))["model_why"], "")
            self.hook("on_session_end", turn_id="t2", completed=True, model="fable")
        f = E.model_fields(E.NO1, E.load(E.NO1))
        self.assertEqual((f["model"], f["model_fallback"], f["model_why"]), ("fable", "", ""))
        self.fallback_turn(told=told)
        self.assertEqual(len(told), 2)
        r = json.loads(run_verb(E.cmd_poll, E.NO1)[1])
        self.assertEqual((r["model"], r["model_fallback"]), ("opus", "opus"))

    def test_another_session_s_hooks_change_nothing(self):
        # an API session compacts in place: a new id is never Number One's (the gateway's chats, a child)
        self.session(SID2, title=None, parent=SID, at=T0 + 100, rows=[("assistant", "After.", None)])
        before = E.load(E.NO1)
        self.assertEqual(self.fallback_turn(SID2), [])
        self.hook("post_compaction", SID2, kind="summarize")
        self.assertEqual((E.load(E.NO1), self.got), (before, []))

    def test_the_gauge_counts_compressions_and_the_age(self):
        # the captain's gauge for Number One in Hermes (no1_gauge): the compression point, the
        # compressions since the fresh start (post_compaction's), its age, and "handover due" at 2 or 24 h
        with open(os.path.join(self.home, "config.yaml"), "w") as f:
            f.write("model:\n  default: claude-opus-5-5[1m]\ncompression:\n  threshold_tokens: 300000\n")
        E.save(E.NO1, dict(E.load(E.NO1), fresh_at=T0, compressions=0))
        g = E.no1_gauge(E.NO1, E.load(E.NO1), now=T0 + 3600)
        self.assertEqual(g, {"ctx_mark": 300000, "ctx_compressed": 0, "ctx_since": T0, "ctx_due": ""})
        self.assertEqual(E.no1_gauge(E.NO1, E.load(E.NO1), now=T0 + 24 * 3600)["ctx_due"],
                         "24 h since the fresh start")
        compaction = {"old_session_id": "", "kind": "summarize", "reason": "post_tool", "before_tokens": 3940,
                      "after_tokens": 3776, "messages_removed": 20}
        self.hook("post_compaction", **compaction)
        g = E.no1_gauge(E.NO1, E.load(E.NO1), now=T0 + 3600)
        self.assertEqual((g["ctx_compressed"], g["ctx_since"], g["ctx_due"]), (1, T0, ""))
        self.hook("post_compaction", **compaction)
        self.assertEqual(E.no1_gauge(E.NO1, E.load(E.NO1), now=T0 + 3600)["ctx_due"],
                         "2 compressions since the fresh start")
        r = json.loads(run_verb(E.cmd_poll, E.NO1)[1])
        self.assertEqual((r["ctx_mark"], r["ctx_compressed"]), (300000, 2))
        # a new session starts the count again
        self.api.play("POST", "/api/sessions", (201, api_fixture("session")["created"]))
        E.hermes_new_session(E.NO1, E.load(E.NO1))
        g = E.no1_gauge(E.NO1, E.load(E.NO1))
        self.assertEqual((g["ctx_compressed"], g["ctx_due"]), (0, ""))
        # no one else's, nor under Claude Code
        st = E.load(E.NO1)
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
            self.db.execute("INSERT INTO sessions (id, source, title, model, parent_session_id, started_at) "
                            "VALUES (?, 'subagent', ?, 'sonnet', ?, ?)", (k, "Subagent: " + g[:20] + "…", SID, at))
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
    """hermes_start, hermes_clear and the cut-over's refresh (AC-2): a
    session the API made, recorded, the TUI resumed on it; no service ever
    restarted; herdr stood in."""
    S = api_fixture("session")
    TITLE_RE = r"^number-one-\d{8}-\d{4}$"

    def setUp(self):
        super().setUp()
        with open(os.path.join(self.home, "SOUL.md"), "w") as f:
            f.write("You are Number One.\n")
        self.herdr, self.herdr_err = [], None
        for p in (mock.patch.object(E, "herdr", lambda *a, **k: (self.herdr.append(a), ({}, self.herdr_err))[1]),
                  mock.patch.object(E, "cmd_poll", lambda *a: None),
                  mock.patch.object(E, "run", side_effect=AssertionError("ran a command"))):
            p.start()
            self.patches.append(p)

    def start(self):
        return run_verb(E.hermes_start, E.NO1, E.load(E.NO1), "w2:p1")

    def tab(self):
        [a] = [a for a in self.herdr if a[:2] == ("agent", "start")]
        return a[a.index("--") + 1:]

    def test_a_tui_session_is_followed_by_one_the_api_made(self):
        # the first cut-over: the session recorded is the TUI's (--continue)
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one"})
        self.api.play("POST", "/api/sessions", (201, self.S["created"]))
        self.assertEqual(self.start()[0], 0)
        [made] = [r for r in self.api.seen if r["method"] == "POST"]
        self.assertRegex(made["body"]["title"], self.TITLE_RE)
        st = E.load(E.NO1)
        self.assertEqual((st["session"], st["hermes_api"], st["compressions"]), (AID, AID, 0))
        self.assertLess(abs(st["fresh_at"] - E.time.time()), 60)
        self.assertEqual(st["past"][-1], dict(st["past"][-1], session=SID))
        self.assertEqual(self.tab(), tuple(H.argv(AID)))

    def test_a_recorded_api_session_makes_none(self):
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": AID, "hermes_api": AID, "compressions": 2})
        self.assertEqual(self.start()[0], 0)
        self.assertEqual([r for r in self.api.seen if r["method"] == "POST"], [])
        self.assertEqual(self.tab()[-2:], ("--resume", AID))
        self.assertEqual(E.load(E.NO1)["compressions"], 2)

    def test_the_api_down_fails_saying_why_and_restarts_nothing(self):
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID})
        with mock.patch.dict(os.environ, {"LCARS_HERMES_API": dead_url()}), \
                mock.patch.object(E.subprocess, "run", side_effect=AssertionError("ran a command")):
            code, o = self.start()
        self.assertNotEqual(code, 0)
        why = json.loads(o)["error"]
        for words in ("does not answer", "listener", "no1_hermes_seed.py", "restart"):
            self.assertIn(words, why)
        self.assertEqual(self.herdr, [], "no tab started")
        self.assertEqual(E.load(E.NO1)["session"], SID)

    def test_the_tab_failing_is_a_note_the_session_kept(self):
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID})
        self.api.play("POST", "/api/sessions", (201, self.S["created"]))
        self.herdr_err = "pane_not_found: w2:p1"
        code, o = self.start()
        self.assertEqual(code, 0)
        self.assertIn("pane_not_found", json.loads(o)["note"])
        self.assertEqual(E.load(E.NO1)["session"], AID)

    def test_refused_on_an_unseeded_profile(self):
        os.unlink(os.path.join(self.home, "SOUL.md"))
        code, o = run_verb(E.hermes_start, E.NO1, {"harness": "hermes"}, "w2:p1")
        self.assertEqual(code, 3)
        self.assertIn("no1_hermes_seed.py", json.loads(o)["error"])

    def clearing(self, *codes, status="idle", go=lambda: E.clear_session(E.NO1, "handover")):
        """A clear (`go`) through the real session_restart: the tab closed
        and seat-start run, each start stood in for by hermes_start in this
        process, or by an exit status of `codes`, an agent on duty until
        the close. Returns (exit, answer, the commands run)."""
        up, calls, codes = [True], [], list(codes)

        def run(argv, **kw):
            calls.append(argv[2:])
            code = codes.pop(0) if codes else self.start()[0]
            up[0] = code == 0
            return subprocess.CompletedProcess(argv, code, json.dumps({"error": "no room"}) if code else "{}", "")

        def closed(name):
            calls.append(["close"])
            up[0] = False
        with mock.patch.object(E, "agent_info", lambda n: {"agent_status": status} if up[0] else None), \
                mock.patch.object(E, "seat_close", closed), mock.patch.object(E, "run", run):
            code, res = go()
        return code, res, calls

    def test_clear_is_a_new_session_a_title_clash_handled(self):
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_api": SID,
                       "hermes_title": "number-one", "task": "slice 2", "model": "opus"})
        self.api.play("POST", "/api/sessions", (400, self.S["taken"]), (201, self.S["created"]))
        code, res, calls = self.clearing()
        self.assertEqual((code, res["session"], res["cleared"]), (0, AID, True))
        self.assertEqual(calls, [["close"], ["seat-start", E.NO1]])
        titles = [r["body"]["title"] for r in self.api.seen if r["method"] == "POST"]
        self.assertEqual(titles[1], titles[0] + "-2")
        st = E.load(E.NO1)
        self.assertEqual((st["session"], st["hermes_api"], st["model"]), (AID, AID, "opus"))
        self.assertEqual(st["past"][-1], dict(st["past"][-1], name="handover", session=SID))
        self.assertNotIn("task", st)
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "working"}):
            self.assertEqual(E.clear_session(E.NO1, "x")[0], 3)

    def assert_as_before(self, st):
        self.assertEqual((st["session"], st["hermes_title"], st["task"]), (SID, "number-one", "slice 2"))
        self.assertNotIn("past", st)

    def test_a_clear_that_made_no_session_says_so(self):
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one",
                       "task": "slice 2"})
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "idle"}), \
                mock.patch.object(E, "session_restart", return_value=""), \
                mock.patch.object(E, "seat_reopen", return_value="") as again:
            code, res = E.clear_session(E.NO1, "handover")
        self.assertEqual((code, res["cleared"], res["session"]), (1, False, SID))
        self.assertIn("no session was made", res["error"])
        again.assert_called_once_with(E.NO1)
        self.assert_as_before(E.load(E.NO1))

    def test_a_failed_start_resumes_the_old_session(self):
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one",
                       "task": "slice 2"})
        code, res, calls = self.clearing(1, 0)  # the new one refused; the old one resumes
        self.assertEqual((code, res["cleared"], res["error"]), (1, False, "not cleared: no room"))
        self.assertEqual(calls.count(["seat-start", E.NO1]), 2)
        self.assert_as_before(E.load(E.NO1))
        code, res, _ = self.clearing(1, 1)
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

    def test_a_second_tap_on_the_cut_over_clears_once(self):
        # a refresh noted, then the clear under way (its uuid placeholder,
        # refresh_go): a second tap is the one under way, never a second clear
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one"})
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "idle", "tab_id": "t1"}), \
                mock.patch.object(E, "launched_bare", return_value=False), \
                mock.patch.object(E, "spawn", return_value="unit") as spawn:
            self.assertEqual(run_verb(E.cmd_refresh, E.NO1)[0], 0)
            code, o = run_verb(E.cmd_refresh, E.NO1)
            self.assertEqual((code, json.loads(o)["note"]), (0, "a refresh is already under way"))
            st = E.load(E.NO1)
            st.pop("refresh")
            E.save(E.NO1, dict(st, session=str(E.uuid.uuid4()), refresh_go=int(E.time.time())))
            code, o = run_verb(E.cmd_refresh, E.NO1)
            self.assertEqual((code, json.loads(o)["note"]), (0, "a refresh is already under way"))
            spawn.assert_called_once_with("refresh-go", E.NO1)
            # refresh-go killed mid-clear (its flag left, the placeholder
            # the session): past REFRESH_HOLD_SECONDS a tap clears again (R2-2)
            E.save(E.NO1, dict(E.load(E.NO1), refresh_go=int(E.time.time()) - E.REFRESH_HOLD_SECONDS - 1))
            code, o = run_verb(E.cmd_refresh, E.NO1)
            self.assertNotEqual(json.loads(o)["note"], "a refresh is already under way")
        self.assertEqual(spawn.call_count, 2)

    def test_the_cut_over_s_refresh(self):
        # Number One on the TUI's session (the old code's), its handover
        # written: the refresh asks none and runs refresh-go at once
        self.session()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID, "hermes_title": "number-one"})
        old_tui = [H.HERMES_BIN, "-p", H.PROFILE, "chat", "--tui", "--continue", "number-one"]
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "idle", "tab_id": "t1"}), \
                mock.patch.object(E, "claude_argv", return_value=old_tui), \
                mock.patch.object(E, "spawn", return_value="unit") as spawn:
            code, o = run_verb(E.cmd_refresh, E.NO1)
        self.assertEqual(code, 0, o)
        self.assertTrue(json.loads(o)["pending"])
        spawn.assert_called_once_with("refresh-go", E.NO1)
        self.assertTrue(E.load(E.NO1)["refresh"]["noted"])
        self.assertEqual((self.herdr, [r for r in self.api.seen if r["method"] == "POST"]), ([], []),
                         "nothing typed, said or closed")
        # refresh-go: the clear makes the API's session; its [refresh] note the first run
        self.api.play("POST", "/api/sessions", (201, self.S["created"]))
        self.api.play("POST", "/v1/runs", (202, api_fixture("runs")["accepted"]))
        notes = []
        with mock.patch.object(E, "no1_send", lambda text, room=None: notes.append(slip(7, text))), \
                mock.patch.object(E.time, "sleep"):
            code, o, calls = self.clearing(go=lambda: run_verb(E.cmd_refresh_go, E.NO1))
        self.assertEqual((code, json.loads(o)["cleared"], E.load(E.NO1)["session"]), (0, True, AID))
        [note] = notes
        self.assertTrue(note["content"].startswith("[refresh]"))
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "idle"}), \
                mock.patch.object(E, "seat_mod", return_value=Inbox(note)), \
                mock.patch.multiple(E, metric=mock.DEFAULT, msg_post=mock.DEFAULT), \
                mock.patch.object(E.signal, "signal"):
            run_verb(E.cmd_no1_flush)
        runs = [r for r in self.api.seen if r["path"] == "/v1/runs"]
        self.assertEqual([(r["body"]["session_id"], r["body"]["input"][:9], r["key"]) for r in runs],
                         [(AID, "[refresh]", "slip-7")])


class Screen(Scratch):
    def test_a_bare_relaunch_is_seen(self):
        py = os.path.join(E.HOME, ".hermes/tools/python/bin/python3")
        ours = [py, H.HERMES_BIN, *H.argv(AID)]
        with mock.patch.object(E, "claude_argv", return_value=ours):
            self.assertFalse(E.launched_bare({"pane_id": "p"}))
        # the old code's start (--continue its title) named the profile: not
        # bare, or the reap would close Number One's tab mid-cut-over
        old = [py, H.HERMES_BIN, "-p", "no1", "chat", "--tui", "--continue", "number-one"]
        with mock.patch.object(E, "claude_argv", return_value=old):
            self.assertFalse(E.launched_bare({"pane_id": "p"}))
        for bare in ([py, H.HERMES_BIN, "--resume", SID], [py, H.HERMES_BIN, "--continue", "number-one"],
                     [py, H.HERMES_BIN, "-p", "no1", "chat", "--tui"]):
            with mock.patch.object(E, "claude_argv", return_value=bare):
                self.assertTrue(E.launched_bare({"pane_id": "p"}), "herdr's restore, or a start resuming nothing")
        # the launcher as 0.22.6 runs it: python3 -I -c <bootstrap naming hermes_cli.main> ARGS
        boot = "import os\nfrom hermes_cli.main import main\nsys.exit(main())\n"
        live = [py, "-I", "-c", boot, *H.argv(AID)]
        self.assertTrue(E.is_hermes(live) and E.is_hermes([a.encode() for a in live]))
        self.assertFalse(E.is_hermes(["/usr/bin/claude", "--resume", SID]) or E.is_hermes(["bash"]))
        with mock.patch.object(E, "claude_argv", return_value=live):
            self.assertFalse(E.launched_bare({"pane_id": "p"}))


    def test_the_reap_leaves_the_old_code_s_tab(self):
        # the cut-over's step 2: Number One idle in the old code's TUI until
        # its own step 3 - never closed, as no start could follow (no API yet)
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": SID})
        py = os.path.join(E.HOME, ".hermes/tools/python/bin/python3")
        old = [py, H.HERMES_BIN, "-p", H.PROFILE, "chat", "--tui", "--continue", "number-one"]
        closed = []
        with mock.patch.object(E, "agent_info", return_value={"agent_status": "idle", "pane_id": "p"}), \
                mock.patch.object(E, "claude_argv", return_value=old), \
                mock.patch.object(E, "herdr", lambda *a, **k: (closed.append(a), ({}, None))[1]), \
                mock.patch.object(E, "engineer_tab", side_effect=lambda n: "tab-" + n), \
                mock.patch.object(E, "no1_wake", side_effect=AssertionError("started")), \
                mock.patch.object(E, "deploy_state", return_value={}), \
                mock.patch.object(E, "reap_scratch", return_value=([], 0)), \
                mock.patch.object(E, "reap_test_tmp", return_value=([], 0)), \
                mock.patch.object(E, "reap_test_servers", return_value=[]), \
                mock.patch.object(E, "no1_answers", return_value=[]), \
                mock.patch.object(testguard.seat, "_http", return_value=[]), \
                mock.patch.object(E, "seat_on", return_value=False):
            code, o = run_verb(E.cmd_reap)
        self.assertEqual((code, json.loads(o)["relaunched"], closed), (0, [], []))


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
            self.assertEqual(run_verb(E.cmd_model, E.NO1, "gemini-4-neon")[0], 2)
            code, o = run_verb(E.cmd_model, E.NO1, "opus")
        self.assertEqual((code, json.loads(o)["model"]), (0, "opus"))

    def test_alias_names_a_model(self):
        self.assertEqual(H.alias("claude-opus-5-5[1m]"), "opus")
        self.assertEqual(H.alias("claude-fable-5-1"), "fable")
        self.assertEqual(H.alias("gpt-9"), "")

    def test_model_and_effort_recorded_and_ride_the_next_say(self):
        # no commit on the session, no restart, nothing typed: the pick rides each say (kill.md, round 3)
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": AID, "hermes_api": AID})
        typed = []
        for status in ("done", "working", "blocked"):
            with mock.patch.object(E, "agent_info", return_value={"agent_status": status}), \
                    mock.patch.object(E, "herdr", side_effect=lambda *a, **k: (typed.append(a), ("", ""))[1]), \
                    mock.patch.object(E, "run", side_effect=AssertionError("ran")), \
                    mock.patch.object(E, "spawn", side_effect=AssertionError("spawned")), \
                    mock.patch.object(E, "seat_close", side_effect=AssertionError("restarted")):
                self.assertEqual(run_verb(E.cmd_effort, E.NO1, "ultra")[0], 2)
                self.assertEqual(run_verb(E.cmd_model, E.NO1, "gemini-4-neon")[0], 2)
                for verb, value in ((E.cmd_model, "sonnet"), (E.cmd_effort, "high")):
                    code, o = run_verb(verb, E.NO1, value)
                    self.assertEqual((code, json.loads(o)["applied"], json.loads(o)["pending"]), (0, True, False))
        st = E.load(E.NO1)
        self.assertEqual((st["model"], st["effort"], E.restart_pending(st)), ("sonnet", "high", False))
        self.assertEqual((typed, self.api.seen), ([], []), "nothing typed or sent until the next say")
        self.api.play("POST", "/v1/runs", (202, api_fixture("runs")["accepted"]))
        self.assertEqual(E.prompt_into(E.NO1, "[No.1] next"), "")
        body = self.api.seen[-1]["body"]
        self.assertEqual((body["model"], body["model_options"]), ("sonnet", {"reasoning_effort": "high"}))


class Client(Scratch):
    """H.say and H.api on the stand-in (AC-3, AC-8, AC-9): one run per say
    with the pick and the key, the run kept, Down for what is not usable."""
    RUNS = api_fixture("runs")

    def say(self, model="opus", effort="high", key="slip-41"):
        return H.say(AID, "[No.1] the build?", key, model, effort, self.state)

    def test_a_say_is_one_run_with_the_pick_and_the_key(self):
        self.api.play("POST", "/v1/runs", (202, self.RUNS["accepted"]))
        self.assertEqual(self.say(), RUN)
        [r] = self.api.seen
        self.assertEqual((r["method"], r["path"], r["auth"], r["key"]),
                         ("POST", "/v1/runs", "Bearer " + KEY, "slip-41"))
        self.assertEqual(r["body"], {"input": "[No.1] the build?", "session_id": AID, "model": "opus",
                                     "model_options": {"reasoning_effort": "high"}})
        [kept] = H.kept_runs(AID, self.state)
        self.assertEqual((sorted(kept), kept["run"], kept["key"]), (["at", "key", "run"], RUN, "slip-41"))
        # the same key again: Hermes's replay, one run kept
        self.api.play("POST", "/v1/runs", (200, self.RUNS["replayed"]))
        self.assertEqual(self.say(), RUN)
        self.assertEqual(len(H.kept_runs(AID, self.state)), 1)

    def test_off_its_list_refused_with_no_request(self):
        for model, effort in (("gpt-9", "high"), ("opus", "ultra"), ("", "high"), ("opus", None)):
            with self.assertRaises(ValueError):
                self.say(model, effort)
        self.assertEqual(self.api.seen, [])

    def test_a_dropped_connection_is_tried_once_under_the_same_key(self):
        self.api.play("POST", "/v1/runs", (202, self.RUNS["accepted"]))
        self.api.drop = 1
        self.assertEqual(self.say(), RUN)
        self.assertEqual([(r["path"], r["key"]) for r in self.api.seen], [("/v1/runs", "slip-41")] * 2)
        self.api.drop = 2
        with self.assertRaises(H.Down):
            self.say(key="slip-42")
        self.assertEqual(len(self.api.seen), 4, "one retry, no more")

    def test_what_is_not_usable_is_down(self):
        for answer in ((409, self.RUNS["conflict"]), (401, {"error": {"code": "invalid_api_key"}}), (502, {}),
                       (202, "<html>not json"), (202, {"status": "started"})):
            self.api.play("POST", "/v1/runs", answer)
            with self.assertRaises(H.Down, msg=answer):
                self.say()
        with mock.patch.dict(os.environ, {"LCARS_HERMES_API": dead_url()}), self.assertRaises(H.Down):
            self.say()
        n = len(self.api.seen)
        os.unlink(os.path.join(self.home, ".env"))
        with self.assertRaises(H.Down) as e:
            self.say()
        self.assertIn("no API_SERVER_KEY", str(e.exception))
        self.assertEqual(len(self.api.seen), n, "no key: no request")
        self.assertEqual(H.kept_runs(AID, self.state), [])

    def test_a_key_said_again_with_another_body_is_said(self):
        # the slip's first try admitted but its answer lost, the resend's body
        # changed (held since, another model): Hermes's 409 for the key is
        # the run already there, one run (C6), never Down
        self.api.play("POST", "/v1/runs", (409, self.RUNS["key_conflict"]))
        self.assertIsNone(self.say())
        self.assertEqual(H.kept_runs(AID, self.state), [])

    def test_the_api_is_loopback_only(self):
        for url in ("http://example.com:8642", "http://10.0.0.5:8642", "https://user@example.org"):
            with mock.patch.dict(os.environ, {"LCARS_HERMES_API": url}), self.assertRaises(H.Down) as e:
                self.say()
            self.assertIn("loopback", str(e.exception))
        self.assertEqual(self.api.seen, [], "the bearer sent nowhere")

    def test_the_twenty_newest_kept_never_the_key(self):
        accepted = [(202, dict(self.RUNS["accepted"], run_id=f"run_{i:04d}")) for i in range(25)]
        self.api.play("POST", "/v1/runs", *accepted)
        for i in range(25):
            self.say(key=f"slip-{i}")
        self.assertEqual([r["run"] for r in H.kept_runs(AID, self.state)], [f"run_{i:04d}" for i in range(5, 25)])
        with open(H.runs_path(AID, self.state)) as f:
            self.assertNotIn(KEY, f.read())


class Session(Scratch):
    """H.new_session (AC-2, C5): the title sent, a title taken then -2, a
    session that is not the API's refused."""
    S = api_fixture("session")
    T = "number-one-20261208-0900"

    def test_made_with_its_title(self):
        self.api.play("POST", "/api/sessions", (201, self.S["created"]))
        self.assertEqual(H.new_session(self.T), AID)
        self.assertEqual([(r["path"], r["body"], r["auth"]) for r in self.api.seen],
                         [("/api/sessions", {"title": self.T}, "Bearer " + KEY)])

    def test_a_title_taken_then_minus_two(self):
        self.api.play("POST", "/api/sessions", (400, self.S["taken"]), (201, self.S["created"]))
        self.assertEqual(H.new_session(self.T), AID)
        self.assertEqual([r["body"]["title"] for r in self.api.seen], [self.T, self.T + "-2"])
        self.api.seen.clear()
        self.api.play("POST", "/api/sessions", (400, self.S["taken"]))
        self.assertRaises(H.Down, H.new_session, self.T)
        self.assertEqual(len(self.api.seen), 3)

    def test_not_the_api_s_refused(self):
        for answer in ((201, self.S["other"]), (400, {"error": {"code": "invalid_request"}}), (201, {})):
            self.api.play("POST", "/api/sessions", answer)
            self.assertRaises(H.Down, H.new_session, self.T)


class Runs(Scratch):
    def keep(self, *runs):
        H.edit_runs(AID, self.state, lambda old: old + [{"run": r, "key": "k-" + r, "at": 0} for r in runs])


class Ask(Runs):
    """H.run_ask (AC-5): the asking run's pending_controls as the poll's
    ask, in hermes_asks.json's shapes; None for anything else."""

    def test_a_clarify_is_a_one_question_ask(self):
        rec = api_fixture("run-clarify")
        self.keep("run_0000old", RUN)
        self.api.play("GET", f"/v1/runs/{RUN}", (200, rec))
        want = fixture(ASKS)["asks"]["clarify"]
        q0 = dict(want["questions"][0], qid=rec["pending_controls"][0]["prompt_id"])
        self.assertEqual(H.run_ask(AID, self.state), dict(want, id=RUN, questions=[q0]))
        self.assertEqual([r["path"] for r in self.api.seen], [f"/v1/runs/{RUN}"], "the newest run alone")

    def test_an_older_run_waiting_a_newer_queued(self):
        # a say queued behind the run that asks must not hide its question
        r = api_fixture("runs")
        self.keep("run_0000old", RUN, "run_queued01", "run_gone0001")
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-clarify")))
        self.api.play("GET", "/v1/runs/run_queued01", (200, r["queued"]))
        self.assertEqual(H.run_ask(AID, self.state)["id"], RUN)
        self.assertEqual([x["path"] for x in self.api.seen],
                         ["/v1/runs/run_gone0001", "/v1/runs/run_queued01", f"/v1/runs/{RUN}"],
                         "newest first, stopping at the one that asks")

    def test_an_ended_one_ends_the_look(self):
        # a session's runs go first in, first out: the newest ended, every
        # older one has too - one GET, never the whole record (R2-3)
        self.keep(*[f"run_old{i:05}" for i in range(H.RUNS_KEPT - 1)], "run_done0001")
        self.api.play("GET", "/v1/runs/run_done0001", (200, api_fixture("runs")["completed"]))
        self.assertIsNone(H.run_ask(AID, self.state))
        self.assertEqual([x["path"] for x in self.api.seen], ["/v1/runs/run_done0001"])

    def test_many_queued_behind_the_one_that_asks(self):
        # crew notes keep coming while the turn waits on the captain: every
        # one queued is passed over, the kept record (RUNS_KEPT) the bound
        queued = [f"run_queued{i:02}" for i in range(H.RUNS_KEPT + 3)]
        self.keep(RUN, *queued)
        for q in queued:
            self.api.play("GET", f"/v1/runs/{q}", (200, api_fixture("runs")["queued"]))
        self.assertIsNone(H.run_ask(AID, self.state), "the asking run pushed out of the record")
        self.assertEqual(len(self.api.seen), H.RUNS_KEPT, "bounded by the record")
        self.api.seen.clear()
        H.edit_runs(AID, self.state, lambda runs: [{"run": RUN, "key": "k", "at": 0}] + runs[-15:])
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-clarify")))
        self.assertEqual(H.run_ask(AID, self.state)["id"], RUN, "fifteen queued behind it")
        self.assertEqual(len(self.api.seen), 16)

    def test_the_running_one_ends_the_look(self):
        r = api_fixture("runs")
        self.keep(RUN, "run_running1", "run_queued01")
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-clarify")))
        self.api.play("GET", "/v1/runs/run_running1", (200, r["running"]))
        self.api.play("GET", "/v1/runs/run_queued01", (200, r["queued"]))
        self.assertIsNone(H.run_ask(AID, self.state))
        self.assertEqual([x["path"] for x in self.api.seen], ["/v1/runs/run_queued01", "/v1/runs/run_running1"],
                         "the one under way asks nothing: none older does")

    def test_an_approval(self):
        self.keep(RUN)
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-approval")))
        self.assertEqual(H.run_ask(AID, self.state), fixture(ASKS)["asks"]["approval"])

    def test_always_never_offered(self):
        self.keep(RUN)
        rec = api_fixture("run-approval")
        rec["pending_controls"][0]["choices"] = ["always", "deny"]
        self.api.play("GET", f"/v1/runs/{RUN}", (200, rec))
        self.assertEqual(H.run_ask(AID, self.state)["choices"], ["deny"])
        rec["pending_controls"][0]["choices"] = ["always"]
        self.assertIsNone(H.run_ask(AID, self.state))

    def test_none_for_anything_else(self):
        self.assertIsNone(H.run_ask(AID, self.state), "no run said")
        self.assertEqual(self.api.seen, [])
        self.keep(RUN)
        rec = api_fixture("run-clarify")
        for answer in ((404, {}), (200, dict(rec, status="completed")), (200, dict(api_fixture("runs")["running"])),
                       (200, dict(rec, pending_controls=[dict(rec["pending_controls"][0], kind="elicit")])),
                       (200, dict(rec, pending_controls=[dict(rec["pending_controls"][0], execution_generation=None)])),
                       (500, {})):
            self.api.play("GET", f"/v1/runs/{RUN}", answer)
            self.assertIsNone(H.run_ask(AID, self.state), answer)
        with mock.patch.dict(os.environ, {"LCARS_HERMES_API": dead_url()}):
            self.assertIsNone(H.run_ask(AID, self.state))


class Answer(Runs):
    """H.answer (AC-5): the page's JSON as one POST to the run that asks,
    read first (a clarify's generation its control's); a bad body refused
    before any request, a stale one LookupError."""
    APPROVAL = {"kind": "approval", "id": "5f4e3d2c1b0a49388776655443322110", "gen": 1, "choice": "deny"}
    CLARIFY = {"kind": "clarify", "id": RUN, "qid": "e3840a1b2c3d4e5f", "answer": "a new branch"}

    def setUp(self):
        super().setUp()
        self.keep(RUN)

    def answer(self, body):
        return H.answer(AID, self.state, json.dumps(body))

    def test_an_approval_is_one_post(self):
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-approval")))
        self.api.play("POST", f"/v1/runs/{RUN}/approval",
                      (200, {"status": "resolved", "prompt_id": self.APPROVAL["id"]}))
        self.assertIsNone(self.answer(self.APPROVAL))
        self.assertEqual([(r["method"], r["path"], r["body"]) for r in self.api.seen],
                         [("GET", f"/v1/runs/{RUN}", None), ("POST", f"/v1/runs/{RUN}/approval",
                           {"request_id": self.APPROVAL["id"], "execution_generation": 1, "choice": "deny"})])

    def test_a_clarify_reads_its_generation_then_posts(self):
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-clarify")))
        self.api.play("POST", f"/v1/runs/{RUN}/clarify", (200, {"status": "resolved"}))
        self.answer(self.CLARIFY)
        self.assertEqual([(r["method"], r["path"], r["body"]) for r in self.api.seen],
                         [("GET", f"/v1/runs/{RUN}", None),
                          ("POST", f"/v1/runs/{RUN}/clarify", {"request_id": "e3840a1b2c3d4e5f",
                                                                "execution_generation": 3, "answer": "a new branch"})])

    def test_a_multi_select_is_the_json_array_hermes_s_tui_sends(self):
        # Hermes takes a clarify's answer as a string only (a list is a 400,
        # session_pending_controls.respond); its TUI locks a multi-select as
        # JSON.stringify(picked), which clarify_tool's _clean_answer reads
        # back as the list - never a comma join, read as one label (BUG-1)
        rec = api_fixture("run-clarify")
        c = dict(rec["pending_controls"][0], question="Which checks should run?", multi_select=True,
                 choices=["make check (Recommended)", "the behaviour suite", "perf"])
        self.api.play("GET", f"/v1/runs/{RUN}", (200, dict(rec, pending_controls=[c])))
        self.api.play("POST", f"/v1/runs/{RUN}/clarify", (200, {"status": "resolved"}))
        self.answer(dict(self.CLARIFY, answer=["make check", "perf"]))
        sent = [r["body"] for r in self.api.seen if r["method"] == "POST"]
        self.assertEqual(sent, [{"request_id": c["prompt_id"], "execution_generation": 3,
                                 "answer": '["make check","perf"]'}])
        self.assertEqual(json.loads(sent[0]["answer"]), ["make check", "perf"])

    def test_to_an_older_run_waiting_a_newer_queued(self):
        self.keep("run_queued01")
        self.api.play("GET", "/v1/runs/run_queued01", (200, api_fixture("runs")["queued"]))
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-clarify")))
        self.api.play("POST", f"/v1/runs/{RUN}/clarify", (200, {"status": "resolved"}))
        self.answer(self.CLARIFY)
        self.assertEqual([r["path"] for r in self.api.seen if r["method"] == "POST"], [f"/v1/runs/{RUN}/clarify"])
        self.assertRaises(LookupError, self.answer, dict(self.CLARIFY, id="run_queued01"))

    def test_bad_bodies_refused_before_any_request(self):
        ok, lock = self.APPROVAL, self.CLARIFY
        for bad in (dict(ok, choice="always"), dict(ok, choice="allow"), dict(ok, gen="1"), dict(ok, gen=True),
                    dict(ok, kind="secret"), dict(ok, id="../x"), dict(lock, qid="q 0"), dict(lock, qid=None),
                    dict(lock, id=""), dict(lock, answer=3), dict(lock, answer=["a", 1]), "junk", []):
            with self.assertRaises(ValueError, msg=bad):
                self.answer(bad)
        with self.assertRaises(ValueError):
            H.answer(AID, self.state, "not json")
        self.assertEqual(self.api.seen, [])

    def test_a_stale_question(self):
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-approval")))
        for code in (404, 409):
            self.api.play("POST", f"/v1/runs/{RUN}/approval", (code, {"error": {"code": "stale"}}))
            self.assertRaises(LookupError, self.answer, self.APPROVAL)
        self.assertRaises(LookupError, self.answer, dict(self.APPROVAL, id="0f4e3d2c1b0a49388776655443322110"))
        self.api.seen.clear()
        rec = api_fixture("run-clarify")
        self.api.play("GET", f"/v1/runs/{RUN}", (200, rec))
        self.assertRaises(LookupError, self.answer, dict(self.CLARIFY, id="run_0000old"))
        self.assertRaises(LookupError, self.answer, self.APPROVAL)
        for answer in ((404, {}), (200, dict(rec, pending_controls=[])), (200, dict(rec, status="completed")),
                       (200, rec)):
            self.api.play("GET", f"/v1/runs/{RUN}", answer)
            self.assertRaises(LookupError, self.answer, dict(self.CLARIFY, qid="e3840a1b0000" if answer[1] is rec
                                                             else self.CLARIFY["qid"]))
        self.assertFalse([r for r in self.api.seen if r["method"] == "POST"], "nothing posted to a closed control")
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-approval")))
        self.api.play("POST", f"/v1/runs/{RUN}/approval", (500, {}))
        self.assertRaises(H.Down, self.answer, self.APPROVAL)


class PollAsk(Runs):
    """The poll's `ask` and `engineer.py answer` (AC-5) on the stand-in:
    Number One in Hermes, working or blocked, reads the asking run
    (H.run_ask); anything else, or any failure, is the screen alone. The
    answer's exit codes are the route's 400, 409 and 500."""

    SCREEN = "Which branch takes the fix?\n  1. main"

    def setUp(self):
        super().setUp()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": AID, "hermes_api": AID})
        self.keep(RUN)
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-clarify")))
        self.ask = H.run_ask(AID, self.state)
        self.api.seen.clear()

    def run_(self, argv, **kw):
        self.assertEqual(argv[0], E.HERDR, "only herdr is run")
        return subprocess.CompletedProcess(argv, 0, self.SCREEN + "\n", "")

    def poll(self, name=E.NO1, status="blocked"):
        with mock.patch.object(E, "agent_info", return_value={"agent_status": status}), \
                mock.patch.object(E, "run", side_effect=self.run_), \
                mock.patch.object(E, "git_info", return_value={}):
            return json.loads(run_verb(E.cmd_poll, name)[1])

    def runs_read(self):
        return [x for x in self.api.seen if x["path"].startswith("/v1/runs")]

    def test_working_or_blocked_carries_the_ask(self):
        self.assertEqual(self.ask["id"], RUN)
        r = self.poll()
        self.assertEqual((r["ask"], r["screen"]), (self.ask, self.SCREEN))
        self.assertEqual(self.poll(status="working")["ask"], self.ask)
        self.assertEqual(len(self.runs_read()), 2, "one GET a poll")
        self.assertNotIn("ask", self.poll(status="idle"))
        self.assertNotIn("ask", self.poll(status="done"))
        self.assertEqual(len(self.runs_read()), 2, "none when idle")

    def test_a_failure_is_no_ask_and_the_screen_as_today(self):
        for answer in ((404, {}), (500, {}), (200, "junk")):
            self.api.play("GET", f"/v1/runs/{RUN}", answer)
            r = self.poll()
            self.assertNotIn("ask", r, answer)
            self.assertEqual(r["screen"], self.SCREEN)
        with mock.patch.dict(os.environ, {"LCARS_HERMES_API": dead_url()}):
            self.assertNotIn("ask", self.poll())

    def test_claude_code_never_reads_it(self):
        E.save(E.NO1, {"name": E.NO1, "session": SID})
        E.save("tester", {"name": "tester", "harness": "hermes", "session": AID, "hermes_api": AID})
        for name in (E.NO1, "tester"):
            self.assertNotIn("ask", self.poll(name))
        self.assertEqual(self.runs_read(), [])

    BODY = json.dumps({"kind": "clarify", "id": RUN, "qid": "e3840a1b2c3d4e5f", "answer": "a new branch"})

    def answer_(self, body=None, name=E.NO1):
        code, text = run_verb(E.cmd_answer, name, stdin=self.BODY if body is None else body)
        return code, json.loads(text)

    def posts(self):
        return [x for x in self.api.seen if x["method"] == "POST"]

    def test_the_exit_codes(self):
        self.api.play("POST", f"/v1/runs/{RUN}/clarify", (200, {"status": "resolved"}), (409, {}), (500, {}))
        self.assertEqual(self.answer_(), (0, {"ok": True}))
        self.assertEqual(self.posts()[0]["body"], {"request_id": "e3840a1b2c3d4e5f", "execution_generation": 3,
                                                   "answer": "a new branch"})
        self.assertEqual(self.answer_()[0], 3, "a 409: already answered")
        self.assertEqual(self.answer_()[0], 1, "a 500")
        with mock.patch.dict(os.environ, {"LCARS_HERMES_API": dead_url()}):
            self.assertEqual(self.answer_()[0], 1, "Down")
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("runs")["completed"]))
        self.assertEqual(self.answer_(), (3, {"error": "already answered"}))
        n = len(self.api.seen)
        always = {"kind": "approval", "id": "5f4e3d2c1b0a49388776655443322110", "gen": 1, "choice": "always"}
        for bad in (json.dumps(always), "{}", "junk"):
            self.assertEqual(self.answer_(bad)[0], 2, bad)
        self.assertEqual(len(self.api.seen), n, "a bad body: nothing sent")

    def test_anyone_else_refused_with_nothing_sent(self):
        E.save("tester", {"name": "tester", "harness": "hermes", "session": AID, "hermes_api": AID})
        E.save(E.NO1, {"name": E.NO1, "session": SID})
        for name in ("tester", E.NO1):
            self.assertEqual(self.answer_(name=name)[0], 2)
        self.assertEqual(self.api.seen, [])


class Lost(Runs):
    """H.settle_lost (AC-8, C3): a crash's `unknown` run resolved by one
    resolve-unknown, an ended or expired one dropped, a queued or running
    one kept; nothing said again."""

    def test_settled_dropped_kept(self):
        r = api_fixture("runs")
        self.keep("run_unknown01", "run_done0001", "run_gone0001", "run_queued01", "run_running1", "run_cancel01")
        for run, answer in (("run_unknown01", (200, r["unknown"])), ("run_done0001", (200, r["completed"])),
                            ("run_queued01", (200, r["queued"])), ("run_running1", (200, r["running"])),
                            ("run_cancel01", (200, r["cancelled"]))):
            self.api.play("GET", f"/v1/runs/{run}", answer)
        self.api.play("POST", "/v1/runs/run_unknown01/resolve-unknown", (200, r["resolved"]))
        self.assertEqual(H.settle_lost(AID, self.state), 1)
        self.assertEqual([x["run"] for x in H.kept_runs(AID, self.state)],
                         ["run_unknown01", "run_queued01", "run_running1"])
        posts = [(x["path"], x["body"]) for x in self.api.seen if x["method"] == "POST"]
        self.assertEqual(posts, [("/v1/runs/run_unknown01/resolve-unknown",
                                  {"admission_id": "adm_55d0a1b2c3d4", "execution_generation": 4})])
        self.assertTrue(all(x["auth"] == "Bearer " + KEY for x in self.api.seen))

    def test_down_keeps_the_record(self):
        self.keep(RUN)
        with mock.patch.dict(os.environ, {"LCARS_HERMES_API": dead_url()}), self.assertRaises(H.Down):
            H.settle_lost(AID, self.state)
        self.assertEqual([x["run"] for x in H.kept_runs(AID, self.state)], [RUN])


class Inbox:
    """seat.py's inbox stood in for in the flusher: the rows, a row ticked
    done once delivered."""
    msg_delivered = None

    def __init__(self, *rows):
        self.rows = list(rows)

    def inbox(self, name):
        return list(self.rows)

    def inbox_done(self, rid):
        self.rows = [r for r in self.rows if r["id"] != rid]

    def inbox_thread(self, row):
        return None

    def _msg_quietly(self, *a):
        pass


def slip(rid=41, text="[deploy finished] 0.1.0 is live"):
    return {"id": rid, "content": text, "created_at_utc": E.time.strftime("%Y-%m-%d %H:%M:%S", E.time.gmtime())}


class Say(Runs):
    """A say to Number One in Hermes (AC-3, AC-8): one run on the recorded
    API session with the pick and a key, nothing to herdr, the process
    gone on the 202; the flusher's note keyed by its slip; a crash's run
    settled at the flusher's head and by the watchdog."""
    RUNS = api_fixture("runs")

    def setUp(self):
        super().setUp()
        E.save(E.NO1, {"name": E.NO1, "harness": "hermes", "session": AID, "hermes_api": AID, "model": "opus",
                       "effort": "high"})
        self.api.play("POST", "/v1/runs", (202, self.RUNS["accepted"]))
        self.herdr = []
        self.status = "idle"
        for p in (mock.patch.object(E, "herdr", lambda *a, **k: (self.herdr.append(a), ({}, None))[1]),
                  mock.patch.object(E, "agent_info", lambda n: {"agent_status": self.status}),
                  mock.patch.object(E, "msg_post"), mock.patch.object(E, "metric"),
                  mock.patch.object(E.signal, "signal"),
                  mock.patch.object(E.time, "sleep", side_effect=AssertionError("waited"))):
            p.start()
            self.patches.append(p)

    def typed(self):
        return [a for a in self.herdr if a[:2] in (("agent", "prompt"), ("agent", "send-keys"))]

    def say(self, text="[No.1] the build?"):
        code, o = run_verb(E.cmd_say, E.NO1, stdin=text)
        return code, json.loads(o)

    def posts(self):
        return [r for r in self.api.seen if (r["method"], r["path"]) == ("POST", "/v1/runs")]

    def test_one_run_with_the_pick_and_a_key_nothing_typed(self):
        self.assertEqual(self.say(), (0, {"ok": True}))
        [r] = self.posts()
        self.assertEqual(r["body"], {"input": "[No.1] the build?", "session_id": AID, "model": "opus",
                                     "model_options": {"reasoning_effort": "high"}})
        self.assertTrue(r["key"])
        self.assertEqual(self.typed(), [])
        # a say while a run is under way: just another run, Hermes queues it
        self.status = "working"
        self.api.play("POST", "/v1/runs", (202, dict(self.RUNS["accepted"], run_id="run_000second")))
        self.assertEqual(self.say("and the tests?")[0], 0)
        self.assertEqual(len({r["key"] for r in self.posts()}), 2, "each say its own key")
        self.assertEqual([x["run"] for x in H.kept_runs(AID, self.state)], [RUN, "run_000second"])

    def test_the_api_down_is_one_line_and_nothing_typed(self):
        with mock.patch.dict(os.environ, {"LCARS_HERMES_API": dead_url()}):
            code, o = self.say()
        self.assertNotEqual(code, 0)
        self.assertTrue(o["error"].startswith("not delivered: ") and "\n" not in o["error"], o)
        self.assertEqual(self.typed(), [])

    def test_a_session_not_the_api_s_refused(self):
        E.save(E.NO1, dict(E.load(E.NO1), session=SID))
        code, o = self.say()
        self.assertNotEqual(code, 0)
        self.assertIn("refresh Number One", o["error"])
        self.assertEqual((self.api.seen, self.typed()), ([], []))

    def flush(self, inbox):
        with mock.patch.object(E, "seat_mod", return_value=inbox):
            code, o = run_verb(E.cmd_no1_flush)
        return code, json.loads(o)

    def test_the_flusher_keys_a_note_by_its_slip(self):
        inbox = Inbox(slip())
        self.assertEqual(self.flush(inbox)[1]["sent"], 1)
        # the same slip again (its tick lost): the same key, one run
        self.api.play("POST", "/v1/runs", (200, self.RUNS["replayed"]))
        inbox.rows = [slip()]
        self.assertEqual(self.flush(inbox)[1]["sent"], 1)
        self.assertEqual([r["key"] for r in self.posts()], ["slip-41"] * 2)
        self.assertEqual([x["run"] for x in H.kept_runs(AID, self.state)], [RUN])
        self.assertEqual(self.typed(), [])

    def test_a_slip_whose_key_conflicts_does_not_jam_the_flusher(self):
        # its first try admitted, its answer lost; resent with another body:
        # said already, ticked, and the note after it goes
        self.api.play("POST", "/v1/runs", (409, self.RUNS["key_conflict"]), (202, self.RUNS["accepted"]))
        inbox = Inbox(slip(), slip(42, "[crew] kim done"))
        self.assertEqual(self.flush(inbox)[1], {"ok": True, "sent": 2, "left": 0})
        self.assertEqual([r["key"] for r in self.posts()], ["slip-41", "slip-42"])

    def test_a_lost_answer_s_resend_is_the_first_body(self):
        # the first try admitted, both answers lost; flushed again once the
        # note is "held since": the same body under the key, so Hermes
        # replays the run and it is kept - settled after a crash (BUG-3)
        self.api.drop = 2
        inbox = Inbox(slip())
        self.assertEqual(self.flush(inbox)[1], {"ok": True, "sent": 0, "left": 1})
        old = E.time.strftime("%Y-%m-%d %H:%M:%S", E.time.gmtime(E.time.time() - 600))
        inbox.rows = [dict(slip(), created_at_utc=old)]
        self.assertTrue(E.held_since(inbox.rows[0]))
        self.api.play("POST", "/v1/runs", (200, self.RUNS["replayed"]))
        E.save(E.NO1, dict(E.load(E.NO1), model="sonnet"))  # the pick changed between the tries too
        self.assertEqual(self.flush(inbox)[1], {"ok": True, "sent": 1, "left": 0})
        bodies = [r["body"] for r in self.posts()]
        self.assertEqual((len(bodies), bodies[-1]), (3, bodies[0]), "the resend is the first try's request")
        self.assertEqual([x["run"] for x in H.kept_runs(AID, self.state)], [RUN])
        self.api.play("GET", f"/v1/runs/{RUN}", (200, self.RUNS["unknown"]))
        self.api.play("POST", f"/v1/runs/{RUN}/resolve-unknown", (200, self.RUNS["resolved"]))
        self.assertEqual(H.settle_lost(AID, self.state), 1)
        # a key answered is let go: the next say under it is its own body
        self.api.play("POST", "/v1/runs", (202, self.RUNS["accepted"]))
        H.say(AID, "another", "slip-41", "opus", "high", self.state)
        self.assertEqual(self.posts()[-1]["body"]["input"], "another")

    def test_a_note_that_meets_down_stays_in_the_inbox(self):
        inbox = Inbox(slip())
        with mock.patch.dict(os.environ, {"LCARS_HERMES_API": dead_url()}):
            self.assertEqual(self.flush(inbox)[1], {"ok": True, "sent": 0, "left": 1})
        self.assertEqual(self.typed(), [])

    def settled(self):
        self.keep("run_unknown01")
        self.api.play("GET", "/v1/runs/run_unknown01", (200, self.RUNS["unknown"]))
        self.api.play("POST", "/v1/runs/run_unknown01/resolve-unknown", (200, self.RUNS["resolved"]))
        self.api.seen.clear()

    def test_a_lost_run_settled_at_the_flusher_s_head_and_in_watch(self):
        self.settled()
        self.flush(Inbox())
        self.assertIn("/v1/runs/run_unknown01/resolve-unknown", [r["path"] for r in self.api.seen])
        self.settled()

        class Seat:
            locked = staticmethod(lambda state: contextlib.nullcontext())
            read = staticmethod(lambda: (None, {}))
        with mock.patch.object(E, "seat_mod", return_value=Seat), \
                mock.patch.multiple(E, watch_jobs=mock.DEFAULT, watch_seat=mock.DEFAULT, watch_turn=mock.DEFAULT,
                                    jobs_dir=lambda: self.state) as w:
            for f in w.values():
                if isinstance(f, mock.MagicMock):
                    f.return_value = []
            E.watch(act=False)
            self.assertEqual(self.api.seen, [], "a dry run settles nothing")
            E.watch()
        self.assertIn("/v1/runs/run_unknown01/resolve-unknown", [r["path"] for r in self.api.seen])

    def test_a_retitle_says_nothing(self):
        # /rename is the TUI's; through the runs route it would be a model
        # turn per task: the task kept, nothing said, no wish, no waiter
        with mock.patch.object(E, "spawn") as spawn:
            run_verb(E.cmd_retitle, E.NO1, "the deploy's suite")
        spawn.assert_not_called()
        st = E.load(E.NO1)
        self.assertEqual((st["task"], "retitle" in st), ("the deploy's suite", False))
        # a waiter spawned before the switch to Hermes: the wish dropped,
        # nothing said, and a write made while it asked herdr kept (R2-1)
        E.save(E.NO1, dict(st, retitle="tok"))

        def info(n):
            E.save(E.NO1, dict(E.load(E.NO1), compressions=3))
            return {"agent_status": "idle"}
        with mock.patch.object(E.time, "sleep"), mock.patch.object(E, "agent_info", info):
            E.cmd_retitle_wait(E.NO1, "tok")
        self.assertEqual((self.posts(), self.typed()), ([], []))
        st = E.load(E.NO1)
        self.assertEqual((st.get("compressions"), "retitle" in st), (3, False))

    def test_a_slash_command_is_typed_into_the_tab(self):
        # the runs route has no slash dispatch: "/compact" there is a model
        # turn on the words; the tab's TUI, on the same session, runs it (BUG-2)
        self.assertEqual(self.say("/compact"), (0, {"ok": True}))
        self.assertEqual(self.posts(), [])
        self.assertEqual(self.typed(), [("agent", "prompt", E.agent(E.NO1), "/compact")])
        # the tab down: refused saying why, nothing sent anywhere
        self.herdr.clear()
        with mock.patch.object(E, "herdr", lambda *a, **k: (self.herdr.append(a), (None, "agent_not_found: no"))[1]):
            code, o = self.say("/compact")
        self.assertNotEqual(code, 0)
        self.assertIn("Number One's tab", o["error"])
        self.assertEqual(self.posts(), [])

    def test_submit_if_left_returns_at_once(self):
        with mock.patch.object(E, "run", side_effect=AssertionError("read the screen")):
            E.submit_if_left(E.NO1, "[No.1] the build?")
        self.assertEqual(self.herdr, [])


class Nobody(Scratch):
    """AC-10: Number One under Claude Code and an engineer say, poll and
    flush, and the stand-in API is never reached."""

    def test_no_request_but_hermes_s(self):
        cc = "32ff08a1-2ea1-4864-bd70-1c3df62b9fcf"
        E.save(E.NO1, {"name": E.NO1, "session": cc, "hermes_api": cc})
        E.save("obrien", {"name": "obrien", "session": cc})
        typed = []
        with mock.patch.object(E, "herdr", lambda *a, **k: (typed.append(a), ({}, None))[1]), \
                mock.patch.object(E, "agent_info", return_value={"agent_status": "idle"}), \
                mock.patch.object(E, "seat_mod", return_value=Inbox(slip())), \
                mock.patch.multiple(E, submit_if_left=mock.DEFAULT, metric=mock.DEFAULT, msg_post=mock.DEFAULT,
                                    seat_on=lambda: False), \
                mock.patch.object(E.signal, "signal"):
            for name in (E.NO1, "obrien"):
                self.assertEqual(E.prompt_into(name, "[No.1] the build?"), "")
                self.assertEqual(run_verb(E.cmd_poll, name)[0], 0)
            self.assertEqual(run_verb(E.cmd_no1_flush)[0], 0)
            self.assertEqual(E.no1_settle(), 0)
        self.assertEqual(sum(a[:2] == ("agent", "prompt") for a in typed), 3)
        self.assertEqual(self.api.seen, [])


class Key(Runs):
    """AC-9: the bearer in no recording but the placeholder, and in nothing
    the client writes or says: its files, its exceptions, its output."""

    def test_the_recordings_hold_only_the_placeholder(self):
        for p in glob.glob(os.path.join(TESTDATA, "*")):
            with open(p, errors="replace") as f:
                for v in re.findall(r"API_SERVER_KEY=([^\s\"'\\]+)", f.read()):
                    self.assertEqual(v, KEY, p)

    def test_nowhere_the_client_writes_or_says(self):
        r, out, said = api_fixture("runs"), io.StringIO(), []
        self.api.play("POST", "/v1/runs", (202, r["accepted"]))
        self.api.play("GET", f"/v1/runs/{RUN}", (200, api_fixture("run-approval")), (200, r["unknown"]))
        self.api.play("POST", f"/v1/runs/{RUN}/approval", (500, {}))
        self.api.play("GET", f"/api/sessions/{AID}", (200, api_fixture("messages")["session"]))
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            H.say(AID, "[No.1] the key?", "slip-1", "fable", "high", self.state)
            H.sync(AID, self.state)
            H.run_ask(AID, self.state)
            for fn in (lambda: H.answer(AID, self.state, json.dumps(Answer.APPROVAL)),
                       lambda: H.settle_lost(AID, self.state), lambda: H.new_session("number-one")):
                try:
                    fn()
                except (H.Down, LookupError) as e:
                    said.append(str(e))
        self.assertTrue(said)
        self.assertNotIn(KEY, out.getvalue() + " ".join(said))
        for root, _, files in os.walk(self.state):
            for name in files:
                with open(os.path.join(root, name), errors="replace") as f:
                    self.assertNotIn(KEY, f.read(), name)


class PromptInto(unittest.TestCase):
    """The one door for words into a session (no1-hermes-api R1): herdr's
    `agent prompt`, a leading '-' typed after a space (herdr would read it
    as an option), "" or herdr's error back; and every site typing into a
    session goes through it."""
    SITES = ("cmd_say", "cmd_retitle_wait", "clear_session", "tell", "no1_deliver",
             "cmd_refresh", "cmd_refresh_go")

    def typed(self, text, err=None):
        seen = []
        with mock.patch.object(E, "herdr", lambda *a, **k: (seen.append((a, k)), (None, err))[1]):
            why = E.prompt_into("obrien", text)
        return seen, why

    def test_herdr_s_argv_and_the_dash_guard(self):
        self.assertEqual(self.typed("hello"), ([(("agent", "prompt", "eng-obrien", "hello"), {"timeout": 30})], ""))
        self.assertEqual(self.typed("-x")[0][0][0][-1], " -x", "a leading dash typed after a space")
        self.assertEqual(self.typed("hi", err="e: gone")[1], "e: gone")

    def test_every_site_goes_through_it(self):
        import inspect
        src = inspect.getsource(E)
        self.assertEqual(src.count('herdr("agent", "prompt"'), 1, "herdr's prompt only in prompt_into")
        for site in self.SITES:
            self.assertIn("prompt_into(", inspect.getsource(getattr(E, site)), site)


if __name__ == "__main__":
    unittest.main()
