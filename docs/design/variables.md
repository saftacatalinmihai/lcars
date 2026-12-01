# Variables in entries - design

Status: **slice 1 shipped** (0.390.0-0.390.6), **slice 2 built** (queries
and blocks, 2026-11-09, Chief O'Brien, on the captain's order through Number
One), slice 3 waiting. The captain ticked section 11 (ask #23743): all
as recommended but choice 4, globals by `global.` lines anywhere.

The captain's words: "a way for the entries to contain variables that I can
use in other entries or the same entry so I can add some computation power
to it. Maybe also some simple programming to generate some text like tables
from my variables. I want global variables that work across entries, and
entry specific variables." "This might tie into how the templates work
today." "The entry fields themselves I want to access through variables -
and template could set those based on other inputs." And: "a simple syntax
but not too common that my existing entries match it", "I want to see the
value of a variable when I mouse over it." Then, his correction: **the marker always** - no bare word is ever
matched, a glossary term is a global written with the marker.

## 1. The marker: `{=...}`, for a read and for a sum alike

**Recommended: one marker, `{=` ... `}`.** `{=vat}` reads a variable,
`{=price * 2}` computes, `{=table(...)}` alone on a line makes a block. A
name is just the smallest expression, so there is one rule to learn and one
thing to type. Written `\{=` it is text. Inside a code span or a fence it is
never read (the Markdown's own rule for "this is literal").

The live journal, counted on 2026-11-08 through the crew login (read only,
`crew_tool.py list --content`, every row; "the captain's" leaves out the
crew's, Number One's, releases, reports, settings and patches):

| candidate | all 19,830 rows | the captain's 6,853 | where |
|---|---|---|---|
| `{word}` | 270 in 87 | 37 in 14 | Logseq pages' code, 2 templates' `{date}` |
| `{{...}}` | 118 in 65 | 89 in 56 | the Logseq import (`{{embed}}`, `{{query}}`, `{{renderer}}`) |
| `$word` | 271 in 82 | 192 in 19 | shell and prices in Logseq pages |
| `${...}` | - | 24 in 8 | code in Logseq pages |
| `{:word}` | - | 39 in 13 | Clojure/EDN in Logseq pages |
| `%word%` | 8 in 6 | 5 in 4 | Logseq pages |
| `[=...]` | 1 in 1 | 0 | a crew message |
| `` `=...` `` | 6 in 6 | 0 | crew messages (about this order) |
| **`{=...}`** | 6 in 4 | **0** | crew messages about this order |
| `{date}` family | 58 in 10 | 8 in 2 | the two templates |
| `key:: value` lines | 19,509 in 9,794 | 4,542 in 1,274 | Logseq properties, `person`, `bookmark` |

`{=` has no collision in his text, and on a phone `{` and `=` sit on the
same second symbols page (iOS and Gboard alike): no page switch between. `[=` and `` `= `` are as rare, but `[` is the link's and a
backtick is code: a reader would expect both to mean something else.

- **Collisions.** `[[links]]`, `((123))`, `#tags`, `@role` lines and the "/"
  list never start with `{=`. Logseq's `{{` is never read: `{{=x}}` is text.
  A `#` or `[[` inside the braces belongs to the expression, not to
  `mdInline` (the marker is taken out first, as `IDLINK_RE` is today).
- **Today's `{date}`.** In a **template** the bare `{date}` family keeps
  working exactly as now (it is filled at use, section 7); everywhere else a
  bare `{word}` stays text, so the 37 hits above never change. The family
  becomes built-ins of the language: `{=today}`, `{=time}`, ..., in any
  entry.
- **In the editor**: plain text in the textarea (a textarea holds no
  chips), with the autocomplete popup (`wikiPlace`) offering names after
  `{=`, as it offers pages after `[[`. The reader is the preview: the
  computed text appears there, and a tap on Read is the check.
- **In the reader**: the value, in the text's own face, with a dotted
  underline (`text-decoration: underline dotted`, the theme's muted colour).
  An error is the source and the reason, red-edged: `{=price/0: division
  by zero}`.

## 2. Seeing a value and where it came from

**Recommended: one popover for every marked value**, on hover at a desk and
on a tap on a phone, and nothing on a plain word ever.

- **Desk**: `mouseover` after 300 ms (a pass of the mouse shows nothing),
  gone on `mouseout`; also on keyboard focus (each value is a `<button
  class="var">` in the reader, so Tab reaches it and axe has a name).
- **Phone**: a tap opens it, a tap elsewhere or Escape/Back closes. The
  value sits in a line of text like a `[[link]]`, so its hit area is
  measured as those are in `targets.py` (a named `SHORT` with why if it
  cannot reach 44px in a sentence).
- **What it says**: the value; the source written in it (`{=vat}`); where
  it came from, one of: *this entry, line 4* / *global, from #812 "Vars"* /
  *field: due* / *built-in* / *query: 31 entries of expense, this month*; a
  link to the source entry; **Edit**, opening that entry at that line. An
  error says the reason and the chain (`a -> b -> a: a cycle`).

```
  ...the price with VAT at 0.19 this year.     reader: the value, dotted
   ┌───────────────────────────────┐
   │ 0.19                          │            .varpop, the sheet tokens
   │ {=vat} · global · #812 Vars   │
   │ [Open #812]          [Edit]   │
   └───────────────────────────────┘
```

## 3. Entry variables: the fields and its own lines

**Recommended: the row's fields are reserved built-in names; every `key::
value` line is a variable of the entry; nothing else.**

- **Fields** (read only, through the name): `id`, `kind`, `title`, `day`
  (its date), `time`, `created`, `modified`, `tags` (a list), `due`,
  `start`, `end`, `done` (yes/no), `value` (the reading, `value_float` else
  `value_int`), `words`, `level` (Unclassified, Confidential, Secret).
- **Its lines**: `client:: Acme Ltd`, `qty:: 4`, and the recipes'
  `scope::` and the Logseq import's properties are already variables, with
  no change to how they are read. A value that reads as a number is a
  number, a date as a date, `=` first an expression: `total:: = price *
  qty`. So is a value that is one `{=...}` marker whole
  (`total:: {=price * qty}`, drawn once); one with words around
  the marker stays text. A line named like a field (`title:: x`) is no variable in an
  entry (the field stands) and a setter in a template (section 7).
- **Order of lookup**: the entry's fields, then its lines, then the globals,
  then the built-ins. An entry's own `vat::` shadows the global, and the popover says so.
- **Another entry's**: `{=#1234.price}` by id (the `#` before digits only;
  inside braces it is not a tag); `{=[[Acme]].contract_end}` by a page's title
  (`PAGE_KIND`, the lowest id if several); a query (section 5) for the rest.

```
kind:: note
price:: 12.5
qty:: 4
total:: = round(price * qty * (1 + vat), 2)

Ordered {=qty} at {=price} each, {=total} with VAT. Billed to {=client}.
{=days(today, #1907.due)} days to the deadline.
```

## 4. Global variables: `global.` lines, anywhere

**Decided (the captain, 2026-11-08, ask #23743): a `global.name:: value`
line in any entry defines a global; in an entry of the role `vars` (kind
`vars` by default, kinds.md 2.1) a bare `name::` line is one too, so a
glossary reads clean. Two definitions of one name: the lowest id wins, as
the `settings` entries do; every loser is red in its own reader with a link
to the winner, and a global's popover names its entry and line, so "who set
this" is one tap.**

```
kind:: vars                     kind:: note
title:: Vars                    global.deadline:: 2027-04-12

vat:: 0.19                      {=days(today, deadline)} days to go.
budget:: 100
```

- **Adding one**, with no code and no list: a `global.x::` line anywhere, a
  bare line in a vars entry, or a `key::` line for the entry's own. From the
  editor: the ⋯ sheet's **Define...** (with a word selected, it is the name):
  name, value and *global / this entry only*; a global is written as
  `global.x:: value` into the open entry, else into the vars entry (none
  yet: one is made, kind vars, title Vars). An undefined `{=x}` in the
  reader is red with **Define** in its popover, opening the same sheet. By
  voice: "computer, define vat as 0.19" (a global, the same
  write), "define vat here as ..." (this entry's `vat::`), "set the global
  budget to 120" (the line that defines it, rewritten), "show the
  variables". The open entry's line goes into the editor's text and saves
  as any edit does; the vars entry is a guarded PATCH (`if_modified`, a 412
  said, Retry from a fresh read).
- `{=global.x}` reads the global past an entry's own `x::`.
- **The role**: one line in `lcars_kinds.h`'s table, as `recipe` was.
- **Secret**: a Secret entry's globals (its `global.` lines, a Secret vars
  entry's lines) exist only for Secret entries, while unlocked; a plain entry reading one gets
  "not defined" (it cannot learn the name is there). `{=#id.x}` of a Secret
  row from a plain one is the same. Computed values are never stored: no
  localStorage, no IndexedDB, no draft, so nothing of a Secret entry
  outlives the unlock (confidential-entries.md 4, the page's row).

## 5. The language: small, total, ours

**Recommended: an expression evaluator of our own in the page (a tokenizer,
a Pratt parser, a tree walker; ~400 lines), never `eval` (the CSP forbids
it anyway), with no loops, no user functions and a step budget.**

- **Values**: numbers, text (`"..."`), yes/no, dates (`2027-04-12`, `today`),
  durations (`3d`, `2w`, `90min`), lists (`[1, 2, 3]`), entries (from a
  query or `#id`), nothing.
- **Operators**: `+ - * / % ^`, `== != < <= > >=`, `and or not`, `if(c, a,
  b)` and `c ? a : b` (the same, as lazy, looser than `or`, right-associative), `.` for a field of an entry and, on a list of entries, the list of
  that field (`q(...).value`). A date minus a date is a duration, a date
  plus a duration a date; text `+` text joins.
- **Functions**: `round(x, n)`, `abs`, `min`, `max`, `sum`, `avg`, `count`,
  `len`, `first`, `last`, `sort`, `upper`, `lower`, `join(list, ", ")`,
  `fmt(x, "0.0")`, `date(d, "d MMM")`, `days(a, b)`, `latest(kind)`,
  `q(...)`, and the blocks `table` and `list` (section 6).
- **Queries**: `q(kind: "expense", tag: "office", days: 30, month: 0, since:
  2026-10-01, text: "...", done: no)` over `st.all`, newest first, live rows,
  the ship's machinery left out unless named (`rcpWeekRow`'s rule).
  As built (slice 2): a call's value may be named (`kind: x`, the parser's
  `arg()`), and `q`, `latest`, `table` and `list` are forms that read their
  arguments' trees (`VAR_FORMS`), so a bare word after `kind:` or `tag:` is
  the word itself (`kind: expense`, `tag: #office`, never a variable's
  value; quotes, curly quotes and `#` all accepted). A kind the journal has
  no row of is read as a role (`kindOf`), so `kind: task` follows a mapping.
  `month: 0` this month, `-1` the one before, `1`-`12` that month this year,
  or its name; `days: N` the last N calendar days, today the first; `tag:`
  the row's tags or a `#tag` in its text; `text:` title and body,
  case-blind. Never a deleted row, never a locked one, and a Secret row
  only for a Secret entry: a plain entry's count is the count without it.
  A query charges a step per hundred rows it looks at. `latest(kind)` is
  the newest or nothing. The popover of a value that came from one says
  `query: 4 entries of expense, this month`.
- **Total**: 10,000 steps an entry, a reference depth of 32, past either an
  error in place. **Errors** never throw out of the render: `{=x: not defined}`, `not a
  number`, `division by zero`, `too deep`, `a cycle: a -> b -> a`, `secret`.
- **Order**: lazy, memoised; a name being resolved is marked, and reaching
  it again is a cycle reported with its chain. Lines may be in any order.

## 6. Generated text: tables and lists

**Recommended: two block functions whose result is Markdown, alone on a
line, rendered by `mdRender` as if typed; rendered only, with Freeze later.**

```
## Expenses, this month
{=table(q(kind: "expense", month: 0), day as "Day", value as "Amount")}
Average {=round(avg(q(kind: "expense", month: 0).value), 1)}.

{=list(q(kind: "task", tag: "garden", done: no), title)}
```

- `table(rows, col as "Head", ...)` writes a GFM table (the header, the
  delimiter, one line per row: `mdTableAt` then draws it in its `.mdtbl`
  box); `list(items, expr)` one `- ` line each. A row of a query links back
  to its entry (`((id))`, the existing reference). At most 500 rows, then a
  "... 212 more" line.
- One pass: a `{=` inside a result stays text, and a block's lines cannot
  open a fence (section 10, "a value as a door").
- As built (slice 2): a block is a value `{t:"b"}` (its heads, its rows of
  cells, how many more); `varBlockMd` writes its GFM (a `|` in a cell as
  `\|`, the id column as `((id))`: what Freeze will write), and
  `varBlockHtml` reads those lines back through `mdTableAt` and `mdCells`
  and draws each cell with `esc()` alone, never `mdInline`, so a `{=`, a
  `[[`, a `((5))` or a fence in a title is text. A column is headed by
  `as "..."` or by its own source; numbers are right-aligned; in a row,
  `it` is the row. A cell that fails shows its error and the table stands.
  In a sentence a block is "a table of 12 rows". The id column is drawn
  as the entry's link.
- **Freeze** (slice 4, a tap): "Freeze values" in the ⋯ sheet writes the
  computed text over the markers (a guarded PATCH, Undo), for a month's
  table to stop moving. Not by voice: nothing rewrites his text without a
  tap.

## 7. Templates with inputs

**Recommended: a template fills at use, as today, with inputs asked first;
its header lines set the new entry's fields.**

```
kind:: expense
input:: amount number "Amount"
input:: paid choice(card|cash|transfer) "Paid by" = card
title:: Expense {=amount}
tags:: office, {=paid}
value:: {=amount}
due::

{date}, {=paid}. {=if(amount < budget, "Within budget", fmt(amount - budget, "0.0") + " over")}
Live in the entry: \{=days(today, deadline)} days to the deadline.
```

- **Inputs**: `input:: name type "label" [= default]`, types `number`
  (`inputmode="decimal"`), `text`, `date`, `time`, `choice(a|b|c)`, `yes/no`.
  From template (and N) opens a sheet with one field per input, 16px
  (keyboard.py), in order; with none, it fills at once as now. A wrong input
  red-edges its field with the shape wanted ("a number, like 12.5") and
  holds Fill; Escape leaves with nothing made.
- **What may be set**: `kind::` (as now), `title::`, `tags::`, `due::`,
  `start::`/`end::`, `value::`, `done::`; any other `key::` line is copied
  into the new entry as its own variable. **Not** `id`, `day`/`created` (the
  moment of writing is the entry's), the level (a raise is the vault's own
  flow). The setters' lines are not copied.
- **Fill time**: the `{date}` family, the inputs and every `{=...}` resolve
  at use and become plain text, the template meaning "what was true when I
  wrote it". A `\{=` in a template is un-escaped once, so it lands live in
  the entry. A template's own reader shows its markers as written, chipped,
  not computed.
- Globals and other entries are readable at fill (`{=budget}`,
  `{=latest("expense").value}`), which is "set those based on other inputs".

As built (slice 3, 2026-11-09; `tplParse`, `tplInput`, `tplValue`,
`tplDraft`, `openTplSheet` in the page's templates block):

- **The header** is the template's lines before its first line of text,
  each a `key::` line or blank. Only there are `input::` and the setters
  read; a `due::` line further down is text. The blank lines under the
  header go with it, as the `kind::` line's did.
- **An input's spelling** is forgiving, from the captain's first tries:
  the label quoted, curly-quoted or bare (one word or a few), none at all
  (the name is the label), `choice(a|b)` or `choice(a, b)`, `yes/no` or
  `yes-no`, any case. A number takes `12,5` as 12.5 (the decimal comma) and
  refuses `1,234.5`; a date takes `2026-03-14` or the date grammar's words
  ("tomorrow"); an empty date, time or text is nothing, an empty number
  wrong. A header that cannot be read (an unknown type, an input asked
  twice, a field's name) opens a sheet saying which line, with Edit.
- **The sheet** is a dialog (`.tplin`): a number is a text field with
  `inputmode="decimal"` (a `type=number` field refuses the comma), a date
  and a time the browser's pickers, a choice and yes/no a select. Fill
  checks every field and red-edges each wrong one (`aria-invalid`, the
  shape under it); a right Fill opens the draft in the same tap.
- **A date or a time input** (the captain's order of 2026-11-10) is the
  editor's picker's half (`tplPkHTML`, `tplPkMount`): a date has its field,
  −1d and +1d, the day in words, a fine slider of days (quadratic like the
  editor's minutes, `TPL_DAYS` = 28 either side, a day at a time in the
  middle third) and today and ±1 week; a time has its field, the big readout
  with the wheels, the fine slider an hour either side and now, ±15m, ±1h.
  A second set of gestures, not the editor's: `applyPicker` writes the
  editor's UTC field and arms its autosave, these write only their own field
  (the viewer's local day or HH:MM, what `tplValue` reads). By voice while
  the sheet is open (`tplPkSaid`, the orders' `when`): "a day later",
  "a week earlier", "today", "make it now", "an hour earlier", and the
  editor's "{n} minutes later" on the sheet's time first. The sheet
  scrolls (`.dlg.tplin`) when the pickers make it taller than the screen.
- **The fill** works in the draft's scope: a plain entry of id 0, its own
  lines, the inputs read first (`sc.inp`, ahead of fields and globals).
  The setters are resolved first (value, done, the dates, then title and
  tags), then the body. A result is never read again: an input holding
  `{=1+1}` lands as `\{=1+1}` in the body (below). A marker that cannot be worked out
  is left as written, live, and the toast says how many and the first.
  `due::` and `start::` set `start_date` (what `{=due}` reads), `end::`
  `end_date`; a day alone is local midnight, stored in UTC. A table at
  fill is written as its GFM.
- **The draft** is a scaffold, as a copy is: nothing is written until an
  edit or Save (`editor.py`).
- **The template's reader** draws each marker as a `<code class="vraw">`
  chip of its source; no value, block or line tail is worked out there.
- **Voice**: "new from template {*}" (`tplSaid`, the name matched whole,
  then as a prefix, then inside); "new from template" alone stays the
  picker.
- **A Secret template makes a Secret draft** (the captain's order of
  2026-11-10): `tplDraft` gives the draft the template's level and fills it
  in a Secret scope (`sc.secret`), so its Secret globals and the Secret
  rows of a query fill it; `tplOpen` sets the draft's token Secret before
  anything can be sent or kept (`st.newTok.level`, read by `clsHere`,
  `formValues` and `createRow`; lsSet keeps no draft of it), and says "a
  Secret entry from template ...". Its chip cannot be unticked before the
  save (`tplKeepSecret`, asked by the chip's tap, the palette's row and
  "declassify", all outside the classified block): its words came from a
  Secret template. A locked vault locks the template (`tplLocked`: a toast
  with Unlock, no sheet), and Fill asks again, for a vault that locked
  while the sheet was open. Reopen on a draft left unsaved brings a Secret
  one back Secret. A plain template fills a plain draft, as before.
- **A result holding `{=`** (an input typed as one, a queried title) is
  written `\{=` into the body, so it is never read again once saved; a
  title or a setter is text, and keeps it bare.

## 8. Where it computes, and where the raw text is shown

**Recommended: computed where the page renders a body for reading; the raw
text everywhere it is edited or the server speaks.**

| surface | shows | why |
|---|---|---|
| the reader, a chat's entry card, the day's entries | computed | it is `mdRender`'s, and the cache is there |
| the editor's textarea | raw | it is the source; the autocomplete helps write it |
| the list's snippet, the board, the month | raw, a marker shown as `{=…}` muted | 200 rows a screen; slice 4 may use the cache |
| the page's search, the palette | raw | finds `{=vat}`, not "0.19"; a search for a global's value names its vars entry |
| read aloud (`/say`) | computed; a block as "a table of 12 rows" | it reads what the reader shows |
| recipes and chats sent to the model | raw, plus a "values:" line for those used | the model can then read both |
| the deck | raw (slice 4: computed) | its reader is its own code |
| `/entries`, `/dump`, MCP `get_entry`, `lcars-cli`, Logseq export, CalDAV, the crew | raw | the server has no evaluator |

**The server stays as it is** (bar the role's line). The client's
evaluator is enough for everything the captain reads; what it cannot give
is search, the MCP and the crew seeing a computed value. If he wants that,
the later slice is the same language in C (`lcars_vars.h`, a second
implementation held to the first by one shared table of cases, as
`dategrammar.js` holds the grammar), computing on write into a column -
which would also mean a stale value when a global moves. Not recommended
until asked.

**Cost on a 20k journal**: evaluation runs only when an entry is drawn for
reading, never per keystroke (the textarea is raw). A query reads a
by-kind index (`Map kind -> rows`), rebuilt when the journal's change
counter moves (every landed write, sync and mirror load bumps it), so
`q(kind: "expense", month: 0)` touches a few hundred rows, not 20k. Results
are cached per entry, keyed by its `last_modified_at_utc`, the globals'
version and (if it used a query) the journal counter; in memory only.
As built: the by-kind index (`varKindIndex`) and the cache (`varCache`,
an entry's markers' results by source) are rebuilt when the journal's
signature moves (its count, its newest id, `st.bodyGen`), the day turns,
the vault opens or closes, or the entry's text or last write changes. Every
cached result is dropped with the next move, so a query never shows a row
a lock took away. perf.py's journal gives one row in twenty a month's
table (a few hundred rows of every kind) for the reader's `open` scenario. A
reader over 200 entries without markers costs one `indexOf("{=")` each.

## 9. Slices

1. **The language and the values** (a day): the evaluator (all of 5 but
   `q`, `table`, `list`), the fields, `key::` lines, the `vars` role and its
   globals with the Secret rule, `{=...}` in `mdRender`, the reader's dotted
   values and the popover (hover, tap, source, Edit), errors in place,
   **Define...** and its sheet, autocomplete after `{=`. Voice: "what is
   {*}" (speaks a variable's value; checked against "what is the time" and
   "what is overdue" with `vMatch`), "define {*} as {*}", "define {*} here
   as {*}", "set the global {*} to {*}", "show the variables" (the vars
   entry). Tests: a QuickJS table, `test/vars.js`, run in the behaviour suite
   (every operator and type, every error, a cycle, the budget, the lookup
   order, a Secret global from a plain entry, `\{=`, code spans, the 37
   bare `{word}` shapes left alone); `targets.py` and `axe.py` on the
   popover; `classified.py`'s scan for a Secret global's value; perf.py's
   reader scenario with markers.
2. **Queries and blocks** (a day; built 2026-11-09): `q`, `latest`, the by-kind index and the
   cache, `table`, `list`, the 500-row cap. Tests: QuickJS cases over the
   synthetic rows (both kinds mappings), perf.py with a month's table on a
   4000-row journal at 60 fps.
3. **Template inputs** (a day; built 2026-11-09): `input::`, the sheet, the setters,
   fill-time resolution, `\{=`, the template's own reader. Voice: "new from
   template {*}" (opens it; the sheet's fields are then dictated as any
   field). Tests: QuickJS for the parsing and the fill, a browser case
   (the sheet at 390 and 1280: a number keyboard, a wrong input, Fill,
   Escape), editor.py's new-entry checks.
4. **Later, each on its own word**: Freeze, computed snippets, the deck,
   the server's evaluator.

The manual: "Variables" in `site/manual/pages/01-write.md` (the marker,
Define, the popover), the orders in `21-phrases.md`, "vars" in
`22-glossary.md`; slice 3 adds inputs where templates are told.

## 10. Risks

- **Old text that looks like a variable**: none for `{=` (section 1's
  count); `{{...}}` stays text by rule; the 4,542 `key::` lines become
  variables read only where `{=` names them: nothing on screen changes.
- **The Secret leak**: section 4's rule, with its test; and a plain entry's
  error for a Secret name is "not defined", never "secret".
- **A query over thousands of rows per keystroke**: none (section 8).
- **A value as a door**: a result is never evaluated again and cannot open
  a fence: a pasted vars entry can only show text.
- **Two truths**: search and the crew see the source, the reader the value
  (section 8); the manual says so.

## 11. Open choices for the captain

1. The marker `{=...}` for reads and sums alike (recommended), or `{=...}`
   for sums with a bare `{name}` for reads (37 collisions in 14 entries).
2. Globals from entries of the role `vars`, the lowest id winning a name
   (recommended), or the newest winning.
3. A glossary is plain globals (recommended), or a role of its own
   (`glossary`) shown as a list.
4. Decided: globals by a `global.x::` line in any entry (the captain: "a
   global.x prefix"), bare lines in vars entries.
5. Templates resolve everything at use, `\{=` for a live value
   (recommended), or keep `{=...}` live in the new entry by default.
6. A template may set kind, title, tags, due, start, end, value, done
   (recommended); not the day or the level.
7. Tables and lists rendered only, Freeze later on a tap (recommended), or
   written into the body from the start.
8. Search, MCP and the crew see raw text, a server evaluator only if asked
   (recommended), or plan slice 5 now.
9. The list's snippets raw (recommended), or computed from slice 2's cache.
10. The slices as cut (section 9), or template inputs before queries.
