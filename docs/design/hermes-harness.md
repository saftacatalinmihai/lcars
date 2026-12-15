# Number One in the Hermes harness

The captain's order of 2026-11-03: Number One runs inside the Hermes agent
harness (NousResearch's, 0.22.6 on the box), on Claude through the
subscription. The design is Number One's report "Number One in the Hermes
harness: the design"; the captain's answers: (A) the official subscription
plugin as the backend, Fable with Opus as the fallback; (B) Telegram first;
(C) a second Hermes profile, run a day beside the live Number One before
any switch; (D) the memory files as full as they can be from the start.
This note is what is built. Slice 1: the profile, the backend, the seed,
the guard. Slice 2: engineer.py's `hermes` harness, the dashboard, the
gateway, Telegram prepared (below). The captain's decision of the same
day: full Hermes at the subscription's ~1.7x rate (the plugin runs
`claude -p` per model request), no bridge.

## The profile

`hermes -p no1`, its home `~/.hermes/profiles/no1` (made with `hermes
profile create no1 --no-alias`, no clone: the captain's default profile,
its config and its `.env` are not read or touched). Its config, written by
the seed through `hermes -p no1 config set`:

| key | value | why |
|---|---|---|
| `model.provider` | `claude-subscription-directsdk-experimental` | the official plugin `claude-subscription-directsdk` (`hermes -p no1 plugins install claude-subscription-directsdk`): turns on the subscription through the Claude Code CLI |
| `model.default` | `fable` | |
| `fallback_providers` | `[{provider: <same>, model: opus}]` | a 429 (usage out) falls to Opus for the turn; `hermes -p no1 fallback list` shows the chain |
| `terminal.cwd` | `~/lcars-eng/number-one` | Number One's worktree, as in Claude Code |
| `agent.reasoning_effort` | `xhigh` | the effort Claude Code ran Number One at; the TUI refuses `--reasoning`, so the profile is the only place for it |
| `memory.memory_char_limit`, `user_char_limit` | 8000, 3000 | the captain wants the files full (Hermes's defaults are 2200 and 1375) |
| `mcp_servers.fff` | engineer.py's `mcp_config()` entry, less `type` | Hermes takes the same stdio shape (command, args, env) |
| `hooks.pre_tool_call` | the guard, `fail_closed: true` | below |
| `hooks_auto_accept` | `true` | an unapproved shell hook is skipped, not run: the guard must run in the gateway and the dashboard too, where no TTY approves it. `hermes hooks doctor` still says "not allowlisted"; it reads only the allowlist, the runtime takes the config's opt-in (`agent/shell_hooks.py`, `_resolve_effective_accept`) |
| `agent.max_turns` | 90 | the one hard stop (hermes-reuse.md, slice 2): three times the longest turn on record (30 model calls, 2026-11-12 to 12-08). Past it Hermes asks for a wrap-up with no tools, and `on_session_end` still fires (proved on a scratch home) |
| `agent.run_budget_seconds` | 7200 | a warning, never a stop: a wrap-up notice at 80%, and a hung stream's stale timeout down to 60 s past it. Twice the longest turn (58 min, an approval waited on) |
| `auxiliary.background_review.enabled` | `false` | the self-improvement fork after turns: 29% of the main calls on the same quota (the captain's line was a tenth); `/refine` runs it by hand |
| `updates.check` | `false` | Hermes pinned (hermes-reuse.md, slice 3): no passive check or banner; an upgrade is the captain's own `hermes update`, after the drill below |

And `code_execution` and `computer_use` off for `cli`, `telegram` and
`api_server` (`hermes -p no1 tools disable`): both run code the terminal's
guard never sees. The API server's lines and key: slice 6, below.

## The files

`scripts/no1_hermes_seed.py` writes, every run the same from the same
inputs:

- `SOUL.md`: engineer.py's `brief_no1()`, the one brief both harnesses
  read, its `no1.py` command bullets moved out to the skill, then a
  paragraph "In the Hermes harness" (the tool names here, the guard, the
  skills) and, until the switch, "Shadow running".
- `memories/USER.md`: the captain - the owner's name and zone from
  `LCARS_OWNER` and `LCARS_TZ`, how orders come, what is the captain's
  alone, what the captain judges by.
- `memories/MEMORY.md`: the master page 17798 first, no1.py, the rooms,
  the deny list, the deploy rule and its escalations, the classified
  check, the review routine, the standing rules of the Claude Code Number
  One's memory (each file's description), the live version, then every
  project still moving from the master page with its page, and the live
  and dropped ones by name, to 92% of the limit: the rest is Number One's
  own to write. `memories/.seed.json` remembers what the seed wrote, so a
  re-seed replaces its own entries and keeps the ones Number One added;
  an entry of the seed's families (`Rule (`, `Live version:`, `Project`,
  `Live or dropped`, or opening as one of today's seeded entries does) is
  the seed's whatever its old text. Since 2026-12-08 (the captain's
  order) an own entry is **never dropped**: the projects give way to it,
  and when the seed's required entries and the own ones still exceed a
  file's limit, that file is not written, the seed names the chars over
  and every own entry on stderr and exits 1, the dry run alike. Each file
  is copied to `memories/.seed-backups/<name>.<UTC stamp>` before a
  rewrite, the last 5 kept. `USER.md` opens with the captain's standing
  orders (`STANDING_ORDERS` in the seed), seeded every time.
