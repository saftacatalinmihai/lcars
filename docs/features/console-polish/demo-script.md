# Demo: the console's edges and everyday flows, polished

- **For whom, and the goal**: the journal's owner, and a person meeting
  the console for the first time. Each step shows main's page (before)
  beside the branch's (after), at 393x852 with a finger and at 1280x800.
- **Seed**: shots.py's fake API over synthetic rows (made-up titles,
  tags and a server named `lcars.test`), made to hang, fail, refuse or
  answer nothing for steps 1-5; never the owner's journal.

## Steps

1. Open the console on a device holding nothing, the server slow -> the
   pane shows the Standby mark and "Reading the journal" instead of a
   black field (AC-1) - `01-loading.png`
2. The server does not answer, then answers with an error -> one state
   in the pane, "No link" or "Server error", one sentence naming the
   server, Retry and Settings, no red toast, no browser's words (AC-2) -
   `02-no-link.png`, `02-server-error.png`
3. The server refuses the login -> the Connection dialog opens with the
   refusal said at its top; its fields read Server, User, Password, and
   the note "Kept in this browser only" (AC-4) - `03-login-refused.png`
4. Open an empty journal -> "Nothing written yet", how to begin on this
   device, "Write the first entry"; the header shows "0 live" alone
   (AC-5) - `04-first-run.png`
5. Open Statistics, then Reports, on that journal -> one plain line
   each, no empty ring, no "entry vectors", no script's path (AC-6) -
   `05-stats-empty.png`, `05-reports-empty.png`
6. Scroll the list to rows with tags -> a phone shows the first tag and
   a count ("family +11"), never stubs; a desk cuts the tags with an
   ellipsis, the date still on the row (AC-9) - `09-row-tags.png`
7. Edit an entry with a long title -> the heading's letters are whole
   and the title ends in an ellipsis (AC-10) - `10-editor-heading.png`
8. Read an entry with tags -> its tags are in the header, in their
   colours, on a line of their own; a tap narrows the list to one
   (AC-11) - `11-reader-tags.png`
9. Open quick capture; on the phone, open the filters with one on ->
   Open editor, Cancel and Capture are in the dialog's foot; the drawer
   offers Clear filters beside Show (AC-12, AC-13) - `12-capture.png`,
   `13-drawer-clear.png` (phone)
10. On the phone: the palette, the tag picker, Statistics' year, the
    header -> no keys in the palette's rows, the picker's headings in
    the heading face, "Wed" whole, no stray "…" after the count (AC-14)
    - `14-palette.png`, `14-picker-heads.png`, `14-heat.png`

AC-3 (a failure over rows held: one toast with Retry), AC-7 ("computer,
try again") and AC-8 (44px, the width, axe) have no picture of their
own: tests.js, targets.py and axe.py hold them.

## The pictures

The published page is titled "console-polish demo", at
`reports/2026/12/console-polish-demo-fcff04ff.html`. No picture is
committed.

## Release notes

- A first load shows the Standby mark and "Reading the journal".
- A failed load is said once, in plain words, with Retry and Settings;
  "computer, try again" presses the Retry showing.
- A refused login is said inside the Connection dialog, whose fields
  read Server, User and Password.
- An empty journal says "Nothing written yet" and offers the first entry.
- A list row's tags read "garden +2" on a phone; the reader shows an
  entry's tags, and a tap on one narrows the list.
- The editor's heading is no longer shaved or cut mid-letter; quick
  capture's buttons are at its foot; the phone's filters have Clear
  filters.

## Known limits

Not checked on an iPhone. The editor's save state is still said twice on
a phone, and Details' zone note and a bad regex's error keep their
wording: each is left for an order of its own. Folded in after the
pictures were made (no picture of their own): with no link the header
says "no link" once on a phone (QA's BUG-3), and quick capture names
its kind by the lit chip, the field behind "+ kind".
