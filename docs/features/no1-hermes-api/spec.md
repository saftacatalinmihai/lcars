# Spec: Number One through Hermes's API server (no1-hermes-api)

Number One's say, poll, answer and model switch, in the `hermes`
harness only, move from herdr typing (`hermes_box`, the typed
`/reasoning`), state.db reads (`H.sync`, `H.by_title`), agent.log and
the gateway's children (`H.last_turn`, `H.runs`) and the gateway's
private RPC (`scripts/hermes_gateway.py`) to the API server's documented
routes and the plugin hooks. The poll, the rooms, the console's page and
`POST /engineer/number-one/answer` see no difference. The idea brief has
the why and the assumptions (A1 to A6); kill.md has the proof (K1-K11).

Fixtures, for every check, all made up: a session titled
`number-one-<date-time>` on a scratch `HERMES_HOME` under
`~/.cache/lcars-scratch/no1-hermes-api/` with a stand-in model on
loopback (`test_hermes_contract.py`), or recordings of the API's answers
and the hooks' payloads in `scripts/testdata/hermes/` played by a
stand-in API server (`scripts/test_harness_hermes.py`); a say such as
"list the open tasks", a clarify "which colour? red / blue", an approval
for `rm -rf build/`, a placeholder key. No check touches the live
profile, the live state, the live journal or the live Hermes tree (read
only).

## Acceptance criteria (EARS)

