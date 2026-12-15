# Spec: break the lethal trifecta (trifecta-split)

Revised to the owner's tick at H1 (Q1 a, the simplest version): an
engineer has no tool that reads the owner's entries. The settings deny
`steward.py`, `no1.py` and `crew_tool.py` to every engineer's session;
when an engineer needs an entry read or fixed, it asks Number One in its
Report. Number One keeps `steward.py`. The order-id gate of the first
draft (ids recorded in `cmd_say`/`seat_deliver`, checked by steward.py)
is not built. The Number One half stays dropped by source (Q2 a): Hermes's
`delegate_task` never gives a child a toolset the parent lacks
(~/.hermes/hermes-agent/tools/delegate_tool_toolsets.py:77-125).

Fixtures, for every check, all made up: an engineer `torres-c2` (or
`ada`) and the settings `crew_settings` builds for it; no check touches
the live journal, the live state, the live checkout or a live Hermes
profile.

## Acceptance criteria (EARS)

- AC-1: WHEN an engineer's session settings are built (`crew_settings`),
  THE SYSTEM SHALL NOT allow `steward.py`, AND SHALL deny `steward.py`,
  `no1.py` and `crew_tool.py` with any arguments: the live checkout's
  and the engineer's own worktree's copies, each run bare, by `python3`
  and by `/usr/bin/python3`, and the worktree-relative spellings
  (`scripts/x.py`, `./scripts/x.py`, `python3 scripts/x.py`).
  Check: scripts/test_steward.py `test_settings_and_hook`,
  scripts/test_no1.py `test_engineer`.
- AC-2: WHEN Number One's settings are built (`no1_settings`), THE SYSTEM
  SHALL still allow the live `steward.py` (Number One's data fixes,
  `no1.py steward`), unchanged. Check: test_steward.
- AC-3: WHEN an engineer's brief is built, THE SYSTEM SHALL say in one
  sentence that it has no way to the owner's entries and asks Number One
  in its Report for an entry read or fixed, AND SHALL NOT name
  `steward.py` as the engineer's tool. Check: test_no1 `test_briefs`.
- AC-4: WHEN this slice is reported, docs/design/hermes-reuse.md's slice
  4 and its section 2 row SHALL record the Number One half as dropped by
  source (the lines above) and the guard route as "not now", AND
  CLAUDE.md's data-fixes rule SHALL say engineers ask Number One.

## States

- No view, no loading, no offline state: settings and a brief only. An
  engineer that tries `steward.py` gets Claude Code's permission refusal
  in its transcript, as any denied command does.
- **The spoken order**: none: no action is added to the console or the
  deck.

## Out of scope

- The Number One half (AC-4 records it; the guard route not now).
- The console's chat (`lcars_chat.h`, its weather-only WebFetch).
- WebFetch for engineers: kept (idea-brief, the alternative weighed).
- The order-id gate (the first draft's AC-1 to AC-6): not built, the
  owner chose the fallback.
- Number One in the Claude Code harness (`NO1_TOOLS`), the scheduled
  crew roles, lcars-cli, `report.py`, the crew notes' CHANGES path, the
  server's steward gate.
- A sandbox; other spellings of a denied path (`cd` into scripts/, a
  copy of the file): a guardrail against a page steering an engineer,
  not a wall (idea-brief A6).

## Blocking questions

None (the owner's tick of 12-08 answered Q1 and Q2).
