# Idea brief: the chat, redesigned from what a picture shows

> **Superseded (2026-11-30)** by the chat rebuild, `docs/design/chat-rebuild.md`,
> done in eight stages (0.428.0 to 0.434.1). This feature never left phase
> h1: its four slices were paused on 2026-11-29 and their criteria rode on
> the rebuild's stages; its record is the rebuild's, in chat-rebuild.md 3.1.

Second round, after critique.md (REVISE): the redesign is four /sdlc
features, in Uhura's order (spec.md has each one's criteria).

- **Problem** (1-3 sentences): the console's chats work, but a stranger
  looking at them cannot reliably tell who is speaking, where to type, or
  what a question card wants. Lt. Uhura (Gemini, judging the H0 pictures
  and films that `lcars-ui/test/chatshots.py` makes) scored the seven areas
  2.0 to 3.0 out of 5 and listed 18 findings
  (`docs/features/chat-redesign/gemini-before.md`). Most of them break a
  rule `docs/design/ui-rules.md` already has (outlines, glow, icons, words,
  facts apart, states). The rest are hierarchy: the list buries the crew,
  the bottom of a thread has two Send buttons, and the desk's dock covers
  the journal.
- **Who**: the journal's owner, on a phone (393x852, a finger) or a desk
  (1280x800, a mouse), and the tablet's split between them (669x867,
  951x585, and the Duo's 594x368 on its side).
- **The job it does**: makes the chats read at a glance. One colour per
  kind of speaker, everywhere. Names, never slugs. One place to type and
  one Send. Every state said once, in words, and every failure with a
  Retry where it failed. A list whose rows are only conversations.
- **The features, in order** (each its own minor, each under the 123-line
  budget):
  1. **chat-redesign-identity**: one colour per speaker, names, the doors
     as a strip, New engineer behind `+`, the foot bar gone (about +60,
     +95 with the conditional fold).
  2. **chat-redesign-composer**: the box and Send, the simpler question
     card (Other… answers through the composer), the sent mark, failures
     in words with Retry (about +90).
  3. **chat-redesign-layout**: the split's headers and ‹, the facts
     apart, the dock bounded for answer (a), `dvh` (about +85).
  4. **chat-redesign-turns** (optional): the tool chip, a turn with
     files, pictures' boxes, "working" once (about +80); built only if
     the thread area still scores under 4 after slices 1 and 2.
- **Success measure** (one you can check): the same rig (`chatshots.py`)
  makes the after set of each slice, and the same Gemini reviewer, given
  ui-rules.md and the before and after sets, scores the areas that slice
  touches at 4/5 or more and sees none of its findings again (each marked
  gone, or "left out" as spec.md says). After slice 1 the list area must
  reach 4/5, or the rest stops (spec.md, kill criteria). And, with no
  allowance added: the screens stage stays clean (`targets.py`,
  `axe.py`, `duo.py --gate`), as do `rules.py`, `keyboard.py` and perf's
  `chat-thread` and `dock-stream`.
- **Constraints**: a feature's data is journal entries (no schema change,
  no migration; this one adds none). Every action gets a voice order
  (`VCMDS`) and immediate feedback in the same frame. Nothing writes an
  entry without a tap or a confirmation (the redesign writes none). CSS
  and markup come first, and every behaviour change is argued in spec.md
  in one line under its criterion. Where Uhura and ui-rules.md disagree,
  the rule wins and spec.md says so. No hunk in the classified or csp
  blocks of index.html; `sw.js`, `engineer.py` and `lcars_engineer.h`
  untouched, no new header. The deck's talk sheet shares `chatsMount` and
  `chatMsgHtml` and must keep working (`deckboot.js`, `deckvoice.py`). A
  door moved keeps its `data-` attribute, so the tests move with it. The
  manual's chat page (`site/manual/pages/08-chat.md`) follows the
  console.
- **Non-goals**: Gemini in the product (it judges the pictures, nothing
  more). The transport, the models, the server and the engineer routes.
  The deck's talk sheet's own look. The `person` transport. Swipe
  gestures (QA's, unchanged). The Queue, Rooms and Routines views
  themselves, only their doors in the list. A colour per engineer across
  the Queue and the deck (TODO.md, "One colour per engineer
  everywhere"). The chats' wake lock (TODO.md: a patch of its own). The
  dock's Escape chain (a bug against chat-dock.md 1.8: a separate patch,
  spec.md). The dock as one pane in the page's flow (answer (b), a later
  feature if the captain asks).
- **Assumptions**:
  - A1: the H0 before set and Uhura's 18 findings are the baseline. The
    after set comes from the same rig with the same made-up fixtures and
    is judged by the same reviewer.
  - A2: a speaker's colour is their kind's (chat.md 2.2: computer
    orange, role purple, engineer blue, Number One gold, navigator
    green), on the avatar and the reply's bar alike. The ship's notices
    keep `shipHue`.
  - A3: with the foot bar and the three door rows gone, Number One's row
    may already be in view with six computer threads. That is measured
    first (ID-10); the "Earlier chats (n)" fold is built only if it is
    not, and its open state is not kept on the device.
  - A4: Queue & shipped, Rooms and Routines become a strip of doors at
    the list's head, in the list's flow, not in the header (Headers ranks
    the header). Queue and Rooms show with the engineer key, Routines
    always (the captain once hit a missing Routines door). Open questions
    and Crew notes keep their rows: one holds his answers, the other
    threads.
  - A5: New engineer lives behind the list's `+`, as chat.md 2.2 designs
    it; with no engineer key, `+` starts a computer chat at once, as
    today (a one-row menu would be a tap for nothing).
  - A6: Retry on a failed computer turn sends his question again, exactly
    as if he had typed it again. An engineer's failure is the say's,
    whose Retry exists.
  - A7: the desk's key hint ("Enter sends, Shift+Enter is a new line")
    leaves the placeholder. The keyboard help (?) keeps it.
  - A8: a picture whose size is unknown reserves a 4:3 box.
  - A9: the dock is decided pending the captain: answer (a), his
    Messenger windows (chat-dock.md, his words of 2026-10-16) kept off
    the journal list column and the reader's toolbar by CSS clamps, what
    does not fit in the overflow tab. Answer (b), one pane in the page's
    flow, is a possible later feature, never a branch inside the layout
    slice. Slices 1 and 2 do not touch the dock's layout and do not wait
    on it.
- **Open questions**: none blocking. For the captain, before the layout
  slice is built (not before slices 1 and 2): does answer (a) for the
  dock stand? If he wants (b), the layout slice drops LA-5 and (b)
  becomes its own feature after it.

Examples are made up, never the owner's names or data.
