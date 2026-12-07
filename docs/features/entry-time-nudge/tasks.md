# Tasks: an entry's start and end, nudged in place

Slice 1 (AC-1 to AC-7), in order; each task writes its check first, then
the code. design.md is the plan (its section numbers below). Every task
ends with `make check` untouched (no C), clang-format not needed (no C),
and `lcars-ui/test/run.sh --changed`, through the job line when it picks a
slow stage (`scripts/engineer.py job data-lqj -- lcars-ui/test/run.sh
--changed`; "queued" ends the turn). Screenshots before T2 and after T6
(`shots.py`, the reader with the 09:10-10:00 fixture, Details' Start pane,
393x852 and 1280x800). Fixtures are made up ("Workshop notes").

H2 marks a task touching index.html outside one section.

- [x] T1 (refactor-before; AC-7 groundwork) files: lcars-ui/index.html
  ("editor": the picker family only), lcars-ui/test/tests.js | check
  first: tests.js's picker cases (~182-286) rewritten for the merged step:
  the `#dt_dm`/`#dt_dp` clicks become the −1d/+1d chips (`data-off`
  "-1440"/"1440", labelled 1d, a calendar day by `shiftDays`), every other
  assertion unchanged | code: `PICKERS` rows `{ col, home, blank }`,
  `PICK_HOMES` with `form` alone (`get`, `set`, `id`, `moved` = what
  `applyPicker` did after the write), `pickVal(k)`, `syncPickers(home =
  "form")`, the boot's mount of the form's keys; `_dm`/`_dp` and their two
  handlers deleted | done when: tests.js green, `growth.py` net ≤0 for the
  commit (`maxRefactorNetLoc` 0), `run.sh --changed` green. Commit
  "Picker family: a home per picker, ±1d one step (entry-time-nudge,
  refactor)" with its fragment `changelog.d/data-lqj-entry-time-nudge.md`
  (minor; the text grows with the tasks).

