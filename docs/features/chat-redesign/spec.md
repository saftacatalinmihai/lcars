# Spec: the chat, redesigned from what a picture shows

> **Superseded (2026-11-30)** by the chat rebuild, `docs/design/chat-rebuild.md`,
> done in eight stages (0.428.0 to 0.434.1). This feature never left phase
> h1: its four slices were paused on 2026-11-29 and their criteria rode on
> the rebuild's stages; its record is the rebuild's, in chat-rebuild.md 3.1.

Second round, after critique.md (REVISE). The redesign is four separate
/sdlc features, built in Uhura's order: **identity** (her #1), **composer**
(her #2), **layout** (her #3) and **turns** (optional, decided by the
re-score). Each section below stands alone: its own criteria, numbered
ID-n, CO-n, LA-n and TU-n, its own states, its own spoken orders and its
own net-line forecast, every one under the 123-line budget. Each slice is
its own minor and is judged again by the same reviewer on `chatshots.py`'s
after set (idea-brief.md, success measure). The kill criteria at the end
stop the slices still to come.

A criterion that changes behaviour, not just the look, says so in one
line under it ("Behaviour:"), with why it is kept.

## Common to every slice

Fixtures, for every check: made up and drawn from none of the owner's
data. They are `chatshots.py`'s and `qa_chat.py`'s rig (a scratch server
and an empty journal, with `/chat` and `/engineer*` faked), and the
made-up crew of "Lt. Okafor" (`okafor-a1`), "Lt. Brandt" (`brandt-b2`) and
Number One. The threads are "How far did I ride in May?" and the like. The
question fixture is no1-questions-in-chat's three questions ("Which branch
takes the fix?": "main", "a new branch", Other).

Each criterion is checked by a line in `lcars-ui/test/tests.js` or a
Chromium test named under it, its message carrying the criterion's id
(`ID-3`, `CO-4`, ...).

Where Uhura and the rules or designs disagree, the rule wins:

- chat.md 2.9 says "mono for meta, tools and status" and keeps "the
  existing glow on headings". ui-rules.md's "Faces, one role each" and
  "No glow" win: a tool chip's label is in the sans, and only a command
  stays in mono (TU-1).
- Uhura's finding 2 offers "header pills" for Queue, Rooms and Routines.
  "Headers" ranks the header and "Keep" names "the chat lists'
  structure", so the doors go to a strip in the list's flow, and the
  sections and their order stay (ID-3).
- Uhura's finding 6 says a kind's colour, and TODO.md's "One colour per
  engineer" says each engineer's own hue. chat.md 2.2's avatar table
  wins: the kind's colour, on the avatar and the bar alike (ID-1).
- Uhura's finding 5 reads ‹'s ring as an outline. "No outlines" keeps
  `:focus-visible` (Keep). The ring goes because a thread opened by a tap
  must not show it, not because the keyboard's ring goes (ID-7).
- Uhura's judgement on the dock: chat-dock.md is the captain's own order,
  and "Headers" applies "nothing floats over content" to the header pill,
  not to the windows. Decided, pending the captain: answer (a), the
  windows kept and bounded (the layout slice; idea-brief.md A9).

### What must survive (constraints on every slice)

- Uhura's section 4: the LCARS frame and the black field, with high
  contrast, white reading text; the rendered markdown (entry chips,
  tables, code blocks); tool steps folded to one chip and the quiet meta
  line of facts apart (`sonnet 4.2s $0.01`); Send and Stop's optimistic
  turn in the same frame, the red 44px Stop; the kinds' avatar colours
  and the ANSWER, • • • and count badges.
- The deck's talk sheet, through `chatsMount` and `chatMsgHtml`:
  `deckboot.js` and `deckvoice.py` pass unchanged.
- The question card and its answers (no1-questions-in-chat's AC-1 to
  AC-5, and the engineers' screen card with ↑ ↓ Enter Esc); quotes (the
  swipe, ❝, chips, the tap to the quoted message); attachments (chips,
  upload states, the lightbox); the dock on the desk (its orders, the B
  key, `lcars.dock` restored).
