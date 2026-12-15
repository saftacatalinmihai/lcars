# Critique: edit what was sent, copy what was said

**Verdict: GO** (round 2), on the four conditions below, which the design
must carry. None needs another round.

## Round 2

- **Round 1's cut of AC-8 and AC-9 is withdrawn.** It said the code block's
  chip was not ordered. The brief now quotes the order, and both the chip
  and "the text selected instead" are in it. (The quote is the brief's: the
  entry itself cannot be read from here.)
- **Round 1's other changes**: the same-length edit, two messages with the
  same words, a refused send, `edited::`, the offline queue, the unsettled
  and the clipped message, the lent composer and the two views of one
  message are all in the spec, and testable. The iPhone check of the second
  hold moved to after the deploy; that is accepted because the hold is
  ordered, is said to be unchecked until then, and has its kill criterion.
- **Is the problem real? Build at all?** Yes, as in round 1: ordered, and
  no chat message has a Copy or an Edit today.
- **Padding**: none left to cut. AC-9 is still the failure branch of AC-6,
  AC-7 and AC-10, and AC-8 a second door to AC-7's copy; count eight
  behaviours, not ten, when reading lines per criterion.
- **Conditions for the design**:
  1. **A correction corrected.** After one edit, the owner's last message
     *is* "Correction: ...", so "edit my last message" or Edit on it sends
     "Correction: Correction: ...". The prefix is never doubled: an edit of
     a correction sends one "Correction: ". A test says so.
  2. **AC-5 wins over AC-1.** A waiting order is also "not yet settled into
     its transcript", so read alone AC-1 hides the Edit that AC-5 promises.
     Edit shows when the waiting order's row is known, and not in the
     seconds before. In a room, `engInboxOpen` refuses today (it wants an
     engineer's thread): it takes the `crew_inbox` row by the message's
     `value_int`. A row not delivered and with no such order open gets no
     Edit, because `msg_delivered` may write over it.
  3. **The chip stays out of the `<pre>`.** `chatBlockText` and
     `chatQuoteJump` read `textContent`, so a button inside the block puts
     "Copy" in the copied and quoted code. Use one overlay button per mount,
     placed as `.chqblk` is, not one per block drawn: that also keeps the
     chat-thread frames as they are.
  4. **A refused edit stays open.** When the chat would refuse the message
     (AC-3), the words stay in the composer, still editing, with the reason
     said; they are not thrown away. `chatSend` checks its guard after other
     steps and returns null for several reasons, so ask the guard before the
     bubble or the row is touched.
- **Risks that remain** (likelihood x impact, mitigation):
  - Clipboard after a hold on iOS (unknown x high): whether Safari counts
    the `touchend` of a half-second hold as a gesture is not verified here.
    If it does not, AC-7 always ends in AC-9's selection. Mitigation: call
    `copyText` in `touchend` itself, before any await or timer; say
    "copied" only when it resolves true; first item on the iPhone check.
  - Selecting part of a reply now takes two holds (high x medium): it
    changes the shipped select-then-Quote. Mitigation: A4 says it; the
    manual and the report must too.
  - AC-9 on a folded message (low x low): only what is drawn can be
    selected. Mitigation: unfold it first, or select what is drawn and say
    so; never claim the whole.
  - Wrong bubble (low x high): keyed by the event's `k`, which `engFold`
    must keep on the owner's bubble. The clipped test is made on the raw
    event's text, before its file lines are taken off.
  - Number One's `room log` shows `edited:: ...` as text, as it does
    `misrouted::` (high x low): accept it.
  - The phone's layout (medium x low): four buttons on one line at 393 and
    the Duo's 368 and 382, and the chip's 44px: `targets.py`, `duo.py --gate`.
  - Privacy, the public repo and the frame budget: as in round 1, the
    mitigations unchanged. No Secret entry, classified or csp block touched.
- **Served by what exists**: about 60%, the pieces round 1 lists, and
  `.chqblk`'s placing for the chip, `.chflash` for the flash.
- **Cost of ownership**: estimated 150-200 page lines against a median of
  +21, p75 of +50 and a cap of 123 per feature. It will probably pass the
  cap, which only warns today. That is the price of an order with two
  features in it; say it in the report and do not compress to hide it.
  No vendored code. Tests as round 1 listed, with the doubled prefix and
  the chip's words added.
- **Smallest version, as build order**: Copy first (AC-6 to AC-9 and its
  voice orders, about 70-90 lines, no stored state), in a commit that can
  ship alone; then Edit (AC-1 to AC-5). If Edit runs long, Copy does not wait.
- **Kill criteria**: the spec's two stand. Add: an edit that ever changes
  the wrong bubble takes the transcripts' kept changes out at once.

## Round 1 (REVISE; kept as it was, its cut of AC-8 and AC-9 withdrawn above)

The order is real and the plan reuses the right pieces, so this is worth
building. The spec is not ready: one AC cannot work on the phone it is for
(voice copy), one cannot be tested here (the second hold), two leave the
stored form undefined (the "edited" mark, the kept change), and AC-8 was
not ordered. As written it is about twice the growth cap.

- **Is the problem real?** Yes, by the order: the brief cites #31576 and
  the tick on #31588 (not read here; an engineer has no way to the
  entries). It asks for Edit on any message he sent in any chat, Copy on
  any message, and a long press for one paragraph or code block. TODO.md
  has nothing on it. No count of how often a message needs correcting is
  given, so Copy is the safer half and Edit the dearer one.
