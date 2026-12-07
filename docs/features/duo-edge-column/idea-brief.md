# Idea brief: the Duo's edge column, Back and New

The order (the owner's words): "implement a better design that works
better on the iphone duo [Apple's HIG, "Designing for iPhone Duo"]. We
already have the back button on the right side edge. See if we can add
more functionality to that, and see if it can react to the other icons
that are dynamically added there from the dynamic island etc..."

Second pass. The critique's verdict was SIMPLER, and at the go / no-go
of 2026-12-05 the owner said:

1. Go with the simpler version: Back as built plus New in a fixed second
   slot. No Voice now.
2. No "lower / raise the column" orders.
3. Back's tap in the column works on his Duo on the outer display. (He
   did not say in which app, Safari or the home-screen one; nothing here
   claims either.)
4. New, his words: "i wish it would also work on the inner display when
   it's in split screen also".

- **Problem**: on the iPhone Duo's outer display held upright the system
  keeps the right 84 points of the 466-point screen as a column, 580
  tall. The console widens under it (iphone-duo.md 12) and uses it for
  one control, Back, 88 points of it; the rest is black and idle, while
  the action done most on a folded phone, starting an entry, stands at
  the far foot of the 382 beside it. Apple's guidance for that column:
  navigation first, then the prominent action ("Compose in Mail"). And
  when the console is one of two windows on the opened phone (385 wide
  each) there is, very likely, the same kind of strip beside each
  window, and the console puts nothing there: no Back, no New.
- **Who**: the journal's owner, on the iPhone Duo: the outer display
  upright (382 of 466 wide, 580 tall), one hand, the thumb on the right
  edge; and the inner display with the console beside another app (385
  wide, 571 tall). Nobody else: the phone at 393x852 and the desk at
  1280x800 must not change at all.
- **The job it does**: stepping back and starting an entry are under the
  thumb in the place the system itself puts such controls, in the
  system's order, on both of the Duo's narrow windows.
- **Success measure** (checked by `duo.py --column`, in a 466x580 window
  showing 382 and in a stand-in split window showing 385x571 with the
  strip on either side, and by its pictures before and after):
  - the column holds two controls, Back then New, each 64x88, a symbol
    over a title, New doing exactly what the foot's New does, in a slot
    that never moves;
  - in a split window the column is on the strip's side (the left
    window's on its left, the right window's on its right) and the
    console is beside it, not under it;
  - where the widening does not take, and at every other size
    (`duo.py --gate`'s, 393x852, 1280x800), the pictures are pixel-equal
    to main's;
  - the page's part is about 25 to 30 net code lines for New (the
    critique's estimate) plus the split windows' (not estimated: the
    design's first number), inside the budget (123 a feature, 60 a
    criterion: `.sdlc/budgets.json`).
- **Constraints**:
  - no schema change, no entry of the feature's own, no route, no
    request, no setting and no localStorage key;
  - every control 44px each way under a finger (ui-rules.md, "Targets");
    a symbol and a title each (the HIG; ui-rules.md, "Icons"); tokens
    only, `.pill` as Back is;
  - every control calls the function its twin calls, and every action
    has its spoken order: "back" and "new entry" exist; nothing new is
    added, so no new order;
  - a touch shows in its own frame (`.pressing`, as Back has it) before
    anything else;
  - nothing writes an entry without a tap: New opens a draft exactly as
    the foot's New does;
  - **every column control is a second door**, and is drawn only while
    its twin is reachable: New is not in the column while the editor or
    a routed dialog covers the foot's New;
  - the column exists under `html.duocol` only; the manual follows
    (`site/manual/pages/00-start.md`); examples made up; the classified
    and csp blocks and `sw.js` untouched.
- **Non-goals**:
  - Voice in the column (TODO.md keeps it, gated on whether the keyboard
    rises when the owner taps the column's New on his Duo), and any
    third control;
  - moving the stack ("lower / raise the column"), by order, key or
    setting;
  - detecting the Dynamic Island, a Live Activity, a call or a recording
    mark (impossible from a page, below);
  - taking anything out of the console: the foot's New and its band stay;
  - the column's display-only uses (a status light, the count, the
    rail's scale, unread marks, a recording's timer), Search and Filters
    doors, Today, a tab bar, an overflow menu, a chooser, New's hold
    (the dial) in the column;
  - the outer display on its side (594x368: the header already runs down
    its left edge), the inner display with one window (669, 951), the
    poses, the deck.

## What the HIG asks, and what a page can do

Apple's page (read 2026-12-05, native apps only; it says nothing of web
content): the outer display's side column holds, top to bottom, the
Dynamic Island, the status bar, the toolbar and the tab bar. "Reserve
the top of the vertical axis for primary navigation controls, like Back
or Close, followed by prominent actions, like Done." "Preserve
frequently used actions first, like Compose in Mail." "Provide both a
title and a symbol for each toolbar item that isn't text-only." Controls
"hold the same position relative to the camera on the outer display".
Two apps on the inner display: "the left app has controls on the left."
When the camera region "expands into the Dynamic Island for Live
Activities ... the system automatically accounts for it and arranges
elements accordingly."

