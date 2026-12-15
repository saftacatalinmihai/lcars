# Design: Number One through Hermes's API server (no1-hermes-api)

The spec's ACs, as amended at design (spec.md: AC-1's lines i-n, AC-2,
AC-6, AC-8), built from what is there. The kill proof is kill.md, rounds 1
to 3; the decision and its alternatives are
[ADR 0008](../../adr/0008-no1-through-hermes-api.md). The critic's seven
conditions (critique.md) are held below, each where it lands, marked
**C1** to **C7**.

**Round 3 in one paragraph** (kill.md): on the real provider path (the
`claude-subscription-directsdk` plugin driving a stand-in `claude`), a
limit refusal reached `api_request_error` (429, `rate_limit`, the limit's
words) and the fallback's model `on_session_end`; `reasoning_effort` on a
run reached `claude -p --effort` on the turn's own model (a fallback's call
runs at the profile's level). So **`H.last_turn`, `H.runs`, `model-check`
and the typed `/reasoning` are deleted** (**C2** holds). And one finding
moves the design: the session's model lock is accepted and *not applied*
to a `/v1/runs` run, while `model` on the run is. **The model rides each
say beside the effort**; nothing is committed on the session.

## Reuse map

| AC | delivered by | extension needed |
|---|---|---|
| AC-1 the contract | `scripts/test_hermes_contract.py`: `check`, `src`, `static`, `stop_scratch`, the `Model` stand-in, the recorder | its live part runs `hermes gateway run` with the API server on the scratch home (in place of `chat -q`) and adds the lines a-n; the RPC, Python-name, agent.log and SQL lines go with their code (T9) |
| AC-2 session made, recorded, viewer | `hermes_start` / `hermes_clear` / `hermes_clear_undo` (engineer.py), `H.next_title`, `H.argv`, `seat_reopen`, `past` | `H.new_session(title)`; `hermes_start` makes one when the recorded id is not the API's (`st["hermes_api"]`), the TUI started `--resume <id>`; `hermes_follow`, `hermes_launch_error`, the `by_title` loop go |
| AC-3 the say | the seven `herdr("agent", "prompt", ...)` sites, `no1_deliver`'s `typed`, the flusher's slip id | **R1** `prompt_into(name, text, key=None)`; its Hermes branch is `H.say` (`/v1/runs`, `Idempotency-Key`, `model`, `model_options`) |
| AC-4 the mirror | `H.sync` (its lock, its `.pos`, `mirror_path`), `H.as_claude`, `transcript`, `last_words` (engineer.py) | `H.sync` reads `GET .../messages`' active rows in place of state.db, by id as today, a compaction's copies skipped by `H.copy_key` (flow 3); `as_claude` takes `tool_calls` as a list too; the turn-ended hook's last words are `last_words(NO1)`, `H.last_message` goes |
| AC-5 ask and answer | `ask_fields`, `cmd_answer` (exit 2/3/1), the gateway script's `question_of`, `approval_of`, `CHOICES`, `REC`, `ID_RE` (moved, not rewritten), `lcars-ui/test/hermes_asks.json` (unchanged) | `H.run_ask(sid, state)`, `H.answer(sid, state, text)` on the newest recorded run; the 15 s keep file and its cut go; `hermes_gateway.py` is deleted |
| AC-6 model, effort, who answered | `model_of`, `effort_of`, `cmd_setting`, `model_fields`, `model_used`, `cmd_hermes_hook`'s `model_seen` | the pick rides each say (`prompt_into`); `api_request_error` recorded (`model_tried`, `model_why`), cleared at `pre_llm_call`; `model_restart` is a no-op for Hermes; the gateway commit, `model-check` and the typed level go |
| AC-7 the compressions cue | `no1_gauge`, `NO1_DUE_COMPRESSIONS`, `H.compression_point` | `post_compaction` counted in `cmd_hermes_hook` (`st["compressions"]`, reset with `fresh_at` at a new session); `H.fresh_start`, `H.lineage`, `H.session` go |
| AC-8 the API not usable | `no1_deliver`'s "wait" (the inbox keeps the note), `cmd_say`'s `fail("not delivered: ...")`, the poll's `{}` | `H.Down` raised by `H.api`; `H.settle_lost` from `cmd_no1_flush` and `watch` (**C3**, decided at T1: resolve a crash's `unknown` run, resend nothing); a `404` on a recorded run is ended (**C7**) |
| AC-9 the key | `env_file_value` (journal_api.py) is the captain's file, not this one: a 6-line `.env` read in `H.api_key`; the guard's rules are data (`HERMES_DENIES` in the seed) | the seed writes the `.env` lines and the key; needles added to `HERMES_DENIES`; no guard code change |
| AC-10 nobody else | `harness_of(st) == "hermes"` gates every `H.` API call | none; a stand-in listener counts no connection |

