"""The Antigravity CLI (`agy`) as a crew member's harness, beside Claude Code
(docs/design/crew-harnesses.md). Pure functions, no state of their own:
engineer.py calls them with what it knows (the brief, the secrets, its own
path) and does the starting, the hooks' work and the reading.

What agy gives, as tried on 1.4.12 (2026-11-03):
- the brief: a rule file, `.agents/rules/*.md` with `trigger: always_on`,
  in the workspace (24 KB a file; no --append-system-prompt-file);
- hooks: only from a `hooks.json` (`.agents/hooks.json` in the workspace,
  or ~/.gemini/config/, the captain's own), never from --settings, which
  refuses the key; events SessionStart, PreInvocation, PostInvocation,
  PreToolUse, PostToolUse, Stop, each with conversationId and
  transcriptPath on stdin, each answering a JSON object on stdout;
- permissions in --settings: deny rules `read_file(<path>)` and
  `write_file(<path>)` hold in every mode, even over a hook's allow;
  `command(regex:...)` denies did not stop a `cat` of the file, so commands
  are gated by our PreToolUse hook (gate()) instead;
- `toolPermission: always-proceed` runs every tool unprompted but what a
  deny names (--mode auto is refused for this account; its reviewer would
  ask, and nobody is at an engineer's screen to answer);
- the conversation as JSON lines, one per step, under
  brain/<id>/.system_generated/logs/transcript_full.jsonl;
- the model's effort in its slug (gemini-4-neon-high): --effort is a
  separate flag the slugs already decide. Since 2026-12-01 `agy models`
  lists no argon (a gemini-4-argon-high start ran as gemini-4-neon-high),
  and xhigh slugs for neon and hydrogen alone.
"""

import json
import os
import re

HOME = os.path.expanduser("~")
AGY_HOME = os.environ.get("LCARS_AGY_HOME") or os.path.join(HOME, ".gemini/antigravity-cli")
# by absolute path when there is one: herdr types the command into a tab
# whose PATH need not reach ~/.local/bin
AGY_BIN = os.environ.get("LCARS_AGY_BIN") or os.path.join(HOME, ".local/bin/agy")

# what `model` takes for an agy member: the bases of `agy models`' slugs
# (as listed 2026-12-02), or a whole slug (its effort then the slug's own)
MODELS = ("gemini-4-neon", "gemini-4-carbon", "gemini-4-hydrogen", "claude-opus-5-5", "claude-sonnet-5-5")
MODEL = os.environ.get("LCARS_AGY_MODEL") or "gemini-4-neon"
EFFORT = "high"
SLUG_EFFORTS = ("low", "medium", "high")
# the bases agy has an -xhigh slug for; the others' xhigh is their high
XHIGH = ("gemini-4-neon", "gemini-4-hydrogen")
SLUG_RE = re.compile(r"^(?:(%s)-(low|medium|high)|(%s)-xhigh)$"
                     % ("|".join(re.escape(m) for m in MODELS), "|".join(re.escape(m) for m in XHIGH)))

# the brief, and our hooks, in the worktree; kept out of git by .gitignore
RULE = ".agents/rules/lcars-brief.md"
HOOKS = ".agents/hooks.json"
HOOK_NAME = "lcars-crew"


def model_ok(m):
    return m in MODELS or bool(SLUG_RE.match(m or ""))


def slug(model, effort):
    """The slug agy is started on: a whole one as it is; a base with our
    effort as its suffix (xhigh is the -xhigh slug where agy has one,
    neon's and hydrogen's, and high elsewhere)."""
    if SLUG_RE.match(model or ""):
        return model
    model = model or MODEL
    if effort == "xhigh":
        return f"{model}-{'xhigh' if model in XHIGH else 'high'}"
    return f"{model}-{effort if effort in SLUG_EFFORTS else EFFORT}"


def transcript(sid, home=None):
    """A conversation's transcript, or None (not one of agy's, or not yet
    written)."""
    if not sid or not re.match(r"^[0-9a-f-]{36}$", sid):
        return None
    p = os.path.join(home or AGY_HOME, "brain", sid, ".system_generated/logs/transcript_full.jsonl")
    return p if os.path.isfile(p) else None


def rule(brief):
    """The brief as an always-on workspace rule."""
    return "---\ntrigger: always_on\n---\n\n" + brief.strip() + "\n"


def hooks(me, name):
    """The hooks.json of an agy member's worktree: every event through
    `engineer.py agy-hook <name> <event>`, which answers in agy's shape.
    PreToolUse always: it is the command gate (secrets, the danger
    scripts), and the heavy-command check when they take turns in the seat."""
    h = lambda ev: [{"type": "command", "command": f"{me} agy-hook {name} {ev}", "timeout": 10}]
    return {HOOK_NAME: {"SessionStart": h("SessionStart"), "PreInvocation": h("PreInvocation"),
                        "Stop": h("Stop"), "PreToolUse": [{"matcher": "*", "hooks": h("PreToolUse")}]}}