- `duo.py --gate`, `targets.py`, `axe.py` clean, with no new `SHORT`,
  `AXE_LEFT`, `OUTLINE_OK` or `GLOW_OK` entry; `keyboard.py` (every field
  16px, none covered); `qa_chat.py`'s checks; perf's `chat-thread`,
  `dock-stream` and `dock-scroll`.
- A door moved keeps its `data-` attribute (`data-queue`, `data-rooms`,
  `data-rtv`, `data-rtnew`, `data-key`), so the checks that select it
  (tests.js, routines_ui.py, buttons.py) move with it in the same commit,
  none dropped.
- Every new control is reachable by a `VCMDS` order calling what its tap
  calls; every tap shows its effect in its frame; every target is 44px
  under a finger; nothing new floats over content.
- No schema change, no migration, no entry written; no hunk in the
  classified or csp blocks; `sw.js`, `engineer.py` and
  `lcars_engineer.h` untouched, no new header, no vendored code. The
  manual's chat page (`site/manual/pages/08-chat.md`) follows each slice.

---

## Feature 1: chat-redesign-identity (Uhura's #1)

**Forecast: about +60 net** (the doors strip added, the three door rows,
`#chfoot` and `.dkfoot` removed); **about +95** if ID-10's fold has to be
built.

### Acceptance criteria (EARS)

- ID-1: WHEN a thread is drawn (the full view, the split, a dock window),
  THE SYSTEM SHALL draw the bar of every reply from the other side in the
  colour of that thread's avatar, as an LCARS segment (a square 4px
  block, a 4px gap, the bubble's left corners square). (Checked:
  `tests.js`: the bar's computed colour on a computer, a role, an
  engineer and a Number One fixture, each equal to its avatar's;
  `rules.py` [outlines].)
- ID-2: WHEN an engineer's or Number One's thread is open at any width,
  THE SYSTEM SHALL name them by their title ("Lt. Okafor") in the header
  and the composer's placeholder, never by their slug (`okafor-a1`) or a
  session id ("thread sid-1"). (Checked: `tests.js` at 393 and 1280: no
  visible text equal to the slug or matching `sid-`.)
- ID-3: WHEN the list is drawn, THE SYSTEM SHALL show Queue & shipped,
  Rooms and Routines as one strip of `.pill` doors at its head, under the
  search, in the list's flow: icons of the drawn set, 44px under a finger,
  each count a fact beside its label ("Queue 2"); never chat rows with an
  avatar, a time or a preview. Queue and Rooms show with the engineer
  key, Routines always (A4). (Checked: `tests.js`: no `.chrow` with
  `data-queue`, `data-rooms`, `data-rtv` or `data-rtnew`, the pills
  carrying them, with and without a routine and the key; `targets.py`:
  44px at 393 and 320; `buttons.py`: each door opens its view.)
  - Behaviour: none new. The pills keep the rows' `data-` attributes, so
    the list's one click handler opens the same views.
- ID-4: WHEN the list's `+` is pressed with the engineer key on the
  device, THE SYSTEM SHALL open the menu chat.md 2.2 designs ("New
  computer chat", "New engineer…"), whose "New engineer…" opens the name
  prompt (`lcarsPrompt`, its button "Start"); without the key, `+` starts
  a computer chat at once, as today. The list SHALL have no field or
  button pinned at its foot (`#chfoot` and the dock's `.dkfoot`
  removed). (Checked: `tests.js`: `+` with and without the key, the
  prompt from the menu's row, no `.chfoot` in the view or the dock;
  `targets.py` on the menu at 393.)
  - Behaviour: `+` opens a menu where it opened a chat. Kept because it
    is chat.md 2.2's design and the only home for New engineer that
    neither pins a bar at the foot nor wraps the strip at 320 (critique,
    AC-11).
- ID-5: WHEN a crew row is drawn, THE SYSTEM SHALL show no context share
  on it below the gauge's own warning (`engGauge`'s `over`); at or past
  it, the share with its word ("84% full", or "handover due"). The
  thread's header keeps CTX. (Checked: `tests.js`: a row at 40% and one
  past the mark.)
