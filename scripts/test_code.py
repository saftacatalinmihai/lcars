#!/usr/bin/env python3
"""The Code view's reads: engineer.py's code-changes, code-diff, code-file and
code-tour (docs/design/code-pairing.md, section 3) on a scratch repository and
worktree.

    python3 scripts/test_code.py        (~10s)

Every refusal of the design's 3.2 and 3.3 (a "..", a symlink out, a gitignored
file, each name of the refused list, a leading dash, a NUL, a hash off the
branch), the masks, the caps as measured on the encoded answer, what a live
diff holds (uncommitted, untracked, a rename, a deletion, a non-UTF-8 byte),
that no read takes index.lock, and git_info's status taking none. The routes
themselves are lcars-ui/test/code.py's.
"""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testguard  # noqa: E402,F401 - no test reaches the live journal
import engineer as E  # noqa: E402
import killclean  # noqa: E402 - on sys.path by teststate; its scratch goes with a killed run

NAME = "tester-c1"
# Built here so this file's own text is not a key to any scanner, nor masked
# when the view shows it.
ANT = "sk-" + "ant-api03-abcDEF123456789"
GHP = "ghp" + "_" + "a1" * 18
PAT = "github" + "_pat_" + "a1" * 18
AWS = "AKIA" + "ABCDEFGHIJKLMNOP"
SLACK = "xoxb" + "-1234567890-abcdefghij"
PEM_BODY = "MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC7"
SECRET_WORDS = (ANT, GHP, PAT, AWS, SLACK, PEM_BODY, "hunter2-the-value")


def sh(*args, cwd):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = killclean.mkdtemp("code-test-")
        cls.live = os.path.join(cls.tmp, "live")
        cls.root = os.path.join(cls.tmp, "eng")
        os.makedirs(cls.live)
        os.makedirs(cls.root)
        g = lambda *a: sh("git", *a, cwd=cls.live)  # noqa: E731
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@example.org")
        g("config", "user.name", "T")
        cls.write(cls.live, ".gitignore", ".env\n*.db\nbuild/\n")
        cls.write(cls.live, "a.c", "int a;\nint b;\nint c;\n")
        cls.write(cls.live, "gone.c", "int gone;\n")
        cls.write(cls.live, "old.py", "x = 1\n")
        cls.write(cls.live, "docs/keep.md", "# keep\n")
        cls.write(cls.live, "tracked.key", "a key tracked by mistake\n")
        g("add", "-A")
        g("commit", "-qm", "base")
        # off the engineer's branch: an ancestor of neither
        g("checkout", "-qb", "other")
        cls.write(cls.live, "other.c", "int other;\n")
        g("add", "-A")
        g("commit", "-qm", "other")
        cls.other = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=cls.live, text=True).strip()
        g("checkout", "-q", "main")
        cls.wt = os.path.join(cls.root, NAME)
        g("worktree", "add", "-q", "-b", "eng/" + NAME, cls.wt)
        cls.patches = [mock.patch.object(E, "ROOT", cls.root), mock.patch.object(E, "LIVE", cls.live)]
        for p in cls.patches:
            p.start()
        E.save(NAME, {"title": "T", "session": "0" * 36})
        cls.git = lambda *a: sh("git", *a, cwd=cls.wt)  # noqa: E731
        cls.write(cls.wt, "a.c", "int a;\nint B;\nint c;\n")
        cls.write(cls.wt, "brief.c", "int brief;\n")  # the branch adds it, and takes it out again
        cls.git("add", "-A")
        cls.git("commit", "-qm", "a change " + GHP)
        cls.first = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=cls.wt, text=True).strip()
        cls.git("mv", "old.py", "new.py")
        cls.git("rm", "-q", "gone.c", "brief.c")
        cls.git("commit", "-qm", "moved and gone")
        cls.write(cls.wt, "docs/keep.md", "# kept\n")          # not committed
        cls.write(cls.wt, "fresh.txt", "line one\nline two\n")  # untracked
        cls.write(cls.wt, ".env", "A=" + "hunter2-the-value\n")
        cls.write(cls.wt, "lcars.db", "SQLite\n")
        cls.write(cls.wt, "build/out.o", "object\n")
        with open(os.path.join(cls.tmp, "outside.txt"), "w") as f:
            f.write("outside the worktree\n")
        os.symlink(os.path.join(cls.tmp, "outside.txt"), os.path.join(cls.wt, "out-link.txt"))
        os.symlink("a.c", os.path.join(cls.wt, "in-link.c"))
        os.mkfifo(os.path.join(cls.wt, "pipe.txt"))

    @classmethod
    def tearDownClass(cls):
        for p in cls.patches:
            p.stop()
        shutil.rmtree(cls.tmp, True)

    @staticmethod
    def write(root, rel, text, mode="w"):
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, mode) as f:
            f.write(text)

    def call(self, *args):
        """(exit status, the answer), as the server would read it."""
        buf = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        code = 0
        with contextlib.redirect_stdout(buf):
            try:
                E.main(list(args))
            except SystemExit as e:
                code = e.code or 0
        buf.flush()
        return code, json.loads(buf.buffer.getvalue().decode("utf-8") or "{}")

    def file(self, path, frm="1", n="1000", rev="-"):
        return self.call("code-file", NAME, path, frm, n, rev)

    def diff(self, path, commit="-", at="-"):
        return self.call("code-diff", NAME, path, commit, at)


