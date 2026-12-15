"""OpenAI's Codex CLI (`codex`) as a crew member's harness, beside Claude Code
and agy (docs/design/crew-harnesses.md, "Codex"). Pure functions, no state
of their own: engineer.py calls them with what it knows (the brief, the
paths to keep from the member, its own path) and does the starting, the
hooks' work and the reading.

What codex gives, as tried on 0.177.4 with gpt-6.3-astra (2026-12-15):
- a config layer of our own: the worktree's .codex/config.toml, codex's
  project layer, read for every thread working there once the folder is
  trusted - by the TUI, embedded or attached to the captain's daemon, and by
  the daemon for his phone (Codex Remote). It carries the model's effort,
  the approval policy, the brief (`developer_instructions`) and the
  permission profile. The trust is the captain's config.toml's, which
  engineer.py edits for the codex worktrees' entries alone (trust_edit);
- a git worktree's project HOOKS are not its own .codex's: codex takes them
  from the main checkout's .codex/config.toml (the repository's root by its
  common dir), loaded once the worktree is trusted, the main checkout's own
  trust not needed (tried both ways). So the members' hooks are one block
  there (hooks_file, shared_hooks), each finding its member by the
  payload's cwd (engineer.py codex-hook -);
- a profile layer, `-p <name>` ($CODEX_HOME/<name>.config.toml), which
  carries hooks of its own wherever the folder is: the fallback start's
  (profile), codex's embedded app-server, as before Codex Remote;
- a real sandbox (bubblewrap): a permission profile's filesystem entries,
  "read", "write" or "none" by path, most specific winning. "none" holds in
  the kernel (`cat` answers Permission denied, a missing path cannot be
  made), so the secrets and the live journal are unreadable by any command,
  not only by a name filter. The sandbox has no user bus (systemd-run fails);
- no way out of a permission profile's sandbox for one command: an
  execpolicy `allow` rule ($CODEX_HOME/rules) only spares the question, and
  an escalation it approves still runs inside the profile (tried both ways,
  "never" and "on-request"). So the few engineer.py verbs that need the
  crew's login or a systemd unit (outside_call) are run by the PreToolUse
  hook, which codex runs outside the sandbox, and answered as its refusal's
  reason;
- hooks in Claude Code's shape: SessionStart, UserPromptSubmit, PreToolUse,
  Stop, with session_id, transcript_path, model, tool_name "Bash" and
  tool_input.command, Stop's last_assistant_message and stop_hook_active;
  a PreToolUse deny is Claude Code's hookSpecificOutput. Hooks not in the
  trusted list run only under --dangerously-bypass-hook-trust, which a start
  passes: the hooks are engineer.py's own, written by it at each start;
- the conversation as JSON lines, sessions/YYYY/MM/DD/rollout-<time>-<id>.jsonl,
  each {timestamp, type, payload}: response_item messages (user, assistant,
  developer), tool calls, and token_usage_record lines with OpenAI's usage
  (input_tokens counting the cached ones);
- no flag picks a new conversation's id: SessionStart reports it, and
  `codex resume <id>` resumes it.
"""

import contextlib
import glob
import json
import os
import re

HOME = os.path.expanduser("~")
CODEX_HOME = os.environ.get("LCARS_CODEX_HOME") or os.environ.get("CODEX_HOME") or os.path.join(HOME, ".codex")
# by absolute path: herdr types the command into a tab whose PATH need not
# reach ~/.local/bin
CODEX_BIN = os.environ.get("LCARS_CODEX_BIN") or os.path.join(HOME, ".local/bin/codex")

# what `model` takes for a codex member: the listed slugs of codex's
# models_cache.json as of 2026-12-15 (models_listed() reads the box's own)
MODELS = ("gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.2-astra", "gpt-6.1-terra", "gpt-6.1-sol", "gpt-6-astra",
          "gpt-6-sol", "gpt-6-luna", "gpt-5.6-luna")
