#!/usr/bin/env python3
"""Tags on entries (docs/design/tags.md, lcars_tags.h), end to end against a
scratch server.

  1. the column: a journal from before tags (no `tags` column, a row in it)
     gains it on start, the row reading `tags: []`;
  2. the kind field rule on POST: "workout, running, outdoors" is kind
     workout, tags running and outdoors; each tag trimmed, white space to
     `_`, once, the kind's own name dropped; `tags` as an array or one comma
     string, merged after the kind's; a kind with no comma kept as sent;
  3. the refusals (a tag over 64 bytes, a 33rd tag, a control byte, `tags`
     of another shape): 400, nothing written;
  4. PATCH: `tags` or a kind with commas replaces the list; a kind alone
     keeps it, less a tag equal to the new kind; `tags` alone drops the
     row's own kind; [] and null clear it;
  5. GET /entries?tag=X: every tag given must match, with kind= both; `_`
     and `%` literal, case kept, a value normalised as a write is; nine
     tags, an empty one, a comma: 400; /dump carries the arrays;
  6. GET /tags: counts and the newest stamp, deleted rows out unless
     ?deleted=1; the route index names it;
  7. the login gates read the kind as the handlers do: a comma cannot carry
     a kind past them (a crew login's, the steward's settings, a patch kind
     without X-LCARS-Client);
  8. lcars-cli: `new -k 'kind, a, b'` and `--tags`, `set --tags` (and ""
     to clear), `list --tag` (repeated, with --kind), `tags`, the tags in
     `get`, `list --json` and the table;
  9. `lcars-cli logseq export` against a stand-in Logseq (its HTTP API, in
     memory, on a day of 2099): an entry's tags as the block's `tags::`
     line, right under its first line; an untagged entry with none; a second
     run adds nothing (slice 3). No real graph is touched.

    python3 test/tags.py               # builds the server first (~30s)
    LCARS_TEST_BIN=/path/to/lcars python3 test/tags.py

Nothing here touches the journal or a running server.
"""
import os
import pathlib
import shutil
import json
import sqlite3
import subprocess
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import killclean  # noqa: E402  its scratch goes when the run is killed
from caldav import build  # noqa: E402
from logins import CREW, MAIN, NO1, STEWARD, Server  # noqa: E402
from onebin import build_cli  # noqa: E402

fails = []
checks = [0]


def check(cond, msg):
    checks[0] += 1
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        fails.append(msg)


def post(s, body, login=MAIN, page=False):
    st, ans = s.req(login, "POST", "/entries", body, page=page)
    if st in (200, 201):
        return st, s.req(MAIN, "GET", f"/entries/{ans['id']}")[1]
    return st, ans


def count(s):
    return len(s.req(MAIN, "GET", "/entries?deleted=all&limit=1000")[1])


def ids(s, query):
    st, rows = s.req(MAIN, "GET", "/entries?" + query)
    return st, sorted(r["id"] for r in rows) if st == 200 else rows


