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
