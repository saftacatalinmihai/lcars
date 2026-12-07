# Design: the Duo's edge column, Back and New

For spec.md as it stands after the go of 2026-12-05 (AC-1 to AC-7). Line
numbers are `lcars-ui/index.html`'s at 4e3b0c37. Everything is in the
page and in `lcars-ui/test/duo.py`: no C, no route, no entry, no setting,
no localStorage key, no order, key or palette row.

Two things differ from the order's wording, both because the spec says so:

- **The 164 top zone is not the token.** AC-7 (the owner's word at the
  design checkpoint) replaces it: the stack stands at the column's foot.
  The one token is the foot inset, `--duofoot`; "the top zone" is whatever
  is above the stack, and no rule holds a 164 any more. A `--duotop` that
  nothing reads would be an option with no caller.
- **`col_none`'s line "DUO_SPLIT: no Back" changes its window**, see 5.
  It is not loosened: the spec reversed what it asserted (AC-4), and the
  window where nothing may be drawn (AC-5) gets a stricter check.

## Reuse map

| AC | delivered by (header function, page family, view) | extension needed |
|---|---|---|
| AC-1 New in a fixed second slot | `#bkcol` (7193), `.pill.go`, `ic` symbols (`#i-new`), `html.duocol` and body's `contain:layout` (4707-4709) | one `<button id="bNewCol">` in `#bkcol`; `#bkcol` becomes a flex column and the two buttons share one class, `.colb` (the rule `#bBackCol` has today, 4710) |
| AC-2 drawn only while its twin is reachable | the hiding rule at 4715 (`:has(#ov.on:not([data-route]))`, the drawer), `body[data-pane]` (21575), `#ov.on` | one selector added to that rule, for `#bNewCol` alone; no JS |
| AC-3 the tap by place, on the lift | the window `pointerdown` handler (37030), `backStep` (14041), `newEntry` (21726), `.pressing` (595, 602), the click passed over after a touch (37037) | the handler read from a table of the column's controls; `pointerup` and `pointercancel` |
| AC-4 the split windows | `duoCol` (37061): the 466 screen, the shown part, the tag, `--duocol`, the resize | a second band of the shown part, a measured column, a side |
| AC-5 none where it does not take, none elsewhere | `duoCol`'s off branch (37068-37071: the class off, `VP_OWN` back) | the split's refusal goes through that branch |
| AC-6 the words | `site/manual/pages/00-start.md` line 22, `site/manual/build.py`, iphone-duo.md 12, TODO.md line 11 | text |
| AC-7 the stack at the foot | the same flex column as AC-1 | `justify-content:flex-end`, `padding-bottom:var(--duofoot)` |
| the checks | `duo.py --column`: `app`, `COL`, `VIEW`, `STEPS`, `go`, `col_*`, `axe`, `SAYS`; `targets.py`'s probe as `fit_walk` runs it | `app` takes the window as data (5) |

"new entry" and "back" are `VCMDS` rows already and call `newEntry` and
`backSaid`: nothing is added to `VCMDS`, `KEYS` or the palette, so no
`tests.js` line (the spec's own note).

## Shared code changed

**The column's controls, one table** (beside the handler it replaces,
37024-37037, in "wiring"; no new block):

```js
// a control of the column: what it calls, and whether on the landing
const COLB = { bBackCol: [backStep, true], bNewCol: [newEntry, false] };
function colAt(e)   // the drawn .colb under the point, or null
```

- `colAt(e)`: returns null at once unless `html.duocol` is set (one class
  read: nothing is measured at any other size, so the frame budget's
  scenarios are untouched); then, for each `#bkcol .colb`, its first
  client rect, `visibility` not `hidden`, the point inside. This is the
  place read the handler does today for Back alone.
- `pointerdown` (window, capture): `colDown = colAt(e)`; none: return.
  `colT = performance.now()`. A control on the landing (Back) is called;
  another gets `.pressing`.