- **Build at all?** Copy: yes. No chat message has a Copy today, and
  `copyText` has eight callers elsewhere. Edit: typing "Correction: ..." by
  hand already tells the addressee. What the build adds is the prefilled
  box and the corrected bubble. A waiting order is already editable (Open,
  "edit the waiting order"). No routine, role, setting or template does
  the rest.
- **The smallest version** that meets the order:
  1. Copy in the message row, and a long press on a reply's block copying
     `chatBlockText(b)`. One gesture, one flash, one toast.
  2. Edit in the row: the composer lent, "Correction: " sent through
     `chatSend(text, {t, to, aside: true})`, as a room's Retry does.
  3. The new text kept in the one place each chat already has: the row for
     a room, the saved thread for the computer's chats, and one small
     localStorage map by the event's key for a transcript.

  If it must be split, ship 1 first: it has no stored state and no writes.
- **The cut**:
  - **AC-8: cut.** The order's way to a code block is the long press
    (AC-7), and a tap on a phone already shows the message's row, so the
    chip is a second door to the same copy and fights that tap. At a desk
    the mouse selects. If the desk needs one, put a Copy beside the
    existing margin handle (`.chqblk`), which serves every block.
  - **AC-9: fold into AC-6 and AC-7** as "a refused clipboard says so",
    which every `copyText` caller does. Drop "leave the text selected": it
    contradicts AC-7, which must switch selection off on the block, and
    there is nothing to select for a folded message.
  - **AC-5 narrows.** Engineers' waiting orders have Open already; a room's
    waiting row has none. Say plainly that Edit there leaves the chat for
    the editor, since AC-2 promises the composer.
  - Padding: AC-9 is the failure branch of AC-6 and AC-7; AC-8 is AC-7 on
    a second device. Splitting them lowers lines per criterion and adds no
    behaviour. After the cut there are 8.
- **Served by what exists**: about 60%. `CHAT_ACTS` and `LOG_TAPS` (the
  row), `chatBlockAt` and `chatBlockText` (the piece and its words),
  `chatBlockSwipe`'s touch listeners, `copyText`, `t.aside` and the
  composer's lending (`engAskPress`, `engAskDisarm`), `chatSend` with `to`
  and `aside`, `engInboxOpen`, `patch()`, `chatSave`, `VCMDS`. New: the
  edit mode, the kept changes for transcripts, the row's rewrite, the
  hold, a whole message as plain text.
