# The yeoman's title on write

Status: built (the captain's order of 5 Nov 2026, through Number One).
Code: `lcars_titler.h`, the page's "yeoman's title" block (`ytHtml`), the
skip in `scripts/lcars_linker.py`. Tests: `test/titler.py`, a section of
`test/tests.js`, `ScanTitles` in `scripts/test_linker.py`.

## What it does

An entry with no title of its own (empty, or the server's `HTTP Entry`)
that reaches about 25 words gets a suggested title within seconds, however
it was written. It shows by the title as "Yeoman suggests: <title>", with
Apply and Dismiss. "Computer, suggest a title" asks now, under the
threshold too; "apply the title" and "dismiss the title" are the buttons.

## The rules

- **Nothing is written onto the entry by the server.** The suggestion is a
  `crew_yeoman` entry of its own, titled `Title for #<id>`, holding the line
  `title <id> to <title>`: the shape `YEO_RE` reads, so the yeoman's box, its
  ledger and `crew_tool.py` need nothing new. No schema change.
- **Apply is the captain's own save**, from the page: the row read again,
  refused if it has a title of its own, then a PATCH with `if_modified`, so a
  write in between is a 412 and the strip says so. Undo puts the old title
  back if the row still holds what Apply set (`set` in the ledger).
- **The title alone.** The line carries no `<day> - `: that prefix is the
  linker's applier's, for what it titles, and the applier never reads this
  line. A report's line that does carry one (a yeoman's, by hand) has it
  taken off for the strip and for Apply (`ytArg`).
- **Dismiss is for good**, kept in the report's ledger fence. Only "suggest
  a title", said aloud, asks again.
- **A title he typed is never touched**: the server refuses a titled row
  (409), and a heading typed, saved or not, hides the strip at once.
- **A Secret entry's text never reaches a model.** The row's classification
  is read first, by the thread and the route alike (403). An entry raised
  after a suggestion: each wake of the thread deletes every `Title for #<id>`
  row whose entry is classified, whatever became of it, and blanks its text,
  since the title was drawn from words the raise took out of the journal. A
  dismissal goes with it, so an entry lowered again can be suggested for
  again. With the titler off, nothing sweeps; the page shows no Secret
  entry a strip either way.

## What runs, and how often

One `claude -p` on haiku, as `POST /quick` runs one: no tools, no MCP, no
session, the system prompt replaced, the entry and the titles of its kind's
newest entries as data, inside tags the text cannot close.

| limit | value |
|---|---|
| runs at once | 1 |
| gap between the thread's runs | 10 s |
| runs an hour, the route's included | 30 |
| timeout | 20 s |
| settled before a look | 4 s untouched |
| how far back it looks | entries changed in the last 48 hours |
| runs per entry | 1 per server start, remembered before the run |

With the hour's cap spent the thread waits for the cap's own end or the next
change, whichever comes first, instead of looking again every 2 s: a change
still wakes it, because the Secret sweep runs on each wake. claude's stderr is
left as the server's own, the service journal: it must never share stdout's
pipe, where a warning breaks the JSON read from it.

The memory is not kept across a restart: at worst one more run for an entry
that named nothing. An entry with a proposal, in any state, is never run
again. `LCARS_TITLER=0` turns off the thread and the route; so does
`LCARS_CHAT=0`, and the thread does not start where claude is not found.

## Who may ask

The owner's login only: `lcars_logins.h` refuses the limited logins
`/titler/`, a run of claude being on the captain's bill, as `/quick`.

## The nightly crew

The linker's scan does not flag `needs_title` for an entry a yeoman proposal
titles, in any state, so a dismissed title is not replaced at 23:12. An entry
under the threshold, or older than 48 hours, is still the linker's. The
nightly yeoman counts neither these proposals nor the placeholders.
