#!/usr/bin/env python3
"""lcars-mcp: the journal for ChatGPT and Claude.ai, over MCP
(docs/design/mcp-server.md).

One process, on 127.0.0.1:8090, behind Tailscale Funnel on 443 of a node of
its own, lcars-mcp (slice 5: claude.ai reaches remote servers on 443 only;
the console keeps debian's 443, tailnet only). It is both the OAuth authorization server for
one user and the MCP resource server, and it calls the journal's API as the
`mcp` limited login, whose rule (McpAllowed in lcars_logins.h) is the gate
that counts: whatever a model or an entry's injected text asks of the tools,
the C server decides what that login reads and writes, and never returns a
classified row to it. The checks here are a first line and good messages.

What it serves, and nothing else (404, 405 included):

  POST/GET/DELETE /mcp                          streamable HTTP, JSON answers, stateless
  GET  /.well-known/oauth-protected-resource    RFC 9728, and at .../mcp
  GET  /.well-known/oauth-authorization-server  RFC 8414
  GET/POST /authorize                           the sign-in page (no script)
  POST /token  /register  /revoke
  GET  /static/authorize.css

The OAuth routes are ours, not the SDK's `create_auth_routes`: the pinned
SDK's authorization server reads no Client ID Metadata Document, advertises
only client_secret auth (Claude needs "none" to pick CIMD), and has no
place for the passphrase, the lockout or the allowlists (4.3). The SDK
serves the MCP protocol itself (MCPServer, the streamable HTTP transport).

Run:  python3 lcars_mcp.py         (the unit's ExecStart, section 7)
Env:  LCARS_MCP_USER / LCARS_MCP_PASS   the mcp login (never the captain's)
      LCARS_MCP_CONFIG                  the config (default: config.local.json, else config.json, beside this file)
      STATE_DIRECTORY                   systemd's StateDirectory= (the auth file's home)
"""
import asyncio
import base64
import contextlib
import contextvars
import datetime
import hashlib
import hmac
import html
import json
import logging
import os
import pathlib
import secrets
import socket
import sys
import time
import urllib.parse
import zoneinfo
from typing import Any

import httpx2 as httpx  # the SDK's own client (mcp 2 depends on httpx2, not httpx): no extra package
import uvicorn
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from store import Store  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
log = logging.getLogger("lcars-mcp")

READ, WRITE, OFFLINE = "journal.read", "journal.write", "offline_access"
SCOPES = [READ, WRITE]
MAX_BODY = 256 * 1024
MAX_ANSWER = 512 * 1024
CODE_TTL, ACCESS_TTL, REFRESH_TTL = 60, 3600, 30 * 86400
CSRF_TTL = 600


# ------------------------------------------------------------------ config
def load_config():
    # the box's own first (kept out of the public export), else the shape
    path = os.environ.get("LCARS_MCP_CONFIG") or str(
        HERE / "config.local.json" if (HERE / "config.local.json").exists() else HERE / "config.json")
    with open(path) as f:
        cfg = json.load(f)
    cfg.setdefault("listen_host", "127.0.0.1")
    cfg.setdefault("listen_port", 8090)
    cfg.setdefault("api_url", "http://127.0.0.1:8080")
    cfg.setdefault("tz", "UTC")
    cfg.setdefault("cimd_hosts", [])
    cfg.setdefault("redirect_uris", [])
    cfg.setdefault("test_cimd_http", False)
    cfg.setdefault("client_sync_seconds", 30)
    cfg.setdefault("loopback_redirects", True)
    cfg["issuer"] = cfg["issuer"].rstrip("/")
    cfg["resource"] = cfg["issuer"] + "/mcp"
    state = os.environ.get("STATE_DIRECTORY") or cfg.get("state_dir") or "/var/lib/lcars-mcp"
    cfg["auth_file"] = str(pathlib.Path(state.split(":")[0]) / "auth.sqlite")
    return cfg


CFG = load_config()
ZONE = zoneinfo.ZoneInfo(CFG["tz"])
STORE = Store(CFG["auth_file"])
STORE.put("resource", CFG["resource"])  # admin.py mint's audience: the one /mcp checks
LOGIN = (os.environ.get("LCARS_MCP_USER", ""), os.environ.get("LCARS_MCP_PASS", ""))


# ------------------------------------------------------------------ the journal, as the mcp login
class Journal:
    """The API, as the `mcp` login. Only these paths are ever built here
    (the C server holds the line whatever is asked: section 3)."""

    def __init__(self):
        self.http = httpx.AsyncClient(base_url=CFG["api_url"], auth=LOGIN, timeout=15,
                                      headers={"User-Agent": "lcars-mcp"})
        self.log_entry = {}  # day -> the day's mcp_log id
        self.lock = asyncio.Lock()

    async def get(self, path, params=None):
        r = await self.http.get(path, params=params)
        return r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text)

    async def post(self, path, body):
        r = await self.http.post(path, json=body)
        return r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text)

    async def append(self, eid, text):
        """POST /entries/<id>/append with the row's stamp as read just now
        (its compare-and-set): a 412, the captain typing in it, reads it
        again once."""
        for _ in range(2):
            st, row = await self.get(f"/entries/{eid}")
            if st != 200:
                return st
            st, _ = await self.post(f"/entries/{eid}/append",
                                    {"text": text, "if_modified": row["last_modified_at_utc"]})
            if st != 412:
                return st
        return st

    async def note(self, line):
        """A line in the day's mcp_log (4.5): never a token, a code or the
        passphrase. A failure is the sidecar's log, never a lost event.
        One at a time: two appends racing on one stamp would 412."""
        now = datetime.datetime.now(ZONE)
        day = now.strftime("%Y-%m-%d")
        text = now.strftime("%H:%M ") + line
        log.info("mcp_log: %s", line)
        async with self.lock:
            try:
                eid = self.log_entry.get(day)
                if eid is None:
                    st, rows = await self.get("/entries", {"kind": "mcp_log", "q": f"MCP log {day}", "limit": 5,
                                                            "content": 0})
                    hit = [r for r in rows if r.get("title") == f"MCP log {day}"] if st == 200 else []
                    if not hit:
                        st, ans = await self.post("/entries", {"kind": "mcp_log", "title": f"MCP log {day}",
                                                               "content": text})
                        if st != 200:
                            raise RuntimeError(f"create {st}")
                        self.log_entry[day] = ans["id"]
                        return
                    eid = self.log_entry[day] = hit[0]["id"]
                st = await self.append(eid, "\n" + text)
                if st != 200:
                    self.log_entry.pop(day, None)
                    raise RuntimeError(f"append {st}")
            except Exception as e:  # noqa: BLE001 - the event is in the unit's log either way
                log.error("mcp_log not written (%s): %s", e, line)

    async def task(self, title, text):
        try:
            await self.post("/entries", {"kind": "task_mcp", "title": title, "content": text})
        except Exception as e:  # noqa: BLE001
            log.error("task_mcp not written (%s): %s", e, title)


