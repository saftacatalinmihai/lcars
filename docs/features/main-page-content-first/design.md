# Design: the main page, content first

Both slices of spec.md (AC-1 to AC-9), built together on the owner's go.
Line numbers are `lcars-ui/index.html`'s at 5a8221db unless a file is
named. The numbers under "measured" are from a scratch Chromium run of
this design's CSS injected into main's page on perf.py's fake API (touch
under 1100 wide, 300 rows); they are the architect's, to be read again by
`duo.py` once the code is real.

| Size | `#listwrap` on main | with this design | the switch open |
|---|---|---|---|
| 382x580 (`DUO_OUT`) | 291 | 401 | 350 |
| 390x844 (`PHONE`) | 555 | 665 | 614 |
| 385x571 (`DUO_SPLIT`) | 282 | 392 | 341 |
| 320x568 | 279 | 389 | 338 |
| 594x368 (`DUO_OUT_L`) | 313 | 313 | 313 |
| 669x867 (`DUO_IN`) | 578 | 578 | 578 |
| 1280x800 | 533 | 607 | - |
| 1440x900 (`DESKTOP`) | 633 | 707 | - |

## 1. The UI

### 1.1 Plan (five lines)

1. On every phone the list's head (`#listhead`) is not drawn while the
   search is empty: the count is `#q`'s placeholder, Select a tile of ⋯.
   The short phone's rules, widened; nothing new.
2. On a phone upright the switch (`#laysw`, `.seg`) shows its lit tab
   alone, a pill at the head of the search row with the page's caret (▾,
   the chat's To chip's); `#searchbar` is the short phone's one row.
