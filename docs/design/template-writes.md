# Templates that make several entries, and change another - design

Status: **built**, both slices (2026-11-11, Chief O'Brien; "As built:
slice 1" and "As built: slice 2" below). What is left is slice 3, each on
the captain's word. The captain ticked section 10 on 2026-11-11, every recommendation,
with his words: nothing knows about any one kind (open: and days: are plain
arguments of latest(), any kind, no window built in); a change sets any
field the editor and PATCH take (start, end, due, title, value, done, tags,
kind), never the text, the level or a delete; `append:` later (his Q3).
It builds on
docs/design/variables.md 7 (templates with inputs) and
docs/design/template-calls.md (templates that call templates, built
0.396.0 to 0.398.0).

The captain's ask, in made-up kinds (his own words name his household):
can a template make several new entries at once, an end of a rest for
several kinds together (`rest` and `bo_rest`)? And can a template change a
value of another entry, setting the end time of the rest that was started
when the end is logged?

Examples here are made up: kinds `rest`, `ana_rest`, `bo_rest`, a
household's evening rest logged one entry per person per night.

## 1. The case, and what the data already says

A rest is **one entry per night per person**: made at bedtime with its
start (`start_date`), and the *same* entry's end (`end_date`) set in the
morning. Closing two of them to one wake time is two edits by hand today.
Some nights were never closed at all.

The combined template of template-calls.md's shape,

```
input:: k choice(rest|ana_rest|bo_rest) "Who" = rest
input:: which choice(start|end) "Start or end" = start
input:: when time "When" = now
kind:: {=k}
start:: {=if(which == "start", when)}
end:: {=if(which == "end", when)}
```

makes, on "end", a **second entry holding only an end time**: a shape no
other rest entry has. A chart, a sum of hours or a "last night" reading
would have to pair the two again.

### Choice 1: what "end" does

| option | what it writes | verdict |
|---|---|---|
| **(a) close the open one** | nothing new: the end time set on each picked person's latest rest that has a start and no end | **recommended** (Number One's lean, and mine): one entry per night, as the data already is; both people in one tap |
| (b) a second "end" entry, and the change | a new end-only entry per person, and its end copied onto the start one | two rows for one night, one of them redundant the moment the change lands |

With (a), the rest's morning is one template:

```
title:: Rest end
input:: who choices(rest|ana_rest|bo_rest) "Who" = rest, bo_rest
input:: when time "Woke" = now
each:: who
make:: no
change:: latest(kind: who, open: yes, days: 2), end: when
```

and the evening's another (`each:: who`, `kind:: {=who}`, `start::
{=when}`): two tiles, or the combined one with `make:: {=which ==
"start"}` (section 3). Using it: a tap, the sheet (Who, two ticked; Woke,
now), Fill, and the confirm sheet of section 4:

```
 ┌ REST END ─────────────────────────────────┐
 │ change 2 entries · nothing saved yet      │
 │ ☑ rest      started 22:15   end – → 06:30 │
 │ ☑ bo_rest   started 20:05   end – → 06:30 │
 │ [ Cancel ]                    [ Save 2 ]  │
 └───────────────────────────────────────────┘
