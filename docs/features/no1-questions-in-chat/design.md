# Design: Number One's questions, answered in the chat

## The kill criterion (design-first.md): PASS

Proved on 2026-11-28, before any design, on a scratch Hermes 0.22.6 (the
box's install, read-only) in its own `HERMES_HOME`
(`~/.cache/lcars-scratch/obrien-c33/hermes-home`, removed afterwards).
Nothing of the `no1` profile, Number One's gateway or pane, the default
profile's data or any engineer's pane was touched; the two live units
(`hermes-gateway-no1`, `hermes-gateway`) were active before and after.
No model credits: a stand-in OpenAI-compatible model (`provider: custom`,
a local HTTP server) answered a user turn with a `clarify` call of three
questions (single-select, multi-select, open-ended), the clarify's
result with a `terminal` call that needs approval (a recursive delete of
a scratch directory), then "Done.". The scratch gateway ran as `hermes
gateway run`, the TUI as `hermes chat --tui -m stub --continue
scratch-ask --create-if-missing` (Number One's own argv, `H.argv`) in a
pty of our own with a pyte screen. Each step was one short-lived client,
attached exactly as `scripts/hermes_gateway.py`'s `attach` attaches
(discovery, `connect_gateway`), run by Hermes's Python (`hermes
--run-module cProfile -o /dev/null <file>`), one connection per step.

1. **Read.** `session.resume` answered with `open_requests: [{id:
   "srq-…", method: "clarify", params: {questions: [{qid: "q0", question,
   choices: ["main (Recommended)", "a new branch"], multi_select}, …]}}]`
   and `prompts: []`; with the approval up, `prompts: [{kind: "approval",
   prompt_id, execution_generation: 1, command, description, choices:
   ["once", "deny", "session", "always"], timeout_s: 300}]`. Hermes has
   already put "(Recommended)" on the first choice, and adds no "Other"
   row to the data (its panel draws one).
2. **Settle the clarify.** `clarify.lock {request_id, question_id,
   answer}` in the same connection: `{status: "ok", remaining: ["q1",
   "q2"]}`, then `["q2"]`, then `[]`. A multi-select's answer is a list
   (`["make check", "perf"]`), an open one a string. **With a
   `session_id` param it is refused `invalid_params`**: the lock takes
   the three fields only. A lock does not redraw the TUI (its panel kept
   "0/3 answered"), but the next `session.resume` carries
   `params.answers: {"q0": …}`; the last lock settled the request, the
   TUI's panel closed, and the model got exactly the answers locked
   (`user_response` per question, `outcome: submitted`).
3. **Settle the approval.** `approval.respond {session_id,
   execution_generation, prompt_id, choice: "deny"}`: `{status:
   "resolved"}`; the TUI's boxed prompt closed, the command was never
   run (the directory kept), the model got "BLOCKED: Command denied by
   user", the turn ended.
4. **Stale.** After the turn moved on: `approval.respond` on the old
   prompt is the error `stale_generation`, `clarify.lock` on the old
   request `{status: "expired"}`. Never a keystroke into the next prompt.

Both screens (the clarify panel: no border, its choices `▸ 1. main
(Recommended)`; the approval: a `╔═══` box, `║ ▸ 1. Allow once`) and the
replies are kept, made up (the ids, the session, the command `make check`,
the reason), as fixtures: `scripts/testdata/hermes/resume-clarify.json`,
`resume-approval.json`, `replies.json` (each request sent and what came
back, the stale answers, the refused `session_id`), and
`lcars-ui/test/hermes_asks.json` (the `ask` the poll carries for each,
and the two screens). The scratch's own captures are in
`~/.cache/lcars-scratch/obrien-c33/kill-proof/`.

## Reuse map

| AC | delivered by (header function, page family, view) | extension needed |
|---|---|---|
| AC-1 `ask` on the blocked poll | `cmd_poll`'s blocked branch (engineer.py), `hermes_gateway.py`'s `show` (already `session.resume`), `H.gateway_argv` | `ask_of(snap)` in hermes_gateway.py, `show` saying `ask`; the poll asks it for Number One in Hermes only (`harness_of(st) == "hermes"`), through `hermes_gateway()` (refactor-before), kept 15 s |
| AC-2 the card | `engCard` (the qcard mount, its redraw on a change), the Open questions' CSS (`.oqchs`, `.oqc`, `.rec`, `.on`, `.oqrec`, `.oqa` 16px, `.oqacts`, `.oqst.bad`): 44px choices and a 16px field already, no CSS added | `engAskHtml(e)` beside `engCard`; `engAskNow(e)` the question shown (approval read as a one-question form of three choices, `ENG_APPROVE`) |
| AC-3 the answer | `engAnswer` (one door for a tap and a voice order), the chat's sys line with `live` (as `engModelSet`), `engApi` (apiNet: never the outbox, so offline fails at once), the `/engineer/<name>/<verb>` stdin family (`thread`) | `engAskSend` (fold, POST, the failure on the card with Retry); `POST /engineer/number-one/answer` (the `thread` branch, a table of two); `cmd_answer`; hermes_gateway.py's `answer` op |
| AC-4 voice | `VCMDS`' "answer {*}" → `engAnswer`, `varPressSaid`'s "press two" → `engAnswer` (unchanged) | `engAnswer` finds a button by `data-k` or by its label (`data-l`), so "answer allow once" is the tap; one order "send the answer" → `engAnswer("send")` |
| AC-5 the fallback | `engCard`'s chips | the box's borders off each line before the chips (`engUnbox`), `▸` beside `❯` as a selection mark, no "Always allow" chip, the empty screen's hint |

## Shared code changed

- **`hermes_gateway(op, sid, stdin=None)` in engineer.py** (refactor-
  before): Hermes's gateway script run by Hermes's Python, as
  `hermes_commit_model` runs it today (the argv, `HERMES_HOME`, the
  timeout, the last line's JSON, a failure said as `{ok: false, error}`,
  exit 2 as `bad`). Three callers: `hermes_commit_model` (today),
  the poll's ask, `cmd_answer`. Deep: one call, the process, its
  environment and every failure behind it.
- **`scripts/hermes_gateway.py`**: `show` also says `ask`; a new op
  `answer SID` (its request as JSON on stdin, checked before any
  connection: the kind, the ids' shapes, an approval's choice one of
  `once`, `session`, `deny` - never `always`). `ask_of(snap)` is pure, so
  the fixtures test it without Hermes. Callers: engineer.py's poll and
  `cmd_answer` (and `hermes_switch`'s `model`, as today).
- **`engAnswer` (the page)**: already the one door of the card's chips,
  "answer {*}" and "press two"; it now also resolves a choice by its
  words and hands a structured card's button to `engAskPress`. No second
  copy of the door.
- **`POST /engineer/<name>/answer`**: the `thread` branch of
  `lcars_engineer.h` made a two-row table (`thread` → `thread-req`,
  `answer` → `answer`): the body handed to the script on stdin, capped,
  never in argv.

docs/architecture/libraries.md: the scripts table gains
`scripts/hermes_gateway.py` and engineer.py's `hermes_gateway`; the page's
basics gain the question card's door (`engCard`, `engAnswer`).

## Data

None. Nothing reads or writes an entry: the question is the gateway's,
the answer goes to the gateway. The poll's 15-second keep of the last
`ask` is a file in engineer.py's state (`STATE/no1-ask.json`, a cache,
like the seat's lock files: no one reads it but the poll), taken away by
an answer and by any poll that does not find Number One blocked.

## Flow

```
poll (blocked, Number One, Hermes)
  └ hermes_gateway("show", sid) ─ session.resume ─ ask_of(snap) ─┐
  res.ask = {kind: clarify, id, questions[{qid,text,choices,rec,multi,done}]}
          | {kind: approval, id, gen, command, why, choices[once,session,deny]}
          | absent (no gateway, a refusal, a shape it does not know)
page: engCard ── r.ask ? engAskHtml(e) : today's card (engUnbox, chips, ↑ ↓ Enter Esc)
  tap / "answer 2" / "answer a new branch" / "send the answer"
  └ engAnswer(k) ── button by data-k or label ── engAskPress
       multi: toggle (pressed) ── Done = data-k "send"
       else: engAskSend(t, cur, answer)
          same frame: sys line "Answered: <words>" live (sending), the next question
          POST /engineer/number-one/answer {kind, id, qid|gen, answer|choice}
            └ cmd_answer ─ hermes_gateway("answer", sid, stdin=body) ─ resume + lock|respond
          ok: line settles; fail: line "not sent: <why>", the card brings the
              question back, the choice or the text kept, Retry (data-k "retry")
          engPoll ─ the next ask (`done` per question) or none
```

## Refactor-before

1. `hermes_gateway(op, sid, stdin=None)` out of `hermes_commit_model`
   (engineer.py), no behaviour changed: test_harness_hermes.py's model
   checks pass unchanged. Net 0.
2. `H.gateway_argv` takes `ask`'s op set (`model`, `show`, `answer`): a
   tuple widened. Net 0.

## Growth forecast

| file | net prod lines |
|---|---|
| lcars-ui/index.html (the engineer's model section: `engCard`, `engUnbox`, `ENG_APPROVE`, `engAskNow`, `engAskHtml`, `engAskPress`, `engAskSend`, `engAnswer`; the commands: one order) | +52 |
| scripts/hermes_gateway.py (`ask_of`, `show`'s `ask`, `answer`, its checks in `main`) | +38 |
| scripts/engineer.py (the poll's ask and its keep, `cmd_answer`, the verb's row; the runner moved, net 0) | +24 |
| lcars_engineer.h (the `thread` branch a table of two) | +4 |
| scripts/harness_hermes.py (the op tuple) | 0 |
| **total** | **~118** of 123 |

Per criterion: AC-1 ~44 (ask_of, show, the poll and its keep), AC-2 ~22,
AC-3 ~40 (answer, cmd_answer, the route, engAskSend), AC-4 ~6, AC-5 ~6;
none over 60. Against `growth.py history`'s median of 172 (p25 71) it is
below the median. No vendored code, no CSS: the card wears the Open
questions' classes.

## Risks and ADRs

No ADR: nothing here is hard to undo (a structured card that stops
appearing leaves today's card; the route and the op are additive), and
no ADR is reversed.

- **A private API that moves** (the critique's risk 3): `open_requests`,
  `clarify.lock` and the canonical `approval.respond` are Hermes 0.22
  internals. `ask_of` gives no `ask` for any shape it does not know, so an
  upgrade falls back to AC-5's card; the fixtures are the contracts'
  field names as the scratch spoke them. `clarify.lock` refuses a
  `session_id` today: if an upgrade starts to want one, the answer fails
  visibly with Retry, never silently.
- **"blocked" while a clarify waits**: the poll asks only when herdr says
  Number One is blocked. The captain's report shows the approval as a
  card (blocked); a clarify was seen blocked in the brief's words. If
  herdr ever reads the clarify panel as working, no card appears (as
  today); the first live clarify after the deploy is the check.
- **A late answer**: a request times out (the approval's `timeout_s:
  300`; a clarify's is Hermes's). A late tap is `expired` or
  `stale_generation`, said as "already answered" on the card's line,
  never resent.
- **The poll's cost**: one run of Hermes's Python (~0.65 s measured,
  plus the RPC) per 15 s while Number One is blocked, never otherwise.
- **"Always allow"** (H1): the card, its orders and the `answer` op
  never send it (`CHOICES` in hermes_gateway.py, checked before any
  connection); the fallback card drops its chip too. The arrows and Enter
  on the fallback card still reach it on the terminal's own list, as
  today: that is the terminal's, the keys go only where the captain
  moves them.

H2 red flags this design raises:

- index.html in two sections: "an engineer's model" (the card's code)
  and "the commands" (one `VCMDS` order, "send the answer", and the help
  of "answer {*}"). The order is CLAUDE.md's voice rule; nothing else
  moves outside the card's section.
- `scripts/engineer.py` (its own "engineer.py:" commit) and
  `lcars_engineer.h` (its own commit): expected by the order.
- None of: a new `lcars_*.h`, a new section or `/* =====` block, a
  vendored dependency, the classified or csp blocks or `sw.js`,
  `no1_hermes_seed.py`, the guard or the deny list, a change to the
  protocol the session server speaks (only its existing methods are
  called), an ADR reversed, a forecast over budget.
