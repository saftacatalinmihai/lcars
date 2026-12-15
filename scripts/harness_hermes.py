"""Hermes (NousResearch's agent harness) as Number One's harness, beside
Claude Code (docs/design/hermes-harness.md, slices 2 and 6). Number One's
alone: the profile `no1` (scripts/no1_hermes_seed.py) holds its brief
(SOUL.md), memory, skills, the guard, the hooks that call engineer.py and
the API server's lines. Functions with no state of their own but the files
beside the mirrors: engineer.py starts, says and reads, and calls these
with what it knows.

What Hermes gives, as used on 0.22.6 (slice 6, ADR 0008):
- the profile gateway's API server on 127.0.0.1 (a bearer key in the
  profile's .env): a session made by POST /api/sessions, a say a run
  (POST /v1/runs, the model and the level on each), the conversation's
  active rows (GET .../messages), a run's open question and its answer
  (/v1/runs/<id>, .../approval, .../clarify); herdr's tab is the TUI
  attached to that session (`--resume <id>`), for the captain to watch;
- shell hooks in the profile's config.yaml: `pre_llm_call` once per turn
  before the loop (its stdout is joined into the user message: we print
  nothing), `on_session_end` at each turn's finalization (with turn_id;
  the exits send a reduced shape without it), `on_session_start`,
  `api_request_error` (a refused call: a fallback's why) and
  `post_compaction` (an API session compacts in place, its id kept). There
  is no `agent_end`: on_session_end is the turn's end. stdin is
  {hook_event_name, session_id, cwd, extra: {...}}. The gateway's other
  chats run the same hooks for their own sessions: engineer.py takes only
  the recorded session's;
- the profile's state.db (SQLite, WAL), read only for what the API does
  not give: a streamed reply's row already written (live) and the
  researchers, delegate_task's child sessions (delegations);
- no per-message usage: the context gauge is the `post_api_request`
  hook's (no1_hermes_ctx.py, context_tokens).

The poll reads Claude Code's transcripts as JSON lines by byte offset, so a
Hermes session is mirrored into one (sync): each new active row, in id
order, appended as Claude Code's line, the last id taken kept beside it.
The mirror only grows, so the poll's offsets hold.
"""

import fcntl
import glob
import hashlib
import http.client
import json
import os
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter

from journal_api import env_file_value

HOME = os.path.expanduser("~")
PROFILE = os.environ.get("LCARS_HERMES_PROFILE") or "no1"
HERMES_HOME = os.environ.get("LCARS_HERMES_HOME") or os.path.join(HOME, ".hermes/profiles", PROFILE)
# by absolute path: herdr types the command into a tab whose PATH need not
# reach ~/.local/bin
HERMES_BIN = os.environ.get("LCARS_HERMES_BIN") or os.path.join(HOME, ".local/bin/hermes")
# the herdr tab's named session; a refresh makes the next (next_title)
TITLE = "number-one"
# what `model` takes: the plugin's (claude-subscription-directsdk)
MODELS = ("fable", "opus", "sonnet", "haiku")
# what a say's `model_options.reasoning_effort` takes and the plugin sends
# on as claude's --effort (directsdk.py clamps to these; Hermes's own "ultra"
# would be clamped, so it is not offered)
EFFORTS = ("none", "low", "medium", "high", "xhigh", "max")
# api_request_error: a model call refused (a 429's fallback, its words);
# post_compaction: an API session compacts in place, its id kept
EVENTS = ("pre_llm_call", "on_session_start", "on_session_end", "api_request_error", "post_compaction")
# the context gauge's hook, after each model call (no1_hermes_ctx.py)
CTX_EVENT = "post_api_request"
UUID_RE = re.compile(r"^[0-9a-f-]{36}$")
SID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{5,127}$")


def is_sid(sid):
    """A Hermes session id (`local-<hex>`, a gateway's): never a uuid, which
    are Claude Code's and agy's."""
    return bool(sid) and bool(SID_RE.match(sid)) and not UUID_RE.match(sid)


def db_path(home=None):
    return os.path.join(home or HERMES_HOME, "state.db")


def connect(home=None):
    """state.db read-only (Hermes writes it; we never do), or None."""
    p = db_path(home)
    if not os.path.isfile(p):
        return None
    try:
        c = sqlite3.connect(f"file:{p}?mode=ro", uri=True, timeout=5)
        c.row_factory = sqlite3.Row
        return c
    except sqlite3.Error:
        return None


def alias(model):
    """A session's model as `model` names it ("claude-opus-5-5[1m]" is
    opus), "" for one it has no name for."""
    m = (model or "").lower()
    return next((a for a in MODELS if a in m), "")


# The profile's gateway (hermes-harness.md, slice 6): it runs the API
# server Number One's says go through; named where a start says why the API
# does not answer (engineer.py: its restart is the cut-over's, never ours).
GATEWAY_UNIT = os.environ.get("LCARS_HERMES_GATEWAY_UNIT") or f"hermes-gateway-{PROFILE}"


# Hermes's own default for compression.threshold, a share of the window
# (hermes_cli/cli_config_load.py, 0.22.6), and the window of a model whose
# name does not say ("[1m]" is a million)
COMPRESS_SHARE = 0.50
WINDOW = 200000


