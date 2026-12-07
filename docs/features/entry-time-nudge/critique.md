# Critique: an entry's start and end, nudged in place

**Verdict: REVISE**

**For the captain (ten lines):**
1. Problem: the old slider and ± chips still exist, but they sit three taps deep in the editor's Details. The time you tap in the reader opens the stopwatch, which cannot nudge.
2. Real: your order of 2026-12-03, and the history confirms it (folded away in 0.183.0, never removed).
3. Smallest version: the existing picker mounted a second time in a sheet off the reader's time link, writing through the shared `patch()`, with the new steps, the hold at Start/End, and one voice order to open it.
4. Defer the eight spoken nudges (AC-7) to a second slice of about 40 lines.
5. About 60% is already built: the picker, the fine slider, the wheels, `patch()` with its 412 and offline handling, toast Undo and the planner's sheet look.
6. Top risk: the picker is tied to the editor's form fields and global element ids. A second home needs a get/set source per picker, not a copy.
7. Second risk: the slider drag repainting the header, the list and every picker on each input event. It must be coalesced to one frame and must not touch `landWrite` or the list until the PATCH lands.
8. Third risk: AC-2 says "the header follows", but the header shows only the written time. The spec must say what it shows for a start and end.
9. Forecast: about 170 net lines as specced (range 140-210, over the 123 budget; the median is 45). About 125 for slice 1 with the cuts below.
10. Verdict REVISE: the goal is right and settled. The fixes are four spec edits (AC-1 split, AC-2/AC-6 made unambiguous, AC-5 worded, AC-7 deferred), then build.

- **Is the problem real?** Yes. The captain ordered it on 2026-12-03, quoted in the brief. The brief's history checks out against the code. `pickerHTML`/`mountPicker` (index.html:18315, 18436) are the editor's only nudge. `paintReadMeta` (18782) draws `.rdwhen data-watch`, which opens `openWatch`, and that offers only start/stop/clear and a bare `datetime-local`. No TODO.md item asks for it. The order is the evidence, and it is enough.
- **Build at all?** Yes, but as an extension of what exists, not a new control. No view, routine, setting or template moves a start or end outside the editor. The stopwatch writes both columns but cannot nudge them. The planner's sheet works in days, and the calendar drag moves the written time. Build it like this:
  - **The control.** Turn `PICKERS[k].field` (a selector) into a `get()`/`set(d)` pair per key. Add three reader keys (`rs`, `re`, `rw`) whose get/set read and write a sheet-local draft, not the form. `pickerHTML`, `syncPicker`, `fineTo`, `pickClock`, `shiftMinutes` and `shiftDays` then serve both homes unchanged in shape. Do not make a third copy beside `tplPkHTML`.
  - **The write.** Use `patch(id, fields, 0)` (index.html ~21640), not `planWrite`. code-rules.md, "A guarded change goes through the shared one", requires it. `planWrite` is a GET and then an unguarded PUT, so it is the wrong model for AC-3's 412. `patch()` already returns `err.fresh` on a 412, so AC-3's redraw is free. It already routes offline writes through the outbox (`queued`), so AC-8's offline half is free and A4's worry is answered. Copy only `planUndo`'s rule (skip if changed since) and `planRetry`'s shape.
  - **The sheet.** Use the planner's bottom-sheet CSS on the phone. On the desk, use `frame()`'s dialog (as `openWatch` does) rather than a new anchored panel, which saves the positioning code.
- **The smallest version** that tests the value: the reader's time link opens the sheet (tabs Start/End/Written, the picker, the new steps). Moves follow decisions 4 and 5. One debounced `patch()` per burst, with Undo, the 412 redraw and Retry. Plus the one order "change the times", its key and its palette row. If he still goes to Details after this, the rest is moot.
- **The cut**:
  - **Defer AC-7** (eight nudge orders, about 40 lines and the collision work) to slice 2. AC-1's "change the times" keeps CLAUDE.md's "every feature gets a voice order" rule. AC-7 also collides in meaning with the stopwatch's orders. "Start now" sets `start_date` but keeps the end, so on a finished span it is held at End: the opposite of what "start the timer" users expect. It needs its own care.
  - **AC-8's cold-open half is padding.** Opening from `st.byId` with no fetch is how every reader door already works. Its offline half is `patch()`'s existing behaviour. Keep only the single `offline.py` line as a check, and fold AC-8 into AC-3.
  - **AC-1 holds about seven behaviours**: four doors, the tabs, the contents, the Stopwatch button, the phone sheet, the desk panel, Escape/Back. Split it into the door (open, write nothing, which tab) and the layout (phone/desk, 44px, 16px, Escape/Back).
  - **AC-6 is mostly what exists.** The editor's Details already draws this control. Its new content is only the new steps and the 44px chips there. Its clause "and in the sheet opened by the same doors" is ambiguous and must go: see the required changes.
