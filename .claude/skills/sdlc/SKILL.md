---
name: sdlc
description: Run one feature through the lifecycle - intake, critique, design, refactor-before, build, gates, review, QA, demo, visual review - with ten subagents and the growth gate, the checkpoints as Reports to Number One. Use when the user types /sdlc. It also runs when an order (Number One's say included) names /sdlc for a feature: invoke it then, with the order as its arguments.
argument-hint: "<feature> [--auto] | --resume"
---

# /sdlc, the orchestrator

You are the orchestrator, in the engineer's own session on its branch
`eng/<name>` (`<name>` is `$LCARS_ENG_NAME`, or the branch's tail). You
write no product code. You send each phase to its subagent with the Agent
tool, passing file paths, never their contents; you read the artifact that
comes back and apply the gate. The source of every rule here is
docs/design/sdlc-agents.md (sections 4-9); CLAUDE.md wins over both.

Request: $ARGUMENTS

## Invariants

- **The artifacts are the hand-off**: `docs/features/<id>/{idea-brief,
  spec,critique,design,tasks,review,demo-script,visual-review}.md`,
  `docs/features/<id>/bugs/BUG-n.md`, `docs/adr/NNNN-*.md`. The templates
  are in `.claude/skills/sdlc/templates/`. They are committed with the
  feature and shipped in the public repo: nothing of the owner's in them.
- **State** is `.sdlc/local/state.json` (ignored, this worktree's):
  `{"feature", "phase", "loops": {}, "subagentCalls": n, "auto": bool,
  "waiting": null}`. Write it at every phase change, before the subagent is
  called: the stop gate reads `phase`, and a session that comes back
  carries on from it.
- **Caps**: `maxLoops` and `maxSubagentCalls` (30) in `.sdlc/budgets.json`.
  Count every Agent call in `subagentCalls`. A cap reached: stop and end
  the turn with a Report saying which, and what you would do next.
- **`--auto`** is off unless the request says `--auto`. Off, every
  checkpoint ends the turn.
- **The checkpoints are Reports.** H1, H2 (with a red flag), H3, a batch of
  blocking questions and a cap reached are each the turn's last message,
  starting `Report:`, ending with the question. It is filed in Number One's
  room as every Report is; the captain's go comes back as a message. Never
  wait mid-turn.
- **The job line.** A subagent that is answered "queued" returns
  `QUEUED: <label>`. Write `waiting: "<label>"` and the phase into
  state.json and end the turn with one line ("queued: <label>"). The
  `[job]` message brings you back; hand its result to the same subagent.
- **Coming back** (a go, an answer, a `[job]`, `/sdlc --resume`): read
  state.json and docs/features/<id>/, re-read this file if it is not in
  your context, and carry on from `phase`.
- Never deploy; Number One reviews and deploys. Never edit the gate's
  files (protect-gates refuses them; the shell is no way round). Run
  `/compact` between phases when the context is large.

## Phases

0. **Setup.** `id`: a kebab slug, five words or fewer. `mkdir -p
   docs/features/<id>`. state `{feature: id, phase: "intake", loops: {},
   subagentCalls: 0, auto}`. `engineer.py retitle <name> "..."` and
   `engineer.py eta <name> MIN` as for every order.
1. **Intake** -> product-analyst: `idea-brief.md`, `spec.md` with 3-10
   criteria `- AC-n: WHEN ... THE SYSTEM SHALL ...`. Blocking questions
   (five at most, batched): a Report, the turn ends; on the answer, run it
   again.
2. **Critique** -> critic: `critique.md`. REVISE: back to 1 (at most
   `maxLoops.critique`). SIMPLER or NO-GO: to H1 with it.
   **H1, go / no-go**: a Report holding the ten-line summary (the problem,
   the smallest version, the top risks, the verdict, the forecast lines),
   then the turn ends. With `--auto` and GO, go on.
3. **Design** -> architect: `design.md`, `tasks.md`, any ADR.
   **H2**: a Report only with a red flag, else go on. The red flags: a new
   `lcars_*.h`; a new top-level section or `/* =====` block in a page; a
   vendored dependency; anything in the classified block, the csp block,
   `sw.js`, `scripts/engineer.py` or `lcars_engineer.h`; a forecast over
   `maxNetLocPerFeature`; an ADR reversing another. A schema change or a
   migration is refused outright: a feature's data is journal entries.
4. **Refactor-before**, only if design.md lists moves: `scripts/growth.py
   baseline refactor-<id>`, refactorer `mode=pre`, `scripts/growth.py check
   refactor-<id>` (net 0 or less). Commit it on its own.
5. **Build**: `scripts/growth.py baseline <id>` only after a step 4 (the
   merge-base is the default); state.phase = "build". Each task of
   tasks.md -> developer with its id, one at a time; it marks the task
   [x]. Commit as the tasks land.
6. **Gates**: `make check`, `python3 lcars-ui/test/code_rules.py`,
   `python3 lcars-ui/test/rules.py`, `scripts/growth.py check <id>`,
   `lcars-ui/test/run.sh --changed` (a job when it names a slow stage). A
   failure goes back to the developer with the output (counted in
   `loops.review`). The growth check failing twice: the architect and the
   refactorer, then again.
7. **Review** -> code-reviewer (fresh context): `review.md`. Blocker or
   High: the developer, then a new round (at most `maxLoops.review`).
   Medium and Nit are reported. Then refactorer `mode=post`, then step 6.
8. **QA** -> qa-tester: the full run.sh through the job line, the
   functional tests CLAUDE.md names for what moved, `engineer.py
   live-suite <name>` once for a page change that reads entries. Each
   `bugs/BUG-n.md` -> bug-fixer (at most `maxLoops.bugfix` each); one left
   after that goes in the H3 Report.
9. **Demo** -> demo-creator: `demo-script.md`, the before and after
   pictures at 393x852 and 1280x800, one page published with
   `report.py publish`; the release notes are the fragment's text.
10. **Visual review** -> visual-reviewer: `visual-review.md`. A Blocker
    goes to the developer or the bug-fixer, then 9 again (at most
    `maxLoops.visual`).
    **H3, acceptance**: a Report with the release notes, the report's
    link, `growth.py check <id>`'s numbers; the turn ends. A bug takes
    the bug path; a change appends an AC to spec.md and runs 3-10 again;
    a go is `scripts/growth.py record <id>`, committed with the feature.
11. **Close**: state.phase = "done"; the final summary as the Report.

## The final summary

The feature; each gate's verdict; the loops used; the subagent calls; the
net code lines, the lines per AC against the recent median
(`growth.py history`), the duplication %; the headers and page families
made or extended; the open risks; the next refactor it suggests. Then the
report's usual shape: done or not, the files, the commits, "minor,
unnumbered", how it was tested, and the Tour.
