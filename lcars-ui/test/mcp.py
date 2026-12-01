#!/usr/bin/env python3
"""The MCP sidecar, end to end (scripts/mcp/, docs/design/mcp-server.md,
slice 2): a scratch build of the server with the `mcp` login, the sidecar
on loopback in front of it, and a stand-in Client ID Metadata host.

  1. discovery: RFC 9728 at both paths, RFC 8414 (S256 only, CIMD and DCR
     advertised, offline_access, auth "none"), the 401 with
     WWW-Authenticate resource_metadata, everything unlisted a 404;
  2. /authorize refusing: no PKCE or plain, a wrong resource, a wrong
     redirect (a page, never a redirect), a CIMD host off the allowlist,
     an unknown client; the page (its CSP, the host, write unticked);
  3. /register: off the allowlist refused, a public client registered,
     the day's cap;
  4. a sign-in: a wrong passphrase, the code, PKCE checked, a code used
     twice killing what the first gave, a token for another resource a 401;
  5. refresh rotation, and an old refresh token replayed killing the family;
     /revoke;
  6. the lockout: five wrong in a window lock it for everyone (423), a
     task_mcp raised, admin.py unlock; the day's twenty on the store;
  7. each read tool through MCP, their caps, and a Secret row absent from
     list, search, get, kinds, tags and stats;
  8. revocation by the captain: the mcp_client entry marked done cuts the
     app off; the mcp_log lines, with no token, code or passphrase in them;
  9. a body over 256 KB refused; the sidecar's resident memory, printed.

It needs the `mcp` SDK, which the checkout does not carry: the sidecar runs
on $LCARS_MCP_PYTHON, else /opt/lcars-mcp/venv/bin/python (the install),
else ~/.cache/lcars-scratch/mcp/venv/bin/python (a scratch venv:
`python3 -m venv ~/.cache/lcars-scratch/mcp/venv && ~/.cache/lcars-scratch/mcp/venv/bin/pip
install --require-hashes -r scripts/mcp/requirements.lock`). With none it
says SKIP and exits 0. The test itself is the plain python3.

    python3 lcars-ui/test/mcp.py              # builds the server first (~30s), ~40s in all
    LCARS_TEST_BIN=/path/to/lcars python3 lcars-ui/test/mcp.py

Nothing here touches the journal or a running server.
"""
import base64
import hashlib
import http.client
import http.server
import json
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse

sys.dont_write_bytecode = True  # scripts/mcp/ stays as checked out
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "scripts" / "mcp"))
import killclean  # noqa: E402
from caldav import build, free_port  # noqa: E402
from classified import MCP, VAULT, Server, envelope  # noqa: E402
from store import Store  # noqa: E402

PASSPHRASE = "a long test passphrase, 0123"
REDIRECT = "https://claude.ai/api/mcp/auth_callback"
fails = []
checks = [0]


def check(cond, msg):
    checks[0] += 1
    print(("  ok   " if cond else "  FAIL ") + msg, flush=True)
    if not cond:
        fails.append(msg)


def find_python():
    for p in (os.environ.get("LCARS_MCP_PYTHON"), "/opt/lcars-mcp/venv/bin/python",
              str(pathlib.Path.home() / ".cache/lcars-scratch/mcp/venv/bin/python")):
        if p and os.path.exists(p):
            r = subprocess.run([p, "-c", "import mcp, uvicorn, httpx2"], capture_output=True)
            if r.returncode == 0:
                return p
    return None


# ------------------------------------------------------------------ the stand-in CIMD host
class Cimd:
    def __init__(self):
        self.port = free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        self.docs = {}
        outer = self

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                doc = outer.docs.get(self.path)
                if doc is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                body = json.dumps(doc).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", self.port), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def add(self, path, **doc):
        cid = self.base + path
        self.docs[path] = dict({"client_id": cid}, **doc)
        return cid


# ------------------------------------------------------------------ the sidecar
class Sidecar:
    def __init__(self, py, tmp, api_port, cimd, issuer_port):
        self.port = issuer_port
        self.issuer = f"http://127.0.0.1:{self.port}"
        self.resource = self.issuer + "/mcp"
        self.state = tmp / "state"
        self.state.mkdir()
        self.py, self.config = py, tmp / "config.json"
        cfg = {"issuer": self.issuer, "api_url": f"http://127.0.0.1:{api_port}", "listen_port": self.port,
               "tz": "UTC", "cimd_hosts": [f"127.0.0.1:{cimd.port}"],
               "redirect_uris": [REDIRECT], "test_cimd_http": True, "client_sync_seconds": 1}
        (tmp / "config.json").write_text(json.dumps(cfg))
        s = Store(self.state / "auth.sqlite")
        s.set_passphrase(PASSPHRASE)
        s.close()
        env = {k: v for k, v in os.environ.items() if not k.startswith("LCARS_")}
        env.update(LCARS_MCP_USER=MCP[0], LCARS_MCP_PASS=MCP[1], LCARS_MCP_CONFIG=str(tmp / "config.json"),
                   STATE_DIRECTORY=str(self.state), PYTHONDONTWRITEBYTECODE="1")
        self.log = open(tmp / "sidecar.log", "w")
        self.proc = killclean.child(subprocess.Popen([py, str(REPO / "scripts/mcp/lcars_mcp.py")], env=env,
                                                     stdout=self.log, stderr=subprocess.STDOUT))
        for _ in range(150):
            try:
                if self.req("GET", "/.well-known/oauth-authorization-server")[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(0.1)
        sys.exit("mcp: the sidecar did not come up; see " + str(tmp / "sidecar.log"))

    def req(self, method, path, body=None, headers=None, ctype=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        h = dict(headers or {})
        if isinstance(body, dict) and ctype == "form":
            body = urllib.parse.urlencode(body)
            h["Content-Type"] = "application/x-www-form-urlencoded"
        elif isinstance(body, (dict, list)):
            body = json.dumps(body)
            h["Content-Type"] = "application/json"
        c.request(method, path, body=body.encode() if isinstance(body, str) else body, headers=h)
        r = c.getresponse()
        raw = r.read().decode(errors="replace")
        hdrs = {k.lower(): v for k, v in r.getheaders()}
        c.close()
        try:
            data = json.loads(raw) if raw.strip()[:1] in ("{", "[") else raw
        except ValueError:
            data = raw
        return r.status, data, hdrs

    def rss(self):
        out = {}
        for line in open(f"/proc/{self.proc.pid}/status"):
            k, _, v = line.partition(":")
            if k in ("VmRSS", "VmHWM"):
                out[k] = int(v.split()[0]) // 1024
        return out

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.log.close()


def pkce():
    v = secrets.token_urlsafe(48)
    c = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()
    return v, c


def auth_params(sc, cid, challenge, **over):
    p = {"response_type": "code", "client_id": cid, "redirect_uri": REDIRECT, "code_challenge": challenge,
         "code_challenge_method": "S256", "state": "st-" + secrets.token_hex(4), "resource": sc.resource,
         "scope": "journal.read journal.write offline_access"}
    p.update(over)
    return {k: v for k, v in p.items() if v is not None}


def form_of(page):
    return dict(re.findall(r"name=(\w+) value='([^']*)'", page))


def sign_in(sc, client_id, passphrase=PASSPHRASE, write=False, xff=None, **over):
    """GET the page, POST the form; (status, location or page, verifier, params)."""
    v, c = pkce()
    p = auth_params(sc, client_id, c, **over)
    st, page, _ = sc.req("GET", "/authorize?" + urllib.parse.urlencode(p))
    if st != 200:
        return st, page, v, p
    f = form_of(page)
    f = {k: __import__("html").unescape(x) for k, x in f.items()}
    f["passphrase"] = passphrase
    if write:
        f["write"] = "1"
    st, page, h = sc.req("POST", "/authorize", f, ctype="form",
                         headers={"X-Forwarded-For": xff or "198.51.100." + str(secrets.randbelow(250))})
    return st, (h.get("location") if st == 302 else page), v, p


def code_of(loc):
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(loc).query)
    return {k: v[0] for k, v in q.items()}


# every code, verifier and token the test has held: none may be in a log line
HELD = []


def tokens(sc, cid, loc, verifier, headers=None, **over):
    body = {"grant_type": "authorization_code", "code": code_of(loc).get("code", ""), "redirect_uri": REDIRECT,
            "client_id": cid, "code_verifier": verifier, "resource": sc.resource}
    body.update(over)
    HELD.extend(x for x in (body["code"], verifier) if x)
    st, ans, h = sc.req("POST", "/token", {k: v for k, v in body.items() if v is not None}, ctype="form",
                        **({"headers": headers} if headers else {}))
    if isinstance(ans, dict):
        HELD.extend(ans[k] for k in ("access_token", "refresh_token") if ans.get(k))
    return st, ans, h


class Mcp:
    """JSON-RPC over the streamable HTTP transport, JSON answers."""

    def __init__(self, sc, access):
        self.sc, self.access, self.n = sc, access, 0
        self.version = None

    def rpc(self, method, params=None, token=None):
        self.n += 1
        h = {"Authorization": "Bearer " + (token or self.access), "Accept": "application/json, text/event-stream"}
        if self.version:
            h["MCP-Protocol-Version"] = self.version
        st, ans, hd = self.sc.req("POST", "/mcp", {"jsonrpc": "2.0", "id": self.n, "method": method,
                                                    "params": params or {}}, headers=h)
        return st, ans, hd

    def init(self):
        st, ans, _ = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                             "clientInfo": {"name": "mcp.py", "version": "1"}})
        if st == 200 and isinstance(ans, dict) and "result" in ans:
            self.version = ans["result"]["protocolVersion"]
        return st, ans

    def call(self, name, **args):
        st, ans, _ = self.rpc("tools/call", {"name": name, "arguments": args})
        if st != 200 or not isinstance(ans, dict) or "result" not in ans:
            return st, None, ans
        r = ans["result"]
        data = r.get("structuredContent")
        if data is None and r.get("content"):
            try:
                data = json.loads(r["content"][0]["text"])
            except (ValueError, KeyError):
                data = r["content"][0].get("text")
        return st, data, r


