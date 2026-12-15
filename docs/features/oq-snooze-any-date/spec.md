# Spec: snooze a question to any date

## Acceptance criteria (EARS, 3-10)

- AC-1: WHEN the owner opens Later on a question's card THE SYSTEM SHALL
  offer, beside 1 hour, 3 hours and Tomorrow 9:00, a date-and-time field
  and a Snooze button; a future choice snoozes the question at once (the
  card gone, the counts lowered, a toast with Undo) in the same frame.
- AC-2: WHEN the owner says or picks in the palette (a row opening the date field; typed words are voice's) "snooze this question
  until <words>" or "... for <span>" THE SYSTEM SHALL read the words with
  the app's date parser and snooze the top question until that time; a
  date with no time is 09:00 in the captain's zone.
- AC-3: IF the time is in the past, or the words read as no date, THEN THE
  SYSTEM SHALL write nothing, keep the question in the list, and say why
  in a visible message (the toast, and under the field on the card).
- AC-4: WHEN a question is snoozed or woken (Now, Undo) THE SYSTEM SHALL
  keep the snooze on the question's own row (start_date and end_date the
  time it is back, value_int its content_length then plus one), written with the
  guarded PATCH, and its own write shall not wake it.
- AC-5: WHEN another device's sync brings a snoozed row THE SYSTEM
  SHALL leave its snoozed questions out of the list, `oqCount`,
  `no1Asks` and the deck's readings and HUD, as before.
- AC-6: WHEN a snoozed question's text changes after its snooze (a new title or tags alone do not wake it), or its
  time passes, THE SYSTEM SHALL bring it back, as before.
- AC-7: WHEN the Later row is unfolded THE SYSTEM SHALL show each one's
  return as "Mon 15 Dec, 09:00" in the captain's zone (the folded row
  keeps "next back ..." in the same form for one beyond tomorrow).

## States

Empty (no question: the order refused); error (a refused write: the
question back in the list, a toast with Retry); offline (the outbox carries the write); the
phone and the desk; the spoken order and the palette.

## Out of scope

Recurring snoozes, a notification when one comes back, snoozing other
kinds, any server change.

H1 (Number One): option C, the row; no migration of lcars.oqSnooze.
Review round 1: the mark is the text's length, not a stamp (the snooze's own write moves the stamp); a question's value_int is never a reading (the page, the deck, /metrics).
