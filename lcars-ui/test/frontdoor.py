#!/usr/bin/env python3
"""The front door (lcars_frontdoor.h, scripts/frontdoor.py,
docs/design/front-door.md), end to end against a scratch server and a
stand-in ElevenLabs.

  1. GET /front-door/token on a server with no ELEVENLABS_API_KEY: 503;
  2. with the key: no front_door entry, one that is not JSON, one with no
     agent_id, one with an id that is not an id - each a 503 that names
     why; a good entry a 200 of exactly {token, agent_id}, no-store, the
     stand-in asked for that agent with the key, the key in no answer and
     not in the server's log; ElevenLabs refusing (401) or answering junk a
     502; POST a 405; no login a 401;
  3. scripts/frontdoor.py against the scratch server (the crew's login, a
     temp env file) and the stand-in: show with no entry, push's dry run
     writing nothing, --apply making the eighteen client tools and the agent
     with the entry's fields (the model, its backup, the voice, the caps,
     the private agent and its host, the llm override, no voice kept) and
     printing its id; then that id in the entry: show "in line", push
     writing nothing; the entry's llm changed: show exit 3, --apply
     PATCHing the agent and no tool; the key in no output.

The X-LCARS-Via gate itself is logins.py's (run_front_door) and
classified.py's (mcp_hidden, run twice).

The server is a scratch build (`make -n lcars-release`, compiled to a temp
path - never `make` itself, which on the VPS would overwrite the live
binary) on an empty database in a temp directory.

    python3 test/frontdoor.py                  # builds the server (~30s)
    LCARS_TEST_BIN=/path/to/lcars python3 test/frontdoor.py

Nothing here touches the journal, a running server or ElevenLabs.
"""
import http.server
import json
import os
import pathlib
import subprocess
import sys
import threading

sys.dont_write_bytecode = True  # no __pycache__ beside the tests
import killclean  # its scratch and servers go when the run is killed
from kinds import MAIN, CREW, Server, build, check, checks, fails

UI = pathlib.Path(__file__).resolve().parent.parent
REPO = UI.parent
KEY = "sk_test_frontdoor_" + "k" * 30
AGENT = "agent_0123abcd4567efgh"
TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJ0ZXN0IjoxfQ.c2lnbmF0dXJlLXRlc3Q"


# A call's record as ElevenLabs keeps it: the transcript (his words, a
# tool's answer) must never reach the page through /front-door/call.
VOICES = [
    {"voice_id": "VoiceAAAA1111", "name": 'Example "Nova"', "category": "premade",
     "labels": {"gender": "female", "accent": "british"}, "preview_url": "https://example.invalid/a.mp3",
     "samples": [{"file_name": "SECRETSAMPLE"}]},
    {"voice_id": "bad id!", "name": "Broken"},
    {"voice_id": "VoiceBBBB2222", "name": "Sample", "category": "generated", "labels": None},
]
SAID = "the plumber quoted four hundred"
CONVS = {
    "conv_0123abcd": {
        "agent_id": AGENT, "conversation_id": "conv_0123abcd", "status": "done",
        "metadata": {"start_time_unix_secs": 1794400000, "call_duration_secs": 134, "cost_fiat": 0.0061,
                     "charging": {"llm_charge": 12, "call_charge": 268, "free_minutes_consumed": 2.23,
                                  "free_llm_dollars_consumed": 0.0, "llm_price": 0.0049, "tier": "starter"}},
        "transcript": [
            {"role": "user", "time_in_call_secs": 1, "message": SAID},
            {"role": "agent", "time_in_call_secs": 3, "message": "Noted.", "producing_llm": "claude-haiku-5-5",
             "llm_override": "claude-haiku-5-5", "tool_results": [{"result_value": SAID}]},
            {"role": "agent", "time_in_call_secs": 9, "message": "Anything else?",
             "producing_llm": "gemini-3.5-flash-lite"},
            {"role": "agent", "time_in_call_secs": 12, "message": "Bye.", "producing_llm": "claude-haiku-5-5"},
            {"role": "agent", "time_in_call_secs": 13, "producing_llm": "bad name\" injected"},
        ],
    },
    "conv_processing": {"status": "processing", "metadata": {"call_duration_secs": 5}, "transcript": []},
}


