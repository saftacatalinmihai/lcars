# Visual and functional review: the console's edges, finished like its middle

**Verdict: FAIL**

One Blocker (row 1): on the desk the header's "deleted" and "newest"
chips are gone on every journal, an untouched neighbouring view among
them. Everything else the pictures show is what the spec asks.

Read: all 31 after pictures, the before picture of every step that
changed, and the neighbours (`15-neighbour-empty-search`,
`15-neighbour-month`) at both sizes. Vision misses subtle colour and
layout faults and invents some; each row says how sure.

| # | Severity | picture or step | the rule broken (ui-rules.md, by name) | evidence (a walk's result, a before picture, a pixel diff) | how sure |
|---|---|---|---|---|---|
| 1 | Blocker | `desk-09-row-tags`, `desk-11-reader-tags`, `desk-10-editor-heading`, and the untouched neighbour `desk-15-neighbour-empty-search` | AC-5 ("A journal holding any row ... keep today's state and chips"); "Headers" (a fact of the header lost, not ranked behind anything) | Before, the desk header reads "89 LIVE", "3 DELETED", "NEWEST TODAY 09:18" (neighbour: "82 LIVE", "3 DELETED", "NEWEST TODAY 09:30"); after, "89 LIVE" (neighbour "82 LIVE") alone, on the same seed. The cause is in the page: round 2 gave the two capsules the class `hx` (index.html:11431, 11433) for the phone's rule `.hstat>.cap.hx{display:none}` (6532), and `hx` is already the desk's "behind the ⋯" class: `@media (min-width:1100px){ header .hx{display:none} }` (578, on main too, for the four pills). So at 1100px and wider both capsules are `display:none`. The "deleted" chip is the way to the Trash (tests.js:8419's own words). No check sees it: tests.js:8392 and 8419 read `#hstat`'s `textContent`, which a hidden capsule still has. Fix: another class name for the phone's cut facts (or `header .pill.hx` at 578), and a check at 1280 that the deleted capsule has a client rect. | Sure: the before and after pictures and the two CSS rules agree. |
| 2 | Medium | `phone-02-server-error` (after) | overflow and truncation; AC-14's own rule for this header ("no fact cut") | The chip's red capsule "SERVER ERROR" runs under the Today pill: its right end is cut square at the pill's edge, the letters whole to the last R. Before, the same place held "OFFLINE" whole and a stray "…". `phone-03-login-refused`'s header, behind the scrim, shows "LOGIN REFUSED" cut the same way on main and on the branch, so the cut is older; the new title is what now meets it in the pane's own state. No walk measures it (targets.py:845 reads `#hstat`'s widths on the list with rows). | Fairly sure of the cut capsule (about 80%); the letters themselves look whole. |
| 3 | Medium | `phone-02-no-link` (after) | AC-2 ("the chip reads the title's words") | The pane says "NO LINK"; the phone's header says "OFFLINE" (the outbox's pill), and no chip reads "No link". QA's BUG-3 measured it (`#hstat` is `display:none` there) and left it as on main; the demo script's "Known limits" does not name it. Better than before (main drew "OFFLINE" twice, one cut), still not the criterion on a phone. | Sure of what is drawn; whether it blocks is the owner's: BUG-3 called it Low. |
| 4 | Nit | `desk-02-no-link` (after) | "One control per choice" (a state is said once, in one place) | The desk header reads "NO LINK", Retry, then "OFFLINE": two words for one state, beside the pane's title and the list head's "no link". Main said "OFFLINE" twice, so this is no worse. | Sure of the picture; a Nit because it is older than the branch. |
| 5 | Nit | `phone-01-loading`, `desk-01-loading` (after) | "Reuse before building" (the Standby mark as the reader's pane has it) | The mark's bars start left of centre and the line "Reading the journal" is centred under the pane, so the mark sits about 20px left of the words' middle (phone: bars 98 to 262px, the line's middle at 202px). In the reader's Standby pane beside it (`desk-01-loading`, right) the mark and its words share a left edge. | Not sure (about 50%) that it is unintended: the mark's box may be centred and its bars left-aligned inside it by design. |
| 6 | Nit | `desk-09-row-tags` (after) | "Facts apart, never dotted"; the named tell "a middle-dot meta string" | The desk row's tags are still joined by " · ", and the cut one ends in a bare dot before the ellipsis ("family · garden · diy ·…"). On main too (the before picture has the same dots); the phone's "family +11" lost them. | Sure of the dots; they are not this change's. |
| 7 | Nit | `phone-05-stats-empty` (after) | none by name (a fault of the picture, if real) | Above the short sheet the dimmed page shows a darker oval, roughly 60 to 340px across and 125 to 590px down, that no other sheet's backdrop shows (the other phone sheets are taller and cover it). | Not sure (about 30%): it may be the backdrop's own shading, seen only because this sheet is short. Worth one look on a real screen. |

