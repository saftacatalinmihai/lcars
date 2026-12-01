"""LCARS's Hermes plugin `lcars-live` (docs/design/voice-live-narration.md,
section 11): Number One's reply as the model streams it, written to a small
file beside the session's mirror, so the console says its first sentence
before the reply is whole.

Why: Hermes writes an assistant row to state.db only once its model call is
done, its tool calls included (the row the mirror and the poll read), so the
sentence Number One writes before a tool waited for the whole call - 8.5 s
after a spoken question, where the sentence itself was there about 4 s in.
Shell hooks see no stream; a plugin's on_stream_delta does.

    STATE/hermes/live-<sha1(session)[:12]>.json
    {"sid", "turn", "it", "q", "t", "at0", "at", "end"}

`q` is the start of the turn's user message (pre_llm_call), by which the
page says only the turn of the captain's own spoken words; `t` the text so
far; `at0` when the stream began, `at` the last write (epoch seconds);
`end` once the model call ended. Written whole or not at all (a reader
never sees half a file), at a sentence's end or every WRITE_EVERY seconds,
not on every token.

Hermes runs each hook callback on a worker thread of its own, so a delta
and the end of one stream can come in either order: one lock, and the
stream keyed by (session, turn, iteration). Every session of the process
(the dashboard's, the gateway's) gets its file; the poll reads Number
One's alone. The stdlib only, and nothing ever raised into Hermes: an
observer never fails a turn.
"""

import glob
import hashlib
import json
import os
import re
import threading
import time

STATE = os.environ.get("LCARS_ENG_STATE") or os.path.join(os.path.expanduser("~"), ".local/state/lcars-eng")
WRITE_EVERY = 0.4
Q_MAX = 2000
T_MAX = 16000
KEEP_S = 86400
_END = re.compile(r"[.!?…\n]")
_lock = threading.Lock()
_turns = {}    # (sid, turn) -> the user message's start
_cur = {}      # sid -> the stream being written


def live_path(sid, state=None):
    """harness_hermes.live_path's twin (test_harness_hermes holds the two
    to the same name): the plugin cannot import engineer.py's scripts."""
    return os.path.join(state or STATE, "hermes", "live-" + hashlib.sha1(sid.encode()).hexdigest()[:12] + ".json")


def _write(s):
    path = live_path(s["sid"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({k: s[k] for k in ("sid", "turn", "it", "q", "t", "at0", "at", "end")}, f, ensure_ascii=False)
    os.replace(tmp, path)
    s["wrote"] = time.time()


def _prune(state=None):
    """A session's file outlives its stream; a day's are dropped."""
    now = time.time()
    for p in glob.glob(os.path.join(state or STATE, "hermes", "live-*.json")):
        try:
            if now - os.path.getmtime(p) > KEEP_S:
                os.unlink(p)
        except OSError:
            pass


def on_pre_llm_call(session_id="", turn_id="", user_message=None, **_kw):
    try:
        q = user_message if isinstance(user_message, str) else ""
        with _lock:
            _turns[(str(session_id), str(turn_id))] = q[:Q_MAX]
            while len(_turns) > 64:
                _turns.pop(next(iter(_turns)))
    except Exception:  # noqa: BLE001 - see the docstring
        pass
    return None


def _stream(sid, turn, it, now):
    """The stream's record, a new one (and its file started) when the key moved."""
    s = _cur.get(sid)
    if not s or (s["turn"], s["it"]) != (turn, it):
        if s is None:
            _prune()
        s = _cur[sid] = {"sid": sid, "turn": turn, "it": it, "q": _turns.get((sid, turn), ""), "t": "",
                         "at0": round(now, 3), "at": round(now, 3), "end": False, "wrote": now}
    return s


def on_stream_delta(session_id="", turn_id="", iteration=0, delta="", kind="text", **_kw):
    try:
        if kind != "text" or not isinstance(delta, str) or not delta or not session_id:
            return
        now = time.time()
        with _lock:
            s = _stream(str(session_id), str(turn_id), int(iteration or 0), now)
            if s["end"] or len(s["t"]) >= T_MAX:
                return
            s["t"] = (s["t"] + delta)[:T_MAX]
            s["at"] = round(now, 3)
            if _END.search(delta) or now - s["wrote"] >= WRITE_EVERY:
                _write(s)
    except Exception:  # noqa: BLE001
        pass


def on_stream_end(session_id="", turn_id="", iteration=0, final_text="", finished=True, **_kw):
    try:
        if not session_id:
            return
        now = time.time()
        with _lock:
            s = _stream(str(session_id), str(turn_id), int(iteration or 0), now)
            if isinstance(final_text, str) and final_text.strip():
                s["t"] = final_text[:T_MAX]
            s["end"], s["at"] = True, round(now, 3)
            _write(s)
            # a failed attempt: Hermes's retry streams the same iteration
            # again, as a stream of its own (a new at0)
            if finished is False:
                _cur.pop(s["sid"], None)
    except Exception:  # noqa: BLE001
        pass


def register(ctx):
    ctx.register_hook("pre_llm_call", on_pre_llm_call)
    ctx.register_hook("on_stream_delta", on_stream_delta)
    ctx.register_hook("on_stream_end", on_stream_end)
