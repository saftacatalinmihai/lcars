# Visual and functional review: the console's edges, finished like its middle

**Verdict: PASS**

Round 2. Round 1's Blocker (the desk header's "deleted" and "newest"
capsules hidden on every journal) is fixed and now has a check. No
Blocker is left. Two Mediums stand, both on the phone's header in the
failed-load states (rows 1 and 2); they are the owner's to weigh.

Read: all 31 after pictures (retaken at HEAD, 16:18 to 16:19), the
before picture of each step compared below, and the neighbours
(`15-neighbour-empty-search`, `15-neighbour-month`) at both sizes. No
pixel-diff tool is on the box (no PIL, no ImageMagick), so the neighbours
were compared by `cmp` and by eye. Vision misses subtle colour and layout
faults and invents some; each row says how sure.

| # | Severity | picture or step | the rule broken (ui-rules.md, by name) | evidence (a walk's result, a before picture, a pixel diff) | how sure |
|---|---|---|---|---|---|
| 1 | Medium | `phone-02-server-error` (after) | overflow and truncation; AC-14's own rule for this header (no fact cut) | The chip's red capsule "SERVER ERROR" still runs under the Today pill: its right end is cut square at the pill's left edge, the last R touching the cut. Unchanged since round 1. `phone-03-login-refused`'s header, behind the scrim, shows "LOGIN REFUSED" cut the same way. Main drew a short "OFFLINE" whole there, so the longer title is what now meets the pill. No walk measures it, and the demo script's "Known limits" does not name it. | Fairly sure of the cut capsule (about 80%); the letters look whole. |
| 2 | Medium | `phone-02-no-link` (after) | AC-2 ("the chip reads the title's words") | The pane says "NO LINK"; the phone's header says "OFFLINE" (the outbox's pill) and no chip reads "No link". QA's BUG-3, as on main; the demo script's "Known limits" now names it. Better than main (which drew "OFFLINE", a stray "…", "boom" and a red toast), still not the criterion's letter on a phone. | Sure of what is drawn; whether it blocks is the owner's. |
| 3 | Nit | `desk-02-no-link` (after) | "One control per choice" (a state said once) | The desk header reads "NO LINK", Retry, then "OFFLINE", beside the pane's title and the list head's "no link". Main said "OFFLINE" twice; no worse. | Sure of the picture; older than the branch. |
| 4 | Nit | `phone-01-loading`, `desk-01-loading` (after) | "Reuse before building" (the Standby mark as the reader's pane has it) | The mark's bars start left of the line's middle and "Reading the journal" is centred, so the mark sits about 20px left of the words' middle (phone: bars about 98 to 262px, the line's middle about 202px). In the reader's Standby pane beside it the mark and its words share a left edge. | Not sure (about 50%) that it is unintended. |
| 5 | Nit | `desk-09-row-tags` (after) | "Facts apart, never dotted" | The desk row's tags are still joined by " · ", and the cut one ends "diy ·…". The before picture has the same dots; not this change's. | Sure of the dots. |
| 6 | Nit | `phone-05-stats-empty` (after) | none by name (a fault of the picture, if real) | Above the short sheet the dimmed page shows a darker oval, roughly 60 to 335px across and 125 to 590px down, that the taller sheets cover. Still there at HEAD. | Not sure (about 40%): it may be the backdrop's own shading. Worth one look on a real screen. |

- **Per AC**: its check's result and its step's picture, pass or fail.
  The checks' results are the full `run.sh` with perf, job
  `data-lqj-20261211-161809` (`==> passed`), started one second after
  commit dc4415d7, the last to touch code (e96ad4d4 after it moves this
  review's first round and one line of the demo script): behaviour
  `11575 assertions, 0 failures`, `keyboard: 210 places, 355 field
  checks, 0 failures`, `targets: 0 failures`, `axe: 0 failures`, `duo: 0
  findings`, `duo --column: 0 findings`, `audit: 186 ok`, `rules: 203 ok,
  1 expected to fail`, perf PASS (the scenarios over budget are over on
  main too).
  - AC-1 pass: `01-loading` shows the Standby mark and "Reading the
    journal", no button, at both sizes (row 4, a Nit).
  - AC-2 pass on the desk, in part on a phone: `02-no-link` and
    `02-server-error` show one title, one sentence naming `lcars.test`,
    Retry and Settings, no toast, no "boom" (all three on main's
    picture). The chip reads the title on the desk; on a phone it does
    not for "No link" (row 2) and is cut for "Server error" (row 1).
  - AC-3 no picture (tests.js); the run passed.
  - AC-4 pass: `03-login-refused` at both sizes has the refusal in red
    above the fields, the labels Server, User, Password, "Kept in this
    browser only.", and no toast over the form.
  - AC-5 pass (round 1's fail): `04-first-run` reads "Nothing written
    yet", "Tap New below to begin." on the phone and "Press n, or the
    button, to begin." on the desk, "Write the first entry", "0 live"
    alone. A journal with rows keeps its chips: `desk-09-row-tags`,
    `desk-10-editor-heading` and `desk-11-reader-tags` read "89 LIVE",
    "3 DELETED", "NEWEST TODAY 09:18", and the neighbour
    `desk-15-neighbour-empty-search` "82 LIVE", "3 DELETED", "NEWEST
    TODAY 09:30", as their before pictures do. The fix is a class of the
    phone's own (`.hcut`, where `.hx` was the desk's), and axe.py now
    checks the three capsules have a client rect at 1280 ("AC-5: the
    desk's header shows live, deleted and newest"); that walk passed.
  - AC-6 pass: `05-stats-empty` is one state, no ring, legend or fetch
    offer, on screen at both sizes; `05-reports-empty` reads "No reports
    yet. The crew's reports are listed here as they publish them.".
  - AC-7 no picture (tests.js); the run passed.
  - AC-8 no picture; targets.py and axe.py walked the no-link and
    first-run states with 0 failures at HEAD. In the pictures the states'
    buttons sit inside the pane at both sizes with `lcars.test`; the long
    host is the walks' alone.
  - AC-9 pass: `phone-09-row-tags` reads "garden +1", "running +1",
    "family +11", "recipes +1", "health", each kind whole.
    `desk-09-row-tags`: "family · garden · diy ·…" cut inside the row
    with "today 07:18" on it, where main ran the tags to the row's edge
    with no date (row 5, a Nit, for the dots).
  - AC-10 pass: `phone-10-editor-heading` draws "A day with every tag
    ther…", the y and g whole. The desk's heading is unchanged.
  - AC-11 pass for what a picture shows: `11-reader-tags` has the twelve
    tags as chips in their colours under the kind and the date, wrapped
    inside the pane, the long one cut with an ellipsis on the phone and
    whole on the desk; main's reader showed none. The tap and its toast
    are tests.js's and targets.py's.
  - AC-12 pass: `12-capture` has Open editor, Cancel and Capture in the
    foot under the kinds and the tags at both sizes (main's phone had
    them between the kind's field and its chips); the "Ctrl/⌘⏎ captures"
    hint is gone on the phone and kept on the desk.
  - AC-13 pass: `phone-13-drawer-clear` has "Clear filters" beside "Show
    18", unlit beside the lit one.
  - AC-14 pass: `phone-14-palette` has no key on its rows and keeps the
    counts; `phone-14-picker-heads` draws "WITH WORK LOG" and "EVERY
    TAG" in Antonio, uppercase, smaller than the rows; `phone-14-heat`
    reads "Mon", "Wed", "Fri" whole; the phone header in
    `phone-09-row-tags` reads "89 LIVE" with no "…" after it. "1 entry
    mentions" is tests.js's.
- **Phone and desk**: the phone is as the spec asks but for rows 1 and
  2. The desk has only Nits. Neighbours: `phone-15-neighbour-month` is
  byte-identical before and after; `desk-15-neighbour-empty-search`,
  `phone-15-neighbour-empty-search` and `desk-15-neighbour-month` differ
  in bytes and show no difference by eye but the clock. No page wider
  than its screen in any picture; nothing overlaps; the type, the black
  field, the bars and the 16px fields read as their neighbours do. New
  controls and the classes they look to be: Retry `.pill.go`, Settings
  `.pill`, "Write the first entry" `.pill.go`, the states `.empty`, the
  reader's tags the editor's tag chips without the ×, "Clear filters"
  `.pill`: no new shape seen.
- **Accessibility** (targets.py, axe.py): 0 failures each at HEAD
  (`axe: 55 violations, 451 nodes on 55 screens`, all of `AXE_LEFT`'s;
  targets' two xfails are the desk's day grid under a finger, not this
  change's). No contrast fault seen; the refusal's red on the dialog and
  the picker headings' grey on black read clearly.
- Not checked on an iPhone: the change touches the foot's New (the
  first-run line points at it), the bottom sheets (quick capture's
  foot, Statistics' short sheet, the Connection dialog) and the filters
  drawer; the safe areas and the keyboard over quick capture's foot are
  unseen here.
