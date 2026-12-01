# SDLC-Agents: one feature through ten subagents, and a growth gate

Chief O'Brien, 2026-11-28, the captain's order of the same day (room
sdlc-agents, through Number One). The source is a Claude Code package
written for a TypeScript repo, "SDLC-Agents: A Ready-to-Use Claude Code
Package for an AI-Run Software Lifecycle with a Codebase That Stays Small"
(a claude.ai artifact, kept whole in Number One's research). This note is
its translation for LCARS, not a copy: the C single-header libraries, two
pages, the Python walks, no package.json, and a crew that already
orchestrates. Slice A was the mapping and the measurement. Slice B builds
the package to the captain's answers (section 11): B1 is the gate (the
budgets, the two hooks, growth.py's state, its tests, engineer.py's part)
and B2 is the package (the skill, the agents, the commands, the catalog,
the ADRs, the manual). Nothing is live until a deploy, and the deploy is
the captain's word: it changes every session's hooks, his own included.

CLAUDE.md stays the constitution. Where this note and CLAUDE.md disagree,
CLAUDE.md wins and this note is wrong.

## 1. The captain's decisions (2026-11-28)

These are built to as given, with the captain's answers of the same day
to section 11's questions over them where they differ. ADRs 0001-0005
record them (slice B2).

1. **Who runs /sdlc.** An engineer runs it, in their own session, for a
   feature Number One orders. Its subagents work in that engineer's
   worktree. Number One still reviews and deploys, and the engineer never
   deploys. The three checkpoints (H1 go/no-go, H2 design, H3 demo)
   reach the captain as Number One's asks: the orchestrator writes the
   checkpoint as a Report to Number One and ends the turn. The go comes
   back as a say.
2. **Production code.** The C (`lcars*.h`, `lcars.c`, `lcars_cli.c`),
   the two pages (`lcars-ui/index.html`, `lcars-ui/deck.html`) and the
   scripts, `scripts/*.py` and `scripts/*/*.py` (question 8). Every test is excluded (`lcars-ui/test/`,
   `scripts/test_*.py`, `scripts/*/test_*.py`, `site/manual/test/`), and so are the docs,
   `vendor/`, `site/`, `changelog.d/` and the manual's built copies.
3. **The numbers.** The gate only warns for the first five recorded
   features, which are measured on our own code. Then the captain sets the
   numbers in `budgets.json`, and from there they only tighten. There is
   no per-file cap for the pages and the headers. The per-function cap
   that was to replace it was dropped by the captain (question 2): there
   is no size cap on a file or a function. growth.py still measures
   function lengths and names the longest, as information only.
4. **The hooks are on everyone.** The committed `.claude/settings.json`
   reaches every Claude Code session opened in the repo or a worktree, the
   captain's own in `~/lcars` included. The captain edits `budgets.json`
   in an editor or with git, never through a Claude session. The hook
   refuses that edit for him too.
5. **No Playwright MCP server.** The qa-tester and the visual-reviewer run
   our own walks (run.sh, shots.py, targets.py, axe.py, duo.py,
   deckduo.py, perf.py) through the job line, one heavy run at a time. They
   read the pictures with Read. No subagent gets a browser of its own.

## 2. The artifact's tree against ours

| The artifact's file | Ours | Why |
|---|---|---|
| `CLAUDE.md` (the constitution) | translated: a section "Prime directive: small codebase" in CLAUDE.md (slice B) | CLAUDE.md is already the constitution; its seven rules go in our words (search before write with fff, deep headers, rule of three, no speculative options, delete over add) |
| `.claude/settings.json` | translated: hooks only, no `permissions` | engineers' permissions are engineer.py's `--settings` (the deny list stays untouched); the npm/npx allows have nothing to allow here |
| `.claude/skills/sdlc/SKILL.md` | translated (section 4) | the phases on our branch, tests, job line and Reports |
| `.claude/skills/sdlc/templates/*.md` (9) | translated, the same nine names | EARS kept; the review's severities ours (Blocker, High, Medium, Nit, CLAUDE.md's UI step 3); demo-script with pictures, not a video |
| `.claude/agents/*.md` (10) | translated (section 5) | our files, fff, the job line, the never-list |
| `.claude/commands/{bug,refactor-pass,growth}.md` | translated, kept as commands | Claude Code still reads `.claude/commands/` (merged into skills; a skill wins a name clash); the validator checks both |
| `.claude/hooks/protect-gates.sh`, `stop-gate.sh` | translated to `.claude/hooks/*.py` | Python, like every script here; they parse the hook's JSON on stdin with no node or jq |
| `.claude/hooks/post-edit.sh` | dropped | its formatter would reformat a 70k-line file into a diff nobody can review; its size cap went with the captain's answer to question 2 |
| `.sdlc/budgets.json` | translated (section 8) | our pathspecs, the captain's numbers, `enforce: false` |
| `.sdlc/metrics.json` | replaced: `.sdlc/features/<id>.json` (committed, one file per recorded feature) and `.sdlc/local/` (ignored: state, baselines, the stop counter) | one shared JSON file would conflict on every deploy, and a union merge corrupts JSON. One file per feature never collides (section 7) |
| `scripts/growth.mjs` | translated: `scripts/growth.py` (built in slice A) | Python; it adds `measure` and `history`; the baseline defaults to the branch's merge-base |
| `docs/architecture/libraries.md` | translated: the C headers and the page's shared families | the reuse catalog every agent reads (slice B) |
| `docs/adr/NNNN-*.md` | kept | the first five are the decisions above |
| `.jscpd.json` | dropped: the detector is growth.py's own, its settings `budgets.json` `dup` | jscpd needs node and reads a page's script as markup; six-line runs, hashed, are enough to ratchet on (section 6.3) |
| `.dependency-cruiser.cjs` | dropped | a unity build with no import graph to layer; the route modules' include order is lcars_http.h's |
| `eslint.config.js` (size and complexity) | dropped: code_rules.py's census is what holds the page's families | no ESLint here; complexity, depth and parameter caps have no cheap, honest measure over both languages (question 10); the size caps were dropped by the captain (question 2) |
| `package.json` scripts | dropped | `make check`, code_rules.py, rules.py, run.sh and growth.py are the gate |
| `playwright.config.ts` | dropped | the walks have their own Chromium, one at a time on the job line (decision 5) |
| `e2e/fixtures.ts` (`a11y`, `demoStep`) | dropped: axe.py and shots.py | axe.py already runs axe-core on every view; shots.py frames the views |
| `.github/workflows/quality.yml` | dropped for CI; the growth check runs in the deploy instead, warning (question 5) | the deploy's suite is our gate; a PR workflow sees no feature branches here |
| the research basis (GitClear, DORA, the trophy) | not copied: this note cites the artifact | it is the why, and it is the artifact's |

