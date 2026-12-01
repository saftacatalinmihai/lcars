#!/usr/bin/env python3
"""scripts/mcp/preflight.sh, against stand-ins (docs/design/mcp-server.md
section 7, "Opening the door"): tailscale, systemctl, journalctl and
admin.py are small scripts answering from files in a scratch directory,
and the sidecar a stand-in HTTP server on loopback with the real one's
Host check and answers. Nothing real is asked, and no tailscale command is
run.

    python3 scripts/test_preflight.py      # ~3s
"""

import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "mcp", "preflight.sh")
NAME = "door.tail0000.ts.net"        # the door's own node (tailscaled-mcp, its socket)
CONSOLE = "console.tail0000.ts.net"  # debian's, the console's: its :443 never Funnel
ISSUER = f"https://{NAME}"
SOCK = "/run/test-door/tailscaled.sock"


class Fake(http.server.BaseHTTPRequestHandler):
    host_ok = True

    def do_GET(self):  # noqa: N802
        host = self.headers.get("Host", "")
        if self.path == "/health":
            return self.answer(200, b"ok")
        if not Fake.host_ok or host != NAME:
            return self.answer(421, b"Invalid Host header")
        if self.path == "/mcp":
            return self.answer(401, b"{}", {"WWW-Authenticate":
                                            f'Bearer resource_metadata="{ISSUER}/.well-known/oauth-protected-resource/mcp", scope="journal.read journal.write"'})
        if self.path == "/.well-known/oauth-authorization-server":
            return self.answer(200, json.dumps({"issuer": ISSUER}).encode())
        return self.answer(404, b"Not Found")

    def answer(self, code, body, headers=None):
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def status(caps, name=NAME, state="Running"):
    return {"BackendState": state, "Self": {"DNSName": name + ".", "CapMap": {c: None for c in caps}}}


READY_CAPS = ["https", "funnel", "https://tailscale.com/cap/funnel-ports?ports=443,8443,10000"]
# debian today: the console on :443 (tailnet), slice 4's door still on :8443's Funnel
CONSOLE_SERVE = {"TCP": {"443": {"HTTPS": True}, "8443": {"HTTPS": True}},
                 "Web": {f"{CONSOLE}:443": {"Handlers": {"/": {"Proxy": "http://127.0.0.1:8080"}}},
                         f"{CONSOLE}:8443": {"Handlers": {"/": {"Proxy": "http://127.0.0.1:8090"}}}},
                 "AllowFunnel": {f"{CONSOLE}:8443": True}}


def door_on(url):
    return {"TCP": {"443": {"HTTPS": True}}, "Web": {f"{NAME}:443": {"Handlers": {"/": {"Proxy": url}}}},
            "AllowFunnel": {f"{NAME}:443": True}}