- AC-1 (the contract): WHEN `scripts/test_hermes_contract.py` runs
  against a Hermes at a path with a scratch home and a stand-in model,
  THE SYSTEM SHALL check through the API and the hooks alone, each as one
  named line: (a) a session made by `POST /api/sessions` with `source:
  api_server`, renamed by `PATCH`; (b) a TUI attached by `--resume`
  drawing an API run; (c) a `/v1/runs` say sent mid-turn answered
  `queued`, then run on the full history, and a turn typed in the TUI
  reaching `/messages`; (d) an approval and a clarify
  answered on their run from `pending_controls`, a three-question clarify
  one control at a time (`kind`, `prompt_id`, `execution_generation`,
  `question`, `choices`, `multi_select`), the clarify failing
  without the seed's `platform_toolsets.api_server` line; (e) a
  compaction keeping the id and firing `post_compaction`; (f) the turn
  hooks (`pre_llm_call`, `on_session_end` with `extra.model`,
  `api_request_error` on a stand-in 429 with its fallback) with the keys
  `cmd_hook` reads; (g) the session and its messages answered after a
  gateway restart; (h) a say on a session another surface made refused
  409; and (amended at design: the critic's conditions 3, 4 and 6, kill.md
  round 3; (d), (i) and (n) amended at T1, the contract's first run) (i)
  at a gateway restart (SIGTERM) and a crash (SIGKILL), the running run
  ended and never run again - after a crash `unknown`, its session's queue
  paused, until `POST /v1/runs/{id}/resolve-unknown` - and the run
  `queued` behind it run by the new gateway (`completed`, a generation);
  (j)
  `API_SERVER_KEY` absent from a terminal tool's environment; (k) a say
  sent twice with one `Idempotency-Key` one run (`replayed: true`), and how
  long a key is honoured (Hermes's source); (l) `model` and
  `model_options.reasoning_effort` on a run reaching the model's request;
  (m) an API turn offered `clarify` and neither `code_execution` nor
  `computer_use` under the seed's lines; (n) `/messages`' active rows
  (no `include_compacted`) with ids ascending, a compaction's copies all
  above the last id before it, and the mirror's rule (design.md, flow 3)
  taking from them exactly the turn's own rows. Each FAIL names the route
  or field. With no Hermes at
  the path, SKIP.
- AC-2: WHEN Number One is started or refreshed in the `hermes` harness,
  THE SYSTEM SHALL make a new session through the API, titled
  `number-one-<UTC date-time>`, record its id, start the TUI with
  `--resume <id>`, and keep the previous session in `past`; AND SHALL
  send a say only to an id it recorded from the API's `201` (`source`
  `api_server`), a TUI `/new` or `/clear` not followed. Check:
  test_harness_hermes on recordings (the first cut-over from a TUI-made
  session included).
- AC-3: WHEN a say reaches Number One (the console's chat, `engineer.py
  say`, the inbox flusher, the seat, the watchdog), THE SYSTEM SHALL
  send it as one `POST /v1/runs` with `session_id` and an
  `Idempotency-Key` from the say, nothing typed into herdr and no
  `chat/stream`, record the run id and exit on the 202 without waiting
  for the turn; a retried say with the same key SHALL be one run, and a
  say while a turn runs SHALL be left to Hermes's queue. Check: the
  stand-in API counts the requests and keys.
- AC-4: WHEN the poll reads Number One, THE SYSTEM SHALL append to the
  session's mirror only from `GET /api/sessions/{id}/messages` (its
  active rows above the last id taken, a compaction's copies of rows
  already taken skipped: design.md, flow 3), each row exactly once, in
  order, as the same
  Claude Code lines `as_claude` writes today (one recorded conversation
  of a say, text, a tool call and its result compared line for line),
  a `/v1/runs` user row (`display_kind: internal_notification`) kept as
  the say's line and a TUI-typed row alike; AND the turn-ended hook's
  last words SHALL come from the same read.
- AC-5: WHEN the newest run the client made waits on a clarify or an
  approval, THE SYSTEM SHALL answer the poll's `ask` from that run's
  `pending_controls` with today's fields (the shapes of
  `lcars-ui/test/hermes_asks.json`, `(Recommended)` handled; a clarify's
  questions come one control at a time, each a one-question ask: amended
  at T1); AND WHEN
  `engineer.py answer number-one` gets the page's JSON, THE SYSTEM SHALL
  post it to `/v1/runs/{run}/approval` or `/clarify`, refuse before any
  request a kind, id or choice out of shape ("always" by name, exit 2),
  say a stale question "already answered" (exit 3), and any other
  failure exit 1, so the route's 400, 409 and 500 are unchanged; a
  question from a TUI-typed turn SHALL give no `ask` (the page's screen
  card). `scripts/hermes_gateway.py` is deleted.
- AC-6: WHEN the owner picks a model or an effort for Number One, THE
  SYSTEM SHALL record it and send it on each later say as `model` and
  `model_options.reasoning_effort` (amended at design: kill.md round 3, the
  session's model lock is accepted and not applied to a run), a value off
  its list refused before the request; AND the poll's `model`,
  `model_fallback` and `model_why` SHALL come from the hook events
  `cmd_hook` records (`on_session_end.extra.model`, `api_request_error`'s
  status, reason and message), a recorded fallback turn shown as one,
  with no read of agent.log or the gateway's processes.
- AC-7: WHEN the `post_compaction` hook fires for Number One's session,
  THE SYSTEM SHALL count it, AND `fresh_start` SHALL give the gauge's cue
  at two compressions from that count as it does today from lineage
  hops.
- AC-8: IF the API cannot be used (the listener down or restarting, no
  key in the profile, a 401, an answer of a shape the client does not
  know), THEN THE SYSTEM SHALL not mark a say delivered (the inbox's note
  is sent again when the API is back; a direct `engineer.py say` exits
  non-zero with one line saying why, which the console's bubble shows as
  a failure with Retry), SHALL answer the poll with no `ask`, SHALL leave
  the mirror as it was, and SHALL never fall back to typing into the
  pane. A say queued at a gateway restart or crash SHALL be run by
  Hermes, none sent again (amended at T1: line i shows Hermes keeps and
  runs it); a run of the client's that Hermes holds `unknown` after a
  crash SHALL be resolved (`resolve-unknown`) so the says behind it run,
  and is ended, not resent, as is any run that started and was
  interrupted; a `404` on a recorded run is ended (expired), never a
  failure.
- AC-9: WHILE the client runs, THE SYSTEM SHALL read the bearer key from
  the profile's `.env` in its own process and never put it in an argv,
  an environment passed on, a log line, the poll, a mirror, a recording
  or any test's output (a grep of `scripts/testdata/hermes/` for an
  `API_SERVER_KEY=` value finds only the placeholder); AND
  `no1_hermes_guard.py` SHALL refuse Number One's tools a read of that
  `.env`, of any `/proc/<pid>/environ`, and any command naming port 8642
  or `/v1/runs/` (test_no1_hermes). The guard's rules are built inert:
  the live profile gets them only by the seed, at the captain's tick.
- AC-10: WHEN Number One's harness is Claude Code, an engineer runs, or
  Hermes is not installed, THE SYSTEM SHALL neither import the API client
  nor contact port 8642 (a stand-in listener counts no connection).

## States

- **Empty**: a new session with no message: the mirror is an empty file
  and the poll answers as today for a fresh Number One.
- **Loading**: a turn under way, or a say `queued` behind one: the
  poll's status is busy from the hooks; a queued say is not in the
  mirror until its run starts.
- **Error / offline**: the API unreachable or refusing (AC-8); a run
  ended by a gateway restart or crash after it started shown ended, not
  resent, a crash's `unknown` one resolved so the queue runs on (AC-8); the
  journal's server down is the inbox's existing retry. No new page
  state: the console's chat shows what the poll answers, as today.
- **Done**: the turn's end through the hooks, its last words in the
  room's line as today.
- **The phone (393x852) and the desk (1280x800)**: nothing on either
  changes; no page file is touched, so no screenshot is owed beyond the
  existing suite passing.
- **The spoken order**: none added. "answer {*}", "send the answer" and
  the model chip's order reach the same functions, whose server side
  this slice moves.

## Out of scope

- The engineers, the scheduled crew, the routines, the server, the
  console, the deck, the engineer routes and the deploy scripts.
- `chat/stream`, `run_steer` and stop; answering a TUI-typed turn's
  question from the phone; Telegram; the dashboard.
- `H.delegations`, `H.live`, `H.compression_point` (state.db, kept) and
  `H.lineage` (kept for the TUI-made sessions in `past`); the context
  gauge's hook (`no1_hermes_ctx.py`).
- The herdr tab's removal (H1's question 1); the live listener, key,
  toolset line, hooks and guard (the seed, at the owner's tick).

## Forecast

Restated at design in `scripts/growth.py`'s unit (code lines, comments and
docstrings out; production files only): about **-200 to -250**, design.md's
table. Round 3 moved it below the critic's -150 to -190: the model rides
each say, so the gateway's model commit, `model-check` and the typed
`/reasoning` all go with no lock to replace them.

## Blocking questions

None. Open for H1 (non-blocking): the tab kept as a viewer (brief A1),
the loopback listener on 8642 with its key (A2), the cut-over's loss of
in-context history (Q3).