- **Per AC**: its check's result and its step's picture, pass or fail.
  The checks' results are the full `run.sh` (PERF=0) of job
  `data-lqj-20261211-155333` (passed: behaviour, `targets: 0 failures`,
  `axe: 0 failures`) and the targets walk of job
  `data-lqj-20261211-160916` (`targets: 0 failures`). Both ran before
  commit c90207e9 (the reader's tags wrap, a phone row's tags); the full
  run at HEAD (job `data-lqj-20261211-161423`) was still in its
  behaviour stage when this was written, so no walk's result at HEAD is
  cited here.
  - AC-1 pass: `01-loading` shows the Standby mark and "Reading the
    journal", no button, where main drew a black pane (row 5, a Nit).
  - AC-2 pass on the desk, in part on a phone: `02-no-link` and
    `02-server-error` show one title, one sentence naming `lcars.test`,
    Retry and Settings, no toast, no "Failed to fetch" or "boom" (both
    on main's pictures). The chip reads the title on the desk; on a
    phone it does not for "No link" (row 3) and is cut for "Server
    error" (row 2).
  - AC-3 no picture (tests.js); the run passed.
  - AC-4 pass: `03-login-refused` at both sizes has the refusal in red
    above the fields, the labels Server, User, Password, "Kept in this
    browser only.", and no toast over the form (main's toast is gone).
  - AC-5 **fail**: the first-run state is right (`04-first-run`:
    "Nothing written yet", "Tap New below to begin." on the phone,
    "Press n, or the button, to begin." on the desk, "Write the first
    entry", "0 live" alone). Its last sentence is broken on the desk:
    a journal with rows has lost its chips (row 1).
  - AC-6 pass: `05-stats-empty` is one state, no ring, legend or fetch
    offer, raised on screen at both sizes (BUG-1's fix shows);
    `05-reports-empty` reads "No reports yet. The crew's reports are
    listed here as they publish them.", no script's path.
  - AC-7 no picture (tests.js); the run passed.
  - AC-8 no picture; targets.py and axe.py walked the no-link and
    first-run states with 0 failures in the runs named above. In the
    pictures the states' buttons sit inside the pane at both sizes with
    `lcars.test`; the long host is the walks' alone.
  - AC-9 pass: `phone-09-row-tags` reads "garden +1", "running +1",
    "family +11", "recipes +1", "health", each kind whole ("Personal
    log", "Workout", "Idea", "Task"), where main drew stubs ("he…",
    "recipe…"). `desk-09-row-tags`: "family · garden · diy ·…" cut
    inside the row with "today 07:18" on it, where main ran the tags
    under the year rail with no date (row 6, a Nit, for the dots).
  - AC-10 pass: `phone-10-editor-heading` draws "A day with every tag
    ther…", the y and g whole, where main shaved the descenders and cut
    the line mid-letter with no ellipsis. The desk's heading is
    unchanged.
  - AC-11 pass for what a picture can show: `11-reader-tags` has the
    twelve tags as chips in their colours on lines of their own, under
    the kind and the date, the long one cut with an ellipsis inside the
    pane on the phone and whole on the desk. The tap and its toast are
    tests.js's and targets.py's.
  - AC-12 pass: `12-capture` has Open editor, Cancel and Capture in the
    foot under the kinds and the tags at both sizes; the "Ctrl/⌘⏎
    captures" hint is gone on the phone and kept on the desk.
  - AC-13 pass: `phone-13-drawer-clear` has "Clear filters" beside
    "Show 18", unlit beside the lit one. targets.py:861 checks it shows
    with a filter on; its 44px is the drawer's walk.
  - AC-14 pass: `phone-14-palette` has no K or Y on its rows and keeps
    the counts; `phone-14-picker-heads` draws "WITH WORK LOG" and
    "EVERY TAG" in Antonio, uppercase, smaller than the rows;
    `phone-14-heat` reads "Mon", "Wed", "Fri" whole (main: "Ved" cut);
    the phone header in `phone-09-row-tags` has no "…" after "89 LIVE".
    "1 entry mentions" is tests.js's. The way the "…" was removed is
    what broke the desk (row 1).
- **Phone and desk**: the phone is as the spec asks but for rows 2 and
  3. The desk fails on row 1. Neighbours: `phone-15-neighbour-month` is
  byte-identical before and after; `phone-15-neighbour-empty-search`
  and `desk-15-neighbour-month` show no difference by eye but the
  clock; `desk-15-neighbour-empty-search` differs in the header only
  (row 1). No page wider than its screen in any picture; nothing
  overlaps; the type, the black field, the bars and the 16px fields
  read as their neighbours do. New controls and the classes they look
  to be: Retry `.pill.go`, Settings `.pill`, "Write the first entry"
  `.pill.go`, the states `.empty`, the reader's tags the editor's tag
  chips without the ×, "Clear filters" `.pill`: no new shape seen.
- **Accessibility** (targets.py, axe.py): 0 failures each in the runs
  named above, none of them at HEAD. No contrast fault seen; the
  refusal's red on the dialog and the picker headings' grey on black
  read clearly, and audit.py's 186 lines passed in the run under way.
- Not checked on an iPhone: the change touches the foot's New (the
  first-run line points at it), the bottom sheets (quick capture's
  foot, Statistics' short sheet, the Connection dialog) and the
  filters drawer; the safe areas and the keyboard over quick capture's
  foot are unseen here.
