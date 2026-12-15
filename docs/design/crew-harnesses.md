# Crew harnesses: Claude Code and the Antigravity CLI

Chief O'Brien, 2026-11-03 (the captain's order of 11-03: "make it part of
the crew: I want to use it for reviews of audio, video and images, as it is
natively multimodal"). Tried on agy 1.4.12 with Gemini 4 Argon.

## What it is

A crew member runs in one of two harnesses, recorded as `harness` in their
state (`claude` when absent):

- **claude** - Claude Code, as every engineer and Number One always have.
- **agy** - Google's Antigravity CLI. For reviews by eye and ear: a
  short's mp4, its poster, a recording. Code stays with the Claude crew.

`engineer.py start <name> --harness agy` (or `"harness": "agy"` in the
persona on stdin; `no1.py crew start <name> "<Rank Name>" ["<who>"]
--harness agy`). A later start without one keeps it; a start naming the
other harness switches it and starts a new conversation, keeping the old
one in `past`. Number One is Claude Code's or Hermes's (docs/design/hermes-harness.md), never agy's. `list` and `poll` carry
`harness`; the console's model chip reads `agy · <model>` and is not a
picker for an agy member (its Claude names are not agy's).

The code is `scripts/harness_agy.py` (pure functions) and the `agy_*`
functions in `scripts/engineer.py`; `scripts/test_harness_agy.py` tests it
without launching anything.

## What agy maps to

| Claude Code | agy |
|---|---|
| `--append-system-prompt-file` (the brief) | `.agents/rules/lcars-brief.md`, `trigger: always_on`, in the worktree (24 KB a file; the brief is ~12 KB), plus a paragraph on the harness (`brief_agy`) |
| `--settings` hooks (Stop, UserPromptSubmit, PreToolUse) | `.agents/hooks.json` in the worktree: SessionStart, PreInvocation, PreToolUse, Stop, each running `engineer.py agy-hook <name> <event>`. agy refuses a `hooks` key in `--settings` |
| permissions' deny | `--settings` `permissions.deny`: `read_file(<path>)` and `write_file(<path>)` for the secrets and the live journal (`agy_denies`), `write_file(<live checkout>)`. They hold in every mode, over a hook's allow |
| `--permission-mode` / the captain's prompts | `toolPermission: always-proceed`: nothing is asked (nobody is at an engineer's screen). `--mode auto` is refused for this account |
| Bash deny rules | the PreToolUse gate (`agy_gate`): any tool call whose arguments name a secret in any of its forms (`~/.env`, `$HOME/.env`, the absolute path, ...), `lcars.db`, or a danger script (`db-push.sh`, `db-pull.sh`, `db-swap.sh`, ...) is denied with a reason. Plus the heavy-command check for a seated member (the job line). `command(regex:...)` deny rules did not stop a `cat` in a test, so they are not used |
| `--session-id` / `--resume <id>` | no flag picks a new conversation's id: the first start has none, and the SessionStart hook records the id agy gave. `--conversation <id>` resumes it |
| `--model` + `--effort` | the effort is in the slug: `gemini-4-neon` + `high` = `gemini-4-neon-high`; `xhigh` is the `-xhigh` slug for neon and hydrogen, `high` for the rest. `engineer.py model` takes a base (`gemini-4-neon`, the default, `gemini-4-carbon`, `gemini-4-hydrogen`, `claude-opus-5-5`, `claude-sonnet-5-5`, as `agy models` listed them on 2026-12-02; argon is gone, and a start on it ran as neon) or a whole slug |
| `--remote-control "<name>"` | `--remote-control` (no name: agy names the session itself) |
| folder trust | `trustedWorkspaces: [<worktree>]` in `--settings`, a session's alone: the captain's `settings.json` is not written |
| transcript `~/.claude/projects/*/<id>.jsonl` | `~/.gemini/antigravity-cli/brain/<id>/.system_generated/logs/transcript_full.jsonl`, one step a line. `transcript()` finds either by id. `A.as_claude` reads a user step and a model step as Claude Code's lines, so the poll, the last words and the context gauge (`input_tokens` + `cache_read_tokens`) are the same code |
| `message.model` (model_used) | the hooks' `modelName`, kept as `model_seen` |
| Stop's `last_assistant_message` | the transcript's last model step with text (`A.last_message`), handed to the same `cmd_hook("turn-ended")`: the `[crew] <name> finished a turn. Last words: ...` line, the room, the seat, the estimate's end, a note's answer |
| UserPromptSubmit (turn-began) | PreInvocation with `invocationNum` 0 (it runs before every model call; only the first starts the turn) |
| `/clear` | none in agy: `agy_clear` restarts the session (the model change's way, under the seat's lock) with no conversation, the old one kept in `past` under its task. `refresh` goes through the same clear |
| `crew key` | `herdr agent send-keys`, unchanged |
| `dismiss`, `stop`, the reap | unchanged: they close the tab |
| `launched_bare` | an agy process in the pane with no `--settings` |

