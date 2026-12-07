# Idea brief: an entry's start and end, nudged in place

The captain's order (2026-12-03): "fix setting the start and end time in
the ui of an entry editing it. i used to have a slider and buttons for plus
or minus a few minutes or hours or day. i want this back and have a
designer design a great ui for this from ui ux and performance in mind.
make sure you keep the design principle of every user interaction has an
immediate feedback to the user. i want to be able to quickly edit the
start or end time even if not in edit mode like when clicking the time
link in the entry header."

- **Problem** (1-3 sentences): the slider and the ± buttons still exist,
  but only inside the editor's Details fold, three taps from an entry
  (Edit, Details, the Scheduled chip; the end's chip not even drawn until a
  start exists), with chips under a finger's 44px; and the one time on
  the reader's header, the link he taps, opens the stopwatch, which can
  only start, stop, resume or clear a timer and offers a bare
  `datetime-local`, never a nudge. So moving a start or an end by a few
  minutes is a trip into the editor or a typed timestamp, and the spoken
  nudges move only the written time.
- **Who**: the journal's owner, on a phone (393x852, touch, one hand) or
  a desk (1280x800, mouse and keys), reading an entry or editing it.
- **The job it does**: from the reader's time (and from the editor),
  one tap opens a small time control for the entry's Start and End (and
  Written): a big local readout, a fine slider centred on the time as it
  was, a row of minus and plus steps, now and clear. Every move shows in
  the same frame; the write follows by itself, with Undo.