def run_writes(s):
    print("POST: the kind field rule")
    st, row = post(s, {"kind": "workout, running, outdoors", "title": "a run"})
    check(st in (200, 201) and row["kind"] == "workout" and row["tags"] == ["running", "outdoors"],
          f"'workout, running, outdoors' is kind workout, tags running, outdoors (got {row})")
    st, row = post(s, {"kind": " workout ,  long \t run ,outdoors,, outdoors , workout,Workout",
                       "title": "normalised"})
    check(row.get("kind") == "workout" and row.get("tags") == ["long_run", "outdoors", "Workout"],
          f"trimmed, spaces to _, once, the kind dropped, case kept (got {row.get('kind')!r}, {row.get('tags')})")
    st, row = post(s, {"kind": "workout, running", "tags": ["gym", "running", "a b"], "title": "merged"})
    check(row.get("tags") == ["running", "gym", "a_b"], f"tags array merged after the kind's (got {row.get('tags')})")
    st, row = post(s, {"kind": "note", "tags": "x, y,note", "title": "comma string"})
    check(row.get("kind") == "note" and row.get("tags") == ["x", "y"],
          f"tags as one comma string, the kind dropped (got {row.get('tags')})")
    st, row = post(s, {"kind": " spaced kind ", "title": "no comma"})
    check(row.get("kind") == " spaced kind " and row.get("tags") == [],
          f"a kind with no comma is kept as sent, no tags (got {row.get('kind')!r}, {row.get('tags')})")
    st, row = post(s, {"kind": "workout,", "title": "trailing comma"})
    check(row.get("kind") == "workout" and row.get("tags") == [], f"'workout,' is kind workout, no tags (got {row})")
    st, row = post(s, {"kind": "café, ünï code, 🏃", "title": "utf8"})
    check(row.get("kind") == "café" and row.get("tags") == ["ünï_code", "🏃"], f"UTF-8 kept (got {row.get('tags')})")
    st, row = s.req(MAIN, "POST", "/entries", "plain text", ctype="text/plain")
    check(st in (200, 201) and s.req(MAIN, "GET", f"/entries/{row['id']}")[1].get("tags") == [],
          "a plain-text create has no tags")

    print("POST: the refusals")
    before = count(s)
    for body, why in [({"kind": "k, " + "x" * 65}, "a tag of 65 bytes"),
                      ({"kind": "k", "tags": [f"t{i}" for i in range(33)]}, "33 tags"),
                      ({"kind": "k, a\x01b"}, "a control byte"),
                      ({"kind": "k", "tags": 5}, "tags a number"),
                      ({"kind": "k", "tags": ["a", 1]}, "tags with a number in it"),
                      ({"kind": "k", "tags": {"a": 1}}, "tags an object")]:
        st, ans = s.req(MAIN, "POST", "/entries", dict(body, title="refused"))
        check(st == 400, f"{why}: 400 (got {st} {ans})")
    st, row = post(s, {"kind": "k", "tags": ["x" * 64] + [f"t{i}" for i in range(31)], "title": "at the caps"})
    check(st in (200, 201) and len(row["tags"]) == 32, "64 bytes and 32 tags are taken")
    check(count(s) == before + 1, "nothing written by a refusal")

    print("PATCH")
    _, row = post(s, {"kind": "workout, running, outdoors", "title": "to edit"})
    eid = row["id"]

    def patch(body):
        st, ans = s.req(MAIN, "PATCH", f"/entries/{eid}", body)
        return st, s.req(MAIN, "GET", f"/entries/{eid}")[1]
    st, got = patch({"tags": ["gym", "indoors"]})
    check(st == 200 and got["tags"] == ["gym", "indoors"] and got["kind"] == "workout",
          f"tags replaces the list (got {got['tags']})")
    st, got = patch({"kind": "workout, a, b"})
    check(got["kind"] == "workout" and got["tags"] == ["a", "b"], f"a kind with commas replaces it (got {got['tags']})")
    st, got = patch({"kind": "a"})
    check(got["kind"] == "a" and got["tags"] == ["b"], f"a kind alone keeps them, less its own name (got {got['tags']})")
    st, got = patch({"title": "retitled"})
    check(got["tags"] == ["b"], "a write without kind or tags leaves them")
    st, got = patch({"tags": "a, c"})
    check(got["kind"] == "a" and got["tags"] == ["c"], f"tags alone drops the row's kind (got {got['tags']})")
    st, got = patch({"tags": []})
    check(st == 200 and got["tags"] == [], "tags [] clears them")
    patch({"tags": "z"})
    st, got = patch({"tags": None})
    check(st == 200 and got["tags"] == [], "tags null clears them")
    st, ans = s.req(MAIN, "PATCH", f"/entries/{eid}", {"tags": ["x" * 65]})
    check(st == 400 and patch({"title": "t"})[1]["tags"] == [], "a bad tag on PATCH: 400, nothing changed")
    st, got = patch({"kind": "", "tags": "q"})
    check(got["kind"] == "" and got["tags"] == ["q"], "an empty kind with tags")


