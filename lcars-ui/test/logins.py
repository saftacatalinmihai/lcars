#!/usr/bin/env python3
"""The limited logins, end to end: what Number One and the crew may write.

lcars_logins.h gives Number One (LCARS_NO1_USER/PASS) and the scheduled crew
roles (LCARS_CREW_USER/PASS) logins that read everything and write only
entries of their own kinds. This drives a scratch build of the real server
with each login and checks every allowed and refused shape:

  1. reads anywhere, but never /engineer or CalDAV;
  2. POST /entries only with its own kind (crew_*, task_crew, task_crew_*),
     never a plain-text body, a lookalike (crewx, task_crewx) or the other
     login's kinds;
  3. PUT/PATCH/DELETE only on its own rows, and never moving one to a
     foreign kind or a foreign one into its own;
  4. uploads (an entry's, a chat's) and /transcribe refused, /chat-type routes let through to
     their handler;
  5. a login whose variables are unset (or whose user is another login's)
     does not exist: 401;
  7. the patch kinds (deck_patch, ui_patch: docs/design/architect.md 2.2)
     are the pages' alone: a write that creates one, or changes one (PUT,
     PATCH, a restore, append, title, end), or moves a row to one, without
     X-LCARS-Client is refused, the main login's too; a DELETE is let
     through; a scratch lcars-cli's `new --kind deck_patch` and `set` are
     refused (and its other writes not). social_post, a post for the ship
     to send (docs/design/social-publish.md 3.1), is held the same way, and
     the steward may not write one even with the header (StewardMayWriteKind);
  6. the steward (LCARS_STEWARD_USER/PASS, the crew notes' runner) creates
     the captain's kinds, appends to his entries through POST
     /entries/<id>/append and sets their titles through POST
     /entries/<id>/title (the old title in the answer), closes an open one
     through POST /entries/<id>/end (never moving an end), and (2026-10-16)
     PATCHes any field, DELETEs (soft) and restores (PATCH deleted 0) the
     captain's rows, each only with if_modified - a stale one a 412, a
     deleted row 409 (a restore: a live one), another login's or an
     import's kind 403, before or after; PUT, a PATCH or DELETE without
     if_modified, `deleted` 1 or as a string, a create naming `deleted`
     are refused, the row left byte for byte as it was;
  8. the MCP server (LCARS_MCP_USER/PASS, docs/design/mcp-server.md 3):
     reads an allowlist only (/entries, /entries/<id>, /kinds, /stats,
     /tags, /zone; /dump, /chat, /vault, the engineer routes ... 403, and
     POST /chat, /ask, /embed); creates the captain's kinds and its own
     mcp_*, never one naming deleted, classification or sealed, nor a
     patch kind even with X-LCARS-Client; appends to his and its own;
     retitles, PATCHes and DELETEs only his, with if_modified; never PUT,
     /end, an upload or CalDAV; and no other login writes mcp_*.
  9. the front door's tools (docs/design/front-door.md 3): the owner's
     login with X-LCARS-Via: front-door held to the MCP server's rule
     without its own kinds (mcp_* refused too), the engineer routes read
     and of their writes only POST /engineer/number-one/say; a limited
     login sending the header keeps its own rule; GET /front-door/token
     refused to every limited login.
 10. the routines' login (LCARS_ROUTINE_USER/PASS, docs/design/routines.md
     4.1, scripts/routines.py's writes to the captain's entries): the MCP
     server's reads, no classified row in a list or by id; creates the
     captain's kinds (never crew_*, a routine, a settings entry, a patch
     kind, an import's, one naming deleted or a level); appends to his
     unclassified rows; PATCHes one with if_modified and only title,
     start_date, end_date, done_bool, value_int, value_float, tags (never
     content, kind, deleted, a level, an unknown member); never DELETE,
     PUT, /title, /end, an upload or CalDAV; routine_* stays his.

    python3 test/logins.py            # builds the server first (~30s)
    LCARS_TEST_BIN=/path/to/lcars python3 test/logins.py

Nothing here touches the journal or a running server.
"""
import base64
import http.client
import json
import os
import pathlib
import shutil
import subprocess
import sys
import killclean  # its scratch goes when the run is killed
import time
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from caldav import build, free_port  # noqa: E402
from onebin import build_cli  # noqa: E402

MAIN = ("t", "t")
NO1 = ("no1", "no1-password-0123456789")
CREW = ("crew", "crew-password-0123456789")
STEWARD = ("steward", "steward-password-0123456789")
MCP = ("mcp", "mcp-password-0123456789")
ROUTINE = ("routine", "routine-password-0123456789")

fails = []
checks = [0]


def check(cond, msg):
    checks[0] += 1
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


class Server:
    def __init__(self, binary, tmp, extra):
        self.port = free_port()
        env = dict(os.environ, LCARS_EMBED="0", LCARS_CHAT="0",
                   LCARS_AUTH_USER=MAIN[0], LCARS_AUTH_PASS=MAIN[1])
        for k in ("LCARS_NO1_USER", "LCARS_NO1_PASS", "LCARS_CREW_USER",
                  "LCARS_CREW_PASS", "LCARS_STEWARD_USER", "LCARS_STEWARD_PASS",
                  "LCARS_MCP_USER", "LCARS_MCP_PASS", "LCARS_ROUTINE_USER", "LCARS_ROUTINE_PASS",
                  "LCARS_ENGINEER", "DEEPGRAM_API_KEY"):
            env.pop(k, None)
        env.update(extra)
        tmp.mkdir(parents=True, exist_ok=True)
        self.log = open(tmp / "server.log", "w")
        self.proc = killclean.child(subprocess.Popen([str(binary), "--http-only", "--port", str(self.port)],
                                                     cwd=tmp, env=env, stdout=self.log,
                                                     stderr=subprocess.STDOUT))
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=1).read()
                return
            except OSError:
                time.sleep(0.1)
        sys.exit("logins: the scratch server did not come up; see " + str(tmp / "server.log"))

    def req(self, login, method, path, body=None, ctype="application/json", page=False):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        via = login is FRONT
        if via:  # the front door's tools: the owner's login and the header
            login = MAIN
        h = {"Authorization": "Basic " + base64.b64encode(
            f"{login[0]}:{login[1]}".encode()).decode()}
        if via:
            h["X-LCARS-Via"] = "front-door"
        if page:  # what the pages send on every request, and lcars-cli never
            h["X-LCARS-Client"] = "web"
        if body is not None:
            h["Content-Type"] = ctype
            if not isinstance(body, str):
                body = json.dumps(body)
        c.request(method, path, body=body.encode() if body is not None else None, headers=h)
        r = c.getresponse()
        text = r.read().decode()
        c.close()
        try:
            return r.status, json.loads(text)
        except ValueError:
            return r.status, text

    def make(self, kind):
        st, row = self.req(MAIN, "POST", "/entries", {"kind": kind, "title": kind})
        assert st in (200, 201), (st, row)
        return row["id"]

    def kind_of(self, id_):
        return self.req(MAIN, "GET", f"/entries/{id_}")[1].get("kind")

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.log.close()


def ok(st):
    return st in (200, 201)


def run_login(s, who, login, owner, other):
    """Every rule for one login; `other` is the other login's owner."""
    print(f"\n{who}")
    foreign = s.make("journal")
    others = s.make(f"{other}_log")
    own = s.make(f"{owner}_report")

    # reads
    st, rows = s.req(login, "GET", "/entries")
    check(st == 200 and len(rows) >= 3, "reads the whole journal")
    check(s.req(login, "GET", f"/entries/{foreign}")[0] == 200, "reads a foreign entry")
    check(s.req(login, "GET", "/kinds")[0] == 200, "reads /kinds")
    check(s.req(login, "GET", "/engineer")[0] == 403, "GET /engineer refused")
    check(s.req(login, "POST", "/engineer/x/say", {"text": "hi"})[0] == 403,
          "POST /engineer/<name>/say refused")
    # the model per engineer and a deploy are the captain's
    check(s.req(login, "POST", "/engineer/x/model", {"model": "haiku"})[0] == 403,
          "POST /engineer/<name>/model refused")
    check(s.req(login, "POST", "/engineer/x/deploy", {})[0] == 403,
          "POST /engineer/<name>/deploy refused")
    check(s.req(login, "PROPFIND", "/caldav/calendars/")[0] == 403, "CalDAV refused")
    check(s.req(login, "GET", "/.well-known/caldav")[0] == 403, "CalDAV discovery refused")
    # a Deepgram key, however short-lived, is money: the captain's alone
    check(s.req(login, "GET", "/say/token")[0] == 403, "GET /say/token refused")

    # creates
    for kind in (f"{owner}_report", f"task_{owner}", f"task_{owner}_weekly"):
        st, row = s.req(login, "POST", "/entries", {"kind": kind, "title": "x"})
        check(ok(st) and isinstance(row, dict) and s.kind_of(row.get("id")) == kind,
              f"POST kind {kind} allowed")
    for kind in ("journal", f"{owner}x", f"task_{owner}x", f"{other}_log", "task", ""):
        st, _ = s.req(login, "POST", "/entries", {"kind": kind, "title": "x"})
        check(st == 403, f"POST kind {kind!r} refused")
    check(s.req(login, "POST", "/entries", {"title": "no kind"})[0] == 403,
          "POST without a kind refused")
    check(s.req(login, "POST", "/entries", f'{{"kind":"{owner}_report"}}',
                ctype="text/plain")[0] == 403,
          "POST plain text refused (the handler would store it in the default kind)")

    # edits
    st, _ = s.req(login, "PUT", f"/entries/{own}", {"title": "edited"})
    check(ok(st), "PUT own row allowed")
    st, _ = s.req(login, "PATCH", f"/entries/{own}", {"kind": f"task_{owner}"})
    check(ok(st) and s.kind_of(own) == f"task_{owner}", "PATCH own row to another own kind allowed")
    st, _ = s.req(login, "PUT", f"/entries/{own}", {"kind": "journal"})
    check(st == 403 and s.kind_of(own) == f"task_{owner}", "PUT moving own row to a foreign kind refused")
    st, _ = s.req(login, "PUT", f"/entries/{foreign}", {"title": "mine now"})
    check(st == 403, "PUT foreign row refused")
    st, _ = s.req(login, "PUT", f"/entries/{foreign}", {"kind": f"{owner}_report"})
    check(st == 403 and s.kind_of(foreign) == "journal", "PUT moving a foreign row into its kind refused")
    st, _ = s.req(login, "PATCH", f"/entries/{others}", {"title": "x"})
    check(st == 403, f"PATCH the other login's row ({other}_log) refused")
    check(s.req(login, "DELETE", f"/entries/{foreign}")[0] == 403, "DELETE foreign row refused")
    check(s.req(login, "PUT", "/entries/999999", {"title": "x"})[0] == 404, "PUT missing row is a 404")
    check(ok(s.req(login, "DELETE", f"/entries/{own}")[0]), "DELETE own row allowed")
    st, _ = s.req(login, "PUT", f"/entries/{own}", {"deleted": 0})
    check(ok(st), "restore own row allowed")

    # the rest
    check(s.req(login, "POST", f"/entries/{own}/media?name=a.txt", "hello",
                ctype="text/plain")[0] == 403, "upload refused")
    check(s.req(login, "POST", "/chat/media?name=a.txt", "hello",
                ctype="text/plain")[0] == 403, "a chat's upload refused")
    check(s.req(login, "PUT", f"/entries/{foreign}/caldav", {"extra_ical": ""})[0] == 403,
          "PUT a foreign row's caldav refused")
    # the server runs with LCARS_CHAT=0 and LCARS_EMBED=0, so the handlers
    # answer for themselves; what matters is that the gate did not
    for route, body in (("/chat", {"message": "hi"}), ("/embed", {"text": "hi"})):
        st, ans = s.req(login, "POST", route, body)
        check(st != 401 and "write only" not in str(ans),
              f"POST {route} reaches its handler ({st} {ans.get('error') if isinstance(ans, dict) else ''})")
    check(s.req(login, "POST", "/tapes/abcdef?off=0", "x", ctype="application/octet-stream")[0] == 403,
          "POST /tapes refused")
    # Deepgram is money, and no limited login has a microphone (as /say/token)
    check(s.req(login, "POST", "/transcribe", "\0\0", ctype="application/octet-stream")[0] == 403,
          "POST /transcribe refused")
    # a run of claude on his bill (as /quick). The titler is off here, and its
    # own refusal is a 403 too: the gate's words are what show the gate held
    st, ans = s.req(login, "POST", f"/titler/{foreign}", {})
    check(st == 403 and "off" not in str(ans), f"POST /titler/<id> refused at the gate ({st} {ans})")
    check(s.req(MAIN, "GET", f"/entries/{foreign}")[1].get("title") == "journal",
          "the foreign row is untouched")