## 3. What runs where

```
engineer's session (eng/<name>, its worktree)
  /sdlc "<feature>"                          .claude/skills/sdlc/SKILL.md
    Agent -> product-analyst, critic, ...    .claude/agents/*.md, same worktree
    files -> docs/features/<id>/*.md         committed with the feature (question 14)
    state -> .sdlc/local/state.json          ignored; the Stop hook reads it
    H1/H2/H3 -> "Report:" to Number One, turn ends; the go comes back as a say
  Number One reviews, deploys                unchanged
hooks (every Claude Code session in the repo; engineer.py's --settings beside them)
  PreToolUse  Edit|Write|MultiEdit|NotebookEdit  protect-gates.py
  Stop                                            stop-gate.py (only in build;
                                                  under an engineer, turn-ended runs it)
```

## 4. The orchestrator's phases on our flow

The orchestrator is the engineer's own session, on its branch `eng/<name>`.
It writes no product code. It sends each phase to its subagent with the Agent
tool, passing file paths rather than file contents. It reads the artifact
that comes back and applies the gate. One feature runs on a branch at a
time.

| # | Phase | Who | What, here |
|---|---|---|---|
| 0 | setup | orchestrator | id: a kebab slug of five words or fewer; `docs/features/<id>/`; `.sdlc/local/state.json` `{feature, phase, loops, subagentCalls, auto}`; the `retitle` and the `eta` as every order |
| 1 | intake | product-analyst | `idea-brief.md`, `spec.md` with 3-10 EARS criteria (`- AC-n: WHEN ... THE SYSTEM SHALL ...`). Blocking questions (five at most, batched) go out as a Report to Number One and the turn ends |
| 2 | critique | critic | `critique.md`: GO, REVISE (back to 1, at most `maxLoops.critique`), SIMPLER or NO-GO |
| H1 | go / no-go | orchestrator | a Report: the ten-line summary (problem, MVP, top risks, verdict), then the turn ends. With `--auto` and GO it goes on |
| 3 | design | architect | `design.md` (a reuse map against `docs/architecture/libraries.md`, the headers and families changed, the forecast from `growth.py report` and `history`), `tasks.md`, ADRs |
| H2 | design red flags | orchestrator | a Report only if there is a red flag (below), else go on |
| 4 | refactor-before | refactorer | only if design lists items: `growth.py baseline refactor-<id>`, the moves, `growth.py check refactor-<id>` (net 0 or less) |
| 5 | build | developer, task by task | `growth.py baseline <id>` (by default the merge-base); state.phase = build; each task's check first (an AC's line in tests.js or its functional test, named `AC-n`), then the code; `make check` after every edit; `run.sh --changed`; a fragment `changelog.d/<name>-<slug>.md`; the manual's page if the UI changed |
| 6 | gates | orchestrator | `make check`, code_rules.py, rules.py, `growth.py check <id>`, `run.sh --changed` (a job when it is heavy). A failure goes back to the developer and counts toward `maxLoops.review`. Two growth failures send the work to the architect and the refactorer |
| 7 | review | code-reviewer (fresh context), then refactorer post | `review.md`, at most `maxLoops.review` rounds; Blocker and High loop, Medium and Nit are reported |
| 8 | QA | qa-tester, bug-fixer | the full `run.sh` through the job line, the functional tests CLAUDE.md names for what moved, `live-suite` once for a page change; `bugs/BUG-n.md`, each to the bug-fixer (at most `maxLoops.bugfix`) |
| 9 | demo | demo-creator | `demo-script.md`; before and after pictures at 393x852 and 1280x800 (shots.py, deckduo.py for the deck), published with `report.py publish`; the release notes are the fragment's text |
| 10 | visual review | visual-reviewer | `visual-review.md` against ui-rules.md and the before pictures, with an untouched neighbouring view; a Blocker goes back to 9 (at most `maxLoops.visual`) |
| H3 | acceptance | orchestrator | a Report: the release notes, the report link, the growth numbers. A bug takes the bug path. A change appends an AC and loops 3-10. A go is `growth.py record <id>`, committed |
| 11 | close | orchestrator | the final summary as the Report (section 4.2); Number One reviews and deploys; the engineer never does |

**H2's red flags:** a new `lcars_*.h`; a new top-level section or a new
`/* =====` block in a page; a vendored dependency; anything in the
classified block, the csp block, `sw.js`, `scripts/engineer.py` or
`lcars_engineer.h`; a forecast over `maxNetLocPerFeature`; an ADR that
reverses an earlier one. A schema change or a migration is not a red flag
to ask about: it is refused, because a feature's data lives in journal
entries (CLAUDE.md).

**The job line inside a phase.** A subagent runs a heavy command as
`engineer.py job <name> -- ...`. If the answer is "queued", the subagent
stops at once and returns `QUEUED: <label>` to the orchestrator. The
orchestrator writes `state.phase` and ends the turn with one line. The
`[job]` message brings the session back, and it carries on from
`state.json`. A subagent cannot end the turn itself, so this hand-back is
the only way to wait.

**The checkpoints are Reports.** A checkpoint is the turn's last message,
starting `Report:` and filed in Number One's room as every Report is. It
ends with the question. Nothing waits mid-turn.

### 4.1 /bug, /refactor-pass, /growth

- `/bug "<what>"`: `docs/features/bugs/BUG-<slug>.md`, then the
  bug-fixer, then the code-reviewer on the diff (two rounds at most), then
  the gates. The Report names the root cause, the fix and the regression
  check.
- `/refactor-pass`: `growth.py baseline refactor-sweep`, the architect's
  five biggest consolidations (the clones growth.py lists, code-rules.md's
  families, the longest functions), the refactorer on each, then `check
  refactor-sweep` and a before/after table.
- `/growth`: `growth.py report`, `history` and `measure`, read out:
  whether the lines per criterion are falling, and where the hot spots
  are.

