#!/usr/bin/env python3
"""Unit tests for the deploy's web suite in scripts/engineer.py (web_suite,
suite_scope): which run.sh the deploy runs, from test/changed.py's view of
the branch against the live branch. A scratch git repo holds the real
index.html and changed.py; run.sh itself is not run (its call is caught),
changed.py is. The step lines, which go to the deploy log, are kept.

    python3 scripts/test_deploy_suite.py      (~3s)
"""

import contextlib
import io
import os
import shutil
import signal
import sqlite3
import stat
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

UI = os.path.join(os.path.dirname(HERE), "lcars-ui")


def sh(*args, cwd):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def scratch_live(tmp):
    """A scratch "live" checkout's journal, in WAL mode with its last row
    still in the WAL (a connection left open, no checkpoint): the row an
    immutable read of the file alone would miss. (path, the open writer)."""
    live = os.path.join(tmp, "live")
    os.makedirs(live, exist_ok=True)
    db = os.path.join(live, "lcars.db")
    con = sqlite3.connect(db)
    con.execute("PRAGMA journal_mode=wal")
    con.execute("PRAGMA wal_autocheckpoint=0")
    con.execute("CREATE TABLE entries (id INTEGER PRIMARY KEY, title TEXT)")
    con.execute("INSERT INTO entries (title) VALUES ('in the file')")
    con.commit()
    con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    con.execute("INSERT INTO entries (title) VALUES ('in the wal only')")
    con.commit()
    return db, con


def titles(db):
    with contextlib.closing(sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)) as c:
        return [r[0] for r in c.execute("SELECT title FROM entries ORDER BY id")]