MODEL = os.environ.get("LCARS_CODEX_MODEL") or "gpt-6.3-astra"
# model_reasoning_effort; codex has max, ultra and persistent beyond these,
# left out as the Claude crew's xhigh is their top
EFFORTS = ("low", "medium", "high", "xhigh")
EFFORT = "medium"

EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "Stop")
# PreToolUse runs the outside verbs (outside_call): room for a publish's
# answer, and for a keyed script's run (engineer.py's CODEX_KEYED_WAIT, a
# whole narration) with a minute to spare
HOOK_TIMEOUT = {"Stop": 120, "PreToolUse": 600}
SID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def profile_name(name):
    return "lcars-" + name


def profile_path(name, home=None):
    """The -p layer (profile) of the fallback start, in codex's home:
    written by it, removed by an attached start."""
    return os.path.join(home or CODEX_HOME, profile_name(name) + ".config.toml")


def layer_path(workdir):
    """The member's project layer: <worktree>/.codex/config.toml, which
    codex reads for every thread working in the worktree once the folder is
    trusted - the member's TUI, embedded or attached, and the captain's
    daemon for the phone (crew-harnesses.md, "Codex Remote")."""
    return os.path.join(workdir, ".codex", "config.toml")


def hooks_file(workdir):
    """Where codex reads the project hooks of a thread in `workdir`: the
    main checkout's .codex/config.toml for a git worktree, the folder's own
    for a plain repository (or no repository)."""
    import subprocess
    try:
        g = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=workdir,
                           capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        g = ""
    return layer_path(os.path.dirname(g) if g.endswith("/.git") else workdir)


def models_listed(home=None):
    """The model slugs codex lists on this box (its models_cache.json,
    visibility "list"), else MODELS."""
    try:
        with open(os.path.join(home or CODEX_HOME, "models_cache.json")) as f:
            d = json.load(f)
        ms = d.get("models") if isinstance(d, dict) else d
        got = tuple(m["slug"] for m in ms if isinstance(m, dict) and m.get("slug") and m.get("visibility") == "list")
        return got or MODELS
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return MODELS


def transcript(sid, home=None):
    """A conversation's rollout file, or None (not one of codex's, or not
    yet written)."""
    if not sid or not SID_RE.match(sid):
        return None
    hits = glob.glob(os.path.join(home or CODEX_HOME, "sessions", "*", "*", "*", f"rollout-*-{sid}.jsonl"))
    return sorted(hits)[-1] if hits else None


def toml_str(s):
    """A TOML basic string: JSON's escapes are TOML's for what json.dumps
    writes (it never writes \\/), control characters included."""
    return json.dumps(str(s), ensure_ascii=False).replace("\x7f", "\\u007f")  # DEL: TOML forbids it raw


def toml_key(k):
    return k if re.match(r"^[A-Za-z0-9_-]+$", k) else toml_str(k)


