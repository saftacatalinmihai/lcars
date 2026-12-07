# Visual and functional review: an entry's start and end, nudged in place

**Verdict: FAIL** (four High, no Blocker; AC-3 and AC-4 each miss a line of their own text)

Reviewed fresh, against docs/design/ui-rules.md, spec.md and
demo-script.md. The pictures are in
`~/.cache/lcars-scratch/demo-entry-time-nudge/shots/{before,after}/{phone,desk}/`.
Phone pictures are 393x852 at 2x (786 px wide), so a CSS px is two
picture px. The before pictures are main's page; step 9 (the stopwatch)
is the untouched neighbour. The walks were run bare in this worktree:
`test/targets.py` (0 failures) and `test/axe.py` (results below).

| # | Severity | picture or step | the rule broken (ui-rules.md, by name) | evidence (a walk's result, a before picture, a pixel diff) | how sure |
|---|---|---|---|---|---|
| 1 | High | after/phone/04-hold-at-end.png, 06-clear-both-chip.png (step 4, AC-5) | Overflow and truncation in the readout. The big readout wraps to "10 :" over "00", and its day wraps to "Fri 25 Sep" over "2026", once "held at the end, 10:00" (`.dtoff`, `margin-left:auto`) takes the row. Not broken in before/phone/08 or after/desk/04. | The picture is unambiguous. In the CSS, `.dtread` is a flex row with no `nowrap` on `b`, and this branch adds `padding:0 8px` to `.dtsel` under `(pointer:coarse)` (index.html:5446), which widens the readout from main's "09:10" to "09 : 10". The sheet grows 44 CSS px when the hold shows (its top goes from y=604 to y=516 in the picture). | Sure |
| 2 | High | after/phone/03-minus-15m-frame.png, after/desk/03b (step 3, AC-3) | Functional, AC-3: "show the new time, its distance from where it began ('−15m from 09:10')". After −15m there is no distance anywhere in the sheet. | `syncPicker` (index.html:18448-18456) re-anchors the fine slider on every move that is not the slider's own (`moved` → `pickAnchor`), so `fo` is 0 and `#*_fineread` is "". The distance shows only during a slider drag. | Sure (code and picture agree) |
| 3 | High | after/phone/03b, 05, 05b, 06b, 07 | The phone's frame ("whatever else docks to the bottom ... sits above the foot", and Headers' "nothing floats over content"), and Targets: the toast lies over the sheet's +5M to +1D row, five 44px targets, for as long as it is up. A second nudge right after a write hits the toast. | The pictures are unambiguous: the toast's box spans y≈1436-1564 and the + row is at y≈1400-1488. targets.py opens the sheet idle and failed but never with a toast, so the walk cannot see this. | Sure |
| 4 | High | after/phone/07-failed-retry.png, after/desk/07 (step 7, AC-4) | Functional, AC-4: "mark the readout 'not saved' in red with Retry". "not saved" is drawn in `--dim`, the same as "saved". Only the toast is red. | `#ts_st` has class `hint err`. `.hint` (index.html:1277) comes after `.err` (index.html:904) with the same specificity, so its `color:var(--dim)` wins. The picture's "not saved" is the same grey as 03b's "saved". | Sure (deterministic cascade) |
| 5 | Nit | after/phone/02→03→06b, after/desk/02→03b→07 | Layout shift (no rule by name). The status line `#ts_st` takes no room while empty. "saving…" adds 16 CSS px, the hold another 44 (finding 1), and "not saved" plus a 44px Retry more. When "clear both" removes the span line, the sheet drops by 16 CSS px. On the phone the steps are anchored to the bottom and do not move (rows stay at y=1344/1444), so only the head jumps. On the desk the dialog is centred, so the steps move about 9px under the mouse. | Pixel positions read off the pictures (the caller's "~33px" is in picture px: it is 16 CSS px). | Sure on the measure; low impact |
| 6 | Nit | after/phone/04, after/desk/04 (AC-5's chip) | The held chip's mark (`.mini.held`: `--dim` text, no bevel) is faint beside its neighbours. The amber read-out line carries the hold. On the desk, the +1H chip's lighter fill in 04 is probably the mouse's hover, not the mark. | Vision only | Medium-low |

## The four the demo-creator saw

1. The readout wrapping on 04 is **confirmed, High** (finding 1). It also happens on 06 (the same held state). The cause is this branch's coarse `.dtsel` padding meeting `.dtoff`. The same wrap can reach the editor's Details on a phone once its slider shows "−15m from 09:10".
2. No distance shown on a step is **confirmed, High** (finding 2). It is an AC-3 miss, not only a visual one.
3. The toast covering the + row is **confirmed, High** (finding 3) on 03b, 05, 05b, 06b and 07. In 05 and 05b the toast is not in the picture, but those steps come straight after 03b/04, so whether it is still up depends on timing. In 03b, 06b and 07 it is plainly over the row.
4. The height jumps are **confirmed, Nit** (finding 5). They are 16 CSS px, not 33. On the phone the step rows do not move, because the sheet is anchored to the bottom.

## Per AC

Each AC's check and its step's picture:

- **AC-1 (the doors)**: PASS. Picture 02 (phone and desk) opens on Start, a bottom sheet on the phone and `frame()`'s dialog on the desk. Before/02 opened the stopwatch. tests.js holds the doors, the tab, zero requests and `vMatch` (review.md, round 2).
- **AC-2 (the layout)**: PASS, with findings 1 and 3. The tabs, the span, the readout and its day, the slider, the −/+ pairs grid, now, clear / clear both, Stopwatch and Close are all in 02. targets.py reports 0 failures, with the time sheet and a failed write measured at the phone and at the desk under a finger. axe.py results are below.
- **AC-3 (a move and its write)**: FAIL on "its distance from where it began" (finding 2). The new time, the length ("08:55–10:00  1h 5m") and the header behind the sheet ("08:55–10:00") are all shown in that frame (03). "saving…" and then "saved" show, with no Save button.
- **AC-4 (the answer)**: FAIL on "'not saved' in red" (finding 4). The saving mark clears to "saved" and the toast offers Undo by `calName` (03b). The failure keeps 09:15 on screen with Retry (07). The toast reads "Garden plan: the times were not saved: the disk is full".
- **AC-5 (the hold)**: PASS functionally. The second +1H is held at 10:00, the length is "0m", "held at the end, 10:00" shows, and the chip is dimmed (04). The readout breaks, though (finding 1), and the chip's mark is faint (finding 6).
- **AC-6 (empty and clear)**: PASS. "clear both" shows with an end (02, 06) and "clear" without one (05 End, 06b). After it: "-- : --  not set", the header shows the written time alone, the toast reads "Workshop notes start and end cleared" with one Undo (06b), and the desk's hint reads "unscheduled".
- **AC-7 (the editor)**: PASS. Details shows the same steps in the −/+ grid with now and clear both (after/08, phone and desk). Its line "09:15–10:00" replaces main's "Fri 25 Sep 09:10 → 10:00" and its wrapping row of old steps (before/08). targets.py passes with a Details pane open.

## Phone and desk

- **The type**: the readout is the sans numeral main already had. The chips and tabs are uppercase Antonio, and the status and span lines are sans at `--fs-cap`. Nothing new is under 12px.
- **The black field and the bars**: unchanged. The sheet is the panel the stopwatch's sheet uses (the 09 neighbour), with the same head, the same Close pill at the foot, and the same corner radius.
- **The 44px targets**: targets.py has 0 failures, the sheet and its failed state included. The toast's cover (finding 3) is the walk's gap.
- **The 16px fields**: the date field and the readout's invisible selects are at `--fs-body`. keyboard.py was not rerun here.
- **The 320px reflow**: targets.py's reflow pass is in its 0 failures, but its tail did not name the sheet at 320. Finding 1 suggests 320 would wrap more.
- **The foot and the safe areas**: the phone sheet sits above the safe area with Stopwatch and Close at its foot, as the stopwatch sheet does.
- **The neighbour**: 09-stopwatch is the same, before and after, at both sizes. Only the reader header behind it changed, from "09-24 09:10" to "09:10–10:00".
- **No middle dots**: the facts in the span line are apart. The End tab's hint, "0m; America/New_York (UTC−4)", is a semicolon join that main already had.

## Accessibility (targets.py, axe.py)

- targets.py: **0 failures**. It covers the time sheet and a failed time write at the phone and at the desk under a finger, a Details pane, and no key hint on touch.
- axe.py: **0 failures** over 51 screens (55 violations, all `AXE_LEFT`'s, none new; the time sheet is in its walk per review.md, though the tail I kept did not name it).

Not checked on an iPhone: the sheet is a bottom sheet over the safe area, with its date field and the readout's selects bringing up the keyboard and the wheels. Headless Chromium only.