class Suite(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="deploy-suite-test-")
        d = self.repo = os.path.join(self.tmp, "wt")
        os.makedirs(os.path.join(d, "lcars-ui", "test"))
        shutil.copy(os.path.join(UI, "index.html"), os.path.join(d, "lcars-ui"))
        shutil.copy(os.path.join(UI, "test", "changed.py"), os.path.join(d, "lcars-ui", "test"))
        for f, text in (("lcars-ui/deck.html", "<html></html>\n"), ("lcars-ui/test/qa_chat.py", "# qa\n"),
                        ("CHANGELOG.md", "## 0.1.0\n")):
            with open(os.path.join(d, f), "w") as fh:
                fh.write(text)
        sh("git", "init", "-q", "-b", "deb", cwd=d)
        sh("git", "config", "user.email", "t@t", cwd=d)
        sh("git", "config", "user.name", "t", cwd=d)
        sh("git", "add", "-A", cwd=d)
        sh("git", "commit", "-qm", "base", cwd=d)
        sh("git", "checkout", "-qb", "eng/x", cwd=d)
        self.steps, self.calls, self.rc = [], [], 0
        real = E.run
        self.live_db, self.writer = scratch_live(self.tmp)
        self.seen = []  # each suite run's journal: (path, its mode, its rows)

        self.held = []  # the cores lock, as each suite run found it

        @contextlib.contextmanager
        def cores(on_wait=None, who=""):
            self.held.append(who)
            yield

        def run(args, **kw):
            if args[:2] == ["sh", "lcars-ui/test/run.sh"]:
                self.calls.append((args, kw.get("env") or {}))
                self.assertEqual(self.held[-1:], ["deploy"])  # the suite runs on the cores, one job at a time
                db = (kw.get("env") or {}).get("LCARS_TEST_DB")
                if db:
                    self.seen.append((db, stat.S_IMODE(os.stat(db).st_mode),
                                      stat.S_IMODE(os.stat(os.path.dirname(db)).st_mode), titles(db)))
                if self.rc == "kill":
                    raise KeyboardInterrupt  # the deploy stopped mid-suite
                return subprocess.CompletedProcess(args, self.rc, "RESULT: PASS\n" if self.rc == 0 else "  FAIL x\n", "")
            return real(args, **kw)

        # (cores.lock is STATE's - the live one here: never taken by a test)
        self.state = os.path.join(self.tmp, "state")
        self.ps = [mock.patch.object(E, "run", run), mock.patch.object(E, "step", self.steps.append),
                   mock.patch.object(E, "cores", cores), mock.patch.object(E, "LIVE", os.path.dirname(self.live_db)),
                   mock.patch.object(E, "STATE", self.state),
                   mock.patch.object(E, "ROOT", os.path.join(self.tmp, "eng")),
                   mock.patch.dict(os.environ, {"LCARS_TEST_DB": "/somewhere/else.db"})]
        for p in self.ps:
            p.start()

    def tearDown(self):
        for p in self.ps:
            p.stop()
        self.writer.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def edit(self, path, fn):
        p = os.path.join(self.repo, path)
        with open(p) as fh:
            s = fh.read()
        with open(p, "w") as fh:
            fh.write(fn(s))

    def bump(self):
        """what every commit does: APP_VERSION and the CHANGELOG"""
        self.edit("lcars-ui/index.html", lambda s: s.replace('const APP_VERSION = "', 'const APP_VERSION = "9', 1))
        self.edit("CHANGELOG.md", lambda s: "## 9.0.0\n" + s)

    def deploy(self):
        sh("git", "commit", "-qam", "change", cwd=self.repo)
        files = sh("git", "diff", "--name-only", "deb", "HEAD", cwd=self.repo).splitlines()
        with contextlib.redirect_stdout(io.StringIO()):   # the suite's tail, printed to the log
            E.web_suite(self.repo, files, "deb")
        return files

    def test_a_deck_deploy_runs_what_changed_picks(self):
        self.bump()
        self.edit("lcars-ui/deck.html", lambda s: s + "<!-- moved -->\n")
        files = self.deploy()
        self.assertIn("lcars-ui/index.html", files)       # the version bump is there...
        (args, env), = self.calls
        self.assertEqual(args, ["sh", "lcars-ui/test/run.sh", "--changed"])   # ...and is not a page change
        self.assertEqual((env.get("PERF"), env.get("CHANGED_BASE")), ("0", "deb"))
        self.assertIn("--changed): parse, structure, version, deck - lcars-ui/deck.html: deck", self.ran())

    def test_a_page_deploy_runs_the_full_suite(self):
        self.bump()
        self.edit("lcars-ui/index.html", lambda s: s.replace("/* ===================== the calendar =====================",
                                                             "/* ===================== the calendar =====================\n// moved", 1))
        self.deploy()
        (args, env), = self.calls
        self.assertEqual(args, ["sh", "lcars-ui/test/run.sh"])
        self.assertEqual(env.get("PERF"), "0")
        self.assertEqual(self.ran(), "running the web suite (PERF=0)")

    def test_a_test_only_deploy_runs_the_quick_stages(self):
        self.bump()
        self.edit("lcars-ui/test/qa_chat.py", lambda s: s + "# moved\n")
        self.deploy()
        (args, _), = self.calls
        self.assertEqual(args[-1], "--changed")
        self.assertIn("--changed): parse, structure, version - ", self.ran())
        self.assertIn("lcars-ui/test/qa_chat.py: not a run.sh stage", self.ran())

    def test_no_ui_change_runs_nothing(self):
        self.edit("CHANGELOG.md", lambda s: "## 9.0.0\n" + s)
        self.deploy()
        self.assertEqual((self.calls, self.steps, self.held), ([], [], []))  # nor waits for the cores

    def test_changed_py_missing_or_broken_is_the_full_suite(self):
        self.bump()
        self.edit("lcars-ui/deck.html", lambda s: s + "<!-- moved -->\n")
        self.edit("lcars-ui/test/changed.py", lambda s: "raise SystemExit(3)\n")
        self.deploy()
        (args, _), = self.calls
        self.assertEqual(args, ["sh", "lcars-ui/test/run.sh"])

    def test_every_stage_picked_is_the_full_suite_by_name(self):
        self.edit("lcars-ui/test/changed.py", lambda s: s + "# moved\n")   # changed.py itself: the full run
        self.deploy()
        (args, _), = self.calls
        self.assertEqual(args, ["sh", "lcars-ui/test/run.sh"])

    def test_a_failing_suite_stops_the_deploy(self):
        self.rc = 1
        self.edit("lcars-ui/deck.html", lambda s: s + "<!-- moved -->\n")
        with self.assertRaises(RuntimeError):
            self.deploy()


    def ran(self):
        """the step that says which suite ran"""
        return next(s for s in reversed(self.steps) if s.startswith("running the web suite"))

    def copies(self):
        root = os.path.join(self.state, "live-copy")
        return os.listdir(root) if os.path.isdir(root) else []

    def test_the_suite_reads_a_copy_of_the_live_journal_deleted_after(self):
        self.edit("lcars-ui/deck.html", lambda s: s + "<!-- moved -->\n")
        self.deploy()
        (db, mode, dmode, rows), = self.seen
        self.assertTrue(db.startswith(os.path.join(self.state, "live-copy", "deploy-")), db)
        self.assertEqual(os.path.basename(db), "lcars.db")
        self.assertNotEqual(os.path.realpath(db), os.path.realpath(self.live_db))
        self.assertEqual((mode, dmode), (0o600, 0o700))
        self.assertEqual(rows, ["in the file", "in the wal only"], "the WAL's rows are in the copy")
        self.assertEqual(self.copies(), [], "deleted once the suite is done")
        self.assertIn("the suite reads a copy of the live journal (", "\n".join(self.steps))
        self.assertEqual(titles(self.live_db), ["in the file"], "the live file: untouched, its WAL not folded in")

    def test_the_copy_goes_on_a_failure_and_a_kill_too(self):
        self.edit("lcars-ui/deck.html", lambda s: s + "<!-- moved -->\n")
        self.rc = 1
        with self.assertRaises(RuntimeError):
            self.deploy()
        self.assertEqual((len(self.seen), self.copies()), (1, []))
        self.rc = "kill"
        self.edit("lcars-ui/deck.html", lambda s: s + "<!-- again -->\n")
        with self.assertRaises(KeyboardInterrupt):
            self.deploy()
        self.assertEqual((len(self.seen), self.copies()), (2, []))

    def test_no_live_journal_leaves_run_sh_its_synthetic_one(self):
        self.writer.close()
        for f in os.listdir(os.path.dirname(self.live_db)):
            os.unlink(os.path.join(os.path.dirname(self.live_db), f))
        self.edit("lcars-ui/deck.html", lambda s: s + "<!-- moved -->\n")
        self.deploy()
        (_, env), = self.calls
        self.assertNotIn("LCARS_TEST_DB", env, "nor the environment's: the deploy's journal is the live one")


