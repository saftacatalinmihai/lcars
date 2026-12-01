# The planner: time blocks for the months and years ahead

Status: built (30 Oct 2026, Lt. Mendez), all four slices: the page; the
sheet, + Plan and a tap on empty time; the drags and their keys; the
pinch, the axis swipe, the calendar's door and milestones. The captain's
answers to section 9 are there; "As built" notes after them. The mockup is
`planner-mock.html` beside this file (open it in a browser: a phone at
393x852 and a desk at 1280x800 side by side, each state named).

The captain's order: "a way to plan high level tasks for the next few
months so I can have a high level view of what I will do in a year or
more, kind of like time blocking in a calendar, but for days, weeks,
months and years. I can see, edit and add entries of any kind that have
a start and end date. Easy to add, edit, delete; functional, good UI/UX,
and beautiful to look at."

## 0. In short

- **Its own page, `plan`**, not a fifth scale of the calendar. It shares
  the calendar's date arithmetic and its writes (`calShiftDays`,
  `calSpanBody`, `calMove`'s GET-first manner, `calCreate`'s optimistic
  naming), not its dialog.
- **What shows:** every live entry with a `start_date` and an `end_date`
  at least **one day apart** (20 hours, so a day blocked 00:00 to 23:59 is
  one), of any of the captain's kinds; the app's own kinds never. Kind
  chips narrow it, kept on the device.
- **What it looks like:** a horizontal timeline (time runs left to
  right, as in every time-blocking tool), one band per kind with its name
  on a coloured LCARS label, the kind's blocks packed into as few rows as
  they fit, the today line in amber, the past on a darker well.
- **Zooms:** Week, Month, Quarter, Year, 5 Years, one segmented control;
  each fits its period to the screen's width (the scale); a finger dragged
  sideways on the chart pans time inside it (the page itself never
  scrolls sideways); prev/next page it by the zoom's step, Today comes back.
- **Edit:** a tap on a block opens its sheet (name, kind, Start, End,
  Length, Open the entry, Delete); a tap on empty time in a band plans a
  block there; on the desk a drag moves, stretches and draws. Every write
  is in the frame it was made, with Undo in the toast and a failure on the
  block itself.
- **Voice:** "the planner" (and "plan ahead", "the year ahead"), "plan a
  block", "plan {*}"-free phrases so nothing collides; the key `b`.
- **Data:** entries only, the two columns they already have. No table, no
  route, no C.

## 1. Its own page, and why

The calendar (`calOpen`, `calScale` year|month|week|day) answers a
different question. Its year, month and week are keyed on
`created_at_utc`: they are a picture of *what was written when* (the year
is the sidebar heatmap at another size), a drag there rewrites when an
entry was written, and `#monext` is disabled past the present, because
the end of the journal is the end of what there is to see. Only the day
scale reads `start_date`, through a second index (`calSchedIndex`) kept
apart on purpose, so a schedule never inflates the heatmap or the streak.

The planner is the other axis, *what is planned for when*, and it is
mostly the future: its default view is today a sixth of the way in and
the rest ahead. As a fifth scale it would have to:

- flip the meaning of a drag again (the day scale already moves
  `start_date` where the others move `created_at_utc`, and its hint is
  the only thing saying so: a third meaning in one dialog is a trap);
- lift the "nothing after now" bound for one scale and not the others;
- draw a different geometry (spans across days in rows, not entries in
  day cells) inside a dialog built around a grid of cells;
- crowd a 250px segment that is already full on a phone.

