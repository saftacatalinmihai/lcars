# Critique: the Duo's edge column, more than Back

**Verdict: SIMPLER**

Build Back + New in the column, acting on the lift. Make the "react to
the island" half one token and one honest line in the manual. Drop the
shift orders (AC-8) and the resize walk (AC-7). Defer Voice until New
has shown on the Duo whether the column's lift reaches the page.

- **Is the problem real?** Half of it. The owner asked for it (more in
  the column, react to the island), and TODO.md has "The Duo's column can
  carry more than Back", ranked in main-page-content-first's brief with
  New first. A tap in the column is confirmed on his Duo (2026-12-04).
  The other half has no evidence. Nobody has seen an expanded Dynamic
  Island or a Live Activity cover Back. The 164-point zone comes from one
  screenshot with nothing expanded. The fix for this unseen problem is
  two spoken orders that the owner would have to say every time a Live
  Activity starts and ends.

- **Build at all?** Yes, for New. The column already exists (`#bkcol`,
  `duoCol`, the place-read `pointerdown` handler, the scrim/drawer hiding
  rule), so a second control costs a few lines. No view, palette row or
  setting puts New under the thumb on that display. No for the shift.
  The cheaper answer to "the island grew over Back" is to raise one token
  (`--duotop`, or the 164 in the rule) once the owner has seen it happen.
  That is one line, against ~20 lines of code plus an order, a palette
  row, a localStorage key and a vMatch collision set. There is still no
  web signal for it. WebKit's posts and the facts in iphone-duo.md 1 have
  nothing. Safe-area insets are static even on today's island iPhones
  (they do not change when a Live Activity expands), and the Duo's column
  is outside the page, so `env()` cannot see it. The spec read this
  right. It drew the wrong conclusion (a manual runtime knob) from it.

- **The control set (question 1).** Back then New is what the HIG's order
  calls for: navigation first, then "Compose in Mail". Voice is the weak
  third.
  - It is the control most likely not to work in the column at all (see
    the risks).
  - Its twin is already one row from the top of the 382 console when
    chosen (`QUICK_DEF`).
  - `m` and "computer" don't need a tap.

  Search and the ⋯ menu are worse. Search's field sits in the header row
  next to the column. An overflow menu in the column copies the system's
  own, which the HIG reserves the ellipsis for. Close/Done in the editor
  is already Back (`backStep`, and `edBack` when there is no step).

  No per-view sets: they would move controls under an aimed thumb, which
  the spec itself rules out with fixed slots. One rule replaces them:
  **a column control is drawn only while its twin is reachable**. New is
  hidden while the editor or a routed dialog covers the foot's New. That
  is one CSS `:has` line, it makes the "second door" rule hold by
  construction, and it avoids New firing mid-edit with no visible twin.

- **The smallest version** that tests the value: `#bkcol` holds Back
  (as built) and New in a fixed second slot.
  - New calls `newEntry`, read by place.
  - It acts on `pointerup` inside the box where the `pointerdown` landed,
    falling back to `pointercancel` there.
  - It is hidden with its twin and under the existing scrim/drawer rule.
  - The manual's Duo line names it and says the page cannot see the
    phone's own marks.

  Then ask the owner a single question: **does the keyboard rise when New
  is tapped in the column?** If yes, the lift reaches the page as a user
  activation, and Voice can follow as a third slot of ~6 lines. If no,
  Voice in the column would be dead on arrival, and that is learned
  without building it.

- **The cut**:
  - **AC-8, cut.** It is a speculative option with no caller (prime
    directive 4): nobody has seen the problem it fixes. It is also
    untestable as worded. "win over no other order and lose to none"
    against "lower the volume and its kin" is an open set.
  - **AC-7, cut to one assertion.** On the outer display upright the
    column is 580-618 tall, and the window's height is kept while a
    keyboard is up (`duoH`). 164 + 2×(88+gap) fits with room to spare.
    Only AC-8's lowering ever pushes a control off, so the 580 → 430 →
    340 walk tests a height the device does not have. Keep "every drawn
    box whole inside the column" at 580.
  - **AC-4, deferred with Voice.**
  - **Padding**:
    - AC-5 is AC-1's slot rule plus states the column cannot differ in
      (it is static markup; loading, offline and a failed `/dump` do not
      touch it). Make it one line of AC-1: New's box is equal with and
      without Back drawn, and drawn on a cold load. "New tapped offline"
      is the foot's behaviour, already covered.
    - AC-6 costs zero lines: the rule already hides all of `#bkcol`.
      Make it one walk line under AC-3.
    - AC-2's first half is the existing "none at the other sizes",
      widened to one more selector.
  - That leaves four criteria: AC-1 (with AC-5), AC-2, AC-3 (with AC-6),
    AC-9.