JOURNAL = None  # made in the lifespan, on the server's loop


# ------------------------------------------------------------------ small helpers
def now():
    return time.time()


def peer(request):
    """The caller's address for the rate limits: tailscaled's forwarded one
    when the connection is from loopback (Funnel's proxy), else the peer.
    The last hop, never the first: a proxy appends the address it saw to
    whatever X-Forwarded-For the client sent, and the client wrote the first."""
    host = request.client.host if request.client else "?"
    fwd = request.headers.get("x-forwarded-for")
    if fwd and host in ("127.0.0.1", "::1"):
        return fwd.split(",")[-1].strip()[:64]
    return host


class Limits:
    """Sliding windows in memory (section 7): a restart forgets them, which
    the lockout (in the file) does not."""

    def __init__(self):
        self.hits = {}

    def over(self, key, limit, window):
        t = now()
        q = [x for x in self.hits.get(key, []) if x > t - window]
        if len(q) >= limit:
            self.hits[key] = q
            return True
        q.append(t)
        self.hits[key] = q
        return False

    def prune(self):
        t = now()
        for k in list(self.hits):
            self.hits[k] = [x for x in self.hits[k] if x > t - 86400]
            if not self.hits[k]:
                del self.hits[k]


LIMITS = Limits()


def oauth_error(error, desc, status=400):
    return JSONResponse({"error": error, "error_description": desc}, status_code=status,
                        headers={"Cache-Control": "no-store"})


def host_of(uri):
    return urllib.parse.urlsplit(uri).netloc


# ------------------------------------------------------------------ metadata (4.1)
def prm():
    return {"resource": CFG["resource"], "authorization_servers": [CFG["issuer"]],
            "scopes_supported": SCOPES, "bearer_methods_supported": ["header"],
            "resource_name": "LCARS journal"}


def asm():
    i = CFG["issuer"]
    return {"issuer": i, "authorization_endpoint": i + "/authorize", "token_endpoint": i + "/token",
            "registration_endpoint": i + "/register", "revocation_endpoint": i + "/revoke",
            "response_types_supported": ["code"],
            "grant_types_supported": ["authorization_code", "refresh_token"],
            "code_challenge_methods_supported": ["S256"],
            "token_endpoint_auth_methods_supported": ["none"],
            "revocation_endpoint_auth_methods_supported": ["none"],
            "scopes_supported": SCOPES + [OFFLINE],
            "client_id_metadata_document_supported": True,
            "authorization_response_iss_parameter_supported": True}


async def well_known_prm(request):
    return JSONResponse(prm())


async def well_known_as(request):
    return JSONResponse(asm())


# ------------------------------------------------------------------ clients (4.3)
CIMD_CACHE = {}


async def fetch_cimd(client_id):
    """A Client ID Metadata Document, from an allowlisted host only: the
    fetch is never to an address the internet chose (the spec's SSRF)."""
    u = urllib.parse.urlsplit(client_id)
    https = u.scheme == "https" or (CFG["test_cimd_http"] and u.scheme == "http")
    if not https or u.netloc not in CFG["cimd_hosts"] or u.username or u.password or u.fragment:
        return None, "client_id host is not on the allowlist"
    hit = CIMD_CACHE.get(client_id)
    if hit and hit[1] > now():
        return hit[0], None
    try:
        async with httpx.AsyncClient(timeout=5, follow_redirects=False) as c:
            async with c.stream("GET", client_id, headers={"Accept": "application/json"}) as r:
                if r.status_code != 200:
                    return None, f"client metadata answered {r.status_code}"
                body = b""
                async for chunk in r.aiter_bytes():
                    body += chunk
                    if len(body) > 16 * 1024:
                        return None, "client metadata over 16 KB"
                cc = r.headers.get("cache-control", "")
        doc = json.loads(body)
    except (httpx.HTTPError, ValueError) as e:
        return None, f"client metadata unreadable ({type(e).__name__})"
    if not isinstance(doc, dict) or doc.get("client_id") != client_id:
        return None, "client metadata's client_id is not its URL"
    uris = doc.get("redirect_uris")
    if not isinstance(uris, list) or not uris or not all(isinstance(x, str) for x in uris):
        return None, "client metadata has no redirect_uris"
    ttl = 3600
    for part in cc.split(","):
        k, _, v = part.strip().partition("=")
        if k == "max-age" and v.isdigit():
            ttl = int(v)
        if k in ("no-store", "no-cache"):
            ttl = 0
    while len(CIMD_CACHE) >= 100:  # any path on an allowlisted host is a new key
        CIMD_CACHE.pop(next(iter(CIMD_CACHE)))
    CIMD_CACHE[client_id] = (doc, now() + min(ttl, 86400))
    return doc, None