- ID-6: WHEN any chat view is drawn at 393, 669 or 1280, THE SYSTEM SHALL
  draw ‹ as one filled button in one style, and the Receptionist pill as
  a fill with no line round it; `OUTLINE_OK` keeps no chat rule but the
  header's straight rule (`.chhdr`, Keep). (Checked: `rules.py`
  [outlines]; `tests.js`: ‹'s class at the three widths.)
- ID-7: WHEN a thread is opened by a tap, THE SYSTEM SHALL put the focus
  on its log (`.chlog`, focusable with `tabindex="0"` and named, TODO.md's
  gap), so no ring shows on ‹; a keyboard opening keeps `:focus-visible`.
  (Checked: `tests.js`: after a tap-open, ‹ not focused and the log
  focused; `axe.py` on a thread at 393x852, 1280x800 and 594x368 with no
  `scrollable-region-focusable`.)
  - Behaviour: where the focus lands after a tap. Kept because the log
    must be focusable anyway (axe's rule, TODO.md) and the ring on ‹ is
    finding 5.
- ID-8: IF the list has nothing waiting THEN THE SYSTEM SHALL draw no
  status line under its heading; when something waits, the line's facts
  SHALL show whole at 320 wide (no "the computer, the crew, the r…").
  (Checked: `tests.js` on an empty journal and on one waiting answer;
  `targets.py` at 320: the line within its width.)
- ID-9: IF the device has no engineer key THEN THE SYSTEM SHALL say so in
  the Crew section in one plain line ("The crew needs the engineer key on
  this device.") with a 44px "Give the key" button and no glyph:
  `GLYPHS_LEFT` loses ⚒. (Checked: `tests.js` with no key: the line, the
  button opening the key's prompt; `targets.py`; `rules.py` [icons] with
  the pin lowered.)
- ID-10: WHEN six open computer threads are on the list and the crew is
  on, THE SYSTEM SHALL show Number One's row and its ANSWER badge wholly
  in view, with nothing scrolled, at 393x852 and in the dock's list panel
  at 1280x800. (Checked: a Chromium line in `chatshots.py`'s rig: the
  row's rect inside the viewport and inside the panel.)
  - Conditional: measure it once ID-3 and ID-4 are in. Only if it fails,
    the open computer threads past the three newest fold under "Earlier
    chats (n)", a `details` as Archived is; a thread with unread answers,
    or one working, is never folded, and a search finding one inside the
    fold shows its row (`tests.js` for each). The fold's open state is
    not kept on the device. Unbuilt if the measurement passes.

### States

- **Empty**: no chats (ID-8: no status line); no key (ID-9); an empty
  thread keeps its `.chempty` line; the desk's empty pane keeps "pick a
  conversation, or + for a new one".
- **Loading**: the Crew section shows "reporting…" as today; the doors'
  counts show once read, the doors themselves at once.
- **Error**: the engineers' list's error is one plain line in the Crew
  section, as today.
- **Offline**: the list from the mirror as today; the doors open their
  views, which say offline themselves.
- **The phone and the desk**: every criterion at 393x852 with touch and at
  1280x800; the strip at 320 wide and at the Duo's 594x368 (`duo.py
  --gate`).
- **The spoken order**: existing orders keep their meaning ("show the
  queue", "rooms", "show the routines", "new engineer {*}", "new chat").
  New, checked in `tests.js` through `vMatch`: "give the engineer key"
  calls what ID-9's button calls (no order exists for it today). If
  ID-10's fold is built, "show the older chats" ("older chats") opens it,
  checked against "older messages" and "earlier conversations".

---

## Feature 2: chat-redesign-composer (Uhura's #2)

**Forecast: about +90 net.**

### Acceptance criteria (EARS)

- CO-1: WHEN a thread is open at 393x852 (touch), 1280x800 or in a dock
  window, THE SYSTEM SHALL draw the composer's box as a fill alone, with
  no border, outline, ring, blurred inset shadow or resize grip:
  `--panel3` at rest, "No glow"'s amber-warmed fill while it has the
  focus. (Checked: `rules.py` [outlines] and [glow] with no new
  `OUTLINE_OK` or `GLOW_OK` entry; `tests.js`: the box's computed
  `resize` none.)
- CO-2: WHEN the composer has nothing to send, THE SYSTEM SHALL draw Send
  unlit (opacity 1, its words at 4.5:1 or more on its fill), and lit
  (`--orange` with `--ink` on it) once there is text, a file or a quote.
  (Checked: `audit.py`'s contrast on the unlit pair; `tests.js`: Send's
  class before and after a typed letter, a file chip and a quote.)
  - Behaviour: one class follows the box's content. Kept because Send's
    two states are finding 12 and cannot be drawn from CSS alone (a file
    or a quote is not the field's text).
- CO-3: WHEN a thread is open, THE SYSTEM SHALL show the composer's
  placeholder as "Message <name>" with no key hint (A7), whole, not
  clipped, at 320 wide and in a 340px dock window. (Checked: `tests.js`:
  the words, no "Enter" in them; `targets.py`: the placeholder within the
  box's width.)
- CO-4: WHEN a question card by data is up and its 44px "Other…" choice
  (the last in its row) is pressed, THE SYSTEM SHALL focus the composer
  with its placeholder "Your answer to Number One", and the composer's
  Send SHALL send its text as that question's answer; Escape in the box,
  or the answer sent, gives back "Message Number One". The card SHALL
  have no field and no Send of its own, so the bottom zone holds exactly
  one text field and one button that sends. (Checked: `tests.js` on the
  three-question fixture: the visible fields and send buttons counted at
  each step, the answer's request; `keyboard.py` and `targets.py` with
  the card up; `axe.py` at 393x852, 1280x800 and 594x368; `duo.py
  --gate`.)
  - Behaviour: the composer's Send sends an answer while Other… is
    armed. Kept because it is the critic's SIMPLER: one field and one
    Send with no show and hide logic, about half the lines of a field of
    the card's own.
- CO-5: WHEN a question card is drawn, THE SYSTEM SHALL draw its
  recommended choice with the same fill as the others and the word
  "recommended" in it, and neither the card nor its choices SHALL have a
  border, ring or glow. (Checked: `tests.js`: the choices' computed
  fills equal, the word; `rules.py` [outlines] and [glow].)
- CO-6: WHEN a multi-select question is drawn, THE SYSTEM SHALL give each
  choice a check mark (an empty box, ticked when pressed, with
  `aria-pressed`), and a single-select's choices none. (Checked:
  `tests.js` on both kinds: the marks, `aria-pressed` after a press.)
- CO-7: WHEN the owner sends a message or a card's answer, THE SYSTEM
  SHALL in the same frame draw his bubble on the right at full opacity,
  marked "sending…" (a card's answer as "Answered: main", never a centred
  system line); the mark SHALL become "delivered" once the request is
  accepted (the computer's stream opens, or an engineer's say answers),
  "queued" with its place, or "not sent" with Retry. (Checked: `tests.js`
  against a fake API that holds its answer: the mark's words at each
  step, the bubble's computed opacity 1.)
  - Behaviour: "sending…" no longer stays until the reply ends. Kept
    because finding 13 is that it sticks, and the states are those
    chat.md 3 already lists.
- CO-8: IF the other side's turn fails (the computer's run ends with no
  answer, the stream is cut, the route refuses) THEN THE SYSTEM SHALL say
  so under that turn in the sans, in words that name what happened
  ("The computer stopped before answering."), with no exit status, code
  or mono. (Checked: `tests.js` on a fake `/chat` ending `lcars_exit` 1
  and on a 500: no "exit" and no code in the line, its computed face the
  sans.)
  - Behaviour: the failure's words come from what failed, not from the
    run's raw status. Kept because "exit 1" is finding 14.
- CO-9: WHEN a turn has failed or a message is not sent, THE SYSTEM SHALL
  give it one Retry button, 44px under a finger, which sends his question
  again once, exactly as if he had typed it (A6); a message not sent
  carries the same button, never a link in its line. (Checked: `tests.js`:
  Retry's one request with his words; `targets.py` on a failed turn.)
  - Behaviour: a new Retry on a failed computer turn. Kept because a
    failure without a way on breaks the captain's feedback rule, and
    `chatRetry` already does the send.

### States

- **Empty**: an empty thread keeps its `.chempty` line; Send unlit (CO-2).
- **Loading**: a sent message "sending…", then "delivered" (CO-7); a
  card's answer marked as one.
- **Error**: a failed turn in words with its Retry (CO-8, CO-9); a card's
  answer not delivered keeps its Retry (no1-questions-in-chat's AC-3).
- **Offline**: a send is "not sent: offline" with Retry, the text given
  back; a card's answer fails at once, as today; a file waits dim, as
  today (`test/offline.py` unchanged).
- **Done**: delivered, then the answer with its meta line.
- **The phone and the desk**: every criterion at 393x852 with touch, at
  1280x800 and in a dock window; the card at the Duo's 594x368.
- **The spoken order**: existing orders keep their meaning ("send it",
  "stop the answer", "answer {n}", "answer <words>"); "send the answer"
  now sends the composer's text as the armed question's answer. New,
  checked in `tests.js` through `vMatch`: "answer other" does what the
  Other… tap does; "retry the message" ("try that again") presses the
  newest Retry in the thread on screen.
- Also run on this slice: `deckboot.js`, `deckvoice.py`,
  `questions_ui.py`, `qa_chat.py` (critique, risk 1).

---

## Feature 3: chat-redesign-layout (Uhura's #3)

**Forecast: about +85 net**, for the dock's answer (a).

### Acceptance criteria (EARS)

- LA-1: WHEN the chats are a split (669x867, 951x585 and the desk's
  1280x800), THE SYSTEM SHALL draw the list's header and the thread's
  with the same top and height (within 1px), the Receptionist pill inside
  its header's row, not wrapped onto one of its own. (Checked: a line in
  `duo.py --gate` on the chats at 669 and 951, and in `chatshots.py`'s rig
  at 1280.)
- LA-2: WHEN the list is beside the thread, THE SYSTEM SHALL show no ‹ on
  the thread (TODO.md's "A chat thread's ‹ beside the list"); on the
  phone it shows. Close, Escape and Back work as today. (Checked:
  `tests.js`: ‹ hidden in the split, shown at 393.)
- LA-3: WHEN an engineer's or Number One's thread is open, THE SYSTEM
  SHALL draw its header's status line as facts apart (`factsHtml` spans,
  no comma or middle-dot joins), with the branch fact not shown under
  600px wide and the context gauge set off by the row's gap. (Checked:
  `tests.js` at 393 and 1280: the spans; `targets.py` [dots] on the
  thread.)
- LA-4: WHEN a dock window is open at 1280x800, THE SYSTEM SHALL show the
  conversation's name whole up to 24 characters on its header's first
  line and LA-3's status line on a second. (Checked: a Chromium line with
  a 24-character made-up name: the name and the status each within their
  width.)
  - **Dropped** (the captain, 2026-11-29: the dock removed; chat-rebuild.md stage 1).
- LA-5: WHEN the dock's list panel and windows are open at 1280x800 and
  1920x1080 with an entry open, THE SYSTEM SHALL keep every dock box clear
  of the journal's list column and of the reader's toolbar and title
  (their rects do not meet), by CSS clamps against the reader's column,
  with what does not fit in the overflow tab. (Checked: a line in
  `buttons.py`'s dock pass: the rects at both sizes; `perf.py`'s
  `dock-stream` and `dock-scroll` within budget.)
  - Behaviour: fewer windows fit at 1280 (about one). Kept because it is
    answer (a): the overflow's existing rule decides what fits, the clamp
    only narrows the room it is given; no JS layout pass.
  - **Dropped** (the captain, 2026-11-29: the dock removed; chat-rebuild.md stage 1).
- LA-6: WHEN the dock is drawn, THE SYSTEM SHALL size `#dock` and
  `.dkwin` by `dvh` (`100vh` only as the fallback) and draw its pill's
  mark from the drawn set. (Checked: `rules.py` [vh] with the dock's
  `until=` mark removed, and [icons] with ◆ gone from `GLYPHS_LEFT`.)
  - **Dropped** (the captain, 2026-11-29: the dock removed; chat-rebuild.md stage 1).

### States

- **Empty**: the desk's empty pane keeps its words; a dock with no
  windows is its pill alone.
- **Loading / error / offline**: as the identity and composer slices left
  them; nothing new.
- **The phone and the desk**: the split's sizes (LA-1, LA-2), 393x852
  (‹ shown), 1280x800 and 1920x1080 (LA-5), the Duo's 594x368.
- **The spoken order**: the dock's orders keep their meaning; nothing new
  to say (no new control).

The dock's answer (b), one pane in the page's flow holding one
conversation, is not in this slice: if the captain wants it, it is a
feature of its own after this one.

---

## Feature 4: chat-redesign-turns (optional)

Built only if Uhura's re-score after slices 1 and 2 leaves the thread
area under 4/5; dropped otherwise. **Forecast: about +80 net.**

### Acceptance criteria (EARS)

- TU-1: WHEN an answer used tools, THE SYSTEM SHALL draw its chip in the
  sans with a drawn gear (a new `i-` symbol), "2 steps" and a caret; no ⚙
  is left in the page. (Checked: `rules.py` [icons] with ⚙ gone from
  `GLYPHS_LEFT`, and [faces].)
- TU-2: WHEN the tool chip is tapped, THE SYSTEM SHALL keep it where it is
  as the head of the open list, its caret turned (`aria-expanded`), the
  commands under it in mono, and a second tap SHALL fold them. (Checked:
  `tests.js`: open and shut, the head's offsetTop unchanged by the tap.)
  - Behaviour: the chip no longer moves when opened. Kept because the
    chip lost when opened is finding 9.
- TU-3: WHEN a message of his holds files, a quote and words, THE SYSTEM
  SHALL draw them as one turn in one group on the right, in chat-dock.md
  2.5's order (the pictures and file tiles above the words, the quote's
  segment in the words). (Checked: `tests.js` on a message with a
  picture, a PDF and a quote: one group element holding all three.)
- TU-4: WHEN a message of his is drawn, THE SYSTEM SHALL draw his words in
  `--txt`, never the link colour, and a file's tile with the drawn
  document and download icons, with no ▯ and no text arrow. (Checked:
  `tests.js`: the words' computed colour; `rules.py` [icons].)
- TU-5: WHEN a thread whose log holds pictures opens, THE SYSTEM SHALL
  reserve each picture's box before it loads (its width and height, or
  4:3 when unknown, A8). (Checked: `tests.js`: every chat `<img>` has its
  box.)
- TU-6: WHEN that thread is first drawn, THE SYSTEM SHALL show the log at
  its end, and the newest line SHALL move by no more than 4px as the
  pictures load ("No entrance motion"). (Checked: a Chromium line in
  `chatshots.py`'s rig at 393x852: the newest line's offset at the first
  frame and after each load; perf's `chat-thread` within budget.)
  - Behaviour: the scroll is held at the end through the loads. Kept
    because the half-drawn frame is finding 11; TU-5 alone may already
    pass it, which the builder measures first.
- TU-7: WHILE the other side works, THE SYSTEM SHALL say "working" once
  in the thread (the header's status line), and the live reply SHALL
  carry only the ▮ mark. (Checked: `tests.js`: one visible "working" in
  the mount during a held answer.)

### States

- **Loading**: pictures' boxes reserved (TU-5); "working" once (TU-7).
- **Empty / error / offline**: as the composer slice left them.
- **The phone and the desk**: 393x852 with touch, 1280x800, a dock window.
- **The spoken order**: New, checked in `tests.js` through `vMatch`:
  "show the steps" (alias "hide the steps") opens or folds the newest
  answer's tool chip, one toggle order calling what the tap calls.

---

## Separate patch, not in this spec

- **The dock's Escape chain** (the first round's AC-17). chat-dock.md 1.8
  designs it and the build does not do it: a bug, to ship as a patch now,
  before the layout slice. Its check: a line in `buttons.py`'s dock pass,
  five Escapes from a dock box with two windows and the list open, each
  one changing what shows, none left open.
  - **Dropped** with the dock (the captain, 2026-11-29; chat-rebuild.md stage 1): no patch.

## Cut from the first round

- A5 (the composer hidden while the card's field shows): replaced by CO-4.
- AC-14c (a cold url to a missing chat drawing a pane state, not a
  toast): a behaviour change the critic flagged, and not needed for the
  score; the toast stays.
- The kept state of the "Earlier chats" fold.

## Uhura's findings, each to a criterion

| Finding | Where |
|---|---|
| 1. Six orange C avatars, the crew below the fold | ID-10 (the fold only if the measurement fails), ID-1 |
| 2. Queue, Rooms, Routines as rows, with glyphs | ID-3 (a strip, not the header: the rule wins, above); ⚒ in ID-9 |
| 3. The "add an engineer" bar at the foot | ID-4 |
| 4. A bare 84% | ID-5 |
| 5. The ring round ‹, bordered pills and fields | ID-6, ID-7, CO-1, CO-5 |
| 6. One orange bar for every speaker | ID-1 |
| 7. Slugs and `thread sid-1` on the phone | ID-2 |
| 8. Facts run together, CTX crammed | LA-3 |
| 9. ⚙ and a mono label, the chip lost when opened | TU-1, TU-2 |
| 10. A turn with files in three pieces, ▯, blue words | TU-3, TU-4 |
| 11. A half-drawn frame on opening | TU-5, TU-6 |
| 12. The composer's glow and ring, a muddy Send | CO-1, CO-2, CO-3 |
| 13. "working" three times, "sending…" stuck, faded bubbles | CO-7, TU-7 |
| 14. "exit 1" with no Retry, a link-sized Retry | CO-8, CO-9 |
| 15. Card: single and multi alike, two Sends, the grip | CO-4, CO-5, CO-6, CO-1 (the grip), CO-7 (the answer as his bubble) |
| 16. The dock over the journal, cut names, Escape | LA-4, LA-5, LA-6; Escape: the separate patch |
| 17. Cut taglines, jargon, a toast for a missing thread | ID-8, ID-9; the toast: cut (above) |
| 18. The split's headers, two ‹, the desk's void | LA-1, LA-2. Left out: opening the top thread by itself on a desk. A thread on screen is read (`chatPaneShow` clears unread), so it would mark a conversation read that he never chose. The empty pane keeps "pick a conversation, or + for a new one". |
| Judgement 1, the dock | LA-5, answer (a), pending the captain |
| Judgements 2-4 | ID-1 and ID-2; CO-1 and ID-3; CO-4 |

## Kill criteria (from the critique)

Any one of these stops the slices still to come:

- Uhura's re-score of slice 1 leaves the list or thread area under 4.
- Any slice needs a new `SHORT`, `AXE_LEFT`, `OUTLINE_OK` or `GLOW_OK`
  allowance.
- A slice runs over 123 net twice (the loop limit).
- Perf's `chat-thread` or `dock-stream` goes over budget and stays over
  against main.
- The captain says the strip or the card reads worse.

## Out of scope

- Gemini anywhere in the product; the transport, the models, the server.
- The deck's talk sheet's own look (only kept working).
- Opening a thread by itself on a desk (finding 18, above).
- The dock as one pane in the page's flow (answer (b)): a later feature,
  if the captain asks for it.
- A colour per engineer across the Queue and the deck (TODO.md).
- The chats' wake lock (TODO.md: a patch of its own).
- The views behind the doors (Queue, Rooms, Routines), Open questions'
  row and Crew notes' row (A4).
- Swipe gestures, earlier conversations and the model sheet, unchanged.
