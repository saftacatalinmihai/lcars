#!/usr/bin/env python3
"""The yeoman's title on write (lcars_titler.h, docs/design/titler.md).

    python3 test/titler.py     (~60s; LCARS_TEST_BIN=<binary> skips the build)

claude is stood in for by a script that appends each run (argv, stdin) to a
file and answers what the mode file says:

- an untitled entry of 25 words or more, posted over the API, gets one
  crew_yeoman entry within seconds: "title <id> to <title>"; the run is haiku with no tools, the system
  prompt replaced, the entry and its kind's titles in the message;
- the reply cleaned: quotes, a date of the model's own, a trailing period;
- one run per entry: edited again, it is not run twice;
- left alone: an entry under 25 words, one titled by hand, an app kind, a
  Secret one (its words in no run's stdin);
- POST /titler/<id>: under the threshold too (201, the proposal written),
  a reply of NONE (200, title null, nothing written), a title of his own
  (409), a Secret entry (403, never run), a limited login (403), GET (405),
  no entry (404);
- claude's stderr: a long warning before its JSON is a title all the same,
  and the warning in the service log;
- the hour's cap spent: the thread says so once and does not look again
  until a change wakes it (the wait to the cap's own end is an hour, not
  run here);
- the log names ids and outcomes, never a word of an entry.

A scratch server is built from the lcars-release compile line (to a temp
path, never ./lcars) on an empty database and temp directories.
"""
import base64
import http.client
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import killclean  # noqa: E402 - its scratch goes when the run is killed
from caldav import build, free_port  # noqa: E402

MAIN = ("t", "t")
NO1 = ("no1", "no1-password-0123456789")
TZ = "Europe/Helsinki"

fails = []
checks = [0]


def check(cond, msg):
    checks[0] += 1
    print(("  ok   " if cond else "  FAIL ") + msg, flush=True)
    if not cond:
        fails.append(msg)


CLAUDE = """#!/usr/bin/env python3
import json, os, sys
mode = json.load(open(os.environ["STUB_MODE"]))
data = sys.stdin.read()
with open(os.environ["STUB_OUT"], "a") as f:
    f.write(json.dumps({"argv": sys.argv[1:], "stdin": data}) + "\\n")
# a warning before the JSON: 200 KB, over a pipe's buffer and the output's cap
if mode.get("warn"):
    sys.stderr.write("stub-warning on stderr\\n" * 9000)
    sys.stderr.flush()
print(json.dumps({"type": "result", "is_error": False, "result": mode.get("reply", ""), "session_id": "x"}))
"""

WORDS30 = ("We walked the long way round the lake this morning, the dog chasing ducks the whole time, "
           "and stopped at the kiosk for coffee before the rain came in over the hills at ten.")
SECRET = ("zebra quartz " * 15).strip()


