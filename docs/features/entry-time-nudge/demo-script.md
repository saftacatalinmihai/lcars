# Demo script: an entry's times, nudged in place

**For** the captain, who logs an entry and then finds its start or end a
little off: the walk shows the time sheet that a tap on the reader's time
opens, first on a phone and then on a desk, beside main's page as it was.

**Seed**: perf.py's fake API (`perf.journal(300)`, made-up rows), with
three of them given made-up titles and a 09:10-10:00 span on their written
day: "Workshop notes", "Garden plan" and "Reading list". The fake keeps
what a PATCH writes, and can refuse one with a 500 ("the disk is full").
None of it is the owner's journal. The pictures were taken in headless
Chromium at 393x852 (touch, 2x) and 1280x800, through `engineer.py job`.
Main's page (`git archive main lcars-ui`) and the branch's were walked by
the same script.

**Pictures**: reports/2026/12/entry-times-the-time-sheet-before-after-202933d4.html. They are kept in
`~/.cache/lcars-scratch/demo-entry-time-nudge/shots/{before,after}/{phone,desk}/`,
never in the repo.

## Steps

| # | Step | AC | What is seen (after) | Main (before) |
|---|---|---|---|---|
| 1 | Open "Workshop notes" in the reader | AC-3 | The header reads the written time and then the span: "Fri 25 Sep, 10:00   09:10–10:00" | The written time and then the start alone, "09-25 09:10" |
| 2 | Tap the time in the header | AC-1, AC-2 | The Times sheet (a bottom sheet on the phone, a dialog on the desk) opens on Start: the tabs Start, End and Written; "09:10–10:00  50m"; the 09:10 readout and its day; the fine slider; −5m to −1d over +5m to +1d; now; "clear both"; Stopwatch and Close. Nothing is fetched | The tap opens the stopwatch |
| 3 | Tap −15m | AC-3, AC-4 | In that frame the readout reads 08:55, the sheet's line "08:55–10:00  1h 5m", the header behind it 08:55–10:00, and "saving…" appears. A moment later "saved" appears with the toast "Workshop notes 08:55–10:00, 1h 5m" and Undo | No sheet: the times move only in the editor's Details |
| 4 | Tap +1h twice | AC-5 | The second +1h is held: Start stops at 10:00 (End), the +1h chip is dimmed as held, the readout says "held at the end, 10:00", and the length is "0m" | In the editor, +1h three times carries Start to 12:10, past its 10:00 end ("12:10 → 10:00") |
| 5 | Open the End tab, then the Written tab | AC-2 | End: 10:00, with now and clear. Written: 10:00, with now and no clear. The span line stays above them both | The editor's Details (the end chip "→ 10:00") |
| 6 | On Start, tap "clear both" | AC-6 | Start and End both go: Start reads "-- : --  not set", the header shows the written time alone, and the toast says "Workshop notes start and end cleared" with one Undo | In the editor, Start's chip reads only "clear", whether or not there is an end |
| 7 | On "Garden plan", with the server refusing writes, tap +5m | AC-4 | The value stays at 09:15 on screen; under the span, "not saved" appears in red with Retry; the toast reads "Garden plan: the times were not saved: the disk is full", with Retry | No sheet, so there is no write to fail |
| 8 | Open "Garden plan" in the editor, Details, Start | AC-7 | The same steps (−5m to −1d, +5m to +1d), now and "clear both", with 44px chips on the phone; the Details line reads "09:15–10:00" | The old steps: now, ±15m, ±1h, ±3h, ±24h and clear, in one wrapping row; −1d and +1d beside the date; the line reads "Fri 25 Sep 09:10 → 10:00" |
| 9 | The neighbour: the sheet's Stopwatch button on "Reading list" (main: the stopwatch opened on it) | AC-2 | The stopwatch's view is unchanged: 0:50:00, "09:10 → 10:00", Resume, Start over and Clear | The same |

Every step has its pictures at both sizes, before and after. Main has no
pictures for steps 3 and 5 beyond its editor's Details (step 8's before
picture), and none for step 7.

## Release notes

From `changelog.d/data-lqj-entry-time-nudge.md` (minor, unnumbered until
the deploy):

- **web** An entry's times nudged in place: tap the time on the reader's header (it now reads the span, such as 09:10–10:00, or "from 09:10"), press **B**, pick "Change the times" or say "computer, change the times", and the Times sheet opens on Start, End and Written, a bottom sheet on a phone and a dialog on a desk. Each time has its readout, a fine slider an hour either side, steps from five minutes to a day earlier and later, now, clear, and the span's length; every move shows at once, and a second after the last one it is written by itself (saving, saved, waiting to send offline, changed elsewhere, or not saved in red with Retry), with Undo in the message. Start never passes End and End never comes before Start: the step that tried is marked as held. Clear on Start reads "clear both" when there is an end and takes both off, one Undo putting them back. The sheet's Stopwatch button opens the stopwatch. In the editor, Details' Written, Start and End get the same steps (−1d and +1d now among them) and holds, 44px under a finger, and an empty start's first step begins from the written time, no longer from now; there **B** opens Details on Start.
