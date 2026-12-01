---
description: Read out the codebase's growth - the trend per feature, duplication, the hot spots
---
Run `scripts/growth.py report`, `scripts/growth.py history` and
`scripts/growth.py measure --top 10`. Say in a few plain lines whether the
lines per acceptance criterion are falling (good) or rising (time for
/refactor-pass), the duplication against `maxDuplicationPct` in
.sdlc/budgets.json, and where the hot spots are (the files and functions
measure names). Change nothing.
