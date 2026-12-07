# Spec: the Duo's edge column, Back and New

Second pass, after the critique (SIMPLER) and the owner's answers at the
go / no-go of 2026-12-05: Back as built plus New in a fixed second slot;
no Voice now; no "lower / raise the column"; and the column also where
the console is one of two windows on the inner display.

"The column" is `#bkcol` under `html.duocol`: the part of the widened
page that lies under the system's strip (iphone-duo.md 12). "The outer
walk" is `lcars-ui/test/duo.py --column` as it is today: headless
Chromium with a finger, a 466x580 window whose visual viewport reads 382,
perf.py's fake API, the column the right 84. "The split walk" is the same
walk in a stand-in for one of two windows on the inner display: a 466
screen, the visual viewport reading 385x571 (`DUO_SPLIT`) inside a wider
layout, run twice: the shown part at the layout's left edge (the strip on
the right, the right-hand window) and at its right edge (the strip on the
left, the left-hand window). The column's width is the layout's width
less the shown part, whatever that comes to. "A slot" is one control's
place in the stack; "the top zone" is the column's part above the first
slot, 164 points, one token. New's "twin" is the foot's `#bNew`; Back's
is the browser's Back.

## Acceptance criteria (EARS)

- AC-1: WHEN the console is drawn in the outer walk's window THE SYSTEM
  SHALL draw New in the column in a fixed second slot under Back's: 64x88,
  a symbol over its title, whole inside the column and clear of its
  sides, under the top zone, its hit area 44px or more each way and
  overlapping Back's nowhere; New's box SHALL be the same with Back drawn
  and with Back's slot empty (no step below: a cold load, a deep link),
  and drawn from the first frame, while the list still says "scanning…";
  the console and every panel of it SHALL stay beside the column, never
  under it; and axe SHALL find nothing new there. (The outer walk: the
  two boxes over the list and Help, New's box equal with and without
  Back, on a cold load and during the loading journal; every drawn box
  whole inside the column at 580; `targets.py`'s probe and axe as the
  walk runs them today.)
