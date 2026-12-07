# Design: an entry's start and end, nudged in place

Slice 1 (spec.md AC-1 to AC-7). The spoken nudges are slice 2 and are not
designed here beyond the seam they will call (`shiftMinutes`, `shiftDays`,
`applyPicker` on the sheet's or the form's keys). Fixtures are spec.md's,
made up ("Workshop notes", 09:10-10:00).

## 1. The UI

### 1.1 Plan (five lines)

1. The reader's time (`.rdwhen`) reads the written time and the span
   ("today 08:40  09:10–10:00") and opens the **time sheet**: `frame()`'s
   dialog, which the phone's block already draws as a bottom sheet and the
   desk as a centred card (`.dlg.times`, 420px as `.dlg.watch`).
2. In it a `.seg` of three tabs (Start, End, Written), one `.facts` line
   (the span, its length, the save state), and the editor's own picker
   (`.dtpick`, `pickerHTML`) for the tab, mounted on the sheet's keys.
3. The picker grows for both homes: steps ±5m ±15m ±1h ±3h ±1d as a
   5-column grid of −/+ pairs (`.dtsteps`), now and clear beside the date,
   44px under a finger, the hold at the other end, "clear both".
4. Every move paints once per frame (the sheet and `.rdwhen`, from the
   draft); a burst is one `patch()` 600 ms after the last move, none while
   the slider is held; Undo in the toast; failure red in the sheet with
   Retry.
5. The doors: the tap, `B`, the palette's "entry · change the times",
   "computer, change the times"; with the editor open, Details' Start pane
   instead.

### 1.2 The phone, 393x852 (touch): a bottom sheet

```
 ┌─ 393 ─────────────────────────────────────────┐
 │ ‹ List            (the reader, dimmed)        │
 │ Workshop notes                                 │ #rd_title
 │ [PERSONAL LOG] today 08:40  09:10–10:00        │ #rd_meta: kindBadge, button.rdwhen[data-times]
 │ ...                                            │
 ├────────────────────────────────────────────────┤ .dlg.times: frame(), phone block = bottom sheet
 │ TIMES                                          │ h2#dlgh (--fs-title, Antonio), sticky
 │ ┌──────────┬──────────┬──────────┐             │ .seg#ts_tabs role=group, aria-pressed
 │ │▓ START ▓▓│   END    │ WRITTEN  │  44px       │ .seg button / .on (--orange, --ink)
 │ └──────────┴──────────┴──────────┘             │
 │ 08:55–10:00   1h 5m   saving…                 │ .facts#ts_sum (--fs-meta, --txt2) + span.hint#ts_st
 │ ┌─ .dtpick[data-pick=rs] (--well) ───────────┐ │
 │ │ [ 04/03/2026      ]  [ NOW ] [CLEAR BOTH]  │ │ .dtrow: input[type=date] 16px/44px; .mini 44px
 │ │ 08:55  Wed 4 Mar           −15m from 09:10 │ │ .dtread: b.dthm 30px (.dtsel wheels 44px), #rs_when, .dtoff (--amber)
 │ │ ━━━━━━━━━━━━━━●━━━━━━━━━━━━━━━━━  44px     │ │ input.fine (FINE_X, the lit centre tick)
 │ │ [−5M ][−15M][ −1H][ −3H][ −1D]             │ │ .dtsteps: grid 5 x 1fr, gap 6px; .mini 44px
 │ │ [+5M ][+15M][ +1H][ +3H][ +1D]             │ │   (columns are −/+ pairs, PICK_STEPS' order)
 │ │ Europe/Paris (UTC+1)                       │ │ .hint#rs_hint (--fs-cap, --dim)
 │ └────────────────────────────────────────────┘ │
 │                        [STOPWATCH] [ CLOSE  ]  │ frame footer .row (sticky): .pill, .pill.go
 └────────────────────────────────────────────────┘ safe-area padding: the phone block's .dlg rule
```

