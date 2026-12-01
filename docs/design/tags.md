# Tags on entries, through the kind field

Status: **built**, all four slices (the server and the CLI; the console,
section 5; bulk edits, Statistics, Logseq and the crew, section 6; the tags row, section 7).

The captain's order of 2026-11-01: "if I add a comma in the kind field and
add more quote-unquote kinds, those become actual tags. The first in the
kind field is the actual kind, the rest, comma separated, are tags. I
should be able to filter by tag and do all the things I can do with kinds,
but aggregated under the tags."

## 1. The model

An entry has **one kind** and **any number of tags**. The kind keeps every
meaning it has (docs/design/kinds.md: the roles, the readings, the crew's
kinds, the logins' gates); a tag adds a grouping across kinds and changes
nothing a kind decides. A `workout` tagged `running` is still a workout to
every feature that reads workouts.

- **Stored** in `entries.tags`, `TEXT DEFAULT ''`, added by
  `EnsureEntryColumn` (`lcars_db.h`) as `start_date` was: an `ALTER TABLE
  ... ADD COLUMN`, no row rewritten; every existing row reads as untagged.
  One comma-joined list with no spaces: `running,outdoors`.
- **Normalised** as the console's kind picker names a new kind
  (`.trim().replace(/\s+/g, "_")`): trimmed, each run of white space one
  `_`, the case kept (`Running` and `running` are two tags, as two kinds
  are). Empty tokens dropped, a repeat dropped, a tag equal to the kind
  dropped (it says nothing the kind does not).
- **Capped**: 64 bytes a tag, 32 tags an entry. Over either, or a control
  byte in a tag, is a **400** and nothing is written: a tag cut short would
  silently become another tag.
- **Read**: every row's JSON (`/entries`, `/entries/<id>`, `/dump`, the
  write answers that return a row) carries `"tags": [...]`, `[]` for none.
  `kind` stays the plain kind, so no reader of `kind` changes.
- **Secret entries** keep their tags in the clear, as their kind: both are
  the row's envelope, not its contents (docs/design/confidential-entries.md).

Why a column and not a side table (`entry_tags(entry_id, tag)`): the list
travels with the row in every read at no join, which is what the page's
mirror, `/dump` and the CLI already consume; a tag filter is one `instr()`
on `,<list>,`; and a journal of a few thousand rows splits for `GET /tags`
in milliseconds. A tag never holds a comma, so the list needs no escaping.

## 2. The kind field rule (the server's, so every client has it)

`POST /entries` and `PUT`/`PATCH /entries/<id>`, `lcars_tags.h`:

| body | kind | tags |
| --- | --- | --- |
| `kind: "workout, running, outdoors"` | `workout` | `running, outdoors` |
| `kind: "workout", tags: ["running"]` | `workout` | `running` |
| `kind: "workout, running", tags: "gym, a b"` | `workout` | `running, gym, a_b` |
| `kind: " workout ,long  run,workout"` | `workout` | `long_run` |
| `kind: "workout,"` | `workout` | none |
| `kind: " spaced kind "` (no comma) | ` spaced kind ` | none (as before tags) |