- AC-2: WHEN the column is drawn THE SYSTEM SHALL draw New in it only
  while its twin is reachable: not while the editor or a routed dialog
  covers the foot's New, and (as Back today) not under an unrouted
  panel's scrim (the ⋯ sheet) or the filters drawer; a touch on New's
  place while it is not drawn SHALL change nothing (no editor opened, the
  url as it was); and the foot's New SHALL stay drawn and working in the
  console beside the column. (The walk: New's box absent in the editor,
  in a chat thread, under the ⋯ sheet and the drawer, a tap on its place
  in each; one `ok` on the foot's New, pressed with the column drawn.)
- AC-3: WHEN a finger lands on New in the column THE SYSTEM SHALL show it
  `.pressing` in that frame, and WHEN that finger lifts (`pointerup`), or
  the touch is cancelled (`pointercancel`), inside the box it landed in,
  THE SYSTEM SHALL do once what a press on the foot's New does (a new
  entry's editor open, no entry written), read by the touch's place and
  not by what the touch hit. A lift outside that box SHALL do nothing but
  take `.pressing` off; one touch SHALL act at most once, a second tap
  before the first has landed SHALL do nothing more, and a click with no
  touch (a screen reader) SHALL act once. Back SHALL stay as built: on
  `pointerdown`. "new entry" said in the walk's window SHALL leave the
  state a tap on the column's New leaves. (The walk: the press in the
  landing's frame; the state after a lift, and after a cancel, equal to
  the state after a press on `#bNew` from the same start; a lift outside;
  a touch whose lift and click both arrive; a double tap; a bare click;
  the order said; Back's existing lines unchanged.)
- AC-4: WHEN the console is drawn in the split walk's window, with the
  strip on the right and with the strip on the left, THE SYSTEM SHALL
  draw the column on the strip's side with Back and New exactly as AC-1
  to AC-3 have them (the same slots, sizes, hiding and taps, by the
  touch's place), and the console SHALL fill the 385 shown and nothing
  else: beside the column and not under it, every layer and fixed panel
  of it (the sheets, the editor, the overlay, the rail) inside the shown
  part, the page not scrolling sideways. (The split walk, each side: the
  column's box on the strip's side, the two controls' boxes whole inside
  it, every layer's box inside the shown part, a step back by the
  column's Back to the same place as the browser's, New on the lift,
  hidden under the ⋯ sheet, `targets.py`'s probe and axe.)
- AC-5: IF the widening does not take (the layout stays as wide as the
  part shown: 385x571 with a 466 screen and without one), THEN THE SYSTEM
  SHALL draw no column, leave the page's own viewport tag in place and
  draw the console exactly as it is today at 385x571; and WHEN the page
  is at any other size (594x368, 669x867, 951x585, 393x852, 1280x800, 382
  wide without a 466 screen) THE SYSTEM SHALL draw nothing of the column,
  deciding again at each resize, both ways. (The walk's "none at the
  other sizes", with `#bNew`'s column twin added to its selector; a split
  window resized to 951x585 and back: the column gone, then back;
  `duo.py --gate`'s pixel and target checks at 385x571 and the other
  sizes unchanged, none loosened; `shots.py` frames at 393x852 and
  1280x800 equal to main's, in review.)
- AC-6: WHEN the feature is done THE SYSTEM SHALL say it where the
  console is described: `site/manual/pages/00-start.md`'s line on the
  Duo's Back names the one added control (New), says the column is also
  there beside another window on the opened phone, and says the page
  cannot see the phone's own marks in the column (rebuilt by
  `site/manual/build.py`); iphone-duo.md 12 records the owner's word that
  Back's tap works in the column on his Duo's outer display (which app,
  Safari or the home-screen one, not said), the second slot, the top
  zone's token, the lift rule, the split windows and "not checked on a
  Duo" with the list below; TODO.md's "The Duo's column can carry more
  than Back" holds only what is left, Voice in a third slot among it,
  gated on whether the keyboard rises when the owner taps the column's
  New. (Existing: `site/manual/test/manual.py`; the two docs read in
  review.)

Each of AC-1 to AC-5 is checked by lines in `lcars-ui/test/duo.py
--column` (a functional test, no server; in `duo.py --gate`, run.sh's
screens stage), each message naming the control, the window and the
case. No `tests.js` line: no new order, key or palette row.

- AC-7: WHEN the column is drawn (the outer walk and both split walks)
  THE SYSTEM SHALL stand its controls in the column's middle and lower
  part, never the upper third where the phone draws its own marks: the
  stack's last control ends at the column's foot inset (one token), the
  others above it in order (Back over New), and no control's box begins
  above 40% of the column's height. This is the owner's word of the
  design checkpoint and replaces the 164-point top zone of AC-1 wherever
  the two disagree: the "top zone" is now everything above the stack, and
  Back moves down from 164 with the rest. Check: `duo.py --column`, each
  box's top at or below 0.4 of the window's height and the last box's
  bottom at the foot inset, in all three walks.

## States

- **Empty** (a journal with no entry), **loading**, **error** (the load
  failed) and **offline**: the column is static markup and does not
  differ; New is drawn from the first frame (AC-1) and opens what the
  foot's New opens in that state (a draft the outbox keeps when offline:
  the foot's behaviour, already covered).
- **Done**: Back (only with a step below) and New at rest.
- **Feedback**: `.pressing` in the landing's frame, the editor on the
  lift (AC-3); Back as today.
- **The phone (393x852) and the desk (1280x800)**: nothing drawn, nothing
  moved (AC-5). **The Duo**: the column on the outer display upright
  (AC-1 to AC-3) and in each of two windows on the inner display (AC-4);
  none on the outer display on its side (594) or the inner display with
  one window (669, 951) (AC-5).
- **The spoken order**: "back" and "new entry" exist and call what the
  column's controls call (AC-3). Nothing new to say.

## Not checked on a Duo: the owner's test decides

Chromium stands in for all of it. On his Duo, after the build, the owner
looks at exactly these:

1. Outer display, upright: New stands under Back in the right column; a
   tap opens a new entry. **Does the keyboard rise with it?** (His answer
   opens or closes Voice in a third slot.)
2. Inner display on its side, two windows, the console in the **right**
   one: is there a column on the window's right with Back and New, the
   console beside it and not under it?
3. The same with the console in the **left** window: is the column on
   the window's left?
4. In both: do taps on Back and New work? Is anything of the console cut
   off, drawn under the strip, or can the page be dragged sideways?
5. In both: if there is no column, is the console as it was before (as
   at 385 wide today)?
6. Which app he tried in (Safari, the home-screen app), for the record.

Unknown until then: whether Safari widens a split window's page under
its strip as on the outer display; the widened page's width (so the
strip's: about 84 to 90 by arithmetic, 951 less 2 x 385); whether the
page can tell which side the strip is on (the design's candidate: the
visual viewport's offset inside the widened layout, 0 with the strip on
the right); whether touches there reach the page; what the system draws
at the strip's top there (the top zone is assumed the outer display's).

## Kill criteria

- New leaves the column if, two weeks on his Duo, the owner says a tap
  there does not open the editor, or that he still reaches for the
  foot's New.
- The split windows' column goes (the outer display's stays) if on his
  Duo the console in a split window is cut, shifted, under the strip or
  draggable sideways, or the column stands on the wrong side.
- The whole column goes if a `duo.py --gate` or pixel check at another
  size ever has to be loosened to keep it.

## Out of scope

Voice in the column, and any third control (TODO.md, gated on item 1
above); "lower / raise the column", any order, key, palette row, setting
or localStorage key; detecting anything the system draws in the column
(no API); a resize walk of the column's height (the device has one);
removing the foot's New or any control of the console; the column's
display-only uses, Search, Filters, Today, a tab bar, an overflow menu,
New's dial in the column; the outer display on its side, the inner
display with one window, the poses, the deck; any schema change, entry,
route or request; the classified and csp blocks and `sw.js`.

## Assumptions

A1 to A9 of the idea brief. In short: two controls, fixed slots, no
chooser; the top zone 164 points, a token raised by hand if the owner
reports the island over Back; New acts on the lift, Back on the landing;
a column control is drawn only while its twin is reachable; a split
window is told by its shown width (385, the design's tolerance) on a 466
screen, upright in shape; its strip is on the window's outer side (the
HIG) and the stand-in's two layouts model that; the split window's top
zone is the outer display's; how the page learns that the widening did
not take, and which side the strip is on, is the design's.

## Blocking questions

none