def run_filters(s):
    print("GET /entries?tag=")
    a = post(s, {"kind": "f_walk, f_out, f_a_c", "title": "1"})[1]["id"]
    b = post(s, {"kind": "f_walk, f_out", "title": "2"})[1]["id"]
    c = post(s, {"kind": "f_run, f_out, f_x%y", "title": "3"})[1]["id"]
    d = post(s, {"kind": "f_run, F_OUT, f_abc, f two", "title": "4"})[1]["id"]
    check(ids(s, "tag=f_out") == (200, [a, b, c]), "one tag (case kept: F_OUT is another)")
    check(ids(s, "tag=f_out&tag=f_a_c") == (200, [a]), "two tags: both must match")
    check(ids(s, "tag=f_out&kind=f_run") == (200, [c]), "kind and tag together")
    check(ids(s, "tag=f_a_c")[1] == [a], "_ is literal: f_a_c is not f_abc")
    check(ids(s, "tag=" + urllib.parse.quote("f_x%y"))[1] == [c], "% is literal")
    check(ids(s, "tag=f_x")[1] == [], "a part of a tag matches nothing")
    check(ids(s, "tag=" + urllib.parse.quote(" f  two "))[1] == [d], "the value normalised as a write is")
    check(ids(s, "tag=nope")[1] == [], "an unknown tag: none")
    check(ids(s, "&".join(f"tag=t{i}" for i in range(9)))[0] == 400, "nine tags: 400")
    check(ids(s, "tag=")[0] == 400, "an empty tag: 400")
    check(ids(s, "tag=" + urllib.parse.quote("a,b"))[0] == 400, "a comma in a tag filter: 400")
    # kinds=a,b: any of these kinds, exactly (the front door's "his own")
    check(ids(s, "kinds=f_walk,f_run") == (200, [a, b, c, d]), "kinds=: rows of either kind")
    check(ids(s, "kinds=f_run") == (200, [c, d]), "kinds= of one")
    check(ids(s, "kinds=f_wal,f_ru")[1] == [], "kinds=: a part of a kind matches nothing")
    check(ids(s, "kinds=f_walk&tag=f_a_c") == (200, [a]), "kinds= and tag together")
    check(ids(s, "kinds=")[0] == 400, "an empty kinds=: 400")
    check(ids(s, "kinds=" + ",".join(["k" * 30] * 80))[0] == 414, "a target too long for the request line: 414, never cut")
    check(ids(s, "kinds=" + ",".join([f"x{i}" for i in range(200)] + ["f_walk"])) == (200, [a, b]),
          "a long kinds= list in one bind")
    # a value longer than its reader's buffer: refused, never read as its
    # start (a filter for something else) nor as absent (a wider one)
    long = "f_out" + "x" * 600
    for q in (f"q={long}", f"kind={long}", f"tag={long}", f"date=2026-01-01{'0' * 600}",
              f"since=2026-01-01{'0' * 600}", f"order={'created' * 20}", f"limit={'1' * 80}"):
        st, ans = s.req(MAIN, "GET", "/entries?" + q)
        check(st == 400, f"/entries?{q[:12]}... too long: 400 (got {st}: {str(ans)[:120]})")
    st, ans = s.req(MAIN, "GET", "/entries?q=" + "a" * 511)
    check(st == 200, f"a q of 511 bytes, its reader's room: read whole (got {st})")
    st, ans = s.req(MAIN, "GET", "/dump?kind=" + long)
    check(st == 400, f"/dump too: 400 (got {st})")
    # a write's: an upload's ?name=, stored as its start before
    before = len(s.req(MAIN, "GET", f"/entries/{a}/media")[1] or [])
    st, ans = s.req(MAIN, "POST", f"/entries/{a}/media?name=" + "n" * 300 + ".txt", "hello", ctype="text/plain")
    after = s.req(MAIN, "GET", f"/entries/{a}/media")
    check(st == 400 and "too long" in str(ans) and (after[0] != 200 or len(after[1]) == before),
          f"an upload's name too long: 400, nothing stored (got {st}: {str(ans)[:120]})")
    # a /ui/ path longer than the file name's buffer: 414, never its start served
    st, ans = s.req(MAIN, "GET", "/ui/" + "a" * 300 + ".html")
    check(st == 414, f"/ui/ with a name over 255 bytes: 414 (got {st})")
    st, rows = s.req(MAIN, "GET", "/dump?tag=f_out")
    check(st == 200 and sorted(r["id"] for r in rows) == [a, b, c]
          and all(isinstance(r.get("tags"), list) for r in rows), "/dump filters and carries the arrays")
    st, stats = s.req(MAIN, "GET", "/stats?tag=f_out")
    check(st == 200 and stats.get("count") == 3, f"/stats takes the filter (got {stats.get('count')})")

    print("GET /tags")
    s.req(MAIN, "DELETE", f"/entries/{b}")
    st, tags = s.req(MAIN, "GET", "/tags")
    got = {t["tag"]: t["count"] for t in tags} if st == 200 else {}
    check(got.get("f_out") == 2 and got.get("f_a_c") == 1 and got.get("F_OUT") == 1
          and got.get("f_two") == 1 and "f_walk" not in got,
          f"counts, a deleted row left out, a kind not a tag (got {got})")
    check(all(t.get("last_modified_at_utc") for t in tags), "each with its newest stamp")
    check([t["tag"] for t in tags] == sorted(t["tag"] for t in tags), "sorted by tag")
    st, tags = s.req(MAIN, "GET", "/tags?deleted=1")
    check({t["tag"]: t["count"] for t in tags}.get("f_out") == 3, "?deleted=1 counts it")
    check(s.req(MAIN, "POST", "/tags", {})[0] == 405, "POST /tags: 405")
    st, idx = s.req(MAIN, "GET", "/")
    check("/tags" in str(idx), "the route index names /tags")


