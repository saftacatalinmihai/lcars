# Open questions: the shape of an ask

Number One's questions (`task_no1`, `no1.py escalate`) and the crew's
urgent asks (`task_crew`) are answered in the console's Open questions
(`openQuestions`, `./questions`, key `!`). Since 0.279.0 the page splits an
ask written in this shape into its questions, each answered on its own, and
one Send closes it (`oqParse` in `lcars-ui/index.html`).

```
title:   Pins and the old view            (the card's heading)
content:
The deck test is green; Sato built both.  <- shared context: all before Q1
                                             (folded on the card)
Q1: Ship the new pins today?              <- a question begins
The phone check passed on the iPhone.     <- its own context
Options: A) ship now B) wait for the iPad C) drop them
Recommendation: A, it is tested.          <- the default, marked; the line
                                             stays as context (the reason)
Q2: Keep the old view?                    <- no Options: Yes / No
Only the menu used it.
Recommendation: no
```

- A question begins at a line `Q1:` (also `Q1.`, `Q1)`, `**Q1:**`). With
  no Q lines, `1.`/`2.` lines are questions only when they run 1, 2, 3…
  and every one has a `?`, so a numbered list in the context stays context.
- `Options:` lists the choices inline (`A) … B) …`) or on the lines under
  it (`A) …` one per line); letters A to H.
- `Recommendation:` (or `Recommended:`, `My recommendation:`) names a
  letter, `yes` or `no`; anything else marks nothing.
- Every question also has Skip. An ask with no Q lines but an `Options:`
  line is one question, its title the text. Anything else is the old card:
  a box, Answer and close.

## The answer

Send, enabled when every question has a choice or Skip, puts one block at
the top of the content and ticks the entry done, with the guarded PATCH
(`if_modified`):

```
Answer (captain, 2026-10-20 09:14):
Q1: A (ship now); note: after the phone check
Q2: no
Q3: skipped

<the ask as it was>
```

Undo takes the block off (if it is still there as written) and opens the
ask again, the choices back on the card. The choices and notes are kept on
the device per entry and question (`lcars.oqAnswers`) until Send.

`engineer.py`'s `no1_answers` types each `task_no1` newly done to Number One
as `[captain] ticked off your question #<id>: …` with its notes;
`answer_notes` sends the Answer block whole and clips only the context under
it, so every question's answer arrives.

## The hold

The captain's order of 6 Nov: an answer gets a few seconds to be taken back,
then reaches Number One at once if it is free, and waits in its inbox if not.

1. Send writes the entry as above, so the answer is safe from then on. A
   `task_no1`'s card becomes a card of the answer with a bar draining over
   ten seconds (`OQ_HOLD`), the seconds left and Undo. "undo the answer" says
   the same. The count is kept on the device (`lcars.oqPend`), so a reload
   resumes it; a `task_crew` is told to no one and keeps the toast's Undo.
2. At zero the page posts `POST /engineer/answered` (`{"id": "123"}`, the
   engineer key), `cmd_answered`, which runs `no1_answers(only=id)`: the slip
   goes in the inbox and the flusher starts. It waits up to four seconds for
   an idle Number One to have it typed, and answers `state`: `typed`, `inbox`
   (with `status`: working, blocked, off), `open` (the row was reopened) or
   `nobody`. It tells nothing twice, so the page asks again every five
   seconds to follow one in the inbox. No key or a failed post: the card says
   the sweep will carry it, with Retry, asks again every 30 seconds if it has
   the key, and goes after six minutes. A card caught mid-Undo (another tab, a
   reload) is never told from: the row decides, once five seconds have passed.
3. In the flusher an answer waits while Number One's status is `working`
   (`answer_holds`), and other notes pass it; the end of its turn flushes
   again, as `no1-flush turn-over`, whatever herdr still reads. Past `NO1_ANSWER_BUSY_CAP` (15 minutes) it is typed anyway, so a
   status stuck at working cannot hold the captain's word.
4. `reap` (every five minutes) is the net: a page closed during the hold, a
   tick from Reminders, a device with no key. It leaves a row written in the
   last `NO1_ANSWER_HOLD` (30 s) alone, so it cannot tell an answer still
   inside the hold. An answer already told and changed since (its block's hash,
   `heads` in `no1-answers.json`) is told again, even if the row was never seen
   open between two runs.

Voice: "answer question 2 yes, after lunch" (yes, no, a letter, skip or
recommended; the rest is the note) on the top card in the shape, and "send
the answers" for the first ask answered in full.

## Later (0.299.0)

Later on a card shows its choices under it: back in 1 hour, 3 hours, or
tomorrow at 9:00 on the device's clock. A choice takes the card out of the
list at once, with Undo in the toast. It is kept per device, as the drafts
and answers are (`lcars.oqSnooze`: id -> `{ u: back at, ms; m: the row's
last_modified_at_utc then }`).

While snoozed a question is out of every count: `oqCount` (the Chats
button, the dock, the Chats list's row, "n waiting on you"), `no1Asks`
(Number One's ANSWER badge) and the deck's (its readings' "questions from
Number One" and the HUD's line when a new one lands). With only snoozed
ones the Chats row stays, unbadged, saying when the next is back.

The snoozed sit in a Later row at the bottom of the view, folded to
"Later · n, next back 14:30". Unfolded, a line each with when it is back
and Now (back at once); a tap on a line opens its card there, to answer it
anyway, still snoozed.

One comes back when its time passes (a timer while the page is open, set
by `refresh()`; the clock compared on every read after a reload) or as
soon as its row is written again (its stamp past `m`: something was added
to it). Voice: "snooze this question" (or "later": an hour), "... for
three hours", "... until tomorrow", and "the snoozed questions"; palette
rows for the same.
