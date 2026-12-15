# Idea brief: edit what was sent, copy what was said

- **Evidence**: the owner's order (entry #31576, his tick on #31588): edit
  any message he sent, in any chat, corrected in place and the corrected
  text sent on as "Correction: ..."; Copy on every message. In the order's
  own words, so not open to a cut: "Long-press on any paragraph or code
  block inside a reply ... copies just that piece, with a toast 'copied'
  and the piece flashing once; a code block also gets a small Copy chip at
  its corner on hover/tap", and "where the clipboard is refused, a toast
  saying so with the text selected instead".
- **Problem**: a sent message cannot be put right. A typo or a wrong name
  stays in the thread, and the correction is typed again by hand as a new
  message. Copying out of a chat on a phone is the system's selection
  handles, dragged over a long answer; a code block's are the worst.
- **Who**: the journal's owner, on an iPhone (393x852) first, and at a
  desk (1280x800).
- **The job it does**: a sent message is corrected where it stands and
  whoever got it is told; any message or piece of one is on the clipboard
  in one gesture.
- **Success measure**: Edit, a word changed, Send: the bubble reads right,
  marked edited, and one "Correction: ..." went to the same addressee. A
  long press on a paragraph and a paste elsewhere give that paragraph.
- **What is there** (extended, not copied): each message's row of Quote and
  Reply (a tap on a phone, a hover at a desk); the one block under a finger
  (a swipe right quotes it) and under the mouse; the composer lent to
  Number One's question, its draft kept and given back; `copyText`, with no
  execCommand fallback in the page.
- **Constraints**: no schema, no migration, no server change; data as
  journal entries; a voice order for each action; feedback in the tap's
  frame; the classified and csp blocks and `sw.js` untouched.
- **Non-goals**: unsending; changing what a session already read (a
  transcript is never rewritten); editing attached files; a history of
  edits; editing a reply.
- **Assumptions**:
  - A1: a room's message is a `crew_msg` row, and the owner's login may
    already PATCH it (`patch()`, guarded): the row is corrected, so every
    device shows it.
  - A2: an engineer's or Number One's own thread is drawn from a session
    transcript, which nothing may rewrite: the correction sent is the
    record, and the changed bubble is this device's (kept across a reload).
    The computer's, a role's, a navigator's and the architect's threads are
    this device's already. The same message also has a `crew_msg` row in
    that engineer's room; it is left as sent, with the correction's own row
    after it (matching a transcript's line to its row by words could change
    the wrong one).
  - A3: a message still queued for the seat has not been read. Its Edit
    opens the waiting order, as its Open does: the order itself is changed
    and no correction is needed. (Delivery also writes the typed text back
    over its row, which would undo an edit of the row.)
  - A4: a long press inside a reply is the page's and copies. The phone's
    own selection there comes with a second long press on the piece just
    copied, so part of a paragraph can still be selected and quoted. The
    owner's own bubbles keep the phone's selection. No test here drives
    iOS's own selection: this is checked on the owner's iPhone after the
    deploy, and reported as not checked until then.
  - A5: a message carried from elsewhere (an answer to an open question, a
    journal note) has its own place to be edited: no Edit on it.
- **Open questions**: none blocking.