def run_gates(s):
    print("the login gates read the kind as the handlers do")
    st, row = post(s, {"kind": "crew_x, idea", "title": "c"}, login=CREW)
    check(st in (200, 201) and row["kind"] == "crew_x" and row["tags"] == ["idea"], "the crew login tags its own")
    st, _ = s.req(CREW, "POST", "/entries", {"kind": "journal, crew_x", "title": "c"})
    check(st == 403, f"the crew login's 'journal, crew_x': 403 (got {st})")
    st, _ = s.req(CREW, "POST", "/entries", {"kind": ",crew_x", "title": "c"})
    check(st == 403, f"the crew login's ',crew_x' (kind ''): 403 (got {st})")
    st, _ = s.req(NO1, "PATCH", f"/entries/{row['id']}", {"kind": "no1_x, y"})
    check(st == 403, f"Number One's PATCH of a crew row: 403 (got {st})")
    st, _ = s.req(STEWARD, "POST", "/entries", {"kind": "settings, x", "title": "s"})
    check(st == 403, f"the steward's 'settings, x': 403 (got {st})")
    st, _ = s.req(STEWARD, "POST", "/entries", {"kind": " crew_note , x", "title": "s"})
    check(st == 403, f"the steward's ' crew_note , x': 403 (got {st})")
    st, row = post(s, {"kind": "journal, crew_note", "title": "s"}, login=STEWARD)
    check(st in (200, 201) and row["tags"] == ["crew_note"], "the steward's 'journal, crew_note': a tag, taken")
    st, _ = s.req(MAIN, "POST", "/entries", {"kind": "deck_patch, x", "title": "p"})
    check(st == 403, f"'deck_patch, x' without X-LCARS-Client: 403 (got {st})")
    st, row = post(s, {"kind": "deck_patch, x", "title": "p"}, page=True)
    check(st in (200, 201) and row["kind"] == "deck_patch", "with it, the page writes it")


