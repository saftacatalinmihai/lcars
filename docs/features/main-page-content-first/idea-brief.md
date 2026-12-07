# Idea brief: the main page, content first

- **Problem**: at rest the console's main page spends its height on
  controls, not entries. On the iPhone Duo's outer display upright
  (382x580) four bands stand above the list: the header to 62px, the
  pane's switch to 118, the search row to 170, the count row to 228. The
  list then has about 290px before the foot's 60px band: **50%** of the
  screen, three whole entry rows under two day bars. A 393x852 phone gives
  the list 66%. On the desk (1280x800) the list starts about 267px down
  (67%): the search options take two rows that are always open, under the
  switch and the field.
- **Who**: the journal's owner, on a phone (393x852), the Duo's outer
  display (382x580 upright, 594x368 on its side) or a desk (1280x800).
- **The job it does**: opening the console shows the journal; a control
  used weekly does not cost a row every day.
- **Success measure** (checked in Chromium on the suite's synthetic
  journal, list layout, no search, nothing picked):

  | Size | The list's share now | Target | Whole entry rows now -> target |
  |------|----------------------|--------|-------------------------------|
  | 382x580 | 290px, 50% | 348px, 60% (slice 2: 404px, 70%) | 3 -> 4 (slice 2: 5) |
  | 393x852 | 556 to 564px, 65% | about 614px, 72% | +1 |
  | 594x368 | about 260px, 70% | unchanged (its head is this already) | "Fits 368": >= 4 |
  | 669x867, 951x585 | the tablet | unchanged: not touched | unchanged |
  | 1280x800 | about 533px, 67% | about 599px, 75% | +1 at least |

  The targets are today's reading plus the band removed (58px on a phone,
  66 on the desk); the two readings of today differ by a few px, so the
  gate's floors sit under the targets (spec, AC-1) and the kill line at
  382x580 is 340px. And: `perf.py` in budget, no listener on the scroll,
  net code lines near zero (the budget is +123).
- **Constraints**: no schema change and no entry written (nothing here is
  data); every control keeps its key (`KEYS`), its palette row and its
  voice order (`VCMDS`), and answers in its frame; nothing leaves the DOM
  ("Headers", "Fits 368"); 44px targets under a finger; the LCARS brief
  (ui-rules.md: tokens, `.pill`, `.seg`, `.mini`, the elbow frame, the
  foot with New); "No entrance motion"; the ladder's numbers only. Growth:
  about 123 net lines per feature in `index.html` (`.sdlc/budgets.json`),
  so merge and delete before adding. Performance: `perf.py`'s frame
  budget (`idle`, `scroll`, `scroll-up`, `rail`, `search`,
  `layout-switch`, the desk's two), CSS only. The manual
  follows (`site/manual/pages/00-start.md`, `02-find.md`).
- **Non-goals**: the reader, the editor, the chats and the sheets; the
  filters column's content; the header's ranking ("Headers"); the deck;
  the tablet (600 to 1099 wide), which nobody complained of; a new
  function in the Duo's column (brainstormed below, a feature of its own
  once the owner has tried a tap there).

## The controls at rest

Use is a plausible guess (D daily, W weekly, R rarely), not a measurement.

| Control | Where | Use | Also reached by |
|---------|-------|-----|-----------------|
| LCARS brand (reset) | header | R | key `c`, "clear filters" |
| Clock, version, "n LIVE" | header | read | key `h`; display only |
| Today, Voice, Chats | header (phone: the chosen four) | D | `d`/`P`, `m`, `A`; the ⋯ sheet; orders |
| More (⋯) | header | D | holds Reload, Sound, Config and the rest |
| Graph, Stars, Course, Deck, New | header (desk) | W, New D | `v` `S` `O` `D` `n`; ⋯ on a phone; orders |
| List, Tasks, Month, Planner, Media | the pane's switch | Tasks D, others W | `t` `M` `b` `i`; "tasks", "show it as a list", "media", "planner ..."; ⋯; the filters column's own Month, Tasks, Media (a known duplicate) |
| Search field | search row | D | `/`, "search for ..." |
| Match | search row (phone) | R | its options' orders; no key of its own |
| Filters (+ count) | search row (phone) | W | "show the filters"; key `1` on a desk |
| Text / Regex / Meaning, Match case, Whole words, Not matching, scope | options row: behind Match on a phone, always open on a desk | R | "search by meaning for ...", "match case", "whole words only", "invert the match", "search titles only" and its kin; `/pattern/` and `~` typed |
| The count ("66 of 85") | count row | read | the search field's placeholder on the short phone (`qHint`) |
| Select | count row | W | `x`, "pick several", a palette row; a ⋯ tile on the short phone |
| « (fold the list) | count row (desk) | R | key `2`, "hide the list" |
| Day bar's Read | list | D | `d` |
| The year rail | list's right edge | W | `{` `}`, the rail's keys |
| New (tap; hold for the dial) | the foot (phone) | D | `n`, `q`, `N`, "new entry" |
| Filters column: the heat map, seven view buttons, Views, Kind, Tags, State, Written, Sort, help | desk: open at rest, 250px; phone: the drawer | W | `K` `C` `Y` `X` `V` `H` `u` `?`, their orders; folds to a rail by `1` |

