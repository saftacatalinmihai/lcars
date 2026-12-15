#!/usr/bin/env python3
"""The growth gate (docs/design/sdlc-agents.md): scripts/growth.py, the
repo's two hooks (.claude/hooks/protect-gates.py, stop-gate.py) and their
place in engineer.py (crew_settings, turn-ended's gate first, the deploy's
growth line).

growth.py on a fixture repo of its own (a header, a script, a page, a test
that must not count): what a code line is in C, Python and a page, the
pathspecs, the function lengths, the duplication runs, the baseline at the
merge-base and a kept one, warn-only until enforce and five features, the
duplication ratchet, record and the trend's median, the deploy's line, the
history of stamped minors. And on the real tree: the page's script counted
exactly as lcars-ui/test/code_rules.py counts it.

    python3 scripts/test_growth.py
"""
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import testguard  # noqa: E402,F401 - no live journal, a scratch engineer state
import engineer as E  # noqa: E402
import growth as G  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "lcars-ui/test"))
import killclean  # noqa: E402 - a killed run takes its scratch with it


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PG = os.path.join(ROOT, ".claude/hooks/protect-gates.py")
SG = os.path.join(ROOT, ".claude/hooks/stop-gate.py")

C_SRC = '''// a header comment
#include <stdio.h>
/* a block
   comment */
static int Add(int a, int b) {
  // why
  return a + b; /* trailing */
}
static const char *Url(void) {
  return "https://example.com/*not a comment*/";
}
'''
PY_SRC = '''"""A module docstring
on two lines."""
import os  # a comment


def f(x):
    """f's docstring."""
    # a comment line
    return x + 1
'''
PAGE_SRC = '''<!doctype html>
<!-- a markup comment
     on two lines -->
<style>
/* a style comment */
body { color: red; }
</style>
<div id="x"></div>
<script>
// a script comment
function one(a) {
  const re = /[^\\s<>"')]+/g; // a quote in a regex
  return a.replace(re, "");
}
const two = 2;
</script>
'''


def sh(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=True).stdout


class Repo:
    """A scratch git repo with growth.py in it and decision 2's layout."""

    def __init__(self, budgets=None):
        self.d = killclean.mkdtemp("growth-test-")
        os.makedirs(os.path.join(self.d, "scripts/sub"))
        os.makedirs(os.path.join(self.d, "lcars-ui"))
        os.makedirs(os.path.join(self.d, ".sdlc"))
        shutil.copy(os.path.join(HERE, "growth.py"), os.path.join(self.d, "scripts/growth.py"))
        b = dict(G.DEFAULTS, maxNetLocPerFeature=10, maxNetLocPerCriterion=5, maxDuplicationPct=50.0,
                 prodPathspecs=["lcars*.h", "lcars-ui/index.html", "scripts/*.py", "scripts/*/*.py"],
                 # the measure itself out of the fixture's count, so the numbers are the fixture's
                 excludeGlobs=["scripts/test_*.py", "scripts/*/test_*.py", "scripts/growth.py"])
        b.update(budgets or {})
        self.write(".sdlc/budgets.json", json.dumps(b))
        self.write("lcars_x.h", C_SRC)
        self.write("scripts/a.py", PY_SRC)
        self.write("scripts/test_a.py", "x = 1\n" * 50)
        self.write("scripts/sub/b.py", "y = 2\n")
        self.write("lcars-ui/index.html", PAGE_SRC)
        self.write("README.md", "not code\n" * 30)
        for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"],
                  ["config", "user.name", "t"], ["add", "-A"], ["commit", "-qm", "base"],
                  ["checkout", "-qb", "eng/x"]):
            sh(["git", *a], self.d)

    def write(self, rel, text):
        p = os.path.join(self.d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)

    def run(self, *a):
        return subprocess.run([sys.executable, "scripts/growth.py", *a], cwd=self.d, capture_output=True, text=True)

    def close(self):
        shutil.rmtree(self.d, ignore_errors=True)