- A kind with **no comma** is kept exactly as sent, as it always was. With
  one, its first token is normalised as a tag is (a kind typed in "workout,
  running" has no business keeping the space before the comma).
- `tags` is a JSON array of strings, or one comma string; `null` is none.
  The kind's tail comes first, then `tags`, in the order given.
- On **PATCH** the tags a body names (a comma in its `kind`, or `tags`)
  **replace** the list; `tags: []` or `null` clears it. A kind alone
  leaves the list, less a tag equal to the new kind (done in the UPDATE:
  `trim(replace(',' || tags || ',', ',' || ? || ',', ','), ',')`). `tags`
  alone drops one equal to the row's own kind, read by the same UPDATE.
- **The login gates** (`lcars_logins.h`, the patch kinds' gate in
  `lcars_http.h`) read a body's kind with the same `JsonKindField` the
  handlers use, so a comma cannot carry a kind past them: a crew login's
  `journal, crew_x` is kind `journal` (refused), the steward's `settings,
  x` is kind `settings` (refused), `deck_patch, x` needs `X-LCARS-Client`.

## 3. Reading by tag

- `GET /entries?tag=X`, **repeatable**: a row must have every tag given
  (at most 8, a 400 past them); with `kind=` both apply. The value is
  normalised as a write is (`tag=long run` finds `long_run`); `_` and `%`
  are literal (`instr`, never `LIKE`); case counts. `/dump` and `/stats`
  take the same filter, as they take every `/entries` filter.
- `GET /tags[?deleted=1]` answers as `GET /kinds` does:
  `[{tag, count, last_modified_at_utc}]`, sorted by tag, soft-deleted rows
  left out unless asked for. The list is split in SQL (a recursive CTE).

The console's filter (slice 2) is **any of** the tags on, as its kinds
filter is; the server's `tag=` is **all of** them, the narrower question a
script asks. The page filters its own mirror, so it never sends `tag=`.

## 4. lcars-cli

- `new`/`set -k 'workout, running, outdoors'` - the server splits it.
- `--tags 'running, outdoors'` on `new` and `set`; on `set` it replaces
  the list, `--tags ''` clears it.
- `list --tag X` (repeat it: all of them; with `--kind`, both); `stats`
  takes the same filters.
- `tags [--deleted] [--json]`, the table of `GET /tags`, as `kinds` is.
- `get` prints a `tags` line; the `list` table puts them after the title,
  bracketed (`a run  [running,outdoors]`); `--json` carries the array.

## 5. Slice 2: the console (built)

As built: the page keeps no tag state of its own beyond `st.tags` (the
filter): every row's `tags` array comes with `/dump`, the mirror and the
outbox keep it (`OB_FIELDS`), and the editor's hidden `#e_kind` holds the
kind field as `kindField(e)` writes it (`workout, running`). A save sends
that field whole as the kind (the server splits it), and a field with no
comma over a tagged row adds `tags: []`, or the server would keep the old
list (`updateBody`). Before an answer lands the page splits the field the
server's way (`splitKindField`): the chip, an offline row (`obSplitKind`),
a saved-on-the-way-out row (`awayLay`). The counts and the suggestions are
the loaded rows' (`tagRows`), as the kinds' are, rather than `GET /tags`:
the page holds every row already, and works offline. Keys: **Y** the tag
picker, **X** all tags (both free; `#` and `t` were taken). The filter's
URL parameter is `tag`, repeated.

What was asked:

- The editor's kind chip shows the kind, then its tags (`Workout ·
  running · outdoors`); the kind picker's field takes `workout, running,
  outdoors`: after a comma it suggests existing tags for the token being
  typed, *new kind* applies to the first token only, and the chip changes
  at once. Quick capture's kind field the same.
- The filters: a Tags section under Kinds, chips with counts in the
  `kindChip` style, a tap toggles (several on: any of them), Ctrl-click
  keeps one, Find a tag and All tags with keys; the URL and the saved
  filters carry them; the day bars and the counts follow; the palette
  lists tags; voice orders for the filter and for "tag this entry with X".
- List rows show their tags after the kind, small.
- tests.js for the picker, the filter, the saved filter and the URL; the
  manual's 01-write, 02-find and the glossary.

## 6. Slice 3 (built)

- **The pick bar**: one **Tags** button after Kind (`bulkTag(null)`; two,
  + Tag and − Tag, left the phone's foot's six buttons under 44px): a
  picker over the picks' tags first ("n of N"), then the journal's, with
  *new tag* for a name nobody has; a tap adds the tag to every pick, or
  takes it off them all when every pick has it (its row ticked). Spoken,
  Add and Remove are apart (`bulkTag(true|false)`): Remove lists only the
  picks' tags. Each row that
  needs it is PATCHed with its own list plus or minus the one (`tags: [...]`,
  so its other tags stay); the bar's progress line, Retry and the Undo
  (each row's own list back, PUT) are the kind's. Voice: "tag them",
  "untag them"; palette rows under *picked*.
- **Statistics**: a *By tag* section under *By kind* (`statTags`), bars
  with counts and the share of words, each a tag filter; an entry counts
  under each of its tags, so there is no ring (the shares overlap). Absent
  while no entry in scope has a tag. The measurement series and the
  counters stay by kind: a reading's series is its kind, and a counter is
  its title.
- **The Logseq export**: an entry's tags as the block's `tags:: a, b` line,
  right under the block's first line (where Logseq reads a block's
  properties), before the title's text. The export still only adds a block
  missing by its time and kind, so a second run writes nothing, and a block
  written before the entry was tagged keeps none.
- **The chat and the crew**: both list entries through `lcars-cli list`,
  which has taken `--tag` since slice 1; their prompts now name it
  (`lcars_chat.h`, `crew.py`), and `crew_tool.py tags` is a read verb.
  "Computer, what did I tag running this week" is the chat's own
  question, answered with `list --tag running --since ...`: no fixed
  phrase is needed.

## 7. Slice 4: the tags row (built)

The captain's order of 2026-11-02: "writing by hand the kind then comma
then tags is bad UI. I want a better way to add tags with autocomplete
while keeping the original kind." The comma stays as a power path (the
server's rule and the kind picker's comma mode are unchanged); it is no
longer how a tag is added.

```
 ┌ Heading ─────────────────────────────┐
 │ [WORKOUT ▾] [UNCLASSIFIED]           │  the kind chip: the kind alone
 │ [running ×] [outdoors ×] [+ TAG]     │  #edtags, .kc chips in each tag's colour
 └──────────────────────────────────────┘
 + TAG → "Tags for this entry" (openPicker, stay):
   [ type a tag…             ]
   WITH WORKOUT   running 12 ✓ · gym 4
   EVERY TAG      rain 3 · travel 9
   long_run       new tag             (a word nobody has used)
                               [Done]
```

- **The kind chip** (`#edkind`) says the kind alone; a tap is the kind
  picker, which opens on the kinds (never on the comma'd field) and keeps
  the tags when a kind is taken.
- **The tags row** (`#edtags`, `paintEntryTags`) under the meta row: each
  tag a `.kc` chip in `kindColor(tag)` reading `running ×`; one tap takes
  it off (a toast with Undo), the chip gone in the same frame. Last, a
  `+ tag` chip (`.kcmore`). The row is the hidden `#e_kind`'s tail
  (`kindField`), which stays the form's one store of kind and tags, so the
  dirt, the draft, the autosave and voice's undo work unchanged.
- **The picker** (`openEntryTags`, key **+**, "computer, add a tag"): the
  page's picker kept open. Rows are the journal's tags with counts
  (`tagRowsFor(kind)`): under *with <kind>* the ones most used on this
  kind, then *every tag*, the rest by use. One on the entry is ticked; a
  tap toggles it, the query is emptied for the next, and the note line
  says what the entry has. A typed word nobody has used is the *new tag*
  row (normalised: `long run` is `long_run`); ⏎ takes the row under the
  cursor. **Done** (the picker's Close) or Escape ends it; each tap was
  already applied.
- **The save** sends the kind and the tags apart (`updateBody`: `kind`
  when the kind moved, `tags: [...]` when the list did; `createRow` the
  same), so a kind is never a comma string on the wire from the editor.
  The outbox splits a body's `tags` as before (`obSplitKind`).
- **Quick capture**: under its kind chips, `#qc_tags`: the most used tags
  for the kind in the field (`tagRowsFor`, `QC_TAGS` of them) as toggle
  chips, lit when on, and `+ tag`, which opens a text field in place
  with the tags as its suggestions (a dialog cannot open the picker over
  itself); ⏎ or a suggestion taken adds the chip. The capture sends
  `tags` beside the kind; the kind is remembered, never the tags.
- **Keys**: Tab walks the chips as buttons (kind, classification, each
  tag, + tag); **+** opens the picker from the reader or the editor.

## 8. Not in scope

`#hashtags` typed in an entry's text stay text. A later slice may offer to
promote one to a tag.

## 9. Tests

`lcars-ui/test/tags.py` (~40s, a scratch server and CLI): the column on an
older journal, the rule and its refusals, PATCH's replace, the filter,
`GET /tags`, the gates, the CLI.