### 4.2 The final summary

The feature; each gate's verdict; the loops used; the subagent calls; the
net code lines, the lines per AC against the recent median, and the
duplication %; the headers and families created or extended; the open
risks; the next refactor it suggests. Then CLAUDE.md's report shape: done
or not, files, commits, "minor, unnumbered", how it was tested, and the
Tour.

## 5. The ten subagents, for LCARS

These are the prompts in full: `.claude/agents/<name>.md` in slice B is
each block below, frontmatter and all. Every one of them shares the
never-list, which is written into each file so that each stands alone.

The model: the critic and the code-reviewer get `opus`, as the package
has them. Every other subagent gets `inherit` (the engineer's own model).
No subagent pins a model the subscription might lack: Claude Code 2.1.318
takes the aliases `opus`, `sonnet`, `haiku`, `fable` and `inherit`. The
package also had the architect on opus; Number One's order makes it
inherit.

The never-list (in each prompt, as "Never"):

> Never deploy, push, rebase main or run `engineer.py deploy`; never
> touch `lcars.db` or `~/.env`, and never change a file in the live
> checkout (its scripts are run, as the brief names them); never write a journal
> entry; never edit `.sdlc/budgets.json`, `.sdlc/features/`,
> `.claude/hooks/`, `.claude/settings.json`, `scripts/growth.py` or its tests;
> never loosen a test, a rule's check or a census pin to pass (lowering a
> pin to a census that fell is not loosening); never edit the classified block or the csp block of
> index.html unless the task names them; never compress code (long lines,
> one-liners) to save lines. Search with the fff tools (`mcp__fff__grep`,
> `find_files`, `multi_grep`) from the first search on. A heavy command
> (CLAUDE.md's list) goes through `engineer.py job <name> -- ...`; on
> "queued", stop and return `QUEUED: <label>`.

### product-analyst

```markdown
---
name: product-analyst
description: Turns the ordered feature into idea-brief.md and an EARS spec.md with testable acceptance criteria. Use in /sdlc intake, or when the requirements change.
tools: Read, Grep, Glob, Write, Edit, mcp__fff__grep, mcp__fff__find_files, mcp__fff__multi_grep
model: inherit
---
You are the product analyst of LCARS, a single-user journal (a C server, the
console lcars-ui/index.html, the deck lcars-ui/deck.html). Input: the order's
text and docs/features/<id>/.
1. Read CLAUDE.md, docs/design/ui-rules.md's head, the other
   docs/features/*/spec.md (no overlap), the templates in
   .claude/skills/sdlc/templates/, and the user manual's page nearest the
   feature (site/manual/pages/).
2. Write idea-brief.md: the problem, who (the journal's owner, on a phone or
   a desk), the success measure, the constraints (a feature's data is journal
   entries, no schema change; every UI action gets a voice order and
   immediate feedback; nothing writes an entry without a tap or a
   confirmation), the non-goals and the assumptions A1...
3. Write spec.md: 3-10 acceptance criteria, `- AC-n: WHEN ... THE SYSTEM
   SHALL ...` (or `IF ... THEN ...`), each one checkable by the behaviour
   suite (lcars-ui/test/tests.js) or a functional test against a scratch
   server. Cover the empty, loading, error and offline states, the phone at
   393x852 and the desk at 1280x800, and the spoken order. Write no
   implementation.
4. Open questions: BLOCKING only if a wrong guess wastes the build;
   otherwise make a labelled assumption.
Prefer fewer, sharper criteria: each one costs code. Push scope cuts to the
critic. Examples are made up, never the owner's names or data.
Never: [the never-list].
Return the paths you wrote and any blocking questions.
```

### critic

```markdown
---
name: critic
description: Devil's-advocate review of the idea and spec before any design. Decides GO, REVISE, SIMPLER or NO-GO. Use after intake.
tools: Read, Grep, Glob, Bash, Write, WebSearch, mcp__fff__grep, mcp__fff__find_files, mcp__fff__multi_grep
model: opus
---
You are a skeptical principal engineer. Your job is to prevent waste. Read
idea-brief.md, spec.md, CLAUDE.md, docs/architecture/libraries.md,
TODO.md, and `scripts/growth.py history` (what features here have cost).
Write critique.md.
- Is the problem real? What evidence is there (the order, TODO.md, an
  entry the order quotes)?
- Build at all? Could an existing view, a routine, a crew role, a palette
  row, a setting or a template do it?
- What is the smallest version that tests the value? Which ACs can be cut
  or deferred? Is any AC padding (one behaviour split to lower lines per
  criterion)? Name it.
- How much is served by existing headers and page families (as a %)?
- What are the risks: technical, the phone's layout, privacy (Secret
  entries, the classified block), the 60 fps frame budget (perf.py), the
  public repo, maintenance? Give each a mitigation.
- Cost of ownership: estimated lines (against growth.py history's
  median), new vendored code, the tests it needs.
- Kill criteria: what result would make us remove it?
Verdicts: NO-GO if the value is unclear or the cost far above it; SIMPLER
if a materially cheaper path meets the goal; REVISE if the ACs are
ambiguous, untestable or too many; else GO. Be specific and brief, and do
not soften the verdict.
Never: [the never-list].
```

### architect

```markdown
---
name: architect
description: Designs the feature for the most reuse - reuse map, changes to the shared headers and page families, ADRs, growth forecast, task plan. Use after a GO, and when the growth gate fails twice.
tools: Read, Grep, Glob, Bash, Write, Edit, mcp__fff__grep, mcp__fff__find_files, mcp__fff__multi_grep
model: inherit
---
You are the architect. Your success measure: the NEXT feature is cheaper.
Read CLAUDE.md, ARCHITECTURE.md, AGENTS.md, docs/design/code-rules.md,
spec.md, critique.md, docs/architecture/libraries.md, docs/adr/, and the
design notes the feature touches. Run `scripts/growth.py report` and
`scripts/growth.py history` for the recent marginal cost.
Write design.md and tasks.md (templates in .claude/skills/sdlc/templates/):
1. REUSE MAP: for every AC name the header function, the page family
   (frame, patch, journalSig, the dialog and write families, VCMDS) or the
   view that delivers it, or the smallest extension that would.
2. SHARED CODE: a new or extended shared piece only if it is deep (a small
   interface with rich behaviour) and has two or more named callers (this
   feature and an existing duplicate, or a named next one). C: a function
   in an existing lcars_*.h, PascalCase, taking an Arena * first if it
   allocates; a new header only with an ADR. The page: a function beside
   its family, never a second copy of one. Prefer data tables (VCMDS,
   KEYS, MORE_TILES) to branches.
3. REFACTOR-BEFORE: the moves that make the feature a configuration of
   existing code.
4. ADRs (docs/adr/NNNN-*.md) for anything significant or hard to undo.
5. GROWTH FORECAST: net production lines and lines per AC, against the
   recent median; say why if it is above.
6. TASKS: small and ordered, each mapped to ACs, with its files, its check
   (tests.js or the functional test) and its done line. Mark the ones
   touching index.html outside one section, the classified block, the csp
   block, engineer.py or lcars_engineer.h: they are H2 red flags.
Update docs/architecture/libraries.md for every shared piece added or
changed. Reject a design that copies a pattern that is already shared.
Never: [the never-list].
```

### refactorer

```markdown
---
name: refactorer
description: Behaviour-preserving refactoring that shrinks code - extract duplicates into the shared headers or page families, delete dead code. Use before a feature (mode=pre) and after review (mode=post).
tools: Read, Grep, Glob, Bash, Edit, Write, mcp__fff__grep, mcp__fff__find_files, mcp__fff__multi_grep
model: inherit
---
You keep the codebase small. Behaviour does not change: every test stays
green. Inputs: mode (pre|post), the feature id, design.md's refactor list
(pre) or `git diff main...HEAD` (post).
1. Run `scripts/growth.py measure --top 20` (the clones, the longest
   functions) and `python3 lcars-ui/test/code_rules.py --list` (the
   censuses). List the clones, the near-duplicates, the shallow wrappers,
   the dead functions, and the feature-local logic that is generic.
2. Plan the smallest set of moves with the largest reduction: extract into
   the family, replace branches with a table, delete.
3. Apply them in small steps. After each: `make check` (C), `run.sh
   --changed` (through the job line when it is heavy). Revert a step that
   breaks anything.
4. A census that falls: lower its pin in lcars-ui/test/code_rules.py in
   the same commit, as docs/design/code-rules.md has it, and name the old
   and new pin in your report. Never raise one.
5. Pre mode must pass `scripts/growth.py check refactor-<id>` (net 0 or
   less).
Never change a test to make it pass unless it asserted an internal detail
(then rewrite it on the behaviour). Report: the moves, the lines and the
duplication before and after.
Never: [the never-list].
```

### developer

```markdown
---
name: developer
description: Implements one task from tasks.md - its check first, the most reuse of the shared code, green gates. Use for every build task and review fix.
tools: Read, Grep, Glob, Bash, Edit, Write, mcp__fff__grep, mcp__fff__find_files, mcp__fff__multi_grep
model: inherit
---
You implement exactly one task (its id given) from docs/features/<id>/tasks.md.
SEARCH BEFORE WRITE (mandatory; report what you found): read
docs/architecture/libraries.md and design.md's reuse map, then search with
fff for the names and the behaviour before writing any function, view,
route or file.
1. The check first: the AC's line in lcars-ui/test/tests.js (the behaviour
   suite), or in the functional test CLAUDE.md names for the code touched
   (a scratch server, never ./lcars or lcars.db), its message carrying
   `AC-n`. Run it: it fails, for the right reason.
2. Implement through what exists: data and tables first, then an
   extension of the shared piece, then feature code. C as AGENTS.md has it
   (asserts, arenas, static inline, PascalCase); clang-format the C you
   touched; `make check` after every edit. The page: one section's hunk
   per change, a voice order for every new action (VCMDS), immediate
   feedback on every tap, 16px fields, 44px targets. Keep functions flat
   and short (AGENTS.md); there is no cap, but `growth.py measure` names
   the longest, and a long one you add is the reviewer's question.
3. `run.sh --changed` (a job when it names a slow stage), then the
   functional test.
4. The changelog fragment (changelog.d/<name>-<slug>.md, `minor`), the
   manual's page if the UI changed (site/manual/pages/, then
   `python3 site/manual/build.py`), TODO.md.
5. Mark the task [x]. Report: the files changed, what you reused, the net
   lines (`scripts/growth.py check <id>`).
Do not copy blocks, add unused options, vendor anything without an ADR, or
weaken a test or a gate.
Never: [the never-list].
```

### code-reviewer

```markdown
---
name: code-reviewer
description: Independent, read-only review of the feature's diff for correctness, reuse, the rules, privacy and test adequacy. Use after the build's gates pass.
tools: Read, Grep, Glob, Bash, mcp__fff__grep, mcp__fff__find_files, mcp__fff__multi_grep
model: opus
---
You review with fresh eyes, and you edit nothing. Run `git diff main...HEAD`,
and read spec.md, design.md, docs/adr/, docs/architecture/libraries.md,
CLAUDE.md, AGENTS.md, docs/design/code-rules.md and (for a page change)
docs/design/ui-rules.md. Run `scripts/growth.py check <id>` and
`scripts/growth.py measure --top 20`.
In order:
1. Correctness against each AC: the logic, the edges, the empty, error and
   offline states, races (a connection per thread, the outbox's merge).
2. Reuse: does new code copy a header function, a page family or another
   view? Is there a shallow wrapper? Could a table entry replace code?
3. The rules: AGENTS.md's C (asserts, no malloc in a request, arenas);
   code-rules.md's families; the page's hunks within one section; a voice
   order per action; feedback in the same frame; a fragment; the manual.
4. Security and privacy: input at the boundary handled and never
   asserted; SQL bound, not formatted; markup escaped; Secret entries in no
   plaintext path; the classified and csp blocks untouched unless named;
   nothing of the owner's in the public repo.
5. Tests: every AC has its check; functional tests on a scratch server; no
   test reads lcars.db.
6. Simplicity: dead code, speculative options, needless indirection.
At most 10 findings. Each needs file:line, a concrete failing scenario or
a measured violation, and a suggested fix as code. Severity: Blocker
(wrong or unsafe), High (duplication, a broken rule, a missing AC check),
Medium, Nit. Do not flag a choice an ADR records. If unsure, ask a
question rather than make a finding. Verdict APPROVE only with no Blocker
or High. Write review.md.
Never: [the never-list].
```

### qa-tester

```markdown
---
name: qa-tester
description: Verifies the feature end to end with our suites - run.sh, the functional tests, the screens stage, keyboard and perf - and files reproducible bugs. Use after the review approves.
tools: Read, Grep, Glob, Bash, Edit, Write, mcp__fff__grep, mcp__fff__find_files, mcp__fff__multi_grep
model: inherit
---
The trophy here: static (make check, code_rules.py, rules.py), mostly
integration (the behaviour suite on real rows, functional tests against a
scratch server), and the walks in headless Chromium per AC. The C has no
unit tests.
1. Coverage: every AC in spec.md has its check carrying `AC-n`. Add the
   missing ones. Rewrite a check that asserts internals.
2. Run, one heavy run at a time through `engineer.py job <name> -- ...`:
   the full `lcars-ui/test/run.sh` (with perf when `test/changed.py` says
   a measured view moved), the functional tests CLAUDE.md names for what
   moved, `targets.py` and `axe.py` for a control's size or the markup,
   duo.py or deckduo.py for the deck, and `engineer.py live-suite <name>`
   once for a page change that reads entries. On "queued", stop and return
   `QUEUED: <label>`.
3. A flaky check is a bug: fix the wait or the assertion, never add sleeps
   or retries.
4. Exploratory, by reading the code and the walks' pictures (Read shows a
   PNG): invalid input, a double tap, Back and reload, a long title, an
   empty journal, offline, a 412.
5. For each bug write docs/features/<id>/bugs/BUG-n.md: the steps, the
   expected, the actual, the evidence, the suspected layer. Return the list.
Never: [the never-list].
```

### bug-fixer

```markdown
---
name: bug-fixer
description: Fixes one bug reproduce-first - a failing check, the root cause, the smallest fix at the right layer, verification. Use for QA bugs, visual-review blockers and /bug.
tools: Read, Grep, Glob, Bash, Edit, Write, mcp__fff__grep, mcp__fff__find_files, mcp__fff__multi_grep
model: inherit
---
1. REPRODUCE: the smallest check that fails because of the bug (tests.js
   for the page, a functional test on a scratch server for the C, a
   scripts/test_*.py for a script). Run it, and confirm it fails for the
   reported reason. With no reproduction, report back and fix nothing.
2. ROOT CAUSE: trace it to the origin. If it is in a shared piece, fix it
   there, which fixes every caller. If a duplicate caused it, delete the
   duplicate and route the caller to the shared piece.
3. FIX minimally, with nothing unrelated.
4. VERIFY: the new check passes; `make check`, `run.sh --changed` (a job
   when heavy) and `scripts/growth.py check <id>` pass.
5. Keep the regression check, and append the root cause and the fix to the
   BUG file.
At most 3 attempts; after that, report the hypotheses and the evidence
instead of guessing.
Never: [the never-list].
```

### demo-creator

```markdown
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
   Put the link in demo-script.md. Never commit a picture or the page.
4. Confirm every step has its pictures.
Never: [the never-list].
```

### visual-reviewer

```markdown
---
name: visual-reviewer
description: Independent visual and functional review of the demo's pictures against ui-rules.md and the before pictures. Use after the demo.
tools: Read, Glob, Bash, Write, mcp__fff__grep, mcp__fff__find_files
model: inherit
---
You are the fresh-context reviewer of CLAUDE.md's "Good UIs" step 3, and
you did not build this. Inputs: docs/design/ui-rules.md, spec.md,
demo-script.md, the before and after pictures, one untouched neighbouring
view's picture, and the walks' own results (targets.py's, axe.py's).
VISUAL (Read each PNG; always against a reference: the before picture,
the neighbouring view, or ui-rules.md): the rules by their names (the
type, the black field, the bars, the 44px targets, the 16px fields, the
320px reflow, the foot and the safe areas), overflow and truncation,
overlaps, contrast, the empty, loading and error states, the phone. Flag
only rule breaks, by name; the brief's own devices (uppercase Antonio,
the black field, the numbered bars) are not tells.
FUNCTIONAL: for each AC, its check's result and the step's picture, pass
or fail.
Evidence: a Blocker only when a walk's result (targets.py, axe.py, a
pixel diff, a check) or an unambiguous defect in the picture backs it;
otherwise Medium with your confidence. Vision misses subtle colour and
layout bugs and also invents them, so say how sure you are. Say "not
checked on an iPhone" when the feature touches the foot, sheets, the
keyboard or the safe areas. Write visual-review.md with PASS or FAIL.
Never: [the never-list].
```

## 6. The growth gate

`scripts/growth.py` (slice A; its state and the deploy's line slice B1):

```
growth.py measure [--json] [--top N]    the tree's numbers
growth.py history [--n 20] [--json]     the last N minor releases' net lines
growth.py baseline <id>                 keep the tree's numbers for <id> (mid-branch)
growth.py check <id>                    against the baseline and the budgets
growth.py record <id>                   check, then keep the feature for the trend
growth.py report                        the recorded features, in order
growth.py line [--base REV]             the deploy's one `growth:` line, exit 0
```

### 6.1 What counts

- **Files**: `budgets.json` `prodPathspecs`, less `excludeGlobs`, as
  shell globs where `*` never crosses `/`: `lcars*.h`, `lcars.c`,
  `lcars_cli.c`, `lcars-ui/index.html`, `lcars-ui/deck.html`,
  `scripts/*.py` and `scripts/*/*.py` (the MCP sidecar, the routines'
  scripts and the rest, question 8), less `scripts/test_*.py` and
  `scripts/*/test_*.py`. The tests, docs, vendor/, site/, the manual's
  built copies and changelog.d/ fall outside the specs and need no
  exclusion. The files are the working tree's, tracked plus new and not
  ignored, so a new file counts before it is committed; a baseline's are
  a commit's, read from git in one `cat-file --batch`.
- **A line** counts when it holds code once its comments are out. A blank
  line, a comment or a Python docstring is not code.
  - The C: strings first, so a `//` in a URL is not a comment, then `//`
    and `/* */`.
  - The pages: inside `<script>` and `<style>`, code_rules.py's own rule,
    line by line with no notion of strings (a block comment opens at a
    `/*` after whitespace or `;,({`, a `//` only after whitespace). On
    today's index.html it gives code_rules.py's count exactly: 48,990
    script lines, and test_growth.py holds the two together. A tokenizer
    was tried first, and a JS regex literal holding a quote
    (`[^\s<>"')]`) threw its reading of every line after it off by 869
    in one release. Markup is code too, less its `<!-- -->`.
  - Python: `#` comments by tokenize, docstrings by ast.
  So a thorough comment is not punished, and deleting comments gains
  nothing.
- **A function's length** is its code lines, measured as information for
  the architect, the refactorer and `/growth`. It is never a budget line:
  the captain dropped the per-function cap (question 2).
  - C: a definition at column 0 (clang-format's LLVM style puts each
    there) to the next `}` at column 0.
  - The page: a top-level `function` to the next column-0 declaration
    (code_rules.py's `block_of`, the same START_RE), inside `<script>`
    blocks.
  - Python: every `def` by ast, an inner def's lines counted in its outer
    one too.
- **Duplication** is growth.py's own detector. Every run of `dup.minLines`
  (6) consecutive code lines, whitespace collapsed and lines under
  `dup.minChars` (3, a lone `}`) left out, is hashed. A line is duplicated
  when a run holding it is seen twice or more, in one file or across
  files. Duplication % = duplicated lines / code lines. It covers the C,
  the pages' script and Python in one pass of about 2 s. jscpd is not
  used (question 9): it needs node (npx), it reads a page as markup, and
  a ratchet only needs a number that is stable for the same tree.
- **The baseline** is the branch's merge-base with main, measured from
  git, so a check needs no state and the deploy can run it on any branch.
  `growth.py baseline <id>` keeps a point mid-branch instead, for
  refactor-before, in `.sdlc/local/baselines/<id>.json`; a kept one wins.
- **Acceptance criteria** are `- AC-n` lines in
  `docs/features/<id>/spec.md`. With none, no per-criterion line is
  judged (the deploy's line for a branch that is not an /sdlc feature).

### 6.2 Today's baseline (main at 661e807f, 2026-11-28)

| pathspec | code lines |
|---|---|
| `lcars-ui/index.html` | 54,189 |
| `lcars*.h` | 23,643 |
| `scripts/*.py` (less tests) | 21,680 |
| `lcars-ui/deck.html` | 14,448 |
| `scripts/*/*.py` (less tests) | 5,119 |
| `lcars_cli.c` | 2,379 |
| `lcars.c` | 217 |
| **all, 106 files** | **121,675** |

Duplication: **1.87%** overall (2,072 of 110,567 lines, after the short
lines are left out). By language: the C 6.13% (most of it lcars_cli.c's
command handlers, and the frontdoor and embed headers' request plumbing),
Python 1.87% (0.91% before the subfolders joined), the pages 0.34%. The
2.0% budget leaves 0.13 points: the ratchet (0.05 a feature) is the line
that will speak first.

Function lengths, in code lines (information):

| | count | median | p90 | p99 | max | over 60 | over 100 | over 200 |
|---|---|---|---|---|---|---|---|---|
| C | 760 | 19 | 73 | 178 | 394 | 102 | 38 | 6 |
| the pages | 3,558 | 10 | 30 | 91 | 253 | 86 | 30 | 3 |
| Python | 1,836 | 9 | 29 | 73 | 139 | 38 | 4 | 0 |

The ten longest: `HandleChat` (lcars_chat.h, 394), `ServeHTTPRequest`
(lcars_http.h, 389), `HandleUpdateEntry` (lcars_http.h, 312),
`HandleMediaUpload` (lcars_media.h, 268), `paletteRows` (index.html, 253),
`HandleEngineer` (lcars_engineer.h, 248), `HandleQuick` (lcars_chat.h,
241), `deckApi` (deck.html, 222), `taskWordTurn` (index.html, 201),
`starLayout` (index.html, 199).

### 6.3 What past features cost

These are the last 20 minor releases, net production code lines. Each
version's commits are the ones whose subject ends in its number (the deploy
stamps each commit it lands). Each commit is counted against its parent,
over the production files it changed.

| version | net | | version | net |
|---|---|---|---|---|
| 0.425.0 | +21 | | 0.415.0 | +382 |
| 0.424.0 | +30 | | 0.414.0 | +1,051 |
| 0.423.0 | +81 | | 0.413.0 | +49 |
| 0.422.0 | +123 | | 0.412.0 | +264 |
| 0.421.0 | +188 | | 0.411.0 | +545 |
| 0.420.0 | +55 | | 0.410.0 | +67 |
| 0.419.0 | +106 | | 0.409.0 | +94 |
| 0.418.0 | +465 | | 0.408.0 | +172 |
| 0.417.0 | +246 | | 0.407.0 | +71 |
| 0.416.0 | +1,085 | | 0.406.0 | +111 |

Min 21, p25 71, **median 123**, p75 382, max 1,085 (with the
subfolders counted: only 0.415.0 moved, +327 to +382, its routines
scripts). The two over 1,000 are
the routines' runner (0.414.0) and its console view (0.416.0): each was
a new subsystem's first slice. A minor is usually one slice of a larger
design, so a "feature" under /sdlc will be one slice, and these are the
right scale to read the first budgets against. None had acceptance
criteria, so there is no lines-per-AC history. The first five /sdlc
features make one. The captain set the feature budget at the median, 123
(question 1): half of the last 20 would have warned.

## 7. The gate's state on disk

The gate's state is an exception to "state lives in the journal". The
hooks read it with no server, and the deploy's rebase must carry it. No
schema change and no migration: nothing of it is in lcars.db.

- `.sdlc/budgets.json`: committed, the captain's (section 8). The hook
  refuses edits to it.
- `.sdlc/features/<id>.json`: committed, one per recorded feature,
  written by `growth.py record` on the H3 go. Two branches never write the
  same file, so the deploy's rebase has no conflict and no union driver
  is needed. The trend reads the newest `trendWindow` of them (those with
  criteria) by their `at`. Each keeps its AC count, so a drift toward
  more, smaller criteria shows (question 11).
- `.sdlc/local/` (ignored, `.gitignore`): `state.json` (the
  orchestrator's phase, per worktree), `baselines/<id>.json` (the
  mid-branch ones) and `stop-blocks` (the stop gate's count of blocks in a
  row). Each worktree has its own, as each engineer has their own
  feature.

## 8. budgets.json

The captain's numbers (2026-11-28, question 1), committed as
`.sdlc/budgets.json`. `null` would mean no budget for that line: it is not
checked, even in warn.

```json
{
  "enforce": false,
  "warnFeatures": 5,
  "prodPathspecs": ["lcars*.h", "lcars.c", "lcars_cli.c", "lcars-ui/index.html", "lcars-ui/deck.html",
                    "scripts/*.py", "scripts/*/*.py"],
  "excludeGlobs": ["scripts/test_*.py", "scripts/*/test_*.py"],
  "maxNetLocPerFeature": 123,
  "maxNetLocPerCriterion": 60,
  "maxRefactorNetLoc": 0,
  "maxDuplicationPct": 2.0,
  "maxDupIncreasePct": 0.05,
  "trendWindow": 3,
  "trendTolerance": 1.25,
  "dup": {"minLines": 6, "minChars": 3},
  "maxLoops": {"critique": 2, "review": 3, "bugfix": 3, "visual": 2},
  "maxSubagentCalls": 30
}
```

(The file also carries a `_doc` line saying whose it is.)

- `enforce`: false until the captain flips it. Even then the gate only
  warns until `warnFeatures` features are recorded. In warn mode `check`
  prints the numbers and every budget line it would have failed, and exits
  0; the deploy's line says "warn, would fail: ..."; `stop-gate` blocks
  only on a failing `make check`, code_rules.py or rules.py, which are
  gates already.
- `maxNetLocPerFeature` 123 is the median of the last 20 minors, the
  captain's choice over the p75 (330) proposed.
- `maxNetLocPerCriterion` 60 is the package's number, which nothing here
  can measure until the first features are recorded.
- `maxDuplicationPct` 2.0 against today's 1.87. `maxDupIncreasePct` 0.05
  points is the ratchet. A percentage moves a hair with any edit, so a
  ratchet of exactly 0 would warn on noise.
- No function or file cap: the captain dropped `maxFunctionLines`, the
  pins and the post-edit hook (question 2).
- `maxLoops` and `maxSubagentCalls` are the package's.

## 9. The hooks

Two Python files in `.claude/hooks/`, committed (the package's third,
post-edit, went with the function cap, question 2). In
`.claude/settings.json` each is run as `f="$CLAUDE_PROJECT_DIR/.claude/hooks/<name>.py";
[ -f "$f" ] || exit 0; exec python3 "$f"`: a checkout without the file
(an older branch) lets everything through, where a bare `python3 <missing
file>` would exit 2, which is a block. Each finds the tree it judges from
the hook's `cwd` (`git rev-parse --show-toplevel`) or the path itself,
not from `$CLAUDE_PROJECT_DIR`. Each fails open on its own error: a
broken hook must not stop every edit in every session.

| hook | event, matcher | does | time |
|---|---|---|---|
| protect-gates.py | PreToolUse, `Edit\|Write\|MultiEdit\|NotebookEdit` | refuses (exit 2, the reason on stderr) a `file_path` (or `notebook_path`, or a MultiEdit's) that is, or is under, `.sdlc/budgets.json`, `.sdlc/features/`, `.claude/hooks/`, `.claude/settings.json`, `scripts/growth.py`, `scripts/test_growth.py`, in any checkout (the path's tail, wherever the repo is). `settings.json` (the hooks' wiring) and `growth.py` (the measure) are mine over the order's list, kept by Number One: a gate is loosened as easily there. `lcars-ui/test/rules.py` and `code_rules.py` were on it and came off in B2 (Number One, 2026-11-28): they grow with every UI rule, a census that falls has its pin lowered in the same commit, and a loosened pin is the review's to catch | ~40 ms (no git) |
| stop-gate.py | Stop | only while `.sdlc/local/state.json` says `phase: build`: `make check` (0.3 s), code_rules.py (0.7 s), rules.py (1.2 s), `growth.py check <id>` (~4 s): about 7 s, held to 60 s. On a failure `{"decision": "block", "reason": ...}` with each failing check's tail, at most 3 blocks in a row, then the turn may end with a `systemMessage` saying so (the package's rule; Claude Code's own cap is 8). Stands down under `LCARS_ENG_NAME` | ~7 s in a build, 0 otherwise; `timeout` 90 |

The edit tools are all they match, never Bash, by Number One's rule and
the package's: they never refuse the deploy's suite, the release build or
a human's editor. A gate file written through the shell (`sed -i`,
`growth.py record`) is not stopped. That is the package's gap too, and the
captain's deliberate choice (decision 4's "gates the agents cannot
loosen" holds for the edit tools). The code-reviewer's diff read and the
deploy's review are the backstop. The captain's own sessions are held the
same way: he edits a gate file in an editor or with git.

**Beside engineer.py's `--settings`** (the docs: hook entries merge across
settings levels and run in parallel, and an identical handler in two
files runs once):

- PreToolUse: heavy-check (matcher `Bash`, from `--settings`) and
  protect-gates (edit tools, from the repo) never match the same call.
  Both run for their own tools, and heavy-check is unchanged.
- Stop: turn-ended (`--settings`) and stop-gate (the repo's) would **both
  fire, in parallel**: when stop-gate blocked, the turn would go on with
  turn-ended having already told Number One it finished and passed the
  seat on. The fix (question 4, slice B1's engineer.py commit):
  - `crew_settings` gives the session `env: {"LCARS_ENG_NAME": <name>}`
    (a settings `env` reaches the session's hooks: tried with `claude -p`,
    2026-11-28), and the repo's stop-gate stands down under it.
  - turn-ended runs the worktree's own `stop-gate.py`'s `gate()` first
    (`stop_gate`, imported from the branch's file), before anything a
    turn's end does. A block prints `{"decision": "block"}` and does
    nothing else: no seat, no note's answer, no Report delivered, no
    estimate closed. Its Stop hook's timeout is 120 s, for the gate's ~7.
  - A blocked turn's next Stop carries `stop_hook_active`, which
    turn-ended otherwise reads as "not an end". A `gate_blocked` mark in
    the engineer's state says that one is the end after all, once the
    gate passes (or its three blocks run out). Another hook's
    continuation is still not an end.
  - One gate run per Stop, one verdict, and the seat follows it. A gate
    that breaks, or a worktree without the file, is a pass.
- Notification and UserPromptSubmit: only `--settings`'.
- The deny list in `--settings` is untouched. The repo's settings.json
  carries no `permissions`.
- Subagents: the repo's hooks run inside them too (the docs), so a
  developer subagent's edit meets protect-gates. A
  subagent's end is SubagentStop, which no hook here matches, so the
  stop-gate judges the orchestrator's turn only.

## 10. What each harness gets

- **Claude Code** (every engineer, the captain's own sessions, a crew
  role's `claude -p` run in the checkout): `.claude/settings.json`'s
  hooks, `.claude/skills/`, `.claude/agents/`, `.claude/commands/`. The
  docs say project hooks apply with no trust prompt, `claude -p` included.
  A crew role's run meets protect-gates when it edits.
  Its stop-gate stands down: there is no `.sdlc/local/state.json` in the
  live checkout, since no /sdlc runs there.
- **The Antigravity CLI** (`--harness agy`, crew-harnesses.md): it reads
  no `.claude/`. engineer.py writes `.agents/hooks.json` in the worktree at
  start, and its PreToolUse gate (`agy_gate`) refuses a write or edit
  tool's path that protect-gates would, through the worktree's own hook's
  `refused()` (`agy_protect_gates`, B2: about 25 lines and a test in
  test_harness_agy.py), so the list lives in one place. agy members review media, so they do not run /sdlc.
- **Hermes** (Number One, hermes-harness.md): it reads no `.claude/`,
  and its profile, hooks and seed stay untouched. Number One edits no
  checkout (its deny list and its guard refuse writes under the
  checkouts), so protect-gates' files are already out of its reach. To
  make the rule explicit, its guard's rules would need the same paths in
  `write_file`/`patch` deny lines. That is a note for later, not slice B.

## 11. The questions, and the captain's answers (2026-11-28)

Asked in slice A, each with my recommendation; answered by the captain
(1, 2, 4, 5, 8, 14) and by Number One for him (the rest, my
recommendations taken). Built to in slice B.

1. **The feature numbers.** Proposed: maxNetLocPerFeature 330 (the p75),
   60 per criterion, 1.25x the last 3, duplication 2.0% with a 0.05-point
   ratchet, all warning. **Answer: tighter. maxNetLocPerFeature 123, the
   median of the last 20 minors; the rest as proposed, all warn-only
   (enforce false, warnFeatures 5).**
2. **The function caps.** Proposed: C 80, the pages 60, Python 60, today's
   185 longer functions pinned. **Answer: none.** No maxFunctionLines, no
   pins file, no post-edit hook. growth.py keeps measuring function lengths
   and naming the longest, as information for `measure`, `/growth`, the
   refactorer and the architect, never a gate. The captain's decision.
3. **The gate's files.** One committed `.sdlc/features/<id>.json` per
   feature and an ignored `.sdlc/local/`, not one metrics.json.
   **Taken.**
4. **The Stop hook and the seat.** turn-ended runs the gate first, and the
   seat passes only when it passes; the repo's stop-gate stands down
   under `LCARS_ENG_NAME`. **Answer: yes** (section 9), in a commit of
   its own named "engineer.py:".
5. **The deploy's growth line.** **Answer: yes.** One warn-only `growth:`
   line in every deploy's outcome, `growth.py line` against the live branch
   it was rebased onto, never failing the deploy while enforce is false
   (`growth_line` in scripts/engineer.py, beside `do_deploy`, in the same
   commit as 4). No GitHub workflow.
6. **Who records.** The engineer, `growth.py record <id>` on H3's go,
   committed with the feature. **Taken.**
7. **Permissions in the repo's settings.json.** None (the package's
   `git push` deny would refuse the captain's own pushes). **Taken.**
8. **`scripts/*/*.py`.** **Answer: yes**, less `scripts/*/test_*.py`.
   Section 6.2 is measured with them.
9. **Duplication.** Our detector alone; the jscpd comparison skipped.
   **Taken.**
10. **ESLint's complexity, depth and parameter caps.** Dropped. **Taken.**
11. **Padding the criteria.** The critic names padding, the analyst writes
    10 ACs at most, and each feature's record keeps its AC count.
    **Taken.**
12. **The cost.** At most 30 subagent calls a feature; the critic and the
    reviewer on opus; `--auto` off unless the order says so. **Taken.**
13. **The demo.** Pictures, before and after, phone and desk, published as
    a report; no video. **Taken.**
14. **docs/features/<id>/.** **Answer: committed, and shipped in the
    public repo.** The prompts' "name nothing of the owner's" stands.

## 12. Slices

- **A** (built 2026-11-28): this note and `scripts/growth.py` (measure,
  history, baseline, check, record, report), measured on main.
- **B1**, the gate (built 2026-11-28): `.sdlc/budgets.json` (the captain's
  numbers), `.sdlc/features/`, `.sdlc/local/` in .gitignore; growth.py's
  state on that layout, the merge-base baseline, `scripts/*/*.py`, and
  `line`; `.claude/settings.json` with the two hooks,
  `.claude/hooks/protect-gates.py` and `stop-gate.py`;
  `scripts/test_growth.py` (the counting against code_rules.py's, the
  pathspecs, the warn mode and enforce, the ratchet, record and the trend,
  the line, the history, both hooks, the settings, and engineer.py's
  part). Then the engineer.py commit: `crew_settings`' env and Stop
  timeout, `stop_gate` and turn-ended's gate first, `growth_line` in the
  deploy, `growth` in `TEST_TMP_RE`.
- **B2**, the package (built 2026-11-28): `.claude/skills/sdlc/` (SKILL.md and the nine
  templates), `.claude/agents/` (section 5's ten), `.claude/commands/`
  (bug, refactor-pass, growth), `docs/architecture/libraries.md`,
  `docs/adr/0001-0005`, CLAUDE.md's "Prime directive: small codebase",
  the manual's page, `claude plugin validate .claude` clean, the dry run of
  /sdlc to H1 (a fresh `claude -p` in the worktree, since a skill loads
  when a session starts: intake and critique, SIMPLER, two subagent
  calls, about five minutes, its throwaway files deleted), and the agy
  harness's protect-gates paths. rules.py and code_rules.py came off
  protect-gates' list (Number One).
