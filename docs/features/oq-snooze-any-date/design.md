# Design: snooze a question to any date

Number One's H1 answer chose option C: the snooze lives on the question's
own row. Two values are needed: when it comes back, and when it was
snoozed (the comes-back-when-written rule compares the row's stamp with
the snooze's, so that its own write does not wake it).

## The row

| column        | snoozed                           | not snoozed |
|---------------|-----------------------------------|-------------|
| start_date    | back at, UTC `YYYY-MM-DD HH:MM:SS` | ""          |
| end_date      | the same                          | ""          |
| value_int     | content_length + 1 at the snooze  | 0           |

- `end_date` equals `start_date` because a start with no end reads as a
  running stopwatch (`watchRunning`). This is also how CalDAV writes a
  timed reminder: a block of no length.
- Snoozed: `start_date` is in the future and `value_int` is still
  `content_length + 1`. A change to the text (Number One appending, the
  captain editing) wakes it. A stamp was the first try: the snooze's own
  PATCH moves it, so it needs the client clock against the server's (and
  the test API stamps 2099).
- One guarded PATCH (`patch()`) per tap. The local row is changed first,
  so the card leaves in the same frame. A failure puts the columns back
  and says so in a toast with Retry.

## H1's checks

1. Readers of `start_date` on a `task_no1`/`task_crew` row:
   - Planner blocks, the overdue alert, the morning brief and the weekly
     review already leave out the crew's kinds (`crewWritten`,
     `captain_task_kinds`).
   - The calendar's schedule (`calSchedIndex`, used by the month and day
     grid and the quick answer's day) shows crew rows when crew entries
     are shown. Fixed with one line: an open ask is skipped.
   - The hygiene lint's "past due by a week" (`hygiene_findings`). Fixed
     with one line: the asks are skipped.
   - The linker measures only gym logs; Grafana metrics never read the
     column.
   - CalDAV: every `task_*` kind is a Reminders list, so a snoozed
     question shows in Reminders dated at its back time. Left as is and
     flagged: it means "back then", and excluding it is a C change.
2. no1.py and engineer.py never read `start_date`, `end_date` or
   `value_int` on an ask.
3. The owner's login PATCHes any row; the answer already PATCHes
   `task_no1` content and done.

## Reuse map

- AC-1, the field: `oqPickHtml` gets a `datetime-local` and Snooze. The
  wall time is read in the captain's zone with `tzWall` and `rtZone`.
- AC-2, the words: `oqSnoozeSaid` reads them with `dateGrammar` (whole
  phrase). "for N units" becomes "in N units"; until/till/to are dropped;
  a day with no time is 09:00 (`tzWall` in `rtZone`). The existing `{*}`
  orders stay; a new palette row opens the picker with the field focused.
  The palette's rows cannot read typed words.
- AC-3, the refusal: one `oqSnoozeAt(id, ms)` refuses a past or NaN time
  with a toast (vRefuse when spoken), and `oq.err` puts the words under
  the field.
- AC-4 and AC-5, the store: `oqSnoozedIn(e, now)` reads the row. Gone:
  `OQ_SNOOZE_KEY`, `oqSnoozes`, the marks' pruning, and the deck's
  localStorage read; the deck's `oqSnoozed(r)` reads the row too.
- AC-6, waking: `oqSnoozeArm`'s timer runs over the rows.
- AC-8, the form: `oqUntil` gives "14:30" today, else "Mon 15 Dec,
  09:00" in `rtZone`, through `rtWhenFmt`.

## Forecast

About +60 net page lines, +2 in Python, about 10 per criterion, under the
123 budget. No new header, block, ADR, sw.js or classified hunk: no red
flag for H2.
