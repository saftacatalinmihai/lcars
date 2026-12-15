# Critique: Number One through Hermes's API server (no1-hermes-api)

**Verdict: GO, on the conditions below** (second and last round).

## Round 1 (what changed)

Round 1 was REVISE with two blockers: (1) a say sent mid-turn started a
second agent on the session, and (2) a dropped SSE holder could kill a
turn. It also asked for K9-K11, the cut-over as a refresh, the deletion of
`hermes_gateway.py`, a wider guard and a production-only net. The
architect ran K7-K11 (kill.md, "Round 2"). The brief and spec were
rewritten around `POST /v1/runs`, and `chat/stream` is dropped.

- **Blocker 1: resolved by K7.** `/v1/runs` with `session_id` answers
  `queued` (`execution_generation: null`) behind an API run *and* behind
  a line typed in the TUI. It then runs on the full history (nmsgs 12,
  36 -> 38). `chat/stream` failed K7 (a stale transcript) and is out of
  scope by name. No lock or idle wait of ours is needed, which is cheaper
  than what I asked for.
- **Blocker 2: resolved by K8.** A `/v1/runs` run has no reader to lose.
  Every K7-K11 run finished with no client attached, and an events reader
  dropped during an approval changed nothing. One gap is left: a run
  *queued* at a gateway restart (condition 3).
- AC padding from round 1 is gone (AC-9's duplicate clause, the static
  shape claims). The compaction cue is kept by `post_compaction` (AC-7).
  No AC is padding now. AC-1 is large, but it is one contract test with
  named lines.

## Is the problem real? Build at all?

Yes, unchanged. TODO.md lists this as slice 6 of the owner's
Hermes-reuse order, ticked 2026-12-08. Four private couplings (herdr
typing, state.db's schema, agent.log, the gateway's RPC) become one
documented route family plus hooks we already consume. The one
alternative is to do nothing behind `test_hermes_contract.py`. That
detects breaks but deletes nothing. This is one of two features in the
growth window that shrink the code, so build it.

## Smallest version

1. Session: `POST /api/sessions`. The client records the id and checks
   `source == api_server` before every write. The TUI is started with
   `--resume`. The cut-over happens at a refresh.
2. Say: `POST /v1/runs` with `session_id`, `Idempotency-Key` and
   `model_options.reasoning_effort`, exiting on the 202.
3. Poll: the mirror is read only from `/messages`, and `ask` comes from
   the newest own run's `pending_controls`. Answers go to
   `/v1/runs/{run}/approval|clarify`. **`hermes_gateway.py` is deleted.**
4. Model: the session's model lock.
5. Served model, fallback reason and compressions: `cmd_hook` records
   `on_session_end`, `api_request_error` and `post_compaction`.

`H.last_turn`, `H.runs` and the typed `/reasoning` are deleted only after
their real-provider proof (condition 2). Until then they ship unchanged.
Nothing else can be cut without keeping a private coupling.

## Served by what exists: about 80%

Reused unchanged: `as_claude` and the mirror's lines, the poll's fields,
`ask_fields`' keep, `cmd_answer`'s exit codes, the route, the page
(nothing touched), the seat and hooks (`cmd_hook`), the inbox's retry,
`hermes_start`, and the contract test's harness and the seed. New: one
bearer client in harness_hermes.py (~100 code lines) and two or three
hook events.

## Forecast: production-only, but in the wrong unit

The spec's -270 to -300 counts production files only, as asked. But it
uses `ast` spans (raw lines, docstrings and comments included).
`growth.py` counts code lines with comments and docstrings taken out.
Measured with `growth.code_lines` today:

| piece | spec | growth.py's unit |
|---|---|---|
| `hermes_gateway.py` | -201 | **-125** |
| `by_title`, `last_message` | -52 | -42 |
| `runs` + `last_turn` (hooks +~12) | -34 | -29 |
| `hermes_switch` + `hermes_gateway` + `hermes_commit_model` -> ~12, `hermes_follow` | -83 | -52 |
| typed `/reasoning` (`hermes_box`, `submit_if_left`, `screen_shows`) | -29 | **-12 at most** |
| the client and the hook lines | +113 | ~+95 |

`submit_if_left` has six other callers (the engineers' typing,
engineer.py 1604, 2061, 2304, 4060, 5080), so it stays. `hermes_box`
stays while `input_box` serves `box_empty` and `clear_why`. "-29 if no
other caller" is therefore false as stated.

**Honest net: about -150 to -190 code lines** (-120 to -160 if A3 keeps
`last_turn`/`runs`). That is still the best result in `growth.py
history`'s window (median +21, p75 +69, one other negative feature at
-231) and far inside `maxNetLocPerFeature` (123). The verdict does not
depend on it, but the spec's number must be restated (condition 1).

## Risks and mitigations

1. **The key and the trifecta** (low x high). Number One's terminal
   holding the bearer key could `POST /v1/runs/<own>/approval` and approve
   its own command. The guard's new needles (port 8642, `/v1/runs/`,
   `/proc/*/environ`, the profile's `.env`) are a speed bump only. The
   guard says itself that it is "a guardrail, not a sandbox", and
   `curl 127.0.0.1:$((8600+42))` or a Python one-liner gets past a needle.
   Two facts bound the risk:
   - Today's `hermes_gateway.py` path needs *no* secret. Any same-user
     process can `connect_gateway` and send `approval.respond`, so the
     API's bearer is no wider than today and probably narrower.
   - Hermes's `_sanitize_subprocess_env` strips its adapter secrets from
     the terminal's environment, and `API_SERVER_KEY` is a declared
     messaging secret.

   Mitigation: keep the needles (they are cheap), and add one contract
   line proving the key is **absent from a terminal tool's environment**.
   That line, not the needles, is the control (condition 4). Note too that
   Hermes's own `cronjob` tool calls the API with the key in-process
   (`/api/jobs/{id}/run` only). Say in the design that no Hermes tool
   reaches `/v1/runs/*/approval`.