class Preflight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def setUp(self):
        Fake.host_ok = True
        self.d = tempfile.mkdtemp(prefix="test-preflight-")
        self.addCleanup(shutil.rmtree, self.d, True)
        self.cfg = os.path.join(self.d, "config.json")
        json.dump({"issuer": ISSUER, "tz": "UTC", "cimd_hosts": ["claude.ai", "chatgpt.com"]}, open(self.cfg, "w"))
        self.put("status.json", json.dumps(status(["https"], CONSOLE)))
        self.put("serve.json", json.dumps(CONSOLE_SERVE))
        self.put("door-status.json", json.dumps(status(READY_CAPS)))
        self.put("door-serve.json", "{}")
        self.put("active", "active")
        self.put("nft.rc", "0")
        self.put("journal", "INFO lcars-mcp: egress check: claude.ai resolves (2 addresses) and 443 connects\n"
                            "INFO lcars-mcp: egress check: chatgpt.com resolves (4 addresses) and 443 connects\n")
        self.put("admin.txt", "passphrase: set\nsign-in: open\ntokens: 0 access, 0 refresh\n")
        self.calls = os.path.join(self.d, "calls")
        # debian's answers bare; the door's through its socket, as the real CLI's --socket
        self.tool("tailscale", f'echo "tailscale $*" >> {self.calls}\n'
                               f'pre=""; [ "$1" = "--socket={SOCK}" ] && {{ pre=door-; shift; }}\n'
                               f'case "$1 $2" in "status --json") cat {self.d}/${{pre}}status.json;; '
                               f'"serve status") cat {self.d}/${{pre}}serve.json;; '
                               f'*) echo "REFUSED: $*" >> {self.calls}; exit 3;; esac')
        self.tool("systemctl", f'echo "systemctl $*" >> {self.calls}\n'
                               f'case "$1" in show) echo 4242;; *) u=$2; [ -f {self.d}/active.$u ] && cat {self.d}/active.$u || cat {self.d}/active;; esac')
        self.tool("nft", f'echo "nft $*" >> {self.calls}\nexit $(cat {self.d}/nft.rc)')
        self.tool("ps", "echo ' 71234'")
        self.tool("journalctl", f'cat {self.d}/journal')
        self.tool("admin", f'cat {self.d}/admin.txt')

    def put(self, name, text):
        with open(os.path.join(self.d, name), "w") as f:
            f.write(text)

    def tool(self, name, body):
        p = os.path.join(self.d, name)
        with open(p, "w") as f:
            f.write("#!/bin/bash\n" + body + "\n")
        os.chmod(p, 0o755)

    def run_it(self, *args):
        env = dict(os.environ, LCARS_MCP_CONFIG=self.cfg, TAILSCALE=os.path.join(self.d, "tailscale"),
                   SYSTEMCTL=os.path.join(self.d, "systemctl"), JOURNALCTL=os.path.join(self.d, "journalctl"),
                   ADMIN=os.path.join(self.d, "admin"), SUDO="", SIDECAR=self.url, API=self.url,
                   NFT=os.path.join(self.d, "nft"), PS=os.path.join(self.d, "ps"), DOOR_SOCKET=SOCK)
        r = subprocess.run(["bash", SCRIPT, *args], env=env, capture_output=True, text=True, timeout=30)
        return r.returncode, r.stdout + r.stderr

    def tailscale_calls(self):
        if not os.path.exists(self.calls):
            return []
        return [ln for ln in open(self.calls).read().splitlines() if ln.startswith("tailscale")]

    def test_ready(self):
        rc, out = self.run_it()
        self.assertEqual(rc, 0, out)
        for want in (f"{CONSOLE} (the console's; the door is {NAME})", "tailscaled-mcp.service active",
                     "its fence is loaded", f"{NAME}, Running", "the funnel node attribute",
                     "port 443 among the allowed Funnel ports", "debian's :443 is tailnet (never Funnel)",
                     "debian's :8443 (slice 4's door) is still on Funnel", "the door's :443 is free",
                     f"/mcp with Host {NAME}: 401", "RFC 8414's issuer: " + ISSUER, "/ui/: 404",
                     "every CIMD host resolves", "passphrase set, sign-in open",
                     f"sudo tailscale --socket={SOCK} funnel --bg --https=443 http://127.0.0.1:"):
            self.assertIn(want, out)
        self.assertNotIn(":8443", ISSUER)
        # it only ever asks tailscale for its status, and the door's node through its own socket
        calls = self.tailscale_calls()
        self.assertTrue(calls)
        allowed = {"tailscale status --json", "tailscale serve status --json",
                   f"tailscale --socket={SOCK} status --json", f"tailscale --socket={SOCK} serve status --json"}
        self.assertTrue(all(c in allowed for c in calls), calls)
        self.assertIn(f"tailscale --socket={SOCK} status --json", calls)
        self.assertIn("nft list table inet lcars_mcp_node", open(self.calls).read())

    def test_issuer_on_the_console_node(self):
        self.put("status.json", json.dumps(status(["https"], NAME)))
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("the issuer names the console's own node", out)

    def test_door_node_down(self):
        self.put("active.tailscaled-mcp.service", "inactive")
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("tailscaled-mcp.service is not active", out)
        self.assertIn("install.sh (step 8", out)

    def test_fence_missing(self):
        self.put("nft.rc", "1")
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("its fence (nft table lcars_mcp_node) is not loaded", out)

    def test_door_needs_login(self):
        self.put("door-status.json", json.dumps(status([], NAME, "NeedsLogin")))
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("not logged in", out)
        self.assertIn("step 9 prints the login URL", out)

    def test_door_misnamed(self):
        # a second login while an old lcars-mcp is in the tailnet: control names it lcars-mcp-1
        self.put("door-status.json", json.dumps(status(READY_CAPS, "door-1.tail0000.ts.net")))
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("'door-1.tail0000.ts.net'", out)
        self.assertIn("rename this one", out)

    def test_no_funnel_attribute_on_the_door(self):
        # debian has it (the policy names it), the new node not
        self.put("status.json", json.dumps(status(READY_CAPS, CONSOLE)))
        self.put("door-status.json", json.dumps(status(["https"])))
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn(f"FAIL no 'funnel' node attribute on {NAME}", out)
        self.assertIn("nodeAttrs", out)
        self.assertNotIn("All clear", out)

    def test_port_not_allowed(self):
        self.put("door-status.json", json.dumps(status(["https", "funnel", "https://tailscale.com/cap/funnel-ports?ports=8443"])))
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("not 443", out)

    def test_no_ports_attribute_is_the_default(self):
        self.put("door-status.json", json.dumps(status(["https", "funnel"])))
        rc, out = self.run_it()
        self.assertEqual(rc, 0, out)
        self.assertIn("the default ports", out)

    def test_console_443_public_is_an_alarm(self):
        sv = json.loads(json.dumps(CONSOLE_SERVE))
        sv["AllowFunnel"][f"{CONSOLE}:443"] = True
        self.put("serve.json", json.dumps(sv))
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("debian's :443 is ON THE INTERNET", out)

    def test_door_443_taken_by_another(self):
        self.put("door-serve.json", json.dumps(door_on("http://127.0.0.1:8080")))
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("already serves 'http://127.0.0.1:8080'", out)

    def test_door_443_already_the_sidecar(self):
        self.put("door-serve.json", json.dumps(door_on(self.url)))
        rc, out = self.run_it()
        self.assertEqual(rc, 0, out)
        self.assertIn("already proxies to the sidecar (on)", out)
        # open already: never the open command again (the captain typed it
        # again on 11-08 because this said to), but where to look next
        self.assertIn("the door is open", out)
        self.assertNotIn("funnel --bg", out)
        self.assertIn("preflight.sh after", out)
        self.assertIn("preflight.sh read", out)

    def test_door_443_on_the_tailnet_only_still_prints_the_command(self):
        dsv = door_on(self.url)
        dsv.pop("AllowFunnel", None)
        self.put("door-serve.json", json.dumps(dsv))
        rc, out = self.run_it()
        self.assertEqual(rc, 0, out)
        self.assertIn("already proxies to the sidecar (tailnet)", out)
        self.assertIn("funnel --bg --https=443", out)
        self.assertNotIn("the door is open", out)

    def test_read_shows_the_token_refusals(self):
        lines = ["2026-11-08T17:12:00 debian lcars-mcp[1]: WARNING lcars-mcp: token refused: redirect_uri x differs;"
                 " grant=authorization_code client=Claude peer=160.79.104.9"]
        lines += [f"2026-11-08T17:13:{i:02d} debian lcars-mcp[1]: INFO uvicorn: noise {i}" for i in range(60)]
        self.put("journal", "\n".join(lines) + "\n")
        self.tool("cli", 'case "$*" in *list*) echo "[]";; *) true;; esac')
        env_cli = os.path.join(self.d, "cli")
        old = os.environ.get("LCARS_CLI")
        os.environ["LCARS_CLI"] = env_cli
        try:
            rc, out = self.run_it("read")
        finally:
            if old is None:
                os.environ.pop("LCARS_CLI")
            else:
                os.environ["LCARS_CLI"] = old
        self.assertEqual(rc, 0, out)
        head, _, tail = out.partition("the unit's last lines")
        self.assertIn("token refused: redirect_uri x differs", head)

    def test_sidecar_down(self):
        self.put("active.lcars-mcp.service", "inactive")
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("lcars-mcp.service is not active", out)

    def test_host_refused(self):
        # a sidecar whose own config names another host refuses the Host Funnel passes on
        Fake.host_ok = False
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("421", out)

    def test_egress_failed(self):
        self.put("journal", "egress check: claude.ai FAILED (gaierror: [Errno -3] Temporary failure)\n"
                            "egress check: chatgpt.com resolves (4 addresses) and 443 connects\n")
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("cannot reach a CIMD host", out)
        self.assertIn("claude.ai FAILED", out)

    def test_old_sidecar_has_no_probe(self):
        self.put("journal", "INFO lcars-mcp: mcp_log: signed in\n")
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("no 'egress check' line", out)

    def test_no_passphrase(self):
        self.put("admin.txt", "passphrase: NOT SET\nsign-in: open\n")
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("admin.py passphrase", out)

    def test_after(self):
        self.put("door-serve.json", json.dumps(door_on(self.url)))
        rc, out = self.run_it("after")
        self.assertEqual(rc, 0, out)
        self.assertIn(f"{NAME}:443 on Funnel", out)
        self.assertIn("debian's :443 still tailnet only", out)
        self.assertIn("debian's :8443 (slice 4's door) is still on Funnel", out)
        self.assertIn("preflight.sh close", out)
        self.assertIn("holds 69 MB resident", out)
        self.assertIn(f"curl -si {ISSUER}/mcp", out)
        self.assertIn(f"https://{CONSOLE}/health", out)
        self.assertIn("no connection", out)

    def test_after_not_on(self):
        rc, out = self.run_it("after")
        self.assertEqual(rc, 1)
        self.assertIn("the door's :443 is not on Funnel", out)

    def test_after_old_closed(self):
        self.put("door-serve.json", json.dumps(door_on(self.url)))
        self.put("serve.json", json.dumps({"TCP": {"443": {"HTTPS": True}},
                                           "Web": {f"{CONSOLE}:443": {"Handlers": {"/": {"Proxy": "http://127.0.0.1:8080"}}}}}))
        rc, out = self.run_it("after")
        self.assertEqual(rc, 0, out)
        self.assertIn("debian's :8443 is not on Funnel", out)

    def test_close_needs_the_new_door_first(self):
        rc, out = self.run_it("close")
        self.assertEqual(rc, 1)
        self.assertIn("before closing the old one", out)
        self.assertNotIn("funnel --https=8443 off", out.split("fix:")[0])

    def test_close_prints_the_command(self):
        self.put("door-serve.json", json.dumps(door_on(self.url)))
        rc, out = self.run_it("close")
        self.assertEqual(rc, 0, out)
        self.assertIn("is on Funnel (the internet)", out)
        self.assertIn("sudo tailscale funnel --https=8443 off", out)
        self.assertNotIn("--socket", out.split("To close it")[1].split("Then")[0])
        # printed, never run
        self.assertTrue(all("funnel" not in c for c in self.tailscale_calls()), self.tailscale_calls())

    def test_close_when_closed(self):
        self.put("door-serve.json", json.dumps(door_on(self.url)))
        self.put("serve.json", json.dumps({"Web": {f"{CONSOLE}:443": {"Handlers": {"/": {"Proxy": "x"}}}},
                                           "TCP": {"443": {"HTTPS": True}}}))
        rc, out = self.run_it("close")
        self.assertEqual(rc, 0, out)
        self.assertIn("closed: nothing serves debian's :8443", out)

    def test_off_prints_only(self):
        rc, out = self.run_it("off")
        self.assertEqual(rc, 0)
        self.assertIn(f"sudo tailscale --socket={SOCK} funnel --https=443 off", out)
        self.assertIn("sudo systemctl stop tailscaled-mcp.service", out)
        self.assertEqual(self.tailscale_calls(), [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
