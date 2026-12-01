#!/usr/bin/env python3
"""Unit tests for the deploy's restart of the MCP sidecar in
scripts/engineer.py (mcp_changed, restart_mcp, their place in land_commits;
docs/design/mcp-server.md section 8): a deploy that changes scripts/mcp/
restarts lcars-mcp.service with `sudo -n`, one that does not leaves it be,
and a missing unit or a refused sudo is a warning in the outcome, never a
failed deploy. A scratch git repo is the "live" checkout; sudo is never
run (engineer.run is stood in for), nor the push, the rebuild or the
journal's writes.

    python3 scripts/test_deploy_mcp.py      (~1s)
"""

import os
import shutil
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


def sh(*args, cwd):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class DeployMcp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="lcars-test-deploy-mcp-")
        self.live = os.path.join(self.tmp, "live")
        os.makedirs(os.path.join(self.live, "scripts", "mcp"))
        sh("git", "init", "-q", "-b", "main", cwd=self.live)
        sh("git", "config", "user.email", "t@example.invalid", cwd=self.live)
        sh("git", "config", "user.name", "t", cwd=self.live)
        self.write("README", "a\n")
        self.write("scripts/mcp/lcars_mcp.py", "x = 1\n")
        self.prev = self.commit("start")
        self.calls = []
        self.answer = subprocess.CompletedProcess([], 0, "", "")
        real_run = E.run

        def fake_run(args, **kw):
            if args[:1] == ["sudo"]:
                self.calls.append(list(args))
                if isinstance(self.answer, Exception):
                    raise self.answer
                return self.answer
            return real_run(args, **kw)

        self.steps = []
        patches = [
            mock.patch.object(E, "LIVE", self.live),
            mock.patch.object(E, "HISTORY", os.path.join(self.tmp, "deploys.jsonl")),
            mock.patch.object(E, "run", fake_run),
            mock.patch.object(E, "step", self.steps.append),
            mock.patch.object(E, "rebuild", lambda: self.fail("no C changed: no rebuild")),
            mock.patch.object(E, "push", lambda: ""),
            mock.patch.object(E, "no1_after_land", lambda: ""),
            mock.patch.object(E, "release_write", lambda a, b: ""),
            mock.patch.object(E, "manual_report", lambda a, b: ""),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text):
        with open(os.path.join(self.live, rel), "w") as f:
            f.write(text)

    def commit(self, msg):
        sh("git", "add", "-A", cwd=self.live)
        sh("git", "commit", "-q", "-m", msg, cwd=self.live)
        return sh("git", "rev-parse", "HEAD", cwd=self.live)

    def land(self, rel, text):
        """A second commit changing rel, landed as a deploy; its outcome."""
        self.write(rel, text)
        new = self.commit("change " + rel)
        sh("git", "checkout", "-q", "--detach", self.prev, cwd=self.live)
        sh("git", "checkout", "-q", "-B", "main", self.prev, cwd=self.live)
        return E.land_commits("tester", self.prev, new, [rel])

    def test_a_change_to_scripts_mcp_restarts_the_unit(self):
        out = self.land("scripts/mcp/lcars_mcp.py", "x = 2\n")
        self.assertEqual(self.calls, [["sudo", "-n", "systemctl", "restart", "lcars-mcp.service"]])
        self.assertIn("scripts/mcp changed: restarting lcars-mcp.service", self.steps)
        self.assertNotIn("NOT restarted", out)
        self.assertTrue(out.startswith("deployed tester"))

    def test_a_change_elsewhere_leaves_it_be(self):
        out = self.land("README", "b\n")
        self.assertEqual(self.calls, [])
        self.assertFalse(any("lcars-mcp" in s for s in self.steps))
        self.assertNotIn("lcars-mcp", out)

    def test_a_missing_unit_is_a_warning_not_a_failure(self):
        self.answer = subprocess.CompletedProcess([], 5, "", "Failed to restart lcars-mcp.service: Unit lcars-mcp.service not found.\n")
        out = self.land("scripts/mcp/lcars_mcp.py", "x = 3\n")
        self.assertIn(" - lcars-mcp.service NOT restarted: Failed to restart lcars-mcp.service: Unit lcars-mcp.service not found.", out)
        self.assertTrue(out.startswith("deployed tester"))
        self.assertTrue(os.path.exists(E.HISTORY), "the deploy is recorded for rollback")

    def test_a_sudo_refusal_is_a_warning(self):
        self.answer = subprocess.CompletedProcess([], 1, "", "sudo: a password is required\n")
        out = self.land("scripts/mcp/config.json", "{}\n")
        self.assertIn("lcars-mcp.service NOT restarted: sudo: a password is required", out)

    def test_no_sudo_or_a_hang_is_a_warning(self):
        self.answer = FileNotFoundError(2, "No such file or directory", "sudo")
        out = self.land("scripts/mcp/lcars_mcp.py", "x = 4\n")
        self.assertIn("lcars-mcp.service NOT restarted:", out)
        self.answer = subprocess.TimeoutExpired(["sudo"], 60)
        self.assertIn("NOT restarted", E.restart_mcp())

    def test_mcp_changed_reads_the_paths(self):
        self.write("scripts/mcp-notes.txt", "not the sidecar\n")
        new = self.commit("a neighbour")
        self.assertFalse(E.mcp_changed(self.prev, new))
        self.write("scripts/mcp/store.py", "y = 1\n")
        newer = self.commit("the sidecar")
        self.assertTrue(E.mcp_changed(self.prev, newer))


if __name__ == "__main__":
    unittest.main()