class Eleven:
    """A stand-in ElevenLabs: the token, the tools and the agents, every
    request kept as (method, path, key, body)."""

    def __init__(self):
        self.seen = []
        self.mode = "ok"  # the token's answer: ok, 401, junk
        self.tools = {}  # id -> tool_config
        self.agents = {}  # id -> body as stored
        outer = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def answer(self, code, doc):
                raw = doc if isinstance(doc, bytes) else json.dumps(doc).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def handle_any(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n)) if n else None
                outer.seen.append((self.command, self.path, self.headers.get("xi-api-key"), body))
                if self.headers.get("xi-api-key") != KEY:
                    return self.answer(401, {"detail": "bad key"})
                p, m = self.path, self.command
                if p.startswith("/v1/convai/conversation/token?agent_id="):
                    if outer.mode == "401":
                        return self.answer(401, {"detail": {"status": "quota_exceeded"}})
                    if outer.mode == "junk":
                        return self.answer(200, b"<html>not json</html>")
                    return self.answer(200, {"token": TOKEN, "extra": "never passed on"})
                if p == "/v1/convai/tools" and m == "GET":
                    return self.answer(200, {"tools": [{"id": i, "tool_config": tc}
                                                       for i, tc in outer.tools.items()]})
                if p == "/v1/convai/tools" and m == "POST":
                    tid = f"tool_{len(outer.tools):02d}"
                    outer.tools[tid] = body["tool_config"]
                    return self.answer(200, {"id": tid, "tool_config": body["tool_config"]})
                if p.startswith("/v1/convai/tools/") and m == "PATCH":
                    outer.tools[p.rsplit("/", 1)[1]] = body["tool_config"]
                    return self.answer(200, {"id": p.rsplit("/", 1)[1]})
                if p == "/v1/convai/agents/create" and m == "POST":
                    outer.agents[AGENT] = body
                    return self.answer(200, {"agent_id": AGENT})
                if p == "/v2/voices?page_size=100" and m == "GET":
                    if outer.mode == "voices500":
                        return self.answer(500, {"detail": "down"})
                    return self.answer(200, {"voices": VOICES, "has_more": False, "total_count": len(VOICES)})
                if p.startswith("/v1/convai/conversations/") and m == "GET":
                    cid = p.rsplit("/", 1)[1]
                    if cid not in CONVS:
                        return self.answer(404, {"detail": {"status": "conversation_not_found"}})
                    return self.answer(200, CONVS[cid])
                if p.startswith("/v1/convai/agents/"):
                    aid = p.rsplit("/", 1)[1]
                    if aid not in outer.agents:
                        return self.answer(404, {"detail": "no agent"})
                    if m == "PATCH":
                        merge(outer.agents[aid], body)
                    return self.answer(200, dict(outer.agents[aid], agent_id=aid))
                return self.answer(404, {"detail": "not stood in for"})

            do_GET = do_POST = do_PATCH = handle_any

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def writes(self):
        return [(m, p) for m, p, _, _ in self.seen if m in ("POST", "PATCH")]


def merge(into, patch):
    for k, v in patch.items():
        if isinstance(v, dict) and isinstance(into.get(k), dict):
            merge(into[k], v)
        else:
            into[k] = v


def token(s, login=MAIN):
    st, doc = s.req("GET", "/front-door/token", login=login)
    return st, doc


def entry(s, content, eid=None):
    """The front_door entry made, or its content replaced; its id."""
    body = {"kind": "settings", "title": "front_door", "content": content}
    if eid is None:
        st, doc = s.req("POST", "/entries", body)
        assert st in (200, 201), (st, doc)
        return doc["id"]
    st, doc = s.req("PATCH", f"/entries/{eid}", {"content": content})
    assert st == 200, (st, doc)
    return eid


