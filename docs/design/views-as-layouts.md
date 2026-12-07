# Views as layouts of one journal pane

Status: decided and being built (Lt. Cdr. Data). Designed and reviewed on
19 Nov 2026; the captain ticked section 9's choices the same day, all as
recommended. Slices 1 (the one filter rule, an open view following the
journal) and 2 (the switch, Tasks in the pane) are built: section 11 says
how, and where each differs from the plan. The others are not, and the
note's stop after slice 2 holds: his phone for two days and the list's
perf against main before slice 3. The mockups are "Views as layouts:
mockups" in Reports: fourteen frames at 390 and 1280 px, the page itself
with each view moved into the pane by a script, on a made-up journal;
beside them one at 320 px and three of today's sheets.

**The captain's order.** Number One put decision 6 of the audit of the
console's code to him (Reports: "The console's code: the same thing built
several ways", section 7): "Views as layouts of one journal pane (List,
Board, Month, Planner, Map, Stars behind one switch)?", recommending "not
now". He asked what it meant, and was told:

> "Today the list, task board, calendar, planner, media gallery, map and
> star chart are separate screens, each with its own filters. The idea is
> one journal screen with a switch at the top (List | Board | Month |
> Planner | Gallery | Map); the same filters (kind, tag, search) apply to
> whichever layout is showing, and a saved view remembers its layout. Like
> Notion's database views. The cost: each view's own controls fit less
> well, and it is a big job."

His answer, whole: "ok, yes."

## 0. In short

- **What he gets.** The list's column becomes the journal pane. A switch
  at its top (List, Tasks, Month, Planner, Media) draws the pane five
  ways. The search box and the filters stay where they are and narrow
  whichever layout shows. A view no longer covers the page: Tasks stays
  beside the entry being read, and on a phone the entry covers the layout
  and Back returns to it where it was.
- **Which reading.** (b): the five views that already read the page's
  filters. Graph, Stars and Course stay screens of their own. It is built
  in (c)'s order: the shared rule first, then the switch.
- **What is shared.** One filter rule, read by all five, and for each
  layout a short list of what it does not read: Month and the Planner
  leave out the Written dates and the sort, Tasks and Media the state,
  "new", the sort and search by meaning. The filters column says so: a
  filter the layout does not read is unlit and says why.
- **What a layout keeps.** Its drawing, its own controls (Tasks' Open,
  Done, All; Month's four scales; the Planner's zooms and its sheet;
  Media's file types) and its keys. The pane takes over what each sheet
  built again for itself: the frame, a search box, the kind and period
  rows, "In view / Whole journal".
- **Saved views.** A saved view keeps its layout, inside the string it
  already stores. No new entry, no schema change, no migration; an older
  page still open on another device loses nothing.
- **Urls, keys and orders stay.** `./tasks`, `./calendar/...`,
  `./plan/...`, `./media`; t, M, b, i; "computer, tasks". Each turns the
  pane where it opened a sheet.
- **It does not shorten the file.** About 200 lines go and 430 or more
  come. What it buys is not length (section 5).
- **It fixes one thing on the way.** A calendar, planner or board left
  open is not drawn again when rows arrive (ARCHITECTURE.md says so of
  the board and the calendar; the planner and Media are the same in the
  code). A layout that stays on screen must be, and slice 1 does it.
- **The work.** Seven slices, each a deploy, about four and a half
  hours of my minutes with the suites beside them, and a stop after the
  second (Tasks in the pane) for his phone and the perf numbers. The
  second is the large one: it splits `closeOv` and `refresh`. An eighth,
  his choice, keeps Month and the Planner beside the entry on a desk.
- **Reviewed.** After its first deploy an independent reader, told to
  refute it, held 66 of its claims against the code: 35 stood. What
  stood of its findings is folded in, and section 10 says what changed.
- **Not checked.** For the design, nothing was run but the mockups, which
  move the real views by script: pictures, not a build. No iPhone.
  Section 11 says what was built and run, slice by slice.

## 1. Today, from the code

`lcars-ui/index.html` at main 286ab04f; a number is a line.

| View | Its door | What it draws | Reads the page's filters by | Leaves out, on purpose | Its own controls | Its keys |
|---|---|---|---|---|---|---|
| The list | the page | entries | `makeRowFilter(false)` 14116 | nothing | Select, the rail, pins, swipe, day bars | j k, g g, G, [ ], { }, x |
| Tasks | a sheet, `openTasks` 22848 | task lines read out of the entries' text (`taskIndex` 22690), by marker, 250 at most | `taskNarrow` 22749: kinds, tags, the Written dates, on this day, the crew switch | the search (its own box, against the line), state, new, sort; "Whole journal" turns the filters off | Open, Done, All; a search box; kind chips and a period row that set the page's own filters; the tick | none |
| Month (the calendar) | a sheet, `calOpen` 26339 | entries by the day written (year, month, week); the day's schedule | `makeRowFilter(true)` in `calIndex` 25036 | the Written dates (the grid is the dates, and a day clicked sets them: `monthGo` 25123); sort | Year, Month, Week, Day; the period's arrows; drags that redate (desk); the agenda (phone) | ← →, y m w d, while it is up |
| Planner | a sheet, `openPlanner` 26933 | entries with a start and an end a day apart, a band per kind; the plan kind's Start with no End, a milestone | `makeRowFilter(true)` in `planBlocks` 26568 | the Written dates, sort; never the crew's kinds or a deleted entry | five zooms; the period; kinds turned off, kept on the device; Short ones too; a block's sheet; + Plan | 1 to 5, [ ], t, n, ← →, Shift, Enter, Delete |
| Media | a sheet, `openMediaView` 23142 | attachments (`GET /media`, read at each opening), by month | `taskNarrow` | as Tasks; its box searches the file's name and its entry's label (the heading, else the start of its text) | All, Photos, Video, Audio, Files; kind chips and a period row; Show 60 more | none |
| Graph | a sheet, `openGraph` 38560 | page names and their links, from every live row (`graphBuild` 37932) | nothing | every filter | find a page, depth | its canvas's |
| Stars | a sheet, `openStars` 41086 | every embedded entry, placed by meaning | nothing | every filter | a search by meaning, a year, 2D and 3D, Time, Age | W A S D Q E, T, space, `,` `.`, [ ], F 0 2 3 |
| Course | the whole screen | one trip entry, edited on a map | nothing | every filter | the map, the sheet, the navigator | its own |

Three things in the description he said yes to are not quite as the code
has them, and the design stands on the difference:

1. **The views do not each have filters of their own.** Four of them
   read the page's, through two functions. What differs is a short list
   of exceptions, each written down with its reason. What is built twice
   is the second function and the boards' own copies of the kind and
   period rows.
2. **They are sheets over the list, not screens.** The url already reads
   `./tasks?k=work_log`: the page's filters are "the same query string on
   any of them" (13113). A layout in the pane keeps those urls.
3. **There is no map of the journal's rows to move.** A place is words in
   an entry's text ("Old Bridge (45.1234, 5.5678 ±12 m)", `dmPlaces`
   15231); the Day view and a trip draw the places of their own days, and
   Course edits one trip.

And two of the five do not draw the rows another way. Tasks draws lines
out of the rows' text, Media their attachments. That is why they search
differently, and why the switch says Tasks and Media and not Board and
Gallery (choice 2).

## 2. What Notion, Airtable and Obsidian's Bases do

Read on 19 Nov 2026 from each product's own documentation: 85 pages
saved as text. Every quotation here was found in its saved page.