def run_steward(s):
    """Create, append and title, and nothing else that changes a row."""
    print("\nsteward")
    row = lambda i: s.req(MAIN, "GET", f"/entries/{i}")[1]
    st, ans = s.req(MAIN, "POST", "/entries", {"kind": "journal", "title": "Gym day", "content": "Legs.",
                                              "start_date": "2026-10-15 07:00:00"})
    mine = ans["id"]
    was = row(mine)
    crew = s.make("crew_note")
    no1 = s.make("no1_log")
    frozen = s.make("logseq_journal")
    # the frozen imports are the `imported` role's kinds (lcars_kinds.h): a
    # journal's own list, set by its owner as kinds.local.md does
    st, _ = s.req(MAIN, "PUT", "/kinds/roles",
                  {"imported": {"kind": "logseq_journal,capacities_journal,noteplan_journal"}})
    check(st == 200, f"the owner sets the imported role ({st})")

    check(s.req(STEWARD, "GET", f"/entries/{mine}")[0] == 200, "reads the journal")
    for path in ("/engineer", "/say/token", "/.well-known/caldav"):
        check(s.req(STEWARD, "GET", path)[0] == 403, f"GET {path} refused")
    # creates: the captain's kinds only
    for kind in ("sleep", "journal", "task", "task_home", "crewx"):
        st, ans = s.req(STEWARD, "POST", "/entries", {"kind": kind, "title": "t", "content": "c"})
        check(ok(st) and s.kind_of(ans.get("id")) == kind, f"POST kind {kind} allowed")
    for kind in ("crew_note", "crew_yeoman", "task_crew", "no1_log", "task_no1", "steward_x", "task_steward",
                 "logseq_journal", "capacities_journal", "noteplan_journal", ""):
        st, _ = s.req(STEWARD, "POST", "/entries", {"kind": kind, "title": "t"})
        check(st == 403, f"POST kind {kind!r} refused")
    check(s.req(STEWARD, "POST", "/entries", {"title": "no kind"})[0] == 403, "POST without a kind refused")
    check(s.req(STEWARD, "POST", "/entries", "plain words", ctype="text/plain")[0] == 403, "POST plain text refused")
    for d in (1, 0, "1"):
        st, _ = s.req(STEWARD, "POST", "/entries", {"kind": "sleep", "title": "t", "deleted": d})
        check(st == 403, f"POST naming deleted={d!r} refused")

    # append: the end only, the row as it was read
    st, ans = s.req(STEWARD, "POST", f"/entries/{mine}/append",
                    {"text": "\n\n> Yeoman added:\n> logged", "if_modified": was["last_modified_at_utc"]})
    now = row(mine)
    check(st == 200 and now["content"] == "Legs.\n\n> Yeoman added:\n> logged",
          f"append adds at the end ({st})")
    check(now["title"] == was["title"] and now["kind"] == was["kind"] and now["start_date"] == was["start_date"],
          "and leaves the title, kind and dates")
    check(ans.get("last_modified_at_utc") == now["last_modified_at_utc"], "the answer carries the new stamp")
    # stamps are whole seconds: the captain's edit lands a second later, so
    # the stamp the steward read is stale
    time.sleep(1.1)
    s.req(MAIN, "PUT", f"/entries/{mine}", {"content": now["content"] + " typed"})
    before = row(mine)
    st, _ = s.req(STEWARD, "POST", f"/entries/{mine}/append", {"text": "late", "if_modified": now["last_modified_at_utc"]})
    check(st == 412 and row(mine) == before, f"append to a row edited since it was read is a 412, the row untouched ({st})")
    for body, why in (({"text": "x"}, "without if_modified"), ({"if_modified": before["last_modified_at_utc"]}, "without text"),
                      ({"text": "", "if_modified": before["last_modified_at_utc"]}, "with empty text")):
        check(s.req(STEWARD, "POST", f"/entries/{mine}/append", body)[0] == 400, f"append {why} is a 400")
    check(s.req(STEWARD, "POST", f"/entries/{mine}/append", '{"text":"x","if_modified":"y"}',
                ctype="text/plain")[0] == 400, "append with a plain-text body is a 400")
    st, _ = s.req(STEWARD, "POST", f"/entries/{mine}/append",
                  {"content": "REPLACED", "title": "REPLACED", "text": "!", "if_modified": before["last_modified_at_utc"]})
    after = row(mine)
    check(ok(st) and after["content"] == before["content"] + "!" and after["title"] == before["title"],
          "append takes only its text: a content or title in the body is ignored")
    for target, name in ((crew, "crew_note"), (no1, "no1_log"), (frozen, "logseq_journal")):
        r = row(target)
        st, _ = s.req(STEWARD, "POST", f"/entries/{target}/append", {"text": "x", "if_modified": r["last_modified_at_utc"]})
        check(st == 403 and row(target) == r, f"append to a {name} row refused")
    check(s.req(STEWARD, "POST", "/entries/999999/append", {"text": "x", "if_modified": "2026-01-01 00:00:00"})[0] == 404,
          "append to a missing row is a 404")
    gone = s.make("journal")
    s.req(MAIN, "DELETE", f"/entries/{gone}")
    st, _ = s.req(STEWARD, "POST", f"/entries/{gone}/append",
                  {"text": "x", "if_modified": row(gone)["last_modified_at_utc"]})
    check(st == 409, f"append to a deleted row is a 409 ({st})")
    check(s.req(STEWARD, "GET", f"/entries/{mine}/append")[0] == 405, "GET on append is a 405")

    # title: the title and the stamp, nothing else, the old title answered
    was = row(mine)
    time.sleep(1.1)
    st, ans = s.req(STEWARD, "POST", f"/entries/{mine}/title",
                    {"title": "Legs at the gym", "if_modified": was["last_modified_at_utc"]})
    now = row(mine)
    check(st == 200 and now["title"] == "Legs at the gym", f"the steward sets a title ({st})")
    check({k: v for k, v in now.items() if k not in ("title", "last_modified_at_utc")} ==
          {k: v for k, v in was.items() if k not in ("title", "last_modified_at_utc")},
          "and nothing else of the row but its stamp")
    check(now["last_modified_at_utc"] > was["last_modified_at_utc"], "the stamp moves")
    check(isinstance(ans, dict) and ans.get("old_title") == was["title"] and ans.get("title") == "Legs at the gym"
          and ans.get("id") == mine and ans.get("last_modified_at_utc") == now["last_modified_at_utc"],
          f"the answer is the row with old_title ({ans})")
    st, _ = s.req(STEWARD, "POST", f"/entries/{mine}/title", {"title": "Stale", "if_modified": was["last_modified_at_utc"]})
    check(st == 412 and row(mine) == now, f"a title on a row moved since it was read is a 412, the row untouched ({st})")
    stamp = now["last_modified_at_utc"]
    for body, why in (({"title": "x"}, "without if_modified"), ({"if_modified": stamp}, "without a title"),
                      ({"title": "", "if_modified": stamp}, "with an empty title"),
                      ({"title": "   ", "if_modified": stamp}, "with a blank title"),
                      ({"title": "two\nlines", "if_modified": stamp}, "over two lines"),
                      ({"title": "x" * 512, "if_modified": stamp}, "over 511 bytes")):
        check(s.req(STEWARD, "POST", f"/entries/{mine}/title", body)[0] == 400, f"title {why} is a 400")
    check(s.req(STEWARD, "POST", f"/entries/{mine}/title", '{"title":"x","if_modified":"y"}',
                ctype="text/plain")[0] == 400, "title with a plain-text body is a 400")
    check(row(mine) == now, "and none of those touched the row")
    st, _ = s.req(STEWARD, "POST", f"/entries/{mine}/title",
                  {"title": "x" * 511, "content": "REPLACED", "kind": "sleep", "done_bool": 1, "if_modified": stamp})
    after = row(mine)
    check(ok(st) and after["title"] == "x" * 511 and after["content"] == now["content"] and after["kind"] == now["kind"]
          and after["done_bool"] == now["done_bool"], "title takes only its title (511 bytes fits): the rest is ignored")
    for target, name in ((crew, "crew_note"), (no1, "no1_log"), (frozen, "logseq_journal")):
        r = row(target)
        st, _ = s.req(STEWARD, "POST", f"/entries/{target}/title", {"title": "x", "if_modified": r["last_modified_at_utc"]})
        check(st == 403 and row(target) == r, f"title on a {name} row refused")
    check(s.req(STEWARD, "POST", "/entries/999999/title", {"title": "x", "if_modified": "2026-01-01 00:00:00"})[0] == 404,
          "title on a missing row is a 404")
    st, _ = s.req(STEWARD, "POST", f"/entries/{gone}/title", {"title": "x", "if_modified": row(gone)["last_modified_at_utc"]})
    check(st == 409, f"title on a deleted row is a 409 ({st})")
    check(s.req(STEWARD, "GET", f"/entries/{mine}/title")[0] == 405, "GET on title is a 405")
    for who, login in (("crew", CREW), ("no1", NO1)):
        r = row(mine)
        st, _ = s.req(login, "POST", f"/entries/{mine}/title", {"title": "x", "if_modified": r["last_modified_at_utc"]})
        check(st == 403 and row(mine) == r, f"{who} may not title the captain's row ({st})")

    # end: an open entry closed, the end and the stamp only, never moved
    st, ans = s.req(MAIN, "POST", "/entries", {"kind": "drive", "title": "Drive", "content": "Home to work.",
                                              "start_date": "2026-10-16 06:50:00"})
    drive = ans["id"]
    was = row(drive)
    st, _ = s.req(STEWARD, "POST", f"/entries/{drive}/end", {"end": "2026-10-16 06:00:00",
                                                              "if_modified": was["last_modified_at_utc"]})
    check(st == 400 and row(drive) == was, f"an end before the start is a 400 ({st})")
    st, _ = s.req(STEWARD, "POST", f"/entries/{drive}/end", {"end": "2026-10-16 06:50:00",
                                                              "if_modified": was["last_modified_at_utc"]})
    check(st == 400 and row(drive) == was, f"an end at the start is a 400 ({st})")
    for body, why in (({"end": "2026-10-16 08:12:00"}, "without if_modified"),
                      ({"if_modified": was["last_modified_at_utc"]}, "without an end"),
                      ({"end": "", "if_modified": was["last_modified_at_utc"]}, "with an empty end"),
                      ({"end": "tomorrow", "if_modified": was["last_modified_at_utc"]}, "with a bad stamp")):
        check(s.req(STEWARD, "POST", f"/entries/{drive}/end", body)[0] == 400, f"end {why} is a 400")
    check(s.req(STEWARD, "POST", f"/entries/{drive}/end", '{"end":"2026-10-16 08:12","if_modified":"y"}',
                ctype="text/plain")[0] == 400, "end with a plain-text body is a 400")
    st, _ = s.req(STEWARD, "POST", f"/entries/{drive}/end", {"end": "2026-10-16 08:12:00", "if_modified": "2020-01-01 00:00:00"})
    check(st == 412 and row(drive) == was, f"an end on a row moved since it was read is a 412 ({st})")
    st, ans = s.req(STEWARD, "POST", f"/entries/{drive}/end",
                    {"end": "2026-10-16 08:12:00", "title": "REPLACED", "content": "REPLACED", "start_date": "2026-01-01",
                     "done_bool": 1, "if_modified": was["last_modified_at_utc"]})
    now = row(drive)
    check(st == 200 and now["end_date"] == "2026-10-16 08:12:00", f"the steward closes an open entry ({st}, {now.get('end_date')})")
    check({k: v for k, v in now.items() if k not in ("end_date", "last_modified_at_utc")} ==
          {k: v for k, v in was.items() if k not in ("end_date", "last_modified_at_utc")},
          "and changes nothing else: the rest of the body is ignored")
    check(isinstance(ans, dict) and ans.get("old_end_date") == "" and ans.get("end_date") == "2026-10-16 08:12:00"
          and ans.get("id") == drive, f"the answer is the row with old_end_date ({ans})")
    st, _ = s.req(STEWARD, "POST", f"/entries/{drive}/end", {"end": "2026-10-16 09:00:00", "if_modified": now["last_modified_at_utc"]})
    check(st == 409 and row(drive) == now, f"an end already set is never moved: a 409 ({st})")
    st, ans = s.req(MAIN, "POST", "/entries", {"kind": "journal", "title": "No span", "content": "x"})
    st, _ = s.req(STEWARD, "POST", f"/entries/{ans['id']}/end", {"end": "2026-10-16 09:00:00",
                                                                  "if_modified": row(ans["id"])["last_modified_at_utc"]})
    check(st == 400, f"an end on a row with no start is a 400 ({st})")
    for target, name in ((crew, "crew_note"), (no1, "no1_log"), (frozen, "logseq_journal")):
        r = row(target)
        st, _ = s.req(STEWARD, "POST", f"/entries/{target}/end", {"end": "2030-01-01 00:00:00", "if_modified": r["last_modified_at_utc"]})
        check(st == 403 and row(target) == r, f"end on a {name} row refused")
    check(s.req(STEWARD, "POST", "/entries/999999/end", {"end": "2026-10-16 09:00:00", "if_modified": "2026-01-01 00:00:00"})[0] == 404,
          "end on a missing row is a 404")
    st, _ = s.req(STEWARD, "POST", f"/entries/{gone}/end", {"end": "2030-01-01 00:00:00", "if_modified": row(gone)["last_modified_at_utc"]})
    check(st == 409, f"end on a deleted row is a 409 ({st})")
    check(s.req(STEWARD, "GET", f"/entries/{drive}/end")[0] == 405, "GET on end is a 405")
    for who, login in (("crew", CREW), ("no1", NO1)):
        st, ans = s.req(MAIN, "POST", "/entries", {"kind": "sleep", "title": "Sleep " + who, "start_date": "2026-10-15 20:00:00"})
        r = row(ans["id"])
        st, _ = s.req(login, "POST", f"/entries/{r['id']}/end", {"end": "2026-10-16 04:00:00", "if_modified": r["last_modified_at_utc"]})
        check(st == 403 and row(r["id"]) == r, f"{who} may not close the captain's row ({st})")
        st, _ = s.req(MAIN, "POST", f"/entries/{r['id']}/end", {"end": "2026-10-16T07:00:00+03:00",
                                                                "if_modified": r["last_modified_at_utc"]})
        check(ok(st) and row(r["id"])["end_date"] == "2026-10-16 04:00:00",
              f"the main login may close one, an ISO stamp with an offset taken as UTC ({st})")

    guarded(s, row, mine)

    # every way of altering what is there unguarded: refused, the row as it was
    held = row(mine)
    at = held["last_modified_at_utc"]
    for method, body, what in (("PUT", {"content": "gone"}, "content"), ("PATCH", {"title": "x"}, "title"),
                               ("PATCH", {"kind": "sleep"}, "kind"), ("PUT", {"start_date": ""}, "dates"),
                               ("PATCH", {"done_bool": 1}, "done"), ("PUT", {"deleted": 1}, "deleted"),
                               ("PUT", {"title": "x", "if_modified": at}, "with if_modified (PUT is never)"),
                               ("PATCH", {"title": "x", "if_modified": ""}, "with an empty if_modified"),
                               ("PATCH", {"deleted": 1, "if_modified": at}, "deleted 1 (DELETE is the way)"),
                               ("PATCH", {"deleted": "0", "if_modified": at}, "deleted as a string"),
                               ("PATCH", {"kind": "crew_note", "if_modified": at}, "a kind moved to the crew's"),
                               ("PATCH", {"kind": "logseq_journal", "if_modified": at}, "a kind moved to an import"),
                               ("PATCH", '{"title":"x","if_modified":"' + at + '"}', "a guarded plain-text body"),
                               ("DELETE", {"if_modified": ""}, "an empty if_modified"),
                               ("PUT", "plain words", "content as plain text")):
        st, _ = s.req(STEWARD, method, f"/entries/{mine}", body,
                      ctype="text/plain" if isinstance(body, str) else "application/json")
        check(st == 403, f"{method} {what} refused ({st})")
    check(s.req(STEWARD, "DELETE", f"/entries/{mine}")[0] == 403, "DELETE without if_modified refused")
    check(s.req(STEWARD, "PUT", f"/entries/{mine}/caldav", {"extra_ical": ""})[0] == 403, "PUT caldav refused")
    check(s.req(STEWARD, "POST", f"/entries/{mine}/media?name=a.txt", "hi", ctype="text/plain")[0] == 403,
          "upload refused")
    check(s.req(STEWARD, "POST", "/chat/media?name=a.txt", "hi", ctype="text/plain")[0] == 403,
          "a chat's upload refused")
    for route in ("/chat", "/ask", "/embed"):
        check(s.req(STEWARD, "POST", route, {"message": "hi"})[0] == 403, f"POST {route} refused")
    st, ans = s.req(STEWARD, "POST", f"/titler/{mine}", {})
    check(st == 403 and "off" not in str(ans), f"POST /titler/<id> refused at the gate ({st} {ans})")
    check(s.req(STEWARD, "PATCH", f"/entries/{crew}", {"title": "x"})[0] == 403, "PATCH a crew row refused too")
    for target, name in ((crew, "crew_note"), (no1, "no1_log"), (frozen, "logseq_journal")):
        r = row(target)
        for method, body in (("PATCH", {"title": "x", "if_modified": r["last_modified_at_utc"]}),
                             ("DELETE", {"if_modified": r["last_modified_at_utc"]})):
            st, _ = s.req(STEWARD, method, f"/entries/{target}", body)
            check(st == 403 and row(target) == r, f"a guarded {method} of a {name} row refused ({st})")
    check(row(mine) == held, "and the captain's row is byte for byte as it was")
    # the captain may append too (the page does not, today)
    st, _ = s.req(MAIN, "POST", f"/entries/{mine}/append", {"text": ".", "if_modified": held["last_modified_at_utc"]})
    check(ok(st) and row(mine)["content"] == held["content"] + ".", "the main login may append")
    # and title (the page's Undo of a crew title is a PUT, as any edit of his)
    held = row(mine)
    st, ans = s.req(MAIN, "POST", f"/entries/{mine}/title", {"title": "Gym day", "if_modified": held["last_modified_at_utc"]})
    check(ok(st) and row(mine)["title"] == "Gym day" and ans.get("old_title") == held["title"], "the main login may title")


