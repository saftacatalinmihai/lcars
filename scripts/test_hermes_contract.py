#!/usr/bin/env python3
"""What of Hermes our scripts lean on, checked against a Hermes at a path
(docs/design/hermes-harness.md, "The upgrade drill"; hermes-reuse.md,
slice 3). Hermes ships ~450 commits a day with no changelog, and several
of the surfaces below are private: this test names, one by one, what an
upgrade would break before the captain's `hermes update` lands it.

  python3 scripts/test_hermes_contract.py [--hermes ROOT] [--static]

ROOT is a Hermes install's source tree (default `$LCARS_HERMES_ROOT`, else
~/.hermes/hermes-agent); none there is a SKIP, so a checkout on a box
without Hermes passes. Two parts:

- static, read only, from ROOT's source: the hook names and the payload
  keys our hooks read (no1_hermes_guard.py, engineer.py hermes-hook,
  no1_hermes_ctx.py), the shell hooks' payload and block shapes, the API
  server's routes Number One's client uses (no1-hermes-api);
- live (skipped by --static, or when ROOT has no launcher), on a scratch
  HERMES_HOME under ~/.cache/lcars-scratch/hermes-pin/ with a stand-in
  model on loopback: one `chat -q` turn (the hooks' real payloads, every
  SQL statement left in harness_hermes.py - the streamed reply's and the
  researchers' - prepared against the state.db it makes), then the API
  server's part
  (docs/features/no1-hermes-api/spec.md, AC-1's lines a-n): `hermes
  gateway run` with the API server on a free loopback port and a key the
  test makes (never printed), the seed's lines for the `api_server`
  platform, a TUI under a private tmux socket; ~3 minutes, a job.

Nothing of a live profile is read or written; every process on the
scratch home is stopped and the home deleted at the end. Each failure is
one line naming what moved; exit 1 if any.
"""

import argparse
import contextlib
import glob
import json
import os
import re
import secrets
import shlex
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testguard  # noqa: E402,F401 - the seed loads engineer.py: scratch state, no journal
import harness_hermes as H  # noqa: E402
import no1_hermes_seed as S  # noqa: E402

DEFAULT_ROOT = os.environ.get("LCARS_HERMES_ROOT") or os.path.expanduser("~/.hermes/hermes-agent")
SCRATCH = os.path.expanduser("~/.cache/lcars-scratch/hermes-pin")
FAILS = []

# the hooks the API's client reads (design.md, flow 5), and all the no1
# profile's config.yaml sets (no1_hermes_seed.config_sets)
API_HOOKS = ("api_request_error", "post_compaction")
HOOKS = tuple(dict.fromkeys(("pre_tool_call",) + H.EVENTS + (H.CTX_EVENT,) + API_HOOKS))
# the API server's routes Number One's client uses (no1-hermes-api, design.md)
ROUTES = (("POST", "/api/sessions"), ("GET", "/api/sessions/{session_id}/messages"),
          ("POST", "/v1/runs"), ("GET", "/v1/runs/{run_id}"),
          ("POST", "/v1/runs/{run_id}/approval"), ("POST", "/v1/runs/{run_id}/clarify"),
          ("POST", "/v1/runs/{run_id}/resolve-unknown"))
# the seed's lines for the API platform, its own values (no1_hermes_seed)
API_TOOLSETS = json.loads(dict(S.config_sets(H.PROFILE, SCRATCH))["platform_toolsets.api_server"])
OFF_TOOLSETS = S.OFF_TOOLSETS
OFF_TOOLS = ("execute_code", "computer_use")  # their tools (toolsets.py)
# where Hermes says how long it honours an Idempotency-Key (design.md, C6)
IDEM = "gateway/platforms/api_server_run_idempotency.py"
DONE = ("completed", "failed", "cancelled", "interrupted")
SECRETS = []  # the scratch API key: never printed (check and dump take it out)


def dump(text):
    for k in SECRETS:
        text = text.replace(k, "<key>")
    print(text, flush=True)  # a job's log shows the lines as they come


def check(ok, what):
    dump(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)
    return ok


def src(root, *globs):
    """The text of ROOT's files matching the globs, tests and caches left out."""
    out = []
    for g in globs:
        for p in sorted(glob.glob(os.path.join(root, g), recursive=True)):
            if "/tests/" in p or "__pycache__" in p or not os.path.isfile(p):
                continue
            with open(p, encoding="utf-8", errors="replace") as f:
                out.append(f.read())
    return "\n".join(out)


def call_site(text, hook, kwargs):
    """Whether some `invoke_hook("hook", ...)` call in text passes every kwarg."""
    for m in re.finditer(r'"%s",' % re.escape(hook), text):
        body = text[m.end():m.end() + 2500]
        if all(re.search(r"\b%s=" % k, body) for k in kwargs):
            return True
    return False


