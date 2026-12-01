#!/usr/bin/env python3
"""scripts/engineer_main.py, the server's way into engineer.py: engineer.py
imported, so its bytecode is cached, rather than compiled from source on
every run (~100 ms of a poll the console makes every 2 s).

The launcher answers as the script does - the same JSON and exit status for
a poll from the tail, from an offset, a page back, an unknown engineer, the
help - against a temp HOME's transcript and a temp state directory; its
bytecode goes under $XDG_CACHE_HOME/lcars-eng/pycache, never a __pycache__
beside engineer.py (the live checkout's), and a second run reads it rather
than writing it again. Then the real server, built to a temp path, started in
a directory whose scripts/ is this one with no LCARS_ENGINEER_SCRIPT: GET
/engineer/<name>?off= runs the launcher (its cache appears) and answers what
the script does, and the server's log line counts the wait for a kept-alive
connection's next request as `idle`, not as the request's own time.

    python3 scripts/test_engineer_main.py      (LCARS_TEST_BIN skips the build;
                                                SKIP_ROUTE=1 the server)
"""

import atexit
import base64
import glob
import http.client
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="engmain-test-")
atexit.register(shutil.rmtree, TMP, True)
_procs = []


def _killed(sig, _frame):
    for p in _procs:
        if p.poll() is None:
            p.kill()
    shutil.rmtree(TMP, ignore_errors=True)
    signal.signal(sig, signal.SIG_DFL)
    os.kill(os.getpid(), sig)


for _sig in (signal.SIGTERM, signal.SIGHUP):
    signal.signal(_sig, _killed)
STATE, ROOT, FAKE_HOME, CACHE = (os.path.join(TMP, d) for d in ("state", "eng", "home", "cache"))
# herdr stood in for (HOME's .local/bin is the temp one): no agent, so every
# engineer is "off"
ENV = dict(os.environ, HOME=FAKE_HOME, XDG_CACHE_HOME=CACHE, LCARS_ENG_STATE=STATE, LCARS_ENG_ROOT=ROOT,
           LCARS_ENG_SEAT="0", PATH="/usr/local/bin:/usr/bin:/bin")
for k in ("LCARS_URL", "LCARS_AUTH_USER", "LCARS_AUTH_PASS"):
    ENV.pop(k, None)
SID = "0a1b2c3d-1111-4000-8000-000000000000"
KEY = "k" * 24
OWNER = ("captain", "pw-owner")


def line(i):
    kind = "user" if i % 2 == 0 else "assistant"
    content = f"message {i} " + "x" * (i % 7) * 40 if kind == "user" else [{"type": "text", "text": f"answer {i}"}]
    return json.dumps({"type": kind, "timestamp": "2026-10-30T10:00:00.000Z",
                       "message": {"role": kind, "content": content}})


LINES = [line(i) for i in range(60)]
MID = sum(len(ln) + 1 for ln in LINES[:30])


def setup_files():
    proj = os.path.join(FAKE_HOME, ".claude", "projects", "-x-eng-ada")
    os.makedirs(proj, exist_ok=True)
    with open(os.path.join(proj, SID + ".jsonl"), "w") as f:
        f.write("".join(ln + "\n" for ln in LINES))
    bindir = os.path.join(FAKE_HOME, ".local", "bin")
    os.makedirs(bindir)
    with open(os.path.join(bindir, "herdr"), "w") as f:
        f.write("#!/bin/sh\necho '{\"result\": {}}'\n")
    os.chmod(os.path.join(bindir, "herdr"), 0o755)
    os.makedirs(STATE, exist_ok=True)
    with open(os.path.join(STATE, "ada.json"), "w") as f:
        json.dump({"name": "ada", "session": SID, "title": "Ada", "past": []}, f)


setup_files()


def run(script, *args):
    p = subprocess.run([sys.executable, os.path.join(HERE, script), *args], env=ENV,
                       capture_output=True, text=True, timeout=60)
    return p.returncode, p.stdout, p.stderr


def answer(text):
    """A poll's JSON less the fields that are the moment's own."""
    d = json.loads(text)
    for k in ("now", "elapsed_min"):
        d.pop(k, None)
    return d


def cached():
    # hidden directories too: the prefix mirrors the checkout's own path,
    # and glob's ** skips a dotted one (a checkout under ~/.cache, as the
    # release's export makes its scratch clone)
    return glob.glob(os.path.join(CACHE, "lcars-eng", "pycache", "**", "engineer.*.pyc"), recursive=True,
                     include_hidden=True)