class LiveCopy(unittest.TestCase):
    """live_copy and reap_live_copies on scratch files: the path checks, the
    disk check, one copy at a time, and a killed holder's copy reaped."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="deploy-suite-test-")
        self.live_db, self.writer = scratch_live(self.tmp)
        self.state = os.path.join(self.tmp, "state")
        os.makedirs(self.state)
        self.ps = [mock.patch.object(E, "LIVE", os.path.dirname(self.live_db)), mock.patch.object(E, "STATE", self.state),
                   mock.patch.object(E, "ROOT", os.path.join(self.tmp, "eng"))]
        for p in self.ps:
            p.start()

    def tearDown(self):
        for p in self.ps:
            p.stop()
        self.writer.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def refused(self, cid="t1", **kw):
        with self.assertRaises(E.LiveCopyRefused) as e:
            with E.live_copy(cid, **kw):
                self.fail("no copy should be made")
        if E.re.fullmatch(r"\w+", cid):
            self.assertFalse(os.path.exists(os.path.join(self.state, "live-copy", cid)))
        return str(e.exception)

    def test_a_copy_inside_a_checkout_or_beside_the_journal_is_refused(self):
        for where in (os.path.join(self.tmp, "live", "state"), os.path.join(self.tmp, "eng", "x", "state")):
            with mock.patch.object(E, "STATE", where):
                self.assertIn("never in a checkout or beside the journal", self.refused())
        # the copies' directory a link into the live checkout: seen through
        os.symlink(os.path.dirname(self.live_db), os.path.join(self.state, "live-copy"))
        self.assertIn("never in a checkout", self.refused())
        os.unlink(os.path.join(self.state, "live-copy"))

    def test_the_copy_being_the_journal_is_refused_before_the_backup(self):
        with mock.patch.object(E.os.path, "samefile", return_value=True), \
                mock.patch.object(E.sqlite3, "connect", side_effect=AssertionError("no backup")):
            self.assertIn("is the live journal itself", self.refused())

    def test_too_little_disk_and_bad_ids_and_no_journal(self):
        size = os.path.getsize(self.live_db) + os.path.getsize(self.live_db + "-wal")
        with mock.patch.object(E.shutil, "disk_usage", return_value=mock.Mock(free=2 * size - 1)):
            self.assertIn("too little disk for the copy", self.refused())
        with mock.patch.object(E.shutil, "disk_usage", return_value=mock.Mock(free=2 * size)):
            with E.live_copy("t1") as db:
                self.assertTrue(os.path.isfile(db))
        for bad in ("", "../x", "a/b", "-x"):
            self.assertIn("not a copy's id", self.refused(bad))
        self.assertIn("there is no live journal", self.refused(src=os.path.join(self.tmp, "none.db")))
        with E.live_copy("t2", src=os.path.join(self.tmp, "none.db"), missing_ok=True) as db:
            self.assertIsNone(db)

    def test_one_copy_at_a_time_and_a_killed_holder_s_reaped(self):
        # a holder in another process, killed with its copy made
        code = (f"import sys, os, signal; sys.path.insert(0, {HERE!r}); sys.dont_write_bytecode = True; "
                f"import engineer as E; E.LIVE, E.STATE = {os.path.dirname(self.live_db)!r}, {self.state!r}\n"
                f"with E.live_copy('job-1') as db:\n    print(db, flush=True); sys.stdin.readline()\n")
        p = subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                             env=dict(os.environ, LCARS_ENG_STATE=self.state))
        held = p.stdout.readline().strip()
        self.assertTrue(os.path.isfile(held))
        # while it holds the copy: another waits (told so), and reap leaves it
        self.assertEqual(E.reap_live_copies(), ([], 0))
        waited = []
        with mock.patch.object(E.fcntl, "flock", side_effect=[OSError("held"), None]):
            with E.live_copy("t3", on_wait=lambda: waited.append(1)):
                pass
        self.assertEqual(waited, [1])
        p.send_signal(signal.SIGKILL)
        p.wait()
        self.assertTrue(os.path.isfile(held), "a killed holder leaves its copy")
        gone, freed = E.reap_live_copies(dry=True)
        self.assertEqual((gone, os.path.isfile(held)), ([os.path.dirname(held)], True), "the dry run deletes nothing")
        self.assertGreater(freed, 0)
        with mock.patch.object(E, "TEST_TMP_ROOTS", []):
            gone, _ = E.reap_test_tmp()
        self.assertEqual(gone, [os.path.dirname(held)])
        self.assertFalse(os.path.exists(held))


class Classified(unittest.TestCase):
    """classified_touches: the deploy names a diff that touches the page's
    trusted code - the classified block, the CSP block, sw.js - so Number
    One escalates it (docs/design/confidential-entries.md, Q6)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="deploy-suite-test-")
        d = self.repo = os.path.join(self.tmp, "wt")
        os.makedirs(os.path.join(d, "lcars-ui"))
        shutil.copy(os.path.join(UI, "index.html"), os.path.join(d, "lcars-ui"))
        with open(os.path.join(d, "lcars-ui", "sw.js"), "w") as fh:
            fh.write("// sw\n")
        sh("git", "init", "-q", "-b", "deb", cwd=d)
        sh("git", "config", "user.email", "t@t", cwd=d)
        sh("git", "config", "user.name", "t", cwd=d)
        sh("git", "add", "-A", cwd=d)
        sh("git", "commit", "-qm", "base", cwd=d)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def change(self, fn, path="lcars-ui/index.html"):
        p = os.path.join(self.repo, path)
        with open(p) as fh:
            s = fh.read()
        with open(p, "w") as fh:
            fh.write(fn(s))
        sh("git", "commit", "-qam", "change", cwd=self.repo)
        return E.classified_touches(self.repo, "HEAD~1", "HEAD")

    def test_a_version_bump_or_another_view_is_not_named(self):
        self.assertEqual(self.change(lambda s: s.replace('const APP_VERSION = "', 'const APP_VERSION = "9', 1)), [])
        self.assertEqual(self.change(lambda s: s.replace("/* ===================== state =====================",
                                                         "/* ===================== state =====================\n// x", 1)), [])

    def test_a_line_in_the_classified_block_is_named(self):
        self.assertEqual(self.change(lambda s: s.replace("const CLS_PW_MIN = 8;", "const CLS_PW_MIN = 6;", 1)),
                         ["the classified block"])

    def test_a_line_added_or_removed_in_it_is_named(self):
        self.assertEqual(self.change(lambda s: s.replace("const CLS_PW_MIN = 8;\n", "", 1)), ["the classified block"])
        self.assertEqual(self.change(lambda s: s.replace("const CLS_SECRET = 2;\n", "const CLS_SECRET = 2;\nleak();\n", 1)),
                         ["the classified block"])

    def test_the_csp_and_sw_js_are_named(self):
        self.assertEqual(self.change(lambda s: s.replace('"https://brouter.de"', '"https://evil.example"', 1)),
                         ["the page's CSP"])
        self.assertEqual(self.change(lambda s: s + "// more\n", "lcars-ui/sw.js"), ["sw.js"])

    def test_a_block_whose_markers_go_is_named(self):
        self.assertEqual(self.change(lambda s: s.replace("/* ===================== csp", "/* csp", 1)), ["the page's CSP"])

    def test_the_finished_line_and_deploy_status_carry_it(self):
        # do_deploy against this repo as the live checkout: the branch one
        # commit past deb, the pull and the rebase answered as if done
        sh("git", "checkout", "-qb", "eng/x", cwd=self.repo)
        self.change(lambda s: s.replace("const CLS_PW_MIN = 8;", "const CLS_PW_MIN = 6;", 1))
        sh("git", "checkout", "-q", "deb", cwd=self.repo)
        real = E.run

        def run(args, cwd=None, **kw):
            if args[:2] in (["git", "pull"], ["git", "rebase"]) or args[:2] == ["git", "status"]:
                return subprocess.CompletedProcess(args, 0, "", "")
            return real(args, cwd=cwd, **kw)
        with mock.patch.object(E, "LIVE", self.repo), mock.patch.object(E, "wt", return_value=self.repo), \
                mock.patch.object(E, "live_branch", return_value="deb"), \
                mock.patch.object(E, "branch", return_value="eng/x"), \
                mock.patch.object(E, "wait_until_idle"), mock.patch.object(E, "web_suite"), \
                mock.patch.object(E, "step"), mock.patch.object(E, "set_deploy") as sd, \
                mock.patch.object(E, "land_commits", return_value="deployed x: 1 files"), \
                mock.patch.object(E, "run", side_effect=run):
            msg = E.do_deploy("x")
        self.assertIn("CLASSIFIED: touches the classified block", msg)
        sd.assert_any_call(classified=["the classified block"])

if __name__ == "__main__":
    unittest.main()