def static(root):
    agent = src(root, "agent/**/*.py", "model_tools.py", "run_agent.py", "hermes_cli/lifecycle.py")
    plugins = src(root, "hermes_cli/plugins.py")
    for h in HOOKS:
        check(f'"{h}"' in plugins, f"hook {h}: a valid hook name (hermes_cli/plugins.py)")
        check(f'"{h}"' in agent, f"hook {h}: fired by the agent")
    # lcars-live's (scripts/no1_hermes_live): Number One's reply as it streams
    check('"on_stream_delta"' in plugins, "plugin hook on_stream_delta (lcars-live)")
    # the kwargs each payload carries that we read (in `extra`, by the bridge)
    check(call_site(agent, "on_session_end", ("session_id", "turn_id", "completed")),
          "on_session_end passes session_id, turn_id, completed (H.turn_end, engineer.py hermes-hook)")
    check(call_site(agent, "pre_llm_call", ("session_id", "model")), "pre_llm_call passes session_id, model")
    check(call_site(agent, "post_api_request", ("session_id", "usage", "response_model")),
          "post_api_request passes session_id, usage, response_model (no1_hermes_ctx.py)")
    check(bool(re.search(r"def _usage_summary_for_api_request_hook", src(root, "run_agent.py", "agent/**/*.py")))
          and "prompt_tokens" in src(root, "agent/usage*.py", "agent/**/usage*.py", "run_agent.py", "agent/agent_*.py"),
          "post_api_request's usage carries prompt_tokens")
    sh = src(root, "agent/shell_hooks.py")
    for k in ("hook_event_name", "tool_name", "tool_input", "session_id", "extra"):
        check(f'"{k}"' in sh, f"shell hook payload key {k} (agent/shell_hooks.py)")
    check(bool(re.search(r'\("decision", "reason"', sh)), "shell hook block dialect {decision: block, reason} (the guard)")
    check(bool(re.search(r"\bfail_closed\b", sh)), "shell hook fail_closed (the guard's)")
    # the API server (slice 6)
    api = src(root, "gateway/platforms/api_server*.py")
    for verb, path in ROUTES:
        check(f'("{verb}", "{path}"' in api, f"API route {verb} {path}")
    # a clarify's answer a string alone, a multi-select's a JSON array's text (H.clarify_text)
    check("not isinstance(response['answer'], str)" in src(root, "gateway/session_pending_controls.py"),
          "POST .../clarify takes its answer as a string only (gateway/session_pending_controls.py)")
    check(bool(re.search(r"def _clean_answer\(.*?json\.loads\(raw\)", src(root, "tools/clarify_tool.py"), re.S)),
          "a multi-select's answer read as a JSON array's text (tools/clarify_tool.py _clean_answer)")
    # the update check the seed turns off (no1_hermes_seed: updates.check)
    check(bool(re.search(r'get\("updates"\)[^\n]*get\("check"\) is False', src(root, "hermes_cli/source_check.py"))),
          "config updates.check: false stops the passive update check")
    # max_turns, slice 2's cap
    check('"max_turns"' in src(root, "hermes_cli/config_defaults.py") and "max_iterations_reached" in agent,
          "config agent.max_turns and its max_iterations_reached exit")


# ---- live: a scratch home, one CLI turn, then the API server ------------------

# the stand-in's scripts (kill.md, rounds 1-3), by a word in the turn's last
# user message, on a call that offers tools and has no tool result yet
QUESTIONS = [{"question": "Which colour?", "choices": ["red", "blue"]},
             {"question": "Which sizes?", "choices": ["small", "large"], "multi_select": True},
             {"question": "Any note for the label?"}]
SCRIPTS = (("APPROVE", "terminal", {"command": "rm -rf /tmp/lcars-contract-nothing-here"}),
           ("ENV", "terminal", {"command": "env"}),
           ("CLARIFY", "clarify", {"questions": QUESTIONS}),
           ("BIG", "read_file", {"path": "/etc/hostname"}),
           ("host name", "read_file", {"path": "/etc/hostname"}))
SLOW_S = 8  # SLOW's model call: long enough to send a second say into it
LIMITED = "standin-p"  # the model the stand-in answers 429, as a plan's limit
FALLBACK = "standin-fb"
MODELS = ("standin", LIMITED, FALLBACK, "standin-b")


def last_user(msgs):
    """The turn's last user message as text, and whether a tool result
    follows it (the turn's second call)."""
    users = [i for i, m in enumerate(msgs) if m.get("role") == "user"]
    if not users:
        return "", False
    text = msgs[users[-1]].get("content")
    if isinstance(text, list):
        text = " ".join(p.get("text", "") for p in text if isinstance(p, dict))
    return str(text or ""), any(m.get("role") == "tool" for m in msgs[users[-1]:])


