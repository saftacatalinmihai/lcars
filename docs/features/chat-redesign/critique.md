# Critique: the chat, redesigned from what a picture shows

**Verdict: REVISE**

The redesign is worth doing, but this spec is four features' worth of
work in three slices. Six of its 19 ACs are behaviour changes worded as
CSS, two overlap, and AC-2 alone holds seven behaviours. Re-cut it into
the four /sdlc features below, in Uhura's order, and each one fits the
123-line budget.

- **Is the problem real?** Yes. The captain ordered it ("redesign the
  chat interface from a ui ux design standpoint"). Most of Uhura's 18
  findings are breaches of rules ui-rules.md already has, and the
  checks already pin them: `GLYPHS_LEFT` in rules.py:198 still holds the
  chats' ⚒ ◆ ⚙, the composer has a ring, and the "exit 1" error text is
  in chatshots.py's fixture. The slug on the phone (finding 7) is a bug,
  because the desk already shows the name. TODO.md already lists the
  ‹ beside the list and the `.chlog` focus gap. What is not proven is
  the value of the hierarchy findings (1, 15, 16): those are one
  model's judgement of seven areas, scored 2.0 to 3.0.
- **Build at all?** No view, routine, setting or template does this.
  Most of it is edits to `chatsMount` and `chatMsgHtml` and the `.ch*`
  and `.dk*` CSS. Several fixes already have their means in place:
  `factsHtml` (AC-9), `engGauge`'s `over` (AC-12), Archived's
  `details` (AC-10), `lcarsPrompt` (AC-11), `chatRetry` (AC-4) and the
  drawn `i-` set (AC-5, 6, 11, 19).
- **The smallest version**: slice 1 below, the identity and the list.
  It is almost all CSS and markup and removes code (`#chfoot`,
  `.dkfoot`, the door rows). Re-score it with Uhura. If the list area
  does not reach 4/5, the rest of the plan is guessing.
- **The cut**:
  - **Behaviour worded as CSS.**
    - AC-2: the Other… fold, hiding the composer, check marks, and
      `tabindex` on `.chlog`.
    - AC-3: the delivered/queued state machine.
    - AC-4: a new Retry on computer turns (A6).
    - AC-7: scroll anchoring through picture loads.
    - AC-10: a new fold with an unread rule, a working rule and a
      search rule.
    - AC-14c: a cold url now gets a thread-pane state, where today it
      gets a toast.
    - AC-17: the Escape chain. chat-dock.md 1.8 designed it and the
      build does not do it. That is a bug: make it a patch now, outside
      the redesign.
  - **Overlap.** AC-13's "the card, and the box SHALL have no line round
    them" repeats AC-1 and AC-2. Drop it from AC-13. AC-16's status
    line overlaps AC-9's facts.
  - **Overloaded.** AC-2 has seven behaviours. AC-1 has three (the
    fill, Send's lit and unlit states, the placeholder).
  - **SIMPLER for AC-2 and A5.** Drop the card's own field and Send. Do
    not hide the composer. Other… focuses the composer with "Your answer
    to Number One" as its placeholder, and the composer's Send sends the
    answer. That gives one field and one Send without show/hide logic,
    and about half the lines. "Send the answer" and "answer <words>"
    keep their meaning.
  - **Make AC-10 conditional.** Once the foot bar and the three door
    rows are gone, Number One's row may already be in view with six
    threads. Measure that first, and build the fold only if it is not.
    Cut "its state kept on the device": that is a speculative option.
  - **Defer AC-7** to the last slice. It is a Chromium-measured scroll
    behaviour that touches perf's `chat-thread` scenario.
  - **AC-11:** put New engineer behind the list header's `+`, as
    chat.md 2.2 already designs it ("New computer chat, New
    engineer…"). Do not make it a fourth door in the strip: four 44px
    pills will not fit one row at 320px, and a wrapped strip brings back
    finding 1.
  - **Voice orders.** No order exists yet for retry or the engineer key
    (I searched the page), so those two orders are needed. "show the
    steps" and "hide the steps" can be one toggle order.
- **Served by what exists**: about 75%. This covers the mount, the
  family above, ui-rules.md's tokens and the drawn icon set. The
  checks (rules.py, targets.py, axe.py, duo.py --gate) need no new
  harness. Only AC-7 and AC-18 need a new Chromium measurement.
- **Top risks** (likelihood x impact, then the mitigation):
  1. **The question card and its answers (high x high).**
     no1-questions-in-chat shipped yesterday (0.427.0). Hiding the
     composer (A5) touches `chatsMount`, which the deck's talk sheet
     shares, as well as keyboard.py's focus and the voice's "send the
     answer". Mitigation: the SIMPLER card above. Also run deckboot.js,
     deckvoice.py, questions_ui.py and qa_chat.py on that slice.
  2. **Moving the doors out of the rows (high x medium).** tests.js
     (16520, 16631), routines_ui.py (252-256) and buttons.py select
     `.chrow[data-queue]`, `[data-rtnew]` and `#chfoot`. The manual's
     "Crew: the queue, the rooms…" line names them too. Mitigation:
     keep the `data-` attributes on the new pills. Move the tests in the
     same commit, with no check dropped, and update the manual page.
  3. **The dock's bounding (medium x medium).** Keeping windows off the
     list column means geometry on every resize, a watch on perf's
     `dock-stream` and `dock-scroll`, and only one window at 1280.
     Mitigation: clamp with CSS (`right` and `max-width` against the
     reader's column var), not a JS layout pass.
  - **Other risks.**
    - The phone: the strip and the two-line dock header must hold at
      320px and 594x368 (`duo.py --gate`).
    - Privacy: nothing new is read, and Secret rows stay placeholders
      in previews.
    - The public repo: the fixtures are made up already.
  - **Red flags: none.** No hunk needs the classified or csp block,
    `sw.js`, engineer.py, `lcars_engineer.h`, a new header or vendored
    code. Refuse any hunk that does.
- **Cost of ownership**:
  - **Lines.** About +330 net over four features. That is about 1.9
    times the history's median of 172 for one feature, and every slice
    is under 123. Slice 1 is net-cheap because it deletes code.
  - **Vendored code:** none.
  - **Tests.** Each AC needs a tests.js line. Slices 3 and 4 also need
    two Chromium lines in chatshots.py's rig. No new harness.
- **Kill criteria**:
  - Uhura's re-score of slice 1 leaves the list or thread area under 4.
  - Any slice needs a new `SHORT`, `AXE_LEFT`, `OUTLINE_OK` or
    `GLOW_OK` allowance.
  - A slice runs over 123 net twice (the loop limit).
  - Perf's `chat-thread` or `dock-stream` goes over budget and stays
    over against main.
  - The captain says the strip or the card reads worse.

  Any one of these stops the remaining slices.
- **Required changes** (for REVISE):
  1. Re-slice into the features below, in Uhura's order. The spec has
     the bottom zone first, which inverts her order.
  2. Take up SIMPLER for AC-2 (the composer answers the card) and drop
     A5.
  3. Split AC-1 and AC-2 into one behaviour each, and remove the
     overlap between AC-13 and AC-1/AC-2.
  4. Make AC-10 conditional on a measurement, and cut its kept state.
  5. Move New engineer to the header `+`, which reverses AC-11's
     fourth door.
  6. Make AC-17 a patch now.
  7. On the dock, take answer (a), below.

## The slices, each its own /sdlc feature, in order

1. **chat-redesign-identity** (Uhura's #1): about **+70** net (+110
   with the fold).
   - ACs: AC-8 (+6), AC-9 (+15), AC-11 (+25: the strip added, the door
     rows, `#chfoot` and `.dkfoot` removed), AC-12 (+4), AC-13 trimmed
     (+6), AC-14 a and b (+12: the status line whole, the crew-off line
     with Give the key, no ⚒).
   - AC-10's fold only if the measurement fails (+35).
2. **chat-redesign-composer** (Uhura's #2): about **+95**.
   - ACs: AC-1 split in two (+12), AC-2 as SIMPLER (+35: the composer
     answers, the recommended choice in words, check marks on a
     multi-select, no grip, `.chlog` focusable), AC-3 (+25), AC-4 with
     a 44px Retry (+20).
   - Voice orders: "answer other", "retry the message".
3. **chat-redesign-layout** (Uhura's #3): about **+80** with answer (a).
   - ACs: AC-15 (+15), AC-16 (+10), AC-18a (+50), AC-19 (+5).
   - AC-17 is no longer here: it ships beforehand as a patch.
4. **chat-redesign-turns** (findings 9 to 11, and the re-score
   decides it): about **+70**.
   - ACs: AC-5 (+20), AC-6 (+20), AC-7 (+30).
   - Drop it if Uhura already scores the thread area 4 after slices 1
     and 2.

## The dock (blocking question 1)

**Recommend (a).** Keep the captain's Messenger windows, kept off the
journal list column and the reader's toolbar. What does not fit goes
to the overflow tab.

(b) is the wrong trade:
- It reverses his explicit order of 2026-10-16.
- It costs about 120 lines, the whole budget, to retire the tabs and
  the overflow that 0.233.0 built and buttons.py's dock pass tests.
- It narrows the reader on every page.

The rule Uhura cites governs the header pill, not the windows. If the
captain wants (b), it is a separate feature after slice 3, not a branch
inside one.

---

## Round 2

**Verdict for the plan: GO, under the conditions below.** The revision
takes up all seven of my required changes:

1. It is re-sliced into four features in Uhura's order.
2. CO-4 is my SIMPLER: the composer answers the card, and A5 is cut.
3. AC-1 and AC-2 are split into CO-1, CO-2, CO-3, CO-5 and CO-6, and
   the overlap with AC-13 is gone.
4. ID-10 builds the fold only after a measurement fails, with no kept
   state.
5. New engineer is behind `+` (ID-4).
6. The Escape chain is a separate patch.
7. The dock takes answer (a), pending the captain.

Every behaviour change has its "Behaviour:" line, and each one argues
for itself. No AC is padding.

Checked against the code:
- `chatRetry`, `engKeyAsk`, `lcarsPrompt`, `factsHtml` and `engGauge`
  all exist.
- `#chfoot` and `.dkfoot` are the two foot bars ID-4 removes.
- No order exists today for the key, for retrying a chat message or for
  Other, so the three new orders are needed and none of them is a
  duplicate.

No criterion needs the classified or csp block, `sw.js`, engineer.py,
`lcars_engineer.h`, a new header or vendored code.

| Slice | Verdict | Forecast accepted | Ceiling |
|---|---|---|---|
| 1. identity (ID-1..10) | GO | +60 | +95 with ID-10's fold |
| 2. composer (CO-1..9) | GO | +90 | 115 (the tightest) |
| 3. layout (LA-1..6) | GO once the captain confirms (a) | +85 | 110 |
| 4. turns (TU-1..7) | GO only if the re-score triggers it, else not built | +80 | 110 |

- **Total:** about +315 net, or +350 with the fold. That is 1.8 to 2.0
  times growth.py's median of 172 for one feature. Every slice is under
  the 123-line budget.
- **Per criterion:** none is near the 60-line cap. CO-7 (about +25) and
  ID-3/ID-4 (about +25 together) are the largest.

**Conditions of GO** (each is a fix to the text or a rule for the
builder, not a new round):

1. **CO-3 overlaps ID-2** on the placeholder's name.
   - ID-2 owns the name.
   - CO-3 keeps only two things: no key hint, and not clipped at 320
     or in a 340px window.
   - The builder writes one check for the name, not two.
2. **CO-4's armed state must not leak.**
   - It is cleared when the thread changes, when the card is withdrawn
     or answered elsewhere, and on Escape.
   - It is never armed in the deck's talk sheet unless the card shows
     there.
   - tests.js gets one line per exit.
   - deckvoice.py and questions_ui.py run on the slice; the spec already
     names them.
3. **ID-7's focus on the log** uses `preventScroll`.
   - It must not take the focus from a field that already has it
     (`fieldFocused()`).
   - keyboard.py passes unchanged.
4. **ID-4: only the tap on `+` changes.** "new chat" and the key that
   starts a chat today must still start a computer chat at once, with
   no menu. tests.js gets one line for this.
5. **ID-10 is measured first and its result recorded** in the slice's
   cost note. If the measurement passes, the fold is not built, and
   that is not up for debate.
6. **TU-6 is built only if TU-5 alone fails** its 4px measurement. The
   spec says so; hold the builder to it.
7. **LA-5's `buttons.py` line is a heavy job** (about 6 minutes) and
   goes through `engineer.py job`. Do not build the layout slice until
   the captain has said yes or no to (a). If he says (b), LA-5 drops
   and the slice falls to about +60.
8. **The Escape-chain patch ships before the layout slice.** It may ship
   in parallel with slices 1 and 2.
9. **Each slice updates `site/manual/pages/08-chat.md`** in the same
   commit as the tests that move with the `data-` doors, with no check
   dropped.

**Kill criteria:** as written in spec.md. The first one, Uhura's
re-score of slice 1, is the gate for everything after it.

**First slice to build: chat-redesign-identity**, at +60 net (+95 at
most with the fold).