class Refusals(Base):
    def both(self, path, code, words):
        for how in (self.file, self.diff):
            got, j = how(path)
            self.assertEqual(got, code, (how.__name__, path, j))
            self.assertIn(words, j.get("error", ""), (how.__name__, path))
            self.assertNotIn("lines", j)

    def test_dot_dot(self):
        for p in ("../outside.txt", "docs/../../outside.txt", "..", "docs/.."):
            self.both(p, 2, "not a path")

    def test_absolute_and_shapes(self):
        for p in ("/etc/passwd", "-rf", "--output=x", "a\\b.c", "a\x01b", "a\nb", "a\x7fb", "x" * 513, ""):
            self.both(p, 2, "not a path")

    def test_a_nul(self):
        self.both("a.c\0.png", 2, "not a path")

    def test_a_symlink_out(self):
        self.both("out-link.txt", 4, "outside the worktree")

    def test_a_symlink_inside_is_not_followed(self):
        code, j = self.file("in-link.c")
        self.assertEqual((code, j.get("refused")), (4, True))
        self.assertIn("a link", j["error"])

    def test_gitignored_does_not_exist_here(self):
        for p in (".env", "lcars.db", "build/out.o"):
            self.both(p, 4, "no such file")

    def test_nothing_of_git_dir(self):
        for p in (".git/config", ".git/HEAD"):
            code, j = self.file(p)
            self.assertEqual(code, 4)
            self.assertNotIn("lines", j)

    def test_a_tracked_file_on_the_refused_list(self):
        self.both("tracked.key", 4, "not shown: a credentials file")

    def test_a_fifo_never_blocks(self):
        # git names no FIFO, so the list stops it; and were one swapped in
        # after the checks, the read through the fd refuses it without waiting
        self.assertEqual(self.file("pipe.txt")[0], 4)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit) as e:
            E.code_read(self.wt, "pipe.txt")
        self.assertEqual(e.exception.code, 4)
        self.assertIn("not a regular file", buf.getvalue())

    def test_a_missing_file(self):
        self.both("nothing-here.c", 4, "no such file")

    def test_a_hash_off_the_branch(self):
        for h in (self.other, self.other[:10]):
            for got in (self.diff("a.c", commit=h), self.diff("a.c", at=h), self.file("a.c", rev=h)):
                self.assertEqual(got[0], 4, got)
                self.assertIn("not a commit of this branch", got[1]["error"])

    def test_a_hash_that_is_no_commit(self):
        code, j = self.diff("a.c", commit="deadbeef" * 5)
        self.assertEqual(code, 4)
        self.assertIn("no such commit", j["error"])

    def test_a_hash_of_the_wrong_shape(self):
        for h in ("HEAD", "main", "abc", "--all", "../x", "A" * 40):
            self.assertEqual(self.diff("a.c", commit=h)[0], 2, h)
            self.assertEqual(self.diff("a.c", at=h)[0], 2, h)
            self.assertEqual(self.file("a.c", rev=h)[0], 2, h)

    def test_commit_and_at_together(self):
        self.assertEqual(self.diff("a.c", commit=self.first, at=self.first)[0], 2)
        self.assertEqual(self.call("code-changes", NAME, "-", self.first, self.first)[0], 2)

    def test_changes_at_a_commit(self):
        code, j = self.call("code-changes", NAME, "-", "-", self.first)
        self.assertEqual(code, 0)
        self.assertEqual(j["commit"], self.first[:12])
        self.assertNotIn("rev", j, "a commit never moves")
        self.assertTrue(j["files"], "the branch as of it differs from main")
        self.assertFalse(any(r["dirty"] for r in j["files"]), "what is not committed is not in it")
        self.assertEqual(self.call("code-changes", NAME, "-", "-", "0" * 40)[0], 4, "not on the branch")
        self.assertIn("brief.c", [r["path"] for r in j["files"]])
        code, d = self.diff("brief.c", at=self.first)
        self.assertEqual(code, 0, "listed as of that hash, so its diff reads, though the branch took it out")
        self.assertIn("+int brief;", d["diff"])

    def test_numbers(self):
        for frm, n in (("x", "1"), ("1", "x"), ("-1", "1"), ("1", "-1"), ("٣", "1"), ("1" * 10, "1")):
            self.assertEqual(self.file("a.c", frm, n)[0], 2, (frm, n))

    def test_no_worktree(self):
        self.assertEqual(self.call("code-changes", "nobody-c9")[0], 4)
        self.assertEqual(self.call("code-file", "nobody-c9", "a.c")[0], 4)
        E.save(E.NO1, {"session": "0" * 36})
        self.assertEqual(self.call("code-changes", E.NO1)[0], 4)

    def test_since_of_the_wrong_shape(self):
        self.assertEqual(self.call("code-changes", NAME, "--all")[0], 2)

    def test_rev_refuses_what_the_tree_refuses(self):
        # in history, tracked: the refused list holds on an old commit too
        code, j = self.file("tracked.key", rev=self.first)
        self.assertEqual(code, 4)
        self.assertIn("not shown", j["error"])


