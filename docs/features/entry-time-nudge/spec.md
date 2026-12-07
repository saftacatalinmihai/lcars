# Spec: an entry's start and end, nudged in place

Written on the captain's decisions (idea-brief.md, "Decisions" 1-5,
2026-12-03), each named by its criterion, and revised on the critic's
REVISE (critique.md, "Required changes" 1-6). Fixtures are made up: an
entry "Workshop notes" with `start_date` 09:10 and `end_date` 10:00
local, one with no start or end, one with a running timer (a start, no
end), and a locked Secret entry with a start and an end.

Slice 1 is AC-1 to AC-7. The spoken nudges are slice 2 (below), built
after slice 1 has been used.

## Acceptance criteria (EARS)

- AC-1 (the doors): WHEN the owner taps the time on the reader's header,
  presses the sheet's key, picks its palette row ("Change the times") or
  says "computer, change the times" (alias "set the times") with an
  entry open in the reader, THE SYSTEM SHALL in the same frame open the
  time sheet for that entry from the row in memory, writing nothing, on
  its Start tab (on Written when the entry has no start; decision 1);
  WHEN the editor is open, the same key, row and order SHALL open
  Details on the Start pane instead, never the sheet; IF no entry is open
  THEN THE SYSTEM SHALL say "no entry is open" (a toast, and spoken for
  the order) and write nothing. The order is in the help panel (`VCMDS`)
  and matches no other order whole (`vMatch`). (Checked: tests.js: each
  door, the tab chosen, zero requests on open, the editor's pane, the
  refusal, the order through `vMatch`.)
- AC-2 (the layout): WHEN the time sheet is open, THE SYSTEM SHALL show
  tabs Start, End and Written, each with the local time as a big readout
  and its day in words, the span's length, a fine slider centred on the
  time as it was (an hour either side), the steps −1d −3h −1h −15m −5m
  +5m +15m +1h +3h +1d (decision 3) in a grid of −/+ pairs, now, clear
  on Start and End, and a Stopwatch button that opens today's stopwatch
  (`openWatch`); on a phone (393x852, touch) as a bottom sheet with
  every control at least 44px each way, no field under 16px, and the
  page no wider than the screen; on a desk (1280x800) as `frame()`'s
  dialog. Escape and Back SHALL close it, writing any burst still
  pending. (Checked: tests.js; lines in `test/targets.py`,
  `test/keyboard.py` and `test/axe.py` with the sheet open, at both
  sizes.)
- AC-3 (a move and its write): WHEN a step is tapped, the slider moved or
  a wheel turned, THE SYSTEM SHALL in that frame show the new time, its
  distance from where it began ("−15m from 09:10") and the length in the
  sheet, and the reader's header (`.rdwhen`) SHALL read the written time
  followed by the span, "09:10–10:00" (an end on another day with its
  day; a start alone "from 09:10"), both painted from the sheet's draft,
  the row in memory and the list left untouched until the write lands;
  during a slider drag THE SYSTEM SHALL repaint at most once per
  animation frame, only the sheet's own controls and `.rdwhen` (never the
  list, never the editor's pickers), and send no request while the slider
  is held; THE SYSTEM SHALL write the burst as one `patch()` about 600 ms
  after the last move, or when the sheet closes, with no Save button
  (decision 2), carrying only the columns that changed and `if_modified`.
  A move in the sheet SHALL never arm the editor's autosave. (Checked:
  tests.js with the fake API counting requests and `armAutosave` calls;
  a perf.py scenario: a 60-step drag on the sheet at the phone's size
  over 4000 rows, p99 ≤16.7ms, zero requests while held.)
- AC-4 (the answer): WHEN the PATCH lands, THE SYSTEM SHALL clear the
  sheet's saving mark, update the row and the list from the server's
  answer, and offer Undo in a toast, which puts back the values the burst
  began from unless the row changed since (then left as it is, and said);
  IF the server answers 412 THEN THE SYSTEM SHALL redraw the sheet from
  the server's row and say it was changed elsewhere, writing nothing; IF
  the network is down THEN `patch()` SHALL queue the write in the outbox
  and the readout SHALL read "waiting to send" until it is sent; IF the
  write fails otherwise THEN THE SYSTEM SHALL mark the readout "not
  saved" in red with Retry, the moved value kept on screen. Every toast,
  notice and spoken read-back SHALL name the entry by `calName` or
  `#id`, never a Secret entry's title. (Checked: tests.js against the
  fake API's 200, 412 and 500, and on the locked Secret fixture the
  toast's text; `test/offline.py`, a line with the sheet.)