About 470px tall of 852: the reader's title and header stay visible above
it, so the header's span is seen moving with the readout. At 368px tall
(the Duo on its side) the existing `.dlg` rule scrolls the sheet inside
with its heading and footer row pinned ("Fits 368"). At 320 wide the grid's
cells are 54px, still over 44 ("Reflow at 320px").

### 1.3 The desk, 1280x800 (mouse): frame()'s dialog

```
 ┌─ 1280 ─────────────────────────────────────────────────────────────────────┐
 │ header ...                                                                  │
 │ ┌ list ┐ ┌ reader ──────────────────────────────────────────────────────┐   │
 │ │      │ │ Workshop notes                                               │   │
 │ │      │ │ [PERSONAL LOG] today 08:40  09:10–10:00                      │   │
 │ │      │ │        ┌─ .dlg.times (max-width 420px, centred) ─────────┐    │   │
 │ │      │ │        │ TIMES                                            │    │   │
 │ │      │ │        │ [ START ][  END  ][ WRITTEN ]        .seg 34px   │    │   │
 │ │      │ │        │ 09:10–10:00   50m   saved                        │    │   │
 │ │      │ │        │ ┌ .dtpick ─────────────────────────────────────┐ │    │   │
 │ │      │ │        │ │ [ 04/03/2026 ]          [NOW] [CLEAR BOTH]   │ │    │   │
 │ │      │ │        │ │ 09:10  Wed 4 Mar                              │ │    │   │
 │ │      │ │        │ │ ━━━━━━━━━━━━━━━●━━━━━━━━━━━━━━━               │ │    │   │
 │ │      │ │        │ │ [−5M][−15M][−1H][−3H][−1D]   .mini compact    │ │    │   │
 │ │      │ │        │ │ [+5M][+15M][+1H][+3H][+1D]                    │ │    │   │
 │ │      │ │        │ │ Europe/Paris (UTC+1)                          │ │    │   │
 │ │      │ │        │ └──────────────────────────────────────────────┘ │    │   │
 │ │      │ │        │                      [STOPWATCH] [CLOSE]         │    │   │
 │ │      │ │        └──────────────────────────────────────────────────┘    │   │
```