class RefusedList(unittest.TestCase):
    """Each name of the design's 3.3, by its own example, on a segment."""
    NAMES = (".env", ".env.local", "prod.env", "lcars.db", "lcars.db-wal", "x.sqlite", "x.sqlite3", "x.bak",
             "server.pem", "server.key", "c.p12", "c.pfx", "id_rsa", "id_rsa.pub", "id_ed25519", ".netrc",
             ".npmrc", ".pypirc", "aws_credentials", "credentials.json", "my-secret.json", "client_secret.env",
             "reddit_token.json", ".git", ".ssh", ".gnupg", ".aws", ".claude")

    def test_each_name(self):
        for n in self.NAMES:
            self.assertTrue(E.code_refused(n), n)
            self.assertTrue(E.code_refused("deep/er/" + n), n)
            self.assertTrue(E.code_refused(n.upper()), n)

    def test_a_parent_refuses_what_is_under_it(self):
        for p in (".ssh/config", ".claude/settings.json", ".git/config", "x.db/y.txt"):
            self.assertTrue(E.code_refused(p), p)

    def test_the_list_is_all_there(self):
        have = {p for _, ps in E.CODE_REFUSED for p in ps}
        self.assertEqual(have, {".env", ".env.*", "*.env", "*.db", "*.db-*", "*.sqlite*", "*.bak", "*.pem", "*.key",
                                "*.p12", "*.pfx", "id_rsa*", "id_ed25519*", ".netrc", ".npmrc", ".pypirc",
                                "*credential*", "*secret*.json", "*secret*.env", "*token*.json", ".git", ".ssh",
                                ".gnupg", ".aws", ".claude"})

    def test_ordinary_names_pass(self):
        for p in ("lcars-ui/index.html", "scripts/engineer.py", "lcars_engineer.h", "docs/design/secret-entries.md",
                  "environment.md", "tokens.c", "a.local.md", "database.py"):
            self.assertEqual(E.code_refused(p), "", p)