def compression_point(home=None):
    """The context size at which Hermes compresses the profile's session:
    compression.threshold_tokens in its config.yaml, else compression.
    threshold (a share, Hermes's default 0.5) times the model's window
    (model.context_length, else 1M for a name ending "[1m]", else 200k). 0
    when the file cannot be read. Read by line, not as YAML (PyYAML is not
    on the box): the two top-level blocks are flat key: value lines."""
    try:
        with open(os.path.join(home or HERMES_HOME, "config.yaml"), encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return 0
    blocks, cur = {}, None
    for ln in lines:
        if ln and not ln[0].isspace():
            cur = ln.split(":", 1)[0].strip()
            continue
        m = re.match(r"^  ([A-Za-z_]+):\s*(.*?)\s*$", ln)
        if cur and m:
            blocks.setdefault(cur, {})[m.group(1)] = m.group(2).strip("'\"")
    num = lambda v: float(v) if re.match(r"^\d+(\.\d+)?$", v or "") else None
    comp, model = blocks.get("compression", {}), blocks.get("model", {})
    if (n := num(comp.get("threshold_tokens"))) and n > 0:
        return int(n)
    share = num(comp.get("threshold")) or COMPRESS_SHARE
    window = num(model.get("context_length")) or (1000000 if (model.get("default") or "").lower().endswith("[1m]")
                                                  else WINDOW)
    return int(share * window)


def next_title(old, now=None):
    """A refresh's new named session: the base and the time, unique enough
    (a second refresh in the same minute gets a suffix from the caller)."""
    base = re.sub(r"-\d{8}-\d{4}(-\d+)?$", "", old or TITLE)
    return f"{base}-{time.strftime('%Y%m%d-%H%M', time.gmtime(now or time.time()))}"


def argv(sid):
    """What follows `hermes` in herdr's `agent start --kind hermes`: the TUI
    attached to `sid`, a session the API made (new_session). No model: the
    says carry theirs, a line typed in the tab runs on the profile's. No
    effort: the TUI refuses `--reasoning` (hermes 0.22.6), so a typed line
    runs at the profile's `agent.reasoning_effort` (no1_hermes_seed.py)."""
    return ["-p", PROFILE, "chat", "--tui", "--resume", sid]


def hooks(me, name, ctx=None):
    """The profile's shell hooks (config.yaml's `hooks.<event>`): engineer.py's
    for the turn's start and end and the session's start - a hook of a
    session that is not the herdr tab's is answered with nothing
    (engineer.py's hermes-hook tells them apart) - and, given `ctx` (its
    command, no1_hermes_ctx.py and the state directory), the context
    gauge's after every model call: a script of its own, not engineer.py,
    which costs too much to start on every call."""
    h = {ev: [{"command": f"{me} hermes-hook {name} {ev}", "timeout": 30}] for ev in EVENTS}
    if ctx:
        h[CTX_EVENT] = [{"command": ctx, "timeout": 10}]
    return h


def mirror_path(sid, state):
    """The mirror of a session: its name's first 8 characters are the poll's
    key (poll_key), so a hash of the id leads (every id starts `local-`)."""
    h = hashlib.sha1(sid.encode()).hexdigest()[:7]
    return os.path.join(state, "hermes", f"h{h}-{re.sub(r'[^A-Za-z0-9_.-]', '_', sid)[:100]}.jsonl")


def ctx_path(sid, state):
    """The context gauge's file of a session, beside its mirror."""
    return mirror_path(sid, state)[:-len(".jsonl")] + ".ctx.json"


def write_ctx(sid, state, rec):
    """no1_hermes_ctx.py's: the last call's prompt size, written whole or
    not at all (a reader never sees half a file)."""
    path = ctx_path(sid, state)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_whole(path, json.dumps(rec))


def context_tokens(sid, state):
    """The session's context size at its last model call, 0 when none was
    recorded: a session id a compaction rotated starts at 0 until its own
    first call (seconds after the rotation: the summary is followed by the
    turn's next call), never its parent's number, which is the size before
    the compaction cut it."""
    if not is_sid(sid):
        return 0
    try:
        with open(ctx_path(sid, state)) as f:
            n = json.load(f).get("prompt_tokens")
    except (OSError, ValueError, AttributeError):
        return 0
    return n if isinstance(n, int) and n > 0 else 0


def live_path(sid, state):
    """The plugin's file of a session's reply as it streams (lcars-live,
    scripts/no1_hermes_live: its live_path is this one's twin)."""
    return os.path.join(state, "hermes", "live-" + hashlib.sha1(sid.encode()).hexdigest()[:12] + ".json")


LIVE_FRESH_S = 60


def live(sid, state, home=None, now=None):
    """The reply being streamed in a session, for the poll (voice-live-
    narration.md, section 11): {"id", "q", "t", "at", "idle"} or None, `idle`
    the seconds since its last text: a sentence with nothing after it may be
    whole, the model at its tool call, and only this says so. None once the
    stream is over: ended, quiet LIVE_FRESH_S, or its row already in
    state.db (an assistant row stamped after the stream began - the end
    hook runs on a thread of its own and may come after the row), so the
    page never has a stream and its row as two things to say."""
    if not is_sid(sid):
        return None
    try:
        with open(live_path(sid, state), encoding="utf-8") as f:
            s = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(s, dict) or s.get("sid") != sid or s.get("end") or not isinstance(s.get("t"), str):
        return None
    at0, at = s.get("at0"), s.get("at")
    if not isinstance(at0, (int, float)) or not isinstance(at, (int, float)):
        return None
    idle = (now if now is not None else time.time()) - at
    if idle > LIVE_FRESH_S:
        return None
    c = connect(home)
    if c:
        try:
            r = c.execute("SELECT MAX(timestamp) FROM messages WHERE session_id = ? AND role = 'assistant'",
                          (sid,)).fetchone()
            if r and r[0] is not None and float(r[0]) >= at0:
                return None
        except sqlite3.Error:
            pass
        finally:
            c.close()
    return {"id": f"{s.get('turn', '')}:{s.get('it', 0)}:{at0}", "turn": str(s.get("turn") or ""),
            "q": str(s.get("q") or "")[:2000], "t": s["t"], "at": round(at0, 1), "idle": round(max(idle, 0), 1)}


def iso(ts):
    try:
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(float(ts))) + ".%03dZ" % (int(float(ts) * 1000) % 1000)
    except (TypeError, ValueError):
        return None