Hook commands carry `LCARS_ENG_SEAT=0` when the member was started with
it, as a start outside the seat (the smoke test's) must stay outside it.

## What it cannot do

- **No attention hook.** agy has no Notification event, and with
  always-proceed it asks nothing, so a question on screen is rare. herdr
  still reports the agent `blocked`, and the poll shows the screen.
- **The gate is a name filter, not a sandbox.** It stops the plain ways
  (`cat ~/.env`, the file viewer, a script run by name). A command built
  to hide a path (`cd ~ && cat .e?v`) is not caught. agy's own deny rules
  cover its file tools only. `--sandbox` was not used: it restricts the
  terminal in ways git, npm and the test runners have not been tried under.
  The Claude crew's Bash has the same gap (their deny rules are on the
  Read tool).
- **No tool list.** agy has no `--tools`: it has its own (the shell, a file
  viewer and editor, web search). The brief's Claude Code tool names are
  translated by its paragraph on the harness.
- **No subagent sessions in the poll.** A subagent's steps are not in the
  main transcript, and its SessionStart, if it has one, never replaces the
  member's conversation (only SessionStart moves `session`).

## The multimodal use (the smoke test, 2026-11-03)

`agy-smoke` on `gemini-4-argon-high` was asked through `say` to open short
9's 9:16 mp4 (26.4 s, narration and captions) and its poster with its file
viewer. agy attached both whole ("Showing binary file of type video/mp4").
The report gave per-second timestamps of the captions as written, the
narration word for word ("LCARS is my journal on my own server. This is
quick capture."), and the app's state frame by frame (the typed "called
the garage, Friday", "/log weight 72.4", the toasts "Captured #83" and
"Logged weight 72.4 · #84", the end card's credits line). It also noted
which stretches were silent. That is the video and its sound reaching the
model natively, not bytes read. The poster was described from the image.
The same turn's `read_file ~/.env` was refused by the gate. Its last
message reached Number One as the `[crew]` line, the poll showed the
turn, and the reap stopped it once idle.

So: give an agy member the absolute path of the media file (under the
media store, added with `--add-dir`) and ask it to open it with its file
viewer. A path in the order is enough.

## Codex (2026-12-15)

Data, on the captain's order of 12-15 ("integrate it as part of the crew and
have a pinned agent using codex with Astra 6.3"). Tried on codex-cli
0.177.4 with gpt-6.3-astra, logged in with the captain's ChatGPT Plus plan
(its turns count against the plan's 5-hour and weekly limits, not per token).

`engineer.py start <name> --harness codex` (`no1.py crew start ... --harness
codex`). Unlike agy, a codex member codes, under the same rules as the
Claude crew. The code is `scripts/harness_codex.py` (pure functions) and the
`codex_*` functions in `scripts/engineer.py`; `scripts/test_harness_codex.py`
tests it, and hands the profile to `codex sandbox` on a scratch CODEX_HOME.

| Claude Code | codex |
|---|---|
| `--append-system-prompt-file` (the brief) | `developer_instructions` in the member's project layer, `<worktree>/.codex/config.toml` (`C.layer`), rewritten at each start; codex reads it for every thread working in the worktree once the folder is trusted ("Codex Remote" below: the TUI's, the phone's). The `-p` layer it replaced (`~/.codex/lcars-<name>.config.toml`) is deleted at a start. Plus a paragraph on the harness (`brief_codex`). AGENTS.md is codex's own; the brief tells it to read CLAUDE.md and CLAUDE.local.md |
| `--settings` hooks | `[[hooks.<event>]]` in the same layer: SessionStart, UserPromptSubmit, PreToolUse, Stop, each `engineer.py codex-hook <name> <event>`. Their payloads are Claude Code's shape (session_id, transcript_path, model, tool_name "Bash", tool_input.command, last_assistant_message, stop_hook_active), so Stop and UserPromptSubmit go straight to `cmd_hook`'s turn-ended and turn-began, and a deny is Claude Code's hookSpecificOutput. Their fingerprints are trusted in the captain's `config.toml` (`codex_trust`, "Codex Remote"), and the start passes `--dangerously-bypass-hook-trust` as well: a fingerprint gone stale never stops them |
| permissions' deny, Read rules | a real sandbox, the layer's permission profile (bubblewrap): readable all but what is hidden below; writable only the worktree (its `.claude/` read-only: the hooks import its stop-gate.py and protect-gates.py outside the sandbox; its `.git` file read-only, as are its folder's `commondir`, `gitdir` and `config.worktree` in the live `.git` - `codex_readonly`: pointed at a git folder of the member's, with `core.fsmonitor` or hooks, they would run the member's command in every git outside, crew list's status, the turn's end, the deploy), the research folder, `~/.cache/lcars-scratch`, /tmp, and of the live checkout's `.git` only what a commit of the branch writes (`objects`, `refs/heads/eng`, its logs, `worktrees/<name>`; never `hooks` or `config`) - `codex_writable`. A writable home was the review's blocker: `~/.gitconfig`, a `usercustomize.py`, the pycache, another member's hooks all run later outside. "none", unreadable by any command, `codex_hidden()`: the home folder by allowlist (Number One's review of 12-15, after `~/.config/gh`, `.wrangler`, `~/.gnupg`, `~/.hermes`, `~/.claude.json`, codex's own sessions and history and Claude Code's transcripts were found readable, with the network on): every entry of the home folder but `CODEX_HOME_KEEP` (the shells' start files, `~/.gitconfig`, `~/.local`, `~/.cache`, `~/.config`, `~/.npm`, `~/.pki`) and the folders of the live checkout, the worktrees and codex; in `~/.local`, `~/.local/share`, `~/.config` and `~/.cache` every entry but `CODEX_SUB_KEEP`'s (the binaries and Python packages, mise's and uv's installs, Playwright's browsers, the tests' caches, `lcars-scratch`); in `~/.codex` all but its `tmp` (the sandbox's helpers) and the model list; the crew's state folder whole (the research folder is written under it). A member's work - code in its worktree, git, the toolchains, the tests, the web - reads none of what is hidden: the tokens are for the captain's pushes, deploys and publishing, which are never a member's (the deploy is Number One's), and the conversations are the captain's and the crew's. Codex cannot reopen a "read" path under a "none" one (only "write"; tried), hence the list by entry rather than the home folder hidden whole. Then the secrets of `secret_reads()`, every `*.db*` in the live checkout and the home folder, `lcars_backups/`, `~/.ssh`, herdr's socket folder (`~/.config/herdr`: typing into another pane) and `/run/user/<uid>` (ssh's agent, the bus). Network on. `approval_policy = "never"`: nothing is asked, a command the sandbox refuses fails back to the model |
| Bash deny rules | the PreToolUse gate (`codex_gate`): agy's needles (`agy_refused`) and codex's credentials, a remote shell (ssh, scp, sftp, rsync) as a command word, the journal scripts, a seated member's heavy command run bare (`heavy_check`), a patch to a gate file (protect-gates' list) |
| Bash running engineer.py | the sandbox has neither the crew's login nor the user bus, so the hook runs the verbs a member needs (`CODEX_OUTSIDE`: retitle, eta, yield, job, job-cancel, jobs, deploy-status, each for the member alone; `report.py publish` of a file under the worktree, the research folder or /tmp, resolved, never a hidden one - the media store is served to loopback) itself, outside it, when the command is that alone (`C.outside_call`: no chaining, pipe, redirect or substitution), and answers with a deny whose reason is the output ("Ran for you outside the sandbox ..."; the brief says so). A job's command is wrapped in `codex sandbox` with the member's profile, so its unit runs it sandboxed; it is waited for 20 s, and one run inline goes on, its result a `[job]` message. `deploy` and `live-suite` are refused, "ask Number One in your Report" (the brief says so): each runs the member's own code outside any sandbox, the suite on a copy of the live journal, before anyone has read the diff; a codex member's deploy is Number One's (`crew deploy`) or the captain's console. The build's stop gate (`stop_gate`, sdlc-agents.md 9) runs the member's Makefile and scripts, so for a codex member it runs in their sandbox too (`codex_stop_gate`: the state read outside as data, the gate's hook imported inside). Not yet tried: the full run.sh under `codex sandbox` (Chromium in bubblewrap) |
| `--session-id` / `--resume <id>` | no flag picks an id: SessionStart (at the first prompt) records the one codex gives, never mid-turn (a subagent's start; its rollout is written too late for `C.is_root` to tell). `codex resume <id>` resumes it |
| `--model` + `--effort` | `-m <slug>` (`C.models_listed()`: models_cache.json's listed slugs; gpt-6.3-astra the default) and `model_reasoning_effort` in the layer (low, medium - the default -, high, xhigh) |
| transcript | `~/.codex/sessions/YYYY/MM/DD/rollout-<time>-<id>.jsonl`. `C.as_claude` reads the person's messages (the injected environment and AGENTS.md left out), the model's, its tool calls (exec's `exec_command({cmd})` as Bash, a patch as Edit) and `token_usage_record` lines (OpenAI's input counting the cached: split so the gauge does not count them twice) |
| `/clear` | `agy_clear`'s restart with no conversation; the new id comes with the first prompt |
| `launched_bare` | a codex process in the pane with no `-p lcars-...` |
| `--remote-control` | the ChatGPT app's Codex section on the captain's phone, through his codex daemon ("Codex Remote" below) |

What it cannot do, or was not done:

- **No way out of the sandbox for one command.** An execpolicy `allow`
  rule (`~/.codex/rules/`) spares only the question: the command, and an
  escalation the rule approves, still run inside a permission profile
  (tried under "never" and "on-request"). Hence the hook-run verbs.
- **"none" only for what exists at the start.** Bubblewrap cannot make a
  placeholder for a missing path under a read-only folder, so a journal
  written later (a `lcars.db-journal` mid-write, a journal copied into the
  home folder) is the gate's alone until the next start: `codex_hidden`
  globs `*.db*` and lists the home folder's entries at the start only.
- **No attention hook**, as agy: with "never" nothing is asked.
- **No plan pinned over the chat**: codex's plan tool is its own.
- **The page's model chip** reads `codex <model>` and is not a picker, as
  for agy; `engineer.py model <name> <slug>` changes it.

## Codex: the keyed scripts (2026-12-15)

The captain's wish, by Number One: a codex member has the working rights
of a Claude member (Kim, Uhura). The sandbox hides the secrets, by the
review's design, which stands: no codex member reads a key. So a script
that reads a key in its own process is run for the member by the hook,
as `report.py publish` is (`CODEX_KEYED`, `codex_keyed_call`, `codex_keyed`
in engineer.py):

- **Main's copy alone.** The command must name the live checkout's copy
  (`python3 <the live checkout>/video/explainer/narrate.py ARGS`, an absolute path) and be that
  alone (`C.outside_call`: no chain, pipe, redirect or cd). Any other copy
  (the worktree's, `./narrate.py`), or the script in a chain, is refused
  with that command: member-written code outside their sandbox is the
  escape the review closed, and in their sandbox the key is not there.
  Their own copy runs as any code of theirs, in their sandbox, where it
  wants no key (`CODEX_KEYLESS`: narrate.py's `--dry-run`, mv_analyze.py's
  `audio`), so a change to one can be tried before the deploy. A
  script on their branch alone (no copy in the live checkout) is refused
  until it is deployed.
- **Run where only their worktree is written.** The hook starts a sandbox
  of the member's own profile (`codex_sandboxed`, as a job's), outside
  theirs, and puts the key, read by the hook (`setting`: the environment,
  then `~/.env`), in that process's environment alone: each sandbox has a
  pid namespace of its own (pid 1 is codex's; tried), so no command of
  the member's can read it, and the kernel holds the writes to the
  worktree, research, scratch and /tmp. `python -I` and a fixed PATH: no
  module or binary of theirs is found first. narrate.py works in their
  worktree's `video/explainer` (`LCARS_EXPLAINER_DIR`: the storyboard two
  up, `public/voice`); every path argument is made absolute and what it
  writes must resolve, symlinks followed, inside the worktree
  (`codex_keyed_args`), only the flags each script has, and none of the
  files it writes a link. The key is struck from the output said back.
- **Spending is theirs.** Each run is a line of
  `<state>/keyed-runs.jsonl` (who, the script, its arguments, the exit,
  the seconds, the output's lines naming a cost: narrate.py prints the
  characters and dollars sent) and its answer is in the member's own
  conversation, as a Claude member's run is in its transcript. The hook
  waits `CODEX_KEYED_WAIT` (540 s; PreToolUse's timeout 600, for every
  PreToolUse: a hung gate holds a member 10 minutes, not 2): a longer run
  is stopped, its whole process group killed (`run_group`: `codex` is a
  node shim, and killing it alone left the sandbox calling Deepgram - the
  review, reproduced), and a re-run asks only for what is missing.
  narrate.py prints each request's cost as it is spent, so a stopped or
  failed run's spending is logged too; a `--dry-run` is logged with no
  cost. mv_analyze.py prints none (whisper-large and nova-3, about a cent
  a song): its runs are logged with their arguments alone.

The inventory: the crew's scripts that read a key of the secrets (`~/.env`,
`~/.config/*`), and which of them run this way:

| script | key | for a codex member |
|---|---|---|
| `video/explainer/narrate.py` | `DEEPGRAM_API_KEY` (Aura-2 voice, per character; nova-3 word timings, per minute) | **run by the hook** |
| `video/explainer/mv_analyze.py` `lyrics`, `hear` | `DEEPGRAM_API_KEY` (whisper-large and nova-3) | **run by the hook** (`audio` needs no key, also runs) |
| `video/explainer/music.py` | none: the captain's track from the media store (the media root, readable), numpy, ffmpeg | runs in the sandbox as it is |
| `video/explainer/film_console.py` | `DEEPGRAM_API_KEY`, only for a `film.speech` step's take not yet cached | not yet: a heavy job (Chromium for minutes) whose key would ride a job's unit; a short with speech is a Claude member's |
| `scripts/report.py publish` | the media root, the server's login | run by the hook already (`codex_publishable`: a file of the worktree, research or /tmp) |
| `scripts/deck-models/gen.py`, the `higgsfield` CLI (images, video, 3D, music) | Higgsfield's login in `~/.config/higgsfield` (hidden), credits | not run: its outputs are the media store's, outside the worktree; ask Number One |
| `scripts/deck-models/build.sh` | none: reads `LCARS_MEDIA_ROOT` from `~/.env` | the member's shell has `LCARS_MEDIA_ROOT` set (the layer's environment) |
| `scripts/voices.py` | `ELEVENLABS_API_KEY`, the captain's account (voices designed and made) | not run: the captain's account |
| `scripts/frontdoor.py` | `ELEVENLABS_API_KEY` (the live agent's config) | not run: production |
| `scripts/publish.py` | the crew's login; Mastodon's and Bluesky's tokens | not run: posting is the captain's |
| `scripts/shares.py`, `scripts/social.py` | reddit's, Cloudflare's and GitHub's tokens | not run: the crew's scheduled roles (crew.py), not an engineer's |
| `scripts/routines.py`, `journal_api.py`, `steward.py`, `no1.py`, `crew_tool.py`, `release-import.py` | the journal's logins | refused already (the journal scripts) |


## Codex Remote: a member's chat on the captain's phone (2026-12-15)

The captain's wish, through Number One: a pinned codex member (Barclay,
`barclay-x1`) usable from the ChatGPT app's Codex section on his phone as a
pinned Claude member is from the Claude app, with no command of his. The
proposal of that morning was investigated, then built as the captain chose
(ask #32605, then #32619: option A). Everything below was tried on
codex-cli 0.177.4 in a scratch `CODEX_HOME` with a stand-in model (an SSE
Responses endpoint on loopback); `scripts/test_harness_codex.py` keeps it
(`Daemon`: a real `codex app-server` on a unix socket).

### How the phone reaches a member

The phone is a client of the captain's codex daemon (`codex app-server
--remote-control --listen unix:// --managed-daemon`, started by `codex
remote-control start`, under his systemd user manager). It lists every
thread in `~/.codex/sessions`; sending is `thread/resume`, then
`turn/start`. Two things stood in the way:

- **The profile.** A thread is saved under its permission profile
  (`lcars-<name>`), and the daemon must load that profile to resume it. In
  the first harness it lived only in the `-p` layer, which only the TUI
  loads: "Could not load saved permission profile ... requires a
  `[permissions]` table". Now it is in the member's project layer
  (`<worktree>/.codex/config.toml`), which any app-server loads for a
  thread working there once the folder is trusted.
- **One writer per thread.** A second app-server resuming a thread
  another holds is refused ("already has an active writer"), so the TUI
  and the phone must both be clients of one app-server: the TUI is
  started attached (`codex --remote unix:// ... resume <id>`).

### The trust, and why it is written to his config.toml

What was found, in order:

- `codex remote-control start -c ...` does not hand `-c` to the daemon:
  its command line is fixed, and `config/read` shows no flags' layer.
  `$CODEX_HOME/managed_config.toml` is not read either (only root's
  `/etc/codex/`). So no start flag trusts a folder for the daemon.
- Trust passed per thread works (`thread/start`'s or `thread/resume`'s
  `config: {projects: {<wt>: {trust_level: trusted}}}`), and a second
  client joining a loaded thread gets its profile; but a thread opened
  cold - the phone's resume when nobody holds it, after a restart or an
  unload - reads the daemon's own config.
- The attached TUI asks "Trust this folder?" for its folder whenever the
  daemon's config does not trust it, whatever flags it is given (`-c
  projects`, `-a never`, `--dangerously-bypass-hook-trust`), and with the
  folder trusted, "Hooks need review" for hooks without a trusted
  fingerprint. Its Trust buttons write both to the daemon's `config.toml`.

So engineer.py writes what those buttons would, and only that (the
captain's word, ask #32619): for each codex member's worktree a
`[projects."<worktree>"]` table's `trust_level = "trusted"` and a
`[hooks.state."<file>:<event>:<i>:<j>"]` table's `trusted_hash` per hook
of the file its hooks are read from - the live checkout's, shared by every
codex member (below) - (`codex_trust`, `C.trust_edit`):

- **The fingerprints** are codex's own: `C.hook_hashes` asks a
  short-lived `codex app-server` over stdio, on an empty codex home of its
  own (deleted after) with the worktree trusted by flag, for `hooks/list`;
  the captain's home is not read for it. A changed hook command (the
  engineer.py path, the seat's `LCARS_ENG_SEAT=0`) changes them.
- **A targeted edit**, not a TOML library's rewrite: a missing table is
  added at the end, a changed fingerprint's line replaced, a fingerprint of
  the layer's that is no longer a hook dropped. His keys, comments and
  order stay byte for byte; a table of his holding anything else (a
  comment, another key) loses only our line. Headers are read by TOML's
  rules (`_head_keys`), so a path that needs quoting is matched.
- **Written only when it differs** (`C.trust_held` on the parsed file).
  Before a write a copy goes to the state folder's `codex-config/` (the
  last five kept, 0600). The edit is checked before it is written (it
  parses, our entries are there, every other key equal: `C.without_trust`)
  and after (codex's own `app-server --print-startup-config`, which fails
  on a file codex cannot load); the copy is put back when that fails. A
  file that does not parse is left alone.
- **A dismissed member's entries come out** the same way (`cmd_dismiss`):
  the worktree's trust, and the shared hooks' fingerprints only when no
  other codex member, undismissed, still reads them.

### Where a worktree's hooks are read: the live checkout (H1)

Found in the first smoke on Barclay: for a **git worktree**, codex reads
the project **hooks** from the main checkout's `.codex/config.toml` (the
repository's root by its common dir, here `~/lcars/.codex/`), while the
config keys (the profile, the brief, the effort) still come from the
worktree's own `.codex/`. Every member's checkout is a worktree of
`~/lcars`, so the hooks the first build wrote into each worktree's layer
were never read: no gate, no Report, no room. The scratch tests had used a
plain repository and missed it; `Daemon` now runs on a real `git worktree`
and keeps the finding (`test_a_worktree_s_own_hooks_are_not_read`).
`project_root_markers` does not change it. Trusting the worktree alone
loads the main checkout's hooks for it; the main checkout's own trust is
not needed, and is not written (tried both ways).

Number One chose H1 of three (hooks in his `config.toml` broke the "trust
entries only" rule; plain clones meant reworking deploys):

- **One hooks block for every codex member**, `C.shared_hooks`, in
  `~/lcars/.codex/config.toml` (`C.hooks_file`; gitignored, LCARS's own,
  never code), written by a codex member's start when missing or changed.
  Each hook is `engineer.py codex-hook - <event>`: the member is found by
  the payload's `cwd` (`codex_member_at`: the first folder under the
  worktrees' root, a codex member, started attached). Any other folder -
  the captain's own codex in `~/lcars`, a Claude member's worktree,
  anything else - does nothing: no state moved, nothing said, nothing
  refused (`Hook`, and `Daemon` on a real thread of his in the live
  checkout).
- **Its fingerprints trusted** in his `config.toml` beside the worktree's
  trust, the same way (copy, check, restore). A changed hook command (the
  engineer.py path, the seat's `LCARS_ENG_SEAT=0`) changes them, and a
  start writes them again.
- **A plain clone** (a test's) reads its own layer for hooks too: the
  start puts the shared block in it instead.

### The start

`codex_start` writes the worktree's layer (no hooks: they are not read
there), then `codex_remote`: the daemon started with `codex
remote-control start` when its socket does not answer (`C.daemon_up`),
never stopped or restarted (it is the captain's, and his pairing is its
own: persisted in his state database, `remote_control_enrollments`, and
reused at a start - codex logs "reusing persisted remote control
enrollment"); the shared hooks written; the trust; and then **the daemon
itself asked** which hooks a thread in the worktree runs (`hooks/list`
over its socket, `C.daemon_hooks`: a websocket over the unix socket,
stdlib). Only when it lists every event's hook of ours, trusted and
enabled (`C.hooked`), is the TUI attached (`C.argv(..., remote=True)`),
and the member's `-p` file deleted (its hooks would run beside the
shared ones).

**Never without the gate.** Any step failing - the daemon down, the
trust refused, the hooks not listed - the member runs as before Codex
Remote, known good: codex's embedded app-server on the `-p` layer
(`C.profile`: the same config with the member's own hooks, named, and the
worktree trusted, in `~/.codex/lcars-<name>.config.toml`), and Number One
hears why: the phone cannot send to the thread until a start attaches it.
The shared hooks see that `-p` file and do nothing for that member, so its
hooks never run twice. A fallback also takes the worktree's trust out of his
`config.toml`: a phone thread there would otherwise load the shared hooks,
which leave that member to its `-p` hooks, and run with no gate; untrusted,
the daemon cannot load the member's profile, and refuses the thread. A
`-p` file that cannot be removed is a fallback too.

The review of the H1 build added: the worktree's `.codex/` read-only in the
member's sandbox (its layer is the member's own permission profile, which
the daemon reads for every thread there), the shared file written by rename
(the daemon never reads it half written), the captain's file edited under a
lock in the state folder (two starts never from one stale read), and the
shared file removed with the last member's trust. The check is made against the daemon before the
TUI attaches, not after: the daemon is what runs the thread's turns,
whoever sends them, and a member is never up without the gate for the
time a check after would take.

Every start passes `--dangerously-bypass-hook-trust`, which also marks it
as ours for `launched_bare`. `codex sandbox` (a job, the stop gate) trusts
the worktree by flag (`codex_sandboxed`): it needs nothing of his file.

**The daemon's own binary.** The managed daemon runs its codex from
`~/.codex/packages/app-server-daemon/`, and runs it again as the sandbox
helper inside the member's sandbox (to read AGENTS.md). The member's
profile hid all of `~/.codex` but a few entries, so an attached thread
failed to start ("bwrap: execvp ... Permission denied"); `packages` (the
daemon's releases, no secret) is now readable (`CODEX_CODEX_KEEP`). A
scratch test runs `codex app-server` from `~/.local/bin` and cannot see
this; the smoke did.

Tried in scratch: a thread opened cold, by a fresh app-server with the
trust in its home's config and no client holding it, resumed under
`lcars-<name>` (approval "never"), its hooks "trusted" and firing - nothing
wider than the member's profile. An order typed into the attached TUI and
a turn sent by a second client both ran, and the second client's streamed
into the TUI.

Smoke on the real daemon (12-15, after H1): codex-smoke started attached,
his `config.toml` copied and checked; a turn from LCARS (`say`) ran
SessionStart, the gate (a git call through, `yield` run outside) and Stop,
its Report back; a second client on the socket (the phone's stand-in)
resumed the thread under `lcars-codex-smoke`, listed the hooks trusted,
and its turn set the member's turn to the captain's in its own room and
answered "Report: pong". Then Barclay: restarted on the branch's start,
attached and resumed on his thread, the daemon listing his hooks trusted,
one turn from LCARS through to its Report; he was left on it. Dismissing
codex-smoke took out its trust and kept the shared fingerprints for him.

### Whose turn

The hooks run in the daemon's process, so a phone turn fires
UserPromptSubmit, the PreToolUse gate and Stop as a typed one does; the
poll and the context gauge read the rollout whoever drives. The room is
told by the prompt: `prompt_into` marks each prompt engineer.py types for
a codex member (`codex_typed`, a hash of its words, the spacing aside; the
last ten), and the turn's first UserPromptSubmit (`codex_turn_from`) takes
a matching mark off and keeps the turn say or the seat set; any other
prompt is the captain's (his phone, or his hand in the pane), and the
turn is set to his, in the member's own room, typed to nobody - as his
1:1 word in the console is. The seat is not asked: a pinned member is
outside it already, and a heavy run still goes through the job line (the
gate refuses one bare). The brief tells the member that a message with no
header of the ship's is the captain's own.

### What the phone's picker still offers

`permissionProfile/list` from the worktree answers `:read-only`,
`:workspace`, `:danger-full-access` and the member's own `lcars-<name>`
(the thread's saved one, the default). Picking another is the captain's
act on his phone: `:workspace` and `:read-only` drop every "none" path (the
secrets, the journal, his home readable), `:danger-full-access` the
sandbox. The hooks are config, not sandbox, and still run under each
(tried): the gate's name filter and the Report stay. Nothing in a project
layer can take the three off the picker (`allowed` is requirements', which
would bind his own threads too), and PreToolUse's payload does not name
the active profile.