## Shared code changed

**`scripts/harness_hermes.py`, the client** (beside `H.sync`; no new file).
Named callers: engineer.py's say, flusher, refresh, poll, answer, start,
clear and watchdog; `test_hermes_contract.py`'s live lines. Deep: seven
small functions over the bearer, the key, the port, the run record, the
retry under one key, the source check, the shapes of `pending_controls`
and the lost-run rule.

```python
class Down(Exception)                        # the API not usable: refused, no key, 401, 5xx, a shape not known
def api_key(home=None)                       # API_SERVER_KEY from <home>/.env, in this process; None
def api(method, path, body=None, headers=None, home=None, timeout=10)
                                             # -> (status, obj); the URL 127.0.0.1:<API_SERVER_PORT or 8642>,
                                             # $LCARS_HERMES_API for the tests; raises Down; never logs the key
def new_session(title, home=None)            # POST /api/sessions; a 400 invalid_title tries title-2, -3 (C5);
                                             # the 201's session.source must be "api_server"; -> its id
def say(sid, text, key, model, effort, state, home=None)
                                             # model in MODELS, effort in EFFORTS, else ValueError before any request;
                                             # POST /v1/runs {input, session_id, model, model_options:
                                             # {reasoning_effort}} + Idempotency-Key; one retry on a connection error
                                             # under the same key; a 409 is Down("not the API's session");
                                             # the run kept in <mirror>.runs.json {run, key, at} (20 newest)
def run_ask(sid, state, home=None)           # GET /v1/runs/<newest>: pending_controls as the poll's ask
                                             # (hermes_asks.json's shapes), a 404 or a shape not known -> None
def answer(sid, state, text, home=None)      # the page's JSON, checked before any request (request_of's rules,
                                             # "always" refused: ValueError); POST .../approval or .../clarify on
                                             # the newest run (a clarify's generation read from the run first);
                                             # a 404, 409 or an `id` not the newest run's -> LookupError (stale)
def settle_lost(sid, state, home=None)       # each kept run: `unknown` (a crash cut its turn) -> POST
                                             # .../resolve-unknown {admission_id, execution_generation}, the
                                             # queue behind it then runs; settled or 404 (C7) -> dropped from
                                             # the record; queued or running -> kept; -> how many resolved
def copy_key(row)                            # a row's key across a compaction's copies: a tool result by its
                                             # call id, a tool call by its calls' ids, else role and text
```

