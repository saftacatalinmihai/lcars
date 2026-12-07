# BUG-2: at 382x580 the Select tile is below the ⋯ sheet's fold

Severity: Low (AC-3 holds: the tile is offered and works; it is not seen
until the sheet is scrolled). Found by QA's walk, 2026-12-04, at 541f4e05.

## Steps

1. The console at 382x580 with touch (the Duo's outer display, upright),
   perf.py's fake API, 300 rows, the header's default buttons.
2. The list at rest: no count row, so no Select button on the page.
3. Tap More (⋯).

## Expected

Select, the one control this feature moved off the page into the sheet,
is on the sheet's first screen (AC-3: "offer Select as a tile").

## Actual

Select is the last tile, 20 of 20. As the sheet opens its box is at
576..662 of a 580px screen: four pixels of it are inside the sheet's
scroll box, under the foot's Header buttons and Close. It is reached only
by scrolling the grid. At 390x844 it is on screen (685..772 of 844).

Once reached the tile works: 110x87, a tap closes the sheet and opens
select mode with its bar; `x` and "pick several" do as before.

## Evidence

- `~/.cache/lcars-scratch/mainpage/qa/shots/p382-more.png` (the sheet as
  it opens: Select not seen)
- `~/.cache/lcars-scratch/mainpage/qa/shots/p382-more-select.png` (after
  a scroll)
- the walk: `~/.cache/lcars-scratch/mainpage/qa/walk.py p382`, its line
  "the Select tile as the sheet opens (top, bottom, screen): [576, 662, 580]"

## Suspected layer

The page's `MORE_TILES` order (`["#bPick", "duplicate", "Select", ...]`
sits after the settings' tiles); the row was written for the short phone
on its side. A place among the first rows, or a long press on a row
opening select mode, would do. No check holds where the tile is.

## Root cause and fix (the bug fixer, 2026-12-04)

`MORE_TILES`' order is the sheet's, and Select's line was added at its
end. No check holds a tile's place (tests.js, buttons.py and shots.py find
a tile by its selector or its label, duo.py counts them), ui-rules.md says
nothing of the order, and Select has no header button, so `openQuick`,
`quickPaint` and the header's order (`rank`) never read its place. The
line moved up to second, after New entry: the sheet's first row at any
phone's height. One move in `lcars-ui/index.html`, no check touched.

Checked by `run.sh --changed` (job data-lqj-20261204-124748: behaviour
with AC-3's lines, targets, axe and duo's gate on the ⋯ sheet at 382x580,
0 failures). Not walked again at 382x580 with QA's `walk.py`; the tile is
in the grid's first row by construction.

Status: fixed.