class Masks(unittest.TestCase):
    def test_token_shapes(self):
        for s in (ANT, GHP, PAT, AWS, SLACK):
            got = E.code_mask(f"x = '{s}' # note\n")
            self.assertNotIn(s, got)
            self.assertIn(E.HIDDEN, got)
            self.assertIn("# note", got)

    def test_named_values(self):
        for line, value in (("LCARS_ENGINEER_KEY=abc123", "abc123"), ('export API_TOKEN="abc123"', "abc123"),
                            ("DB_PASSWORD='p4ss'", "p4ss"), ('SOME_TOKEN = "abc123"', "abc123"),
                            ("+LCARS_API_KEY=abc123", "abc123")):
            got = E.code_mask(line + "\n")
            self.assertNotIn(value, got, line)
            self.assertIn(E.HIDDEN, got)

    def test_what_is_no_literal_stays(self):
        for line in ("LCARS_ENGINEER_KEY=$KEY", 'API_TOKEN="$(cat f)"', "X_TOKEN = os.environ.get('X')", "X_TOKEN == y",
                     'X_PASSWORD=""', "LCARS_PORT=8080", 'if (key == "LCARS_ENGINEER_KEY")'):
            self.assertEqual(E.code_mask(line), line)

    def test_a_pem_body_keeps_its_lines(self):
        text = f"before\n-----BEGIN PRIVATE KEY-----\n{PEM_BODY}\n{PEM_BODY}\n-----END PRIVATE KEY-----\nafter\n"
        got = E.code_mask(text)
        self.assertNotIn(PEM_BODY, got)
        self.assertEqual(got.count("\n"), text.count("\n"))
        self.assertIn("-----BEGIN PRIVATE KEY-----", got)
        self.assertIn("after", got)

    def test_a_pem_in_a_diff_and_one_cut_short(self):
        got = E.code_mask(f"+-----BEGIN PRIVATE KEY-----\n+{PEM_BODY}\n")
        self.assertNotIn(PEM_BODY, got)
        self.assertIn("+" + E.HIDDEN, got)

    def test_a_lone_begin_does_not_blank_the_file(self):
        text = "-----BEGIN PRIVATE KEY-----\n" + "x" * 9000 + "\n" + PEM_BODY + "\nmore\n"
        self.assertEqual(E.code_mask(text), text)