async def resolve_client(client_id):
    """(client dict, None) or (None, why)."""
    if not client_id:
        return None, "client_id is missing"
    if client_id.startswith(("https://", "http://")):
        doc, why = await fetch_cimd(client_id)
        if not doc:
            return None, why
        name = str(doc.get("client_name") or host_of(client_id))[:80]
        STORE.add_client(client_id, "cimd", name, doc["redirect_uris"])
        return STORE.client(client_id), None
    c = STORE.client(client_id)
    if not c or c["kind"] != "dcr":
        return None, "unknown client"
    return c, None


LOOPBACK_HOSTS = ("127.0.0.1", "::1", "localhost")


def loopback(uri):
    """A native app's loopback redirect (RFC 8252 7.3), or None: plain http
    to 127.0.0.1, [::1] or localhost, any port, a path, no user, no
    fragment. Its form with the port taken out, which is what is compared:
    the app binds whatever port it has free at the sign-in (Claude Code's
    `http://localhost:<port>/callback`, its CIMD declaring the portless
    `http://localhost/callback`; MCP Inspector's
    `http://localhost:6274/oauth/callback`). localhost by name is taken
    though 8252 8.3 prefers the literals: Claude Code and Inspector both
    send it, and a browser resolves it to loopback itself (the WHATWG URL
    standard's "potentially trustworthy", RFC 6761 6.3), so the code still
    goes to this computer and nowhere the network chooses. Any other name,
    127.0.0.2 included, is not loopback here (4.3)."""
    try:
        u = urllib.parse.urlsplit(uri)
        port = u.port  # a bad port raises
    except ValueError:
        return None
    if u.scheme != "http" or u.username is not None or u.password is not None or u.fragment or "#" in uri:
        return None
    if u.hostname not in LOOPBACK_HOSTS or port == 0:
        return None
    return (u.hostname, u.path or "/", u.query)


def redirect_ok(client, uri):
    """One of the client's own redirects, and one this server allows: on
    the allowlist (the hosted apps' https callbacks), or a loopback one,
    matched with the port ignored (RFC 8252 7.3; Anthropic's connector
    doc: "Claude Code ... uses a loopback redirect. Your authorization
    server must accept both"). Never a host the client chose alone (4.3)."""
    if uri in client["redirect_uris"] and uri in CFG["redirect_uris"]:
        return True
    lb = loopback(uri) if CFG["loopback_redirects"] else None
    return lb is not None and any(loopback(r) == lb for r in client["redirect_uris"])


def redirect_allowed(uri):
    """May a client register this redirect (DCR)? The allowlist, or loopback."""
    return uri in CFG["redirect_uris"] or (CFG["loopback_redirects"] and loopback(uri) is not None)


def where_of(uri):
    """Where a redirect sends the code, in words for the page and the log:
    the host, or for a loopback one "this computer (127.0.0.1)" - a bare
    address on the sign-in page would read as somewhere else (4.3)."""
    lb = loopback(uri)
    if lb:
        return "this computer (%s)" % ("[::1]" if lb[0] == "::1" else lb[0])
    return host_of(uri)


async def register(request):
    if LIMITS.over("register", 10, 86400) or STORE.registrations_since(now() - 86400) >= 10:
        return oauth_error("invalid_client_metadata", "too many registrations today", 429)
    try:
        body = json.loads(await request.body())
    except ValueError:
        return oauth_error("invalid_client_metadata", "not JSON")
    if not isinstance(body, dict):
        return oauth_error("invalid_client_metadata", "not an object")
    uris = body.get("redirect_uris")
    if not isinstance(uris, list) or not uris or not all(isinstance(u, str) for u in uris):
        return oauth_error("invalid_redirect_uri", "redirect_uris is required")
    bad = [u for u in uris if not redirect_allowed(u)]
    if bad:
        refused("registration: a redirect not on the allowlist", {"client_id": body.get("client_name"),
                                                                  "redirect_uri": bad[0]})
        await JOURNAL.note(f"registration refused: redirect {host_of(bad[0])[:80]} not on the allowlist")
        return oauth_error("invalid_redirect_uri", "a redirect_uri is not on this server's allowlist")
    method = body.get("token_endpoint_auth_method", "none")
    if method != "none":
        return oauth_error("invalid_client_metadata", "only public clients (token_endpoint_auth_method none)")
    for g in body.get("grant_types", ["authorization_code", "refresh_token"]):
        if g not in ("authorization_code", "refresh_token"):
            return oauth_error("invalid_client_metadata", f"grant_type {str(g)[:40]} is not supported")
    cid = "dcr_" + secrets.token_urlsafe(18)
    name = str(body.get("client_name") or host_of(uris[0]))[:80]
    STORE.add_client(cid, "dcr", name, uris)
    await JOURNAL.note(f"registered {name} ({where_of(uris[0])})")
    return JSONResponse({"client_id": cid, "client_id_issued_at": int(now()), "client_name": name,
                         "redirect_uris": uris, "token_endpoint_auth_method": "none",
                         "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"]},
                        status_code=201, headers={"Cache-Control": "no-store"})


# ------------------------------------------------------------------ the sign-in page (4.1, 4.2)
CSRF = {}  # token -> (the request's parameters, expiry)
PAGE_CSP = ("default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; "
            "base-uri 'none'")


def page(title, body, status=200):
    doc = ("<!doctype html><html lang=en><head><meta charset=utf-8>"
           "<meta name=viewport content='width=device-width,initial-scale=1'>"
           f"<title>{html.escape(title)}</title><link rel=stylesheet href=/static/authorize.css>"
           f"</head><body><main>{body}</main></body></html>")
    return Response(doc, status_code=status, media_type="text/html",
                    headers={"Content-Security-Policy": PAGE_CSP, "X-Frame-Options": "DENY",
                             "Referrer-Policy": "no-referrer", "Cache-Control": "no-store",
                             "X-Content-Type-Options": "nosniff"})