- `skills/number-one/number-one-ops`: the review checklist, the deploy and
  escalation rules, the handover and refresh; `references/` no1.py's usage
  verbatim, the brief's command bullets, the memory files, the master page
  and the latest Handover as read, CLAUDE.local.md.
- `skills/number-one/lcars-crew`: the engineers, the seat, the job line,
  rooms, refresh; `references/` the design notes (job-queue, rooms,
  context-refresh, crew-harnesses).
- `skills/claude-code-imports/lcars`: the default profile's imported
  `lcars` skill, copied.
- `hooks/no1-guard.py` and `hooks/no1-guard.json`: the guard and its rules.

It reads the journal only through `no1.py` (Number One's login): the
master page and the latest Handover entry.

## The guard

A `pre_tool_call` shell hook on `terminal|process|read_file|write_file|patch|search_files`:
`scripts/no1_hermes_guard.py`, copied into the profile beside its rules.
The rules are engineer.py's `no1_denies()` - the deny list of the Claude
Code Number One's permissions, one list for both - plus Hermes's own
needles: its `.env` and `auth.json`, the journal's files by name, and the
commands that run another (`xargs`, `eval`, `sh -c`), which Claude Code's
allow list kept from running at all and Hermes's terminal does not. The
rule syntax is Claude Code's, read as it reads it: `Bash(x:*)` a prefix
(after any `VAR=` or `sudo`), `Bash(pat)` a glob over the whole command
and over each of its parts (`;`, `&&`, `|`, `$(...)`); `Edit` and `Read`
path globs for the file tools. A refusal is `{"decision": "block",
"reason": <the rule>}` and exit 2 (Hermes blocks on exit 2; exit 1 alone
would not); `fail_closed` blocks when the guard cannot run (its rules
missing, a crash, a timeout). Each refusal is a line in
`hooks/no1-guard.log`.

The shadow rule, while the profile runs beside the live Number One:
`no1.py`'s reads only (crew list, poll, diff, deploy-status, etas, logs,
asks, the rooms' reads, ask, `journal` list/get/kinds/stats/tags, `api`
GET/HEAD) and engineer.py's reads; an order, a log, a deploy, a sync or a
retitle from the shadow would act beside the one on watch.

A guardrail, not a sandbox: Hermes's terminal has no allow list, so an
interpreter can still name a path in another spelling. Hermes's own
approvals (`approvals.mode`) are left at the default.

## Re-seeding

    scripts/no1_hermes_seed.py              # the files, the config, the toolsets
    scripts/no1_hermes_seed.py --no-config  # the files only
    scripts/no1_hermes_seed.py --dry-run    # what it would write
    scripts/no1_hermes_seed.py --live       # at the switch: no shadow note, no shadow rule

Run it after a change to the brief, `no1_denies()`, the memory files or
the master page's projects; a running Hermes session reads SOUL.md and
the memory at its start (a new session, or `/new`, picks them up). Test:
`python3 scripts/test_no1_hermes.py` (~5s): the guard on the deny list and
the shadow rule as Hermes runs it, the seed on a scratch home with a
stand-in no1.py, a re-seed keeping Number One's own memory entries (never
dropped; a file over its limit unwritten, exit 1; the backups; the standing
orders; an older seed's entries replaced).

## The upgrade drill

Hermes is pinned (hermes-reuse.md, slice 3; the captain's tick on its
question 5): `updates.check: false` in the profile, and each upgrade is
the captain's own `hermes update`, only after this drill passes on the
version it would install. About ten minutes, nothing live touched until
step 6. An engineer (or Number One) runs steps 1 to 5; the captain runs
step 6.

