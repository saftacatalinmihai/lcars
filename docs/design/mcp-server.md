# An MCP server: the journal from ChatGPT and Claude.ai

Status: **designed and ticked** (2026-11-07, Hoshi Sato, on Number One's
order; the captain's ticks 2026-11-08: the shape, the root install, reads a
week before writes, the passphrase first, the steward's kinds, and the
sidecar in Python on the official SDK). **Slice 1 deployed** (0.385.3): the
`mcp` login and the classified filter in C (`McpAllowed` in
`lcars_logins.h`, `ConnHidesClassified` in `lcars_http.h`), proven by
`test/logins.py` and `test/classified.py`. **Slice 2 built** (2026-11-08,
not installed): `scripts/mcp/`, the sidecar with OAuth and the five read
tools, proven by `test/mcp.py` on loopback (section 10); deployed 0.386.0.
**Installed by the captain 2026-11-08** (section 11): loopback only,
nothing exposed. **Slice 4 built** (2026-11-08): Connected apps in the console, the
manual's page 14, `scripts/mcp/preflight.sh` and the door's order (section
7, "Opening the door"); the Funnel command is the captain's, not yet run.

The order: a secure MCP server that AI chat apps running in their vendors'
clouds (ChatGPT, Claude.ai) can reach, to view the captain's entries and add
or edit them, the way `lcars-cli` does. It opens the journal to the public
internet, so this note is first of all about the gate.

## 0. What the captain gets, in plain words

- **Claude (Pro or Max, web, desktop, phone)**: add it as a custom
  connector by URL; sign in once with the MCP passphrase; then Claude can
  list, search and read entries, and create, append to, edit, delete and
  restore them. Claude asks before each tool use unless he allows it.
- **ChatGPT Plus or Pro**: **read only.** OpenAI's help article on custom
  MCP servers says full MCP (write and modify actions) is "only available to
  Business and Enterprise/Edu users"; Pro "can connect custom MCP servers
  with read/fetch permissions". (The article refused our fetch with a 403;
  this is its text as the search index quotes it. A staff post on OpenAI's
  forum from about October says the developer-mode requirement was lifted,
  so the line may be moving: slice 4 tries it on his account and the note
  is corrected then.) So from ChatGPT: list, search, get, kinds, stats.
  Writes appear only on a Business, Enterprise or Edu workspace, and even
  there ChatGPT asks for a confirmation on every tool not marked read-only.
- **Never, from either**: a Secret entry (not its title, its text, nor
  that it exists), Number One's, the crew's or the steward's entries, a
  `settings` entry, the frozen imports, uploads, the chat, CalDAV, the
  engineers, money-spending routes (`/say`, `/ask`, `/quick`, `/titler`).
- **Every write is logged** in an `mcp_log` entry he can read in the
  console, with the old values for Undo; every connected app is an
  `mcp_client` entry he can revoke by marking it done.

## 1. The shape, in one picture

```
 ChatGPT / Claude.ai (vendor cloud)          the captain's browser (sign-in)
            |  HTTPS, TLS ends on the box          |
            v                                       v
  Tailscale Funnel relay (TCP only, sees SNI and IPs, never the bytes)
            |
  tailscaled-mcp (node lcars-mcp, userspace)  :443  Funnel ON    ->  127.0.0.1:8090  lcars-mcp
  tailscaled     (node debian, the console's) :443  tailnet only ->  127.0.0.1:8080  lcars (unchanged)

  lcars-mcp (Python sidecar, its own system user)
     /mcp, /.well-known/oauth-*, /authorize, /token, /register, /revoke
     everything else: 404
            |  Basic auth, the "mcp" limited login, loopback only
            v
  lcars  127.0.0.1:8081   the strict port (LCARS_STRICT_PORT): no loopback
                          exemption; McpAllowed(): an allowlist of reads,
                          the steward's guarded writes, no Secret rows
```

Two gates, and the second is the one that counts: whatever the sidecar is
told, by a model, a prompt injected through an entry's text, or a bug, the
C server decides what the `mcp` login may read and write. The sidecar's own
checks are a first line and good error messages, never the guarantee.

## 2. Where it runs — recommendation: (a), the Python sidecar

**(a) `scripts/mcp/` on the official `mcp` SDK, a sidecar on
127.0.0.1:8090, talking to the API over loopback.** Recommended: the OAuth
authorization server is most of the work, the SDK already has it
(`mcp.server.auth`: an `OAuthAuthorizationServerProvider` to implement and
the routes for `/authorize`, `/token`, `/register`, `/revoke` and the
metadata; `TokenVerifier`, `AuthSettings` with `resource_server_url` and
`validate_token_resource=True` for the audience check), and a crash or a
parser bug on internet traffic takes down the sidecar, not the journal.

- Cost: one process, **73 MB resident at idle, 107 MB at its peak**
  under `test/mcp.py` (measured in slice 2: the peak is scrypt's 32 MB per
  passphrase check), capped by `MemoryMax=200M` in the unit. The box has 8 GB with swap at 66% tonight: 120 MB is ~1.5% of
  RAM, worth it for isolation, but it is a standing cost, and the captain
  should know it is one more resident process.
- Disk: a venv of 56 MB (measured). Not under `~/.cache` (the housekeeping reaps
  there) and not in the checkout: `/opt/lcars-mcp/venv`, owned by root,
  read-only to the service (section 7).
- Supply chain: `pip install --require-hashes -r scripts/mcp/requirements.lock`
  with versions pinned; a bump is a reviewed commit. The install is the
  captain's tick (Q2).
- Whether the SDK's AS side reads a Client ID Metadata Document: **it
  does not** (mcp 2.3.0, checked in slice 2: `create_auth_routes` reads no
  CIMD, advertises only `client_secret_post`/`_basic`, and has no place for
  the passphrase or the allowlists). So the OAuth routes are ours
  (section 10), and the SDK serves the MCP protocol only.

**(b) a `/mcp` route in the C server.** Not recommended. Streamable HTTP is
JSON-RPC over POST and would be ~400 lines; but the authorization server
needs HTML sign-in pages, form parsing, scrypt for the passphrase, token
storage, and an outbound HTTPS client for CIMD (the server links no libcurl;
only the CLI does). It would put the journal's own process behind the
public port: an arena overflow aborts by design (CLAUDE.md), which from the
internet is a denial of service of the whole journal, the console included.
Its one advantage is memory (~0 MB more).

## 3. The login against the API — recommendation: a limited login "mcp"

A login of its own, `LCARS_MCP_USER`/`LCARS_MCP_PASS` (owner `mcp`), added
to `g_limited_logins` in `lcars_http.h` the way the steward was, with a rule
of its own in `lcars_logins.h`, `McpAllowed`. **The sidecar never holds the
captain's Basic credentials**: its unit has no `~/.env`; its environment
file holds only the two `LCARS_MCP_*` lines (section 7).

The C change (slice 1), all of it restrictive:

1. `LimitedLogin.steward` (a bool) becomes a rule, `LIMITED_OWN`,
   `LIMITED_STEWARD`, `LIMITED_MCP`; `g_login_mcp` is
   `{"The MCP server", "LCARS_MCP_USER", "LCARS_MCP_PASS", "mcp", LIMITED_MCP}`.
   Its kinds `mcp_*` (and `task_mcp*`) become another login's kinds, so the
   steward, Number One and the crew cannot write them either.