| | A view owns | What its views share | What a layout needs |
|---|---|---|---|
| Notion | "Each database view has its own settings": Layout, Property visibility, Filter, Sort, Group, Sub-group | the pages and their properties. "Settings applied to one database view won’t be applied across all other database views automatically." | a calendar: "your database must contain a Date property"; a board "groups your items by property" |
| Airtable | "a particular way to look at and organize the underlying data in a table"; its filters, sorts and groups are its configuration, copied from another view when asked ("Copy another view's configuration") | the table's records and fields | "If you have at least one date field in your table, you can create a calendar view"; a kanban's records "can only be grouped by one field at a time" |
| Obsidian Bases | "each view can have a unique configuration to display, sort, and filter files" | filters at two levels: the base's "apply to all views in the base", the view's "only to a specific view", and "they will be concatenated with an `AND`" | "A Kanban view requires a property to group results by"; a map, coordinates |

**The closest match is not a view at all.** An Airtable interface page
is one page over a table, with one filter set on the page, and it "can
offer more than 1 visualization of the same records": "people viewing
the page switch between them from the visualization switcher at the top
of the page". That is the pane and its switch. The same page names what
a switch costs: "If people viewing your page are likely to miss the
visualization switcher, consider a dashboard page instead, where every
visualization is visible at once."

None of the three says in words what a change of layout keeps. Notion
and Bases let a view's layout be changed; Airtable's pages describe no
way to change a view's type once it is made.

What LCARS takes from them:

- **The layout is one setting of a view, beside its filter.** Notion lists
  Layout first among a view's settings. So the switch changes how the
  rows he is looking at are drawn and leaves the filters alone, and a
  saved view is the named thing that holds both. That is the sentence he
  approved.