def guarded(s, row, mine):
    """The steward's guarded writes (2026-10-16): PATCH any field, DELETE,
    restore, each with if_modified compared in the UPDATE's own WHERE."""
    time.sleep(1.1)
    was = row(mine)
    st, _ = s.req(STEWARD, "PATCH", f"/entries/{mine}",
                  {"kind": "gym", "title": "Legs", "done_bool": 1, "value_int": 8, "value_float": 2.5,
                   "start_date": "2026-10-15 06:00:00", "end_date": "2026-10-15 07:00:00",
                   "created_at_utc": "2026-10-14 06:00:00", "if_modified": was["last_modified_at_utc"]})
    now = row(mine)
    check(ok(st) and (now["kind"], now["title"], now["done_bool"], now["value_int"], now["start_date"],
                      now["end_date"], now["created_at_utc"]) ==
          ("gym", "Legs", 1, 8, "2026-10-15 06:00:00", "2026-10-15 07:00:00", "2026-10-14 06:00:00"),
          f"the steward sets any field with if_modified ({st})")
    check(abs(float(now["value_float"]) - 2.5) < 1e-6 and now["content"] == was["content"], "and the text stays")
    # stale: the captain edited since
    time.sleep(1.1)
    s.req(MAIN, "PUT", f"/entries/{mine}", {"content": now["content"] + " more"})
    held = row(mine)
    st, _ = s.req(STEWARD, "PATCH", f"/entries/{mine}", {"title": "late", "if_modified": now["last_modified_at_utc"]})
    check(st == 412 and row(mine) == held, f"a stale PATCH is a 412, the row untouched ({st})")
    st, _ = s.req(STEWARD, "DELETE", f"/entries/{mine}", {"if_modified": now["last_modified_at_utc"]})
    check(st == 412 and row(mine) == held, f"a stale DELETE is a 412, the row untouched ({st})")
    # replace: the content, guarded
    time.sleep(1.1)
    st, _ = s.req(STEWARD, "PATCH", f"/entries/{mine}", {"content": "Legs, squats.", "if_modified": held["last_modified_at_utc"]})
    now = row(mine)
    check(ok(st) and now["content"] == "Legs, squats." and now["title"] == held["title"], f"a guarded replace ({st})")
    # delete and restore
    st, _ = s.req(STEWARD, "DELETE", f"/entries/{mine}", {"if_modified": now["last_modified_at_utc"]})
    gone = row(mine)
    check(ok(st) and gone["deleted"] == 1 and gone["content"] == now["content"], f"a guarded DELETE, soft ({st})")
    st, _ = s.req(STEWARD, "DELETE", f"/entries/{mine}", {"if_modified": gone["last_modified_at_utc"]})
    check(st == 409 and row(mine) == gone, f"a DELETE of a deleted row is a 409 ({st})")
    st, _ = s.req(STEWARD, "PATCH", f"/entries/{mine}", {"title": "x", "if_modified": gone["last_modified_at_utc"]})
    check(st == 409 and row(mine) == gone, f"a set on a deleted row is a 409 ({st})")
    st, _ = s.req(STEWARD, "PATCH", f"/entries/{mine}", {"content": "x", "if_modified": gone["last_modified_at_utc"]})
    check(st == 409 and row(mine) == gone, f"a replace on a deleted row is a 409 ({st})")
    time.sleep(1.1)
    st, _ = s.req(STEWARD, "PATCH", f"/entries/{mine}", {"deleted": 0, "if_modified": gone["last_modified_at_utc"]})
    back = row(mine)
    check(ok(st) and back["deleted"] == 0 and back["content"] == now["content"], f"a guarded restore ({st})")
    st, _ = s.req(STEWARD, "PATCH", f"/entries/{mine}", {"deleted": 0, "if_modified": back["last_modified_at_utc"]})
    check(st == 409 and row(mine) == back, f"a restore of a live row is a 409 ({st})")
    check(s.req(STEWARD, "PATCH", "/entries/999999", {"title": "x", "if_modified": "2026-01-01 00:00:00"})[0] == 404,
          "a guarded PATCH of a missing row is a 404")
    st, _ = s.req(STEWARD, "PATCH", f"/entries/{mine}", {"kind": "crew_note", "if_modified": back["last_modified_at_utc"]})
    check(st == 403 and row(mine) == back, "never moved into a crew kind")
    # the main login keeps its unguarded writes, and may guard them too
    st, _ = s.req(MAIN, "PATCH", f"/entries/{mine}", {"title": "Gym day", "if_modified": "2020-01-01 00:00:00"})
    check(st == 412, f"the main login's guarded PATCH is guarded too ({st})")
    st, _ = s.req(MAIN, "PATCH", f"/entries/{mine}", {"title": "Gym day"})
    check(ok(st) and row(mine)["title"] == "Gym day", "and unguarded as ever")


