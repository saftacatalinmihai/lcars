# Idea brief: Number One through Hermes's API server (no1-hermes-api)

Slice 6 of docs/design/hermes-reuse.md (section 5 item 6; section 1's
first table, rows "the session and its store", "questions", "model
switch"; section 3's coupling table; section 4's row). The owner's ticks
of 2026-12-08: question 1 as recommended (through the API, after slice 3,
the herdr tab kept as a viewer), and this slice runs through /sdlc. His
words: reuse more of Hermes and not too much custom code; optimise for
one user, not a company selling bots. Second pass: revised to what the
kill proof showed (kill.md, rounds 1 and 2, K1-K11) and the critic's
REVISE (critique.md).

- **Problem**: Number One in the `hermes` harness is driven through four
  of Hermes's private surfaces, each of which an upgrade can break
  without a word: typing into the TUI over herdr (`hermes_box`, the
  `no1 ❯` prompt line, the typed `/reasoning`: an order not delivered,
  silent until the poll), state.db's schema read directly (`H.sync`,
  `H.by_title`: the console's chat for Number One blank or wrong),
  agent.log's line formats and the gateway's `claude -p` children
  (`H.last_turn`, `H.runs`: the model shown wrong, the 11-05 fallback)
  and the gateway's private RPC (`scripts/hermes_gateway.py`:
  `session.resume`, `clarify.lock`, `approval.respond`,
  `session.mutate`). Hermes ships ~450 commits a day with no changelog;
  its documented API server and its plugin hooks are what its own
  clients use and its tests hold.
- **Who**: the journal's owner, who talks to Number One from the
  console's chat on a phone (393x852) or a desk (1280x800), by tap,
  typing or voice; and the crew's own notes (the flusher, the seat, the
  watchdog) that reach Number One as says. Nothing they see changes.
