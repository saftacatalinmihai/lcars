# BUG-2: the reader's header shows the start twice, and mid-burst the second copy reads the old start

Severity: Low. Found by QA (exploratory, the walk's pictures), 2026-12-03.

## Steps

1. Chromium at 393x852 (touch) or 1280x800, an entry with `start_date`
   09:10 and `end_date` 10:00 on its written day, done, open in the reader.
2. Read the header (`#rd_meta`).
3. Tap the time, then −15m on Start, and read the header again before the
   write lands.

## Expected

AC-3: the header reads the written time followed by the span
("09:10–10:00"), painted from the sheet's draft while a burst is
pending - one reading of the start, the moved one.

## Actual

The new span in `.rdwhen` and the older amber start chip of `flagSpans`
(`localOf(start_date).slice(5)`, "09-25 09:10") are both drawn, so the
start is shown twice; on the phone the chip wraps to a line of its own.
Mid-burst `.rdwhen` follows the draft but the chip does not, so the two
disagree until the write lands:

    phone meta mid-burst: 'PERSONAL LOG\nFri 25 Sep, 10:0008:55–10:00\ndone\n09-25 09:10'
    desk meta mid-burst:  'PERSONAL LOG\nFri 25 Sep, 10:0008:55–10:00\ndone\n09-25 09:10'

## Evidence

- The QA probe's `#rd_meta.innerText` after one −15m step (above), and its
  pictures phone-reader.png / phone-moved.png / desk-saved.png (the header
  "09:10–10:00 done 09-25 09:10" on the phone, "08:55–10:00 done 09-25
  08:55" on the desk once saved).
- Code: `paintReadMeta` puts `rdWhen(tsRow(e))` and then `flagSpans(e)`,
  whose last part is the start chip (index.html, `flagSpans`, "When an
  entry is *for* something ... Shown as local month-day and time"); the
  chip was written for the list, where it is the only reading of the
  start. `tsPaint` repaints `.rdwhen` alone.

## Suspected layer

The page (`lcars-ui/index.html`, `paintReadMeta`/`flagSpans`): the
reader's header should leave out `flagSpans`' start chip now that
`.rdwhen` carries the span (the list keeps it). Not caught by tests.js,
which reads `.rdwhen` alone.

## Root cause

`paintReadMeta` draws `flagSpans(e)`, whose last part is the amber start
chip, written for the list rows (and the day view, the stack's cards),
where it is the only reading of the start. T3 put the span into the
reader's `.rdwhen` (`rdWhen`, `spanWords`), so the header read the start
twice; `tsPaint` repaints `.rdwhen` alone from the sheet's draft, so
mid-burst the chip kept the row's old start. The chip carried nothing the
span lacks: its colour said "scheduled", its title the start and end,
both now in `.rdwhen`'s words.

## Fix

`flagSpans(e, reader)`: the reader's header (`paintReadMeta`) passes
`true` and gets no start chip; the list, the day view and the stack keep
it. Regression checks in tests.js ("the span in words", "the time sheet")
read the whole `#rd_meta`: the start once, and mid-burst no old start.
Both failed before the fix (got 2 and 1).