3. A press on the pill gives the switch a row of its own above the search
   row, all five tabs (today's layout exactly); a pick, a second press on
   the lit tab, Escape or a tap anywhere else folds it again.
4. Match (`#bSopts`) leaves the phone's search row; its options
   (`#soptsrow`, the same node) are the Filters drawer's first rows, and
   Filters carries the `.hot` dot.
5. On a desk the options fold behind Match as the tablet's already do
   (`aria-expanded`, the `.hot` dot); "match options" presses Match, or on
   a phone opens the drawer at its top.

No new class, token or markup: `.seg`, `.pill`, `.hot`, `.srow`, `.chk`,
`--fs-meta`, `--orange` on `--ink` for the lit tab, 44px under
`(pointer:coarse)` as today.

### 1.2 382x580 (touch), at rest and with the switch open

```
at rest                               the pill pressed
+------------------------------------+ +------------------------------------+
| LCARS 09:13  TODAY VOICE CHATS MORE| | LCARS 09:13  TODAY VOICE CHATS MORE|  header, to 62
| [LIST ▾] [262 of 300    ] [FILTERS]| | [LIST][TASKS][MONTH][PLANNER][MEDIA]|  #laysw .seg, 44px
| FRI 25 SEP 2026          3    READ | | [262 of 300             ] [FILTERS]|  .srow: #q, #bFilters .pill
| row                                | | FRI 25 SEP 2026          3    READ |
| row                                | | row                                |
| row                                | | row                                |
| THU 24 SEP 2026          7    READ | | row                                |
| row                                | | THU 24 SEP 2026          7    READ |
| row            (#listwrap 401px)   | | row            (#listwrap 350px)   |
|                            + NEW   | |                            + NEW   |  #lfoot, unchanged
+------------------------------------+ +------------------------------------+
  #laysw: 48x46 at x=20 (its one button      body[data-laysw="on"]: #laysw
  46x44, .on, aria-pressed="true",           flex-basis 100%, the lit tab
  aria-expanded="false"); #q 228 wide;       aria-expanded="true"; the rest
  #bFilters 66x44; #searchbar 55px tall      aria-pressed="false", no expanded
```

The Filters drawer (`#side`, `openDrawer`), its first rows:

```
+--------------------------------+
| FILTERS              [SHOW 262]|  #drawerhead, #bFiltersDone
| [TEXT|REGEX|MEANING] [] Match case     #soptsrow (.srow.wrap): .seg#mode, .chk
| [] Whole words  [] Not matching |
| [title + content            v] |  select#scope, a row of its own
| ACTIVITY                00-000 |  #heatgrp, as today
```

### 1.3 1280x800 (mouse), the desk's fold

```
+ FILTERS « ---+ [LIST][TASKS][MONTH][PLANNER][MEDIA] -----+  #laysw, 34px
| ACTIVITY     | [Search the journal            ] [MATCH] |  #q, #bSopts .pill (aria-expanded="false")
| ...          | 262 of 300                  [SELECT] «   |  #listhead, unchanged on a desk
|              | FRI 25 SEP 2026            3   READ DAY  |  #listwrap 607px (533 on main)
```

Pressed, `#soptsrow` opens under the field as on main (`body[data-sopts=
"on"]`, the list back to 533), `#bSopts` `aria-expanded="true"`; an option
off its default puts the dot on Match (`#bSopts.hot`) while folded.

## 2. Reuse map

| AC | delivered by | extension needed |
|---|---|---|
| AC-1 the heights; the head back while typed | the short phone's rule, 6284-6286 (`body:not([data-pick="on"]) #searchbar:has(#q:placeholder-shown)~#listhead:has(>#layown[hidden]){display:none}`) | moved, with its comment, from the short block (6236) into "the phone: one pane" (6003). Nothing added |
| AC-2 the count in the placeholder | `qHint` (15203-15207), called by `paintCount`, `showAs` and `onLadder` (15742) | 15205: `shortPhone()` becomes `phoneLay()`; while `st.loading` the words are `paintCount`'s "loading n/total" (one shared expression, not typed twice). Comment 15201-15202 |
| AC-3 Select under ⋯ | `MORE_TILES`' last row (15693) and `moreShown` (15705) | 15705: `shortPhone()` becomes `phoneLay()`. Comments 15691-15692, 7284-7286, 6233-6234 |
| AC-4 the desk's fold, "match options" | the fold the phone and the tablet have: 5598-5600 (inside `@media (max-width:1099px)`, 5528), `#bSopts.onclick` (42875-42880), the `.hot` dot (5344, 15173-15176) | 5598-5600 move to the global rules at 5342, replacing `#bSopts{display:none}` (deleted); the "match-options row folds away" comment (5594-5597) goes with them. One `VCMDS` row beside "match case" (44384). Comments 5522, 42873-42874 |
| AC-5 the manual | `site/manual/build.py`, `manual.py` | section 6 |
| AC-6 leftovers | words only | section 7 |
| AC-7 the pill | `.seg`'s lit button (903), the short phone's one-row search bar (6278, 6281, 6282) | those three rules move to the phone's block (the short block keeps 6279, 6280, 6283); one new `@media (max-width:599px) and (min-height:421px)` group of four rules beside them |
| AC-8 open and close | `$("#laysw").onclick` (35957-35960), `swPaint` (24535-24545), Escape's ladder (69195-69197), `onLadder` | `swOpen(on)` beside `swPaint`; the handler's first branch; one line each in `swPaint`, the ladder and Escape; one capture `click` listener |
| AC-9 Match in the drawer | `#soptsrow` (6724-6739), the drawer (`#side`, `openDrawer` 18678), `pickPlace`'s way (17426: a node moved, never copied, on `onLadder`) | `soptsPlace()` beside `pickPlace`; `#bSopts{display:none}` and the drawer's row in the phone's block; the `.hot` toggle and its rule take `#bFilters` too |

Deleted: 5342 (`#bSopts{display:none}` on a desk); the short block's own
copy of the row and head rules (moved, not copied); the comments that say
"short phone alone". No function is deleted: none becomes dead.

Rejected as copies of what is shared: a second count read-out for the
phone (the placeholder is `qHint`'s); a second set of match controls in
the drawer (the node moves, as `#pkacts` does); a popover for the five
tabs (the open state is the layout main draws today, already walked by
every test); a `LAD_Q` entry for the pill (the script asks `phoneLay() &&
!shortPhone()`).

## 3. Slice 2's mechanism

**Markup**: unchanged. One `#laysw`, `role="group"`, five `<button>`s with
`aria-pressed` ("A segment says it is lit" holds as it stands).

**CSS**, all in the style's "the phone: one pane" and "a short phone
screen" sections:

- The phone's block (6003) takes the short block's `#searchbar{flex-
  direction:row;flex-wrap:wrap;align-items:center;padding:4px 8px}`,
  `#searchbar>.srow{flex:1 1 200px;min-width:0}` and
  `#searchbar>:not(#laysw):not(.srow){flex-basis:100%}` (the error and
  note lines keep a row each), and the head rule of AC-1.
- A new group right after that block, the pill's regime:

  ```css
  @media (max-width:599px) and (min-height:421px){
    body:not([data-laysw="on"]) #laysw button:not(.on){display:none}
    body:not([data-laysw="on"]) #laysw button{padding:0 12px}
    body:not([data-laysw="on"]) #laysw button::after{content:" \25be"}
    body[data-laysw="on"] #laysw{flex-basis:100%}
  }
  ```

  599 and 421 are the ladder's numbers (rules.py [ladder] holds CSS
  queries to the numbers, `LAD_Q` to the words: nothing is added to
  `LAD_Q`). The caret is the page's own (`\25be`: the fold caret at 1508,
  the chat's To chip), not a new glyph.
- The short phone (594x368, 852x393) matches no rule of that group: its
  switch stays five scrolling tabs on the search's row (6279-6280) and a
  press there is `showAs` as today. So does the tablet and the desk.

**State**: `document.body.dataset.laysw` ("on" while open), beside
`data-sopts` and `data-drawer`. Not kept across a reload, not in the url,
no history step (it is not a page: the column's Back and `backStep` do not
see it).

**Script**, in "the pane's layouts" beside `swPaint`:

```js
// a phone upright draws the switch as its lit tab alone (the CSS's pill)
const swPill = () => phoneLay() && !shortPhone();
function swOpen(on) { ... }   // sets data-laysw, swPaint(), and on a close
                              // gives the focus to the lit tab if a tab
                              // that is now hidden had it
```

- `swPaint` (24538-24542) also sets `aria-expanded` on the lit tab while
  `swPill()` ("true"/"false" by `data-laysw`) and removes it from every
  other tab and at every other width.
- `$("#laysw").onclick` (35957): with `swPill()` and the switch closed,
  the press is on the pill (the only tab drawn): `swOpen(true)`,
  `sfx("toggle")`, return. Otherwise, if open, `swOpen(false)`; then
  `showAs(b.dataset.v)` unless the tab is the lit one (the second press).
  The fold and the lit tab change in the frame of the press, before
  `showAs` draws.
- Escape (69197, after the drawer's line): open, it closes and returns.
- A tap outside: one `document.addEventListener("click", ..., true)`
  beside the handler: open and `!ev.target.closest("#laysw")`, it closes.
  On `click`, never `pointerdown`: the fold moves the list 51px, and a
  close between a finger's down and up would land the tap on another row.
- `onLadder(() => swOpen(false))`: a turn or an unfold (382 to 669) leaves
  nothing stuck and repaints `aria-expanded` for the new width.
- The keys (`t`, `M`, `b`, `i`), the orders, the tiles and `#bTasks` call
  `showAs` as today and do not touch the fold: closed, the pill's word
  changes ("TASKS ▾"); open, the lit tab moves.

**Focus**: the pressed tab is the same node open and closed, so it keeps
the focus; a picked tab becomes the pill and keeps it; Escape with the
focus on a tab about to be hidden moves it to the lit one. Tab order is
the DOM's: the pill, the field, Filters.

**Targets**: the pill is 46x44 at 382 and 44x44 at 320 (measured; `#laysw
button{min-height:44px}` under `(pointer:coarse)`, 5405; the developer
adds `min-width:44px` to the pill's rule if a shorter word ever lands
under it). Open, the five are today's.

**Match in the drawer**: `soptsPlace()` beside `pickPlace` moves
`#soptsrow` to `#side`, before `#heatgrp`, when `phoneLay()`, and back
into `#searchbar` before `#qerr` otherwise; called at boot and by
`onLadder`. In the phone's block: `#bSopts{display:none}`, `#side
#soptsrow{display:flex;flex:0 0 auto}` (the drawer is a column that
shrinks its children: without the `flex` the row collapses under the
Activity bar, seen in the prototype) and `#side #scope{flex-basis:100%}`
(the select was cut to "title" beside the checkboxes at 330px). The row
gets no numbered bar of its own: it sits under the drawer's "Filters"
head as the search's own options. The dot: 15174 toggles `.hot` on
`#bSopts` and `#bFilters` alike, and 5344's selector becomes
`#bSopts.hot::after,#bFilters.hot::after` (the one hidden at a width
shows nothing).

**"match options"** (alias "search options"), one `VCMDS` row: on a phone
`openDrawer()` and `#side` scrolled to its top; anywhere else
`$("#bSopts").click()` (the tablet's and the desk's fold, toggled, with
its sound). If `vMatch` gives "search options" to the wildcard "search
{*}" (44308), the alias is dropped and spec.md's AC-4 amended in that
commit; the tests.js line decides.

**Feedback**: the pill's press, the fold, Match's row and the drawer all
change `body`'s data attributes synchronously in the handler; no network.

## 4. The critique's six notes

1. Taken as written: the two gates read `phoneLay()`; `SHORT_MQ` and
   `shortPhone()` are not touched (the bar down the left edge and the
   version mark stay keyed on them); 6286 moves to the phone's block; the
   four comments are corrected.
2. The note's premise does not hold: 5598-5600 sit inside `@media
   (max-width:1099px)` (5528), so the tablet already folds its options
   behind Match (669x867 measured: the row hidden, `#bSopts` drawn). Only
   the desk has the row open. Moving the three rules to the global sheet
   therefore changes the desk alone, the tablet stays untouched, and
   spec.md's States stand ("669x867, 951x585 unchanged": 578px before and
   after).
