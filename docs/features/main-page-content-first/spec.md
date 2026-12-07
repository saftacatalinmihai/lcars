# Spec: the main page, content first

Two slices of the idea brief, both ordered at the go/no-go and built
together. **Slice 1** (direction B): the short phone's head on every phone,
the desk's search options folded behind Match. **Slice 2** (B2): the
pane's switch as one pill on the search row, Match in the Filters drawer.
"A phone" is
the ladder's `phone` query (under 600 wide, or under 421 tall up to 1099);
the tablet (600 to 1099) is not touched. "At rest" is the List layout,
loaded, no search, no filter, nothing picked, on perf.py's fake API.

## Slice 1: acceptance criteria (EARS)

- AC-1: WHEN the list is at rest with touch THE SYSTEM SHALL give
  `#listwrap` at least 396px of height at 382x580 and 652px at perf.py's
  `PHONE` (390x844; slice 2's floors from the start, AC-7: main reads 291
  and 555, the design's prototype 401 and 665), and WHEN a word is typed in `#q`
  there THE SYSTEM SHALL draw `#listhead` again. (New, `duo.py`: `"PHONE"`
  added to `GATE`, line 86; a floor per size and one `ok` on `#listwrap`'s
  height in `fit_walk`, after the `height <= 420` block and before the
  `SCREENS` loop, line 308; one more `ok` under it for the typed word.
  "Fits 368" and the tablet's two sizes pass as they stand.)
- AC-2: WHEN the List shows on a phone THE SYSTEM SHALL put its count in
  the search field's placeholder ("66 of 85"; "loading 300/1200" while
  the journal loads), and on a tablet or a desk keep the layout's own
  hint and the count row. (New: one `tests.js` line on `qHint`, the
  shim's `matchMedia` answering as a phone, loading and loaded, then as a
  tablet.)
- AC-3: WHEN the ⋯ sheet opens on a phone THE SYSTEM SHALL offer Select
  as a tile that opens select mode with its pick bar, and not on a tablet
  or a desk; `x`, "pick several" and the palette's row SHALL do as today.
  (New: one `tests.js` line on `moreShown()` at each. Existing:
  `targets.py` and `duo.py --gate` on the ⋯ sheet; `buttons.py`'s phone
  pass, once, at the end.)
- AC-4: WHEN the list is at rest on a desk THE SYSTEM SHALL fold
  `#soptsrow` behind Match as the phone does (`aria-expanded="false"`,
  open in the frame of a press, folded again on a reload, `#bSopts.hot`
  while an option is off its default), and "match options" (alias "search
  options") SHALL do what a press on Match does at any width. (New: one
  `tests.js` line: the press, the order through `vMatch` clear of "match
  case" and "show the filters", `.hot` with Regex set. The row gone and
  about 599px at 1280x800: the before and after `shots.py` frames; AC-1's
  line also holds a `DESKTOP` floor of 683px (perf.py's 1440x900: main
  reads 633), for `duo.py --sizes DESKTOP`, run once in review.)
- AC-5: WHEN a label, a step or an order of slice 1 is one the manual
  names THE SYSTEM SHALL say it there: Select under More on every phone
  (`00-start.md`, `04-many.md`), the count in the search box and Match on
  a desk, with "match options" (`02-find.md`), rebuilt by
  `site/manual/build.py`. (Existing: `site/manual/test/manual.py`.)
- AC-6: WHEN slice 1 is done THE SYSTEM SHALL hold none of the earlier
  Back attempts' words: each of these finds nothing,
  `rg "Back strip|strip's Back|^STRIP = 84|52px - its box against the strip|duo-side-controls|filters drawer, as it was\." lcars-ui/index.html lcars-ui/test docs/design site/manual/pages TODO.md`
  and `rg "AC-[0-9]" lcars-ui/test/duo.py` (the column walk's comments
  and messages say "column", and this feature's lines there cite no AC
  number); `duo.py --column` still passes; and TODO.md has one item: the Duo's
  column can carry more than Back (the owner confirmed its tap on the
  phone), pointing at the brief's ranked list, New first.
  (The two greps, pasted into review.md; existing: `duo.py --gate`.)

## Slice 2: the switch as one pill

- AC-7: WHEN the list is at rest on a phone 421px tall or more THE SYSTEM
  SHALL draw `#laysw` as its lit tab alone, one pill before the search
  field on the search row, and give `#listwrap` at least 396px at 382x580
  and 652px at `PHONE`. (AC-1's floors: no new line.)
- AC-8: WHEN that pill is pressed THE SYSTEM SHALL show the five tabs in
  place in the same frame (`aria-expanded="true"`), and close them on a
  pick, a second press, Escape or a tap outside them; `t`, `M`, `b`, `i` and the layouts'
  orders SHALL do as today. (New: one `tests.js` line; one `SCREENS` row
  in `duo.py`, "the switch open", for the probe's 44px and axe.)
- AC-9: WHEN the search row is drawn on a phone THE SYSTEM SHALL keep
  Match off it and its options first in the Filters drawer, the `.hot`
  dot on Filters; "match options" SHALL open the drawer on them; and
  `02-find.md` SHALL say so. (New: one `tests.js` line. Existing:
  `duo.py --gate` on the filters drawer; `manual.py`.)

## States

- **Empty**, **error**, **offline**: untouched (`.empty` with Clear
  filters, the header's status and Retry, the mirror); no request added.
  **Loading**: "scanning…" in the pane, the placeholder's "loading n/total".
- **Sizes**: 382x580 and 390x844 gated, 594x368 held ("Fits 368",
  Match's options in its drawer as on every phone),
  669x867 and 951x585 unchanged, 1280x800 the options row.
- **The spoken order**: "match options" is new. **Feedback**: every
  change here lands in the frame of the press or the keystroke.

## Out of scope

Folding on scroll (A); the search in the foot (C); the tablet's head; any
new tenant of the Duo's column, or its removal (Q1); the header, the
foot, the filters column's content; no schema change, no entry written,
no route; the classified and csp blocks and `sw.js` untouched.
