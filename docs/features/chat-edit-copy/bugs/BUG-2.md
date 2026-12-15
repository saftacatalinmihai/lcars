# BUG-2: a message Number One got late is edited and copied with the ship's "(held since ...)"

Severity: Low. AC-6 ("the owner's as typed"), AC-2 and AC-3 (its words).

Steps:

1. A message of the owner's waits over two minutes in Number One's inbox, so
   the flusher types it as "(held since 2026-12-09 10:00 UTC, while you were
   off duty) Check the table" (`held_since` in scripts/engineer.py).
2. In Number One's thread, Copy on that bubble; then Edit on it.

Expected: the clipboard and the composer have "Check the table".

Actual: both have "(held since 2026-12-09 10:00 UTC, while you were off duty)
Check the table", and the correction goes as "Correction to my message of
19:28: (held since 2026-12-09 10:00 UTC, while you were off duty) Check the
table again".

Evidence: headless Chromium on qa_chat.py's rig, the event folded by `engFold`
as the poll gives it (`from: captain`).

Suspected layer: index.html. The bubble has shown the prefix since before this
feature; `chatEditWords` and `chatMsgCopy` now hand it on as his words.
`engFromText` takes it off for the ship's lines only.

## Fixed

Root cause: a transcript's text carries the ship's lead (a room's header, the
inbox's "(held since ...)"), and only the header was taken off. The fix:
`chatTyped`, one reading of what he typed, for Edit, the correction and Copy.
The bubble still shows the lead, as before this feature. Check: tests.js.
