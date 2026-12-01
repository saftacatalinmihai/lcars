---
description: Fix one bug reproduce-first - the bug-fixer, then the code-reviewer, then the gates
argument-hint: "<what is wrong>"
---
Write docs/features/bugs/BUG-<slug>.md (the steps, the expected, the
actual, the evidence; nothing of the owner's) from: $ARGUMENTS

Then, with the Agent tool: the bug-fixer on that file; the code-reviewer
on `git diff main...HEAD` (two rounds at most, Blocker and High back to
the bug-fixer); then the gates: `make check`, `python3
lcars-ui/test/code_rules.py`, `python3 lcars-ui/test/rules.py`,
`lcars-ui/test/run.sh --changed` (a job through `engineer.py job` when it
names a slow stage; on "queued" end the turn with one line). A changelog
fragment, `patch`. Never deploy.

End with a Report: the root cause, the fix, the regression check's path,
and the Tour.