def run_token(binary, tmp, eleven):
    print("no key: the route off")
    s = Server(binary, tmp / "nokey", {"LCARS_ELEVENLABS_URL": eleven.url})
    st, doc = token(s)
    check(st == 503 and "ELEVENLABS_API_KEY" in str(doc), f"503 naming the key (got {st}, {doc})")
    s.stop()

    print("with the key")
    s = Server(binary, tmp / "key", {"LCARS_ELEVENLABS_URL": eleven.url, "ELEVENLABS_API_KEY": KEY})
    st, doc = token(s)
    check(st == 503 and "no front_door settings entry" in str(doc), f"no entry: 503, said (got {st}, {doc})")
    eid = entry(s, "not json {")
    st, doc = token(s)
    check(st == 503 and "not a JSON object" in str(doc), f"not JSON: 503, said (got {st}, {doc})")
    entry(s, json.dumps({"llm": "gemini-3.5-flash-lite"}), eid)
    st, doc = token(s)
    check(st == 503 and "has no agent_id" in str(doc), f"no agent_id: 503, said (got {st}, {doc})")
    entry(s, json.dumps({"agent_id": "a/../b?x=1"}), eid)
    st, doc = token(s)
    check(st == 503 and "not an agent id" in str(doc), f"a malformed id: 503, said (got {st}, {doc})")
    check(not any("token" in p for _, p, _, _ in eleven.seen), "ElevenLabs not asked for any of those")

    entry(s, json.dumps({"agent_id": AGENT, "llm": "claude-haiku-5-5"}), eid)
    # a later front_door entry does not win over the lowest id
    s.req("POST", "/entries", {"kind": "settings", "title": "front_door",
                               "content": json.dumps({"agent_id": "agent_later"})})
    n0 = len(eleven.seen)
    import http.client
    import base64
    c = http.client.HTTPConnection("127.0.0.1", s.port, timeout=15)
    c.request("GET", "/front-door/token",
              headers={"Authorization": "Basic " + base64.b64encode(f"{MAIN[0]}:{MAIN[1]}".encode()).decode()})
    r = c.getresponse()
    raw = r.read().decode()
    cc = r.getheader("Cache-Control") or ""
    c.close()
    doc = json.loads(raw) if r.status == 200 else raw
    check(r.status == 200 and doc == {"token": TOKEN, "agent_id": AGENT},
          f"200, exactly {{token, agent_id}}, the lowest id's agent (got {r.status}, {doc})")
    check("no-store" in cc, f"Cache-Control: no-store (got {cc!r})")
    asked = eleven.seen[n0:]
    check(len(asked) == 1 and asked[0][0] == "GET"
          and asked[0][1] == f"/v1/convai/conversation/token?agent_id={AGENT}" and asked[0][2] == KEY,
          f"the stand-in asked once, for that agent, with the key (got {[(m, p) for m, p, _, _ in asked]})")
    check(KEY not in raw, "the key not in the answer")

    eleven.mode = "401"
    st, doc = token(s)
    check(st == 502 and "401" in str(doc) and KEY not in str(doc), f"ElevenLabs' 401: a 502 quoting it (got {st}, {doc})")
    eleven.mode = "junk"
    st, doc = token(s)
    check(st == 502 and "usable token" in str(doc), f"junk: a 502 (got {st}, {doc})")
    eleven.mode = "ok"
    st, _ = s.req("POST", "/front-door/token", {})
    check(st == 405, f"POST: 405 (got {st})")
    st, _ = token(s, login=None)
    check(st == 401, f"no login: 401 (got {st})")
    st, _ = token(s, login=CREW)
    check(st == 403, f"the crew's login: 403 (got {st})")

    print("GET /front-door/call/<id>: the cost and the models, never the transcript")
    st, doc = s.req("GET", "/front-door/call/conv_0123abcd")
    check(st == 200 and doc == {"conversation_id": "conv_0123abcd", "status": "done", "duration_s": 134,
                                "models": ["claude-haiku-5-5", "gemini-3.5-flash-lite"],
                                "overrides": ["claude-haiku-5-5"], "cost_usd": 0.0061, "llm_charge": 12,
                                "call_charge": 268, "free_minutes": 2.23, "free_llm_dollars": 0.0},
          f"exactly the fields, the distinct shaped models (got {st}, {doc})")
    check(SAID not in json.dumps(doc) and "injected" not in json.dumps(doc), "no word of the transcript, no bad name")
    st, doc = s.req("GET", "/front-door/call/conv_processing")
    check(st == 200 and doc["status"] == "processing" and doc["models"] == [] and doc["cost_usd"] is None,
          f"a call still processing: its status, no models, null cost (got {doc})")
    st, doc = s.req("GET", "/front-door/call/conv_missing")
    check(st == 502 and "404" in str(doc), f"an unknown call: a 502 quoting the 404 (got {st}, {doc})")
    st, _ = s.req("GET", "/front-door/call/a..b")
    check(st == 400, f"not an id: 400 (got {st})")
    st, _ = s.req("POST", "/front-door/call/conv_0123abcd", {})
    check(st == 405, f"POST: 405 (got {st})")
    st, _ = s.req("GET", "/front-door/call/conv_0123abcd", login=CREW)
    check(st == 403, f"the crew's login: 403 (got {st})")

    print("GET /front-door/voices: the account's voices, five fields each")
    st, doc = s.req("GET", "/front-door/voices")
    check(st == 200 and doc == {"voices": [
        {"id": "VoiceAAAA1111", "name": "Example \"Nova\"", "category": "premade", "gender": "female", "accent": "british"},
        {"id": "VoiceBBBB2222", "name": "Sample", "category": "generated", "gender": "", "accent": ""}]},
          f"exactly five fields, a bad id left out, the name escaped (got {st}, {doc})")
    check("preview_url" not in json.dumps(doc) and "SECRETSAMPLE" not in json.dumps(doc), "nothing else of a voice")
    st, _ = s.req("POST", "/front-door/voices", {})
    check(st == 405, f"POST /front-door/voices: 405 (got {st})")
    st, _ = s.req("GET", "/front-door/voices", login=CREW)
    check(st == 403, f"/front-door/voices, the crew's login: 403 (got {st})")
    eleven.mode = "voices500"
    st, doc = s.req("GET", "/front-door/voices")
    check(st == 502 and "500" in str(doc), f"ElevenLabs failing: a 502 (got {st}, {doc})")
    eleven.mode = "ok"
    import http.client as hc
    import base64 as b64
    c = hc.HTTPConnection("127.0.0.1", s.port, timeout=15)
    c.request("GET", "/front-door/call/conv_0123abcd", headers={
        "Authorization": "Basic " + b64.b64encode(f"{MAIN[0]}:{MAIN[1]}".encode()).decode(),
        "X-LCARS-Via": "front-door"})
    r = c.getresponse()
    r.read()
    c.close()
    check(r.status == 403, f"with X-LCARS-Via: front-door (a tool): 403 (got {r.status})")
    s.stop()
    log = (tmp / "key" / "server.log").read_text()
    check(SAID not in log, "no word of the transcript in the server's log")
    check(KEY not in log, "the key not in the server's log")
    check("Front door: conversation tokens from elevenlabs" in log, "the start log says the door is on")


