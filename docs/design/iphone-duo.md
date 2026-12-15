# The console on the iPhone Duo

The captain's order of 2026-11-27 (room iphone-duo), through Number One:
make the console look and work right on the iPhone Duo, Apple's folding
phone, in every orientation, fold state and pose. Number One's research
report ("LCARS on the iPhone Duo: every display, orientation and pose",
Reports, 2026-11-27) is the brief; this note holds the facts the page is
built on, the method, and, as the slices land, the ladder and the pose
blocks. The deck (deck.html) is slice E, La Forge's.

## 1. The facts (primary sources, read 2026-11-27)

Safari 27.1's viewports on the Duo, CSS px, from WebKit's "WebKit Features
for Safari 27.1" (Jen Simmons, 23 Oct 2026). svh is the height with
Safari's controls shown, the least the page gets; the tests use it.

| How it is held                       | Width | svh | lvh | `test/perf.py` |
|--------------------------------------|-------|-----|-----|----------------|
| Outer display, upright               | 382   | 580 | 618 | `DUO_OUT`      |
| Outer display, on its side           | 594   | 368 | 406 | `DUO_OUT_L`    |
| Inner display, upright, one window   | 669   | 867 | 902 | `DUO_IN`       |
| Inner display, on its side           | 951   | 585 | 620 | `DUO_IN_L`     |
| Inner display, two windows, each     | 385   | 571 | 609 | `DUO_SPLIT`    |

- Turning the open phone crosses the console's 820 line live (669 <-> 951).
- On the outer display Safari puts its controls down the side, not at the
  foot, and the page does not extend behind them (WebKit's post).
- The Device Posture API (`@media (device-posture: folded|continuous)`,
  `navigator.devicePosture.type` and its `change` event) and the Viewport
  Segments API (`horizontal-viewport-segments: 2` for the book pose,
  `vertical-viewport-segments: 2` for the laptop pose; six `env()` values,
  `viewport-segment-width|height|top|right|bottom|left` with a column and
  a row index; `window.viewport.segments`, DOMRects) are a developer
  preview behind two Safari feature flags (Settings > Apps > Safari >
  Advanced > Feature Flags). Off by default: a progressive enhancement
  only, nothing in the page may depend on them.
- No fold angle and no "which display" signal: the width says which.
- Apple's HIG, "Designing for iPhone Duo" (its documentation JSON; the page
  itself is drawn by script): "Supporting the device's various poses
  doesn't mean designing a custom layout for each one. A compact width
  layout for the outer display and a regular width layout for the inner
  display give you the fundamentals for every pose." On the outer display
  "toolbars, tab bars, and navigation controls that are typically at the
  top and bottom of the display move to the side", primary navigation
  (Back, Close) at the top of that column. When it folds, "Move only
  what's necessary to keep elements visible and easy to tap"; keep
  controls' relative positions; keep nothing on the fold's centre region.
  It says nothing of web content.
- The outer display's right column (Safari's controls and the phone's
  clock) is outside the page: "In Safari 27.1, web content does not
  currently extend to fill the space behind these controls. Just like on
  other platforms, Safari looks at the web page and extends its background
  color to fill the space" (WebKit's post; `viewport-fit=cover` there is a
  possibility WebKit is weighing, not shipped). As a home-screen app the
  same: the captain's screenshot of 2026-12-03 is a 466x678-point screen,
  the page 382 of it. But a page can widen itself under the column:
  DuoWide (github.com/hyungchulc/duowide, a userscript, featured on
  Engadget 2026-12-01) rewrites the viewport tag to the screen's width and
  the window's height (`width=466,height=H,initial-scale=1,minimum-scale=1`),
  and Safari then lays the page out 466 wide and draws what falls under
  its glass strip; vw and innerWidth still count the 382 shown. `screen.width` is 466 on either display, folded or
  open (a measurement published on DEV, 2026): no other iPhone's is.

## 2. The method

The redesign's measured method on a new device: measure first, change
second, the same measures after.

- `test/duo.py` (slice A, a heavy job, ~75 s at three sizes): every main
  view at a Duo size with a finger - targets.py's 44px probe and its
  `SHORT`, every control on the screen or brought onto it by its scroller,
  the sheet or dialog inside the screen or scrolling inside, the editor's
  field with a keyboard up, the header's controls, and axe.py's run.
  `--sizes` takes any of perf.py's names (`PHONE`, `DESKTOP` too);
  `--turn` resizes a live page 669 -> 951 -> 669 with the editor open, the
  drawer out, the ⋯ sheet up and the pane's switch shown, and checks
  nothing sticks. Not in run.sh yet: slices B and C make it pass, then it
  gates.
- `test/shots.py --duo DIR`: duo.py's views at the five sizes, the phone's
  and the desk's, with a finger but on the desk.
- The keyboard: no height is published for the Duo's. duo.py assumes
  today's iPhones' (290 upright, 200 on its side, with the predictive
  row) and measures the page at the height it leaves, as the visual
  viewport.
- Not on a Duo: Playwright's Chromium at its sizes is the check, until
  the captain looks on his.

## 3. The baseline (slice A, main 0.423.20)

Reported to Number One in room iphone-duo with the pictures ("iPhone Duo
baseline", Reports). In short: on the outer display on its side
(594x368) the list shows one row under the header, the switch and the
search; the ⋯ sheet runs off the top and its last rows and Close are out
of reach; the planner's chart is squeezed to nothing; the editor with a
keyboard up keeps about a line of its field. At 382x580 and 385x571 the
⋯ sheet's foot (Close, Header buttons) is below the screen. At 951x585
the page is the desk with a finger: every header control 28-30 px tall,
the switch 34, the filters' toggles 18. Turning the open phone leaves the
⋯ sheet holding the phone's tiles at the desk's width; the editor, the
drawer's scrim and the switch follow the turn.

## 4. The slices

A. Measure (this note, duo.py, shots.py --duo, the baseline Report).
B. The height budget, the outer display on its side above all; "Fits 368".
C. The inner display as a touch tablet: two panes from about 600 to 1100,
   the 820 line made a ladder written once, the JS's width reads live.
D. The poses behind the flags: book and laptop.
E. The deck's (La Forge's).

## 5. Slice B: the height budget (built 2026-11-27)

"Fits 368" (ui-rules.md) and its check, `duo.py --gate` in run.sh's
screens stage: 594x368, 382x580 and 385x571 with a finger, zero findings
(23 at the baseline). Two queries, no new width: `(max-width:820px) and
(max-height:420px)` for what any short phone screen needs, and with
`(orientation:landscape)` for the outer display on its side. The JS reads
the second as `SHORT_MQ` (the same words), live.