2. **Reads are an allowlist**, not the other limited logins' "GET anything
   but ...": `GET /health`, `/entries`, `/entries/<id>`, `/kinds`, `/stats`,
   `/tags`, `/zone`. Everything else 403: `/dump`, `/media/`, `/reports`,
   `/chat*`, `/metrics`, `/features`, `/vault`, `/kinds/roles`, the engineer
   routes, CalDAV. No `POST /chat`, `/ask` or `/embed` (they run claude or
   the embedder on the captain's bill).
3. **Writes**: the steward's rule, narrowed. On a kind of the captain's
   (`StewardMayWriteKind`: never another login's, a `settings` entry, the
   `imported` role's kinds, `social_post`, `crew_instruction`):
   `POST /entries` (no `deleted`, no `classification`), `POST
   /entries/<id>/append`, `POST /entries/<id>/title`, `PATCH /entries/<id>`
   with `if_modified` (`deleted` only as 0, the restore), `DELETE
   /entries/<id>` with `if_modified` (soft). 412 when the row moved, 409 when
   deleted. No `PUT`, no `/end` (PATCH covers it), no uploads, no CalDAV.
   On its own kinds `mcp_*`: `POST /entries` and `append` only, for
   `mcp_log` and `mcp_client` (section 4.5); the captain's page edits those.
4. **No Secret row, in any answer** (section 5).

`test/logins.py` gets the `mcp` login's table, row by row, and
`test/classified.py` its Secret checks. No schema change, no migration.

## 4. OAuth for one user

### 4.1 The flow

The captain is the only account. The sidecar is both the resource server
(`/mcp`) and the authorization server (one issuer,
`https://lcars-mcp.your-tailnet.ts.net`, no port: section 7), as the spec allows.

- **Metadata.** `/.well-known/oauth-protected-resource/mcp` and the root
  form (RFC 9728): `resource` = `https://lcars-mcp.your-tailnet.ts.net/mcp`
  exactly (Claude compares it with the URL he types), `authorization_servers`
  = [the issuer], `scopes_supported` = `journal.read journal.write`.
  `/.well-known/oauth-authorization-server` (RFC 8414):
  `code_challenge_methods_supported: ["S256"]`,
  `client_id_metadata_document_supported: true`,
  `token_endpoint_auth_methods_supported: ["none"]` (both needed for Claude
  to choose CIMD), a `registration_endpoint` (DCR, Claude's fallback and
  ChatGPT's other option), `grant_types_supported: authorization_code
  refresh_token`, `scopes_supported` adding `offline_access` (Claude then
  asks for a refresh token).
- **401 first.** `/mcp` without a valid token answers `401` with
  `WWW-Authenticate: Bearer resource_metadata="…/.well-known/oauth-protected-resource/mcp", scope="journal.read journal.write"`
  (Claude requires the 401; it ignores the header on a 200).
- **Authorize.** `GET /authorize` requires `response_type=code`,
  `code_challenge` with `S256` (plain refused), `state`, `resource` equal to
  the canonical URI, a `redirect_uri` exactly one registered for the client.
  The page (no script, no third-party anything, `Content-Security-Policy:
  default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors
  'none'`) shows the client's name, **the redirect host in large type**, the
  scopes as two checkboxes (read always; write unticked by default), and a
  passphrase field. A POST with the right passphrase and a CSRF token tied
  to that page issues a code.
- **Code.** 256 random bits, single use, 60 s, bound to the client id, the
  redirect URI, the challenge, the scopes and the resource. A second use
  revokes everything issued from the first (RFC 9700's advice).
- **Tokens.** Opaque, 256 random bits (`secrets.token_urlsafe(32)`), not
  JWTs: the issuer and the verifier are one process, so a lookup is all a
  check needs and a revoked token dies at once. Access token **1 hour**;
  refresh token **30 days**, **rotated on every use** (the spec's MUST for
  public clients), the whole family revoked if an old one is replayed. The
  audience (`resource`) is stored with each token and compared on every
  request: a token for another resource is a 401.

### 4.2 The passphrase, brute force, the log

- A passphrase of its own, **not** the Basic password, 20 characters or
  more, set on the box by `scripts/mcp/admin.py passphrase` (read from the
  tty, never an argument), stored as **scrypt** (`hashlib.scrypt`, n=2^15,
  r=8, p=1, a 16-byte salt).
- **Lockout**: 5 wrong passphrases in 15 minutes lock `/authorize` for 15
  minutes for everyone (one user: a per-IP lock only helps an attacker with
  many IPs); 20 in a day lock it until the captain runs `admin.py unlock`.
  A lock writes an `mcp_log` line and raises a `task_mcp` reminder, so he
  hears of it.
- **Logged**, in the sidecar's journal (systemd) and as an `mcp_log` line:
  every sign-in, good or bad (time, client name, redirect host, the
  forwarded IP if tailscaled gives one), every token issued or refreshed,
  every revocation. Never a token, a code or the passphrase.
- A second factor is Q4: the captain's approval in the console, over the
  tailnet, instead of or beside the passphrase.

### 4.3 Clients: CIMD and DCR, both accepted, both allowlisted

- **CIMD**: a `client_id` that is an `https://` URL is fetched (5 s
  timeout, 16 KB cap, no redirects, cached by its headers, at most 24 h) and
  checked: valid JSON, its `client_id` equal to the URL exactly,
  `redirect_uris` present. **Only from allowlisted hosts** (`claude.ai`,
  `chatgpt.com`, `openai.com`, editable in the config file): the fetch is
  never to an address the internet chose, which closes the SSRF the spec
  warns of.
- **DCR** (`POST /register`, JSON): accepted only when every
  `redirect_uris` entry is on the redirect allowlist, at most 10
  registrations a day; a registration with no sign-in in 24 h is dropped.
- **The redirect allowlist**: `https://claude.ai/api/mcp/auth_callback` and
  ChatGPT's connector callback (to read off its first request in slice 2,
  then pinned).
- **Loopback redirects (slice 6, 11-08), for public clients**: `http://`
  to `127.0.0.1`, `[::1]` or `localhost`, any port, a path; no user, no
  fragment, not https, not port 0, no other address or name (`127.0.0.2`,
  `localhost.evil.example`). Accepted at `/register` beside the allowlist,
  and at `/authorize` when the client declared one with the same host and
  path, **the port ignored** (RFC 8252 7.3: the app binds the port it has
  free at the sign-in). `loopback_redirects: false` in the config turns it
  off. The exchange still names the authorization's exact URI or none.
  Why now: the captain wants to prove the door from a laptop with no app of
  Anthropic's in the path, and Anthropic's connector doc says "the hosted
  Claude apps use one fixed callback URL and Claude Code uses a loopback
  redirect. Your authorization server must accept both".
  What each client sends, read from its source or run against a scratch
  sidecar on 11-08:
  - **Claude Code** (2.1.318, its bundle): the redirect is
    `` `http://localhost:${port}/callback` `` (`Cst`), and with
    `client_id_metadata_document_supported` it signs in by its CIMD,
    `https://claude.ai/oauth/claude-code-client-metadata`, whose
    `redirect_uris` are the portless `http://localhost/callback` and
    `http://127.0.0.1/callback` - so the port-ignored match is what lets it in.
  - **MCP Inspector** (inspector-client 1.0.3): DCR with
    `window.location.origin + "/oauth/callback"` and `.../oauth/callback/debug`,
    the origin `http://localhost:6274`.
  - **The mcp SDK's client** (2.3.0, run through the whole flow): DCR with
    the app's own `redirect_uris` (`http://127.0.0.1:48123/callback` in the
    check), `application_type: native`, then `/authorize` with `prompt=consent`
    and a `/token` carrying `redirect_uri`, `client_id`, the verifier and the
    resource.
  **localhost by name is taken**, though RFC 8252 8.3 prefers the IP
  literals: Claude Code and Inspector both send it, and a browser resolves
  `localhost` to loopback itself (RFC 6761 6.3, the URL standard's
  "potentially trustworthy" origins), so the code still lands on the
  computer that asked. **`[::1]` is taken** as 8252 7.3 names it. What
  guards it is unchanged: a code is useless without the passphrase (and its
  lockout), the page names the return place in large type as **this
  computer (127.0.0.1)** (or localhost, or [::1]), never a bare address
  that reads as somewhere else, the day's ten registrations (refused ones
  counted) and the 24 h drop of an unused one, and one card per client
  with Revoke. A loopback code can be caught by any program on that
  computer listening on the port; PKCE keeps it useless to one that did not
  start the sign-in.
- **No static bearer header for Claude.** Claude's `static_headers` is a
  beta for a limited set of organizations, entered by an organization
  Owner; on Pro or Max it is likely not offered at all, and a credential
  that never expires on a public port is the weakest thing we could add.
  Recommended: OAuth only (Q5).