# ------------------------------------------------------------------ the checks
def discovery(sc):
    print("\n1. discovery")
    for path in ("/.well-known/oauth-protected-resource", "/.well-known/oauth-protected-resource/mcp"):
        st, m, _ = sc.req("GET", path)
        check(st == 200 and m.get("resource") == sc.resource and m.get("authorization_servers") == [sc.issuer]
              and m.get("scopes_supported") == ["journal.read", "journal.write"], f"{path}: RFC 9728 ({st})")
    st, m, _ = sc.req("GET", "/.well-known/oauth-authorization-server")
    check(st == 200 and m.get("issuer") == sc.issuer, "RFC 8414: the issuer")
    check(m.get("code_challenge_methods_supported") == ["S256"], "S256 only")
    check(m.get("client_id_metadata_document_supported") is True and m.get("registration_endpoint"),
          "CIMD and DCR advertised")
    check(m.get("token_endpoint_auth_methods_supported") == ["none"], "public clients: auth none")
    check("offline_access" in m.get("scopes_supported", []), "offline_access offered")
    check(set(m.get("grant_types_supported", [])) == {"authorization_code", "refresh_token"}, "the two grants")
    st, _, h = sc.req("POST", "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "initialize"},
                      headers={"Accept": "application/json, text/event-stream"})
    wa = h.get("www-authenticate", "")
    check(st == 401 and wa.startswith("Bearer ") and
          f'resource_metadata="{sc.issuer}/.well-known/oauth-protected-resource/mcp"' in wa and "scope=" in wa,
          f"/mcp without a token: 401 and WWW-Authenticate ({st} {wa[:60]})")
    st, _, h = sc.req("GET", "/mcp", headers={"Authorization": "Bearer nonsense"})
    check(st == 401 and 'error="invalid_token"' in h.get("www-authenticate", ""), "a made-up token: 401 invalid_token")
    for method, path in (("GET", "/"), ("GET", "/entries"), ("GET", "/health"), ("GET", "/ui/"), ("GET", "/media/x"),
                         ("GET", "/metrics"), ("GET", "/token"), ("GET", "/register"), ("PUT", "/authorize"),
                         ("GET", "/.well-known/openid-configuration"), ("GET", "/static/../config.json")):
        check(sc.req(method, path)[0] == 404, f"{method} {path}: 404")


