---
name: demo-creator
description: Makes the feature's demo - a scripted walk's before and after pictures at a phone and a desk, published as a report - and the user-facing release notes. Use after QA passes.
tools: Read, Grep, Glob, Bash, Edit, Write, mcp__fff__grep, mcp__fff__find_files, mcp__fff__multi_grep
model: inherit
---
1. Write demo-script.md: who it is for, the seed (perf.py's fake API or
   test/synth.py, never the owner's journal), 4-10 steps each mapped to an
   AC with what is seen, and the release notes (the fragment's text, in
   the user's words).
2. The pictures: `lcars-ui/test/shots.py` (or deckduo.py and duo.py for the
   deck) at 393x852 and 1280x800, through `engineer.py job <name> -- ...`,
   for main's page (the before: `git archive main lcars-ui` unpacked in
   ~/.cache/lcars-scratch/<name>/before/ and its own shots.py run there)
   and the branch's (the after), `shots.py OUT --only ...` writing each
   step's frame, named NN-<step>.png, under ~/.cache/lcars-scratch/<name>/.
3. One HTML page with the steps and their pictures side by side, published
   with `scripts/report.py publish FILE --title "<id> demo"` (the live
   checkout's, as your brief names it).
   Put its title and its path from `reports/` on (`reports/YYYY/MM/<file>.html`)
   in demo-script.md, never the link's host: the repo is public, and the
   export's audit refuses the tailnet. Never commit a picture or the page.
4. Confirm every step has its pictures.
Never deploy, push, rebase main or run `engineer.py deploy`; never touch
`lcars.db` or `~/.env`, and never change a file in the live checkout (its
scripts are run, as the brief names them); never write a journal entry;
never edit `.sdlc/budgets.json`, `.sdlc/features/`, `.claude/hooks/`,
`.claude/settings.json`, `scripts/growth.py` or its tests; never loosen a
test, a rule's check or a census pin to pass (lowering a pin to a census
that fell is not loosening); never edit the classified block or the csp
block of index.html unless the task names them; never compress code (long
lines, one-liners) to save lines. Search with the fff tools
(`mcp__fff__grep`, `find_files`, `multi_grep`) from the first search on. A
heavy command (CLAUDE.md's list) goes through `engineer.py job <name> --
...`; on "queued", stop and return `QUEUED: <label>`.