- **Top risks** (likelihood x impact, mitigation):
  - **A typo fix that is not drawn (high x high).** `chatMsgKey` counts a
    user message's `text.length`, and `rmRow`'s key is the title and the
    content's length. "teh" to "the" changes neither past the title's 90
    characters, so the old bubble stays, here and on the other device. The
    edit's most common case fails. Mitigation: the keys carry the edit (a
    revision, or the row's `last_modified_at_utc`), and the first test is a
    same-length edit on a second line, local and landed by a sync.
  - **The "edited" mark has no home (high x medium).** AC-4 promises it on
    another device, but a modified time cannot say it: delivery also writes
    the row (`msg_delivered`). It needs a line in the row, for instance
    `edited:: <time>` beside `at::`, `src::` and `misrouted::`
    (`RM_META`). The spec must name it, and check what `engineer.py room
    show` and log print for such a line. A page not yet updated will show
    it as text, which is acceptable if said.
  - **One message, two views (high x medium).** Every say to an engineer or
    Number One is also a `crew_msg` row (`say_msg`), so the same words are
    in a room and in a 1:1 thread. A2 treats them as separate: edited in
    one, it reads the old way in the other. Mitigation: accept it and state
    it as out of scope. Do not build matching by text between them.
  - **Wrong bubble changed (medium x high).** A transcript message holds no
    id in the page: `engFold` drops the event's `k` (session and offset)
    from the captain's bubbles. Keyed by text, one edited "yes" changes
    every "yes". Mitigation: keep `k` on the message and key the map by it,
    capped in size. A bubble still pending has no `k` and is matched to the
    transcript by its words (`engFold`, `rmPendSettle`), so changing it
    leaves a duplicate. No Edit until it has settled.
  - **A long message cut by its own edit (low x high).** The poll clips a
    transcript's text at 6000 characters (`TEXT_MAX`). Edit would prefill and send the clipped
    copy as the whole. Mitigation: refuse Edit on a clipped message, in
    words.
  - **The long press on iOS (high x medium).** Safari starts its own
    selection at about the same half second. Stopping it takes
    `user-select:none` on replies under touch, which takes away the shipped
    select-then-Quote (0.182.0, itself still untested on an iPhone:
    TODO.md, "Quoting in the chats"). "A second hold is the phone's own
    selection" depends on Safari reading a style changed between touches;
    Chromium cannot show it. Mitigation: try it on the device before the
    rest of AC-7 is built, or drop the promise and say selecting part of a
    reply goes. `chatMsgKeepKb` also takes a press under 500ms as a tap, so
    one threshold must serve both, and the copy must run in `touchend`,
    inside the gesture.
  - **Voice copy on iOS (high x low).** Safari allows a clipboard write
    only in a user gesture, and a recogniser's result is not one. "copy
    that" will be refused on the phone every time. CLAUDE.md allows the
    exception if it is said. Mitigation: the order scrolls to the message,
    shows its row and says "tap Copy" when refused.
  - **The composer lent twice (medium x medium).** `t.aside` is one slot
    and a question of Number One's uses it; `engAskDisarm` keeps the typed
    words in the box, while Cancel here must discard them. A question armed
    during an edit would lose the draft. Mitigation: one lending state with
    one owner; pressing Other... cancels the edit first. Files waiting
    above the box and a thread switch mid-edit need a line each.
  - **The bubble says what nobody read (medium x medium).** If the
    correction fails, or `chatSend` refuses it after the bubble changed
    (a room gone, its `guard`), the thread shows words the addressee never
    got. Mitigation: check the guard before changing anything; a failed
    correction stays beside it with Retry. Offline, `patch()` may queue in
    the outbox: that is not AC-4's failure and must not show Retry.
  - Also: "Correction: " starts a full turn, and for a room it wakes the
    addressee. That is the order's cost, but it should be said in the
    button's title.
  - Phone layout (medium x low): the row grows from two buttons to four at
    393px and at the Duo's 368 and 382. Mitigation: one line, 44px hit
    areas, `targets.py` and `duo.py --gate`.
  - Privacy (low x medium): the map keeps message text in localStorage, as
    the computer's threads already do. No Secret entry is read and the
    classified block is untouched. Mitigation: the new text only, never the
    old, and a cap on the map.
  - Frame budget (low x medium): the hold must be a timer on the existing
    passive listeners, never a blocking `touchmove`; plain text is made on
    the tap, never per message drawn. Check perf's chat-thread and
    rooms-room.
  - Public repo (low): made-up messages in tests and the manual.
  - Upkeep (medium): the row's title is made by `rooms.py` `title()` and
    would gain a second writer in the page. Mitigation: keep the parsed
    prefix and replace only the first line (90 characters), with a case in
    `test_rooms.py` beside `ROOM_TITLE`'s.
- **Cost of ownership**: estimated 200-260 page lines as written (the edit
  mode 60-70, kept changes and marks 35-45, the room's write and Retry 35,
  copy and plain text 35, the hold 30, the chip 20, voice 15), against a
  median of +21, p75 of +50 and the gate's cap of 123 per feature. After
  the cuts 120-150: at or just over the cap. No vendored code. Tests:
  about 120 lines in tests.js (same-length edit, repeated text, draft
  kept, addressee, 412), a touch pass in `qa_chat.py` (hold against scroll,
  swipe, tap, link), `test_rooms.py`, the manual's chat page, and a check
  by hand on the iPhone that no test replaces.
- **Kill criteria**: after a month, fewer than three "Correction: "
  messages sent through Edit: remove Edit and its map, keep Copy. If the
  long press misfires on the iPhone (copies while he scrolls, or he misses
  selecting), remove the hold in the next patch and leave Copy in the row.
  If an edit ever changes the wrong bubble, the transcript map goes at
  once.
- **Required changes** (for REVISE):
  1. Cut AC-8. Fold AC-9 into AC-6 and AC-7 without "leave the text
     selected".
  2. AC-3: add "a change of the same length is drawn too", and "a refused
     send changes nothing".
  3. AC-4: name the row's `edited::` line; say offline is queued, not
     failed; say the transcript's change is keyed by the event's key and
     never by its words.
  4. AC-1: no Edit on a message not yet settled in its transcript or row,
     nor on one the poll clipped.
  5. AC-7: the second hold is checked on the iPhone first, or dropped with
     the loss of selection stated. Mark it "not testable in Chromium".
  6. AC-10: on a refused clipboard the order shows the message's row and
     says to tap Copy.
  7. AC-2 and States: what happens when a question arms the composer, files
     wait above it, or the thread changes during an edit.
  8. Out of scope: the same message in a room and in a 1:1 thread agreeing.