def toml_val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(toml_val(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{toml_key(k)} = {toml_val(x)}" for k, x in v.items()) + " }"
    return toml_str(v)


def fs_entries(workdir, writable, readonly, hidden, reopened=()):
    """The permission profile's filesystem table: everything readable, /tmp
    and the writable roots (the home folder, the worktree) writable, the
    read-only ones over them (the live checkout, codex's own config, which
    holds the rules and hooks that free a command), writable again under
    those (`reopened`: the live checkout's .git, where a worktree's commits
    land), and the hidden ones unreadable whole ("none": the secrets, the
    live journal). Most specific wins, so a path may be named under a
    broader one either way."""
    e = {":root": "read", ":tmpdir": "write", ":slash_tmp": "write"}
    for p in writable:
        e[p] = "write"
    e[os.path.join(workdir, ".codex")] = "read"
    for p in readonly:
        e[p] = "read"
    for p in reopened:
        e[p] = "write"
    for p in hidden:
        e[p] = "none"
    return e


# the hooks' member when one block serves them all: read from the payload's cwd
ANY = "-"


def hooks(me, name):
    """Every event through `engineer.py codex-hook <name> <event>`, as
    TOML's arrays of tables (`name` ANY: the member found by the cwd).
    Stop has room for the repo's stop gate (crew_settings' 120 s),
    PreToolUse for an outside verb's answer."""
    out = []
    for ev in EVENTS:
        out += [f"[[hooks.{ev}]]", f"[[hooks.{ev}.hooks]]", 'type = "command"',
                f"command = {toml_str(f'{me} codex-hook {name} {ev}')}",
                f"timeout = {HOOK_TIMEOUT.get(ev, 10)}", ""]
    return out


def shared_hooks(me):
    """hooks_file's text for the members' worktrees: every event, the
    member found by the cwd. Gitignored, LCARS's own (never the code's),
    rewritten by a codex member's start when it differs."""
    return "\n".join(["# written by engineer.py at a codex member's start: the codex worktrees' hooks",
                      "# (each finds its member by the cwd, and does nothing elsewhere): edits do not last",
                      ""] + hooks(me, ANY))


def layer(name, me, brief, effort, workdir, writable, readonly, hidden, reopened=(), env=None, mcp=None,
          hooked=True):
    """The member's config: the effort, nothing ever asked (nobody is at an
    engineer's screen: a command the sandbox refuses fails back to the
    model), the brief, the sandbox, network on (git, the journal's API, the
    web), the shell's environment (LCARS_ENG_NAME, as crew_settings gives a
    Claude member), fff as an MCP server, and (`hooked`) the member's own
    hooks. The project layer (layer_path) holds no hooks in a git worktree
    (shared_hooks has them) and no trust (trust_edit); profile() is it with
    both, for the fallback."""
    perm = profile_name(name)
    lines = [f"# written by engineer.py at each start of {name}: edits do not last", "",
             f"model_reasoning_effort = {toml_str(effort)}", 'approval_policy = "never"',
             f"default_permissions = {toml_str(perm)}", f"developer_instructions = {toml_str(brief)}", ""]
    lines += [f"[permissions.{toml_key(perm)}.filesystem]"]
    lines += [f"{toml_str(k)} = {toml_str(v)}"
              for k, v in fs_entries(workdir, writable, readonly, hidden, reopened).items()]
    lines += ["", f"[permissions.{toml_key(perm)}.network]", "enabled = true", ""]
    if env:
        lines += ["[shell_environment_policy]", f"set = {toml_val(dict(env))}", ""]
    if mcp:
        lines += ["[mcp_servers.fff]", f"command = {toml_str(mcp.get('command') or '')}",
                  f"args = {toml_val(list(mcp.get('args') or []))}", ""]
    return "\n".join(lines + (hooks(me, name) if hooked else []))


def profile(name, me, brief, effort, workdir, *a, **k):
    """The fallback's -p layer (profile_path): the layer with the member's
    own hooks and the worktree trusted, which codex's embedded app-server
    reads wherever the folder is - the harness as it was before Codex
    Remote, known good."""
    k["hooked"] = True
    return layer(name, me, brief, effort, workdir, *a, **k) + "\n".join(
        ["", f"[projects.{toml_str(workdir)}]", 'trust_level = "trusted"', ""])


SHELL_META = re.compile(r"[;&|<>`$(){}\n\\*?]")


def outside_call(h, scripts):
    """The argv of a command the hook runs outside the sandbox for the
    member, or None: a Bash call that is, word for word, one of `scripts`
    ({path: verbs}, matched by its absolute path or its ~ form, bare or
    after python3) with one of its verbs (verbs None: any arguments, none
    included), and nothing else - no chaining, pipe, redirect,
    substitution or glob, which the hook would not run."""
    ti = h.get("tool_input") if isinstance(h.get("tool_input"), dict) else {}
    cmd = str(ti.get("command") or "").strip()
    if h.get("tool_name") != "Bash" or not cmd or SHELL_META.search(cmd.replace("\"", "").replace("'", "")):
        return None
    try:
        import shlex
        words = shlex.split(cmd)
    except ValueError:
        return None
    if words and os.path.basename(words[0]) in ("python3", "python"):
        words = words[1:]
    if not words:
        return None
    path = os.path.expanduser(words[0])
    verbs = scripts.get(path, ())
    if verbs is not None and (len(words) < 2 or words[1] not in verbs):
        return None
    return [path, *words[1:]]


def trust_flag(workdir):
    """`-c` for the worktree trusted in one process alone (the session
    flags' layer): the embedded TUI and `codex sandbox`, which read the
    project layer without the captain's config.toml. The daemon takes no
    flag (`remote-control start` drops them), and an attached TUI asks its
    folder question against the daemon's config whatever it is given."""
    return "projects={" + toml_str(workdir) + '={trust_level="trusted"}}'


def argv(model, prof, resume=None, remote=False):
    """What follows `codex` in herdr's `agent start --kind codex`. Attached
    (`remote`), the TUI is a client of the captain's daemon, the phone's
    other window on the same thread, its trust the captain's config.toml's
    (trust_edit, written first); else codex's own embedded app-server on
    the -p layer `prof` (profile, the fallback). --dangerously-bypass-hook-trust either way:
    hooks run without a fingerprint if one is stale, and it marks a start
    of ours (launched_bare). A conversation's id resumes it; without one
    codex begins a new one, whose id SessionStart reports."""
    a = ["--remote", "unix://"] if remote else ["-p", prof]
    return a + ["-m", model, "--dangerously-bypass-hook-trust"] + (["resume", resume] if resume else [])


# ---- the captain's config.toml: the codex worktrees' trust -------------------
#
# The daemon, and a TUI attached to it, trust a folder only by the home's
# config.toml: no start flag reaches the managed daemon, and the attached
# TUI's folder and hook questions are answered by its Trust buttons, which
# write it. So engineer.py writes what those buttons would, and only that
# (the captain's word of 12-15, ask #32619): a `[projects."<worktree>"]`
# table's trust_level and a `[hooks.state."<key>"]` table's trusted_hash per
# hook of the worktree's layer. A targeted edit of the text, never a TOML
# library's rewrite: his keys, comments and order stay as they are.

TABLE_RE = re.compile(r"^\s*\[\[?.*\]\]?\s*(?:#.*)?$")


def _header(key_path):
    """A table header for dotted key parts, each part quoted if it must be."""
    return "[" + ".".join(toml_key(k) for k in key_path) + "]"


def _head_keys(line):
    """A table header line's key path (["hooks", "state", "<key>"]), read by
    TOML's own rules (quoting, escapes, spacing); None for an array of
    tables or a line that is no header."""
    import tomllib
    if line.lstrip().startswith("[["):
        return None
    try:
        t = tomllib.loads(line.strip() + "\n")
    except tomllib.TOMLDecodeError:
        return None
    keys = []
    while isinstance(t, dict) and len(t) == 1:
        k, t = next(iter(t.items()))
        keys.append(k)
    return keys if t == {} and keys else None


def _tables(lines):
    """(start, end, key path) of each table in lines: a header line up to
    the next header (end exclusive); the top before the first is no table."""
    heads = [i for i, ln in enumerate(lines) if TABLE_RE.match(ln) and not ln.lstrip().startswith("#")]
    return [(i, heads[n + 1] if n + 1 < len(heads) else len(lines), _head_keys(lines[i])) for n, i in enumerate(heads)]


def _set_in_table(lines, keys, key, value):
    """lines with `key = value` in the table at `keys`: its line replaced if
    the table has it, added under the header if not, the table added at the
    end if there is none. The rest untouched."""
    want = f"{key} = {toml_str(value)}"
    keyre = re.compile(r"^\s*" + re.escape(key) + r"\s*=")
    for start, end, head in _tables(lines):
        if head == keys:
            for i in range(start + 1, end):
                if keyre.match(lines[i]):
                    lines[i] = want
                    return lines
            lines.insert(start + 1, want)
            return lines
    if lines and lines[-1].strip():
        lines.append("")
    return lines + [_header(keys), want]


def _drop_tables(lines, gone):
    """lines without the tables `gone(key path)` is True for, when such a
    table holds only blank lines and keys of ours (trust_level,
    trusted_hash); a table with anything else in it (a key or comment of
    his) loses only our lines."""
    ours = re.compile(r"^\s*(trust_level|trusted_hash)\s*=")
    for start, end, head in reversed(_tables(lines)):
        if not head or not gone(head):
            continue
        body = lines[start + 1:end]
        if all(not ln.strip() or ours.match(ln) for ln in body):
            del lines[start:end]
        else:
            lines[start + 1:end] = [ln for ln in body if not ours.match(ln)]
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def trust_edit(text, workdir, hashes, hooks_at):
    """config.toml's text with `workdir` trusted and exactly `hashes`
    ({hook key: "sha256:..."}) trusted of the hooks file `hooks_at`: a
    missing entry added, a changed fingerprint replaced, one of the file's
    that is no longer a hook dropped; nothing else moved. `hashes` None
    takes the worktree's trust out (a dismissed member) and every
    fingerprint of `hooks_at`, unless that is None (the file still serves
    other members)."""
    lines = text.split("\n")
    if text.endswith("\n"):
        lines = lines[:-1]
    mine = (hooks_at or "\0") + ":"

    def gone(keys):
        if keys == ["projects", workdir]:
            return hashes is None
        return len(keys) == 3 and keys[:2] == ["hooks", "state"] and keys[2].startswith(mine) \
            and keys[2] not in (hashes or {})
    lines = _drop_tables(lines, gone)
    if hashes is not None:
        lines = _set_in_table(lines, ["projects", workdir], "trust_level", "trusted")
        for k, v in sorted(hashes.items()):
            lines = _set_in_table(lines, ["hooks", "state", k], "trusted_hash", v)
    return "\n".join(lines) + ("\n" if lines else "")


def _held(cfg, hooks_at):
    mine = hooks_at + ":"
    return {k: (v or {}).get("trusted_hash") for k, v in ((cfg.get("hooks") or {}).get("state") or {}).items()
            if k.startswith(mine)}


def trust_held(cfg, workdir, hashes, hooks_at):
    """Whether a parsed config.toml holds what trust_edit writes: `workdir`
    trusted and exactly `hashes` of `hooks_at` (or, `hashes` None, the
    worktree untrusted and nothing of `hooks_at` unless it is None): the
    edit's check, and the test of whether a write is needed at all."""
    proj = ((cfg.get("projects") or {}).get(workdir) or {}).get("trust_level")
    if hashes is None:
        return proj is None and not (hooks_at and _held(cfg, hooks_at))
    return proj == "trusted" and _held(cfg, hooks_at) == dict(hashes)


def without_trust(cfg, workdirs, hooks_at):
    """A parsed config.toml less every entry trust_edit may write for
    `workdirs` and the hooks file `hooks_at`: what must come out of an
    edit unchanged."""
    import copy
    c = copy.deepcopy(cfg)
    for w in workdirs:
        p = c.get("projects")
        if isinstance(p, dict) and isinstance(p.get(w), dict):
            p[w].pop("trust_level", None)
            if not p[w]:
                p.pop(w)
            if not p:
                c.pop("projects")
    st = (c.get("hooks") or {}).get("state")
    if hooks_at and isinstance(st, dict):
        for k in [k for k in st if k.startswith(hooks_at + ":")]:
            st[k].pop("trusted_hash", None)
            if not st[k]:
                st.pop(k)
        if not st:
            c["hooks"].pop("state")
        if not c["hooks"]:
            c.pop("hooks")
    return c


def hook_hashes(workdir, timeout=20):
    """{hook key: fingerprint} of the project hooks a thread in `workdir`
    runs (hooks_file's), as codex computes them (the key
    `<file>:<event>:<i>:<j>`, the fingerprint "sha256:..."):
    asked of a short-lived `codex app-server` over stdio, on an empty codex
    home of its own (deleted after) with the worktree trusted by flag - the
    captain's home is never read for it. {} when codex does not answer."""
    import shutil
    import subprocess
    import tempfile
    import time
    home = tempfile.mkdtemp(prefix="lcars-codex-hash-")
    p = None
    try:
        p = subprocess.Popen([CODEX_BIN, "app-server", "--listen", "stdio://", "-c", trust_flag(workdir)],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                             env={**os.environ, "CODEX_HOME": home}, cwd=home)
        for m in ({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "lcars", "version": "1"}}},
                  {"method": "initialized"}, {"id": 2, "method": "hooks/list", "params": {"cwds": [workdir]}}):
            p.stdin.write(json.dumps(m) + "\n")
        p.stdin.flush()
        # a line at a time until the answer, each wait bounded by what is left
        import select
        end = time.time() + timeout
        while select.select([p.stdout], [], [], max(0.0, end - time.time()))[0]:
            ln = p.stdout.readline()
            if not ln:
                break
            try:
                m = json.loads(ln)
            except ValueError:
                continue
            if isinstance(m, dict) and m.get("id") == 2:
                return {h["key"]: h["currentHash"] for d in (m.get("result") or {}).get("data") or []
                        for h in d.get("hooks") or []
                        if h.get("key") and h.get("currentHash") and h.get("source") == "project"}
        return {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}
    finally:
        if p:
            p.kill()
            p.wait()
            for f in (p.stdin, p.stdout):
                with contextlib.suppress(OSError):
                    f.close()
        shutil.rmtree(home, ignore_errors=True)


