# Critique: the console's edges, finished like its middle

**Verdict: REVISE**

- **Is the problem real?** Yes, the strings are real. They are in
  `lcars-ui/index.html` today: `showOffline` prints `esc(e.message)`
  under "no link" and labels its second button "Config" (l. 12654).
  `loadAll`'s catch also toasts "cannot reach <base> — <e.message>" over
  that pane (l. 11261), so the failure is said twice. `renderMore`'s
  empty state says "no records found / the journal is empty" (l. 17107).
  The dialog has "basic auth user" and "stored in this browser's
  localStorage only" (l. 35884-35888). Statistics offers to fetch "entry
  vectors" (l. 24273), and Reports' empty line names
  `scripts/report.py` (l. 26308). ui-rules.md's "Every touched view has
  its states" (l. 905) has no check. The demand is weaker than the
  evidence. The order ("feel like a well polished product") is vague.
  The brief's own open question (is the edges what the owner meant?)
  is the biggest risk to the feature's value. The owner, on a warm
  mirror, almost never sees a cold load or an empty journal. The real
  audience is a newcomer after `lcars init` (InitDB plants no seed, so
  an empty journal is guaranteed). The public demo boots on a fixture,
  so its visitors never see the first-run state.
- **Build at all?** Yes, but most of it already exists. No routine,
  crew role, setting or template applies: these are the page's own
  states. AC-7 needs no new order. A `reload` row (l. 45514) and a
  `settings` row (l. 45591, which opens the dialog) are already there.
  "try again" and "sign in" are aliases on those rows.
- **The smallest version** that tests the value:
  - reword `showOffline` and drop its duplicate toast when nothing is
    held;
  - in the cold-load branch of `renderMore`, show the Standby mark in
    place of "scanning…";
  - add a first-run branch to `renderMore`;
  - put the refusal inside the dialog and rename its three labels;
  - add a no-entry guard to Statistics and reword Reports' line;
  - add two aliases.

  That is roughly what the spec asks, so the scope is right. Only AC-7
  and the extent of AC-8 are heavier than they need to be.
- **The cut**:
  - AC-7: turn it into two aliases on the existing rows, no new VCMDS
    entry. Its "retry does reload otherwise" is also a hazard (see
    risks).
  - AC-8: keep it, but have targets.py and axe.py walk only the
    first-run and the no-link states. The server-error state uses the
    same markup and classes as no-link (the same `.empty`, the same pill
    buttons), and the loading state has no button. Four new walks in
    perf.py's fake API add four failure modes to keep up for no new
    coverage.
  - Padding: AC-6 holds two behaviours. Reports is a one-line word
    change, so its check is one tests.js string; do not stage a view
    for it. AC-2 and AC-3 are not padding: they are the two real
    branches of one catch (`st.all.length`).
- **Served by what exists**: about 75%. The no-link pane with Retry and
  Config, the 401 branch, `signInCap`, the empty-list state, the Standby
  mark (l. 7245), the toast with an action, the `reload` and `settings`
  voice rows, and the targets.py and axe.py harnesses are all there. New
  work: the first-run branch, the refusal alert in the dialog, the
  header chips hidden at zero, the Statistics guard, and the tests.
- **Top risks** (likelihood x impact, mitigation):
  - Losing the diagnosis (high x medium). "No raw words anywhere on the
    page" removes the owner's only clue to a TLS, CORS or "database is
    locked" failure. Mitigation: send the raw `e.message` and the HTTP
    status to `console.warn`. The AC should say so, so that removing the
    raw text does not mean removing the information.
  - Voice "retry" (medium x medium). Retry also appears on failed saves,
    on counter toasts, in the chats and in the architect. Mapping
    "retry" to a full reload whenever AC-2's pane is down turns "retry"
    after a failed save into a journal reload that ignores the save.
    Mitigation: "try again" presses the visible Retry (AC-2's pane, or
    the current toast's action). With neither showing, it refuses with
    a hint (`vRefuse`) and does not reload.
  - The definition of "empty" (medium x low). Does a journal whose every
    row is deleted, or whose rows are all locked Secret placeholders,
    count as "Nothing written yet"? With the "deleted" chip hidden, the
    Trash would become unreachable from the header. Mitigation: define
    empty as the server's count is 0 and there are no deleted rows.
    Otherwise use today's state.
  - 401 vs 403 (low x low). Today's code treats 401 and 403 alike as
    refused (l. 11270). The spec names only 401, which turns a 403 into
    "Server error". Say which is meant.
  - The phone (low). Long hosts in AC-2's sentence: wrap with
    `overflow-wrap:anywhere`. TODO.md already records a 536px-wide page
    caused by the empty search state, which shows this pane can
    overflow. AC-8's width check covers it if the fixture's host is
    long.
  - Privacy and Secret entries (low). The states show no entry text.
    The classified and CSP blocks are untouched. The manual's pictures
    use `journal.example` and `sam`.
  - The frame budget (low). A static mark drawn once before the first
    page lands. perf.py's cold load (1.3x) is the check.
  - The public repo and upkeep (low). These are word changes. The manual
    pages 12 and 13 must follow, and manual.py enforces it.
- **Cost of ownership**: about 90-130 net page lines (the first-run
  branch, the dialog alert, the chip guards, the Statistics guard,
  aliases, rewording). That is 2.5-3.5x `growth.py history`'s median of
  37, between its p75 (69) and its max (203); acceptable for seven
  states. Plus about 60 lines in tests.js (one check per AC-1 to AC-7)
  and two walks in targets.py and axe.py. No vendored code, no C, no
  schema change.
- **Kill criteria**: remove the feature if any of these happens.
  - The owner answers the open question with "not this", before the
    build if he can be asked.
  - The first-run state or the dialog's refusal fails at 393x852 on a
    real device.
  - perf.py's cold load regresses past 1.3x.
  - Within a month, the owner asks for the raw error back.
- **Required changes** (for REVISE):
  1. AC-7: "try again" and "retry" press the visible Retry (the pane's
     or the current toast's) and otherwise refuse with a hint; never a
     silent reload. Make "sign in" an alias on the `settings` row, not a
     new order.
  2. AC-2 and AC-3: keep the raw cause and the status in
     `console.warn`. List the raw words the check scans for ("Failed to
     fetch", "Load failed", the fake API's body, "base url", "basic
     auth", "localStorage", "vectors", "scripts/") so "no raw words" is
     testable.
  3. AC-5: define "no entry" as the server's count is 0 and there are
     no deleted rows. Say what a journal of only Secret or only deleted
     rows shows.
  4. AC-2 and AC-4: say whether a 403 is a refused login (as today) or a
     server error.
  5. AC-8: walk only the first-run and no-link states in targets.py and
     axe.py, with a long host in the fixture.
  6. AC-6: Reports' line checked by one tests.js string, no staged view.