3. Measured at 1440x900: main 633, this design 707. The floor in `duo.py`
   is the number 683.
4. `PHONE` joins `GATE`. A finding at 390x844 that this diff did not
   cause is a TODO.md item, not a fix here; more than three, and `PHONE`
   comes out of `GATE` again, the floor run by `duo.py --sizes PHONE` in
   review, and tasks.md's T2 says so in its commit.
5. Accepted: "n bodies loading" has no home at rest on a phone. It
   matters to a content search, and typed, the head is back with it, and
   `#qnote` says "bodies still loading" as today (15180). No code.
6. `ui-rules.md` 836 and `00-start.md` 21 are reworded, not deleted
   ("the Duo's Back strip" becomes "the Duo's column Back"); the
   `**Back**{ui}` label and `duo.py --column` stay.

## 5. The tests

New lines (each named for its AC):

- `duo.py` (AC-1, AC-4, AC-7, AC-8):

  ```python
  GATE = ("DUO_OUT_L", "DUO_OUT", "DUO_SPLIT", "DUO_IN", "DUO_IN_L", "PHONE_SIDE", "PHONE")
  # the list's height at rest, CSS px (main read 291, 555 and 633)
  REST = {"DUO_OUT": 396, "PHONE": 652, "DESKTOP": 683}
  LISTH = "() => Math.round(document.querySelector('#listwrap').getBoundingClientRect().height)"
  ```

  in `fit_walk`, after the `height <= 420` block (304-307):

  ```python
  if size in REST:
      rep["list"] = h = pg.evaluate(LISTH)
      ok(h >= REST[size], f"{size}: the list at rest is {REST[size]}px tall or more ({h})")
      if touch:
          pg.fill("#q", "arena"); pg.wait_for_timeout(300)
          ok(pg.evaluate("document.querySelector('#listhead').getClientRects().length > 0"),
             f"{size}: a word typed, the list's head is drawn again")
          pg.fill("#q", ""); pg.wait_for_timeout(300)
  ```

  one `SCREENS` row, `("the switch open", "document.querySelector('#laysw
  .on').click()", 300)` (a no-op press off the pill's widths), and
  `swOpen(false);` in `RESET` (100). The header comment (16-25) says the
  new floors.
- `tests.js`, in "the pane's layouts: the switch" (10809) and the ⋯
  sheet's stretch (6828): AC-2 `qHint` as a phone loaded ("N of M"),
  loading ("loading n/total"), then as a tablet ("Search the journal");
  AC-3 `moreShown()` holds `#bPick` as a phone and not as a tablet or a
  desk; AC-4 a click on `#bSopts` at a desk (`data-sopts`,
  `aria-expanded`), `vMatch("match options")` and "search options" clear
  of "match case", "search for {*}" and "show the filters", `.hot` with
  Regex set; AC-8 as a phone: the press opens (`data-laysw`,
  `aria-expanded="true"` on the lit tab), a pick closes and turns the
  pane, a second press and Escape close, `t` leaves the fold alone, and
  as a desk a press on the lit tab sets nothing; AC-9 as a phone
  `#soptsrow.parentNode` is `#side` and back in `#searchbar` as a desk
  (after `ladderRun`), `#bFilters.hot` with Regex set, "match options"
  sets `data-drawer`.

Existing checks whose expectations move:

| file:line | today | becomes |
|---|---|---|
| `targets.py` 592-599 | on Tasks at 390 and 320: five segments 44px, inside the screen | at rest one tab drawn, 44px each way; `swOpen(true)` first, then today's five |
| `back.py` 233 | `page.tap('#laysw [data-v="tasks"]')` at 390x664 | the pill tapped first (`#laysw .on`) |
| `buttons.py` 259, 263, 267, 278-279 | `tap(page, '#laysw [data-v=…]')` | on the phone pass, the pill first when the tab is not drawn (one helper beside `tap`, 136) |
| `perf.py` 977 (`layout-switch`, `PHONE`) | `page.tap` on a tab | the pill first when the tab is not visible (true on main's page, so both are measured doing the same picks) |
| `duo.py` 585-586 (the turn walk) | the tabs drawn are 44px, on the screen | holds as written (it filters to the tabs drawn) |
| `tests.js` 10815, 10818 | "five segments", placeholder "Search the journal" | hold at a desk; any `#laysw` click made under `TEST.mobile` (the stretch at 11114-11127 is the one to read) opens the pill first |
| `tests.js` 6847 | the ⋯ sheet's tiles as a phone | Select is now among them |
| `targets.py`, `duo.py`, `axe.py`: "the filters drawer" | the drawer's controls | now walk `#mode`, the three `.chk` and `#scope` too: 44px each (a `.chk`'s label is its hit area), named (`#scope` has its `aria-label`) |
| `keyboard.py` 398 | `#q` shown, "Search the tasks" on Tasks | holds (`qHint` gives the count on the List only) |
| `shots.py`, `site/manual/img/list.webp` | frames of the old head | new frames; the manual's picture is remade by `site/manual/pictures.sh` (a job) in the demo phase |
| `changed.py` | the section map | no new section: nothing to add; a change here picks every perf scenario ("the phone: one pane" is `ALL`) |

Nothing in `rules.py`, `code_rules.py`, `audit.py`, `axe.py`'s
`AXE_LEFT`, `keyboard.py`'s field list or `shots.py`'s selectors names
`#listhead`, `#laysw`, `#soptsrow`, `#bSopts`, `#mode` or `#fCase`. No
census moves; no pin changes.

## 6. The manual (`site/manual/pages/`, then `python3 site/manual/build.py`)

- `00-start.md` 13 (the picture's words), 17-20: the search box on a
  phone shows the count ("66 of 85") until you type; **Select**{ui} is
  under **More**{ui} on a phone; 21: "column", as section 7.
- `02-find.md` 3 and 7: on a phone the box reads the count; 9: **Match**{ui}
  at a desk and on a tablet, and on a phone the same options first in
  **Filters**{ui}, a dot on the button when one is set; "computer, match
  options"; 17: the drawer's first rows; 41: on a phone the switch is one
  button naming what shows, a tap opens the five.
- `04-many.md` 3 and 7: **Select**{ui} above the list at a desk, under
  **More**{ui} on a phone.
- `docs/design/ui-rules.md`: "The pane's layouts" (383-396: the pill, its
  `aria-expanded`, the count row), "Fits 368" (938: Select a tile on every
  phone), and their `Check:` lines naming `duo.py`'s floors and "the
  switch open" row ("Every rule ships with its check"). `iphone-duo.md` 5
  and `views-as-layouts.md` get one line each where they describe the
  short phone's head as the short phone's alone.

## 7. The leftovers (AC-6), every line

- `lcars-ui/test/duo.py` 26 ("the Back strip" to "the column's Back"),
  28-33 (the paragraph rewritten for the column as built: Back in the
  system's 84-point column, the console left of it), 606 (the section
  comment), 616 `STRIP = 84` renamed `COLW`, with 725 and 726; and the 31
  `AC-n` cites at 698, 729, 733, 742, 747, 749, 750, 752, 754, 756, 760,
  770, 774, 786, 792, 798, 802, 806, 807, 811, 815, 824, 829, 835, 848,
  852, 861, 865, 881, 882, 889, 901: the prefix dropped or replaced by
  "column" (the messages keep their sense; `fails` reads them only as
  text).
- `lcars-ui/index.html` 4701 ("as it was." reworded: "never under an
  unrouted panel's scrim or the filters drawer."), 13983 and 13991
  ("strip" to "column").
- `lcars-ui/test/tests.js` 14328: "(duo-side-controls AC-5)" dropped.
- `docs/design/ui-rules.md` 836: "the Duo's column Back".
- This feature's own lines in `duo.py` cite no AC number (section 5's do
  not).
- TODO.md, under the iPhone Duo's item (10): "The Duo's column can carry
  more than Back" (the owner confirmed its tap on the phone; the ranked
  list is `docs/features/main-page-content-first/idea-brief.md`, "The
  Duo's edge column", New first: the foot's 60px).

## Shared code changed

None. No shared piece is added or extended, so
`docs/architecture/libraries.md` does not change: `swOpen` and
`soptsPlace` each have one family and are not for another view to call.
(`pickPlace` and `soptsPlace` are two node moves on the ladder; a third is
the moment for one `placeAt(el, home, before)`.)

## Data

None read or written: no entry, no kind, no route, no storage key.

## Flow

Boot: `soptsPlace()` once, `swPaint()` as today. A press on the pill:
`data-laysw="on"` and `swPaint` in the handler. A pick: `swOpen(false)`,
`showAs`. A turn of the screen: `ladderRun` runs `qHint`, `pickPlace`,
`soptsPlace`, `swOpen(false)`.

## Refactor-before

None as a separate phase: the moves (the short block's four rules to the
phone's block, the fold's three rules to the global sheet) are the
feature's first two tasks and are net zero or below on their own.

## Growth forecast

`lcars-ui/index.html`, net code lines: slice 1 about +3 (a `VCMDS` row
+2, the loading words +2, 5342 deleted, the moved rules 0); slice 2 about
+36 (CSS +8: the pill's group 6, the drawer's 3, less the short block's
line folded into the phone's; script +28: `swPill` and `swOpen` 7, the
handler +4, `swPaint` +2, Escape +1, the outside click +3, `soptsPlace`
with its calls +8, the dot +1, the ladder +1, the order's body +1).
**About +39, between +30 and +50**: 4 to 5 lines per AC (9 ACs), against
the history's median of +30 (n=20, p75 106) and `maxNetLocPerFeature`
123, `maxNetLocPerCriterion` 60. Slightly over the median because slice 2
is new behaviour (a disclosure with four ways to close, a node moved on
the ladder); slice 1 alone is at zero. Tests about +45 (`duo.py` 14,
`tests.js` 20, the four Chromium files' helper lines). No vendored code.

## Risks and ADRs

No ADR: nothing here is hard to undo (a revert restores the head, and no
data or url changes).

**H2 red flags: none.** No new `/* =====` block or section (the new
`@media` group lives in "the phone: one pane"), no new header, nothing
vendored, nothing in the classified block, the csp block, `sw.js`,
`engineer.py` or `lcars_engineer.h`, the forecast under 123, no ADR
reversed. Every task but the manual's touches index.html in more than one
section (the style's and the script's), marked in tasks.md.

Risks:

1. **Tasks is two taps on a phone** (certain, the owner's accepted
   trade): `t`, "tasks", the drawer's Tasks and the ⋯ tile are unchanged.
2. **The drawer's first rows have no section bar** (a reviewer may call
   it against the numbered bars): chosen to add no markup; a `.grp` with
   a `.lbl` is the fix if the visual review asks, about +4 lines.
3. **Android with a browser that resizes for its keyboard** drops under
   421px tall in portrait while typing in the search: the CSS group stops
   matching and the five tabs come back for as long as the keyboard is
   up. iOS and Chrome's default do not resize. Not checked on an iPhone:
   the foot and the safe areas are untouched, the search row is.
4. **`perf.py` `layout-switch`** makes one more tap per pick on a phone;
   judged against main as perf.py's "judging" has it.
5. **The Chromium tests outside run.sh** (`back.py`, `buttons.py`) tap
   tabs that are no longer drawn at rest: section 5's table, T4.