def refuse_page(why, status=400):
    return page("Sign-in refused", f"<h1>Sign-in refused</h1><p>{html.escape(why)}</p>", status)


def back_with(redirect_uri, **params):
    params["iss"] = CFG["issuer"]
    sep = "&" if "?" in redirect_uri else "?"
    return RedirectResponse(redirect_uri + sep + urllib.parse.urlencode(params), status_code=302,
                            headers={"Cache-Control": "no-store"})


def refused(why, p):
    """A refused sign-in, in the unit's log only (never the journal: anyone
    on the internet can ask /authorize, and the journal is no place for
    their noise). It names what the app sent, which holds no secret: the
    client id (a CIMD URL, or ours), the redirect URI, the resource and
    the scope - what the first sign-in from each app must tell us to pin
    the allowlist (section 7, "Opening the door"). Cut to 200 characters,
    control bytes dropped."""
    def cut(v):
        return "".join(ch for ch in str(v or "")[:200] if ch.isprintable())
    log.warning("sign-in refused: %s; client_id=%s redirect_uri=%s resource=%s scope=%s",
                why, cut(p.get("client_id")), cut(p.get("redirect_uri")), cut(p.get("resource")),
                cut(p.get("scope")))


async def check_authorize(p):
    """The request's parameters checked in the spec's order: what fails
    before the redirect is trusted is a page; after, an error redirect.
    Each refusal is a line in the unit's log (refused)."""
    client, why = await resolve_client(p.get("client_id", ""))
    if not client:
        refused(why, p)
        return None, refuse_page(why)
    ru = p.get("redirect_uri", "")
    if not redirect_ok(client, ru):
        refused("the redirect is not the client's and on the allowlist", p)
        return None, refuse_page("the redirect address is not one registered for this app")
    state = p.get("state", "")
    if p.get("response_type") != "code":
        refused("response_type is not code", p)
        return None, back_with(ru, error="unsupported_response_type", state=state)
    if not p.get("code_challenge") or p.get("code_challenge_method") != "S256":
        refused("no PKCE with S256", p)
        return None, back_with(ru, error="invalid_request", error_description="PKCE with S256 is required",
                               state=state)
    if p.get("resource") != CFG["resource"]:
        refused("the resource is not " + CFG["resource"], p)
        return None, back_with(ru, error="invalid_target", error_description="resource must be " + CFG["resource"],
                               state=state)
    asked = (p.get("scope") or READ).split()
    if any(s not in SCOPES + [OFFLINE] for s in asked):
        refused("a scope not offered", p)
        return None, back_with(ru, error="invalid_scope", state=state)
    return (client, ru, asked), None


def form(client, ru, asked, p, message=""):
    token = secrets.token_urlsafe(24)
    keep = {k: p.get(k, "") for k in ("client_id", "redirect_uri", "response_type", "code_challenge",
                                      "code_challenge_method", "state", "resource", "scope")}
    # bounded: the page is open to anyone, so a flood of GETs must not grow
    # this without end (the oldest go first; dicts keep insertion order)
    while len(CSRF) >= 2000:
        CSRF.pop(next(iter(CSRF)))
    CSRF[token] = (keep, now() + CSRF_TTL)
    hidden = "".join(f"<input type=hidden name={k} value='{html.escape(v, quote=True)}'>" for k, v in keep.items())
    wants_write = WRITE in asked
    msg = f"<p class=err role=alert>{html.escape(message)}</p>" if message else ""
    return page("Sign in to the LCARS journal", f"""
<h1>LCARS journal</h1>
<p><b>{html.escape(client['name'])}</b> asks to use your journal.</p>
<p class=lbl>It will send you back to</p>
<p class=host>{html.escape(where_of(ru))}</p>
{msg}
<form method=post action=/authorize>
<input type=hidden name=csrf value='{token}'>{hidden}
<label><input type=checkbox checked disabled> Read entries (never Secret ones)</label>
{"<label><input type=checkbox name=write value=1> Add and edit entries (unticked: read only)</label>" if wants_write else ""}
<label class=pp>MCP passphrase<input type=password name=passphrase autocomplete=current-password required></label>
<button type=submit>Allow</button>
</form>""")


def lock_page(lock):
    if lock[0] == "hard":
        return refuse_page("Sign-in is locked after too many wrong passphrases. "
                           "Run admin.py unlock on the server.", 423)
    mins = max(1, int((lock[1] - now()) / 60 + 0.99))
    return refuse_page(f"Sign-in is locked for {mins} more minute(s) after wrong passphrases.", 423)