### 4.4 Where the tokens live — a file, hashed (the one exception)

`/var/lib/lcars-mcp/auth.sqlite`, mode 0600, the service user's alone: the
passphrase's scrypt hash, the lock state, the registered clients, and each
code and token as **SHA-256** of its value (the values are 256 random bits,
so a fast hash is enough; scrypt is for the guessable passphrase), with its
client, scopes, resource, family and expiry.

Why not journal entries, against the "state lives in the journal" rule, as
the vault is (confidential-entries.md 1): a hash of the passphrase is an
offline guessing target, and every limited login reads the journal;
refreshes rotate a row every hour, which would churn `last_modified`, the
mirror and the backups; and the journal is the thing this gate protects, so
the gate's keys should not be writable through it. The trade-off: the
captain cannot see or edit the file from the console. What he should see is
in the journal (4.5).

### 4.5 What the captain sees, and revocation

- **`mcp_client`**, one entry per connected app, written by the sidecar
  with the `mcp` login: title `Claude (claude.ai)`, the client id, the
  redirect host, the scopes, first and last use. Its state is the entry's
  `done`: **the captain marks it done (or deletes it) to cut that client
  off.** The sidecar reads the `mcp_client` entries at most every 30 s and
  on each sign-in; a client whose entry is done, deleted or missing has all
  its tokens deleted from the file. That is fail-closed: un-ticking it later
  restores nothing, the app must sign in again with the passphrase.
- **`mcp_log`**, one entry per day (`MCP log 2026-11-07`), a line appended
  per event: sign-ins, token issues, lockouts, revocations, and every write
  (section 6.3).
- The console (slice 4) gets a "Connected apps" list over the `mcp_client`
  entries with Revoke (the main login's PATCH, done=1), a palette row, and
  the voice order "computer, show connected apps" / "revoke <name>". No new
  route: it is the page reading and writing entries.
- `admin.py revoke-all` on the box empties the token table, for when he
  cannot reach the console.

## 5. Secret entries: never returned, never searchable, never writable

Today a limited login already gets a Secret row as a placeholder: title and
text are empty in the row itself (the envelope is in `sealed`) and
`AppendEntryJSONAs` gives `sealed` to the main login only. So through any
limited login an MCP client could never read a Secret entry's title or
text. It could still see that one exists, its kind and its dates ("therapy,
Tuesday 15:00", the leak confidential-entries.md 3 names). For the `mcp`
login the server goes further, **in C, never in the sidecar**:

- `BuildEntryFilter` adds `ifnull(classification, 0) = 0` when
  `g_conn_login` is the `mcp` login: Secret rows (and Confidential, should
  level 1 be built) are absent from `GET /entries`, every filter and `q=`
  included.
- `GET /entries/<id>` of a classified row: **404**, the same as a missing
  one, so an id walk learns nothing.
- `GET /kinds` and `GET /stats` count only unclassified rows for it (else a
  kind used only by Secret entries would show in the list).
- Every write path's row check (`LimitedRowKind`, extended to read the
  classification) refuses a classified row with the same 404; a create or a
  PATCH naming `classification` or `sealed` is 403 (already so for every
  limited login on create; made explicit for PATCH).

Proven in `test/classified.py`: a Secret row through the `mcp` login, by
list, search, id, kinds, stats, and each write, never seen and never
changed.

## 6. The tools

Each tool calls the API as the `mcp` login, so section 3 holds whatever
arguments arrive. Read tools carry `readOnlyHint: true` (ChatGPT then asks
no confirmation; Plus and Pro see only these); `delete_entry` carries
`destructiveHint: true`. The write tools are offered only to a token with
`journal.write`; a call without it is a 403 `insufficient_scope`.

### 6.1 The caps

`/entries` builds its answer in the connection's 1 MB arena and refuses
`limit` over 1000; a model's context is the tighter cap anyway. So:
`list_entries` defaults to 20 rows and allows 100 without content, 25 with,
each content cut to 4000 characters with `content_truncated: true` and the
full length; `get_entry` returns up to 100 000 characters of content with an
`offset` to read on. Every answer is checked under 512 KB before it is sent.
A report entry's body is its first line in lists (`report_body=0`), whole
by id.

### 6.2 Read

| tool | reads | route | guards |
|---|---|---|---|
| `list_entries` | entries by `kind`, `tag`, `q` (text), `since`/`until`, `date`, `done`, `deleted` (0 or 1), `order`, `limit`/`offset`, `content` | `GET /entries?...` | C: the allowlist, no classified row; the caps above |
| `get_entry` | one entry, all fields, content by window | `GET /entries/<id>` | C: 404 for classified; an `mcp_*`/crew kind is readable (they are not secret) |
| `list_kinds` | the kinds with counts and newest | `GET /kinds` | C: unclassified counts |
| `stats` | totals | `GET /stats` | same |
| `list_tags` | the tags | `GET /tags` | — |

### 6.3 Write (Claude; ChatGPT on a Business, Enterprise or Edu workspace)

| tool | writes | route | guards |
|---|---|---|---|
| `create_entry` | kind, title, content, tags, start/end, done | `POST /entries` | C: a kind of the captain's, no `deleted`/`classification`/`sealed`; the sidecar: the kind given or the default, refusing `mcp_*` by name |
| `append_to_entry` | text at the end | `POST /entries/<id>/append` with `if_modified` | C: captain's kind, unclassified, 412 if moved |
| `update_entry` | title, content, done, kind, tags, start/end | `PATCH /entries/<id>` with `if_modified` (required by the tool's schema) | C: captain's kind before and after, 412/409, unclassified |
| `delete_entry` | soft delete | `DELETE /entries/<id>` with `if_modified` | C: same; no hard delete exists |
| `restore_entry` | `deleted: 0` | `PATCH` with `if_modified` | C: same, 409 if live |

The `if_modified` the tools require is the `last_modified_at_utc` the model
read with `get_entry`: an edit of a row the captain changed since is refused
(412), and the tool's error says to read it again. That also blunts a
prompt injection that asks for an edit of an entry the model has not read.

Every write is logged before its answer goes back: a line appended to the
day's `mcp_log`, `14:02 Claude update #1234 "Title" title: "old" -> "new";
content: 812 -> 940 chars (was 2026-11-07 11:58:03)`, the old values of
short fields in full and of content up to 2 KB (longer: its length and
stamp), so the captain can undo by hand, or the steward on his word. A
write whose log line cannot be written is still answered, and the failure
goes in the sidecar's log and a `task_mcp` reminder (never a silent write).
Writes are rate-limited to 60 an hour per client.

## 7. Exposure

**Funnel is per port, not per path.** Tailscale's `ServeConfig` keys
`AllowFunnel` by `host:port` (ipn/serve.go: "the set of SNI:port values for
which funnel traffic is allowed"), and every mount under that port shares
it. So `tailscale funnel --set-path /mcp` on port 443 would put **the
whole of 443, the console at `/` included, on the internet**. Not that.

Slice 4 gave the MCP server a port of its own on the console's node,
**8443**, and 443 stayed tailnet only. **Claude refuses it**: on 11-08 the
captain's "Add custom connector" with `https://debian.your-tailnet.ts.net:8443/mcp`
said "Couldn't reach this address", the sign-in never started, though the
door answered right from Funnel's own ingress (`curl --resolve` to the
public addresses: the 401 and its `WWW-Authenticate`, both metadata
documents, `/ui/` 404, and 443 refused). Anthropic's answer to the same
picture (anthropics/claude-ai-mcp #1155, 10-18, a collaborator): "claude.ai
connects to remote MCP servers and their authorization servers on the
standard HTTPS port, 443 ... Please put both behind 443 ... and update the
resource and issuer URLs in your metadata to drop the port." #1196 (port
6969) is the same.

So the door is **443 of a node of its own** (slice 5, below): the URL the
captain types into the apps is `https://lcars-mcp.your-tailnet.ts.net/mcp`,
and the console keeps debian's 443, tailnet only, untouched. Funnel still
keys by `host:port`, and the host is now another node's name: nothing of
the console's is on that key.

The commands (the captain's; "Opening the door" below is the order, with
`scripts/mcp/preflight.sh`'s checks before and after; the door's node is
driven through its own socket):

```sh
D=/run/tailscale-mcp/tailscaled.sock
sudo tailscale --socket=$D funnel --bg --https=443 http://127.0.0.1:8090
sudo tailscale --socket=$D funnel status        # lcars-mcp :443 (Funnel on) -> 8090
tailscale serve status                          # debian: :443 / -> 127.0.0.1:8080, tailnet only
# from a phone off the tailnet:
curl -si https://lcars-mcp.your-tailnet.ts.net/mcp | head -3     # 401, WWW-Authenticate: Bearer ...
curl -si https://lcars-mcp.your-tailnet.ts.net/ui/              # 404 from the sidecar
curl -si https://debian.your-tailnet.ts.net/health              # no connection
# off again:
sudo tailscale --socket=$D funnel --https=443 off
# slice 4's door, once the new one works:
sudo tailscale funnel --https=8443 off
```

Funnel needs HTTPS and the `funnel` node attribute in the tailnet policy
(admin console) **on the new node**, and 443 among its Funnel ports (the
default). The attribute is per node: control sends it in each node's own
`CapMap`, and the client checks its own (`ipn/serve.go:647-664` at
1.104.1, `NodeCanFunnel`: `node.HasCap(nodecap.Funnel)` on Self). A
`nodeAttrs` entry that names debian alone, by host or tag, leaves lcars-mcp
without it; one on the captain's user, `autogroup:member` or a tag the
node carries covers it. `preflight.sh` reads the new node's own caps.

**What the sidecar serves**, and nothing else (404, no body worth reading):
`POST/GET/DELETE /mcp`, `GET /.well-known/oauth-protected-resource` and
`…/mcp`, `GET /.well-known/oauth-authorization-server`, `GET/POST
/authorize`, `POST /token`, `POST /register`, `POST /revoke`, `GET
/static/authorize.css`. It never proxies to the API: it calls it.

**What tailscaled hands the sidecar** (read in its source, 1.104,
`ipn/ipnlocal/serve.go`, the box's version; seen from the ingress on
11-08, the 401 coming back through it): the client's own `Host`
(`r.Out.Host = r.In.Host`: on the door's 443 the bare
`lcars-mcp.your-tailnet.ts.net`, the issuer's netloc, which the SDK's exact
Host check is given, with `:443` let through too for a client that names
the default port);
`X-Forwarded-For` **set**, not appended, to the one address the Funnel
flow carries for the client, `X-Forwarded-Host`, `X-Forwarded-Proto:
https`, and `Tailscale-Funnel-Request: ?1` (a client's own copy deleted
first); no identity headers on Funnel. So the per-address limits below
have a real key, the client's, and never 127.0.0.1 for everyone: no
change to their sizes was needed. `/mcp`'s limit keys on the token, not
the address. `test/mcp.py`'s "the box's config" holds the Host, the
issuer and resource, and the key read from the header.

**Rate limits** (the sidecar's, per forwarded IP, tailscaled's
`X-Forwarded-For` above; with none, the loopback peer, one key for all): `/authorize` POST 5 a minute (and the lockout), `/token`
30 a minute, `/register` 10 a day, `/mcp` 120 a minute per token, bodies
over 256 KB refused. Optional (Q6): `/mcp` and `/token` only from the
vendors' published egress ranges (Anthropic's `160.79.104.0/21`, OpenAI's
list), if tailscaled passes the client address.