What the table says: the count row holds one read-out and one weekly
button, both of which already have another home on the short phone; the
desk's options row is rarely used and always open; nothing daily sits in
either.

## Four directions (382x580)

**A. Chrome that folds on scroll.** The switch, the search and the count
slide away as the list scrolls down and return on a scroll up.

```
at rest (unchanged)             scrolled
+----------------------------+  +----------------------------+
| LCARS 08:28  TODAY ... MORE|  | LCARS 08:28  TODAY ... MORE|
| LIST TASKS MONTH PLAN MEDIA|  | THU 3 MAR        3    READ |
| [search......] MATCH FILTER|  | row                        |
| 66 of 85            SELECT |  | row                        |
| FRI 4 MAR TODAY   1   READ |  | row  ... (456px, 79%)      |
| row                        |  | row                        |
| row ...  (290px, 50%)      |  | row                        |
|                    + NEW   |  |                    + NEW   |
+----------------------------+  +----------------------------+
```

Cost: about +50 lines, a scroll reader. Risk: high. At rest, where the
problem was measured, nothing changes; it moves the rows under the finger
(pull to sync, the sticky day bar, the rail), sits badly with "No
entrance motion", and puts work on the scroll path `perf.py` measures.

**B. One bar less: the short phone's head on every phone.** Under 600
wide the count row goes at rest; the tablet (600 to 1099) is not touched.
The bare count is the search field's placeholder ("loading n/total"
while the journal loads) and Select a tile of ⋯: both built already for
screens under 420 tall (`shortPhone`, `qHint`, the `:placeholder-shown`
rule), so the rule widens instead of new code. The count line returns, as
that rule has it, while text is typed and in select mode. On the desk the
options row folds behind Match exactly as on the phone: folded at rest,
its `.hot` dot owning up to an option that is set.

```
+----------------------------+
| LCARS 08:28  TODAY ... MORE|   62
| LIST TASKS MONTH PLAN MEDIA|  118   .seg #laysw
| [66 of 85....] MATCH FILTER|  170   #q, .pill
| FRI 4 MAR TODAY   1   READ |
| row                        |
| THU 3 MAR         3   READ |
| row                        |
| row                        |
| row          (348px, 60%)  |
|                    + NEW   |  #lfoot, unchanged
+----------------------------+
```