async def authorize(request):
    if request.method == "GET":
        p = dict(request.query_params)
        ok, bad = await check_authorize(p)
        if bad:
            return bad
        lock = STORE.lock_state()
        if lock:
            return lock_page(lock)
        if not STORE.has_passphrase():
            return refuse_page("No MCP passphrase is set yet (admin.py passphrase).", 503)
        return form(*ok, p)

    # POST: the form
    if LIMITS.over("authorize:" + peer(request), 5, 60):
        return refuse_page("Too many tries; wait a minute.", 429)
    f = dict(await request.form())
    rec = CSRF.pop(f.get("csrf", ""), None)
    if not rec or rec[1] < now():
        return refuse_page("This sign-in page has expired; start again from the app.")
    p = rec[0]
    if any(f.get(k, "") != v for k, v in p.items()):
        return refuse_page("The sign-in form was changed.")
    ok, bad = await check_authorize(p)
    if bad:
        return bad
    client, ru, asked = ok
    lock = STORE.lock_state()
    if lock:
        return lock_page(lock)
    who = f"{client['name']} -> {where_of(ru)} from {peer(request)}"
    if not STORE.check_passphrase(f.get("passphrase", "")):
        locked = STORE.record_failure()
        await JOURNAL.note(f"sign-in FAILED (wrong passphrase): {who}")
        if locked:
            what = "until admin.py unlock" if locked[0] == "hard" else "for 15 minutes"
            await JOURNAL.note(f"sign-in LOCKED {what}")
            await JOURNAL.task(f"MCP sign-in locked {what}",
                               f"Wrong MCP passphrases locked /authorize {what}. Last try: {who}.")
            return lock_page(locked)
        return form(client, ru, asked, p, "Wrong passphrase.")
    scopes = [READ] + ([WRITE] if WRITE in asked and f.get("write") == "1" else []) \
        + ([OFFLINE] if OFFLINE in asked else [])
    await client_entry(client, where_of(ru), scopes)
    code = STORE.add_code(client["client_id"], ru, p["code_challenge"], scopes, p["resource"], CODE_TTL)
    await JOURNAL.note(f"signed in: {who}, scopes {' '.join(scopes)}")
    return back_with(ru, code=code, state=p.get("state", ""))


async def client_entry(client, where, scopes):
    """The app's mcp_client entry (4.5): written at its first sign-in, a
    line appended at each one after; its `done` is the captain's Revoke."""
    stamp = datetime.datetime.now(ZONE).strftime("%Y-%m-%d %H:%M")
    eid = client["entry_id"]
    if eid:
        st, row = await JOURNAL.get(f"/entries/{eid}")
        if st == 200 and not row.get("deleted") and not row.get("done_bool"):
            await JOURNAL.append(eid, f"\nsigned in {stamp} ({' '.join(scopes)})")
            STORE.signed_in(client["client_id"], eid)
            return
    st, ans = await JOURNAL.post("/entries", {
        "kind": "mcp_client", "title": f"{client['name']} ({where})",
        "content": (f"client_id:: {client['client_id']}\nredirect:: {where}\nscopes:: {' '.join(scopes)}\n"
                    f"first signed in {stamp}\n\nMark this entry done (or delete it) to cut this app off.")})
    STORE.signed_in(client["client_id"], ans.get("id") if st == 200 else None)
    if st != 200:
        log.error("mcp_client entry not written (%s)", st)


# ------------------------------------------------------------------ /token, /revoke
def pkce_ok(verifier, challenge):
    if not verifier or not 43 <= len(verifier) <= 128:
        return False
    d = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return hmac.compare_digest(d, challenge)


def token_answer(access, refresh, scopes):
    return JSONResponse({"access_token": access, "token_type": "Bearer", "expires_in": ACCESS_TTL,
                         "refresh_token": refresh, "scope": " ".join(s for s in scopes if s != OFFLINE)},
                        headers={"Cache-Control": "no-store", "Pragma": "no-cache"})


def printable(v, n=200):
    """A value for a log line: cut to n characters, control bytes dropped."""
    return "".join(ch for ch in str(v or "")[:n] if ch.isprintable())


def canonical_resource(r):
    """RFC 8707's resource in the form Claude sends it (its troubleshooting
    page, "Audience mismatch"): lowercase scheme and host, no default port,
    no trailing slash, no fragment. Ours and theirs compared in this form,
    so a byte of spelling cannot refuse a good exchange."""
    u = urllib.parse.urlsplit(r or "")
    host = (u.hostname or "").lower()
    if u.port and not (u.scheme.lower() == "https" and u.port == 443):
        host += ":%d" % u.port
    return urllib.parse.urlunsplit((u.scheme.lower(), host, u.path.rstrip("/"), u.query, ""))


def token_refused(request, grant, client, why, error, desc, status=400):
    """Every /token and /revoke refusal is a line in the unit's log
    (preflight.sh read shows it): the grant, the client's name or the id it
    sent, why, the peer. A refusal was silent until 11-08, when Claude's
    exchange failed after a good sign-in and nothing said which check
    refused it. Never a code, a verifier or a token, not even a prefix:
    those are what the line must not leak."""
    log.warning("token refused: %s; grant=%s client=%s peer=%s", why, printable(grant, 40),
                printable(client), printable(peer(request), 60))
    return oauth_error(error, desc, status)


async def token_form(request):
    """The token request's parameters. RFC 6749 4.1.3 and Anthropic's doc
    ("Token endpoint requirements") say form-urlencoded, and Claude sends
    that; a JSON body is read too, since refusing it would cost a sign-in
    and buy nothing. A public client's client_id is a body parameter (RFC
    6749 2.3.1), but one sent in HTTP Basic with an empty secret is taken
    as well (2.3.1 allows Basic for any client); never both differing."""
    if request.headers.get("content-type", "").split(";")[0].strip().lower() == "application/json":
        try:
            body = await request.json()
            f = {k: str(v) for k, v in body.items() if isinstance(v, (str, int))} if isinstance(body, dict) else {}
        except ValueError:
            f = {}
    else:
        f = dict(await request.form())
    auth = request.headers.get("authorization", "")
    if auth[:6].lower() == "basic ":
        try:
            cid = urllib.parse.unquote(base64.b64decode(auth[6:].strip()).decode().split(":", 1)[0])
        except (ValueError, UnicodeDecodeError):
            cid = ""
        if cid and f.get("client_id") and f["client_id"] != cid:
            f["client_id"] = "\0"  # two ids: no client
        elif cid:
            f["client_id"] = cid
    return f