class Server:
    def __init__(self, binary, tmp):
        self.port = free_port()
        self.tmp = tmp
        self.runs = tmp / "runs.jsonl"
        self.mode_file = tmp / "mode.json"
        self.mode(reply="Morning walk round the lake")
        claude = tmp / "claude"
        claude.write_text(CLAUDE)
        claude.chmod(0o755)
        (tmp / "home").mkdir()
        env = dict(os.environ, LCARS_EMBED="0", LCARS_CHAT="1", LCARS_CLAUDE_BIN=str(claude),
                   LCARS_CHAT_DIR=str(tmp / "home"), STUB_OUT=str(self.runs), STUB_MODE=str(self.mode_file),
                   LCARS_MEDIA_ROOT=str(tmp / "nas"), LCARS_MEDIA_CACHE=str(tmp / "cache"), LCARS_TZ=TZ,
                   LCARS_AUTH_USER=MAIN[0], LCARS_AUTH_PASS=MAIN[1], LCARS_NO1_USER=NO1[0], LCARS_NO1_PASS=NO1[1])
        for k in ("LCARS_ENGINEER", "LCARS_ENGINEER_KEY", "LCARS_TITLER"):
            env.pop(k, None)
        self.log_path = tmp / "server.log"
        self.log = open(self.log_path, "w")
        pre = ["stdbuf", "-oL", "-eL"] if shutil.which("stdbuf") else []
        self.proc = killclean.child(subprocess.Popen(pre + [str(binary), "--http-only", "--port", str(self.port)],
                                                     cwd=tmp, env=env, stdout=self.log, stderr=subprocess.STDOUT))
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=1).read()
                return
            except OSError:
                time.sleep(0.1)
        sys.exit("titler: the scratch server did not come up; see " + str(self.log_path))

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except Exception:
            self.proc.kill()
        self.log.close()

    def mode(self, **m):
        self.mode_file.write_text(json.dumps(m))

    def req(self, method, path, body=None, login=MAIN, timeout=40):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        h = {"Authorization": "Basic " + base64.b64encode(f"{login[0]}:{login[1]}".encode()).decode()}
        if body is not None:
            h["Content-Type"] = "application/json"
            body = json.dumps(body)
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read()
        c.close()
        try:
            return r.status, json.loads(data)
        except ValueError:
            return r.status, data

    def post(self, **e):
        st, r = self.req("POST", "/entries", e)
        assert st in (200, 201), (st, r)
        return r["id"]

    def all_runs(self):
        try:
            return [json.loads(ln) for ln in self.runs.read_text().splitlines() if ln.strip()]
        except OSError:
            return []

    def proposals(self, eid):
        st, rows = self.req("GET", "/entries?kind=crew_yeoman&limit=200")
        out = []
        for r in rows if st == 200 else []:
            st2, full = self.req("GET", f"/entries/{r['id']}")
            if f"title {eid} to " in (full.get("content") or ""):
                out.append(full)
        return out

    def wait_proposal(self, eid, secs=25):
        for _ in range(secs * 4):
            p = self.proposals(eid)
            if p:
                return p
            time.sleep(0.25)
        return []


