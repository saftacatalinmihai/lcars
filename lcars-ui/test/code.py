#!/usr/bin/env python3
"""The Code view's routes (docs/design/code-pairing.md, section 3):
GET /engineer/<name>/{changes,diff,file} through the gate.

    python3 test/code.py     (~40s; LCARS_TEST_BIN=<binary> skips the build)

- with engineer.py stood in for by a script that keeps its argv: the fixed
  argv each route builds, and every refusal of the C side's checks (a "..",
  an absolute path, a leading dash, a backslash, a control byte, a %00, one
  byte over the cap, a target the request line would cut, a hash or a number of the wrong shape) answered with the
  script never started; each status the script's exit gives (400, 404, 413,
  504, 500); a POST a 405;
- POST /engineer/number-one/answer: the body on `answer number-one`'s
  stdin whole, never argv; one byte over the cap a 413, the script's exit 3
  a 409, a GET a 405, the limited logins refused, the script never started;
- the gate: no key, a wrong key, a wrong tailnet login, and every limited
  login (Number One's, the crew's, the steward's) refused with the script
  never started; engineers off a 404;
- the real engineer.py on a scratch repository, through the server: the
  live diff, a window, a gitignored file, the refused list, a symlink out.

A scratch server is built from the lcars-release compile line (to a temp
path, never ./lcars) on an empty database and temp directories.
"""
import base64
import http.client
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import killclean  # noqa: E402 - its scratch goes when the run is killed
from caldav import build, free_port  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
MAIN = ("t", "t")
NO1 = ("no1", "no1-password-0123456789")
CREW = ("crew", "crew-password-0123456789")
STEWARD = ("steward", "steward-password-0123456789")
KEY = "k" * 24
LOGIN = "captain@example.org"
NAME = "tester-c1"
H40 = "a" * 40

fails = []
checks = [0]


def check(cond, msg):
    checks[0] += 1
    print(("  ok   " if cond else "  FAIL ") + msg, flush=True)
    if not cond:
        fails.append(msg)


# keeps its argv, and exits as the path it was given says
STANDIN = r"""#!/usr/bin/env python3
import json, os, sys
with open(os.environ["STUB_OUT"], "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\n")
stdin = sys.stdin.read()
with open(os.environ["STUB_OUT"] + ".in", "w") as f:
    f.write(stdin)
code = {"exit2": 2, "exit4": 4, "exit5": 5, "exit6": 6, "exit9": 9}.get(sys.argv[3] if len(sys.argv) > 3 else "", 0)
code = 3 if "exit3" in stdin else code
print(json.dumps({"ok": code == 0, "argv": sys.argv[1:]}))
sys.exit(code)
"""


