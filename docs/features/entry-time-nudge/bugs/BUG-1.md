# BUG-1: a move in the time sheet is lost when the page reloads (or is killed) inside the burst's 600 ms

Severity: Medium. Found by QA (exploratory: Back and reload), 2026-12-03.

## Steps

1. Headless Chromium at 393x852 (touch) and 1280x800 against perf.py's
   fake API with writes kept; an entry given 09:10-10:00 on its written day.
2. Open the entry in the reader, tap the time (`.rdwhen[data-times]`): the
   time sheet opens on Start.
3. Tap −15m. The sheet reads "saving…" and the header "08:55–10:00".
4. Within 100 ms (inside `TS_WAIT`, 600 ms) reload the page.

## Expected

The move is written, or at least kept (queued in the outbox, or offered
back as a draft on the next load): the sheet has no Save button
(decision 2) and told the owner "saving…". AC-3: the burst is written
"about 600 ms after the last move, or when the sheet closes" - a reload,
a tab closed or a phone killing the page closes the sheet too.

## Actual

Nothing is sent, nothing is queued, nothing is kept; after the reload the
entry reads 09:10-10:00 again, silently.

    phone reload 100ms after a step; writes sent: [] | outbox: [] | draft: None
    desk reload 100ms after a step; writes sent: [] | outbox: [] | draft: None

## Evidence

- The probe (a scratch Playwright script on perf.py's fake API, PATCH and
  PUT kept): `page.reload()` 100 ms after the −15m tap; the request log
  holds no PATCH/PUT, `ob.ops` is empty, `localStorage['lcars.draft']` null.
- Code: `tsFlush` runs on `TS_WAIT`'s timer and from `tsLeave` (closeOv,
  another dialog). Nothing calls it on `pagehide` or on
  `visibilitychange` to hidden (index.html, "the time sheet" block,
  `tsMoved`/`tsLeave`/`tsFlush`), and the draft lives only in `ts.draft`
  in memory. On a phone, switching app right after a nudge is the common
  case (iOS suspends the page's timers).

## Suspected layer

The page (`lcars-ui/index.html`, the time sheet's write: `tsLeave`/
`tsFlush`): a `pagehide` / `visibilitychange`→hidden flush of a pending
burst (into the outbox, which survives a reload), as the editor's draft
is mirrored for the same reason ("drafts", `saveDraft`).

## Root cause

A burst's write was started only by `TS_WAIT`'s timer or the sheet's
leaving (`tsLeave`), never by the page going away, and even if it had been,
`patch()` reads the row (`GET`) before its `PATCH`: an unloading page never
gets the read's answer, so the PATCH would never be sent. Queueing into the
outbox instead was tried and is not durable either: `obSave` writes
IndexedDB asynchronously (and `obLoad` prefers IndexedDB's record over
localStorage), so a reload aborts it - the first version of the fix put the
op in `ob.ops` and the probe still found nothing after the reload.

## Fix

`tsHide` (index.html, the time sheet), on `visibilitychange` to hidden
(Chromium fires it on a reload and a tab closed as well as on a phone's app
switch): a burst still waiting, with no write on the wire, is flushed at
once with `now` - `tsWrite` hands `patch()` the row in memory as its first
round (`how.seen`: the sheet's stamp is the guard, no read first) and
`keepalive` for the PATCH (`apiNet` passes it to `fetch`), so the PATCH
leaves within the event and outlives the page. A 412 of that stamp (the row
moved elsewhere) is one round of `again`: read, `colsMoved` against the
burst's columns, and written as before; in a page still up, the answer
lands as any burst's (saved, the toast, Undo). Left as it was: a move made
while an earlier write of the sheet is still on the wire waits for it, so a
reload in that window can still lose it.

Regression check: tests.js, "the time sheet's write (tsFlush)", BUG-1: the
page hidden mid-burst sends `PATCH keepalive` with no read before it and
is saved once; a row moved elsewhere goes PATCH, GET, PATCH (failing on
HEAD's page: no keepalive, a GET first). That the PATCH leaves within the
event is a real browser's to show (the shim's api is not synchronous); in Chromium
(the QA probe with a real HTTPS stand-in server mapped to lcars.test,
since Playwright's routing never sees a keepalive request from an
unloading page): a reload 100 ms after −15m delivers
`PATCH /entries/<id> {"if_modified":…,"start_date":"…13:40:00"}` at both
sizes; HEAD's page delivers nothing.