class Answers(Base):
    def rows(self):
        code, j = self.call("code-changes", NAME)
        self.assertEqual(code, 0, j)
        return j, {r["path"]: r for r in j["files"]}

    def test_changes(self):
        j, f = self.rows()
        self.assertEqual(j["ahead"], 2)
        self.assertEqual(j["base"], "main")
        self.assertEqual((f["a.c"]["status"], f["a.c"]["add"], f["a.c"]["del"], f["a.c"]["dirty"]), ("M", 1, 1, False))
        self.assertTrue(f["docs/keep.md"]["dirty"])
        self.assertEqual((f["fresh.txt"]["status"], f["fresh.txt"]["add"], f["fresh.txt"].get("new")), ("A", 2, True))
        self.assertEqual(f["gone.c"]["status"], "D")
        # a rename is its two paths, so neither name can hide the other
        self.assertEqual((f["old.py"]["status"], f["new.py"]["status"]), ("D", "A"))
        self.assertNotIn(".env", f)
        self.assertNotIn("lcars.db", f)
        self.assertEqual([c["subject"] for c in j["commits"]][0], "moved and gone")

    def test_a_commit_subject_is_masked(self):
        j, _ = self.rows()
        self.assertNotIn(GHP, json.dumps(j["commits"]))
        self.assertEqual(j["commits"][1]["subject"], "a change " + E.HIDDEN)

    def test_a_refused_change_is_counted_never_named(self):
        self.write(self.wt, "more.pem", "x\n")
        self.addCleanup(os.remove, os.path.join(self.wt, "more.pem"))
        j, f = self.rows()
        # it, and the symlink out, which the file route would not show either
        self.assertEqual(j["hidden"], 2)
        self.assertNotIn("more.pem", json.dumps(j))
        self.assertNotIn("out-link.txt", json.dumps(j))

    def test_since_moves_with_any_edit(self):
        code, j = self.call("code-changes", NAME)
        rev = j["rev"]
        self.assertEqual(self.call("code-changes", NAME, rev)[1], {"name": NAME, "rev": rev, "same": True})
        with open(os.path.join(self.wt, "fresh.txt"), "a") as f:
            f.write("line three\n")
        self.addCleanup(self.write, self.wt, "fresh.txt", "line one\nline two\n")
        self.assertNotEqual(self.call("code-changes", NAME, rev)[1]["rev"], rev)

    def test_the_diff_holds_what_is_not_committed(self):
        code, j = self.diff("docs/keep.md")
        self.assertEqual(code, 0, j)
        self.assertIn("-# keep", j["diff"])
        self.assertIn("+# kept", j["diff"])

    def test_the_diff_of_an_untracked_file(self):
        code, j = self.diff("fresh.txt")
        self.assertEqual(code, 0, j)
        self.assertIn("@@ -0,0 +1,2 @@\n+line one\n+line two\n", j["diff"])

    def test_the_diff_of_a_deleted_file(self):
        code, j = self.diff("gone.c")
        self.assertEqual(code, 0, j)
        self.assertIn("-int gone;", j["diff"])

    def test_a_commit_alone_and_as_of(self):
        code, j = self.diff("a.c", commit=self.first[:10])
        self.assertEqual(code, 0, j)
        self.assertIn("+int B;", j["diff"])
        self.assertEqual(self.diff("new.py", commit=self.first)[1]["diff"], "")
        code, j = self.diff("a.c", at=self.first)
        self.assertIn("+int B;", j["diff"])

    def test_a_non_utf8_byte(self):
        self.write(self.wt, "latin.txt", b"caf\xe9\nplain\n", "wb")
        self.addCleanup(os.remove, os.path.join(self.wt, "latin.txt"))
        code, j = self.file("latin.txt")
        self.assertEqual((code, j["lines"]), (0, ["caf�", "plain"]))
        self.assertEqual(self.diff("latin.txt")[0], 0)
        self.assertEqual(self.call("code-changes", NAME)[0], 0)

    def test_a_binary_file(self):
        self.write(self.wt, "pic.bin", b"\x89PNG\0\0\0", "wb")
        self.addCleanup(os.remove, os.path.join(self.wt, "pic.bin"))
        code, j = self.file("pic.bin")
        self.assertEqual((code, j["binary"], j["lines"], j["size"]), (0, True, [], 7))
        self.assertTrue(self.diff("pic.bin")[1]["binary"])

    def test_windows(self):
        self.write(self.wt, "long.txt", "".join(f"line {i}\n" for i in range(1, 2501)))
        self.addCleanup(os.remove, os.path.join(self.wt, "long.txt"))
        code, j = self.file("long.txt", "1001", "2000")
        self.assertEqual((code, j["from"], j["total"], len(j["lines"])), (0, 1001, 2500, 1000))
        self.assertEqual((j["lines"][0], j["lines"][-1]), ("line 1001", "line 2000"))
        self.assertEqual(len(self.file("long.txt", "2400", "1000")[1]["lines"]), 101)
        self.assertEqual(self.file("long.txt", "9000", "10")[1]["lines"], [])

    def test_a_form_feed_moves_no_number(self):
        self.write(self.wt, "ff.txt", "a\x0cb\nc\n")
        self.addCleanup(os.remove, os.path.join(self.wt, "ff.txt"))
        self.assertEqual(self.file("ff.txt")[1]["lines"], ["a\x0cb", "c"])

    def test_the_caps_on_the_encoded_answer(self):
        # quotes double in JSON; a 3-byte character is 3 bytes, never \\uXXXX's 6
        self.write(self.wt, "wide.txt", ('"' * 1900 + "\n") * 1000)
        self.write(self.wt, "euro.txt", ("€" * 1900 + "\n") * 1000)
        self.write(self.wt, "longline.txt", "x" * 5000 + "\nnext\n")
        self.addCleanup(os.remove, os.path.join(self.wt, "wide.txt"))
        self.addCleanup(os.remove, os.path.join(self.wt, "euro.txt"))
        self.addCleanup(os.remove, os.path.join(self.wt, "longline.txt"))
        for p in ("wide.txt", "euro.txt"):
            code, j = self.file(p)
            self.assertEqual(code, 0)
            self.assertLess(len(json.dumps(j, ensure_ascii=False).encode()), 300 * 1024)
            self.assertLess(len(j["lines"]), 1000)
            self.assertEqual(j["total"], 1000)
            code, j = self.diff(p)
            self.assertLess(len(json.dumps(j, ensure_ascii=False).encode()), 300 * 1024)
            self.assertTrue(j["truncated"])
        code, j = self.file("longline.txt")
        self.assertEqual((len(j["lines"][0]), j["lines"][0][-1], j["cut"], j["lines"][1]), (2001, "…", [1], "next"))

    def test_a_file_over_the_cap(self):
        with mock.patch.object(E, "CODE_FILE", 10):
            code, j = self.file("fresh.txt")
        self.assertEqual((code, j["size"]), (5, 18))

    def test_the_rows_cap(self):
        with mock.patch.object(E, "CODE_FILES", 2):
            code, j = self.call("code-changes", NAME)
        self.assertEqual(len(j["files"]), 2)
        self.assertGreater(j["over"], 0)

    def test_the_file_is_masked_at_any_window(self):
        body = "".join(f"filler {i}\n" for i in range(50)) + f"-----BEGIN PRIVATE KEY-----\n{PEM_BODY}\n{PEM_BODY}\n" \
            + "-----END PRIVATE KEY-----\n" + "\n".join(SECRET_WORDS[:5]) + "\nDB_PASSWORD=hunter2-the-value\n"
        self.write(self.wt, "planted.txt", body)
        self.addCleanup(os.remove, os.path.join(self.wt, "planted.txt"))
        for got in (self.file("planted.txt"), self.file("planted.txt", "53", "1"), self.diff("planted.txt")):
            self.assertEqual(got[0], 0, got)
            blob = json.dumps(got[1], ensure_ascii=False)
            for w in SECRET_WORDS:
                self.assertNotIn(w, blob)
            self.assertIn(E.HIDDEN, blob)

    def test_the_names(self):
        code, j = self.file("-")
        self.assertEqual(code, 0, j)
        self.assertIn("a.c", j["names"])
        self.assertIn("fresh.txt", j["names"])
        self.assertNotIn("tracked.key", j["names"])
        self.assertNotIn(".env", j["names"])
        self.assertEqual(j["hidden"], 1)

    def test_rev_reads_the_old_text(self):
        code, j = self.file("a.c", rev=self.first)
        self.assertEqual((code, j["lines"]), (0, ["int a;", "int B;", "int c;"]))
        self.assertEqual(self.file("fresh.txt", rev=self.first)[0], 4)

    def test_blob_is_git_s_own(self):
        code, j = self.file("a.c")
        got = subprocess.check_output(["git", "hash-object", "a.c"], cwd=self.wt, text=True).strip()
        self.assertEqual(j["blob"], got)

    def test_ctx(self):
        self.assertEqual(E.code_ctx("a\n/* b\nc\n*/\nd\n", 7, "c"), "c c")
        self.assertEqual(E.code_ctx("a\n/* b */\nc\n", 9, "c"), "c")
        self.assertEqual(E.code_ctx("let a = `x\ny\n`;\nb\n", 11, "js"), "js t")
        self.assertEqual(E.code_ctx('a = """x\ny\n"""\n', 9, "py"), 'py """')
        html = "<p>\n<style>\n/* a\nb */\n</style>\n<script>\nlet t = `\nx\n`;\n</script>\n<p>\n"
        self.assertEqual(E.code_ctx(html, html.index("b */"), "html"), "css c")
        self.assertEqual(E.code_ctx(html, html.index("x\n`"), "html"), "js t")
        self.assertEqual(E.code_ctx(html, html.index("let t"), "html"), "js")
        self.assertEqual(E.code_ctx(html, html.rindex("<p>"), "html"), "html")
        self.assertEqual(E.code_ctx("<!-- a\nb -->\n", 7, "html"), "html h")
        self.assertEqual(E.code_ctx("plain", 2, ""), "")

    def test_ctx_in_the_answer(self):
        self.write(self.wt, "c.c", "/* one\ntwo\nthree */\nint a;\n")
        self.addCleanup(os.remove, os.path.join(self.wt, "c.c"))
        self.assertEqual(self.file("c.c", "2", "1")[1]["ctx"], "c c")
        self.assertEqual(self.file("c.c", "4", "1")[1]["ctx"], "c")
        self.assertEqual(self.file("c.c", "1", "1")[1]["ctx"], "c")