async def token(request):
    if LIMITS.over("token:" + peer(request), 30, 60):
        return token_refused(request, "", "", "rate limit", "slow_down", "too many token requests", 429)
    f = await token_form(request)
    grant = f.get("grant_type", "")
    cid = f.get("client_id", "")
    client = STORE.client(cid) if cid else None
    who = client["name"] if client else cid

    def no(why, error, desc, status=400):
        return token_refused(request, grant, who, why, error, desc, status)

    if f.get("resource") and canonical_resource(f["resource"]) != canonical_resource(CFG["resource"]):
        return no("resource " + printable(f["resource"]) + " is not ours", "invalid_target",
                  "resource must be " + CFG["resource"])
    if grant == "authorization_code":
        if cid and not client:
            return no("unknown client", "invalid_client", "unknown client", 401)
        st, rec = STORE.take_code(f.get("code", ""))
        if st == "replayed":
            await JOURNAL.note(f"code REPLAYED for {who or 'an app'}: its tokens revoked")
            return no("code replayed (its tokens revoked)", "invalid_grant", "code already used")
        if st != "ok":
            return no("code unknown or expired", "invalid_grant", "code unknown, expired or not this client's")
        # OAuth 2.1 (draft-ietf-oauth-v2-1 4.1.3) leaves client_id out of a
        # public client's request when the code names it: the code's own
        # client then, and a client_id sent must be that one
        if cid and rec["client_id"] != cid:
            return no("code issued to another client", "invalid_grant", "code unknown, expired or not this client's")
        cid = rec["client_id"]
        client = STORE.client(cid)
        if not client:
            return no("the code's client is gone", "invalid_client", "unknown client", 401)
        who = client["name"]
        # RFC 6749 4.1.3 required redirect_uri; OAuth 2.1 (10.2, "Redirect
        # URI Parameter in Token Request") dropped it, PKCE binding the
        # code to the request that asked for it. Sent, it must match (6749's
        # rule kept, 2.1 says so); left out, the verifier below is the bond
        if "redirect_uri" in f and f["redirect_uri"] != rec["redirect_uri"]:
            return no("redirect_uri " + printable(f["redirect_uri"]) + " differs from the authorization's",
                      "invalid_grant", "redirect_uri differs from the authorization's")
        if not pkce_ok(f.get("code_verifier", ""), rec["challenge"]):
            return no("code_verifier does not match" if f.get("code_verifier") else "no code_verifier",
                      "invalid_grant", "code_verifier does not match")
        access, refresh = STORE.issue(cid, rec["scopes"], rec["resource"], rec["family"], ACCESS_TTL, REFRESH_TTL)
        await JOURNAL.note(f"tokens issued to {who}")
        return token_answer(access, refresh, rec["scopes"])
    if grant == "refresh_token":
        if not client:
            return no("unknown client" if cid else "no client_id", "invalid_client", "unknown client", 401)
        value = f.get("refresh_token", "")
        rec = STORE.token(value, "refresh")
        if not rec or rec["client_id"] != cid or rec["expired"]:
            return no("refresh token unknown, expired or another client's", "invalid_grant",
                      "refresh token unknown or expired")
        if rec["used"]:
            STORE.revoke_family(rec["family"])
            await JOURNAL.note(f"refresh token REPLAYED for {who}: the sign-in's tokens revoked")
            return no("refresh token replayed (its sign-in revoked)", "invalid_grant",
                      "refresh token already used; sign in again")
        scopes = rec["scopes"]
        if f.get("scope"):
            want = f["scope"].split()
            if any(s not in scopes for s in want):
                return no("scope " + printable(f["scope"]) + " beyond the sign-in's", "invalid_scope",
                          "more than the sign-in granted")
            scopes = want
        STORE.use_refresh(value)
        access, refresh = STORE.issue(cid, scopes, rec["resource"], rec["family"], ACCESS_TTL, REFRESH_TTL)
        await JOURNAL.note(f"tokens refreshed for {who}")
        return token_answer(access, refresh, scopes)
    return no("grant type not supported", "unsupported_grant_type", "authorization_code or refresh_token")


async def revoke(request):
    if LIMITS.over("token:" + peer(request), 30, 60):
        return token_refused(request, "revoke", "", "rate limit", "slow_down", "too many requests", 429)
    f = await token_form(request)
    kind = STORE.revoke_value(f.get("token", ""))
    if kind:
        await JOURNAL.note(f"{kind} token revoked by its app")
    else:
        # RFC 7009 2.2: an unknown token is still a 200; the line says so
        log.warning("revoke: no such token (answered 200); client=%s peer=%s",
                    printable(f.get("client_id")), printable(peer(request), 60))
    return Response(status_code=200, headers={"Cache-Control": "no-store"})


async def css(request):
    return FileResponse(HERE / "authorize.css", media_type="text/css",
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "max-age=3600"})


# ------------------------------------------------------------------ revocation by the captain (4.5)
async def sync_clients():
    """Every client whose mcp_client entry is done, deleted or gone loses
    every token (fail-closed: un-ticking it later restores nothing)."""
    st, rows = await JOURNAL.get("/entries", {"kind": "mcp_client", "deleted": "all", "limit": 1000,
                                              "content": 0})
    if st != 200 or not isinstance(rows, list):
        log.warning("mcp_client entries unreadable (%s): no client cut off this round", st)
        return
    live = {r["id"] for r in rows if not r.get("deleted") and not r.get("done_bool")}
    for c in STORE.clients():
        if c["entry_id"] and c["entry_id"] not in live:
            STORE.cut_off(c["client_id"])
            await JOURNAL.note(f"{c['name']} cut off (its mcp_client entry #{c['entry_id']} done or deleted)")
    # admin.py mint's lines and card: it holds no journal login, so the
    # service writes them; a minted token with no card yet gets one, which
    # is its Revoke (a card revoked above has no live token left, and gets
    # none again until the next mint)
    for line in STORE.take_notes():
        await JOURNAL.note(line)
    for c in STORE.clients():
        if c["kind"] == "admin" and not c["entry_id"] and STORE.live_tokens(c["client_id"]):
            await client_entry(c, "a terminal, admin.py mint", [READ])
    STORE.drop_unused_registrations()
    STORE.sweep()
    LIMITS.prune()
    for k in [k for k, v in CSRF.items() if v[1] < now()]:
        CSRF.pop(k, None)