def daemon_socket(home=None):
    """The captain's app-server daemon's control socket (a websocket over a
    unix socket): what `codex --remote unix://` and the phone's relay use."""
    return os.path.join(home or CODEX_HOME, "app-server-control", "app-server-control.sock")


def daemon_up(home=None):
    """Whether the daemon answers on its socket (a connect, nothing sent)."""
    import socket
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(2)
    try:
        s.connect(daemon_socket(home))
        return True
    except OSError:
        return False
    finally:
        s.close()



def daemon_ask(method, params, home=None, timeout=20):
    """One JSON-RPC call to the daemon over its socket - a websocket over a
    unix socket, so a handshake, then masked text frames out and plain ones
    back (stdlib: no websocket library on the box) - after initialize.
    Its result, or None (no daemon, an error, no answer in time)."""
    import base64
    import socket
    import struct
    import time
    end = time.time() + timeout
    s = socket.socket(socket.AF_UNIX)
    buf = b""

    def need(n):
        nonlocal buf
        while len(buf) < n:
            s.settimeout(max(0.01, end - time.time()))
            d = s.recv(65536)
            if not d:
                raise EOFError
            buf += d
        got, buf = buf[:n], buf[n:]
        return got

    def send(m):
        data, mask = json.dumps(m).encode(), os.urandom(4)
        n = len(data)
        head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n)
                                if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n))
        s.sendall(head + mask + bytes(c ^ mask[i % 4] for i, c in enumerate(data)))

    try:
        s.settimeout(timeout)
        s.connect(daemon_socket(home))
        key = base64.b64encode(os.urandom(16)).decode()
        s.sendall(f"GET / HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                  f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        while b"\r\n\r\n" not in buf:
            s.settimeout(max(0.01, end - time.time()))  # the whole call under one deadline
            d = s.recv(4096)
            if not d:
                return None
            buf += d
        head, buf = buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            return None
        send({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "lcars", "version": "1"}}})
        sent, part = False, b""
        while time.time() < end:
            b1, b2 = need(2)
            n = b2 & 0x7f
            n = struct.unpack(">H", need(2))[0] if n == 126 else struct.unpack(">Q", need(8))[0] if n == 127 else n
            mask = need(4) if b2 & 0x80 else None
            data = need(n)
            if mask:
                data = bytes(c ^ mask[i % 4] for i, c in enumerate(data))
            if b1 & 0x0f in (0, 1, 2):  # a message in fragments: joined until FIN
                part += data
                if not b1 & 0x80:
                    continue
                data, part = part, b""
            elif b1 & 0x0f == 9:  # a ping: its pong
                mask = os.urandom(4)
                s.sendall(bytes([0x8a, 0x80 | len(data)]) + mask + bytes(c ^ mask[i % 4] for i, c in enumerate(data)))
                continue
            if b1 & 0x0f == 8:
                return None
            try:
                m = json.loads(data)
            except ValueError:
                continue
            if not isinstance(m, dict) or "method" in m:
                continue
            if m.get("id") == 1 and not sent:
                send({"method": "initialized"})
                send({"id": 2, "method": method, "params": params})
                sent = True
            elif m.get("id") == 2:
                return m.get("result")
        return None
    except (OSError, EOFError, ValueError, struct.error):
        return None
    finally:
        s.close()


