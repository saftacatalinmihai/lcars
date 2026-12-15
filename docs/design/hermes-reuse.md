# Hermes reuse, and the research's practices for one user

*Chief O'Brien, 2026-12-07. A design pass only: no code, no install, no
profile touched. The captain's order of 2026-12-07, through Number One:
"take this research and use sdlc to make the app more like the research
best practices. see if we can reuse more of hermes and not too much custom
code", and at once after: "optimise for our usecase - single user not a
company selling bots."*

This note is the program's map. Each slice in section 5 runs later as its
own `/sdlc` feature on Number One's order, and its intake starts from the
slice's paragraph here.

**The sources.** The research: a late-2026 deep-research report on
autonomous-agent architecture (kept in Number One's research folder,
`agent-arch-2026/`), read as data: its claims are unverified, and its
numbers are vendors' own. Sections 1.2-1.5, 3.1, 4.1, 4.3 and 5's checklist
were read for this; its microVM fleets, multi-tenant sandboxes, A2A, OTel
conventions, payment rails and enterprise MCP gateways are out of scope by
the captain's word. Hermes Agent as installed on the box: 0.22.6 (commit
`f0d94882`, 2026-11-02, `install-stamp.json`), its source read under
`hermes-agent/` (paths below are relative to it) and its docs site. Our
own: the scripts and design notes named in each row, sized by `wc -l` on
main at `a3978144`.

## 0. The answer in ten lines

1. **Most of what Hermes does well we already took, for Number One**:
   the session store, compression, memory, skills, delegate_task,
   Telegram, the dashboard, approvals and clarify. The rest of our
   machinery is either LCARS's own (the seat, the job line, rooms, the
   deploy, the journal as state) or runs on Claude Code, which Hermes does
   not replace on a subscription without a ~1.7x quota cost.
2. So the honest net is **small**: no slice deletes thousands of lines.
   The biggest lever is not deleting ours but **depending less on Hermes's
   private surfaces** (state.db's schema, agent.log's lines, the gateway's
   RPC, typing into its TUI), which every upgrade can break.