- **Short, any way up.** The version beside the clock and a sheet's foot
  hint go; a sheet's padding and gaps tighten, and when its contents will
  not fit, the sheet scrolls with its head and foot row sticky at its
  edges (the chats, the queue and a course lay themselves out and are left
  alone). The planner's kinds row scrolls sideways and its chart keeps a
  150px floor. The editor's head and bar take a row each at their least.
- **On its side.** The header is a fixed bar down the left edge
  (`--hbar`, 84px): brand, clock, status, the chosen pills in their order,
  its strip upright on its right edge as the frame's bar (the list's own
  bar and fillet off); New at its foot in the elbow's place (not while
  picking: the select bar's actions are then the foot, as upright). The
  switch and the search share a row (the switch scrolls sideways if it
  must); the list's head folds away (`#listhead` when no layout owns it):
  the count is the search's placeholder (`qHint`), Select a tile of the ⋯
  sheet (`MORE_TILES`' `#bPick`). Since main-page-content-first both are
  every phone's (`phoneLay`), upright too, where the switch is one pill
  on the search's row and Match's options are the Filters drawer's first
  rows (ui-rules.md, "The pane's layouts": 401px of list at 382x580). At 368: two day bars and
  three entries, 5 rows. The editor's head and its bar share the one row
  (a grid on `#editpane`): with a 200px keyboard, 3.1 lines of the field
  clear (1.4 before). The ⋯ sheet's tiles five abreast, the speed dial two
  columns from New's corner, the read-out, the toast and the front door's
  bar to the bar's right at the foot, the list ending above the read-out.
- **Every size.** The ⋯ sheet's grid is its scroller (Close was under the
  foot at 580 and 571); its tiles are rebuilt in place when the width
  crosses 821 or the phone turns short while it is open (`moreRefit`: the
  baseline's 19 tiles at 951 where 15 are due). The read-out's Say and
  Stop, a toast's action, the header's alert and a chat thread's Voice,
  model and ⋯ are 44px for a finger (⋯ and Voice by a hit area over the
  row's gap, the row's widths unchanged). `#bVid` and `#bVoice` name
  themselves with their words first ("Video: dictate…", "Voice: stop
  listening"). The templates picker's current row's count in `--txt`.
- **duo.py** gained the speed dial, the templates picker and a template's
  sheet, the four-rows and version checks under 420px tall, and `--gate`.
- **Left for C.** 951x585 (the desk under a finger: the header's controls,
  the switch 34px) and `--turn`'s switch at 951. iOS does not resize the
  layout for its keyboard: the editor's one-row head at 368 is what the
  outer display gets with or without it; the keyboard heights are assumed.

## 6. The ladder (slice C1, built 2026-11-27)

C's design (Reports, "iPhone Duo slice C: the design", approved by Number
One with D1: the width alone sets the layout) moves the page to two lines,
the phone under 600 and the desk from 1100, the tablet between. C1 writes
today's lines down once and makes every read of them live, changing
nothing a screen shows (but the ⋯ tiles, below); C2 moves the lines.

- **The stylesheet's "the ladder" block**, at the top of `<style>`: every
  number a width or height query may use, each line with what it means
  (820 the phone's last px, 821 the desk's first, 900 a sheet's two panes,
  1000 the desk header's words, 1100 the desk's narrower columns, 420 the
  short phone's height) and the phone's own steps (340, 360, 400, 430, 520,
  560), tweaks inside the phone and no line of their own.
- **The script's `LADDER` and `LAD_Q`** in its constants: the numbers and
  the queries, word for word the stylesheet's. Three readers, each read at
  the call: `phoneLay()` (one pane: the editor over the list, sheets from
  the foot), `deskLay()` (the columns, the desk's header; until C2 the
  phone's complement), `coarse()` (`(pointer:coarse)`, the primary pointer:
  the soft keyboard a focus raises). `onLadder(fn)` runs fn once, in a
  microtask after a crossing's change events, however many of the queries
  flip together. `isMobile`, `deskHead` and `codDeskMQ` are gone.
- **rules.py `[ladder]`** (ui-rules.md, "The widths on one ladder") holds
  the page to it.
- **The ⋯ sheet's rows** are each their tallest tile's (`grid-auto-rows:
  max-content`): a tile clips for its radius, so had no minimum, and the
  grid squeezed into the 382x580 sheet shrank every row to 52px, cutting
  "Connected apps" and "Unlock classified" at the foot. The grid scrolls.
  duo.py's sheet check now fails a tile or button cutting its own words.

The callers of the old `isMobile()` (49), each sorted by what it asks:

| Where | What it decides | Now | On a crossing |
|---|---|---|---|
| `openOut`, `openRow` | the reader's slide in from the row | `phoneLay` | at the next open |
| `autoGrow` | the phone's fixed field or the desk's growing one | `phoneLay` | `onLadder` (an open editor) |
| the jump's `closeEditor`, `showAs`'s close | the phone's layer gives the list back | `phoneLay` | at the event |
| the reader's swipe (`touchstart`) | a swipe between entries on the phone's layer | `phoneLay` | at the event |
| the course: `crsSheet` at open, its drag, `crsSeen`, the refit, Leaflet's zoom | the phone's sheet from the foot or the desk's card | `phoneLay` | at the next open (the map is made per open) |
| `excerptOf` | the phone's one-line excerpt | `!deskLay` | at the list's next paint |
| `pickPlace` | the select bar's actions in the foot or the bar | `!deskLay` | `onLadder` (was its own listener) |
| `toggleCol`, `voiceCol`, `showAs`'s `setCol` | the drawer or a column | `!deskLay` | at the event |
| the month, week and day (`calWeekHtml`, `calDayHtml`, their hints, a cell's tap) | the dots, the strip and the agenda, or the grids | `!deskLay` | `onLadder` (`calRepaint`) |
| the planner (`planMsHalf`, the grips' room, `planW`, `planSelShow`, the sheet's open and close, the row above) | the phone's 44px rows and bottom sheet, or the desk's panel | `!deskLay` | the resize handler (already) |
| the Code view's file tap | one pane or three | `!deskLay` | at the event (`codDesk` became `deskLay`) |
| the architect's context | "phone", "tablet" or "desk" | both | at the call |
| 18 focus guards (the backup's kind, a tag's keys, the field after a mode, a continued and a new entry's field, a template's head, the pickers' search, a kind chip, the chats' box and search, a sheet's first choice, the course's box, a room's box, the Code view's box, the planner's Start) | whether a focus raises a soft keyboard | `kbShy` (C1: `phoneLay`, as before; since C3: `coarse`) | at the call |

Elsewhere: `placeToast` asks `phoneLay()` (was `innerWidth <= 820`; it runs
on every resize already), `moreRefit` and `qHint` ride `onLadder`, the
rooms paint again on it (`rmTwo` asks `LAD_Q.two`), `DOCK_MQ` is
`LAD_Q.two` with a fine pointer. The focus guards ask `kbShy()`, one function:
the phone's pane until C3 (951 under a finger still takes the editor's
focus, as at the baseline), a finger at any width from C3, the pointer
rule's slice.

## 7. The two panes (slice C2, built 2026-11-27)

The lines moved to the ladder's final numbers: the phone under 600, or
under 421 tall up to 1099 wide (the short phone: an iPhone on its side,
852x393, gets B's bar); the tablet 600-1099 and over 420 tall; the desk
from 1100. 820/821, 900 and 1000 are gone; `(max-width:1100px)` stays,
the desk's narrower defaults at its first px, so 1100 at a mouse is the
desk as it was. D1: the width alone sets the layout, so a desk window
under 1100 at a mouse is the tablet (it was three squeezed columns at
821-1099, the phone under 821).

- **The stylesheet.** The phone's old block is two: "below the desk"
  (`max-width:1099px`: the phone's header form, the drawer and its scrim,
  the folded match options, the two-line rows, the elbow frame and New at
  the foot, the speed dial, the month's dots, the stack docked; the 44px
  rules there until C3 moved them under `(pointer:coarse)`, section 8) and "the phone" (the
  editor's slide over the list, ‹ and no ✕, bottom sheets, the full-width
  toast, the camera's mark). "The tablet" is a block of its own after
  them.
- **The split.** `data-pane="edit"` is the phone's own state: at the
  tablet the editor is in the flow, hidden until an entry opens, and the
  list narrows to `--splitw: clamp(280px,42vw,360px)` (281 at 669, 360 at
  951). ✕ (`closeRow`), Escape and Back give the full list again; a cold
  link opens into the split. The list's column is a container
  (`listpane`): under 361px the switch, the pick bar and the foot take the
  320px phone's forms, and a day bar keeps one line (its "yesterday" cut
  with an ellipsis; at 281 it wrapped to four lines, and the rows under it
  moved as the list narrowed). The reader's left margin is 30px there, room for a
  fold caret's 44px halo inside the pane.
- **Month, the Planner and Media** are sheets, so at the tablet they are
  wide cards (`min(900px,94vw)`), not the pane's layouts; an entry opened
  from them closes the sheet and opens into the split beside the list (the
  design's "over the pane, ‹ Month" assumed they were layouts: as sheets,
  the list under them is the phone's way back too). Tasks splits like the
  List.
- **Sheets** are centred cards, `min(560px,92vw)` (the wide ones
  `min(900px,94vw)`), at most `100dvh - 48px` tall, scrolling inside with
  their head and foot row pinned (B's rule, at every height). The ⋯ sheet
  is a card of tiles, `repeat(auto-fill,minmax(112px,1fr))`.
- **The chats and the rooms** split at 600 (`LAD_Q.two`), the list
  `clamp(260px,38%,340px)` (340 on the desk, as before). In the split the
  list's head puts Receptionist on a row of its own (at 260 the title was
  "C…"). A thread's header reads the thread's own width
  (`@container chth`, 599 and 400): a thread at 340 is a phone's. The
  title takes what the row leaves (`flex:1 1 0; min-width:0`, its
  ellipsis), where a 96px floor wrapped ⋯ on a cold start's fallback font
  (the design's 8b). The desk's narrow threads (the dock's windows, the
  Code view's column, a course card's Navigator) are no containers, so
  keep the desk's header.
- **The script.** `LADDER = {phone:599, two:600, below:1099, desk:1100,
  short:420, tall:421}`, `LAD_Q.tablet` and `tabLay()`; `onLadder` follows
  the two- and tablet queries too. `placeToast` dodges the docked stack
  below the desk.
- **The tests.** `duo.py --gate` walks 669x867, 951x585 and 852x393 as
  well, and runs the turn walk: 669 <-> 951 with the editor (split both
  ways, ✕ not ‹), the drawer (out with its scrim both ways), the ⋯ sheet
  and the switch, and the unfold 382 -> 669 -> 382 with the editor (the
  layer, the split, the layer). At the tablet the keyboard is laid over
  the page's foot (iOS does not resize the layout; a resized 951x385
  would be the short phone) and six lines of the field must be clear
  (9.8 at 951x585). perf.py's `split` (DUO_IN_L): a row opened and closed
  by ✕, six times. tests.js reads the split's state through the shim's
  `TEST.tablet`. targets.py is unchanged (C3's); its narrow-header walk is
  at 600, 669, 840, 951, 1099 and 1100.

## 8. The pointer rule (slice C3, built 2026-11-27)

The targets follow the pointer, not the width. "Coarse" is
`(pointer:coarse)`, the primary pointer, never `any-pointer` (a touch
laptop at its mouse keeps the desk); the hover hints stay on
`(hover:none)`, as they were ("Hints by device").

- **The 44px rules.** Every `min-height` / `min-width` a target had in a
  `(max-width:1099px)` block ("below the desk", the chat thread's header,
  the front door's minimise and hang-up, the help's key rows, the yeoman's
  strip, the planner's grips, the star chart's card and clock, the pane's
  switch) is in a `@media (pointer:coarse)` block right after the block it
  left, so the cascade's order is as it was. The rest of those blocks is
  layout and stays by the width: paddings, the 16px fields, the list's
  62px rows, the elbow frame's foot and New's 56px square, the time
  column's 46px. The phone's own blocks (under 600, or the short phone)
  keep theirs: the phone is always under a finger in practice, and B's
  short phone sizes its bar there.
- **What changes, and where.** Under a finger nothing below 1100 changes
  (the coarse blocks give the same sizes the width did). A mouse at
  600-1099 (a desk window narrowed, D1's tablet) now has the desk's
  compact controls. A finger at the desk's widths (an iPad, the Duo's
  inner display in a large window) now has the 44px targets: the header's
  pills 52 tall, the fields, the drawer's buttons, the column grips as
  buttons. 1100 and up at a mouse: nothing (shots.py, pixel-compared).
- **The focus guards.** `kbShy()` is `coarse()`: a finger at any width
  keeps its keyboard down until a tap asks for it, a mouse at any width
  gets the focus. At 951 under a finger the editor no longer takes the
  focus when it opens (the baseline and C2 gave it, since 951 was not the
  phone's pane); at 1100 and up with a mouse, nothing changes.
- **The grips.** Under a finger `.colgrip` is a 44px square button on the
  column's edge at its middle height, a 4x24 mark in it (only the square
  takes a touch; the edges above and below stay the columns'). A tap
  steps the column through three widths, `gripStep`: narrow (its least),
  its default (the stylesheet's) and wide (halfway from the default to
  its most), to the next past the width it has, wide round to narrow; a
  second tap inside 300ms resets it, as a mouse's double click does (the
  step waits out those 300ms, the grip lit at once: a width moved at the
  first tap carried the grip from under the finger before its second). A
  drag from the button still sizes it (past 6px it is a drag, not a tap).
  The tablet has none: its split is `--splitw`. "Every drag has a button"'s
  last "none yet" row is `gripStep`, and rules.py [drag] passes it.
- **The desk's own views under a finger** (where no phone rule reached):
  the columns' fold buttons are 44px squares, the reader's left margin is
  30px (the tablet's, a fold caret's halo inside the pane), the media
  ribbon's wrapped rows 6px apart, the planner's rows the phone's 48px,
  the Day view's ＋ rows 44px tall; the entries' grip keeps its square on
  the list's side of the edge (over the reader it took a fold caret's
  halo). Left: the desk's day grid, whose blocks are as tall as their time
  (half an hour 22px) - a finger's needs the grid's own scale, a slice of
  its own (targets.py's UNTIL, TODO.md).
- **The tests.** targets.py walks the desk at 1280x800 with touch beside
  the phone (every screen and view, the grips 44px each way, a tap's three
  widths, a double tap's reset); duo.py's gate is unchanged in its sizes.
  shots.py at 390, the Duo's five, 852x393 with touch and 1100 and 1280 at
  a mouse, before and after, pixel-compared.


## 9. The poses (slice D, built 2026-11-27)

The Duo half-folded: the book (upright, the fold down the middle, two
segments side by side, 669x867) and the laptop (on its side, the fold
across, two segments one above the other, 951x585). Safari tells a page
where its fold is only through the Viewport Segments API, behind a feature
flag; the Device Posture API (`folded`) behind another. Both are CSS here,
and nothing reads them in the script.

- **Without the flags** (every Safari as shipped, every other browser on
  the Duo): `(horizontal-viewport-segments:2)` and
  `(vertical-viewport-segments:2)` are features Safari does not know, so
  each query is false and its block never applies; `env(viewport-segment-*)`
  is never read outside those blocks. The page is C's tablet: the fold runs
  through whatever is under it, as at the baseline. Opened flat with the
  flags on, the screen is one segment: the same.
- **The blocks** (the stylesheet's "the poses: a fold", after the tablet's):
  `(pointer:coarse) and <the pose's query> and (min-width:600px) and
  (min-height:421px) and (max-width:1099px)`. A finger only, the tablet
  only: the desk at a mouse, the phone and the short phone never see them;
  a fold at a mouse keeps the tablet (`duo.py --segments` checks it). The
  hinge is `--seghinge`, one segment's far edge to the next one's near edge
  (0 on a screen that bends without a gap).
- **The book.** `--splitw` is `env(viewport-segment-width 0 0)` (324 at 669
  with a 20px hinge), the entry's pane starts past the hinge: the list the
  left page, the entry the right. No entry open: the list full width across
  both, as at the tablet (D1). The header keeps its groups either side of
  the fold (the status line its first count only, as the 430px phone gives
  way; Stats has the rest); the entry's head a step tighter (its gaps 4px,
  so ✕ stays on a 325px page); a sheet (all but the chats, the queue and a
  course, which lay themselves out) a card in the right page, the wide ones
  (Month, the planner, Media) too; the drawer no wider than the left page;
  the toast in the right page, the read-out in the left.
- **The laptop.** Read above, tap below: the header goes to the foot (CSS
  `order`, the same bar); the list's rows fill the upper segment, its switch,
  search, count and New the lower; the entry's text (the reader, or the
  editor's field) the upper, its head and its Dictate bar the lower, at its
  foot; a sheet a card in the lower segment scrolling inside, the drawer
  too. The lower half is then full (at 951x585: 283px, the list's controls
  218 and the header 63), so the voice read-out alone sits above the fold,
  at the upper half's foot, over the last rows, as the phone's toast lies
  over its last row. `placeToast` dodges the header and the entry's head at the foot (its top
  below the screen's middle: never the top bar or the short phone's side
  bar), so a toast stands over the bar.
- **Not done** (cheap only, a placement and no second layout): the chats,
  the queue and a course in the laptop (the original order's "conversation
  above, input below"); the front door's bar; re-sizing the canvases on a
  posture change (the star chart, the graph and the planner re-measure on
  a resize already, and a fold's change is one).
- **The tests.** `duo.py --segments`: Chromium has both APIs, and CDP's
  `Emulation.setDeviceMetricsOverride` with a `displayFeature` makes a real
  fold (`setDisplayFeaturesOverride` alone did not, on Chromium 153; and
  Playwright's own screenshot re-sends the metrics and drops it, so the
  walk captures by CDP). The book and the laptop at 669x867 and 951x585,
  a 20px hinge: every control's visible part off the hinge, every control
  reachable, the sheets inside, the split on the fold, each sheet, toast and
  drawer in one segment, read above and tapped below; then the fold at a
  mouse ignored. rules.py [ladder] holds the queries to the block.
- **For the captain.** Settings > Apps > Safari > Advanced > Feature Flags:
  "Device Posture API" and "Viewport Segments API" on, then reload. Not
  checked on a Duo: what Safari reports for the hinge's width there is
  unknown (the walk assumes 20px; 0 works the same).

## 10. The deck (slice E1, built 2026-11-27)

The deck (deck.html) has one line for a finger, `body.touch`
(`(pointer:coarse)` at boot, or `?touch`), and one width line, 600 (the
PADD's two columns become one). E1 measures it at the Duo's sizes and fixes
what the walk finds, under `body.touch` alone, so a mouse sees nothing new.

- **The walk**, `test/deckduo.py` (a heavy job): deck.html?demo in
  Chromium with a finger, the console in its frame on perf.py's fake API,
  the safe areas by CDP's `Emulation.setSafeAreaInsetsOverride` (an
  iPhone's, assumed: 59/34 upright, 59 a side and 21 at the foot on its
  side; the Duo's are not published). One boot, then each size by a resize
  of the live page: the five Duo sizes, 390x844 and 852x393. On the start
  card, the HUD (walking, holding a pad, the map, the bridge at night
  watch) and each sheet (the PADD, the spoken orders, the turbolift, the
  transporter, the helm, the talk sheet, the console): every control 44px
  each way, whole on the screen or scrolled to, clear of the safe areas,
  its words 11px or more and 4.5:1 on its own background; the HUD's pieces
  (the place, the hand, the buttons, the hint, the near list, the chips)
  apart and the crosshair under none of them; a sheet inside the safe
  area, its body 120px or scrolling, and on a short screen (420 or less)
  its header one row (72px or less). `--turn` resizes 669 <-> 951 and
  382 -> 669 -> 382 with the PADD, the talk sheet and the map up: the
  canvas, its drawing buffer at the pixel ratio, the map's overlay, the
  camera's aspect and the console's frame over its slot follow, no reload.
  `--mouse --shots` takes the desk's pictures at 1280x800 with the 3D view
  hidden (one software frame of the ship at that size outlasts a
  screenshot's wait; nothing of E draws in it) for a pixel compare.
- **The baseline**: 146 findings over the seven sizes. On every size: the
  pills 40px in the sheets, 42 on the HUD and 36 on the start card, the
  PADD's search and kind 33, the transporter's name 36; the hint at the
  foot under the action buttons. Upright under 400px the buttons' middle
  row (Beam ... PADD) ran off the left edge: Beam and Helm out of reach on
  an iPhone. The console's sheet kept its own `2vh 2vw` inset, under the
  island and the home bar (`#console` outranked `body.touch .sheet`). At
  594x368 the start card's Engage under the side's inset, and the helm's
  cards squashed to 36px (the grid's rows shrank, as the console's ⋯ tiles
  did in C1). The map's near list sat above the buttons by their height,
  not their top, so 24px over them upright (the home bar's inset left out).
  The grey pills on the HUD (Map / 3D view, Night / Day) had the amber of
  the others behind their pale words, unreadable at every size.
- **The fixes** (deck.html's "a finger at every size" block, after the
  touch rules): the pills and fields 44px; the buttons' rows wrap inside
  the screen (6px gaps, 10px a side, so at 594x368 they stay three rows,
  their top below the crosshair); the hint under the hand's slots, as the
  map had it; the console's sheet and the start card inside the safe
  areas; the sheets' card grids `grid-auto-rows:max-content`; the grey
  pills grey; the near list placed by the buttons' measured top. One
  height query, `(max-height:420px)`, the console's short line (its ladder,
  section 6), no new number: the talk sheet's name and role share a line,
  its order rows 2px tighter, for the conversation's room at 368; a
  sheet's header keeps one row (its grey subtitle goes; the console's
  pills a step narrower and its title gone, where it wrapped Back to deck
  to a second row, a 118px header with one row of the journal under it).
  The hint, now at the top, is hidden while a sheet is up (it read through
  the sheets' glass).
- **After**: 0 findings at the seven sizes, the turn walk passing. The
  desk at a mouse: 11 pictures, 8 the same to the pixel, 3 differing only
  in words that move with time (the sync pill's save state, the console
  frame's clock).
- **The night watch** at 368: its pill (Day) and the hint are read on the
  dimmed bridge like any other; the pill was one of the unreadable grey
  ones.
- **The review** (a fresh-context reviewer on the diff and the pictures):
  no blocker; the console's two-row header at 368 (High) and the hint
  through the sheets (Medium) fixed as above; the dead hint rules folded
  into one. Left: the busiest contexts (a pad aimed at while one is held,
  4 rows at 368) are not walked - their top row is short and right-aligned,
  so it ends right of the crosshair, but no picture shows it; the debug
  readout (`#gstat`, tapped on) lies under the hint's new place.
- **Not done**: the desk's top-down view at a mouse shows the same amber
  grey pills (the rule is a finger's, E's; TODO.md). The pixel ratio's
  floor on the inner display (1, after the adaptive step) is unchanged:
  its frames are not measurable in software WebGL.

## 11. The deck's poses (slice E2, built 2026-11-27)

The deck half-folded, behind Safari's two flags as the console's D (section
9): CSS only, in deck.html's "the poses: a fold" blocks, after the top-down
rules. The deck has no ladder; the block's comment names its two queries
once, as index.html's ladder block names the console's, so `rules.py` has a
place to read if the deck ever joins it. Each block is the pose's query with
the console's tablet line (`(min-width:600px) and (min-height:421px) and
(max-width:1099px)`, the console's numbers, no new one) and its rules under
`body.touch`, the deck's finger; `env(viewport-segment-*)` is read only
there, `device-posture` is never a condition, and the script reads neither
API. A fold at a mouse keeps the desk.

- **One rule for both poses**: the 3D view in the first segment, what is
  tapped in the second, nothing tapped or read on the fold's band. Two
  custom properties carry the edges, `--fv` where the view ends and `--fc`
  where the controls begin. The view is the canvas's box (`VW`/`VH`, its
  ResizeObserver, section 10), so sizing the canvas and the map's overlay
  to the first segment is the whole of it: the camera's aspect, the map and
  the taps (`toNDC`) follow, and a phone-like segment gets the portrait's
  wider field as an upright phone does.
- **The laptop** (951x585, the halves 282 and 283 with a 20px hinge): the
  canvas, the crosshair, the aim's label, the place, the hand's slots and
  the hint above (the FPS line at the view's foot); the action buttons on
  the lower half's right 60% (three rows, as before; capped at the half's
  top and scrolling past it, so the busiest context cannot reach the
  fold), the chips at its top left (the call's in the voice chip's place
  when that one is hidden), the near list at its foot on the
  left, beside the buttons (the script's inline `bottom` above the buttons
  is overridden: there it would cross the fold), scrolling in what the half
  leaves. Every sheet (the PADD, the spoken orders, the turbolift, the
  transporter, the helm, the talk sheet, the console) is a card in the lower
  half, its header one row (the short screen's rules: the subtitle and the
  talk sheet's line break go), its body scrolling: the PADD's two columns
  each, the journal's rows a column tall. The talk sheet's conversation (the
  console's chat in the frame, its input at its foot) is above its order
  rows, which sit last, nearest the thumbs. The start card is in the lower
  half too, the ride's words in the upper's middle.
- **The book** (669x867, the pages 324 and 325): looked at as ordered, and
  things fell on the fold - the crosshair and the aim's label (the screen's
  middle), the hint, the place's pills (315px, a pixel over), the chips,
  the version mark, the ride's words, the action buttons' middle row (Helm
  on the hinge), every sheet (full width under a finger, the PADD's dates,
  the helm's cards, the console's frame) and the start card (Engage beside
  the fold, Back to console on it). Built as the laptop, turned: the view
  the left page (the place's room name cut to fit, the hand's slots in the
  page), the buttons, the near list, the chips and every sheet and the start
  card the right (the console's sheets go to its right page too); the
  PADD's one column there, as under 600.
- **Under a sheet or the start card** the buttons and the near list are
  hidden in both poses: the card lies over them in the second segment and
  they read through its glass.
- **A fold made or unmade** with the screen's size the same (opened flat,
  then half-folded): the canvas and the camera follow by their
  ResizeObserver, but the console's frame followed only `resize`, which a
  fold does not fire in Chromium, and stayed over the sheet's old box. A
  ResizeObserver on the two slots (`#cslot`, `#tslot`) now calls
  `framePlace` too (script, reading no API: the slots' boxes).
- **E1's PADD**, found by the walk's new check (the sheet itself never
  scrolled): at 669x867, 951x585 and 852x393 flat the PADD's right column
  (the rooms, the crew's calls) ran past the sheet, whose overflow clips and
  does not scroll, so its last buttons were out of a finger's reach (E1's
  walk scrolled the clipping sheet to them, as no finger can). Under a
  finger its two columns now scroll each, the journal's rows a column tall
  (in a scrolling column the list's `flex:1` shrank to nothing: the
  review's catch at 852x393); the phone's one column scrolls as a whole as
  before. The walk holds the PADD's rows at every size now.
- **The tests.** `deckduo.py --segments`: the fold by CDP as `duo.py`'s
  `seg_page` (copied: duo.py walks at import), the laptop at 951x585 and
  the book at 669x867 with a 20px hinge, pictures by CDP with the fold drawn.
  The queries matching; the canvas the first segment and the camera's
  aspect its own; on each of fourteen screens (E1's twelve, the chips, the
  near list beside one of the crew, the ride's fade) E1's checks and nothing
  tapped or read on the band (every control and every line of words, cut
  by its clipping ancestors, the console's frame as one box); the view's
  pieces in the first segment and the controls, the sheets, the start card
  and the frame in the second; in the laptop a sheet's header one row and
  the talk sheet's rows under its conversation; the PADD's journal rows
  shown. Then the fold taken away and given back with the console and the
  talk sheet up: the view, the camera and the frame follow. `--segments
  --mouse`: the same folds at a mouse ignored (the view the whole screen,
  the crosshair at its middle, the PADD the desk's). The baseline on main:
  59 findings over the two poses; after, 0.
- **The review** (a fresh-context reviewer on the diff and the pictures):
  no blocker; the PADD's rows at 852x393 (High), the buttons read behind
  the start card, four rows of them at half the width, and the FPS line
  under the near list (Medium), the call chip's gap and the observer's
  comment (Nit), all fixed as above.
- **Not done**: the stick and the look take the canvas only, so in the
  laptop the lower half's empty black takes no walk (a thumb walks on the
  view, as before); the busiest HUD (a pad aimed at while one is held) and
  `#gstat` as in section 10; the chips under the island upright at E1's
  sizes (they sit at 14px from the top on every phone, under no inset: in
  the book they are moved into the safe area, elsewhere TODO.md).
- **For the captain**: the flags as in section 9. Not checked on a Duo.

## 12. Back in the system's column (built 2026-12-04; the split windows 2026-12-05)

The captain's order: on the outer display, Back in the right column where
the phone's clock and wifi are, taking no room from the app, on the iPhone
Duo only. 0.437.0 put it there as the page's right safe-area inset (the
page is not under the column: never showed); 0.438.0 gave it the page's
own 52px strip beside the column (it took room from the app). Both rolled
back on the captain's word. 0.439.0 widened the page under the column and
0.439.1 read the tap by its place; the captain then confirmed that a tap
on Back there works on his Duo's outer display (which app, Safari or the
home-screen one, he did not say). docs/features/duo-edge-column added New
under Back, moved the stack to the column's foot (his word of 2026-12-05)
and drew the column in the inner display's two windows (0.441.0). On his
Duo that day Back was right and New "glitching" (he did not say how): New
was taken out of the column the same day, with its lift, its cancel and
its `touchend` refusal, and Back's own handler of 0.439.1 put back. The
only New is the list's own, at the foot. His screenshot of 2026-12-06
(0.441.1, a new entry from the foot's New) showed what the glitch was, and
that it was never New's: with the page widened, Safari, bringing the
focused field into view, slides the whole page left by the column's width
(the editor cut off, Back over the keyboard). Since then the page is not
widened while a text field has the focus.

- **The widening** (`duoCol`, at boot and on every resize): on a 466-wide
  screen (`screen.width`, no other iPhone's) whose shown part
  (`visualViewport.width * scale`) is 370..383 and upright, the viewport
  tag becomes `width=466,height=<the window's>,minimum-scale=1` (section
  1, DuoWide's way) and `html.duocol` is set; turned (594) or unfolded,
  the page's own tag comes back. The height is the window's. While a text
  field has the focus (`fieldFocused`, read on `focusin` and a task after
  `focusout`) the page's own tag is back and there is no column: at its
  own width the page has nowhere to slide, and the keyboard covers Back's
  place. `duo.py --column` checks the tag, not the slide (Chromium does
  not slide): on a Duo, the captain's eye.
  Still widened, a part read as the whole 466 keeps it.
- **The console stays 382**: `html.duocol body` has `margin-right:
  var(--duocol)` (466 less the part shown, 84) and `contain:layout`, which
  makes body the containing block of every fixed panel: the sheets, the
  editor and `#ov` stop at the column with no rule of their own. The 430
  steps of the ladder also read `(device-width:466px) and (max-width:480px)`,
  the widened page alone (466 on the outer display, some 469 to 476 in a
  split window; 480 is under the Duo's next width, 594), so it keeps the
  narrow console's tightening and a 440-point phone (no 466 screen) keeps
  its roomier header.
- **Back's place**: `#bkcol`, moved out of body to `<html>` and fixed
  over the column, is a flex column ending at its foot
  (`justify-content:flex-end`, `padding-bottom:var(--duofoot)`). Its one
  control is `.colb`: a `.pill.go` stood upright (the symbol over its
  title, `--rpill`), 64x88 by its own width, so a column of another width
  draws the same box. Back (`#bBackCol`) is at 368..456 of 580: where it
  stood over New in 0.441.0, the place the captain found right, kept by
  `--duofoot` (`124px + env(safe-area-inset-bottom)`, the one number to
  change by hand). Nothing begins above 40% of the height: the upper part
  is the phone's (the clock and the wifi mark end 151 points down on the
  captain's screenshot), and the old place 164 points down is gone.
- **Back**: drawn only when the console pushed the step below
  (`history.state.lcars`, `paintBack()` from `writeState`, the `popstate`
  handler and `reportView`), so it can never take the browser out of the
  console. Its tap is `backStep()`, taken as the finger lands
  (`pointerdown`): `.pressing` in the tap's frame, one `history.back()`, a
  second tap before its `popstate` nothing. Hidden (`visibility`) while an
  unrouted panel's scrim (the ⋯ sheet) or the filters drawer is up, and
  under the clock screen (`body[data-amb="on"]`: a tap on the strip never
  reaches it, so it would step back under a screen that stays). The
  voice's "back" (`backSaid()`, "go back", "step back") takes the same
  step at any size; with none, the open entry closed as "close" closes it,
  else "nothing to go back to".
- **Chat** (the captain's order of 2026-12-12: "a chat button on the
  right edge so I can quickly jump to the chat view"): `#bChatCol`, a
  second `.colb` in `#bkcol`, so Back's box, place and look by the same
  rules and no CSS of its own but one line. `paintBack()` shows it exactly
  when Back is hidden (no step below), so the two never share the column;
  one more rule hides it (`visibility`) over an open entry
  (`body[data-pane="edit"]`), another layout (`body[data-lay]`: Tasks by
  a link) and any overlay, which with no step below is a page reached
  cold: it is the list's button. Its tap is
  `colChat()`: `.pressing` for 600 ms and `chatsList()`, what the header's
  Chats button calls. The chats' step puts Back where Chat stood, under
  the finger that is still down, so the two share the tap's code (`COLGO`,
  one `pointerdown`, one clock for the click passed over) and `backStep()`
  passes while anything in the column is pressed: a double tap opens the
  chats and leaves them open. No key or order of its own: **A** and
  "chats" open the same view at any size. `duo.py --column`'s `col_chat`
  walks it in the three windows, `col_box` measures it as it measures Back.
- **Back from another app** (the captain's Duo, 2026-12-13: the column's
  buttons gone after a switch away and back; not reproduced, no Duo
  here). Two ways it can go, both closed. Hidden (`document.hidden`),
  `duoCol` decides nothing: a size reported as the app leaves took the
  column away, and the page's own tag back changes no width, so no
  `resize` came to draw it again. Shown again (`visibilitychange`, a
  `pageshow` from the cache) `duoBack` looks afresh, at once and at 300
  and 1200 ms, a remembered refusal forgotten; and where the widened tag
  is still written but the layout is no wider than the part shown
  (Safari no longer honouring it), the tag is written again. `col_away`
  in `duo.py --column` checks both with the page's readings stood in for.
  **Owed: his word that the buttons stay.**
- **The tap, by place**: the window's `pointerdown` reads the touch by
  where it is, not by what it hit (0.439.0's click never came on the
  captain's Duo, and DuoWide notes Safari's strip takes every touch): in
  Back's box, drawn and visible, `backStep()` at once. The click that
  follows a touch within a second is passed over; a click alone (a key,
  VoiceOver) steps, in the page's first second too. Not drawn, it is
  dead. Nothing else of the column listens: no lift, no cancel, no
  `touchend` refused.
- **The inner display's two windows** (the part shown 384..386 on the
  same 466 screen, upright in shape): the same tag from the same line,
  and then nothing assumed, since no Duo has shown it.
  - *The measure*: the column is the layout's width
    (`documentElement.clientWidth`) less the part shown. It counts only
    at 64..95: a 64px control fits and the ladder's 480 holds.
  - *The side*: `visualViewport.offsetLeft`, the shown part's left edge
    in the layout. 0 (a point either way): the strip is on the right. The
    column's width: the strip is on the left, and `html.duoleft` moves
    body's margin and `#bkcol` to the left (two rules; body's containment
    brings every fixed panel along). Anything else is no reading.
  - *The refusal*: the look taken as the tag is written is often too
    early, so one later look is booked (300 ms; `duoTry` holds the part
    shown it is for, and a resize before it looks by itself). If that
    fails too, the rounded part shown is remembered (`duoNo`) and the
    window is no split window until that number changes: the off branch
    takes the classes off and puts the page's own tag back whenever the
    tag is not the page's own, which is the console as at 385 wide with
    no Duo. No look is booked again at that size. A try whose readings
    moved before its later look is refused the same way, so the tag is
    never written and taken back in turns. Turning to 951 and back tries
    once more.
  - Where it takes, the console is drawn across the whole layout for up
    to 300 ms before the column is set, at a load and at a turn into the
    shape. The outer display's path does not wait and does not measure:
    its lines are as they were.
- **The tests**: `duo.py --column` (in `--gate`), its windows a table
  (`WINS`): the outer one, 466x580 with the visual viewport reading 382,
  and two split ones, 475x571 reading 385 with the shown part at the
  layout's left edge and at its right (Safari's widened page stood in
  for; Chromium lays the tag out 475 wide there, so the column measures
  90, a number the page cannot have typed). In the outer window: Back's
  box 64x88 whole in the column, not above 0.4 of the height, its foot at
  the height less the computed `--duofoot`, the console left of it, over
  an entry, Help and a chat thread; the column empty on a cold load and
  during "scanning…"; five pages left by Back and by the browser's Back
  to the same place; hidden under the ⋯ sheet, the drawer and the clock
  screen, a tap there nothing; a double tap one step; a tap on the bare
  column where New stood nothing, and the foot's New, tapped at its edge
  by the column, opening a new entry with the focus in its field. In each
  split window: the column on the strip's side and as wide as measured,
  Back in it, every layer inside the part shown, no sideways scroll, Back
  as the browser's, hidden under the ⋯ sheet, the foot's New working,
  targets.py's probe and axe. The window where the tag is ignored (385x571, the 466 screen,
  `is_mobile` off): no column, the page's own tag, the header's, list's
  and foot's boxes of the same window with no Duo's screen, the tag
  written twice (the try, the putting back) and not again. None at the
  other sizes; a split window turned to 951x585 and back loses the column
  and gets it again; "back" said from Help at a desk.
- **For the captain: not checked on a Duo.** Back's tap on the outer
  display is known from the phone, and its lower place found right
  (2026-12-05). The split windows were seen in Chromium alone. What to
  look at:
  1. Outer display, upright: Back alone in the right column, where it
     was; the list's New at the foot as before, the keyboard rising.
  2. Opened, on its side, two windows, the console in the right one: is
     there a column on the window's right with Back (once an entry is
     open), the console beside it and not under it?
  3. The same with the console in the left window: is the column on the
     window's left?
  4. In both: does a tap on Back work? Is anything of the console cut
     off or drawn under the strip, and can the page be dragged sideways?
  5. In both: if there is no column, is the console as it was before?
  6. Which app this was in (Safari, the home-screen app), for the record.

  Most wrong guesses about Safari end in item 5: the page measures, does
  not believe what it reads, and leaves the window as it was. Two cannot
  be caught by any reading, and items 3 and 4 are there for them:
  - *The side* (the feature's design, G6). The page learns which side
    the strip is on from one number, and "the strip is on the right" and
    "Safari does not report that number" both read 0. If Safari does not
    report it, the console in the left window gets its column on the
    right, and its left edge lies under the strip.
  - *Under the strip, or a page that pans* (G7). The page takes "wider
    than the part shown" to mean "drawn under the strip", as on the outer
    display. If Safari instead shows a wider page that slides, every
    reading is the same and the console can be dragged sideways.

  Either one seen, the split windows' column comes out (one term of
  `duoCol` and the two `duoleft` rules) and the outer display's stays.
  Also unknown: whether a touch in a split window's strip reaches the
  page (if not, Back is drawn and dead; the browser's Back still
  works), whether the phone draws anything in the
  lower part of either strip (`--duofoot` raised by hand), and whether
  the home-screen app widens as Safari does.

## 13. Upright, the entry has the page (2026-12-10)

The captain's order, spoken, through Number One: opened and held upright
(669x867) with an entry open he reads the entry, not the list beside it;
turned on its side (951x585) the split stands. Section 7's split gave the
entry 388px of 669; it now has 625.

- **The orientation is the default and the turn is the switch.** At the
  tablet (the ladder's 600-1099, over 420 tall) with an entry open
  (`data-pane="edit"`): `(orientation:portrait)` folds the list to the
  desk's rail (`#listrail`, "entries" written down it: 30px, 44px under a
  finger, the target itself) and the entry takes the rest; landscape is the
  split at `--splitw`. It is CSS alone (`LAD_Q.upright`, the tablet's query
  and the orientation), so a turn is laid out by the browser in the frame
  it reports the new size, with no script between and nothing stored to
  disagree with it. `(orientation:portrait)` over a width compared with a
  height in the script: it *is* that comparison (the viewport's height not
  under its width), made by the browser, the same in every engine, and it
  reads no sensor; the keyboard does not flip it on iOS (the layout
  viewport is not resized) and a screen it could squeeze under 421 tall is
  the short phone's anyway.
- **A tap is the override until the next turn.** The rail unfolds the list
  (the split, the entry still open); the list's fold button («, shown at
  the tablet beside an open entry, 44px under a finger), the 2 key and
  "hide the list" / "show the list" ("fold", "unfold") fold and unfold it,
  either way up: on its side too, when he wants the room. It is
  `body[data-tlist]` (`on`, `off`, or absent: the orientation's own), set by
  `tabList`, and forgotten (`tabReset`) by a turn, a row picked (its own
  included: the row opens and the list folds again), a new entry, and the
  entry closed (✕, Escape, Back: the full-width list, as before). A
  save's re-select of the open entry leaves it alone. With no entry open
  the orders answer in a line (the list is the page), as on a phone.
- **No stored preference**, as designed. The desk's `lcars.layout` is a
  preference because a desk's window does not turn; here the turn already
  says what he wants each time, and a stored fold would be the one thing
  able to fight it.
- **The folded list keeps its box.** It is hidden (`visibility`) at its
  full width and a negative margin draws the entry over all of it but the
  rail: its scroll offset, its rows' heights and its selected row are as
  they were when it unfolds, with no script run on a turn. (`display:none`
  forgets the scroll; a pane narrowed to the rail lays its rows out again.)
- **New at the lower right** (the captain's word of 2026-12-14, "I did
  not want that gone", and "lower right, not left"): the fold took the
  foot's New with the list, and beside an open entry there was none to
  tap. Folded, New alone of the hidden pane is drawn, the foot's own pill,
  at the right end of the entry's foot bar (`#edactions`, which keeps
  `--neww` clear for it: in the bar's row, never over the text), the speed
  dial opening above it as on a phone, lifted with the bar over the
  voice's read-out (`--nlift`). It is placed from the foot, whose left
  edge is the screen's (the pane is a container: a fixed box would be the
  pane's), and the pane is raised over the entry to carry it, everything
  else in it hidden. Unfolded it is at the list's foot again. `duo.py
  --turn` checks it wherever it checks the rail.
- **The fold's two poses keep their layouts** (section 9): two segments
  are two panes, in the book side by side and in the laptop read above and
  tapped below. Each block undoes the fold and hides the fold button; an
  order there changes nothing seen (the script never reads a pose).
- **A mouse's window** 600-1099 wide and taller than wide folds too (D1:
  the size alone sets the layout), its rail 30px.
- **The tests**: `duo.py --turn` (in `--gate`): 669 the rail (44px wide,
  the entry from 44 to 669, the list hidden, nothing set), the rail tapped
  (the split, the fold button 44px, the list's scroll kept), folded by its
  button, 951 the split with the tap forgotten, folded and unfolded by
  hand there, turned while folded by hand to 669 (the rail, nothing kept),
  to 951 again (the split) and back, a row picked (its entry open, the
  list folded), ✕ (the full list); the phone opened 382 -> 669 with an
  entry up lands on the rail. tests.js, "the fold": the same by the taps,
  the key and the four orders, no key written to localStorage, the plain
  answers.
- **Not checked on a Duo or an iPhone.** Seen in Chromium alone.