def daemon_hooks(workdir, home=None):
    """The project hooks the daemon lists for a thread in `workdir`
    (hooks/list's entries: key, eventName, command, trustStatus), or None
    when it does not answer."""
    r = daemon_ask("hooks/list", {"cwds": [workdir]}, home)
    if not isinstance(r, dict):
        return None
    return [h for d in r.get("data") or [] for h in d.get("hooks") or [] if h.get("source") == "project"]


def hooked(listed, me):
    """Whether hooks/list's entries hold every event's hook of ours (`me`
    codex-hook - <event>), trusted: what a member's start must see before
    attaching it - never a member without its gate."""
    # the event's name is preToolUse over the socket, pre_tool_use in a key
    ok = {(str(h.get("eventName")).replace("_", "").lower(), h.get("command")) for h in listed or []
          if h.get("trustStatus") == "trusted" and h.get("enabled", True)}
    return all((ev.lower(), f"{me} codex-hook {ANY} {ev}") in ok for ev in EVENTS)


SHELL_NET = re.compile(r"(?:^|[\s;&|(`$])(ssh|scp|sftp|rsync)(?=\s|$)")


def gate(h, refused):
    """A PreToolUse payload's verdict: the reason it is refused, or None.
    `refused`: (needle, why) pairs no part of the tool's input may contain;
    and a remote shell (ssh, scp, sftp, rsync) as a command word. A name
    filter over a sandbox that already hides the secrets: it says why, and
    stops a danger script by name."""
    try:
        args = json.dumps(h.get("tool_input") or {}, ensure_ascii=False)
    except (TypeError, ValueError):
        return "unreadable tool call"
    for needle, why in refused:
        if needle and needle in args:
            return why
    cmd = (h.get("tool_input") or {}).get("command") if isinstance(h.get("tool_input"), dict) else None
    if isinstance(cmd, str) and SHELL_NET.search(cmd):
        return "a remote shell (ssh, scp, sftp, rsync): the captain's alone (CLAUDE.local.md)"
    return None