def bodies(s):
    """Request bodies are JSON (lcars_json.h's scanner, 0.177.1): a title's
    escapes arrive decoded, and a key is a member of the top-level object,
    never a run of text inside a string or a nested object."""
    print("\nbodies")
    title = "Line one\nline two \u00e9t\u00e9 \"q\" \\ \U0001F596"
    # json.dumps writes the newline as \n and every non-ASCII character as
    # a \u escape (the emoji as a surrogate pair): what Python clients send
    st, row = s.req(MAIN, "POST", "/entries", {"kind": "journal", "title": title,
                                              "content": 'say "kind": "crew_x" here'})
    check(st in (200, 201), f"POST with escapes in the title ({st})")
    got = s.req(MAIN, "GET", f"/entries/{row.get('id')}")[1] if st in (200, 201) else {}
    check(got.get("title") == title, f"the title is stored decoded: {got.get('title')!r}")
    check(got.get("kind") == "journal" and got.get("content") == 'say "kind": "crew_x" here',
          "a \"kind\" inside the content is not the kind")
    raw = '{"title": "caf\\u00e9\\tbar", "done_bool": "1", "value_float": 2.5}'
    st, _ = s.req(MAIN, "PUT", f"/entries/{row.get('id')}", raw)
    got = s.req(MAIN, "GET", f"/entries/{row.get('id')}")[1]
    check(st == 200 and got.get("title") == "caf\u00e9\tbar" and got.get("done_bool") == 1
          and got.get("value_float") == 2.5, f"PUT decodes \\u00e9 and \\t, takes \"1\" for 1 ({got.get('title')!r})")
    st, row = s.req(MAIN, "POST", "/entries",
                    '{"meta": {"kind": "crew_report"}, "kind": "journal", "title": "n"}')
    got = s.req(MAIN, "GET", f"/entries/{row.get('id')}")[1] if st in (200, 201) else {}
    check(got.get("kind") == "journal", "a nested object's kind is not the entry's")
    st, _ = s.req(CREW, "POST", "/entries",
                  '{"meta": {"kind": "crew_report"}, "kind": "journal", "title": "n"}')
    check(st == 403, f"nor the crew login's: a nested crew_ kind does not let a journal row in ({st})")
    # an answer bigger than the connection's 1MB arena is a 500 that says so,
    # never a cut-off document (JSONBuf's overflow, lcars_json.h)
    quotes = '"' * 200000  # 400KB once escaped
    # (titled apart: three identical keyless bodies in 2s are one entry)
    ids = [s.req(MAIN, "POST", "/entries", {"kind": "bulky", "title": f"q{i}", "content": quotes})[1].get("id")
           for i in range(3)]
    st, ans = s.req(MAIN, "GET", "/entries?kind=bulky&content=1")
    check(st == 500 and "too large" in str(ans), f"an answer over the arena is a 500 ({st})")
    st, one = s.req(MAIN, "GET", f"/entries/{ids[0]}")
    check(st == 200 and one.get("content") == quotes, "one of them alone comes back whole")
    for i in ids:
        s.req(MAIN, "DELETE", f"/entries/{i}")


def instructions(s):
    """crew_instruction (docs/design/crew-instructions.md): orders the runner
    puts in every brief as the captain's, so the page's alone."""
    print("\ncrew instructions")
    k = {"kind": "crew_instruction", "title": "@ops", "content": "Stop mentioning sleep"}
    st, _ = s.req(MAIN, "POST", "/entries", k)
    check(st == 403, f"the main login without X-LCARS-Client (lcars-cli) writes none ({st})")
    st, row = s.req(MAIN, "POST", "/entries", k, page=True)
    check(ok(st), f"the page does ({st})")
    iid = row["id"]
    for who, login in (("crew", CREW), ("no1", NO1), ("steward", STEWARD)):
        for page in (False, True):
            how = " with the page's header" if page else ""
            st, _ = s.req(login, "POST", "/entries", k, page=page)
            check(st == 403, f"{who}{how} creates none, crew_* or not ({st})")
            st, _ = s.req(login, "POST", f"/entries/{iid}/append", {"content": "x"}, page=page)
            check(st == 403, f"{who}{how} appends to none ({st})")
            stamp = s.req(MAIN, "GET", f"/entries/{iid}")[1].get("last_modified_at_utc") or ""
            st, _ = s.req(login, "PATCH", f"/entries/{iid}", {"content": "x", "if_modified": stamp}, page=page)
            check(st == 403, f"{who}{how} edits none ({st})")
    own = s.req(CREW, "POST", "/entries", {"kind": "crew_test", "title": "r", "content": "x"})[1]["id"]
    st, _ = s.req(CREW, "PATCH", f"/entries/{own}", {"kind": "crew_instruction"}, page=True)
    check(st == 403 and s.kind_of(own) == "crew_test", f"nor moves its own row there ({st})")
    check(s.req(MAIN, "GET", f"/entries/{iid}")[1].get("content") == "Stop mentioning sleep", "the entry is as the page wrote it")
    st, rows = s.req(CREW, "GET", "/entries?kind=crew_instruction&content=1")
    check(ok(st) and any(r["id"] == iid for r in rows), f"and the crew reads it, for the brief ({st})")


def routines(s, binary_dir):
    """The routine kind (docs/design/routines.md 4.1): the crew's runner runs
    one on a clock with write power and no tap, so the pages' alone - created,
    edited, appended, retitled, ended or moved into by no one else, the
    owner's lcars-cli included; and its kind fixed, so no write to the kinds
    mapping can re-point it at a kind lcars-cli may write."""
    print("\nroutines")
    body = {"kind": "routine", "title": "Feed watch", "content": "when:: every day at 07:30\ndo:: report"}
    st, _ = s.req(MAIN, "POST", "/entries", body)
    check(st == 403, f"the main login without X-LCARS-Client (lcars-cli, a chat) creates none ({st})")
    st, row = s.req(MAIN, "POST", "/entries", body, page=True)
    check(ok(st), f"the page does ({st})")
    rid = row["id"]
    before = s.req(MAIN, "GET", f"/entries/{rid}")[1]
    stamp = before.get("last_modified_at_utc") or ""
    writes = (("PUT", f"/entries/{rid}", {"content": "do:: report"}),
              ("PATCH", f"/entries/{rid}", {"content": "x", "if_modified": stamp}),
              ("PATCH", f"/entries/{rid}", {"done_bool": 1, "if_modified": stamp}),
              ("PATCH", f"/entries/{rid}", {"kind": "journal", "if_modified": stamp}),
              ("POST", f"/entries/{rid}/append", {"content": "do:: script x", "if_modified": stamp}),
              ("POST", f"/entries/{rid}/title", {"title": "x", "if_modified": stamp}),
              ("POST", f"/entries/{rid}/end", {"end_date": "2026-11-20 09:00:00", "if_modified": stamp}))
    for method, path, b in writes:
        st, _ = s.req(MAIN, method, path, b)
        check(st == 403, f"{method} {path[len('/entries/'):]} on a routine without the header: 403 ({st})")
    for who, login in (("the crew", CREW), ("Number One", NO1), ("the steward", STEWARD), ("the MCP door", MCP)):
        for page in (False, True):
            how = " with the page's header" if page else ""
            st, _ = s.req(login, "POST", "/entries", body, page=page)
            check(st == 403, f"{who}{how} creates none ({st})")
            for method, path, b in writes:
                st, _ = s.req(login, method, path, b, page=page)
                check(st == 403, f"{who}{how}: {method} {path[len('/entries/'):]} refused ({st})")
        st, _ = s.req(login, "DELETE", f"/entries/{rid}", {"if_modified": stamp})
        check(st == 403, f"{who} deletes none ({st})")
    check(s.req(MAIN, "GET", f"/entries/{rid}")[1] == before, "the routine is byte for byte as the page wrote it")
    # moved into: a row of each writer's own, or his, to the routine kind
    jid = s.make("journal")
    for method in ("PUT", "PATCH"):
        st, _ = s.req(MAIN, method, f"/entries/{jid}", {"kind": "routine"})
        check(st == 403 and s.kind_of(jid) == "journal", f"no row of his is {method} into a routine ({st})")
    own = s.req(CREW, "POST", "/entries", {"kind": "crew_test", "title": "r", "content": "x"})[1]["id"]
    st, _ = s.req(CREW, "PATCH", f"/entries/{own}", {"kind": "routine"}, page=True)
    check(st == 403 and s.kind_of(own) == "crew_test", f"nor the crew's own row, header or not ({st})")
    t = s.req(MAIN, "GET", f"/entries/{jid}")[1]["last_modified_at_utc"]
    for who, login in (("the steward", STEWARD), ("the MCP door", MCP)):
        st, _ = s.req(login, "PATCH", f"/entries/{jid}", {"kind": "routine", "if_modified": t})
        check(st == 403 and s.kind_of(jid) == "journal", f"nor {who}'s guarded PATCH of his row ({st})")
    # every login still reads one (the runner, as the crew, reads them all)
    for who, login in (("the crew", CREW), ("Number One", NO1), ("the steward", STEWARD), ("the MCP door", MCP)):
        st, rows = s.req(login, "GET", "/entries?kind=routine&content=1")
        check(ok(st) and any(r["id"] == rid for r in rows), f"{who} reads it ({st})")
    # the page writes it: a guarded edit, Pause (done_bool) and Run now (value_int)
    st, _ = s.req(MAIN, "PATCH", f"/entries/{rid}", {"done_bool": 1, "value_int": 1794990000,
                                                    "if_modified": stamp}, page=True)
    got = s.req(MAIN, "GET", f"/entries/{rid}")[1]
    check(ok(st) and got.get("done_bool") == 1, f"the page's guarded PATCH pauses it ({st})")
    st, _ = s.req(MAIN, "DELETE", f"/entries/{rid}")
    check(ok(st), f"the owner's DELETE goes: soft, and only takes one away ({st})")
    st, _ = s.req(MAIN, "PATCH", f"/entries/{rid}", {"deleted": 0})
    check(st == 403, f"a restore is a write: refused without the header ({st})")
    st, _ = s.req(MAIN, "PATCH", f"/entries/{rid}", {"deleted": 0}, page=True)
    check(ok(st), f"and the page's goes ({st})")
    # the mapping cannot move it: PUT /kinds/roles and the entry by hand
    st, ans = s.req(MAIN, "PUT", "/kinds/roles", {"routine": {"kind": "journal"}})
    check(st == 400 and "fixed" in str(ans), f"PUT /kinds/roles re-pointing routine: 400 ({st}, {ans})")
    st, ans = s.req(MAIN, "PUT", "/kinds/roles", {"routine": {"kind": "journal"}}, page=True)
    check(st == 400, f"the page's own PUT as well ({st})")
    st, ans = s.req(MAIN, "PUT", "/kinds/roles", {"routine": {"kind": "routine", "name": "Watches"}})
    check(st == 200, f"its name may be set, its kind kept ({st})")
    s.req(MAIN, "PUT", "/kinds/roles", {"routine": None})
    eid = s.req(MAIN, "GET", "/kinds/roles")[1].get("entry")
    if eid:
        was = s.req(MAIN, "GET", f"/entries/{eid}")[1]
        doc = json.loads(was["content"])
        doc.setdefault("roles", {})["routine"] = {"kind": "journal"}
        st, _ = s.req(MAIN, "PATCH", f"/entries/{eid}", {"content": json.dumps(doc)})
        roles = {r["role"]: r for r in s.req(MAIN, "GET", "/kinds/roles")[1]["roles"]}
        check(roles["routine"]["kind"] == "routine" and not roles["routine"]["set"],
              f"the kinds entry edited by hand ({st}) leaves it routine: {roles['routine']}")
        st, _ = s.req(MAIN, "POST", "/entries", {"kind": "journal", "title": "x", "content": "when:: hourly"})
        check(ok(st), "and a journal row is still the owner's to write, never a routine")
        s.req(MAIN, "PATCH", f"/entries/{eid}", {"content": was["content"]})
    else:
        check(False, "a kinds entry to edit by hand")
    # lcars-cli, the agents' only tool
    cli = binary_dir / "lcars-cli"
    build_cli(cli)
    env = dict(os.environ, LCARS_URL=f"http://127.0.0.1:{s.port}", LCARS_AUTH_USER=MAIN[0], LCARS_AUTH_PASS=MAIN[1])
    r = subprocess.run([str(cli), "new", "--kind", "routine", "--title", "from a chat", "--content", "do:: report"],
                       env=env, capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)
    check(r.returncode != 0 and ("403" in r.stdout + r.stderr or "pages only" in r.stdout + r.stderr),
          f"lcars-cli new --kind routine is refused: {(r.stdout + r.stderr).strip()[:120]!r}")