def run_checks(s):
    print("-- on write: an untitled entry with enough words --")
    a = s.post(kind="log", title="", content=WORDS30)
    small = s.post(kind="log", title="", content="coffee at the kiosk")
    mine = s.post(kind="log", title="lake walk", content=WORDS30)
    crew = s.post(kind="crew_note", title="", content=WORDS30)
    ps = s.wait_proposal(a)
    check(len(ps) == 1, f"one proposal for #{a} within seconds ({len(ps)})")
    st, row = s.req("GET", f"/entries/{a}")
    want = f"title {a} to Morning walk round the lake"
    body = ps[0].get("content", "") if ps else ""
    check(want in body.split("\n"), f"its line is “{want}”, the title alone, on a line of its own")
    check(ps and ps[0].get("kind") == "crew_yeoman" and ps[0].get("title") == f"Title for #{a}",
          "a crew_yeoman entry titled Title for #<id>")
    check(row.get("title") in ("", "HTTP Entry"), f"nothing written onto the entry itself ({row.get('title')!r})")
    runs = s.all_runs()
    r0 = runs[0] if runs else {"argv": [], "stdin": ""}
    argv = r0["argv"]
    check("--model" in argv and argv[argv.index("--model") + 1] == "haiku", "haiku")
    check("--tools" in argv and argv[argv.index("--tools") + 1] == "", 'no tools (--tools "")')
    check("--system-prompt" in argv and "NONE" in argv[argv.index("--system-prompt") + 1],
          "the system prompt replaced, with the NONE rule")
    check("--no-session-persistence" in argv and "--resume" not in argv, "no session kept")
    check('<entry kind="log">' in r0["stdin"] and WORDS30 in r0["stdin"], "the entry's text in <entry>")
    check("lake walk" in r0["stdin"].split("</titles>")[0], "the kind's titles in <titles>, the register")

    print("-- once per entry; the rest left alone --")
    s.req("PATCH", f"/entries/{a}", {"content": WORDS30 + " Then home."})
    sec = s.post(kind="log", title="", content="placeholder for the secret row")
    db = sqlite3.connect(s.tmp / "lcars.db")
    db.execute("UPDATE entries SET classification = 2, content = ?, "
               "last_modified_at_utc = strftime('%Y-%m-%d %H:%M:%S','now','utc') WHERE id = ?", (SECRET, sec))
    db.commit()
    db.close()
    time.sleep(14)
    runs = s.all_runs()
    check(len(runs) == 1, f"no second run: edited #{a}, short #{small}, titled #{mine}, crew #{crew}, Secret #{sec} ({len(runs)} runs)")
    check(not any("zebra" in r["stdin"] for r in runs), "a Secret entry's words in no run")
    for e in (small, mine, crew, sec):
        check(not s.proposals(e), f"no proposal for #{e}")

    print("-- a reply cleaned --")
    s.mode(reply='"2026-01-01 - Rain over the hills."\nsecond line')
    b = s.post(kind="log", title="HTTP Entry", content=WORDS30 + " Again tomorrow.")
    ps = s.wait_proposal(b)
    st, row = s.req("GET", f"/entries/{b}")
    want = f"title {b} to Rain over the hills"
    check(ps and want in ps[0]["content"].split("\n"), f"quotes, its own date, a period and a second line dropped: “{want}”")

    print("-- POST /titler/<id>, on demand --")
    time.sleep(1)
    s.mode(reply="Coffee at the kiosk")
    st, r = s.req("POST", f"/titler/{small}")
    check(st == 201 and r.get("title") == "Coffee at the kiosk" and r.get("report"),
          f"under the threshold, on demand: 201 with the title and the report ({st} {r})")
    check(len(s.proposals(small)) == 1, "and its proposal written")
    s.mode(reply="NONE")
    st, r = s.req("POST", f"/titler/{crew - 0}")
    check(st == 409, f"an app kind refused, 409 ({st})")
    n = len(s.all_runs())
    thin = s.post(kind="log", title="", content="test")
    time.sleep(1)
    st, r = s.req("POST", f"/titler/{thin}")
    check(st == 200 and r.get("title") is None, f"NONE: 200, title null ({st} {r})")
    check(not s.proposals(thin), "and nothing written")
    check(len(s.all_runs()) == n + 1, "one run for it")
    st, r = s.req("POST", f"/titler/{mine}")
    check(st == 409 and "title of its own" in r.get("error", ""), f"a title of his own: 409 ({st})")
    n = len(s.all_runs())
    st, r = s.req("POST", f"/titler/{sec}")
    check(st == 403 and "Secret" in r.get("error", ""), f"a Secret entry: 403 ({st})")
    check(len(s.all_runs()) == n, "and never run")
    st, r = s.req("POST", f"/titler/{small}", login=NO1)
    check(st == 403, f"Number One's login: 403 ({st})")
    st, r = s.req("GET", f"/titler/{small}")
    check(st == 405, f"GET: 405 ({st})")
    st, r = s.req("POST", "/titler/999999")
    check(st == 404, f"no entry: 404 ({st})")

    print("-- raised to Secret: the suggestion goes --")
    s.mode(reply="Zebra crossing at noon")
    time.sleep(1)
    up = s.post(kind="log", title="", content="the zebra crossing at noon")
    other = s.post(kind="log", title="", content="the walk along the river at noon")
    st, r = s.req("POST", f"/titler/{up}")
    check(st == 201 and r.get("report"), f"a suggestion for #{up} ({st} {r})")
    rep = r.get("report")
    time.sleep(1)
    s.mode(reply="River walk")
    st, r = s.req("POST", f"/titler/{other}")
    kept = r.get("report")
    check(st == 201 and kept, f"and one for #{other} ({st} {r})")
    db = sqlite3.connect(s.tmp / "lcars.db")
    db.execute("UPDATE entries SET classification = 2, content = '', "
               "last_modified_at_utc = strftime('%Y-%m-%d %H:%M:%S','now','utc') WHERE id = ?", (up,))
    db.commit()
    gone = None
    for _ in range(60):
        gone = db.execute("SELECT deleted, content, title FROM entries WHERE id = ?", (rep,)).fetchone()
        if gone[0]:
            break
        time.sleep(0.25)
    check(gone and gone[0] == 1, f"its suggestion deleted on the titler's next wake ({gone and gone[0]})")
    check(gone and "Zebra" not in gone[1], "and the title's words out of the row")
    still = db.execute("SELECT deleted, content FROM entries WHERE id = ?", (kept,)).fetchone()
    db.close()
    check(still[0] == 0 and "River walk" in still[1], "another entry's suggestion left alone")
    check(not s.proposals(up), "no proposal for it through the API")