class Server:
    def __init__(self, binary, tmp, script, **extra):
        self.port = free_port()
        self.stub = tmp / "argv.jsonl"
        self.stub.write_text("")
        env = dict(os.environ, LCARS_EMBED="0", LCARS_CHAT="0", LCARS_TITLER="0",
                   LCARS_AUTH_USER=MAIN[0], LCARS_AUTH_PASS=MAIN[1],
                   LCARS_NO1_USER=NO1[0], LCARS_NO1_PASS=NO1[1],
                   LCARS_CREW_USER=CREW[0], LCARS_CREW_PASS=CREW[1],
                   LCARS_STEWARD_USER=STEWARD[0], LCARS_STEWARD_PASS=STEWARD[1],
                   LCARS_ENGINEER="1", LCARS_ENGINEER_KEY=KEY, LCARS_ENGINEER_LOGIN=LOGIN,
                   LCARS_ENGINEER_SCRIPT=str(script), STUB_OUT=str(self.stub),
                   LCARS_MEDIA_ROOT=str(tmp), LCARS_MEDIA_CACHE=str(tmp / "cache"), **extra)
        self.log = open(tmp / "server.log", "w")
        self.proc = killclean.child(subprocess.Popen([str(binary), "--port", str(self.port)], cwd=tmp, env=env,
                                                     stdout=self.log, stderr=subprocess.STDOUT))
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=1).read()
                return
            except OSError:
                time.sleep(0.1)
        sys.exit("code: the scratch server did not come up; see " + str(tmp / "server.log"))

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except Exception:
            self.proc.kill()
        self.log.close()

    def req(self, path, method="GET", login=MAIN, key=KEY, tail=LOGIN, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        h = {"Authorization": "Basic " + base64.b64encode(f"{login[0]}:{login[1]}".encode()).decode(),
             "X-LCARS-Client": "web"}
        if key:
            h["X-LCARS-Engineer-Key"] = key
        if tail:
            h["Tailscale-User-Login"] = tail
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read()
        c.close()
        try:
            return r.status, json.loads(data)
        except ValueError:
            return r.status, {}

    def argvs(self):
        return [json.loads(x) for x in self.stub.read_text().splitlines()]

    def stdin(self):
        return pathlib.Path(str(self.stub) + ".in").read_text()

    def clear(self):
        self.stub.write_text("")


def q(s):
    return urllib.parse.quote(s, safe="")


def argv_checks(s):
    print("the argv")
    base = f"/engineer/{NAME}"
    cases = [
        ("/changes", ["code-changes", NAME, "-", "-", "-"]),
        ("/changes?since=abc123", ["code-changes", NAME, "abc123", "-", "-"]),
        ("/changes?commit=abc1234", ["code-changes", NAME, "-", "abc1234", "-"]),
        ("/changes?at=abc1234", ["code-changes", NAME, "-", "-", "abc1234"]),
        ("/tour", ["code-tour", NAME]),
        ("/diff?path=" + q("lcars-ui/index.html"), ["code-diff", NAME, "lcars-ui/index.html", "-", "-"]),
        (f"/diff?path=a.c&commit={H40}", ["code-diff", NAME, "a.c", H40, "-"]),
        ("/diff?path=a.c&at=abcdef1", ["code-diff", NAME, "a.c", "-", "abcdef1"]),
        ("/file?path=a.c", ["code-file", NAME, "a.c", "1", "1000", "-"]),
        ("/file?path=a.c&from=30&n=20", ["code-file", NAME, "a.c", "30", "20", "-"]),
        (f"/file?path=a.c&rev={H40}", ["code-file", NAME, "a.c", "1", "1000", H40]),
        ("/file?list=1", ["code-file", NAME, "-"]),
        ("/file?path=" + q("a dir/b c.txt"), ["code-file", NAME, "a dir/b c.txt", "1", "1000", "-"]),
        ("/file?path=" + q("x" * 200), ["code-file", NAME, "x" * 200, "1", "1000", "-"]),
    ]
    for tail, want in cases:
        s.clear()
        st, j = s.req(base + tail)
        check(st == 200 and s.argvs() == [want], f"{tail[:40]} is {want[:3]}")


def refusal_checks(s):
    print("the C side's refusals, the script never started")
    base = f"/engineer/{NAME}"
    bad = {"..": "../x", "a .. segment": "a/../../x", ".. alone": "..", "absolute": "/etc/passwd",
           "a leading dash": "-rf", "the argv's own none": "-", "a backslash": "a\\b", "a newline": "a\nb",
           "a control byte": "a\x01b", "DEL": "a\x7fb", "cut by the request line": "x" * 300,
           "over the cap": "x" * 513, "far over it": "x" * 900}
    for what, p in bad.items():
        for verb in ("file", "diff"):
            s.clear()
            st, _ = s.req(f"{base}/{verb}?path={q(p)}")
            check(st == 400 and not s.argvs(), f"{verb}: {what}")
    raw = ["/file?path=a.c%00.png", "/diff?path=a.c%00.png", "/file?path=%00", "/changes?since=%00",
           "/file?path=a.c&from=1%00", "/file?path=", "/diff?path=", "/diff", "/file", "/file?list=2",
           "/file?path=a.c&from=x", "/file?path=a.c&n=-1", "/file?path=a.c&from=", "/file?path=a.c&from=1234567890",
           "/file?path=a.c&rev=HEAD", "/file?path=a.c&rev=abc", "/file?path=a.c&rev=" + "A" * 40,
           "/file?path=a.c&rev=" + "a" * 41, "/diff?path=a.c&commit=main", "/diff?path=a.c&commit=--all",
           "/diff?path=a.c&at=../x", "/changes?since=--all", "/changes?since=XYZ", "/changes?since=" + "a" * 65,
           "/changes?commit=--all", "/changes?commit=abc", "/changes?commit=" + "a" * 41]
    for tail in raw:
        s.clear()
        st, _ = s.req(base + tail)
        check(st == 400 and not s.argvs(), f"{tail[:48]} a 400")
    for verb in ("changes", "diff", "file", "tour"):
        s.clear()
        st, _ = s.req(f"{base}/{verb}?path=a.c", method="POST")
        check(st == 405 and not s.argvs(), f"POST {verb} a 405")
    st, _ = s.req("/engineer/Bad%20Name/file?path=a.c")
    check(st == 404, "a bad name a 404")


def status_checks(s):
    print("the script's exit as the status")
    for path, want in (("exit2", 400), ("exit4", 404), ("exit5", 413), ("exit6", 504), ("exit9", 500)):
        st, j = s.req(f"/engineer/{NAME}/file?path={path}")
        check(st == want and j.get("ok") is False, f"{path} is a {want}, its JSON kept")


def pin_checks(s):
    """The pin's verbs: bare POSTs, the verb and the checked name their
    whole argv, a body ignored, through the same gate."""
    print("pin and unpin")
    for verb in ("pin", "unpin"):
        url = f"/engineer/{NAME}/{verb}"
        s.clear()
        st, _ = s.req(url, "POST")
        check(st == 200 and s.argvs() == [[verb, NAME]], f"POST {verb} is its verb and the name")
        s.clear()
        st, _ = s.req(f"/engineer/Bad%20Name/{verb}", "POST")
        check(st >= 400 and not s.argvs(), f"{verb}: a bad name a {st}, the script never started")
        s.clear()
        st, _ = s.req(f"/engineer/{q('a;rm')}/{verb}", "POST")
        check(st >= 400 and not s.argvs(), f"{verb}: a shell's word a {st}, the script never started")
        for who, kw in (("no key", dict(key=None)), ("Number One's login", dict(login=NO1)),
                        ("the crew's login", dict(login=CREW)), ("the steward's login", dict(login=STEWARD))):
            s.clear()
            st, _ = s.req(url, "POST", **kw)
            check(st in (401, 403) and not s.argvs(), f"{verb}, {who}: a {st}")


def answer_checks(s):
    """Number One's answer (no1-questions-in-chat, AC-3): the body to
    `answer number-one` on stdin whole, never in argv; engineer.py checks it."""
    print("POST /engineer/number-one/answer")
    url = "/engineer/number-one/answer"
    body = json.dumps({"kind": "clarify", "id": "r-1", "qid": "q0", "answer": "a new branch; rm -rf"})
    s.clear()
    st, _ = s.req(url, "POST", body=body)
    check(st == 200 and s.argvs() == [["answer", "number-one"]] and s.stdin() == body,
          "its verb and the name the argv, the body its stdin whole")
    s.clear()
    st, _ = s.req(url, "POST", body="x" * (32 * 1024))
    check(st == 200 and len(s.stdin()) == 32 * 1024, "the cap's own size taken")
    s.clear()
    st, _ = s.req(url, "POST", body="x" * (32 * 1024 + 1))
    check(st == 413 and not s.argvs(), f"one byte over the cap a {st}, the script never started")
    s.clear()
    st, j = s.req(url, "POST", body='{"exit3": 1}')
    check(st == 409 and j.get("ok") is False, f"the script's exit 3 (already answered) a {st}")
    st, _ = s.req(url, "GET")
    check(st == 405, f"a GET a {st}")
    for who, kw in (("no key", dict(key=None)), ("Number One's login", dict(login=NO1)),
                    ("the crew's login", dict(login=CREW)), ("the steward's login", dict(login=STEWARD))):
        s.clear()
        st, _ = s.req(url, "POST", body=body, **kw)
        check(st in (401, 403) and not s.argvs(), f"{who}: a {st}, the script never started")


def gate_checks(s):
    print("the gate, the script never started")
    url = f"/engineer/{NAME}/file?path=a.c"
    cases = {"no key": dict(key=None), "a wrong key": dict(key="w" * 24), "another tailnet login": dict(tail="x@y.z"),
             "no tailnet login": dict(tail=None)}
    for what, kw in cases.items():
        for route in (url, f"/engineer/{NAME}/changes", f"/engineer/{NAME}/diff?path=a.c"):
            s.clear()
            st, _ = s.req(route, **kw)
            check(st in (401, 403) and not s.argvs(), f"{what}: {route.split('/')[-1][:12]} a {st}")
    for who, login in (("Number One", NO1), ("the crew", CREW), ("the steward", STEWARD)):
        for route in (url, f"/engineer/{NAME}/changes", f"/engineer/{NAME}/diff?path=a.c", f"/engineer/{NAME}/file?list=1"):
            s.clear()
            st, _ = s.req(route, login=login)
            check(st == 403 and not s.argvs(), f"{who}, with the key: {route.split('/')[-1][:12]} a {st}")
    s.clear()
    st, _ = s.req(url, login=("t", "wrong"))
    check(st == 401 and not s.argvs(), "a wrong password a 401")


def off_checks(binary, tmp, script):
    print("engineers off")
    (tmp / "off").mkdir()
    port = free_port()
    log = open(tmp / "off" / "s.log", "w")
    env = dict({k: v for k, v in os.environ.items() if k != "LCARS_ENGINEER"}, LCARS_EMBED="0", LCARS_CHAT="0", LCARS_TITLER="0", LCARS_AUTH_USER=MAIN[0],
               LCARS_AUTH_PASS=MAIN[1], LCARS_ENGINEER_SCRIPT=str(script))
    p = killclean.child(subprocess.Popen([str(binary), "--port", str(port)], cwd=tmp / "off", env=env,
                                         stdout=log, stderr=subprocess.STDOUT))
    try:
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", port), 1).close()
                break
            except OSError:
                time.sleep(0.1)
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        h = {"Authorization": "Basic " + base64.b64encode(b"t:t").decode(), "X-LCARS-Engineer-Key": KEY}
        c.request("GET", f"/engineer/{NAME}/file?path=a.c", headers=h)
        check(c.getresponse().status == 404, "off, a 404")
    finally:
        p.terminate()
        p.wait(5)
        log.close()


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def real_checks(binary, tmp):
    print("the real engineer.py on a scratch worktree, through the gate")
    live, root, state = tmp / "live", tmp / "eng", tmp / "state"
    for d in (live, root, state):
        d.mkdir()
    git("init", "-q", "-b", "main", cwd=live)
    git("config", "user.email", "t@example.org", cwd=live)
    git("config", "user.name", "T", cwd=live)
    (live / ".gitignore").write_text(".env\n*.db\n")
    (live / "a.c").write_text("int a;\n")
    (live / "tracked.key").write_text("a key tracked by mistake\n")
    git("add", "-A", cwd=live)
    git("commit", "-qm", "base", cwd=live)
    wt = root / NAME
    git("worktree", "add", "-q", "-b", "eng/" + NAME, str(wt), cwd=live)
    (state / (NAME + ".json")).write_text(json.dumps({"title": "T", "session": "0" * 36}))
    (wt / "a.c").write_text("int a;\nint b;\n")
    (wt / ".env").write_text("A=the-value-of-the-secret\n")
    (wt / "lcars.db").write_text("SQLite\n")
    (tmp / "outside.txt").write_text("the-outside-words\n")
    os.symlink(tmp / "outside.txt", wt / "out.txt")
    (tmp / "srv").mkdir()
    s = Server(binary, tmp / "srv", REPO / "scripts" / "engineer_main.py", LCARS_LIVE=str(live), LCARS_ENG_ROOT=str(root),
               LCARS_ENG_STATE=str(state), LCARS_URL="http://127.0.0.1:9")
    try:
        base = f"/engineer/{NAME}"
        st, j = s.req(base + "/changes")
        check(st == 200 and [f["path"] for f in j.get("files", [])] == ["a.c"] and j["files"][0]["dirty"],
              "changes: the uncommitted edit, the refused and ignored not named")
        st2, j2 = s.req(f"{base}/changes?since={j.get('rev')}")
        check(st2 == 200 and j2.get("same") is True, "changes: since the same rev, {same}")
        st, j = s.req(base + "/diff?path=a.c")
        check(st == 200 and "+int b;" in j.get("diff", ""), "diff: the line added")
        st, j = s.req(base + "/file?path=a.c&from=2&n=1")
        check(st == 200 and j.get("lines") == ["int b;"] and j.get("total") == 2, "file: a window")
        st, j = s.req(base + "/file?list=1")
        check(st == 200 and "a.c" in j.get("names", []) and "tracked.key" not in j["names"], "file: the names")
        for path, words in ((".env", "no such file"), ("lcars.db", "no such file"), ("tracked.key", "not shown"),
                            ("out.txt", "outside the worktree"), ("nothing.c", "no such file")):
            st, j = s.req(f"{base}/file?path={q(path)}")
            check(st == 404 and words in j.get("error", "") and "lines" not in j, f"file: {path}: {j.get('error')}")
        st, j = s.req(f"{base}/file?path={q('../../outside.txt')}")
        check(st == 400 and "lines" not in j, f"file: a ..: {j.get('error')}")
        st, j = s.req("/engineer/number-one/changes")
        check(st == 404, "Number One has no worktree")
    finally:
        s.stop()


def main():
    tmp = pathlib.Path(killclean.mkdtemp("lcars-code-"))
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = str(tmp / "lcars")
        build(binary)
    script = tmp / "standin.py"
    script.write_text(STANDIN)
    (tmp / "s1").mkdir()
    s = Server(binary, tmp / "s1", script)
    try:
        argv_checks(s)
        refusal_checks(s)
        status_checks(s)
        gate_checks(s)
        pin_checks(s)
        answer_checks(s)
    finally:
        s.stop()
    off_checks(binary, tmp, script)
    real_checks(binary, tmp)
    print(f"\n{checks[0] - len(fails)}/{checks[0]} checks passed")
    if fails:
        print("kept for a look:", tmp)
        sys.exit(1)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
