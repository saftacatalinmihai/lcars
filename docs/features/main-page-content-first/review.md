# Review: the main page, content first (round 1)

**Verdict: APPROVE** (no Blocker or High; two Medium and four Nit below)

Reviewed: `git diff main..HEAD` (5a8221db..badfc5ef), against spec.md
AC-1..AC-9, design.md, CLAUDE.md, AGENTS.md and ui-rules.md, with my own
reading of the code. No heavy command was run.

| # | Severity | file:line | the failing scenario or measured break | suggested fix (code) |
|---|---|---|---|---|
| 1 | Medium | lcars-ui/index.html:24576 (against the CSS at 6071) | `swPill()` is `phoneLay() && !shortPhone()`, but the CSS draws the pill only at `(max-width:599px) and (min-height:421px)`. They disagree on a portrait viewport under 421 tall: design.md's risk 3 (Android with a browser that resizes for its keyboard, typing in the search) or a small desk window. There `shortPhone()` is false (portrait), so the JS treats the switch as a pill while the CSS draws all five tabs. A tap on **Tasks** goes into `if (swPill() && !open) { swOpen(true); return; }`: the view does not change, and `data-laysw="on"` changes nothing in that state. The first tap is lost, which breaks the "never leave a tap looking ignored" rule. | Put the query in one place, as the ladder does for its other queries: `pill: "(max-width:599px) and (min-height:421px)",` in `LAD_Q`, the CSS's `@media` using the same words, and `const swPill = () => mqIs(LAD_Q.pill);` (read live at each press, so the handler is right even when no ladder line is crossed). |
| 2 | Medium | lcars-ui/test/duo.py:117, 356 | AC-4's desk floor (`REST["DESKTOP"] = 683`) only runs under `duo.py --sizes DESKTOP`. That run always exits 1: the 44px finger probe (`ok(not s["targets"], ...)`) reports 20 controls at a mouse desk, where no finger rule applies (Targets are a finger's, C3). A floor inside a run that is always red is not a check: a 683 -> 600 regression would look like the usual 20 failures. ui-rules.md now names this run as the floor's check. | Make the run able to pass by asking the finger rule only where there is a finger: `if touch: ok(not s["targets"], f"{size} {name}: every control 44px with a finger ...")` (the mouse desk was added for pictures, line 313). This does not loosen anything: the rule is `(pointer:coarse)`'s. The other way is to hold the desk's `#listwrap` floor in a run that passes and is gated. |
| 3 | Nit | lcars-ui/index.html:6314 | `#bSopts,#bFilters{padding-left:8px;...}` in the short phone's block. `#bSopts` is now `display:none` on every phone (6030), so half the selector is dead. | `#bFilters{padding-left:8px;padding-right:8px;letter-spacing:.04em}` |
| 4 | Nit | lcars-ui/index.html:6074 and 24596 | The pill carries both `aria-pressed="true"` and `aria-expanded`, and its caret is generated content, so its accessible name is "List ▾": a screen reader says "List down-pointing triangle, toggle button, pressed, collapsed". | Give the caret empty alt text: `content:" \25be" / ""`. Keep `aria-pressed`: buttons.py and targets.py read the lit tab by it. |
| 5 | Nit | docs/features/main-page-content-first/spec.md, "States" | A short phone on its side (594x368, 852x393) also loses Match from its row and gets the options in the drawer. This is right by the spec's own definition of "a phone" (AC-9) and the fragment says it, but "States" lists 594x368 only as "held". | Under **Sizes**: "594x368 held, Match's options in its drawer as on every phone". |
| 6 | Nit | lcars-ui/test/tests.js:10880 | "a tap anywhere else folds them" checks only the fold. The design point (the capture `click` folds and lets the tap through, never on pointerdown) is not held. | `click(lyLit()); click($("#bFilters")); ok(!lyOpen() && document.body.dataset.drawer === "on", "AC-8: a tap elsewhere folds them and still does its own work"); closeDrawer();` |

## On the points asked

1. **The pill's state machine.** A press, a pick (the picked tab becomes
   the pill and keeps the focus), a second press, Escape and the ladder
   are all right. Escape's rung sits after `#ov` (the palette and the
   sheets) and the drawer, and before the field and the entry, which
   matches ui-rules' "Escape (after a dialog, the drawer, a field ...)".
   The capture `click` (index.html:36024) passes the tap through by
   design, as AC-8 asks ("a tap outside them"). It costs one dataset read
   per click while the switch is folded. It also fires when a sheet or
   the drawer is up, and folding there is harmless. `swOpen(false)` gives
   the focus to the lit tab only if the focus was on a tab now hidden. A
   turn of the phone crosses `SHORT_MQ` and runs `swOpen(false)`. `t`,
   `M`, `b`, `i`, the voice orders and the ⋯ tiles call `showAs` as
   before, and `swPaint` follows them. The one bug is finding 1.
2. **`soptsPlace`.** It moves one node, before `#heatgrp` in `#side` or
   before `#qerr` in `#searchbar`. Both markup positions match the tests.
   The labels wrap their inputs and `#scope` has its `aria-label`, so both
   survive the move, and the tab order in the drawer runs from Done to the
   options to Activity. `#side #soptsrow` (two ids) beats
   `body[data-sopts] #soptsrow`, so the options are always drawn in the
   drawer, and a `data-sopts` left over from a tablet does no harm. The
   tablet is unchanged: the fold rules moved from the below-desk block to
   the base, and the tablet matched them before as well. A move that
   happens while the focus is in the row (an unfold from 382 to 669 with
   the drawer up) loses the focus. That needs a drawer open across a
   ladder crossing, so it is not a finding. The drawer's options have no
   `.lbl` section bar. design.md risk 2 leaves that to the visual review.