2. **The fallback shown wrong again** (medium x medium). K9 proved the
   served model and the reason through the hooks on a `custom` provider
   only. Number One's real provider runs `claude -p` children. Whether a
   CLI "reached your limit" refusal fires `api_request_error` with a
   `reason`, or fires nothing, is unproved. The 11-05 incident was exactly
   this. Mitigation: before deleting `last_turn`/`runs`, run one proof with
   a stand-in `claude` on the scratch home's PATH. It prints the limit
   refusal in `claude -p`'s shape and records its argv. The same run
   proves A4 (`reasoning_effort` -> `--effort`). No real credits are
   spent. If it fails, those pieces stay (condition 2).
3. **A queued say lost at a gateway restart** (low x high). A6 (a run
   in flight is persisted `interrupted`) was not tried. "The durable
   admission queue" is documented, not proved. A say still `queued`
   (`execution_generation: null`) when the gateway restarts, then marked
   interrupted and "not resent" per the spec's States, is a lost say. That
   breaks kill criterion 1. Mitigation: one contract line (restart while a
   run is queued). The client then treats an interrupted run that never
   started as **not delivered** (the inbox resends, and a direct say's
   bubble fails with Retry). A run that started and was interrupted is
   shown ended, as the spec says (condition 3).
4. **The cut-over** (medium x medium). The steps:
   - `hermes_clear` today loops on `H.by_title`, which is being deleted,
     and judges success by the TUI's restart. On the API, the title is
     unique (a clash is a 400 `invalid_title`). So suffix on the 400, and
     treat the **201 as the clear's success**.
   - The TUI's `--resume` is only a viewer. If it fails to attach, that
     is a note, not `hermes_clear_undo`.
   - The refresh's handover is the new session's first `/v1/runs` say.
   - The first cut-over runs from a TUI-made session, needs the seat
     idle (as today), and is one-way. Revert means the old code from git
     and a TUI-made session, with no data lost (the old session stays in
     `past` and `session_search`).

   Condition 5.
5. **Idempotency's reach** (low x medium). The key must come from the
   say's identity (the inbox note's id, the console message's id), never
   text plus time. Otherwise a resend after a lost 202 runs twice. How
   long Hermes keeps a key is unmeasured. Record it in the contract test
   (condition 6).
6. **Expired runs** (low x low). A finished run's status is kept only
   "briefly", and events for five minutes. The newest run's 404 must read
   as "ended, no `ask`", not as AC-8's API failure. Otherwise the poll
   flaps.
7. **The API still moves** (medium x medium). It is documented, not
   frozen. Mitigation: the pin and the contract test at each upgrade
   drill. The surface goes from four private ones to one.
8. **Phone, 60 fps, page**: none. No page file changes, so no perf
   scenario is reachable.
9. **Public repo**: the recordings use made-up text and a placeholder
   key, and AC-9's grep covers them. kill.md and the brief hold no
   owner's data. The real host, port and profile names stay out of the
   recordings.
10. **Maintenance**: down. One client is written against documented
    routes, instead of a script run under Hermes's Python on private
    module names.

## Cost of ownership

- Production: about -150 to -190 code lines (above), with no vendored
  code.
- Tests (not counted by growth): test_harness_hermes swaps its state.db
  and RPC recordings for API recordings played by a stand-in server
  (about even, ~+/-150). The contract test gains the named K-lines (~+80)
  and loses the RPC, agent.log and SQL lines (~-40). test_no1_hermes
  gains the guard's needles (~+10).
- One new loopback listener and key on the live profile, set by the seed
  at the owner's tick.

## Conditions on GO (the architect holds these in the design)

1. Restate the forecast in growth.py's unit: about **-150 to -190**
   (-120 to -160 if A3 fails). `submit_if_left` stays, so it is not
   counted.
2. `H.last_turn`, `H.runs` and the typed `/reasoning` are deleted only
   after a stand-in-`claude` proof on the scratch home shows two things:
   a CLI limit refusal reaching `api_request_error` with its reason and
   the fallback's model in `on_session_end`, and `reasoning_effort`
   reaching `claude -p`'s `--effort`. Each piece that fails stays.
3. Add an AC-1 line for a say queued at a gateway restart. In AC-8 and
   the States: interrupted before it started means not delivered (resent
   or shown as a failure with Retry); interrupted after it started means
   ended, not resent.
4. Add an AC-1 line: `API_SERVER_KEY` is absent from a terminal tool's
   environment on the scratch home. The guard's needles stay as a speed
   bump, and the design says which is the control.
5. The cut-over:
   - a title clash is handled by the 400, not `H.by_title`;
   - the API's 201 is the clear's success;
   - a TUI that fails to attach is a note, not an undo;
   - the handover is the new session's first `/v1/runs` say;
   - AC-2's recordings include the first cut-over from a TUI-made
     session.
6. `Idempotency-Key` is derived from the say's own id (the inbox note,
   the console message). The contract test records how long Hermes honours
   it.
7. A 404 on the newest run reads as ended, with no `ask` and not a
   failure.

## Kill criteria (revert to the TUI path, which stays in git)

- Any say lost or run twice, or any turn interrupted by the client, in
  the first two weeks.
- A fallback turn shown on the wrong model, or without its reason, once
  `last_turn` is gone.
- A Hermes upgrade breaking the API path's contract lines as often as the
  private paths broke over the same span (hermes-pin's drill log is the
  count).
- The feature's production net by `growth.py` not negative at review.