class Model(BaseHTTPRequestHandler):
    """A stand-in model (OpenAI chat completions) scripted by SCRIPTS; SLOW
    sleeps first, LIMITED is refused 429, anything else (a title, a
    summary, a turn's last call) is text naming the model asked. Every
    request is kept in REQS: the model, the last user message, the tools
    offered, the messages and the body."""

    REQS = []
    LOCK = threading.Lock()

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.reply({"object": "list", "data": [{"id": m, "object": "model", "owned_by": "test"} for m in MODELS]})

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        msgs = req.get("messages") or []
        last, tooled = last_user(msgs)
        tools = [((t.get("function") or {}).get("name") or "") for t in req.get("tools") or []]
        with self.LOCK:
            self.REQS.append({"model": req.get("model"), "last": last, "tools": tools, "msgs": msgs, "body": req,
                              "t": time.time()})
            n = len(self.REQS)
        if req.get("model") == LIMITED:
            return self.reply({"error": {"message": "You have reached your limit (stand-in)", "type": "rate_limit_error",
                                         "code": "rate_limit_exceeded"}}, 429, {"Retry-After": "600"})
        call = None
        if tools and not tooled:
            if "SLOW" in last:
                time.sleep(SLOW_S)
            call = next(((name, args) for word, name, args in SCRIPTS if word in last), None)
        if call:
            msg = {"role": "assistant", "content": None, "tool_calls": [{"id": f"call_{n}", "type": "function", "function": {
                "name": call[0], "arguments": json.dumps(call[1])}}]}
        else:
            text = "CONTRACT-OK" if "CONTRACT-OK" in last else f"REPLY-{n} to [{last[:40]}] by {req.get('model')}"
            msg = {"role": "assistant", "content": text}
        # BIG says its context is near full, for a compaction after its tool
        pt = 150000 if "BIG" in last and call else 500 + 20 * len(msgs)
        self.answer(req, msg, {"prompt_tokens": pt, "completion_tokens": 5, "total_tokens": pt + 5})

    def answer(self, req, msg, usage):
        fin = "tool_calls" if msg.get("tool_calls") else "stop"
        base = {"id": "c", "created": int(time.time()), "model": req.get("model") or "standin"}
        if not req.get("stream"):
            return self.reply(dict(base, object="chat.completion", usage=usage,
                                   choices=[{"index": 0, "message": msg, "finish_reason": fin}]))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        delta = dict(msg)
        if delta.get("tool_calls"):
            delta["tool_calls"] = [dict(delta["tool_calls"][0], index=0)]
        for ch in ({"delta": delta, "finish_reason": None}, {"delta": {}, "finish_reason": fin}):
            self.wfile.write(b"data: " + json.dumps(dict(base, object="chat.completion.chunk",
                                                         choices=[dict(index=0, **ch)])).encode() + b"\n\n")
        self.wfile.write(b"data: " + json.dumps(dict(base, object="chat.completion.chunk", choices=[],
                                                     usage=usage)).encode() + b"\n\ndata: [DONE]\n\n")

    def reply(self, obj, status=200, headers=None):
        body = json.dumps(obj).encode()
        self.send_response(status)
        for k, v in dict(headers or {}, **{"Content-Type": "application/json"}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Quiet(ThreadingHTTPServer):
    """A SLOW call outliving the gateway that made it writes to a closed
    socket: not a failure of anything checked."""

    def handle_error(self, request, client_address):
        pass


def reqs_for(word):
    """The tooled model calls of the turn whose last user message holds word."""
    return [x for x in list(Model.REQS) if x["tools"] and word in x["last"]]


def tool_results(word):
    out = []
    for x in reqs_for(word):
        out += [str(m.get("content")) for m in x["msgs"] if m.get("role") == "tool"]
    return "\n".join(out)


RECORDER = """import json, sys
with open(sys.argv[1], "a") as f:
    f.write(json.dumps({"event": sys.argv[2], "payload": json.load(sys.stdin)}) + "\\n")
print("{}")
"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def scratch_pids(home):
    """The processes whose HERMES_HOME is exactly `home`."""
    pids = []
    for env in glob.glob("/proc/[0-9]*/environ"):
        try:
            with open(env, "rb") as f:
                if f"HERMES_HOME={home}".encode() in f.read().split(b"\0"):
                    pids.append(int(env.split("/")[2]))
        except (OSError, ValueError):
            continue
    return pids


def stop_scratch(home):
    """The processes a scratch home left running: the CLI starts the home's
    gateway on demand (--idle-exit, gateway_runtime_start.py) and it lives on
    after the turn; the API part's gateway and TUI."""
    pids = scratch_pids(home)
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for pid in pids:
            with contextlib.suppress(OSError):
                os.kill(pid, sig)
        end = time.time() + 5
        while time.time() < end and any(os.path.exists(f"/proc/{p}") for p in pids):
            time.sleep(0.2)
    return pids


def harness_sql():
    """Every SQL statement harness_hermes.py runs, read from its source."""
    with open(os.path.join(HERE, "harness_hermes.py")) as f:
        text = f.read()
    found = re.findall(r'"((?:SELECT|WITH) [^"]*(?:"\s*\n\s*"[^"]*)*)"', text)
    return [re.sub(r'"\s*\n\s*"', "", s) for s in found]


def hooks_of(rec):
    """The recorded hooks, as (event, payload), in order."""
    out = []
    with contextlib.suppress(OSError, ValueError):
        for line in open(rec):
            x = json.loads(line)
            out.append((x["event"], x["payload"]))
    return out


def turn_config(tmp, rec, port):
    hook = lambda ev: [{"command": f"{sys.executable} {tmp}/rec.py {rec} {ev}", "timeout": 30}]  # noqa: E731
    hooks = {ev: hook(ev) for ev in HOOKS}
    hooks["pre_tool_call"][0]["matcher"] = "read_file"
    return {"model": {"default": "standin", "provider": "custom", "api_key": "standin",
                      "base_url": f"http://127.0.0.1:{port}/v1"},
            "agent": {"max_turns": 5}, "hooks": hooks, "hooks_auto_accept": True,
            "updates": {"check": False}, "auxiliary": {"background_review": {"enabled": False}}}


def write_config(home, cfg):
    with open(os.path.join(home, "config.yaml"), "w") as f:
        json.dump(cfg, f)  # JSON is YAML


def turn(launcher, tmp, home, rec):
    """Today's `chat -q` turn and its lines; the session id it made, or ""."""
    env = dict(os.environ, HERMES_HOME=home)
    r = subprocess.run([launcher, "chat", "-q", "Read the host name, then say CONTRACT-OK."], cwd=tmp, env=env,
                       capture_output=True, text=True, timeout=180)
    if not check(r.returncode == 0, f"live: a turn ran on the scratch home (exit {r.returncode})"):
        dump((r.stdout + r.stderr)[-1500:])
        return ""
    events = {}
    for ev, p in hooks_of(rec):
        events.setdefault(ev, []).append(p)
    for h in HOOKS:
        if h not in API_HOOKS:
            check(bool(events.get(h)), f"live: hook {h} fired")
    sid = next((p.get("session_id") for p in events.get("on_session_end", []) if p.get("session_id")), "")
    check(H.is_sid(sid), f"live: on_session_end names its session ({sid[:20]}...)")
    tool = (events.get("pre_tool_call") or [{}])[0]
    check(tool.get("tool_name") == "read_file" and isinstance(tool.get("tool_input"), dict)
          and tool["tool_input"].get("path") == "/etc/hostname", "live: pre_tool_call's tool_name and tool_input")
    end = (events.get("on_session_end") or [{}])[-1]
    check(H.turn_end(end), "live: on_session_end is a turn's end by H.turn_end (extra.turn_id / completed)")
    check(str((end.get("extra") or {}).get("model") or "") == "standin", "live: on_session_end's extra.model")
    usage = [((p.get("extra") or {}).get("usage") or {}) for p in events.get("post_api_request", [])]
    check(any(isinstance(u.get("prompt_tokens"), int) and u["prompt_tokens"] > 0 for u in usage),
          "live: post_api_request's extra.usage.prompt_tokens (the context gauge)")
    state_db(home)
    return sid


def state_db(home):
    db = H.db_path(home)
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    except sqlite3.Error as e:
        check(False, f"live: state.db opens ({e})")
        return
    with con:
        for q in harness_sql():
            try:
                con.execute("EXPLAIN " + q, [None] * q.count("?"))
                check(True, f"live: state.db prepares harness SQL: {q[:70]}")
            except sqlite3.Error as e:
                check(False, f"live: state.db refuses harness SQL ({e}): {q[:90]}")
    con.close()


def live(root):
    launcher = os.path.join(root, ".hermes", "bin", "hermes")
    if not os.access(launcher, os.X_OK):
        print(f"SKIP live: no launcher at {launcher}")
        return
    os.makedirs(SCRATCH, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="run-", dir=SCRATCH)
    srv = Quiet(("127.0.0.1", free_port()), Model)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    home, rec = os.path.join(tmp, "home"), os.path.join(tmp, "hooks.jsonl")
    try:
        os.makedirs(home)
        with open(os.path.join(tmp, "rec.py"), "w") as f:
            f.write(RECORDER)
        cfg = turn_config(tmp, rec, srv.server_address[1])
        write_config(home, cfg)
        sid = turn(launcher, tmp, home, rec)
        stop_scratch(home)
        if sid:
            api(launcher, root, tmp, rec, cfg, sid)
    finally:
        srv.shutdown()
        stop_scratch(home)
        left = scratch_pids(home)
        shutil.rmtree(tmp, ignore_errors=True)
        check(not left and not os.path.exists(tmp), f"live: no process left on the scratch home ({left}), the home deleted")


# ---- the API server (no1-hermes-api, AC-1's lines a-n) ----------------------

class Api:
    """A bearer request to the scratch gateway's API server -> (status, obj);
    0 and None when nothing answers."""

    def __init__(self, port, key):
        self.port, self.key = port, key

    def __call__(self, method, path, body=None, headers=None, timeout=30):
        h = dict(headers or {}, Authorization="Bearer " + self.key)
        if body is not None:
            h["Content-Type"] = "application/json"
        rq = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method, headers=h,
                                    data=None if body is None else json.dumps(body).encode())
        try:
            with urllib.request.urlopen(rq, timeout=timeout) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            with contextlib.suppress(ValueError):
                return e.code, json.loads(e.read() or b"null")
            return e.code, None
        except (OSError, ValueError):
            return 0, None

    def say(self, text, sid, key=None, **extra):
        """POST /v1/runs -> (status, run id)."""
        s, o = self("POST", "/v1/runs", dict(extra, input=text, session_id=sid),
                    {"Idempotency-Key": key} if key else None)
        return s, (o or {}).get("run_id", "") if isinstance(o, dict) else ""

    def run(self, run_id):
        s, o = self("GET", f"/v1/runs/{run_id}")
        return o if s == 200 and isinstance(o, dict) else {}

    def wait(self, run_id, until=None, timeout=90):
        """The run once `until(run)` (default: settled), or as last seen."""
        until = until or (lambda o: o.get("status") in DONE)
        end, o = time.time() + timeout, {}
        while time.time() < end:
            o = self.run(run_id)
            if until(o):
                break
            time.sleep(0.5)
        return o

    def rows(self, sid):
        """GET .../messages, the session's active rows oldest first (the
        mirror's read: no include_compacted), as the API gives them."""
        s, o = self("GET", f"/api/sessions/{sid}/messages?order=oldest&limit=500")
        data = (o or {}).get("data") if s == 200 and isinstance(o, dict) else None
        return [r for r in data or [] if isinstance(r, dict)]


