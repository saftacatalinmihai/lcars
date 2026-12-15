# BUG-1: Statistics on a journal with no entry draws nothing (AC-6)

Severity: High. AC-6's state is built and never shown.

## Steps

1. Open the console on a journal with no entry (a scratch server with an
   empty database; or `perf.serve([])` in headless Chromium), at 393x852
   or 1280x800.
2. Open Statistics: a tap on the header's count ("0 live"), the
   palette's "statistics" row, or the spoken order.

## Expected

AC-6: one state, "Nothing to count yet" with one line, in the Statistics
dialog, on screen; Close, Escape and Back leave it; the url is the
Statistics one, as with entries.

## Actual

Nothing appears. The dialog's markup is written into `#dlg`, but the
overlay is never raised: `#ov` has no `on` class, its computed `display`
is `none` and `#dlg` is 0px wide. No route is written either. A press
looks ignored (the standing rule "every interaction gives immediate
visible feedback").

## Evidence

Headless Chromium, the branch's page against `perf.serve([])`, after
`openStats()`:

    [$('#ov').className, getComputedStyle($('#ov')).display, $('#dlg').getBoundingClientRect().width]
    -> ['', 'none', 0]
    $('#dlg').innerText -> 'Journal statisticsNothing to count yet ... Close'

The same at 393x852 (touch) and 1280x800. The behaviour suite passed
because its AC-6 line read `#dlg`'s text only; the tester's added line
(`tests.js`, "AC-6: and the dialog saying so is shown") fails until it
is fixed:

    FAIL AC-6: and the dialog saying so is shown (ov class "")

(job `data-lqj-20261211-150957`, the full run.sh: behaviour, 1 failure).

## Suspected layer

The page, `openStats` in `lcars-ui/index.html`: the early return for an
empty journal calls `frame(...)` and returns before the `routeAs("stats",
...)` and `openOv()` that the path with entries ends with (`frame` only
builds the dialog: "the caller wires its own buttons and calls openOv").

## Root cause and fix

openStats' early return built the dialog with frame() and returned before routeAs() and openOv(). Fixed: both are called on that path. Regression check: tests.js, "AC-6: and the dialog saying so is shown".