async def sync_loop():
    while True:
        try:
            await sync_clients()
        except Exception:  # noqa: BLE001 - the next round tries again
            log.exception("client sync")
        await asyncio.sleep(float(CFG["client_sync_seconds"]))


# ------------------------------------------------------------------ the tools (6.1, 6.2)
CALLER = contextvars.ContextVar("caller", default=None)

mcp = MCPServer(
    name="lcars-journal",
    instructions=("The captain's LCARS journal: entries of many kinds (journal, task, sleep, ...). "
                  "list_entries searches and lists; get_entry reads one whole. Secret entries are "
                  "never visible here."),
    warn_on_duplicate_tools=True,
)
RO = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)


def need(scope):
    who = CALLER.get()
    if not who or scope not in who["scopes"]:
        raise ToolError(f"insufficient_scope: this tool needs {scope}")


def fits(obj):
    if len(json.dumps(obj, ensure_ascii=False).encode()) > MAX_ANSWER:
        raise ToolError("the answer is over 512 KB; ask for fewer rows or without content")
    return obj


async def api(path, params=None):
    st, ans = await JOURNAL.get(path, params)
    if st == 404:
        raise ToolError("not found")
    if st != 200:
        msg = ans.get("error") if isinstance(ans, dict) else str(ans)[:200]
        raise ToolError(f"the journal answered {st}: {msg}")
    return ans


@mcp.tool(annotations=RO)
async def list_entries(kind: str | None = None, tag: str | None = None, q: str | None = None,
                       since: str | None = None, until: str | None = None, date: str | None = None,
                       done: bool | None = None, deleted: bool = False, order: str | None = None,
                       limit: int = 20, offset: int = 0, content: bool = False) -> dict[str, Any]:
    """List or search journal entries, newest first by default.

    kind: one kind (see list_kinds). tag: one tag. q: words to search for.
    since/until: created on or after / before, 'YYYY-MM-DD' or 'YYYY-MM-DD HH:MM:SS' (UTC).
    date: entries of one day 'YYYY-MM-DD'. done: tasks done or not. deleted: the
    soft-deleted ones instead. order: id, created, modified, title, kind, start or end.
    limit: up to 100 without content, 25 with. content: include each entry's text,
    cut to 4000 characters (content_truncated, content_length say so); get_entry reads it all.
    """
    need(READ)
    cap = 25 if content else 100
    if not 1 <= limit <= cap:
        raise ToolError(f"limit must be 1 to {cap}{' with content' if content else ''}")
    if offset < 0:
        raise ToolError("offset must be 0 or more")
    p = {"limit": limit, "offset": offset, "content": 1 if content else 0, "report_body": 0,
         "deleted": 1 if deleted else 0}
    for k, v in (("kind", kind), ("tag", tag), ("q", q), ("since", since), ("until", until),
                 ("date", date), ("order", order)):
        if v:
            p[k] = v
    if done is not None:
        p["done"] = 1 if done else 0
    rows = await api("/entries", p)
    out = []
    for r in rows:
        r = dict(r)
        c = r.get("content")
        if content and isinstance(c, str) and len(c) > 4000:
            r["content"] = c[:4000]
            r["content_truncated"] = True
            r["content_length"] = len(c)
        out.append(r)
    return fits({"entries": out, "count": len(out), "offset": offset,
                 "more": len(out) == limit})


@mcp.tool(annotations=RO)
async def get_entry(id: int, offset: int = 0) -> dict[str, Any]:
    """Read one entry by its id: every field, and its content from `offset`
    (up to 100 000 characters a call; content_more says to read on)."""
    need(READ)
    if id < 1 or offset < 0:
        raise ToolError("id is 1 or more, offset 0 or more")
    r = dict(await api(f"/entries/{id}"))
    c = r.get("content") or ""
    r["content"] = c[offset:offset + 100000]
    r["content_offset"] = offset
    r["content_length"] = len(c)
    r["content_more"] = offset + 100000 < len(c)
    return fits(r)


@mcp.tool(annotations=RO)
async def list_kinds() -> dict[str, Any]:
    """The kinds of entry in the journal, with how many of each and the newest."""
    need(READ)
    return fits({"kinds": await api("/kinds")})


@mcp.tool(annotations=RO)
async def stats(kind: str | None = None) -> dict[str, Any]:
    """Totals over the journal, or over one kind."""
    need(READ)
    return fits(await api("/stats", {"kind": kind} if kind else None))


@mcp.tool(annotations=RO)
async def list_tags() -> dict[str, Any]:
    """The tags used on entries, with their counts."""
    need(READ)
    return fits({"tags": await api("/tags")})


# ------------------------------------------------------------------ the app
async def not_found(request, exc=None):
    return PlainTextResponse("Not Found", status_code=404)


def unauthorized(error=None, status=401):
    meta = CFG["issuer"] + "/.well-known/oauth-protected-resource/mcp"
    h = f'Bearer resource_metadata="{meta}", scope="{" ".join(SCOPES)}"'
    if error:
        h += f', error="{error}"'
    return JSONResponse({"error": error or "unauthorized"}, status_code=status,
                        headers={"WWW-Authenticate": h})