class NoLocks(Base):
    def test_no_read_takes_index_lock(self):
        # an index older than a touched file: what makes a plain status want
        # to refresh it. The lock is watched by holding it: every read must
        # still answer, which one that took it could not
        os.utime(os.path.join(self.wt, "a.c"))
        gd = subprocess.check_output(["git", "rev-parse", "--git-dir"], cwd=self.wt, text=True).strip()
        lock = os.path.join(self.wt, gd, "index.lock")
        index = os.path.join(self.wt, gd, "index")
        before = os.stat(index).st_mtime_ns
        open(lock, "w").close()
        self.addCleanup(os.remove, lock)
        self.assertEqual(self.call("code-changes", NAME)[0], 0)
        self.assertEqual(self.diff("a.c")[0], 0)
        self.assertEqual(self.file("a.c")[0], 0)
        self.assertEqual(os.stat(index).st_mtime_ns, before)

    def test_git_info_takes_none(self):
        seen = []
        real = E.run

        def spy(args, *a, **k):
            seen.append(args)
            return real(args, *a, **k)
        with mock.patch.object(E, "run", spy):
            g = E.git_info(NAME)
        status = [a for a in seen if "status" in a]
        self.assertTrue(status)
        self.assertTrue(all("--no-optional-locks" in a for a in status), status)
        self.assertNotIn("rev", g)

    def test_every_git_call_here_is_the_careful_one(self):
        seen = []
        real = subprocess.run

        def spy(args, *a, **k):
            seen.append(args)
            return real(args, *a, **k)
        with mock.patch.object(E.subprocess, "run", spy):
            self.call("code-changes", NAME)
            self.diff("a.c", commit=self.first)
            self.diff("a.c")
            self.file("a.c", rev=self.first)
        calls = [a for a in seen if a[0] == "git" and a[1] != "symbolic-ref" and "symbolic-ref" not in a]
        self.assertGreater(len(calls), 10)
        for a in calls:
            self.assertEqual(tuple(a[:5]), E.CODE_GIT, a)
            if "diff" in a[:7] or "show" in a[:7]:
                self.assertIn("--no-ext-diff", a)
                self.assertIn("--no-textconv", a)

    def test_the_poll_s_mark_is_changes_own(self):
        self.assertEqual(E.git_info(NAME, rev=True)["rev"], self.call("code-changes", NAME)[1]["rev"])