```

The two powers the captain asks for are still worth having, as the means
to (a) and beyond it: section 2 makes several, section 3 changes another.

## 2. Several entries from one template

### Choice 2: how

| option | shape | verdict |
|---|---|---|
| **(a) a ticked input, made once per tick** | `input:: who choices(a\|b\|c) "Who" = a, b`, then `each:: who`: the whole template (its setters, its `change::` lines, its body) is filled once per ticked value, `who` that one value each time | **recommended**: his case exactly; one template text, no copies; the sheet shows it as buttons he already knows |
| (b) a list of drafts | the body split by a `---` line into several entries, each with its own header | for "a plan of five different entries": a different need, and `---` is a Markdown rule line (it already means something in his text) |
| (c) several `use::` lines | a wrapper using the one-person template once per person | template-calls.md chose one `use::` per template; several would need a rule for whose title wins |

- **`choices(a|b|c)`**: the same options as `choice(...)`, drawn as the
  same hued buttons (0.395.0), each a toggle (`aria-pressed`), any number
  lit; a default lists the lit ones, comma-separated (`= rest, bo_rest`).
  None lit holds Fill: "pick one at least". Its value, read outside
  `each::`, is a list (`len(who)`, `join(who, " and ")`).
- **`each:: who`**: one per template; it names a `choices` input (else a
  header error: "line 4: each needs a choices input: who is a choice").
  Inside a pass, `who` is the one value; `each.n` (1, 2, ...) and
  `each.of` (the count) are there for a title ("Rest 2 of 3").
- **Order**: the ticked values in the input's own order, never the order
  tapped.
- **A cap**: 12 passes. More is a header error at Fill; nothing is made.
- **With `use::`**: a caller may fix a `choices` input (`who: rest, bo_rest`,
  or quoted); `each::` is read from the merged chain, the caller's over the
  callee's.

## 3. A template that changes another entry

### Choice 3: the line

**Recommended: `change:: <which entry>, <field>: <value>, ...`**, a header
line, as many as wanted, in the list shape `use::` and `q()` already take.

```
change:: latest(kind: who, open: yes, days: 2), end: when
change:: #4211, done: yes
change:: [[Garden plan]], tags: +sown
```

- **Which entry** (one, always):
  - `latest(kind: ..., ...)`, the query of variables.md 5, with one new
    argument, **`open: yes`**: a start and no end (`open: no`, both set).
    `days: 2` keeps it to yesterday and today, so a night never closed a
    week ago is never the one changed.
  - `#id`, or `[[Title]]` by `byTitle`, as the language reads them.
  - `q(...)` is refused ("change takes one entry: use latest(...)"): a
    change to every row a query finds is a bulk edit, and the page has its
    own for that, with its own confirmation.
- **Which fields**: `start`, `end`, `due` (as `start::` and `due::` set
  them, variables.md 7), `title`, `value`, `done`, and `tags` (a `+tag`
  adds, a `-tag` takes off, a bare list replaces). Optional: `append:
  "text"`, a line added at the end of its text, through the existing
  `POST /entries/<id>/append` (choice 7). **Never** the text replaced or
  cut, the kind, the day, the level, and never the entry deleted.
- **A value** by use::'s rule: a bare word the word, a name of one of the
  template's inputs that input, quotes for text, else an expression in the
  template's scope; `it` is the target (`end: it.start + 8h`).