# Hermes's tools by the names the console's chat words a tool call by
# (engToolWords: Bash, Read, Edit, ...)
TOOLS = {"terminal": "Bash", "process": "Bash", "read_file": "Read", "write_file": "Write", "patch": "Edit",
         "search_files": "Grep", "web_search": "WebSearch", "web_extract": "WebFetch", "delegate_task": "Agent",
         "skill_view": "Skill", "memory": "Memory"}


def tool_block(call):
    """An OpenAI-style tool call of Hermes's as Claude Code's tool_use block.
    `tool_call` (the deferred tools' runner, an MCP server's included) is
    shown as the first tool it runs."""
    f = (call or {}).get("function") or {}
    name = f.get("name") or "tool"
    try:
        a = json.loads(f.get("arguments") or "{}")
    except (TypeError, ValueError):
        a = {}
    a = a if isinstance(a, dict) else {}
    if name == "tool_call" and isinstance(a.get("calls"), list) and a["calls"] and isinstance(a["calls"][0], dict):
        name = str(a["calls"][0].get("name") or name)
        a = a["calls"][0].get("arguments") if isinstance(a["calls"][0].get("arguments"), dict) else {}
    i = {"command": a.get("command"), "file_path": a.get("path") or a.get("file_path"),
         "pattern": a.get("pattern") or a.get("query"), "url": a.get("url"), "description": a.get("description")}
    return {"type": "tool_use", "name": TOOLS.get(name, name),
            "input": {k: v for k, v in i.items() if isinstance(v, str) and v}}


def calls_of(row):
    """A row's tool calls (the API's: a list)."""
    calls = row.get("tool_calls")
    return [c for c in calls if isinstance(c, dict)] if isinstance(calls, list) else []


def as_claude(row, model=""):
    """A messages row as Claude Code's transcript line (type,
    message.content, timestamp), or None for a tool's result or the system's."""
    role, at = row.get("role"), iso(row.get("timestamp"))
    text = row.get("content") or ""
    if role == "user":
        return {"type": "user", "timestamp": at, "message": {"content": text}}
    if role != "assistant":
        return None
    c = [{"type": "text", "text": text}] if text.strip() else []
    c += [tool_block(tc) for tc in calls_of(row)]
    return {"type": "assistant", "timestamp": at, "message": {"content": c, "model": model or ""}}


KEYS_KEPT = 200


def copy_key(row):
    """A row's key across a compaction's copies (design.md, flow 3): a tool
    result by its call's id, a tool call by its calls' ids (a prune rewrites
    their payloads: Hermes's _stable_tool_key), anything else by role and
    text - never the timestamp, which a copy's is new. Short, for `.pos`."""
    if row.get("role") == "tool":
        k = ["tool", row.get("tool_call_id")]
    else:
        ids = [c.get("id") or c.get("call_id") for c in calls_of(row)]
        k = ["call", ids] if ids else [row.get("role"), row.get("content")]
    return hashlib.sha1(json.dumps(k).encode()).hexdigest()[:16]


def new_rows(rows, pos):
    """The active rows (the API's, any order) to mirror after `pos` ({id,
    keys}), and the pos after them. Above the last id taken, a hidden row
    (a compaction's summary) skipped; when the row at that id is no longer
    active, a compaction came since and repainted the tail as new rows: one
    whose copy_key is a kept key's is its copy, each kept row matched once.
    Active rows by id are otherwise append-only (Hermes 0.22.6, AC-1 line
    n), so a word said twice with no compaction between is taken twice."""
    # by id, each once: a turn writing between two pages (rows_since)
    # shifts the window, and the next page begins with rows already held
    rows = sorted({r["id"]: r for r in rows if isinstance(r, dict) and type(r.get("id")) is int}.values(),
                  key=lambda r: r["id"])
    last, left, out = pos["id"], Counter(pos["keys"]), []
    compacted = all(r["id"] != last for r in rows)
    for r in rows:
        if r["id"] <= last or r.get("display_kind") == "hidden":
            continue
        if compacted and left[copy_key(r)] > 0:
            left[copy_key(r)] -= 1
            continue
        out.append(r)
    top = max([last] + [r["id"] for r in rows])
    return out, {"id": top, "keys": (pos["keys"] + [copy_key(r) for r in out])[-KEYS_KEPT:]}


def read_pos(path):
    """A mirror's `.pos`: {id, keys}; a bare number (a mirror begun on
    state.db, whose ids the API's are) is that id."""
    try:
        with open(path + ".pos") as f:
            p = json.loads(f.read() or "0")
    except (OSError, ValueError):
        p = 0
    if type(p) is int:
        return {"id": p, "keys": []}
    ok = isinstance(p, dict) and type(p.get("id")) is int and isinstance(p.get("keys"), list)
    return p if ok else {"id": 0, "keys": []}


