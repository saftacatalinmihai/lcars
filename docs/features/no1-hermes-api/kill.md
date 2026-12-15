# Kill criterion: no1-hermes-api

The proof run before any design (hermes-reuse.md, slice 6's *Kill*; the
spec's AC-1). One scratch `HERMES_HOME` under
`~/.cache/lcars-scratch/no1-hermes-api/`, Hermes 0.22.6 (the tree at
`~/.hermes/hermes-agent`, read only), one gateway with the API server on a
free loopback port, one stand-in OpenAI-compatible model on another, one
TUI under a private tmux socket. Nothing of a live profile, gateway or
journal was read or written; every process started was stopped at the end
(checked by `HERMES_HOME` in `/proc/*/environ`, `pgrep`, `ss`). The scratch
home (443 MB: a fresh data root installs Hermes's dependencies on its first
start, ~40 s) was deleted afterwards; the stand-in, the recorder and the
SSE captures are kept beside it.

## Verdict

| item | verdict | through |
|---|---|---|
| K1 session made and named | **PASS** | `POST /api/sessions {"title"}`, `PATCH /api/sessions/{id} {"title"}` |
| K2 say streamed, TUI on the same session shows it | **PASS** (live) | `POST /api/sessions/{id}/chat/stream`; TUI `hermes chat --tui --resume {id}` |
| K3a approval answered | **PASS** | `approval.request` on the stream; `GET /v1/runs/{run}` `pending_controls`; `POST /v1/runs/{run}/approval` |
| K3b clarify answered | **PASS, with a config line** | `GET /v1/runs/{run}` `pending_controls`; `POST /v1/runs/{run}/clarify` - only with `platform_toolsets.api_server: [hermes-api-server, clarify]` |
| K4 compaction's new id followed | **PASS - there is no new id** | an API session compacts in place: same id, no child row, archived rows by `GET .../messages?include_compacted=true` |
| K5 turn hooks for an API turn | **PASS** | `pre_llm_call`, `on_session_start`, `pre_tool_call`, `post_api_request`, `on_session_end` with the keys we read |
| K6 survives a gateway restart | **PASS** | same id, 17 rows, the next say saw the whole history (and the open TUI reattached) |
| model switch | **PASS** | `POST /api/sessions/{id}/model {"model"}`; the next API turn *and* the next TUI-typed turn ran on it |

Nothing failed, so no piece is held on today's path by the kill. Five
findings change the design (below, "What the results change").

## How it was run

Stand-in model (`model.py PORT LOG`): answers by the last user message -
`APPROVE` calls `terminal` with `rm -rf /tmp/<a path that does not
exist>` (Hermes's "delete in root path" rule), `CLARIFY` calls `clarify`
with one question and two choices, `BIG` calls `read_file` and reports
`prompt_tokens: 150000`, anything else a text reply naming the model it
was asked for; every request logged (model, message count, whether a tool
result was in it). `rec.py`, test_hermes_contract.py's recorder, writes
each hook's payload to `hooks.jsonl`.

Home: `config.yaml` (JSON) with the stand-in as `model` (provider
`custom`), the five hooks pointed at the recorder, `hooks_auto_accept`,
`approvals.mode: manual`, `gateway.standalone: true`, `updates.check:
false`; later `platform_toolsets.api_server` and `compression:
{threshold_tokens: 3000, protect_last_n: 2}`. `.env` (0600):
`API_SERVER_ENABLED=true`, `API_SERVER_KEY=<openssl rand -hex 24>`,
`API_SERVER_PORT=<free>`, `API_SERVER_HOST=127.0.0.1`.

```sh
HERMES_HOME=$S/home hermes gateway run              # the API server inside it
curl -H "Authorization: Bearer $KEY" $U/health      # {"status":"ok","version":"0.22.6"}
curl ... -d '{"title":"number-one"}' $U/api/sessions
curl ... -X PATCH -d '{"title":"number-one 2"}' $U/api/sessions/$SID
curl -N ... -d '{"message":"..."}' $U/api/sessions/$SID/chat/stream
tmux -L <scratch> new -d "HERMES_HOME=$S/home hermes chat --tui --resume $SID"
curl ... $U/v1/runs/$RUN                            # pending_controls
curl ... -d '{"request_id":..,"execution_generation":..,"choice":"deny"}' $U/v1/runs/$RUN/approval
curl ... -d '{"request_id":..,"execution_generation":..,"answer":"blue"}' $U/v1/runs/$RUN/clarify
curl ... -d '{"model":"standin-b"}' $U/api/sessions/$SID/model
kill -TERM <gateway>; hermes gateway run            # K6
```

## The answers seen (trimmed)

**K1.** `POST /api/sessions` -> 201
`{"object":"hermes.session","session":{"id":"api_1796728895_fc55de74",
"source":"api_server","model":null,"title":"number-one","parent_session_id":null,
"end_reason":null,"message_count":0,...}}`. An `id` may be given in the
body instead (`id` or `session_id`; a live or deleted one is a 409).
`PATCH` takes only `title`, `end_reason`, `pinned`, `archived`, `hidden`,
`unread`; the title is unique (a clash is a 400 `invalid_title`).
`GET /api/sessions?limit=` lists them with `last_active` and `preview`.

**K2.** The stream, one turn:

```
event: run.started       {"user_message":{"role":"user","content":"hello there"},"runtime":{...},"session_id":..,"run_id":"run_..","seq":1}
event: message.started   {"message":{"id":"msg_..","role":"assistant"},..}
event: tool.started      {"tool_name":"terminal","preview":"rm -rf ..","args":{"command":"rm -rf .."},..}
event: approval.request  {"request_id":"434c..","execution_generation":5,"command":"..","description":"delete in root path","allow_session":true,"allow_permanent":true,..}
event: tool.failed       (a denied approval)  / tool.completed (preview: the result, 500 chars)
event: assistant.delta   {"message_id":..,"delta":"REPLY-1 .."}
event: assistant.completed {"content":"REPLY-1 ..","completed":true,"interrupted":false,"runtime":{..}}
event: run.completed     {"messages":[{"role":"assistant","content":..,"tool_calls":[..],"finish_reason":..},{"role":"tool",..}],
                          "usage":{"input_tokens":1100,"output_tokens":7,"total_tokens":1107},"runtime":{..}}
event: done
```

The TUI, started with `--resume` on the API's session, drew the history on
start, then each API turn live as it ran (the user line, the reply, the
tool rows), and the approval and clarify dialogs while they were open
(both closed when the API answered). A line typed in the TUI ran on the
same session and the next API turn's request carried it (message counts
4, 6, 8 at the model). `GET /api/sessions/{id}/messages` answers
`{"data":[{"id","session_id","role","content","tool_call_id","tool_calls",
"tool_name","timestamp","token_count","finish_reason","reasoning",...}],
"pagination":{..}}`, every row in order whichever door it came by.

**K3.** Approval: `GET /v1/runs/{run}` while it waits ->
`{"status":"waiting_for_approval","execution_generation":5,"pending_controls":[{"kind":"approval",
"prompt_id":"434c..","execution_generation":5,"command":"..","description":"..",
"choices":["once","deny","session","always"]}],..}`; the answer
`{"request_id":<prompt_id>,"execution_generation":5,"choice":"deny"}` ->
`{"status":"resolved","prompt_id":".."}`, the tool got
`BLOCKED: Command denied by user...`, the turn finished. Clarify:
`pending_controls:[{"kind":"clarify","prompt_id":"e384..","execution_generation":8,
"question":"Which colour?\nReply \"skip\" to skip this question.",
"choices":["red (Recommended)","blue"],"multi_select":false}]`, status
`running`; `{"request_id":..,"execution_generation":8,"answer":"blue"}` ->
resolved, the tool's result `{"responses":[{"status":"answered",
"user_response":"blue"}],"outcome":"submitted"}`.

**K4.** With the compression threshold reached mid-turn (by the API and,
separately, by a line typed in the TUI): agent.log `context compression
done: session=<same id> messages=38->10`, the stream's `session_id`
unchanged, `GET /api/sessions/{id}` `message_count` 11, `end_reason`
null, state.db one row in `sessions`, `.../messages` 11 rows,
`?include_compacted=true` 40.

**K5.** Per API turn, each payload with `session_id` (the API's id),
`hook_event_name`, `cwd`, `profile`, `extra`: `on_session_start`
(`extra.model`), `pre_llm_call` (`extra.turn_id`), `pre_tool_call`
(`tool_name`, `tool_input`), `post_api_request` (`extra.usage.prompt_tokens`,
the context gauge's), `on_session_end` (`extra.model`, `extra.turn_id`,
`extra.completed: true`; `H.turn_end` true on it).

**K6.** After SIGTERM and a new `gateway run`: `GET /api/sessions/{id}`
the same row (`model` now `standin`, `message_count` 17), `.../messages`
17 rows, and the next say's request held all 18 messages. The TUI left
open across the restart showed that turn too.

**Model.** `POST /api/sessions/{id}/model {"model":"standin-b"}` ->
`{"object":"hermes.session.model_lock","runtime":{"model":"standin-b",
"route_source":"raw_request","model_lock":"accepted"}}`; the next turn's
`run.completed.runtime` `{"provider":"custom","model":"standin-b",
"route_source":"session_model_lock","model_lock":"confirmed"}`, the
model asked was `standin-b`, the hooks' `extra.model` `standin-b`, and a
line typed in the TUI afterwards ran on `standin-b` as well.

## What the results change

1. **An API session is its own.** The docs (api-server.md, "API sessions
   are their own sessions") refuse with 409 `permission_denied` a
   `session_id` that another surface (CLI, TUI, Desktop) owns; not tried
   here, but documented. So Number One moves to a session the API makes
   (`source: api_server`), and the TUI attaches to it with `--resume`
   (proved), never the other way. Today's TUI-made `number-one` session
   cannot be continued through the API: the cut-over starts a new one
   (the refresh's path, `number-one-<date-time>`), its predecessor kept
   in `past` as today.
2. **No rotation to follow (AC-2's second half).** An API session
   compacts in place, so `H.lineage`, the `CONTINUES` query and the
   `past` bookkeeping on compression are not needed for it. The client
   still checks the stream's `session_id` and keeps the parent if it ever
   differs (the docs tell Chat Completions clients to "keep sending that
   ID even after compression"), which costs a line, not a query.
3. **clarify is off on the API by default.** The `hermes-api-server`
   toolset leaves out `clarify`; the seed must set
   `platform_toolsets.api_server: [hermes-api-server, clarify]`
   (no1_hermes_seed.py, a config line, and a contract check for it).
4. **A clarify is not on the session stream.** `approval.request` is an
   event of `/chat/stream`; a clarify shows only as the run's
   `pending_controls` (and as `tool.started` with `tool_name: clarify`).
   The poll's `ask` is therefore `GET /v1/runs/{run}` for the run in
   flight (the run id is the stream's first event), which serves both
   kinds with one shape. `/v1/runs/{run}/events` was not tried.
5. **A turn typed in the TUI has no run id.** Its approval or clarify
   cannot be answered through these routes; the TUI viewer answers it
   (the captain is at it when he typed), or, if the card must cover that
   case too, `hermes_gateway.py`'s `show`/`answer` stays for it. The
   model of a turn is in every turn's hooks (`extra.model`), and in
   `run.completed.runtime` once a model lock is set (before one,
   `runtime.model` is `""`, `route_source: global`); agent.log's
   `conversation turn: session=.. model=..` line is also written for API
   turns, so `H.last_turn` keeps working until it is removed.

Also seen: the API server refuses to start without a key of 16 or more
characters; a fresh home's first TUI start asks a telemetry question
(answered by a key in the scratch run; the live profile has answered it);
a run in flight at a restart is persisted `interrupted` (documented, not
tried).

## What the client would be

In `harness_hermes.py`, beside `H.sync`: a bearer request to
`127.0.0.1:8642` with the key from the profile's `.env` (~15 lines); an
SSE reader (`event:`/`data:`, `:` keepalives skipped, ~20); `new_session`
(`POST /api/sessions`, title) and `rename` (`PATCH`) (~10); `say`, a
detached holder of `POST .../chat/stream` that records the run id while it
runs and writes the mirror from `run.started.user_message` and
`run.completed.messages` through today's `as_claude` (~40); `pending`
(`GET /v1/runs/{run}` -> the poll's `ask`, mapping `pending_controls` to
today's `hermes_asks.json` shapes, `(Recommended)` handling kept from
`question_of`, ~30); `answer` (`POST /v1/runs/{run}/approval|clarify`,
"always" still refused, a 409 as stale, ~20); `set_model` (`POST
.../model`, ~8). About 145 lines, plus the TUI-typed rows still synced
into the mirror, now by `GET .../messages` (the rows' id as the offset)
in place of state.db's SQL: `H.sync`'s ~40 rewritten at about the same
size.

## Net lines, given the results (round 1; superseded by round 2's production-only table)

| goes | lines |
|---|---|
| `hermes_gateway.py` (if TUI-typed questions are left to the TUI, finding 5) | -201 |
| `H.last_turn`, `H.runs`, `H.lineage`, the `CONTINUES` SQL, `H.connect`/`db_path`, `H.last_message` (the hook's last words come from the stream) | ~-120 |
| `H.by_title`, `H.fresh_start` (the id is recorded at creation) | ~-35 |
| engineer.py: `hermes_box` and the say's herdr typing, `hermes_switch` + `hermes_gateway` + `hermes_commit_model` (79 -> ~15), `hermes_follow` | ~-100 |
| test_hermes_contract.py's RPC, Python-name, agent.log and SQL checks (replaced by route-shape checks) | ~-40 |
| **added**: the client above (~145), the seed's toolset line, the contract's live API checks (~70), recordings and their test | ~+230 |

Net about **-250 to -270** lines, the larger part production
(`hermes_gateway.py` and engineer.py's model switch). Keeping
`hermes_gateway.py` for TUI-typed questions (finding 5) makes it about
-50 to -70. Either way the coupling table of hermes-reuse.md section 3
loses its first four rows (state.db's schema, the private RPC, agent.log,
herdr typing) to documented routes.

## Round 2

The critic's proof items (critique.md, "Required changes" 1), run the same
way on a rebuilt scratch home (`home2`, the same stand-in grown by three
lines: a 429 for the model `standin-p`, a 20 s sleep for `SLOW` on a tooled
call, and every request field but the messages and tools logged with a
timestamp: `model2.py`; `h.sh` the bearer request, `pids.sh` the scratch
home's processes). Every process was stopped at the end (`pids.sh` empty,
the two ports free, the private tmux server gone) and the home (443 MB)
deleted; its last config is kept as `config-round2.json`, the captures
beside it. No key is in any kept file.

| item | verdict | through | consequence |
|---|---|---|---|
| K7 a say mid-turn | **PASS for `/v1/runs`, FAIL for `chat/stream`** | `POST /v1/runs {input, session_id}` -> 202 `{"run_id","status":"started"}`; `GET /v1/runs/{id}` `status: "queued"`, `execution_generation: null` while another turn holds the session | The say goes by `/v1/runs`, never `chat/stream`. No idle wait and no lock of ours: Hermes queues it FIFO, behind an API run *and* behind a turn typed in the TUI, and loads the history when it starts. `Idempotency-Key` makes a retried say one run |
| K8 the client gone mid-turn | **PASS for `/v1/runs`** (no client to lose); `chat/stream` **not reproduced** | `GET /v1/runs/{id}`, `GET /v1/runs/{id}/events` (a replay) | The say's process exits after the 202. A later poll reads status, `output`, `pending_controls`; hooks fire as for any turn |
| K9 a fallback turn | **FAIL through the API, PASS through the hooks** | `api_request_error` and `on_session_end` hooks | `model_why` and the served model come from two hook events `cmd_hook` records, not from the API; agent.log's `H.last_turn` can go once the hooks feed `model-check` |
| K10 effort per run | **PASS** | `model_options: {"reasoning_effort": "high"}` on `/v1/runs` (and on `chat/stream`) | The typed `/reasoning` goes; the effort rides each say. The client checks the value against the list (a bad one is silently the default) |
| K11 a session another surface made | **PASS (the 409), with two open doors** | `/v1/runs` 409 `permission_denied`; `chat/stream` 200 + `event: error` | The client never adopts an id it did not make; it records the id at `POST /api/sessions` and checks `source == "api_server"` before a model lock or a rename, which Hermes accepts on any session |
| compressions cue | **PASS by a hook** | `post_compaction` hook; (undocumented) `display_kind: "hidden"` rows under `?include_compacted=true` | `H.fresh_start` counts the hook's events, `H.lineage` no longer needed for an API session |
| approval and clarify on `/v1/runs` | **PASS** | `pending_controls`, `POST /v1/runs/{id}/approval`, `/clarify` | One shape for both, as round 1 saw on `chat/stream`'s runs |

### What was seen (trimmed)

**K7, `chat/stream`.** Two streams on one session, the second sent 3 s
into the first's 20 s model call. The second answered `run.started` at
once, then waited (its `pre_llm_call` after the first's `on_session_end`:
the session's turn lease serialises them), but its model request was
built from the transcript *as at its admission*: `nmsgs` 4, the first
turn's reply missing and the two user lines merged, `"last": "SLOW
two\n\nthird say"`. The store was right afterwards (each row once, in
order; the next turn's request held all 8), so the loss is the model's
view of that one turn: Number One would answer the second say without
having seen its own answer to the first. The docs' "refresh the
transcript after a contended wait" did not hold for this route.

