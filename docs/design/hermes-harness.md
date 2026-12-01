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

And `code_execution` and `computer_use` off for `cli` and `telegram`
(`hermes -p no1 tools disable`): both run code the terminal's guard never
sees.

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
  re-seed replaces its own entries and keeps the ones Number One added.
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
stand-in no1.py, a re-seed keeping Number One's own memory entry.

## Slice 2: the harness in engineer.py

`scripts/harness_hermes.py` (Hermes's facts, pure functions and the
mirror) and engineer.py's `hermes` branches, for Number One alone
(`harnesses_for`: Number One claude or hermes, the crew claude or agy).
The switch is the captain's: `engineer.py start number-one --harness
hermes` (the Claude Code conversation kept in `past`), after the day of
shadow running and `no1_hermes_seed.py --live`; `--harness claude` back.

| what | how |
|---|---|
| start | a herdr tab, `herdr agent start --kind hermes -- -p no1 chat --tui -m <model> --continue <title> --create-if-missing` (no `--reasoning`: hermes 0.22.6's TUI refuses it and starts nothing; the effort is the profile's); the title `number-one` (`st.hermes_title`); the session id behind it read from state.db and recorded (`hermes_follow`), and a start that makes none in 20 s fails with the TUI's error line read from the pane. A profile with no SOUL.md is refused: seed it first |
| say | unchanged: `herdr agent prompt` types into the TUI; the input box is the screen's last `no1 ❯` line (`hermes_box`) |
| poll, the console's chat | `transcript(sid)` of a Hermes id (no uuid) is a mirror, `STATE/hermes/h<hash>-<sid>.jsonl`: each new `messages` row of the profile's state.db (read-only), in id order, as Claude Code's line (`H.sync`); it only grows, so the poll's byte offsets, the keys, the rooms and the pages work unchanged. Tool calls are named as Claude Code's (`terminal` is Bash; `tool_call` shows the tool it runs, an MCP server's too) |
| turn's end | the profile's hooks (the seed writes them): `pre_llm_call` is turn-began, `on_session_end` with a turn id is turn-ended, its last words the newest assistant row with text (waited for up to 5 s), all through `engineer.py hermes-hook number-one <event>` into `cmd_hook`. Hermes has no `agent_end`; `on_session_end` fires at each turn's finalization. The hook prints nothing: `pre_llm_call`'s stdout would be joined into the message |
| whose session | a hook of another session (the gateway's Telegram chats, the dashboard's) or while Number One's harness is Claude Code's (the shadow day) does nothing (`hermes_ours`). A compaction that rotates the id is followed (its parent kept in `past`) |
| refresh | as Claude Code's (asked of itself: at its turn's end, below): the handover note, then the turn's end runs refresh-go, whose clear is `hermes_clear`: a new named session (`number-one-<UTC date-time>`) started in place of the old, which stays in the profile, searchable |
| list, poll | `harness: hermes`, the model asked and the one that answered (the hook's `model` each turn, else the session's: a fallback turn on Opus shows) |
| model, effort | `model` takes the plugin's names (fable, opus, sonnet, haiku), `effort` Hermes's levels (none..max); both are brought to the running session while it is idle, never a restart (`hermes_switch`, below) |
| a bare relaunch | herdr's restore would start `hermes` with no profile (the default one, unguarded): `launched_bare` sees a Hermes command line without `--continue` and the profile, and refresh restarts it first. The launcher runs `python3 -I -c <bootstrap> ARGS` (`is_hermes`) |

### The context gauge

state.db keeps no usage per message (`messages.token_count` is NULL; the
`sessions` row holds lifetime totals), so the mirror carries none and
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
- A compaction's new session id starts at 0 until its own first call
  (seconds later: the turn goes on after the summary), never the parent's
  number, which is the size from before the cut.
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
  since the last one, or 24 h: `H.fresh_start` climbs the lineage's
  compaction hops (`CONTINUES`, never a subagent) to the session that did
  not begin as a compaction's child. The poll and `crew list` carry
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

### The model and the level of a running session (11-05)

The TUI's turns run in the profile's gateway (`hermes -p no1 gateway run`,
whose `claude -p` children are the model calls). What was tried:

- `-m fable` on `--continue`: nothing, the session was made already.
- `/model fable` typed into the TUI, its large-context dialog answered:
  committed; the next turn's log line says `model=claude-fable-5-1[1m]`.
- `/reasoning high` typed into the TUI: the next run was `--effort high`.

**Who answers is another matter.** A turn starts on the pick and an
upstream refusal moves it to `fallback_providers` for the rest of the turn,
every turn: on 11-05 the account's Fable limit answered each first call
429 ("You've reached your Fable limit"), so the `claude -p` runs seen a few
seconds into a turn were `--model claude-opus-5-5[1m]` while the pick held.
This was first misread as `/model` not reaching the gateway. So neither of
these is evidence of who answered: a run's argv (the refused call has the
pick's) and the session row or `session_model_usage` (they carry the
fallback's name, "opus", with nothing saying it is one). `agent.log` is:
`conversation turn: ... model=` and `Fallback activated: A → B`
(`H.last_turn`), read by the poll (`model`, `model_fallback`, `model_why`)
and by `engineer.py model-check`, which waits for the next run, gives it
time to be refused, and tells Number One once if the turn ran on another
model than the one asked for.

The model is committed through the gateway's own `session.mutate
operation=model` (`gateway/session_mutation_model.py`, what the dashboard's
picker sends): `scripts/hermes_gateway.py model <sid> <model>`, run by
Hermes's Python (`hermes --run-module cProfile -o /dev/null <file>`: the
launcher's interpreter and venv), revision-fenced, refused while a turn
runs (`busy`: the turn's end retries), its guard's `confirmation_required`
answered with the guard's token (the captain's pick is the consent). It
never starts a gateway and never types, so no dialog is left up. The level
stays the typed `/reasoning`, sent after the model (a model commit may
clear a typed level, so it is given again). Each is recorded per session
(`model_set`, `effort_set`, with the session id).

`model.default` in config.yaml, which the session follows when it holds no
pick, is the seed's `fable` (put back 11-05; it had read
claude-opus-5-5[1m] since that morning's 06:24, by a hand unknown).

### Questions as data (11-28)

When Number One stops on a question (Hermes's `clarify` tool, or a
command waiting for approval), the console's chat shows it as a card of
buttons read from the gateway, and the answer goes back to the gateway
tied to that question's ids. No key goes to the pane for it
(docs/features/no1-questions-in-chat/).

**The channel.** The same gateway the model goes through. `session.resume`
carries the open question: `open_requests` a clarify batch (one request
`id`, method `clarify`, `params.questions[]` each with `qid`, `question`,
`choices`, `multi_select`, and `params.answers` for those locked so far),
`prompts` an approval (`kind: approval`, `prompt_id`,
`execution_generation`, `command`, `description`, `choices`). Hermes puts
"(Recommended)" on a clarify's first choice itself and adds no "Other"
row to the data (its panel draws one).

**The wire, as proved on a scratch Hermes** (0.22.6, its own
`HERMES_HOME`, a stand-in model; nothing of the `no1` profile touched):
one short-lived client, attached as `hermes_gateway.py`'s `attach`
attaches, does `session.resume` and then the answer in the same
connection:

- `clarify.lock {request_id, question_id, answer}` locks one question
  (`{status: "ok", remaining: [...]}`); a multi-select's answer is a list,
  an open one a string. **With a `session_id` it is refused
  `invalid_params`.** A lock does not redraw the TUI's panel, but the next
  resume carries it in `params.answers`; the last lock settles the
  request, the panel closes, and the model gets exactly the answers locked.
- `approval.respond {session_id, execution_generation, prompt_id,
  choice}`: `{status: "resolved"}`, the TUI's boxed prompt closes.
- Stale: after the turn moved on, the old prompt is `stale_generation`,
  the old request `{status: "expired"}` (or `already_resolved`). Never a
  keystroke into the next prompt.

**The pieces.** `hermes_gateway.py show` says `ask` (`ask_of(snap)`: the
clarify batch first, else the approval; `rec` and `done` per question;
the approval's choices `once`, `session`, `deny` of those offered,
`CHOICES`); `answer SID` takes the page's JSON on stdin (`request_of`),
checked before any connection: a kind not clarify or approval, an id of
the wrong shape, a choice not in `CHOICES` ("always" refused by name: the
captain's H1, a standing permission is given at the terminal) is exit 2;
a stale status is `{ok: false, error: "already answered"}`. In
engineer.py, `hermes_gateway(op, sid, stdin=...)` runs it (the model's
commit too); the poll's blocked branch, for Number One in Hermes alone,
adds `ask` (`ask_fields`, a 5 s timeout, kept 15 s in
`STATE/no1-ask.json`, taken away by a poll not blocked and by an answer);
`engineer.py answer number-one` (exit 2 a refusal, 3 already answered, 1
any other failure) behind `POST /engineer/number-one/answer` (the body on
stdin; 400, 409, 500). The page: `engAskNow`, `engAskHtml`, `engAskPress`
and `engAskSend` beside `engCard`; `engAnswer` one door for a tap, "answer
{*}" and "send the answer".

**The fallback.** No `ask` (an engineer in Claude Code, a folder-trust
question, the gateway down or refusing, a shape `ask_of` does not know
after an upgrade) is the screen's card as before, with a box's border
characters taken off each line first (`engUnbox`), so a boxed prompt's
numbered lines are chips, and no "Always allow" chip. The gateway is a
private API: an upgrade that moves it loses the card of buttons, never
the question.

Not verified: herdr reads Number One as `blocked` while a clarify waits
(seen in words, not checked); the first live clarify after the deploy is
the check. Tests: `test_harness_hermes.py`'s ask and answer checks on
`scripts/testdata/hermes/`, `test/code.py`'s `answer_checks`, `tests.js`
on `lcars-ui/test/hermes_asks.json`.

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

Tests: `python3 scripts/test_harness_hermes.py` (~1s; a scratch state.db).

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

## Not possible

The Claude Code apps cannot show this conversation: the plugin calls
`claude -p` once per model request, so there is no Claude Code session to
show. The dashboard, the console's chat (slice 2) and Telegram are where
it is seen.