3. **`qHint`, `paintCount` and `shortPhone`.** `qHint` now builds the
   loading words once and returns them, and `paintCount` reuses them, so
   nothing is copied. `shortPhone()` is still called by `swPill`. The
   only dead code is finding 3.
4. **duo.py's `RESET` scroll (dc147458).** This is **an honest fixture
   fix, not a loosened check.** Before, the walk probed each screen
   wherever the previous screen's `REACH` `scrollIntoView` had left
   `#list`, a position no step chose. The 44px assertion itself is
   unchanged. The defect it hit is the front door's bar over a day bar's
   Read at certain scroll positions. Per the developer it is on main too
   (11 of 100 positions; I did not rerun that), the feature does not
   cause it, and it is recorded in TODO.md with the measurements and two
   fixes. A deterministic start is what a fixture should give. The right
   resolution is the TODO item as written: a check that scrolls a day bar
   to `#fdbar`'s edge on purpose, landing with its fix (the list ending
   above the bar during a call), in its own change. It belongs there and
   not in this branch, because it would be red on main as well.
   **`--sizes DESKTOP`:** a floor in a run that always fails is not a
   real check (finding 2).
   **Weakened assertions:** none found. back.py adds a tap and a check.
   buttons.py's `seg_tap` and perf.py's scenario tap the pill only when
   the tab is hidden, so on main and at other sizes they behave the same.
   targets.py adds the pill's checks and still asks for the five segments
   at 44px after `swOpen(true)`. duo.py's column walk only renames its
   messages. tests.js changes one comment and adds lines.
5. **Short phones lose Match.** This is acceptable. The spec defines "a
   phone" as the ladder's `phone` query, which includes the short phone,
   so AC-9 covers it. It still has Filters on its row and the options in
   the drawer, which keeps "Fits 368" and ui-rules' "nothing removed from
   the DOM". The spec's States should say so (finding 5).
6. **Comments, fragment and manual.** The comments give their reasons
   ("on the click, never the pointer's down: the fold moves the list
   51px"; why the drawer needs `flex:0 0 auto`), in the codebase's style.
   No stale "short phone only" wording is left in the comments for
   `qHint`, `MORE_TILES`, `SHORT_MQ` or the `#bSopts` handler. The
   fragment is accurate (533 -> 607 at the desk matches design.md's
   measure), says "Not checked on an iPhone", and its examples ("66 of
   85", "arena") are generic. The manual's three pages match the page.
   TODO.md already lists the stale Done label in 02-find.md and the old
   list.webp picture.
7. **AC-6's greps**, run with rg in this worktree:

```
$ rg "Back strip|strip's Back|^STRIP = 84|52px - its box against the strip|duo-side-controls|filters drawer, as it was\." lcars-ui/index.html lcars-ui/test docs/design site/manual/pages TODO.md
(no output, exit 1)
$ rg "AC-[0-9]" lcars-ui/test/duo.py
(no output, exit 1)
```

TODO.md has the one item on the Duo's column, New first, pointing at the
brief's ranked list.

- **Reuse and duplication**: nothing is copied. Select becomes a tile
  through the existing `MORE_TILES`/`moreShown` filter. `soptsPlace`
  follows `pickPlace`'s pattern beside it. The one-row search CSS moved,
  so its copy is gone. The dot is one expression for two buttons. No
  shallow wrapper.
- **The rules** (AGENTS.md, code-rules.md, ui-rules.md): the order is
  spoken ("match options", alias "search options", collisions checked
  through `vMatch`). Feedback lands in the frame of the press: the pill,
  Match and the drawer are all synchronous. The fragment is well formed.
  The manual is rebuilt with both copies committed. The hunks stay inside
  their named sections (tasks.md marks every H2). The ladder rule ("the
  CSS's query, word for word") is broken by finding 1.
- **Security and privacy**: no new input from the network and no
  request. The placeholder is set as a property and not as markup, and
  `#count`'s markup holds numbers only. The classified block, the csp
  block and `sw.js` are untouched. Nothing of the owner's is in the diff.
- **Tests** (every AC checked?): AC-1 and AC-7 by duo.py `REST` at
  DUO_OUT and PHONE, plus the typed-word line. AC-2 and AC-3 by tests.js.
  AC-4 by tests.js, and its floor by `--sizes DESKTOP` (finding 2). AC-5
  by manual.py. AC-6 by the greps above. AC-8 by tests.js, duo.py's "the
  switch open" and targets.py. AC-9 by tests.js and the drawer screens.
  No test reads lcars.db. **Question:** commit dc147458 says "the buttons
  test and perf were not run". tasks.md leaves `buttons.py`'s phone pass,
  the full `run.sh` with perf (the `layout-switch` scenario now taps
  twice on a phone) and `duo.py --column` to QA at the end. Have they
  run? They are required before the deploy.
- **Growth** (`growth.py check main-page-content-first`): net +37 lines
  over 9 ACs (4.1 per AC, against a recent 30.6 and 26.4), duplication
  1.85% (the base's 1.85%), no fails, warn mode. `measure --top 20`: none
  of this feature's functions is among the longest.
