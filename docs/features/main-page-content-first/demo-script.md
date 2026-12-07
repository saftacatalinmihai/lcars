# Demo: the main page, content first

- **For whom, and the goal**: the journal's owner, on the iPhone Duo's
  outer display first, then a phone and a desk: to see that the list got
  the screen back, and where the count, Select, the view switch and
  Match's options went.
- **Seed**: made-up journals only, never the owner's: `shots.py`'s 85
  generated entries ("66 of 85") for its frames, and perf.py's fake API
  with `perf.journal(300)` ("262 of 300") for the frames no `shots.py`
  step takes and for every height measured. Before is main's page
  (`git archive main lcars-ui`, unpacked in scratch), after is the
  branch's at afd5849f.

## Steps

Each step is seen at 382x580 (the Duo's outer display, touch), and where
named at 390x844 (`shots.py --duo`'s phone, perf.py's `PHONE`: not
393x852) and 1280x800 (its desk, a mouse). The list's height is
`#listwrap`'s, at rest.

1. Open the console on the outer display -> the head is one row,
   `[LIST ▾] [search] [FILTERS]`, the rows start under it: 291px of list
   becomes 401 (50% of the screen to 69%); at 390x844, 555 becomes 665
   (66% to 79%) (AC-1, AC-7) - `duo_out-the-list.png`,
   `phone-the-list.png`, before and after.
2. Read the search box -> the count is its hint, "66 of 85", where the
   count row was (AC-2) - the same two pictures.
3. Press the `LIST ▾` pill -> the five tabs open on a row of their own in
   the same frame; a pick, a second press, Escape or a tap elsewhere
   folds them (AC-8) - `duo_out-the-switch-open.png`,
   `phone-the-switch-open.png`, after only (before, the tabs were always
   that row).
4. Pick Tasks -> the same one-row head, the pill saying `TASKS ▾`
   (AC-7, AC-8) - `duo_out-tasks.png`, `phone-tasks.png`, before and after.
5. Press Filters -> Match is off the search row; Text, Regex, Meaning,
   the three checkboxes and the scope are the drawer's first rows (AC-9) -
   before `duo_out-the-filters-drawer.png`, after
   `duo_out-after-the-drawer-at-its-top.png`; `phone-the-filters-drawer.png`
   both.
6. Press More -> Select is the second tile, on the sheet's first screen
   (AC-3) - `duo_out-the-more-sheet.png`, `phone-the-more-sheet.png`,
   before and after.
7. Type a word ("arena") -> the count row is back with its note and
   Select; the list is 350px, still over main's 291 (AC-1) -
   `duo_out-before-a-word-typed.png`, `duo_out-after-a-word-typed.png`.
8. On a desk, open the console -> the match options are folded behind
   **Match**: 533px of list becomes 607 (67% to 76%); the count row and
   Select stay (AC-4, AC-2) - `desk-the-list.png`, before and after.
9. Press Match (or say "computer, match options") -> the options row
   opens under the search in the same frame, the list at main's 533px
   (AC-4) - `desk-after-match-open.png`, after only.
10. Turn the outer display on its side, or open the Duo -> the list is
    as tall as it was: 313px at 594x368 (Match off its search row, as on
    every phone), 578px at 669x867 and 296px at 951x585, the tablet
    untouched (States, "Sizes") - `duo_out_l-the-list.png`,
    `duo_in-the-list.png`, `duo_in_l-the-list.png`, before and after.

AC-5 (the manual) and AC-6 (the leftovers' words) have nothing to show
on the page; their checks are in review.md and qa.md.

## The pictures

<reports/2026/12/main-page-content-first-before-and-after-6922d6ac.html>

One page, the pictures inlined, before and after side by side on a desk
and stacked on a phone, each captioned with its size and the list's
height in px and as a share of the screen; a table of the list's height
at all nine sizes, main and the branch, closes it. No picture is
committed. On the box they are under `~/.cache/lcars-scratch/mainpage/`:
`before/` (main's `shots.py --duo`), `demo-after/` (the branch's, 180
frames, taken through the job line) and `demo/` (the extra frames,
`extra.py` that took them, `heights.json`, `build.py` and the page).
The frames keep `shots.py`'s names (`<size>-<screen>.png`) rather than
`NN-<step>.png`, so a before and its after share a file name.

## Release notes

On a phone the list gets the screen back, and on a desk a row of it.

- **On a phone** (under 600 wide) the head is one row, `[LIST ▾]
  [search] [FILTERS]`: 401px of list at 382x580 where there were 291,
  665px at 390x844 where there were 555.
- The count is the search box's hint ("66 of 85"); **Select** is the
  second tile under **More**. A word typed, or select mode, brings the
  count row back.
- The view switch is one pill naming what shows: a press opens the five
  tabs in place, and a pick, a second press, Escape or a tap elsewhere
  folds them. `t`, "tasks" and the ⋯ tile are still one step.
- **Match** is off the row: its options are the first rows of the
  Filters drawer, the dot on **Filters**.
- **On a desk** the match options fold behind **Match** (1280x800: 533px
  of list to 607). A tablet is unchanged.
- **Spoken**: "computer, match options" (or "search options").

## Known limits

- Not checked on an iPhone: every picture is headless Chromium.
- The phone's frames are 390x844 (`shots.py --duo`'s), not 393x852.
- The switch open and Match open have no before picture: main has
  neither state.
- Tasks from the switch is two taps where the tab was one.
- The two seeds differ (85 and 300 entries), so the count in the extra
  frames reads "262 of 300"; the heights do not depend on it.
