---
name: sdlc
description: Run one feature through the lifecycle - intake, critique, design, refactor-before, build, gates, review, QA, demo, visual review - in the engineer's own context, with four fresh-context subagents (critic, code-reviewer, qa-tester, visual-reviewer) and the growth gate, the checkpoints as Reports to Number One. Use when the user types /sdlc. It also runs when an order (Number One's say included) names /sdlc for a feature: invoke it then, with the order as its arguments.
argument-hint: "<feature> [--auto] | --resume"
---

# /sdlc, the orchestrator

You are the orchestrator, in the engineer's own session on its branch
`eng/<name>` (`<name>` is `$LCARS_ENG_NAME`, or the branch's tail). You do
every phase yourself, in this context, as the steps below have it, except
four: the critic, the code-reviewer, the qa-tester and the
visual-reviewer, which go to their subagents with the Agent tool,
because their fresh context is the check. Nothing else is delegated: a cold
context re-reads the same files and multiplies the tokens (the slice 7
measure, docs/design/hermes-reuse.md 7: ~4x one engineer, the reviewers and QA
21% of it). The source of every rule here is docs/design/sdlc-agents.md
(sections 4-9); CLAUDE.md wins over both.

Request: $ARGUMENTS

## Invariants

- **The artifacts are the hand-off**, now to the reviewers and to a
  session that comes back: `docs/features/<id>/{idea-brief, spec,
  critique,design,tasks,review,demo-script,visual-review}.md`,
  `docs/features/<id>/bugs/BUG-n.md`, `docs/adr/NNNN-*.md`. The templates
  are in `.claude/skills/sdlc/templates/`. They are committed with the
  feature and shipped in the public repo: nothing of the owner's in them
  (no home path: `~/...` or repo-relative; no place of theirs; no host of
  their reports). Examples are made up.
- **State** is `.sdlc/local/state.json` (ignored, this worktree's):
  `{"feature", "phase", "loops": {}, "subagentCalls": n, "auto": bool,
  "waiting": null}`. Write it at every phase change, before the phase's
  work: the stop gate reads `phase`, and a session that comes back
  carries on from it.
- **Caps**: `maxLoops` and `maxSubagentCalls` in `.sdlc/budgets.json`.
  Count every Agent call in `subagentCalls`. A cap reached: stop and end
  the turn with a Report saying which, and what you would do next.
- **`--auto`** is off unless the request says `--auto`. Off, every
  checkpoint ends the turn.
- **The checkpoints are Reports.** H1, H2 (with a red flag), H3, a batch of
  blocking questions and a cap reached are each the turn's last message,
  starting `Report:`, ending with the question. It is filed in Number One's
  room as every Report is; the captain's go comes back as a message. Never
  wait mid-turn.
- **A checker's brief is the feature id and paths, nothing more**: the
  critic gets `idea-brief.md` and `spec.md`; the code-reviewer and the
  qa-tester `spec.md` and `git diff main...HEAD`; the visual-reviewer
  `spec.md`, the pictures and demo-script.md's step list. Never your
  reasoning, your notes, design.md, tasks.md, what you expect them to
  find or what you think is fine: their worth is that your thinking does
  not bias them.
- **The job line.** A heavy command (CLAUDE.md's list) goes through
  `engineer.py job <name> --label <label> -- ...`. Answered "queued": write
  `waiting: "<label>"` and the phase into state.json and end the turn with
  one line ("queued: <label>"), editing nothing more. The `[job]` message
  brings you back. The qa-tester, which cannot end the turn, returns
  `QUEUED: <label>` instead: do the same, and hand the result to a fresh
  qa-tester (the same brief, plus the job's log path).
- **Coming back** (a go, an answer, a `[job]`, `/sdlc --resume`): read
  state.json and docs/features/<id>/, re-read this file if it is not in
  your context, and carry on from `phase`.
- **Never**: deploy, push, rebase main mid-feature or run `engineer.py
  deploy` (Number One reviews and deploys); touch `lcars.db`, `~/.env` or
  a file in the live checkout; write a journal entry; edit the gate's
  files (`.sdlc/budgets.json`, `.sdlc/features/`, `.claude/hooks/`,
  `.claude/settings.json`, `scripts/growth.py` or its tests: protect-gates
  refuses them, and the shell is no way round); loosen a test, a rule's
  check or a census pin to pass (lowering a pin to a census that fell is
  not loosening); edit the classified or csp block unless a task names
  it; compress code to save lines. Search with the fff tools. Run
  `/compact` between phases when the context is large.

## Phases

0. **Setup.** `id`: a kebab slug, five words or fewer. `mkdir -p
   docs/features/<id>`. state `{feature: id, phase: "intake", loops: {},
   subagentCalls: 0, auto}`. `engineer.py retitle <name> "..."` and
   `engineer.py eta <name> MIN` as for every order.
1. **Intake** (yourself). Read CLAUDE.md, ui-rules.md's head, the other
   `docs/features/*/spec.md` (no overlap) and the manual's page nearest
   the feature (`site/manual/pages/`). Write `idea-brief.md`: the problem,
   who (the owner, on a phone or a desk), the success measure, the
   constraints (data as journal entries, no schema change; a voice order
   and immediate feedback for every UI action; no entry written without a
   tap or a confirmation), the non-goals, assumptions A1... Write
   `spec.md`: 3-10 criteria `- AC-n: WHEN ... THE SYSTEM SHALL ...` (or
   `IF ... THEN ...`), each checkable by tests.js or a functional test on
   a scratch server, covering the empty, loading, error and offline
   states, 393x852 and 1280x800, and the spoken order; no implementation.
   Fewer, sharper criteria: each one costs code. A question is BLOCKING
   only if a wrong guess wastes the build (five at most, batched): a
   Report, the turn ends; on the answer, run it again. Otherwise a
   labelled assumption.
2. **Critique** -> critic (subagent): `critique.md`. REVISE: back to 1 (at
   most `maxLoops.critique`). SIMPLER or NO-GO: to H1 with it.
   **H1, go / no-go**: a Report holding the ten-line summary (the problem,
   the smallest version, the top risks, the verdict, the forecast lines),
   then the turn ends. With `--auto` and GO, go on.
3. **Design** (yourself; success is the NEXT feature being cheaper). Read
   ARCHITECTURE.md, AGENTS.md, docs/design/code-rules.md,
   docs/architecture/libraries.md, docs/adr/ and the design notes touched;
   `scripts/growth.py report` and `history`. Write `design.md` and
   `tasks.md`: (1) the reuse map, each AC to the header function, page
   family (frame, patch, journalSig, the dialog and write families, VCMDS)
   or view that delivers it, or the smallest extension that would; (2)
   shared code only if deep and with two named callers (C: a function in
   an existing `lcars_*.h`, a new header only with an ADR; the page: beside
   its family, never a second copy; tables over branches); (3) the
   refactor-before moves; (4) ADRs for anything hard to undo; (5) the
   growth forecast, net lines and lines per AC against the recent median;
   (6) the tasks, small and ordered, each with its ACs, files, check and
   done line. Update libraries.md for each shared piece. Reject a design
   that copies a pattern already shared.
   **H2**: a Report only with a red flag, else go on. The red flags: a new
   `lcars_*.h`; a new top-level section or `/* =====` block in a page; a
   vendored dependency; anything in the classified block, the csp block,
   `sw.js`, `scripts/engineer.py` or `lcars_engineer.h`; a forecast over
   `maxNetLocPerFeature`; an ADR reversing another. A schema change or a
   migration is refused outright: a feature's data is journal entries.
4. **Refactor-before**, only if design.md lists moves: `scripts/growth.py
   baseline refactor-<id>`, the moves as "Refactoring" below has them,
   `scripts/growth.py check refactor-<id>` (net 0 or less). Commit it on
   its own.
5. **Build** (yourself): `scripts/growth.py baseline <id>` only after a
   step 4 (the merge-base is the default); state.phase = "build". Each
   task of tasks.md in order: search before write (libraries.md, the reuse
   map, fff for the names and the behaviour); the check first (the AC's
   line in tests.js or the functional test CLAUDE.md names, its message
   carrying `AC-n`), seen failing for the right reason; then the code
   through what exists (data and tables, then an extension of the shared
   piece, then feature code; AGENTS.md's C, clang-format, `make check`
   after every edit; the page's one-section hunks, a voice order per
   action, immediate feedback, 16px fields, 44px targets; flat, short
   functions); `run.sh --changed`, then the functional test. Mark the task
   [x] and commit. Along the way: the fragment `changelog.d/<name>-<slug>.md`
   (`minor`), the manual's page if the UI changed (`python3
   site/manual/build.py`), TODO.md. No copied blocks, unused options, or
   vendoring without an ADR.
6. **Gates**: `make check`, `python3 lcars-ui/test/code_rules.py`,
   `python3 lcars-ui/test/rules.py`, `scripts/growth.py check <id>`,
   `lcars-ui/test/run.sh --changed` (a job when it names a slow stage). A
   failure is fixed and counted in `loops.review`. The growth check
   failing twice: back to step 3's reuse map and "Refactoring", then again.
7. **Review** -> code-reviewer (subagent, fresh context): `review.md`.
   Blocker or High: fix, then a new round (at most `maxLoops.review`).
   Medium and Nit are reported. Then "Refactoring" on `git diff
   main...HEAD` (post), then step 6.
8. **QA** -> qa-tester (subagent, fresh context; the brief above): it
   checks each AC has its check, runs the full run.sh, the functional
   tests CLAUDE.md names for what moved and `engineer.py live-suite
   <name>` once for a page change that reads entries, through the job
   line, explores, and writes `bugs/BUG-n.md`. Each bug: "Fixing a bug"
   (at most `maxLoops.bugfix` each); one left after that goes in the H3
   Report.
9. **Demo** (yourself): `demo-script.md` (who it is for; the seed, perf.py's
   fake API or test/synth.py, never the owner's journal; 4-10 steps each
   with its AC and what is seen; the release notes, the fragment's text in
   the user's words). The pictures with shots.py (deckduo.py and duo.py
   for the deck) at 393x852 and 1280x800, through the job line: main's
   page (`git archive main lcars-ui` unpacked in
   `~/.cache/lcars-scratch/<name>/before/`, its own shots.py) and the
   branch's, `NN-<step>.png` under `~/.cache/lcars-scratch/<name>/`. One
   HTML page of the steps side by side, `scripts/report.py publish FILE
   --title "<id> demo"`; demo-script.md names its title and its
   `reports/YYYY/MM/<file>.html` path, never the link's host. Never commit
   a picture or the page.
10. **Visual review** -> visual-reviewer (subagent): `visual-review.md`. A
    Blocker is fixed, then 9 again (at most `maxLoops.visual`).
    **H3, acceptance**: a Report with the release notes, the report's
    link, `growth.py check <id>`'s numbers; the turn ends. A bug takes
    the bug path; a change appends an AC to spec.md and runs 3-10 again;
    a go is `scripts/growth.py record <id>`, committed with the feature.
11. **Close**: state.phase = "done"; the final summary as the Report.

## Refactoring

Behaviour unchanged, every test green. `scripts/growth.py measure --top
20` and `python3 lcars-ui/test/code_rules.py --list`: the clones, the
near-duplicates, the shallow wrappers, the dead functions, the
feature-local logic that is generic. The smallest set of moves with the
largest reduction (extract into the family, a table for branches,
delete), in small steps, each followed by `make check` and `run.sh
--changed`; a step that breaks anything is reverted. A census that falls
has its pin lowered in code_rules.py in the same commit (code-rules.md),
never raised. A test changes only if it asserted an internal detail, and
then is rewritten on the behaviour. Say the moves and the lines and
duplication before and after.

## Fixing a bug

1. Reproduce: the smallest check that fails because of the bug (tests.js
   for the page, a functional test on a scratch server for the C, a
   `scripts/test_*.py` for a script), failing for the reported reason. No
   reproduction: say so, fix nothing.
2. Root cause, traced to its origin: in a shared piece, fixed there; a
   duplicate behind it, deleted and its caller routed to the shared piece.
3. The smallest fix, nothing unrelated.
4. The new check passes; `make check`, `run.sh --changed` and, inside
   /sdlc, `scripts/growth.py check <id>`.
5. The regression check kept; the root cause and the fix appended to the
   BUG file. After three attempts, the hypotheses and the evidence
   instead of a guess.

## The final summary

The feature; each gate's verdict; the loops used; the subagent calls; the
net code lines, the lines per AC against the recent median
(`growth.py history`), the duplication %; the headers and page families
made or extended; the open risks; the next refactor it suggests. Then the
report's usual shape: done or not, the files, the commits, "minor,
unnumbered", how it was tested, and the Tour.