def run_cli(s, cli):
    print("lcars-cli")

    def cli_run(*args):
        r = subprocess.run([str(cli), "--url", f"http://127.0.0.1:{s.port}", "--user", MAIN[0],
                            "--password", MAIN[1], *args], capture_output=True, text=True, timeout=30)
        return r.returncode, r.stdout, r.stderr

    rc, out, err = cli_run("--json", "new", "-k", "c_walk, c_dog, c_park", "-t", "walk", "-c", "x")
    eid = json.loads(out)["id"] if rc == 0 else None
    row = s.req(MAIN, "GET", f"/entries/{eid}")[1] if eid else {}
    check(row.get("kind") == "c_walk" and row.get("tags") == ["c_dog", "c_park"],
          f"new -k 'c_walk, c_dog, c_park' (got {rc} {row.get('kind')} {row.get('tags')} {err.strip()})")
    rc, out, err = cli_run("--json", "new", "-k", "c_walk", "--tags", "c_rain, c dog", "-t", "rainy", "-c", "y")
    rid = json.loads(out)["id"] if rc == 0 else None
    check(rid and s.req(MAIN, "GET", f"/entries/{rid}")[1].get("tags") == ["c_rain", "c_dog"],
          f"new --tags (got {rc} {err.strip()})")
    rc, out, err = cli_run("set", str(eid), "--tags", "c_dog, c_ball")
    check(rc == 0 and s.req(MAIN, "GET", f"/entries/{eid}")[1].get("tags") == ["c_dog", "c_ball"],
          f"set --tags replaces them (got {rc} {err.strip()})")
    rc, out, err = cli_run("--json", "list", "--tag", "c_dog")
    got = sorted(r["id"] for r in json.loads(out)) if rc == 0 else err
    check(got == sorted([eid, rid]), f"list --tag (got {got})")
    rc, out, err = cli_run("--json", "list", "--tag", "c_dog", "--tag", "c_ball", "--kind", "c_walk")
    rows = json.loads(out) if rc == 0 else []
    check([r["id"] for r in rows] == [eid] and rows[0].get("tags") == ["c_dog", "c_ball"],
          f"list --tag twice with --kind, --json carries the tags (got {rows and rows[0].get('tags')})")
    rc, out, err = cli_run("list", "--tag", "c_ball")
    check(rc == 0 and "[c_dog,c_ball]" in out, f"the table shows them after the title (got {out!r})")
    rc, out, err = cli_run("get", str(eid))
    check(rc == 0 and "tags         : c_dog,c_ball" in out, "get shows them")
    rc, out, err = cli_run("tags")
    check(rc == 0 and out.startswith("TAG") and any(l.split()[:2] == ["c_dog", "2"] for l in out.splitlines()),
          f"tags: the table (got {out!r})")
    rc, out, err = cli_run("--json", "tags")
    check(rc == 0 and {"tag": "c_ball", "count": 1}.items() <= next(
        (t for t in json.loads(out) if t["tag"] == "c_ball"), {}).items(), "tags --json")
    rc, out, err = cli_run("set", str(eid), "--tags", "")
    check(rc == 0 and s.req(MAIN, "GET", f"/entries/{eid}")[1].get("tags") == [], "set --tags '' clears them")
    rc, out, err = cli_run("list", *sum((["--tag", f"t{i}"] for i in range(9)), []))
    check(rc != 0 and "--tag" in err, f"nine --tag: refused (got {rc} {err.strip()})")
    rc, out, err = cli_run("new", "-k", "k, " + "x" * 65, "-t", "t", "-c", "c")
    check(rc != 0 and "64 bytes" in err, f"the server's 400 said (got {err.strip()})")


class FakeLogseq:
    """Logseq's HTTP API as far as the export uses it: the journal-day
    query, createPage, getPageBlocksTree, appendBlockInPage, insertBlock."""

    def __init__(self):
        self.pages, self.days, self.asked, self.seq = {}, {}, None, 0
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                ans = fake.call(body["method"], body.get("args") or [])
                data = json.dumps(ans).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def call(self, method, args):
        if method == "logseq.DB.datascriptQuery":
            q = args[0]
            if ":block/journal-day" in q:
                day = int(q.split(":block/journal-day")[1].split("]")[0])
                self.asked = day
                return [[self.days[day]]] if day in self.days else []
            return []
        if method == "logseq.Editor.createPage":
            self.days[self.asked] = args[0]
            self.pages[args[0]] = []
            return {}
        if method == "logseq.Editor.getPageBlocksTree":
            return self.pages.get(args[0], [])
        self.seq += 1
        block = {"uuid": f"u{self.seq}", "content": args[1]}
        if method == "logseq.Editor.appendBlockInPage":
            self.pages[args[0]].append(block)
        elif method == "logseq.Editor.insertBlock":
            for blocks in self.pages.values():
                for i, b in enumerate(blocks):
                    if b["uuid"] == args[0]:
                        blocks.insert(i, block)
                        return {}
        return {}