def authorize_refusals(sc, cimd, client):
    print("\n2. /authorize refusing")
    v, c = pkce()
    for over, err, what in (({"code_challenge_method": "plain"}, "invalid_request", "plain PKCE"),
                            ({"code_challenge_method": None}, "invalid_request", "no challenge method"),
                            ({"code_challenge": None}, "invalid_request", "no challenge"),
                            ({"resource": sc.issuer + "/other"}, "invalid_target", "a wrong resource"),
                            ({"resource": None}, "invalid_target", "no resource"),
                            ({"response_type": "token"}, "unsupported_response_type", "an implicit grant"),
                            ({"scope": "journal.read admin"}, "invalid_scope", "an unknown scope")):
        st, _, h = sc.req("GET", "/authorize?" + urllib.parse.urlencode(auth_params(sc, client, c, **over)))
        loc = h.get("location", "")
        check(st == 302 and loc.startswith(REDIRECT) and code_of(loc).get("error") == err and "code" not in code_of(loc),
              f"{what}: back to the app with {err} ({st})")
    for over, what in (({"redirect_uri": "https://evil.example/cb"}, "a redirect not the client's"),
                       ({"redirect_uri": "http://localhost:3000/cb"}, "a loopback redirect the client did not declare"),
                       ({"client_id": "https://evil.example/client.json"}, "a CIMD host off the allowlist"),
                       ({"client_id": cimd.base + "/missing.json"}, "a CIMD document that is not there"),
                       ({"client_id": "dcr_unknown"}, "an unknown client")):
        st, page, h = sc.req("GET", "/authorize?" + urllib.parse.urlencode(auth_params(sc, client, c, **over)))
        check(st == 400 and "location" not in h and "refused" in page, f"{what}: a page, never a redirect ({st})")
    liar = cimd.add("/liar.json", client_id="https://claude.ai/x", redirect_uris=[REDIRECT])
    cimd.docs["/liar.json"]["client_id"] = "https://claude.ai/x"
    st, _, _ = sc.req("GET", "/authorize?" + urllib.parse.urlencode(auth_params(sc, liar, c)))
    check(st == 400, f"a CIMD document whose client_id is not its URL: refused ({st})")
    offlist = cimd.add("/offlist.json", client_name="Off", redirect_uris=["https://chatgpt.com/other"])
    st, _, _ = sc.req("GET", "/authorize?" + urllib.parse.urlencode(
        auth_params(sc, offlist, c, redirect_uri="https://chatgpt.com/other")))
    check(st == 400, f"a CIMD client's own redirect not on our allowlist: refused ({st})")
    # each refusal a line in the unit's log naming what the app sent (the
    # first real sign-in's evidence for the allowlist), no secret in it
    sc.log.flush()
    time.sleep(0.3)
    lg = (sc.state.parent / "sidecar.log").read_text(errors="replace")
    ref = [ln for ln in lg.splitlines() if "sign-in refused:" in ln]
    check(len(ref) >= 13, f"every refusal is a line in the unit's log ({len(ref)})")
    check(any("redirect_uri=https://chatgpt.com/other" in ln for ln in ref)
          and any("client_id=https://evil.example/client.json" in ln and "not on the allowlist" in ln for ln in ref),
          "naming the redirect URI and the client id the app sent, and why")
    check(not any(v in ln for ln in ref for v in (c, PASSPHRASE)), "never the challenge or the passphrase")

    st, page, h = sc.req("GET", "/authorize?" + urllib.parse.urlencode(auth_params(sc, client, c)))
    csp = h.get("content-security-policy", "")
    check(st == 200 and "default-src 'none'" in csp and "frame-ancestors 'none'" in csp and "form-action 'self'" in csp,
          "the page: its CSP")
    check("<script" not in page.lower() and "class=host>claude.ai<" in page, "no script; the redirect host in large type")
    check(re.search(r"name=write value=1>", page) is not None and "name=write value=1 checked" not in page,
          "write offered, unticked")
    f = form_of(page)
    f["passphrase"] = PASSPHRASE
    f["redirect_uri"] = "https://evil.example/cb"
    st, _, h = sc.req("POST", "/authorize", f, ctype="form")
    check(st == 400 and "location" not in h, f"a form changed after the page: refused ({st})")
    st, _, _ = sc.req("POST", "/authorize", dict(f, csrf="nope"), ctype="form")
    check(st == 400, f"a made-up CSRF token: refused ({st})")


def registration(sc):
    print("\n3. /register")
    st, ans, _ = sc.req("POST", "/register", {"redirect_uris": ["https://evil.example/cb"], "client_name": "Evil"})
    check(st == 400 and ans.get("error") == "invalid_redirect_uri", f"a redirect off the allowlist refused ({st})")
    st, ans, _ = sc.req("POST", "/register", {"redirect_uris": [REDIRECT, "http://192.0.2.1:9/cb"]})
    check(st == 400, f"one of two off the allowlist (plain http, not loopback): refused ({st})")
    st, ans, _ = sc.req("POST", "/register", {"redirect_uris": [REDIRECT], "token_endpoint_auth_method":
                                              "client_secret_basic"})
    check(st == 400, f"a confidential client refused ({st})")
    st, ans, _ = sc.req("POST", "/register", {"redirect_uris": [REDIRECT], "client_name": "ChatGPT test",
                                              "token_endpoint_auth_method": "none"})
    check(st == 201 and ans.get("client_id", "").startswith("dcr_") and "client_secret" not in ans,
          f"a public client registered ({st})")
    return ans.get("client_id")


def flow(sc, client, dcr):
    print("\n4. a sign-in")
    st, page, _, _ = sign_in(sc, client, passphrase="wrong passphrase, not it")
    check(st == 200 and "Wrong passphrase" in page, f"a wrong passphrase: the page again, said ({st})")
    st, loc, v, p = sign_in(sc, client)
    q = code_of(loc or "")
    check(st == 302 and loc.startswith(REDIRECT) and q.get("code") and q.get("state") == p["state"]
          and q.get("iss") == sc.issuer, f"the passphrase: back with a code, the state and iss ({st})")
    st, ans, _ = tokens(sc, client, loc, "x" * 50)
    check(st == 400 and ans.get("error") == "invalid_grant", f"the wrong code_verifier: invalid_grant ({st})")
    # that spent the code (one use, whatever the outcome)
    st, loc, v, p = sign_in(sc, client)
    st, ans, _ = tokens(sc, client, loc, v, redirect_uri="https://claude.ai/other")
    check(st == 400 and ans.get("error") == "invalid_grant", f"a redirect_uri other than the authorization's: refused ({st})")
    # OAuth 2.1's shape (draft-ietf-oauth-v2-1 4.1.3, 10.2): no redirect_uri,
    # PKCE the bond; and no client_id either, the code naming its client
    st, loc, v, p = sign_in(sc, client)
    st, ans, _ = tokens(sc, client, loc, v, redirect_uri=None)
    check(st == 200 and ans.get("access_token"), f"the exchange without redirect_uri (OAuth 2.1): tokens ({st} {ans})")
    st, loc, v, p = sign_in(sc, client)
    st, ans, _ = tokens(sc, client, loc, v, redirect_uri=None, client_id=None)
    check(st == 200 and ans.get("access_token"), f"without redirect_uri or client_id: tokens ({st})")
    st, loc, v, p = sign_in(sc, client)
    st, ans, _ = tokens(sc, client, loc, v, redirect_uri=None, code_verifier=None)
    check(st == 400 and ans.get("error") == "invalid_grant", f"no redirect_uri and no verifier: refused ({st})")
    st, loc, v, p = sign_in(sc, client)
    st, ans, _ = tokens(sc, client, loc, v, resource=sc.resource + "/")
    check(st == 200, f"the resource with a trailing slash: the same resource ({st})")
    st, loc, v, p = sign_in(sc, client)
    basic = "Basic " + base64.b64encode((urllib.parse.quote(client, safe="") + ":").encode()).decode()
    st, ans, _ = tokens(sc, client, loc, v, client_id=None, headers={"Authorization": basic})
    check(st == 200, f"client_id in HTTP Basic, an empty secret: tokens ({st})")
    st, loc, v, p = sign_in(sc, client)
    st, ans, _ = tokens(sc, client, loc, v, resource=sc.issuer + "/elsewhere")
    check(st == 400 and ans.get("error") == "invalid_target", f"a token for another resource: invalid_target ({st})")
    st, loc, v, p = sign_in(sc, client)
    st, tok, h = tokens(sc, client, loc, v)
    check(st == 200 and tok.get("access_token") and tok.get("refresh_token") and tok.get("token_type") == "Bearer"
          and tok.get("expires_in") == 3600 and h.get("cache-control") == "no-store", f"the tokens ({st})")
    check(tok.get("scope") == "journal.read", f"write unticked: read only ({tok.get('scope')})")
    m = Mcp(sc, tok["access_token"])
    st, ans = m.init()
    check(st == 200 and "result" in ans, f"MCP initialize with it ({st})")
    st, again, _ = tokens(sc, client, loc, v)
    check(st == 400 and again.get("error") == "invalid_grant", f"the code a second time: invalid_grant ({st})")
    st, _, _ = m.rpc("tools/list")
    check(st == 401, f"and the tokens the first use gave are dead ({st})")

    st, loc, v, p = sign_in(sc, dcr, write=True)
    st, tok2, _ = tokens(sc, dcr, loc, v)
    check(st == 200 and tok2.get("scope") == "journal.read journal.write", f"a DCR client, write ticked ({st} {tok2.get('scope')})")
    st, loc, v, p = sign_in(sc, client)
    st, _, _ = tokens(sc, dcr, loc, v)
    st2, _, _ = tokens(sc, client, loc, v)
    check(st == 400 and st2 == 400, "a code is its own client's only, and spent by another's try")
    st, loc, v, p = sign_in(sc, client)
    st, tok, _ = tokens(sc, client, loc, v)

    # a token stored for another resource (as a second server would have it) is a 401
    s = Store(sc.state / "auth.sqlite")
    other, _ = s.issue(client, ["journal.read"], sc.issuer + "/other", "fam-x")
    s.close()
    check(Mcp(sc, other).init()[0] == 401, "a token whose audience is another resource: 401")
    return tok