**K7, `/v1/runs`.**

```
POST /v1/runs {"input":"SLOW runs one","session_id":S}  -> 202 {"run_id":"run_bf99..","status":"started","replayed":false}
POST /v1/runs {"input":"runs two","session_id":S}       -> 202 {"run_id":"run_428e..","status":"started","replayed":false}
GET  /v1/runs/run_428e..  -> {"object":"hermes.run","status":"queued","execution_generation":null,"pending_controls":[],
                              "session_id":S,"admission_id":"55d0..","output":"","usage":{}}
(20 s later) both "completed", generations 5 and 6; the second's request nmsgs 12 = the first's reply included.
```

The same with a line typed in the TUI attached by `--resume` (`SLOW typed
in tui`) and a `/v1/runs` say 3 s later: the run `queued`, then its
request held the TUI turn's reply (36 -> 38 messages), the TUI drew both.
`queued` with `execution_generation: null` is the busy signal; the docs
call it the gateway's durable admission queue. `/v1/capabilities` also
lists `run_steer` (not tried: no caller).

**K8.** `/v1/runs` is detached by construction: every K7-K11 run finished
with no client attached, its rows in `/messages` and its hooks fired.
`GET /v1/runs/{id}/events` from a new client, for a run finished a minute
before, replayed it and closed: `: open`, then `id: 0` `data:
{"event":"message.delta",..}`, `id: 1` `data: {"event":"run.completed",
"output":..,"usage":..,"runtime":..,"interrupted":false}`, `: stream
closed` (the event's name is inside `data`, no `event:` lines; an
unconsumed buffer expires after five minutes, the status "briefly" after
the end). An events client dropped during an approval wait changed
nothing: the run stayed `waiting_for_approval` until answered.
`chat/stream` dropped by the client 5 s into a 20 s model call was *not*
interrupted (`completed`, the reply stored, `on_session_end`
`completed: true`, no "client disconnected" line in any log):
`_drain_session_stream_task_on_disconnect` runs only when a write to the
gone client raises, which it did not here. Either way a run's life must
not hang on a reader, and `/v1/runs` has none.