- **The job it does**, as proved:
  - The session is made by the API (`POST /api/sessions`, `source:
    api_server`); the herdr tab's TUI attaches to it with `--resume` as
    a viewer (K1, K2). Only ids the client made are used: Hermes refuses
    a say on another surface's session (409) but accepts a model lock and
    a rename on it (K11), so the client records the id at creation and
    checks `source` before either.
  - The cut-over is a refresh: a new API-made `number-one-<date-time>`
    session, the TUI restarted on it by `--resume`, the TUI-made session
    kept in `past` as today (its history is lost from context; memory,
    skills and `session_search` are per profile and carry over).
  - A say is `POST /v1/runs` with `session_id` and an `Idempotency-Key`:
    Hermes queues it behind any running turn (an API run or a line typed
    in the TUI) and loads the full history when it starts (K7). The run
    outlives its client (K8): the say's process exits after the 202, and
    `GET /v1/runs/{run}` and its events (replayable for five minutes) are
    read later. `chat/stream` is never used: a say on it mid-turn ran
    on a stale transcript (K7 failed).
  - The mirror (`STATE/hermes/h<hash>-<sid>.jsonl`) is written only from
    `GET /api/sessions/{id}/messages` through today's `as_claude`, every
    row whichever door it came by; the `/v1/runs` user rows
    (`display_kind: internal_notification`) are kept as the say's line.
  - An approval or a clarify is read from the newest run's
    `pending_controls` and answered by `POST /v1/runs/{run}/approval` or
    `/clarify` (K3); clarify needs the seed's line
    `platform_toolsets.api_server: [hermes-api-server, clarify]`. A
    question from a line typed in the TUI has no run id: it is answered
    in the TUI, or on the page's existing screen card.
    `scripts/hermes_gateway.py` is deleted whole.
  - The model and the effort per say (`model` and
    `model_options.reasoning_effort` on `/v1/runs`, K10 and kill.md round
    3: the session's model lock is accepted and not applied to a run),
    each checked against its list (a bad value is silently the default, or
    sent on to `claude` unchecked). The typed `/reasoning` goes.
  - The model that answered and a fallback's reason come from two hook
    events `cmd_hook` records (`on_session_end.extra.model`,
    `api_request_error`'s status, reason and message), replacing
    agent.log's `H.last_turn` and `H.runs` (K9: the API answers neither).
  - A compaction keeps the id (K4): no rotation to follow. `H.fresh_start`
    counts compressions from the `post_compaction` hook in place of
    lineage hops, so the gauge's "2 compressions" cue keeps working.
- **Success measure**: (1) the proof's items are named checks in
  `scripts/test_hermes_contract.py` against a scratch `HERMES_HOME` with
  a stand-in model; (2) `scripts/hermes_gateway.py`, the herdr typing
  of a say and of `/reasoning`, `H.last_turn`, `H.runs`, `H.by_title`,
  `H.last_message` and `hermes_follow` are gone, net production lines
  (`scripts/*.py`, tests excluded) about **-270 to -300** by
  `scripts/growth.py` (kill.md, round 2's production table; -270 if the
  `/reasoning` screen helpers keep another caller); (3) the route's
  contract is unchanged: `test/code.py`'s `answer_checks`, `tests.js` on
  `lcars-ui/test/hermes_asks.json`, the poll's fields.
- **Constraints**:
  - A feature's data is journal entries, no schema change: no entry kind
    is added; the mirror and the per-session state stay files the scripts
    already keep (hermes-reuse.md, Flags).
  - No engineer route changes (`POST /engineer/number-one/answer` and
    `GET /engineer/number-one` keep their contracts), no deploy script
    change, no change to `lcars*.h` or the pages.
  - Every UI action keeps its voice order and its immediate feedback: no
    action is added; "answer {*}", "send the answer", the model chip and
    their optimistic states are untouched, and their failure paths still
    land where the optimistic result was.
  - Nothing writes an entry without a tap or a confirmation: the slice
    writes no entry at all.
  - Hermes stays required only by the `hermes` harness (section 3): a
    stranger's LCARS, Number One in Claude Code and every engineer never
    import, start or contact the API; `test_hermes_contract.py` is a SKIP
    with no Hermes installed.
  - The bearer key lives in the profile's `.env` and is never in an
    argv, a log, the poll, a mirror, a recording or a test's output.
    Number One's own tools must not reach it: the guard
    (`no1_hermes_guard.py`) refuses the profile's `.env`, the gateway's
    `/proc/<pid>/environ`, and any command naming port 8642 or
    `/v1/runs/` (else its terminal could approve its own run: the
    trifecta).
  - **Red flag, the guard**: the guard's new rules are built and tested
    inert in the worktree; the live profile changes only by
    `no1_hermes_seed.py`, run by Number One at the captain's tick (the
    key, the listener, the toolset line, the two hook lines, the guard).
    The proof and the tests touch no live profile, no live state and no
    live journal; Hermes's tree under `~/.hermes/hermes-agent/` is read
    only.
- **Non-goals**: moving the engineers, the crew roles or the routines
  onto Hermes; Hermes's `/v1/chat/completions`, `/v1/responses` and
  `chat/stream`; `steer` (`run_steer`) and `stop` as console actions;
  answering a TUI-typed turn's question from the phone; the researchers'
  card (`H.delegations`), `H.live` and `H.compression_point`, which stay
  on state.db; `H.lineage`, kept for the TUI-made sessions in `past`;
  the context gauge (`no1_hermes_ctx.py`); Telegram and the dashboard;
  any change to the console, the deck, the engineer routes or the deploy
  scripts; a TUI-free Number One (the tab's fate is H1's).
- **Assumptions**:
  - A1 The herdr tab stays as a viewer: the TUI attached by `--resume`
    to the API-made session draws API turns live and can type its own
    (K2, K7). A `/new` or `/clear` typed there moves the viewer, not
    Number One: the client follows only the recorded id. To be confirmed
    at H1.
  - A2 The listener is loopback only (127.0.0.1:8642), `API_SERVER_KEY`
    in the no1 profile's `.env`, written by the seed; Hermes 0.22.6
    refuses to start the API server without a key of 16+ characters, so
    a missing key is a stated failure, not an open port.
  - A3 The served model and the fallback's reason reach the hooks on the
    real provider as on the stand-in. **Risk**: K9 proved it on a
    `custom` provider only; whether a `claude -p` refusal (11-05's
    "limit") reaches `api_request_error` the same way is unproved. The
    architect runs that one item on the real provider's shape before
    `H.last_turn` is deleted; if it fails, `H.last_turn` stays and the
    net shrinks by ~34. **Proved** in kill.md's round 3 (the plugin and a
    stand-in `claude`): `api_request_error` 429 `rate_limit` with the
    limit's words, `on_session_end.extra.model` the fallback's.
  - A4 `model_options.reasoning_effort` maps to the real provider's
    effort as it reached the stand-in (K10 proved the field reaches the
    request; the mapping to `claude -p`'s effort was not tried). Same
    rule as A3: a failure keeps the typed path and its helpers. **Proved**
    in round 3 for the turn's own model (`--effort high`/`xhigh`/`max`);
    a fallback's call runs at the profile's level.
  - A5 The `post_compaction` hook's count is the compressions the gauge
    needs; `display_kind: hidden` rows (undocumented) are not read.
  - A6 A run in flight at a gateway restart is persisted `interrupted`
    (documented, not tried). One that had **started** (its
    `execution_generation` set) is shown ended and nothing resends it; one
    still **queued** (never started, `execution_generation: null`) is a say
    **not delivered**: the client sends it again (the inbox's note, a
    direct say's text, under a new key derived from the old), and a direct
    say that cannot be sent again fails with Retry (the critic's condition
    3; Hermes's source marks such a run `interrupted`, "The gateway
    restarted before this run settled").
- **Open questions**:
  - Non-blocking, the owner's at H1: Q1 the herdr tab kept as a viewer
    (A1); Q2 the new loopback listener and its key (A2); Q3 the
    cut-over's loss of the current session's in-context history, done as
    a refresh.
  - Non-blocking, the architect's: Q4 A3's and A4's real-provider check
    before the deletions they gate (a failure keeps that piece's code).
  - BLOCKING: none.

Examples are made up, never the owner's names or data.