That last sentence is about native toolbars. **A web page has no way to
learn what the system draws in the column**: no safe-area inset reaches
there, the native APIs have no web counterpart, and nothing signals the
Dynamic Island or a Live Activity. So "react to the icons dynamically
added there" cannot be done by detection, on any budget. This feature's
whole answer to that half of the order:

1. **Keep out.** The page's controls start under a reserved top zone,
   one token, 164 points (the clock and the wifi mark end at 151 on the
   owner's screenshot). Nobody has yet seen an expanded island cover
   Back; if the owner does, the token is raised by hand, one line, from
   his screenshot.
2. **Say so.** The manual says the page cannot see the phone's own marks
   there.

## The smallest version (as ordered)

`#bkcol` holds Back, as built, and New in a fixed second slot.

```
 outer display, upright               inner display, two windows (each 385x571)
 382 console        84 column         left window              right window
+------------------+--------+        +------+-------------+  +-------------+------+
| LCARS 08:28 MORE | island |   0    |      | LCARS  MORE |  | LCARS  MORE |      |
| [LIST] [search]  | clock  |        |......| [LIST] [se] |  | [LIST] [se] |......|  164
| FRI 4 MAR   READ | wifi   | 151    |[BACK]| FRI 4 MAR   |  | FRI 4 MAR   |[BACK]|
| row              |........| 164    |      | row         |  | row         |      |
| row              | [BACK] |        |[NEW ]| row         |  | row         |[NEW ]|
| THU 3 MAR   READ |        |        |      | row         |  | row         |      |
| row              | [NEW ] |        |      |       + NEW |  |       + NEW |      |
| row        + NEW |        |        +------+-------------+  +-------------+------+
+------------------+--------+ 580     strip   385 shown        385 shown     strip
```

- Back: as built, only with a step below, on the finger's landing
  (`pointerdown`), which needs no user activation.
- New: `newEntry`, as the foot's. It acts on the lift (`pointerup`) in
  the box the touch landed in, or on `pointercancel` there: on iOS a
  finger's lift is a user activation and its landing is not, and New's
  focused field raises the keyboard only inside one. Read by the touch's
  place, not by what it hit, as Back is. One action per touch.
- A slot is a control's place: Back not drawn leaves its slot empty, so
  New never moves under a thumb aimed at it.
- New is drawn only while the foot's New is reachable; the whole column
  hides under an unrouted panel's scrim and the filters drawer, as today.
- In a split window: the same column on the strip's side, the console
  filling the 385 shown beside it. Where the page is not widened there,
  nothing changes.

## Open risks

- **Not checked on a Duo; the owner's test decides.** Confirmed by him:
  Back's tap in the column works on the outer display (2026-12-04 and
  again at the go / no-go; which app not said). That settles, for the
  outer display, what iphone-duo.md 12 and TODO.md left open between
  them. Everything else is Chromium standing in. The spec lists exactly
  what he looks at.