**Rows by `/v1/runs`.** Its user rows come back from `/messages` with
`display_kind: "internal_notification"` (`chat/stream`'s and the TUI's:
`null`); the mirror's reader must keep them as the say's line.

**K9.** Primary `standin-p` (429, "You have reached your limit",
`Retry-After: 600`), `fallback_providers: [{provider: custom, model:
standin-fb, base_url, key_env}]`, `agent.api_max_retries: 1`. The turn
answered on `standin-fb` in 1.8 s. What each surface said:

```
GET /v1/runs/{id}, run.completed  runtime {"provider":"","model":"","route_source":"global"}   <- nothing (the docs say the fallback pair)
GET /api/sessions/{id}/messages    no model on any row
GET /api/sessions/{id}            "model":"standin-fb"   <- the session's model column overwritten by the fallback
hook api_request_error            extra {"model":"standin-p","provider":"custom","status_code":429,"reason":"rate_limit",
                                   "retryable":true,"error":{"type":"RateLimitError","message":"Error code: 429 - ..reached your limit.."}}
hook post_api_request             extra.model "standin-fb", extra.provider
hook on_session_end               extra.model "standin-fb", completed true   (on_session_start: "standin-p", the asked one)
agent.log                         "Fallback activated: standin-p -> standin-fb (custom)", "conversation turn: .. model=standin-p"
```

