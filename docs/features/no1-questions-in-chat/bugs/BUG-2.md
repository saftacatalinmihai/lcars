# BUG-2: a double tap on a choice answers the next question too

Severity: Medium (an answer is sent to Hermes that the owner never chose,
and it cannot be taken back; AC-3's "show the next question" in the same
frame puts the next question's button under the same finger).

## Steps

1. The console at 393x852 with touch against perf.py's fake API and
   `code_fake.serve` on `/engineer**`, `/answer` answered `{ok: true}` and
   recorded.
2. An asker whose clarify `ask` has two single-select questions in a row
   (the fixture's q0 "Which branch takes the fix?" [main, a new branch],
   then a q1 "Which day?" [today, tomorrow]).
3. Tap "main" twice, 120 ms apart, at the same spot (a double tap, or a
   tap the phone repeats).

## Expected

One answer sent (q0 = "main"); the second tap within a moment of the first
does nothing (or the next question's choices are not live until the card
has settled, e.g. a few hundred ms).

## Actual

Two POSTs to `/engineer/<name>/answer`:

    {"kind":"clarify","id":"srq-0a1b2c3d4e5f","qid":"q0","answer":"main"}
    {"kind":"clarify","id":"srq-0a1b2c3d4e5f","qid":"q1","answer":"today"}

`engAskSend` marks q0 sending and the card draws q1 in the same frame
(`engCard` -> `engAskHtml`); q1's first choice sits where q0's was, and
`engAskPress` has no guard against a press arriving right after a redraw.
An approval alone is safe (the second tap finds no question: "that answer
is on its way"); a multi-select next is safe (a tap only toggles).

## Evidence

QA walk (scratch, Playwright): `qa/walk.py` in the session's scratchpad (not kept)
(the "double tap" block, asker `fake-q4`), its output above, picture
`.../scratchpad/qa/shots/double-tap.png`.

## Suspected layer

The page: `engAskPress` / `engAskSend` in lcars-ui/index.html (no
settle window between a question drawn and its buttons taking a press).

## Root cause

AC-3 has the next question drawn in the same frame as the fold. In that
frame `engAskSend` marks q0 sending, `engLineRun` redraws, and `engCard`
puts q1's buttons where q0's were. `engAskPress` reads the current question
when it is pressed and has nothing that tells a deliberate tap from the
second half of a double tap. So the second tap, 120 ms later, answered q1.

## Fix

When `engCard` draws a question other than the one it last drew (the ask's
id and the qid), it marks the card as settling for 400 ms (`c.settle`, a
timer). `engAskPress` sends nothing while the card settles: no choice, no
Send or Done, no Retry. A multi-select's toggle is left alone, because a
toggle sends nothing and shows its state. The same window covers a card
that appears under a finger. The fold still happens in the same frame. The
first tap's feedback, the "Answered: ..." line marked sending, is what the
second tap sees.

tests.js: on an ask whose first two questions are single-select, two
presses in one moment post exactly one `/answer` (q0 = "main"). After the
moment (the shim's timers), a tap on q1 posts q1.

Fixed: e79822d8. Before the fix, the behaviour suite (job
obrien-c33-20261128-114734) failed "BUG-2: two presses in one moment send
once" with 8 posts where 7 were wanted. The suite then threw, because the
second tap had already taken q1. After it, `run.sh --changed` (job
obrien-c33-20261128-115536): behaviour 9996 assertions, 0 failures.
