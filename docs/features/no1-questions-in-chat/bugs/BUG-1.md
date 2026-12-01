# BUG-1: the ask's card has no height of its own, so the message box (and the card's own choices) leave a short screen

Severity: Medium (AC-2: "each with no page wider than the screen and the
message box still on screen"; ui-rules.md "Fits 368").

## Steps

1. The console against perf.py's fake API with `code_fake.serve` on
   `/engineer**` (as axe.py's `page()`), touch on, at 594x368
   (`perf.DUO_OUT_L`) or 852x393 (`perf.PHONE_SIDE`).
2. Open the stock asker: `code_fake.QUESTION` (`fake-q1`, the clarify
   fixture's "Which branch takes the fix?", two choices) or
   `code_fake.APPROVAL` (`fake-q2`).
3. Measure `.chqcard` and the visible `.chbox`.
4. Again at 393x852 with a long question (the fixture's q0 with its text
   about 600 characters, four choices of 6-10 words; Hermes's model writes
   such questions), and at 594x368 with an approval whose command is long.

## Expected

The card fits the screen with the box under it on screen: the card's body
(question text, choices) scrolls inside a capped height, as the fallback
card's `pre` does (`max-height:22vh;overflow:auto`).

## Actual

`.chqcard` is `flex:0 0 auto` with no max-height or overflow, and only its
`pre` is capped; the clarify `<p>` and `.oqchs` grow freely, and nothing
outside scrolls (`document.scrollingElement.scrollHeight == innerHeight`).

| size | asker | card top-bottom | box top-bottom | screen |
|---|---|---|---|---|
| 594x368 | fake-q1 (stock clarify) | 134-364 | 377-422 | 368 |
| 594x368 | fake-q2 (stock approval) | 134-346 | 359-404 | 368 |
| 852x393 | fake-q1 | 134-364 | 377-422 | 393 |
| 852x393 | fake-q2 | 134-346 | 359-404 | 393 |
| 393x852 | long question | 132-893 | 906-951 | 852 |
| 382x580 | long question | 132-893 | 906-951 | 580 |
| 594x368 | long approval command | 134-410 (Deny cut off) | 423-467 | 368 |

At 393x852 with a long question the Other field's Send is below the
screen; at 594x368 with a long command Deny is. The message log is
squeezed to 48px (`.chlog` 91/48). The stock fixtures pass the existing
checks only because they are checked at 393x852 and 1280x800.

## Evidence

QA walk (scratch, Playwright): `qa/walk.py` in the session's scratchpad (not kept)
and `walk2.py`; pictures `.../scratchpad/qa/shots/duo-side-fake-q1.png`
(box gone below Send), `duo-side-fake-q5.png` (Deny cut off),
`phone-fake-q3.png` (Send below the screen).

## Suspected layer

The page's CSS: `.chqcard` (lcars-ui/index.html, "the question on an
engineer's screen, held over the box") needs a cap (e.g. a max-height in
vh and `overflow:auto` on the card or its body) now that it holds the
ask's text and choices; and duo.py `--gate` / targets.py do not open the
ask card at the short sizes, so no check sees it.

## Root cause

`.chqcard` was sized for the fallback card, whose only long part (the
screen's `pre`) is capped at 22vh. The ask's card put the question's text,
its choices, the field and Send beside that `pre`, and none of them was
capped. The chat's column does not scroll, so whatever the card took past
the screen pushed the box under the foot. No check saw it, for two reasons.
targets.py, axe.py and keyboard.py open the askers only at 393x852 and
1280x800. And duo.py's REACH calls `scrollIntoView`, which scrolls even the
chat's `overflow:hidden` dialog, so a box out of reach looked reached.

## Fix

`.chqcard` gets `max-height:34vh; overflow:auto`. The ask scrolls inside the
card, and the box and the log's last lines stay on the screen. I first tried
40vh with a sticky Send row. That left the 594x368 log at 71px under its
91px greeting, which made it a scrolling region with nothing focusable in it
(axe's `scrollable-region-focusable`), and the sticky row left the question
one line. At 34vh the card is 123px at 594x368 and 132px at 852x393, and the
box sits at 317-362 and 342-387.

duo.py `--gate` now opens three askers over a chat at every gate size:
`code_fake.QUESTION`, `APPROVAL`, and `fake-q3`, a 600-character question
with four long choices. It checks that the visible `.chbox` is wholly on the
screen, measured before REACH scrolls anything.

Fixed: 91160955. Before the fix, `duo.py --sizes DUO_OUT_L,DUO_OUT` (job
obrien-c33-20261128-114459) failed "a chat's message box on the screen" for
all three askers at 594x368 and for the long question at 382x580. After it,
`run.sh --changed` (job obrien-c33-20261128-115536) gives duo 0 findings,
targets 0, axe 0, keyboard 0. QA's walk.py and walk2.py measure the box on
the screen at every size.