Cost: about -10 to +15 net (the CSS moved out of the short phone's block,
two `shortPhone()` gates widened, one `VCMDS` line, the desk's fold).
Risk: low. At rest the count is a grey placeholder; Select is one tap
further on a phone. The short phone has shipped this way since slice C2.

**B2. The switch as one pill (a second slice, on the owner's go).** B,
and under 600 wide the pane's switch shows only its lit tab, as one pill
at the head of the search row. A press opens the five tabs in place; a
pick closes them. Match leaves the row for the top of the Filters drawer,
where how to search sits with what to search.

```
at rest                         the pill pressed
+----------------------------+  +----------------------------+
| LCARS 08:28  TODAY ... MORE|  | LCARS 08:28  TODAY ... MORE|   62
| [LIST] [66 of 85..] FILTERS|  | LIST TASKS MONTH PLAN MEDIA|  116   .seg #laysw
| FRI 4 MAR TODAY   1   READ |  | [LIST] [66 of 85..] FILTERS|
| row                        |  | FRI 4 MAR TODAY   1   READ |
| THU 3 MAR         3   READ |  | row                        |
| row                        |  | THU 3 MAR         3   READ |
| row                        |  | row                        |
| row                        |  | row                        |
| row          (404px, 70%)  |  | row                        |
|                    + NEW   |  |                    + NEW   |  #lfoot, unchanged
+----------------------------+  +----------------------------+
```

Cost: about +30 lines over B, one `tests.js` line. Risk: low to medium.
Tasks, used daily, becomes two taps on a phone (its key `t`, "tasks" and
the drawer's Tasks do not change); Match is one tap deeper; the lit tab
alone must say there are others (the pill's `aria-expanded`, its caret).

**C. The search to the thumb (dropped).** B, and the search row is not drawn at
rest either: the foot's band, empty but for New, carries Search and
Filters, and its LCARS bar the count. The field appears, focused, while a
search is typed or kept.

```
+----------------------------+
| LCARS 08:28  TODAY ... MORE|   62
| LIST TASKS MONTH PLAN MEDIA|  118
| FRI 4 MAR TODAY   1   READ |
| row                        |
| THU 3 MAR         3   READ |
| row                        |
| row                        |
| row                        |
| row          (400px, 69%)  |
| SEARCH FILTERS 66/85 + NEW |  #lfoot
+----------------------------+
```

Cost: about +60 to +90 (two foot buttons, the row's shown state, the
short phone's and the tablet's variants). Risk: medium. The foot is
shared with select mode's actions, New's dial, the toast and the tape
deck; "The phone's frame" must be rewritten; a search is one tap further.

Why C is dropped: it is backwards. It takes the search, used daily, off
the face to save the height of the switch, used weekly, and B2 hides the
weekly control instead for more room (70% against 69%), a third of the
code and a foot left as it is.

**Recommended: B as slice 1**, the smallest version that fixes it: one
whole row more on every phone and the desk for about no new code, by
making the page's own short form the rule. **B2 is slice 2**, the owner's
call at the go/no-go (Q2): with B now, or later on B's pictures.

## The Duo's edge column, beyond Back

The column is the right 84 points of the 466-point screen, black, 580
tall; the system's clock and wifi take its top 151, and in Safari (not a
home-screen app) its controls stand there too. Ranked by gain against
risk. T: needs a tap there. D: display only, safe either way.

1. **Status light** (D): live, offline, syncing, an alert, as one LCARS
   block. Frees the header's status pill.
2. **The count and the place** (D): "66 of 85" and the month scrolled to.
   The count then needs no row and no placeholder.
3. **The rail's scale** (D, scrubbing T): the years and months drawn in
   the column, the list winning the rail's width.
4. **Voice's light and read-out** (D): listening, and the last order
   heard, clear of the rows.
5. **Unread marks** (D): chats waiting, open questions.
6. **A recording's timer** (D) while dictating.
7. **New** (T): at the thumb; the foot's 60px band could go (+10%).
8. **The pane's switch, upright** (T): five segments down the column;
   frees 56px.
9. **Voice** (T): push to talk under the thumb.
10. **Search and Filters doors** (T): direction C without the foot.
11. **Today / top of the list** (T).
12. **Back** (T): today's only tenant.

If taps do not register there: the column is display only (1 to 6), every
control stays in the 382 console where it is, Back is the system's
gesture and the spoken "back", and `#bBackCol` with its `pointerdown`
listener goes. If no display use ships either, the widening goes whole
(about 90 lines: `duoCol`, `html.duocol`, `#bkcol`, the four
`device-width:466px` queries, `duo.py --column`, the manual's line).

## The leftovers audit (0.437.0 to 0.439.1)

Of the reverted attempts no code remains: no `html.duo` rule, no strip
element, no safe-area Back. What is left is words and names:

- `lcars-ui/test/duo.py` 26-33: `--column`'s header still describes
  0.438.0 (28-29: "Back in the page's right 52px - its box against the
  strip", broken over two lines).
- "The Back strip" for what is now a column: `duo.py` 26, 606, `STRIP`
  (616, 725-726); `index.html` 13983, 13991; `ui-rules.md` 836.
- `index.html` 4701: "as it was", pointing at a predecessor that is gone.
  (The same words at 54298 are the course map's, and stay.)
- `tests.js` 14328 cites "duo-side-controls AC-5", and `duo.py`'s column
  walk (698 to 756) carries `AC-1`, `AC-2` and `AC-3` in its comments and
  messages: the ACs of a feature with no `docs/features/` directory.
- `TODO.md` has no item for what iphone-duo.md 12 leaves open (the tap
  unconfirmed on the phone), while the manual (`00-start.md` 21) promises
  "A tap goes back one step".
- Kept on purpose: iphone-duo.md 12's first paragraph and CHANGELOG.md
  (history). Live and in use: `duoCol`, `html.duocol`, `--duocol`,
  `#bkcol`, `#bBackCol`, `backStep`, `backSaid`, `paintBack`, the 466
  line of the ladder, `duo.py --column`, `libraries.md` 122.

## Assumptions

- A1: direction B is slice 1 and stands alone; nothing moves on scroll
  (A is out).
- A2: "at rest" is the List layout, no search, nothing picked, the
  journal loaded.
- A3: the desk is in scope for the options row only; its filters column
  and top bar stay.
- A4: the column gets nothing new in this feature; its code stays as it
  is, and only its stale words are fixed.
- A5: Match needs an order of its own ("match options"): it has none
  today, on the phone either; the options' own orders already exist.
- A6: at rest the bare count lives only as the search field's
  placeholder on a phone; the count line returns while text is typed or
  entries are picked, as on the short phone today.
- A7: the phone is the ladder's `phone` query (under 600 wide, or under
  421 tall up to 1099). The short-phone query itself is not widened: what
  is keyed on it (the bar down the left edge, the version mark) stays.
- A8: the filters column's own Month, Tasks and Media buttons are left to
  views-as-layouts' slice 7.

## Open risk: the column's code (closed at the go/no-go)

The owner confirmed that a tap on Back in the column works on the real
iPhone Duo: the column's code stays, no kill criterion is written, and
TODO.md gets one item instead, "the Duo's column can carry more than
Back", pointing at the ranked list above (New, 7, is its first candidate:
the foot's 60px). Adding a control there is not this feature's.

## Open questions

BLOCKING, for the owner:

- Q1: does a tap on Back in the column register on the real phone?
  Answered: yes. Nothing is added there in this feature (A4).
- Q2: slice 1 alone, or slices 1 and 2 together? Answered: both together.

Everything else proceeds on its default, as the assumptions above.

Examples are made up, never the owner's names or data.