So through the API alone: nothing of the served model or the reason.
Through the hooks (already ours, K5): both. Proved on the `custom`
provider only; whether a `claude -p` refusal (11-05's "limit") reaches
`api_request_error` the same way is UNPROVED here.

**K10.** The stand-in's received body, by run:
`model_options.reasoning_effort: "high"` -> `"reasoning_effort":"high"`;
the next run without it -> `"medium"` (the config's; not kept from the
run before); `chat/stream` with `"xhigh"` -> `"xhigh"`; a top-level
`"reasoning": {"effort": "low"}` -> `"medium"` (ignored, no error);
`"banana"` -> `"medium"` (ignored, 202). How a real provider maps the
field (Anthropic's thinking budget, `claude -p`'s `--effort`) was not
tried: the stand-in is `custom`.

**K11.** A session made by `hermes chat -q` (`source: "oneshot"`, a CLI
surface): `POST /v1/runs {session_id}` -> 409
`{"error":{"message":"permission_denied","code":"permission_denied"}}`;
`chat/stream` -> 200, `run.started`, `message.started`, `event: error`
`{"message":"permission_denied"}`, `done` - no model request, no row.
`GET .../messages` 200 (reads are open), and `POST .../model` 200
`model_lock: "accepted"` and `PATCH {"title"}` 200 on it too. A TUI-made
session was not tried; the docs name the TUI among the refused owners.

**Compressions.** With `compression: {threshold_tokens: 3000}` and long
turns by `/v1/runs`, two compactions (`messages=29->9`, `21->9`), the id
kept, no parent. No session field counts them. The `post_compaction`
hook fired once each: `{"session_id": S, "extra": {"old_session_id": "",
"kind": "summarize", "reason": "post_tool", "before_tokens": 3940,
"after_tokens": 3776, "messages_removed": 20}}`. `/messages` live: 12
rows, one `user` row `display_kind: "hidden"` with empty content (the
current summary); `?include_compacted=true&limit=500`: 52 rows, two such
rows - a count, but an undocumented one. (The hook names Hermes accepts
are listed in its start log's warning for an unknown one: `post_compaction`,
`api_request_error`, `on_session_end`, ... no fallback event.)

### What round 2 changes

1. **The say is `POST /v1/runs` with `session_id` and an
   `Idempotency-Key`.** No SSE holder, no detached process, no idle wait
   or lock (the critic's AC-3b becomes "queued by Hermes, run once"). The
   poll reads `GET /v1/runs/{run}` for the newest run it made (`queued`,
   `running`, `waiting_for_approval`, terminal) and `/messages` for the
   mirror. `chat/stream` is not used at all.
2. **The model and why stay with the hooks**, not the API: `cmd_hook`
   records `on_session_end.extra.model` and `api_request_error`'s
   `status_code`/`reason`/`error.message`; `model-check` reads those in
   place of `H.runs` (the gateway's `claude -p` children) and
   `H.last_turn` (agent.log) - pending one proof on the real provider.
   `GET /api/sessions/{id}.model` is not the configured model after a
   fallback; the client never reads it as such.
3. **Effort per say** (`model_options.reasoning_effort`); the typed
   `/reasoning` and its screen-reading helpers go if nothing else types
   into the TUI.
4. **`fresh_start`'s compressions** from a count `cmd_hook` keeps on
   `post_compaction`; `H.lineage` stays only for the TUI-made sessions in
   `past`.
5. **Guard the open doors of K11 in the client**: only an id it made
   (recorded at creation, `source: api_server` checked) gets a say, a
   model lock or a rename.
6. **The mirror keeps `internal_notification` user rows.**

### Net lines, production only

`scripts/*.py`, tests excluded (sizes by `ast` today).

| goes | lines |
|---|---|
| `hermes_gateway.py`, whole (every say has a run id; a TUI-typed question is the TUI's) | -201 |
| harness_hermes.py: the gateway-script runner (~15), `by_title` (29), `last_message` (23, from `/messages`) | ~-67 |
| harness_hermes.py: `runs` (21) and `last_turn` (28), replaced by two hook events in `cmd_hook` (~+15) | ~-34 |
| engineer.py: `hermes_switch` + `hermes_gateway` + `hermes_commit_model` (79 -> ~15), `hermes_follow` (19) | ~-83 |
| engineer.py: the typed `/reasoning` path (`hermes_box` 8, `submit_if_left` 7, `screen_shows` 14), if no other caller | ~-29 |
| **added**: the client in harness_hermes.py - bearer request (~15), `new_session`/`rename` with the source check (~15), `say` by `/v1/runs` with the key and the effort (~15), the run's state as the poll's `ask` (~30), `answer` (~20), `set_model` (~8); the compressions count (~5); the seed's toolset and two hook lines (~5) | ~+113 |

Net about **-300** (-270 if the `/reasoning` helpers keep another
caller), against the critic's -200 to -250: smaller client (no SSE reader,
no idle wait, no holder) and `last_turn`/`runs` movable to the hooks.

**Stays**: `H.connect`/`db_path` (`delegations`, `live`,
`compression_point` read state.db), `H.lineage` (the TUI-made sessions in
`past`), `H.sync` (rewritten on `/messages`, about its size), `as_claude`,
`ask_fields`' keep, `cmd_answer`'s exit codes, `hermes_start` (the TUI by
`--resume`), `hermes_clear` (rewritten to make the session through the
API, about its size), `cmd_hook` (two events more), the route, the page,
the seat. Tests are outside this count: test_harness_hermes.py's state.db
and gateway recordings give way to API recordings, and the contract
test gains the live route lines above.

## Round 3: the real provider's path (the critic's condition 2)

Run by the architect before the design, the same rules as rounds 1 and 2:
a scratch `HERMES_HOME` under `~/.cache/lcars-scratch/no1-hermes-api/r3/`,
Hermes 0.22.6 read only, one `hermes gateway run` with the API server on a
free loopback port and a fresh key (never printed, deleted after), and no
model of ours: the provider is the profile's own,
`claude-subscription-directsdk-experimental` (0.3.4; its seven source files
copied read only from the plugin's folder, no data of the profile read),
with `fallback_providers: [{provider: <the same>, model: opus}]`,
`agent.api_max_retries: 1`, `agent.reasoning_effort: medium`, and the five
turn hooks pointed at the recorder. The plugin found a **stand-in `claude`**
(`r3/bin/claude`, first on the gateway's PATH and named by
`CLAUDE_SUBSCRIPTION_DIRECTSDK_COMMAND`): it records every argv; for
`--model claude-fable-*` it answers the plan-limit refusal in the shape
`directsdk.py` reads (an `assistant` event with `error: "rate_limit"` and
the text "You've reached your Fable limit · resets 6pm (UTC)", then an
`is_error` result, exit 1); for any other model a one-line answer naming
the model and the `--effort` it was given. The real `claude` never ran, no
credit was spent. Every process was stopped at the end (`pids.sh` empty,
the port free, no stand-in left), the home (449 MB) deleted; its config is
kept as `config-round3.json`, the argv log, the hook log and the run
answers beside it. No key is in any kept file (grepped before the delete).

| item | verdict | seen |
|---|---|---|
| K9 on the real path: a `claude -p` limit refusal reaches `api_request_error` | **PASS** | `api_request_error` `extra {model: "fable", provider: <plugin>, status_code: 429, reason: "rate_limit", retryable: true, error: {type: "ClaudeAPIError", message: "Native API error: You've reached your Fable limit · resets 6pm (UTC)"}}` |
| K9: the fallback's model in `on_session_end` | **PASS** | `post_api_request` and `on_session_end` `extra.model: "opus"` (`on_session_start`, `pre_llm_call`: `"fable"`); the run's `output` from the opus call; `GET /v1/runs/{id}` `runtime` empty, as in round 2 |
| K10 on the real path: `model_options.reasoning_effort` reaches `claude -p --effort` | **PASS on the primary model** | per run `high`, `xhigh`, `max` -> `--model claude-fable-5-1[1m] --effort high` / `xhigh` / `max`; none given -> `--effort medium` (the config's). **The fallback's call does not carry it**: every fallback call was `--model claude-opus-5-5[1m] --effort medium`, the config's level (agent.log: "Fallback opus: reasoning_config resolved: {'enabled': True, 'effort': 'medium'}") |
| the session's model lock on `/v1/runs` | **FAIL: accepted, not applied** | `POST /api/sessions/{id}/model {"model":"opus"}` and `{"model":"sonnet","provider":<plugin>}` both answered `model_lock: "accepted"`, and the next `/v1/runs` turn still started on `fable` (agent.log `conversation turn: ... model=fable`, the stand-in's argv). The API keeps a lock for later runs only once *confirmed* (`require_model_lock: true` on a turn, `browser_model_lock.confirmed`); round 1's lock that held went through `chat/stream` |
| the model per run | **PASS** | `POST /v1/runs {..., "model": "sonnet", "model_options": {"reasoning_effort": "high"}}` -> `--model claude-sonnet-5-5[1m] --effort high`, `on_session_end.extra.model: "sonnet"`; `"model": "fable"` on a run still fell back to opus on the 429, the hooks as above. A name off the list (`"banana"`) went to `claude --model banana` unchecked: the client checks it |

(Each turn also made two `--effort low` calls, fable then opus: Hermes's
own auxiliary call, the title, falling back the same way.)

### What round 3 changes

1. **`H.last_turn`, `H.runs` and `model-check` go** (condition 2's first
   half holds): the served model and the reason are the hooks', on the
   real provider as on the stand-in.
2. **The typed `/reasoning` goes** (the second half holds for the turn's
   own model): the effort rides each say. On a fallback turn the effort is
   the profile's `agent.reasoning_effort` (the seed's `xhigh`, Number
   One's default) whatever was picked; today's typed level was not tried
   on a fallback, so this is stated, not claimed as parity.
3. **No model lock: the model rides each say too**, `model` beside
   `model_options` on `/v1/runs`. The lock as the spec had it (AC-6) is
   accepted and ignored; confirming it needs a turn sent with
   `require_model_lock`, i.e. the model on a say anyway. So the console's
   pick is recorded (as for Claude Code) and every say carries it; nothing
   is committed, nothing waits for a turn's end. A line typed in the herdr
   tab runs on the profile's `model.default` and level (the tab is a
   viewer, H1's Q1).
