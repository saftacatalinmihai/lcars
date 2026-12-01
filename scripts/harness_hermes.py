"""Hermes (NousResearch's agent harness) as Number One's harness, beside
Claude Code (docs/design/hermes-harness.md, slice 2). Number One's alone:
the profile `no1` (scripts/no1_hermes_seed.py) holds its brief (SOUL.md),
memory, skills, the guard and the hooks that call engineer.py. Functions
with no state of their own but the mirror files below: engineer.py starts,
types and reads, and calls these with what it knows.

What Hermes gives, as tried on 0.22.6 (2026-11-03):
- a named session: `hermes -p no1 chat --tui --continue <title>
  --create-if-missing` resumes the session titled so, or makes it (titles
  are unique in the profile's state.db); herdr starts it as kind `hermes`;
- the conversation in the profile's state.db (SQLite, WAL): `sessions`
  (id, title, model, parent_session_id when a compaction rotates the id -
  and when a delegate_task subagent, a branch or a /new reset is made from
  it: CONTINUES tells the compaction's child apart) and `messages` (one row per user, assistant and tool message, appended
  in id order; an assistant row's tool calls as OpenAI-style JSON);
- shell hooks in the profile's config.yaml: `pre_llm_call` once per turn
  before the loop (its stdout is joined into the user message: we print
  nothing), `on_session_end` at each turn's finalization (with turn_id;
  the exits send a reduced shape without it), `on_session_start`. There is
  no `agent_end`: on_session_end is the turn's end. stdin is
  {hook_event_name, session_id, cwd, extra: {...}}. The gateway and the
  dashboard's chat run the same hooks for their own sessions, which are
  not the herdr tab's and are told apart by the session's title.
- no per-message usage in state.db (messages.token_count is NULL, the
  sessions row holds lifetime totals): the context gauge is the
  `post_api_request` hook's instead (no1_hermes_ctx.py, context_tokens).

The poll reads Claude Code's transcripts as JSON lines by byte offset, so a
Hermes session is mirrored into one (sync): each new row of state.db, in id
order, appended as Claude Code's line, and the last id taken kept beside
it. The mirror only grows, so the poll's offsets hold.
"""

import fcntl
import glob
import hashlib
import json
import os
import re
import sqlite3
import time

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
# what the session-scope `/reasoning <level>` takes and the plugin sends on
# as claude's --effort (directsdk.py clamps to these; Hermes's own "ultra"
# would be clamped, so it is not offered)
EFFORTS = ("none", "low", "medium", "high", "xhigh", "max")
EVENTS = ("pre_llm_call", "on_session_start", "on_session_end")
# the context gauge's hook, after each model call (no1_hermes_ctx.py)
CTX_EVENT = "post_api_request"
UUID_RE = re.compile(r"^[0-9a-f-]{36}$")
SID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{5,127}$")
SYNC_ROWS = 5000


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


def switch_cmds(want_effort, effort_set):
    """The session-scope slash command that brings a running session to
    the level asked for: `/reasoning` only when the level asked was not yet
    set on it, never anything else (a word outside the list is no
    command). The model goes by the gateway instead (gateway_argv): no
    dialog to answer, and nothing typed for it."""
    return ["/reasoning " + want_effort] if want_effort in EFFORTS and want_effort != effort_set else []


# The gateway that runs the profile's turns (hermes-harness.md, slice 2):
# its `claude -p` children are the model calls. An argv says what was asked
# of one call, not who answered: a call refused (429) is followed by the
# fallback's, so the answer is last_turn's.
GATEWAY_UNIT = os.environ.get("LCARS_HERMES_GATEWAY_UNIT") or f"hermes-gateway-{PROFILE}"
GATEWAY_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hermes_gateway.py")


def gateway_argv(op, sid, *args):
    """scripts/hermes_gateway.py <op> <sid> [args] under Hermes's own Python
    (the launcher's venv; cProfile runs a file, its numbers to /dev/null),
    or None for a session id or an op it does not take."""
    if op not in ("model", "show", "answer") or not is_sid(sid) or any(a not in MODELS for a in args):
        return None
    return [HERMES_BIN, "--run-module", "cProfile", "-o", os.devnull, GATEWAY_SCRIPT, op, sid, *args]


TURN_RE = re.compile(r"conversation turn: session=(\S+) model=(\S+)")
FELL_RE = re.compile(r"Fallback activated: (\S+) → (\S+)")
LIMIT_RE = re.compile(r"You've reached your [^.]*limit")


