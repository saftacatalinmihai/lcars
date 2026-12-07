# Visual and functional review: the Duo's edge column, Back and New

**Verdict: PASS**

No Blocker, no High. Two Mediums (one a stale rule text, one a missing
picture) and three Nits. Reviewed at 44d22b6c by a reviewer who did not
build it. Pictures under `~/.cache/lcars-scratch/duo-edge-column/`; every
`steps/` frame of steps 01 to 07 looked at, eight of the twelve
neighbour frames looked at and all twelve compared pixel by pixel, and
six of `after/column/`. The boxes and the differences below are measured
on the PNGs' own pixels (2x), not judged by eye alone.

| # | Severity | picture or step | the rule broken (ui-rules.md, by name) | evidence (a walk's result, a before picture, a pixel diff) | how sure |
|---|---|---|---|---|---|
| 1 | Medium | `docs/design/ui-rules.md` (no picture) | "Reuse before building": "A new variant is a change to this file first, saying why the old one would not do." Its `#bkcol` paragraph still reads "the Duo's column Back", "the system's own 84-point black column" and "`#bBackCol.pressing` grouped with `:active`". | `git diff main...HEAD -- docs/design/ui-rules.md` is empty; the page now has `.colb` on two controls, `.colb.pressing`, a column 84 or 90 wide and `#bNewCol`. The variant is the same one (a `.pill.go` stood upright), so the look breaks nothing: the rule's text is behind the page. Fix: the paragraph names `.colb`, Back and New, the measured width and `.colb.pressing`. | sure (a diff) |
| 2 | Medium | none: no frame of the column over "scanning…", an empty journal or a failed load | "Every touched view has its states": "The reviewer asks for `shots.py` frames of each state of the touched view." | The walk checks two of them and frames none: `ok column: New, the outer window, full journal: drawn in its slot while the list says scanning… (AC-1)` and the same for the empty journal (job -090127, lines 76 and 80). The failed load and offline are argued in spec.md ("the column is static markup and does not differ"), not shown. | sure there is no picture; fairly sure nothing is wrong (the column is two static buttons) |
| 3 | Nit | `steps/07-split-not-widened-after-1.png` | none broken; the frame does not show what its step says ("the console as it was at 385 wide") | It carries a toast, "1 new entry since your last visit / Show them", over rows five and six that its before has not: 113052 pixels differ at y 861..1067. The toast is the walk's own state (`after/column/column-refused-a-466-screen-true.png`), not the feature's: the like-for-like pair, `after/column/column-none-duo-split-...-the-widening-not-taking.png` against `before/column/column-none-duo-split-...png`, differs only in the clock (486 pixels at y 55..78), and the walk's line has the header's, list's and foot's boxes equal. | sure |
| 4 | Nit | `steps/02-...-after-1.png`, `04-...-after-1.png`, `05-...-after-1.png` and `-3`, `06-...-after-1.png` | none broken ("No entrance motion" keeps the power-up: "the console's power-up on load (the header's strip, the section bars), once") | The strip under the header is short of the console's right edge in the after frames of the list (694, 757, 723, 759 and 699 of 764/770) and whole in every before. Its five segments are scaled by one factor (0.907, 0.99, ...) and it is whole in `press-split-strip-left-new-pressed.png`: `header::after`'s `stripin .7s`, caught because the walk now waits on a condition (BUG-1) where main's waited 800 ms. Not a layout change; the frames are not like for like there. | fairly sure (the scale is uniform; not re-shot) |
| 5 | Nit | not pictured | none in ui-rules.md | iphone-duo.md 12: in a split window "the console is drawn across the whole layout for up to 300 ms before the column is set, at a load and at a turn into the shape". A jump of 90 points once a load, said in the design, in no frame; only a Duo shows whether it is seen. | not checked |

## What was asked, point by point

1. **The column.** Back over New, each 64x88 (128x176 at 2x), a symbol
   over its title in Antonio uppercase, centred: 10 points each side in
   the outer window's 84, 13 in the split windows' 90. The gap is 12, New
   ends 24 above the foot, Back begins at 368 of 580 (0.63) and 359 of
   571 (0.63): nothing above 40%. The same boxes in `01-...-after-1`,
   `05-...-after-1..3` and `06-...-after-1..3`. Not one lit pixel in the
   column outside the two boxes in any after frame. On the left-strip
   window the column is on the left and the console's 385 right of it is
   pixel-equal to the right-strip window's console
   (`06-...-after-3` against `press-split-strip-right-new-lifted`: 0
   pixels) and to main's 385 console but for the clock and the strip of
   Nit 4: nothing cut, nothing under the column, no margin, no scroll bar.
2. **Pressed, hidden, alone.** Pressed (`04-...-after-1`): the fill goes
   from 255,153,0 to 255,176,0 and the lower bevel from 204,122,0 to
   235,140,0: `.pill.go:active`'s `brightness(1.15)` and flipped bevel,
   the page's one press. It reads as pressed beside the foot's New at
   rest in the same frame, quietly; the foot's New pressed looks the
   same, so it is not this feature's to change. New hidden
   (`03-...-after-1`, `-2`, `04-...-after-2`): Back at 368..456, where it
   is with New drawn (`01-...-after-1`): no jump. No step below
   (`02-...-after-1`): New alone at 468..556, its own slot.