- AC-5 (the hold): WHEN Start is moved on an entry with an end, THE
  SYSTEM SHALL move Start alone, End unchanged and the length shown anew
  (09:10–10:00, −15m on Start: 08:55–10:00, "1h 5m"); IF a step, the
  slider, a wheel or now would carry Start past End THEN THE SYSTEM SHALL
  stop it at End and mark that step's chip (the readout, for the slider
  and wheels) as held, in that frame; IF a move would carry End before
  Start THEN THE SYSTEM SHALL stop it at Start, marked the same way. No
  PATCH SHALL carry an end before its start; a zero length is allowed
  (decision 4). (Checked: tests.js: +1h on Start of the fixture held at
  10:00 and its chip marked, −1h on End held at Start, the PATCH's body.)
- AC-6 (empty and clear): WHEN the entry has no start, THE SYSTEM SHALL
  read "not set" on Start and begin its first step from the written time;
  WHEN it has no end, "no end" on End and its first step from the start,
  so +1h makes an hour-long span (decision 5; the editor's empty start no
  longer begins from now). Clear on End SHALL take off the end alone;
  clear on Start SHALL take off both, its chip reading "clear both" when
  an end exists ("clear" when not), its toast "#id start and end cleared"
  (by `calName` where the entry has one), and one Undo restoring both.
  (Checked: tests.js on the fixture with neither, and clear on Start of
  the 09:10–10:00 fixture: the chip's label, one PATCH, one Undo.)
- AC-7 (the editor): WHEN the editor is open, THE SYSTEM SHALL draw the
  same control in Details' Written, Start and End panes, with the steps,
  holds and empty rules of AC-2, AC-5 and AC-6 and its chips at least
  44px under a finger, and its moves SHALL change the form's fields,
  saved with the entry's own autosave, with no PATCH of their own.
  (Checked: tests.js; `test/editor.py` at 390 and 1280: the chips 44px, a
  drag in the editor's scroller moving the time; `test/targets.py` with a
  Details pane open.)

## Slice 2: the spoken nudges (not built in slice 1)

Each order is one `say` line in `VCMDS`, works on the reader (written as
AC-3) and the editor (the form, as AC-7) alike, does what the matching
step does (held as AC-5, and the hold said), and says the new time; IF
no entry is open THEN it says "no entry is open" and writes nothing. N is
a spoken number.

| Order | Aliases | Does |
|---|---|---|
| start N minutes earlier / later | move the start N minutes earlier / later | Start −/+ N min |
| start N hours earlier / later, start an hour earlier / later | move the start ... | Start −/+ N h |
| start a day earlier / later | move the start a day ... | Start −/+ 1d |
| end N minutes earlier / later | move the end N minutes earlier / later | End −/+ N min |
| end N hours earlier / later, end an hour earlier / later | move the end ... | End −/+ N h |
| end a day earlier / later | move the end a day ... | End −/+ 1d |
| start now | set the start to now | Start = now (held at End on a finished span, and said: "held at the end, 10:00") |
| end now | set the end to now | End = now (held at Start) |
| clear the end | remove the end | End cleared |

Collisions to check through `vMatch`, longest phrase winning and the
whole utterance matched with dictation paused: "start now" against the
stopwatch's "start the timer" and "start the timer N minutes ago" (on a
finished span "start now" moves the start and is held at End; it never
starts a timer there); "end now" against "stop the timer"; "start N
minutes earlier" against the written time's "move the time N minutes
earlier" (`voiceTime`, which keeps its meaning). (Checked: tests.js
through `vMatch` and the orders' functions.)

## States

- **Empty**: no start, no end: AC-6. No entry open: AC-1's refusal; the
  time link exists only on an open entry.
- **Loading**: the sheet opens from the row in memory, no fetch (AC-1);
  between a burst and its answer, the saving mark (AC-3, AC-4).
- **Error**: a 412 redrawn and said, any other failure red with Retry
  (AC-4).
- **Offline**: queued by `patch()`, "waiting to send" (AC-4).
- **Done**: the toast's Undo (AC-4); a running timer keeps its chip and
  STOP, and the sheet's Stopwatch button (AC-2).
- **The phone and the desk**: AC-2's bottom sheet and dialog, AC-7's
  editor, at 393x852 and 1280x800.
- **The spoken order**: AC-1's "change the times"; the nudges in slice 2.

## Out of scope

- The spoken nudges (slice 2, above).
- The planner's sheet and Length chips, the calendar's drag, the date
  grammar's chip, the template sheet's own picker (`tplPkHTML`).
- Recurrence, due dates, time zones other than the viewer's.
- The deck, the CLI, any server change.
- Replacing the native date input or the readout's wheels.