- **LCARS's filters are the base's kind, as in Bases.** One set, on the
  page, over every layout. Notion's and Airtable's views have no such
  layer between them: each carries its own. (Notion has one on a
  dashboard: "Global filters let you apply a filter across multiple
  widgets in a dashboard at once".) LCARS keeps its one set.
- **Every layout binds to a field, and says what it cannot draw.** The
  five have their bindings in code already: Month the day written, the
  Planner a start and an end, Tasks a marker at a line's head, Media an
  attachment. Bases' kanban puts a file without the property in a column
  of its own ("Files without a value for the selected property appear in
  the **None** column"); LCARS leaves such a row off the layout, and the
  layout's own line says how much is on it ("24 lines in 14 entries").
- **A record opened beside the view.** Notion opens a page from a table,
  a board, a list or a timeline in a side peek: "The rest of the database
  view continues to be interactive on the left." That is the desk's
  target in 4.5.
- **The search follows what is shown.** Bases' search looks "for items
  using their displayed properties". 4.3 does the same for Tasks and
  Media.

What it does not take: per-view columns, grouping and sub-groups,
formulas. Those belong to a table with a schema; the journal has kinds,
tags and text.

## 3. The readings, and which to build

- **(a) Every view behind the switch**: List, Tasks, Month, Planner,
  Media, Map, Graph, Stars.
- **(b) The five that already share the rows and the filters.** Graph,
  Stars and Course stay screens, and no map of the rows is built.
- **(c) The smaller step**: one filter rule, and saved views that
  remember a view; the sheets unchanged.

**I recommend (b), built in (c)'s order.**

- **Why (b).** The five read one filter state today and each has a phone
  form already. Moving them changes where they are drawn, not what they
  compute, so each move can be held by the tests the view has.
- **Why not (a).** Graph and Stars read no filter and do not draw rows:
  page names, and every star whatever is filtered (a chart that
  reshuffled would be "a new map to learn every day", its own comment
  says). They are tuned canvases: eight of the 27 perf scenarios are the
  chart's and the course's, and the chart binds W A S D Q E and ten more
  keys. A map of the rows does not exist. And eight segments do not fit
  a 320 px phone at 44 px each; five do.
- **Why not (c) alone.** It is slices 1 and 3 of (b), and worth having.
  But a saved view cannot remember a sheet he cannot save from: on a
  phone the sheet covers "Save this view". And he said yes to the switch.

What (a)'s three can become later, each an order of its own once the pane
is there: the chart lighting the stars the filters leave (it lights one
year already); a Map layout that reads the places in the rows' text (new
work: every body read, Leaflet loaded, tiles from outside; it would read
every filter, and a row with no place in it would not be on it); the
graph narrowed to what the filters leave. None of them needs the switch first.

## 4. The design

### 4.1 Words

- **The journal pane**: the column that holds the search bar and the list
  today (`#listpane`); on a phone, the screen under the header.
- **A layout**: one way the pane draws what the filters leave. Five:
  List, Tasks, Month, Planner, Media.
- **The switch**: one segmented control, the first row of the pane's
  head, a segment a layout. The class that is there (`.seg`), the lit
  one `--orange`; a group of buttons, the lit one pressed, and the
  layout under it a region with its name.
- **A screen**: a view that is not a layout and keeps its own page:
  Graph, Stars, Course, the Day view, Statistics, Readings, Reports, the
  chats.
- **A saved view**: a name on the filters and a layout.

A phone at 390 px, Tasks showing:

```
┌──────────────────────────────────────┐
│ LCARS 11:38  [TODAY][VOICE][CHATS] ⋯ │
├▌─────────────────────────────────────┤
│▌[LIST |TASKS|MONTH|PLANNER|MEDIA]    │
│▌[Search the task lines ][FILTERS 1]  │
│▌[OPEN 24|DONE 9|ALL 33]              │
│▌ 24 lines in 14 entries              │
│▌▌NOW ──────────────────────────── 1  │
│▌  ○ run the migration on staging     │
│▌    Work log   2 days ago            │
│▌▌DOING ────────────────────────── 1  │
│▌  ○ review the invoice template      │
│╰──────────────────────── [+ NEW]     │
└──────────────────────────────────────┘
```

A desk at 1280 px, Tasks beside the entry one of its lines is in:

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ LCARS  11:38          [GRAPH|STARS|COURSE|DECK] [NEW] [VOICE] [CHATS] ⋯      │
├────────────┬────────────────────────────────────┬────────────────────────────┤
│ FILTERS    │ [LIST|TASKS|MONTH|PLANNER|MEDIA]   │ Release checklist          │
│ Activity   │ [Search the task lines          ]  │ Work log   Tue 10:30       │
│ Views      │ text regex  case  words  not       │                            │
│ Kind       │ [OPEN 24|DONE 9|ALL 33]            │ • TODO write the changelog │
│ Tags       │ 24 lines in 14 entries             │ • TODO tag the build       │
│ State   ░░ │ ▌NOW ─────────────────────────── 1 │ • DONE fix the login       │
│ Written    │   ○ run the migration on staging   │ • NOW  run the migration   │
│ Sort    ░░ │ ▌DOING ───────────────────────── 1 │                            │
│            │   ○ review the invoice template    │ [DICTATE]     [VIDEO] ⋯    │
└────────────┴────────────────────────────────────┴────────────────────────────┘
░░ a filter this layout does not read: unlit, and it says why
```

The classes are the page's own: `.seg` for the switch and each layout's
segment, `#searchbar .srow` for the search row, `.hint.facts` for a
layout's line of facts, `.shead` and `.tkrow` for Tasks, `.lbl` for the
column's bars, `#lfoot` and `#lnew` for the phone's foot. Nothing new is
drawn; what is new is where it sits.

### 4.2 The layouts' table

Usage code, written before any implementation; the names are proposals
(`layout` is taken: it is the columns' fold state).

```js
const LAYS = {
  list:  { say: "List",    route: null },
  tasks: { say: "Tasks",   route: "tasks",    skips: ["state", "done", "fresh", "sort", "scope", "meaning"],
           own: ["open", "done", "all"] },
  month: { say: "Month",   route: "calendar", skips: ["since", "until", "sort"], wide: true,
           own: ["year", "month", "week", "day"] },
  plan:  { say: "Planner", route: "plan",     skips: ["since", "until", "sort"], wide: true,
           own: ["week", "month", "quarter", "year", "five"] },
  media: { say: "Media",   route: "media",    skips: ["state", "done", "fresh", "sort", "scope", "meaning"], wide: true,
           own: ["all", "image", "video", "audio", "file"] },
};
showAs("tasks");                          // t, the segment, "computer, tasks" and ./tasks all call this
const keep = rowFilter(LAYS[now].skips);  // makeRowFilter(skipDates) and taskNarrow's test, as one
```

The pane owns the switch, the search row, the room (the column, or the
reader's too), the filters' reading and the url. A layout gives it six
things: its paint, what to stop when it leaves (the lines `closeOv` runs
for the calendar and the planner today), its keys, its one setting to and
from a string, its counts for the Kind chips, and whether it wants the
reader's room.

It is a table of five rows that exist, not an engine. Nothing is
generated from it but the switch and the filter rule; each layout keeps
its drawing function whole. No field is a flag for one caller: `skips`
and `wide` name effects, and two rows set each.

### 4.3 The filters: what applies, what a layout overrides

One filter state, the page's, as today. The switch changes none of it.

| Filter | List | Tasks | Month | Planner | Media |
|---|---|---|---|---|---|
| The search box searches | the entries (Search in: title, text, every field) | the task line | the entries | the entries | the file's name and its entry's label (its heading, else the start of its text) |
| Regex, Match case, Whole words, Not matching | yes | **new**: today its own box reads words, a quoted phrase and `/regex/`, case ignored | yes | yes | **new**, as Tasks |
| By meaning; Search in | yes | no: they are the entries' | yes | yes | no |
| Kind | yes | yes | yes | yes, and its own kinds turned off | yes |
| Tags | yes | yes | yes | yes | yes |
| Written, since and until | yes | yes | **no**: the grid is the dates. (Today a day clicked writes them: 4.4) | **no**: its axis is the planned dates | yes: the entry's dates; the months it is grouped by are the files' own |
| On this day | yes | yes | yes | yes | yes |
| State: live or deleted | yes | **no**: a deleted entry holds no task to do | yes | yes, though it never draws a deleted entry: "deleted only" empties it | **no** |
| State: open or done | yes | **no**: Open, Done, All is its own, read from the lines | yes | yes | **no** |
| New since the last visit | yes | **no** | yes | yes | **no** |
| The crew's entries shown | yes | yes | yes | never the crew's kinds: a plan is his | yes |
| Sort | yes | **no**: open oldest first, done newest first | **no**: time is the axis | **no** | **no**: newest first, by month |

Every "no" is today's, with today's reason. One row is new and says so:
the match options on Tasks' and Media's own text. The rules that are new:

1. **The one search box searches what the layout draws**, and its
   placeholder says so: "Search the journal", "Search the task lines",
   "Search the files". The boards' own boxes go. The reason they had one
   stands: an entry that mentions a word says nothing about the task
   inside it, so Tasks never narrows by the entry's text. Two things
   follow, and choice 5 carries both. The match options come to act on
   the line and the file, where the boards' boxes ignore them: with Not
   matching on, Tasks shows the lines that do not match. And the words
   stay the page's: while Tasks shows, the rows the List, the Day view,
   Statistics, j and k read (`st.view`) are still narrowed by the
   entries' text, so the List he returns to is narrowed by the same
   words. By meaning stays the entries': with it on, Tasks and Media
   read the words as text.
2. **A filter the layout does not read stays set and is unlit**: its bar
   grey, its controls dim, one line under the bar ("Month does not read
   this: its grid is the dates"). Not hidden: switching back to the List
   finds it as he left it. The count on Filters counts what the layout
   reads, as `calFilterCount` (13956) does for the calendar today, and
   the drawer's button says what the layout shows ("Show 24"). Clear
   clears all of them, with Undo, as today.
3. **The Kind chips carry the layout's counts** when it is not the List:
   tasks, files, blocks in each kind. A kind with none is dim.
4. **"In view / Whole journal" goes** from Tasks and Media. The pane is
   the view. The whole journal is Clear, which the toast undoes.
5. **The boards' own kind chips and period rows go.** They set the page's
   filters from inside the sheet because the sheet covered the page's.
   The column stands beside the pane now, and on a phone they are the
   drawer's, one tap on Filters.
6. **The Planner keeps its kinds turned off** (choice 7): the only "all
   but these" the page has, its approved design, kept on the device.
7. **Statistics is a screen and keeps its "In view / Whole journal"**: it
   is a report on the rows, not a drawing of them. It reads the same rule.

### 4.4 Each layout: its own controls and keys, and where they sit

Under the switch and the search row comes the layout's own row, then the
layout.

- **List.** As today, whole: the count and Select, the pins, the day
  bars, the rail, swipes, pull to sync. Select, the pins and the rail
  are the List's alone.
- **Tasks.** Its row: Open, Done, All with their counts. Then its line
  of facts, the bars by marker, the rows, the tick with its Undo and its
  Retry. A paint for rows that arrive keeps its place; only a change of
  filter or segment goes to the top (today every paint does, 22950).
  Gone: the heading, Close, "In view / Whole journal", its search box,
  its kind chips and period row, and the phone's fold, which had four
  rows to fold and now has one. The 250-row cap stays and still names
  the end it keeps. No keys of its own.
- **Month.** Its rows: the period between its arrows, then Year, Month,
  Week, Day and "This month", as in its sheet. Then the grid, and on a
  phone the agenda. Drags, the phone's taps, "plan an hour": unchanged.
  A day clicked on a desk opens the Day view over the pane, from the
  rows Month shows for that day. Today that click also sets the Written
  dates, and the sort when the list is not in date order, so that the Day
  view finds the day in the list's rows (`monthGo` 25123). In the pane it
  writes neither, or Month would change filters it does not read. "In
  the list" is the one door that narrows the List to the day, and it
  turns the pane to the List. Keys: ← → and y m w d, as today, behind
  one guard that is new: not while a field has the caret. The arrows
  have none today (68541), because the sheet covers the search box; in
  the pane the search box is live beside the grid.
- **Planner.** Its rows: the period, the zooms and Today, its kind chips
  and "Short ones too". Then the chart, the Ahead list on a phone, its
  sheet (a bottom sheet on a phone, the 360 px panel on a desk). "+ Plan"
  is the layout's one primary action: on a phone it takes New's place in
  the foot while the Planner shows. Keys: 1 to 5, [ ], t, n, ← →, Shift,
  Enter, Delete, as today.
- **Media.** Its row: All, Photos, Video, Audio, Files with their counts.
  Then its line of facts and the tiles by month, "Show 60 more". Its
  list is read each time the pane turns to it, as at each opening today
  (an upload or a remove elsewhere has to show, and an attachment moves
  no row), the last list drawn meanwhile; and after an upload or a
  remove made on this page. It is rewritten only when it changed, so a
  video that is playing goes on.

A layout's keys are taken first while it shows and no entry is open,
exactly as its sheet takes them today. With an entry open the page's keys
mean what they always do: m is the microphone, w continues the entry, 1
and 2 fold the columns.

What that costs, now that a layout can stay up all day: while Month
shows and no entry is open, m is its Month scale and not the microphone,
and d its Day scale and not the Day view. While the Planner shows, 1 and
2 are zooms and not the columns' folds, n plans a block and is not New,
and t is its Today, so t does not reach Tasks from there. Each is its
sheet's rule today. The microphone is the one that is not lost: by choice
11 m stays the microphone in every layout, and Month's own scale is
reached by its segment and its order ("the month").

### 4.5 The desk

- **List and Tasks keep the column** (`--listw`), with the reader or its
  Standby beside. Tasks beside the entry its line is in is the gain: tick
  a line, read the entry, tick the next, the board never leaving.
- **Month, Planner and Media take the reader's room while no entry is
  open.** The switch keeps its place and its width, so a segment never
  moves under the pointer; the search row goes beside it.
- **An entry opened from Media** puts Media in the column: its grid fits
  any width already.
- **An entry opened from Month or the Planner** folds the pane to its
  rail, which names the layout ("» Month"), and the reader takes the
  room. Closing the entry, Escape or a click on the rail brings the
  layout back where it was. That is no worse than today, where the sheet
  closes, and it reuses the fold the columns have (keys 1 and 2).
- **Later, his choice 4 (slice 8): Month and the Planner beside the
  entry**, in the column, in the forms a phone has (the dots and the
  agenda; the chart fitted to the width). The mockup's last frame shows
  it. It costs making those forms follow the pane's width where they
  follow the screen's now.
- **Under 1150 px of window** a layout that takes the reader's room also
  folds the filters column to its rail for as long as it shows, so the
  picture is never narrower than its 900 px sheet is today. A click on
  the rail brings the column back; so does key 1, but not in the
  Planner, where 1 is its Week.

### 4.6 The phone, at 390 px

- **The switch is the first row under the header**, five segments, 44 px
  tall, the whole width: one tap to each layout. At 320 px the page is
  still 320 wide and a segment 57 by 44 px (measured in the mockup);
  "PLANNER" fills it and takes the caption size there.
- **The search row is the second**, unchanged: the box, Match, Filters
  with its count. The filters are the drawer, as today. (Since
  main-page-content-first a phone upright has one row for both: the
  switch as a pill naming what shows, the box and Filters, with Match's
  options in the drawer and the count row not drawn at rest; ui-rules.md,
  "The pane's layouts".)
- **The layout's own row is the third.** Tasks' and Media's is one row;
  Month's are two and the Planner's three, as in their sheets today.
- **What it costs and what it gains**, measured in the mockups: the
  height in px that each layout's scrolling part has, in its sheet today
  and in the pane.

  | | 390 x 844, today | in the pane | 320 x 640, today | in the pane |
  |---|---|---|---|---|
  | List | 607 | 555 | 403 | 351 |
  | Tasks | 527 | 518 | 348 | 314 |
  | Month | 429 | 443 | 333 | 189 |
  | Planner | 407 | 380 | 100 | 29 |
  | Media | 386 | 518 | 163 | 314 |

  On a phone of today's size the pane is even for Tasks, Month and the
  Planner, better for Media (two rows of controls where its sheet has
  four) and 52 px, most of a row, worse for the List. On the smallest
  phone Month and the Planner lose: their own rows stand still over a
  short screen.
- **So a layout with more than one row of its own lets them scroll away
  with it on a phone**, where they stand still in its sheet today. The
  switch and the search row stay. That is part of Month's and the
  Planner's slices.
- **Back** from a layout is the list. An entry opened from a layout
  covers it, its ‹ says where it goes ("‹ Tasks", "‹ Month": `ED_FROM`
  14478 has Tasks today), and Back returns there. For Month, the Planner
  and Media that way back is new work: `edBack` (14511) knows the day,
  Tasks and the questions.
- **The foot** keeps New. In the Planner it is "+ Plan".
- **The header's own buttons** for Month, Tasks and Media go: the switch
  is the one control for that choice (ui-rules.md, "One control per
  choice"). The header's four are his own pick, kept on the device
  (`lcars.quick`, 14722): one of these three among them is dropped, and
  the page says so once, the first time.
- **On its side** a phone has 390 px of height and the two rows take 100
  of them; the layout scrolls under them, as the list does.
- The other place for the switch is the foot's bar, at the thumb (choice
  3; the mockups have one frame of it). It saves the row and costs New
  its label and "Planner" its last three letters, and the desk has no
  foot to match.

Not checked on an iPhone: the foot, the safe areas, Back by the edge
swipe.

### 4.7 Keys, Escape and Back

- **t, M, b, i** turn the pane to Tasks, Month, the Planner, Media. Every
  letter of the alphabet is bound in both cases already; no new key is
  needed and none is taken.
- **The same key again returns to the List** (choice 9), as x, m and a
  toggle today. In the Planner t is its own "today", so b is the way
  back there.
- **Escape** steps back as it does now (a dialog, the drawer, a field,
  the entry) and then, with a layout showing and nothing else to leave,
  returns to the List. M then Escape is the list again, as it is today.
  The Planner's sheet has a rung of its own ahead of the overlay's today
  (68555); it moves below it, or Escape would close the sheet under a
  picker that is open over the Planner.
- **Back.** A layout is one step over the list, whichever layouts were
  visited on the way; one layout to another replaces the step. An entry
  opened from a layout is one step over it. Both are new rules in
  `pushes()` (13239), beside the chats' and the planner's sheet's: today
  each view is a kind of page of its own, so Tasks to Month to the
  Planner pushes three steps.
- **The urls do not change**: `./tasks`, `./calendar/<scale>/<day>`,
  `./plan/<zoom>/<start>`, `./media`, the filters in the query, `e=<id>`
  for the entry open beside. The url is the layout's while nothing is
  over it. A screen opened over a layout (Statistics, the chats) takes
  `st.route` as it does today, and `closeOv` clears it when any dialog
  closes, a picker's included (14616). So the pane keeps its own layout
  beside `st.route`, one new piece of state, and closing a screen gives
  the url back to the layout.
- **`closeOv` is split.** Today it is the one tidy-up for whatever was
  open, called from about a hundred places: it stops the calendar's keys
  and its repaint (`monthAt`, `monthStep`, `calRepaint`, `calGo`,
  14599-14602), ends its drags and its naming (14603-14606), runs the
  planner's leave (14612-14613) and clears the route. With a layout under the overlay,
  every dialog that closed would take the layout's keys and repaint with
  it. So those lines become each layout's own leaving, run only when the
  pane turns away from it, and `closeOv` keeps the overlay's. The
  callers that mean "leave the view" (`monthGo`, a row's click in Tasks
  and Media, `lcarsDeckView` 34518) are sorted one by one. It is the
  largest single change in slice 2.
- **A layout is a region, not a dialog.** The overlay is `role="dialog"
  aria-modal="true"` and gives the focus back to where it was opened
  from (6606, 14630). A layout has no trap and nothing to give back: the
  focus goes to its first control when a key or an order turns the pane
  to it, and stays where it is on a click.

### 4.8 Voice orders and the palette

Every control has its order; the ones that exist keep their words and
call the same function the segment calls.

| Control | Order | Today |
|---|---|---|
| List | "show it as a list" (the list, list view, as a list) | new |
| Tasks | "tasks" (the task board, show tasks, open tasks); "show it as a board" (as a board, board view, as tasks) | the first is there |
| Month | "the month" (month view, calendar); "show it as a month" (as a calendar) | the first is there |
| Planner | "the planner" (plan ahead, my plans); "show it as a planner" (as a timeline) | the first is there |
| Media | "media" (the gallery, show photos); "show it as a gallery" (as a gallery, gallery view) | the first is there |
| Tasks' segment | "open tasks only", "done tasks" (finished tasks), "all the tasks" | new: the segment has no order today |
| Media's segment | "photos only", "videos only", "recordings only", "files only", "all the media" | new: none today |
| Month's scales, the Planner's zooms and period | "the year", "the week", "the hours"; "planner by quarter", "planner next" ... | there |
| A saved view | "view {name}"; "save this view" | there; both now carry the layout |

"Month view", "week view" and "day view" are orders already and keep
their meaning. Each new phrase is checked with `vMatch` against "view
{*}" and "show {*}"-like orders before it is added; the longest phrase
wins. The palette keeps its rows ("view · tasks", "view · the calendar")
and gains "view · the list". The receptionist's `go_to` (`FDOOR_VIEWS`
66725) runs these orders by name, so it follows them; its `journal` is
the order "close" today and must come to mean the List (slice 2).

### 4.9 Saved views

- **Where it is kept: as today.** One journal entry of kind `settings`
  titled `views`, `{"v":1,"views":[{"name","qs"}],"pins":[...]}`
  (33262), on every device.
- **What a saved view stores.** Its name, and in `qs` the filters, as
  now, with the layout and the layout's one setting added as two
  parameters: `k=work_log&lay=tasks&lv=open`, `lay=month&lv=week`,
  `tag=walks&lay=media&lv=image`. No `lay` is the List. (`l` is taken:
  the code view's url reads it as a line, 65120.)
- **Why inside `qs`.** An older page (a phone's home-screen app that has
  not reloaded) rewrites the entry from what it parsed, and it parses
  only `name` and `qs` (`viewsParse` 33320). A new key beside them would
  be dropped by that page's next save or pin. Inside the string it is
  carried untouched; that page applies the filters to the list and never
  lights the chip.
- **Two builders.** A view's string is the url's query with `lay` and
  `lv` added. `stateQS` (13078) also feeds the url and the filters kept
  for the next visit, which must not carry them, so the view's string is
  built beside it; the lit chip and "this is already saved" compare that
  string (33508, 33531).
- **Never a date.** Month's setting is the scale, the Planner's the zoom:
  "This week" opens on today's week whenever it is tapped.
- **The Planner's kinds turned off** stay on the device (choice 7).
- **Saving** is "Save this view", V, "save this view", from any layout;
  the question's line says what is being saved ("as Tasks, Open").
- **Applying** sets the filters and turns the pane. The chip is lit when
  both stand on it, and carries its layout's icon before its name.
- **The address bar never shows `lay`.** The path names the layout; a
  pasted `?lay=tasks` on the list's path is read and rewritten to it.
- Twelve views stay the cap.

### 4.10 The deck and the receptionist

- The deck frames the console and asks for a view by name
  (`lcarsDeckView`, `DECK_VIEWS` 34498: tasks, media, month, today,
  stats, readings, graph, stars and the rest). Those names keep working:
  they call the same openers, which now turn the pane in the frame. The
  frame is as wide as the deck's sheet makes it, and the pane answers to
  that width like any window.
- Nothing pushes history in the frame, as today. `deck.html`, its orders
  (`DVCMDS`) and `deckboot.js` do not change.
- Later, an order of its own: a PADD that holds a saved view ("the open
  work tasks" on the ready room's wall), one more name for
  `lcarsDeckView`.

## 5. What goes, what merges, what it does not shorten

Counted by reading the code, not by building it: expect less to go and
more to come.

**Goes (about 200 lines):**

- The shared part of the two boards, the audit's "board function": the
  frame, "In view / Whole journal", the search box, the kind chips
  (`boardKindChips` 22807), the period row (`rangePresets` 22837) and
  their handlers. About 50 lines inside each board's opener (53 and 48
  by the review's count) and about 30 of their helpers. The matcher
  stays, pointed at the page's box, and `boardKindChips`' counting moves
  to the column's chips (rule 3). The audit's sceptic put a shared
  function for the two at 80 to 150 lines saved; the pane takes that by
  deletion, with no function to keep.
- The phone's fold of Tasks' filters (`#tkfold`, `taskFilters`, its
  order, its CSS): about 40.
- The frames of the four sheets (headings, Close, their wiring): about 20.
- The doors the switch replaces: four More tiles, three header stand-ins,
  three buttons in the filters column: about 20.
- About thirty lines of the tests hold these pieces (27 in `tests.js`, 5
  in `keyboard.py`, 1 in `rules.py`) and go or move with them.

**Merges:**

- `taskNarrow`'s test into `makeRowFilter`: two row tests where the
  audit counted three. The heat map keeps its own (kinds and tags only),
  and the words Statistics shows for a scope stay.
- Every filter gets a name in one table. `CONTROLS` (13058) holds eight;
  kinds, tags, on this day, the mode and the three match boxes join it by
  name, so a layout's `skips` can say them.
- `calFilterCount` (13956) does not go: the Day view uses it too (14968,
  15123), and it counts the search where `activeFilters` (13948) does
  not. The count by a layout's skips is written beside the two.

**Comes (430 lines or more):** the switch and its CSS at both widths;
the pane's `showAs` and what a layout stops on leaving; the table; the
unlit filters; the Kind chips' counts; the keys' and Back's rules; the
reader's room and the rail; the saved view's layout; a dozen spoken
orders. And what the review added to the list: `closeOv`'s split, the
pane's layout beside `st.route`, the way back to Month, the Planner and
Media, the list's drawing put off while it does not show (section 6),
the view's own string.

**So the file grows by 230 lines or more.** What it buys: one filter
rule in place of two, a view that stays while an entry is read, saved
views with a layout, an open view that follows the journal, the K and Y
pickers over any layout (a sheet could not open them: there is one
overlay), and a sixth layout as one row and one drawing function.

**It does not shorten:** the drawing and the gestures. The calendar
(1,569 lines), the planner (1,742), Tasks' rows and tick, Media's tiles;
the list (636) with its rail (222), select (352), bulk changes (345) and
swipes (185). Graph (689), Stars (2,642) and Course (3,876) are not
touched.

**It does not do** the audit's facet table (kinds and tags as ten pairs
of functions, about 155 duplicate lines), but it meets it: rule 3's
counts are one more thing written for kinds alone unless the two facets
are one table first. If that compression has landed before slice 2, tags
get the layout's counts for nothing; if not, kinds only.

## 6. Perf

The budget is 60 fps at p99 on a 4,000-row journal, 27 scenarios, and
the cold load within 1.3 times.

- **The list must pay nothing per frame, and that takes more than one
  test.** The scenarios that run on it (scroll, scroll-up, rail, search,
  open, morph, type, and two at a desk) run with the List showing, one
  more row above it. But `refresh` (14143), called from 111 places, is
  the list's painter as well as the filters' reader: it reads the list's
  scroll (14169), empties it (14223), draws its window again
  (14243-14249) and queues the fill, the rail and the follow. So it is
  split in two. The rows the filters leave (`st.view`) are built at
  every call, as today: the Day view, Statistics, j and k read them from
  68 places whatever the pane shows. The list's own drawing waits,
  marked, while another layout shows, and runs once when the List shows
  again. Done so, it is less work than today, where the list repaints
  behind a sheet at every chip (22980).
- **The list is not hidden with `display:none`.** A scroller that is not
  laid out reads a scroll of 0 and a height of 0: his place would be
  lost, the spacer over the window would show as a blank, `fillList`
  would stop (15950), and the list's and the rail's observers would read
  no height (16294-16300). Either it stays laid out and unpainted under
  the layout, its scroll kept, or its scroll and its window are saved on
  leaving and put back on return. Slice 2 tries both and keeps the one
  that holds "a repaint for new rows never moves him".
- **The cold load pays nothing.** No new request, no code that runs
  before a layout is asked for. A deep link to a layout draws when the
  rows are in, as today.
- **Tasks** scans the bodies once (its index is kept against the
  journal's signature, as now), then filters the index at each keystroke.
- **Month** makes one pass over the rows and one grid at each keystroke.
- **The Planner** packs its blocks again at each filter change. What
  that costs at each keystroke is not measured: its 57 ms was the layout
  of 2,000 blocks, which its folds now bound ("planner"). So a search
  typed over it is debounced, as the list's is, and gets its scenario.
- **Media** asks `GET /media` each time the pane turns to it, as at each
  opening today: a few hundred bytes a file, and the last list is drawn
  meanwhile.
- **One layout's DOM at a time**, as the one overlay holds one sheet.
- **A showing layout is drawn again when the filters' signature or the
  journal's revision moves, and only then.** Never by building its HTML
  to compare it.

New scenarios: "layout-switch" (List, Tasks, Month, Media, List, at a
phone's size) and "layout-search" (three letters typed with Tasks, then
Month, then the Planner showing). "planner" and "planner-pan" open
through the pane. None was run for this note.

## 7. What must not be lost

Each is a rule the code states today; a slice that moves a view carries
its own.

- Tasks: a marker counts only at a line's head and never in a fence; the
  tick is the reader's own write, one at a time per entry, refused over
  an unsaved edit; open tasks oldest first. New with a board that stays:
  a paint for rows that arrive keeps its place.
- Month: two indexes, so a schedule never inflates what was written; a
  move keeps the wall-clock time and the length; one read before a
  drag's write; no drag on a phone, every drag with its tap.
- Planner: which entries are blocks; the track three views wide so a pan
  lays out nothing; a sheet as a step in the url, so Back closes it
  first; its phone gestures and the screen's edge left to Safari.
- Media: an attachment whose entry the page does not hold is not drawn.
- The list: a repaint for new rows never moves him, one for a filter
  goes to the top; the window trimmed at day boundaries.
- Every view: a Secret entry's title and text are never shown locked;
  every interaction answers in its frame; 44 px targets; no sideways
  scroll at 320 px.
- The Escape ladder: a dialog over a layout first, then the drawer, a
  field, the entry, the stack; then the Planner's sheet; then the layout,
  the last rung before the list.
- The overlay: `closeOv` (14591) goes on tidying what is the overlay's
  and stops touching a layout (4.7); the focus goes back to where a
  dialog was opened from; a question left by any door is answered no.
- The keys a sheet takes while it is up (Month's arrows and y m w d by
  `monthAt`, the Planner's by `planKey`, 68541-68557) are taken by the
  layout only while no entry is open and no field has the caret.

## 8. The slices

Each is one deploy. A view not yet moved stays its sheet, whole and
working, opened by the same segment, until its own slice: nothing is in
two places at once. What the sheets share (the overlay's wide form, the
boards' filter rows while Media still uses them) is deleted only by
slice 7, when the last has moved; until then a revert of any one slice
puts its sheet back. The minutes are my own work by the queue's record (a
feature 10 to 30); the suites run beside them (the full `run.sh` about 3
minutes, `buttons.py` 6, `dates.sh` 6 to 15, the live-copy suite 3).

1. **One filter rule, and an open view follows the journal.** Every
   filter named in one table; `rowFilter(skips)` in place of
   `makeRowFilter(skipDates)` and `taskNarrow`'s test; the count by the
   same skips. An open Tasks, Month, Planner or Media is drawn again when
   rows land. Nothing else he can see. Tests: a new `tests.js` section
   that pins 4.3's table as it is today, each view by each filter, on the
   synthetic journal and on set kinds; "an open month follows a row
   landing"; Tasks keeping its place when one does; `dates.sh`. About 30
   minutes.
2. **The switch; Tasks moves.** The pane's `showAs`, the switch at both
   widths, Tasks drawn in the pane with what 4.4 says it loses; t, the
   button, the tile, the order and `./tasks` all land there; the unlit
   filters and the Kind chips' counts; Escape, Back and "‹ Tasks"; the
   new orders. Under them, the three changes the pane stands on:
   `closeOv` split from a layout's own leaving, the pane's layout kept
   beside `st.route`, and `refresh` in two, the list's drawing put off
   while it does not show (4.7, section 6). Month, Planner and Media
   open their sheets from their segments. ui-rules.md gains "The pane's
   layouts" with its checks; the manual's pages follow. Tests:
   `tests.js`'s Tasks checks moved (42 lines hold its ids, about thirty
   more the pieces that go), `targets.py` and `axe.py` (the switch at 44 px,
   320 px), `keyboard.py`, `buttons.py` (each segment; no Close: Escape
   and Back), `back.py`'s pattern, `demo_static.py`, "layout-switch",
   before and after frames, a reviewer who did not build it; the
   receptionist's `go_to journal`; a picker opened and closed over Tasks
   leaving it standing, with its url; the List's place kept across a
   visit to Tasks with rows landing meanwhile. About 70 minutes.
   **Stop here.** His phone for two days; the list's scenarios against
   main; the lines in and out. If he prefers the sheet, this one
   commit is reverted and slice 1 stays.
3. **Saved views keep the layout** (4.9). Tests: save from Tasks on
   Done, apply from the List, an unknown `lay` ignored, the entry's JSON
   unchanged in shape, an old page's write keeping `lay`. About 20
   minutes.
4. **Media moves.** The reader's room on a desk, the column beside an
   entry, "‹ Media". Tests: its `tests.js` checks (22 lines),
   `targets.py` and `axe.py` gain it, `demo_static.py`, a video playing
   through a repaint, an upload elsewhere showing at the next turn to
   it. About 30 minutes.
5. **Month moves.** The pane on a phone, its two rows scrolling with it;
   the reader's room on a desk, the rail while an entry is read; its
   keys' scope and the arrows' guard; the Day view from Month's own
   rows, the Written dates no longer written by a day's click; "‹
   Month". Tests: the calendar's checks (124 lines hold its ids), "the
   phone's week and day", `dates.sh`, `targets.py` and `axe.py` at each
   scale, the caret keys in the search box with Month showing. About 55
   minutes.
6. **The Planner moves.** "+ Plan" in the phone's foot, its three rows
   scrolling with it; the sheet as it is, its rung in Escape's ladder
   under the overlay's; "‹ Planner". Tests: its `tests.js` checks (71
   lines), `planner.py` (80), "planner" and "planner-pan" through the
   pane, a search typed over it. About 45 minutes.
7. **What the sheets leave behind goes**: `boardKindChips`, the fold's
   CSS, the doors, the stale lines in ui-rules.md ("The planner": its own
   layout), ARCHITECTURE.md's "Pages", the census pins lowered. About 20
   minutes.
8. **His choice 4: Month and the Planner beside the entry**, in the
   column, their phone forms following the pane's width (`@container`),
   each `isMobile()` in the two sorted into "the pane is narrow" or "a
   finger". The least certain: 60 to 90 minutes, and a real iPhone for
   the gestures it touches.

**The stop rule.** Slice 7 deploys within fourteen days of slice 2, or
slices 2 to 6 are reverted, newest first. A page with some views in the
pane and some in sheets is a state to pass through, not to keep.

Later, each its own order: a PADD that holds a saved view; the chart
lighting what the filters leave; a Map layout; Tasks as columns by marker
on a desk, a drag between them the tick's write; the calendar's and the
planner's heads as one.

## 9. The captain's choices

Decided on 19 Nov 2026. The captain ticked all ten as recommended (ask
#26778, 17:02 ship time); the eleventh, which the review added, is Number
One's. Each is written as decided, what it was chosen over after it.

1. **Which reading: (b)**, the five behind the switch, built in (c)'s
   order, the shared rule first. Not (a), every view; not (c) alone, the
   sheets as they are.
2. **The switch's words: List, Tasks, Month, Planner, Media**: the words
   on today's buttons, and what is drawn. Not Board and Gallery, the words
   of the description. Spoken, both work.
3. **On a phone: a row at the top of the pane**, as on the desk. Not the
   foot's bar.
4. **On a desk, an entry opened from Month or the Planner: the pane folds
   to its rail while it is read** (slices 5 and 6). Whether the two stand
   beside the entry (slice 8) is decided once he has used that.
5. **Tasks' and Media's search: the one box**, searching the lines or the
   files. The same words narrow the List he returns to, and Match case,
   Whole words and Not matching come to act on the lines. Not a second
   box under the switch.
6. **"In view / Whole journal" on Tasks and Media: gone.** Clear is the
   whole journal, undone from its toast while the toast lasts. The peek
   is what is lost: "Whole journal" left the filters set and was
   remembered.
7. **The Planner's kinds turned off: kept**, its own, on the device. Not
   dropped for the page's Kind filter.
8. **A plain visit opens on the List**, the filters as he left them, as
   today. Not on the layout he left.
9. **The same key again returns to the List**: t, M, b, i when their
   layout is showing. (t does not reach Tasks from the Planner, where it
   is Today.)
10. **A filter the layout does not read: unlit, with one line saying
    why.** Not hidden while that layout shows.
11. **The microphone's key: m stays the microphone in every layout**
    (Number One's, 19 Nov). Month's own scale keeps its segment and its
    order; m is not its scale in the pane, as it is in its sheet today.

## 10. What this rests on

- **Read.** The code named in section 1, at main 286ab04f, and the
  audit's notes on the same lines; ui-rules.md, planner.md, the pages
  rule in ARCHITECTURE.md; Notion's, Airtable's and Obsidian's own
  documentation, 85 pages saved as text, with 496 quotations in the
  research notes each found again in its page by script.
- **Made.** The mockups: the real page against the tests' stand-in for
  the server and a made-up journal, each view opened by its own function
  and its content moved into the pane by a script. One frame (Month in
  the column beside an entry) is the same page drawn twice, a column wide
  inside the desk's. They show where things sit and that they fit; they
  prove nothing about keys, Back, speed or a finger.
- **Run.** Today's page on saved views that carry a layout in `qs`: it
  applied their filters to the list and would write the entry back
  whole (4.9's claim about an older page). The heights in 4.6 and the
  switch at 320 px were measured in the mockups.
- **Reviewed, 19 Nov, after the first deploy.** An independent reader on
  another model, told to refute sections 0, 4.3, 5, 6 and 7 against the
  code, checked 66 claims; 35 stood. Folded in from what it found:
  - the match options on Tasks' and Media's text are new, not today's,
    and the words typed there also narrow the List (4.3, choice 5);
  - Month writes the dates and the sort it does not read (4.4);
  - the lines out were counted high and the lines in low (5);
  - `refresh` is the list's painter too, and a list that is not laid out
    loses its place (6); Media must go on reading at each turn to it;
  - `closeOv` and `st.route` are every dialog's, so both are split (4.7);
  - the arrows' guard, the keys a layout shadows, the microphone (4.4,
    choice 11); the Planner's sheet in Escape's ladder (4.7);
  - the way back for Month, the Planner and Media is unbuilt (4.6);
  - `l` is the code view's, so the layout is `lay` (4.9);
  - "Whole journal" is a peek, which Clear is not (choice 6).

  Not folded: that the column's kind chips replace where the boards'
  toggle. Both toggle on a tap (34238). Checked by neither of us: the
  cold load, and whether a board's chip refreshes the list twice.
- **Not done.** No perf run, no suite, no iPhone. The line counts in
  section 5 are from reading. The minutes in section 8 are estimates by
  a record in which mine have run long.
- **The audit's caution stands.** Its sceptic called this one "taste, and
  the riskiest". The design answers the three costs it named: each
  layout keeps its controls and its keys (4.4, 4.7), each keeps its
  filter rule as a list of exceptions (4.3), and the list's measured
  path is kept by splitting `refresh` (6), which is still to be proved.
  What is left of the risk is the migration, and the stop after slice 2
  is for that.

## 11. As built

What each slice did, and where the code differs from the plan above. The
names here are the code's.

### Slice 1: one filter rule; an open view follows the journal

- **The names.** `CONTROLS` gives each control a `name` (q, scope, sort,
  state, done, fresh, since, until); `FACETS` names the ones that are not
  one element's value (kinds, tags, otd, and the five that shape the
  search: regex, meaning, case, word, inv). `FILTER_NAMES` is both. A name
  no filter has is refused where it is used, so a misspelt list cannot
  skip nothing in silence.
- **The rule.** `rowFilter(skips)` replaces `makeRowFilter(skipDates)`,
  and `taskNarrow`'s own test is gone: it asks `rowFilter(SKIPS.tasks)`.
  One row test where there were two. `taskNarrow` keeps the narrowing in
  words, which the boards and Statistics show.
- **The lists.** `SKIPS` holds what each view leaves out, as it stands
  today: Month and the Planner `since, until, sort`; Tasks and Media the
  page's search whole (`q, scope, regex, meaning, case, word, inv`) and
  `state, done, fresh, sort`. That is not 4.2's list for Tasks and Media:
  until slice 2 each still has a box of its own and reads none of the
  page's search. Slice 2 takes `q` and the match options out of Tasks'
  list when the one box comes to search its lines.
- **The count.** `filterCount(skips)` counts what is narrowing a view by
  the same list. `activeFilters()` is it with the search left out (the
  box shows that one), `calFilterCount()` is it for Month; both keep
  their names and their callers. The boards' "In view" is offered by it.
- **The follow.** `refresh()` asks `viewFollow()` when a view is up. The
  view that is up (`viewShows`: Tasks, Month, the Planner, Media) is drawn
  again when the filters' signature (`st.sig`) or the journal's (the row
  count, the newest id, `st.bodyGen`) has moved since it last drew
  (`viewDrew`), and only then.
- **Decided in building, not in the plan:**
  - The paint waits for the end of the turn (a microtask, the same
    frame). A view's own write paints it itself straight after the
    `refresh()` its landing made, and that paint marks it drawn, so no
    view is drawn twice and no existing call site changed.
  - A gesture in flight is not drawn under: Month's drag, its span being
    drawn and its block being named (the field lives in markup a repaint
    replaces); the Planner's press, drag, pan, pinch and glide; a tick on
    the wire; a film or a tape playing in Media. The paint is owed and
    asked for again every 250 ms until the gesture is over.
  - Tasks keeps its place and the focused row on a paint for rows that
    arrive; a paint its own controls ask for still starts at the top.
  - The board's own tick is drawn in the tap, struck through where it
    stands, as before: its landing does not draw the board again
    (`viewKeeps`). The next change that is somebody else's draws the
    board as the journal has it, and the struck rows leave Open then.
  - Media is drawn again from the list it holds: an entry that arrived
    or was deleted elsewhere shows. The attachments are still read only
    at each opening, so a file added elsewhere while it is open does not
    show until it is opened again. Whether a landing row should read
    them again is slice 4's to decide (a read is every attachment's row).
- **Tests.** `tests.js`, "one filter rule": eight planted rows, each a
  task line, a block and a file's entry, and thirteen filter states by
  five views (4.3's table as it stands); the lists pinned by name; the
  counts; the board's old test kept as a reference and compared with the
  one rule on every row in six states. "An open view follows the
  journal": a row landing by a sync under each of the four, drawn once,
  not again while nothing moved, not under a drag or a tick on the wire,
  the board's place and focus kept, its own tick's row left standing.
  `audit.py`'s filter checks follow the new names.
- **Renamed.** `makeRowFilter(skipDates)` is `rowFilter(skips)`.
  `TASK_DATE_CTLS` and the controls' `byDate` are gone. Nothing split.

### Slice 2: the switch; Tasks in the pane

- **The table.** `LAYS` is the five. A row drawn in the pane has `draw` and
  `leave` (Tasks: `tasksDraw`, `tasksLeave`); one still a sheet has `sheet`,
  its opener, and its segment is lit while its sheet is up (`swPaint`).
  `showAs(name, how)` is every door's function: the segment, t, the Tasks
  button and its tile, the palette, the orders, the deck's pad, `./tasks`.
- **Where it is drawn.** `#lay`, a region laid over the list's own box
  (`#listwrap`, absolute). Of 6's two ways this is the first: the list
  stays laid out under it, `visibility:hidden`, so its scroll and its
  window are the browser's to keep, and a list never made stale is shown
  again untouched. The layout's own row is in the list's head (`#layown`),
  beside the column's collapse button, which so never moves.
- **`refresh` in two.** The rows at every call; `listPaint(keep)` is the
  list's drawing, run only while the List shows. Otherwise `listWait`
  keeps its place (the row its window starts on, its scroll, its pad),
  lets its rows go and marks it stale; `fillList` and `renderTo` stand
  down; `listShow` draws it once on return, at its place if the filters
  stood, at the top if one moved.
- **`closeOv` split.** It stays the overlay's tidy-up, with every caller it
  had. The calendar's teardown is `calLeave()`, called from it while the
  calendar is a sheet; the pane's layout is left by `layLeave()`. The views
  that follow the journal have two slots, `viewsUp.pane` and `viewsUp.ov`:
  `closeOv` lets go of `ov` only, so a picker or a sheet closed over Tasks
  leaves the board, its repaint and its url standing. Callers sorted:
  a task's row (no `closeOv`: the entry opens beside or over the board),
  `edBack` (nothing to reopen), `resetView`, `monthGo` and `searchFor`
  (each means the List, and turns the pane to it), `lcarsDeckView`.
- **`st.lay` beside `st.route`.** `./tasks` is a `ROUTES` row with `lay`
  and never sets `st.route`. The entry beside or over a layout rides in
  its query, `./tasks?e=5`, and a new one is `e=new` (the note had no
  url for that). `stepOf` makes the entry a step of its own, and `pushes`
  has the two rules of 4.7; a second task row chosen is a step, as a
  second list row is, and j and k replace.
- **The search.** `taskWords()` compiles the page's box against the line:
  Regex, Match case, Whole words, Not matching read; with Meaning on, a
  leading ~ or another Search in, the words are read as text and the
  board's facts say so. `SKIPS.tasks` is now `scope, meaning, state, done,
  fresh, sort`; the row test adds `q` (the words are the lines').
- **The unlit filters.** `layDim()`: the control `disabled` and dim, its
  title saying why; for one with a bar of its own (State, Sort) the bar
  grey and one `.hint.laywhy` line under it. New since the last visit,
  Search in and By meaning have no bar: put out, no line. An inactive
  control is outside WCAG's 4.5:1; the line and the bar are not, and
  are `--soft` on `--line3` and on the panel.
- **The Kind chips.** The List's own chips in the List's order, so none
  moves when the pane turns, with the board's counts (`layCounts`); a kind
  with none is dim and still a filter. Tags carry no counts (5).
- **The orders.** "show it as tasks" and its kin are aliases of "tasks".
  "back to the list" was an alias of "close"; it is the List's order now
  ("show it as a list"), and said with the List showing and an entry open
  it still closes the entry. "open tasks only", "done tasks", "all the
  tasks" are the segment's. "task filters" went with the fold.
- **Its paint.** 250 rows drawn at once cost three frames at every turn
  of the pane, so an answer to a question draws sixteen rows now and the
  rest sixty a frame (`TASK_FIRST`, `TASK_SLICE`); a paint for rows that
  arrive is drawn whole, since his place may be anywhere in it.
- **Perf, measured** (`perf.py --compare --fresh`, three more runs each,
  the 4,000-row journal). The list pays nothing: every list scenario is in
  budget or over it exactly as main is (scroll-up 17.5 against main's 16.1,
  morph 17.6 against 19.6, morph-desktop 17.9 against 19.9; search 14.7
  against 18.3; the cold load 713 to 721 ms). The new "layout-switch"
  (Tasks and the List by the switch, Month's and Media's sheets from their
  segments, twice) is 19.8 ms at p99 where main's page, opening the same
  views as sheets by their keys, is 27.2: faster than main, and still over
  the 16.7 ms budget. With Tasks and the List alone a turn is about 21 ms,
  of which the script is about a third; the rest is the browser's own
  (style and layout as the pane turns). Open: bring a turn under budget.
- **What the independent reader of the build found** (eleven, all taken):
  an entry opened from a dialog over Tasks is a step and Back is that
  dialog (`dlgOverLay`); focus mode steps aside for a door; the reader's
  marks follow the search whatever the pane shows; t over a dialog brings
  Tasks forward; an order for the board brings it forward first; a
  trend's month, a link followed and select mode mean the List; a folded
  column keeps the list's scroll as well as the board's; the pane turned
  under an open entry and back is no new step; the entry's ‹ follows the
  pane; a cold `./tasks?e=new` opens the draft.
- **What the UI reviewer found** (a reader who did not build it, against
  ui-rules.md; ten, all taken). The crew's switch: the sheet, with nothing
  pinned, read the whole journal, crew and all; the pane's Tasks leaves
  the crew's entries out unless they are shown, as the List does, so the
  board said 8 lines where the sheet said 24. It now says how many lines
  that hides ("16 more in the crew's entries, hidden"; `rowFilter`'s
  "crew"). A row's fill was the pane's own, so only its stripe showed:
  `--panel2`. The grey bar's sheen took `--soft` under 4.5:1: flat. A
  put-out segment in `--mute` was 2.97:1: dim and struck through. A
  pinned chip with no line kept `--dim` on its lit fill. The empty state
  was the picker's: the pane's `.empty`, with Clear filters and
  "scanning…". The lines under the bars are plain sentences now ("Tasks
  has its own Open, Done, All"), the placeholder "Search the tasks" (the
  longer one was cut at 320 px), the switch's segments one padding.
  Left as it is: the filters column keeps its Tasks, Month and Media
  buttons until slice 7 (the order's), and a task line has the column's
  310 px on a desk where the sheet gave 790.
- **Not done here, and where it goes:** the header's and the column's own
  Tasks buttons stay until slice 7 (they land in the pane); Month, the
  Planner and Media are sheets; a saved view does not keep the layout
  (slice 3); "layout-search" has no scenario until Month and the Planner
  move.
