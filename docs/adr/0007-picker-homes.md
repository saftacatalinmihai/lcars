# ADR 0007: One date and time picker, two homes; the home owns the write

- **Status**: proposed (the architect, for entry-time-nudge; accepted when
  its first task lands)
- **Date**: 2026-12-03, the architect, on the captain's GO for
  docs/features/entry-time-nudge (decisions 1-5 of its idea brief)
- **Context**: the editor's picker family (`pickerHTML`, `mountPicker`,
  `PICKERS`, `PICK_STEPS`, `fineOff`/`fineTo`, `pickClock`, `shiftMinutes`,
  `shiftDays`, `pickerBase`, `applyPicker`, `syncPicker`) is bound to the
  form: each `PICKERS` row names a form field by selector, and
  `applyPicker` always marks the form dirty and arms the entry's autosave.
  The feature needs the same control a second time, in a sheet off the
  reader's time, whose moves are written to the server by themselves
  (decision 2) and must never arm the editor's autosave. The template
  sheet already made a second copy (`tplPkHTML`, `tplPkStep`, `tplPkFine`),
  the shape this must not repeat.
- **Decision**:
  1. **A picker's value lives in its home.** A `PICKERS` row names a
     column (`col`), a `home`, and its relations (`from`: where an empty
     one starts, decision 5; `stop`: the other end it may not pass,
     decision 4; `end`: which side it is). `PICK_HOMES` holds each home's
     four verbs: `get(p)`, `set(p, v)`, `id()` (whose row the fine
     slider's anchor belongs to) and `moved(k)` (what a move does after
     the value is set). Two homes: `form` (the `#e_<col>` fields; `moved`
     marks the form dirty, arms the autosave, syncs the form's pickers
     and paints Details, exactly what `applyPicker` did) and `sheet` (the
     time sheet's draft; `moved` schedules one paint per frame and the
     burst's write). Every family function reads and writes through these,
     so the markup, the handlers and the arithmetic stay one copy.
  2. **The sheet writes through the shared guarded change.** A burst of
     moves is one `patch(id, fields, 0)` about 600 ms after the last move
     (none while the slider is held), or at once when the sheet closes; its
     `fields(fresh)` refuses as a 412 when the row moved since the sheet
     drew it, so `patch()`'s own fresh read cannot hide another device's
     change. No GET-then-PUT of its own, no `if_modified:` typed.
  3. **A home's rules are the row's, not a branch.** The hold at the other
     end, the empty start beginning from the written time, and Clear on
     Start taking the end too hold in both homes alike, because they are
     read from the row's `from`/`stop`/`end`.
- **Alternatives considered**: a copy of the picker for the sheet (as
  `tplPkHTML` did): about 60 lines more, and a third copy to keep in step;
  the sheet writing into the hidden form fields and saving through the
  editor's `save()` (the critic's two-writers risk: the editor's autosave
  and the sheet both writing one row, and a reader with an unsaved form
  handing back old dates); `planWrite`'s GET-then-PUT (unguarded,
  code-rules.md's "A guarded change goes through the shared one").
- **Consequences**: + one control and one set of handlers for every date
  and time an entry has; the template sheet's copy can join as a third
  home (`tpl`) later, deleting `tplPkHTML`'s family (TODO.md). + The
  editor's pickers gain the hold, the 5-minute steps and the empty start's
  base for free. - Every family function now takes its home's verbs
  instead of a selector: a new caller must add a home, not reach for
  `$("#e_...")`. - The ids stay global (`${k}_hh`), so two homes may never
  use one key; the keys are distinct by name (`dt sd ed` the form's, `rw
  rs re` the sheet's).
- **Revisit when**: a third home is wanted (the template sheet, the
  planner's sheet in minutes), or the sheet is ever shown while the editor
  is open on the same entry (then the two homes would both hold the row,
  which this design rules out at the doors: AC-1).