3. **The console beside the column.** Before against after, x under 764,
   steps 01 to 04: the only pixels that differ are the clock's (y 55..78)
   and, on the list, the strip of Nit 4. The entry and the ⋯ sheet are
   pixel-equal (0). The same in the split windows against main at 385.
   Header, foot, rows and wrapping: unchanged.
4. **The pills against the rules.** `.pill.go .colb`: `--orange` under
   `--ink`, `--rpill`, `--disp` uppercase, the icon from the set
   (`#i-back`, `#i-new`) over its label as the phone header's pills have
   them. The label's ink on the fill is black on 255,153,0, about 9.6:1
   (4.5:1 asked). 64x88 is over "at least 44x44px" each way and the two
   hit areas are 12 apart ("Two targets' hit areas do not overlap").
   "No outlines on rounded elements", "No glow": a bevel only, as
   `.pill.go`. `rules.py`: 202 ok, 0 failed (job -084349), the census
   among them. Named tells: none seen (no glyph as an icon, no ring, no
   glow, no tinted square, no mono label, no middle dot, no entrance
   motion on the column). "Label in name": `aria-label="New entry"`
   begins with "New".
5. **The untouched neighbours.** Holds. 393x852 list and entry: 0 pixels
   differ. Help at 393: 6833 pixels, none by more than 7 of 255, in one
   band behind the scrim. 1280x800: the differences are the Standby
   pane's bars and word, the light at the strip's left end, today's cell
   and the day bar's light, and nothing else; by eye the before and after
   are the same pictures.
6. **Unasked.** Findings 3 to 5 above. And one not visual, for the
   caller: the last full `run.sh` on this tree's page (job -084349, after
   43a39261) ended `RESULT: FAIL (layout-switch)`, perf's judging against
   main's kept numbers; `perf.py layout-switch --fresh` then passed
   ("over budget, as on main: not this change", job -085934). Every
   other stage of that run passed. No whole green `run.sh` is on record
   after the last change to the page.

- **Per AC**:
  - AC-1 pass: `duo.py --column`, job -090127 at the final page (203 ok
    lines, `duo: 0 findings`): "Back over New ... 64x88 each, the stack
    at the foot" with `box [392,368,64,88]`, `nbox [392,468,64,88]`,
    `col [382,0,84,580]`; the cold load's `nbox` the same; drawn while
    "scanning…". Pictures: `01-...-after-1`, `02-...-after-1`.
  - AC-2 pass: "drawn in the column exactly as the foot's New is
    reachable" on 19 pages, the foot's New tapped at its edge by the
    column. Pictures: `03-...-after-1..3`, `column-new-new-s-dial`,
    `column-new-picking-several`, `column-new-the-filters-drawer`,
    `column-new-month`.
  - AC-3 pass: ".pressing in that frame, nothing opened yet", the lift
    and the cancel "once what the foot's New does, no entry written", a
    lift outside, a second finger. Pictures: `04-...-after-1`, `-2`.
  - AC-4 pass: both split windows, `col [385,0,90,571]` and
    `[0,0,90,571]`, the boxes 64x88 at 359 and 459, "every control 44px
    with a finger ([])", axe `[]`, New on the lift. Pictures:
    `05-...-after-1..3`, `06-...-after-1..3`,
    `column-split-strip-left-a-chat-thread`.
  - AC-5 pass: "the widening not taking: the header's, the list's and
    the foot's boxes as with no Duo's screen", turned to 951x585 and
    back; the seven `column-none-*` frames differ from main's only in the
    clock (the desk's also in its running animations). Picture:
    `07-...-after-1`, with Nit 3.
  - AC-6 pass, words: iphone-duo.md 12 and TODO.md read; `manual.py` in
    the passing stages of job -084349. ui-rules.md is not among AC-6's
    files and is Medium 1.
  - AC-7 pass: the same lines' `foot: 24` and the tops at 0.63 of the
    height in all three windows, measured on the pictures too.
- **Phone and desk**: nothing drawn, nothing moved (point 5).
- **Accessibility** (targets.py, axe.py): job -084349's screens stage:
  `targets: 0 failures`, `axe: 0 failures`, `duo: 0 findings`; the column
  walk's own axe lines `[]` on every page it opens, and its targets probe
  `[]` in both split windows.
- **Not checked on an iPhone, or on a Duo.** The feature is the foot and
  the safe areas of a phone nobody here has: `--duofoot`'s
  `env(safe-area-inset-bottom)`, whether a touch in the strip reaches the
  page, which side a split window's strip is on, whether the keyboard
  rises on the column's New, and what the phone draws in the column.
  Chromium stood in for all of it; the owner's six items in iphone-duo.md
  12 decide.
