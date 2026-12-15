# Demo: snooze a question to any date

For the journal's owner, who answers Number One's questions from the
phone, the console and the deck.

Seed: test/questions_ui.py's scratch server with made-up questions
(never the owner's journal). Pictures at 390x844 (phone, touch) and
1280x800 (desk), the snooze section of questions_ui.py.

1. Later on a card: 1 hour, 3 hours, Tomorrow 9:00, and the date-and-time
   field with Snooze (AC-1).
2. A choice: the card leaves at once, the toast says until when, with
   Undo (AC-1).
3. The Later row unfolded, each with when it is back, and Now (AC-7).
4. The field, tomorrow 9:00 to start from (AC-1).
5. A past time refused: under the field and in the toast; nothing written
   (AC-3).
6. A date ahead: "next back Thu 17 Dec, 10:30" (AC-7). Still snoozed
   after a reload, from the row (AC-4, questions_ui.py).

By voice (tests.js): "snooze this question until next Monday" is Monday
09:00; "for two weeks"; "15 January at 10"; words that are no date are
refused (AC-2, AC-3). The deck leaves a snoozed question unsaid
(deckboot.js, AC-5).

The page: report "oq-snooze-any-date demo",
`reports/2026/12/oq-snooze-any-date-demo-2-24f979c6.html` (after the visual review; "oq-snooze-any-date demo (2)").

## Release notes

Open questions: Later now snoozes a question until any date and time:
pick it in the field beside 1 hour, 3 hours and tomorrow 9:00, or say
"snooze this question until next Monday" (a day alone is 9:00). A time
already past is refused. The snooze is kept on the question itself, so
the phone, the console and the deck all hide it until then; it comes
back early if the question's text changes.