def session_of(o):
    o = o if isinstance(o, dict) else {}
    return o.get("session") if isinstance(o.get("session"), dict) else o


def write_env(home, port, key):
    """The API server's lines as the seed writes them (no1_hermes_seed.API_ENV)
    on a free port, 0600; the fallback's key for the stand-in."""
    lines = dict(S.API_ENV, API_SERVER_PORT=port, API_SERVER_KEY=key, STANDIN_KEY="standin")
    fd = os.open(os.path.join(home, ".env"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write("".join(f"{k}={v}\n" for k, v in lines.items()))


def api_config(cfg):
    """The turn's config with what the API part needs: approvals asked,
    compaction early, a fallback for LIMITED, the TUI's first-run question
    answered, the /v1 drain at a restart short (Hermes's default waits 30 s)."""
    base = cfg["model"]["base_url"]
    return dict(cfg, model=dict(cfg["model"], context_length=200000),
                agent={"max_turns": 6, "api_max_retries": 1, "cron_drain_timeout": 2},
                approvals={"mode": "manual"}, gateway={"standalone": True},
                telemetry={"shared_metrics": {"enabled": False, "send": False, "offer_version": 2}},
                compression={"threshold_tokens": 3000, "protect_last_n": 2},
                fallback_providers=[{"provider": "custom", "model": FALLBACK, "base_url": base, "key_env": "STANDIN_KEY"}])


def gateway(launcher, home, tmp, a):
    """`hermes gateway run` on the scratch home, once /health answers."""
    with open(os.path.join(tmp, "gateway.log"), "ab") as log:
        p = subprocess.Popen([launcher, "gateway", "run"], cwd=tmp, env=dict(os.environ, HERMES_HOME=home),
                             stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    end = time.time() + 240
    while time.time() < end and p.poll() is None and a("GET", "/health", timeout=3)[0] != 200:
        time.sleep(1)
    if not check(p.poll() is None and a("GET", "/health")[0] == 200, "api: the gateway's API server answers GET /health"):
        with open(os.path.join(tmp, "gateway.log"), errors="replace") as f:
            dump(f.read()[-2000:])
    return p


def stop_gateway(p, sigs=((signal.SIGTERM, 60), (signal.SIGKILL, 10))):
    """SIGTERM, as systemd's restart, SIGKILL after a minute; or `sigs`
    (a crash: SIGKILL at once)."""
    for sig, wait in sigs:
        with contextlib.suppress(OSError):
            os.killpg(p.pid, sig)
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.wait(wait)
            return


def seed_lines(launcher, home, cfg):
    """The seed's lines for the api_server platform: clarify added to its
    toolset, code_execution and computer_use off (no1_hermes_seed)."""
    write_config(home, dict(cfg, platform_toolsets={"api_server": API_TOOLSETS}))
    r = subprocess.run([launcher, "tools", "disable", "--platform", "api_server", *OFF_TOOLSETS], cwd=home,
                       env=dict(os.environ, HERMES_HOME=home), capture_output=True, text=True, timeout=120)
    check(r.returncode == 0, f"api: the seed's lines: platform_toolsets.api_server, tools disable --platform api_server "
          f"{' '.join(OFF_TOOLSETS)} (exit {r.returncode})")


def tui_start(launcher, home, tmp, sid):
    """`hermes chat --tui --resume SID` under a private tmux socket."""
    sock = f"lcars-contract-{os.getpid()}"
    cmd = shlex.join(["env", f"HERMES_HOME={home}", launcher, "chat", "--tui", "--resume", sid])
    subprocess.run(["tmux", "-L", sock, "new-session", "-d", "-x", "220", "-y", "60", "-c", tmp, cmd],
                   capture_output=True, timeout=30)
    return sock


def screen(sock):
    r = subprocess.run(["tmux", "-L", sock, "capture-pane", "-p", "-J", "-S", "-500"],
                       capture_output=True, text=True, timeout=10)
    return r.stdout


def screen_shows(sock, text, timeout):
    end = time.time() + timeout
    while time.time() < end:
        if text and text in screen(sock):
            return True
        time.sleep(1)
    return False


def api(launcher, root, tmp, rec, cfg, other_sid):
    home, port, key = os.path.join(tmp, "home"), free_port(), secrets.token_hex(24)
    SECRETS.append(key)
    write_env(home, port, key)
    cfg = api_config(cfg)
    write_config(home, cfg)  # without the seed's api_server lines: line d's second half
    a, sock = Api(port, key), ""
    gw = gateway(launcher, home, tmp, a)
    try:
        sid = lines_session(a, other_sid)
        if not sid:
            return
        lines_unseeded(a, sid)
        before, runs = a.rows(sid), at_stop(a, sid, "restart")
        stop_gateway(gw)
        seed_lines(launcher, home, cfg)
        gw = gateway(launcher, home, tmp, a)
        lines_restart(a, sid, before)
        lines_lost(a, runs, "restart")
        runs = at_stop(a, sid, "kill")
        stop_gateway(gw, ((signal.SIGKILL, 10),))
        gw = gateway(launcher, home, tmp, a)
        lines_lost(a, runs, "kill")
        sock = tui_start(launcher, home, tmp, sid)
        lines_queue(a, sid, sock)
        lines_controls(a, sid)
        lines_env(a, sid, key)
        lines_runs(a, sid, root, rec)
        lines_compaction(a, sid, rec)
    finally:
        if sock:
            subprocess.run(["tmux", "-L", sock, "kill-server"], capture_output=True, timeout=10)
        stop_gateway(gw)


def lines_session(a, other_sid):
    """(a) made and renamed; (h) another surface's session refused."""
    title = time.strftime("contract-%Y%m%d-%H%M%S", time.gmtime())
    s, o = a("POST", "/api/sessions", {"title": title})
    sess = session_of(o)
    sid = str(sess.get("id") or "")
    check(s == 201 and sess.get("source") == "api_server" and bool(sid),
          f"(a) POST /api/sessions: 201, session.source api_server ({s}, {sess.get('source')})")
    s2, _ = a("PATCH", f"/api/sessions/{sid}", {"title": title + " 2"})
    s3, o3 = a("GET", f"/api/sessions/{sid}")
    check(s2 == 200 and s3 == 200 and session_of(o3).get("title") == title + " 2",
          f"(a) PATCH /api/sessions/{{session_id}} title, read back by GET ({s2}, {s3})")
    s, o = a("POST", "/v1/runs", {"input": "a say on the CLI's session", "session_id": other_sid})
    code = ((o or {}).get("error") or {}).get("code") if isinstance(o, dict) else None
    check(s == 409 and code == "permission_denied",
          f"(h) POST /v1/runs on a session the CLI made: 409 permission_denied ({s}, {code})")
    return sid


def lines_unseeded(a, sid):
    """(d)'s second half: no clarify on the API platform without the seed's line."""
    _, run = a.say("an unseeded say", sid)
    r = a.wait(run)
    tools = (reqs_for("an unseeded say") or [{"tools": []}])[-1]["tools"]
    check(r.get("status") == "completed" and bool(tools) and "clarify" not in tools,
          f"(d) without platform_toolsets.api_server's clarify an API turn is offered no clarify "
          f"(status {r.get('status')}, {len(tools)} tools)")


def at_stop(a, sid, word):
    """A running say and one queued behind it, as the gateway is stopped:
    their run ids."""
    _, first = a.say(f"SLOW at the {word}", sid)
    a.wait(first, lambda o: o.get("status") == "running", 20)
    _, queued = a.say(f"queued at the {word}", sid)
    q = a.run(queued)
    check(q.get("status") == "queued", f"(i) GET /v1/runs/{{run_id}}: a say behind a running one is queued "
          f"before the {word} ({q.get('status')})")
    return first, queued


def lines_restart(a, sid, before):
    """(g) the session and its rows after a restart."""
    s, o = a("GET", f"/api/sessions/{sid}")
    ids = [r.get("id") for r in a.rows(sid)]
    old = [r.get("id") for r in before]
    check(s == 200 and session_of(o).get("id") == sid and bool(old) and ids[:len(old)] == old,
          f"(g) GET /api/sessions/{{session_id}} and .../messages after a gateway restart: the same id, "
          f"the rows kept ({len(old)} -> {len(ids)})")


def lines_lost(a, runs, word):
    """(i) what H.settle_lost relies on (design.md, flow 6), after a
    gateway restart (SIGTERM) and a crash (SIGKILL): the running run
    settles, or after a crash is `unknown` - not terminal, every run
    behind it paused - until POST .../resolve-unknown {admission_id,
    execution_generation} settles it; either way it started (a
    generation, one model call) and is never run again; and the run
    queued behind it is run by the new gateway: no say lost, none to
    resend."""
    run, text = runs[0], f"SLOW at the {word}"
    r = a.wait(run, lambda o: o.get("status") in DONE + ("unknown",), 60)
    st, gen, fixed = r.get("status"), r.get("execution_generation"), ""
    if st == "unknown":
        s, _ = a("POST", f"/v1/runs/{run}/resolve-unknown", {"admission_id": r.get("admission_id"),
                                                               "execution_generation": gen})
        fixed = f", POST .../resolve-unknown {s}"
        r = a.wait(run, timeout=30)
    calls = len(reqs_for(text))
    check(r.get("status") in DONE and r.get("status") != "completed" and isinstance(gen, int) and calls == 1,
          f"(i) GET /v1/runs/{{run_id}}: the running run at a gateway {word} {st}{fixed}, then {r.get('status')}, "
          f"execution_generation {gen}, {calls} model call: started, ended, never run again")
    q = a.wait(runs[1], timeout=60)
    calls = len(reqs_for(f"queued at the {word}"))
    check(q.get("status") == "completed" and isinstance(q.get("execution_generation"), int) and calls >= 1,
          f"(i) GET /v1/runs/{{run_id}}: the run queued at a gateway {word} run by the new one ({q.get('status')}, "
          f"execution_generation {q.get('execution_generation')}, {calls} model calls): no say lost")



def lines_queue(a, sid, sock):
    """(c) a say mid-turn queued, then run on the full history; (b) the TUI
    draws it; (m) the API turn's tools under the seed's lines."""
    ready = screen_shows(sock, "REPLY-", 90)
    _, first = a.say("SLOW first of two", sid)
    a.wait(first, lambda o: o.get("status") == "running", 20)
    _, second = a.say("second of two", sid)
    q = a.run(second)
    one, two = a.wait(first), a.wait(second)
    history = [str(m.get("content")) for m in (reqs_for("second of two") or [{"msgs": []}])[0]["msgs"]]
    seen = bool(one.get("output")) and one["output"] in history
    check(q.get("status") == "queued" and "execution_generation" in q and q["execution_generation"] is None
          and two.get("status") == "completed" and seen,
          f"(c) POST /v1/runs mid-turn: queued, execution_generation null ({q.get('status')}), then run with the "
          f"turn before's reply in its history ({two.get('status')}, {seen})")
    drawn = ready and screen_shows(sock, (two.get("output") or "")[:30], 30)
    if not check(drawn, f"(b) a TUI attached by --resume draws an API run (history {ready}, the run live {drawn})"):
        dump(screen(sock)[-1500:])
    typed(a, sid, sock)
    tools = (reqs_for("second of two") or [{"tools": []}])[0]["tools"]
    check("clarify" in tools and not set(OFF_TOOLS) & set(tools),
          f"(m) an API turn under the seed's lines is offered clarify and no {' or '.join(OFF_TOOLS)}")


def typed(a, sid, sock):
    """(b) a turn typed in the TUI reaches .../messages (the mirror's read):
    its user row, not hidden, and the reply after it."""
    subprocess.run(["tmux", "-L", sock, "send-keys", "-l", "typed in the tab"], capture_output=True, timeout=10)
    time.sleep(0.5)
    subprocess.run(["tmux", "-L", sock, "send-keys", "Enter"], capture_output=True, timeout=10)
    end, rows, at = time.time() + 60, [], -1
    while time.time() < end:
        rows = a.rows(sid)
        at = next((i for i, r in enumerate(rows) if r.get("role") == "user"
                   and "typed in the tab" in str(r.get("content"))), -1)
        if at >= 0 and any(r.get("role") == "assistant" and r.get("content") for r in rows[at + 1:]):
            break
        time.sleep(1)
    ok = at >= 0 and rows[at].get("display_kind") != "hidden" and any(
        r.get("role") == "assistant" and r.get("content") for r in rows[at + 1:])
    if not check(ok, "(b) a turn typed in the TUI reaches GET .../messages: its user row and the reply"):
        dump(screen(sock)[-1500:])


def lines_controls(a, sid):
    """(d) an approval and a three-question clarify answered from
    pending_controls."""
    _, run = a.say("APPROVE the cleanup", sid)
    w = a.wait(run, lambda o: o.get("pending_controls") or o.get("status") in DONE, 60)
    p = (w.get("pending_controls") or [{}])[0]
    shape = p.get("kind") == "approval" and isinstance(p.get("prompt_id"), str) \
        and isinstance(p.get("execution_generation"), int) and isinstance(p.get("command"), str) \
        and isinstance(p.get("choices"), list) and w.get("status") == "waiting_for_approval"
    s, _ = a("POST", f"/v1/runs/{run}/approval", {"request_id": p.get("prompt_id"),
                                                  "execution_generation": p.get("execution_generation"), "choice": "deny"})
    end = a.wait(run)
    check(shape and s == 200 and end.get("status") == "completed",
          f"(d) GET /v1/runs/{{run_id}} pending_controls' approval (kind, prompt_id, execution_generation, command, "
          f"choices), POST .../approval {{request_id, execution_generation, choice}} settles it ({s}, {end.get('status')})")
    clarify(a, sid)


def clarify_shape(c):
    """One question's control as H.run_ask maps it to a one-question ask."""
    return c.get("kind") == "clarify" and isinstance(c.get("prompt_id"), str) and isinstance(c.get("question"), str) \
        and isinstance(c.get("choices"), (list, type(None))) and isinstance(c.get("multi_select"), bool) \
        and isinstance(c.get("execution_generation"), int)


def clarify(a, sid):
    """(d) a three-question clarify opens one control at a time, each
    answered on its own (H.run_ask's one-question ask, H.answer's post)."""
    _, run = a.say("CLARIFY three questions", sid)
    codes, seen, shapes, most, end = [], [], [], 0, time.time() + 90
    while time.time() < end:
        o = a.run(run)
        if o.get("status") in DONE:
            break
        pc = [c for c in o.get("pending_controls") or [] if isinstance(c, dict)]
        most = max(most, len(pc))
        for c in (c for c in pc if c.get("prompt_id") not in seen):
            seen.append(c.get("prompt_id"))
            shapes.append(sorted(c) if not clarify_shape(c) else "ok")
            picks = [x.replace(" (Recommended)", "") for x in c.get("choices") or ["no note"]]
            # a multi-select's every pick, as H.answer sends a list from the page
            ans = H.clarify_text(picks) if c.get("multi_select") else picks[0]
            codes.append(a("POST", f"/v1/runs/{run}/clarify", {"request_id": c.get("prompt_id"),
                                                               "execution_generation": c.get("execution_generation"),
                                                               "answer": ans})[0])
        time.sleep(0.5)
    check(len(seen) == 3 and most == 1 and shapes == ["ok"] * 3,
          f"(d) a three-question clarify's pending_controls: one control at a time, {{kind: clarify, prompt_id, "
          f"execution_generation, question, choices, multi_select}}, three in turn ({len(seen)} seen, at most {most} "
          f"open; {json.dumps(shapes)[:200]})")
    end = a.wait(run)
    res = tool_results("CLARIFY three questions")
    answered = res.count('"answered"')
    check(codes and set(codes) == {200} and end.get("status") == "completed" and answered == 3,
          f"(d) POST /v1/runs/{{run_id}}/clarify {{request_id, execution_generation, answer}}: {answered} of 3 "
          f"answered, the run {end.get('status')} ({codes})")
    check('"user_response": ["small", "large"]' in res,
          "(d) a multi-select answered with H.clarify_text's JSON array is the tool's list of both picks")


def lines_env(a, sid, key):
    """(j), the captain's condition: the key is not in the terminal tool's
    environment (design.md, "The key")."""
    _, run = a.say("ENV list the environment", sid)
    end = a.wait(run)
    out = tool_results("ENV list the environment")
    check(end.get("status") == "completed" and "PATH=" in out and "API_SERVER_KEY" not in out and key not in out,
          f"(j) a terminal call of env on the API platform: API_SERVER_KEY absent from the tool's environment "
          f"({end.get('status')}, env read {'PATH=' in out})")


def retention(root):
    """RETENTION_SECONDS in Hermes's idempotency store, in seconds, or None."""
    m = re.search(r"\bRETENTION_SECONDS\s*=\s*([\d\s*]+)\n", src(root, IDEM))
    if not m:
        return None
    n = 1
    for f in m.group(1).split("*"):
        n *= int(f)
    return n


def lines_runs(a, sid, root, rec):
    """(k) one key one run; (l) the model and effort on a run; (f) the turn
    hooks and a 429's fallback."""
    k = "contract-" + secrets.token_hex(6)
    s1, r1 = a.say("one say twice", sid, key=k)
    s2, o2 = a("POST", "/v1/runs", {"input": "one say twice", "session_id": sid}, {"Idempotency-Key": k})
    a.wait(r1)
    o2 = o2 if isinstance(o2, dict) else {}
    check(s1 == 202 and s2 in (200, 202) and o2.get("run_id") == r1 and o2.get("replayed") is True
          and len(reqs_for("one say twice")) == 1,
          f"(k) POST /v1/runs twice under one Idempotency-Key: one run, the second replayed: true ({s1}, {s2})")
    n = retention(root)
    check(n is not None and n >= 24 * 3600, f"(k) {IDEM}: RETENTION_SECONDS {n} (a key honoured 24 h)")
    _, run = a.say("model and effort", sid, model="standin-b", model_options={"reasoning_effort": "high"})
    a.wait(run)
    sent = reqs_for("model and effort")
    check(bool(sent) and all(x["model"] == "standin-b" and x["body"].get("reasoning_effort") == "high" for x in sent),
          "(l) POST /v1/runs' model and model_options.reasoning_effort reach the model's request")
    lines_hooks(a, sid, rec)


def hook_for(rec, event, sid, since, timeout=15):
    """The newest `event` hook for sid after the first `since` records."""
    end = time.time() + timeout
    while True:
        got = [p for e, p in hooks_of(rec)[since:] if e == event and p.get("session_id") == sid]
        if got or time.time() > end:
            return got[-1] if got else {}
        time.sleep(0.5)


def lines_hooks(a, sid, rec):
    since = len(hooks_of(rec))
    _, run = a.say("past the limit", sid, model=LIMITED)
    end = a.wait(run)
    pre = hook_for(rec, "pre_llm_call", sid, since)
    check(bool(pre), "(f) pre_llm_call for an API turn names its session_id")
    x = hook_for(rec, "api_request_error", sid, since).get("extra") or {}
    err = x.get("error") if isinstance(x.get("error"), dict) else {}
    check(x.get("model") == LIMITED and x.get("status_code") == 429 and bool(x.get("reason")) and bool(err.get("message")),
          f"(f) api_request_error on a 429: extra.model, status_code, reason, error.message "
          f"({x.get('model')}, {x.get('status_code')}, {x.get('reason')})")
    fin = hook_for(rec, "on_session_end", sid, since)
    model = (fin.get("extra") or {}).get("model")
    check(end.get("status") == "completed" and model == FALLBACK and H.turn_end(fin),
          f"(f) on_session_end after the fallback: extra.model the fallback's ({model}), a turn's end by H.turn_end")


def lines_compaction(a, sid, rec):
    """(n) the mirror's read: the active rows' ids rise, a compaction's
    copies above every id before it, and H.sync's rule (H.new_rows) taking from them
    exactly the turn's own rows; (e) a compaction keeps the id and fires
    post_compaction."""
    before = a.rows(sid)
    ids = [r.get("id") for r in before]
    check(bool(ids) and ids == sorted(set(ids)),
          f"(n) GET .../messages (the active rows): ids ascending ({len(ids)} rows)")
    since = len(hooks_of(rec))
    _, run = a.say("BIG read a file", sid)
    end = a.wait(run)
    hook = hook_for(rec, "post_compaction", sid, since)
    s, o = a("GET", f"/api/sessions/{sid}")
    check(bool(hook) and end.get("session_id") == sid and s == 200 and session_of(o).get("id") == sid,
          f"(e) a compaction keeps the session's id and fires post_compaction with it ({end.get('status')})")
    after, last = a.rows(sid), max(ids or [0])
    later = [r.get("id") for r in after if r.get("id") not in ids]
    new = H.new_rows(after, {"id": last, "keys": [H.copy_key(r) for r in before]})[0]
    roles = [r.get("role") for r in new]
    turn = roles == ["user", "assistant", "tool", "assistant"] and "BIG read a file" in str(new[0].get("content")) \
        and new[-1].get("content") == end.get("output")
    if not check(later == sorted(later) and all(i > last for i in later) and last not in [r.get("id") for r in after]
                 and len(later) > len(new) and turn,
                 f"(n) .../messages after a compaction: every new id above the last before, the copies dropped by "
                 f"copy_key, the turn's own rows left ({len(before)} -> {len(after)}, {len(later)} new ids, "
                 f"{len(new)} taken: {roles})"):
        cell = lambda r: f"{r.get('id')}:{(r.get('role') or '?')[0]}{':' + r['display_kind'] if r.get('display_kind') else ''}"  # noqa: E731
        dump("     before: " + " ".join(cell(r) for r in before))
        dump("     after:  " + " ".join(cell(r) for r in after))
        dump("     taken:  " + " ".join(cell(r) for r in new))



def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--hermes", default=DEFAULT_ROOT, help="a Hermes install's source tree")
    ap.add_argument("--static", action="store_true", help="the source checks only, no scratch turn")
    a = ap.parse_args()
    root = os.path.abspath(os.path.expanduser(a.hermes))
    if not os.path.isfile(os.path.join(root, "hermes_cli", "plugins.py")):
        print(f"SKIP: no Hermes at {root}")
        return 0
    head = subprocess.run(["git", "-C", root, "describe", "--tags", "--always"], capture_output=True, text=True)
    print(f"Hermes at {root}: {head.stdout.strip() or 'not a git checkout'}")
    static(root)
    if not a.static:
        live(root)
    print(f"\n{len(FAILS)} failed" if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