class Counting(unittest.TestCase):
    def test_a_c_line_is_code_once_its_comments_are_out(self):
        # include, two signatures, return, }, return(url), } = 7
        self.assertEqual(G.loc("lcars_x.h", C_SRC), 7)
        self.assertIn("https://example.com/*not a comment*/", "\n".join(G.code_lines("lcars_x.h", C_SRC)),
                      "a // or /* inside a string is the string's")

    def test_python_comments_and_docstrings_are_not_code(self):
        self.assertEqual(G.loc("scripts/a.py", PY_SRC), 3)  # import, def, return

    def test_a_page_counts_its_markup_style_and_script_less_comments(self):
        lines = [ln for ln in G.code_lines("lcars-ui/index.html", PAGE_SRC) if ln.strip()]
        self.assertFalse([ln for ln in lines if "comment" in ln], lines)
        self.assertTrue(any("re.replace" in ln or "a.replace" in ln for ln in lines),
                        "a regex literal holding a quote does not swallow the lines after it")
        self.assertTrue(any("const two" in ln for ln in lines))

    def test_the_page_s_script_is_counted_as_code_rules_counts_it(self):
        g = {"__file__": os.path.join(ROOT, "lcars-ui/test/code_rules.py"), "__name__": "code_rules"}
        with redirect_stdout(io.StringIO()):
            try:
                with open(g["__file__"]) as f:
                    exec(f.read(), g)
            except SystemExit:
                pass
        theirs = sum(1 for _, c in g["CODE"] if c.strip())
        with open(os.path.join(ROOT, "lcars-ui/index.html"), encoding="utf-8") as f:
            text = f.read()
        cl, ours, ins = G.code_lines("lcars-ui/index.html", text), 0, False
        import re
        for raw, c in zip(text.split("\n"), cl):
            if not ins:
                ins = bool(re.match(r"\s*<script>\s*$", raw))
                continue
            if re.match(r"\s*</script>", raw):
                ins = False
                continue
            ours += bool(c.strip())
        self.assertEqual(ours, theirs)

    def test_the_pathspecs_never_cross_a_folder_and_leave_the_tests_out(self):
        b = dict(G.DEFAULTS)
        self.assertTrue(G.is_prod("scripts/a.py", b))
        self.assertTrue(G.is_prod("scripts/mcp/server.py", b))
        self.assertFalse(G.is_prod("scripts/test_a.py", b))
        self.assertFalse(G.is_prod("scripts/mcp/test_x.py", b))
        self.assertFalse(G.is_prod("scripts/a/b/c.py", b))
        self.assertFalse(G.is_prod("lcars-ui/test/run.sh", b))
        self.assertFalse(G.is_prod("lcars-ui/manual/index.html", b))
        self.assertTrue(G.is_prod("lcars_http.h", b))

    def test_function_lengths_in_the_three_languages(self):
        self.assertEqual([(n, l) for n, _, l in G.functions("lcars_x.h", C_SRC)], [("Add", 3), ("Url", 3)])
        self.assertEqual([(n, l) for n, _, l in G.functions("scripts/a.py", PY_SRC)], [("f", 2)])
        self.assertEqual([(n, l) for n, _, l in G.functions("lcars-ui/index.html", PAGE_SRC)], [("one", 4)])

    def test_a_six_line_run_seen_twice_is_duplication_and_braces_are_not(self):
        b = dict(G.DEFAULTS)
        run = "".join(f"  call_{i}(arg);\n" for i in range(6))
        _, nd, total, _ = G.duplication({"a.py": run + "x = 1\n", "b.py": "y = 2\n" + run}, b)
        self.assertEqual((nd, total), (12, 14))
        braces = "}\n" * 20
        self.assertEqual(G.duplication({"a.h": braces, "b.h": braces}, b)[1], 0)