def refresh(sc, client, tok):
    print("\n5. refresh, rotation, replay, /revoke")
    body = {"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], "client_id": client}
    st, new, _ = sc.req("POST", "/token", body, ctype="form")
    check(st == 200 and new["refresh_token"] != tok["refresh_token"] and new["access_token"] != tok["access_token"],
          f"a refresh gives a new pair ({st})")
    check(Mcp(sc, tok["access_token"]).init()[0] == 401, "the old access token dies with its refresh")
    check(Mcp(sc, new["access_token"]).init()[0] == 200, "the new one works")
    st, ans, _ = sc.req("POST", "/token", dict(body, scope="journal.read journal.write"), ctype="form")
    check(st == 400, "refresh asking more than the sign-in: refused (and the old refresh still spent)")
    st, ans, _ = sc.req("POST", "/token", body, ctype="form")
    check(st == 400 and ans.get("error") == "invalid_grant", f"the old refresh token replayed: invalid_grant ({st})")
    check(Mcp(sc, new["access_token"]).init()[0] == 401, "and the whole family revoked: the new access token dead")
    st, _, _ = sc.req("POST", "/token", {"grant_type": "refresh_token", "refresh_token": new["refresh_token"],
                                         "client_id": client}, ctype="form")
    check(st == 400, "the new refresh token dead too")
    st, _, _ = sc.req("POST", "/token", {"grant_type": "password", "client_id": client}, ctype="form")
    check(st == 400, "an unsupported grant refused")
    st, loc, v, _ = sign_in(sc, client)
    st, t3, _ = tokens(sc, client, loc, v)
    st, _, _ = sc.req("POST", "/revoke", {"token": t3["access_token"]}, ctype="form")
    check(st == 200 and Mcp(sc, t3["access_token"]).init()[0] == 401, "/revoke of an access token")
    st, _, _ = sc.req("POST", "/revoke", {"token": "never-issued"}, ctype="form")
    check(st == 200, "/revoke of an unknown token: 200 (RFC 7009)")
    st, _, _ = sc.req("POST", "/token", {"grant_type": "refresh_token", "refresh_token": "never-issued",
                                         "client_id": "https://evil.example/\x07x"}, ctype="form")
    check(st == 401, f"a refresh from an unknown client: invalid_client ({st})")
    HELD.extend([tok["refresh_token"], new["refresh_token"], new["access_token"]])
    # every refusal a line in the unit's log: the grant, the client, why, the
    # peer; never a code, a verifier or a token, nor any 12 characters of one
    sc.log.flush()
    time.sleep(0.3)
    lg = (sc.state.parent / "sidecar.log").read_text(errors="replace")
    ref = [ln for ln in lg.splitlines() if "token refused:" in ln]
    check(len(ref) >= 9, f"every /token refusal is a line in the unit's log ({len(ref)})")
    check(any("redirect_uri https://claude.ai/other differs" in ln and "grant=authorization_code" in ln
              and "peer=" in ln for ln in ref), "naming why, the grant and the peer")
    check(any("refresh token replayed" in ln and "grant=refresh_token" in ln for ln in ref)
          and any("resource " in ln and "is not ours" in ln for ln in ref), "the replay and the resource refusals")
    check(any("client=https://evil.example/x" in ln for ln in ref), "the client it sent, control bytes dropped")
    check(any("revoke: no such token" in ln for ln in lg.splitlines()), "an unknown token's /revoke: a line too")
    leaked = [x[:12] for x in HELD if len(x) >= 12 and any(x[i:i + 12] in lg for i in range(0, len(x) - 11))]
    check(not leaked, f"no code, verifier or token, nor 12 characters of one, in the log ({len(HELD)} held, {leaked[:2]})")
    st, loc, v, _ = sign_in(sc, client)
    st, t4, _ = tokens(sc, client, loc, v)
    return t4


def lockout(sc, client, api):
    print("\n6. the lockout")
    for i in range(5):
        st, page, _, _ = sign_in(sc, client, passphrase=f"wrong {i} " + "x" * 20, xff=f"203.0.113.{i}")
    check(st == 423 and "locked" in page, f"the fifth wrong one, from five addresses, locks it ({st})")
    st, page, _, _ = sign_in(sc, client, xff="203.0.113.99")
    check(st == 423, f"the right passphrase, from another address, while locked: 423 ({st})")
    tasks = [r for r in api.req("GET", "/entries?kind=task_mcp")[1]]
    check(any("locked" in r.get("title", "") for r in tasks), "a task_mcp reminder raised")
    r = subprocess.run([sys.executable, str(REPO / "scripts/mcp/admin.py"), "unlock", "--file",
                        str(sc.state / "auth.sqlite")], capture_output=True, text=True)
    check(r.returncode == 0, "admin.py unlock")
    st, loc, _, _ = sign_in(sc, client)
    check(st == 302, f"and the sign-in works again ({st})")
    r = subprocess.run([sys.executable, str(REPO / "scripts/mcp/admin.py"), "status", "--file",
                        str(sc.state / "auth.sqlite")], capture_output=True, text=True)
    check(r.returncode == 0 and "passphrase: set" in r.stdout and "sign-in: open" in r.stdout, "admin.py status")
    r = subprocess.run([sys.executable, str(REPO / "scripts/mcp/admin.py"), "passphrase", "--file",
                        str(sc.state / "auth.sqlite")], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    check(r.returncode != 0 and "terminal" in r.stderr, "admin.py passphrase: from a terminal only")

    s = Store(sc.state.parent / "day.sqlite")  # the day's count on its own file, with made-up times
    t0 = 1_800_000_000
    got = None
    for i in range(20):
        # four at a time, each burst past the last short lock
        got = s.record_failure(now=t0 + (i // 4) * 1000 + i)
    check(got == ("hard", None) and s.lock_state(now=t0 + 10 ** 6) == ("hard", None),
          "twenty in a day: locked until unlock, hours later still")
    s.unlock()
    check(s.lock_state(now=t0) is None, "unlock lifts it")
    for i in range(4):
        s.record_failure(now=t0 + i)
    check(s.lock_state(now=t0 + 5) is None, "four wrong: still open")
    check(s.record_failure(now=t0 + 5)[0] == "short" and s.lock_state(now=t0 + 6)[0] == "short"
          and s.lock_state(now=t0 + 5 + 15 * 60 + 1) is None, "the fifth: fifteen minutes, then open")
    s.close()


def reads(sc, tok, api, ids):
    print("\n7. the read tools")
    m = Mcp(sc, tok["access_token"])
    st, ans = m.init()
    st, lst, _ = m.rpc("tools/list")
    tools = {t["name"]: t for t in lst.get("result", {}).get("tools", [])}
    check(set(tools) == {"list_entries", "get_entry", "list_kinds", "stats", "list_tags"},
          f"the five read tools, and no write ({sorted(tools)})")
    check(all(t.get("annotations", {}).get("readOnlyHint") is True for t in tools.values()), "each readOnlyHint true")

    st, d, _ = m.call("list_entries")
    check(st == 200 and isinstance(d, dict) and d["count"] >= 3 and d["count"] <= 20, f"list_entries ({d and d.get('count')})")
    seen = {r["id"] for r in d["entries"]}
    check(ids["walk"] in seen and ids["secret"] not in seen, "the plain row listed, the Secret one absent")
    check(all("content" not in r or not r["content"] for r in d["entries"]), "no content unless asked")
    st, d, _ = m.call("list_entries", kind="journal", q="Park")
    check([r["id"] for r in d["entries"]] == [ids["walk"]], "kind and q")
    st, d, _ = m.call("list_entries", tag="outside")
    check([r["id"] for r in d["entries"]] == [ids["walk"]], "tag")
    st, d, _ = m.call("list_entries", content=True, kind="note")
    long = [r for r in d["entries"] if r["id"] == ids["long"]]
    check(long and len(long[0]["content"]) == 4000 and long[0]["content_truncated"] is True
          and long[0]["content_length"] == 150000, "content cut to 4000, with its full length")
    st, d, r = m.call("list_entries", limit=101)
    check(r.get("isError") is True and "limit" in json.dumps(r), "limit 101 refused")
    st, d, r = m.call("list_entries", limit=26, content=True)
    check(r.get("isError") is True, "limit 26 with content refused")
    st, d, r = m.call("list_entries", deleted=True)
    check(st == 200 and isinstance(d, dict) and all(x["id"] != ids["secret"] for x in d["entries"]), "deleted ones")

    st, d, _ = m.call("get_entry", id=ids["walk"])
    check(d and d["title"] == "Walk" and d["content"] == "Park." and d["content_more"] is False, "get_entry")
    st, d, _ = m.call("get_entry", id=ids["long"])
    check(len(d["content"]) == 100000 and d["content_more"] is True and d["content_length"] == 150000,
          "get_entry: a 100 000 character window")
    st, d, _ = m.call("get_entry", id=ids["long"], offset=100000)
    check(len(d["content"]) == 50000 and d["content_more"] is False and d["content"][-1] == "z", "and the rest by offset")
    st, d, r = m.call("get_entry", id=ids["secret"])
    st2, d2, r2 = m.call("get_entry", id=999999)
    check(r.get("isError") is True and json.dumps(r["content"]) == json.dumps(r2["content"]),
          "get_entry of the Secret row: not found, as a missing id is")
    st, d, _ = m.call("list_kinds")
    kinds = {k["kind"] for k in d["kinds"]}
    check("journal" in kinds and ids["secret_kind"] not in kinds, "list_kinds: the Secret row's kind absent")
    st, d, _ = m.call("list_tags")
    tags = {t["tag"] for t in d["tags"]}
    check("outside" in tags and ids["secret_tag"] not in tags, "list_tags: its tag absent")
    st, d, _ = m.call("stats")
    owner = api.req("GET", "/stats")[1]
    check(d["count"] == owner["count"] - 1, f"stats: the unclassified only ({d['count']} of {owner['count']})")
    st, d, _ = m.call("stats", kind=ids["secret_kind"])
    check(d["count"] == 0, "stats of the Secret kind: 0")
    for q in ("", ids["secret_kind"], "hush"):
        st, d, _ = m.call("list_entries", q=q or None, limit=100)
        check(all(x["id"] != ids["secret"] for x in d["entries"]), f"search {q!r}: absent")

    st, _, h = m.rpc("tools/call", {"name": "list_entries", "arguments": {}}, token=tok["refresh_token"])
    check(st == 401, "a refresh token is not an access token")


def revoked_by_captain(sc, api, tok):
    print("\n8. revocation by the captain, and the log")
    rows = api.req("GET", "/entries?kind=mcp_client&content=1")[1]
    check(len(rows) >= 2 and all(r["title"].endswith("(claude.ai)") for r in rows),
          f"an mcp_client entry per app ({len(rows)})")
    check(any(r.get("content", "").count("\nsigned in 20") >= 1 and "client_id:: " in r["content"] for r in rows),
          "a later sign-in is a line appended to its entry")
    m = Mcp(sc, tok["access_token"])
    check(m.init()[0] == 200, "the app's token works")
    st, _, _ = sc.req("GET", "/static/authorize.css")
    check(st == 200, "the page's stylesheet")
    target = [r for r in rows if "Claude" in r["title"] or "client_id:: http" in r.get("content", "")]
    eid = target[0]["id"]
    st, _ = api.req("PATCH", f"/entries/{eid}", {"done_bool": 1})
    check(st == 200, "the captain marks it done")
    dead = False
    for _ in range(40):
        if m.init()[0] == 401:
            dead = True
            break
        time.sleep(0.25)
    check(dead, "and the app is cut off within the sync")
    st, _ = api.req("PATCH", f"/entries/{eid}", {"done_bool": 0})
    time.sleep(1.5)
    check(m.init()[0] == 401, "un-ticking it restores nothing")

    logs = api.req("GET", "/entries?kind=mcp_log&content=1")[1]
    text = "\n".join(r["content"] for r in logs)
    check(len(logs) == 1 and logs[0]["title"].startswith("MCP log 20"), "one mcp_log entry for the day")
    for word in ("signed in", "sign-in FAILED", "LOCKED", "tokens issued", "refreshed", "REPLAYED", "cut off",
                 "registered"):
        check(word in text, f"the log has {word!r}")
    check(PASSPHRASE not in text and tok["access_token"] not in text and tok["refresh_token"] not in text,
          "and no passphrase or token in it")


def loopback_rule(sc, uris):
    """What lcars_mcp.loopback makes of each uri, asked of the module itself
    (the day's ten registrations, refused tries counted, are too few to try
    each over /register)."""
    env = dict(os.environ, LCARS_MCP_CONFIG=str(sc.config), STATE_DIRECTORY=str(sc.state),
               PYTHONDONTWRITEBYTECODE="1", LCARS_MCP_USER=MCP[0], LCARS_MCP_PASS=MCP[1])
    code = ("import json, sys; sys.path.insert(0, sys.argv[1]); import lcars_mcp as m; "
            "print(json.dumps([[m.loopback(u) is not None, m.redirect_allowed(u), m.where_of(u)] for u in json.loads(sys.argv[2])]))")
    r = subprocess.run([sc.py, "-c", code, str(REPO / "scripts/mcp"), json.dumps(uris)], env=env,
                       capture_output=True, text=True, timeout=60)
    return json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else None


def loopback(sc, cimd, api):
    """Slice 6: a native app's loopback redirect (RFC 8252 7.3), any port,
    compared with the port ignored - Claude Code (its CIMD, localhost by
    name), MCP Inspector and the SDK's clients (DCR)."""
    print("\n10. loopback redirects (Claude Code, MCP Inspector)")
    xff = {"X-Forwarded-For": "203.0.113.77"}  # its own key for the token limit
    st, ans, _ = sc.req("POST", "/register", {"redirect_uris": ["http://192.0.2.1:8080/cb"], "client_name": "Odd"})
    check(st == 400 and ans.get("error") == "invalid_redirect_uri", f"registering plain http to another host: refused ({st})")
    odd = (("http://localhost.evil.example:80/cb", "a name that only starts like localhost"),
           ("http://127.0.0.2:80/cb", "another loopback address than 127.0.0.1"),
           ("https://127.0.0.1:443/cb", "https to a loopback (never a native app's)"),
           ("http://user@127.0.0.1:80/cb", "a user in it"),
           ("http://127.0.0.1:80/cb#x", "a fragment"),
           ("http://127.0.0.1:0/cb", "port 0"),
           ("http://127.0.0.1:99999/cb", "a port out of range"),
           ("http://[::2]:80/cb", "another IPv6 address"))
    good = (("http://127.0.0.1:8080/cb", "this computer (127.0.0.1)"), ("http://127.0.0.1/cb", "this computer (127.0.0.1)"),
            ("http://localhost:6274/oauth/callback", "this computer (localhost)"),
            ("http://[::1]:9/cb", "this computer ([::1])"))
    ans = loopback_rule(sc, [u for u, _ in odd] + [u for u, _ in good])
    check(ans is not None, "the loopback rule, asked of the module")
    ans = ans or [[None, None, None]] * (len(odd) + len(good))
    for (uri, why), (lb, allowed, _) in zip(odd, ans):
        check(lb is False and allowed is False, f"not loopback, not allowed: {why}")
    for (uri, words), (lb, allowed, where) in zip(good, ans[len(odd):]):
        check(lb and allowed and where == words, f"loopback and allowed: {uri}, said as {where!r}")
    reg = {}
    for host in ("127.0.0.1", "localhost", "[::1]"):
        uri = f"http://{host}:43123/callback"
        st, ans, _ = sc.req("POST", "/register", {"redirect_uris": [uri], "client_name": f"SDK {host}",
                                                  "token_endpoint_auth_method": "none"})
        check(st == 201 and ans.get("client_id", "").startswith("dcr_"), f"a loopback {host} registered ({st})")
        reg[host] = ans.get("client_id")
    # the port it binds at the sign-in is not the one it registered
    ru = "http://127.0.0.1:50999/callback"
    v, c = pkce()
    st, page, _ = sc.req("GET", "/authorize?" + urllib.parse.urlencode(
        auth_params(sc, reg["127.0.0.1"], c, redirect_uri=ru)))
    check(st == 200 and "<p class=host>this computer (127.0.0.1)</p>" in page,
          f"the page names the return place in words: this computer (127.0.0.1) ({st})")
    st, loc, v, p = sign_in(sc, reg["127.0.0.1"], redirect_uri=ru)
    check(st == 302 and loc.startswith(ru + "?") and code_of(loc).get("code"),
          f"a loopback sign-in on another port: back to it with a code ({st})")
    st, tok, _ = tokens(sc, reg["127.0.0.1"], loc, v, redirect_uri=ru, headers=xff)
    check(st == 200 and tok.get("access_token"), f"and its exchange: tokens ({st})")
    check(Mcp(sc, tok.get("access_token", "")).init()[0] == 200, "MCP initialize with them")
    st, loc, v, p = sign_in(sc, reg["127.0.0.1"], redirect_uri=ru)
    st, ans, _ = tokens(sc, reg["127.0.0.1"], loc, v, redirect_uri="http://127.0.0.1:50998/callback", headers=xff)
    check(st == 400 and ans.get("error") == "invalid_grant",
          f"the exchange names the authorization's port exactly, or none (RFC 6749 4.1.3): another refused ({st})")
    for over, why in (({"redirect_uri": "http://127.0.0.1:50999/other"}, "another path"),
                      ({"redirect_uri": "http://localhost:50999/callback"}, "localhost for a client that registered 127.0.0.1"),
                      ({"redirect_uri": "http://192.0.2.1:50999/callback"}, "another host")):
        v, c = pkce()
        st, page, h = sc.req("GET", "/authorize?" + urllib.parse.urlencode(auth_params(sc, reg["127.0.0.1"], c, **over)))
        check(st == 400 and "location" not in h, f"a loopback client's sign-in to {why}: refused, a page ({st})")
    st, loc, v, p = sign_in(sc, reg["[::1]"], redirect_uri="http://[::1]:6000/callback")
    check(st == 302 and loc.startswith("http://[::1]:6000/callback?"), f"[::1] by its literal ({st})")
    # MCP Inspector's shape: DCR, localhost by name, its fixed port
    st, ans, _ = sc.req("POST", "/register", {"redirect_uris": ["http://localhost:6274/oauth/callback",
                                                                "http://localhost:6274/oauth/callback/debug"],
                                              "client_name": "MCP Inspector"})
    check(st == 201, f"MCP Inspector's two redirects registered ({st})")
    # Claude Code's: its CIMD on claude.ai, portless loopback redirects, a port of its own at the sign-in
    cc = cimd.add("/claude-code.json", client_name="Claude Code",
                  redirect_uris=["http://localhost/callback", "http://127.0.0.1/callback"])
    ru = "http://localhost:51234/callback"
    v, c = pkce()
    st, page, _ = sc.req("GET", "/authorize?" + urllib.parse.urlencode(auth_params(sc, cc, c, redirect_uri=ru)))
    check(st == 200 and "this computer (localhost)" in page, f"Claude Code's CIMD: the page ({st})")
    st, loc, v, p = sign_in(sc, cc, redirect_uri=ru)
    st, tok, _ = tokens(sc, cc, loc, v, redirect_uri=None, headers=xff)
    check(st == 200 and tok.get("access_token"), f"Claude Code's sign-in on localhost:51234, and its tokens ({st})")
    rows = api.req("GET", "/entries?kind=mcp_client&content=1")[1]
    check(any(r["title"] == "Claude Code (this computer (localhost))" for r in rows),
          "its card: one mcp_client entry, the return place in words")


def in_a_tty(argv, stdin=None):
    """argv run with its stdout and stderr a pseudo-terminal (admin.py
    mint prints to a terminal only); (exit status, what it printed)."""
    master, slave = os.openpty()
    try:
        r = subprocess.run(argv, stdout=slave, stderr=slave, stdin=stdin or subprocess.DEVNULL, timeout=30)
    finally:
        os.close(slave)
    out = b""
    while True:
        try:
            chunk = os.read(master, 4096)
        except OSError:
            break
        if not chunk:
            break
        out += chunk
    os.close(master)
    return r.returncode, out.decode(errors="replace")


def minted(sc, api):
    """Slice 6: admin.py mint and try.sh - a direct test with no app in the path."""
    print("\n11. admin.py mint, try.sh")
    admin = [sys.executable, str(REPO / "scripts/mcp/admin.py")]
    f = ["--file", str(sc.state / "auth.sqlite")]
    r = subprocess.run(admin + ["mint"] + f, capture_output=True, text=True, timeout=30)
    check(r.returncode != 0 and "terminal only" in r.stderr and not r.stdout.strip(),
          f"mint to a pipe: refused, nothing printed ({r.returncode})")
    rc, out = in_a_tty(admin + ["mint", "--hours", "25"] + f)
    check(rc != 0 and "1 to 24" in out, "--hours 25 refused")
    rc, out = in_a_tty(admin + ["mint"] + f)
    found = re.findall(r"^([A-Za-z0-9_-]{43})\s*$", out, re.M)
    check(rc == 0 and len(found) == 1 and "shown this once" in out and "for 1 h" in out,
          f"mint in a terminal: one token, shown once ({rc})")
    token = found[0] if found else "none"
    HELD.append(token)
    s = Store(sc.state / "auth.sqlite")
    rec = s.token(token, "access")
    cl = s.client("try")
    s.close()
    check(rec and rec["scopes"] == ["journal.read"] and 3500 < rec["expires"] - time.time() <= 3600
          and rec["resource"] == sc.resource, "an access token, journal.read only, an hour, for this resource")
    check(cl and cl["kind"] == "admin" and cl["name"] == "Direct test", "its client: try, admin, Direct test")
    m = Mcp(sc, token)
    check(m.init()[0] == 200, "it opens the door")
    st, lst, _ = m.rpc("tools/list")
    check(st == 200 and len(lst.get("result", {}).get("tools", [])) == 5, "the read tools")
    st, ans, _ = sc.req("POST", "/token", {"grant_type": "refresh_token", "refresh_token": token, "client_id": "try"},
                        ctype="form", headers={"X-Forwarded-For": "203.0.113.78"})
    check(st == 400, f"no refresh token: it cannot be renewed ({st})")
    check(not any(t["name"] in ("create_entry", "update_entry", "append_entry") for t in lst.get("result", {}).get("tools", [])),
          "and no write tool offered to it")
    card = None
    for _ in range(40):
        rows = api.req("GET", "/entries?kind=mcp_client&content=1")[1]
        card = [r for r in rows if r["title"] == "Direct test (a terminal, admin.py mint)"]
        if card:
            break
        time.sleep(0.25)
    check(bool(card), "its card in Connected apps, written by the service at its sync")
    logs = api.req("GET", "/entries?kind=mcp_log&content=1")[1]
    check(any("token minted by admin (1 h, read)" in r["content"] for r in logs), "the day's mcp_log line")
    rc, out = in_a_tty(admin + ["status"] + f)
    check(rc == 0 and "by kind:" in out and "admin 1 access 0 refresh" in out, "status: the tokens by kind")

    try_sh = ["bash", str(REPO / "scripts/mcp/try.sh"), "-", sc.resource]
    r = subprocess.run(try_sh, input=token + "\n", capture_output=True, text=True, timeout=60)
    out = r.stdout + r.stderr
    steps = ("initialize", "notifications/initialized", "tools/list", "list_entries", "get_entry")
    check(r.returncode == 0 and all(re.search(rf"^ok +{re.escape(x)} +20[02]", out, re.M) for x in steps),
          f"try.sh: every step ok ({r.returncode}: {out[-300:]!r})")
    check("lcars-journal" in out and "The door works" in out, "naming the server, and a verdict")
    check(token not in out and token[:12] not in out, "never the token in its output")
    r = subprocess.run(try_sh, input="not-a-token\n", capture_output=True, text=True, timeout=60)
    check(r.returncode == 1 and "FAIL initialize: HTTP 401" in r.stderr, f"a bad token: the first step fails, exit 1 ({r.returncode})")
    r = subprocess.run(try_sh, input="", capture_output=True, text=True, timeout=30)
    check(r.returncode == 2 and "no token" in r.stderr, "no token at all: said")

    st, _ = api.req("PATCH", f"/entries/{card[0]['id']}" if card else "/entries/0", {"done_bool": 1})
    dead = False
    for _ in range(40):
        if m.init()[0] == 401:
            dead = True
            break
        time.sleep(0.25)
    check(dead, "its card's Revoke ends it, as any app's")
    time.sleep(1.5)
    rows = api.req("GET", "/entries?kind=mcp_client")[1]
    check(len([r for r in rows if r["title"].startswith("Direct test")]) == 1, "and no new card for a dead token")


def body_cap(sc, tok):
    print("\n9. limits")
    st, _, _ = sc.req("POST", "/register", "x" * (257 * 1024), headers={"Content-Type": "application/json"})
    check(st == 413, f"a body over 256 KB: 413 ({st})")
    n = 0
    st = 201
    while st == 201 and n < 12:
        st, _, _ = sc.req("POST", "/register", {"redirect_uris": [REDIRECT]})
        n += 1
    check(st == 429 and n <= 10, f"the day's registrations capped at ten ({n} more until {st})")


def bare(port, path, auth=None):
    """A GET on 127.0.0.1:port, with no login unless one is given."""
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    h = {}
    if auth:
        h["Authorization"] = "Basic " + base64.b64encode(f"{auth[0]}:{auth[1]}".encode()).decode()
    c.request("GET", path, headers=h)
    r = c.getresponse()
    r.read()
    c.close()
    return r.status


def strict_port(api, strict, binary, tmp):
    """LCARS_STRICT_PORT (design 10): loopback earns nothing on it, the main port is as it was."""
    print("\n== the strict listener (LCARS_STRICT_PORT) ==")
    for path in ("/media/x/y.jpg", "/ui/", "/ui/index.html", "/metrics"):
        st = bare(strict, path)
        check(st == 401, f"strict port: {path} with no login is {st}, wants 401")
        st = bare(api.port, path)
        check(st != 401, f"main port: {path} from loopback with no login is {st}, still let in (not 401)")
    st = bare(strict, "/entries?limit=1")
    check(st == 401, f"strict port: /entries with no login is {st}, wants 401")
    st = bare(strict, "/entries?limit=1", auth=MCP)
    check(st == 200, f"strict port: /entries for the mcp login is {st}, wants 200")
    st = bare(strict, "/dump", auth=MCP)
    check(st == 403, f"strict port: the mcp login is refused /dump as anywhere ({st}, wants 403)")
    st = bare(strict, "/engineer/list", auth=MCP)
    check(st in (401, 403, 404), f"strict port: an engineer route is not served to the mcp login ({st})")
    log = (tmp / "server.log").read_text(errors="replace")
    check(f"strict listener on 127.0.0.1:{strict}" in log, "the start log names the strict listener")
    # a bad value: the server runs, with no strict listener, and says so
    bad = Server(binary, tmp, env_extra={"LCARS_STRICT_PORT": "80x"}, log="bad.log")
    try:
        check(bare(bad.port, "/ui/") != 401, "a bad LCARS_STRICT_PORT: the server runs, its main port unchanged")
        blog = (tmp / "bad.log").read_text(errors="replace")
        check("no strict listener" in blog and "strict listener on" not in blog,
              "a bad LCARS_STRICT_PORT is one line in the log and no listener")
    finally:
        bad.stop()


BOX_PROBE = r"""
import asyncio, json, logging, socket, sys
sys.path.insert(0, sys.argv[1])
import lcars_mcp as m
from mcp.server.transport_security import TransportSecurityMiddleware
out = {"issuer": m.CFG["issuer"]}
iss = m.CFG["issuer"].split("//", 1)[1]
mw = TransportSecurityMiddleware(m.transport_security(m.CFG["issuer"]))
out["host_issuer"] = mw._validate_host(iss)
out["host_bare"] = mw._validate_host(iss.split(":")[0]) if ":" in iss else False
out["host_443"] = mw._validate_host(iss + ":443") if ":" not in iss else False
out["host_port"] = mw._validate_host(iss + ":8443") if ":" not in iss else True
# the old door: the box's own node (debian, on the issuer's tailnet) at :8443
out["host_old"] = mw._validate_host(".".join(["debian"] + iss.split(":")[0].split(".")[1:]) + ":8443")
out["host_other"] = mw._validate_host("evil.example")
out["resource"], out["prm_as"], out["as_issuer"] = m.prm()["resource"], m.prm()["authorization_servers"], m.asm()["issuer"]
class R:  # a request as starlette hands it: the peer and the headers
    def __init__(s, host, xff):
        s.client = type("C", (), {"host": host})()
        s.headers = {"x-forwarded-for": xff} if xff else {}
out["peer"] = [m.peer(R("127.0.0.1", "203.0.113.9")), m.peer(R("127.0.0.1", "1.2.3.4, 203.0.113.9")),
               m.peer(R("198.51.100.7", "203.0.113.9")), m.peer(R("127.0.0.1", None))]
lines = []
class H(logging.Handler):
    def emit(s, r): lines.append(r.getMessage())
m.log.addHandler(H()); m.log.setLevel(logging.INFO)
srv = socket.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(1)
dead = socket.socket(); dead.bind(("127.0.0.1", 0)); dport = dead.getsockname()[1]; dead.close()
asyncio.run(m.egress_probe(["127.0.0.1"], srv.getsockname()[1]))
asyncio.run(m.egress_probe(["127.0.0.1"], dport))
asyncio.run(m.egress_probe(["no-such-host.invalid"], 443))
out["probe"] = lines
print(json.dumps(out))
"""


def box_config(py, tmp):
    """The box's own config (config.local.json, else the shape), read as the
    unit reads it: the Host tailscaled's Funnel passes on (the client's:
    since slice 5 the bare name of the door's own node, on 443) let through
    the SDK's check, the metadata's issuer and
    resource the URL the captain types, the forwarded address read, and the
    egress probe's lines (slice 4's readiness, section 7)."""
    print("\n-- the box's config, as Funnel will reach it --")
    here = REPO / "scripts" / "mcp"
    cfg = here / "config.local.json" if (here / "config.local.json").exists() else here / "config.json"
    env = dict(os.environ, LCARS_MCP_CONFIG=str(cfg), STATE_DIRECTORY=str(tmp / "box"),
               LCARS_MCP_USER="u", LCARS_MCP_PASS="p")
    (tmp / "box").mkdir(exist_ok=True)
    r = subprocess.run([py, "-I", "-B", "-c", BOX_PROBE, str(here)], env=env, capture_output=True, text=True, timeout=60)
    check(r.returncode == 0, f"the probe runs ({r.stderr.strip()[-300:]})")
    if r.returncode:
        return
    o = json.loads(r.stdout.strip().splitlines()[-1])
    iss = o["issuer"]
    if cfg.name == "config.local.json":
        # claude.ai reaches remote servers and their authorization servers on
        # 443 only (claude-ai-mcp #1155, the 11-08 attempt on :8443): the
        # door is its own node's name with no port
        check(iss.startswith("https://lcars-mcp.") and ":" not in iss.split("//")[1],
              f"the issuer is the door's own node, no port ({iss})")
        check(not o["host_old"], "the old door's Host (debian's :8443) is refused now")
    check(o["host_issuer"], f"Host {iss.split('//')[1]} (Funnel keeps the client's) passes the SDK's check")
    if ":" not in iss.split("//")[1]:
        check(o["host_443"], "the same name with :443 (a client naming the default port) passes too")
        check(not o["host_port"], "the name with another port is refused")
    check(not o["host_other"], "another host is refused (the DNS-rebinding check holds)")
    check(o["resource"] == iss + "/mcp" and o["prm_as"] == [iss] and o["as_issuer"] == iss,
          "RFC 9728's resource and RFC 8414's issuer are that URL exactly")
    check(o["peer"] == ["203.0.113.9", "203.0.113.9", "198.51.100.7", "127.0.0.1"],
          f"the rate limits' key: tailscaled's X-Forwarded-For from loopback, its last hop; never from elsewhere ({o['peer']})")
    pl = o["probe"]
    check(len(pl) == 3 and "connects" in pl[0] and "FAILED" in pl[1] and "FAILED" in pl[2],
          f"the egress probe: a line per host, a refused port and an unknown name said ({pl})")


def main():
    py = find_python()
    if not py:
        print("mcp: SKIP - no python with the mcp SDK (LCARS_MCP_PYTHON, /opt/lcars-mcp/venv, "
              "~/.cache/lcars-scratch/mcp/venv)")
        return 0
    tmp = pathlib.Path(killclean.mkdtemp(prefix="lcars-mcp-"))
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = tmp / "lcars"
        build(binary)
    strict = free_port()
    api = Server(binary, tmp, env_extra={"LCARS_STRICT_PORT": str(strict)})
    cimd = Cimd()
    sc = None
    try:
        token = secrets.token_hex(32)
        st, _ = api.req("PUT", "/vault", {"vault": VAULT, "token": token, "version": 0})
        assert st == 200, st
        kind, tag = "hush_" + secrets.token_hex(3), "hushtag" + secrets.token_hex(3)
        ids = {"secret_kind": kind, "secret_tag": tag}
        ids["secret"] = api.req("POST", "/entries", {"kind": kind, "classification": 2, "sealed": envelope("m"),
                                                     "tags": [tag]}, headers={"X-LCARS-Vault": token})[1]["id"]
        ids["walk"] = api.req("POST", "/entries", {"kind": "journal", "title": "Walk", "content": "Park.",
                                                   "tags": ["outside"]})[1]["id"]
        ids["long"] = api.req("POST", "/entries", {"kind": "note", "title": "Long",
                                                   "content": "a" * 149999 + "z"})[1]["id"]
        gone = api.req("POST", "/entries", {"kind": "journal", "title": "Gone"})[1]["id"]
        api.req("DELETE", f"/entries/{gone}")
        strict_port(api, strict, binary, tmp)
        box_config(py, tmp)
        # the sidecar talks to the strict port, as it does on the box
        sc = Sidecar(py, tmp, strict, cimd, free_port())
        idle = sc.rss()
        client = cimd.add("/claude.json", client_name="Claude", redirect_uris=[REDIRECT])

        discovery(sc)
        authorize_refusals(sc, cimd, client)
        dcr = registration(sc)
        tok = flow(sc, client, dcr)
        tok = refresh(sc, client, tok)
        lockout(sc, client, api)
        st, loc, v, _ = sign_in(sc, client)
        tok = tokens(sc, client, loc, v)[1]
        reads(sc, tok, api, ids)
        revoked_by_captain(sc, api, tok)
        loopback(sc, cimd, api)
        minted(sc, api)
        body_cap(sc, tok)
        mem = sc.rss()
        print(f"\nthe sidecar's memory: {idle['VmRSS']} MB resident at idle, {mem['VmRSS']} MB after the run, "
              f"{mem['VmHWM']} MB at its peak")
    finally:
        if sc:
            sc.stop()
        api.stop()
        cimd.srv.shutdown()
    print(f"\n{checks[0]} checks, {len(fails)} failed")
    if fails:
        print("kept for reading: " + str(tmp))
        for f in fails:
            print("  FAIL " + f)
        return 1
    shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
