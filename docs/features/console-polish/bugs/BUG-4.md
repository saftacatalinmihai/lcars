# BUG-4: after a failed load with nothing held, Statistics says "Nothing to count yet ... with the first entry"

Severity: Low (and hidden today behind BUG-1: it shows once that is fixed).

## Steps

1. Nothing held, the server not answering: the pane says "No link" (or
   "Server error", or "Login refused" with the dialog closed).
2. Tap the header's chip beside Retry (a tap on `#hstat` off its button
   opens Statistics), or press Statistics' key, or say "statistics".

## Expected

Nothing claimed about the journal: it was not read. The no-link state's
own words, or no dialog.

## Actual

`openStats` takes the empty-journal path (`!st.loading` and no live row
in `st.all`) and builds "Nothing to count yet. The figures and charts
appear with the first entry." for a journal that may hold thousands.

## Evidence

Headless Chromium, every request aborted, then `$('#hstat .cap').click()`:

    $('#dlg').innerText -> 'Journal statisticsNothing to count yet\n The figures and charts appear with the first entry.Close'

## Suspected layer

The page, `openStats`: its empty test is "no live row held", not AC-5's
"the journal holds no row" (a load that ended, the server's count 0).

## Root cause and fix

openStats took any journal with no live row held for an empty one. Fixed: with the pane's failure state up it falls through to the figures of what is held. Regression check: tests.js, "AC-6: Statistics does not call a journal it could not read empty".
