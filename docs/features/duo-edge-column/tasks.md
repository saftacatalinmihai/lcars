# Tasks: the Duo's edge column, Back and New

AC-1 to AC-7 of spec.md, in order; each task writes its check first (red),
then the code. design.md is the plan (its section numbers below). No C:
`make check` and clang-format are not needed. After every task: `python3
lcars-ui/test/changed.py` (what the gate would pick), then the column
walk and the gate through the job line, since an index.html change picks
the slow stages:
`scripts/engineer.py job data-lqj -- python3
lcars-ui/test/duo.py --column` and `... job data-lqj --
lcars-ui/test/run.sh --changed` ("queued" ends the turn: `QUEUED:
<label>`). One heavy run at a time. Examples are made up. `APP_VERSION`
and CHANGELOG.md are left alone.

H2 marks a task touching index.html outside one section. None touches the
classified block, the csp block, `sw.js`, `engineer.py` or
`lcars_engineer.h`, none adds a `/* =====` block, and no check is
loosened: the two that change (T1's `t == 164`, T5's "DUO_SPLIT: no
Back") change because the spec changed what is true (design.md, top).

- [x] T0 (AC-5) the before pictures | files: none kept in the tree |
  check: `shots.py` frames of the list, an entry and Help at 393x852 and
  1280x800, and `duo.py --column --shots DIR` (jobs), kept in the
  scratchpad for T7 | done when: the frames exist.

- [x] T1 (AC-1, AC-7) the stack at the foot, New drawn | **H2: the
  style's column block (4694) and `.pressing` (595, 602), the markup
  (7193)** | files: lcars-ui/test/duo.py, lcars-ui/index.html | check
  first: `COL` returns both controls' boxes and the column's; `col_box`
  for the outer window: Back and New 64x88, whole inside the column, 44
  each way, apart, each top at or below 0.4 of the height, New's bottom
  at the height less the computed `--duofoot`, every layer left of the
  column; New's box equal with Back drawn and not (a cold load, a deep
  link) and drawn while "scanning…"; `axe` | code: design.md 1
  (`#bNewCol`, `.colb`, `#bkcol` a flex column, `--duofoot`,
  `.colb.pressing`) | done when: those lines are green and Back's
  existing lines still are, `run.sh --changed` passes.

- [x] T2 (AC-3) the tap by place | **H2: the script's wiring
  (37024-37037)** | files: lcars-ui/test/duo.py, lcars-ui/index.html,
  docs/architecture/libraries.md (the row made true) | check first:
  `.pressing` in the landing's frame; the state after `pointerup` and
  after `pointercancel` in the box equal to `#bNew` pressed from the same
  start, no POST; a lift outside; `touchscreen.tap` once; two taps once;
  a bare `click()` once; "new entry" through `SAYS`; Back's lines
  unchanged | code: design.md "Shared code changed" (`COLB`, `colAt`,
  the three listeners, one `onclick`), replacing the handler, not beside
  it | done when: green, and `backDown` is gone from the page.

- [x] T3 (AC-2) hidden with its twin | files: lcars-ui/test/duo.py,
  lcars-ui/index.html (the rule at 4715, the same block as T1) | check
  first: on the list, each `STEPS` page, the ⋯ sheet and the drawer, "New
  drawn" equals "`#bNew` hit at its own middle"; a tap on New's place
  while hidden changes neither `VIEW` nor the url; the foot's `#bNew`
  works with the column drawn | code: design.md 2, one selector; any
  state the equality finds joins the same rule | done when: green.

- [x] T4 (AC-4, AC-7) the split windows | **H2: the style's column block
  and the ladder's three queries (3981, 6352, 6374) and comment (213),
  the script's `duoCol` (37047-37082)** | files: lcars-ui/test/duo.py,
  lcars-ui/index.html | check first: `app()` takes `shown`, `offset` and
  `mobile`; `WINS`; for each split row the column's box on the strip's
  side and `window - shown` wide, the controls whole inside it and at
  AC-7's heights, every layer and the rail inside the shown part, the
  scroll width, Back from Help and an entry as the browser's, New on the
  lift, both hidden under the ⋯ sheet, the probe and `axe` | code:
  design.md 4 (the band 384..386, the measure, the side, `duoleft`, the
  ladder to 480); the outer display's path unchanged line for line |
  done when: green in all three rows; `duo.py --gate` (a job) passes.

- [x] T5 (AC-5) refused, and none elsewhere | files: lcars-ui/test/duo.py,
  lcars-ui/index.html (`duoCol` only, if T4 left the refusal out) |
  check first: the non-taking window (`mobile=False`, the 466 screen,
  385x571): no `html.duocol`, `#bkcol` not drawn, the tag's content the
  page's own, the header's, list's and foot's boxes equal to the same
  context without the 466 screen; `col_none`'s sizes with `#bNewCol` in
  the selector, its `DUO_SPLIT` row moved to that window; a split row
  resized to 951x585 and back | code: design.md 4, step 5 (`duoNo`, the
  one later look) | done when: green; the page reaches no second
  `setTimeout` at a refused size (one line of the walk counts the tag's
  writes: two, the try and the putting back).

- [x] T6 (AC-6) the words | files: site/manual/pages/00-start.md (line
  22: Back and New, in the lower part of the column, also beside another
  window on the opened phone, the page cannot see the phone's own marks
  there), then `python3 site/manual/build.py` (site/landing/public/manual/
  and lcars-ui/manual/, committed); docs/design/iphone-duo.md 12 (the
  owner's word that Back's tap works on the outer display, app not said;
  the second slot; `--duofoot` and the stack at the foot in place of 164;
  the lift rule; the split windows, the measure, the side and the
  refusal; "not checked on a Duo" with the spec's six items and
  design.md's G1 to G11); TODO.md (line 11 replaced by what is left:
  Voice in a third slot, gated on whether the keyboard rises on the
  column's New; the display-only uses; the foot's band);
  docs/architecture/libraries.md read against the code | check: `python3
  site/manual/test/manual.py` | done when: it passes and the two docs
  say what the code does.

- [ ] T7 (all) the fragment and the full run | files:
  changelog.d/data-lqj-duo-edge-column.md (first line `minor`, then `-
  **web** ...`; the commit's subject ends `(minor)`) | check: the full
  `lcars-ui/test/run.sh` (a job; perf if `changed.py` names a scenario),
  `engineer.py live-suite data-lqj`, `buttons.py` (a job: the header and
  the routing were near), the after pictures against T0's: 393x852 and
  1280x800 equal to the before, the column's frames looked at for the
  visual review | done when: all green, `growth.py report` is under 123
  and 60 a criterion, and the report says "not checked on an iPhone or a
  Duo" with the owner's six items.
  (The fragment is written, with T6's commit; the pictures are still to
  do, the demo's.)
  - [x] the full `run.sh`, perf included: passed at bde84ad3 (job
    data-lqj-20261205-073753, 991 s; nine scenarios rerun, none this
    change's), after one failure of the same tree on a 30 s `goto` in
    duo.py with no failed check (job -071149): bugs/BUG-1.md, open.
  - [x] `engineer.py live-suite data-lqj`: passed (job -080544, 584 s).
  - [x] `buttons.py`: 345 checks, 1 failure, main's own ("desktop chat
    picture", TODO.md, found 2026-12-03), none of the column's (job
    -075439, 490 s).
  - [x] `back.py` 64 checks, `helpopen.py`, `editor.py` 228 checks: 0
    failures (job -080311).
  - [ ] the after pictures against T0's.