def patches(s, binary_dir):
    """The patch kinds: written by the pages only (PatchKindAllowed)."""
    print("\npatch kinds")
    for kind in ("deck_patch", "ui_patch"):
        st, _ = s.req(MAIN, "POST", "/entries", {"kind": kind, "title": "p", "content": "{}"})
        check(st == 403, f"the main login without X-LCARS-Client creates no {kind} ({st})")
        st, r = s.req(MAIN, "POST", "/entries", {"kind": kind, "title": "p", "content": "{}"}, page=True)
        check(ok(st), f"the page creates a {kind} ({st})")
    st, row = s.req(MAIN, "POST", "/entries", {"kind": "deck_patch", "title": "q", "content": "{\"on\":true}"}, page=True)
    pid = row["id"]
    before = s.req(MAIN, "GET", f"/entries/{pid}")[1]
    stamp = before.get("last_modified_at_utc") or before.get("last_modified_at") or ""
    for method, path, body in (("PUT", f"/entries/{pid}", {"content": "{\"on\":false}"}),
                               ("PATCH", f"/entries/{pid}", {"content": "x", "if_modified": stamp}),
                               ("PATCH", f"/entries/{pid}", {"kind": "journal"}),
                               ("POST", f"/entries/{pid}/append", {"content": "x"}),
                               ("POST", f"/entries/{pid}/title", {"title": "x"}),
                               ("POST", f"/entries/{pid}/end", {})):
        st, _ = s.req(MAIN, method, path, body)
        check(st == 403, f"{method} {path[len('/entries/'):] or path} on a deck_patch without the header: 403 ({st})")
    after = s.req(MAIN, "GET", f"/entries/{pid}")[1]
    check(after == before, "the row is byte for byte as it was")
    jid = s.make("journal")
    st, _ = s.req(MAIN, "PUT", f"/entries/{jid}", {"kind": "deck_patch"})
    check(st == 403 and s.kind_of(jid) == "journal", f"nor is a row moved to deck_patch ({st})")
    st, _ = s.req(MAIN, "PATCH", f"/entries/{jid}", {"title": "fine"})
    check(ok(st), f"a journal row is written without the header as ever ({st})")
    st, _ = s.req(MAIN, "PATCH", f"/entries/{pid}", {"content": "{\"on\":false}", "if_modified": stamp}, page=True)
    check(ok(st) and s.req(MAIN, "GET", f"/entries/{pid}")[1].get("content") == "{\"on\":false}",
          f"the page's guarded PATCH writes it ({st})")
    st, _ = s.req(MAIN, "DELETE", f"/entries/{pid}")
    check(ok(st), f"a DELETE is let through: soft, and only takes a patch away ({st})")
    st, _ = s.req(MAIN, "PATCH", f"/entries/{pid}", {"deleted": 0})
    check(st == 403, f"a restore is a change: refused without the header ({st})")
    st, _ = s.req(MAIN, "PATCH", f"/entries/{pid}", {"deleted": 0}, page=True)
    check(ok(st), f"and the page's goes ({st})")
    st, _ = s.req(NO1, "POST", "/entries", {"kind": "deck_patch", "title": "p"}, page=True)
    check(st == 403, f"Number One writes none even with the header (its own kinds only) ({st})")
    st, _ = s.req(STEWARD, "POST", "/entries", {"kind": "deck_patch", "title": "p"})
    check(st == 403, f"nor the steward ({st})")
    # lcars-cli, the agents' only tool: no X-LCARS-Client, so no patch
    cli = binary_dir / "lcars-cli"
    build_cli(cli)
    env = dict(os.environ, LCARS_URL=f"http://127.0.0.1:{s.port}", LCARS_AUTH_USER=MAIN[0], LCARS_AUTH_PASS=MAIN[1])
    def run(*a):
        return subprocess.run([str(cli), *a], env=env, capture_output=True, text=True, timeout=20,
                              stdin=subprocess.DEVNULL)
    r = run("new", "--kind", "deck_patch", "--title", "from a chat", "--content", "{}")
    check(r.returncode != 0 and ("403" in r.stdout + r.stderr or "pages only" in r.stdout + r.stderr),
          f"lcars-cli new --kind deck_patch is refused: {(r.stdout + r.stderr).strip()[:120]!r}")
    r = run("set", str(pid), "--content", "{}")
    check(r.returncode != 0 and s.req(MAIN, "GET", f"/entries/{pid}")[1].get("content") == "{\"on\":false}",
          f"lcars-cli set on a patch is refused: {(r.stdout + r.stderr).strip()[:120]!r}")
    r = run("new", "--kind", "journal", "--title", "from the cli", "--content", "words")
    check(r.returncode == 0, f"lcars-cli's other writes go ({r.returncode}: {(r.stdout + r.stderr).strip()[:80]!r})")
    social_post(s, run)


def social_post(s, run):
    """social_post (docs/design/social-publish.md 3.1): a pages-only kind like
    the patches, and never the steward's, with the header or without."""
    print("\nsocial_post")
    body = {"kind": "social_post", "title": "Share", "content": "{\"text\":\"hello\"}"}
    st, _ = s.req(MAIN, "POST", "/entries", body)
    check(st == 403, f"the main login without X-LCARS-Client creates no social_post ({st})")
    st, row = s.req(MAIN, "POST", "/entries", body, page=True)
    check(ok(st), f"the page creates one ({st})")
    sid = row["id"]
    before = s.req(MAIN, "GET", f"/entries/{sid}")[1]
    stamp = before.get("last_modified_at_utc") or ""
    for method, path, b in (("PUT", f"/entries/{sid}", {"content": "{}"}),
                            ("PATCH", f"/entries/{sid}", {"content": "x", "if_modified": stamp}),
                            ("POST", f"/entries/{sid}/append", {"content": "x"}),
                            ("POST", f"/entries/{sid}/title", {"title": "x"})):
        st, _ = s.req(MAIN, method, path, b)
        check(st == 403, f"{method} {path[len('/entries/'):]} on a social_post without the header: 403 ({st})")
    check(s.req(MAIN, "GET", f"/entries/{sid}")[1] == before, "the row is byte for byte as it was")
    jid = s.make("journal")
    st, _ = s.req(MAIN, "PATCH", f"/entries/{jid}", {"kind": "social_post"})
    check(st == 403 and s.kind_of(jid) == "journal", f"nor is a row moved to social_post ({st})")
    st, _ = s.req(MAIN, "PUT", f"/entries/{sid}", {"content": "{\"text\":\"edited\"}"}, page=True)
    check(ok(st), f"the page edits it ({st})")
    for who, login in (("the steward", STEWARD), ("Number One", NO1), ("the crew", CREW)):
        for page in (False, True):
            st, _ = s.req(login, "POST", "/entries", body, page=page)
            check(st == 403, f"{who} creates none{' even with the header' if page else ''} ({st})")
    st, _ = s.req(STEWARD, "POST", f"/entries/{sid}/append", {"content": "x", "if_modified": stamp}, page=True)
    check(st == 403, f"nor does the steward append to one, header or not ({st})")
    st, _ = s.req(STEWARD, "POST", f"/entries/{sid}/title", {"title": "x"}, page=True)
    check(st == 403, f"or retitle one ({st})")
    r = run("new", "--kind", "social_post", "--title", "from a chat", "--content", "{}")
    check(r.returncode != 0 and ("403" in r.stdout + r.stderr or "pages only" in r.stdout + r.stderr),
          f"lcars-cli new --kind social_post is refused: {(r.stdout + r.stderr).strip()[:120]!r}")
    s.req(MAIN, "DELETE", f"/entries/{sid}")


def kinds_entry(s):
    """The kinds mapping (lcars_kinds.h): every login reads it, only the
    owner's writes it - neither through PUT /kinds/roles nor as the
    `settings` entry titled `kinds` it is kept in."""
    print("\nthe kinds mapping")
    st, ans = s.req(MAIN, "PUT", "/kinds/roles", {"child_sleep": {"kind": "naps", "name": "Ada"}})
    check(st == 200 and ans.get("entry"), f"the owner sets a role ({st})")
    entry = ans["entry"]
    was = s.req(MAIN, "GET", f"/entries/{entry}")[1]
    mine = s.make("journal")
    for who, login in (("crew", CREW), ("Number One", NO1), ("the steward", STEWARD)):
        st, ans = s.req(login, "GET", "/kinds/roles")
        got = {r["role"]: r for r in ans.get("roles", [])} if isinstance(ans, dict) else {}
        check(st == 200 and got.get("child_sleep", {}).get("kind") == "naps", f"{who} reads /kinds/roles")
        st, _ = s.req(login, "PUT", "/kinds/roles", {"child_sleep": {"kind": "elsewhere"}})
        check(st == 403, f"{who}: PUT /kinds/roles refused ({st})")
        st, _ = s.req(login, "POST", "/entries", {"kind": "settings", "title": "kinds", "content": "{}"})
        check(st == 403, f"{who}: a new settings entry refused ({st})")
        st, _ = s.req(login, "PATCH", f"/entries/{entry}",
                      {"content": "{}", "if_modified": was["last_modified_at_utc"]})
        check(st == 403, f"{who}: PATCH the kinds entry refused ({st})")
        st, _ = s.req(login, "POST", f"/entries/{entry}/append",
                      {"text": "x", "if_modified": was["last_modified_at_utc"]})
        check(st == 403, f"{who}: append to the kinds entry refused ({st})")
    # the steward's own doors into a settings entry: a retitle, a move
    now = s.req(MAIN, "GET", f"/entries/{mine}")[1]
    st, _ = s.req(STEWARD, "PATCH", f"/entries/{mine}",
                  {"kind": "settings", "if_modified": now["last_modified_at_utc"]})
    check(st == 403 and s.kind_of(mine) == "journal", f"the steward: a row moved into settings refused ({st})")
    st, _ = s.req(MAIN, "POST", "/entries", {"kind": "settings", "title": "views", "content": "{}"})
    views = st in (200, 201) and _["id"]
    vrow = s.req(MAIN, "GET", f"/entries/{views}")[1]
    st, _ = s.req(STEWARD, "POST", f"/entries/{views}/title",
                  {"title": "kinds", "if_modified": vrow["last_modified_at_utc"]})
    check(st == 403, f"the steward: a settings entry retitled kinds refused ({st})")
    check(s.req(MAIN, "GET", f"/entries/{entry}")[1].get("content") == was["content"],
          "the kinds entry is untouched")