- `pointerup` and `pointercancel` (window, capture, one loop over the two
  names): take `colDown` and clear it; nothing for none or a landing
  control; `.pressing` off; if `colAt(e)` is the same button, its function
  once, with no argument (`newEntry()`: the event must not be its `title`).
- `click` on both buttons, one handler: the function, unless a touch was
  seen in the last second (`colT`), as `backDown` does today.
- One action per touch falls out: `colDown` is cleared on the lift; after
  `newEntry` the editor is up, AC-2's rule hides New, and `colAt` finds
  nothing for a second tap.

Callers: Back (as built, behaviour unchanged) and New; the named next one
is Voice in a third slot (TODO.md), which is then a row and a button. It
is deep in the page's sense: three listeners, the touch-or-click rule and
the hidden-means-dead rule behind `COLB` and a class.
`docs/architecture/libraries.md` has the row ("a control in the Duo's
column").

`duoCol` is extended in place (4, below); it has one caller and stays one
function.

## Data

None. No entry read or written beyond what `newEntry` and `backStep` do
today.

## Flow

### 1. The markup and the stack (AC-1, AC-7)

```html
<div id="bkcol">
  <button type="button" class="pill go colb" id="bBackCol" hidden>(i-back) Back</button>
  <button type="button" class="pill go colb" id="bNewCol" aria-label="New entry">(i-new) New</button>
</div>
```

```
 the column, 580 tall            html.duocol #bkcol: fixed, top 0, bottom 0,
+--------+                        width var(--duocol); a flex column,
| island |   the top zone:        justify-content:flex-end, align-items:center,
| clock  |   everything above     gap 12px, padding-bottom var(--duofoot)
| wifi   |   the stack
|        |                       .colb: 64x88, flex:none, --rpill, the symbol
|        | 232 = 0.4 x 580        over its title (today's #bBackCol rule)
| [BACK] | 368..456
| [NEW ] | 468..556               --duofoot: 24px + env(safe-area-inset-bottom)
+--------+ 580
```

- The slot is the flex order: Back is `hidden` (`display:none`) with no
  step below, and New, last under `flex-end`, does not move. No offset is
  typed per slot; a third control is a third child.
- The boxes are 64 wide by their own width, centred, not by `left:10px;
  right:10px`: a column of 81 or 90 (a split window's) draws the same box.
- At 571 (the split's height) Back begins at 359, under 0.4 x 571 = 229.
- `.pressing` (595, 602): `#bBackCol.pressing` becomes `.colb.pressing`.
- `--duofoot` is the one token: `calc(24px + env(safe-area-inset-bottom,
  0px))`, on `html.duocol` beside `--duocol`.

### 2. Hidden with its twin (AC-2)

One selector joins the rule at 4715:

```css
html.duocol:has(body[data-pane="edit"],#ov.on) #bNewCol{visibility:hidden}
```

`data-pane="edit"` is the reader or the editor over the list (and the
foot's New) on a phone; `#ov.on` is any dialog, routed or not. No JS
state: the handler already reads `visibility`, so a touch on a hidden
control's place does nothing. The walk holds the rule to its meaning, not
to this selector: on every page of `STEPS`, on the list and under the two
scrims, "New is drawn in the column" must equal "a finger at `#bNew`'s
middle lands on `#bNew`" (`elementFromPoint`). If a state is found where
the two differ (the builder checks picking several, `body[data-pick]`),
its selector joins the same rule; still one rule.

### 3. The tap (AC-3)

As "Shared code changed". Back on the landing, New on the lift or the
cancel in the box it landed in, both by the touch's place; `.pressing` in
the landing's frame.

### 4. The split windows (AC-4, AC-5)

`duoCol` today: on a 466 screen, upright (`innerHeight > shown`), the
shown part (`visualViewport.width * scale`) in 370..383: write
`width=466,height=<window>,minimum-scale=1` into the page's tag, set
`--duocol` to 466 less the shown part, set `html.duocol`. **That path is
not touched**: it works on the owner's Duo and nothing below is allowed
to put it at risk (the measurements below are guesses there too).

Added, for a shown part of **384..386** (`DUO_SPLIT`'s 385, a point
either way), same screen, same shape:

1. **The tag**: the same one, from the same line of code. With the page's
   own `initial-scale=1` in it, a browser lays the page out as wide as the
   wider of the tag's 466 and the room it has: the whole window where it
   is wider, 466 where it is not.
2. **Whether it took, and the column's width**: measured, never assumed.
   `col = documentElement.clientWidth - shown` (the layout's width less
   the part shown). It took when `64 <= col <= 95` (a 64 box fits; the
   ladder's steps hold to 480, below).
3. **The side**: `off = visualViewport.offsetLeft`, the shown part's left
   edge inside the layout. The strip is on the right when `|off| <= 1`
   (the shown part is the layout's left end), on the left when `|off -
   col| <= 1` (its right end). Any other reading is no reading.
4. **Drawn** when 2 and 3 both hold: `--duocol` = `col`px,
   `html.duoleft` toggled to the side, `html.duocol` set.
5. **Not drawn** otherwise. The first look is taken in the call that
   wrote the tag and is usually too early (the layout has not followed
   yet): one more look is booked, `setTimeout(duoCol, 300, true)`; a
   `resize` that comes sooner looks again by itself. If the last look
   fails too, the size is remembered (`duoNo`, the window's
   `innerWidth x innerHeight`) and `duoCol` runs again, which now takes
   today's off branch: `html.duocol` and `html.duoleft` off, **the page's
   own tag (`VP_OWN`) back**. That is exactly today's 385x571 console.
   A resize to the same size does nothing more; a resize to any other
   size clears `duoNo` (the off branch for another shape, AC-5's "both
   ways"), so turning to 951 and back tries once again.

Between the tag and the class, at most 300 ms: where the widening took,
the console is drawn across the whole layout (part of it under the strip)
for those frames, at a load and at a resize into the shape; where it did
not, nothing moves. Chosen over setting the class first because the
second order would draw a 301-point console for 300 ms where it did not
take.

**The left side** (two rules):

```css
html.duocol.duoleft body{margin-right:0;margin-left:var(--duocol);padding-left:0}
html.duocol.duoleft #bkcol{right:auto;left:0}
```

Body's `contain:layout` already keeps every fixed panel inside body, so
the sheets, the editor, the overlay and the rail follow the margin with no
rule of their own, as on the right.

**The ladder**: the three steps that read `(device-width:466px) and
(max-width:466px)` (3981, 6352, 6374, and the ladder's comment at 213-216)
become `(max-width:480px)`. A widened split window is laid out about 469
to 476 wide; without this the 385 console would get a 440-point phone's
roomier header and overflow. 480 is under the Duo's next width (594), so
no other size gains the rules; the outer display's 466 keeps them.

#### What is a guess about Safari, and what a wrong guess does

Nothing here has been seen on a Duo. Chromium honours all of it.

| # | the guess | if wrong | safe? |
|---|---|---|---|
| G1 | Safari lays a split window's page out under its strip when the tag asks, as on the outer display | `col` reads 0: refused, own tag back | yes |
| G2 | the widened layout's width is readable as `documentElement.clientWidth` (on the outer display Safari is known to count `innerWidth` and `vw` in the shown part only) | reads 385: refused though it took; the owner sees "no column, console as before" (his item 5) and the measure is changed | yes |
| G3 | the layout follows the tag within 300 ms, or a `resize` says so | refused | yes |
| G4 | the shown part is 385 +/- 1 by `visualViewport.width * scale` | not in the band: `duoCol` does nothing, as today | yes |
| G5 | the strip is 64 to 95 wide | refused | yes |
| G6 | the strip's side is `visualViewport.offsetLeft`: 0 on the right, the column's width on the left | a value between: refused, safe. **Reads 0 with the strip on the left: the column is drawn on the right and the console's left 84 lies under the strip** | **no** |
| G7 | "widened" means drawn under the strip, as on the outer display, not a page that pans | the readings are the same as the good case: a console that can be dragged sideways | **no** |
| G8 | a touch in a split window's strip reaches the page; `pointerup` comes, or `pointercancel` with the finger's last place | the column is drawn and dead; the foot's New and the browser's Back work | yes |
| G9 | the lift is a user activation: the keyboard rises with the column's New | the editor opens, no keyboard: one more tap | yes |
| G10 | nothing of the system's stands in the lower 60% of either strip, nor in the last 24 points | a control under a system mark: `--duofoot` raised by hand, one line | by hand |
| G11 | the home-screen app behaves as Safari | as G1 or G8 | yes |

**G6, judged.** The visual viewport's offset is the right candidate and
the only one: Safari reports the visual viewport as the part not covered
by its controls (that is why `shown` reads 382 on the outer display), and
`offsetLeft` is defined as that part's left edge in the layout. Nothing
else a page can read knows a side: no safe-area inset reaches the strip
(0.437.0 tried the right one), `screenX` is 0 in iOS Safari, there is no
window-placement API. What it cannot do is tell "the strip is on the
right" from "Safari does not report the offset": both read 0. So G6 and
G7 are the two guesses a page cannot make safe by any reading; they are
exactly what the spec's kill criterion 2 and the owner's items 3 and 4
are for. Taking the split out is then one term of `duoCol`'s `on` and the
two `duoleft` rules; the outer display's column does not depend on it.
The design refuses every reading it can tell is wrong, and says here
which two it cannot.

### 5. `duo.py --column`: the windows as data

`app()` reads the window's stand-in from `vp is DUO_COL` today. It takes
it as arguments instead, and the walk a table:

```python
#        name                  window (the layout)            shown  offset
WINS = (("outer",              {"width": 466, "height": 580}, 382,   0),
        ("split, strip right", {"width": 475, "height": 571}, 385,   0),
        ("split, strip left",  {"width": 475, "height": 571}, 385,   90))
```

- `shown` and `offset` are init scripts on `VisualViewport.prototype`
  (`width` as `SHOWN` does today, and `offsetLeft`): Safari's visual
  viewport stood in for. The window is the widened layout: Chromium with
  `is_mobile` lays `width=466,initial-scale=1` out 475 wide in a 475
  window, so the column measures 90, not 84: "the layout's width less the
  shown part" is checked by a number the page cannot have typed. (If the
  builder finds Chromium keeps 466 there, the windows are 466 and the
  column 81; the point stands.)
- **Where the widening does not take** is a context with `is_mobile` off
  (touch kept, the 466 screen kept, 385x571): Chromium then ignores the
  viewport tag, the layout stays 385, and `duoCol` must refuse. `app()`
  gets `mobile=True`. The plain `DUO_SPLIT` window with `is_mobile` on is
  no such window any more: Chromium honours the tag there (a 466 layout
  that pans), which is why `col_none`'s existing "DUO_SPLIT: no Back"
  line moves to this stand-in (the top of this file).
- `COL` returns both controls' boxes, the column's box, the shown part's
  edges (`off`, `off + shown`), each layer's box and the document's
  scroll width; `col_box` takes the window's row. `COLW` is the row's
  `window.width - shown`.
- `duo.py --gate`'s `fit_walk` at `DUO_SPLIT` has no 466 screen
  (`page()`, 269): `duoCol` returns at its first line, the gate's pixel
  and target checks at 385x571 are untouched.

Each AC's check, all `ok()` lines of `duo.py --column`, each message
naming the control, the window and the case:

| AC | the lines |
|---|---|
| AC-1 | outer: Back's and New's boxes over the list and over Help: 64x88, whole inside the column, 44 each way, no overlap; New's box equal with Back drawn and not (a cold load, a deep link); New drawn while "scanning…" (the `gate`); every layer left of the column (`col_box`); `targets.py`'s probe and `axe` as today |
| AC-2 | on the list, every `STEPS` page, the ⋯ sheet and the drawer: New drawn equals `#bNew` hit at its own middle; New absent in the editor, a chat thread, under the sheet and the drawer, a tap on its place changing neither `VIEW` nor the url; the foot's `#bNew` tapped with the column drawn opens a new entry |
| AC-3 | `.pressing` read in the landing's frame (a dispatched `pointerdown`); the state after `pointerup`, and after `pointercancel`, equal to the state after `#bNew` pressed from the same start, no POST; a lift outside: nothing, `.pressing` off; a real `touchscreen.tap` (lift and click both): one new entry; two taps: one; a bare `click()`: one; "new entry" through `SAYS`: the same state; Back's lines as they are |
| AC-4 | each split row: the column's box on the strip's side, its width `window - shown`; the two controls whole inside it; every layer's box and the rail inside the shown part; scroll width no wider than the layout; Back from Help and from an entry landing where the browser's Back lands; New on the lift; New and Back hidden under the ⋯ sheet; the probe and `axe` |
| AC-5 | the non-taking window: no `html.duocol`, `#bkcol` not drawn, the tag's content equal to the page's own, and the header's, the list's and the foot's boxes equal to the same context's without the 466 screen; "none at the other sizes" with `#bNewCol` in the selector; a split row resized to 951x585 (the column gone, the tag the page's own) and back (the column again) |
| AC-6 | `site/manual/test/manual.py`; the two docs read in review |
| AC-7 | all three rows: each drawn box's top at or below 0.4 of the window's height, New's bottom at the height less `--duofoot` (read from the computed style, not typed again) |

The split rows walk a subset of `STEPS` (Help, an entry, a chat thread),
not all seven: about a minute more in the gate's screens stage.

## Refactor-before

None. The table (`COLB`, `colAt`) and the `.colb` class with Back alone
would be a behaviour-preserving move of about +3 lines that only the next
commit pays for; it is T2's first step, not a commit of its own.

## Growth forecast

`growth.py` counts a page's lines with code on them, comments out: the
style and the markup count as the script does.

| part | now | after | net |
|---|---|---|---|
| the column's CSS (4706-4715), with the twin rule and the two `duoleft` rules | 10 | 16 | +6 |
| `#bkcol`'s markup (7193) | 1 | 4 | +3 |
| the handler (37029-37037) as `COLB`, `colAt` and three listeners | 8 | 19 | +11 |
| `duoCol` (37058-37082): the band, the measure, the side, the refusal | 21 | 33 | +12 |
| the ladder's three queries, `.pressing`'s two selectors | 5 | 5 | 0 |
| **total** | | | **+32, forecast 40 with slack** |

Seven criteria: about 6 lines each (budget 60). The feature's budget is
123. `growth.py history`'s median is 30 (p75 81; Back's own feature was
+69): this is at or a third above the median, and the reason is the
split windows, 14 of the lines, which the critique's 25 to 30 did not
hold. No duplication: one table replaces a second copy of the handler.

## Risks and ADRs

No ADR: nothing here is hard to undo (a class, a table, one function's
branch), no header, no dependency.

H2 red flags:

- **A new `/* =====` block or top-level section: none.** The code stays
  where Back's is.
- **The classified block, the csp block, `sw.js`, `scripts/engineer.py`,
  `lcars_engineer.h`: none touched.**
- **Forecast over 123: no** (40).
- **A vendored dependency: none. An ADR: none.**
- **index.html outside one section: yes, as Back's own feature was.** The
  style in three places (the column's block at 4694; `.pressing` at 595
  and 602; the ladder's three queries and its comment), the markup at
  7193, the script's wiring at 37024-37082. tasks.md marks each task.

Risks, beyond the table of guesses:

- `col_none`'s moved line and `col_box`'s `t == 164` (now AC-7's rule)
  are checks changed because the spec changed what is true; review should
  read both as that and nothing else in the walk may be relaxed.
- The outer display's Back moves from 164 down to 368 (AC-7): the owner
  asked for it, the manual's "just under the clock and the wifi mark"
  goes with it (T6).
- The frame budget: `colAt` is one class read at every size but the
  Duo's; `perf.py` runs if `changed.py` picks a scenario for the wiring.
- Not checked on an iPhone or a Duo: the report says so, with the spec's
  six items for the owner.