**C3, decided at T1** (AC-1 line i, on Hermes 0.22.6). A say queued at a
gateway **restart** (SIGTERM, systemd's) is run by the new gateway
(`completed`, a generation); the turn running then ends `cancelled` with
its generation, never run again, and the queued say's turn carries
Hermes's "the previous turn was interrupted" note. At a **crash**
(SIGKILL) the running turn comes back `unknown`, **not terminal**, and
Hermes **pauses the session's whole queue behind it** (its own rule: only
the sender knows whether to resend) until `POST
/v1/runs/{id}/resolve-unknown {admission_id, execution_generation}`;
then it ends `cancelled` and the queued say runs. So no say is lost and
none needs sending again: `resend_lost` (its resend under `key+`, the
say's text in the run record) is dropped for `settle_lost`, which resolves
an `unknown` run the client made, as Hermes's Discard does. The run cut
was a say that started (its user row is in the session; Number One's next
turn is told) and is ended, as AC-8 has it. Were a later Hermes to drop a
queued say, line (i) fails and the resend comes back with that evidence.

The ask's shapes (unchanged on the page): an approval control is
`{kind: "approval", id: prompt_id, gen: execution_generation, command,
why: description, choices: CHOICES ∩ offered}` (`approval_of`, moved); a
clarify control `{kind: "clarify", prompt_id, execution_generation,
question, choices, multi_select}` is a one-question ask `{kind:
"clarify", id: <run id>, questions: [{qid: prompt_id, text: question,
choices, rec, multi: multi_select, done: false}]}` (`question_of`, moved;
Hermes's trailing `\nReply "skip" to skip this question.` taken off the
text, `(Recommended)` as today), anything else `None` (the page's screen
card). **Decided at T1 (AC-1 line d):** Hermes opens a multi-question
clarify **one control at a time** (the next opens once the last is
answered), so an ask always holds one question; the page's card draws one
with no "n of m" (`of > 1` in its heading) and its `asked` map is keyed
`id:qid`, so the next question, same run id, new `qid`, shows on the next
poll. `hermes_asks.json` is unchanged (the page's three-question form
stays tested); T3's `Ask` compares a one-question ask with its first
question. The answer `{kind: "clarify", id, qid, answer}` posts
`{request_id: qid, execution_generation, answer}`, the generation the
control's own, read from the run; `{kind: "approval", id, gen, choice}`
posts `{request_id: id, execution_generation: gen, choice}`.

**`scripts/engineer.py`, `prompt_into(name, text, key=None)`** (R1). The
one way to put words into an agent's session: herdr's `agent prompt`
(the leading-dash guard inside), or, for Number One in the `hermes`
harness, `H.say` with the recorded id (`st["hermes_api"]`), the pick
(`model_of`, `effort_of`) and `key` or a fresh uuid. Returns "" or why
not. A recorded session that is not the API's is refused here ("Number
One's session is not the API's: refresh Number One"). Callers today:
`cmd_say`, `cmd_retitle_wait`, `clear_session`, `tell`,
`no1_deliver` (key `slip-<row id>`: **C6**), `cmd_refresh`,
`cmd_refresh_go`. `submit_if_left` returns at once for the `hermes`
harness (nothing was typed).

**C6, the key.** An inbox note's key is its slip's row id: the flusher's
resend of one slip is one run. A direct say's key is made once in the say
process and held across its one retry; the console's Retry after a
failure is a new say by the captain's tap (no id reaches `engineer.py say`
from the page, and the route does not change). Hermes keeps a key 24 h
(`RETENTION_SECONDS`, `gateway/platforms/api_server_run_idempotency.py`;
AC-1 line k records it).

docs/architecture/libraries.md: the `hermes_gateway.py` and
`hermes_gateway(op, ...)` rows replaced by the client's row and
`prompt_into`'s (T10).

## Data

No entry is read or written by this feature; no kind, no schema. Files,
all in engineer.py's state directory (as today's mirrors):

| file / field | change |
|---|---|
| `hermes/h<hash>-<sid>.jsonl` (the mirror) | unchanged lines; written from `/messages` |
| `<mirror>.pos` | was state.db's last id as a bare number; now `{"id": last row id taken, "keys": [the copy_key hashes of the last 200 rows taken]}`; a bare number (a mirror begun on state.db) is read as `{"id": n, "keys": []}` |
| `<mirror>.runs.json` | new: the 20 newest runs said, `{run, key, at}` (never the bearer key; no text: nothing is resent) |
| `no1-ask.json` | deleted with the keep (the ask is one loopback GET, no Python to start) |
| engineer state, Number One | new `hermes_api` (the id the API made), `compressions`, `fresh_at`, `model_tried`, `model_why`, `model_told`; gone `model_set`, `model_sid`, `effort_set`, `effort_sid` |