def settings(read_denies, write_denies, trusted=()):
    """--settings: tools run unprompted (nobody answers an engineer's
    screen), and agy's own deny rules on the secrets' files, read and write,
    which hold in every mode. A directory's rule covers what is under it.
    `trusted`: the worktree, so a first start asks no folder-trust question
    (a session's settings, never saved: the captain's list is untouched)."""
    deny = [f"read_file({p})" for p in read_denies] + [f"write_file({p})" for p in (*read_denies, *write_denies)]
    s = {"toolPermission": "always-proceed", "permissions": {"deny": deny}}
    if trusted:
        s["trustedWorkspaces"] = list(trusted)
    return s


def argv(model, conversation=None, add_dirs=(), settings_file=None, remote=True):
    """What follows `agy` in herdr's `agent start --kind agy`. A
    conversation id resumes it; without one agy begins a new one, whose id
    the SessionStart hook reports."""
    a = ["--model", model]
    if settings_file:
        a += ["--settings", settings_file]
    for d in add_dirs:
        a += ["--add-dir", d]
    if remote:
        a.append("--remote-control")
    if conversation:
        a += ["--conversation", conversation]
    return a


def gate(call, refused):
    """A PreToolUse hook's verdict on one tool call: the reason it is
    refused, or None. `refused`: (needle, why) pairs, each a string no
    argument of the call may contain. A name filter, not a sandbox: it
    stops the plain ways (`cat ~/.env`, the file viewer, a db-push.sh run),
    not a command built to hide a path."""
    try:
        args = json.dumps((call or {}).get("args") or {}, ensure_ascii=False)
    except (TypeError, ValueError):
        return "unreadable tool call"
    for needle, why in refused:
        if needle and needle in args:
            return why
    return None


# agy's tools by the names the console's chat words a tool call by
# (engToolWords: Bash, Read, Edit, ...), and the argument it shows
TOOLS = {"run_command": "Bash", "read_file": "Read", "view_file": "Read", "write_to_file": "Write",
         "write_file": "Write", "replace_file_content": "Edit", "multi_replace_file_content": "Edit",
         "grep_search": "Grep", "find_by_name": "Glob", "list_dir": "Glob", "read_url_content": "WebFetch",
         "read_url": "WebFetch", "search_web": "WebSearch"}


def tool_block(tc):
    """An agy tool call as Claude Code's tool_use block, for tool_line."""
    a = tc.get("args") or {}
    name = TOOLS.get(tc.get("name") or "", tc.get("name") or "tool")
    i = {"command": a.get("CommandLine"), "description": a.get("toolSummary"),
         "file_path": a.get("Path") or a.get("AbsolutePath") or a.get("TargetFile") or a.get("File"),
         "pattern": a.get("Query") or a.get("Pattern") or a.get("SearchPath"), "url": a.get("Url")}
    return {"type": "tool_use", "name": name, "input": {k: v for k, v in i.items() if isinstance(v, str) and v}}


REQ_RE = re.compile(r"<USER_REQUEST>\n?(.*?)\n?</USER_REQUEST>", re.S)


def user_text(content):
    """What the person typed, from agy's wrapped user step."""
    m = REQ_RE.search(content or "")
    return m.group(1) if m else (content or "")


def as_claude(o):
    """An agy transcript line as Claude Code's (type, message.content,
    timestamp, usage), so the poll, the last words and the context gauge
    read both alike; None for a step that is neither the person's message
    nor the model's."""
    if not isinstance(o, dict) or "step_index" not in o:
        return None
    t, at = o.get("type"), o.get("created_at")
    if t == "USER_INPUT" and o.get("source") == "USER_EXPLICIT":
        return {"type": "user", "timestamp": at, "message": {"content": user_text(o.get("content"))}}
    if t == "PLANNER_RESPONSE":
        c = []
        if str(o.get("content") or "").strip():
            c.append({"type": "text", "text": o["content"]})
        c += [tool_block(tc) for tc in o.get("tool_calls") or [] if isinstance(tc, dict)]
        u = {"input_tokens": int(o.get("input_tokens") or 0),
             "cache_read_input_tokens": int(o.get("cache_read_tokens") or 0)}
        return {"type": "assistant", "timestamp": at, "message": {"content": c, "usage": u, "model": ""}}
    return None


def last_message(path):
    """The model's last words in a transcript: the text of its last step
    that has any ("" when none)."""
    try:
        with open(path, "rb") as f:
            size = f.seek(0, 2)
            f.seek(max(0, size - (1 << 20)))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except (OSError, TypeError):
        return ""
    for ln in reversed(lines):
        if '"PLANNER_RESPONSE"' not in ln:
            continue
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        if str(o.get("content") or "").strip():
            return o["content"].strip()
    return ""