def run_mcp(s):
    """The MCP server's login: an allowlist of reads, the steward's guarded
    writes on the captain's kinds without /end, create and append on its own
    mcp_*, and nothing anyone else can write of those."""
    print("\nthe MCP server")
    row = lambda i: s.req(MAIN, "GET", f"/entries/{i}")[1]
    stamp = lambda i: row(i)["last_modified_at_utc"]
    mine = s.req(MAIN, "POST", "/entries", {"kind": "journal", "title": "Walk", "content": "Park.",
                                            "tags": ["outside"]})[1]["id"]
    crew = s.make("crew_note")
    no1 = s.make("no1_log")
    steward = s.make("steward_x")
    frozen = s.make("logseq_journal")
    settings = s.make("settings")
    patch = s.req(MAIN, "POST", "/entries", {"kind": "deck_patch", "title": "p"}, page=True)[1]["id"]
    own = s.req(MCP, "POST", "/entries", {"kind": "mcp_log", "title": "MCP log", "content": "start"})[1].get("id")
    check(own is not None and s.kind_of(own) == "mcp_log", "creates its own mcp_log")
    st, _ = s.req(MAIN, "PUT", "/kinds/roles", {"imported": {"kind": "logseq_journal"}})
    check(st == 200, f"the owner sets the imported role ({st})")

    # reads: the allowlist, and nothing past it
    for path in ("/entries", "/entries?kind=journal&q=Park", f"/entries/{mine}", f"/entries/{crew}",
                 "/kinds", "/stats", "/tags", "/zone", "/health"):
        check(s.req(MCP, "GET", path)[0] == 200, f"GET {path} allowed")
    # a HEAD is a read: past the gate to the router, as the owner's is
    check(s.req(MCP, "HEAD", "/entries")[0] == s.req(MAIN, "HEAD", "/entries")[0] != 403,
          "HEAD /entries answered as the owner's")
    for path in ("/", "/dump", "/chat", "/chats", "/vault", "/kinds/roles", "/features", "/theme",
                 "/reports", "/engineer", "/engineer/x/poll", "/say/token", "/.well-known/caldav",
                 "/caldav/", f"/entries/{mine}/media", f"/entries/{mine}/caldav", "/publish/1",
                 "/titler/1", "/quick"):
        check(s.req(MCP, "GET", path)[0] == 403, f"GET {path} refused")
    for path in ("/chat", "/ask", "/embed", "/quick", "/transcribe", "/say"):
        check(s.req(MCP, "POST", path, {"message": "hi", "text": "hi"})[0] == 403, f"POST {path} refused")

    # creates: the captain's kinds and its own
    for kind in ("journal", "sleep", "task", "task_home", "mcp_client", "task_mcp", "mcpx"):
        st, ans = s.req(MCP, "POST", "/entries", {"kind": kind, "title": "t", "content": "c"})
        check(ok(st) and s.kind_of(ans.get("id")) == kind, f"POST kind {kind} allowed ({st})")
    for kind in ("crew_note", "task_crew", "no1_log", "task_no1", "steward_x", "task_steward",
                 "logseq_journal", "settings", "social_post", "crew_instruction", "routine", "deck_patch",
                 "ui_patch", ""):
        st, _ = s.req(MCP, "POST", "/entries", {"kind": kind, "title": "t"})
        check(st == 403, f"POST kind {kind!r} refused ({st})")
    for kind in ("deck_patch", "ui_patch", "social_post", "routine"):
        st, _ = s.req(MCP, "POST", "/entries", {"kind": kind, "title": "t"}, page=True)
        check(st == 403, f"POST kind {kind} refused with X-LCARS-Client too ({st})")
    check(s.req(MCP, "POST", "/entries", {"title": "no kind"})[0] == 403, "POST without a kind refused")
    check(s.req(MCP, "POST", "/entries", "plain words", ctype="text/plain")[0] == 403, "POST plain text refused")
    for extra in ({"deleted": 0}, {"deleted": "1"}, {"classification": 0}, {"classification": None},
                  {"sealed": ""}, {"sealed": "lcs1.aGk.aGk"}):
        st, _ = s.req(MCP, "POST", "/entries", dict({"kind": "journal", "title": "t"}, **extra))
        check(st == 403, f"POST naming {extra} refused ({st})")

    # append: his rows and its own, unclassified
    for target, name in ((mine, "the captain's"), (own, "its own mcp_log")):
        before = row(target)
        st, _ = s.req(MCP, "POST", f"/entries/{target}/append", {"text": " more", "if_modified": stamp(target)})
        check(st == 200 and row(target)["content"] == before["content"] + " more", f"append to {name} row ({st})")
    for target, name in ((crew, "crew_note"), (no1, "no1_log"), (steward, "steward_x"), (frozen, "logseq_journal"),
                         (settings, "settings"), (patch, "deck_patch")):
        r = row(target)
        st, _ = s.req(MCP, "POST", f"/entries/{target}/append", {"text": "x", "if_modified": r["last_modified_at_utc"]})
        check(st == 403 and row(target) == r, f"append to a {name} row refused ({st})")
    check(s.req(MCP, "POST", "/entries/999999/append", {"text": "x", "if_modified": "2026-01-01 00:00:00"})[0] == 404,
          "append to a missing row is a 404")

    # title: his rows only
    st, _ = s.req(MCP, "POST", f"/entries/{mine}/title", {"title": "Walk in the park", "if_modified": stamp(mine)})
    check(st == 200 and row(mine)["title"] == "Walk in the park", f"title of the captain's row ({st})")
    for target, name in ((own, "its own mcp_log"), (crew, "crew_note"), (settings, "settings")):
        r = row(target)
        st, _ = s.req(MCP, "POST", f"/entries/{target}/title", {"title": "x", "if_modified": r["last_modified_at_utc"]})
        check(st == 403 and row(target) == r, f"title of a {name} row refused ({st})")
    # /end: never (PATCH covers it)
    timed = s.req(MAIN, "POST", "/entries", {"kind": "journal", "title": "open", "start_date": "2026-11-08 08:00:00"})[1]["id"]
    st, _ = s.req(MCP, "POST", f"/entries/{timed}/end", {"end_date": "2026-11-08 09:00:00", "if_modified": stamp(timed)})
    check(st == 403 and row(timed)["end_date"] == "", f"/end refused ({st})")

    # PATCH: his rows, guarded, nothing of a level
    time.sleep(1.1)
    st, _ = s.req(MCP, "PATCH", f"/entries/{mine}", {"done_bool": 1, "tags": ["outside", "park"],
                                                   "if_modified": stamp(mine)})
    check(st == 200 and row(mine)["done_bool"] == 1, f"PATCH of the captain's row with if_modified ({st})")
    r = row(mine)
    for body, why in (({"done_bool": 0}, "without if_modified"),
                      ({"deleted": 1}, "deleted 1"),
                      ({"deleted": "0"}, "deleted as a string"),
                      ({"kind": "crew_note"}, "moving it to crew_note"),
                      ({"kind": "deck_patch"}, "moving it to deck_patch"),
                      ({"kind": "settings"}, "moving it to settings"),
                      ({"kind": "mcp_log"}, "moving it to its own kind"),
                      ({"classification": 0}, "naming classification 0"),
                      ({"classification": 2}, "naming classification 2"),
                      ({"sealed": ""}, "naming sealed")):
        if why != "without if_modified":
            body = dict(body, if_modified=r["last_modified_at_utc"])
        st, _ = s.req(MCP, "PATCH", f"/entries/{mine}", body)
        check(st == 403 and row(mine) == r, f"PATCH {why} refused, the row as it was ({st})")
    st, _ = s.req(MCP, "PATCH", f"/entries/{mine}", {"title": "x", "if_modified": "2000-01-01 00:00:00"})
    check(st == 412 and row(mine) == r, f"PATCH with a stale stamp is a 412 ({st})")
    for target, name in ((own, "its own mcp_log"), (crew, "crew_note"), (no1, "no1_log"), (frozen, "logseq_journal"),
                         (settings, "settings"), (patch, "deck_patch")):
        t = row(target)
        st, _ = s.req(MCP, "PATCH", f"/entries/{target}", {"title": "x", "if_modified": t["last_modified_at_utc"]},
                      page=(target == patch))
        check(st == 403 and row(target) == t, f"PATCH of a {name} row refused ({st})")
    st, _ = s.req(MCP, "PUT", f"/entries/{mine}", {"title": "x"})
    check(st == 403 and row(mine) == r, f"PUT refused ({st})")

    # DELETE (soft) and the restore
    gone = s.make("journal")
    check(s.req(MCP, "DELETE", f"/entries/{gone}")[0] == 403, "DELETE without if_modified refused")
    st, _ = s.req(MCP, "DELETE", f"/entries/{gone}", {"if_modified": stamp(gone)})
    check(st == 200 and row(gone)["deleted"] == 1, f"DELETE with if_modified: soft ({st})")
    st, _ = s.req(MCP, "PATCH", f"/entries/{gone}", {"deleted": 0, "if_modified": stamp(gone)})
    check(st == 200 and row(gone)["deleted"] == 0, f"the restore, PATCH deleted 0 ({st})")
    for target, name in ((own, "its own mcp_log"), (crew, "crew_note"), (settings, "settings")):
        st, _ = s.req(MCP, "DELETE", f"/entries/{target}", {"if_modified": stamp(target)})
        check(st == 403 and row(target)["deleted"] == 0, f"DELETE of a {name} row refused ({st})")

    # uploads and CalDAV
    st, _ = s.req(MCP, "POST", f"/entries/{mine}/media?name=a.txt", "x", ctype="text/plain")
    check(st == 403, f"an upload refused ({st})")
    st, _ = s.req(MCP, "PUT", f"/entries/{mine}/caldav", {"due": "2026-11-09"})
    check(st == 403, f"PUT /entries/<id>/caldav refused ({st})")

    # mcp_* is another login's for everyone else
    for who, login in (("the steward", STEWARD), ("the crew", CREW), ("Number One", NO1)):
        for kind in ("mcp_log", "task_mcp"):
            st, _ = s.req(login, "POST", "/entries", {"kind": kind, "title": "t"})
            check(st == 403, f"{who}: POST kind {kind} refused ({st})")
    t = row(own)
    st, _ = s.req(STEWARD, "POST", f"/entries/{own}/append", {"text": "x", "if_modified": t["last_modified_at_utc"]})
    check(st == 403 and row(own) == t, f"the steward: append to mcp_log refused ({st})")
    st, _ = s.req(STEWARD, "PATCH", f"/entries/{own}", {"title": "x", "if_modified": t["last_modified_at_utc"]})
    check(st == 403 and row(own) == t, f"the steward: PATCH of mcp_log refused ({st})")
    check(s.req(MCP, "GET", "/entries", ctype="text/plain")[0] == 200, "and the MCP login still reads")


