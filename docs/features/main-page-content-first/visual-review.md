# Visual and functional review: the main page, content first

**Verdict: PASS** (no Blocker; one High, two Medium, four Nit)

Reviewed at ea4fd1de by a reviewer who did not build it, against
`docs/design/ui-rules.md`, spec.md and demo-script.md. Pictures: main's in
`~/.cache/lcars-scratch/mainpage/before/`, the branch's in `demo-after/`
(180 frames) and `demo/` (the extra frames). No heavy command was run: the
walks' results are read from the job logs (the full `run.sh`, job
data-lqj-20261204-131454, and the two perf compares after it). My own
measures are pixel reads of the pictures (a before against its after for
all 171 shared frames; the placeholder's colour).

| # | Severity | picture or step | the rule broken (ui-rules.md, by name) | evidence (a walk's result, a before picture, a pixel diff) | how sure |
|---|---|---|---|---|---|
| 1 | High | `duo_out-the-list.png`, `phone-the-list.png`, `duo_split-the-list.png` (step 2) | "No colour literals outside :root" (4.5:1 for text) and "No glow" (a placeholder is `--dim`, audit.py 2.6) | The count "66 of 85" is drawn in `#757575` on the field's `rgb(28,28,36)`: 3.67:1, read from the pixels of all three frames. The page sets no colour on `#q::placeholder` (only `#e_head::placeholder` has one), so it is Chromium's default, not `--dim`; audit.py 2.6 works the pair out from `--dim` and never sees it, and axe does not test placeholders. Main draws "Search the journal" in the same grey, a hint; this change makes that text the only place the count is shown at rest on a phone, where main had it in `--amber` and `--txt` on the count row. One line would do (`#q::placeholder{color:var(--dim);opacity:1}`), with audit.py's line then true. | High for Chromium (measured). Not known for Safari, whose default placeholder grey is lighter: not checked on an iPhone. |
| 2 | Medium | `duo_out-after-the-drawer-at-its-top.png`, `phone-the-filters-drawer.png`, `duo_out_l-the-filters-drawer.png` (step 5) | "Reuse before building" (the drawer's groups are `.grp` under a numbered section bar); "The pane's layouts" asks only for "the Filters drawer's first rows" | Text, Regex, Meaning, three checkboxes and "title + content" stand under the drawer's head with no bar and no word saying they are the search's: every other group there (Activity, Views, Kind, State) has its bar, and on main the same rows opened under the search box, which named them. The select's name ("Search in") is an `aria-label` only. Nothing wraps badly or is cut at 382: the scope has its own line, whole. design.md's risk 2 left this to this review. | Medium: a judgement, no check can hold it. |
| 3 | Medium | no picture | "Every touched view has its states" | Not drawn in any frame: the hint while loading ("loading 300/1200"), the dot on Filters (a phone) and on Match (a desk) with an option off its default, select mode on a phone with the head back, the empty state under the one-row head, and 320 wide. Their checks pass (tests.js on `qHint`, `.hot` and the pick bar; targets.py's reflow at 320), so this is pictures missing, not a fault seen. The dot is a `" ·"` after the label: its size and contrast on Filters are unjudged. | High that they are missing; nothing known wrong. |
| 4 | Nit | `duo_out-after-the-drawer-at-its-top.png`, `phone-the-filters-drawer.png` | "Targets" and "The literal census does not grow" (one component, one padding) | In the drawer the mode's segments are equal widths at 44px tall: TEXT has about 16px each side, MEANING ends flush against the group's rounded right end (0 to 2px). Not cut. The desk's row (`desk-after-match-open.png`) is tight too, as on main. | Medium |
| 5 | Nit | the same drawer frames | spacing: one left edge per group | Row 1 (the segments) and the scope start at the drawer's 10px edge, row 2 (Whole words, Not matching) about 10px further in, the checkbox labels' own padding. | Medium |
| 6 | Nit | `duo_out-the-more-sheet.png`, `phone-the-more-sheet.png` (step 6) | "Icons" (an icon says what its control does) | Select's tile is drawn with `i-duplicate` (two squares), the symbol the editor's ⋯ sheet uses for Duplicate: one drawing, two actions. On main only the short phone showed it; now it is the second tile on every phone. | High that it is the same symbol |
| 7 | Nit | `duo_out-the-list.png` against `duo_out-tasks.png` | "The pane's layouts" ("The one search box says what it searches") against the same section's "the count is the search box's hint" | On the List the box reads "66 of 85" alone, with no lens and no word that it searches; on Tasks it reads "Search the tasks". The rule was written to allow it, and it reads as a hint, not as typed text (grey, where a typed word is `--txt` on the warmed fill: `duo_out-after-a-word-typed.png`). | Low: the rules allow it. |

Looked for and not found: a radius or shadow off the tokens, a system-blue
focus ring (the ⋯ sheet's first tile has the page's amber `:focus-visible`,
as on main), a gradient the brief does not have, a mono label, a middle-dot
meta string, mixed type sizes on the search row, anything clipped,
overlapping or wider than the screen at 382, 385, 390, 594 or 852.

By name, as asked:

- **The search row**: the pill, the field and Filters share one middle
  line, 44px each within the bevels' pixel, gaps about 8px each side of
  the field, at 382, 385 and 390. Pass.
- **The pill**: the lit segment's fill with the page's text caret (▾, the
  kind chip's, "Icons": type, not an icon); `LIST ▾` and `TASKS ▾` read as
  a control that opens. Pass.
- **The switch open** (`duo_out-the-switch-open.png`,
  `phone-the-switch-open.png`): main's five tabs, the same row, 8px higher;
  no label cut; the field and Filters under it. Pass.
- **The first day bar**: tight under the search row, no rule between; no
  rule in ui-rules.md asks for one. Pass.
- **The ⋯ sheet**: three columns as on main, Select second, on the first
  screen at 382x580 (BUG-2 fixed in the picture). Pass, but for Nit 6.
- **The desk's Match**: a `.pill` beside the field where the options row
  was; pressed, the row opens under the search as main drew it always
  (`desk-after-match-open.png`). Match looks the same open as shut (the
  open row is its answer); its dot is not pictured (finding 3).
- **The drawer's first screen**: at 382x580 the Kind bar starts at 570px
  of 580 where main had it at 412, and at 594x368 the first screen is the
  options and the heat map's top. The rule asks for the options first, so
  no finding; said for the owner.

- **Per AC**: its check's result and its step's picture, pass or fail
  - AC-1: pass. `duo: 0 findings` in the full run (the floors at 382x580
    and 390x844, the typed word); 291 to 401 and 555 to 665 in
    `demo/heights.json`; `duo_out-the-list.png`, `phone-the-list.png`,
    `duo_out-after-a-word-typed.png` (the head back, 350px).
  - AC-2: pass, with finding 1. tests.js 0 failures; "66 of 85" in the
    field on the phone's frames, "Search the journal" and the count row
    kept in `duo_in-the-list.png` and `desk-the-list.png`. Loading: not
    pictured.
  - AC-3: pass. tests.js, targets.py and duo.py on the ⋯ sheet;
    `duo_out-the-more-sheet.png`, `phone-the-more-sheet.png`; no Select
    tile on the desk's or the tablet's sheet.
  - AC-4: pass. tests.js; `desk-the-list.png` before and after (533 to
    607), `desk-after-match-open.png` (533). The 1440x900 floor's run
    (`duo.py --sizes DESKTOP`) is not in the logs I read: not seen.
  - AC-5: pass. `manual: ... ok` in the full run. Nothing to see.
  - AC-6: not a picture's; review.md has the greps.
  - AC-7: pass. As AC-1; `duo_out-tasks.png`, `duo_split-tasks.png`.
  - AC-8: pass. tests.js, targets.py and duo.py's "the switch open"; the
    two frames. The four ways of folding are tests.js's, not pictured.
  - AC-9: pass. tests.js; no Match on the row in any phone frame, the
    options first in the drawer's three frames. The dot: not pictured.
- **Phone and desk**: the phone's frames at 382x580, 385x571 and 390x844
  hold the change and nothing else moved in them. Untouched neighbours, by
  pixel diff: `duo_out-the-reader.png` and `duo_out-the-editor.png` are
  the same to the pixel, and so are 51 more frames; `duo_in-the-list.png`
  (the tablet) differs in the clock's digits only (x 129-220, y 50-78),
  and every `duo_in` and `duo_in_l` frame but the planner's in the header's
  strip only (the clock and the glint; the planner's today line besides).
  On the desk the reader's and the editor's panes are the same but for a
  one-level dither in the action bar's fill (max delta 1); the list's
  column moved up 70px, which is AC-4. `duo_out_l` and `phone_side` lose
  Match from the row and nothing else.
- **Accessibility** (targets.py, axe.py): `targets: 0 failures` (two
  expected failures, the desk's day grid, not this change's), `axe: 0
  failures`, `duo: 0 findings`, `keyboard: 206 places, 348 field checks, 0
  failures`, rules 202 ok, audit 184 ok. Neither axe nor audit.py reads a
  placeholder's drawn colour (finding 1).
- **The full run**: that `run.sh` exited 1 on perf alone (`open`,
  `stars3d-fly`); both passed in two fresh compares after it (jobs
  data-lqj-20261204-132953 and -133322). No one run is green end to end
  in the logs I read.
- Not checked on an iPhone: every picture is headless Chromium, and the
  change touches the phone's frame, the drawer and the ⋯ sheet. The
  placeholder's grey in particular is the browser's own.