def last_turn(sid, home=None, tail=2 * 1024 * 1024):
    """A session's last turn, from the tail of the profile's agent.log:
    {model, fell_to, why} - the model the turn started on, the one a
    fallback moved it to ("" when none did) and the upstream's words for
    why. None when the tail holds no turn of it. The only record of who
    answered: the sessions row and the usage table carry the fallback's
    name with nothing saying it is one."""
    try:
        with open(os.path.join(home or HERMES_HOME, "logs", "agent.log"), "rb") as f:
            f.seek(max(0, f.seek(0, 2) - tail))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return None
    turn, why = None, ""
    for line in lines:
        m = TURN_RE.search(line)
        if m and m.group(1) == sid:
            turn, why = {"model": m.group(2), "fell_to": "", "why": ""}, ""
            continue
        if turn is None:
            continue
        m = LIMIT_RE.search(line)
        if m:
            why = m.group(0)
        m = FELL_RE.search(line)
        if m and sid in line:
            turn["fell_to"], turn["why"] = m.group(2), why
    return turn


def flag(args, name):
    """`--name value` (or `--name=value`) of an argv, "" when absent."""
    for i, a in enumerate(args):
        if a == name and i + 1 < len(args):
            return args[i + 1]
        if a.startswith(name + "="):
            return a[len(name) + 1:]
    return ""