def frontdoor(s, eleven, env_file, *args):
    env = dict(os.environ, LCARS_URL=f"http://127.0.0.1:{s.port}", LCARS_CREW_ENV=str(env_file),
               LCARS_ELEVENLABS_URL=eleven.url, HOME=str(env_file.parent))
    env.pop("LCARS_REPORT_BASE", None)
    env.pop("LCARS_TZ", None)
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "frontdoor.py"), *args],
                       env=env, capture_output=True, text=True, timeout=60)
    out = r.stdout + r.stderr
    check(KEY not in out, f"frontdoor.py {' '.join(args)}: the key in no output")
    return r.returncode, out


def run_script(binary, tmp, eleven):
    print("frontdoor.py")
    eleven.seen.clear()
    eleven.tools.clear()
    eleven.agents.clear()
    s = Server(binary, tmp / "script", {"LCARS_ELEVENLABS_URL": eleven.url, "ELEVENLABS_API_KEY": KEY})
    home = tmp / "script-home"
    home.mkdir()
    env_file = home / ".env"
    env_file.write_text(f"ELEVENLABS_API_KEY={KEY}\nLCARS_TZ=Asia/Tokyo\nLCARS_CREW_USER={CREW[0]}\nLCARS_CREW_PASS={CREW[1]}\n"
                        "LCARS_REPORT_BASE=https://lcars.example.ts.net\n")

    rc, out = frontdoor(s, eleven, env_file, "show")
    check(rc == 0 and "none (the defaults)" in out and "none yet" in out,
          f"show, no entry: the defaults, no agent (rc {rc}: {out[-300:]})")
    rc, out = frontdoor(s, eleven, env_file, "push")
    check(rc == 0 and "dry run" in out and out.count("POST /v1/convai/tools") == 20
          and "POST /v1/convai/agents/create" in out and "--json prints its body" in out and "# Personality" not in out,
          f"push: a dry run listing 20 tools and the agent, its body behind --json (rc {rc})")
    check(eleven.writes() == [], f"the dry run wrote nothing (got {eleven.writes()})")

    rc, out = frontdoor(s, eleven, env_file, "push", "--apply")
    check(rc == 0 and f"agent_id {AGENT}" in out, f"--apply: the agent's id printed (rc {rc}: {out[-300:]})")
    w = eleven.writes()
    check(w.count(("POST", "/v1/convai/tools")) == 20 and w[-1] == ("POST", "/v1/convai/agents/create")
          and len(w) == 21, f"20 tools POSTed, then the agent (got {w})")
    names = sorted(tc["name"] for tc in eleven.tools.values())
    check(names == sorted(["journal_search", "journal_list", "journal_read", "journal_create",
                           "journal_change", "journal_undo", "crew_status", "message_draft", "message_send", "manual_search", "end_call",
                           "screen_read", "entry_open", "text_add", "field_set", "entry_save", "entry_close", "go_to",
                           "console_order", "routine_draft"])
          and all(tc["type"] == "client" for tc in eleven.tools.values()), f"the twenty client tools (got {names})")
    # R1's screen tools (receptionist-console.md): the fixed values as enums
    by = {tc["name"]: tc for tc in eleven.tools.values()}
    pp = lambda n: by.get(n, {}).get("parameters", {}).get("properties", {})
    check(pp("text_add").get("at", {}).get("enum") == ["line", "bullet", "end", "caret"]
          and by["text_add"]["parameters"]["required"] == ["text"], f"text_add: text, and at an enum ({pp('text_add')})")
    check("tasks" in pp("go_to").get("view", {}).get("enum", []) and pp("field_set").get("field", {}).get("enum", [])[:3] == ["title", "kind", "done"]
          and "enum" not in pp("field_set").get("value", {}), f"go_to's views and field_set's fields as enums ({pp('go_to')})")
    a = eleven.agents.get(AGENT, {})
    cc = a.get("conversation_config", {})
    pr = cc.get("agent", {}).get("prompt", {})
    ps = a.get("platform_settings", {})
    check(pr.get("llm") == "claude-haiku-5-5"
          and pr.get("backup_llm_config") == {"preference": "override", "order": ["gemini-3.5-flash-lite"]},
          f"the model and its backup (got {pr.get('llm')}, {pr.get('backup_llm_config')})")
    check(sorted(pr.get("tool_ids", [])) == sorted(eleven.tools), "the agent names the eighteen tools by id")
    # the Receptionist (2026-11-12): its name, its opening line, how it names
    # itself, and messages to Number One or an engineer by name
    check(a.get("name") == "LCARS receptionist" and cc.get("agent", {}).get("first_message", "").startswith("Receptionist."),
          f"the agent named the receptionist, and its first line says so ({a.get('name')!r})")
    check("receptionist" in pr.get("prompt", "") and "message_draft" in pr.get("prompt", "")
          and "number_one_draft" not in pr.get("prompt", ""), "the prompt: the receptionist, message_draft, no old tool named")
    md = next((tc for tc in eleven.tools.values() if tc["name"] == "message_draft"), {})
    check(sorted(md.get("parameters", {}).get("properties", {})) == ["message", "to"]
          and md.get("parameters", {}).get("required") == ["message"], f"message_draft takes message and an optional to ({md.get('parameters')})")
    check(pr.get("timezone") == "Asia/Tokyo", f"the date: prompt.timezone from LCARS_TZ (got {pr.get('timezone')})")
    dv = cc.get("agent", {}).get("dynamic_variables", {}).get("dynamic_variable_placeholders", {})
    check(sorted(dv) == ["kinds"] and dv["kinds"], f"the kinds' placeholder declared, and no other (got {dv})")
    p = pr.get("prompt", "")
    check(all(h in p for h in ("# Personality", "# Environment", "# Language", "# Tone", "# Goal", "# Guardrails", "# Tools",
                               "# His console's screen"))
          and "{{kinds}}" in p and "system__" not in p and "This step is important" in p and "entry_save only on his spoken yes" in p,
          "the prompt: its eight sections, {{kinds}}, no system__ variable (the cache), saving on his yes")
    gr = a.get("platform_settings", {}).get("guardrails", {})
    check(gr.get("focus") == {"is_enabled": True} and gr.get("prompt_injection") == {"is_enabled": False},
          f"Focus on, Manipulation off (got {gr})")
    check(cc.get("tts", {}).get("text_normalisation_type") == "system_prompt", "numbers said as words by the prompt")
    ld = pr.get("built_in_tools", {}).get("language_detection", {})
    lp = cc.get("language_presets", {})
    check(ld.get("params") == {"system_tool_type": "language_detection", "only_at_conversation_start": False}
          and sorted(lp) == ["ro"] and lp["ro"]["overrides"]["agent"]["first_message"]
          and cc.get("tts", {}).get("model_id") == "eleven_flash_v2"
          and lp["ro"]["overrides"]["tts"] == {"model_id": "eleven_flash_v2_5"} and "# Language" in p
          and cc.get("asr") == {"provider": "scribe_v3_live"},
          f"English and Romanian: language_detection, the ro preset, a multilingual voice model, Scribe v3 Live (got {ld}, {lp})")
    check(cc.get("tts", {}).get("voice_id") == "Xb7hH8MSUJpSbSDYk0k2"
          and cc.get("conversation", {}).get("max_duration_seconds") == 900
          and cc.get("turn", {}).get("silence_end_call_timeout") == 60.0,
          "the computer's voice, a 15-minute cap, 60s of silence hangs up")
    check(ps.get("auth") == {"enable_auth": True, "allowlist": [{"hostname": "lcars.example.ts.net"}]},
          f"private, the server's host allowed (got {ps.get('auth')})")
    check(ps.get("privacy") == {"record_voice": False, "retention_days": 1}, f"no voice kept, a day of text (got {ps.get('privacy')})")
    check(ps.get("overrides", {}).get("conversation_config_override", {}).get("tts", {}).get("voice_id") is True,
          "the voice may be overridden at a call's start (the bar's Voice picker)")
    check(ps.get("overrides", {}).get("conversation_config_override", {}).get("agent", {}).get("prompt", {}).get("llm") is True,
          "the llm override allowed")
    check(ps.get("overrides", {}).get("conversation_config_override", {}).get("agent", {}).get("language") is True
          and cc.get("agent", {}).get("language") == "en",
          "the language override allowed at a call's start (the bar's Language picker), the agent itself English")

    eid = entry(s, json.dumps({"agent_id": AGENT}))
    eleven.seen.clear()
    rc, out = frontdoor(s, eleven, env_file, "show")
    check(rc == 0 and f"#{eid}" in out and "in line" in out, f"show: the entry, in line (rc {rc}: {out[-400:]})")
    rc, out = frontdoor(s, eleven, env_file, "push", "--apply")
    check(rc == 0 and "nothing to write" in out and eleven.writes() == [],
          f"push --apply in line: nothing written (rc {rc}, {eleven.writes()})")

    entry(s, json.dumps({"agent_id": AGENT, "llm": "gemini-3.5-flash"}), eid)
    # the dry run's PATCH: each path that differs on a line, have and want
    # (not the body: a voice changed by hand on ElevenLabs was lost in it)
    tid, gone = next((k, v) for k, v in eleven.tools.items() if v["name"] == "go_to")
    del eleven.tools[tid]
    eleven.seen.clear()
    rc, out = frontdoor(s, eleven, env_file, "push")
    eleven.tools[tid] = gone
    lines = [l.strip() for l in out.splitlines() if l.strip().startswith("~ ")]
    check(rc == 0 and eleven.writes() == []
          and '~ conversation_config.agent.prompt.llm: have "claude-haiku-5-5" want "gemini-3.5-flash"' in lines
          and f"~ conversation_config.agent.prompt.tool_ids: +<go_to>; -{tid}" in lines
          and len(lines) == 2 and "# Personality" not in out,
          f"push's dry run: the PATCH's paths with have and want, a list's + and -, no body (rc {rc}: {out[-500:]})")
    rc, out = frontdoor(s, eleven, env_file, "push", "--json")
    check(rc == 0 and eleven.writes() == [] and "# Personality" in out and '"tool_ids"' in out,
          f"push --json's dry run: the agent's body too (rc {rc})")
    rc, out = frontdoor(s, eleven, env_file, "show")
    check(rc == 3 and "conversation_config.agent.prompt.llm" in out, f"show: exit 3, the llm named (rc {rc}: {out[-300:]})")
    rc, out = frontdoor(s, eleven, env_file, "push", "--apply")
    check(rc == 0 and eleven.writes() == [("PATCH", f"/v1/convai/agents/{AGENT}")],
          f"--apply: the agent PATCHed, no tool (got {eleven.writes()})")
    check(eleven.agents[AGENT]["conversation_config"]["agent"]["prompt"]["llm"] == "gemini-3.5-flash",
          "the new model on the agent")
    rc, out = frontdoor(s, eleven, env_file, "show")
    check(rc == 0 and "in line" in out, f"show after: in line (rc {rc})")
    # the entry's own zone wins over LCARS_TZ
    entry(s, json.dumps({"agent_id": AGENT, "llm": "gemini-3.5-flash", "timezone": "America/Chicago"}), eid)
    rc, out = frontdoor(s, eleven, env_file, "show")
    check(rc == 3 and "conversation_config.agent.prompt.timezone" in out and "America/Chicago" in out,
          f"show: the entry's timezone differs, and is the zone set (rc {rc}: {out[-300:]})")
    rc, out = frontdoor(s, eleven, env_file, "push", "--apply")
    check(rc == 0 and eleven.agents[AGENT]["conversation_config"]["agent"]["prompt"]["timezone"] == "America/Chicago",
          "--apply: the entry's zone on the agent")
    # the language each call starts in: one of the presets, or refused with the list
    entry(s, json.dumps({"agent_id": AGENT, "llm": "gemini-3.5-flash", "timezone": "America/Chicago", "language": "ro",
                         "max_minutes": 14}), eid)
    eleven.seen.clear()
    rc, out = frontdoor(s, eleven, env_file, "push")
    check(rc == 0 and eleven.writes() == [] and "calls start in ro" in out and "the agent offers en, ro" in out,
          f"push's dry run: the entry's language shown, and the languages offered (rc {rc}: {out[-400:]})")
    entry(s, json.dumps({"agent_id": AGENT, "language": "de"}), eid)
    eleven.seen.clear()
    rc, out = frontdoor(s, eleven, env_file, "push", "--apply")
    check(rc == 1 and "'de'" in out and "one of en, ro" in out and eleven.writes() == [],
          f"push: a language with no preset refused with the list, nothing written (rc {rc}: {out[-300:]})")
    rc, out = frontdoor(s, eleven, env_file, "show")
    check(rc == 1 and "one of en, ro" in out, f"show: the same refusal (rc {rc}: {out[-300:]})")
    s.stop()


def main():
    tmp = pathlib.Path(killclean.mkdtemp(prefix="lcars-frontdoor-"))
    binary = os.environ.get("LCARS_TEST_BIN")
    if not binary:
        binary = str(tmp / "lcars")
        build(binary)
    eleven = Eleven()
    try:
        run_token(binary, tmp, eleven)
        run_script(binary, tmp, eleven)
    finally:
        eleven.httpd.shutdown()
    print(f"\n{checks[0] - len(fails)}/{checks[0]} passed")
    if fails:
        print("FAILED:\n  " + "\n  ".join(fails))
        sys.exit(1)
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