- **Served by what exists**: ~80%. The column, the widening, the
  place-read tap, `.pressing`, the hiding rule, `newEntry`,
  `voiceToggle`/`vPaint`, the walk's frame (`duo.py --column`) and the
  gate are all built. New: one button, one slot offset, the handler
  turned from one box into a two-row table, the twin-hidden rule.

- **Top risks** (likelihood × impact, then the fix):
  1. **iOS user activation (high × high for Voice, medium × low for
     New).** Under HTML's rule a touch's `pointerdown` is not an
     activation. A touch's `pointerup`, `touchend` and `click` are.
     `voiceStart` depends on one (`ttsUnlock()`: "the tap that opens the
     microphone is the one Safari needs", plus `getUserMedia` or
     `SpeechRecognition.start`), and `newEntry`'s focus raises the
     keyboard only inside one. Back on `pointerdown` needs none, which is
     why the spec's "the tap is Back's" does not carry over. Worse,
     0.439.0's `click` never came on the Duo, so the strip may cancel the
     touch before any activation-giving event.
     - Fix: act on `pointerup` by place, falling back to
       `pointercancel`.
     - Ship New first: it degrades to "editor open, no keyboard", one
       more tap.
     - Use New's keyboard as the probe for whether Voice can work.
     - Chromium cannot prove any of this: the report says "not checked
       on an iPhone".
  2. **The island/Live Activity covers Back (unknown × medium).** No
     signal exists.
     - Fix: the zone is one named token. A single-line change raises it
       once the owner reports it, with a screenshot of the expanded
       island.
     - Say in the manual that the page cannot see the phone's marks.
  3. **A home-screen app may not widen or take taps (unknown × high).**
     The column is then empty.
     - Fix: the second-door rule (already in the spec) and nothing
       removed from the 382 console. Keep Q2 (dropping the foot's band)
       closed until the column is proven in the home-screen app.

  Also, each with its fix:
  - **The frame budget.** The window `pointerdown` handler now reads
    rects on every touch.
    - Fix: return first unless `html.duocol` and `e.clientX` is in the
      column. Nothing changes at the measured sizes, so perf is
      untouched.
  - **The phone and the desk.** Everything sits under `html.duocol`.
    - Fix: `shots.py` frames equal to main's at 393x852 and 1280x800.
  - **Privacy.** None: no data, no request, Secret entries and the
    classified block untouched.
  - **The public repo.** None beyond made-up examples in the manual.
  - **Upkeep.** A twin's state is mirrored by hand.
    - Fix: drive visibility from the twin by CSS (`:has`), not by JS
      copies.

- **Testable in `duo.py --column`'s stand-in (question 5)?** Not
  testable there, so review or the owner must judge them:
  - whether iOS grants an activation on the column's lift, so the
    keyboard rises and the microphone opens (AC-3's "New leaves a new
    entry's editor open" is testable; the keyboard is not);
  - Safari's strip cancelling a touch (the stand-in delivers every
    event);
  - the expanded island's height (AC-8's whole premise);
  - whether the home-screen app widens.

  AC-7's live resize is testable but describes no real state. AC-8's
  vMatch clause is untestable as an open set: if it were ever revived it
  would need a named list.

- **Cost of ownership**: the spec as written is ~50-55 net code lines
  (its own estimate, AC-8 ~18). That is 9 criteria at ~6 lines each:
  over-specified, not over budget (123 a feature, 60 a criterion). The
  recommended version is **~25-30 net lines**, at `growth.py history`'s
  median (30; Back's own feature was +69, the widening included), or
  ~7 lines per AC across four ACs. No vendored code. Tests: ~6 new
  `ok`s in `duo.py --column` (New's box and slot, the tap on the lift
  and the cancel, the double tap, the bare click, hidden with its twin
  and under the scrim, none at the other sizes, the foot's New still
  there). No `tests.js` line (no new order).

- **Kill criteria**: remove New from the column if, after two weeks on
  his Duo, the owner says a tap there does not open the editor (the
  touch never reaches the page in the app he uses), or that he still
  reaches for the foot's New. Remove the whole column if a `duo.py
  --gate` or pixel check at another size ever has to be loosened to
  keep it.

- **Required changes** (before build):
  1. Drop AC-8 and the localStorage key. The "react" answer becomes the
     zone token plus the manual line. AC-9 then names one control added
     and "the page cannot see the phone's own marks".
  2. AC-3: New acts on the lift (`pointerup` in the box where the
     `pointerdown` landed), or on `pointercancel` there. Back stays on
     `pointerdown`. One action per touch, and a bare click acts once.
  3. Add to AC-1/AC-2: a column control is drawn only while its twin is
     reachable (New hidden in the editor and under a routed dialog).
     Fold AC-5 and AC-6 in as one walk line each.
  4. AC-7: one assertion at 580 (every box whole), no resize walk.
  5. Voice (AC-4 and its parts of AC-1, AC-3 and AC-7) moves to TODO.md,
     gated on the owner's answer to "does the keyboard rise on the
     column's New?".