- [x] T2 (AC-5, AC-6, AC-7) **H2: "editor" and the style's "date + time
  picker"** files: lcars-ui/index.html, lcars-ui/test/tests.js,
  lcars-ui/test/editor.py, lcars-ui/test/targets.py,
  docs/design/ui-rules.md | check first: tests.js: the steps are −/+ 5m
  15m 1h 3h 1d in `.dtsteps` (ten, in pairs), now and clear in the date
  row; a blank start's −15m is the written time −15m (decision 5; the old
  "from now" corrected); +1h on Start of 09:10-10:00 held at 10:00, its
  chip `.held`, `.dtoff` "held at the end, 10:00"; −1d on End held at the
  start (replacing "a backwards range is named"); the slider and a wheel
  held the same way; clear on Start reads "clear both" with an end and
  takes both, "clear" without; editor.py at 390: every `.dtpick .mini` and
  `.dtsel` 44px, a drag on `#sd_fine` inside the editor's scroller moves
  the start; targets.py: a view "a Details pane" (`editKey()`, Details
  open, `detPane("sd")`) at 393 and 1280 touch | code: the rows' `from`,
  `stop`, `end`; `pickerBase` from `from`; the hold and `src` in
  `applyPicker`; the held word and the clear label in `syncPicker`;
  `PICK_STEPS` gains 5m; the CSS `.dtsteps` grid, the picker's own
  `@media (pointer:coarse)` (`.dtpick .mini` 44x44, `.dtsel` 44 tall: the
  template sheet's rule generalised), `.mini.held` beside `.mini:disabled`;
  ui-rules.md: "Reuse before building" gets `.dtsteps` and `.mini.held`,
  "Every drag has a button" the fine slider's row (`shiftMinutes`) | done
  when: tests.js, editor.py, targets.py, `test/tplsheet.py` (the shared
  `.dtsel` rule) and rules.py green.

- [x] T3 (AC-3, the header) files: lcars-ui/index.html ("editor":
  `paintDet`, `paintReadMeta`), lcars-ui/test/tests.js,
  lcars-ui/test/targets.py, lcars-ui/test/editor.py if its summary check
  reads "→" | check first: tests.js: `.rdwhen` reads "<relStamp>" then
  "09:10–10:00" for the fixture, "from 09:10" for a start alone, the end's
  day when it is another day, the start's day when not the written day;
  Details' summary the same words, no "→"; targets.py: on the reader with
  the fixture at 393 touch, `.rdwhen` 44px and `#rd_meta` one line high |
  code: `spanWords(s, e, ref)` replacing `detSpan`; `rdWhen(r)`;
  `.rdwhen`'s two facts apart by `.fgap` | done when: green.

- [x] T4 (AC-1 the tap, AC-2) **H2: "editor", "motion" (`closeOv`),
  "pages" (`ROUTES`), the style's "the stopwatch"** files:
  lcars-ui/index.html, lcars-ui/test/tests.js, lcars-ui/test/targets.py,
  lcars-ui/test/axe.py, lcars-ui/test/keyboard.py,
  lcars-ui/test/buttons.py if it names the reader's time | check first:
  tests.js: a tap on `.rdwhen[data-times]` opens `.dlg.times` with zero
  requests (the fake API's count), on Start for the fixture and on Written
  for an entry with no start; the tabs `aria-pressed`, one pane shown; a
  sheet move changes `ts.draft` and `.rdwhen`, leaves `st.byId`'s row, the
  form's fields and `autoTmr` alone and the body not `dirty`; Escape,
  Close and `history.back()` close it; the Stopwatch pill opens
  `.dlg.watch`; the running chip still opens the stopwatch; tests 3.5's
  two `[data-watch]` taps on a stopped entry move to the sheet's Stopwatch
  pill (a correction, said in the commit); targets.py and axe.py: a view
  "the time sheet" at 393 touch and 1280 (and 320 for reflow); keyboard.py:
  a line opening the sheet so its date field and wheels are focused at
  16px | code: the `/* ---------- the time sheet ----------` subsection
  after the stopwatch: `ts`, `TS_COLS`, `TS_TABS`, `tsName`, `openTimes`,
  `tsTab`, `tsMoved` (one rAF), `tsPaint`; `PICK_HOMES.sheet` and the
  `rw rs re` rows; `paintReadMeta`'s `data-times` (the draft while a
  burst is pending) and `#rd_meta`'s click; `times` in `ROUTES`; `tsLeave`
  in `closeOv` (a stub that T5 fills); `.dlg.times` in `.dlg.watch`'s
  selector | done when: green, `test/buttons.py` (a new dialog with a
  route) through the job line.

- [x] T5 (AC-3 the write, AC-4) files: lcars-ui/index.html ("editor"),
  lcars-ui/test/tests.js, lcars-ui/test/offline.py | check first: tests.js
  with the fake API: three −5m taps in a burst are one PATCH of
  `start_date` alone with `if_modified`, after `runTimers()` past 600 ms;
  none while `ts.held`; a Close mid-burst writes at once; 200: "saved",
  the row and the list from the answer (the list re-sorted once, on the
  answer, for a Written move), the toast's Undo puts back the burst's
  start values, and is refused ("changed since") after another write; a
  row changed since the sheet drew (its stamp moved): nothing written,
  the sheet drawn from the server, "changed elsewhere"; the fake API's 412
  the same; 500: "not saved" `.err` with Retry, the draft kept, Retry
  writes it; a locked Secret fixture: every toast and `#ts_st` say `#id`,
  no title; a dirty form saved first; `#readbody`'s scroll kept;
  offline.py: a sheet move with the network cut reads "waiting to send",
  then "saved" once it is back | code: `TS_WAIT`, `tsHold`, `tsArm`,
  `tsFlush`, `tsWrite`, `tsUndo`, `tsTake`, `tsFollow` with `viewShows`
  | done when: green; `growth.py report` for the branch at or under 123,
  else design.md 8's cuts in its order, and a word to the caller if still
  over.

- [x] T6 (AC-1 the doors) **H2: "pickers", "voice", "keyboard",
  "editor"** files: lcars-ui/index.html, lcars-ui/test/tests.js | check
  first: tests.js: `B` with an entry read opens the sheet, with the editor
  open opens Details on Start (`#eddet` open, `dc_sd` on) and no sheet,
  with none open toasts "no entry is open"; the palette's "entry · change
  the times" the same; "change the times" and "set the times" through
  `vMatch` reach `timesDoor` whole, collide with no other order (the
  stopwatch's, `voiceTime`'s); [doors] green with no new
  `DOORS_MISSING` | code: `timesDoor()`; KEYS `{ key: "B", … }`; the
  palette row; the VCMDS line under the stopwatch's head | done when:
  green.

- [x] T7 (AC-3, the frame budget) files: lcars-ui/test/perf.py,
  lcars-ui/test/changed.py | check: the scenario itself: `times-drag`
  (design.md 2.3) raising on any `/entries` request while held | done
  when: `scripts/engineer.py job data-lqj -- python3
  lcars-ui/test/perf.py times-drag` p99 ≤16.7 ms, and main's page skipping it.

- [x] T8 (AC-1, AC-2: the manual and the record) files:
  site/manual/pages/01-write.md ("Change when it happened": the reader's
  time, the sheet, the steps, B, "computer, change the times"),
  site/manual/pages/05-tasks.md ("Time something": the Stopwatch pill in
  the sheet, the running chip), site/manual's built pages and
  lcars-ui/manual/ (`python3 site/manual/build.py`),
  changelog.d/data-lqj-entry-time-nudge.md, TODO.md (the template sheet's
  `tplPkHTML` as a third home; the stopwatch's `watchWrite` and the
  planner's `planWrite` onto `patch()`; slice 2's spoken nudges),
  docs/architecture/libraries.md (read against the code as built) |
  check: `site/manual/test/manual.py` | done when: green, the examples
  made up.

- [ ] T9 (all) files: none new | check: the full suite once, through the
  job line (`scripts/engineer.py job data-lqj -- lcars-ui/test/run.sh`,
  perf included: pages and motion moved), then `scripts/engineer.py
  live-suite data-lqj` (the page reads entries), `test/editor.py`,
  `test/offline.py`, `test/buttons.py`, `test/back.py` (a new route) |
  done when: all green; the after-screenshots published
  (`scripts/report.py publish`) and handed to a fresh-context reviewer
  with ui-rules.md, the diff and one untouched neighbour (the stopwatch);
  the report says "not checked on an iPhone" (the sheet, the safe area,
  the slider in the editor's scroller, the wheels).