- **Served by what exists**: about 60%. That covers the picker markup and handlers, `FINE_X`/`fineOff`/`pickFine`, the wheels (`pickClock`), the base rule (`pickerBase`, a one-line change for decision 5), `patch()` (guard, 412, outbox), the toast with Undo, the bottom-sheet look, `frame()`, the `openWatch` dialog, and `VCMDS`/`KEYS`/palette plumbing. New code: the get/set seam, the hold at Start/End with its marked chip, the burst timer and saving mark, the tabs, and the header repaint.
- **Top risks** (likelihood x impact, then mitigation):
  - **Technical: element-id collisions and two writers (high x high).** `mountPicker` keys ids globally (`${k}_hh`), and `applyPicker` always marks the form dirty and arms autosave. A reader key that reaches `applyPicker` unchanged would autosave the editor's form. Mitigation: the get/set seam owns the dirty and autosave calls (only the editor keys arm them). The reader keys arm the burst timer instead. A tests.js case asserts that a reader move never calls `armAutosave`.
  - **Technical: optimistic state leaking (medium x high).** Making the header "follow before any request" by mutating the row in `st.byId` would put an unwritten value into the mirror and the list's sort, and a 412 would then compare against it. Mitigation: paint from the sheet's draft and leave the row alone until `patch()` reads it back.
  - **The frame budget (medium x medium).** Each slider `input` runs `applyPicker`: `syncPickers` over all keys (six with the reader's), `paintDet`, and now the header and a list row. Mitigation:
    - coalesce to one `requestAnimationFrame` per drag frame;
    - sync only the sheet's keys;
    - repaint only `.rdwhen` and the one row's node, never `renderList` or `landWrite` mid-burst;
    - add a perf.py scenario (a 60-step drag on the sheet at PHONE over the 4000 rows), asserting zero requests while held.
  - **The phone (medium x medium).** Twelve 44px chips (now, ten steps, clear) wrap to three rows at 393px. With the tabs, date, readout and slider the sheet is about 430px tall. The editor's `.dtpick .mini` chips are not 44px today and targets.py does not open a Details pane. Mitigation: steps in a fixed 5-column grid (−/+ pairs), and targets.py, keyboard.py and axe.py lines with the sheet open and with a Details pane open. editor.py checks that the slider drags inside the editor's scroller. Say "not checked on an iPhone" until he has tried it.
  - **Privacy, Secret entries (low x high).** A date-only PATCH of a Secret row is allowed (the server refuses only title, content and values, lcars_http.h ~3160), and dates are visible by design (confidential-entries.md 3). The leak is in the words: the toast, the 412 notice and any spoken read-back must name the entry by `calName` or `#id`, never a decrypted title. Mitigation: a tests.js case on a locked Secret fixture checks the toast's text.
  - **The public repo (low).** Fixtures are made up ("Workshop notes"), and the manual's examples must be too.
  - **Upkeep (medium).** A seam in a picker that two homes now share. Mitigation: libraries.md gets the get/set seam named in the same commit, so the template sheet's copy can join it later.
- **Cost of ownership**:
  - **Lines.** About 170 net production lines as specced (range 140-210): 3.8x the history's median of 45, and over the 123 per-feature budget. Per criterion, 8 ACs at about 21 lines each is inside 60. Slice 1 after the cuts is about 125. The steps merge −1d/+1d into the chip row, deleting `_dm`/`_dp`'s wiring.
  - **Vendored code.** None.
  - **Tests** (not counted against the budget): tests.js, about 100 lines (holds, bursts, a request count, 200/412/500, Undo, Secret toast); a perf.py scenario, about 25; lines in targets.py, keyboard.py, axe.py and offline.py; editor.py's drag; manual pages 01 and 05 rebuilt.
- **Kill criteria**:
  - After 30 days, the time sheet's writes are rare against Details' time edits. Measure by `crew_fix`-free `start_date` changes from the reader vs the editor, or simply by his word.
  - A slider drag on the sheet cannot hold p99 under 16.7ms on perf.py without dropping the header's live repaint.
  - Any written end before its start, or a silent overwrite of another device's change, is found in the journal.
  - Slice 1 lands over 200 net lines: then fold it back to Details opened from the reader and drop the sheet.
- **Required changes** (for REVISE):
  1. **AC-2**: say what the reader's header and the list row show for an entry with a start or end. Today `.rdwhen` shows only the written time, so "the header follows" is untestable. For example, `.rdwhen` reads "09:10-10:00" once a start is set. Either name it, or drop "the header and the list's row follow" and keep only the sheet's readout. Also say that the paint comes from the sheet's draft and the row is untouched until the PATCH lands. Name `patch()` as the write and drop the GET-then-PUT model.
  2. **AC-5, the analyst's open point**: keep "clear on Start takes off both". It does not contradict decision 4, which is about moving, not clearing. An end with no start is drawn nowhere: `paintDet` hides `dc_ed` without a start, and the calendar and the timer key on `start_date`. But the chip must say so before the tap: label it "clear both" when an end exists ("clear" when not), and its toast "#id start and end cleared" with one Undo restoring both. Write that into the AC.
  3. **AC-6**: delete "and in the sheet opened by the same doors". When the editor is open, the doors (the order "change the times", the key, the palette row) open Details on the Start pane. They never open a sheet that writes the server, so the two homes never both write (A1). State that a reader move never arms the editor's autosave.
  4. **AC-1**: split it into AC-1a, the doors and the tab chosen, writing nothing, and AC-1b, the phone sheet and desk dialog, 44px, 16px, width, Escape/Back. On the desk use `frame()`'s dialog, not "a panel by the link".
  5. **AC-7**: move it to slice 2 and write its order list exactly: one `say` per order with its aliases. Add "start now" against "start the timer" to the collision check, and say what "start now" does on a finished span (held at End, said).
  6. **AC-8**: fold its offline sentence into AC-3 ("offline, `patch()` queues it: waiting to send"), and drop the cold-open sentence.

## Round 2

**Verdict: GO**

**For the captain (ten lines):**
1. Problem: the slider and ± chips exist but sit three taps deep in the editor's Details. The time you tap in the reader opens the stopwatch, which cannot nudge.
2. Real: your order of 2026-12-03, and the history confirms it (folded away in 0.183.0, never removed).
3. Smallest version (slice 1): the reader's time opens a sheet (Start/End/Written) built from the existing picker. Each burst saves itself through the shared `patch()` with Undo. Steps are ±5m to ±1d, Start and End hold at each other, and there is one order, "change the times".
4. The eight spoken nudges are now slice 2, after you have used slice 1.
5. About 60% is already built: the picker, the slider, the wheels, `patch()` (412, offline queue), toast Undo, `frame()`, the bottom-sheet look.
6. Top risk: the picker is tied to the editor's form and global ids. A get/set seam per picker must keep a reader move from ever arming the editor's autosave (AC-3 now tests it).
7. Second risk: the slider drag. It is capped at one repaint per frame, of the sheet and `.rdwhen` only, and perf.py gets a scenario for it.
8. Third risk: the longer header text ("09:10-10:00") on a 393px phone header. targets.py must see `.rdwhen` at 44px and the header on one line.
9. Forecast: slice 1 about 130 net lines (range 115-150) against the 123 budget, roughly 1.05x. The median is 45. Kill at 200.
10. Verdict GO: all six required edits landed. What remains are builder notes, not spec defects.

**The required edits, checked:**
1. Header and write: landed (AC-3). `.rdwhen` reads the written time plus "09:10-10:00" / "from 09:10". It is painted from the draft, the row and list stay untouched until the write lands, and the write is `patch()`.
2. Clear on Start: landed (AC-6). The chip reads "clear both" when an end exists, the toast is "#id start and end cleared", and one Undo restores both.
3. Editor and doors: landed. AC-1 sends the doors to Details when the editor is open. AC-7 has no sheet clause. AC-3 says a sheet move never arms autosave and tests it.
4. AC-1 split: landed. AC-1 covers the doors, AC-2 the layout, and the desk uses `frame()`'s dialog.
5. Spoken nudges: landed as slice 2. Each order has its aliases, and the collisions ("start now" vs the stopwatch, "start N minutes earlier" vs `voiceTime`) are named. "Start now" on a finished span is held and said.
6. Offline: landed. It is folded into AC-4 ("waiting to send"), and the cold-open sentence is gone.

**Still to watch (none blocks GO):**
- **AC-1 "the sheet's key" names no key.** The builder picks a free one in `KEYS` and writes it into the help and manual 01. The QuickJS suite's KEYS-has-an-order check covers the rest.
- **Written in the sheet moves `created_at_utc`.** The PATCH takes it (lcars_http.h ~3068), so it works. But the list re-sorts when the write lands (AC-4). That is fine, but tests.js should assert the re-sort happens once, on the answer, not mid-burst.
- **AC-7 is scope, not padding.** It is the order's "editing it". It also changes the editor's shared behaviour: the new steps, 44px chips, and an empty start now beginning from the written time (decision 5). The existing tests.js picker cases (~226-243) that assume "from now" will need updating. That is a correction, not a loosening. Say so in the commit.
- **Budget.** The plan only reaches about 123 if it reuses `frame()` and the planner's sheet CSS verbatim, merges −1d/+1d into the chip grid (deleting `_dm`/`_dp`), and does not copy `planUndo`/`planRetry` but shares their shape. If the get/set seam pushes past 150, stop and report before adding more.
- **Not checked on an iPhone** until the captain has used the sheet: the bottom sheet, the slider in the editor's scroller, and the safe area.

**Kill criteria:** unchanged from round 1.
