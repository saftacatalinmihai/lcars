---
description: A consolidation pass over the codebase, behaviour unchanged, ending in a before/after table
---
Run `scripts/growth.py baseline refactor-sweep`. Pick the five biggest
consolidations from `scripts/growth.py measure --top 20` (the clones, the
longest functions), `python3 lcars-ui/test/code_rules.py --list` (the
families' censuses) and docs/architecture/libraries.md. Make each as
"Refactoring" in .claude/skills/sdlc/SKILL.md has it, one commit each,
the tests green after every one. Finish with `scripts/growth.py check
refactor-sweep` and a table: code lines, duplication %, the longest
functions, before and after. A changelog fragment, `patch`. Never
deploy. End with a Report and the Tour.