class Commits(Base):
    def g(self, *a):
        sh("git", *a, cwd=self.wt)

    def test_a_commit_s_files(self):
        code, j = self.call("code-changes", NAME, "-", self.first)
        self.assertEqual(code, 0, j)
        self.assertEqual([r["path"] for r in j["files"]], ["a.c", "brief.c"])
        self.assertEqual((j["files"][0]["add"], j["files"][0]["del"], j["files"][0]["status"]), (1, 1, "M"))
        self.assertEqual(j["subject"], "a change " + E.HIDDEN)
        self.assertEqual(j["commit"], self.first[:12])

    def test_a_commit_off_the_branch_is_refused(self):
        self.assertEqual(self.call("code-changes", NAME, "-", self.other)[0], 4)

    def test_a_commit_of_the_wrong_shape(self):
        self.assertEqual(self.call("code-changes", NAME, "-", "--all")[0], 2)

    def test_a_refused_path_in_a_commit_is_counted(self):
        self.write(self.wt, "c/more.pem", "x\n")
        self.g("add", "-f", "c/more.pem")
        self.g("commit", "-qm", "a key")
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.wt, text=True).strip()
        self.addCleanup(self.g, "reset", "-q", "--hard", "HEAD~1")
        code, j = self.call("code-changes", NAME, "-", sha)
        self.assertEqual((code, j["hidden"], j["files"]), (0, 1, []))
        self.assertNotIn("more.pem", json.dumps(j))

    def test_a_file_added_and_removed_on_the_branch_keeps_its_diff(self):
        self.write(self.wt, "brief.c", "int brief;\n")
        self.g("add", "brief.c")
        self.g("commit", "-qm", "in")
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.wt, text=True).strip()
        self.g("rm", "-q", "brief.c")
        self.g("commit", "-qm", "out")
        self.addCleanup(self.g, "reset", "-q", "--hard", "HEAD~2")
        code, j = self.diff("brief.c", sha)
        self.assertEqual(code, 0, j)
        self.assertIn("+int brief;", j["diff"])
        self.assertEqual(self.diff("brief.c")[0], 4)


TOUR = """Report: done.

Built and tested.

Tour:
1. `lcars_engineer.h:701` - the route, read first.
2. **scripts/engineer.py:5932-5990**: the verb behind it,
   which reads the transcript.

- a.c:2 — why the line moved
Anything else ends it.
"""