## Flow

1. **Start / clear (AC-2, C5).** `hermes_start`: the profile seeded; if
   `st["session"] != st.get("hermes_api")`: `H.new_session(H.next_title(..))`
   (on `Down` the start fails, saying the API on 127.0.0.1:8642 does not
   answer and that the gateway unit needs the seed and a restart: no
   service is restarted by a start - the orchestrator's change at H2,
   the restart is the cut-over's step 3, Number One's), the old id kept in `past`
   when it has a mirror, `hermes_api`, `session`, `fresh_at` recorded,
   `compressions` 0. Then herdr starts `hermes -p no1 chat --tui --resume
   <id>`; its error is the start's `note`, not a failure: the session is
   made. `hermes_clear` stays as it is (the uuid placeholder, the restart,
   `hermes_clear_undo` only when no session was made), less the `by_title`
   loop: **the 201 is the clear's success**.
2. **Say (AC-3).** `cmd_say` / the flusher / a refresh call
   `prompt_into(NO1, text, key)` -> `H.say`: one `POST /v1/runs`, the 202's
   run kept, the process exits. Hermes queues it behind a running turn (an
   API run or a line typed in the tab) and loads the history when it
   starts.
3. **Poll (AC-4, AC-5).** `transcript(sid)` -> `H.sync`: `GET
   /api/sessions/<sid>/messages?order=latest&limit=500`, the session's
   **active** rows (no `include_compacted`), oldest first; the rows above
   `.pos`'s id, `display_kind: hidden` skipped, an
   `internal_notification` user row kept as the say's line, each appended
   once through `as_claude`. **Decided at T1 (AC-1 line n):** the API
   gives no stable per-message key (`display_order`, `message_uid` and
   `display_identity` are dropped by `_row_to_message_dict` and
   `_message_response`), and with `include_compacted` an in-place
   compaction re-points earlier slots to copies with higher ids and paints
   the protected tail's assistant and tool copies again in slots of their
   own (their timestamps are new: `_carry_parent_timestamps` runs after
   the rows it would borrow from are archived). Active rows keyed by id
   are append-only (a copy is a new row, its id above every older one), so
   the one thing to handle is a compaction's copies: when the row at
   `.pos`'s id is no longer active (a compaction since), a new row whose
   `copy_key` - a tool result by its `tool_call_id`, a tool call by its
   calls' ids (a prune rewrites their payloads: Hermes's own
   `_stable_tool_key`), else role and text, never the timestamp - matches
   one of the last 200 rows taken is skipped, each taken row matched once.
   The cost is a word-for-word repeat (a second "yes") in the same read as
   a compaction being skipped: rare, and only from the console's view, not
   Hermes's. Rejected: mirroring `include_compacted`'s display slots by
   position (Hermes paints the copies twice), and keeping `H.sync` on
   state.db's `message_uid` (the coupling ADR 0008 removes, ~+15 lines of
   SQL kept and its contract line). A turn typed in the TUI is a row of
   the same session (line b checks it reaches `/messages`).
   `ask_fields`: while herdr shows Number One working or blocked,
   `H.run_ask`; else `{}`.