def run_routine(s, dbdir):
    """The routines' login: the MCP server's reads, and of its writes a new
    entry of his, an append to his, and a guarded PATCH of a few fields."""
    import sqlite3
    print("\nthe routines' login")
    row = lambda i: s.req(MAIN, "GET", f"/entries/{i}")[1]
    stamp = lambda i: row(i)["last_modified_at_utc"]
    mine = s.req(MAIN, "POST", "/entries", {"kind": "journal", "title": "Joinery videos", "content": "Seen:",
                                            "tags": ["watch"]})[1]["id"]
    crew = s.make("crew_note")
    crew_task = s.make("task_crew_videos")
    frozen = s.make("logseq_journal")
    settings = s.make("settings")
    own_like = s.make("routine_log")      # routine_* is the captain's: the login owns no kind
    patch = s.req(MAIN, "POST", "/entries", {"kind": "deck_patch", "title": "p"}, page=True)[1]["id"]
    routine = s.req(MAIN, "POST", "/entries", {"kind": "routine", "title": "r", "content": "do:: report"},
                    page=True)[1]["id"]
    secret = s.req(MAIN, "POST", "/entries", {"kind": "journal", "title": "a secret one", "content": "words"})[1]["id"]
    # a Secret row, made the way the vault leaves one (the test owns this
    # scratch journal; the page's raise needs a vault and a browser)
    db = sqlite3.connect(str(dbdir / "lcars.db"))
    db.execute("UPDATE entries SET classification = 2, content = '', sealed = 'lcs1.aGk.aGk' WHERE id = ?", (secret,))
    db.commit()
    db.close()
    st, _ = s.req(MAIN, "PUT", "/kinds/roles", {"imported": {"kind": "logseq_journal"}})
    check(st == 200, f"the owner sets the imported role ({st})")

    # reads: the MCP server's allowlist, no Secret row anywhere
    for path in ("/entries", "/entries?kind=journal", f"/entries/{mine}", "/kinds", "/stats", "/tags", "/zone",
                 "/health"):
        check(s.req(ROUTINE, "GET", path)[0] == 200, f"GET {path} allowed")
    for path in ("/dump", "/chat", "/vault", "/reports", "/engineer", "/say/token", "/caldav/",
                 f"/entries/{mine}/media", f"/entries/{mine}/caldav", "/features"):
        check(s.req(ROUTINE, "GET", path)[0] == 403, f"GET {path} refused")
    check(s.req(ROUTINE, "GET", f"/entries/{secret}")[0] == 404, "a Secret row by id is a 404")
    ids = [r["id"] for r in s.req(ROUTINE, "GET", "/entries?kind=journal&limit=500")[1]]
    check(mine in ids and secret not in ids, "a Secret row is in no list")
    q = s.req(ROUTINE, "GET", "/entries?q=secret")[1]
    check(secret not in [r["id"] for r in q], "nor in a search")
    for path in ("/chat", "/ask", "/embed", "/quick", "/transcribe", "/say"):
        check(s.req(ROUTINE, "POST", path, {"message": "hi", "text": "hi"})[0] == 403, f"POST {path} refused")

    # make, and remind in his own lists
    for kind in ("note", "journal", "task", "task_groceries", "routine_log", "task_routine"):
        st, ans = s.req(ROUTINE, "POST", "/entries", {"kind": kind, "title": "t", "content": "c"})
        check(ok(st) and s.kind_of(ans.get("id")) == kind, f"POST kind {kind} allowed ({st})")
    for kind in ("crew_note", "crew_routine", "task_crew", "task_crew_videos", "no1_log", "task_no1", "steward_x",
                 "mcp_log", "logseq_journal", "settings", "social_post", "crew_instruction", "routine",
                 "deck_patch", "ui_patch", ""):
        st, _ = s.req(ROUTINE, "POST", "/entries", {"kind": kind, "title": "t"})
        check(st == 403, f"POST kind {kind!r} refused ({st})")
    for kind in ("routine", "deck_patch", "social_post"):
        st, _ = s.req(ROUTINE, "POST", "/entries", {"kind": kind, "title": "t"}, page=True)
        check(st == 403, f"POST kind {kind} refused with X-LCARS-Client too ({st})")
    check(s.req(ROUTINE, "POST", "/entries", "plain words", ctype="text/plain")[0] == 403, "POST plain text refused")
    for extra in ({"deleted": 0}, {"classification": 0}, {"classification": 2}, {"sealed": "lcs1.aGk.aGk"}):
        st, _ = s.req(ROUTINE, "POST", "/entries", dict({"kind": "note", "title": "t"}, **extra))
        check(st == 403, f"POST naming {list(extra)[0]} refused ({st})")
    st1, a1 = s.req(ROUTINE, "POST", "/entries", {"kind": "note", "title": "once", "content": "x"})
    check(ok(st1), f"a made entry ({st1})")

    # append: his unclassified rows only
    before = row(mine)
    st, _ = s.req(ROUTINE, "POST", f"/entries/{mine}/append", {"text": "\n> - a line", "if_modified": stamp(mine)})
    check(st == 200 and row(mine)["content"] == before["content"] + "\n> - a line", f"append to his row ({st})")
    st, _ = s.req(ROUTINE, "POST", f"/entries/{mine}/append", {"text": "x", "if_modified": "2000-01-01 00:00:00"})
    check(st == 412, f"append on a stale stamp is a 412 ({st})")
    for target, name in ((crew, "crew_note"), (crew_task, "task_crew_videos"), (frozen, "logseq_journal"),
                         (settings, "settings"), (patch, "deck_patch"), (routine, "routine")):
        r = row(target)
        st, _ = s.req(ROUTINE, "POST", f"/entries/{target}/append", {"text": "x", "if_modified": r["last_modified_at_utc"]})
        check(st == 403 and row(target) == r, f"append to a {name} row refused ({st})")
    sec = row(secret)
    st, _ = s.req(ROUTINE, "POST", f"/entries/{secret}/append", {"text": "x", "if_modified": sec["last_modified_at_utc"]})
    check(st == 404 and row(secret) == sec, f"append to a Secret row: 404, as a read ({st})")
    check(s.req(ROUTINE, "POST", "/entries/999999/append", {"text": "x", "if_modified": "2026-01-01 00:00:00"})[0] == 404,
          "append to a missing row is a 404")

    # change: a guarded PATCH of the allowed fields
    time.sleep(1.1)
    st, _ = s.req(ROUTINE, "PATCH", f"/entries/{mine}", {"done_bool": 1, "title": "Joinery, seen", "tags": ["watch", "seen"],
                                                       "value_int": 3, "start_date": "2026-11-19 07:00:00",
                                                       "end_date": "2026-11-19 08:00:00", "if_modified": stamp(mine)})
    r = row(mine)
    check(st == 200 and r["done_bool"] == 1 and r["title"] == "Joinery, seen" and r["value_int"] == 3,
          f"PATCH of the allowed fields, with if_modified ({st})")
    for body, why in (({"done_bool": 0}, "without if_modified"),
                      ({"content": "replaced"}, "of content"),
                      ({"content": "replaced", "title": "x"}, "of content beside a title"),
                      ({"kind": "note"}, "moving it to another of his kinds"),
                      ({"kind": "crew_note"}, "moving it to crew_note"),
                      ({"deleted": 1}, "deleted 1"),
                      ({"deleted": 0}, "deleted 0 (a restore)"),
                      ({"classification": 0}, "naming classification"),
                      ({"sealed": ""}, "naming sealed"),
                      ({"created_at_utc": "2020-01-01 00:00:00"}, "of created_at_utc"),
                      ({"con\\u0074ent": "replaced"}, "of content, escaped")):
        raw = json.dumps(body)
        if why != "without if_modified":
            raw = raw[:-1] + ', "if_modified": ' + json.dumps(r["last_modified_at_utc"]) + "}"
        if why.endswith("escaped"):
            raw = raw.replace("\\\\u0074", "\\u0074")
        st, _ = s.req(ROUTINE, "PATCH", f"/entries/{mine}", raw)
        check(st == 403 and row(mine) == r, f"PATCH {why} refused, the row as it was ({st})")
    st, _ = s.req(ROUTINE, "PATCH", f"/entries/{mine}", "not json", ctype="text/plain")
    check(st == 403 and row(mine) == r, f"PATCH of plain text refused ({st})")
    st, _ = s.req(ROUTINE, "PATCH", f"/entries/{mine}", {"title": "x", "if_modified": "2000-01-01 00:00:00"})
    check(st == 412 and row(mine) == r, f"PATCH with a stale stamp is a 412 ({st})")
    for target, name in ((crew, "crew_note"), (crew_task, "task_crew_videos"), (frozen, "logseq_journal"),
                         (settings, "settings"), (patch, "deck_patch"), (routine, "routine")):
        t = row(target)
        st, _ = s.req(ROUTINE, "PATCH", f"/entries/{target}", {"title": "x", "if_modified": t["last_modified_at_utc"]},
                      page=target in (patch, routine))
        check(st == 403 and row(target) == t, f"PATCH of a {name} row refused ({st})")
    st, _ = s.req(ROUTINE, "PATCH", f"/entries/{secret}", {"done_bool": 1, "if_modified": sec["last_modified_at_utc"]})
    check(st == 404 and row(secret) == sec, f"PATCH of a Secret row: 404 ({st})")

    # never a delete, a PUT, /title or /end
    for target in (mine, own_like):
        t = row(target)
        st, _ = s.req(ROUTINE, "DELETE", f"/entries/{target}", {"if_modified": t["last_modified_at_utc"]})
        check(st == 403 and row(target) == t, f"DELETE of #{target} with if_modified refused ({st})")
    check(s.req(ROUTINE, "DELETE", f"/entries/{a1.get('id')}")[0] == 403, "DELETE of a row it made refused")
    st, _ = s.req(ROUTINE, "PUT", f"/entries/{mine}", {"title": "x"})
    check(st == 403 and row(mine) == r, f"PUT refused ({st})")
    st, _ = s.req(ROUTINE, "POST", f"/entries/{mine}/title", {"title": "x", "if_modified": stamp(mine)})
    check(st == 403 and row(mine) == r, f"/title refused (PATCH's title is the one door) ({st})")
    st, _ = s.req(ROUTINE, "POST", f"/entries/{mine}/end", {"end_date": "2026-11-19 09:00:00", "if_modified": stamp(mine)})
    check(st == 403 and row(mine) == r, f"/end refused ({st})")
    st, _ = s.req(ROUTINE, "POST", f"/entries/{mine}/media?name=a.txt", "x", ctype="text/plain")
    check(st == 403, f"an upload refused ({st})")
    st, _ = s.req(ROUTINE, "PUT", f"/entries/{mine}/caldav", {"due": "2026-11-09"})
    check(st == 403, f"PUT /entries/<id>/caldav refused ({st})")

    # routine_* and task_routine* stay the captain's for the other logins
    st, _ = s.req(STEWARD, "POST", "/entries", {"kind": "routine_log", "title": "t"})
    check(ok(st), f"the steward still writes routine_log, a kind of his ({st})")
    st, _ = s.req(MCP, "POST", "/entries", {"kind": "task_routine", "title": "t"})
    check(ok(st), f"the MCP server still writes task_routine ({st})")


FRONT = ("front door", "the owner's login with X-LCARS-Via")  # a marker req() knows