3. The research's practices that matter for one user on a subscription
   are about **quota and the box**, not dollars: zero-model checks (done
   well already), a stable prompt prefix (a suspected leak in the engineer
   brief, measured on 12-08 and found to cost nothing), hard budgets (missing for engineers' turns), and breaking the
   lethal trifecta (open in two places: the engineers and Number One).
4. Multi-agent: the ten /sdlc subagents are the one place we spend the
   research's ~15x multiplier without a baseline. Measure before keeping.

## 1. The inventory

REPLACE: Hermes does it, ours goes. WRAP: ours stays, thin, over
Hermes's. KEEP: ours is better here or LCARS's own (why given).

Two facts decide most rows:

- **Hermes on the subscription costs ~1.7x the quota** of the same work
  in Claude Code: the official `claude-subscription-directsdk` plugin runs
  one `claude -p` per model request (hermes-harness.md, the captain's
  decision of 11-03). Number One pays it by his choice. Moving the
  engineers or the scheduled crew onto Hermes would pay it on every
  turn of theirs, and the engineers would lose what Claude Code gives
  them that Hermes does not (the Claude app's remote control, the
  Agent/ToolSearch/LSP tools, the hooks every engineer.py piece is built
  on). Hermes can drive Claude Code only as a terminal program through a
  bundled skill (`skills/autonomous-ai-agents/claude-code/SKILL.md`), with
  no delegation backend for it.
- **LCARS must run for a stranger without Hermes** (section 3). Anything
  the console, the routines or the crew need cannot move into Hermes.

**Number One's harness, already Hermes's** (the parts we took in
November, with what they replaced):

| what | ours | Hermes (0.22.6, verified) | mark |
|---|---|---|---|
| the session and its store | `harness_hermes.py` mirror (766, of which ~300 the mirror and state.db reads) | `hermes_state_common.py:461,531` (`sessions`, `messages`, schema 32), flushed every turn (`agent/session_persistence.py`) | **WRAP**, over the API server since slice `no1-hermes-api` (built 2026-12-08): sessions, runs and `/messages`; state.db read only for a streamed reply's row and the researchers |
| compression | `context-refresh.md`'s refresh for Number One | `agent/context_compressor.py`, at 0.50 of the window (`config_defaults.py:573`), head and tail kept; the gauge's "2 compressions or 24 h" cue (`post_compaction` counted) is ours | **REPLACED** (done 11-04); the cue stays |
| memory | the Claude Code memory files | `tools/memory_tool.py`; MEMORY.md and USER.md a frozen snapshot in the system prompt per session (cache-safe); the seed sets 8000/3000 characters | **REPLACED**; `no1_hermes_seed.py` (743) **WRAP**s it |
| skills | the brief's command bullets | `tools/skills_tool.py` (names first, content on demand: progressive disclosure); `agent/background_review.py` forks the agent after turns to edit skills and memory, `agent/curator.py` weekly | **REPLACED**; background review is on by default (`config_defaults.py:798`): a quota cost nobody measured (slice `no1-hermes-budgets`) |
| researchers | Claude Code's Agent subagents | `tools/delegate_tool.py:551`, `steer`, `output_schema` with one retry, 10 children, depth 1; the no1 profile's `delegation.model: sonnet` | **REPLACED**; the card (`H.delegations`) **WRAP** |
| session search | none for Number One | FTS5 `session_search` (`tools/session_search_tool.py`), no model | **REPLACED** |
| the guard | `no1_hermes_guard.py` (204) on `no1_denies()` | shell hook `pre_tool_call`, exit 2 blocks (`agent/shell_hooks.py`), `fail_closed` | **WRAP** (the rules are ours, one list for both harnesses) |
| questions | the screen's card | clarify and approvals in the gateway (`tools/clarify_tool.py`, `tools/approval.py`) | **WRAP**, over the API's runs (`pending_controls`, `/v1/runs/{id}/approval` and `/clarify`) since `no1-hermes-api`; the gateway's private RPC and `hermes_gateway.py` gone |
| model switch | `engineer.py model` | a run's `model` and `model_options.reasoning_effort` | **WRAP**, per say since `no1-hermes-api` (the private `session.mutate` gone) |
| Telegram, the dashboard | none built | the gateway's platforms (`gateway/config.py:220`), the dashboard | **REPLACED** (none of ours) |
| the turn hooks | Claude Code's Stop/UserPromptSubmit | `pre_llm_call`, `on_session_end`, `post_api_request`, `api_request_error`, `post_compaction` (`hermes_cli/plugins.py:109`) | **WRAP** |
| services | `no1_hermes_services.py` (168) | `hermes gateway install`, `dashboard` | **WRAP** (thin already) |

**The rest of the machinery:**

| ours (lines) | what it does | Hermes's nearest (verified) | mark, and why |
|---|---|---|---|
| `engineer.py` start/say/stop over herdr, the poll, events, the chat (~1,400 of 10,831) | the engineers' Claude Code sessions in herdr panes; the console's chat reads their transcripts | `hermes peer` / the API server for Hermes sessions only; no Claude Code backend | **KEEP**: the engineers are Claude Code (the 1.7x and the tools above) |
| the seat: `seat.py` (1,147) + engineer.py's seat (~650) | one crew Claude Code at a time on 4 cores; inboxes as `crew_inbox` entries | kanban's dispatcher (`hermes_cli/kanban_db.py`, `kanban_db_dispatch.py`, every 60 s, spawns a profile per ready task, `failure_limit` 2) | **KEEP**: the seat rations the box's cores and memory, which kanban does not know; its state is the journal's (the captain reads and edits it), kanban's a SQLite file of Hermes's |
| the job line (~730 in engineer.py, docs/design/job-queue.md) | heavy test runs one (or two) at a time, results typed back | none | **KEEP**: LCARS's own, and the 2026-10-30 crash is why |
| rooms and threads (~720; rooms.md, no1-threads.md) | crew messages as `crew_msg` entries, filed by room | Hermes sessions and `mirror_to_session` | **KEEP**: entries, searchable and shown in the console; a stranger's LCARS has rooms without Hermes |
| refresh and the context gauge (~490) | handover, clear, handover typed back | compression (Number One only) | **KEEP** for the Claude Code crew; Number One's done |
| deploy and rollback (~435), the estimate and the queue (~420), the Code view's reads (~490), the reap and scratch (~395), the watchdog | LCARS's delivery pipeline and the box's hygiene | none (checkpoints, `tools/checkpoint_manager.py`, are file snapshots, off by default) | **KEEP**: LCARS-specific |
| `crew.py` (2,322) + `crew_tool.py` (2,036) + `crew/*.md` | 15 scheduled roles: systemd timers, `claude -p` with `--tools`, `--max-budget-usd`, `gate:`, the catch-up queue, one journal entry a run | Hermes cron (`cron/jobs.py`, `cron/scheduler_tick.py:142`, 60 s tick; per-job `--model`, `--skill`, `--deliver`; idle watchdog 600 s; no cost cap, turns from the global `agent.max_turns`) | **KEEP**: on Hermes each role would cost 1.7x, lose `--max-budget-usd` (Hermes has no cost cap), need the gateway up for the timers, and stop running for a stranger without Hermes. systemd timers cost nothing |
| `routines.py` (2,153) + `routines_script.py` (392) | the captain's checks as `routine` entries, zero-model sensors, seen-state, an optional haiku judge, caps, the approval hash | cron monitor mode (`cron/monitor.py`: `--monitor-script`/`--monitor-url`, SHA-256 of the exact output, unchanged = no model, a `no_change` run) and `[SILENT]` (`cron/scheduler_prompt.py:276`, `cron/scheduler.py:539`) | **KEEP**: the same idea, and ours is finer - seen-state per item (Hermes's hash of the whole output wakes the model on any byte, a timestamp included), the routine is the captain's entry with the hash his save sheet read back, caps a day, the console. Hermes's has no notion of either |
| `crew_notes.py` (1,335) | `@role` lines in entries answered in a thread entry; event-driven on `/events` | the webhook platform (`gateway/platforms/webhook.py`, port 8644, HMAC, coalescing; dedup in memory only, 1 h, `:236`) | **KEEP**: our server is the event source, already pushed, no HMAC hop needed; Hermes's dedup forgets on a restart where ours is the note's hash in the journal |
| `no1.py` (736) | Number One's controls, one CLI for both harnesses | skills (its references), the terminal | **KEEP** (it is what the skills call) |
| `housekeeping.py` (718) | the box's /tmp, swap and disk | none | **KEEP** |
| `steward.py` (298), `crew_tool.py`'s reads | guarded writes and reads of the captain's data | none | **KEEP** (the server's login is the boundary) |
| `scripts/mcp/` (the MCP sidecar) | the journal for Claude.ai and ChatGPT over OAuth | MCP server mode is a plugin (`plugin-catalog/mcp-serve.yaml`) serving Hermes's own conversations, never a journal | **KEEP** |
| front door, receptionist, voice (`lcars_say.h`, front-door.md) | ElevenLabs agent, Deepgram, the console's voice | Hermes's voice (Telegram's voice notes, its TUI) | **KEEP**: the console's and the deck's, for anyone |
| `harness_agy.py` (208) | Gemini reviewers by eye and ear | none | **KEEP** |
| /sdlc (`.claude/agents/*.md`, `.claude/skills/sdlc/`, `growth.py` 588) | ten subagents and the growth gate | `delegate_task` with `output_schema` | **KEEP** on Claude Code (engineers run it); its size is section 2's question, not Hermes's |

So: of ~28,500 lines of agent machinery in `scripts/`, Hermes already
holds what it can for Number One, and nothing else moves to it without
the quota cost or the stranger losing LCARS. **What is left to win from
Hermes is leaning on its documented surfaces instead of its private ones,
and its config instead of our code** (sections 4 and 5).

## 2. The research's practices, for one user on a subscription

The research prices everything in dollars per million tokens. Here the
crew runs on the captain's Claude plan: the cost is **quota** (the plan's
rolling limits, which a Fable limit already hit on 11-05) and **the box**
(4 cores, 8 GB, 1 GB swap; a Claude Code is 250-450 MB resident, Hermes's
two gateways, TUI and helpers ~1.3 GB together, measured 2026-12-07). A
practice is worth adopting here if it saves quota or the box, or closes a
hole; one that only saves money at fleet scale is not.

| practice (research section) | where we stand | verdict |
|---|---|---|
| **Zero-model checks before any wake** (4.3, 5) | Done well, in three places. Routines: sensor, seen-state and condition in plain Python, the model only for `about` (routines.md 3.0, 3.3; a test asserts no `claude` starts). Crew roles: `gate:` runs before `claude` (`crew.py` `GATES`, social-drafts wakes only when a comment waits). Crew notes: the watcher holds `GET /events` and reads `/dump?modified_since`, event-driven, no poll of the model. The engineers' reap and watchdog are Python every five minutes. Script roles (housekeeping, shares, social, qa) have no model at all. | **Keep; build nothing.** The one heartbeat-like wake left is Number One's own: a `[crew]` turn-ended line or a watchdog note typed into an idle Number One starts a turn of a large context (the flusher types the inbox row by row, `cmd_no1_flush`, engineer.py:4295). Whether that costs much is not known: slice `no1-hermes-budgets` counts those turns before anything is built. |
| **Prompt-prefix stability** (1.3) | One real leak. `brief()` (scripts/engineer.py:531) puts `eta_record_line(st)` - the engineer's estimate record, which changes after every finished estimate - twelve lines into the appended system prompt, and `cmd_start` rewrites the brief file at every start (engineer.py:1272), including the `--resume` that brings an engineer back to the seat. A resumed conversation of 100k+ tokens whose system prompt changed is a full cache write on its first turn, where it would have been a read. It only bites when the resume falls inside the cache's lifetime (minutes), which the seat's quick hand-backs often do. Number One's Hermes files are clean: SOUL.md and the memory are read once per session (hermes-harness.md, "Re-seeding"); MEMORY.md's "Live version ... as of the seed" line changes only at a seed. `crew.py`'s role prompts carry the date in the user turn, not the system prompt. | **Nothing to build** (measured 2026-12-08, slice 1 in section 5): a resume inside the cache's hour reads its cache whole, and the cold ones are past the hour. Slice `stable-brief` was killed by its proof. |
| **Progressive tool disclosure** (1.3) | Already bounded: every session gets a fixed `--tools` list (`CREW_TOOLS`, `NO1_TOOLS`, `crew.py`'s per-role tools), one MCP server (fff) with `--strict-mcp-config`, and Claude Code's own ToolSearch defers the rest. The research's threshold is ~30 tools or ~10K tokens of schemas; we are under it. | **Nothing to build.** Keep MCP servers out of the crew's sessions unless a role needs one. |
| **Append-only session log, resume after a crash** (1.1, 1.5) | Claude Code's transcript is one (`--resume`), Hermes's state.db is one, and ours mirror it append-only (`STATE/hermes/*.jsonl`). The seat restarts a relieved engineer with "carry on". The job line carries a job over a lost block once (job-queue.md, "carrying jobs over"). Number One's inbox types each note once (test_no1_inbox). Mutations carry idempotency where it matters: `if_modified` (412) on PATCH, the keyless twin guard on POST. Crew roles are `--no-session-persistence` on purpose: a failed run is re-run whole from the catch-up queue, which is cheaper than a resume for a few-minute job. | **Done well; keep.** |
| **Deterministic verifiers + one independent evaluator** (1.2, 4.1) | Verifiers: `make check`, run.sh's stages, the functional tests, the growth gate, the deploy's suite on the live copy. Evaluators: Number One's review of every diff, the /sdlc code-reviewer and visual-reviewer. **Missing in two places**: (a) the scheduled crew's reports (historian, counselor, review, science, ops) are posted with no check at all - the research's "provenance omission" failure (4.2) is exactly a report that cites no entry, or cites one that does not say it; (b) a routine's judge answer is schema-checked but its note is not. | **Nothing to build** (measured 2026-12-08, slice 5 in section 5): at most 2 bad citations in 1,837 over 60 days, under the kill line of 3. Slice `crew-report-check` was killed by its proof. |
| **Multi-agent only where parallel and wider than one context** (4.1) | The research's numbers (vendor telemetry, unverified): ~4x tokens for one agent, ~15x for an orchestrator with workers. Our uses: (1) the deep-research skill's researchers - breadth-first, parallel, noisy context isolated: the case it is for; (2) Number One's `delegate_task` researchers - same; (3) **the ten /sdlc subagents** - sequential, not parallel, each re-reading the same files in a fresh context: the case the research warns against, except the critic, the code-reviewer and the visual-reviewer, whose fresh context *is* the point (independence). Four features recorded so far (`.sdlc/features/`), none with a token count. (4) The crew: one engineer per task, one seat - a single agent per task, which is right. | **Measure, then trim: slice `sdlc-token-baseline`.** Record each /sdlc run's tokens per phase (from the transcripts' usage, no new store), run one small feature both ways, and keep the subagents whose independence the result justifies (the reviewers) and fold the rest (product-analyst, architect, refactorer, developer, demo-creator) into the orchestrator's own context. The captain's to tick: it changes the package he ordered. |
| **Hard per-run budgets** (5) | Crew roles: `--max-budget-usd` per role, timeouts, the crew lock. Routines: 48 model calls and $0.50 a day, per-run write caps. /sdlc: `maxSubagentCalls` 30, `maxLoops`. Jobs: a timeout per job. **Engineers' turns have none**: an interactive Claude Code has no budget flag; the watchdog says a stuck order, the context gauge a 200k mark, and nothing stops a turn that loops. Number One in Hermes: Hermes's own iteration cap per turn (section 1). | **Add ceilings that warn, not kill.** Engineers: slice `stable-brief` adds one to the watchdog (`watch_seat` already reads the holder's turn): past a turn's limit in minutes, Number One is told once. Number One in Hermes: its profile has `agent.max_turns` unset, which is unlimited (`hermes_cli/config_defaults.py:66`), and no `run_budget_seconds`: slice `no1-hermes-budgets` sets both. Hard stops stay the captain's call (question 4). |
| **Credentials outside the model's context** (3.2) | Done for files: `secret_reads()` denies the secrets and the journal to every session's Read; the Hermes guard (`no1_hermes_guard.py`) blocks the same in Number One's tools; scripts that need a login (`no1.py`, `steward.py`, `report.py`) read it in their own process. Not a sandbox: a shell spelling can reach a path (crew-harnesses.md, "What it cannot do"). | **Keep.** A real sandbox (bubblewrap around the crew's Bash) is out of proportion for one user on his own box; noted, not proposed. |
| **The lethal trifecta** (3.1): private data + untrusted content + a way out, in one context | **Broken in the chat** (`lcars_chat.h`: WebFetch only to the weather host, so journal text cannot leave in a URL). **Open in two places**: (1) **every engineer**: `CREW_TOOLS` has WebFetch unrestricted, and `steward_allow()` lets `steward.py get` read any of the captain's entries without a prompt; a fetched page that talks an engineer into `steward get` and a fetch of a URL carrying the text has all three legs. (2) **Number One**: `no1.py journal`/`api` read the journal, WebFetch is open, and it can send (Telegram, orders to engineers who push to the public repo). The crew roles are mostly safe (their `web:` hosts are a short list), but the research's point holds: a domain allowlist is a capability grant - `github.com` as a WebFetch host for social-drafts can carry text out in a path. | **Closed (1); (2) dropped by source: slice `trifecta-split`** (section 5, item 4). Engineers lose `steward.py`, `no1.py` and `crew_tool.py` (their settings deny them) and ask Number One for an entry. Number One: Hermes's delegation cannot give a researcher the web toolset its parent lacks, and the guard route is not now. |
| **Model routing** (4.3) | Already: haiku for the routines' judge and `/quick`, sonnet for the scheduled roles, opus/fable for engineers, per-engineer model picks. | **Keep.** |
| **Observability** (4.3) | `/metrics` (the crew's file, the seat's and jobs' events), runs.jsonl, refresh.log, the guard's log. OTel's GenAI conventions are at "Development" stability by the research's own account. | **Nothing to build.** |

**What we already do well, so it is not rebuilt**: zero-model sensors and
gates; event-driven notes; per-role tool lists and budgets; the job line
and the seat as hard limits on the box; idempotent mutations (412, the
twin guard, once-only inbox); the chat's broken trifecta; secrets kept out
of every session's file tools; the journal as the durable state of the
crew (entries, not files).

## 3. The cost of leaning on Hermes

**The pace.** In the 87 days before the install (2026-08-09 to 11-03),
Hermes's repository took ~39,700 commits (~450 a day), 21 stable tags
(CalVer to 2026-09-24, then SemVer 0.21.6 to 0.22.6) besides daily
canaries and abandoned release candidates; 145 commit subjects say
"regress" and 28 are reverts. It keeps no CHANGELOG. The research's own
example, a SQLite session-locking regression in 0.21 patched in 0.21.2,
is the kind of thing that pace brings. Treat every upgrade as a migration.

**Pinning.** `hermes update` has channels (`--channel stable|canary|main`),
`--check`, `--plan`, backups and a downgrade guard, but **no flag pins a
version**. A pin is: the install left at its commit, `updates.check:
false` in the profile, and no `hermes update` but the drill below.
Today nothing stops an upgrade but habit. (The research's claim of a
"rapid release pace" holds; its version numbers were not checked.)

**What breaks on an upgrade, ours by surface, worst first:**

| our coupling | where | on a change |
|---|---|---|
| the API server's routes and shapes (`/api/sessions`, `/messages`' active rows, `/v1/runs` and its approval, clarify and resolve-unknown, `pending_controls`, the key's `.env` lines) | `harness_hermes.py`'s client (`no1-hermes-api`, built 2026-12-08) | a say not delivered (it fails loudly: the inbox keeps the note, the bubble says so); the card of buttons falls back to the screen. Documented, and held line by line by `test_hermes_contract.py` |
| state.db's `messages` and `sessions` columns, read directly | `harness_hermes.py`'s `live` and the researchers (5 queries) | a streamed reply or the researchers' card goes wrong; the conversation itself no longer reads state.db |
| ~~the gateway's private RPC~~, ~~`agent.log`'s line formats~~, ~~the TUI's prompt line and herdr typing~~ | gone with `no1-hermes-api` (`hermes_gateway.py`, `H.last_turn`, `hermes_box`) | - |
| hook names and payloads (`pre_llm_call`, `on_session_end`, `post_api_request`'s `extra.usage`) | the seed, `no1_hermes_ctx.py` | the turn's end is missed: the seat and rooms stall for Number One |
| `gateway.standalone` (a "temporary compatibility setting") | the services | the guard's hooks must be re-checked under the multiplexer |
| config keys the seed writes | `no1_hermes_seed.py` | a seed fails loudly (fine) |

The documented API server (`gateway/platforms/api_server.py`, port 8642,
a bearer key) covered the four private couplings slice 6 removed: sessions and their messages,
`/chat/stream`, runs with `approval`, `clarify`, `steer`, `stop`, and a
model lock per session. A documented route is not a promise either, but it
is what Hermes's own clients use and what its tests hold.

**The upgrade drill** (the slice `hermes-pin`): a candidate version
installed beside the live one under `~/.cache/lcars-scratch/hermes-next/`
with its own `HERMES_HOME`, a stand-in model provider, and our contract
tests run against it (the hooks fire with the payloads we read, the routes
answer the shapes we parse, a session survives a gateway restart); only
then the captain's `hermes update` to that commit.

**The public repo.** LCARS must run for a stranger without Hermes, and
does today: Number One's harness defaults to Claude Code (`harnesses_for`),
and nothing in the server, the console, the routines or the crew calls
Hermes. That rule stays: **Hermes may be required only by Number One's
`hermes` harness** (`harness_hermes.py`, the seed, the guard, the
services), each
behind `--harness hermes`. Nothing in `lcars*.h`, the pages, `crew.py`,
`routines.py` or `seat.py` may import or call it. A stranger who wants
Number One in Hermes follows hermes-harness.md.

## 4. Net code

The growth gate counts `scripts/*.py` and `scripts/*/*.py` without their
tests (`.sdlc/budgets.json`): 123 net lines a feature at most, 60 an
acceptance criterion, a refactor 0. Estimates, before any intake:

| slice | prod deleted | prod added | net prod | tests deleted / added | against the budget |
|---|---|---|---|---|---|
| `stable-brief` | ~4 | ~25 | +21 | 0 / +40 (test_queue: the brief equal across estimates; test_jobs: the watchdog's turn limit) | well inside |
| `no1-hermes-budgets` | 0 | ~20 (seed keys) | +20 | 0 / +25 (test_no1_hermes: the keys written) | inside |
| `hermes-pin` | 0 | ~10 (seed: `updates.check: false`) | +10 | 0 / +200 (the contract test, a new `scripts/test_hermes_contract.py`) | inside; tests are not counted |
| `trifecta-split` | ~5 | ~40 | +35 | 0 / +60 (test_steward, test_no1_hermes) | inside |
| `crew-report-check` | 0 | ~45 | +45 | 0 / +60 (test_crew) | inside |
| `no1-hermes-api` | ~550 (`hermes_gateway.py` 201, the mirror and its state.db reads ~250, `hermes_box`/typing ~60, `H.last_turn` ~40) | ~250 (an API client, the stream into the mirror's same lines) | **-300** | ~-500 / +350 (test_harness_hermes's recordings of state.db and the gateway replaced by recordings of the API) | the only net deletion; a refactor's 0 does not apply (it changes behaviour: a new listener) |
| `sdlc-token-baseline` | 0 (then, if the result says so, ~5 agent files folded: no code lines) | ~60 (a reader of the transcripts' usage) | +60 | 0 / +40 | inside |

Total if all ship: about **-110 net production lines**, ~+260 net test
lines. Honest reading: this program is not a code diet. Its payoff is
quota (the brief's cache, Number One's budgets and background review, the
/sdlc multiplier) and risk (the trifecta, the upgrades).

## 5. The slice plan

Ranked by payoff over risk. Each is one `/sdlc` feature, its id the slug.
A kill criterion that names Hermes is proved on a scratch `HERMES_HOME`
under `~/.cache/lcars-scratch/<id>/` with a stand-in model before any of
ours is deleted or any live profile is touched; the live profile changes
only by the seed, at the captain's tick.

**1. `stable-brief`** - small, reversible, no Hermes. `eta_record_line`
leaves the system prompt (`brief()`, engineer.py:551) and is said with
the order instead (the seat's delivery already composes that text); a
test holds `brief(name, st)` byte-equal for two states that differ only in
`eta_done`. And the watchdog tells Number One once when a seated
engineer's turn passes a limit (60 minutes, a constant: the record says a
feature is 10-30). *Proof first:* from the transcripts, the first turn
after a seat resume today: its `cache_creation_input_tokens` against
`cache_read_input_tokens`, for the last 20 resumes; the slice is killed if
fewer than a quarter were cache writes of more than 50k. *Captain's
tick:* none (the brief's wording is engineering). Revert: one commit.

*Killed by its proof (2026-12-08).* The first main-thread answer after
each Claude Code restart of an engineer (a `bridge_status` line after the
conversation had answered; its `usage`), the last 20 on the box:

| resumed (UTC) | engineer | cache write | cache read | gap (min) |
|---|---|---|---|---|
| 12-02 22:03 | kim-c32 | 1,091 | 137,004 | 8 |
| 12-02 22:21 | mendez-c35 | 1,745 | 96,105 | 20 |
| 12-02 22:22 | kim-c32 | 1,557 | 142,602 | 17 |
| 12-02 22:29 | mendez-c35 | 1,656 | 102,111 | 8 |
| 12-02 22:37 | kim-c32 | 1,362 | 168,073 | 12 |
| 12-02 22:49 | mendez-c35 | 1,425 | 104,104 | 20 |
| 12-02 22:52 | kim-c32 | 1,019 | 191,438 | 3 |
| 12-02 22:56 | kim-c32 | 1,367 | 199,822 | 1 |
| 12-03 10:50 | kim-c32 | 1,855 | 151,007 | 15 |
| 12-03 11:06 | kim-c32 | 1,441 | 180,634 | 1 |
| 12-03 17:42 | kim-c32 | **174,798** | 7,724 | 395 |
| 12-03 18:02 | kim-c32 | 1,369 | 198,464 | 1 |
| 12-04 12:20 | data-lqj | **163,988** | 0 | 0 |
| 12-07 17:13 | obrien-c33 | 29,297 | 88,853 | 7 |
| 12-07 17:16 | kim-c32 | 29,244 | 126,310 | 2 |
| 12-07 17:30 | obrien-c33 | 1,351 | 123,458 | 15 |
| 12-07 17:31 | obrien-c33 | 354 | 127,650 | 1 |
| 12-07 17:47 | obrien-c33 | 1,792 | 133,173 | 5 |
| 12-07 21:37 | obrien-c33 | 141 | 197,970 | 1 |
| 12-08 09:00 | obrien-c33 | **191,366** | 7,724 | 683 |

3 of 20 wrote over 50k, under the quarter the slice needed. Two came
back after the cache's lifetime (Claude Code asks for 1 hour,
`promptCacheRequested`), so any prefix would have been cold. The third
(0 minutes, nothing read) looks like a restart onto another model, whose
cache is its own. Over all 511 restarts on record, 42 wrote over 50k and
3 of those were within the hour. A resume inside the hour reads its cache
whole, so the brief's record line costs nothing measurable. The brief
stays as it is. The turn-length warning was part of this slice and stops
with it; it came with slice 2 instead. (The measure's script is kept in
the research folder, not the repo.)

**2. `no1-hermes-budgets`** - config, through the seed. *Measure first*
(read-only, `agent.log` and state.db of the no1 profile): for a week,
Number One's turns begun by a lone `[crew]`/`[seat]`/watchdog note, the
auxiliary calls (`post_auxiliary_call`: background review, the curator,
titles, compression summaries) against main calls, and the approvals
guardian's calls (`approvals.mode` is "smart", an LLM, by default). Then
the seed writes `agent.max_turns` (a ceiling well above Number One's
longest turn seen), `run_budget_seconds`, and - only if the week shows
it costs - `background_review.enabled: false` or a longer nudge
interval. *Kill:* on a scratch home with a stand-in model, a run past
`max_turns` stops with the wrap-up and the turn-ended hook still fires
(our seat and rooms depend on it); if it does not, the key is not set.
*Captain's tick:* the numbers, and whether Number One keeps learning
skills on its own (question 2).

*Measured (2026-12-08)*, read only, from the no1 profile's `agent.log*`
(2026-11-12 to 12-08, box time) and state.db; the last full week:

| day | main calls | background review (runs) | compression | titles | approvals | turns: captain | lone note | several notes | other | longest (calls) | longest (min) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 12-01 | 372 | 145 (26) | 3 | 1 | 0 | 23 | 81 | 11 | 10 | 25 | 14.1 |
| 12-02 | 114 | 27 (8) | 0 | 0 | 1 | 2 | 21 | 3 | 3 | 24 | 2.7 |
| 12-03 | 40 | 16 (3) | 0 | 0 | 0 | 2 | 11 | 0 | 0 | 8 | 1.0 |
| 12-04 | 100 | 65 (8) | 0 | 2 | 0 | 11 | 20 | 2 | 1 | 11 | 1.4 |
| 12-05 | 11 | 0 (0) | 0 | 0 | 0 | 0 | 4 | 0 | 1 | 6 | 1.0 |
| 12-06 | 37 | 18 (2) | 0 | 0 | 0 | 0 | 8 | 0 | 2 | 9 | 3.5 |
| 12-07 | 84 | 30 (8) | 0 | 1 | 2 | 6 | 16 | 0 | 2 | 14 | 2.6 |

Main calls are the log's `API call #` lines less the background review's
own (its `calls=`); approvals are the guardian's (`Auxiliary approval`).
The curator ran four times, each "skipped (consolidation off)": no
calls. Who began a turn is from state.db's user rows (a lone `[crew]`,
`[seat]`, `[deploy ...]` or `[housekeeping]` note; "other" a `[job]`,
`[refresh]` or a background process's notice; "captain" the rest, his
`[captain]` ticks included); its length from the log's main turn ends.
Over the whole span: background review 1,053 calls to the main 3,596
(29%; the week 40%), over the captain's tenth, so **off**; 983 of 1,396
turns began with a lone note, 256 with the captain. 804 main turns: model
calls p50 3, p99 24, max 30; minutes p50 0.5, p99 11.9, max 57.8 (an
approval waited on). Hence `agent.max_turns` 90 and `run_budget_seconds`
7200 (hermes-harness.md, the seed's table).

*The kill, passed (2026-12-08)*: on a scratch `HERMES_HOME` with a
stand-in model on loopback that always calls a tool, `hermes chat -q`
with `agent.max_turns: 3` stopped at `max_iterations_reached(3/3)`, asked
for the summary with no more tools, gave the stand-in's wrap-up as the
reply, and `on_session_end` (our turn-ended hook's event) fired with that
`turn_exit_reason`. The gateway reads the same key
(`gateway/session_policy.py`), and the hook is fired from the turn's
finalizer every path shares. Hermes's `run_budget_seconds` stops nothing:
a notice at 80% and shorter stale timeouts after.

**3. `hermes-pin`** - risk, no behaviour. `updates.check: false` in the
profile through the seed; a contract test (`scripts/test_hermes_contract.py`,
skipped with no Hermes installed, so a stranger's checkout passes) that
runs against a Hermes at a path: the hook names and the payload keys we
read, the API server's routes and shapes, a session row's columns
(until slice 6 removes them), each a SKIP with no Hermes; and the drill
(section 3) written down in hermes-harness.md. *Kill:* the test passes on
0.22.6 in a scratch home and fails, named, on a doctored copy (a renamed
hook). *Captain's tick:* each upgrade stays his `hermes update`, after
the drill (question 5).

*Built (2026-12-08).* `updates.check` verified in 0.22.6
(`hermes_cli/source_check.py`: it stops the passive check and banner;
`hermes update --check` still asks) and written by the seed; the contract
test, 66 checks, static and one scratch turn; the drill in
hermes-harness.md, "The upgrade drill". *The kill, passed:* all pass on
0.22.6; a copy with `on_session_end` renamed fails three, each naming it.
The drill run for real: `hermes update --check` selects stable v0.23.6
(a6d60eda2aa6), and the contract passes on it (and on main's
`bd47a86d`), 42 s end to end. The API server's shapes are left to slice
6's own kill; the test holds its routes.

**4. `trifecta-split`** - security. *As built (the captain's tick of
12-08, the simplest version):* engineers lose `steward.py`, `no1.py` and
`crew_tool.py` altogether - `crew_settings` denies them by path and by
python3, the live checkout's and the worktree's (`journal_denies` in
engineer.py), and `steward_allow()` is Number One's alone; an engineer
that needs an entry read or fixed asks Number One in its Report, and its
brief says so in one sentence. The first draft's gate (steward.py passing
only ids the turn's order names) was not built. A guardrail against a
steered session, not a wall: a copy of the file, or a `cd`, is another
spelling. *Number One's half: dropped by source.* Hermes's delegation
never gives a child a toolset its parent lacks
(`tools/delegate_tool_toolsets.py:77-125`: a child's requested toolsets
are intersected with the parent's, 98-100, and the parent's
`disabled_toolsets` are copied to it, 112-121), so `hermes tools disable
web` on the main platforms would take `web_extract` from the researchers
too. The other route - Number One's pre_tool_call guard refusing page
reads in its own session and the terminal in a researcher's - is **not
now**: Hermes swallows a hook's exception in its dispatch (the guard
would not really fail closed), the payload carries only `session_id`
(a state.db read on every call), and a child's first call reaching the
hook is unproved. The feature's papers: docs/features/trifecta-split/.

**5. `crew-report-check`** - a deterministic verifier, no model. Before
`finish()` posts a scheduled role's report, every `#id` it cites is read
back (one read per id, as the crew login), and a role whose front matter says
`cites: required` gets a warning line when it cites none or a missing
one. *Kill:* over the last 60 days of crew reports (read through the crew
login, in a scratch run), fewer than 3 bad citations found: then the
check is not worth its lines and the slice stops at the measure.
*Captain's tick:* none.

*Killed by its proof (2026-12-08)*, measured by Number One (read only;
engineers no longer reach the journal since slice 4): 60 days of eight
crew report kinds, 252 reports, 1,837 `#id` citations. 37 pointed at an
entry that no longer resolves; on a sample, all but at most 2 were
entries deleted *after* the report cited them (a done appointment, a
closed task), which is not a bad citation. At most 2 real ones (a report
citing an id that never existed, one citing an entry deleted months
before), under the kill line of 3. Nothing built.

**6. `no1-hermes-api`** - *built 2026-12-08* (docs/features/no1-hermes-api/,
ADR 0008; hermes-harness.md, "Slice 6"): a say is a `/v1/runs` run with
the model and level on it, not `/chat/stream`; the mirror reads
`/messages`; the question is a run's `pending_controls`; the herdr tab
stays as the viewer. The cut-over is Number One's, by that section's
steps. The plan as written: the one real reuse, and the biggest risk, so
after 3 (its contract test is this slice's net). Number One's say, poll,
answer and model switch move from herdr typing, state.db reads,
`agent.log` and the gateway's private RPC to the API server's documented
routes: `POST /api/sessions/{id}/chat/stream` for a say (the stream
written into the same mirror lines, so the poll, the rooms and the page
are unchanged), `/v1/runs/{id}/approval` and the run's clarify for the
card of buttons, `POST /api/sessions/{id}/model` for the chip. The herdr
tab stays as a viewer (the TUI on the same session) or goes: the
captain's choice. *Kill:* on a scratch home with a stand-in model, through
the API alone: a session made and named, a say streamed while the TUI
shows it, an approval and a clarify answered, a compaction's new id
followed, the turn hooks firing as from the TUI, the session surviving a
gateway restart. Any one failing keeps today's path for that piece, and
its private code stays. *Captain's tick:* a new listener (loopback only,
port 8642, a bearer key in the profile's `.env`, which the guard already
keeps from Number One's tools) and the tab's fate (question 1). Not an
engineer route: `POST /engineer/number-one/answer` and the poll keep
their contracts; no deploy script changes.

**7. `sdlc-token-baseline`** - measure the multiplier, then decide. A
reader of an /sdlc run's transcripts (the orchestrator's and its
sidechains' `usage`) records tokens per phase beside the feature's
`.sdlc/features/<id>.json` (a file of its own, `growth.py` being the
captain's), then one small feature run twice, once through /sdlc and
once by one engineer with one fresh-context code-reviewer, both to the
same tests. *Kill:* if /sdlc's tokens are under 2x the single agent's
for the same result, nothing is trimmed. Else the proposal to the
captain: keep the critic, code-reviewer and visual-reviewer
(independence), fold the other seven into the orchestrator. *Captain's
tick:* the package is his order (question 6). **Decided 2026-12-08**:
measured at ~4x (section 7), trimmed on the captain's tick (#31147).

**Not proposed**, with why: the scheduled crew or the routines onto
Hermes cron (the 1.7x, no cost cap, the stranger); the engineers into
Hermes (the 1.7x, the tools); Hermes's kanban for the seat (it does not
ration cores; the journal is the state); Hermes's webhooks for crew notes
(our `/events` is already the push, and its dedup is memory-only); a
sandbox (bubblewrap) round the crew's shell (out of proportion for one
user on his own box, until a trifecta slice shows the deny lists are not
enough); OTel tracing; Hermes's filesystem checkpoints (git is ours).

## 6. Questions for the captain

Each with my recommendation first, so a tick answers it.

1. **Number One through Hermes's API server instead of typing into its
   TUI (slice 6)?** Recommend **yes, after slice 3**, the herdr tab kept
   as a viewer of the same session. Why: it removes the four private
   surfaces an upgrade breaks; the cost is one loopback listener with a
   key.
2. **Number One's self-improvement (background review after turns, the
   weekly curator)**: recommend **measure a week, then decide**; off if
   its auxiliary calls are over a tenth of the main ones. Why: it runs on
   the 1.7x quota and writes memory and skills nobody reviews.
3. **Break the trifecta (slice 4)**: recommend **yes, both halves**:
   engineers read the captain's entries only by an id the order names;
   Number One reads web pages only through its researchers. Why: a
   fetched page is the one way in we do not control, and both contexts
   today hold the journal and a way out.
4. **Turn ceilings warn, never stop (slices 1 and 2)?** Recommend
   **warn**, with Hermes's `max_turns` set high as the one hard stop for
   Number One. Why: a killed turn mid-edit costs more than a long one; a
   loop is rare and the watchdog already tells Number One.
5. **Pin Hermes, upgrades only after the drill (slice 3)?** Recommend
   **yes**. Why: ~450 commits a day and no changelog; the drill is ten
   minutes of an engineer's time per upgrade.
6. **Trim /sdlc's subagents if the baseline says so (slice 7)?**
   Recommend **measure first, then keep the three reviewers and fold the
   rest** if /sdlc costs over 2x a single engineer for the same result.
   Why: the research's one firm law is that splitting a sequential task
   across contexts multiplies tokens without adding a check; the
   reviewers are the check.
7. **The order of work**: recommend **1, 2, 3, 4, 5, 6, 7** as ranked,
   each its own /sdlc feature on Number One's order, 1 first because it
   is small, needs no Hermes and is reverted by one commit.

**The captain's ticks (2026-12-08, ask #30868, through Number One):
every question as recommended**, with one change to the last: the rank
order 1 to 7 stands, but **only slices 4 (`trifecta-split`) and 6
(`no1-hermes-api`) run through /sdlc**; 1, 2, 3, 5 and 7 are ordinary
orders. Both halves of the trifecta; ceilings warn and never stop, with
one high hard cap for Number One in Hermes; Hermes pinned, each upgrade
still his and only after the drill; background review measured a week
and turned off if over a tenth of the main calls; /sdlc measured first
and trimmed to the three reviewers if over 2x.

## 7. Slice 7 measure

`sdlc-token-baseline`, measured 2026-12-08 from the transcripts already
on the box. No code changed, no feature run again.

**Method.** Claude Code writes one JSONL per session
(`~/.claude/projects/<worktree>/<session>.jsonl`) and one per subagent
(`<session>/subagents/agent-*.jsonl`, its `agentType` in the
`.meta.json` beside it). Each API reply carries `usage`; a reply with
several content blocks is written as several lines repeating the same
`usage`, so replies are counted once by `message.id`. Phase = the
subagent's `agentType`; the session's own replies are the
orchestrator. Four counts are summed: input, cache read, cache write
(`cache_creation_input_tokens`) and output. Uncached input is a rounding
error (2k tokens a run), so the runs are compared on one weighted
figure, **W**, input-equivalent tokens at the API's list ratios: input
1, cache read 0.1, cache write 2 (the 1-hour cache), output 5. The
reader is `scripts/sdlc_tokens.py PROJECT_DIR SESSION_ID` (a table of
tokens and W per phase; first kept in the engineer's research notes,
committed after the trim's first run).

**The /sdlc runs** (one session each; later deploy or follow-up
sessions not counted, which flatters /sdlc a little). Six went through
QA; `trifecta-split` was cut short by its order (intake, critic, two
developers, one review) and is left out of the medians. One of
duo-edge-column's 13 subagent files is gone (reaped), so its figure is
a floor. main-page-content-first and duo-edge-column ran mostly on
Fable, the rest on Opus: tokens, not dollars.

| phase | runs | cache read | cache write | output | W | share | W per run |
|---|---|---|---|---|---|---|---|
| orchestrator | 7 | 97.5M | 2.82M | 379k | 17.3M | 16% | 2.5M |
| product-analyst | 17 | 18.3M | 1.46M | 264k | 6.1M | 6% | 0.9M |
| critic | 14 | 10.5M | 1.06M | 158k | 4.0M | 4% | 0.6M |
| architect | 9 | 69.4M | 1.75M | 513k | 13.0M | 12% | 1.9M |
| refactorer | 5 | 8.2M | 0.49M | 70k | 2.2M | 2% | 0.3M |
| developer | 49 | 178.4M | 6.50M | 1152k | 36.6M | 35% | 5.2M |
| bug-fixer | 7 | 28.0M | 0.99M | 187k | 5.7M | 5% | 0.8M |
| code-reviewer | 12 | 29.9M | 1.36M | 273k | 7.1M | 7% | 1.0M |
| qa-tester | 6 | 31.6M | 1.45M | 170k | 6.9M | 7% | 1.0M |
| demo-creator | 4 | 11.0M | 0.62M | 98k | 2.8M | 3% | 0.4M |
| visual-reviewer | 5 | 13.0M | 0.81M | 88k | 3.4M | 3% | 0.5M |
| **all 7 features** | | 495.7M | 19.36M | 3362k | 105.1M | | |

("runs" counts subagent launches; input, ~10k in all, is left out.)

Per feature, W: no1-hermes-api 23.3M, entry-time-nudge 22.2M,
main-page-content-first 14.7M, no1-questions-in-chat 14.2M,
duo-side-controls 14.1M, duo-edge-column 12.9M (trifecta-split 3.6M,
partial). **Median of the six full runs: 14.5M** (64.6M cache read,
3.1M cache write, 457k output).

**One engineer, no /sdlc.** Thirteen sessions that each built one
feature with one changelog fragment, by four engineers between 8 Nov and
30 Nov, 105 to 781 changed code lines (docs, tests and the manual left
out): type-to-receptionist, receptionist-routine-draft,
deck-crew-one-draw, receptionist-console-r1, receptionist-every-order,
crew-view, duo-tablet, duo-ladder, template-each, qa-nightly-memory,
routines-judge, feed-youtube-handle, mcp-door-own-node. W from 1.0M to
6.0M, **median 3.4M** (21.0M cache read, 0.31M cache write, 87k
output). A session may hold a question or a small fix besides its
feature, which flatters the single engineer a little less than the
deploys flatter /sdlc.

**The ratio.**

| comparison | /sdlc | one engineer | ratio |
|---|---|---|---|
| W per feature, medians | 14.5M | 3.4M | **4.2x** |
| W per changed code line, medians | 52k | 12k | 4.2x |
| a matched pair: duo-edge-column (239 lines) vs duo-ladder (231) | 12.9M | 3.5M | 3.7x |
| raw tokens (four counts summed, unweighted), medians | 68.2M | 21.4M | 3.2x |
| one engineer plus one fresh code-reviewer (+1.0M) | 14.5M | 4.4M | 3.3x |

Every way of counting is over the 2x line. The cost is not the
reviewers: they are 14% (critic, code-reviewer, visual-reviewer). It is
the sequential phases re-reading the same files in fresh contexts:
developers alone are 35% (seven a run, each a cold start of about 60k
cached tokens before its first edit), the architect 12%, the product
analyst 6%.

**Recommendation: trim.** Keep the critic, the code-reviewer and the
visual-reviewer as subagents; fold the product-analyst, architect,
refactorer, developer, bug-fixer, qa-tester and demo-creator into the
orchestrator's own context (their instructions as the skill's steps).
Expected: about one engineer's build plus the three reviewers, ~3.4M +
2.1M = ~5.5M a feature, against 14.5M today: roughly 60% fewer, an
estimate from these medians, not a measured run. What /sdlc gives that
the single engineer does not (the spec, the critic's GO, the design,
the growth record, QA's own pass) stays as steps; only the cold contexts
go. The captain's to decide (question 6).

**Decided and trimmed (2026-12-08).** The captain ticked A on #31147:
trim, amended to keep QA apart (the captain's concern: QA not biased by
the builder's thinking). Done the same day: six building subagents'
files deleted (product-analyst, architect, refactorer, developer,
bug-fixer, demo-creator) and their work written into
`.claude/skills/sdlc/SKILL.md` as the orchestrator's own steps (with
"Refactoring" and "Fixing a bug", which `/refactor-pass` and `/bug` now
use too); the critic, the code-reviewer, the qa-tester and the
visual-reviewer kept, each briefed with the spec and the diff, never the
orchestrator's reasoning; the spec, the critic's GO, the design, H1-H3,
the growth record and QA's pass kept; no gate file
touched (sdlc-agents.md, "Trim"). **Next:** the first /sdlc run after the
trim is measured the same way (the reader in the engineer's research
notes, one session plus its three reviewers' sidechains) and set beside
the 14.5M median and a ~6.5M forecast (the 5.5M above plus QA's ~1M).
Watch with it: the orchestrator's context, which now carries the build
(`/compact` between phases, as SKILL.md says), and that the checkers'
briefs hold only paths.

**Run 1 after the trim** (`oq-snooze-any-date`, 2026-12-08, read by
`scripts/sdlc_tokens.py` at the run's end): W 6.14M, at the ~6.5M
forecast and 42% of the 14.5M median. The orchestrator is 62% of W
(3.82M), QA 16% (0.96M), the code-reviewer 11%, the visual-reviewer
7%, the critic 4%.

## Flags

- **No engineer route changes** in any slice; `POST
  /engineer/number-one/answer` and the poll keep their contracts.
- **No deploy script changes.** Slice 3's drill is a procedure and a
  test, not a deploy step.
- **No schema change, no migration**: every record is an entry or a file
  the scripts already keep.
- The live profile changes only by `no1_hermes_seed.py`, at the
  captain's tick (slices 2, 3, 4, 6).