A mouse keeps the desk's compact chips (ui-rules "Targets": the sizes are
the coarse block's). Keys: Tab through tabs, date, now, clear, the wheels,
the slider (its arrows step a position, Home/End its ends), the steps,
Stopwatch, Close; Escape closes and writes what is pending. The first
focus is the lit tab (`openOv`'s first focusable), so no keyboard rises on
a phone.

### 1.4 The header at 393px

`.rdwhen` (one button, `data-times`) holds two facts apart by `.fgap`
(ui-rules "Facts apart"): `relStamp(created_at_utc)` and
`spanWords(start, end, written)`:

| row | `.rdwhen` reads |
|---|---|
| no start | today 08:40 |
| 09:10-10:00, same day as written | today 08:40  09:10–10:00 |
| end on the next day | today 08:40  23:00–Thu 5 Mar 01:00 |
| start on another day than written | today 08:40  Fri 6 Mar 09:10–10:00 |
| start alone (a timer) | today 08:40  from 09:10  [⏱ 0:12:03] [STOP] |

`spanWords` puts a day (`dayShort`) before a time only when its day is not
its reference's (the start's is the written day, the end's the start's);
it replaces `detSpan`, so Details' summary reads the same words (and loses
its "→", a named tell). Measured by eye at 13px sans, tabular: badge
~100px + "today 08:40  09:10–10:00" ~165px = ~275 of the 365 the reader
gives at 393: one line. The running-timer row is ~385 and wraps its chip
to a second line inside `#rd_meta`'s flex-wrap: allowed, every target
44px and apart (targets.py, below); not a defect of this feature (the chip
is today's). Painted from the sheet's draft while a burst is pending
(`paintReadMeta` reads `ts.draft` for that id), from the row otherwise.

### 1.5 States, per control: what shows in the tap's frame

"Frame" is the next paint: every move goes through one
`requestAnimationFrame`, which runs before it.

| control | pressed | after the tap, same frame | pending (600 ms) | saving | saved | held | failed |
|---|---|---|---|---|---|---|---|
| `.rdwhen` | `:active` --amber | the sheet up (`sfx("panel")`), no request | - | - | - | - | - |
| a tab (`.seg button`) | `:active` | the tab lit (`setSeg`, aria-pressed), its pane shown | - | - | - | - | - |
| a step chip (`.mini`) | `:active` --orange fill, --ink | readout, `.dtoff` "−15m from 09:10", the length, `.rdwhen` | `#ts_st` "saving…" | "saving…" | "saved" | the chip `.held` (the disabled look, still live) and `.dtoff` "held at the end, 10:00" | `#ts_st` "not saved" `.err` + Retry `.mini`; the moved value stays |
| the slider | the thumb under the finger | readout and `.rdwhen` once per frame | nothing sent while held; the 600 ms start at release | as above | as above | `.dtoff` "held at the end, 10:00" (the readout) | as above |
| a wheel (`.dtsel select`) | the native wheel | readout, `.rdwhen` on change | as a chip | | | `.dtoff` held word | |
| the date (`input[type=date]`) | the native picker | as a wheel | | | | `.dtoff` held word | |
| now | `:active` | as a chip | | | | the chip `.held` | |
| clear / clear both | `:active` | "not set" / "no end", the span gone from `.rdwhen` and `#ts_sum` | | | | - | |
| Retry (in `#ts_st`) | `:active` | "saving…" | - | | | | again |
| Stopwatch | `:active` | nothing pending: the stopwatch at once; pending: the pill disabled, "saving…", the stopwatch when it lands | | | | | the sheet's failure stays; the stopwatch is not opened |
| Close, Escape, Back | `:active` | the sheet gone (`sfx("dismiss")`); a pending burst written at once | | | toast "Workshop notes 08:55–10:00, 1h 5m" + Undo | | toast "Workshop notes: the times were not saved: …" + Retry; `.rdwhen` back to the row |
| the toast's Undo | `:active` | `.rdwhen` (and the sheet, if open on it) back to the values the burst began from | | "saving…" | toast "Workshop notes put back" | | toast + Retry |

Offline: `patch()` answers `queued`: `#ts_st` "waiting to send" until the
outbox sends it (the sheet follows the journal, 2.4), then "saved". A 412
(here or by the burst's own check): the sheet drawn again from the
server's row, `#ts_st` "changed elsewhere", toast "Workshop notes was
changed elsewhere: drawn again as it is" (the planner's words), nothing
written. Every toast and `#ts_st` names the entry by `tsName(e)`:
`clsSecret(e) ? "#" + e.id : calName(e)`, so a Secret entry is its number.
The sheet's heading is "Times": no title in it at all.

### 1.6 ui-rules.md, rule by rule

| rule | how the sheet meets it | check |
|---|---|---|
| Type scale | only tokens and the readout's named 26/30px (`.dtread b`, existing) | rules.py [type] |
| Faces | tabs, chips, pills Antonio; readout, facts, hint the sans; numbers tabular | rules.py [faces] |
| Targets | coarse: `.seg button` 44 (existing), `.dtpick .mini` 44x44 and `.dtsel` 44 tall (new lines in the picker's own coarse block, the template sheet's rule generalised), date input and select 44, range 44, `.rdwhen` its `::before`; the grid's 6px gap keeps hit areas apart | targets.py: the sheet and a Details pane, 393 touch and 1280 touch |
| Icons | no glyph added; − is type in a label, as today | rules.py [icons] |
| One control per choice | in any one view a time has one control: the reader the sheet, the editor Details (the doors send the editor there, AC-1); ±1d and the 24h chips, two controls for one choice, merge into one ±1d step | editor.py [one-control] unchanged |
| Words | `relStamp`, `dayShort`, `fmtDur`; no ISO, no slug, no UTC talk in the sheet (its hint is the zone alone; Details keeps "field above is UTC", a raw-value place) | tests.js [words] case on the sheet |
| Facts apart | `#ts_sum` by `factsHtml`; `.rdwhen`'s two facts by `.fgap`; toasts with commas, no " · " | rules.py [dots], targets.py [dots] on the sheet |
| Hints by device | no key hint drawn in the sheet | targets.py [hints] |
| Colours, radii, census | no literal; `.dtsteps` uses gap 6px (in the census), `.dtsel` min-height 44px | rules.py [colours] [radii] [census] |
| No outlines | `.mini.held` is a fill and ink (the `:disabled` look), never a ring | rules.py [outlines] |
| No glow | none | rules.py [glow] |
| Reuse before building | `.dlg` (frame), `.seg`, `.dtpick`, `.mini`, `.facts`, `.hint`, `.err`, `.pill`. Two new: `.dtsteps` (a grid: `.dtrow` wraps 12 chips into three ragged rows at 393) and `.mini.held` (a live chip that cannot move further this way); both written into "Reuse before building" in the same commit | the reviewer |
| Every touched view has its states | 1.5's table; shots of each (empty, saving, saved, waiting to send, failed, held, clear both, a Secret entry's toast) | shots at 393 and 1280 |
| Hover | no new hover rule | rules.py [hover] |
| Every drag has a button | a new row: "The time sheet's and Details' fine slider dragged / `shiftMinutes` (the ± steps; the slider's arrows)" | rules.py [drag] |
| A focused field is never covered | the date field in a bottom sheet over the reader | keyboard.py: a line opening the sheet |
| Fits 368 | the `.dlg` rule's pinned head and foot | shots at 852x393 |
| Widths on one ladder | no width query; the coarse block only | rules.py [ladder] |
| Reflow at 320 | 5 x 54px cells | targets.py [reflow] on the sheet |
| Label in name | the tabs' and chips' names are their words; the slider and wheels keep their aria-labels | rules.py [label], axe.py |
| A segment says it is lit | `#ts_tabs` buttons carry aria-pressed in the markup, `setSeg` after | rules.py [segpressed] |
| axe finds nothing | `.seg` as `role=group` with a label (no tablist semantics to half-fill) | axe.py: the sheet at 390 and 1280 |
| Uppercase only in Antonio / one casing | `.mini`, `.seg button`, `.pill` | targets.py [uppercase] [casing] |
| No entrance motion | the dialog's existing rise; nothing new animates | rules.py [motion] |
| Buttons say what happens | Stopwatch, Close, now, clear, clear both, Retry | rules.py [verbs] |

Not checked on an iPhone: the bottom sheet's safe area, the slider in the
editor's scroller, the wheels. Said so in the report until the captain has
used it.

## 2. Performance

### 2.1 A drag repaints once per frame, the sheet and `.rdwhen` only

- The range's `input` runs `fineTo(k, x)` -> `applyPicker(k, d, src)`:
  the hold (two `parseUtc`), `PICK_HOMES.sheet.set` (a string into
  `ts.draft`), `moved`. No DOM write in the event.
- `moved` for the sheet is `tsMoved`: re-arm the timer (2.2) and, if no
  frame is booked, `ts.raf = requestAnimationFrame(tsPaint)`. Ten input
  events in a frame are one paint.
- `tsPaint`: `syncPickers("sheet")` (the three sheet pickers: about 40
  `textContent`/`value` writes, the panes of the two hidden tabs included,
  since End's length and Start's "clear both" follow the other), `#ts_sum`
  and `#ts_st`, and `.rdwhen`'s innerHTML when it differs. Never
  `refresh()`, `renderList`, `landWrite`, `paintDet` or the form's
  pickers: the row in `st.byId` is not touched, so the list's sort and the
  mirror do not move.
- The form's pickers are synced only by their home (`syncPickers("form")`),
  so an editor tick no longer syncs the sheet's three either.

### 2.2 No request while held; one patch() per burst

- `pointerdown` on a sheet slider (`tsHold`): `ts.held = true`, the timer
  cleared; `pointerup`/`pointercancel` on the window (once) let go and arm
  it. While held nothing is armed, so a drag paused mid-way writes nothing.
- `TS_WAIT = 600`: each move clears and re-arms one `setTimeout(tsFlush)`.
  `tsFlush` sends the columns whose draft differs from `ts.began` (what the
  burst began from) in one `patch(id, fields, 0)`: one GET, one PATCH, one
  read back. A move during the write leaves `ts.began` behind the draft, so
  the landing arms another burst.
- `closeOv` calls `tsLeave()` (one line, beside `dayKeep`, `oqKeep`,
  `planLeave`): a pending burst is flushed at once on Close, Escape, Back,
  or another dialog taking the panel.
- The list re-sorts once, on the answer (`landWrite(e)` after `patch()`
  read the row back): moving Written moves the row in the list then, never
  mid-burst.

### 2.3 The perf scenario

`times-drag` (PHONE, the 4000 rows): an entry given 09:10-10:00 in
memory, opened in the reader, `openTimes`, then `#rs_fine` held and moved
60 steps at 16 ms, released, 1 s settled. p99 ≤16.7 ms; the scenario
raises if any request to `/entries` is seen between the press and the
release. Main's page has no `openTimes` and sleeps instead (the planner's
pattern). `changed.py` adds it to `EDIT`, the sections that can slow it.

