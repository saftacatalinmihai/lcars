# Critique: the main page, content first

**Verdict: REVISE**

The direction is the right first cut and costs about nothing. The spec
around it is not ready: nine ACs for a change of about zero lines, two
checks that do not exist where the spec says they do, a grep that hits
code that has nothing to do with Back, and new behaviour slipped in
under "reuse".

- **Is the problem real?** Yes. The order is direct, and the pictures
  bear it out. In `before/duo_out-the-list.png` at 382x580 the header ends
  at 62, the switch at 118, the search at ~170 (a rule at 178), the count
  row at ~228, and the foot band takes 520-580. That leaves the list
  ~292px (50%): one row under today and two under yesterday, with a third
  cut off. The brief's numbers hold to within a few px. At 393x852 I read
  ~556px, not 564 (66% → 65%), which is immaterial. At 1280x800 the list
  starts at ~267 (the options row is ~66px and the count row ~43). TODO.md
  has no item for this. The evidence is the order alone.
- **Build at all?** No view, setting or palette row does this. But ~90%
  of B is already built for the short phone: the `:has(#q:placeholder-shown)`
  rule that hides `#listhead` (index.html 6286), `qHint` (15203), the ⋯
  sheet's Select tile gated by `shortPhone()` (15693, 15705), and the
  phone's `#bSopts` fold with its `.hot` dot (5598-5600, 15174). B means
  moving those rules out of the short-phone block, not writing a feature.
- **Served by what exists**: ~90%. The only new code is a Match order and
  the desk's CSS move.

## Is B too timid? (vs A, C, and what was missed)

B takes 50% to 60% (+1 row). That fixes the count row, the band the
pictures show is weakest: one read-out and one weekly button. It is the
right slice to ship first. It is not the whole answer to "barely any
room". Against the other bands at 382x580:
- **Header (62px)**: it holds four 44px pills. With the 44px rule and the
  elbow's bar, ~8px is the most it can give. Hiding the version and the
  live count would give no height. Not worth it.
- **The switch (56px)**: five tabs at rest for a control the brief rates
  weekly (Tasks daily, which has `t`, "tasks" and the drawer's Tasks).
  This is the biggest band the analyst kept, and the bolder small move is
  here (B2 below). On the short phone it already shares the search's row.
  At 382 wide five 44px segments plus a field plus Filters do not fit.
- **The foot (60px)** is a band for one 44px New. It is the brief's frame
  ("the foot with New"), so it stays, unless the Duo's column takes New
  (see the column).
- **A** (fold on scroll) leaves "at rest" unchanged and puts work on the
  scroll path. Rejected, rightly.
- **C** moves the *daily* search off the face to save a *weekly*
  switch's worth. It is backwards: hide the weekly control, not the
  daily one.
- **B2, the missed one** (a second slice, the owner's call on B's
  pictures): under 600 wide, at rest, `#laysw` shows only its lit
  segment as one pill on the search row ([LIST] [search…] [FILTERS]).
  Match moves to the top of the Filters drawer, where how to search sits
  with what to search. A press opens the five segments in place. 382x580
  then gives ~404px (70%), five rows, more than C's 69%, and the foot is
  untouched. Cost ~+30 lines and one `tests.js` line. Tasks becomes two
  taps (its key and order do not change).

## The numbers

- AC-1's check does not exist. `duo.py`'s `GATE` (86) has no `PHONE`,
  and the fit walk counts rows only at `height <= 420` (304). It counts
  nothing at 382x580 or 393x852. The analyst's doubt is right: the gate
  does not measure 393x852. AC-1 needs a new `duo.py` line and `PHONE`
  added to `GATE` (+~25 s on the screens stage), or a `tests.js` line on
  the layout's numbers. Name which.
- AC-5 names "`targets.py`'s desk pass: the height". targets.py checks
  tap targets, not the list's height. Put the height in the same
  `duo.py` line.

## Each AC

- AC-1 / AC-2: testable once the check above exists. AC-2's four sizes
  are "unchanged". If the tablet is kept out (below), AC-2 shrinks to
  "Fits 368" as it stands.
- AC-3: **new behaviour inside "reuse"**. The short phone's rule hides
  the head whenever the field is empty, loading included. Bringing the
  line back for "a matcher is on" or "loading" is new code and new
  states. Regex set with an empty query filters nothing, so cut it.
  Loading can be `qHint`'s placeholder ("loading 300/1200"), one
  expression. Keep only: the head back while text is typed or a pick is
  on (what the CSS does now).
- AC-4: today's tile calls `pickMode(true)`, it does not press `#bPick`.
  Say "opens select mode". The tile exists already, so the AC is just
  "the `shortPhone()` gate widened". Fine.
- AC-5: "kept open while an option is off its default" and "after a
  reload" contradict the phone's existing design (folded, a `.hot` dot
  owning up). That is new state with nothing calling for it. Use the
  phone's fold and dot on the desk as they are.