`scripts/test_hermes_contract.py` holds what of Hermes we lean on, each
check one line naming it: the hook names and the payload keys our hooks
read, the shell hooks' payload and block shapes, the update key,
`max_turns`, the `on_stream_delta` plugin hook and the API server's routes
the client uses (static, from the tree's source); then, on a scratch
`HERMES_HOME` under `~/.cache/lcars-scratch/hermes-pin/` with a stand-in
model on loopback, one `chat -q` turn (the hooks' real payloads, every SQL
statement left in `harness_hermes.py` - the streamed reply's and the
researchers' - prepared against the state.db it makes) and `hermes
gateway run` with the API server on a free loopback port and a key of the
test's own (slice 6's lines a-n: a session made, a say and its queue, the
mirror's rows, an approval and a clarify, a restart and a crash, the key
kept from the terminal, the platform's tools, a compaction's copies).
Every process on the scratch home is stopped by its `HERMES_HOME` and the
home deleted. No Hermes at the path is a SKIP; `--static` skips the live
part. ~80 s and a gateway (~450 MB): **run it as a job**, `engineer.py
job <name> -- python3 scripts/test_hermes_contract.py`.

1. **What would install.** `hermes update --check` (read only): the
   channel (stable) and the release it selects, e.g. `stable v0.23.6
   (a6d60eda2aa6)`. That tag is the candidate. `hermes update` takes no
   commit: it installs the channel's latest, so step 6 says it again.
2. **The candidate beside the live one**, its own tree and Python
   environment (`N=~/.cache/lcars-scratch/hermes-next`, and `PY` the
   live launcher's Python, the path after `exec` in
   `~/.hermes/hermes-agent/.hermes/bin/hermes`):

       rm -rf $N
       git clone -q --depth 1 --branch v0.23.6 https://github.com/NousResearch/hermes-agent.git $N
       cd $N && uv venv -q --python $PY --system-site-packages .venv \
         && VIRTUAL_ENV=$N/.venv uv pip install -q -e .

   (~15 s with uv's cache warm, ~2 min cold: a release can add a
   dependency, as main's `ruamel` did on 12-08.)
3. **Its launcher**: the live one with its root and Python swapped, so
   nothing of it points at the live install:

       mkdir -p $N/.hermes/bin
       sed -e "s#$HOME/.hermes/hermes-agent#$N#g" -e "1,3s#$PY#$N/.venv/bin/python3#" \
         ~/.hermes/hermes-agent/.hermes/bin/hermes > $N/.hermes/bin/hermes
       chmod +x $N/.hermes/bin/hermes
       grep -c "$HOME/.hermes/hermes-agent" $N/.hermes/bin/hermes   # 0

4. **The contract on it**, with the tag in the report, as a job:
   `scripts/engineer.py job <name> -- python3
   scripts/test_hermes_contract.py --hermes $N`. Every FAIL names a
   surface that moved. Any one stops the upgrade: an engineer follows it
   into our scripts (harness_hermes.py, the seed, the hooks), changes the
   contract test in the same commit, deploys, and runs the drill again.
5. **All passed**: tell the captain the tag and the commit, and that the
   drill passed. Then `rm -rf $N`.
6. **The captain's `hermes update`** (on his word, by his hand; it stops
   and restarts the gateways itself, `hermes update --plan` says how).
   Right after it: `git -C ~/.hermes/hermes-agent describe --tags` must
   be the tag the drill tested (a newer release published in between
   means steps 1 to 5 again), then the contract on the live install (a
   job, as in step 4, without `--hermes`), and
   `hermes -p no1 doctor`. Going back if it fails: Hermes has no rollback
   command. Its pre-update snapshot (`updates.pre_update_backup: quick`)
   keeps the profile's state, and the code is `git -C
   ~/.hermes/hermes-agent checkout <the old tag>` followed by the
   dependencies' reinstall. That is the captain's too.

Proved on 2026-12-08: the test passes on 0.22.6 (the live install) and
on v0.23.6 and main's `bd47a86d` as candidates by steps 2 to 4, and fails
by name on a doctored copy of 0.22.6 with `on_session_end` renamed (three
lines: the name, its firing, its payload).

## Slice 2: the harness in engineer.py

`scripts/harness_hermes.py` (Hermes's facts, pure functions and the
mirror) and engineer.py's `hermes` branches, for Number One alone
(`harnesses_for`: Number One claude or hermes, the crew claude or agy).
The switch is the captain's: `engineer.py start number-one --harness
hermes` (the Claude Code conversation kept in `past`), after the day of
shadow running and `no1_hermes_seed.py --live`; `--harness claude` back.

| what | how |
|---|---|
| start | a session the API made (slice 6), the herdr tab `herdr agent start --kind hermes -- -p no1 chat --tui --resume <id>` attached to it (no `--reasoning`: hermes 0.22.6's TUI refuses it and starts nothing; a typed line runs at the profile's level). A profile with no SOUL.md is refused: seed it first |
| say | one run through the API (slice 6); nothing typed into the TUI |
| poll, the console's chat | `transcript(sid)` of a Hermes id (no uuid) is a mirror, `STATE/hermes/h<hash>-<sid>.jsonl`: each new active row the API gives, in id order, as Claude Code's line (`H.sync`); it only grows, so the poll's byte offsets, the keys, the rooms and the pages work unchanged. Tool calls are named as Claude Code's (`terminal` is Bash; `tool_call` shows the tool it runs, an MCP server's too) |
| turn's end | the profile's hooks (the seed writes them): `pre_llm_call` is turn-began, `on_session_end` with a turn id is turn-ended, its last words the mirror's (waited for up to 5 s), all through `engineer.py hermes-hook number-one <event>` into `cmd_hook`. Hermes has no `agent_end`; `on_session_end` fires at each turn's finalization. The hook prints nothing: `pre_llm_call`'s stdout would be joined into the message |
| whose session | only the recorded session's hooks are taken: another session's (the gateway's Telegram chats, the dashboard's, a subagent's), or any while Number One's harness is Claude Code's (the shadow day), does nothing. An API session compacts in place, its id kept |
| refresh | as Claude Code's (asked of itself: at its turn's end, below): the handover note, then the turn's end runs refresh-go, whose clear is `hermes_clear`: a new named session (`number-one-<UTC date-time>`) started in place of the old, which stays in the profile, searchable |
| list, poll | `harness: hermes`, the model asked and the one that answered (the hook's `model` each turn, else the session's: a fallback turn on Opus shows) |
| model, effort | `model` takes the plugin's names (fable, opus, sonnet, haiku), `effort` Hermes's levels (none..max); recorded, and carried by the next say (slice 6), never a restart |
| a bare relaunch | herdr's restore would start `hermes` with no profile (the default one, unguarded): `launched_bare` sees a Hermes command line without `--resume` and the profile, and refresh restarts it first. The launcher runs `python3 -I -c <bootstrap> ARGS` (`is_hermes`) |

### The context gauge

Hermes keeps no usage per message (state.db's `messages.token_count` is
NULL; the `sessions` row holds lifetime totals), so the mirror carries none and
`context_tokens` of it is 0. The number comes from Hermes's
`post_api_request` hook instead, which fires after every model call of
the main loop (auxiliary calls, the titles and the compression summary,
fire `post_auxiliary_call` and are not counted). Its `extra.usage` is
`normalize_usage`'s buckets plus `prompt_tokens`, which is
`input + cache_read + cache_write` (agent/usage_pricing.py,
`CanonicalUsage.prompt_tokens`; for Anthropic's shape `input_tokens` is
the uncached part, for the chat shapes the cache is subtracted back out):
the prompt as the model saw it, the sum Claude Code's gauge takes.

- `scripts/no1_hermes_ctx.py STATE`, the profile's
  `hooks.post_api_request` (the seed writes it, `H.hooks(..., ctx=)`):
  a script of its own, the stdlib and harness_hermes only, ~35 ms a call,
  not engineer.py's start. When `prompt_tokens > 0` and the session id is
  Hermes's it writes `{prompt_tokens, model, at}` atomically to
  `STATE/hermes/h<hash>-<sid>.ctx.json`, beside the mirror; it prints
  nothing and exits 0 whatever happens. The gateway's and the dashboard's
  sessions write their own files, never read.
- `H.context_tokens(sid, STATE)` reads it (0 when none or broken), and
  `ctx_of(st)` takes it for `harness: hermes`: `crew list`, the poll, the
  console's chat and `lcars_engineer_ctx_tokens` show it.
- An API session compacts in place (its id kept): the next call's size
  is the gauge's after the cut. A session id a compaction rotated (a TUI
  session's, before slice 6) started at 0 until its own first call.
- The handover mark (`ctx_crossing`) is said to Number One about an
  engineer's turn. Its own is the captain's alone (2026-11-05: only the
  captain triggers Number One's handover): no `[ctx]` note reaches Number
  One. The 200k one of 2026-11-03 (`no1_ctx_nudge`) is gone, under either
  harness.
- **The gauge's cue** (`no1_gauge`, the captain's 2026-11-04): Hermes
  compresses the session at the profile's compression point
  (`H.compression_point`: `compression.threshold_tokens`, 300k, else
  `compression.threshold` times the model's window), so Number One's share
  is of that, not of 200k. One fresh start is due after 2 compressions
  since the last one, or 24 h: `post_compaction` counts them
  (`compressions`), and a new session (a start's, a clear's) sets the
  count to 0 and `fresh_at` to its time. The poll and `crew list` carry
  `ctx_mark`, `ctx_compressed`, `ctx_since` and `ctx_due` (why, or "");
  the console's gauge shows "52% · ctx 1× 9h", and amber "handover due"
  when `ctx_due` is set, its tap the captain's refresh. Number One under
  Claude Code, and every engineer, keep the 200k mark.
- **Number One's refresh of itself**: `no1.py crew refresh number-one`
  (once "that is you"; every other crew verb on itself still is) calls
  `engineer.py refresh-own`, which only records `refresh_own: {at}`: the
  call is a tool of a turn under way, and a `[refresh]` typed into it
  would be read by the turn that asked. That turn's end (the hook above)
  spawns `refresh-own-go`, which waits up to two minutes for it to be
  idle and then asks exactly the captain's refresh (`cmd_refresh`, the
  line reading "You asked to refresh your context"): the `[refresh]`
  typed in, the Handover, the clear at that turn's end. Still busy then
  (a note typed in at once), the record stays for the next turn's end; a
  record no turn's end takes lapses after 12 hours. Every step is a line
  in `logs/refresh.log`.
- A running TUI's hooks are the gateway's (`hermes -p no1 gateway run`
  runs the agent): its reconcile tick re-registers hooks when config.yaml
  or the allowlist changes (`_resync_changed_hook_consent`), and a session
  open re-syncs too (`refresh_profile_hooks`), so a seed picks up without
  a restart.

### The model and the level (11-05; superseded by slice 6)

Slice 2 committed the model on the running session through the gateway
and typed the level into the TUI; slice 6 carries both on each say
("The model per say", below). What was learned still holds:

- **Who answers is another matter.** A turn starts on the pick, and an
  upstream refusal moves it to `fallback_providers` for the rest of the
  turn: on 11-05 the account's Fable limit answered each first call 429
  ("You've reached your Fable limit"), so the `claude -p` runs a few
  seconds into a turn were Opus while the pick held. Neither a run's argv
  (the refused call has the pick's) nor the session row (it carries the
  fallback's name with nothing saying it is one) says who answered; the
  hooks do (`on_session_end`'s model, `api_request_error`'s words).
- `model.default` in config.yaml, which a line typed in the tab follows,
  is the seed's `fable` (put back 11-05; it had read claude-opus-5-5[1m]
  since that morning's 06:24, by a hand unknown).

### Questions as data (11-28; on the API since slice 6)

When Number One stops on a question (Hermes's `clarify` tool, or a
command waiting for approval), the console's chat shows it as a card of
buttons read from data, and the answer goes back tied to that question's
ids. No key goes to the pane for it (docs/features/no1-questions-in-chat/).
Since slice 6 the data is a run's `pending_controls` and the answer its
documented route (the client's `run_ask` and `answer`, below); the first
build read the gateway's private RPC.

**The pieces.** The poll, for Number One in Hermes alone and while herdr
shows it working or blocked, carries `ask`: an approval (`once`,
`session`, `deny` of those offered, `CHOICES`) or a clarify's one open
question (`rec` when Hermes marked the first choice "(Recommended)").
`engineer.py answer number-one` takes the page's JSON on stdin, checked
before any request: a kind not clarify or approval, an id of the wrong
shape, a choice not in `CHOICES` ("always" refused by name: the captain's
H1, a standing permission is given at the terminal) is exit 2; a question
already settled exit 3 ("already answered"); any other failure 1; behind
`POST /engineer/number-one/answer` (400, 409, 500). The page: `engAskNow`,
`engAskHtml`, `engAskPress` and `engAskSend` beside `engCard`; `engAnswer`
one door for a tap, "answer {*}" and "send the answer".

**The fallback.** No `ask` (an engineer in Claude Code, a folder-trust
question, the API down, a shape the client does not know after an
upgrade) is the screen's card as before, with a box's border characters
taken off each line first (`engUnbox`), so a boxed prompt's numbered
lines are chips, and no "Always allow" chip. An upgrade that moves the
routes loses the card of buttons, never the question.

Tests: `test_harness_hermes.py`'s `Ask`, `Answer` and `PollAsk` on
`scripts/testdata/hermes/api-run-*.json`, `test/code.py`'s
`answer_checks`, `tests.js` on `lcars-ui/test/hermes_asks.json`.

## Slice 2: the services

`scripts/no1_hermes_services.py` (`dashboard`, `gateway`, `status`,
`--dry-run`):

- **The dashboard**: the user unit `lcars-no1-dashboard.service`, `hermes
  -p no1 dashboard --isolated --host <the tailnet address> --port 9120`.
  Never 0.0.0.0 (the VPS has a public address); a non-loopback bind engages
  Hermes's auth gate, answered by the bundled username/password provider
  from `HERMES_DASHBOARD_BASIC_AUTH_*` in the profile's `dashboard.env`
  (0600: the user `captain`, a scrypt hash, the signing secret). The first
  run makes a random password and leaves it for the captain in
  `dashboard.password.env` (0600), never printed. The guard's `.env`
  rule keeps both from Number One's tools. Reached at
  `http://<tailnet address>:9120/` (Hermes checks the Host header against
  the bind, so by the address, not the MagicDNS name).
- **The gateway**: Hermes 0.22 serves every profile from one host gateway
  (the captain's `hermes-gateway.service`, which served `no1` too).
  Number One's runs apart - `gateway.standalone: true` in the profile, and
  `hermes -p no1 gateway install --force`, the unit
  `hermes-gateway-no1.service` - so its guard and hooks are surely this
  profile's, and the captain's process carries no bot of Number One's.
  Hermes calls `standalone` a temporary compatibility setting; when it
  goes, `hermes gateway migrate --multiplex` folds it back, and the guard
  must then be checked under the multiplexer.
- **Telegram**, the captain's: the dashboard's Messaging, Telegram,
  "Create with QR" makes the bot, allows only the captain's id and writes
  `TELEGRAM_BOT_TOKEN` and `TELEGRAM_ALLOWED_USERS` into the profile's
  `.env`; or by hand (@BotFather's token, the id from @userinfobot), then
  `systemctl --user restart hermes-gateway-no1`. Each Telegram chat is a
  session of its own, guarded, sharing the memory and the skills; its
  turns are not the herdr tab's and reach no room.

Tests: `python3 scripts/test_harness_hermes.py` (~6s; a stand-in API, a scratch state.db).

## Slice 4: the researchers

Number One's `delegate_task` subagents (the captain, 11-04: "make it so I
can view their work in this chat app somehow"), shown in its chat,
read-only. No new route: the poll (`GET /engineer/number-one`) carries
them.

- **Where they are.** A call's tool row answers `{"delegation_id",
  "goals", ...}`. Each child is a session of its own in state.db (source
  `subagent`, `parent_session_id` the caller's, its first user row the
  goal); Hermes also writes `cache/delegation/live/<id>[-<n>]/`, a
  `manifest.json` and a `task-N.log` per child. The manifest's statuses
  change only when the whole batch is in (`update_manifest_statuses`,
  0.22.6), so a child's own state is its session's end, and the manifest
  says which ended badly (failed, interrupted). The logs clip results and
  briefs; the session's rows are whole and read as the chat already reads
  Number One's (the mirror), so a transcript is the child's session.
- **`H.delegations(sid)`**: the delegations a session sent, each `{id, at,
  nth, model, state, tasks: [{i, goal, state, sid, start, end, model,
  file}]}`, `file` the last path the child wrote (`write_file`, `patch`).
  The poll answers them as `delegs` for the session it reads (the current
  one or an earlier one), and `deleg_mark` gives the call's chip
  (`tool_line`'s "Agent") its delegation, `d`, by the calling row's time
  and the call's place in it, so mirrors written before this are marked too.
- **Kept.** Hermes prunes the folders after 7 days
  (`LIVE_RETENTION_DAYS`) and may prune sessions: each delegation is a
  record in `<state>/hermes/deleg/<id>.json`, rewritten while it runs; a
  settled one is read from it alone, and with state.db gone the records
  stand in. A child's transcript is mirrored like any Hermes session.
- **Read.** `?past=<child's session>` is accepted when a record names it
  (`H.researcher`), and answers `researcher` (its task, the delegation)
  instead of rooms and cards. The page (`engDelegHtml`, `engResearcher`)
  draws a card at the chip, "Researchers (N)" running or done, a row per
  child (its goal, state, time, model, file; a 44px button), and a tap
  opens that child in the thread as an earlier conversation is opened
  (the box off, Number One's brief as its notice), polled while it runs.
  "Show the researchers" goes to the newest card.

Tests: `test_harness_hermes.py`'s `Researchers` and `tests.js`'s "his
researchers".

## Slice 6: through the API server

Number One's say, poll, question and answer go through the profile
gateway's documented API server, not the TUI's keys, state.db's
conversation, agent.log or the gateway's private RPC
(docs/features/no1-hermes-api/, ADR 0008; hermes-reuse.md, slice 6). The
herdr tab stays, as the captain's viewer: the TUI attached to the same
session. Built on Hermes 0.22.6; what the code leans on is
`test_hermes_contract.py`'s, line by line.

**The client** (`scripts/harness_hermes.py`, its "API server" block;
engineer.py calls it only for Number One in the `hermes` harness):

| piece | what it does |
|---|---|
| `api` | a bearer request to `127.0.0.1:<API_SERVER_PORT>` (8642), never through a proxy; `Down` for no key, no connection, a 401, a 5xx or an answer that is not JSON, its words never holding the key |
| `new_session` | `POST /api/sessions` titled `number-one-<UTC date-time>` (`next_title`; a title taken, a 400 `invalid_title`, tries `-2`, `-3`); the 201's `source` must be `api_server` |
| `say` | one `POST /v1/runs` `{input, session_id, model, model_options: {reasoning_effort}}` under an `Idempotency-Key` (an inbox note's `slip-<row id>`, a direct say a fresh uuid; Hermes keeps a key 24 h): a say sent twice is one run. One retry on a dropped connection, under the same key. A 409 is a session the API did not make. Hermes queues a say behind a running turn |
| `sync` | the mirror from `GET /api/sessions/<id>/messages`' active rows, above the last id taken, a hidden row skipped; after a compaction (the row at the kept id no longer active) a row whose `copy_key` matches one of the last 200 taken is its copy, skipped |
| `run_ask`, `answer` | the newest kept run waiting on a question (`asking_run`, at most 5 read) as the poll's `ask` (an approval; a clarify one question at a time, as Hermes opens them), and the page's answer posted to `.../approval` or `.../clarify` with the control's generation; "always" refused before any request |
| `settle_lost` | a crash leaves the running run `unknown` and Hermes holds the session's queue behind it: resolved by `POST .../resolve-unknown`, as Hermes's own Discard, at the flusher's head and in the watchdog; a settled run or a 404 dropped from the record; nothing is ever said again |

**The files**, beside the mirrors in engineer.py's state directory:
`hermes/h<hash>-<sid>.jsonl` (the mirror, Claude Code's lines),
`.pos` (`{id, keys}`: the last row id taken and the `copy_key`s of the
last 200; a bare number, a mirror begun on state.db, is that id),
`.runs.json` (the 20 newest runs said, `{run, key, at}`: never the
bearer, never the text), `.lock` (one writer), `.ctx.json` (the gauge).
Number One's engineer state: `session` and `hermes_api` (the id the API
made; a say goes only to it), `hermes_title`, `fresh_at`, `compressions`,
`model_seen`, `model_tried`, `model_why`, `model_told`.

**The hooks** (`H.EVENTS`, written by the seed; engineer.py takes only
the recorded session's, so the gateway's other chats and a subagent change
nothing): `pre_llm_call` is turn-began and clears `model_why`;
`on_session_end` with a turn id is turn-ended (its last words the
mirror's, waited for up to 5 s) and records `model_seen`, the model that
answered; `api_request_error` records `model_tried` and `model_why` (a
429's words); `post_compaction` adds one to `compressions` (an API session
compacts in place, its id kept). `post_api_request` stays the gauge's
(`no1_hermes_ctx.py`).

**The key and its control.** `API_SERVER_KEY`, 48 hex characters, is
written by the seed into the profile's `.env` (0600) beside
`API_SERVER_ENABLED=true`, `API_SERVER_HOST=127.0.0.1` and
`API_SERVER_PORT=8642`; a key already there is kept, and the seed says
"kept" or "new", never the value. `H.api_key` reads it in engineer.py's
own process: never an argv, never an environment passed on. The control
is the key's absence from the terminal tool's environment (the contract's
line j, on a scratch home). The guard's needles are a speed bump beside
it: `Bash(*:8642*)` (the port as a URL writes it: a bare 8642 is also an
entry's id), `Bash(*/v1/runs*)`, `Bash(*/proc/*environ*)`,
`Bash(*profiles/*/.env*)`, `Read(//proc/**)`. No Hermes tool calls a
run's approval route.

**The API platform's tools.** `hermes-api-server` is Hermes's core set
less `clarify`, `computer_use` and text-to-speech; the seed sets
`platform_toolsets.api_server` to `["hermes-api-server", "clarify"]` (a
question by the card) and turns `code_execution` and `computer_use` off
for `api_server` as for `cli` and `telegram`. The contract's line m
checks an API turn's tool list.

**The model per say.** The model and the level ride each say
(`model_of`, `effort_of`); nothing is committed on the session, whose
model lock Hermes does not apply to a run. `engineer.py model
number-one sonnet` and `effort number-one high` record the pick and
answer "applied" at once; the next say carries it. The poll's `model` is
the one that answered (`model_seen`), `model_fallback` and `model_why`
when a refusal moved the turn to `fallback_providers`, and Number One is
told once (`[ops] the model check: ...`) per pair of asked and served. A
fallback's call runs at the profile's level, not the pick; a line typed
in the herdr tab runs on the profile's `model.default` and
`agent.reasoning_effort`.

**Start, clear, a lost API.** `engineer.py start number-one` (the
`hermes` harness) makes a session through the API whenever the recorded
one is not the API's, keeps the old in `past`, and starts the tab as
`hermes -p no1 chat --tui --resume <id>`; a tab that fails to start is a
note, the session kept. A clear (a refresh's) makes the next session
the same way; one that made none is undone (`hermes_clear_undo`). The
API not answering fails the start saying why, and restarts nothing.
From then until it answers, a say is not delivered (the inbox keeps the
notes; the console's bubble fails with Retry).

### The cut-over, step by step (Number One's)

From the TUI's session (the old code) to the API's. Number One stays on
duty through every step (`engineer.py stop` would leave no session for
the refresh to cut over). A plain `engineer.py start number-one` on the
new code also cuts over: it makes the API's session as step 5 does.

1. **The handover.** Number One, on the TUI's session, writes its
   Handover to its log, as at any refresh.
2. **The deploy and the gap.** Number One has the feature deployed
   (`engineer.py deploy`) and reads its outcome from the deploy's record,
   not the note. From here until step 5 a say to Number One is not
   delivered: the inbox keeps the notes, and the console's bubble fails
   with Retry, saying "refresh Number One".
3. **The seed and the gateway.** In the live checkout,
   `scripts/no1_hermes_seed.py --live` (the `.env`'s listener lines and
   key, the toolset line, the `api_server` platform's tools off, the two
   hooks, the guard's new needles), then
   `systemctl --user restart hermes-gateway-no1`: the listener comes up on
   127.0.0.1:8642 (Telegram blinks for a moment). Number One ends its turn.
4. **The captain's Refresh**, on Number One in the console, with Number
   One idle. `cmd_refresh` finds the recorded session not the API's: no
   handover is asked (step 1 wrote it), the refresh is noted at once and
   `refresh-go` runs.
5. **refresh-go** waits for idle and clears: `hermes_start` makes
   `number-one-<UTC date-time>` through the API and starts the tab on
   `--resume`; the `[refresh]` note is the new session's first run, the
   held notes after it.
6. **The checks.** `engineer.py poll number-one` answers on the new id
   (`hermes_api` equal to `session`); the console's chat shows the
   `[refresh]` say and its reply; `scripts/test_hermes_contract.py
   --static` passes.
7. **The revert**, if step 5 fails: the old session stays recorded
   (`hermes_clear_undo`), so the old code (the feature's commits reverted
   and deployed) starts it again with `--continue`; nothing is lost, the
   sessions stay in `past` and in Hermes's session search.

Tests: `test_harness_hermes.py` (the client against a stand-in API
playing `scripts/testdata/hermes/api-*.json`, engineer.py's verbs on
it), `test_no1_hermes.py` (the `.env` lines and the needles), and the
contract.

## Not possible

The Claude Code apps cannot show this conversation: the plugin calls
`claude -p` once per model request, so there is no Claude Code session to
show. The dashboard, the console's chat (slice 2) and Telegram are where
it is seen.
