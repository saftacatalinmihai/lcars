# BUG-4: the refusal under the field is under the toast on a phone; a past year not said

Severity: Nit

## Steps
1. Phone (390x844), Open questions, a card's Later, the field set to
   01/01/2001 09:00, Snooze.

## Expected
The line under the field readable (AC-3: "under the field on the card"),
and a date in another year said with its year.

## Actual
The toast at the foot sits over the card's `.oqerr` line, which is
below the field at the bottom of the screen; the toast and the line say
"that time has passed: Mon 1 Jan, 09:00" - no year, so 2001 reads as
this coming January (`oqUntil` never writes a year; the Later row's
"back Fri 15 Jan, 09:00" for a snooze a year ahead has the same gap).

## Evidence
Picture 5-later-past-refused.png from `questions_ui.py --shots`.

## Suspected layer
index.html: `oqUntil` (no year), the card's scroll on a refusal.

## Resolution

Fixed in part: a date outside this year now carries its year ("Mon 1 Jan 2001, 09:00"). The toast covering the line under the field is left alone: the toast says the same words.
