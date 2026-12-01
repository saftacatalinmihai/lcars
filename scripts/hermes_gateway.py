"""A running Hermes session's model, set through its gateway: run by
Hermes's own Python, never ours (engineer.py's hermes_gateway, as
`hermes --run-module cProfile -o /dev/null <this file> ...`: the launcher's
interpreter with its venv on the path, which `--run-module` alone gives only
to a module on that path; cProfile runs a file, its numbers to /dev/null).

Why this and not `/model` typed into the TUI: both commit the pick (the
first turn after a typed `/model fable` ran on it), but typing needs the
TUI idle and free of dialogs, and the large-context guard opens one that
must be answered by keys. The gateway's `session.mutate operation=model`
(gateway/session_mutation_model.py) is revision-fenced, refused while a
turn runs (`session_busy`), and its guard answers `confirmation_required`
(the next reply re-reads the context uncached, once); the captain's pick
is that consent, so the same mutation is sent once more with the guard's
own token (PreparedMutations).

    model SID MODEL    commit MODEL (a name `/model` takes) on SID
    show SID           the policy's model, whether a turn runs, and the
                       question open on it (`ask`, ask_of), if any
    answer SID         settle that question with the page's answer, its JSON
                       on stdin (request_of), in the connection that resumes

One line of JSON on stdout: {"ok": true, ...} or {"ok": false, "error": ...};
exit 0 either way, 2 for bad arguments. Never starts a gateway (discovery
only), never types into a TUI.
"""

import asyncio
import json
import os
import re
import sys
from pathlib import Path

SID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{5,127}$")
MODELS = ("fable", "opus", "sonnet", "haiku")
# an approval's choices the page may send, in the card's order: never
# "always" (the spec's H1: a standing permission is given at the terminal)
CHOICES = ("once", "session", "deny")
REC = " (Recommended)"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
# a question settled before the answer came: the lock's status, the
# approval's refusal (the turn moved on, a timeout, the terminal's key)
STALE = ("expired", "already_resolved", "stale_generation")


def say(**kw):
    print(json.dumps(kw))


async def attach(home):
    """The gateway's client for HERMES_HOME, or LookupError when none
    serves it (main says it, as every failure)."""
    from hermes_cli.gateway_client import connect_gateway
    from hermes_cli.gateway_runtime import discover_gateway_endpoint

    found = await asyncio.to_thread(discover_gateway_endpoint, home, timeout=3)
    if found.endpoint is None:
        raise LookupError("no gateway serves " + str(home) + " (" + str(found.state) + ")")
    return connect_gateway(endpoint=found.endpoint)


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


def clarify_of(req):
    params = req.get("params") if req.get("method") == "clarify" else None
    qs = params.get("questions") if isinstance(params, dict) else None
    if not isinstance(req.get("id"), str) or not isinstance(qs, list) or not qs:
        return None
    answers = params.get("answers") if isinstance(params.get("answers"), dict) else {}
    out = [question_of(q, answers) for q in qs]
    return None if None in out else {"kind": "clarify", "id": req["id"], "questions": out}


def approval_of(p):
    if not isinstance(p, dict) or p.get("kind") != "approval" or not isinstance(p.get("prompt_id"), str) \
            or not isinstance(p.get("execution_generation"), int) or not isinstance(p.get("command"), str):
        return None
    offered = p.get("choices") if isinstance(p.get("choices"), list) else []
    ch = [c for c in CHOICES if c in offered]
    # none it knows (a renamed choice): None, the screen's card, never one with no button
    return {"kind": "approval", "id": p["prompt_id"], "gen": p["execution_generation"],
            "command": p["command"], "why": str(p.get("description") or ""), "choices": ch} if ch else None


def ask_of(snap):
    """The question open on a `session.resume` snapshot, as the poll's
    `ask`: the clarify batch first (its own request, `open_requests`), else
    the approval (`prompts`), else None. Hermes's gateway is a private API
    (0.22 as of 11-28): any shape this does not know is None, never a guess,
    so the page keeps the screen's card instead of a wrong one."""
    reqs = snap.get("open_requests") or []
    prompts = snap.get("prompts") or []
    if not isinstance(reqs, list) or not isinstance(prompts, list):
        return None
    if reqs:
        return clarify_of(reqs[0]) if isinstance(reqs[0], dict) else None
    return approval_of(prompts[0]) if prompts else None