class Gate:
    """The outer ASGI layer: bodies over 256 KB refused, /mcp behind a
    bearer token (its resource compared on every request: a token for
    another resource is a 401), the token's rate limit, and the caller
    put where the tools read it."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict((k.decode().lower(), v.decode("latin-1")) for k, v in scope.get("headers", []))
        cl = headers.get("content-length")
        if cl and (not cl.isdigit() or int(cl) > MAX_BODY):
            return await PlainTextResponse("Payload Too Large", 413)(scope, receive, send)
        receive = capped(receive)
        path = scope.get("path", "")
        if path == "/mcp" or path.startswith("/mcp/"):
            auth = headers.get("authorization", "")
            value = auth[7:].strip() if auth[:7].lower() == "bearer " else ""
            rec = STORE.token(value, "access") if value else None
            if not rec or rec["expired"] or rec["resource"] != CFG["resource"] or not STORE.client(rec["client_id"]):
                resp = unauthorized("invalid_token" if value else None)
                return await resp(scope, receive, send)
            if READ not in rec["scopes"]:
                return await unauthorized("insufficient_scope", 403)(scope, receive, send)
            if LIMITS.over("mcp:" + value[:16], 120, 60):
                return await JSONResponse({"error": "rate_limited"}, 429)(scope, receive, send)
            tok = CALLER.set(rec)
            try:
                return await self.app(scope, receive, send)
            finally:
                CALLER.reset(tok)
        return await self.app(scope, receive, send)


class BodyTooLarge(Exception):
    pass


def capped(receive):
    seen = [0]

    async def inner():
        msg = await receive()
        if msg["type"] == "http.request":
            seen[0] += len(msg.get("body", b""))
            if seen[0] > MAX_BODY:
                raise BodyTooLarge()
        return msg
    return inner


def transport_security(issuer):
    """The SDK's Host and Origin checks. Host is compared exactly, and
    tailscaled's Funnel proxy passes the client's Host on unchanged
    (ipn/ipnlocal/serve.go: r.Out.Host = r.In.Host). The door is on 443 of
    its own node since slice 5 (claude.ai reaches remote servers on 443
    only), so the issuer has no port and a client sends the bare name;
    "<name>:443", which a client may also send for the default port, is let
    through too. An issuer with a port (the shape still allows one) keeps
    it, the netloc exact. test/mcp.py holds it against the box's config."""
    iss = urllib.parse.urlsplit(issuer)
    hosts = [iss.netloc]
    if iss.port is None and iss.scheme == "https":
        hosts.append(iss.netloc + ":443")
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=hosts + ["127.0.0.1:*", "localhost:*"],
        allowed_origins=[f"{iss.scheme}://{iss.netloc}", "https://claude.ai", "https://chatgpt.com"])


async def egress_probe(hosts=None, port=443):
    """Once at start: can this unit reach a CIMD host? A name looked up and
    a TCP connection to its 443 opened and closed, nothing sent - from
    inside the unit's own fence (IPAddressAllow, lcars-mcp.nft: DNS only to
    100.100.100.100, out only to 443), which no shell outside its cgroup
    can test. One log line per host, read by scripts/mcp/preflight.sh."""
    loop = asyncio.get_running_loop()
    for host in CFG["cimd_hosts"] if hosts is None else hosts:
        try:
            infos = await asyncio.wait_for(loop.getaddrinfo(host, port, type=socket.SOCK_STREAM), 5)
            _, w = await asyncio.wait_for(asyncio.open_connection(host, port), 5)
            w.close()
            log.info("egress check: %s resolves (%d addresses) and %d connects", host, len(infos), port)
        except Exception as e:  # noqa: BLE001 - said, never fatal: a sign-in by DCR needs no fetch
            log.warning("egress check: %s FAILED (%s: %s)", host, type(e).__name__, e)


def build_app():
    security = transport_security(CFG["issuer"])
    for path, fn, methods in (("/.well-known/oauth-protected-resource", well_known_prm, ["GET"]),
                              ("/.well-known/oauth-protected-resource/mcp", well_known_prm, ["GET"]),
                              ("/.well-known/oauth-authorization-server", well_known_as, ["GET"]),
                              ("/authorize", authorize, ["GET", "POST"]),
                              ("/token", token, ["POST"]),
                              ("/register", register, ["POST"]),
                              ("/revoke", revoke, ["POST"]),
                              ("/static/authorize.css", css, ["GET"])):
        mcp.custom_route(path, methods=methods, include_in_schema=False)(fn)
    app = mcp.streamable_http_app(json_response=True, stateless_http=True, transport_security=security,
                                  max_request_body_size=MAX_BODY)
    app.add_exception_handler(404, not_found)
    app.add_exception_handler(405, not_found)
    inner_lifespan = app.router.lifespan_context

    @contextlib.asynccontextmanager
    async def lifespan(a):
        global JOURNAL
        JOURNAL = Journal()
        task = asyncio.create_task(sync_loop())
        # not on a test's config: its CIMD host is a stand-in on loopback
        probe = None if CFG["test_cimd_http"] else asyncio.create_task(egress_probe())
        async with inner_lifespan(a) as st:
            yield st
        task.cancel()
        if probe:
            probe.cancel()
        await JOURNAL.http.aclose()

    app.router.lifespan_context = lifespan
    return Gate(app)


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    # its INFO line is every request's URL: a model's search words in q=
    for name in ("httpx2", "httpx", "httpcore", "mcp"):
        logging.getLogger(name).setLevel(logging.WARNING)
    if not all(LOGIN):
        sys.exit("lcars-mcp: LCARS_MCP_USER and LCARS_MCP_PASS must be set (its own env file)")
    if CFG["test_cimd_http"]:
        log.warning("test_cimd_http is on: client metadata over plain http (a test's config only)")
    if not STORE.has_passphrase():
        log.warning("no MCP passphrase yet: sign-in refused until admin.py passphrase")
    uvicorn.run(build_app(), host=CFG["listen_host"], port=int(CFG["listen_port"]), log_level="warning",
                server_header=False, proxy_headers=False, access_log=False)


if __name__ == "__main__":
    main()