class Gate(unittest.TestCase):
    def setUp(self):
        self.r = Repo()

    def tearDown(self):
        self.r.close()

    def test_measure_reads_the_specs_and_skips_tests_and_docs(self):
        m = G.measure(G.budgets(self.r.d), self.r.d, top=5)
        self.assertEqual(m["files"], 4)
        self.assertEqual(m["bySpec"]["scripts/*.py"], 3)
        self.assertEqual(m["bySpec"]["scripts/*/*.py"], 1)
        self.assertNotIn("README.md", json.dumps(m))

    def test_the_baseline_is_the_merge_base_and_the_check_only_warns(self):
        self.r.write("scripts/c.py", "".join(f"v{i} = {i}\n" for i in range(30)))
        p = self.r.run("check", "feat")
        self.assertEqual(p.returncode, 0, p.stderr)
        v = json.loads(p.stdout)
        self.assertEqual((v["net"], v["mode"], v["baseFrom"]), (30, "warn", "merge-base"))
        self.assertIn("warn only, would fail", p.stderr)
        self.assertIn("net +30 lines > the feature budget 10", p.stderr)

    def test_a_kept_baseline_wins_over_the_merge_base(self):
        self.r.write("scripts/c.py", "a = 1\nb = 2\n")
        self.assertEqual(self.r.run("baseline", "refactor-x").returncode, 0)
        self.assertTrue(os.path.exists(os.path.join(self.r.d, ".sdlc/local/baselines/refactor-x.json")))
        self.r.write("scripts/c.py", "a = 1\nb = 2\nc = 3\n")
        v = json.loads(self.r.run("check", "refactor-x").stdout)
        self.assertEqual(v["net"], 1)
        self.assertIn("a refactor grew the code by 1 lines (<= 0)", v["fails"])

    def test_enforce_bites_only_after_five_recorded_features(self):
        r = Repo({"enforce": True})
        try:
            r.write("scripts/c.py", "".join(f"v{i} = {i}\n" for i in range(30)))
            self.assertEqual(r.run("check", "f6").returncode, 0, "enforce on, but fewer than five recorded")
            for i in range(5):
                G.write_json(os.path.join(r.d, f".sdlc/features/f{i}.json"),
                             {"feature": f"f{i}", "loc": 1, "net": 1, "ac": 1, "locPerAC": 1, "dupPct": 0,
                              "at": f"2026-11-0{i + 1}T00:00:00+00:00"})
            p = r.run("check", "f6")
            self.assertEqual(p.returncode, 1)
            self.assertIn("GROWTH GATE FAILED", p.stderr)
        finally:
            r.close()

    def test_the_duplication_ratchet_warns_on_a_rise_past_its_margin(self):
        run = "".join(f"  call_{i}(arg)\n" for i in range(8))
        self.r.write("scripts/c.py", "def a():\n" + run)
        self.r.write("scripts/d.py", "def b():\n" + run)
        v = json.loads(self.r.run("check", "feat").stdout)
        self.assertTrue(any("the ratchet" in f for f in v["fails"]), v["fails"])

    def test_record_keeps_one_file_per_feature_and_the_trend_reads_the_last_three(self):
        self.r.write("docs/features/feat/spec.md", "- AC-1: WHEN a THE SYSTEM SHALL b\n- AC-2: WHEN c THE SYSTEM SHALL d\n")
        for i, at in enumerate(["2026-11-01", "2026-11-02", "2026-11-03", "2026-11-04"]):
            G.write_json(os.path.join(self.r.d, f".sdlc/features/old{i}.json"),
                         {"feature": f"old{i}", "loc": 1, "net": 1, "ac": 1, "locPerAC": [100, 2, 2, 2][i],
                          "dupPct": 0, "at": at + "T00:00:00+00:00"})
        self.r.write("scripts/c.py", "a = 1\nb = 2\nc = 3\nd = 4\nf = 5\ng = 6\n")
        p = self.r.run("record", "feat")
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(os.path.join(self.r.d, ".sdlc/features/feat.json")) as f:
            rec = json.load(f)
        self.assertEqual((rec["net"], rec["ac"], rec["locPerAC"]), (6, 2, 3.0))
        self.assertTrue(any("1.25x the recent median 2" in f for f in rec["wouldFail"]), rec["wouldFail"])
        rep = self.r.run("report").stdout.splitlines()
        self.assertEqual(rep[-1].split("\t")[0], "feat")
        self.assertEqual(len(rep), 5)

    def test_the_deploy_s_line_is_one_line_and_never_fails(self):
        self.r.write("scripts/c.py", "".join(f"v{i} = {i}\n" for i in range(30)))
        self.r.write("docs/features/feat/spec.md", "- AC-1: WHEN a THE SYSTEM SHALL b\n")
        sh(["git", "add", "-A"], self.r.d)
        sh(["git", "commit", "-qm", "feat"], self.r.d)
        p = self.r.run("line", "--base", "main")
        self.assertEqual(p.returncode, 0)
        out = p.stdout.strip()
        self.assertEqual(len(out.splitlines()), 1)
        self.assertTrue(out.startswith("growth: net +30 code lines (budget 10)"), out)
        self.assertIn("1 ACs, 30.0 per AC (feat)", out)
        self.assertIn("warn, would fail", out)
        bad = self.r.run("line", "--base", "no-such-rev")
        self.assertEqual(bad.returncode, 0)
        self.assertTrue(bad.stdout.startswith("growth: not measured"), bad.stdout)

    def test_history_reads_the_stamped_minors(self):
        self.r.write("CHANGELOG.md", "# Changelog\n\n## 0.2.0 — 2026-11-02\n\n- **web** two\n\n"
                     "## 0.1.1 — 2026-11-01\n\n- a patch\n\n## 0.1.0 — 2026-11-01\n\n- **web** one\n")
        sh(["git", "add", "-A"], self.r.d)
        sh(["git", "commit", "-qm", "changelog"], self.r.d)
        for v, n in (("0.1.0", 4), ("0.1.1", 1), ("0.2.0", 2)):
            self.r.write(f"scripts/v{v.replace('.', '')}.py", "".join(f"x{i} = {i}\n" for i in range(n)))
            sh(["git", "add", "-A"], self.r.d)
            sh(["git", "commit", "-qm", f"a change ({v})"], self.r.d)
        h = G.history(G.budgets(self.r.d), 5, self.r.d)
        self.assertEqual([(x["version"], x["net"]) for x in h], [("0.2.0", 2), ("0.1.0", 4)])