### 2.4 The sheet follows the journal

`viewShows("ov", "#ts_sum", tsFollow, () => ts.tmr || ts.held ||
ts.state === "saving")`: the views registry's own `busy`, so nothing is
drawn under a gesture or a write; idle, a row changed by another device
or the outbox's send draws the sheet again from the row (`tsTake`), which
is how "waiting to send" turns "saved".

## 3. Reuse map

| AC | delivered by | extension needed |
|---|---|---|
| AC-1 the doors | `.rdwhen` in `paintReadMeta` and `#rd_meta`'s click; `KEYS`; `paletteRows`; `VCMDS`; `vSaved` (the refusal, toast and spoken); `detPane` (the editor's door); `ROUTES` (Back) | `timesDoor()` (6 lines), `B` in KEYS, one palette row, one VCMDS line, `times` in ROUTES |
| AC-2 the layout | `frame()` (the phone block's bottom sheet, the desk's card), `.seg`/`setSeg`, `pickerHTML`/`mountPicker`, `.dlg.watch`'s width, `openWatch` | `openTimes(e, tab)`, `tsTab`; `.dlg.times` added to `.dlg.watch`'s selector; the steps grid (`.dtsteps`) |
| AC-3 a move and its write | `fineTo`, `pickClock`, `shiftMinutes`, `shiftDays`, `applyPicker` through `PICK_HOMES.sheet`; `patch()`; `relStamp`, `dayShort`, `fmtDur`, `factsHtml` | `tsMoved`/`tsPaint` (one rAF), `tsHold`, `tsFlush`; `spanWords` (replacing `detSpan`) and `rdWhen` |
| AC-4 the answer | `patch()` (412 with `err.fresh`, `queued`, `err.wrote`), `wroteUnread`, `toast` with Undo and Retry, `landWrite`, `viewShows`, `clsSecret`, `calName` | `tsWrite` (planWrite's shape on `patch()`), `tsUndo` (planUndo's rule), `tsTake`, `tsName` |
| AC-5 the hold | `applyPicker` | the hold read from the row's `stop`/`end`, `.mini.held`, the `.dtoff` word |
| AC-6 empty and clear | `pickerBase`, the clear chip | `from` in the row (the written time); Clear on Start taking `stop` too; "clear both" painted by `syncPicker` |
| AC-7 the editor | the same family in the `form` home | nothing of its own: AC-2's steps, AC-5, AC-6 and the coarse 44px come with the family |