def request_of(sid, text):
    """The gateway request the page's answer is, as (method, params), or
    None: checked before any connection. A clarify's {kind, id, qid,
    answer} locks one question (a string, or a multi-select's list), with
    no `session_id` (the gateway refuses one); an approval's {kind, id,
    gen, choice} answers its prompt, the choice one of CHOICES."""
    try:
        b = json.loads(text)
    except ValueError:
        return None
    if not isinstance(b, dict) or not isinstance(b.get("id"), str) or not ID_RE.match(b["id"]):
        return None
    a = b.get("answer")
    words = isinstance(a, str) or isinstance(a, list) and all(isinstance(x, str) for x in a)
    if b.get("kind") == "clarify" and words and isinstance(b.get("qid"), str) and ID_RE.match(b["qid"]):
        return "clarify.lock", {"request_id": b["id"], "question_id": b["qid"], "answer": a}
    if b.get("kind") == "approval" and b.get("choice") in CHOICES and type(b.get("gen")) is int:
        return "approval.respond", {"session_id": sid, "execution_generation": b["gen"],
                                    "prompt_id": b["id"], "choice": b["choice"]}
    return None


async def answer(home, sid, method, params):
    async with await attach(home) as client:
        await client.rpc("session.resume", session_id=sid)
        st = (await client.rpc(method, **params)).get("status")
    if st not in ("ok", "resolved"):  # a stale one's status: main says it as STALE's
        raise ValueError(st)
    say(ok=True, status=st)


async def show(home, sid):
    async with await attach(home) as client:
        snap = await client.rpc("session.resume", session_id=sid)
    info = snap.get("info") or {}
    say(ok=True, model=info.get("model") or "", effort=info.get("reasoning_effort") or "",
        running=bool(snap.get("running")), revision=snap.get("revision"), ask=ask_of(snap))


async def model(home, sid, want):
    from hermes_cli.gateway_client import GatewayClientError
    from hermes_cli.gateway_mutations import PreparedMutations

    async def consent(_refusal):
        return True

    async with await attach(home) as client:
        snap = await client.rpc("session.resume", session_id=sid)
        if snap.get("running"):
            return say(ok=False, error="busy")
        try:
            res = await PreparedMutations().apply(client, sid, "model", {"model": want}, confirm=consent)
        except GatewayClientError as e:
            return say(ok=False, error="busy" if str(e) == "session_busy" else str(e))
        after = await client.rpc("session.resume", session_id=sid)
    info = after.get("info") or {}
    say(ok=True, status=res.get("status") or "", model=info.get("model") or "", revision=after.get("revision"))


def main(argv):
    if len(argv) < 2 or argv[0] not in ("model", "show", "answer") or not SID_RE.match(argv[1]):
        print(__doc__, file=sys.stderr)
        return 2
    if argv[0] == "model" and (len(argv) != 3 or argv[2] not in MODELS):
        print("a model is one of " + ", ".join(MODELS), file=sys.stderr)
        return 2
    req = request_of(argv[1], sys.stdin.read()) if argv[0] == "answer" else None
    if argv[0] == "answer" and (len(argv) != 2 or req is None):
        print("an answer is a clarify's {kind, id, qid, answer} or an approval's {kind, id, gen, choice},"
              " its choice one of " + ", ".join(CHOICES) + " (never always)", file=sys.stderr)
        return 2
    home = Path(os.environ.get("HERMES_HOME") or os.path.expanduser("~/.hermes/profiles/no1"))
    try:
        if argv[0] == "show":
            asyncio.run(show(home, argv[1]))
        elif req:
            asyncio.run(answer(home, argv[1], *req))
        else:
            asyncio.run(model(home, argv[1], argv[2]))
    except Exception as e:  # the gateway's refusal or a transport failure: said, never a traceback
        stale = str(e) in STALE  # a refusal is the client's GatewayRPCError, its str the reason
        say(ok=False, error="already answered" if stale else type(e).__name__ + ": " + str(e)[:300])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
