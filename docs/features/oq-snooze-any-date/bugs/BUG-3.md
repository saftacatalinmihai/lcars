# BUG-3: a snooze that ends by itself stays on the row (Reminders shows it overdue)

Severity: Low

## Steps
1. Snooze a question for 1 hour (or snooze it, then Number One appends
   to it).
2. Let the hour pass (or the append land): the card is back in the list.
3. Look at the row (`GET /entries/<id>`) or at the question in Apple
   Reminders (every `task_*` kind is a CalDAV list).

## Expected
Once the question is back, nothing of the snooze is left that another
reader takes for a date: the row as before the snooze, as Now and Undo
leave it.

## Actual
`start_date`/`end_date` keep the time it came back and `value_int` the
old mark: nothing clears them when the time passes or the text changes
(`oqSnoozeArm` only re-arms the timer; `oqWake` returns early since the
row no longer reads as snoozed, so Now/Undo cannot clear it either).
Through CalDAV (DTSTART/DUE <-> start_date/end_date) Reminders shows
the open question as overdue from then on; the entry editor shows it a
Start and an End.

## Evidence
Code reading: index.html `oqSnoozeArm`, `oqWake` (`if (!e ||
!oqSnoozedIn(e)) return;`); lcars_caldav.h's header comment (every
kind under the task kind is a list, DUE from start_date/end_date).

## Suspected layer
index.html, "open questions" (no clearing write when a snooze ends);
docs/design/questions.md says Reminders shows the snooze while it runs,
not after.

## Resolution

Deferred (Low): clearing the columns when a snooze runs out would be a write nobody tapped. An answered or woken question is out of every count and reading (the ask kinds are left out of the readings and the calendar), and Reminders showing it overdue matches its being back in the list. Noted in TODO.md.