## 4. Shared code changed

**The picker family, given homes** (ADR 0007). Interface: a `PICKERS` row
`{ col, home, blank, from, stop, end }`; `PICK_HOMES[home] = { get(p),
set(p, v), id(), moved(k) }`; `pickVal(k)`; `applyPicker(k, d, src)` (src:
the chip pressed, for the held mark); `syncPickers(home = "form")`. Rich
behaviour behind it: the DST-safe day step, the quadratic fine slider and
its anchor, the wheels, the hold at the other end, the empty start's base,
Clear on Start taking both, the length and "clear both" words. Callers:
the editor's Details (`form`: `dt sd ed`) and the time sheet (`sheet`: `rw
rs re`); named next: the template sheet (`tplPkHTML`, a third copy today,
TODO.md) and slice 2's spoken nudges (`shiftMinutes` on whichever home is
up).

**`spanWords(s, e, ref)`**: a span in words with a day only where it
differs from its reference. Callers: the reader's header (`rdWhen`) and
Details' summary (`paintDet`, replacing `detSpan`).

Both rows are in docs/architecture/libraries.md (updated with this design).

Not shared, on purpose: `tsWrite`/`tsUndo` follow `planWrite`/`planUndo`'s
shape (the toast's words, Undo skipped when the row changed since, Retry
where it failed) but sit on `patch()`, which `planWrite` does not; joining
them would move the planner onto `patch()`, a change of its own (TODO.md).

## 5. Data

No schema, no new kind. The entry's own `created_at_utc`, `start_date`,
`end_date` (UTC text), written by `PATCH /entries/<id>` with
`if_modified`. A Secret row's date-only PATCH is allowed by the server
(lcars_http.h's classified check refuses only title, content and values).

## 6. Flow

1. Tap `.rdwhen` -> `openTimes(e)`: `ts = { id, draft, began, stamp }`
   from the row in memory (no fetch), `frame("Times", …)`, the three
   sheet pickers mounted, `tsTab(start ? "rs" : "rw")`, `routeAs("times",
   id)`, `viewShows`, `openOv()`.
2. A move -> `applyPicker(k, d, src)`: held? set the draft, mark, `tsMoved`
   (re-arm, one rAF).
3. 600 ms quiet, or Close -> `tsFlush` -> `tsWrite(id, body, was)`:
   `patch(id, fresh => moved since ts.stamp ? throw 412 : body)`.
4. 200 -> `ts.began`/`ts.stamp` from the row, "saved", `landWrite(e)` (the
   list re-sorts once), toast with Undo. `queued` -> "waiting to send".
   412 -> `tsTake(err.fresh)`, "changed elsewhere". Else -> "not saved" +
   Retry; `err.wrote` -> `wroteUnread`.
5. Undo -> `tsUndo(id, was, wrote)`: the row still holds what was written?
   then `tsWrite(id, was, null, "undo")`; else "changed since: left as it
   is".

## 7. Refactor-before

1. **The picker's homes, behaviour unchanged** (T1): `PICKERS` rows by
   `col` and `home`, `PICK_HOMES` with the `form` home alone (what
   `applyPicker` did after its write moves into `moved`; the anchor's id
   into `id()`), `pickVal`; and the −1d/+1d buttons (`_dm`, `_dp`, their
   two handlers) merged into the steps as ±1d (`shiftDays`), where the 24h
   chips duplicated them (one control per choice). Net about −1: inside
   `maxRefactorNetLoc` 0.
2. `detSpan` replaced by `spanWords` (T3, with the header that needs it):
   net 0.

After these the sheet is a second row of `PICK_HOMES`, three rows of
`PICKERS` and its frame.

## 8. Growth forecast

| task | net production lines |
|---|---|
| T1 the homes (refactor-before) | −1 |
| T2 the steps, the hold, clear both, the base, 44px (AC-5, 6, 7) | +14 |
| T3 `spanWords`, the header (AC-3's header) | +3 |
| T4 the sheet (AC-1's tap, AC-2) | +45 |
| T5 the burst's write (AC-3, AC-4) | +51 |
| T6 the doors (AC-1) | +11 |
| **total** | **about +123 (range 105-145)** |

17.6 per AC (7 ACs), under `maxNetLocPerCriterion` 60. Against `growth.py
history`'s median of 45 per release it is 2.7x: this is a new view with
its own write path (tsWrite's states are the immediate-feedback rule's
pending, saving, saved, queued, refused and failed), where the median
release is a fix or a polish. At the 123 of `maxNetLocPerFeature`, with a
range that crosses it: **flagged**. Cuts agreed before building, taken in
this order if T5 lands the total over 123: the slider's hold by
`.fine:active` instead of pointer events (−3, Chromium checked, the
iPhone not; given back in review round 1: a touch drag held still lets go
of `:active` in Chromium, which times-drag's pause showed), the Stopwatch pill opening at once instead of waiting for the
write (−2), the sheet not following the journal (−4: "waiting to send"
then turns "saved" only on the next move or reopening). The critic's kill
line stays: over 200, fold back to Details opened from the reader.

## 9. Risks and ADRs

- ADR 0007, docs/adr/0007-picker-homes.md: one picker, two homes, the
  home owns the write. It reverses no ADR. `B` was the dock's key until
  ADR 0006 removed it; taking a freed key reverses nothing.
- **The fresh read hides a change.** `patch()` reads the row fresh and
  guards the PATCH with that read's stamp, so a change made on another
  device after the sheet drew would be written over. `fields(fresh)`
  throws a 412 of its own when `fresh.last_modified_at_utc` differs from
  `ts.stamp` and any of the three columns differs from `ts.began`.
- **The editor's tests change.** The `#dt_dm`/`#ed_dm` clicks become the
  −1d step; "a backwards range is named" becomes the hold; the 24h label
  is 1d; tests 3.5's two `[data-watch]` taps on a stopped entry open the
  stopwatch from the sheet's Stopwatch pill. Corrections, not loosening:
  said in the commits.