def run_front_door(s):
    """The front door's tools: the owner's login, held by the header to the
    MCP server's rule (lcars_frontdoor.h); the crew's status and an
    engineer's say (Number One's or any) the only engineer routes past it."""
    print("\nthe front door (X-LCARS-Via: front-door)")
    row = lambda i: s.req(MAIN, "GET", f"/entries/{i}")[1]
    stamp = lambda i: row(i)["last_modified_at_utc"]
    fd_refused = lambda r: r[0] == 403 and "front door may" in str(r[1])
    mine = s.req(MAIN, "POST", "/entries", {"kind": "journal", "title": "Errand", "content": "Post office."})[1]["id"]
    crew = s.make("crew_note")
    settings = s.make("settings")

    for path in ("/entries", "/entries?kind=journal&q=office", f"/entries/{mine}", "/kinds", "/stats",
                 "/tags", "/zone"):
        check(s.req(FRONT, "GET", path)[0] == 200, f"GET {path} allowed")
    for path in ("/dump", "/chats", "/vault", "/kinds/roles", "/features", "/theme", "/reports",
                 "/say/token", "/front-door/token", "/caldav/", f"/entries/{mine}/media", "/quick"):
        check(fd_refused(s.req(FRONT, "GET", path)), f"GET {path} refused by the front door")
    check(s.req(MAIN, "GET", "/dump")[0] == 200, "the owner without the header: /dump as ever")
    for path in ("/chat", "/ask", "/embed", "/say", "/transcribe"):
        check(fd_refused(s.req(FRONT, "POST", path, {"message": "hi", "text": "hi"})), f"POST {path} refused")

    # the crew: reads, and one write, a message to Number One or any
    # engineer (the Receptionist's message tools). The engineer route's own
    # gate answers after this one: here, with no LCARS_ENGINEER, a 404 and
    # not a 403 in the front door's words.
    for method, path in (("GET", "/engineer"), ("GET", "/engineer/number-one/poll"),
                         ("GET", "/engineer/laforge-c34"),
                         ("POST", "/engineer/number-one/say"), ("POST", "/engineer/laforge-c34/say"),
                         ("POST", "/engineer/obrien/say"), ("POST", "/engineer/a/say")):
        r = s.req(FRONT, method, path, {"message": "status report"})
        check(not fd_refused(r), f"{method} {path} past the front door ({r[0]})")
    # every other engineer write, to Number One or an engineer, stays refused
    for name in ("number-one", "laforge-c34"):
        for verb in ("deploy", "start", "key", "stop", "model", "effort", "thread", "pin", "answer",
                     "instructions", "refresh", "image", "brief", "say/x", "say/", "sayx", ""):
            path = f"/engineer/{name}/{verb}" if verb else f"/engineer/{name}"
            check(fd_refused(s.req(FRONT, "POST", path, {"message": "deploy it", "key": "1"})),
                  f"POST {path} refused: of an engineer's writes only say")
    for path in ("/engineer/rollback", "/engineer/answered", "/engineer/queue", "/engineer/queue/say",
                 "/engineer/queue/move", "/engineer/queue/remove", "/engineer"):
        check(fd_refused(s.req(FRONT, "POST", path, {"message": "x", "id": "1"})),
              f"POST {path} refused: no seat, deploy or answer")
    # a malformed or dash-led name: refused here, before engineer.py
    for path in ("/engineer/-x/say", "/engineer/--help/say", "/engineer/La-Forge/say", "/engineer/9lives/say",
                 "/engineer/la_forge/say", "/engineer/o'brien/say", "/engineer//say", "/engineer/" + "a" * 25 + "/say",
                 "/engineer/x/y/say", "/engineer/../say"):
        check(fd_refused(s.req(FRONT, "POST", path, {"message": "hi"})), f"POST {path} refused: a bad name")
    for method in ("PUT", "PATCH", "DELETE"):
        check(fd_refused(s.req(FRONT, method, "/engineer/laforge-c34/say", {"message": "hi"})),
              f"{method} /engineer/laforge-c34/say refused")

    # writes: the captain's kinds by the guarded rule, nothing else
    for kind in ("journal", "task", "task_home"):
        st, ans = s.req(FRONT, "POST", "/entries", {"kind": kind, "title": "t", "content": "c"})
        check(ok(st) and s.kind_of(ans.get("id")) == kind, f"POST kind {kind} allowed ({st})")
    for kind in ("crew_note", "no1_log", "task_no1", "mcp_log", "task_mcp", "settings", "social_post",
                 "crew_instruction", "routine", "deck_patch", "ui_patch", ""):
        st, _ = s.req(FRONT, "POST", "/entries", {"kind": kind, "title": "t"}, page=True)
        check(st == 403, f"POST kind {kind!r} refused, X-LCARS-Client or not ({st})")
    for extra in ({"deleted": 0}, {"classification": 0}, {"sealed": ""}):
        st, _ = s.req(FRONT, "POST", "/entries", dict({"kind": "journal", "title": "t"}, **extra))
        check(st == 403, f"a create naming {sorted(extra)} refused ({st})")
    t = stamp(mine)
    st, _ = s.req(FRONT, "POST", f"/entries/{mine}/append", {"text": "Stamps too.", "if_modified": t})
    check(ok(st) and "Stamps too." in row(mine)["content"], f"append to his allowed ({st})")
    st, _ = s.req(FRONT, "POST", f"/entries/{mine}/title", {"title": "Errands", "if_modified": stamp(mine)})
    check(ok(st) and row(mine)["title"] == "Errands", f"retitle his allowed ({st})")
    was = row(mine)
    for body, why in (({"done_bool": 1}, "no if_modified"), ({"done_bool": 1, "if_modified": was["last_modified_at_utc"],
                                                               "kind": "crew_note"}, "moving it to a crew kind"),
                      ({"deleted": 1, "if_modified": was["last_modified_at_utc"]}, "deleted 1")):
        st, _ = s.req(FRONT, "PATCH", f"/entries/{mine}", body)
        check(st == 403 and row(mine) == was, f"PATCH {why} refused, the row untouched ({st})")
    st, _ = s.req(FRONT, "PATCH", f"/entries/{mine}", {"done_bool": 1, "if_modified": was["last_modified_at_utc"]})
    check(ok(st), f"PATCH with if_modified allowed ({st})")
    for method, path, body in (("PUT", f"/entries/{mine}", {"title": "x"}),
                               ("POST", f"/entries/{mine}/end", {"if_modified": stamp(mine)}),
                               ("DELETE", f"/entries/{mine}", None)):
        check(s.req(FRONT, method, path, body)[0] == 403, f"{method} {path[len('/entries'):]} refused")
    for target, name in ((crew, "crew_note"), (settings, "settings")):
        st, _ = s.req(FRONT, "POST", f"/entries/{target}/append", {"text": "x", "if_modified": stamp(target)})
        check(st == 403, f"append to {name} refused ({st})")
        st, _ = s.req(FRONT, "PATCH", f"/entries/{target}", {"title": "x", "if_modified": stamp(target)})
        check(st == 403, f"PATCH of {name} refused ({st})")
    st, _ = s.req(FRONT, "DELETE", f"/entries/{mine}", {"if_modified": stamp(mine)})
    check(ok(st) and row(mine).get("deleted"), f"DELETE with if_modified: soft ({st})")
    st, _ = s.req(FRONT, "PATCH", f"/entries/{mine}", {"deleted": 0, "if_modified": stamp(mine)})
    check(ok(st) and not row(mine).get("deleted"), f"and its restore ({st})")
    c = http.client.HTTPConnection("127.0.0.1", s.port, timeout=10)
    c.request("POST", f"/entries/{mine}/media?name=a.jpg", body=b"\xff\xd8x",
              headers={"Authorization": "Basic " + base64.b64encode(f"{MAIN[0]}:{MAIN[1]}".encode()).decode(),
                       "X-LCARS-Via": "front-door", "Content-Type": "image/jpeg"})
    r = c.getresponse()
    check(r.status == 403, f"an upload refused ({r.status})")
    r.read()
    c.close()

    # the header is the owner's only: a limited login keeps its own rule
    h = {"Authorization": "Basic " + base64.b64encode(f"{CREW[0]}:{CREW[1]}".encode()).decode(),
         "X-LCARS-Via": "front-door"}
    c = http.client.HTTPConnection("127.0.0.1", s.port, timeout=10)
    c.request("GET", "/dump", headers=h)
    r = c.getresponse()
    check(r.status == 200, f"the crew with the header: its own rule, /dump read ({r.status})")
    r.read()
    c.close()
    for login in (CREW, NO1, STEWARD, MCP):
        check(s.req(login, "GET", "/front-door/token")[0] == 403, f"{login[0]}: GET /front-door/token refused")
    check(s.req(MAIN, "GET", "/front-door/token")[0] == 503, "the owner reaches it (503: no key here)")


def classified(s):
    """The vault and the classified columns are the owner's alone
    (lcars_vault.h): no limited login reads the wrapped key or writes it,
    nor classifies or declassifies a row, even one of its own kinds."""
    print("\nclassified entries")
    for who, login, kind in (("crew", CREW, "crew_note"), ("Number One", NO1, "no1_log"),
                             ("the steward", STEWARD, "journal")):
        check(s.req(login, "GET", "/vault")[0] == 403, f"{who}: GET /vault 403")
        check(s.req(login, "PUT", "/vault", {"vault": {}, "token": "a" * 64, "version": 0})[0] == 403,
              f"{who}: PUT /vault 403")
        st, _ = s.req(login, "POST", "/entries", {"kind": kind, "classification": 2,
                                                   "sealed": "lcs1.aGk.aGk"})
        check(st == 403, f"{who}: a Secret create of its own kind 403 ({st})")
    own = s.req(CREW, "POST", "/entries", {"kind": "crew_note", "title": "mine"})[1]["id"]
    st, _ = s.req(CREW, "PATCH", f"/entries/{own}", {"classification": 2, "sealed": "lcs1.aGk.aGk"})
    check(st == 403, f"crew: raising its own row 403 ({st})")
    check(s.req(MAIN, "GET", "/vault")[0] == 200, "the main login reads /vault")


def main():
    tmp = pathlib.Path(killclean.mkdtemp(prefix="lcars-logins-"))
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = tmp / "lcars"
        build(binary)
    both = {"LCARS_NO1_USER": NO1[0], "LCARS_NO1_PASS": NO1[1],
            "LCARS_CREW_USER": CREW[0], "LCARS_CREW_PASS": CREW[1],
            "LCARS_STEWARD_USER": STEWARD[0], "LCARS_STEWARD_PASS": STEWARD[1],
            "LCARS_MCP_USER": MCP[0], "LCARS_MCP_PASS": MCP[1],
            "LCARS_ROUTINE_USER": ROUTINE[0], "LCARS_ROUTINE_PASS": ROUTINE[1]}
    s = Server(binary, tmp / "both", both)
    try:
        check(s.req(MAIN, "POST", "/entries", {"kind": "journal", "title": "x"})[0] in (200, 201),
              "the main login writes anything")
        # past the gate, the handler: no DEEPGRAM_API_KEY here, so no token
        check(s.req(MAIN, "GET", "/say/token")[0] == 503,
              "the main login reaches /say/token (503: no key)")
        bodies(s)
        run_login(s, "crew", CREW, "crew", "no1")
        run_login(s, "Number One", NO1, "no1", "crew")
        run_steward(s)
        run_mcp(s)
        run_routine(s, tmp / "both")
        run_front_door(s)
        kinds_entry(s)
        patches(s, tmp)
        instructions(s)
        routines(s, tmp)
        classified(s)
        check(s.req(("crew", "wrong-password-0123456"), "GET", "/entries")[0] == 401,
              "a wrong crew password is a 401")
        check(s.proc.poll() is None, "the server is still up")
    finally:
        s.stop()

    print("\nlogins off")
    s = Server(binary, tmp / "none", {"LCARS_NO1_USER": NO1[0], "LCARS_NO1_PASS": NO1[1]})
    try:
        check(s.req(CREW, "GET", "/entries")[0] == 401, "crew variables unset: no crew login")
        check(s.req(NO1, "GET", "/entries")[0] == 200, "Number One's still works")
        check(s.req(STEWARD, "GET", "/entries")[0] == 401, "steward variables unset: no steward login")
        check(s.req(MCP, "GET", "/entries")[0] == 401, "MCP variables unset: no MCP login")
        check(s.req(ROUTINE, "GET", "/entries")[0] == 401, "routine variables unset: no routines' login")
    finally:
        s.stop()
    s = Server(binary, tmp / "short", {"LCARS_CREW_USER": CREW[0], "LCARS_CREW_PASS": "short"})
    try:
        check(s.req((CREW[0], "short"), "GET", "/entries")[0] == 401,
              "a crew password under 16 characters: no crew login")
    finally:
        s.stop()
    s = Server(binary, tmp / "clash", dict(both, LCARS_CREW_USER=NO1[0]))
    try:
        check(s.req((NO1[0], CREW[1]), "GET", "/entries")[0] == 401,
              "crew user named like Number One's: no crew login")
        st, _ = s.req(NO1, "POST", "/entries", {"kind": "crew_report"})
        check(st == 403, "and Number One stays Number One")
    finally:
        s.stop()

    if fails:
        print(f"\n{len(fails)} of {checks[0]} checks failed; server logs under {tmp}")
        sys.exit(1)
    print(f"\nall {checks[0]} checks passed")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