def write_whole(path, text):
    """A file written whole or not at all: a reader never sees half of it."""
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


# the active rows read per GET .../messages (Hermes's cap), and the pages a
# sync reads back at most for the rows since the last id taken
PAGE = 500
PAGES = 10


def rows_since(sid, last, home=None):
    """The session's newest active rows, paged back (offset) while a page is
    full and holds no row at or below `last` (the last id mirrored: more
    than a page since, one long turn with no poll), at most PAGES pages; a
    new mirror (`last` 0) takes the newest page alone. None when the answer
    is another session's: Hermes resolves a session a compaction rotated
    to its tip, whose rows are the tip's own mirror's (each row once, AC-4)."""
    data, off = [], 0
    while True:
        q = f"/api/sessions/{sid}/messages?order=latest&limit={PAGE}" + (f"&offset={off}" if off else "")
        s, o = api("GET", q, home=home)
        if s != 200 or not isinstance(o, dict) or not isinstance(o.get("data"), list):
            raise Down(f"GET .../messages answered {s}")
        if o.get("session_id") not in (None, sid):
            return None
        data += o["data"]
        ids = [r["id"] for r in o["data"] if isinstance(r, dict) and type(r.get("id")) is int]
        off += PAGE
        if not last or len(o["data"]) < PAGE or not ids or min(ids) <= last or off >= PAGE * PAGES:
            return data