class Tour(Base):
    def test_the_stops_in_their_order(self):
        t = E.code_tour_parse(TOUR)
        self.assertEqual([(s["path"], s["lo"], s["hi"]) for s in t["stops"]],
                         [("lcars_engineer.h", 701, 701), ("scripts/engineer.py", 5932, 5990), ("a.c", 2, 2)])
        self.assertEqual(t["stops"][0]["say"], "the route, read first.")
        self.assertEqual(t["stops"][1]["say"], "the verb behind it, which reads the transcript.")
        self.assertEqual(t["stops"][2]["say"], "why the line moved")

    def test_no_section_no_tour(self):
        self.assertIsNone(E.code_tour_parse("Report: done, nothing to read."))
        self.assertIsNone(E.code_tour_parse("Tour:\nnothing of the kind here"))
        self.assertIsNone(E.code_tour_parse("A word on the Tour: tab, in a sentence."))

    def test_the_last_section_wins(self):
        t = E.code_tour_parse("Tour:\na.c:1 - old\n\nand then\n\n## Tour:\nb.c:2 - new\n")
        self.assertEqual([s["path"] for s in t["stops"]], ["b.c"])

    def test_a_refused_path_is_counted_never_named(self):
        t = E.code_tour_parse("Tour:\n.env:1 - the secret\na.c:1 - fine\n")
        self.assertEqual((t["hidden"], [s["path"] for s in t["stops"]]), (1, ["a.c"]))
        self.assertNotIn(".env", json.dumps(t))

    def test_an_unsafe_path_is_no_stop(self):
        self.assertIsNone(E.code_tour_parse("Tour:\n../etc/passwd:1 - out\n"))
        self.assertIsNone(E.code_tour_parse("Tour:\n/etc/passwd:1 - out\n"))

    def test_a_worktree_s_absolute_path_is_cut(self):
        t = E.code_tour_parse("Tour:\n/w/t/a.c:3 - here\n", "/w/t")
        self.assertEqual(t["stops"][0]["path"], "a.c")

    def test_a_key_in_a_sentence_is_masked(self):
        t = E.code_tour_parse(f"Tour:\na.c:1 - the value {GHP} moved\n")
        self.assertNotIn(GHP, json.dumps(t))

    def test_the_caps(self):
        t = E.code_tour_parse("Tour:\n" + "".join(f"a.c:{i} - {'w' * 500}\n" for i in range(1, 51)))
        self.assertEqual((len(t["stops"]), t["hidden"]), (E.CODE_TOUR_STOPS, 10))
        self.assertEqual(len(t["stops"][0]["say"]), E.CODE_TOUR_SAY)

    def transcripts(self, **sessions):
        """Stand-in transcripts, by session id: a list of (their text, time)."""
        paths = {}
        for sid, said in sessions.items():
            p = os.path.join(self.tmp, sid + ".jsonl")
            with open(p, "w") as f:
                for text, at in said:
                    f.write(json.dumps({"type": "assistant", "timestamp": at,
                                        "message": {"content": [{"type": "text", "text": text}]}}) + "\n")
            paths[sid] = p
        return mock.patch.object(E, "transcript", lambda sid: paths.get(sid))

    def tour(self, st):
        with mock.patch.object(E, "load", lambda n: st):
            code, j = self.call("code-tour", NAME)
        self.assertEqual(code, 0, j)
        return j

    def test_the_latest_report_s_tour(self):
        with self.transcripts(now=[(TOUR, "2026-11-05T10:00:00Z"), ("A word after it.", "2026-11-05T10:05:00Z")]):
            j = self.tour({"session": "now"})
        self.assertEqual(len(j["tour"]["stops"]), 3)
        self.assertGreater(j["tour"]["at"], 0)

    def test_a_later_report_without_one_has_no_tour(self):
        with self.transcripts(now=[(TOUR, "2026-11-05T10:00:00Z"), ("to:: no1\nReport: other work.", "2026-11-05T11:00:00Z")]):
            j = self.tour({"session": "now"})
        self.assertIsNone(j["tour"])
        self.assertGreater(j["reported"], 0)

    def test_a_clear_after_the_report(self):
        with self.transcripts(now=[("Nothing yet.", "2026-11-05T12:00:00Z")], old=[(TOUR, "2026-11-05T10:00:00Z")]):
            j = self.tour({"session": "now", "past": [{"session": "older"}, {"session": "old"}]})
        self.assertEqual(len(j["tour"]["stops"]), 3)

    def test_the_captain_s_words_are_not_a_tour(self):
        with self.transcripts(now=[]):
            pass
        p = os.path.join(self.tmp, "mine.jsonl")
        with open(p, "w") as f:
            f.write(json.dumps({"type": "user", "message": {"content": "Tour:\na.c:1 - mine\n"}}) + "\n")
        with mock.patch.object(E, "transcript", lambda sid: p):
            self.assertIsNone(self.tour({"session": "mine"})["tour"])

    def test_nothing_said(self):
        self.assertEqual(self.tour({"session": "none"}), {"name": NAME, "tour": None, "reported": 0})

    def test_no_worktree(self):
        self.assertEqual(self.call("code-tour", "nobody-c9")[0], 4)


if __name__ == "__main__":
    unittest.main()
