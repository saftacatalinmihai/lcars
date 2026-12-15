# ADR 0008: Number One reaches Hermes through its API server and hooks only

- **Status**: proposed (accepted with the feature's H2)
- **Date**: 2026-12-08; the captain's H1 ticks through Number One (Q1 the
  herdr tab stays as a live viewer, Q2 the listener on 127.0.0.1:8642 with
  its key in the no1 profile's `.env` and absent from the terminal tool's
  environment, Q3 the cut-over at one of his refreshes), on the architect's
  design `docs/features/no1-hermes-api/design.md`
- **Context**: Number One in the `hermes` harness was driven through four
  private surfaces of a tool that ships ~450 commits a day with no
  changelog: keys typed into its TUI over herdr (the say, `/reasoning`),
  its state.db's schema (`H.sync`, `H.by_title`, `H.lineage`), agent.log's
  line formats and the gateway's `claude -p` children (`H.last_turn`,
  `H.runs`), and the gateway's JSON-RPC run under Hermes's own Python
  (`scripts/hermes_gateway.py`). Hermes's documented API server (`/v1/runs`,
  `/api/sessions`) and its plugin hooks are what its own clients use. The
  kill proof (kill.md, rounds 1-3) showed every job done through them,
  on the real provider path too, and one thing not: the session's model
  lock is accepted and not applied to a run.
- **Decision**:
  1. **One client in `scripts/harness_hermes.py`** (no new file): a bearer
     request to the profile's loopback listener, the key read from the
     profile's `.env` in the client's own process; `new_session`, `say`
     (`POST /v1/runs` with `session_id`, an `Idempotency-Key`, `model` and
     `model_options.reasoning_effort`), `sync` (`GET .../messages`),
     `run_ask` and `answer` (`/v1/runs/{run}` and its `approval` and
     `clarify`), `settle_lost` (a crash's `unknown` run resolved; amended
     at T1, was `resend_lost`). Nothing typed into the pane for Number One;
     the herdr tab runs `hermes chat --tui --resume <id>` as a viewer.
  2. **The served model, the fallback's reason and the compressions come
     from the hooks** (`on_session_end`, `api_request_error`,
     `post_compaction`), recorded by `engineer.py hermes-hook`.
  3. **The model and the effort ride each say**; nothing is committed on
     the session, so nothing waits for a turn's end to switch.
  4. **Only a session the client made** (the API's `201`, recorded) gets a
     say; a TUI-made one is refreshed into an API one (the cut-over).
  5. The listener is loopback only, its key 48 hex characters written by
     the seed. **The control** on Number One's own tools reaching it is the
     key's absence from the terminal tool's environment (Hermes strips its
     platform secrets, a contract line checks it); the guard's needles
     (port 8642, `/v1/runs`, `/environ`, the profile's `.env`) are a speed
     bump. No Hermes tool calls `/v1/runs/*/approval` (the `cronjob` tool
     uses the key in-process for `/api/jobs/{id}/run` only).
- **Alternatives considered**:
  - Keep the TUI typing behind the contract test: detects a break, deletes
    nothing; four private couplings stay.
  - `POST /api/sessions/{id}/chat/stream` for the say: a say mid-turn ran on
    a stale transcript (K7), and a dropped reader is a run's life on a
    client; refused.
  - The session's model lock: accepted and not applied to `/v1/runs` runs
    (round 3); confirming it needs a run carrying the model anyway.
  - Keeping `hermes_gateway.py` for a question from a line typed in the
    TUI: that question is answered in the TUI the captain typed it in; its
    screen card stays on the page.
- **Consequences** (+ and -):
  - + About -200 to -250 production code lines (design.md); one documented
    surface where there were four private ones; a say is queued by Hermes,
    never typed into a turn, and outlives its client.
  - + A gateway restart or crash loses no say: Hermes runs a queued say
    on the new gateway, once a crash's `unknown` run is resolved
    (`settle_lost`; AC-1 line i, found at T1: nothing is resent).
  - - A new loopback listener and a bearer key on the live profile.
  - - A line typed in the herdr tab runs on the profile's own model and
    level, not the console's pick; a fallback's call runs at the profile's
    level.
  - - Between the deploy and the cut-over's refresh (minutes) a say to
    Number One is not delivered (the inbox holds the notes, the console's
    bubble fails with Retry and says why).
  - - Revert is the TUI path from git plus a TUI-made session; the API's
    sessions stay readable in `past` and Hermes's session search.
- **Revisit when**: Hermes drops or renames `/v1/runs` or the hooks (the
  contract test fails at the upgrade drill); Hermes applies a session's
  model lock to runs (the model could then be committed once); or the herdr
  tab is retired (H1's Q1 answered otherwise).