def runs(gateway_pid, proc="/proc"):
    """The gateway's model calls running now: each `claude -p` child of
    `gateway_pid` as {pid, model, effort}, in pid order."""
    found = []
    try:
        pids = sorted(int(d) for d in os.listdir(proc) if d.isdigit())
    except OSError:
        return found
    for pid in pids:
        try:
            with open(os.path.join(proc, str(pid), "stat")) as f:
                ppid = int(f.read().rsplit(")", 1)[1].split()[1])
            if ppid != gateway_pid:
                continue
            with open(os.path.join(proc, str(pid), "cmdline"), "rb") as f:
                args = [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
        except (OSError, ValueError, IndexError):
            continue
        if args and os.path.basename(args[0]) == "claude" and "-p" in args:
            found.append({"pid": pid, "model": flag(args, "--model"), "effort": flag(args, "--effort")})
    return found


def session(sid, home=None):
    """A session's row as a dict, or None."""
    c = connect(home)
    if not c:
        return None
    try:
        r = c.execute("SELECT id, title, model, parent_session_id, started_at, ended_at, source FROM sessions "
                      "WHERE id = ?", (sid,)).fetchone()
        return dict(r) if r else None
    except sqlite3.Error:
        return None
    finally:
        c.close()


# A child row that continues its parent through a compaction, as Hermes's
# own forward step reads it (_CHAIN_STEP_SQL in hermes_state_compression.py,
# 0.22.6): the parent ended with end_reason 'compression', and the child is
# no fork - not marked _delegate_from (a delegate_task subagent, which is
# also source 'subagent'), _branched_from (a branch) or _reset_from (/new)
# in its model_config, and not a tool's session. Every child keeps
# parent_session_id, and the subagents of a live session are its children
# while it runs: when any child was followed as a compaction, the newest
# subagent was taken for Number One, its hooks' turns filed as Number
# One's (its JSON final answer in the room), Number One's own turns
# dropped as another session's, and the poll's mirror and the context
# gauge read the subagent's.
_MC = "(CASE WHEN json_valid(child.model_config) THEN child.model_config ELSE '{}' END)"
CONTINUES = ("parent.end_reason = 'compression' AND COALESCE(child.source, '') NOT IN ('subagent', 'tool')"
             + "".join(f" AND json_extract({_MC}, '$.{m}') IS NULL"
                       for m in ("_delegate_from", "_branched_from", "_reset_from")))


def by_title(title, home=None):
    """The session a title names now: the titled one, then its compaction's
    continuation (CONTINUES: a compaction that rotates the id leaves the
    old one as parent), followed down - never a subagent, branch or reset
    child. Several continuations (a retried compaction): Hermes's order, a
    compacted one first, then a live one, then the newest. None when there
    is none."""
    c = connect(home)
    if not c:
        return None
    try:
        r = c.execute("SELECT id FROM sessions WHERE title = ?", (title,)).fetchone()
        sid = r and r["id"]
        seen = set()
        while sid and sid not in seen:
            seen.add(sid)
            k = c.execute("SELECT child.id FROM sessions parent JOIN sessions child "
                          f"ON child.parent_session_id = parent.id WHERE parent.id = ? AND {CONTINUES} "
                          "ORDER BY CASE WHEN child.end_reason = 'compression' THEN 0 "
                          "WHEN child.ended_at IS NULL THEN 1 ELSE 2 END, child.started_at DESC, child.id DESC "
                          "LIMIT 1", (sid,)).fetchone()
            if not k:
                break
            sid = k["id"]
        return sid
    except sqlite3.Error:
        return None
    finally:
        c.close()


def lineage(sid, home=None, depth=50):
    """A session's ancestors through compactions, nearest first: up while
    each step is a compaction's (CONTINUES). A subagent's, a branch's or a
    reset's parent is another conversation, never its ancestor here: the
    hooks read `old in lineage(sid)` as "sid is old compacted"."""
    c = connect(home)
    if not c:
        return []
    out = []
    try:
        while sid and len(out) < depth:
            r = c.execute("SELECT parent.id FROM sessions child JOIN sessions parent "
                          f"ON parent.id = child.parent_session_id WHERE child.id = ? AND {CONTINUES}",
                          (sid,)).fetchone()
            sid = r and r["id"]
            if sid:
                out.append(sid)
    except sqlite3.Error:
        pass
    finally:
        c.close()
    return out


def fresh_start(sid, home=None):
    """Where the conversation behind a session began: (compressions, the
    started_at of its first session). Each compaction hop of its lineage
    (CONTINUES) is one compression; the first session is the one that did
    not begin as a compaction's child - a fresh start (a refresh's new named
    session, a clear). (0, None) when the session is not in state.db."""
    up = lineage(sid, home)
    row = session(up[-1] if up else sid, home)
    return len(up), (row or {}).get("started_at")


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


def argv(model, title, profile=None):
    """What follows `hermes` in herdr's `agent start --kind hermes`. No
    effort: the TUI refuses `--reasoning` (hermes 0.22.6: "Unsupported
    --tui options: --reasoning. No session was started."), so it is the
    profile's `agent.reasoning_effort` (no1_hermes_seed.py)."""
    return ["-p", profile or PROFILE, "chat", "--tui", "-m", model, "--continue", title, "--create-if-missing"]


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
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        json.dump(rec, f)
    os.replace(tmp, path)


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
    try:
        calls = json.loads(row.get("tool_calls") or "[]")
    except (TypeError, ValueError):
        calls = []
    c += [tool_block(tc) for tc in calls if isinstance(tc, dict)] if isinstance(calls, list) else []
    return {"type": "assistant", "timestamp": at, "message": {"content": c, "model": model or ""}}


def sync(sid, state, home=None):
    """The session's mirror, brought up to date from state.db: its path, or
    None (no such session, and no mirror kept). One writer at a time (a
    lock beside it); a state.db that cannot be read leaves the mirror as it
    was, still read."""
    if not is_sid(sid):
        return None
    path = mirror_path(sid, state)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    c = connect(home)
    if not c:
        return path if os.path.isfile(path) else None
    try:
        with open(path + ".lock", "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            try:
                with open(path + ".pos") as f:
                    pos = int(f.read().strip() or 0)
            except (OSError, ValueError):
                pos = 0
            s = c.execute("SELECT model FROM sessions WHERE id = ?", (sid,)).fetchone()
            if not s and not os.path.isfile(path):
                return None
            model = (s and s["model"]) or ""
            rows = c.execute("SELECT id, role, content, tool_calls, timestamp FROM messages WHERE session_id = ? "
                             "AND id > ? ORDER BY id LIMIT ?", (sid, pos, SYNC_ROWS)).fetchall()
            if rows or not os.path.isfile(path):
                with open(path, "a", encoding="utf-8") as f:
                    for r in rows:
                        o = as_claude(dict(r), model)
                        if o:
                            f.write(json.dumps(o, ensure_ascii=False) + "\n")
                if rows:
                    with open(path + ".pos.tmp", "w") as f:
                        f.write(str(rows[-1]["id"]))
                    os.replace(path + ".pos.tmp", path + ".pos")
        return path
    except (sqlite3.Error, OSError):
        return path if os.path.isfile(path) else None
    finally:
        c.close()


def last_message(sid, home=None, wait=5.0):
    """The model's last words in a session: the newest assistant row with
    text. At a turn's end the final row may land a moment after the hook
    fires: while the newest row is not an assistant's with no tool calls
    left, it is waited for, at most `wait` seconds."""
    end = time.time() + wait
    while True:
        c = connect(home)
        if not c:
            return ""
        try:
            last = c.execute("SELECT role, tool_calls FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT 1",
                             (sid,)).fetchone()
            r = c.execute("SELECT content FROM messages WHERE session_id = ? AND role = 'assistant' AND "
                          "TRIM(COALESCE(content, '')) <> '' ORDER BY id DESC LIMIT 1", (sid,)).fetchone()
        except sqlite3.Error:
            return ""
        finally:
            c.close()
        done = last is not None and last["role"] == "assistant" and not (last["tool_calls"] or "").strip("[] ")
        if done or time.time() >= end:
            return (r["content"] if r else "").strip()
        time.sleep(0.5)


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
    tmp = os.path.join(d, f".{rec['id']}.{os.getpid()}.tmp")
    with open(tmp, "w") as f:
        json.dump(rec, f, ensure_ascii=False)
    os.replace(tmp, os.path.join(d, rec["id"] + ".json"))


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