**What the Funnel relay sees**: TLS ends in tailscaled on the box (the
Funnel docs: "termination is done by your node's Tailscale daemon itself",
with a certificate for the ts.net name). The relay forwards TCP: it sees the
client's IP, the time, the sizes and the SNI name, never a token or an
entry.

**The service, sandboxed** (the captain's tick, Q2: it needs root once).
A system unit `lcars-mcp.service` with `DynamicUser=yes`,
`StateDirectory=lcars-mcp` (the auth file), `ProtectHome=tmpfs` with
`BindReadOnlyPaths=<the live checkout>/scripts/mcp` (the code, from the live
checkout), `EnvironmentFile=/etc/lcars-mcp.env` (0600: `LCARS_MCP_USER`,
`LCARS_MCP_PASS`, the URLs; nothing else), `NoNewPrivileges`,
`PrivateTmp`, `ProtectSystem=strict`, `MemoryMax=200M`,
`IPAddressAllow=localhost` plus outbound 443 for the CIMD fetch. Why: the
login gate protects the journal from a confused or hostile *client*; a
compromised *sidecar* running as the owner's login would have `~/.env`, the db file
and a shell, and no gate holds against that. As its own user it has the
`mcp` login and nothing more.

**The strict port** (the captain's tick, 2026-11-08). The sidecar talks
to the journal's server on 127.0.0.1:8081, not 8080. `LCARS_STRICT_PORT=8081`
makes the server open that second listener, where loopback earns nothing:
`/media/*`, `/ui/*`, `/metrics` and the engineers' routes want a login as
from anywhere else, and every other route is as on 8080. `lcars-mcp.nft`
lets the unit's cgroup reach 8081 on loopback and nothing else there, 8080
included. So a taken-over sidecar holds the `mcp` login and no more: the
paths section 10 found open to loopback are closed to it at the port.

### The door's own node (slice 5)

**A second tailscaled on the box**, `tailscaled-mcp.service`
(`scripts/mcp/tailscaled-mcp.local.service`): `--tun=userspace-networking`,
its own `--statedir=/var/lib/tailscale-mcp`, `--socket=/run/tailscale-mcp/tailscaled.sock`
and `--port=41642` (debian's is 41641), logged in as `lcars-mcp`. No TUN,
no routes, no DNS: in userspace mode tailscaled turns netns off and makes
no OS configurator (`cmd/tailscaled/tailscaled.go:879-900`), so debian's
node, the box's routes and `/etc/resolv.conf` are as they were. Its own
dynamic user, no capability, `ProtectSystem=strict`, `MemoryMax=200M`.

What tailscale's source says, at the box's 1.104.1 (tag object 7f4efe81,
commit 9a522a97), on the three things this rests on:

1. **A userspace tailscaled serves and Funnels.** The listener is its
   netstack's: `shouldProcessInbound` takes a TCP packet to its own IP on
   a port `ShouldInterceptTCPPort` names (`wgengine/netstack/netstack.go:1277-1279`),
   the serve ports set from the serve config
   (`ipn/ipnlocal/local.go:7596-7599`, filled by `serve.go:1591`), and `acceptTCP` gives it to
   `TCPHandlerForDst` (`netstack.go:1710-1718`), which hands it to the
   serve handler (`ipn/ipnlocal/netstack.go:67-71`, `tcpHandlerForServe` by `serve.go:59`). The OS listeners
   are only for TUN mode (`ipn/ipnlocal/serve.go:282-286`: "don't listen
   on netmap addresses if we're in userspace mode"). Funnel's traffic comes
   from the ingress node to its peerapi, `/v0/ingress`
   (`serve.go:1497`, `handleServeIngress` 1500-1562, the `ingress` cap
   checked at `peerapi.go:634`), which netstack also intercepts
   (`netstack.go:1262-1276`, `ipn/ipnlocal/netstack.go:61-65`), then
   `HandleIngressTCPConn` (`serve.go:461-520`): refused unless the serve
   config has Funnel for that `host:port`, then the same serve handler.
2. **The funnel attribute is the node's own**: section 7 above
   (`ipn/serve.go:647-664`).
3. **The certificate is fetched by that daemon itself**: the serve TLS
   config's `getTLSServeCertForPort` (`serve.go:1361-1385`) calls
   `GetCertPEM`, the acme feature's (`feature/acme/cert.go:81-130`), which
   keeps it in `<statedir>/certs` (`feature/acme/certstore.go:65-76`) and
   answers the ACME DNS-01 challenge through control (`cert.go:625-645`,
   `b.SetDNS`). The first request after Funnel is on waits for it, a few
   seconds.

**Its login** is the captain's, by a URL: `sudo tailscale --socket=...
up --hostname=lcars-mcp --accept-dns=false --accept-routes=false` prints
it and waits for his browser (install.sh's step 9). Root may drive the
daemon (`ipn/ipnauth/ipnauth.go:187`, uid 0 is read-write); any other user
reads only, which is all `preflight.sh` needs. No auth key in any file.
In the admin console: **Disable key expiry** on lcars-mcp (a user's node
expires in 180 days, and the door with it), and the `funnel` attribute on it.

**Its fence, and why** (`scripts/mcp/tailscaled-mcp.nft`, loaded for its
cgroup at each start). A userspace tailscaled forwards a tailnet
connection to its own IP, on any port it does not serve, **to the box's
127.0.0.1:<port>** (`netstack.go:1773-1774`, `case isTailscaleIP: dialIP
= ipv4Loopback`; UDP likewise, 2018-2020). The journal's server lets loopback into
`/media/*`, `/ui/*` and `/metrics` with no login (section 10), so with no
fence any tailnet peer could reach them through lcars-mcp's IP, port 8080.
The fence lets its cgroup reach loopback on the sidecar's 8090 only, drops
the tailnet's and private ranges, DNS only to tailscale's resolver, and
lets the rest out (control, DERP, STUN, Let's Encrypt, its peers' UDP).
Funnel's flows never take that path: `HandleIngressTCPConn` serves only a
Funnelled `host:port`.

**Its peerapi** (named, not closed). In userspace mode the peerapi also
tries a kernel listener on every interface (`ipn/ipnlocal/peerapi.go:122-157`).
`SocketBindAllow=udp:41642` with `SocketBindDeny=any` refuses its fixed
ports, but "any" in systemd's terms is a positive port, and its last try
is port 0, which no bind rule refuses. A connection from anything not a
tailnet peer is closed at once (`peerapi.go:220-227`, `WhoIs` by the
source address), so the public interface may hold a listener that answers
no one. An `nft` input rule could drop it; not written, as it cannot be
tested here (section 10, "Slice 5 as built").

**The alternatives weighed.** (a) **A cloudflared tunnel** on the
captain's own domain: 443 and his name, but
Cloudflare terminates the TLS, so a new vendor sees the tokens and every
entry an app reads, and sits in the auth path; Funnel's relay sees only
TCP and the SNI. (b) **The console off debian's 443** (to 8443 or another
name), the door on 443: every device's bookmark, the PWA's installed
origin and its offline store, the reports' links (`LCARS_REPORT_BASE`), all
move, for the sake of the newest piece. (c) **A `tsnet` binary**, the
section's first fallback: the same netstack in a Go program of ours, a
second runtime and toolchain on the box beside the C server and the Python
sidecar, and code of ours where tailscaled's own daemon already does it.
The second tailscaled is the binary that is already there, run twice, and
the gate is the same sidecar and the same `mcp` login.

**Its cost.** Measured on debian's own tailscaled (the same binary, the
same tailnet's netmap of 32 peers, logged in, a day up): 80 MB resident,
of which 62 MB is anonymous and 18 MB file-backed (`/proc/<pid>/status`:
`RssAnon`, `RssFile`). The second daemon's own cost is the anonymous part,
about 60 MB, with netstack's buffers on top: the binary's pages are
shared. `preflight.sh after` says the real figure once it runs, and
install.sh's last line.

### Opening the door (slice 4, the captain's hand; slice 5's node)

Nothing here is run by an engineer or Number One: the Funnel command
exposes the sidecar to the internet, and it is the captain's to type.
`scripts/mcp/preflight.sh` checks, prints, and changes nothing (no
tailscale command that sets anything, no restart, no write, no secret
printed); run again after any fix, it picks up where it stopped, since
every step only reads. `scripts/test_preflight.py` runs it against
stand-ins.

**1. Before: `bash ~/lcars/scripts/mcp/preflight.sh`**, in order, stopping
at the first failure with its fix:

1. debian, the console's node, up (`tailscale status --json`), and not
   the issuer's name.
2. The door's node: `tailscaled-mcp.service` active, its fence loaded
   (`nft list table inet lcars_mcp_node`), and through its socket
   (`tailscale --socket=/run/tailscale-mcp/tailscaled.sock status --json`)
   logged in (`BackendState` Running; NeedsLogin points at install.sh's
   step 9) and named the issuer's host (an older `lcars-mcp` in the
   tailnet makes it `lcars-mcp-1`: remove that one, rename this).
3. The tailnet policy, read off **the door's node**: HTTPS certificates on
   (the `https` capability), the **`funnel` node attribute** (a
   `nodeAttrs` entry that targets this node too), and **443 among its
   Funnel ports** (a `funnel-ports` attribute must list it; none means the
   default, 443, 8443 and 10000).
4. What serves today: debian's `:443` never on Funnel (if it is, the
   console is public: an alarm, and the off command), debian's `:8443` said
   if still on (closed in step 7, below), the door's `:443` free or already
   to the sidecar.
5. The sidecar: `lcars-mcp.service` active; `/mcp` asked on 127.0.0.1:8090
   with `Host: lcars-mcp.your-tailnet.ts.net` (the one Funnel passes on)
   answering **401, not 421**, its `WWW-Authenticate` naming
   `https://lcars-mcp.your-tailnet.ts.net/.well-known/oauth-protected-resource/mcp`;
   RFC 8414's issuer that URL; `/ui/` a 404.
6. The journal on the strict port (127.0.0.1:8081 answers), and the unit's
   own **egress check** lines (section 10): every CIMD host resolved by
   tailscale's resolver and its 443 reached, from inside the fence.
7. The passphrase set and sign-in open (`sudo python3 admin.py status`).

Then it prints the command, for him to type:

```sh
sudo tailscale --socket=/run/tailscale-mcp/tailscaled.sock funnel --bg --https=443 http://127.0.0.1:8090
```

**2. After: `bash preflight.sh after`** reads the serve configs again (the
door's `:443` on Funnel to 127.0.0.1:8090, debian's `:443` still tailnet
only, debian's `:8443` said if still on), the door node's resident memory,
and prints the three checks that prove the door, which only a device
**off the tailnet** can make (from the box, a ts.net name goes over the
tailnet, not the Funnel): Tailscale off, on mobile data,

```sh
curl -si https://lcars-mcp.your-tailnet.ts.net/mcp | head -5     # 401, www-authenticate: Bearer resource_metadata="https://lcars-mcp.../.well-known/oauth-protected-resource/mcp", scope=...
curl -si https://lcars-mcp.your-tailnet.ts.net/ui/ | head -1     # 404, the sidecar's
curl -si --max-time 10 https://debian.your-tailnet.ts.net/health # no connection: debian's :443 is not on the internet
```

Any other answer: close it and tell Number One.

**3. Off, at any time: `sudo tailscale --socket=/run/tailscale-mcp/tailscaled.sock
funnel --https=443 off`** (`bash preflight.sh off` prints it, and `sudo
systemctl stop tailscaled-mcp.service`, which takes the node off the
tailnet). The apps keep their tokens but cannot reach the journal; `sudo
python3 admin.py revoke-all` ends every sign-in too.

**4. The first sign-in, Claude** (Pro or Max; web, desktop or phone; the
manual's page 14 has it for the captain):

1. Settings > Connectors > **Add custom connector**: a name (LCARS) and
   the URL `https://lcars-mcp.your-tailnet.ts.net/mcp`; Connect.
2. Claude reads the 401, the metadata, and either sends its CIMD URL as the
   `client_id` (fetched from `claude.ai`, on `cimd_hosts`) or registers by
   DCR; either way the redirect must be `https://claude.ai/api/mcp/auth_callback`.
3. The browser opens **LCARS journal**: "Claude asks to use your journal",
   **claude.ai** in large type (anything else: stop), Read ticked and
   fixed, **Add and edit entries unticked** (leave it so: slice 3's write
   tools are not built), the passphrase, **Allow**.
4. Back in Claude, connected; the console's Connected apps shows its card.

**5. The first sign-in, ChatGPT** (Plus or Pro: read-only, OpenAI's rule,
section 0): Settings > **Apps & Connectors** (on some accounts under
Advanced, with developer mode to turn on; the menu's name has moved
before), add a connector with the same URL, sign in on the same page,
which should show **chatgpt.com**. Only the read tools are offered.

**6. What to read after: `bash preflight.sh read`**: the day's `mcp_log`
(through `lcars-cli`), `admin.py status` (the clients, the live tokens,
the lock; no values), and the unit's last 40 lines, where **every refused
sign-in is a line** (`sign-in refused: <why>; client_id=... redirect_uri=...
resource=... scope=...`, section 10: what the app sent, no secret), and
**every refused `/token` or `/revoke` too** (`token refused: <why>;
grant=... client=... peer=...`, never a code, a verifier or a token);
`read` lists those refusals from the last 400 lines first. `before` on a
door already on Funnel to the sidecar says "the door is open" and points
here and to `after`, never the open command again.

**7. Slice 4's door shut: `bash preflight.sh close`**, once a sign-in
through the new one works. It refuses while the new door is not on Funnel
(so the old one is never the only way in being taken away first), and
prints debian's off command for him to type:

```sh
sudo tailscale funnel --https=8443 off
```

then, from the phone off the tailnet, `curl -si --max-time 10
https://debian.your-tailnet.ts.net:8443/mcp` must make no connection, and
`close` says "closed". (From the deploy of slice 5 on, the old door is
already dead in practice: the sidecar's issuer has no port, and a Host of
`debian.your-tailnet.ts.net:8443` is refused, 421.)

**Not verified, to be read off the first sign-in** (the captain sends
Number One the refusal lines, if any; the allowlist in `config.local.json`
is corrected then, as a patch):

- **The CIMD host Claude uses.** The guess is a `client_id` URL on
  `claude.ai`; if it is another host (`anthropic.com`, `claude.com`), the
  line says `client_id host is not on the allowlist` with the URL.
- **ChatGPT's real redirect URI.** Pinned:
  `https://chatgpt.com/connector_platform_oauth_redirect`; a different one
  is refused by `/register` or `/authorize`, its line naming it.
- **That tailscaled's `X-Forwarded-For` is the client's own address** on
  a Funnel request (read in its source, not seen): the `mcp_log`'s
  "signed in ... from <address>" shows it.
- ~~That both apps take a URL with a port.~~ **Settled 11-08: Claude
  refuses one** ("Couldn't reach this address", no request seen; #1155),
  hence the door's own node on 443. ChatGPT was not tried (connectors need
  a paid plan on the captain's account).
- **Settled 11-08, from Funnel's ingress** (Number One's `curl --resolve`
  to the public addresses): Funnel hands the sidecar the client's Host and
  the 401 with its `WWW-Authenticate` comes back through it, both metadata
  documents too; 443 there refused, the console not public.
- **That Claude reaches the new door** (443, a name with no port): the
  first "Add custom connector" with `https://lcars-mcp.your-tailnet.ts.net/mcp`.

## 8. The slices

Estimates are an engineer's minutes to a committed, tested slice.

1. **The C login** (~40 min). `LIMITED_MCP` in `lcars_logins.h`, the login
   in `lcars_http.h`, the classified filter (section 5), `test/logins.py`
   and `test/classified.py` extended, the header comment's table. Its own
   commit. *The captain's tick*: the rule as written in section 3, and
   later adding `LCARS_MCP_USER`/`LCARS_MCP_PASS` to `~/.env` (the server
   reads them at start; a deploy of C restarts it).
2. **The sidecar, OAuth, the read tools** (~90 min). `scripts/mcp/` (server,
   provider, admin.py), the lock file, `test/mcp.py` against a scratch
   server with a stand-in CIMD host: discovery, 401, PKCE refused without
   S256, a wrong resource, a wrong redirect, lockout, rotation and replay,
   revocation through `mcp_client`, the reads and the Secret checks through
   the sidecar. Runs only on loopback. *The captain's tick*: the venv
   install (`/opt/lcars-mcp`, pinned), the system unit, the passphrase.
3. **The write tools and `mcp_log`** (~45 min). The five writes, the log
   line, the rate limit, tests for each refusal (412, 409, a crew kind, a
   settings entry, a Secret row). *The captain's tick*: the tools' list.
4. **Exposure and the console** (~60 min). The captain runs section 7's
   commands; we add the connector in Claude and ChatGPT together and read
   the logs; "Connected apps" in the console with Revoke, its palette row,
   key and voice order, the manual's page. *The captain's tick*: the
   commands, and a first sign-in from each app.

**Flags for Number One** (engineer routes and deploy scripts):

- No new engineer route is needed: the console's list is journal entries.
- `engineer.py do_deploy` restarts the server only when C changes; it must
  also restart `lcars-mcp.service` when `scripts/mcp/` changes. A system
  unit needs root to restart: one sudoers line (or polkit rule) for exactly
  `systemctl restart lcars-mcp.service`, the captain's (Q2).
- `test/mcp.py` joins CLAUDE.md's list; it needs the `mcp` SDK, which the
  worktrees do not have: it runs from `/opt/lcars-mcp/venv` read-only, or a
  scratch venv under `~/.cache/lcars-scratch/mcp`.
- `scripts/housekeeping.py`'s never-touch list gains `/var/lib/lcars-mcp`
  (outside home, so it is only to say so).

## 9. Questions for the captain

1. **The sidecar, not a C route?** Recommended: yes, the sidecar (section
   2): the OAuth server is in the SDK, and internet traffic never reaches
   the journal's process. Cost ~100 MB of RAM.
2. **A system user and a root install, once?** Recommended: yes:
   `DynamicUser`, `/opt/lcars-mcp/venv` pinned by hash, `/etc/lcars-mcp.env`,
   and one sudoers line for its restart. Without it the sidecar runs as
   the owner's login and a hole in it is a hole in everything.
3. **Writes from Claude at all, or read-only everywhere first?**
   Recommended: build both, ship slice 2 (read) and live with it a week
   before slice 3 is exposed. ChatGPT on Plus/Pro is read-only regardless.
4. **The sign-in: the passphrase alone, or the passphrase and your approval
   in the console?** Recommended: the passphrase with the lockout for slice
   2; add console approval (the authorize page waits while a pending
   `mcp_client` appears in the console over the tailnet, approved by your
   tap) in slice 4 if you want nothing guessable on the internet at all.
5. **No static bearer header for Claude?** Recommended: none (4.3).
6. **Only the vendors' IP ranges on `/mcp` and `/token`?** Recommended:
   yes, if tailscaled passes the client address (checked in slice 2); the
   sign-in page stays open to any IP, since it is your browser.
7. **Token lifetimes: 1 hour access, 30 days refresh, rotated?**
   Recommended: yes; an app unused for 30 days signs in again.
8. **Port 8443 in the URL** (`https://debian.your-tailnet.ts.net:8443/mcp`)?
   Was: yes. **Answered by Claude, no** (11-08, section 7): the door is
   443 of its own node, `https://lcars-mcp.your-tailnet.ts.net/mcp`.
9. **Which kinds may it write?** Recommended: every kind of yours the
   steward may (StewardMayWriteKind), so "add a task", "log this" and "fix
   that title" all work. The narrower option is an allowlist of kinds in
   the config.

## 10. Slice 2 as built

`scripts/mcp/`, one process (`lcars_mcp.py`), on mcp 2.3.0, pinned with
every dependency by hash in `requirements.lock` (`requirements.in` and
pip-compile `--generate-hashes` made it; a bump is a reviewed commit).

- **The files.** `lcars_mcp.py` the server; `store.py` the auth file (4.4:
  scrypt, SHA-256, 0600, standard library only); `admin.py` (`passphrase`
  from the tty, `unlock`, `revoke-all`, `status`, `mint`: section 11);
  `try.sh` the direct test (section 11); `config.json` the
  issuer, the API's URL, the zone, the CIMD hosts and the redirect
  allowlist (no secrets: `LCARS_MCP_CONFIG` names another);
  `config.local.json` this box's (read first; `*.local.*` stays out of the
  public export); `authorize.css` the page's only resource;
  `lcars-mcp.local.service` (this box's paths and address, hence `.local`),
  `lcars-mcp.nft`, `lcars-mcp.env.example` the install's (section 11).
- **The OAuth routes are ours** (section 2's finding), as 4.1-4.3 say:
  the metadata at both RFC 9728 paths and RFC 8414's; the 401 with
  `resource_metadata` and `scope`; `/authorize` checking, in this order,
  the client (CIMD fetched from an allowlisted host, or a DCR one), the
  redirect (the client's own **and** on the allowlist: a CIMD client's own
  redirects are held to it too), then, by an error redirect, the response
  type, S256, the resource and the scopes; the page, no script, its CSP,
  the host in large type, write unticked, a one-use CSRF token bound to
  the request's parameters (a changed form is refused); `/token` with
  PKCE, the code bound to its client (and to its redirect when the request
  names one: OAuth 2.1's shape, draft-ietf-oauth-v2-1 4.1.3 and 10.2, sends
  no `redirect_uri` and may leave `client_id` to the code, PKCE then the
  bond; the resource compared canonically, a trailing slash or `:443` no
  difference; the client id taken from HTTP Basic too; slice 5's fix,
  11-08, after Claude's exchange failed unseen), a code's second use or
  a refresh token's replay revoking its sign-in's whole family, rotation
  (the old access token dies with its refresh); `/register` for public
  clients on the allowlist, ten a day; `/revoke` (RFC 7009).
- **The tools** (6.1, 6.2): `list_entries`, `get_entry`, `list_kinds`,
  `stats`, `list_tags`, `readOnlyHint: true`, each needing `journal.read`
  (every token has it), their caps as written.
- **The log and revocation** (4.5): one `mcp_log` per day, a line per
  registration, sign-in (good or bad, with the client, the redirect host,
  and the forwarded address), lock, token issue, refresh, replay,
  revocation and cut-off, each appended with the row's `if_modified`, one
  at a time; an `mcp_client` per app at its first sign-in, a line appended
  at each later one (the login can create and append its own kinds, never
  PATCH them: "last use" is that line). Every `client_sync_seconds` (30)
  a client whose entry is done, deleted or gone loses every token, and its
  next sign-in writes a new entry.
- **The streamable transport** is stateless with JSON answers; the SDK's
  Host check allows the issuer's netloc (with `:443` too when it has no
  port, since slice 5) and loopback, its Origin check the issuer,
  claude.ai and chatgpt.com (a request with no Origin passes, as the
  vendors' servers send none).

**Beyond the note, named:**

- `config.json`'s `test_cimd_http`: CIMD over plain http, for the test's
  stand-in host only; off by default, a warning at start when on.
- `client_sync_seconds` in the config (the note's 30 s; the test sets 1).
- The rate limits key on the **last** `X-Forwarded-For` hop when the peer
  is loopback (a client writes the first; tailscaled appends the one it
  saw), else the peer.
- `GET /authorize` answers 503 while no passphrase is set, 423 while
  locked.
- **The egress probe** (slice 4): once at each start the sidecar looks up
  each `cimd_hosts` name and opens a TCP connection to its 443, nothing
  sent, and logs one line per host (`egress check: claude.ai resolves (n
  addresses) and 443 connects`, or `FAILED` and why). It runs inside the
  unit's fence, where no shell outside its cgroup can test, and
  `preflight.sh` reads it from the unit's journal. The resolver is the
  host's `/etc/resolv.conf` (the unit has no private one), written by
  tailscale: `100.100.100.100` and `fd7a:115c:a1e0::53`, the two addresses
  the fence lets DNS reach. Off on a test's config (`test_cimd_http`).
- **A refused sign-in is a line in the unit's log** (slice 4), never the
  journal (anyone on the internet can ask `/authorize`): `sign-in
  refused: <why>; client_id=... redirect_uri=... resource=... scope=...`,
  each cut to 200 printable characters. What the first sign-in from each
  app must tell us to pin the allowlist.
- `scripts/engineer.py`'s `TEST_TMP_RE` gains `mcp`, so a killed run's
  `lcars-mcp-*` scratch is reaped.

**Slice 5 as built** (section 7, "The door's own node"):

- `config.local.json`'s issuer `https://lcars-mcp.your-tailnet.ts.net`, no
  port; the resource, both metadata documents and `WWW-Authenticate`
  follow from it, unchanged code. `transport_security()` lets `<name>` and
  `<name>:443` through, nothing else of the name. `test/mcp.py`'s "the
  box's config" holds the issuer, refuses the old `debian...:8443` Host
  and another port.
- `tailscaled-mcp.local.service` and `tailscaled-mcp.nft` (the node and its
  fence), install.sh's steps 8 (the unit), 9 (the login URL, waited for)
  and 10 (the pre-flight); `preflight.sh` reads both nodes, the door's
  through its socket, and gains `close` for debian's `:8443`.
  `scripts/test_preflight.py` stands in for both nodes, the fence, `ps`.
- **Not done, named:** the peerapi's port-0 kernel listener (section 7,
  "Its peerapi"): closed to anyone not a tailnet peer by tailscaled's own
  check, not by a rule of ours. An `nft` input rule matching the unit's
  cgroup (`socket cgroupv2`) would drop it; it is unverified on this box,
  and a rule that fails to load stops the unit's start, so it waits for a
  test that can load it.

**The loopback paths (Number One's finding in slice 1).** The server
lets a loopback caller into `/media/*`, `/ui/*` and `/metrics` with no
password (tailscale serve and Alloy arrive on loopback). The sidecar is on
loopback, so a taken-over sidecar could read the captain's uploads there,
past the `mcp` login. The unit closes everything around it (section 11's
unit: no other loopback port, no tailnet node, no private range, no
listening but 8090, out only to 443) but **cannot close those paths**:
they are on 8080, the same port as `/entries`, and nothing at the IP or
port level tells them apart. The sidecar's own code builds only the five
read paths, a first line and no guarantee. Until the server closes it, a
compromise of the sidecar is a read of `/media/*`. Two ways for the
server to tell its loopback callers apart, either a C change for Number
One's go:

**Closed by option 1** (the captain's tick, 2026-11-08; section 7, "The
strict port"). As built: `g_strict_port` in `lcars_http.h`, the listener
opened by `HTTPListen` on 127.0.0.1 and served by its own accept loop's
thread (`HTTPAcceptThread`, the slots shared); `MediaPeerIsLoopback`
(`lcars_media.h`) answers false for a socket whose own port is it, which
covers `/media/*`, `/ui/*`, `/metrics` and the engineers' gate, the four
callers of the exemption. A value that does not parse, the main port
itself or a failed bind leaves it off with a log line, the server
running (nothing listens, so nothing is let in). `test/mcp.py` checks
both ports and runs the sidecar against the strict one.

1. **A second listener without the exemption** (recommended, built):
   `LCARS_STRICT_PORT=8081` makes the server also listen on
   127.0.0.1:8081, where every route needs a login, as from anywhere
   else; the sidecar's `api_url` and `lcars-mcp.nft` move to 8081, and
   8080 is dropped for its cgroup. About 30 lines: the listener's port
   is kept on the connection and `MediaPeerIsLoopback` answers false for it.
2. **The peer's uid** by sock_diag (`NETLINK_INET_DIAG`, the socket's
   owner, as `ss -e` shows it): the exemption only for the uids of the
   journal's owner and tailscaled. It needs no new port, but it is a netlink query per
   request and Linux-only.

## 11. Install (the captain's; nobody else runs these)

**Installed 2026-11-08** by the captain: `lcars-mcp.service` active on
127.0.0.1:8090, the passphrase set, loopback only. Measured after it:
**50 MB** for the unit (`systemctl show -p MemoryCurrent`), **14.7 MB
RSS** for the sidecar at idle (section 2's 73 MB and 107 MB peak were
measured under `test/mcp.py`).

On the VPS, after slice 2 is deployed, one resumable script does it all:

```sh
bash ~/lcars/scripts/mcp/install.sh
```

It is the one the captain ran (Number One's copy, kept with the code
since), with one step added after: the strict port. Each step checks itself and is skipped when already done, so a
failed run is run again; it stops at the first failure and says which;
it never prints a secret or puts one in a command's argv. Its steps:
(1) the `mcp` login in `~/.env` for the journal's server, which is
restarted, then shown reading `/kinds` (200) and refused `/dump` (403);
(2) root's venv at `/opt/lcars-mcp/venv` from `requirements.lock`,
`--require-hashes`; (3) `/etc/lcars-mcp.env`, the same login, 0600,
root's; (4) the unit, enabled and started, the nft fence loaded, `/mcp`
answering 401; (5) the passphrase (`admin.py passphrase`, typed twice,
20+ characters); (6) the sudoers line for the deploy's restart; (7) the strict port
(below); (8) the door's own node, `tailscaled-mcp.service`, installed,
started, its fence checked (section 7, "The door's own node"); (9) its
login: `tailscale --socket=... up --hostname=lcars-mcp` prints a URL for
the captain's browser and waits, skipped once the node is Running, then
the name checked against the issuer and the admin console's two checks
printed (disable key expiry; the funnel attribute on it); (10) the
pre-flight, ending with the Funnel command for him to type; then the
resident memory of both units.

**Step 7, the strict port** (after the deploy that brings it: on an
older server the line does nothing, and the sidecar, moved to 8081, is
refused a connection until it is done). The script's step 7 does it,
checked: `export LCARS_STRICT_PORT=8081` on its own line in `~/.env`
(an export line, as section 11's first fault says), `bash -n` and the
dry source, a restart of `lcars.service`, the variable in its
environment, 127.0.0.1:8081 refusing `/metrics` and `/ui/` with no login
(401) and serving `/kinds` to the `mcp` login (200), 8080 still letting
loopback into `/ui/`; then a restart of `lcars-mcp.service`, which
reloads `lcars-mcp.nft` (8081 only) and its config's `api_url`, and the
fence's rule read back. The value is not a secret, but nothing else is
printed either. By hand:

```sh
[ -z "$(tail -c1 ~/.env)" ] || printf '\n' >> ~/.env                    # end on a newline first
grep -q '^export LCARS_STRICT_PORT=' ~/.env || printf 'export LCARS_STRICT_PORT=8081\n' >> ~/.env
bash -n ~/.env && (set -a; . ~/.env >/dev/null) && systemctl --user restart lcars.service
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8081/metrics   # 401
sudo systemctl restart lcars-mcp.service
sudo nft list table inet lcars_mcp | grep -c 'dport 8081'                # 1
```

Two faults bit on 11-08, and the script holds the cure for both:

1. **The two env files take two shapes.** `lcars.service` does a plain
   `source ~/.env` in bash, with no `set -a`: a bare `KEY=value` line
   sets a shell variable the server never sees (the login answered 401
   until the lines read `export KEY=value`, as the other logins' lines in
   that file do). `/etc/lcars-mcp.env` is systemd's `EnvironmentFile=`,
   where `export` is **not** allowed: `KEY=value` only.

   ```sh
   # ~/.env (sourced by lcars.service)     # /etc/lcars-mcp.env (EnvironmentFile=)
   export LCARS_MCP_USER=mcp               LCARS_MCP_USER=mcp
   export LCARS_MCP_PASS=<48 hex>          LCARS_MCP_PASS=<48 hex>
   ```

2. **One bad line in `~/.env` takes the journal's server down.** The unit
   sources the file, so any malformed line fails its start, in a restart
   loop (it happened: a garbled line, the server down until the captain
   commented it out). `openssl rand -base64`'s `+ / =` are harmless in
   themselves, but use a plain value, `openssl rand -hex 24`, written on
   its own line after a final newline, and before any restart parse the
   file and source it dry:

   ```sh
   bash -n ~/.env && (set -a; . ~/.env >/dev/null) && echo parses
   ```

   Then restart, and check the server has it:
   `tr '\0' '\n' < /proc/$(systemctl --user show lcars.service -p MainPID --value)/environ | grep -c '^LCARS_MCP_PASS='`
   is 1. (Reading the secrets through `EnvironmentFile=` instead, so a bad
   line costs one variable and not the server, is in TODO.md, an offer.)

**A direct test, with no app in the path (slice 6).** When an app's
sign-in goes through and it still cannot connect (11-08: three Claude
sign-ins accepted, no `/token` from claude.ai ever, anthropics/claude-ai-mcp
#956's class), this proves the door itself from any computer off the
tailnet:

```sh
sudo python3 ~/lcars/scripts/mcp/admin.py mint          # on the box: a token, shown once
bash try.sh                                             # on the laptop: it asks for the token
```

- **`admin.py mint [--hours 1]`** issues a real access token to a built-in
  client, `try` (kind `admin`, named "Direct test"): `journal.read` only,
  no refresh token, 1 hour by default, 24 at most, its own family. It is
  printed once, to a terminal only (a pipe or a file is refused, nothing
  printed). admin.py holds no journal login, so it queues the day's
  `mcp_log` line ("token minted by admin (1 h, read)") in the auth file's
  `notes` table, and the service writes it at its next sync (30 s), with
  the client's `mcp_client` card, "Direct test (a terminal, admin.py
  mint)". The card's Revoke ends the token as any app's (`sync_clients`:
  `cut_off`); a revoked card gets no new one until the next mint. The
  audience is the `resource` the service records in the auth file at its
  start, so a mint before the first start is refused. `admin.py status`
  counts the live tokens by kind (`admin` the minted ones), and
  `preflight.sh read` shows it.
- **`try.sh [TOKEN|-] [URL]`** needs bash, curl and python3 only (copy the
  one file: `scp <box>:lcars/scripts/mcp/try.sh .`). The token is asked
  for unechoed (or read from stdin; an argument works but stays in the
  shell's history), written to a 0600 header file curl reads, deleted at
  exit, and never printed. It POSTs to `/mcp` (default the door's URL,
  `$LCARS_MCP_URL` or the second argument) `initialize` (with `Accept:
  application/json, text/event-stream` and `MCP-Protocol-Version`, then the
  version the server answered), `notifications/initialized`, `tools/list`,
  `list_entries` for today (else the newest), and `get_entry` of the first:
  each step's status and one line, the first failure stopping it with the
  body (exit 1). `test/mcp.py`'s section 11 runs both against its scratch
  sidecar.

Undo: `sudo systemctl disable --now lcars-mcp.service tailscaled-mcp.service; sudo rm
/etc/systemd/system/lcars-mcp.service /etc/systemd/system/tailscaled-mcp.service
/etc/lcars-mcp.env /etc/sudoers.d/lcars-mcp; sudo rm -r /opt/lcars-mcp
/var/lib/private/lcars-mcp /var/lib/private/tailscale-mcp`, the machine
lcars-mcp removed in the admin console,
and the two `LCARS_MCP_*` lines and `LCARS_STRICT_PORT`'s out of `~/.env` and a restart of
`lcars.service`. Nothing is on the internet until section 7's Funnel
command (slice 4).

## Sources

- MCP authorization, 2025-11-25:
  https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization
- Claude connectors, authentication:
  https://claude.com/docs/connectors/building/authentication
- ChatGPT, custom MCP server:
  https://developers.openai.com/api/docs/guides/custom-mcp-server
- ChatGPT plans (403 to our fetch; read through the search index):
  https://help.openai.com/en/articles/12584461-developer-mode-and-mcp-apps-in-chatgpt
- Python SDK authorization: https://py.sdk.modelcontextprotocol.io/v1/authorization/
- Claude reaches remote MCP servers on 443 only:
  https://github.com/anthropics/claude-ai-mcp/issues/1155 (the
  collaborator's answer, 2026-10-18); the same picture on port 6969:
  https://github.com/anthropics/claude-ai-mcp/issues/1196
- tailscale at the box's 1.104.1 (tag v1.104.1, object 7f4efe81, commit
  9a522a97), the lines section 7 names: https://github.com/tailscale/tailscale/tree/v1.104.1
- Tailscale Funnel: https://tailscale.com/kb/1311/tailscale-funnel ;
  `AllowFunnel` by host:port:
  https://github.com/tailscale/tailscale/blob/main/ipn/serve.go
