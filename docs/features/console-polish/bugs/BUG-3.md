# BUG-3: on a phone the no-link header says "OFFLINE" and a cut "OFFL…", never the chip's "No link" (AC-2, AC-3)

Severity: Low. On main too; the feature's own words stop at the pane.

## Steps

1. A phone (393x852, a finger), the server not answering: with nothing
   held (AC-2), or booted from the mirror with rows held (AC-3).
2. Read the header.

## Expected

AC-2 and AC-3: the chip reads the title's words ("No link"), and no
fact in the header is cut to a stub (AC-14's rule for the same header).

## Actual

`#hstat`, the chip, is `display:none` on a phone in this state (the
outbox and the alert "speak for the status line"). What is drawn is the
outbox's "OFFLINE" and beside it the red alert pill cut to "OFFL…": two
pills saying the old word, one of them cut, over a pane titled "No
link". The chip's Retry is hidden with it (the pane's and the toast's
are there, and "try again" still presses it).

## Evidence

Headless Chromium at 393x852, every request aborted:

    $('#hstat').innerHTML -> '<span class="cap bad">No link</span> <button class="mini" id="hRetry">Retry</button>'
    getComputedStyle($('#hstat')).display -> 'none'
    header: #hq "offline" (32px), #halert "offline" (39px, scrollWidth > clientWidth)

The same two pills on main's page (its chip said "offline"). The
tester's pictures: the phone's no-link pane and the mirror boot.

## Suspected layer

The page: the phone's header CSS (the rule that hides `.hstat` while
`#hq` or `#halert` is up) and the words `#hq` and `#halert` are given
when the link is down, which `loadFailWords` does not reach.

## Root cause and fix

Fixed at H3, on the owner's word. Two causes. The words: the outbox's
capsule (`obPaint`) and the red alert (`alertState`) each kept their own
"offline", which `loadFailWords` never reached; both now say "no link",
the pane's title. The cut: on a phone the capsule and a red alert saying
the link alone shared ~80px, so the alert was cut to a stub; `alertPaint`
marks that alert `data-echo`, and the phone's rule that already hides a
yellow alert beside the capsule hides it too. An alert with a second
reason ("no link, 1 overdue") is no echo and stays. Checks: tests.js
(the words, the mark) and targets.py (the header at 390 and 375 with
both up: the link said once, none cut).