- **Success measure** (one you can check): on a scratch server, an entry
  whose start is 09:10 and end 10:00 is opened in the reader at 393x852;
  the time link, then −15m on Start, then +1h on End, show 08:55 and 11:00
  and "2h 05m" in the frame of each tap, and the row reads
  `start_date`/`end_date` moved by exactly those amounts after one PATCH
  each burst, with Undo putting both back; "computer, change the times"
  opens the same sheet. (The spoken nudges, "computer, start 15 minutes
  earlier" and "computer, end an hour later", are slice 2: spec.md.)
- **Constraints**: a feature's data is journal entries (no schema change:
  `start_date`, `end_date` and `created_at_utc` are the existing columns,
  UTC text, written through `PATCH /entries/<id>`, which already takes
  `if_modified`); every action gets a voice order (`VCMDS`) plus a key or
  a palette row, and immediate feedback (the readout and the header in the
  tap's frame, a saving mark, the failure where the value is, with Retry);
  nothing writes an entry without a tap or a confirmation (each step,
  drag or spoken order is that tap; opening the control writes nothing);
  ui-rules.md (44px targets under a finger, 16px inputs, the type scale's
  tokens, "Every drag has a button": the slider's every move is also a
  step chip or a key); a slider drag holds 60 fps at p99 on perf.py's
  4000-row journal and sends no request while held; the manual's pages
  (01-write.md "Change when it happened", 05-tasks.md "Time something")
  follow the console.
- **Non-goals**: a new calendar or date picker (the day stays the native
  `<input type="date">` and the readout's wheels); recurrence, due dates
  and the date grammar's chip (date-grammar.md); the planner's sheet and
  its Length chips (planner.md, days not minutes); the calendar's drag;
  the deck; the CLI; time zones other than the viewer's own; a server
  change.
- **Assumptions**:
  - A1: one control, two homes. The reader's time sheet and the editor's
    Details panes draw the same control (today's `pickerHTML` family
    grown, not a second copy as `tplPkHTML` is). In the reader its moves
    are written to the server; in the editor they go to the form's fields
    and save with the entry's own autosave, so the two never both write.
  - A2: on a phone the control is a bottom sheet (the planner's sheet
    look); on a desk `frame()`'s dialog, as `openWatch` uses (the
    critic's cut: no anchored panel). Escape and Back close it first.
  - A3: a burst of moves is one write: the PATCH goes ~600 ms after the
    last move or when the sheet closes, carrying only the columns that
    changed and `if_modified` (the row's `last_modified_at_utc` as read),
    so another device's change is a 412, redrawn and said, never written
    over. One Undo per write, putting back the values the burst began
    from (planner.md's rule: skipped and said if changed since).
  - A4: answered by the critic: the reader-side write is the shared
    `patch()` (code-rules.md, "A guarded change goes through the shared
    one"), which carries `if_modified`, returns the server's row on a 412
    and queues an offline write in the outbox, shown as waiting to send.
    Not `planWrite`'s GET-then-PUT.
  - A5: the running timer's chip and STOP stay as they are, and the
    stopwatch stays reachable: a Stopwatch button in the sheet opens
    today's dialog (`openWatch`).
  - A6: the existing spoken nudges of the written time ("move the time N
    minutes earlier", "set the hour to N", "back to the original time",
    `voiceTime`) keep their meaning; the new orders name "start" or "end".
  - A7: an end on a different day from its start is shown with its day;
    an end on the same day shows the time alone (as `paintDet` does).
- **Open questions**: none. The five asked were answered by the captain
  on 2026-12-03 (below, "Decisions"); the rest are A1-A7.

Examples are made up, never the owner's names or data.

## What is there today (archaeology)

Read from `CHANGELOG.md`, the code and its comments, and the design docs.
`git log -S`/`-G` could not be run in this seat (no shell); the
CHANGELOG's entries, which every commit carries, give the history below,
and the builder can confirm it with `git log -S PICK_STEPS --
lcars-ui/index.html` and `git log -S 'class="eddet"'`.

**The history of the picker.** It was never removed; it was folded away.

| Version, date | What happened |
|---|---|
| 0.84.0, 2026-09-30 | `start_date` and `end_date` get `created_at`'s picker: date field, ±1d, a time-of-day slider, a local readout, "built from one template and one set of handlers" (`pickerHTML`, `mountPicker`, `PICKERS` = `dt`, `sd`, `ed`); "every picker's chips go both ways now: −/+15m, 1h, 3h and 24h" (`PICK_STEPS`). The end's hint carries the length and "⚠ ends before it starts". |
| 0.103.0, 2026-10-04 | "The time in the reader opens a stopwatch" (`openWatch`, `watchPaint`, the `.rdwhen[data-watch]` button `paintReadMeta` draws): start from when written, now, or a `datetime-local`; Stop writes `end_date`. This is the time link he taps today. |
| 0.106.0, 2026-10-05 | The slider made fine: centred on the time as it was, an hour either side, quadratic (`FINE_X`, `FINE_MIN`, `fineOff`, `pickFine`, `fineTo`), "+7m from 10:30"; the readout's hour and minute invisible `<select>`s (the phone's wheel, `pickClock`); voice "five minutes earlier", "set the hour to nine", "back to the original time" (`voiceTime`, the written time only). |
| 0.183.0, 2026-10-14 | Editor review P6 (docs/design/editor.md): the three always-open pickers (~560px each, the phone's form three screens tall) fold into **Details**, shut by default; each picker opens behind its chip (`dc_dt`, `dc_sd`, `dc_ed`, `detPane`, `paintDet`), one at a time; the end's chip hidden until a start is set. This is when the slider and buttons left sight. |
| 0.315.1, 2026-10-24 | UI review slice 2: 44px hit areas for the reader's date and stopwatch buttons; the editor's `.dtpick .mini` chips are not among the grown ones (only the template sheet's are 44px, `.tplin .dtpick .mini`), and `test/targets.py` does not open a Details pane. |
| 0.394.0, 2026-11-10 | The template sheet copies the picker for its date and time inputs (`tplPkHTML`, `tplPkStep`, `tplPkFine`, `tplPkSaid`): ±15m, ±1h, now, 44px chips, by voice while the sheet is open. |

No bug in the editor's picker was found by reading: `applyPicker` writes
the UTC field, marks the body dirty and arms the autosave; tests.js
(lines ~226-243) and `test/editor.py` (Details, "Add a time") cover it.
The build should confirm on a phone that the slider drags inside the
editor's scroller (not run here).

**How an entry's times are set today.**

- **The editor** (docs/design/editor.md P6): Details, under the media
  ribbon: Written (`dc_dt`), Scheduled as two chips (`dc_sd` → `dc_ed`),
  each opening its `.dpane` with the UTC text field (authoritative) and
  the picker: `<input type="date">`, −1d/+1d (`shiftDays`, calendar days
  over DST), the readout with its wheels (`pickClock`), the fine slider
  (`fineTo`), now, −/+15m, 1h, 3h, 24h (`shiftMinutes`, elapsed time),
  clear on start and end. A blank end's first step starts from the start
  (`pickerBase`); a blank start's from now. `applyPicker` → `syncPickers`,
  `paintDet`; the save is the editor's (autosave 3 s, `save()`).
- **The reader's header**: `paintReadMeta` draws the kind badge, then
  `.rdwhen` (the written time, `relStamp`), which opens the stopwatch;
  a running timer adds `watchChip` (elapsed, STOP). The stopwatch writes
  by `watchWrite`: a PUT of `start_date`/`end_date`, `refetchInto`,
  `calWrote`, a toast with Undo; no GET first, no `if_modified`.
- **Voice**: "move the time N minutes earlier/later", "set the hour to N",
  "back to the original time" (`voiceTime` → `shiftMinutes("dt")`,
  `pickClock`, `fineTo`: the written time); "start the timer", "... from
  when it was written", "... N minutes/hours ago", "stop the timer", "the
  stopwatch"; the front door's field setter (`fdoorFieldSet`, start/end
  as a date). No spoken nudge of a start or an end.
- **The date chip** (docs/design/date-grammar.md, `dateGrammar`,
  `dtgSync`, `dtgDoor`): a task heading's typed date becomes its due (in
  `extra_ical`) or start, written with the save; not a nudge.
- **The planner's sheet** (docs/design/planner.md 5, `planWrite`,
  `planUndo`, `planRetry`): Start, End and Length chips in days; a GET
  first (another device's change redrawn, not written over), then a PUT
  of the changed columns, the block marked saving, Undo in the toast, a
  failure red-edged with Retry. The model for a reader-side write.
- **The calendar's drag** (`calMove`, `calWrote`): moves the written
  time, GET first, with a confirm.
- **The API**: `PUT`/`PATCH /entries/<id>` (`HandleUpdateEntry`,
  lcars_http.h) is a partial update; `start_date`/`end_date` are UTC
  text (`NormalizeStoredTimestamp` takes ISO 8601 with an offset);
  `if_modified` (optional for the owner) is compared in the UPDATE's own
  WHERE: a row changed since is a 412, a deleted one a 409. The server
  stores an end before its start without complaint; only the page can
  catch it.

## Decisions

The captain's answers (2026-12-03) to the five questions asked at intake.

1. **What the reader's time link opens: the time sheet.** Start, End and
   Written as three tabs, opening on Start (on Written for an entry with
   no start), with a Stopwatch button in it for today's timer dialog
   (`openWatch`). The header gets no separate Start and End chips.
2. **Save by itself, with Undo.** In the reader each burst of moves saves
   itself about 0.6 s after the last one, with Undo in a toast and no Save
   button; in the editor the moves save with the entry, as today.
3. **The steps: ±5m, ±15m, ±1h, ±3h, ±1d.** −1d −3h −1h −15m −5m +5m
   +15m +1h +3h +1d (3h back, as the old picker had it; no 1m steps), plus
   now, clear on Start and End, and the fine slider an hour either side,
   minute by minute near the middle.
4. **Start moves alone.** Moving Start leaves End where it is, and the
   length changes. Start stops at End (never after it): a step, the
   slider, a wheel or "now" that would carry it past End leaves it at End,
   and the step's chip (or the readout, for the slider and wheels) shows
   it was held. End likewise stops at Start, never before it. A span of
   zero length is allowed; an end before its start is never written.
5. **An entry with no start: from when it was written.** The first step on
   an empty Start begins from the written time (so "−15m" on an
   unscheduled note is a quarter of an hour before it was written); the
   first step on an empty End from the start (+1h gives an hour-long
   block). Today the editor begins an empty start from now; this changes
   it.
