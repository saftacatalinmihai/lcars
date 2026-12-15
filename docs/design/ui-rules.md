# The console's UI rules

The rules the web console (`lcars-ui/index.html`) is built to, from the
October 2026 review (docs/design/ui-review-2026-10.md, slice 0). Read
them before changing how anything in the page looks. The deck
(`deck.html`) has its own (docs/design/deck-style.md).

The page is LCARS, and that is a pinned brief: a black field, warm
structure and cool data, elbows, capped bars, condensed uppercase labels.
These rules are about what sits inside that frame. What the review said
to keep is listed at the end; do not "fix" it.

Every rule names the check that fails when it is broken (its `Check:`
line, the last rule's subject), most of them `lcars-ui/test/rules.py`'s,
run by `run.sh`. The rules from "No colour literals outside :root" on are
the research's of 24 October 2026 ("Good UIs with Claude Code: what the
research says", in Reports), with the analysis of the console at 0.321.0
that measured the page against them; the briefs' half of that research is
CLAUDE.md's "The web UI".

## Type scale

Six sizes, about 1.2 apart, and nothing else:

| Token | Size | For |
|-------|------|-----|
| `--fs-cap` | 12px | the smallest: chips, counts, a hint under a field |
| `--fs-meta` | 13px | secondary lines: a row's kind and time, a sheet's notes |
| `--fs-body` | 16px | reading on the desk, inputs everywhere (iOS zooms under 16) |
| `--fs-lead` | 17px | reading on the phone (Apple's body size), a row's title there |
| `--fs-title` | 22px | a view's or a sheet's title |
| `--fs-head` | 28px | the one big heading on a screen |

The reader's entry title is the one exception, at 34px on the phone.
Nothing is under 12px: secondary text is set apart by colour (`--dim`)
and weight, not by shrinking it (Refactoring UI). A new size is a change
to this table first.

The tokens are in `:root` (`--fs-reader` is the 34px exception): write
`font-size:var(--fs-meta)`, never a literal size. Code inside text is the
one relative size, `.875em` of the text around it.

Check: `rules.py` [type] (a font-size is a token, an em, or a display
numeral named in `SIZES_NAMED`; none in a style attribute).

## Faces, one role each

- **Antonio** (`--disp`) for chrome: bars, labels, buttons, pills, day
  bars, times in a column. Uppercase and tracked, as LCARS has it.
- **The sans** (`--sans`) for anything read: titles, previews, meta
  lines, the editor's text, the reader.
- **Mono** (`--mono`) only for code: code spans and blocks, regexes,
  raw values (a path, a slug in Details, an id where it is copied). Not
  for labels or prose; a small mono label is the review's "costume".
- Numbers that line up (times, ids, counts) take
  `font-variant-numeric:tabular-nums`, in whichever face.

Check: `rules.py` [faces] (a rule that sets `--mono` is one of `MONO_OK`'s,
the code and raw-value rules) and `audit.py`'s 1.1 lines (the faces' roles).

## Targets

Every control a finger reaches is at least 44x44px (Apple's 44pt;
WCAG 2.5.8's 24px is the floor, not the aim). Where the layout cannot
grow, the hit area grows and the look does not: a transparent `::before`
inset by -8px to -12px around the control (the control `position:relative`),
so taps land without anything moving. Two targets' hit areas do not
overlap. The header pills are 44px tall under a finger. A checkbox's
`<label>` is its hit area (a tap on it toggles the box); a select's is
not (a tap on its label only focuses it), so a select is 44px itself. A
link inside a sentence (an entry's text, Statistics' lines) is WCAG
2.5.8's inline exception. The rule is a finger's, `(pointer:coarse)`
(the primary pointer, never `any-pointer`), at every width and every
view: the sizes are the stylesheet's coarse blocks, never a width's, so
the desk's window under a finger (an iPad, the open iPhone Duo at a
large window) gets them, and any window at a mouse, the tablet's
included, keeps the desk's compact controls (iphone-duo.md 8).

Check: `targets.py` [targets] (every visible control on the list, the reader,
the editor, the ⋯ sheet, the filters drawer, the month, a new entry,
Tasks, Statistics, the chats, the help, the palette, Reports and the
graph, at a phone's size with touch, and the desk's at 1280x800 with
touch, its column grips' buttons among them; `duo.py --gate` the Duo's
sizes with touch; run.sh's screens stage).

## Icons

One drawn SVG set, one stroke weight (24px box, 1.75px stroke,
`currentColor`), with a short label under the icon on the phone. No
Unicode glyphs standing in for icons (▤ ◉ ◆ ▦ ☑ ✦ …): they come in mixed
weights from whatever font has them, and say nothing on their own.

The set is the `<symbol id="i-NAME">`s at the top of `index.html`'s
body; markup writes `<svg class="ic"><use href="#i-NAME"/></svg>`, the
script `ic("NAME")`. A new icon is a new symbol there, drawn on the 24px
box in strokes only (no fills), round caps and joins. Drawn at another
size, raise `stroke-width` by the same ratio so the stroke still lands
at 1.75px (16px: 2.63, 18px: 2.33, 28px: 1.5). In a pill the icon goes
before its label and the pill is a flex row with a gap, so a label a
phone hides (`.lg`) leaves no space. Left as text on purpose: the small
marks inside a line of text (▾ on a chip, ✓, ×), which are type, not
controls.

A mark that sits inside a line of text and is drawn (the open-elsewhere
arrow, a fold's caret, the find lens) is `ic(name, "inl")`: the text's
own size, `.ic.inl`, and a caret turned open by `.down` or its head's
`aria-expanded`.

Check: `rules.py` [icons] (no glyph of its list in the page's markup or
script, however written: itself, a script's `\u2197` or markup's
`&#8599;`. Slice E drew ↗ ⌕ ▸; the escapes had hidden ten more, pinned
by name in `GLYPHS_LEFT` and expected to fail until a slice of their
own: the chats' ⚒ ◆ ⚙ ✎, the course map's ☰ ◀ ▶, a task's ☑, the
rails' « »).

## Headers

Not every button can be primary (Refactoring UI). On a desk the header
is ranked: the views as one segmented LCARS bar (Graph, Stars, Course,
Deck), then the three primary actions (New, Voice, Chats), then ⋯ for
the rest (Day page, Reload, Sound, Config, and the filters column's
views again). On a phone the reader picks up to four for the header
(`QUICK_MAX`), each an icon over a short label, and ⋯ holds the others.
Every button stays in the DOM wherever it shows, so keys, voice orders
and tests find it, and the ⋯ sheet presses the real button. Nothing
floats over content: the desk's Chats opens the chats view, where a
floating pill used to sit over the reader's toolbar (and the chat dock,
removed in chat-rebuild.md's stage 1, over the page).

Check: `rules.py` [headers] (the header's order and `QUICK_MAX`) and
`buttons.py` [headers] (every button opens its view from where it shows).

## The phone's frame

On a phone the list sits in an LCARS elbow frame, as the desk's filters
column does: a bar down the left edge (orange, purple, blue, top to
bottom) joined to the header's strip by a concave fillet, and turning
at the foot into a blue elbow whose bar carries New (`#lfoot`,
`#lnew`). The foot is in the column's flow, so nothing floats over the
rows or the rail and neither needs a berth for a button (WCAG 2.4.11).
New is a 44px pill, its + beside the label, at the thumb. A tap is a
new entry; a hold or a slide up opens the speed dial (`#newdial`: its
options in their own colours, each an icon from the set), and each
option runs from the pointerup or the click, never a timer. A joint is
a radial-gradient fillet at the inner corner, never a border radius on
the content. Whatever else docks to the bottom (the toast, the tape
deck) sits above the foot, and the voice read-out lifts it.

On its side and under 420px tall (the iPhone Duo's outer display, 594x368:
"Fits 368" below) the frame turns with it: the header's pills go down the
left edge as the frame's bar, its strip upright on the bar's right edge,
and New sits at the bar's foot where the elbow was; the same buttons in
the same order. The read-out, the toast and the front door's bar sit to
the bar's right at the screen's foot, the list ending above them.

Check: `audit.py` [frame] (the foot, the toast and the tape deck dodge each
other) and `targets.py` [targets] (New's 44px on the list).

## The phone's list row

A row of the phone's list is two lines and at most 64px tall: the
time in the kind's colour over the entry's number on the left; the
title on the first line, cut to one; then the kind's name in its
colour and its flags (a reading, done, scheduled) at the meta size,
then one line of the text in the reading face at the body's, on one
baseline. At rest the list is 665px of a 390x844 screen and 401px of
the Duo's 382x580, room for ten rows and six: a phone's switch is one pill on the
search's row and its count row is not drawn ("The pane's layouts"). The
kind's line takes at most half the row; past that the kind's name gives
way with an ellipsis and the flags never shrink, so the text keeps a
third of its column whatever the kind is called (25-30 characters
after "Personal log"). With a search typed, the text is an excerpt that
opens at the hit, with no "…" before it ("plants a branch"), so the
highlight is on the line, not past the ellipsis: beside a search's date
and flags at 320 wide the line holds about eight characters. The cut is
made in the plain text, never in the source, so a hit inside a link's
text shows no markup or URL (the desk's two lines keep their lead-in). Every row is
still 44px or more. The desk's rows keep three lines (research slice
D, direction A of the mocks, the captain's choice).

Check: `targets.py` [listrow] (every list row on screen at 390 and at
320 wide between 44 and 64px, the title one line; a row with a long
kind name, a reading and done: its flags whole at both widths, its text
a third of the column at 390; with a search typed, each row's
highlight's first letters showing on its line and no link markup, a
hit inside a link's text among them; `tests.js` the same for the
excerpt) and `rules.py`
[listrow] (the phone block cuts the text to one line and keeps the
title unwrapped).

## The phone's month

A grid too small for words carries none: on a phone the month is each
day's number in the display face and up to three dots in its kinds'
colours (the biggest first), today ringed, the chosen day lit orange.
The chosen day (`calAt`) is read under the grid as an agenda, a row per
entry at the list's sizes (time in the kind's colour, name, kind name);
a tap on a day chooses it, a tap on a row opens the entry, and the
agenda's head carries what the cell's tap used to do (Day, In the
list). Every cell and control is 44px. The desk's cells keep naming
their entries. A disabled control (the month after this one) is drawn
dim and unlit, not faded by opacity: off, and still readable at 4.5:1.

Check: `targets.py` [month] (the chosen day lit, its agenda's rows, every
cell and control 44px).

## The phone's week and day

The week and the day read like the month (the design pass's slice 4): on
a phone each is the month's row of dot cells for the week's seven days
(`calStripHtml`, the cells `calCellHtml`'s), the chosen day lit, and the
chosen day read under it as the month's agenda. The week's tap on a cell
chooses a day with entries; the day's chooses any day, past or ahead,
since planning is mostly for the days ahead, and there a cell counts the
day's scheduled blocks as well as what was written (`calSchedIndex`), so
a planned tomorrow does not look empty. On the day a scheduled block is a
row at its start with its end under it, its real times when it crosses
midnight, with the other end's day ("from yesterday", "until tomorrow");
a block with no end takes its own hour only. The hours nothing holds fold
into one row a run ("4 hours free", with a chevron), split at the hour in
hand on today, a "now" line before it. A tap on a run of more than one
hour opens it into one row an hour (with a +); a tap on a one-hour row
schedules that hour through the calendar's own create (`calPlanAt`,
`calCreate`: a start and an end), never the new-entry path, which would
set when the entry was written; the row says "planning" in the tap and,
failing, says so where it was (the row found again if the day was
redrawn meanwhile), itself the Retry. "Plan an hour" takes the next free
hour on today; on another day it opens the day's free hours and asks
which. The new hour is named in its row's place, an empty field asking
"what is it?" (never "name": a contact word, check.py), never the
server's "HTTP Entry". No
drag on a phone: the hints name the taps (an entry's Details: Written on
the week, Start and End on the day). Offline, an amber line says what is
read from the device. Every cell and row is 44px. The desk keeps its
columns and its hour grid.

Check: `tests.js` [weekday] ("the phone's week and day": the strip, the
agenda, a day ahead chosen and its planned dots, the free runs, a run
unfolded and an hour of it planned, a block with no end, across midnight,
the tap's POST with a start and an end and no `created_at_utc`, the
failure on its row and on a redrawn one, offline, "plan an hour" on today
and on another day); targets.py and axe.py walk the week and the day,
targets.py the unfolded hours too.

## Select mode

Select mode's bar (`#pickbar`, the design pass's slice 5) is one line on
top: the count in the display face ("2 picked", "nothing picked"), All
(None once every row the list shows is picked, which is what Clear was:
there is no Clear), and Done, lit. The actions (`#pkacts`) are Kind, Tags,
Schedule, Join, Recipe and then Delete, set apart and in red; their labels
are one word, the count is on top. On a phone they stand in the list's foot
in New's place, where the thumb is (`pickPlace` moves the same buttons, never
copies), but for Recipe, which goes up in the bar beside All: six in the foot
leave three under 44px (under 361px it shows only with a pick, so the
line holds; `targets.py` measures it at 320). On the desk they sit in the bar
between All and Done. Under the
count one line (`#pknote`) says what the bar is doing: the change being
written ("deleting 3…", the actions held), a failure (the picks narrowed
to the rows that did not change, so the same button is the Retry, and it
says which), or that the link is down (the outbox sends the writes when it
is back). A picked row shows its box, no id.

One change at a time: while one is written, every other way to start one
(the bar, J, a voice order, a palette row) is refused with the deny sound
and a toast saying what is still going ("still deleting 3…"), voice told
the same; a Kind or Schedule refused keeps its dialog and what was typed.
An Undo pressed then is never lost: it waits ("undo waits: deleting 3
first") and runs once the write ends, and its toast never takes the Undo
of the write it waited for: with an action toast up its words join that
toast, the action kept, and a Retry of its own waits until that toast is
gone. An Undo skips a row holding something else than the change it
reverses left there (a later change stands), counted ("1 skipped, changed
since"). The join reads the picks again after
its confirm, and writes nothing if they changed. A join whose text landed but some of whose rows would
not delete is half done: the mode stays with only those rows picked, the
line says "Joined; 2 still here. Delete them to finish" (Delete is the
Retry, never Join, which would fold the text in twice), and the toast
keeps an Undo for what landed. The join's Undo brings the rows back before
it takes the text out of the target: with one still out the text stays
(words in two places, never in none), and the toast counts what is still
deleted with a Retry. It puts the text back only over the joined text
itself (read again, then a PATCH with `if_modified`): an edit made since
the join is kept, and said. An Undo's failure is said in the toast
only: it never narrows the picks or writes the bar's line. The toasts
name an entry by its title and a kind by its name, count what failed
("undo left 2 as they were", "kind not changed"), and never show an id.

Check: `tests.js` [select] ("select mode's bar": no Clear, Done lit, the
order, the actions moved to the foot on a phone and back, nothing picked,
one, many, a failure narrowed and retried, offline, a long count, "pick
none"; "select mode's writes": each door refused mid-write, an Undo's
failure leaving new picks, the half join and its Undo, the toasts' words;
"round three": an Undo mid-write waiting and run, a refused Kind keeping
its dialog, the picks changed during the confirm, the join's Undo with a
row still out and its Retry; "round four": a waiting Undo keeping the
other write's Undo, a row changed since skipped, an edit since the join
kept);
targets.py and axe.py walk select mode on the phone, axe.py on the desk
too.

## The Day view

A day is read one way: the Day view (`openDay`, the design pass's slice 3,
the captain's choice A), the same for the header's Today, the list's day
bar, `D`'s "read the day" and a deep link, on the phone and the desk. Its
head is the day ("Today, Sat 24 Oct"), its facts counted under it (how
many, of how many kinds, from when to when, and how many the list's
filters hide), the day's map line (`#dmap`) kept; then each entry by time,
its head the month agenda's row (the time in the kind's colour at
`--fs-lead`, the title, the kind by its name, no id), the kind's colour
down its edge, its text in the reader's own render at `--fs-body`. The
foot is Copy and Save as a page beside Close; the plain-text forms
(Headers, Content), Select all and Copy MD are behind its ⋯. The view
writes nothing of its own (a task chip is the reader's write, as in the
reader): Today opens it, and Save as a page (`dayPage`, "save the
day page", `P`) opens the day's page as a draft in the editor, written
only once it is edited. An empty day says "Nothing written" and offers
no Copy or Save as a page (today: Write one now); offline, an amber line
says what is read from the device. Every control is 44px.

Check: `tests.js` [dayview] ("4.10 the button": Today writes nothing, the
rendering by time, the kind by name and no id, the ⋯, Save as a page
written only on an edit, the voice orders; and "3.4 day view"); targets.py
and axe.py walk "the Day view".

## The planner

What is planned for when is read one way: the planner (`openPlanner`,
docs/design/planner.md), its own page, never a scale of the calendar
(whose year, month and week are what was written when). Time runs left
to right and each zoom (Week, Month, Quarter, Year, 5 Years) fits its
period to the width, so nothing scrolls sideways. A block is an entry
of the captain's with a start and an end at least `PLAN_MIN_HOURS`
apart; each kind is a band, its label the section bar in the kind's
colour, its blocks packed so no two labels meet and none is cut by the
screen. Ahead is a solid fill, the past the kind's edge on a panel,
under way both, split at today: never faded by opacity. The today line
is amber. On a phone, rows are a 44px target each and the Ahead list
under the chart holds every block as a row (its accessible twin); on a
desk, the labels are a column and the list goes. A band past six rows
folds behind "N more"; the list shows its first thirty until "Show all".
A tap on a block or its row opens its sheet (a bottom sheet on a phone
with the chosen block scrolled above it, a 360px panel on a desk the
chart narrows for), each field written as it is left with Undo in the
toast; a tap on empty time in a band plans a block there, striped and
named in place; "+ Plan" is the page's one primary action, unlit while
the sheet's Done is up. A write in flight is striped on its block, a
failed one red-edged where the server has it, saying "not saved: Retry".
The `plan` role's kind is drawn in --sky, never today's amber. A block's
body dragged moves it, its 8px end grips (a 24px hit area; 44px on a
phone, shown on the chosen block) stretch it, a drag across empty time
draws one; on a phone a long press (400ms) lifts a block (a shadow) and
a plain swipe stays the page's scroll (`touch-action:pan-y`). Every step
snaps by the zoom, the dates are read out beside the held block in its
own row (on it when there is no room beside it; in an empty stretch of
the row above or below; never over another block's face unless no row
has room), nothing
is written until it is let go, and a refused move goes back red-edged,
"not moved: Retry". ← → move the chosen block a snap, Shift its end.
A plan-kind entry with a Start and no End is a milestone, a diamond on
its day (its button a row's height square, a 44px target on a phone),
its name beside it. On a phone two fingers pinch the zoom a step for
each 1.3x (the segment lighting where they will land, the chart
following them, the step painted when they lift) and a sideways swipe
on the axis strip pages the period (the chart sliding with it, back if
short); a swipe over the bands stays the page's scroll, and a touch at
the screen's edge is Safari's.

Check: `tests.js` [planner] (which entries are blocks, the packing, an
under-way block, the zooms' periods, the route, the keys and the voice
orders; the sheet's writes, GET first, Undo, a refused write and its
Retry, a column changed elsewhere, Delete, a tap on empty time, + Plan;
the keys' moves, one write, Undo, "not moved"; milestones, the pinch's
and the swipe's steps, the read-out's place, the calendar's door);
`test/planner.py` (the
same in Chromium at 390 and 1280: the sheet's shape, its 16px fields,
the phone never wider than its screen; the mouse's move, stretch, draw
and Escape, the finger's swipe, long press and grips, their hit areas,
the read-out over no other block; a milestone's square on its day; a
real pinch and an axis swipe, the page never zoomed);
targets.py and axe.py walk "the planner"; perf.py's "planner".

## The pane's layouts

The list's column is the journal pane (docs/design/views-as-layouts.md): a
switch, the first row of its head, draws what the filters leave as the
List or as Tasks; Month, the Planner and Media are its other segments and
open their sheets until their slices. The switch (`#laysw`) is `.seg` at
`--fs-meta` (the caption size under 361px, where "Planner" has 57px): a
group of five buttons, the lit one pressed (`aria-pressed`), 34px tall on
a desk and 44px with a finger. A phone upright (under 600 wide, 421 tall
or more) draws it as its lit segment alone: a pill at the head of the
search's row that names what shows, with the page's fold caret, a
disclosure (`aria-expanded` on the lit segment, there only). A press
opens the five on a row of their own in its frame
(`body[data-laysw="on"]`); a pick, a second press, Escape, a tap
anywhere else and a turn of the screen fold them again. The keys, the
orders and the ⋯ tiles turn the pane without the fold. A phone on its
side keeps the five on the search's row ("Fits 368"), the tablet and the
desk on a row of their own. `.seg`
alone would not do: its 12px is a toggle's inside a row, and this is the
pane's first control.

The rows come first on a phone. While the search is empty and nothing is
being picked, the list's head (`#listhead`) is not drawn: the count is
the search box's hint (`qHint`: "66 of 85", "loading 300/1200"), Select
a tile of the ⋯ sheet; a word typed or select mode brings the head back,
and a layout's own row (`#layown`) keeps it. The match options fold
behind Match on a tablet and a desk (`aria-expanded`; a dot, `.hot`,
while one is off its default); a phone has no Match on its row, which is
the pill, the box and Filters: the options, the same node (`soptsPlace`),
are the Filters drawer's first rows, and the dot is on Filters. The
list's height at rest has a floor: 396px at 382x580, 652px at 390x844,
683px at 1440x900. A layout is a region with its name (`#lay`), never
a dialog: no heading and no Close. The switch, the same key again (t),
Escape (after a dialog, the drawer, a field and the entry) and Back
return to the List. Its own controls are one row in the list's head
(`#layown`: Tasks' Open, Done, All with their counts), then its facts and
its rows; what the pane gives is not built again inside it (no search box,
kind chips or period row of its own). The one search box says what it
searches ("Search the tasks"). A row stands apart from the pane by its
fill (`--panel2` on the pane's `--well`), as its sheet's rows stood apart
from the dialog. With no line to show, the layout has the pane's own empty
state (`.empty`, the List's), the words once and Clear filters when a
filter or the search emptied it; while the journal is coming in it says
"scanning…". Until slice 7 the filters column and the ⋯ sheet keep their
own Tasks, Month and Media buttons, which land in the pane ("One control
per choice" holds again when they go).

A filter the showing layout does not read stays set and is put out: its
control disabled, dim and unlit as every disabled control is ("The
phone's month": never faded by opacity, read at 4.5:1; `.layoffc`), a
segment put out struck through, since an unlit segment is dim already;
and, in the filters column, its bar flat grey (`.grp.layoff`: `--soft` on
`--line3`, 4.56:1, no sheen over the letters) with one line under it in
`--soft` (`.hint.laywhy`), a plain sentence short enough for one line of
a phone's drawer ("Tasks lists open lines oldest first"). A control of
the group that the layout does read stays lit under the grey bar (the
crew's switch under State). Never hidden: the List finds each as he left
it. What the crew's switch hides from the layout is said in its facts
("16 more in the crew's entries, hidden"). The Kind chips carry the
layout's counts, and a kind with none is dim (`.kcnone`), still a filter;
a pinned one keeps its own ink. A turn of the pane is answered in its
frame, the segment lit and the layout drawn. An entry opened from a
layout stands beside it on a desk and over it on a phone, its ‹ naming
the layout ("‹ Tasks").

The tablet (600-1099px wide and over 420 tall: "The widths on one
ladder") is two panes. The pane runs the screen's width until an entry
opens; then the entry stands beside it and the pane narrows to
`--splitw` (`clamp(280px,42vw,360px)`: 281px at the iPhone Duo's 669,
360 at its 951), the phone's model (`data-pane="edit"`) with the editor
in the flow: ✕ closes it and there is no ‹, and Close, Escape and Back
give the full pane again. Rows and day bars keep their heights, so the
tapped row stays under the finger, and a cold link opens into the split.
The List and Tasks split; Month, the Planner and Media are sheets, centred
cards there. In the pane's column (a container, `listpane`) under 361px
the switch, the pick bar and the foot take the 320px phone's forms.
Dialogs are cards (`min(560px,92vw)`, the wide ones `min(900px,94vw)`)
that scroll inside with their head and foot row pinned; the ⋯ sheet a
card of tiles in an auto-fill grid; the filters the phone's drawer over
both panes with its scrim; New at the pane's foot.

Check: `duo.py` [layouts] (`--gate`'s turn walk: at 669 and 951 the
entry beside the list with ✕ and no ‹, the list taking a tap; the 382 ->
669 -> 382 unfold; the fit walk's `REST`, the list's floor at `DUO_OUT`
and `PHONE`, and at `DESKTOP` by `--sizes DESKTOP` (a mouse: the finger's
44px asked of no control there, so the run passes on its floor), the head drawn again
once a word is typed, and its screens "the switch open" and "the filters
drawer", walked like every other), `tests.js` [layouts] ("the ladder": the tablet's
split, the list kept, ✕ closing it, Tasks beside it; "the pane's layouts": the switch's segments
and their pressed state, the hint's count on a phone, loading, and a
tablet's own words, Match's press, its dot and "match options", the
pill's press, pick, second press, Escape, tap elsewhere (which still does
its own work), the ladder and a page under 421 tall (five tabs, a press a pick),
the match options' node in the drawer on a phone and back, the dot on
Filters and the order opening the drawer at its top, a tap drawn in its frame, every door, the urls
and the steps, Escape's ladder, the unlit filters and their lines, the
list's place kept; "tasks": the one search box, the empty state and its
Clear, the crew's lines said, the Kind chips' counts), `targets.py`
[layouts] (at 390 and 320 the pill alone at rest, 44px each way, then
the switch open: its five segments 44px each way inside the screen, no
label cut; Tasks in the pane walked like every view; the filters drawer
with the match options in it),
`buttons.py` [layouts] (`layouts_pass`: Tasks' door, no Close, Escape and
Back, each segment by a tap, a sheet closed over Tasks, a cold load) and
`audit.py` [layouts] (the grey bar's pair and its flat fill, a put-out
control's ink, a kind's colour on a row's fill); `axe.py` walks Tasks in
the pane at a phone and a desk.

## One control per choice

A choice is offered once, by one control; a second way to the same
choice is a second thing to read, and the two drift apart. The editor's
kind is the kind chip (its picker ranks the likely kinds first), with no
row of kind chips under it. A state is said once, in one place: an
empty draft's "Write something first" is the save chip's face, and what
else needs words (Read, Save) shakes that chip rather than saying it
again in a toast. A view has one primary action, lit and wide, at every
width: in a new or open entry it is Dictate, the wide, lit segment of the
bar, then Video, a plain key, then ⋯, whose sheet holds the rest
(Duplicate, Continue, Pin, Tidy, Share, Revert, Chat, Delete last) and
presses the real buttons; the head keeps Read/Edit and the reading tools
(Aloud, Focus, Refresh). The same on the phone and the desk (research
slice C: the desk's bar was fifteen buttons of one weight, Delete cut off
at 1280), but a desk's Dictate is capped at 320px: a mouse has no use
for a thumb's width, and the spare room stays empty. Nothing covers the
bar. The head's kind badge and date are not repeated over the
title's own line.

Check: `editor.py` [one-control] (a new entry's one kind control, the save
chip's face; the bar Dictate, Video, ⋯ at 390 and at 1280, Dictate lit and
wider than the rest, at most 360px at 1440, the desk's sheet holding the
rest with Delete last; with the dock's list open at 1280 and 1920, the
point at ⋯'s centre is ⋯)
and `rules.py` [one-control] (the bar's ⋯ outside the phone's block).

## The desk reads at the body's size

On a desk (1100px and wider) what is read is at `--fs-body`, 16px: a list
row's title and its two lines of text, and the reader's text; a row's
kind and time under the title at `--fs-meta`. The desk read at 13px, the
phone's caption size, where the type scale gives reading on the desk the
body's size (the analysis of 0.321.0, finding 3; research slice C). The
phone keeps its own sizes (its list row, the reader at `--fs-lead`).
The filters column beside it is not read but scanned: on the desk its
hints, kind chips and their counts, readings, view buttons and date
labels are at `--fs-meta`, nothing under it (slice E); the phone's
drawer keeps `--fs-cap`.

Check: `editor.py` [deskread] (at 1280 wide, a list row's title, text and
kind line and the reader's text computed against the tokens, no kind
badge or date in the head, and no text in the filters column under
`--fs-meta`) and `rules.py` [deskread] (the rules outside
the phone's block set the list row's sizes by those tokens).

## Words

Show the captain's words, not the database's: a kind by its name
("Personal log"), not its slug (`personal_log`); the slug
stays for search, filters' values and Details. No raw markdown where
text is read: a preview is plain text. Avoid middle-dot strings as
meta; give each fact its own place.

Where the analysis of 0.321.0 found the database still speaking (its
finding 1), slice A took it off: the editor's kind chip, the reader's
chip and `#id · 241b`, Tasks' slugs and `#1001`s, the Filters drawer's
kind chips and readings. An id stays where it is copied: the list's time
column and Details (the editor's "Number" row). A kind's slug stays in
its chip's tooltip.

The design pass's slice 1 took it off the rest (its top-five item 1): a
date older than a week is the day in words, "Thu 24 Sep, 20:00", the
year only when it is not this one (`relStamp`, `dayShort`), and an age
is words, "5 months ago" (`agoWords`: weeks to 59 days, then at least
"2 months ago", a year's second twelve months "a year ago"), never
`2026-09-24 20:00`; Reports say the title and when ("2 days ago, 18:30",
past a week `relStamp`'s "Thu 24 Sep, 18:30"), the type only when it is
not HTML, no size; Share is titled by the entry ("Share “Bike to
the lake”"); the palette draws a row by its name and what it does apart
("Personal log" then "filter by kind": `palDraw`, a group `PAL_DOES` does
not name drawing no second word; the label, "kind · personal_log",
stays what is searched and run by name); the kind
pickers draw a kind by its name, the slug its tooltip
(`kindPickDraw`); Statistics, Readings and ambient mode name kinds by
name, Statistics has no byte readout; Resurface's toast says "From 4
months ago, Tue 30 Jun" with Another; Templates show their headings, not
a size; Media's tiles, the stack's panels and select mode's rows carry
no id, and the Join and Delete confirms list each entry by its title,
its kind by name and when (`pickLine`), and say "Deleted entries can be
brought back from the toast.", never `deleted = 1`; Readings' rows add
"+ chart", the dialog's own word; What's new dates a release "Sat 24 Oct"; Match options say "Match
case", "Whole words", "Not matching"; the search says "Search the
journal"; the filters' date section is "Written"; Kinds by role counts
"entries"; the offline capsule's facts are apart. An id stays where it
is copied: Details, and the list's rows outside select mode (the
captain's condition of 0.314.0, which the design pass's report would
have lifted: the captain's to decide).

Tasks follow it too (the design pass's slice 2, its top-five item 2): a
row is a 44px tick (`.tktick`, a ring in the kind's colour, filled green
with a check once done) beside a button that opens the entry; the line at
the body's size, two lines at most, without its marker (the section bar names
it, "To do" with its count apart); the kind by its name in its colour, no
badge; the age in words (`agoWords`), amber from 60 days (`TASK_OLD`),
never a date. The tick writes the reader's own write (`setTaskWord`):
the row is ticked in the tap, the toast says "Done: <line>" with Undo, a
failure rings the row again and says so on it, the tick its Retry (an
unsaved edit in the way: "save or revert your edit first"); a refusal
draws the board again; on a done row it opens the line again. Check: `tests.js` [words] and "the
tick"; `targets.py`, each tick 44px each way and apart from the row's
button.

The version follows the same rule. The one under the clock (`#appVer`)
shows always: a stale cached page must be visible. The floating one
(`#verMark`, top centre over the screens that cover the header) shows
only while the page is stale, `body[data-stale]`, set by `updPaint` when
the server's version is newer, and then amber. Offline, or with the
check failed, it stays hidden. Later puts off the offer (the header's
arrow, the toast, the Later button) for that version; it does not hide
the mark, because being behind is a fact, not an offer.
Under 420px tall ("Fits 368") the clock's version goes, and the floating
mark stands in for it over the header too: a stale page is still seen.
On every phone the List's count is the search's placeholder ("66 of
85") while the box is empty, the List's head shown again once a search is
typed, so a filter at work and its notes are never out of sight ("The
pane's layouts").

Check: `tests.js` [words] (a list row names its kind and carries no byte
count; the editor, the reader, Tasks and the filters drawer show no slug,
`#id`, byte count or ISO date outside Details; then Statistics, Share,
Templates, What's new, the stack, ambient mode, Match options, the
search's placeholder, select mode's rows, the Join and Delete confirms
and an old entry's reader;
Reports, Resurface, Media, the palette, the kind pickers, Readings and
the offline capsule where those are tested; `relStamp`'s and
`agoWords`'s forms). The version: `buttons.py`'s version pass (a current
page shows no floating mark on any covered screen, a stale one exactly
one version on each, Later set) and `test/update.py` (the mark lit
amber while stale, hidden after the update and when the check fails).

## Facts apart, never dotted

A line of several facts ("242 entries on 85 days", "busiest 03 Sep with
8", "done") gives each its own span in a `.facts` row, set apart by the
row's gap (`factsHtml`), never one string joined by " · ". A count on a
head or a button is a fact beside its label (`.bln`, a pill's own count),
and a button says what it does ("Show 262", not "Done · 262"). The
analysis of 0.321.0 found the dots on the sidebar, the month and the
drawer (finding 5); slice E split them.

Slice C of the anti-slop review (13 Nov 2026) took the dots out of the
script: the 88 bare `" · "` joiners are 11, each named in `rules.py`'s
`DOTS_OK` (exports and digests, which are documents; separators read back;
the sinks). A toast, the voice's read-out and a share card's note are
written with a `" · "` between facts and drawn apart by `factsSet`; markup
that had `&middot;` between facts has `.fgap`, the row's gap as an empty
span. Tooltips are left as they are; the classified block's chip ("▮
Secret · sealing…") is the captain's to change.

Check: `rules.py` [dots] (every bare joiner one of `DOTS_OK`'s; the sinks
draw facts apart) and `targets.py` [dots] (no visible text outside an entry's own holds a
middle dot, on every view targets.py walks at the phone and the desk's
list, reader, editor and month; the palette's notes, "kind · task", an
expected failure in `UNTIL`, any other dot there failing). Elsewhere
(tooltips, the chats' threads) the reviewer reads for them.

## Hints by device

A hint is for the device in hand (the review's finding 7). Key hints (⏎,
Tab, ↑ ↓, a letter) are for a screen with a keyboard and a pointer that
hovers; a touch screen gets what a tap or a gesture does instead, or
nothing. Decide by the media query, not the width: a narrow desk window
still has keys, a tablet on its side has none.

- Mark the keyboard's text `class="kbonly"` and the touch screen's
  `class="touchonly"`; the CSS (`@media (hover:none)`) hides the other.
  A picker takes `hint` (the keys) and `touchHint` (the tap).
- In script, `noKeys()` asks the same question. Help opened from a button
  is `helpDoor()`: the keyboard sheet with keys, the gestures and the
  voice orders without. A key, or a row named "keyboard shortcuts", still
  opens the keys: it was asked for by name.
- A view's filters do not stand between the screen's top and its first
  result on a phone: past one row they fold behind one line that names
  what is picked, so a filter at work is never out of sight, only its
  controls are. (Tasks' sheet did, with `#tkfold`; as a layout of the
  pane its own row is one segment, and the filters are the drawer's.)

Check: `tests.js` [hints] (the help a button opens on a touch screen, the
pickers' two hints) and `targets.py` [hints] (no key hint shown on a touch
screen outside `.kbonly`).

## Text from outside

A page written from the web (a report's HTML, docs/design/reports-as-entries.md)
is never markup in the console: in the reader it is a `srcdoc` frame with
`sandbox=""` - no script, no same origin, no popups - so nothing in it can
reach the API's password, the classified block or the page's storage; one
that needs its script opens in the report viewer, served under the server's
own sandbox header. In a list it is never its source: a preview names the
type, and `plainPreview` drops a `<style>` or `<script>`'s text with the tags.

Check: `tests.js` [outside] (an HTML report framed in the reader with
`sandbox=""`, its text the frame's document; a list's preview naming the type).

## No colour literals outside :root

A colour is a token: `var(--amber)`, never `#fc6` or `rgba(…)` in a rule.
A new colour is a named token in `:root`, added to `audit.py`'s contrast
list first: 4.5:1 for text, 3:1 for borders and controls (WCAG 1.4.3,
1.4.11). The tokens are where contrast is checked; a literal is a colour
nobody checked.

Slice E brought the 130 literals into `:root`: the neutrals by name
(`--well`, `--panel3`, `--line2`, `--soft`, …), the tinted ones by their
one job (`--heat1`, `--pick`, `--alert-red`, …), and the see-through ones
on a ladder per hue (`--black-70`, `--orange-15`: the number the alpha in
hundredths). `--ink` is the black of text on a lit fill, apart from
`--bg`. A new alpha takes the ladder's nearest step.

Check: `rules.py` [colours] (no hex or rgb() outside `:root`) and [census].

## Radii on the ladder

A radius is a token: `--r2` to `--r28` on even steps, `--rpill` for a
stadium, or 0 or 50%. The page had 58 radii, odd pixels among them (3, 5,
7, 9px beside 4, 6, 8, 10): each a local choice. A shape still combines
them (`0 var(--r10) var(--r10) 0`, a pill's round right end).

Check: `rules.py` [radii] (no length in a radius outside `:root`) and
[census] (the distinct radius values, shapes included, pinned).

## No outlines on rounded elements

The captain's words (12 Nov 2026): "Remove those curved lines bordering
buttons or other elements." No line is drawn round anything with a radius:
no border, outline or box-shadow ring, no glow that traces its shape, no
coloured stripe along its rounded edge. What a stroke did is kept by
LCARS's own means:

- **A button is a filled block**: the primary its solid colour, the rest a
  panel fill (`.pill`'s `--raised`, `--panel2`); a button that had only a
  ring (+, Receptionist, a chip) has a fill now.
- **A card or box stands apart by its fill and the space round it**; a box
  inside a card loses its own fill (no box in a box: `.oqlrow > .oqcard`).
  A dialog or sheet by its fill over the dimmed backdrop.
- **A selected or "on" state is a fill**, never a ring: the hue filled with
  `--ink` on it, or a tint (`color-mix(in srgb, <hue> N%, <panel>)`). A
  state that was a coloured edge (saved, failed, sent, recommended) is a
  tint of that colour or the word in it.
- **A stripe that means something is an LCARS segment**: a square-ended
  4px block in its colour, a 4px gap, then the box (the box's left corners
  square). It is the background's top layer over the fill:
  `border-left:8px solid transparent; background:linear-gradient(90deg,
  <colour> 0 4px, transparent 4px) border-box, <fill> padding-box`, and a
  hover or press changes `--segbg`, never `background`, so the block stays.
  In use: an alert row (`.alrow`, the kind's colour, red when overdue), a
  quote and the crew's words (`.md blockquote`), a code block, a reading
  (`.srow`), a measurement card, a statistics row, a task row, a media
  tile, a month chip and a planned block (each its kind's colour), a
  conflict's diff (red), a course's part (its line colour) and a warning
  (its level). A stripe that was decoration is gone.
- **A text field is a fill** (`--panel3` on black), and being typed in
  a brighter one ("No glow").

Kept, as the frame and not outlines: `:focus-visible` on buttons and
rows (the keyboard's ring), the elbows and the headers' straight rule (`.chhdr`), the day bars,
the numbered section bars, the coloured bar segments, the reader and its
Standby pane. A border or ring in the field's own black (`var(--bg)`) is a
cutout between two fills, not a line; a bevel (an inset shadow along y) and
a drop shadow are light, not lines. The heat map's today and chosen day
keep a frame, squared (a cell's fill is its reading). The course map's
pins keep their ring: it is their edge on any tile.

Check: `rules.py` [outlines] (every rule's border, outline, ring, halo,
hairline or side stripe on an element a radius rounds - by a rule naming
it, or by the markup putting its classes beside a rounded component's, as
`class="pill chfdoor"` - fails, but `:focus-visible`, the field's black,
a rule squaring its own element, and `OUTLINE_OK`'s, each with why).

## No glow

The captain's (13 Nov 2026, the anti-slop review: a soft coloured glow is
the commonest sign of a generated page). Light in LCARS is a lit panel or
a lit bar, never a blur round text or a shape:

- **No `text-shadow`**: a heading, a title, a clock or a big number is its
  colour on black, nothing round it.
- **No halo**: no `box-shadow` with no offset and a blur (a soft light
  round a dialog, a card, the header's strip, a day bar's end, the rail's
  thumb). A drop shadow, offset, that lifts a sheet or a menu over what is
  under it stays; a bevel (an inset line along y) is the panel's own light.
- **A field being typed in is a brighter fill**, never a ring: its panel
  warmed by a little amber (`color-mix(in srgb,var(--amber) 10%,
  var(--panel3))`: `--txt` on it 10.8:1, a placeholder's `--dim` 4.6:1,
  `audit.py` 2.6). Buttons and rows keep the
  keyboard's `:focus-visible` ring: there it is the only mark of where Tab
  is, where a field has its caret too.

Kept: the animations (the captain's: they show work running) - the
ambient mode's CRT scan, the header's glint, today's breathing cell in the
heat map. And a halo in the field's black where words or a dot sit on a
picture, for legibility: the version mark over a map or a photo, the star
titles over the chart, the "you are here" dot on any map tile.

Check: `rules.py` [glow] (a `text-shadow` or a `box-shadow` part with no
offset and a blur, in any rule, keyframes, `:root` token or the script's
inline styles, fails but `GLOW_OK`'s, each with why; the fields'
`:focus-visible` a fill with no outline, the buttons' a ring) and
`audit.py` 2.6 (the text and a placeholder on that fill at 4.5:1).

## The literal census does not grow

The distinct literal colours, radii, paddings and font weights in the
page are counted, and a change that adds one either reuses a value that is
there or names the new one here with why. One component with 14, 16 and
20px of padding is three sessions each choosing locally: drift.

Check: `rules.py` [census] (each count pinned at today's in `CENSUS`; a
change that lowers one lowers its pin).

## Reuse before building

A new button, chip, sheet, toast or empty state uses the class that is
there (`.pill`, `.kc`, `.dlg`, `#toast`, `.empty`). A new variant is a
change to this file first, saying why the old one would not do.

`.chinst`, a member's standing instructions at the head of their thread:
`.chctx` is one button, and this holds Edit and Retry inside it, so its head
(`.chinsth`) is the button and its lines a body under it. It is folded to one
row as the rule of the filters has it ("past one row they fold behind one
line"), a line said opens it, and `.chinstm` says what its cap hides.

`.chfold`, a section of the Chats list: the `.chsec` bar as a `<details>`'s
summary, with the drawn caret before its name (44px under a finger, the bar's
own height at a mouse). `.chold` is the fold inside a section, in the sans, and
would set the sections' names apart from every other `.chsec`. Folded, the
heading carries its rows' marks (`.chfmark`: a question, at work, unread), so
nothing waiting is hidden. Check: the behaviour suite's "the list's sections
fold", `targets.py` on the chats.

`.chediting`, the line over the composer while a sent message is edited:
`.chqchip` is a quote, taken out of the box by its ×, and this says what Send
will do to the whole box, with Cancel (a `.mini`, 44px under a finger); the
toast keeps clear of it. `.chcpy`, Copy at a code block's corner: the face of
the message row's buttons (`.chact button`), placed over the block and not in
it, whose text is quoted and copied. Check: `qa_chat.py`'s copy and edit
passes (the hit areas, the toast).

`.rtrow`, a routine's row in the Routines view (routines.md 9): `.chrow`
is one button, and this holds Pause/Resume and Run now beside the button
that opens it, each 44px, with the row's busy word or refusal and Retry in
place (`.rtst`), as `.oqcard`'s foot does; its state is the section bar it
sits under and a word, the face's tint only beside them. `.rtrun` is the
same shape for a run in its history, Undo in the place of Pause.
`.rtrb`, the save sheet's read-back: a word in the display face on the
left (`.rtk`), the routine's line in his words beside it; the template
check sheet's `.tplrow` is a write with its tick, and this is no choice,
only what he approves. `.rtset`, the sheet's sections: a fieldset whose
legend is the `.chsec` bar's face. `.rtdraft`, a ```routine fence drawn as a
card: the blockquote's segment (`border-left:8px solid transparent` and
its gradient) in `--purple`, since it is a draft of the crew's that he
reviews, never a code block. Check: `test/routines_ui.py` and the
behaviour suite's routines section.

`.dtsteps`, the date and time picker's steps (`pickerHTML`): `.dtrow`
wraps, and its twelve chips fell into three ragged rows at 393px, a step
and its undo apart; this is a grid of five columns, each a −/+ pair one
above the other. `.mini.held`, a chip of it that cannot move further this
way (the start held at the end, the end at the start): `:disabled`'s look,
since it is put out for this direction, but still live, as a disabled
chip is not. Check: tests.js's picker cases, `test/editor.py`.

`.chrcpr`, a row of the chat's "/" list: `.chopt` is a sheet's choice, and
this one is a listbox's option under the box (`role="option"`, the box's
`aria-activedescendant`), the keys staying in the box, its name in the sans
as an entry's title.

`.chbadge.chbpin`, a pinned engineer's status on their row: the outlined
`.seat` badge in `--sky`, with `ic("pin", "inl")`, since a pin is a state
the captain set and keeps, where `.seat`'s dim says waiting. `.chpinr` and
`.chpinm` are the same mark and colour with no word, beside a badge that
outranks it and first in the chat's title (a long name's ellipsis must not
cut it). Check: `qa_chat.py`'s `pin_steps`, the behaviour suite's pin checks.

`.dtchip`, the date a task's words read as (date-grammar.md): the outlined
`.clschip` shape in `--sky`, sentence case because it says a date to be read
and not a state. Neither would do as it is: `.clschip` is uppercase, a fixed
width and red when on, and `.kc` is a choice among several, where this is one
fact with one refusal. `--sky` as `.chbpin`'s: something the writer can
change their mind on. Dim, it is refused and offers the date back. Its
`::before` is the 44px hit area. Check: `test/datechip.py`.

`#fdbar`, the front door's call bar (front-door.md), is `#tdeck`'s card
(the selectors grouped, its edge `--blue` for the computer) with `#vlamp`'s
lamp: a second card at the foot, not a new shape. When both are up the tape
deck rides above it (`--fdh`, the bar's measured height), and the toast
dodges it by measurement (`TOAST_DODGE`). Check: `test/frontdoor_ui.py`.

`.chlevels .pill[aria-pressed="true"]`, the model sheet's reasoning levels
(one of up to six chosen, filled amber), is such a variant: `.pill` has no
chosen state, and `.chopt`'s tick needs a row each, which six levels would
push off a phone's sheet.

`#bkcol`, the Duo's column (iphone-duo.md 12), holds one `.colb` control,
Back: `.pill.go` stood upright, icon over label as the phone header's
pills have them, 64x88 with `--rpill`'s round ends, in the column's lower
part (`--duofoot` above its foot), never in its upper part where the
phone draws its own marks, in the system's own black column (84 points on
the outer display, measured in a split window; the page widened under
it). `.pill` lies in a row and a narrow one would cut its label beside the
icon; the fill, the bevel, the face and the press (`.colb.pressing`
grouped with `:active`) are `.pill.go`'s, unchanged. Check: `duo.py
--column`.

The star chart's clock (`#stscrub`, star-chart-time.md) is a `role="slider"`
of its own rather than an `input[type=range]`: its scale is the warped
clock, its years ticked at their places on it, and a range input cannot
carry the ticks under its thumb or a value text of two facts.

Check: none can be written: whether a new control should have been an old
class is a judgement. The reviewer names the class each new control uses.

## Every touched view has its states

A view a change touches is drawn in each of its states: empty, loading,
failed (with Retry where it failed), offline, and with a very long title.
The happy path is the one the builder sees; the others are the ones that
go missing.

Check: none yet, in general: a view's states are its own (`test/offline.py`
holds the offline ones, `tests.js` the empty search, and its "the pane's
states" block the list's loading, no-link, server-error, refused and
first-run states). The reviewer asks for `shots.py` frames of each state
of the touched view.

## Hover is never the only way

A tap on iOS applies `:hover`, and it stays until the next tap elsewhere:
the last pill pressed looks selected, Delete looks armed. So a `:hover`
that paints a state sits inside `@media (hover:hover)`; pressed feedback is
`:active`, focus `:focus-visible`, and both stay ungated. An action that
appears on hover is visible at rest, or in a ⋯ menu, on touch.

The pattern (slice B): the gate goes round the hover rule where it stands,
so the cascade keeps its order, and the same paint is given to `:active`
outside it, unless the control has a pressed look of its own (`.pill`,
`.kc`, `.seg button`, `.mini`, the list's `.item` on a phone):

    .tkrow:active{background:var(--panel2)}
    @media (hover:hover){ .tkrow:hover{background:var(--panel2)} }

A tap then lights the control while the finger is down (the captain's
"immediate feedback") and lets go of it after; a mouse sees no change.

Check: `rules.py` [hover] (every `:hover` selector inside a
`(hover:hover)` block; and every one that paints, not reveals, has an
`:active` for its element).

## Every drag has a button

Every drag has a way without dragging, and every path or two-finger
gesture a single tap (WCAG 2.5.7 AA, 2.5.1 A). The list, each with what a
tap or a key does instead; a new gesture is a new row:

| Gesture | Its tap |
|---------|---------|
| The calendar: an entry dragged to another day or time | `#e_start_date` (Details' start, in the entry the tap opens) |
| The day grid: a block drawn or its edge dragged | `#e_end_date` (Details' end) |
| The course map: pinch, two-finger turn | `crsNorth` (the needle: upright again; Leaflet's + and −) |
| The course sheet dragged by its head | `crsSheet` (a tap on the head steps it) |
| New: a hold or a slide up for the speed dial | `#edactions` (the new entry's bar: Dictate, Camera, Attach, Record) |
| The rail: a drag through the days | `railGo` (a tap on a day's label) |
| The list: pulled down to sync | `#bReload` |
| A statistics chart: a drag across it to zoom | `xpSetRange` (a tap on a row of its table) |
| The toast: swiped away | `hideToast` (a tap dismisses it) |
| The planner: a block dragged to other days (held and slid, on a phone) | `#pls0` (the sheet's Start, its length kept; ← → on a chosen block: `planNudge`) |
| The planner: a block's end stretched by its grip | `#pls1` (the sheet's End or its Length chips; Shift+← → on a chosen block; its start: Start, then End) |
| The planner: a range drawn across empty time | `planTapEmpty` (a tap on empty time plans a block of the zoom's length; + Plan's sheet sets any dates) |
| The planner: a pinch on the chart | `#plzoom` (the zoom's segment; keys 1 to 5) |
| The planner: a swipe on its axis | `#plnext` (the arrows; [ and ]) |
| The star chart's clock: the scrubber dragged | `starTimeMonth` (`,` `.`, the arrows on the slider, Home and End; a tap on the track) |
| Details' fine slider dragged (and the time sheet's) | `shiftMinutes` (the ±5m to ±3h steps beside it; the slider's arrow keys) |
| The desk's columns: a grip dragged to a width | `gripStep` (under a finger the grip is a 44px button: a tap steps the column narrow, default, wide; a double tap, or a mouse's double click, resets it) |

Check: `rules.py` [drag] (each row's tap exists in the page; a "none yet"
row is expected to fail until it has one).

## A focused field is never covered

After a field takes the focus its box lies inside the visual viewport and
under no fixed or sticky element of the page's own: the foot, the toast,
the tape deck, the action bar (WCAG 2.4.11). iOS pans to the field; the
page must not then cover it.

Check: `keyboard.py` [focus] (every field it focuses at a phone's size:
its middle is the topmost element there, inside `visualViewport`).

## Fits 368

The phone's layout fits the shortest screen it meets: the iPhone Duo's
outer display on its side, 594x368 CSS px (Safari 27.1's svh;
docs/design/iphone-duo.md), and with it any phone on its side and a
browser that resizes for its keyboard. Under 420px tall, with a finger:
every control on the screen or scrolled to by its scroller; every sheet
and dialog inside the screen or scrolling inside, its head and its foot
row (Close, Save) pinned to its edges; a focused field never covered,
three lines of the editor's field clear with a keyboard up; and the list
showing at least four rows (an entry's or a day's) with the search shown.
What goes first is what reads nothing: the version beside the clock (the
stale mark standing in, "Words"), a sheet's foot hint, padding. Nothing is removed from the DOM: a control
the bar cannot hold is a tile of the ⋯ sheet (Select, as on every phone:
"The pane's layouts"), and the switch keeps its five segments on the
search's row, scrolling sideways if it must. The short
phone is the phone's layout at any width up to 1099 (an iPhone on its
side, 852x393, gets the bar too): the ladder's numbers only.
The tablet keeps it as well, at its own sizes: every control reached, a
sheet inside the screen or scrolling inside, and with a keyboard over its
foot six lines of the editor's field clear at 951x585.

Check: `duo.py` [fits368] (`--gate`, in run.sh's screens stage: the fit
walk at `DUO_OUT_L`, `DUO_OUT` and `DUO_SPLIT`, the tablet's `DUO_IN` and
`DUO_IN_L`, `PHONE_SIDE`, 852x393, and `PHONE`, 390x844, an iPhone
upright, for the list's floor).

## The widths on one ladder

The page's widths are written once: the stylesheet's "the ladder" comment
block (custom media is in no browser) names every number a width or height
query may use, the lines (since C2: the phone under 600, or under 421
tall up to 1099; the tablet 600-1099; the desk from 1100) and the phone's
own steps under them; the script's `LADDER` and `LAD_Q` are the same, word
for word. The width alone sets the layout: a desk window under 1100 at a
mouse is the tablet. A reader of the width asks `phoneLay()`, `tabLay()`,
`deskLay()` or `coarse()` (the pointer, never a width), never `innerWidth` against a
number, and a layout one decides re-runs when the line is crossed
(`onLadder`): the iPhone Duo turns and unfolds live
(docs/design/iphone-duo.md 6). A new number is a new line of the block
with what it means, or it is one of today's.

A fold is two named words of the block, the book's
`(horizontal-viewport-segments:2)` and the laptop's
`(vertical-viewport-segments:2)` (slice D, iphone-duo.md 9): each in one
block, with `(pointer:coarse)` and the tablet's query, its edges
`env(viewport-segment-*)` inside it only; `device-posture` is never a
layout's condition, and the script reads neither API, so a browser without
them (every Safari without its flags) draws the tablet unchanged. On the
fold's band nothing is tapped or read: the book splits on it, the laptop
reads above it and is tapped below. One exception, the design's D1: in the
book with no entry open the list runs full width across the fold, as at
the tablet (its rows and controls then cross it; an entry opened splits
on it).

The deck (deck.html) has no ladder: its fold blocks ("the poses: a
fold", iphone-duo.md 11) keep the same rule - the two words with the
console's tablet line under `body.touch`, `env()` only inside, no
`device-posture`, no API in the script - and put the view in one segment,
the controls in the other. Check: `deckduo.py --segments` (rules.py reads
index.html only).

Check: `rules.py` [ladder] (the block; every `@media` and `@container`
width and height one of its numbers, none named and unused; `LADDER` and
`LAD_Q` the block's, each `LAD_Q` query the stylesheet's word for word, no
width query spelled elsewhere in the script; no `isMobile`, no `innerWidth`
against a number; `onLadder`'s re-runs; the fold's two words, their blocks
a finger's at the tablet's widths, `env(viewport-segment-*)` only there, no
`device-posture` query, no read of either API in the script), and `duo.py
--segments` (the poses in Chromium's emulation: nothing on the hinge, the
book's split and the laptop's halves, the same fold at a mouse ignored).

## No bare 100vh on a full-height shell

`100vh` is the height with the toolbars hidden, so in a Safari tab the
foot of a full-height shell sits under the toolbar. Write `100dvh` (or
`svh`), with `100vh` before it only as the fallback.

Check: `rules.py` [vh] (no rule with a bare `100vh` whose selector has no
`dvh`/`svh` height, in its body or an `@supports` block; it holds since
the chat dock, the last one left, was removed).

## Reflow at 320px

No sideways scroll at 320 CSS px wide (WCAG 1.4.10): an iPhone SE, or a
phone with the text made larger.

Check: `targets.py` [reflow] (every view it walks at 320x640: the page
no wider than the screen).

## Label in name

A button's `aria-label` starts with the words it shows, so "tap Graph"
by voice control finds the button whose label is "Link graph… " only if
the label begins "Graph" (WCAG 2.5.3).

Every width: the header's pills, the rails, the reader's toolbar and the
list's day bars name themselves "Graph: the link graph", "Read day: Fri
25 Sep 2026 as one text block"; a toggle keeps its one name ("Sound") and
says its state with `aria-pressed`. A key hint shown only to a keyboard
(`.kbonly`) is not part of the label.

Check: `rules.py` [label] (the markup's labelled buttons; `LABEL_OK` leaves
out the classified pill, whose name the classified block sets) and
`axe.py` [axe] (axe's label-content-name-mismatch on the rendered screens,
the script's names included; the list's rows, the chats' rows and the
month's days are cards, named by their title or date, left by name in
`AXE_LEFT`).

## A segment says it is lit

A `.seg` row (a choice of one, as text, regex or meaning) says which
segment is lit in words as well as in colour: each button carries
`aria-pressed`, "true" on the lit one and "false" on the rest, from the
markup or template that makes it, so a screen reader never meets a bare
row before its first paint; `setSeg` presses the segment it lights. A row
of radios (`role="radiogroup"`, the templates' choice of one) says it with
`aria-checked` instead. The rows that do not yet are `SEG_LEFT` in
rules.py, each with why, and the list only shrinks.

Check: `rules.py` [segpressed] (every `.seg` row's buttons as written,
`SEG_LEFT` still naming bare rows, `setSeg`'s attribute) and `tests.js`
[segpressed] (the search mode's row: one pressed per value, the lit one).

## axe finds nothing

axe-core (WCAG 2.2 A and AA) finds no violation on the phone's six screens
and the desk's views: every field and select has a name, nothing hidden
from a reader takes focus (a shut menu is `inert`), every ARIA attribute is
one its role allows, with a valid value.

Check: `axe.py` [axe] (the phone's list, reader, editor, ⋯ sheet, filters
drawer and month at 390x844 with touch; the desk's list, reader, editor, a
new entry, the month, Tasks, Statistics, the chats, the help, the palette,
Reports and the graph at 1280x800; what is left is in `AXE_LEFT`, each
with why, and one no longer seen fails, so the list only shrinks).

## Uppercase only in Antonio

`text-transform:uppercase` is the display face's, the LCARS chrome's. The
sans and the mono are never shouted, and no tracked eyebrow sits above a
heading.

Check: `rules.py` [uppercase] (no uppercase rule that sets the sans or the
mono) and `targets.py` [uppercase] (every visible uppercase text on the
six screens is in Antonio, computed).

## Antonio in one casing

The display face is uppercase, as the brief has it: a pill, a chip, a
label, a section bar. "Select" and "Day" beside SAVE and FILTERS was two
casings (the analysis's finding 5). The captain's own words keep theirs
(an entry's title, a heading in its text, a file's or a crew member's
name), and a numeral or a date has none to shout; each such rule is named
with why in `rules.py`'s `CASE_OK`.

Check: `rules.py` [casing] (every rule that sets `--disp` uppercases it,
but `CASE_OK`'s) and `targets.py` [casing] (no visible text in Antonio
left in lowercase, computed, on the phone's six screens and the desk's
four).

## No entrance motion

Motion answers an action: a sheet rising when it is opened, a saved
chip's pulse, the transporter when an entry is deleted, the
Receptionist's bar folding to its chip and back when he taps it. No fade-up or
slide-in on a view, a row or a load. The one exception is the brief's: the
console's power-up on load (the header's strip, the section bars), once,
behind `prefers-reduced-motion: no-preference`.

Check: `rules.py` [motion] (the animated rules pinned at today's count, a
new one named here with its action; none on a row or a view).

## Buttons say what happens

A button says what it does: "Save", "Delete entry", "Send", never "OK",
"Submit", "Yes". The result keeps the name ("Saved"). An error says what
to do next, with no code and no apology.

Check: `rules.py` [verbs] (every `lcarsConfirm` and `lcarsPrompt` names its
button with `ok:`; no button reads OK, Submit, Yes or No). The reviewer
reads every new string.

## Toolbar tint by background

Safari 26 tints its bars from the page's background and any fixed element
at the very top, not `theme-color` (practitioners' reports; no Apple
source). The `html` and `body` background is the frame's black on
purpose, and so is `theme-color`, so both agree.

Check: `rules.py` [tint] (`html`/`body` painted black, `theme-color` black).
Not checked on an iPhone: Playwright's WebKit has no toolbar.

## The code view

An engineer's code on screen (docs/design/code-pairing.md): `--mono` at
`--fs-meta` on a phone, wrapped with a hanging indent, because a sideways scroll
loses a line's start; `--fs-body` unwrapped with a sideways scroll in the code
column alone on a desk (the desk reads at the body's size). Added and removed
are said by a word in the gutter (+ and -) as well as a tint, so colour is
never alone. Its colours are tokens over the palette, `--syn-kw`, `--syn-str`,
`--syn-com`, `--syn-num`, `--diff-add` and `--diff-del`, so a theme maps them.
Every line is text from outside: it passes `esc()`, and the colouriser's spans
are its only markup. A code line is about 20px tall and is no control: one
delegated tap on the pane picks a line, and everything after it (− and +, Ask
about this, Change this) is 44px. `.chlevels`' chosen-pill variant serves the
tabs too (`.codtabs .pill[aria-pressed="true"]`): the view's tabs say which
is showing, and `.pill` has no chosen state. `.codrow` is a list row of its own, not
`.chrow`: a path and its counts need a grid, and `.chrow` is an avatar's row.
`.codstrip` is the foot's line for what a send became: a toast would go, and
this one stays until the answer, a tap on it opening the thread.
`.codsugbox` is Suggest's box, the lines to edit: mono, `.chbox`'s 16px, unwrapped
with its own sideways scroll, because a wrapped line would read as two. `.codsugc` is
an engineer's suggested change in a bubble, ruled off above and below rather than
boxed (a bubble holds it already), its lines in `.codsugt` as text, and Approve and
Not this at 44px; the tap's answer stands where the buttons were.
The pair hold is a `.qctl` line on the seated row of Queue, its words saying why the
line is not moving and until when, and `.qcb` End hold, as the line's other controls
are: `disabled` and "ending…" until it lands.
`a.codref`, a `path:line` in an engineer's answer, is a link in running text,
sized by the bubble as `.eref` is, mono as code is. `.codstop` is the tour's band
over a file: where in the tour, the engineer's sentence, Previous stop and Next
stop at 44px; the sentence is their words and is set as text. `.codrev` is the band under
the tabs for Number One's review, its words and one 44px button, on the field and
in `--fs-meta`, because it says where the view stands and is no alert; the button
is two actions in turn, Read that and Back to the latest, so it says which, and is
no toggle.
`.codfollow` is the
head's one button for Follow, its words the state (Follow, Following, "Paused, 3
new"), and pressed by the tabs' chosen variant while it follows: not the toggle of
"Label in name", which keeps one name, because paused it does another thing (goes
to the latest) and the count is what a person must read to choose it. A hunk just landed
(`.codnew`) has a sky bar down its gutter, and says so in the sans `.codjust`
on its header row, because a bar alone would be colour alone; no motion, and it
stays until the next change.

Check: `targets.py` [targets] and `axe.py` on each of the view's steps,
`code_ui.py` (the sizes on a desk, inert markup, no page wider than the screen
at 393 and 320) and `tests.js` (`codPaint` inert in every language).

`.tplrow`, a row of a template's check sheet (template-writes.md 4):
a write to be made, not a choice (`.chopt`) or a pill: its tick
(`.tpltick`, a `.chk` checkbox given the 44px target), the entry's title
as a link-styled button (`.tplopen`: it opens the entry beside or over
the rows, and reads as the entry's name in the sans, as a list row's
title does, where a `.pill` would read as an action), its before and
after, and its outcome in place. `.tplpko`, an entry offered by Pick...,
is a `.chopt`'s job with two lines (the title, then its start and end as
facts), which `.chopt`'s one line does not hold.

## Named tells

The defaults a model slips in, by name, for the reviewer to look for; a
new one that slips in is added here. Not tells, because the brief owns
them: uppercase Antonio, the black field, the numbered section bars, the
elbows. Tells: a middle-dot meta string; a Unicode glyph as an icon; a
fade-up on a view; an icon in a tinted square; "→" on a button; a
tracked eyebrow over a heading; one component with three paddings; a
mono label; a hover-only action; a slug or an id where a name belongs;
a line round a rounded element (a ring, a stroke, a coloured stripe on a
rounded card: "No outlines on rounded elements"); a glow, round text or
a shape, or a ring round a field being typed in ("No glow").

Check: none of its own: the list is the reviewer's, and each tell a test
can see is a rule above with its check (middle dots outside the screens
`targets.py` walks are the reviewer's to read for).

## Every rule ships with its check

A rule here names the test or audit that fails when it is broken, on a
`Check:` line under its heading, the file and the rule's `[slug]`
(`rule:<slug>` in that file, `[slug]` on rules.py's lines). Where no check
can be written the line says `none` and why. A check that fails on today's
code for a rule a later slice fixes is written anyway and marked expected
to fail until that slice (`until=` in rules.py, `xfail(…)` in tests.js):
it passes the run, and fails as soon as it holds, so the slice removes the
mark. Beside it, what is wrong today is pinned (a count, or the list of
rules or buttons by name), and a change that adds to it fails at once:
the expected failure does not hide a new break until its slice lands. Rules without a check are the ones that leaked (the analysis of
0.321.0: Words, Hints by device, one primary action).

Check: `rules.py` [checked] (every heading here has a Check line, and each
file it names holds the slug).

## Keep

From the review, not to be changed by any slice: the colours and their
contrast (`--dim` on black is 7.2:1), the day bars, the desk sidebar's
elbow and numbered section bars, the coloured bar segments (Media &
files, Camera, Attach, Record), the reader and its Standby pane, the
empty search state, reduced motion, `:focus-visible` on buttons and rows, `aria-live`, the
safe areas, tabular numbers, 16px inputs, the immediate-feedback rule
(CLAUDE.md), and the chat lists' structure.

Check: `audit.py` [keep] (the colours' contrast, reduced motion,
`:focus-visible`, `aria-live`, the safe areas, 16px inputs, dvh).

## Way back

The captain may want today's look back, so the review's slices are
built to be reverted, one by one. There is no feature flag: two type
systems in one CSS is what slice 3 removes.

- **The pre-review look is main at `1fc2c5d2` (0.313.2).** Anything the
  review changed can be compared with, or restored from, that commit:
  `git show 1fc2c5d2:lcars-ui/index.html`.
- Each slice is its own commit titled `UI review slice N: ...` (slice 3
  two, one per pass), with nothing else in it, and the deploy
  fast-forwards, so each sits on main as it was built. Find them with
  `git log --oneline --grep='UI review slice' main`.
- To take one slice back: `git revert <its commit>` on an engineer's
  branch, a placeholder CHANGELOG entry (`## next patch`) saying which
  slice was reverted and why, then the usual deploy. Revert later slices
  first when they touch the same lines (slice 3's passes rewrite sizes
  slices 1 and 2 set): `git revert <slice 3b> <slice 3a> <slice 1>`
  undoes them newest first in one go. A conflict in `CHANGELOG.md` is
  resolved by keeping both entries; one in `index.html` means a later
  commit edited the same rule, and the slice's own diff
  (`git show <commit>`) says what the old line was.
- This file, slice 0, stays when slices are reverted: it is the rules,
  not the look. Edit its sections to say what was taken back.

Check: none: a way of working (one commit per slice, reverted newest
first), not a property of the page; `git log --grep` is how it is seen.