def stderr_checks(s):
    print("-- claude's stderr: the service log, never the answer --")
    s.mode(reply="Warned but answered", warn=True)
    e = s.post(kind="log", title="", content=WORDS30 + " Warned.")
    st, r = s.req("POST", f"/titler/{e}")
    s.mode(reply="Morning walk round the lake")
    check(st == 201 and r.get("title") == "Warned but answered", f"200 KB on stderr before the JSON: still a title ({st} {r})")
    check("stub-warning on stderr" in s.log_path.read_text(), "and the warning is in the service log")


SPENT = "Titler: the hour's titles are spent"


def cap_checks(s):
    print("-- the hour's cap spent: the thread waits, no look every 2 s --")
    spent = False
    for i in range(40):
        e = s.post(kind="log", title="", content=f"{WORDS30} Cap {i}.")
        for _ in range(100):
            st, r = s.req("POST", f"/titler/{e}")
            if st != 429 or "spent" in str(r):
                break
            time.sleep(0.05)                     # the thread's own run: one at a time
        if st == 429:
            spent = True
            break
    check(spent, f"the cap answers 429 after {i} asks")
    left = s.post(kind="log", title="", content=WORDS30 + " Past the cap.")
    count = lambda: s.log_path.read_text().count(SPENT)
    for _ in range(60):
        if count():
            break
        time.sleep(0.25)
    check(count() >= 1, "the thread finds the cap spent, and says so")
    time.sleep(1)
    n = count()
    time.sleep(9)
    check(count() == n, f"no look in the 9 s after ({count() - n} more; it was one every 2 s)")
    check(not s.proposals(left), "and no run for the entry waiting")
    st, row = s.req("GET", f"/entries/{left}")
    st, _ = s.req("PATCH", f"/entries/{left}", {"content": WORDS30 + " Past the cap, again.", "if_modified": row["last_modified_at_utc"]})
    check(st == 200, "a change to the journal")
    for _ in range(48):
        if count() > n:
            break
        time.sleep(0.25)
    check(count() > n, "wakes it for one look (the Secret sweep runs on each)")


def log_checks(s):
    log = s.log_path.read_text()
    check("Titler: titling untitled entries of 25 words" in log, "the start log says the titler is on")
    check("Titler: #" in log and " titled in #" in log, "a run's log line: the id and the proposal's")
    check("suggestion(s) for Secret entries taken away" in log, "the sweep's log line, a count")
    check("kiosk" not in log.lower() and "lake" not in log.lower() and "zebra" not in log.lower(),
          "no word of any entry in the log")


def main():
    tmp = pathlib.Path(killclean.mkdtemp("lcars-titler-"))
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = str(tmp / "lcars")
        build(binary)
    (tmp / "s1").mkdir()
    s = Server(binary, tmp / "s1")
    try:
        run_checks(s)
        stderr_checks(s)
        log_checks(s)
    finally:
        s.stop()
    # a journal of its own: the cap spent would refuse every check above
    (tmp / "s2").mkdir()
    s = Server(binary, tmp / "s2")
    try:
        cap_checks(s)
    finally:
        s.stop()
    print(f"\n{checks[0] - len(fails)}/{checks[0]} checks passed")
    if fails:
        print("kept for a look:", tmp)
        sys.exit(1)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