- **`make:: no`** makes no entry of its own; `make:: {=which == "start"}`
  makes one only when it is true, so the combined template of section 1
  stays one template:

  ```
  input:: who choices(rest|ana_rest|bo_rest) "Who" = rest
  input:: which choice(start|end) "Start or end" = start
  input:: when time "When" = now
  each:: who
  make:: {=which == "start"}
  kind:: {=who}
  start:: {=when}
  change:: {=if(which == "end", latest(kind: who, open: yes, days: 2))}, end: when
  ```

  A `change::` whose target is worked out to nothing on purpose (the
  `if` above) is no change, said nowhere; one whose `latest(...)` finds
  nothing is section 5's "none open". Two wrappers (`use::`, `which:
  end`) then give the two tiles. Without `make::` a template makes its
  entry, as today.

### The counts

The live journal, 2026-11-11, read only through the crew login
(`crew_tool.py list --content --json`, paged; 20,591 rows). "The
captain's" (5,090) leaves out the crew's, Number One's, releases, reports,
settings, patches and recipes; "imports" (1,818) are the Logseq,
Capacities and NotePlan rows. A key counts at a line's start (after a list
marker or a quote, as Logseq writes them).

| candidate | all rows | the captain's | imports |
|---|---|---|---|
| **`change::`** | **0** | **0** | 0 |
| **`each::`** | **0** | **0** | 0 |
| **`make::`** | **0** | **0** | 0 |
| `update::`, `edit::`, `set::`, `modify::`, `patch::`, `close::`, `closes::`, `target::` | 0 each | 0 each | 0 each |
| `for::`, `foreach::`, `repeat::`, `per::`, `create::`, `new::`, `then::`, `also::`, `after::` | 0 each | 0 each | 0 each |
| **`choices(`** | **0** | **0** | 0 |
| `many(`, `multi(`, `ticks(` | 0 each | 0 each | 0 each |
| `pick(` | 4 in 4 | 0 | 0 (crew messages) |
| `{=change(`, `{=each(`, `{=set(`, `{=close(`, `{=update(`, `{=make(`, `{=edit(` | 0 each | 0 each | 0 each |
| `open: yes` | 0 | 0 | 0 |
| `{=` at all | 557 in 175 | 13 in 3 (2 templates, 1 log) | 0 |

As for `use::`, none can change an old entry's meaning: these lines are
read only in a template's header (`tplParse`), and the journal has 4
templates, none with such a line. **No `{=` form is proposed**: a button
in any entry that runs a writing template is template-calls.md's
`{=use([[Rest end]], who: rest)}`, unchanged.

`change::` over `update::`, `edit::`, `set::`: it says what happens to the
other entry in his words ("change the latest rest: end at when"); `set::`
reads as setting this entry's own field, which `start::` already does;
`close::` fits only the rest case. `each::` over `for::` and `repeat::`:
a plain word, no programmer's loop.

## 4. The save: the confirm sheet, and Undo

A template that makes more than one entry, or changes any, cannot open in
the editor. **Recommended (choice 4): after Fill, a confirm sheet** (the
`.tplin` dialog's next page, the same tokens) listing every write:

- **Each entry to be made**: its kind, title and the fields set
  ("**new** ana_rest · Rest · start 21:10").
- **Each field to be changed**, before and after, of a named entry
  ("bo_rest, started 20:05: **end** – → 06:30"); a tap on the row opens
  the entry in the reader beside it (desk) or over it (phone), the sheet
  kept.
- **A tick per row**, all ticked; unticking leaves that one out.
- **One button**, "Save 3" (the count of ticked rows), and Cancel,
  Escape and Back writing nothing. Nothing is written without that tap.
- **A template making exactly one entry and changing none** opens the
  editor as today: nothing changes for the four templates he has.
- **Making one and changing one** (an evening's start that also closes
  yesterday's day log, say): the sheet, with the new entry's row offering
  **Open after saving**.

### The writes

- **The order**: the changes first, then the made ones, one request each,
  in sight: each row turns "saving..." on the tap (the standing rule:
  feedback in the same frame), then ✓ or its failure in place with Retry.
- **A change is a guarded `PATCH /entries/<id>`** with `if_modified` set to
  the row's `last_modified_at_utc` as the sheet read it: a row edited
  since (on the phone, by the crew) is a 412, said on its row ("changed
  since you opened this: read again"), with Retry reading it afresh and
  showing the new before. The planner's `planWrite` is the model.
- **A made entry is a `POST /entries`**, as Save makes one, through the
  outbox (offline it queues as any new entry does).
- **Offline**: the changes need the server's answer to their guard, so
  the sheet says "offline: the changes wait for the connection" and holds
  Save while any change row is ticked; made-only templates save as today.
- **No transaction**: a failure leaves the others written, each row saying
  which; the toast says "2 of 3 saved · Retry". Choice 6 is the batch
  route that would make it all or nothing.

### Undo

- **The toast**: "Rest end · 2 changed · Undo", for the toast's 8 s; and,
  for **10 minutes** after, the palette's "Undo the last template" and
  the voice's "undo the template" (section 8), so a wrong "now" seen at
  breakfast is still one order away. One record, the last run only, in
  memory (lost on a reload; never in localStorage: a Secret target's old
  values must not outlive the page).
- **How**: a made entry is deleted as the page's Delete does it (the
  row's `deleted` flag, a soft delete); a changed field is PATCHed back
  to its old value with `if_modified` set to what the save wrote, so an
  edit since is never undone over ("bo_rest changed since: left as it is", as the planner says
  it). An appended line is taken off only if it is still the text's last.

### How it fits template-calls.md's one-tap save

Template-calls left open a one-tap save with Undo (its choice 6: `save:
yes` on a `use()` button). It is this sheet without the sheet: the same
write path and the same Undo record. **Recommended (choice 5): the sheet
always, for now**; then, on his word, `save: yes` on a `use()` button (or
in a template's header) skips the sheet when nothing in it needs
attention (every change found, none several, none Secret-locked) and goes
straight to the toast with Undo and the stamp shown ("Rest end · rest,
bo_rest end 06:30 · Undo"). A sheet with a "none open" or a 412 always
shows, `save: yes` or not.

## 5. None open, several open

- **None open** (the `latest(...)` finds no rest of that person with a
  start and no end in the window): the row says so and is unticked,
  "ana_rest: nothing open since yesterday". **Recommended (choice 8):** it
  offers **Pick...**, the person's last 5 entries of that kind (open or
  closed, with their start and end) to choose from; never a new entry made
  in its place (that is the end-only shape of section 1). Saving the rest
  goes on without it.
- **Several open** in the window (a nap and the night, or a start logged
  twice): **the latest** (recommended), with the row saying "1 more open:
  started 13:10" and Pick... to change to it; not a question first: the
  latest is right nearly always, and the other is one tap away. Open
  entries older than the window are never looked at.
- **The target moved** between the sheet and Save: the 412 of section 4.
- **The same entry changed twice** in one run (two `each` passes landing
  on one row): one row in the sheet, the later value, said "set twice".

## 6. Secret

Variables.md 7's rules and template-calls.md 5, over the writes:

- **A plain template cannot see a Secret entry**: `latest(...)` and
  `q(...)` leave them out (variables.md 5), and `#id` or `[[Title]]` of
  one is "not found", as `{=#id.x}` is. So it finds "none open", and the
  sheet says no more than that: nothing of a Secret row read or shown,
  not even that it is there.
- **A Secret template** (anywhere in its chain), while locked:
  `tplLocked`'s toast with Unlock, no sheet, nothing read; Fill and Save
  ask again (a vault that locked while the sheet was open drops the sheet
  with the toast).
- **A Secret template, unlocked**, makes Secret entries (as today) and may
  change **Secret entries only**: a change it would write into a plain
  entry is refused on its row ("a Secret template changes Secret entries
  only"), since its values may carry Secret words into a plaintext row.
  Recommended (choice 9); the other way, a Secret template changing a
  plain row's dates only, is possible but a rule to remember.
- **Changing a Secret entry**: its start, end, due and done stay plain
  columns (confidential-entries.md 3), and its tags their own, a PATCH as
  any; its title and value are in the envelope (with the text, 2a), so the
  page re-seals it unlocked (the editor's own path) and sends the envelope; append is
  refused for a Secret row by the server (409), and so in the sheet.
- **The sheet and the Undo record** hold a Secret row's before and after
  in memory only, and drop them when the vault locks (the Undo then says
  "locked: unlock to undo").
- **The leak test** (classified_ui.py): a plain template whose `change::`
  names a Secret row's title, the vault locked and unlocked: the sheet's
  HTML, the toast, every request, localStorage and IndexedDB hold none of
  its words.

## 7. The server

**No server, schema or route change is needed.** Every write is an
existing route the page already uses: `POST /entries` (with the keyless
twin guard, `HandlePostEntryDeduped`, would fold two identical keyless
creates within 2 s into one; the sheet sends an `Idempotency-Key` per row,
so two passes alike are two rows and a retried one is never a third), `PATCH
/entries/<id>` with `if_modified`, `DELETE /entries/<id>` for Undo, and
`POST /entries/<id>/append`.

**Choice 6, the captain's**: a batch route (`POST /entries/batch`, one
SQLite transaction, all or nothing) would make a run atomic and one round
trip. Not recommended: a run is two to a dozen writes the sheet shows one
by one, and a half-saved run is visible and retried from its rows; a new
route is C, a test, and a second path into the guards (the logins, the
Secret rule, the dedupe) to keep in step.

## 8. Voice

- **Running it**: "new from template rest end" (`tplSaid`, as today) opens
  the sheet; the inputs as any field (the choices buttons by "tick bo
  rest", "untick ana rest", new orders while the sheet is open, matched
  against the shown options); "fill" goes on to the confirm sheet, which
  is read aloud when the order came by voice: "Change 2: rest, end 6:30;
  bo rest, end 6:30. Say save or cancel."
- **On the confirm sheet**: **"save"** (alias "save them", "confirm"),
  **"cancel"**; then the same toast, spoken: "Saved: 2 changed."
- **Undo**: **"undo the template"** (alias "undo the last template"), the
  palette's row; plain "undo" stays the microphone's (`voiceUndo`).
- **A button in an entry**: template-calls' "press {*}", unchanged.
- To check with `vMatch`: "tick {*}" and "untick {*}" against the editor's
  task orders; "save" against the editor's own "save" (the sheet is a
  dialog: its orders win while it is open, as the template sheet's date
  orders do).

## 9. Slices

1. **Change another, and the sheet** (about 45 minutes): `change::` with
   one target (`latest` with `open:`, `#id`, `[[Title]]`), `make::`, the
   confirm sheet (rows, ticks, before and after, "saving..." and ✓ per
   row, 412 and Retry, offline held), the writes, Undo (toast, palette, 10
   minutes), none open and several open with Pick..., the Secret rules,
   the voice orders. Tests: `test/vars.js` (the parse, each header error,
   `open:`, the target found, none, several, a Secret row unseen from a
   plain template); `test/tplsheet.py` (the confirm sheet at 390 and 1280,
   a save through the fake API's PATCH with `if_modified`, a 412, Undo);
   classified_ui.py's leak test; targets.py and axe.py on the sheet. The
   manual's "Templates with inputs" gets the rest example.
2. **Several entries** (about 30 minutes): `choices(...)` (the toggles,
   the default, "pick one at least"), `each::`, `each.n` and `each.of`, the
   cap, through `use::`. Tests: vars.js (two passes, the order, the cap, a
   fixed `choices` from a wrapper), tplsheet.py (two toggles lit, one
   tap, two rows in the confirm sheet).
3. **Later, on his word**: `save: yes`, the sheet skipped (choice 5); the
   batch route (choice 6); `append:` (choice 7, could join slice 1: about
   10 minutes more).

Slice 1 alone closes one person's rest per tap; with slice 2 both in one.

## 10. Open choices for the captain

1. Ending a rest **closes the open entry** (recommended), or makes a
   second "end" entry and copies its end onto the start one.
2. Several entries by **a ticked input made once per tick**, `choices(...)`
   and `each::` (recommended); or a body split into drafts by `---`.
3. The change as a header line **`change:: latest(kind: who, open: yes,
   days: 2), end: when`** (recommended: no collision in 20,591 rows), and
   `make:: no` for a template that makes nothing; or `update::` /
   `edit::`.
4. **A confirm sheet** listing each entry made and each field before and
   after, one tap to save, nothing written without it (recommended); one
   entry and no change still opens the editor as today.
5. **The sheet always for now**, `save: yes` later to skip it when
   nothing needs attention (recommended); or the one-tap save from the
   start.
6. **No new server route**: one write per row, each shown, a failure
   retried from its row (recommended); or a batch route, all or nothing (C
   and a schema-free new route: the captain's).
7. A change may set start, end, due, title, value, done and tags, never
   cut text or delete (recommended); also **`append:`** a line, yes or no.
8. **None open**: the row unticked, "nothing open since yesterday", with
   Pick... from the last five (recommended); **several open**: the latest,
   the other named (recommended), or ask each time.
9. A Secret template changes **Secret entries only** (recommended), or
   also a plain entry's dates.
10. Undo for **10 minutes** by the palette and "undo the template", 8 s
    in the toast (recommended); or the toast's 8 s only.
11. Slices: change and the sheet first, then several (recommended); or
    several first.

## As built: slice 1 (2026-11-11)

Page code only (`lcars-ui/index.html`, "a template that writes"): no
server, schema or route change; every write is a route the page already
used.

- **The parse** (`tplChangeArgs`, `tplParse`): `change::` lines into
  `P.changes`, `make::` into `P.make`; every fault a header error in the
  sheet of errors ("change takes one entry: use latest(...)", "a change
  never replaces an entry's text", "the level is the vault's, never a
  template's", "a template never deletes an entry", "append: is not built
  yet", an unknown field with the list, a field given twice, start with
  due, value with value_int or value_float, make:: not yes or no, make::
  twice). `tplChain` merges the callee's changes then the caller's, the
  caller's `make::` over the callee's.
- **The fields**: `start`, `due` (both `start_date`), `end`, `title`,
  `done`, `tags` (`+a` adds, `-b` takes off, a bare list replaces; the
  kind's own name dropped, as the server does), `kind` (a slug), and the
  value three ways: **`value`** sets both columns (`value_float` the
  number, `value_int` its whole part, as `value::` does for a new entry),
  **`value_int`** and **`value_float`** each alone.
- **`open:`** is a key of `q()` and so of `latest()` (`VAR_Q_KEYS`): yes,
  a start and no end; no, both. `days:` as before; no window built in.
- **The run** (`tplWrites`): `tplDraft` fills the template (it now
  returns its inputs as filled), `make::` is worked out in that scope,
  each `change::` (`tplChangeRow`) finds its entry and works out its
  columns with `it` the entry (`tplChangeCols`). One made row and no
  change opens the editor (`tplOpen`) as before; nothing at all is a
  toast.
- **The sheet** (`tplRunOpen`, `.tplsave`): the rows of section 4, the
  kind by its name in its colour, the title a button opening the entry
  (`tplPeek`: beside on a desk, the dialog widened; over the rows on a
  phone, "Back to the list"); none open and several open with Pick...
  (the kind's last five, as the template may see them).
- **The writes** (`tplRunSave`, `tplRowWrite`): changes first, each
  `PATCH` with `if_modified`; a 412 "changed since you opened this: read
  it again", Retry reading it (`refetchInto`) and showing the new before,
  ticked for Save; a made entry `POST` with its own `Idempotency-Key`;
  offline, Save held while a change is ticked. All saved: the sheet closes
  and the toast says "<template>: 1 changed, 1 made" with Undo; else the
  sheet stays, each row saying with its own Retry, and no toast over it
  (the reviewer's read: a state said once).
- **Undo** (`tplUndo`): the toast's, the palette's "undo the last
  template" while it lasts (`TPL_UNDO_MS`, 10 minutes), the voice's "undo
  the template". In memory only. `tplLockWatch`, from `refresh()` (which
  the vault's lock runs), closes a Secret run's open sheet and lets go of
  a Secret row's old title and value in the record (its plain columns
  still put back; said on Undo).
- **Voice**: "save" (the editor's order, which hands over to
  `tplSaveSaid` while the sheet is open: a phrase belongs to one order),
  "save them", "confirm", "cancel" (only while the sheet is open), "undo
  the template" / "undo the last template". A template opened by voice
  reads its sheet aloud (`tplRunSaid`) and the save ("Saved: 1 changed.").
- **Not built in slice 1**: "Open after saving" on a made row; a
  `{=if(...)}` target whose `latest()` finds nothing is silent (only a
  bare `latest(...)` says "nothing open"); the peek shows the text as
  text.
- **Tests**: `test/vars.js` (`varsTplWrite`), `test/tplsheet.py` (the
  check sheet at 390 with touch and 1280: a save through the fake PATCH
  with if_modified and the POST's key, a 412 and Retry, Undo from the
  toast and from the palette, none open and Pick..., Escape), and
  `classified_ui.py` (a plain template naming a Secret row, locked and
  unlocked).

## As built: slice 2 (2026-11-11)

Page code only again (`lcars-ui/index.html`, the templates block and "a
template that writes"); no server, schema or route change.

- **`choices(a|b|c)`** (`tplInput`, `tplValue`): its options as a
  choice's, each once; its value a list, the ticked ones in the input's
  own order, never the order tapped; none is "pick one at least", one not
  among them says the ones there are. A default lists the lit ones
  (`= a, c`); with none, none is lit. Read outside `each::` it is a list
  (`len()`, `join()`).
- **The toggles** (`tplFieldHTML`, `tplChsMount`, `tplChsSet`): the choice
  row's buttons and hues (`.tplseg`, plus `.tplchs`), each `aria-pressed`,
  in a `role="group"` labelled by the input; the hidden field holds the lit
  ones comma-separated, which is what Fill reads. None lit at Fill: the row
  red-edged (`.tplchs.bad`), "pick one at least" under it, its first button
  focused; a tap that lights one clears it.
- **`each::`** (`tplParse`, `tplEachCheck`): one per template; it names a
  `choices` input asked on the sheet or fixed by a caller, else a header
  error ("each needs a choices input: k is a choice", "... zz is not an
  input", "each is given twice", "each names a choices input"). The merged
  chain's, the caller's over the callee's.
- **The passes** (`tplWrites`): the ticked values from the sheet, or from a
  first draft when a caller fixed them; more than `TPL_EACH_MAX` (12) a
  fault at Fill (on the input's row; a fixed list's in the toast), nothing
  made. Each pass a `tplDraft` with the input the one value and `each.n`,
  `each.of` beside it in the inputs (`varEval`'s member case reads
  `each.n` from them; a fixed list is not put back over a pass's value).
  Every pass's changes, then every pass's made entries, in the one sheet;
  two passes landing on one entry one row, the later value, "set twice".
  Each row keeps its pass's scope (`r.ctx`) for Pick... and Retry. Each
  made row its own Idempotency-Key. One Save, one Undo record.
- **One pass, one made, none changed**: the editor, the pass's own draft
  (`R.open`).
- **`use::`** (`tplUseArgs`): `k: a, b` - a bare word after a fixed word
  goes on its list - or `k: "a, b"`; checked by the callee's rule.
- **Voice**: "tick {*}" (alias "light {*}") and "untick {*}" ("unlight
  {*}") while a sheet with a choices row is open (`tplChsSaid`, matched
  against the shown options as "choose {*}" is); "tick the first task"
  stands down while it is open, so the sheet's wins.
- **The sheet's line** under its title says "entries from <template>:
  nothing is saved until you tap Save" for a template that writes, and has
  lost its middle dot (rule:dots, which targets.py saw once the inputs
  sheet was one of its views).
- **Not built**: a made row does not say which pass it came from but by
  its title (`each.n` is there for that); a "set twice" row read again by
  Retry or re-aimed by Pick... is worked out in its last pass's scope only;
  options past the eighth repeat the first hue; a `use()` in a body fills
  its callee once, `each::` ignored there; the sheet read aloud names a
  made entry by its kind, not its title.
- **Tests**: `test/vars.js` (`varsTplEach`: the parse, the default, none
  lit, the order, the list outside `each::`, each header error, three and
  two passes with `each.n` and `each.of`, the cap, a wrapper fixing the
  list bare and quoted, two passes on one entry, every pass's changes then
  its made entries, the sheet's toggles, Fill held, tick and untick, one
  Save and one Undo through the fake API, a Secret template's passes);
  `test/tplsheet.py` (at 390 with touch and 1280: the toggles 44px, one
  tap lighting a second, tick and untick by voice, a row per pass, two
  POSTs with their own keys, the toast, Undo of the run, none lit);
  `targets.py` and `axe.py` see the choices sheet. A plain template's
  passes reach no Secret row by the same path as slice 1's, which
  `classified_ui.py` already covers.
