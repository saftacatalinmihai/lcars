# Tasks: Number One through Hermes's API server (no1-hermes-api)

One developer per task, in order; each task's check is written first and
fails before its code. design.md has the shapes and names; spec.md the
ACs (as amended at design). Every task: `python3 -m py_compile` on the
scripts it touches, its check green, `python3 scripts/growth.py report`
noted in the commit's body (the feature's net so far). No task runs
anything against `~/.hermes/profiles/`, the live gateway, `~/lcars` or the
live journal; scratch Hermes homes go under `~/.cache/lcars-scratch/`,
every process stopped and the home deleted at the end. Examples are made
up; the key in any recording is the placeholder
`test-key-0123456789abcdef`.

**H2 red flags** (all ticked at H1 by file; the new behaviours are design.md's
"H2 red flags"): T2, T5, T6, T7 and T8 touch `scripts/engineer.py`, each
alone in an `engineer.py:` commit; T4 touches the seed and the guard's
rules (built inert, never run on the live profile).

- [x] **T1 (AC-1) the contract's new lines.** files:
  `scripts/test_hermes_contract.py` | check first: the new lines, run
  through `scripts/engineer.py job t1-contract -- python3
  scripts/test_hermes_contract.py` (a gateway on a scratch home, ~3 min) |
  work: keep the static part and today's live `chat -q` turn; add a second
  live part, `api(root)`: the scratch home with the API server on a free
  loopback port and a key of the test's own (`secrets.token_hex(24)`,
  never printed), the seed's own values for `platform_toolsets.api_server`
  and the `api_server` tools off (read from `no1_hermes_seed.config_sets`
  and `PLATFORMS` once T4 lands; literal until then), `approvals.mode:
  manual`, `compression.threshold_tokens` low, the hooks recorded,
  `hermes gateway run`, a TUI under a private tmux socket for (b); the
  `Model` stand-in grows kill.md's scripts (APPROVE, CLARIFY with three
  questions, SLOW, BIG, ENV: a `terminal` call of `env`, its tools list
  and request fields logged). Lines a-n of spec AC-1, each one `check(...)`
  naming the route or field; (k) reads `RETENTION_SECONDS` from the source
  and checks a replay; (d) records a three-question clarify's
  `pending_controls` shape and fails if it is neither one control per
  question nor today's; the static `ROUTES` list becomes the routes the
  client uses (POST `/api/sessions`, GET `/api/sessions/{session_id}/messages`,
  POST `/v1/runs`, GET `/v1/runs/{run_id}`, POST `/v1/runs/{run_id}/approval`,
  POST `/v1/runs/{run_id}/clarify`). No Hermes at the path: SKIP. |
  done when: every line passes on Hermes 0.22.6, `--static` passes,
  `pids` of the scratch home empty and the home gone after the run, the
  output holds no key. **As run** (design.md, C3 and flow 3; all passed,
  76 s): three lines moved the design - (i) a say queued at a restart is
  run by the new gateway, and a crash leaves the running run `unknown`
  with the session's queue paused until `resolve-unknown` (`resend_lost`
  becomes `settle_lost`; the SIGKILL case and the route added); (d) a
  clarify opens one control at a time (a one-question ask); (n) the API
  has no stable row key and `include_compacted` repaints a compaction's
  copies (the mirror reads active rows by id, copies skipped by
  `copy_key`; `copy_key` and `mirror_new` live in the test until T3). (b)
  also checks that a turn typed in the TUI reaches `/messages`.

