# ADR 0004: The gate's two hooks run in every session

- **Status**: accepted
- **Date**: 2026-11-28, the captain
- **Context**: a gate an agent can edit is no gate. Claude Code reads the
  committed `.claude/settings.json` in every session opened in the repo or
  a worktree.
- **Decision**: two hooks, committed, on everyone, the captain's own
  sessions included. `protect-gates.py` (PreToolUse on Edit, Write,
  MultiEdit, NotebookEdit) refuses edits to `.sdlc/budgets.json`,
  `.sdlc/features/`, `.claude/hooks/`, `.claude/settings.json`,
  `scripts/growth.py` and `scripts/test_growth.py`. `stop-gate.py` (Stop)
  holds a turn while `.sdlc/local/state.json` says build and `make check`,
  code_rules.py or rules.py fail, three blocks at most; under an engineer
  (`LCARS_ENG_NAME`) it stands down and engineer.py's turn-ended runs it
  first, so the seat passes only when it passes. Neither matches Bash: the
  deploy, the release build and a person's editor are never refused. No
  `permissions` in the repo's settings. The captain changes a gate file in
  an editor or with git.
- **Alternatives considered**: the package's third hook, post-edit (a
  formatter and a size cap; dropped with the function caps); the hooks in
  engineer.py's `--settings` only (the captain's and the crew's sessions
  would be outside them).
- **Consequences**: + no Claude session loosens a gate through the edit
  tools. - The shell is the known gap (`sed -i` is not stopped); the
  review is the backstop. A broken hook fails open.
- **Revisit when**: Claude Code offers a path rule for Bash, or the
  shell gap is used.