class Launcher(unittest.TestCase):
    """engineer_main.py answers as engineer.py does, from cached bytecode."""

    def test_a_poll_answers_the_same(self):
        for args in (("-1", "-1"), (str(MID), "-1"), ("-1", str(MID))):
            a, b = run("engineer.py", "poll", "ada", *args, "-", "-"), run("engineer_main.py", "poll", "ada", *args, "-", "-")
            self.assertEqual((a[0], b[0]), (0, 0), (args, a[2], b[2]))
            self.assertEqual(answer(a[1]), answer(b[1]), args)
            self.assertTrue(answer(b[1])["events"], args)

    def test_a_failure_and_the_help_the_same(self):
        for args in (("poll", "nobody", "-1"), ("poll", "Bad Name"), ("no-such-verb",), ("--help",)):
            a, b = run("engineer.py", *args), run("engineer_main.py", *args)
            self.assertEqual(a[:2], b[:2], args)
        self.assertEqual(run("engineer_main.py", "poll", "nobody", "-1")[0], 2)

    def test_the_bytecode_is_cached_out_of_the_checkout(self):
        beside = glob.glob(os.path.join(HERE, "__pycache__", "engineer.*.pyc"))
        before = {f: os.stat(f).st_mtime_ns for f in beside}
        self.assertEqual(run("engineer_main.py", "poll", "ada", "-1")[0], 0)
        pyc = cached()
        self.assertEqual(len(pyc), 1, pyc)
        # the cache is engineer.py's own path under the prefix
        self.assertEqual(os.path.dirname(pyc[0]), os.path.join(CACHE, "lcars-eng", "pycache") + HERE)
        stamp = os.stat(pyc[0]).st_mtime_ns
        self.assertEqual(run("engineer_main.py", "poll", "ada", "-1")[0], 0)
        self.assertEqual(os.stat(pyc[0]).st_mtime_ns, stamp, "a second run wrote the bytecode again")
        after = glob.glob(os.path.join(HERE, "__pycache__", "engineer.*.pyc"))
        self.assertEqual({f: os.stat(f).st_mtime_ns for f in after}, before, "a __pycache__ beside engineer.py")


@unittest.skipIf(os.environ.get("SKIP_ROUTE") == "1", "SKIP_ROUTE=1")
class Route(unittest.TestCase):
    """GET /engineer/<name>?off= on the real server, by its default path."""

    @classmethod
    def setUpClass(cls):
        tmp = os.path.join(TMP, "route")
        os.makedirs(tmp)
        # the unit's WorkingDirectory is the live checkout: its scripts/ here
        os.symlink(HERE, os.path.join(tmp, "scripts"))
        sys.path.insert(0, os.path.join(HERE, "..", "lcars-ui", "test"))
        from caldav import build, free_port
        binary = os.environ.get("LCARS_TEST_BIN")
        if not binary:
            binary = os.path.join(TMP, "lcars")
            build(binary)
        cls.port = free_port()
        env = dict(ENV, LCARS_EMBED="0", LCARS_CHAT="0", LCARS_AUTH_USER=OWNER[0], LCARS_AUTH_PASS=OWNER[1],
                   LCARS_ENGINEER="1", LCARS_ENGINEER_KEY=KEY)
        for k in ("LCARS_ENGINEER_LOGIN", "LCARS_ENGINEER_SCRIPT", "LCARS_DATA_DIR"):
            env.pop(k, None)
        cls.logpath = os.path.join(tmp, "server.log")
        cls.log = open(cls.logpath, "w")
        # line-buffered, so the log can be read as it is written
        pre = ["stdbuf", "-oL", "-eL"] if shutil.which("stdbuf") else []
        cls.proc = subprocess.Popen(pre + [binary, "--port", str(cls.port)], cwd=tmp, env=env,
                                    stdout=cls.log, stderr=subprocess.STDOUT)
        _procs.append(cls.proc)
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{cls.port}/health", timeout=1).read()
                break
            except OSError:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(5)
        cls.log.close()

    def test_the_poll_runs_the_launcher_and_the_log_says_idle(self):
        shutil.rmtree(CACHE, ignore_errors=True)
        h = {"Authorization": "Basic " + base64.b64encode(f"{OWNER[0]}:{OWNER[1]}".encode()).decode(),
             "X-LCARS-Engineer-Key": KEY}
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        bodies = []
        for i, off in enumerate((str(MID), str(MID))):
            if i:
                time.sleep(0.6)  # the kept-alive connection waits for the next poll
            c.request("GET", f"/engineer/ada?off={off}", headers=h)
            r = c.getresponse()
            bodies.append((r.status, r.read()))
        c.close()
        self.assertEqual(bodies[0][0], 200, bodies[0][1][:300])
        self.assertTrue(cached(), "the server did not run engineer_main.py")
        want = run("engineer.py", "poll", "ada", str(MID), "-1", "-", "-")
        self.assertEqual(answer(bodies[1][1]), answer(want[1]))
        time.sleep(0.2)  # the reply's line follows its last byte
        with open(self.logpath) as f:
            replies = re.findall(r"HTTP Reply: 200 \(idle +([\d.]+) ms, rcv +([\d.]+) ms, proc +([\d.]+) ms\)", f.read())
        self.assertGreaterEqual(len(replies), 3, replies)  # /health, then the two polls
        idle, rcv, _ = map(float, replies[-1])
        # the 0.6 s between the polls is the connection's idle time, and
        # none of it the request's
        self.assertGreater(idle, 500, replies)
        self.assertLess(rcv, 100, replies)


if __name__ == "__main__":
    unittest.main()