def run_logseq(s, cli):
    print("lcars-cli logseq export: the tags:: line")
    a = post(s, {"kind": "lq_walk, lq_dog, lq park", "title": "the walk", "content": "line one\nline two",
                 "created_at_utc": "2099-06-15 10:00:00"})[1]
    b = post(s, {"kind": "lq_walk", "title": "", "content": "untagged", "created_at_utc": "2099-06-15 09:00:00"})[1]
    c = post(s, {"kind": "lq_note, lq_dog", "title": "", "content": "first line\nsecond",
                 "created_at_utc": "2099-06-15 08:00:00"})[1]
    check(a.get("tags") == ["lq_dog", "lq_park"] and c.get("tags") == ["lq_dog"], "three entries on a day of 2099")
    ls = FakeLogseq()
    env = dict(os.environ, TZ="UTC", LOGSEQ_URL=ls.url, LOGSEQ_TOKEN="t")

    def export():
        r = subprocess.run([str(cli), "--url", f"http://127.0.0.1:{s.port}", "--user", MAIN[0],
                            "--password", MAIN[1], "logseq", "export", "--since", "2099-06-15",
                            "--until", "2099-06-15"], capture_output=True, text=True, timeout=30, env=env)
        return r.returncode, r.stdout + r.stderr
    try:
        rc, out = export()
        blocks = [b["content"] for page in ls.pages.values() for b in page]
        by = {x.split("]", 1)[0]: x for x in blocks}
        check(rc == 0 and len(blocks) == 3, f"three blocks written (got {rc} {len(blocks)}: {out.strip()[-200:]})")
        check(by.get("10:00 [lq_walk") == "10:00 [lq_walk] the walk\ntags:: lq_dog, lq_park\nline one\nline two",
              f"a titled entry: tags:: under the title, before the text (got {by.get('10:00 [lq_walk')!r})")
        check(by.get("09:00 [lq_walk") == "09:00 [lq_walk] untagged", "an untagged entry has no tags:: line")
        check(by.get("08:00 [lq_note") == "08:00 [lq_note] first line\ntags:: lq_dog\nsecond",
              f"no title: the line under the first one (got {by.get('08:00 [lq_note')!r})")
        rc, out = export()
        again = [b["content"] for page in ls.pages.values() for b in page]
        check(rc == 0 and again == blocks, "a second run adds nothing and changes nothing")
    finally:
        ls.srv.shutdown()
    for e in (a, b, c):
        s.req(MAIN, "DELETE", f"/entries/{e['id']}")


def run_column(binary, tmp):
    print("the column, added to a journal from before tags")
    d = tmp / "old"
    s = Server(binary, d, {})
    s.req(MAIN, "POST", "/entries", {"kind": "note", "title": "old row"})
    s.proc.terminate()
    s.proc.wait(5)
    s.log.close()
    db = sqlite3.connect(d / "lcars.db")
    db.execute("ALTER TABLE entries DROP COLUMN tags")
    db.commit()
    db.close()
    s = Server(binary, d, {})
    try:
        rows = s.req(MAIN, "GET", "/entries")[1]
        check(len(rows) == 1 and rows[0]["tags"] == [], "the old row reads tags []")
        check("Added entries.tags" in (d / "server.log").read_text(), "the start log says the column was added")
        st, row = post(s, {"kind": "note, new", "title": "after"})
        check(row.get("tags") == ["new"], "and takes tags")
    finally:
        s.proc.terminate()
        s.proc.wait(5)
        s.log.close()


def main():
    tmp = pathlib.Path(killclean.mkdtemp(prefix="lcars-tags-"))
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = tmp / "lcars"
        build(binary)
    cli = tmp / "lcars-cli"
    build_cli(cli)
    env = {"LCARS_NO1_USER": NO1[0], "LCARS_NO1_PASS": NO1[1],
           "LCARS_CREW_USER": CREW[0], "LCARS_CREW_PASS": CREW[1],
           "LCARS_STEWARD_USER": STEWARD[0], "LCARS_STEWARD_PASS": STEWARD[1]}
    s = Server(binary, tmp / "main", env)
    try:
        run_writes(s)
        run_filters(s)
        run_gates(s)
        run_cli(s, cli)
        run_logseq(s, cli)
        check(s.proc.poll() is None, "the server is still up")
    finally:
        s.proc.terminate()
        s.proc.wait(5)
        s.log.close()
    run_column(binary, tmp)
    if fails:
        print(f"\n{len(fails)} of {checks[0]} checks failed; server logs under {tmp}")
        sys.exit(1)
    print(f"\nall {checks[0]} checks passed")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