Its own page keeps one meaning per view: in the calendar a drag moves
when it was written (and, on the day, when it is for, within a day); in
the planner a drag moves when it is for, across days to years. The two
are joined by doors, not merged: the calendar's day agenda gets a
"Planner" mini button on the day (the planner opened at the Month zoom on
that day), and the planner's sheet has "Open the day" for a block's first
day. Both stay one choice per control (ui-rules.md, "One control per
choice"): two views, each with its own question.

It opens like Tasks and the calendar, through `openDialog(..., { wide:
true })` (a full screen on a phone, the wide overlay on the desk), with a
`plan` route (`ROUTES.plan: a => openPlanner(a[0], a[1])`, the zoom and
the anchor day, so `#plan/year/2027-01-01` is a deep link and Back works
as everywhere: `test/back.py`'s pattern).

## 2. Which entries appear

Every entry that is live (the filter bar's own `rowFilter`, minus
its date range, as the calendar does), has both a `start_date` and an
`end_date`, and lasts **at least a day** (`PLAN_MIN_HOURS = 20`), of a
kind that is not the app's own: the page's `crewWritten(kind)` (`crew_*`,
`no1_*`, the crew's tasks, `report`, `release`, `deck_patch`, `ui_patch`,
the work log's kind), and `settings`. The crew's switch (`crewShown`)
does not bring them in: a plan is the captain's.

Why a minimum span, and not a flag or kind filters alone. Short blocks
are most of what has two dates: the day grid's half-hours, the
stopwatch's timed spans, naps, drives, Strava's workouts. A year of
those is thousands of hairlines that would bury the dozen things the
captain is planning. The three ways out:

| Way | For | Against |
|-----|-----|---------|
| A minimum span (recommended) | nothing to set or remember; "any kind" stays true; a trip, a course, a renovation all show by themselves | a long block written by a tool (a sleep across midnight is 8h, under it; a multi-day drive would show) |
| Kind filters only | exact | the default must still hide the hairlines, so it needs a default list, which is a flag by another name, and a new kind is hidden until ticked |
| A plan flag (a `plan:: yes` line, or a `plan` kind) | exact, deliberate | an entry made elsewhere (a trip from the course map, a CalDAV event) is invisible until flagged; the captain asked for "any kind" |

So: the minimum span is the rule, and the kind chips over the bands
narrow it further (all on by default; the choice kept in localStorage as
`calScale` is, `lcars.plan.kinds`, a kind the chips have not seen yet
shown). The chips count what each kind has in view. A "Short ones too"
switch at the chips' end drops the minimum to zero for the rare look at
everything (off again on the next opening).

A new block's kind: the band it was planned in, or, from "+ Plan" with no
band, the kind of the last block made here, else the `log` role's
(kinds.md 2). **The captain said yes** (§9): a `plan` role (default kind
`plan`, "Plan") is the default for new blocks, which gives the planner's
own blocks one colour and one name in the list (slice 2).

## 3. The picture

```
 phone, 393 wide, Quarter                    desk, 1280 wide, Year
+---------------------------------------+   +-------------------------------------------------------------+
|( < )      OCT - DEC 2026      ( > )   |   |( < )  AUG 2026 - JUL 2027  ( > )                  [+ PLAN]   |
|[ W | M | Q | Y | 5Y ]        [TODAY]  |   |[W M Q Y 5Y] TODAY  18 blocks  2 under way  next: Kitchen, 16 Nov|
| 6 blocks  2 under way                 |   |[Plan][Personal log][Trip][Project]  short ones too            |
|[Plan][Trip][Project][Personal]  (chips)|   |        AUG  SEP  OCT  NOV  DEC  JAN  FEB  MAR  APR  MAY  JUN  |
|      OCT        NOV        DEC        |   |PLAN    |=German B1=====|      |==Marathon block=======|         |
|  .   .  |  .   .  |  .   .  |  .      |   |        |      |=Kitchen=|                                      |
|PLAN     |                             |   |TRIP  |Ski|            |=Lisbon=|           |Alps road trip|     |
| |=German B1 course========|           |   |PROJ  |=====Open-source release 1.0========|                    |
| |    |=Kitchen==|  :                  |   |       ^ today (amber line, the past on --well)                |
|TRIP     :                             |   |                                                             |
| |   :     |Ski week|                  |   | (sheet: a 360px panel on the right; the chart narrows)        |
|PROJECT  :                             |   +-------------------------------------------------------------+
| |=Release 1.0===================>     |
|         ^today                        |
| AHEAD                                 |   a block: the kind's colour, its name inside (or after it, if
| (*) German B1 course  2 Nov - 14 Dec  |   the bar is short: packing reserves the label's width so a
| (*) Kitchen          16 Nov - 6 Dec   |   label never runs into the next block), a capped LCARS end
| (*) Ski week          9 - 16 Jan      |   where it continues past the view (">")
+---------------------------------------+
|[elbow foot ............... [+ PLAN] ]|
+---------------------------------------+
```

- **Bands.** One band per kind with blocks in view, ordered by the
  earliest block's start; its label the kind's name in Antonio on a
  capped bar of the kind's colour (the desk sidebar's section bars, not a
  new device). On the phone the label sits on its own line over the band
  (the band keeps the full width for time); on the desk a 120px column.
- **Rows.** Inside a band, greedy interval packing (sorted by start,
  each block into the first row whose last end is before its start), where
  a block's extent includes its label: the name sits inside the bar when
  it fits, else after it, else (at the period's right edge) before it,
  never past the chart (the label measured once per name with a canvas,
  cached). No two labels collide, and none is cut by the screen's edge. Rows 44px tall on the phone (each block a target), 28px on the
  desk. A band collapses to "+3 more" past six rows, a tap expands it.
- **Colour.** `kindColor(kind)`, the same eight tokens as everywhere.
  A future block is a solid fill, text `--ink`; one under way is solid
  with a lit edge (`--bevel-lit`) and the part already past a shade
  darker; a past one is the kind's colour as a 2px edge on `--panel2`,
  its text `--txt2`, never faded by opacity (ui-rules.md: "drawn dim
  and unlit, not faded").
- **Today.** A 2px `--amber` line through every band with a TODAY cap at
  the axis; everything left of it on `--well`, right of it on `--bg`.
- **Axis.** Antonio, uppercase, tabular numbers: Week: days ("MON 2");
  Month: day numbers, week starts labelled; Quarter: weeks under month
  names; Year: months; 5 Years: years over quarters. Weekends at Week and
  Month a shade lighter (`--panel`).
- **Facts** under the title in `.facts` (`factsHtml`): "6 blocks", "2 under
  way", "next: Ski week, 9 Jan". Never dotted.
- **Ahead** (the phone, under the chart; the desk hides it, as the month
  hides its agenda): the blocks in view by start, each the month agenda's
  row (`calAgendaRow`'s look: the kind's colour, the name, "2 Nov to 14
  Dec" and its length in words, "6 weeks"). A tap opens the sheet. It is
  also the chart's accessible twin: a screen reader reads rows, not
  bars.

## 4. Zooms

| Zoom | Period on screen | Snap | Tap on empty plans | Steps by |
|------|------------------|------|--------------------|----------|
| Week | 7 days (Sunday first, `calWeekStart`) | a day | 1 day | a week |
| Month | the month, its days | a day | 1 week | a month |
| Quarter | 3 months | a day | 2 weeks | 3 months |
| Year | 12 months | a week (Sunday) | 1 month | a year |
| 5 Years | 5 years from this one | a month | 3 months | a year |

Each zoom fits its period to the width: the width is always the zoom's
span of days (`PLAN_ZOOMS[z].span`: 7, 31, 92, 366, 1827, the longest of
its calendar periods, so one started on its boundary is whole on screen).
The page never scrolls sideways as a document (the phone's reflow rule);
the chart pans inside it (the time pan, below). The view starts on any
day: following today, today is a sixth of the way in (on 31 Oct 2026,
Quarter is 16 Oct to 15 Jan), so there is a little past to read and the
rest is ahead. Its title names a view started on its unit's boundary by
the calendar ("Oct to Dec 2026", "Mar 2027"), any other by what it spans
("Oct 2026 to Jan 2027"; a month's by its days). The arrows page by the
zoom's step from wherever the view starts. The default is Quarter; Today
brings it back. The chosen zoom is kept like `calScale`. A pinch on the
chart steps the zoom (slice 4), the segment being its tap, the day
between the fingers kept in its place.

**The time pan** (after slice 4, the captain's order of 31 Oct 2026). A
finger moved sideways anywhere on the chart (empty time, a band, a block
before its long press lifts it, the axis) pans time, the chart following
the finger, and let go it glides on with the finger's speed, slowing
(`PLAN_FLING_MS`, 325ms: iOS's own feel), aimed so it comes to rest on a
whole day, never a period's boundary. The first 8px decide: mostly up or
down stays the page's native scroll (`touch-action:pan-y`, so vertical
never goes through script), mostly sideways is the pan (pointer events).
A finger that moves past the slop before the 400ms hold is a pan, not a
lift; after the lift it moves the block; the chosen block's grips
stretch (`touch-action:none`), never pan; a tap on empty time still
plans and a tap on a block still opens its sheet; a tap during a glide
stops it and is no tap. A touch starting within 20px of the screen's
side is Safari's back (or forward) swipe, never the planner's. On the
desk a sideways wheel or trackpad scroll over the chart pans (and is
kept from the browser's back swipe), a mouse drag on the axis strip
pans, drags in the bands draw and move blocks as before, and `[` `]`
page. The arrows are the pan's buttons (ui-rules.md's drag table), so it
has no phrase of its own.

How it is drawn, for the phone's frame budget: each track (the grid's,
the axis', each band's) is the drawn range, the view and one span either
side (`PLAN_SIDE`), three views wide inside a clip the view's width
(`.plclip`, `overflow-x:clip`). While the finger is down the tracks move
by a transform (`planPanTo`: nothing laid out, nothing made per move),
held to what is drawn, so a finger never shows blank and is never under
a paint (a touch whose element a paint replaced is told to nobody). At
rest the view's start moves by the days panned and the chart is laid out
again (the title, the facts, the lists, the url). A glide goes no
further than what is drawn, a view a flick (laying the chart out under a
glide cost the pan's frame budget); a wheel that runs past it is laid out
again on its way (`planPanRebase`). A paint
draws the view's marks and blocks alone, as before the pan; a side's are
drawn only when a pan or a wheel first moves the chart toward it, in that
frame, before any of it shows (`planSides`, `planSidesFlush`). Drawing
all three on every paint, even a frame or two later, cost perf.py's
"planner" (paging and zooming, no pan) a step's frame of 19ms against
main's 15: twice main's style and layout, by the trace. `planner-pan` in perf.py is the pan's
frame budget (real touches through CDP: a slow drag back and forth, then
a flick each way that glides to the edge of what is drawn).

The 5 Years zoom is where a 1-day block is under a pixel: any block
narrower than 6px is drawn 6px wide (its true dates in its label and
its sheet), so nothing planned ever disappears.

## 5. Adding, moving, changing, deleting

The captain's standing rule: something visible in the same frame, the
real answer replacing it, a failure where the change was, with Retry.

**Add.**
- A tap on empty time in a band (phone and desk): a block of the zoom's
  length (the table) appears there in that frame, striped and marked
  "planning…", with a name field over its band ("what is it?", as the day
  grid's `calRenameOpen`, kept inside the chart's width), in the band's
  kind. The POST carries the
  start and the end and no `created_at_utc` (the day grid's lesson:
  `calCreate`, never the new-entry path). Enter or blur names it; an
  empty name leaves "Untitled block" in the sheet's title field, never
  the server's "HTTP Entry". Toast: "Planned 2 Nov to 14 Dec" with Undo.
- "+ Plan", the page's one primary action (lit, in the phone's foot at
  the thumb, on the desk at the head's right): the sheet, empty, Start
  today, End a zoom's length on, the kind as §2 says, the name focused.
- The desk: a drag across empty time in a band draws the block, the
  dates read out on it while it is drawn ("2 Nov to 14 Dec, 6 weeks").
- Failing: the striped block turns red-edged in place, "not planned:
  Retry", the name typed kept.

**Move and stretch** (`start_date` and `end_date` both, the length kept
by `calSpanBody`'s rule; an entry's time of day kept, as `calRestamp`
keeps it, so only the days move).
- The desk: grab a block's body to move it, its ends (an 8px grip, its
  `::before` hit area 24px) to stretch, snapping by the zoom; the dates
  read out on the block while it moves.
- The phone: a long press (400ms) lifts the selected block (a lift
  shadow, the grips shown), then the finger moves it; a grip at each end
  of the chosen block, 44px of hit area, stretches it. A plain swipe over
  the chart is the page's own scroll up and down (`touch-action:pan-y`)
  and the time pan sideways (section 4), never a move. No haptics:
  Safari has none to give.
- The write is `calMove`'s: one GET first (a block another device moved
  is not flattened: "changed elsewhere, drawn again"), then the PUT; the
  toast says "Moved Kitchen to 23 Nov to 13 Dec" with Undo. Failing, the
  block goes back where it was, red-edged, "not moved: Retry".

**Change and delete: the sheet.** A tap on a block (or its Ahead row)
selects it and opens its sheet: a bottom sheet on the phone (`.dlg`'s
sheet look, the chart still above it, the chosen block lit), a 360px
panel on the right on the desk, the chart narrowing to the room left
(the period still whole, nothing under the panel).

```
+---------------------------------------+
|  ====  (grabber)                      |
| [German B1 course_________________]   |  title, --fs-title, the sans
| [PLAN v]                               |  the kind chip (the editor's picker)
| START  [Mon 2 Nov 2026]                |  date pickers (date only; times kept)
| END    [Mon 14 Dec 2026]               |
| LENGTH [1W][2W][1M][3M]   6 weeks      |  chips set End from Start
| [Open the entry]  [Open the day]       |
|                                        |
| [DELETE]                       [DONE]  |  Delete set apart, red, last
+---------------------------------------+
```

Each field writes as it is left (the editor's save-on-leave,
docs/design/editor.md), the block on the chart following in the same
frame; Done closes. Delete is the soft delete, the transporter, a toast
"Deleted German B1 course" with Undo, no confirm (Undo is the confirm,
as the list's delete). Escape and Back close the sheet first, the page
second.

**Undo** is the toast's, one per write, as the calendar's; a block
changed since by someone else is skipped and said ("changed since, left
as it is"), select mode's rule.

**Keys** (the desk, a block chosen): ← → move it a snap, Shift+← → move
its end, Enter opens the sheet, Delete deletes, n plans a block at today,
1-5 pick the zoom, t Today, [ ] page. Every drag has these or the
sheet's fields as its tap (ui-rules.md, "Every drag has a button"):
the table there gets three rows (§8).

## 6. Phone first, then the desk

The phone (393x852, iPhone Safari) is the design's first frame:

- The page never scrolls sideways as a document: the period fits the
  width and the chart pans inside it (a sideways finger anywhere on the
  chart, section 4); the arrows page and Today comes back.
- Every target 44px: block rows, the axis' arrows, the chips (their hit
  area), the grips' hit areas; `targets.py` walks the page.
- The foot is the list's elbow foot with "+ Plan" in New's place, so the
  thumb finds the primary action where it always is; the sheet rises over
  the foot, the toast sits above both (the frame rule).
- Inputs at 16px (the sheet's title, the date fields), so iOS does not
  zoom; the date fields are native `type=date` (iOS's wheel), the editor's
  date picker being for UTC stamps with times.
- `-webkit-touch-callout:none` and `user-select:none` on blocks, so a
  long press lifts the block instead of selecting text.
- Safe areas: the foot and the sheet pad by `env(safe-area-inset-bottom)`.

The desk (1280x800): the band labels move to a left column, rows are
28px (a mouse is precise), the Ahead list goes, the sheet is a side
panel, and drags are direct (no long press). Hover shows a block's dates
in a tooltip, inside `@media (hover:hover)` only, never the only way.

## 7. The voice orders and the doors

`VCMDS`, calling the same functions the buttons call (checked against
`vMatch`: "plan an hour", "plan a trip", "plan a new trip" and "plot a
course" are taken; a bare "plan {*}" would swallow them, so there is
none):

| Say | Alias | Does |
|-----|-------|------|
| "the planner" | "planner", "show the planner", "open the planner", "plan ahead", "the year ahead", "my plans", "time blocks" | `openPlanner()` |
| "plan a block" | "new block", "add a block", "plan something", "block out time" | `planNew()` (the sheet, empty) |
| "planner by week" … "by month", "by quarter", "by year", "by five years" | "the planner by …", "plan the week/month/quarter/year" | `planZoom(z)` |
| "planner today" | "planner back to today" | `planToday()` |

The key `b` ("blocks"; free today, checked against `KEYS`), a palette row
"Planner" ("the time blocks ahead"), the header's ⋯ sheet a row
("Planner", the `i-plan` icon: a new symbol, three offset bars on the 24px
box in strokes), and the calendar's day agenda its "Planner" door (§1).

## 8. Data, and the rules it touches

- **Entries only.** A block is an entry; the planner reads `st.all` (no
  new request: `/dump` already has `start_date` and `end_date`) and
  writes `PUT /entries/<id>` with `start_date` and `end_date`, `POST
  /entries` for a new one. No table, no column, no route, no C. The page
  state (zoom, anchor, kinds shown) is the device's, as `calScale` is.
- **Stamps.** A block made here starts at its first day's local 00:00 and
  ends at its last day's local 23:59:59, stored in UTC as every stamp is
  (`calStampAt`'s way). Read back, a block's days are `dayKey` of each
  end. A block made elsewhere with times (a trip leaving at 07:40) keeps
  them through every move: only its days change.
- **Perf.** One pass over `st.all` per render, keeping only the spans
  that cross the view (~O(rows), well under a millisecond at 4000); the
  bars are absolutely placed buttons in each band, a few dozen at most;
  a drag moves one element by `transform` and writes nothing until it
  ends. A `perf.py` scenario ("planner": open, step a year, change zoom,
  drag a block) holds 60fps at p99 like the rest.
- **ui-rules.md** gets three rows in "Every drag has a button" (a block
  dragged: the sheet's Start and End; a block's end stretched: the
  sheet's End or Length; a range drawn on empty time: a tap on empty time,
  or + Plan) and a section "The planner" with its check (tests.js
  [planner]).
- **The manual** gets a page, `site/manual/pages/planner.md`, rebuilt with
  the slice that ships the page.

## 9. The captain's answers

Asked through Number One on 30 Oct 2026 (ask 19197); he took every
recommendation.

1. **The minimum span: a day.** `PLAN_MIN_HOURS = 20` (a day blocked
   00:00 to 23:59 is one), a named constant beside `PLAN_ZOOM_DEFAULT`
   so either is one line to change.
2. **A `plan` role: yes.** A new role, default kind `plan` ("Plan"),
   its own colour, the kind of the blocks made in the planner (slice 2,
   with the sheet and planning on a tap; kinds.md gets the role then).
3. **Milestones: yes.** An entry of the `plan` kind with a start and no
   end is drawn as a diamond on its day (slice 4).
4. **The default zoom: Quarter.** `PLAN_ZOOM_DEFAULT = "quarter"`.

As built in slice 1, beyond the text above: a band past six rows folds
behind "N more" (section 3's fold, brought forward from slice 4 because
perf.py's dense journal needed it), the Ahead list is in two parts,
Ahead and Past, each showing thirty rows until "Show all", the phone's
kind chips are the busiest four and "N more" (as the task board's), and
the 5 Years zoom starts with this year's January.

As built in slice 2: a change is drawn from the columns on the wire laid
over the row (`planMark`, `planRow`), never written into the row before
the server has it, because the outbox takes its base from the row when it
cannot send, and a row already holding the new values would make the edit
look like nobody's. The GET first is calMove's without its confirm (which
would take the overlay's one panel): a column this write changes that
another device changed since is drawn again as it now is and not written
over, and said; the other columns are never sent. A tap on empty time
writes nothing until the name is said (Enter or leaving the field;
"Untitled block" for none), so one write makes the block. "+ Plan"'s
sheet draws its draft striped as its fields change and writes on "Plan
it" (Done) or on leaving it named or changed; "Let go" in Delete's place
drops it. The kind is a native select of the plan role's kind and the
kinds in view, not the editor's picker (it would take the panel). The
`plan` kind is --sky: its name hashes to --amber, today's colour. "+ Plan"
is in the dialog's foot beside Close on the phone and the desk alike (the
thumb's place, and where every dialog's lit action is), not at the desk's
head; it is unlit while the sheet's Done is up. The name field of a tap on
empty time sits under its striped block, not over it. Back
closes the sheet first: it is a step of its own in the url
(`plan/<zoom>/<day>/b<id>`, ROUTES.plan.same).

As built in slice 3: a move restamps each end on its new day with
`calRestamp` (its time of day kept, a clock change included), not
`calSpanBody`'s carried duration, so a block's ends keep their wall-clock
times. A drag draws the held block by its `left` and `width` (one
element, a snap at a time), not a transform, so it stays inside the
track at the period's edges; its outside label and grips step aside
until it lands. A long press lifts any block, chosen or not, without
opening its sheet; the grips show on the chosen (and the lifted) block
on a phone, under the mouse on a desk, and only on a block 24px wide or
more, the sheet's Start and End being the narrow one's. The keys' run
of ← → is drawn at once and written as one write 600ms after the last
press (one Undo, no write racing the next); with no block chosen the
arrows still page. A drag's steps play the tap sound; Escape mid-drag
puts it back.

As built in slice 4: a pinch steps the zoom one step for each 1.3x the
fingers' distance grows or shrinks (`PLAN_PINCH`; a wide spread is two
or three steps), anchored on the day under their middle (`planZoomTo`'s
`at`: the period around today when it holds that day). While the
fingers move the chart is scaled with them and the segment lights the
zoom they would land on; the step is painted when they lift, never
under them, because a touch whose element a paint replaced is told to
nobody, its touchend included (a pinch that stepped mid-gesture never
ended). The gestures' moves and ends are the window's, as the drags'
pointers are. The axis swipe of slice 4 (paging past 56px) was replaced
by the time pan (section 4), which works on the whole chart; the pinch is
touch only, its tap the segment, and "planner next" and "planner
previous" page by voice. The calendar's door is a
"Planner" mini button in the day agenda's head (`calAgendaHtml`, the
phone's; the desk hides that agenda, so its door is `b` and the
palette), and "this day in the planner" by voice; with three doors the
agenda's head puts them on a line of their own under the day's name
(`.magd`), which at 320px ran past the screen beside it (the review). A milestone is an
entry of the `plan` role's kind only (another kind's lone Start is an
hour of the day grid's): its button a row's height square centred on
its day with the diamond drawn inside it, the block's looks (ahead,
under way all of its day, past; striped, red-edged), its name always
beside it, on the roomier side and ended with an ellipsis when
neither side holds it whole (the review: it was cut by the chart's edge);
no grips. It moves as one day (a drag, ← →; its Start alone
written), Shift+← → is refused with a toast, and an End set in the sheet
(or a Length chip) is written as that day's 23:59:59 and makes it a
block. The facts count blocks and milestones apart. The read-out of a
move (slice 3's open Medium) sits in the held block's own row, after
it, else before it, where nothing else of the row is, else on the block
when it is wide enough, else in an empty stretch of the row above (on a
phone row 0's is its band's label line, the name kept clear) or below,
and over the row above only as the last resort (`planReadAt`). Also
fixed on the way: a hidden toast's action button kept
`pointer-events:auto` at opacity 0, so the last Undo took the taps of
whatever was under it after the toast had gone.

## 10. The slices

Each ships alone, with its changelog fragment, its tests, the full
`run.sh`, before and after screenshots, and a fresh-context review
against ui-rules.md (CLAUDE.md, "The web UI").

1. **Read-only planner** (minor). `openPlanner`, the `plan` route, the
   doors (⋯ row, palette, `b`, the voice orders of §7 but "plan a block"),
   the five zooms, the axis, the today line, the bands with packed rows
   and labels, the past/under way/ahead looks, the kind chips and "Short
   ones too", the facts, the phone's Ahead list (a tap opens the entry
   for now), the states (empty: "Nothing planned ahead" with the hint to
   give an entry a Start and an End in its Details; offline: the amber
   line; a very long title cut with an ellipsis). tests.js [planner]
   (which rows show: the minimum, the app's kinds, deleted, the filter;
   packing; an under-way block; the zooms' periods; the route), targets.py
   and axe.py walk it, a perf.py scenario, the manual page, `dates.sh`
   (the today line is a "today" check). ~25 min.
2. **The sheet** (minor). Tap a block or its row: title, kind chip,
   Start, End, Length chips, Open the entry, Open the day, Delete with
   Undo; "+ Plan" and "plan a block"; a tap on empty time plans one with
   its name in place. Optimistic, failure on the block with Retry,
   offline through the outbox (the amber line says it waits). editor.py
   style checks at 390 and 1280 in a new `test/planner.py` (~30s, no
   server, perf.py's fake API): the sheet's saves, Undo, a failure. ~30
   min.
3. **Drag** (minor). The desk's move, stretch and draw; the phone's long
   press and grips; snapping by zoom; dates read out while dragging;
   GET-first writes, Undo, failure; the keys of §5; ui-rules.md's three
   drag rows. test/planner.py grows the drags (mouse and touch). ~30 min.
4. **Polish** (patch or minor). A pinch steps the zoom, a swipe on the
   axis pages, a band past six rows folds, the calendar's "Planner" door,
   milestones if §9.3 says yes. ~20 min.
