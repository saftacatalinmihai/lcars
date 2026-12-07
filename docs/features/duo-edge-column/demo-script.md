# Demo: the Duo's edge column, Back and New

- **For whom, and the goal**: the journal's owner, with an iPhone Duo in
  his hand. On the outer display held upright he opens a new entry from
  the phone's own black column, under Back, with both clear of the clock
  and the wifi mark; with the phone opened and the console in one of two
  windows, the same column stands on that window's outer edge.
- **Seed**: perf.py's fake API on the synthetic journal (`perf.journal`,
  made-up entries), as `duo.py --column` and `shots.py` load it; never
  the owner's journal. The Duo is stood in for by headless Chromium with
  a finger: a 466x580 window showing 382 (the outer display), a 475x571
  window showing 385 with the shown part at the left or the right (one
  of the inner display's two windows). Nothing here was seen on a Duo.

## Steps

Before is main's page (0.440.0), after this branch's. Each frame is
`steps/NN-<step>-<before|after>-<n>.png` under
`~/.cache/lcars-scratch/duo-edge-column/`.

1. On the outer display, open Tasks (a page with a step below) -> Back
   over New in the column, the pair in its middle and lower part, New
   ending 24 points above the foot; before, Back alone 164 points down
   (AC-1, AC-7) - `01-outer-back-over-new`, before and after, 466x580.
2. Load the console cold, on the list -> New alone in its slot, Back's
   slot empty; before, an empty column (AC-1) -
   `02-outer-list-new-alone`, before and after, 466x580.
3. Open an entry, then Help, then the ⋯ sheet over an entry -> Back
   alone over the entry and under Help, New's slot empty; neither under
   the sheet (AC-2) - `03-outer-entry-new-hidden`, three frames before
   and three after, 466x580.
4. Put a finger on the column's New, then lift it -> New pressed as the
   finger lands and nothing opened; a new entry as it lifts, none
   written; New then gone from the column, Back there for the step out
   (AC-3) - `04-outer-new-pressed`, after: pressed and lifted; before:
   the column with no New.
5. Open the phone, two windows, the console in the right one -> the
   column on the window's right, New in it over the list, Back alone
   over an entry, the console beside it and whole; before, the console
   385 wide and no column (AC-4) - `05-split-strip-right`, 385x571
   before, 475x571 after.
6. The same with the console in the left window -> the column on the
   window's left, the console right of it (AC-4) -
   `06-split-strip-left`, 385x571 before, 475x571 after.
7. A split window that does not widen -> no column, the console as it
   was at 385 wide (AC-5) - `07-split-not-widened`, 385x571 before and
   after.
8. A phone and a desk, the list, an entry and Help -> no column, nothing
   moved (AC-5) - `08-neighbours`, before and after, 393x852 and
   1280x800. Compared pixel by pixel: the phone's list and entry are
   equal (0 pixels differ). The other four differ (the phone's Help
   6833 pixels, the desk's list 14239, entry 9809, Help 944), and main's
   own page framed again differs from itself as much in the same places
   (5777, 16058, 4353, and 193 to 1509 for the desk's Help over three
   more runs): the light under the header, today's cell in the activity
   grid, the light on today's day bar and the empty reader's standby
   bars, each caught mid-animation. No pixel differs outside those.

AC-6 is words and has no picture: the manual's line on the Duo's Back
(`site/manual/pages/00-start.md`), iphone-duo.md 12 and TODO.md.

## The pictures

reports/2026/12/duo-column-new-and-the-split-windows-before-and-bfc0588e.html

One page, before and after side by side, the release notes and the "Not
checked on a Duo" box under them. No picture is committed. The after
frames: `after/frames/` (the six neighbours, `frames.py`),
`after/column/` (`duo.py --column --shots`, 45 frames: the outer window
and both split windows) and `after/press/` (New pressed and lifted in
the three windows, which the walk checks and does not frame: `press.py`,
on duo.py's own `win()` and `WINS`).

## Release notes

- On the iPhone Duo's outer display held upright, **New** now stands
  under **Back** in the phone's black column on the right. Both have
  moved down, to the column's middle and lower part, clear of the clock
  and the wifi mark the phone draws at its top.
- A tap on the column's New opens a new entry as the finger lifts,
  pressed from the moment it lands: what the list's own New does. That
  one stays where it is.
- The column's New is there only while the list's New is in reach: not
  over an open entry, the editor, a dialog or a report, nor while
  picking several or with New's dial up.
- Back is as it was, but for the clock screen: neither is drawn over it
  now.
- With the phone opened and the console in one of two windows, the same
  column is drawn along that window's outer edge, right or left, the
  console beside it. If the window does not widen, or its strip cannot
  be read, there is no column and the console is as it was.
- No other phone, size or desk changes. Minor, unnumbered.

## Known limits

- **Not checked on a Duo, or on any iPhone.** Only Back's tap on the
  outer display is known from the phone. What the owner looks at after
  the deploy (iphone-duo.md 12):
  1. Outer display, upright: New under Back in the right column; a tap
     opens a new entry. Does the keyboard rise with it?
  2. Opened, two windows, the console in the right one: a column on the
     window's right with Back and New, the console beside it?
  3. The console in the left window: the column on the window's left?
  4. In both: do the taps work, is anything cut off or under the strip,
     can the page be dragged sideways?
  5. In both: with no column, is the console as it was before?
  6. Which app (Safari, the home-screen one).
- The page cannot see the clock or the wifi mark; the pictures show the
  column without them.
- A touch on New that the phone never ends is let go at the next touch:
  assumed, never seen on a Duo.
- The before of the two windows is main at 385x571 (no column); main
  has no widened split window to frame.