- **The split windows are built on arithmetic, not a measurement.** The
  inner display on its side is 951 wide and two windows take 2 x 385 =
  770, which leaves about 181 for two strips and the divider: so each
  window very likely has a strip of roughly 84 to 90 points. Unknown:
  whether Safari widens a split window's page under its strip as it does
  on the outer display (today `duoCol` widens only a shown part of 370
  to 383, so a 385 window gets nothing); what width the widened page
  gets; whether the page can tell which side its strip is on (a
  candidate for the design: the visual viewport's offset inside the
  widened layout, 0 with the strip on the right, about the strip's width
  with it on the left); whether touches there reach the page; what the
  system draws at the strip's top. Hence: the criteria are behaviour in
  a stand-in window; a criterion keeps the console exactly as today when
  the widening does not take; and a kill criterion takes the split
  windows' column out, alone, if the console there comes out cut,
  shifted, under the strip or draggable sideways.
- **iOS user activation.** The stand-in delivers every event; Safari's
  strip may cancel a touch before its lift (0.439.0's `click` never came
  on the owner's Duo). Hence New on `pointerup` or `pointercancel`, by
  place. New degrades to "editor open, no keyboard", one more tap; and
  whether the keyboard rises is the probe for Voice. The report says
  "not checked on an iPhone".
- **The island over Back**: unseen, undetectable; the token and the
  manual's line (above).
- **A window 466 wide that is not the Duo's** gets none of this (as
  today).

## Kill criteria

- New leaves the column if, two weeks on his Duo, the owner says a tap
  there does not open the editor (the touch never reaches the page in
  the app he uses), or that he still reaches for the foot's New.
- The split windows' column goes, the outer display's staying, if his
  test shows the console cut, shifted, under the strip or draggable
  sideways, or the column on the wrong side.
- The whole column goes if a `duo.py --gate` or pixel check at another
  size ever has to be loosened to keep it.

## Assumptions

- A1: the controls are Back and New, in that order, in fixed slots; no
  chooser, no third control. (Was: Back, New, Voice.)
- A2: the reserved zone is 164 points, one token, not moved at run time;
  raised by hand on the owner's report. (Was: shifted by whole slots by
  two orders.)
- A3: both controls stand whole in a column 571 to 618 tall with room to
  spare; one assertion at 580 holds it, with no rule for a shorter
  column. (Was: an overflow rule and a resize walk.)
- A4: New in the column is the tap only (the dial stays the foot's
  hold), acting on the lift; Back acts on the landing, as built.
- A5: the foot's New, the header and the ⋯ sheet are untouched under
  `html.duocol`; a column control is drawn only while its twin is
  reachable.
- A6: nothing is kept on the device: no localStorage key. (Was: the
  shift, kept in localStorage.)
- A7: the check is `duo.py --column`, extended with New's lines and the
  split walk (a 466 screen, a 385x571 shown part of a wider layout, at
  its left edge and at its right); the gate already runs it. No
  `tests.js` line.
- A8: TODO.md's "The Duo's column can carry more than Back" is replaced
  by what this leaves: Voice in a third slot (gated on the keyboard's
  answer), the display-only uses, the foot's band.
- A9 (new): two windows on the inner display are each 385 wide and
  571 svh and upright in shape, with the phone on its side
  (iphone-duo.md 1; 951 less 2 x 385); each window's strip is on its
  outer side (the HIG: "the left app has controls on the left"); a split
  window is told by its shown width on a 466 screen; the strip's top
  zone is taken to be the outer display's 164. All unverified on a Duo.

## Open questions

BLOCKING: none.

For the owner after the build (the spec's "Not checked on a Duo" list):
does the keyboard rise on the column's New; is the column there, on the
right side, in each split window; do its taps work; is the console whole.

Examples are made up, never the owner's names or data.
