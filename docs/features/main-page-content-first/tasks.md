# Tasks: the main page, content first

Both slices (AC-1 to AC-9), in order; each task writes its check first,
then the code. design.md is the plan (its section numbers below). No C:
`make check` and clang-format are not needed. After every task:
`python3 lcars-ui/test/changed.py` (what the gate would pick), then the
gate through the job line, since an index.html change picks the slow
stages: `scripts/engineer.py job data-lqj --
lcars-ui/test/run.sh --changed` ("queued" ends the turn: `QUEUED:
<label>`). Before T2: `shots.py` frames of the list at 393x852 and
1280x800 and `shots.py --duo` (a job), kept for the after. One fragment,
`changelog.d/data-lqj-main-page-content-first.md` (minor), growing with
the tasks; `APP_VERSION` and CHANGELOG.md are left alone. Examples are
made up ("66 of 85", "arena").

H2 marks a task touching index.html outside one section. None touches the
classified block, the csp block, `sw.js`, `engineer.py` or
`lcars_engineer.h`, and none adds a `/* =====` block.

- [x] T1 (AC-6) the leftovers | files: lcars-ui/test/duo.py,
  lcars-ui/test/tests.js, lcars-ui/index.html (comments at 4701, 13983,
  13991: **H2, the style's "overlay" and the script's "pages"; comments
  only**), docs/design/ui-rules.md (836), TODO.md | check
  first: the two greps of spec.md AC-6, each finding nothing | code:
  design.md 7, every line; `STRIP` renamed `COLW` (616, 725, 726);
  TODO.md's one item under the iPhone Duo's | done when: both greps are
  empty, `python3 site/manual/test/manual.py` passes (`**Back**{ui}`
  still found), and `duo.py --column` passes
  (`engineer.py job data-lqj -- python3 lcars-ui/test/duo.py --column`).

- [x] T2 (AC-1, AC-2, AC-3) the count row on phones | **H2: the style's
  "the phone: one pane" and "a short phone screen", the script's
  "constants" (a comment), "filter + search" and the ⋯ sheet's table
  (`moreShown`)** | files:
  lcars-ui/index.html, lcars-ui/test/tests.js, lcars-ui/test/duo.py |
  check first: tests.js AC-2 (`qHint` as a phone loaded and loading, as a
  tablet) and AC-3 (`moreShown()` with `#bPick` as a phone, without as a
  tablet and a desk; 6847's tiles); duo.py's `REST`, `LISTH`, the floor
  and the typed-word lines of design.md 5, `PHONE` in `GATE`, with the
  floors this task can meet (**340 and 600**, slice 1's: main's 291 and
  555 plus the head's 51; T4 raises them to 396 and 652) | code: design.md 2, rows AC-1 to AC-3
  (6284-6286 moved to the phone's block; 15205 and 15705 read
  `phoneLay()`; the loading words shared with `paintCount`; comments
  7284-7286, 15201-15202, 15691-15692, 6233-6234) | done when: tests.js
  green, `run.sh --changed` green through the job line (its screens stage
  runs `duo.py --gate` with `PHONE`). A finding at `PHONE` this diff did
  not cause goes to TODO.md; over three, `PHONE` leaves `GATE` and the
  commit says the floor is run by `--sizes PHONE` (design.md 4, note 4).

- [x] T3 (AC-4) the desk's fold and "match options" | **H2: the style's
  "search bar" and "below the desk", the script's "voice" and the
  `#bSopts` handler (42875, under the "stellar cartography" banner)** |
  files: lcars-ui/index.html, lcars-ui/test/tests.js,
  lcars-ui/test/duo.py | check first: tests.js AC-4 (a press on `#bSopts`
  at a desk: `data-sopts`, `aria-expanded`; `vMatch` on "match options"
  and "search options" against "match case", "search for {*}", "show the
  filters"; `.hot` with Regex set); `REST["DESKTOP"] = 683` | code:
  5598-5600 and their comment to the global rules at 5342 (5342 deleted);
  the `VCMDS` row beside 44384 (`$("#bSopts").click()` for now; T5 gives
  it the phone's branch); comments 5522, 42873-42874 | done when:
  tests.js green, `run.sh --changed` green, and
  `engineer.py job data-lqj -- python3 lcars-ui/test/duo.py --sizes
  DESKTOP` reads 683 or more (design.md measured 707).

- [x] T4 (AC-7, AC-8) the switch as a pill | **H2: the style's "the
  phone: one pane" and "a short phone screen", the script's "the pane's
  layouts", "wiring" (35957) and the Escape ladder (69195)** | files: lcars-ui/index.html,
  lcars-ui/test/tests.js, lcars-ui/test/duo.py, lcars-ui/test/targets.py,
  lcars-ui/test/back.py, lcars-ui/test/buttons.py, lcars-ui/test/perf.py
  | check first: tests.js AC-8 (design.md 5); duo.py's floors raised to
  396 and 652, the "the switch open" `SCREENS` row, `swOpen(false);` in
  `RESET`; targets.py 592-599 (one tab at rest, five after
  `swOpen(true)`); the pill tapped first in back.py 233, buttons.py's
  helper, perf.py 977 | code: design.md 3 (the three row rules moved from
  6278-6282 into the phone's block, the pill's `@media` group, `swPill`,
  `swOpen`, `swPaint`'s `aria-expanded`, the handler, Escape's line, the
  capture `click`, the ladder's line) | done when: tests.js green,
  `run.sh --changed` green (perf included: "the phone: one pane" is every
  scenario), `python3 lcars-ui/test/back.py` green (~40s, light).

- [x] T5 (AC-9) Match into the Filters drawer | **H2: the style's "search
  bar" and "the phone: one pane", the script's "picking several entries"
  (beside `pickPlace`), "filter + search" and "voice"** |
  files: lcars-ui/index.html, lcars-ui/test/tests.js | check first:
  tests.js AC-9 (`#soptsrow`'s parent as a phone and back as a desk after
  `ladderRun`, `#bFilters.hot` with Regex set, "match options" as a phone
  sets `data-drawer`) | code: `soptsPlace()` and its two calls; the
  phone's block's three rules (`#bSopts`, `#side #soptsrow`, `#side
  #scope`); the dot on both buttons (15174, 5344); the order's phone
  branch | done when: tests.js green, `run.sh --changed` green: the
  screens stage's filters drawer (targets.py, axe.py, `duo.py --gate`)
  finds the drawer's new controls 44px, named and reachable.

- [x] T6 (AC-5, AC-9's manual line) the manual and the rules | files:
  site/manual/pages/00-start.md, 02-find.md, 04-many.md, then `python3
  site/manual/build.py` (site/landing/public/manual/ and
  lcars-ui/manual/, committed), docs/design/ui-rules.md ("The pane's
  layouts", "Fits 368" and their `Check:` lines),
  docs/design/iphone-duo.md, docs/design/views-as-layouts.md, the
  fragment's final text | check first: `python3
  site/manual/test/manual.py` (fails until the pages and the build agree)
  | code: design.md 6, by line | done when: manual.py and `python3
  lcars-ui/test/rules.py` pass and `run.sh --changed` is green.

Once, at the end (QA's, each a job): the full `lcars-ui/test/run.sh`;
`lcars-ui/test/buttons.py` (~6 min, the phone pass and `layouts_pass`);
`python3 lcars-ui/test/duo.py --turn`; `shots.py` and `shots.py --duo`
for the after frames; `site/manual/pictures.sh` for the manual's list
picture; `scripts/engineer.py live-suite data-lqj` before a deploy is
asked. The report says "not checked on an iPhone" (the search row and the
drawer are touched).