- [x] **T2 (AC-3) R1: `prompt_into`.** H2 (engineer.py). files:
  `scripts/engineer.py`, `scripts/test_harness_hermes.py` (a test of the
  helper's herdr argv) | check first: a test that each of the seven sites
  calls `prompt_into` and that it sends herdr's `agent prompt` with the
  leading-dash guard; `python3 scripts/test_seat.py`,
  `scripts/test_no1_inbox.py`, `scripts/test_no1.py`,
  `scripts/test_harness_hermes.py` as before | work: the helper, the seven
  `herdr("agent", "prompt", agent(name), ...)` sites (`cmd_say`,
  `cmd_retitle_wait`, `clear_session`, `tell`, `no1_deliver`,
  `cmd_refresh`, `cmd_refresh_go`) and the two dash
  guards through it, no Hermes branch, no behaviour change | done when:
  the checks pass and the net is 0 or below.

- [x] **T3 (AC-3, AC-4, AC-5, AC-8, AC-9) the client in
  `harness_hermes.py`, and R2.** files: `scripts/harness_hermes.py`,
  `scripts/hermes_gateway.py` (imports the moved rules for the interim),
  `scripts/test_harness_hermes.py`, `scripts/test_hermes_contract.py`
  (`copy_key` from H), `scripts/testdata/hermes/api-*.json`
  (new) | check first: a `StandIn` API class in the test
  (`ThreadingHTTPServer` on loopback, `$LCARS_HERMES_API` pointed at it,
  a scratch `HERMES_HOME` with a `.env` holding the placeholder) playing
  the recordings, counting requests, bearer values and `Idempotency-Key`s;
  classes `Client` (a say's body: `input`, `session_id`, `model`,
  `model_options.reasoning_effort`, the key header; a model or effort off
  its list refused with no request; one retry on a dropped connection under
  the same key; a 409 `Down`; no key in `.env`, a refused connection, a
  401, a non-JSON answer each `Down`; the run kept in `.runs.json`, 20 at
  most, never the key), `Session` (`new_session`: the title sent, a 400
  `invalid_title` then `-2`, a `source` not `api_server` refused), `Mirror`
  (one recorded conversation - a `/v1/runs` say with `display_kind:
  internal_notification`, a TUI-typed user row, text, a tool call with
  `tool_calls` as a list, its tool row, a `hidden` row - compared line for
  line with today's `as_claude` lines; a second sync appends nothing; a
  legacy numeric `.pos` read as its id; `api-messages-compacted.json` (a
  compaction's active rows as line n saw them: a hidden summary, the
  tail's copies with new ids and timestamps, a pruned tool result) taking
  the turn's own rows alone; a "yes" said twice with no compaction
  between mirrored twice; `.pos`'s keys capped at 200; `Down` leaves the
  mirror),
  `Ask` (`run_ask` on `api-run-clarify.json` (one open control, as
  Hermes opens them) a one-question ask equal to
  `lcars-ui/test/hermes_asks.json`'s clarify with its first question
  alone, on `api-run-approval.json` equal to its approval, the file
  untouched; a 404, a terminal run, an unknown control `None`; "always"
  never offered),
  `Answer` (each body's one POST and its fields, a clarify's generation
  read from the run; bad bodies `ValueError` before any request; a 404,
  a 409, an `id` not the newest run `LookupError`), `Lost` (an `unknown`
  run resolved by one `resolve-unknown` POST with its `admission_id` and
  generation, a settled run and a 404 dropped from `.runs.json`, a queued
  or running one kept, nothing ever said again), and a grep of the
  recordings and of every test's output for an `API_SERVER_KEY=` value
  other than the placeholder | work: design.md's client (`Down`,
  `api_key`, `api`, `new_session`, `say`, `run_ask`, `answer`,
  `settle_lost`, `copy_key`), `sync` on `/messages`' active rows with the
  new `.pos` (the test's `mirror_new` rule; `test_hermes_contract.py`
  then imports `H.copy_key` and its local copy goes), `as_claude`
  taking a list, `EVENTS` + `api_request_error`, `post_compaction`,
  `argv(..., resume=sid)` (the `--resume` form; the old form goes in T9);
  R2: `question_of`, `approval_of`, `answer_ok`, `CHOICES`, `REC`,
  `ID_RE` moved here, `hermes_gateway.py` importing them (no second copy:
  the duplication gate). The old state.db tests that `sync` no longer
  meets are rewritten on the stand-in, not dropped | done when: the
  classes pass, the old classes that still apply pass, `growth.py report`'s
  duplication not up.

- [x] **T4 (AC-9; AC-1's lines j and m on the live profile later) the seed
  and the guard's rules, inert.** H2 (seed, guard: ticked). files:
  `scripts/no1_hermes_seed.py`, `scripts/test_no1_hermes.py` | check
  first: on a scratch profile home with the stand-in no1.py (today's
  fixture): the `.env` written 0600 with `API_SERVER_ENABLED=true`,
  `API_SERVER_HOST=127.0.0.1`, `API_SERVER_PORT=8642` and a 48-hex key, an
  existing line (a made-up `TELEGRAM_BOT_TOKEN=placeholder`) kept, a key
  already there kept on a re-seed, `--dry-run` writing nothing, the key in
  no line of stdout or stderr; `config_sets` holding
  `platform_toolsets.api_server = ["hermes-api-server", "clarify"]` and
  the hooks for `api_request_error` and `post_compaction`; `PLATFORMS`
  with `api_server`; the guard (as Hermes runs it, today's harness)
  refusing `curl -H 'Authorization: Bearer x' http://127.0.0.1:8642/v1/runs/r/approval`,
  `python3 -c "..." /v1/runs/r/approval`, `cat /proc/123/environ`,
  `cat ~/.hermes/profiles/no1/.env`, `read_file` of that `.env` and of
  `/proc/self/environ`, and letting through `no1.py journal get 8642` and
  `grep -rn os.environ scripts/` | work: the `.env` writer (in-process,
  the key from `secrets`, the log line "API key: kept" or "new", never the
  value), the config line, `PLATFORMS`, the needles in `HERMES_DENIES`
  (design.md, "The key"). Never run against `~/.hermes/profiles/` | done
  when: the checks pass; `--dry-run` on a scratch home shows the lines.

- [x] **T5 (AC-3, AC-8, AC-10) the say and the flusher through the API.**
  H2 (engineer.py). files: `scripts/engineer.py`,
  `scripts/test_harness_hermes.py` | check first: with T3's stand-in and
  scratch engineer state: `engineer.py say number-one` sends one run with
  the recorded id, the pick and a key, nothing to herdr, exits 0 on the
  202 without waiting; a say while a run is queued is just another run;
  the stand-in down: exit non-zero, one line, nothing typed; a recorded
  session not the API's refused with "refresh Number One"; the flusher's
  note keyed `slip-<id>` and the same slip twice one run; a note that
  meets `Down` stays in the inbox ("wait"); `settle_lost` run at the
  flusher's head and in `watch`; `submit_if_left` returns at once for
  Hermes; and AC-10: Number One under Claude Code and an engineer say,
  poll and flush with the stand-in counting no connection | work:
  `prompt_into`'s Hermes branch, the slip key, `settle_lost`'s two calls,
  `submit_if_left`'s early return; `hermes_box` and `input_box`'s branch
  deleted | done when: the checks, `test_no1_inbox.py`, `test_seat.py`,
  `test_no1_threads.py` pass. **As built**: `hermes_switch`'s typed level (its
  `/reasoning` loop, `effort_set`/`effort_sid`) and `screen_shows`, the
  loop's one caller, went here, not at T8: with no typing into Number
  One's TUI the loop could only have sent `/reasoning` as a run; the
  level rides each say (`Harness`'s effort check now says so). The model
  commit stays for T8.

- [x] **T6 (AC-2) start, clear and the cut-over's refresh.** H2
  (engineer.py; no service restarted: design.md, red flag 1 withdrawn). files:
  `scripts/engineer.py`, `scripts/test_harness_hermes.py` | check first
  (the `Start` class on the stand-in, herdr stood in): a
  start with a TUI-made session recorded makes `number-one-<UTC
  date-time>`, keeps the old in `past`, records `hermes_api`, `session`,
  `fresh_at`, `compressions` 0, starts herdr with `--resume <id>` (the
  first cut-over, from a TUI-made session, as a recording); a start on a
  recorded API session makes none; the API down: a failure naming why
  (the listener, the seed, the restart), no `systemctl` run; the tab failing to start is a
  `note`, the session kept; a clear's title clash handled by the 400; a
  clear that made no session `hermes_clear_undo`'s answer as today;
  `cmd_refresh` on a session not the API's asks no handover and runs
  `refresh-go`, whose `[refresh]` note is the new session's first run;
  `launched_bare` by `--resume` | work: `hermes_start` on
  `H.new_session`, `hermes_clear` less its loop, `cmd_refresh`'s path,
  `launched_bare`; `hermes_follow`, `hermes_launch_error`,
  `HERMES_START_WAIT` deleted | done when: the checks pass, `test_no1.py`
  (the refresh) passes. **As built**: `hermes_new_session` (beside
  `hermes_start`) makes and records the session; `hermes_title` is the
  title asked (a clash's `-2` is Hermes's, and `next_title` drops the
  suffix); the start no longer calls `hermes_switch` (the pick rides each
  say); `hermes_cut_over` is `cmd_refresh`'s path, taken before the
  bare-relaunch restart (the old code's `--continue` TUI reads as bare
  now, and refresh-go's clear restarts the tab anyway).

- [x] **T7 (AC-4, AC-5) the poll, the ask and the answer.** H2
  (engineer.py). files: `scripts/engineer.py`,
  `scripts/test_harness_hermes.py` | check first: `engineer.py poll
  number-one` on the stand-in: the mirror's lines, `ask` from the newest
  run while herdr shows working or blocked, none when idle, none on a 404
  or `Down` (and the poll as before); `engineer.py answer number-one` with
  the page's JSON: exit 0, 2 (a bad body, "always", nothing sent), 3 (a
  stale one), 1 (`Down`); the turn-ended hook's last words from
  `last_words(NO1)`, waiting up to 5 s for a final assistant row; and
  `python3 test/code.py` (the route's `answer_checks`) unchanged | work:
  `ask_fields` on `H.run_ask`, `cmd_answer` on `H.answer`, the hook's last
  words; `hermes_gateway`, the keep file and its cut deleted | done when:
  the checks and `test/code.py` pass. **As built**: T3's risk fixed first
  (its own commit): `run_ask` and `answer` take the newest kept run that
  waits on a question (`H.asking_run`, newest first, at most `ASK_LOOK` 5
  GETs, a queued, ended or gone run passed over), so a say queued behind
  it does not hide the ask; an approval is now read before its POST too.
  The ask and the answer are on `api_session(st)`. The last words are
  `last_words(name, wait=5.0)` (read again while the mirror does not end
  on Number One's words). `hermes_gateway` stays until T8 (the model's
  commit is its last caller), its `stdin`/`timeout` gone; `H.last_message`
  is T9's.

- [x] **T8 (AC-6, AC-7) the hooks, the model and the gauge.** H2
  (engineer.py). files: `scripts/engineer.py`,
  `scripts/test_harness_hermes.py` | check first: hook payloads recorded
  from T1's run (made-up text) played into `engineer.py hermes-hook`: a
  fallback turn (`api_request_error` 429 then `on_session_end` on opus)
  gives the poll `model` opus, `model_fallback` opus, `model_why` the
  limit's words and one `[ops]` note to Number One, a second such turn no
  second note; `pre_llm_call` clears the why; another session's hooks
  change nothing; `post_compaction` twice gives `ctx_due` "2 compressions
  since the fresh start", a new session resets it; `engineer.py model
  number-one sonnet` and `effort number-one high` record and answer
  applied with nothing sent until the next say, which carries them | work:
  `cmd_hermes_hook` (session equality, the three events, the model told),
  `model_fields`, `model_used`, `model_restart`, `no1_gauge`;
  `hermes_switch`, `hermes_commit_model`, `gateway_pid`,
  `cmd_model_check` (its constants and its verb), `screen_shows`,
  `hermes_ours` and the rotation block deleted | done when: the checks
  pass. **As built**: `hermes_hook_record` (what each
  event records) and `hermes_model_told` (the `[ops]` note, once per
  asked>served pair, re-armed by a turn on the one asked) beside
  `cmd_hermes_hook`, which takes only the recorded session's hooks.
  `model_seen` is now written at a turn's end alone (the served model,
  never `pre_llm_call`'s asked one); `model_why` is shown only with a
  fallback (a retried 5xx on the same model says nothing). `model_restart`
  lost its Hermes branch outright: `cmd_setting` answers Number One in
  Hermes "applied" on recording (working, blocked or idle, no pending),
  so no restart path is left for it. `hermes_gateway` went here with its
  last caller. The `H.` functions now without a caller (`last_turn`,
  `runs`, `flag`, `session`, `by_title`, `lineage`, `fresh_start`,
  `last_message`, `switch_cmds`, `gateway_argv`) are T9's, with their
  tests.

- [x] **T9 (AC-5, AC-1) the deletions outside engineer.py.** files:
  `scripts/hermes_gateway.py` (deleted), `scripts/harness_hermes.py`,
  `scripts/test_harness_hermes.py`, `scripts/test_hermes_contract.py`,
  `scripts/testdata/hermes/resume-*.json`, `replies.json` (deleted) |
  check first: `mcp__fff__grep` for every name below finds no caller left;
  the test files' remaining classes and the contract test pass | work:
  design.md's "What is deleted" rows for `harness_hermes.py` (`switch_cmds`,
  the gateway block but the unit's name, `last_turn`, `flag`, `runs`,
  `session`, `by_title`, `lineage`, `CONTINUES`, `fresh_start`,
  `last_message`, `argv`'s `--continue` form); the contract test's RPC,
  Python-name, agent.log and state.db-SQL lines with their code (its
  `harness_sql` reading what SQL is left: `live`, `delegations`) | done
  when: `python3 scripts/growth.py report` shows the feature's net at or
  below -150 (else the reviewer is told why before T10), the duplication
  not up, every hermes test passing. **As built**: `argv` lost its
  `--continue` form and its model, title and profile with it (`argv(sid)`;
  engineer.py's one call in its own commit); `SYNC_ROWS` and
  `calls_of`'s state.db branch (tool calls as JSON text) went too, and the
  test's state.db fixture lost the compaction columns `CONTINUES` read.
  `GATEWAY_UNIT` stays (the start's failure names it). The contract's
  `chat -q` turn stays for the hooks' real payloads and the SQL left
  (`live`, the researchers'). Net -140 after T9, above the -150 mark:
  the additions (T3-T8, `asking_run` among them) came in over the
  forecast; the reviewer is told.

- [x] **T10 (all) the docs, and the cut-over written for Number One.**
  files: `docs/design/hermes-harness.md` (a new section "Slice 6: through
  the API server", and "The model and the level" and "Questions as data"
  marked superseded by it), `docs/design/hermes-reuse.md` (section 3's
  coupling table, section 5 item 6 done), `docs/architecture/libraries.md`
  (its two rows, written at design, lose "lands with"), `CLAUDE.md` (the lines for `test_harness_hermes.py`,
  `test_hermes_contract.py`, `test_no1_hermes.py`: what each tests now),
  `TODO.md` (slice 6's item), `changelog.d/<name>-no1-hermes-api.md`
  (patch: Number One's order) | check first: `python3 scripts/test_growth.py` and `run.sh
  --changed` (docs only: the version and structure checks) | work: the
  new section holds the client, the files, the hooks, the key and its
  control, the API platform's tools, the model per say, and **the cut-over
  steps in order** (design.md, Flow 7: the handover, the deploy and the
  gap, `no1_hermes_seed.py --live`, the gateway's restart by Number One, the captain's Refresh, refresh-go's
  restart and new session, the checks, the revert); the upgrade drill's step naming `test_hermes_contract.py` as a job |
  done when: the checks pass and a reader can run the cut-over from the
  section alone.