def deny(why):
    """PreToolUse's refusal, in Claude Code's words (codex reads them)."""
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": why}}


PATCH_FILE = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$", re.M)


def patched_files(h):
    """The files an apply_patch call writes (its *** Add/Update/Delete File:
    lines), for the gate files' check; [] for any other tool."""
    ti = h.get("tool_input")
    text = json.dumps(ti, ensure_ascii=False) if not isinstance(ti, str) else ti
    text = text.replace("\\n", "\n")
    return [m.strip().strip('"') for m in PATCH_FILE.findall(text)]


EXEC_CMD = re.compile(r"""exec_command\(\{\s*cmd\s*:\s*("(?:[^"\\]|\\.)*")""")


def tool_block(p):
    """A rollout tool call as Claude Code's tool_use block, for the poll's
    tool line: a command run through codex's exec as Bash, a patch as Edit."""
    name, raw = p.get("name") or "tool", p.get("input") if "input" in p else p.get("arguments")
    raw = raw if isinstance(raw, str) else json.dumps(raw or {})
    m = EXEC_CMD.search(raw)
    if m:
        try:
            return {"type": "tool_use", "name": "Bash", "input": {"command": json.loads(m.group(1))}}
        except ValueError:
            pass
    f = PATCH_FILE.search(raw.replace("\\n", "\n"))
    if f or name == "apply_patch":
        return {"type": "tool_use", "name": "Edit", "input": {"file_path": f.group(1).strip() if f else ""}}
    return {"type": "tool_use", "name": name, "input": {}}


