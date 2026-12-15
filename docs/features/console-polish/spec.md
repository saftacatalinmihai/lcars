# Spec: the console's edges, finished like its middle

"The pane" is the list pane (`#list`). "Nothing held" is a device with no
row on screen: no mirror, no cached rows, a first visit. "The chip" is
the header's status (`#hstat`). "Raw words" are exactly these, scanned
for in the page's text by the checks: "Failed to fetch", "Load failed",
the fake API's failure body ("boom"), "base url", "basic auth",
"localStorage", "vectors" and "scripts/". "Refused" is a 401 or a 403, as
today. Second pass, after the critique (REVISE, its six changes). Fixtures are made up: the
server `https://journal.example`, the login `sam`.

## Acceptance criteria (EARS, 3-10)

- AC-1: WHEN a load starts with nothing held (the first, or one started
  by Retry) THE SYSTEM SHALL draw, in the same frame, the pane's loading
  state: the Standby mark and the line "Reading the journal", with no
  button; the first rows, or a failure, replace it. With rows held the
  pane keeps its rows.
- AC-2: IF a load fails with nothing held, for any cause but a refused
  login, THEN THE SYSTEM SHALL show one state in the pane and no toast: a
  title ("No link" when no answer came, "Server error" when the server
  answered and did not refuse), one sentence naming the server's host
  and what to try, and the buttons Retry and Settings; the chip reads the
  title's words; no raw words on the page, the raw cause and the status
  kept in `console.warn` for a diagnosis.
- AC-3: IF a load fails with rows held THEN THE SYSTEM SHALL keep the
  rows and say the failure once, as a toast in AC-2's sentence, with the
  chip and the `console.warn` as in AC-2; no raw words.
- AC-4: IF the server refuses the login (401 or 403) with nothing held THEN THE SYSTEM
  SHALL open the sign-in dialog with the refusal said inside it, above
  the fields, as an alert ("The server refused this user and password"),
  and no toast over the form; the dialog's sign-in fields read Server,
  User and Password and the note under them "Kept in this browser only",
  on every opening.
- AC-5: WHEN the journal holds no row at all (none live, none deleted,
  the server's count 0) and no search or filter narrows the list THE
  SYSTEM SHALL show the pane's first-run state: the title "Nothing
  written yet", one line saying how to begin by this device (the key on
  a desk, the foot's New on a phone), and the button "Write the first
  entry", which opens a new entry as New does; and the header SHALL show
  no "deleted" and no "newest" chip. A journal holding any row (only
  deleted ones, only locked Secret ones) and a search or filter matching
  nothing keep today's state and chips.
- AC-6: WHEN Statistics is opened on a journal with no entry THE SYSTEM
  SHALL show one state, "Nothing to count yet" with one line, and no
  chart, legend or fetch offer; and Reports' empty line SHALL be one
  sentence without raw words (one string check, no staged view).
- AC-7: WHEN the owner says "computer, try again" (or "retry") THE SYSTEM
  SHALL press the Retry that is showing (AC-2's, else the current
  toast's) and, with none showing, refuse with a hint and reload nothing;
  "sign in" SHALL be an alias of the existing "settings" order. The
  feedback is in the same frame (AC-1's state, the dialog).
- AC-8: WHILE AC-2's "No link" state or AC-5's state is up, with a long
  host (`https://journal.a-rather-long-subdomain.example`), at 393x852
  with a finger and at 1280x800, THE SYSTEM SHALL keep the page no wider
  than the screen, every button of the state 44px each way under a
  finger, and axe's findings unchanged.

Appended after the go, on the owner's word ("also the everyday flows:
reading, writing entries, filters, tags"), from a second survey of those
flows at both sizes (156 pictures, each fault confirmed on a crop):

- AC-9: WHEN a list row's entry has tags THE SYSTEM SHALL draw, on a
  phone, its first tag and the rest as a count ("garden +2"), the kind's
  name whole beside them (short of room the tag gives way first, with an
  ellipsis: QA's BUG-2); on a desk the tags cut with an ellipsis inside the
  row, the row's date still on it. The row's title attribute names them all.
- AC-10: WHILE the editor is open on a phone THE SYSTEM SHALL draw the
  heading's letters whole (no descender shaved) and a heading too long
  for its line cut with an ellipsis when it is not being typed in.
- AC-11: WHEN the reader shows an entry with tags THE SYSTEM SHALL show
  them in its header as chips in the tags' colours; a tap on one shows
  the list narrowed to that tag (the reader left on a phone), with a
  toast saying how many entries carry it.
- AC-12: WHEN quick capture is open THE SYSTEM SHALL keep Open editor,
  Cancel and Capture in the dialog's foot, under the kinds and the tags,
  and show the Ctrl/&#8984;&#9166; hint only on a device with keys; the
  kind SHALL be said once, by its lit chip in the kind's name, the field
  that holds its slug opened by "+ kind" (and open for a kind no chip has).
- AC-13: WHILE a filter is on THE SYSTEM SHALL offer "Clear filters" in
  the phone's filters drawer, beside its count, doing what the list's own
  Clear filters does (a toast with Undo); with none on it is not shown.
- AC-14: THE SYSTEM SHALL say "1 entry mentions" for one; show no key in
  the palette's rows on a touch screen; draw a picker's group headings
  in the heading face, smaller than the rows they head; show no stray
  "…" after the live count in a phone's header; and draw the year heat
  map's weekday labels whole. With no link the header's outbox capsule
  and red alert SHALL say "no link", the pane's own title, and on a phone
  an alert that says the link alone gives way to the capsule (QA's BUG-3).

Left for an order of their own (the survey's, in the H3 Report; the
owner's word at H3): the editor's save state said twice on a phone,
Details' zone note and the regex error's wording. Folded in at H3:
BUG-3 (AC-14) and quick capture's kind as a slug over its chips (AC-12).

Each is checked by a line in lcars-ui/test/tests.js or a functional test
on a scratch server, its message carrying `AC-n`: AC-1 to AC-7 in
tests.js (the fake API held, failing by cause, refusing, answering
nothing); AC-8 by `test/targets.py` and `test/axe.py` walking the no-link
and the first-run states only (the server-error state is the same
markup, the loading state has no button). ui-rules.md's "Every touched view has its
states" names the tests.js block as the list's check.

## States

- Empty: AC-5 (the journal), AC-6 (Statistics, Reports); an empty search
  is unchanged (the "Keep" list).
- Loading: AC-1.
- Error: AC-2 and AC-3 (no link, server error), AC-4 (login refused).
- Offline: AC-2 with nothing held; AC-3 with rows held, the outbox and
  its chip as now.
- Done: the rows, as now.
- The phone and the desk: AC-8.
- The spoken order: AC-7; New, reload and settings keep theirs.

## Out of scope

The Config dialog's title, order and sections; its other labels; a
first-run tour; any motion; the chats and the deck; Tasks', the month's
and the planner's empty states (they read well today); the everyday
views' known small faults in TODO.md.