- **A reader over an unsaved form.** `landWrite` leaves a dirty form
  alone, and that form still holds the old dates: its next save would hand
  them back. So `tsFlush` saves a dirty form first, as `voiceWatch` does
  (`await save()`, and no write if the form is still dirty after it: the
  sheet says "not saved", Retry).
- **The reader's scroll** after the landing (`afterWrite` -> `select`):
  the stopwatch's path today; tests.js asserts `#readbody`'s scrollTop is
  kept, and if not, the landing paints `paintReadMeta` + `refresh()`
  instead.
- **H2 red flags this design raises**:
  - index.html outside one section: unavoidable for a feature with a key,
    a palette row and an order. T2 (editor and the style's "date + time
    picker"), T4 (editor, "motion"'s `closeOv`, "pages"' `ROUTES`, the
    style's "the stopwatch"), T6 ("pickers", "voice", "keyboard", editor).
    T1, T3 and T5 stay in "editor". `run.sh --changed` will pick every
    stage (pages and motion map to ALL): the full suite and perf run once.
  - The forecast at the budget, its range over it (section 8).
  - None of: a new `lcars_*.h`, a new top-level `/* =====` block (the
    sheet is a `/* ----------` subsection after the stopwatch, in
    "editor"), a vendored dependency, the classified block (only
    `clsSecret` is called), the csp block, `sw.js`, `scripts/engineer.py`,
    `lcars_engineer.h`, a schema change, an ADR reversing another.