4. **Answer (AC-5).** `cmd_answer` -> `H.answer`: `ValueError` exit 2,
   `LookupError` exit 3 ("already answered"), `Down` exit 1: the route's
   400/409/500 unchanged (`test/code.py`'s `answer_checks`).
5. **Hooks (AC-6, AC-7).** `H.EVENTS` gains `api_request_error` and
   `post_compaction` (the seed writes them by `H.hooks`).
   `cmd_hermes_hook` takes a hook only when `session_id ==
   st["session"]` (an API session compacts in place: `hermes_ours`, the
   rotation block and their lineage go): `pre_llm_call` clears
   `model_why`; `api_request_error` records `model_tried` (its
   `extra.model`) and `model_why` (`error.message` less "Native API error:
   ", 200 characters); `on_session_end` records `model_seen` as today, and
   when the served model is not the one asked and the pair is not
   `model_told`, tells Number One once (`no1_send("[ops] ...")`, today's
   model-check words); `post_compaction` adds one to `compressions`.
   `model_fields`: `model` from `model_seen`, `model_fallback` when
   `model_tried` differs from it, `model_why`. `no1_gauge`:
   `compressions` and `fresh_at`.
6. **Lost turns (AC-8, C3).** `H.settle_lost` at the head of every
   `cmd_no1_flush` and in `watch()` (every five minutes): a run of ours
   Hermes holds `unknown` after a crash is resolved, so the says queued
   behind it run; nothing is said again (C3 above). After a crash a say
   waits at most until the next watch.
7. **The cut-over (Q3, C5)** is a refresh on the new code; the steps are in
   hermes-harness.md's new section (T10), in this order:
   1. Number One, on the TUI-made session (the old code): writes its
      Handover to its log, as at any refresh.
   2. Number One has the feature deployed (`engineer.py deploy`) and reads
      its outcome from the deploy's record, not the note: from here until
      step 5, a say to Number One is not delivered (the inbox keeps the
      notes; the console's bubble fails with Retry, saying "refresh Number
      One").
   3. Number One runs `scripts/no1_hermes_seed.py --live` in the live
      checkout: the `.env`'s listener lines and key, the toolset line, the
      `api_server` platform's tools off, the two hooks, the guard's new
      needles, then `systemctl --user restart hermes-gateway-no1` (the
      listener comes up; Telegram blinks for a moment). It ends its turn.
   4. The captain presses Refresh on Number One (the console).
      `cmd_refresh` finds the recorded session not the API's: no handover
      is asked (step 1 wrote it), the refresh is noted at once and
      `refresh-go` runs.
   5. `refresh-go` waits for idle, clears: `hermes_start` makes `number-one-<UTC
      date-time>`, starts the tab on `--resume`; the `[refresh]` note is
      the new session's first `/v1/runs` say, the held notes after it.
   6. Number One checks: `engineer.py poll number-one` answers on the new
      id, the console's chat shows the `[refresh]` say and its reply, and
      `scripts/test_hermes_contract.py --static` passes. A failure at 5
      leaves the old session recorded (`hermes_clear_undo`); revert is the
      old code from git and a `--continue` start, nothing lost (the
      sessions stay in `past` and Hermes's session search).

## What is deleted, file by file

Code lines by `scripts/growth.py`'s measure (`loc`), today's sizes.

| file | goes | lines |
|---|---|---|
| `scripts/hermes_gateway.py` | the whole file (its `question_of`, `approval_of` and request checks move into H, counted below as added) | -125 |
| `scripts/harness_hermes.py` | `switch_cmds` 2; the gateway block (`GATEWAY_UNIT`, `GATEWAY_SCRIPT`, `gateway_argv`, `TURN_RE`, `FELL_RE`, `LIMIT_RE`) 9 less the unit name kept 1; `last_turn` 22; `flag` 7; `runs` 19; `session` 12; `by_title` 23; `lineage` 18; `_MC`/`CONTINUES` 4; `fresh_start` 4; `last_message` 19; `sync` rewritten 37 -> ~34 | -141 |
| `scripts/engineer.py` | `hermes_switch` 27; `hermes_gateway` 11; `hermes_commit_model` 10; `gateway_pid` 6; `cmd_model_check` 24, its two constants and its verb 3; `screen_shows` 12 (its one caller goes); `hermes_follow` 16; `hermes_launch_error` 10; `hermes_box` 6 and `input_box`'s branch 2; `hermes_ours` 5; the hook's rotation block 8; `ask_fields` 17 -> ~8; `cmd_answer` 14 -> ~9; `model_used`'s row 2; `model_restart`'s branch 1; `hermes_clear`'s loop 3; `HERMES_START_WAIT` 1 | -161 |
| `scripts/testdata/hermes/` | `resume-approval.json`, `resume-clarify.json`, `replies.json` (the gateway's recordings) | tests |
| `scripts/test_harness_hermes.py` | the state.db, gateway, agent.log, `runs` and typed-level classes (`Mirror`'s SQL, `Ask`, `PollAsk`, `Answer`, most of `Harness`) | tests |

**Stays**: `H.connect`/`db_path` (`live`, `delegations`, `child_file` read
state.db), `H.live`, `H.compression_point`, the researchers, `as_claude`,
`tool_block`, `mirror_path`, `ctx_path`/`context_tokens`/`write_ctx`,
`turn_end`, `next_title`, `alias`, `MODELS`, `EFFORTS`; `submit_if_left`
(six other callers); `hermes_clear_undo`; `no1_hermes_ctx.py`;
`no1_hermes_guard.py`'s code.

## Refactor-before

- **R1** `prompt_into(name, text, key=None)` in engineer.py, replacing the
  seven `herdr("agent", "prompt", agent(name), ...)` sites and the two
  leading-dash guards, behaviour unchanged (no Hermes branch yet). It makes
  the say's door one function, so the Hermes branch is a configuration of
  it. Net about -2.
- **R2** `answer_ok(text)`, the gateway script's `request_of` without the
  RPC names (the page's JSON checked, "always" refused), moved into
  `harness_hermes.py` with `question_of`, `approval_of`, `CHOICES`, `REC`,
  `ID_RE`: one place for the card's rules before the gateway file goes.

## Growth forecast

| piece | code lines |
|---|---|
| removed (table above) | -427 |
| H: `Down`, `api_key`, `api` | +24 |
| H: `new_session` | +10 |
| H: `say` and the run record | +20 |
| H: `settle_lost` (was `resend_lost` +12: T1) | +8 |
| H: `sync`'s copy rule, `copy_key` (T1, line n) | +12 |
| H: the moved card rules (`question_of`, `approval_of`, `answer_ok`, constants) | +24 |
| H: `run_ask`, `answer` | +24 |
| H: `as_claude` takes a list, `EVENTS` | +1 |
| engineer.py: `prompt_into` and its Hermes branch | +9 |
| engineer.py: `hermes_start`'s session and gateway restart | +9 |
| engineer.py: the hook's three events and the model told | +14 |
| engineer.py: the flusher's slip key, `settle_lost` in flush and watch, `cmd_refresh`'s cut-over path, `last_words` wait | +12 |
| seed: the `.env` lines and key, the toolset line, `api_server` in `PLATFORMS`, `HERMES_DENIES`' needles | +17 |
| **net** | **-243** by the table (was -251 before T1's +8); forecast **-195 to -245** (the additions, +184, taken 25% over, +230: -197) |

Against `growth.py history`'s window (n 20, median +21, p75 +69, min
-231): the window's lowest, below its one other large negative;
`maxNetLocPerFeature` 123 is a ceiling, not reached. Per AC: about -20 to -25 for
each of the ten (`maxNetLocPerCriterion` 60). **C1** restated: below the
critic's -150 to -190 because round 3 removed the model commit, `model-check`
and the typed level with no lock to write in their place. If the
measured net after T9 is above -150, the reviewer is told why before T10.

## Risks and ADRs

[ADR 0008](../../adr/0008-no1-through-hermes-api.md): the API and hooks as
Number One's only way into Hermes, the model per say, the loopback
listener and key.

- **The key (C4).** The control is the key's absence from the terminal
  tool's environment (AC-1 line j, against the scratch home); the guard's
  needles are a speed bump: `Bash(*:8642*)` (the port as a URL writes it:
  a bare `8642` is also an entry's id, which `no1.py journal get` must
  reach), `Bash(*/v1/runs*)`, `Bash(*/proc/*environ*)` (not `*environ*`:
  `grep os.environ` is a read Number One makes), `Read(//proc/**)`, and the
  profile's `.env` by Bash (`Bash(*profiles/*/.env*)`). No
  Hermes tool calls `/v1/runs/*/approval`: the `cronjob` tool reads the key
  in-process for `/api/jobs/{id}/run` alone (`tools/cronjob_tools.py`).
- **The API platform's tools.** `hermes-api-server` is the core toolset
  less `clarify`, `computer_use` and text-to-speech: `code_execution` is in
  it. The seed adds `clarify` (`platform_toolsets.api_server`) and turns
  `code_execution` and `computer_use` off for `api_server` as for `cli` and
  `telegram` (`PLATFORMS`); AC-1 line m checks an API turn's tool list.
- **A lost turn (C3)**: `settle_lost`; **an expired run (C7)**: a 404 is
  ended. **Idempotency (C6)**: above.
- **The mirror's key** (flow 3): by id on the active rows, a compaction's
  copies skipped by `copy_key`; a legacy numeric `.pos` is that id. If a
  later Hermes changes how a copy is made, line (n) names it.
- **A fallback runs at the profile's level**, not the pick (round 3);
  stated in the manual's terms nowhere (the console does not show the
  level per turn).

**H2 red flags** (beyond the ticked listener, seed/guard and engineer.py):

1. *(Withdrawn by the orchestrator before the build: `hermes_start`
   restarts no service; on an API that does not answer it fails saying
   why. The gateway's one restart is the cut-over's step 3, Number One's,
   on the captain's word.)*
2. **The cut-over's gap**: from the deploy (step 2) to the refresh (step
   5), minutes, a say to Number One is not delivered; nothing is lost (the
   inbox keeps notes, the bubble says why with Retry).
3. **A line typed in the herdr tab runs on the profile's model and level**
   (`model.default` fable, `agent.reasoning_effort` xhigh), not the
   console's pick; today a gateway commit applied to it too.
4. **The proof read the plugin's source from the live profile's
   `plugins/` folder** (seven .py and its plugin.yaml, copied read only to
   the scratch home; nothing else of the profile, deleted with it).
5. **The contract test's live part now starts a gateway** on a scratch
   home (~450 MB, ~3 min); run it as a job (`engineer.py job`).
6. **CLAUDE.md's lines for `test_harness_hermes.py`,
   `test_hermes_contract.py` and `test_no1_hermes.py`** are rewritten
   (T10): what each tests changes.

## Test plan

- `scripts/test_harness_hermes.py` (~2s): a stand-in API
  (`ThreadingHTTPServer`) playing recordings in
  `scripts/testdata/hermes/api-*.json` (made-up text, the placeholder key
  `test-key-0123456789abcdef`), counting requests, `Idempotency-Key`s and
  bearer values; engineer.py on scratch state as today (`E.STATE`,
  stand-in herdr). A grep of the recordings for `API_SERVER_KEY=` finds the
  placeholder alone (AC-9).
- `scripts/test_hermes_contract.py` (~3 min, a job): AC-1's lines a-n on
  `~/.cache/lcars-scratch/hermes-pin/`, the stand-in model scripted by the
  last user message as kill.md's (APPROVE, CLARIFY with three questions,
  SLOW, BIG, ENV), every process stopped, the home deleted.
- `scripts/test_no1_hermes.py` (~5s): the needles and the seed's `.env`
  on a scratch home.
- Unchanged and run: `test/code.py` (the route's `answer_checks`), the
  behaviour suite (`hermes_asks.json`), `test_seat.py`, `test_no1_inbox.py`,
  `test_no1.py` (refresh), `test_no1_threads.py`.