# what codex puts in the user's turn that the person did not type
INJECTED = ("<environment_context>", "# AGENTS.md instructions", "<user_instructions>", "<turn_aborted>")


def as_claude(o):
    """A rollout line as Claude Code's (type, message.content, timestamp,
    usage), so the poll, the last words and the context gauge read both
    alike; None for a line that is none of the person's words, the model's
    or a usage record."""
    if not isinstance(o, dict) or not isinstance(o.get("payload"), dict) or "ordinal" not in o and "type" not in o:
        return None
    t, p, at = o.get("type"), o["payload"], o.get("timestamp")
    if t == "token_usage_record":
        u = p.get("usage") or {}
        cached = int(u.get("cached_input_tokens") or 0)
        return {"type": "assistant", "timestamp": at, "message": {"content": [], "model": p.get("model") or "", "usage": {
            "input_tokens": max(0, int(u.get("input_tokens") or 0) - cached), "cache_read_input_tokens": cached}}}
    if t != "response_item":
        return None
    pt = p.get("type")
    if pt == "message" and p.get("role") == "user":
        txt = "\n".join(c.get("text") or "" for c in p.get("content") or [] if isinstance(c, dict)
                        and c.get("type") == "input_text")
        if not txt.strip() or txt.lstrip().startswith(INJECTED):
            return None
        return {"type": "user", "timestamp": at, "message": {"content": txt}}
    if pt == "message" and p.get("role") == "assistant":
        c = [{"type": "text", "text": x.get("text")} for x in p.get("content") or []
             if isinstance(x, dict) and x.get("type") == "output_text" and str(x.get("text") or "").strip()]
        return {"type": "assistant", "timestamp": at, "message": {"content": c, "model": ""}} if c else None
    if pt in ("custom_tool_call", "function_call", "local_shell_call"):
        return {"type": "assistant", "timestamp": at, "message": {"content": [tool_block(p)], "model": ""}}
    return None