- AC-6: the "match options" order is a real gap today (the phone's Match
  has none, against CLAUDE.md's voice rule). One `VCMDS` line, so keep
  it. Merge it into AC-5.
- AC-7: **padding**. Empty, offline and failed are not touched by
  hiding a row. Loading folds into AC-3. Drop it.
- AC-8: **padding**. `display:none` nodes stay in the DOM ("nothing
  leaves the DOM"), so the node count cannot move. A pin to main's count
  is a test line with no signal. Keep "perf.py holds" (the run.sh gate)
  and the growth line. Drop the pin.
- AC-9: the grep `as it was\. \*/` also matches index.html 54298 (the
  course map's "comes back as it was. */"), so as written it fails or
  forces an unrelated edit. Anchor it to 4701 or reword. Also missing:
  `duo.py` 29 ("52px … the strip"), and duo.py's `AC-3 …` messages (829,
  835) citing ACs of a feature that has no directory.
- Missing: the manual as an AC (`00-start.md`/`02-find.md` name the
  count row and Select). manual.py fails without it anyway, but say it.
  The `buttons.py` phone pass is named in AC-4 and is a 6-minute heavy
  job: run it once at the end, not per iteration.

## Risks

1. **Tablet changed unasked** (likely x medium). A6 gives 669-1099 the
   phone's head, a size nobody complained of, with room to spare. Keep
   B to `PHONE_MQ` and the short phone. AC-2 then holds by construction.
2. **Discoverability** (medium x low). The count is visible only as a
   grey placeholder, and Select sits behind ⋯. The short phone has
   shipped this way since C2 with no complaint, and both have orders and
   keys. Accept.
3. **The column's ~90 lines, untested on the phone** (certain x upkeep).
   The manual promises "A tap goes back one step", which nobody has seen
   work. It is not this feature's to delete, but a TODO item with a
   deadline is not enough: make it a kill criterion (below).
- `shortPhone()` reuse: `moreShown`'s gate and `qHint`'s branch change
  meaning. Rename the predicate's use, not the media query, so the
  landscape's "version mark hidden" and others keyed on `SHORT_MQ` stay.
  The frame budget: CSS only, no scroll listener. Low risk. Privacy:
  nothing is read or written. Public repo: the examples are made up.

## The edge column

Worth a slice only if a tap registers there. If one does, **New in the
column** (7) is the one with a measured gain: the 60px foot goes, and
with B that is ~408px (70%), with B2 ~465 (80%). Status (1) and count
(2) are display-only and cheap, but in Safari its own controls stand in
that column, and as display-only they keep 90 lines alive for a light.
Fantasy for now: the upright switch (8), scrubbing (3), push-to-talk
(9), the search doors (10). They are taps on a surface where no tap has
been confirmed, and a column of five is too narrow for LCARS labels.

## Cost of ownership

B as revised: production net about -10 to +15 (the CSS moved, the
`shortPhone()` gates widened, one `VCMDS` line, the desk fold). That is
under the history's median of +30 (n=20). Tests: ~4 `tests.js` lines
and one `duo.py` fit line. No vendored code. B2: +30 more.

## Kill criteria

- At 382x580 the list is under 340px, or "Fits 368" loses a row: revert.
- The owner reaches for Select or the count weekly and finds them gone:
  put the count row back on phones above 600 tall.
- The column: if no tap on `#bBackCol` registers on the phone by the
  next Duo slice, delete `duoCol`, `html.duocol`, `#bkcol`, the 466
  queries and `duo.py --column`, and correct the manual's line.

## Required changes

1. Five ACs: (1) the heights at 382x580 and 393x852, by a named new
   `duo.py` line; (2) the count row gone at rest on phones (not the
   tablet), back while typed or picking, loading in the placeholder;
   (3) Select's tile on every phone; (4) the desk's options folded with
   the phone's dot, plus "match options"; (5) the leftovers grep, fixed
   as above, plus a TODO item for the tap.
2. Drop the node pin, AC-7, the "matcher on" state and the reload
   persistence. Keep the tablet out.
3. Put B2 to the owner, on B's pictures, in place of C.

## Round 2

**Verdict: GO** (slice 1; slice 2 on the owner's go, as specced)

Each point of round 1, checked against the revised files and the code:
- The height check: named now. `duo.py` `GATE` (86) gains `"PHONE"`, and the floors
  go in `fit_walk` after the `height <= 420` block (304-307), before the
  `SCREENS` loop. `perf.PHONE` is 390x844 (perf.py 71). Resolved.
- The desk's height no longer cites targets.py. Resolved (shots.py plus a
  `DESKTOP` floor). The loading state is the placeholder, and "matcher on" is gone.
  Select "opens select mode". The reload persistence is gone. "match options" is merged
  into AC-4. The old AC-7 and the node pin are dropped. The tablet is kept out. The manual is an
  AC. buttons.py runs once. The kill criterion is a TODO item. B2 is put to the owner (Q2). All resolved.
- The leftovers greps, run with rg today. The first hits 9 lines, all of them targets:
  duo.py 26, 29, 606, 616; index.html 4701, 13983, 13991; tests.js
  14328; ui-rules.md 836. The course map's 54298 is clear of it now. The
  second hits 31 lines in duo.py (698-901), all in the column walk. `STRIP` at
  725-726 must be renamed with 616. Both greps are sound.
- The ACs number six, each with a named check or one new line. AC-5 (the manual) is a
  real obligation, not padding. Slice 1 stands alone: nothing in AC-1..6 cites
  slice 2, and AC-7 only raises AC-1's floors (396 and 652). These follow from the
  brief's 404 at 382x580 and about +56 at 844.
- The floors: 340 at 382x580 is today's ~290 plus 58, less 8 of slack.
  596 at 390x844 is today's ~556-564 at 852, less 8 for the shorter screen, plus 58,
  less ~10 of slack. They are sane, with no false pass at the old layout.
- The test shim answers `matchMedia` live by `TEST.mobile`, `.short` and `.tablet` (shim.js
  664). `qHint` and `moreShown` read the queries at the call (`mqIs`,
  `SHORT_MQ.matches`). So the AC-2 and AC-3 `tests.js` lines can be written as stated.

Notes for the architect (none blocks):
1. Widen the two gates to `phoneLay()`: `qHint` (15205) and `moreShown` (15705).
   Do not widen `SHORT_MQ` or `shortPhone()` itself. Move the CSS at 6286 into the phone
   block. Fix the comments that name the short phone alone (7284-7286, 15201-15202).
2. The desk's fold. The phone's rules are at 5598-5600, and the handler's comment at
   42873 says "a no-op on desktop". To meet "the tablet untouched", the row must
   stay open at 600-1099. That needs a desk query of its own beside the phone's.
   Moving the rules to the global CSS, which folds the tablet too, is two lines smaller.
   If you take it, amend States ("669x867, 951x585 unchanged") and the brief's
   non-goal in the same commit. Do not pick it silently.
3. `perf.DESKTOP` is 1440x900, not 1280x800. AC-4's `DESKTOP` floor is "50px over
   main's reading". Measure main at 1440x900 and write the number into duo.py.
   Do not leave the number as a relative one.
4. `PHONE` in `GATE` runs every `SCREENS` row at 390x844 for the first time
   (about +20s on the screens stage). A failure there that slice 1 did not cause goes to
   TODO.md, not into this diff. If there are many, keep `PHONE` out of `GATE`
   and run the floor by `--sizes`, saying so.
5. At rest on a phone, the count row's "n bodies loading" note has no home.
   Accept this, or add it to the placeholder's loading branch. Choose one, in one expression.
6. Before deleting a leftover's text, check that it is not a `**label**{ui}` that
   manual.py reads (ui-rules.md 836 and the column's manual line stay
   live).

Forecast (net lines, measured against the history's median of +30, p75 106, n=20):
- slice 1: production -10 to +15 (moved CSS, two widened gates, the desk's fold, one `VCMDS` line,
  the comments). Tests about +12 (`duo.py` about 8, `tests.js` 3). No vendored code.
- slice 2: production about +30, tests about +8 (one `tests.js` line, one `SCREENS` row).