def sync(sid, state, home=None):
    """The session's mirror, brought up to date from the API's active rows
    (rows_since, new_rows): its path, or None (no such session, and no
    mirror kept). One writer at a time (a lock beside it); the API not
    usable (Down), or answering for another session, leaves the mirror as
    it was, still read."""
    if not is_sid(sid):
        return None
    path = mirror_path(sid, state)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        with open(path + ".lock", "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            s, sess = api("GET", f"/api/sessions/{sid}", home=home)
            if s != 200:
                return path if os.path.isfile(path) else None
            old = read_pos(path)
            data = rows_since(sid, old["id"], home)
            if data is None:
                return path if os.path.isfile(path) else None
            rows, pos = new_rows(data, old)
            model = str(session_of(sess).get("model") or "")
            with open(path, "a", encoding="utf-8") as f:
                for r in rows:
                    line = as_claude(r, model)
                    if line:
                        f.write(json.dumps(line, ensure_ascii=False) + "\n")
            if pos != old:
                write_whole(path + ".pos", json.dumps(pos))
        return path
    except (Down, OSError):
        return path if os.path.isfile(path) else None


# ---- Hermes's API server, Number One's way in (no1-hermes-api, ADR 0008) ----
# The profile's gateway listens on 127.0.0.1 (the seed's .env lines); a say
# is a run (POST /v1/runs), the mirror reads .../messages, a question is the
# newest run's pending_controls. Tested against a stand-in
# ($LCARS_HERMES_API): nothing here starts or restarts a gateway.

API_PORT = "8642"
RUNS_KEPT = 20
# a run's statuses that end it (gateway/platforms/api_server_run_idempotency.py,
# 0.22.6); `unknown` is not one: a crash's, the session's queue held behind it
DONE = ("completed", "failed", "cancelled", "interrupted")
SKIP_NOTE = '\nReply "skip" to skip this question.'
# loopback only, never through a proxy the environment names: the bearer goes nowhere else
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class Down(Exception):
    """The API not usable: refused, no key, a 401, a 5xx, a shape not
    known. Its words never hold the key."""


def api_key(home=None):
    """(API_SERVER_KEY or None, API_SERVER_PORT) from the profile's .env,
    read in this process: the key is never put in an argv or an
    environment passed on."""
    env = os.path.join(home or HERMES_HOME, ".env")
    return env_file_value("API_SERVER_KEY", env) or None, env_file_value("API_SERVER_PORT", env) or API_PORT


def api(method, path, body=None, headers=None, home=None, timeout=10, tries=1):
    """A bearer request to the API server -> (status, the JSON answer).
    `tries` 2: a connection dropped is tried once more (the say, under the
    same Idempotency-Key: one run either way). Down for no key, no
    connection, a 401, a 5xx or an answer that is not JSON."""
    key, port = api_key(home)
    if not key:
        raise Down("no API_SERVER_KEY in the profile's .env")
    base = os.environ.get("LCARS_HERMES_API") or f"http://127.0.0.1:{port}"
    if urllib.parse.urlsplit(base).hostname not in ("127.0.0.1", "localhost", "::1"):
        raise Down("the API is loopback only")
    h = dict(headers or {}, Authorization="Bearer " + key)
    if body is not None:
        h["Content-Type"] = "application/json"
    rq = urllib.request.Request(base.rstrip("/") + path, None if body is None else json.dumps(body).encode(), h,
                                method=method)
    for n in range(tries):
        try:
            with OPENER.open(rq, timeout=timeout) as r:
                status, raw = r.status, r.read()
            break
        except urllib.error.HTTPError as e:
            status, raw = e.code, e.read()
            break
        except (OSError, http.client.HTTPException) as e:
            if n + 1 >= tries:
                raise Down(f"the API on {base} does not answer ({type(e).__name__})") from None
    if status == 401 or status >= 500:
        raise Down(f"{method} {path.split('?')[0]} answered {status}")
    try:
        return status, json.loads(raw or b"null")
    except ValueError:
        raise Down(f"{method} {path.split('?')[0]} answered no JSON") from None


def session_of(o):
    """The session in an answer ({session: {...}}, or the row itself)."""
    o = o if isinstance(o, dict) else {}
    return o["session"] if isinstance(o.get("session"), dict) else o


def new_session(title, home=None):
    """A session of the API's (POST /api/sessions) titled `title`, or
    title-2, -3 when the title is taken (a 400 invalid_title): its id. Down
    unless the 201's session is the API's own (`source` api_server: a run
    on a session another surface made is a 409)."""
    for t in (title, title + "-2", title + "-3"):
        s, o = api("POST", "/api/sessions", {"title": t}, home=home)
        if s == 400 and ((o or {}).get("error") or {}).get("code") == "invalid_title":
            continue
        sess = session_of(o)
        if s != 201 or sess.get("source") != "api_server" or not is_sid(str(sess.get("id") or "")):
            raise Down(f"POST /api/sessions answered {s}, source {sess.get('source')}")
        return sess["id"]
    raise Down(f"POST /api/sessions: the title {title} and its next two taken")


def runs_path(sid, state):
    return mirror_path(sid, state) + ".runs.json"


def kept_runs(sid, state):
    """The runs said into a session, oldest first: [{run, key, at}]."""
    try:
        with open(runs_path(sid, state)) as f:
            runs = json.load(f)
    except (OSError, ValueError):
        return []
    return [r for r in runs if isinstance(r, dict) and isinstance(r.get("run"), str)] if isinstance(runs, list) else []


def edit_beside(sid, state, path, fn):
    """A file beside the mirror rewritten as the JSON of fn(), fn reading
    it under the mirror's lock (a say and the flusher's settle_lost at once)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(mirror_path(sid, state) + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        write_whole(path, json.dumps(fn()))


def edit_runs(sid, state, fn):
    """The run record rewritten by `fn`, the RUNS_KEPT newest kept."""
    edit_beside(sid, state, runs_path(sid, state), lambda: fn(kept_runs(sid, state))[-RUNS_KEPT:])


# how long a say whose answer was lost keeps its body for its key's next
# try: Hermes keeps a key 24 h
UNANSWERED_S = 24 * 3600


def unanswered(sid, state):
    """The says into a session whose answer was lost: {key: {body, at}}."""
    try:
        with open(mirror_path(sid, state) + ".unanswered.json") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if isinstance(v, dict) and isinstance(v.get("body"), dict)
            and isinstance(v.get("at"), int)} if isinstance(d, dict) else {}


def edit_unanswered(sid, state, fn):
    """The lost answers' record rewritten by `fn`, those over a key's life
    dropped, the RUNS_KEPT newest kept."""
    def edited():
        now = int(time.time())
        d = sorted(fn(unanswered(sid, state)).items(), key=lambda kv: kv[1]["at"])
        return dict([kv for kv in d if now - kv[1]["at"] < UNANSWERED_S][-RUNS_KEPT:])
    edit_beside(sid, state, mirror_path(sid, state) + ".unanswered.json", edited)


def say(sid, text, key, model, effort, state, home=None):
    """Words into a session as one run (POST /v1/runs) on `model` at
    `effort`, under `key` (Idempotency-Key: a say sent twice is one run,
    Hermes keeps a key 24 h); queued by Hermes behind a running turn. A
    model or effort off its list is a ValueError before any request. A 409
    for the key (idempotency_key_conflict: said before with another body,
    its answer lost and the resend's "held since" or pick changed) is that
    run, said already: None, as one run per slip (C6), so the flusher ticks
    it and goes on; any other 409 (a session the API did not make) is Down.
    A try whose answer is lost (Down: it may have been admitted) keeps its
    body (unanswered) for the key's next try, which sends it again whatever
    it was given - the "held since" or the pick changed - so Hermes replays
    the run it admitted and the run is kept (BUG-3); a key answered is let
    go. The run is kept (kept_runs): its id, never the bearer, never the
    text. -> the run's id."""
    if model not in MODELS or effort not in EFFORTS or not is_sid(sid):
        raise ValueError(f"a model is one of {', '.join(MODELS)}, an effort one of {', '.join(EFFORTS)}")
    lost = unanswered(sid, state).get(key)
    body = lost["body"] if lost else {"input": text, "session_id": sid, "model": model,
                                      "model_options": {"reasoning_effort": effort}}
    try:
        s, o = api("POST", "/v1/runs", body, {"Idempotency-Key": key}, home=home, tries=2)
    except Down:
        edit_unanswered(sid, state, lambda d: dict(d, **{key: {"body": body, "at": int(time.time())}}))
        raise
    if lost:
        edit_unanswered(sid, state, lambda d: {k: v for k, v in d.items() if k != key})
    if s == 409 and ((o or {}).get("error") or {}).get("code") == "idempotency_key_conflict":
        return None
    if s == 409:
        raise Down("not the API's session")
    run = (o or {}).get("run_id") if isinstance(o, dict) else None
    if s not in (200, 202) or not isinstance(run, str) or not ID_RE.match(run):
        raise Down(f"POST /v1/runs answered {s}")
    edit_runs(sid, state, lambda runs: [r for r in runs if r["run"] != run] + [{"run": run, "key": key,
                                                                                 "at": int(time.time())}])
    return run


def asking_run(sid, state, home=None):
    """(the id, the GET /v1/runs answer) of the newest kept run that waits
    on a question, or (None, None). Read newest first, the kept record
    (RUNS_KEPT) the bound: the says queued behind the run that asks (crew
    notes keep coming while its turn waits on the answer), an ended one, or
    one gone (a 404, expired) are passed over; the first with an open
    control is it, and one under way with none, or one ended, ends the look
    (a session's runs go one at a time, first in first out: none older
    asks). Down when the API is not usable."""
    for r in reversed(kept_runs(sid, state)):
        s, o = api("GET", f"/v1/runs/{r['run']}", home=home)
        o = o if s == 200 and isinstance(o, dict) else {}
        pc = o.get("pending_controls")
        if o.get("status") not in DONE and isinstance(pc, list) and pc and isinstance(pc[0], dict):
            return r["run"], o
        if o.get("status") == "running" or o.get("status") in DONE:
            break
    return None, None


def run_ask(sid, state, home=None):
    """The question the newest asking run waits on (asking_run), as the
    poll's `ask` (the shapes of lcars-ui/test/hermes_asks.json): an approval
    (approval_of), or a clarify's one open control as a one-question ask
    (Hermes opens them one at a time), its id the run's. None for no such
    run, a control of a shape not known, or the API down: the page's
    screen card."""
    try:
        run, o = asking_run(sid, state, home)
    except Down:
        return None
    c = o["pending_controls"][0] if run else {}
    if c.get("kind") == "approval":
        return approval_of(c)
    if c.get("kind") != "clarify" or type(c.get("execution_generation")) is not int:
        return None
    text = c.get("question")
    q = question_of({"qid": c.get("prompt_id"), "question": text.removesuffix(SKIP_NOTE) if isinstance(text, str)
                     else text, "choices": c.get("choices"), "multi_select": c.get("multi_select")}, {})
    return {"kind": "clarify", "id": run, "questions": [q]} if q else None


def answer(sid, state, text, home=None):
    """The page's answer (answer_ok: else ValueError, before any request)
    posted to the run that asks (asking_run): an approval's {request_id,
    execution_generation, choice}, a clarify's {request_id,
    execution_generation, answer}, its generation the open control's, a
    multi-select's list sent as a JSON array's text.
    LookupError (stale: "already answered") when no run asks, its open
    control is not the one answered (a clarify's id is its run's), or the
    POST is a 404 or a 409; Down for the rest."""
    b = answer_ok(text)
    if b is None:
        raise ValueError("an answer is a clarify's {kind, id, qid, answer} or an approval's {kind, id, gen, choice},"
                         " its choice one of " + ", ".join(CHOICES) + " (never always)")
    run, o = asking_run(sid, state, home)
    clarify = b["kind"] == "clarify"
    rid = b["qid"] if clarify else b["id"]
    c = next((c for c in (o or {}).get("pending_controls") or [] if isinstance(c, dict)
              and c.get("kind") == b["kind"] and c.get("prompt_id") == rid), None)
    if not c or clarify and b["id"] != run or type(c.get("execution_generation")) is not int:
        raise LookupError("already answered")
    body = ({"request_id": rid, "execution_generation": c["execution_generation"], "answer": clarify_text(b["answer"])}
            if clarify
            else {"request_id": rid, "execution_generation": b["gen"], "choice": b["choice"]})
    s, _ = api("POST", f"/v1/runs/{run}/{b['kind']}", body, home=home)
    if s in (404, 409):
        raise LookupError("already answered")
    if s != 200:
        raise Down(f"POST /v1/runs/{{run_id}}/{b['kind']} answered {s}")


def clarify_text(a):
    """A clarify's answer as Hermes takes it, a string alone (a list is a
    400): a multi-select's picks as the JSON array its own TUI sends
    (JSON.stringify), which clarify_tool's _clean_answer reads back as the
    list - a comma join would be one label."""
    return json.dumps(a, ensure_ascii=False, separators=(",", ":")) if isinstance(a, list) else a


def settle_lost(sid, state, home=None):
    """The kept runs settled after a gateway restart or crash (design.md,
    C3): one Hermes holds `unknown` (a crash cut its turn; the session's
    queue waits behind it) resolved by POST .../resolve-unknown, as
    Hermes's own Discard, so the says queued behind it run; one ended, or
    gone (a 404: expired), dropped from the record; one queued or running
    kept. Nothing is ever said again. -> how many were resolved."""
    n, gone = 0, set()
    for r in kept_runs(sid, state):
        s, o = api("GET", f"/v1/runs/{r['run']}", home=home)
        o = o if s == 200 and isinstance(o, dict) else {}
        if s == 404 or o.get("status") in DONE:
            gone.add(r["run"])
        elif o.get("status") == "unknown":
            body = {"admission_id": o.get("admission_id"), "execution_generation": o.get("execution_generation")}
            n += api("POST", f"/v1/runs/{r['run']}/resolve-unknown", body, home=home)[0] == 200
    if gone:
        edit_runs(sid, state, lambda runs: [r for r in runs if r["run"] not in gone])
    return n


# The question card's rules (no1-questions-in-chat): an approval's choices
# the page may send, in the card's order, never "always" (the spec's H1: a
# standing permission is given at the terminal)
CHOICES = ("once", "session", "deny")
REC = " (Recommended)"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")


def question_of(q, answers):
    """A clarify question as the page draws it, or None for a shape not
    known. Hermes puts "(Recommended)" on the first choice itself: taken off
    the words, said as `rec`, so the card marks it and the answer sent is
    the bare choice."""
    if not isinstance(q, dict) or not isinstance(q.get("qid"), str) or not isinstance(q.get("question"), str):
        return None
    ch = q.get("choices") or []
    if not isinstance(ch, list) or not all(isinstance(c, str) for c in ch):
        return None
    return {"qid": q["qid"], "text": q["question"],
            "choices": [c[:-len(REC)] if c.endswith(REC) else c for c in ch],
            "rec": bool(ch) and ch[0].endswith(REC), "multi": bool(q.get("multi_select")),
            "done": q["qid"] in answers}


def approval_of(p):
    if not isinstance(p, dict) or p.get("kind") != "approval" or not isinstance(p.get("prompt_id"), str) \
            or not isinstance(p.get("execution_generation"), int) or not isinstance(p.get("command"), str):
        return None
    offered = p.get("choices") if isinstance(p.get("choices"), list) else []
    ch = [c for c in CHOICES if c in offered]
    # none it knows (a renamed choice): None, the screen's card, never one with no button
    return {"kind": "approval", "id": p["prompt_id"], "gen": p["execution_generation"],
            "command": p["command"], "why": str(p.get("description") or ""), "choices": ch} if ch else None


def answer_ok(text):
    """The page's answer, its JSON checked before any request, or None: a
    clarify's {kind, id, qid, answer} (a string, or a multi-select's list),
    an approval's {kind, id, gen, choice}, the choice one of CHOICES."""
    try:
        b = json.loads(text)
    except ValueError:
        return None
    if not isinstance(b, dict) or not isinstance(b.get("id"), str) or not ID_RE.match(b["id"]):
        return None
    a = b.get("answer")
    words = isinstance(a, str) or isinstance(a, list) and all(isinstance(x, str) for x in a)
    if b.get("kind") == "clarify" and words and isinstance(b.get("qid"), str) and ID_RE.match(b["qid"]):
        return b
    if b.get("kind") == "approval" and b.get("choice") in CHOICES and type(b.get("gen")) is int:
        return b
    return None


def turn_end(h):
    """Whether an on_session_end payload is a turn's finalization (the
    canonical shape, with a turn id), not an exit's reduced one."""
    x = h.get("extra") if isinstance(h.get("extra"), dict) else {}
    return bool(x.get("turn_id")) or "completed" in x


# The researchers (docs/design/hermes-harness.md, slice 4): Number One's
# delegate_task subagents. A call's tool row answers {"delegation_id",
# "goals", ...}; each child is a session of its own in state.db (source
# 'subagent', parent_session_id the caller's, its first user row the goal),
# and Hermes writes a manifest beside each child's log in
# cache/delegation/live/<id>[-<n>]/. The manifest's statuses change only
# when the whole batch is in (update_manifest_statuses, 0.22.6), so a
# child's own state is its session's end; the manifest says which ended
# badly. Hermes prunes those folders after 7 days (LIVE_RETENTION_DAYS) and
# may prune state.db's sessions: each delegation is kept as a record beside
# the mirrors, and a settled one is read from it alone.
DELEG_RE = re.compile(r"^deleg_[A-Za-z0-9_-]{1,64}$")
DELEG_BAD = {"failed": "failed", "error": "failed", "timeout": "failed", "interrupted": "interrupted",
             "cancelled": "interrupted", "canceled": "interrupted", "stopped": "interrupted", "killed": "interrupted"}
WRITES = ("write_file", "patch")


def deleg_dir(state):
    return os.path.join(state, "hermes", "deleg")


def deleg_record(did, state):
    """A delegation's record as last kept, or None."""
    if not DELEG_RE.match(did or ""):
        return None
    try:
        with open(os.path.join(deleg_dir(state), did + ".json")) as f:
            r = json.load(f)
        return r if isinstance(r, dict) else None
    except (OSError, ValueError):
        return None


def deleg_keep(rec, state):
    """The record written whole or not at all, and only when it changed."""
    d = deleg_dir(state)
    os.makedirs(d, exist_ok=True)
    if deleg_record(rec["id"], state) == rec:
        return
    write_whole(os.path.join(d, rec["id"] + ".json"), json.dumps(rec, ensure_ascii=False))


def manifests(did, home=None):
    """The delegation's tasks from its manifests, by index: one folder, or
    one per unit (`<id>-1`, `<id>-2`, ...) when Hermes split the batch."""
    root = os.path.join(home or HERMES_HOME, "cache", "delegation", "live")
    tasks, model = {}, ""
    for d in [os.path.join(root, did)] + sorted(glob.glob(os.path.join(root, glob.escape(did) + "-*"))):
        try:
            with open(os.path.join(d, "manifest.json"), encoding="utf-8-sig") as f:
                m = json.load(f)
        except (OSError, ValueError):
            continue
        model = model or str(m.get("model") or "")
        for t in m.get("tasks") or []:
            if isinstance(t, dict) and isinstance(t.get("index"), int):
                tasks.setdefault(t["index"], t)
    return tasks, model


def child_file(c, sid):
    """The file a child wrote last (its notes, its report), or ""."""
    for r in c.execute("SELECT tool_calls FROM messages WHERE session_id = ? AND role = 'assistant' AND "
                       "tool_calls LIKE '%path%' ORDER BY id DESC LIMIT 40", (sid,)):
        try:
            calls = json.loads(r["tool_calls"] or "[]")
        except (TypeError, ValueError):
            continue
        for tc in reversed(calls if isinstance(calls, list) else []):
            f = (tc or {}).get("function") or {} if isinstance(tc, dict) else {}
            if f.get("name") not in WRITES:
                continue
            try:
                p = (json.loads(f.get("arguments") or "{}") or {}).get("path")
            except (TypeError, ValueError, AttributeError):
                p = None
            if isinstance(p, str) and p:
                return p
    return ""


def deleg_calls(c, sid):
    """The session's delegate_task calls that dispatched: (delegation id,
    the calling row's time, the call's place among the row's delegate_task
    calls, its goals, the time it answered), in order. A control call
    (action list, a steer) answers no delegation_id and is skipped."""
    ids = {}
    for r in c.execute("SELECT tool_call_id, content, timestamp FROM messages WHERE session_id = ? AND role = 'tool' "
                       "AND tool_name = 'delegate_task' ORDER BY id", (sid,)):
        try:
            o = json.loads(r["content"] or "{}")
        except (TypeError, ValueError):
            continue
        did = o.get("delegation_id") if isinstance(o, dict) else None
        if r["tool_call_id"] and isinstance(did, str) and DELEG_RE.match(did):
            ids[r["tool_call_id"]] = (did, [str(g) for g in o.get("goals") or [] if g], r["timestamp"])
    out = []
    if not ids:
        return out
    for r in c.execute("SELECT tool_calls, timestamp FROM messages WHERE session_id = ? AND role = 'assistant' AND "
                       "tool_calls LIKE '%delegate_task%' ORDER BY id", (sid,)):
        try:
            calls = json.loads(r["tool_calls"] or "[]")
        except (TypeError, ValueError):
            continue
        nth = 0
        for tc in calls if isinstance(calls, list) else []:
            if not isinstance(tc, dict) or ((tc.get("function") or {}).get("name")) != "delegate_task":
                continue
            hit = ids.get(tc.get("id"))
            if hit:
                out.append({"id": hit[0], "row_at": r["timestamp"], "nth": nth, "goals": hit[1], "at": hit[2]})
            nth += 1
    return out


def deleg_state(t, ended):
    """A child's state: the manifest's word for one that ended badly, else
    done once its session ended (or the manifest says so), else running."""
    s = str((t or {}).get("status") or "")
    if s in DELEG_BAD:
        return DELEG_BAD[s]
    return "done" if ended or s == "completed" else "running"


def delegations(sid, state, home=None):
    """The researchers Number One's session `sid` sent: each delegation as
    {id, at (the call's row, epoch), nth, model, state, tasks: [{i, goal,
    state, sid (the child's session, "" when not found), start, end, model,
    file}]}, oldest first; each kept (deleg_keep), and one settled read from
    its record. With state.db gone, the records that name `sid`."""
    if not is_sid(sid):
        return []
    c = connect(home)
    if not c:
        return deleg_kept(sid, state)
    out = []
    try:
        for call in deleg_calls(c, sid):
            old = deleg_record(call["id"], state)
            if old and old.get("state") != "running" and old.get("parent") == sid:
                out.append(old)
                continue
            tasks, model = manifests(call["id"], home)
            kids = [dict(k) for k in c.execute(
                "SELECT s.id, s.started_at, s.ended_at, s.model, (SELECT content FROM messages m WHERE "
                "m.session_id = s.id AND m.role = 'user' ORDER BY m.id LIMIT 1) AS goal FROM sessions s "
                "WHERE s.parent_session_id = ? AND s.source = 'subagent' AND s.started_at >= ? ORDER BY s.started_at",
                (sid, float(call["row_at"] or 0) - 5))]
            rows = []
            for i, goal in enumerate(call["goals"] or [str(t.get("goal") or "") for _, t in sorted(tasks.items())]):
                t = tasks.get(i) or {}
                k = next((k for k in kids if (k["goal"] or "").strip() == goal.strip()), None)
                if k:
                    kids.remove(k)
                prev = next((p for p in (old or {}).get("tasks") or [] if p.get("i") == i), {})
                rows.append({"i": i, "goal": goal, "sid": k["id"] if k else prev.get("sid", ""),
                             "state": deleg_state(t, k and k["ended_at"]) if k or t else prev.get("state", "running"),
                             "start": round(k["started_at"], 1) if k and k["started_at"] else prev.get("start", 0),
                             "end": round(k["ended_at"], 1) if k and k["ended_at"] else prev.get("end", 0),
                             "model": str(t.get("model") or (k and k["model"]) or model or prev.get("model", "")),
                             "file": (child_file(c, k["id"]) if k else "") or prev.get("file", "")})
            rec = {"id": call["id"], "parent": sid, "at": round(float(call["row_at"] or 0), 3), "nth": call["nth"],
                   "model": model or (old or {}).get("model", ""), "tasks": rows,
                   "state": "running" if any(r["state"] == "running" for r in rows) else "done"}
            try:
                deleg_keep(rec, state)
            except OSError:
                pass
            out.append(rec)
    except sqlite3.Error:
        return deleg_kept(sid, state)
    finally:
        c.close()
    return out or deleg_kept(sid, state)


def deleg_kept(sid, state):
    """The kept records of `sid`'s delegations, oldest first."""
    recs = [deleg_record(os.path.basename(p)[:-5], state) for p in glob.glob(os.path.join(deleg_dir(state), "deleg_*.json"))]
    return sorted((r for r in recs if r and r.get("parent") == sid), key=lambda r: r.get("at") or 0)


def researcher(child, state):
    """The delegation and task a child session is of, from the records:
    (record, task) or (None, None). Only a child a record names may be read
    through the poll: its session id is no conversation of Number One's."""
    if not is_sid(child):
        return None, None
    for p in glob.glob(os.path.join(deleg_dir(state), "deleg_*.json")):
        r = deleg_record(os.path.basename(p)[:-5], state)
        for t in (r or {}).get("tasks") or []:
            if t.get("sid") == child:
                return r, t
    return None, None