def is_root(h):
    """Whether a hook's session is the member's own, not a subagent's: its
    rollout's session_meta says thread_source "user". A rollout not yet
    written (or unreadable) counts as theirs."""
    try:
        with open(str(h.get("transcript_path") or ""), "rb") as f:
            meta = json.loads(f.readline() or b"{}").get("payload") or {}
    except (OSError, ValueError, AttributeError):
        return True
    return meta.get("thread_source", "user") == "user"


def is_line(o):
    """Whether a parsed transcript line is a codex rollout line."""
    return isinstance(o, dict) and "payload" in o and o.get("type") in (
        "session_meta", "response_item", "event_msg", "turn_context", "token_usage_record", "world_state",
        "compacted")


def last_message(path):
    """The model's last words in a rollout: its last assistant message's
    text ("" when none)."""
    try:
        with open(path, "rb") as f:
            size = f.seek(0, 2)
            f.seek(max(0, size - (1 << 20)))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except (OSError, TypeError):
        return ""
    for ln in reversed(lines):
        if '"assistant"' not in ln:
            continue
        try:
            c = as_claude(json.loads(ln))
        except ValueError:
            continue
        if c and c["type"] == "assistant":
            t = "".join(b.get("text") or "" for b in c["message"]["content"] if b.get("type") == "text").strip()
            if t:
                return t
    return ""