class Hooks(unittest.TestCase):
    def pg(self, inp):
        p = subprocess.run([sys.executable, PG], input=inp, capture_output=True, text=True)
        return p.returncode, p.stderr

    def test_protect_gates_refuses_every_gate_file_and_nothing_else(self):
        for rel in (".sdlc/budgets.json", ".sdlc/features/x.json", ".claude/hooks/stop-gate.py",
                    ".claude/settings.json", "scripts/growth.py", "scripts/test_growth.py"):
            rc, err = self.pg(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": f"/w/tree/{rel}"}}))
            self.assertEqual(rc, 2, rel)
            self.assertIn("gate configuration", err)
        for rel in ("lcars_http.h", "lcars-ui/test/rules.py", "lcars-ui/test/code_rules.py", "scripts/growth_notes.md", ".sdlc/README.md"):
            self.assertEqual(self.pg(json.dumps({"tool_input": {"file_path": f"/w/tree/{rel}"}}))[0], 0, rel)

    def test_protect_gates_reads_multiedit_notebooks_and_a_relative_path(self):
        self.assertEqual(self.pg(json.dumps({"tool_input": {"edits": [{"file_path": "/w/.sdlc/budgets.json"}]}}))[0], 2)
        self.assertEqual(self.pg(json.dumps({"tool_input": {"notebook_path": "/w/.claude/hooks/x.ipynb"}}))[0], 2)
        self.assertEqual(self.pg(json.dumps({"cwd": "/w/tree", "tool_input": {"file_path": ".sdlc/budgets.json"}}))[0], 2)

    def test_protect_gates_fails_open(self):
        self.assertEqual(self.pg("not json")[0], 0)
        self.assertEqual(self.pg("")[0], 0)

    def test_settings_hold_two_hooks_on_the_edit_tools_and_stop_and_no_permissions(self):
        with open(os.path.join(ROOT, ".claude/settings.json")) as f:
            s = json.load(f)
        self.assertEqual(set(s), {"hooks"}, "no permissions: the crew's are engineer.py's --settings")
        self.assertEqual(set(s["hooks"]), {"PreToolUse", "Stop"})
        self.assertEqual(s["hooks"]["PreToolUse"][0]["matcher"], "Edit|Write|MultiEdit|NotebookEdit",
                         "never Bash: the deploy's suite and the release build are shell")
        empty = killclean.mkdtemp("growth-test-")
        try:
            for ev in ("PreToolUse", "Stop"):
                cmd = s["hooks"][ev][0]["hooks"][0]["command"]
                p = subprocess.run(["sh", "-c", cmd], input="{}", capture_output=True, text=True,
                                   env=dict(os.environ, CLAUDE_PROJECT_DIR=empty))
                self.assertEqual(p.returncode, 0, f"{ev}: a checkout without the hook lets everything through")
        finally:
            shutil.rmtree(empty, ignore_errors=True)


class StopGate(unittest.TestCase):
    def setUp(self):
        self.d = killclean.mkdtemp("growth-test-")
        self.m = load(SG, "stop_gate_t")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def build(self, phase="build"):
        os.makedirs(os.path.join(self.d, ".sdlc/local"), exist_ok=True)
        G.write_json(os.path.join(self.d, ".sdlc/local/state.json"), {"feature": "feat", "phase": phase})

    def test_nothing_outside_a_build(self):
        self.assertEqual(self.m.gate(self.d), (False, ""))
        self.build("design")
        with mock.patch.object(self.m, "checks", side_effect=AssertionError("ran")):
            self.assertEqual(self.m.gate(self.d), (False, ""))

    def test_a_failing_gate_blocks_three_times_then_lets_the_turn_end(self):
        self.build()
        bad = [("make check", [sys.executable, "-c", "import sys; print('boom'); sys.exit(1)"])]
        with mock.patch.object(self.m, "checks", return_value=bad):
            for n in (1, 2, 3):
                block, why = self.m.gate(self.d)
                self.assertTrue(block)
                self.assertIn(f"block {n}/3", why)
                self.assertIn("boom", why)
            block, why = self.m.gate(self.d)
            self.assertFalse(block)
            self.assertIn("still fail after 3 blocks", why)
            self.assertTrue(self.m.gate(self.d)[0], "the count starts over")

    def test_a_passing_gate_resets_the_count(self):
        self.build()
        ok = [("ok", [sys.executable, "-c", "pass"])]
        with mock.patch.object(self.m, "checks", return_value=ok):
            self.assertEqual(self.m.gate(self.d), (False, ""))

    def test_under_an_engineer_the_hook_stands_down(self):
        self.build()
        p = subprocess.run([sys.executable, SG], input=json.dumps({"cwd": self.d}), capture_output=True, text=True,
                           env=dict(os.environ, LCARS_ENG_NAME="ada"))
        self.assertEqual((p.returncode, p.stdout), (0, ""))


class Engineer(unittest.TestCase):
    def setUp(self):
        E.save("ada", {"name": "ada", "session": "s-ada", "title": "Ada"})

    def call(self, fn, *a, stdin=""):
        buf = io.StringIO()
        with redirect_stdout(buf), mock.patch("sys.stdin", io.StringIO(stdin)):
            try:
                fn(*a)
            except SystemExit:
                pass
        return buf.getvalue()

    def test_crew_settings_name_the_engineer_and_leave_the_rest_alone(self):
        s = E.crew_settings("ada")
        self.assertEqual(s["env"], {"LCARS_ENG_NAME": "ada"})
        self.assertEqual(s["hooks"]["Stop"][0]["hooks"][0]["timeout"], 120)
        self.assertEqual(s["permissions"]["deny"], [*E.secret_reads(), *E.journal_denies("ada")], "the deny list: the secrets and the journal scripts")
        self.assertEqual(s["hooks"]["Notification"][0]["hooks"][0]["timeout"], 10)

    def test_a_blocked_turn_keeps_the_seat_and_its_end_passes_it(self):
        with mock.patch.object(E, "stop_gate", return_value=(True, "fix make check")), \
                mock.patch.object(E, "spawn") as sp, mock.patch.object(E, "eta_close") as ec, \
                mock.patch.object(E, "seated", return_value=True):
            out = self.call(E.cmd_hook, "turn-ended", "ada", stdin="{}")
        self.assertEqual(json.loads(out), {"decision": "block", "reason": "fix make check"})
        sp.assert_not_called()
        ec.assert_not_called()
        self.assertEqual(E.load("ada").get("gate_blocked"), 1)
        # the Stop after the block carries stop_hook_active: the gate's mark makes it the end
        with mock.patch.object(E, "stop_gate", return_value=(False, "")), \
                mock.patch.object(E, "spawn") as sp, mock.patch.object(E, "eta_close"), \
                mock.patch.object(E, "seated", return_value=True), mock.patch.object(E, "turn_deliver"):
            self.call(E.cmd_hook, "turn-ended", "ada", stdin=json.dumps({"stop_hook_active": True}))
        self.assertTrue(any(c.args[0] == "seat-turn-ended" for c in sp.call_args_list), sp.call_args_list)
        self.assertNotIn("gate_blocked", E.load("ada"))

    def test_another_stop_hook_s_continuation_is_still_not_an_end(self):
        with mock.patch.object(E, "stop_gate", return_value=(False, "")), \
                mock.patch.object(E, "spawn") as sp, mock.patch.object(E, "seated", return_value=True):
            self.call(E.cmd_hook, "turn-ended", "ada", stdin=json.dumps({"stop_hook_active": True}))
        sp.assert_not_called()

    def test_stop_gate_runs_the_worktree_s_own_and_fails_open(self):
        d = killclean.mkdtemp("growth-test-")
        try:
            with mock.patch.object(E, "wt", return_value=d):
                self.assertEqual(E.stop_gate("ada"), (False, ""), "no hook in the worktree")
                os.makedirs(os.path.join(d, ".claude/hooks"))
                with open(os.path.join(d, ".claude/hooks/stop-gate.py"), "w") as f:
                    f.write("def gate(root):\n    return True, 'from ' + root\n")
                self.assertEqual(E.stop_gate("ada"), (True, "from " + d))
                with open(os.path.join(d, ".claude/hooks/stop-gate.py"), "w") as f:
                    f.write("def gate(root):\n    raise ValueError('broken')\n")
                self.assertEqual(E.stop_gate("ada"), (False, ""))
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_the_deploy_s_growth_line(self):
        d = killclean.mkdtemp("growth-test-")
        try:
            with mock.patch.object(E, "step"):
                self.assertEqual(E.growth_line(d, "abc"), "", "no growth.py on the branch: no line")
                os.makedirs(os.path.join(d, "scripts"))
                g = os.path.join(d, "scripts/growth.py")
                with open(g, "w") as f:
                    f.write("import sys\nprint('noise')\nprint('growth: net +3 code lines ' + sys.argv[3])\n")
                self.assertEqual(E.growth_line(d, "abc"), "growth: net +3 code lines abc")
                with open(g, "w") as f:
                    f.write("import sys\nsys.exit(3)\n")
                self.assertEqual(E.growth_line(d, "abc"), "growth: not measured (exit 3)")
        finally:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
