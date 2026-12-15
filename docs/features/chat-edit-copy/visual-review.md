# Visual and functional review: edit what was sent, copy what was said

**Verdict: FAIL**

One High: the code block's Copy chip is hit over 42px under a finger, not
44, and over a one-line block it also cuts the row's Copy (finding 1). The
rest is Medium or Nit. No Blocker; every AC passes on its checks.

Read: ui-rules.md, spec.md, the demo script's steps, the pictures 00-07
before (main) and after at 393x852 and 1280x800, and the builder's own
pictures of a room's edit (refused, then written) and a cut connection. The
untouched neighbour (00, the Chats list) differs from main only in the
animated "working" dots (a pixel diff: 532 px on the phone, 72 at the desk,
all inside the dots).

Run here at fa787bf1: `targets.py` (0 failures), `axe.py` (0 failures, 51
screens), `rules.py` (202 ok, 0 failed). None of them opens a message's
row, the code chip or the Editing line, so a probe of this review's own on
qa_chat.py's rig measured those at 393, 320 and 1280 (job
kim-c32-20261209-201626). It steps `elementFromPoint` out from each
control's middle and reads 1px over: Cancel, 44px by its box, reads 45. The
sizes below have that 1px taken off.

| # | Severity | picture or step | the rule broken (ui-rules.md, by name) | evidence | how sure |
|---|---|---|---|---|---|
| 1 | High | phone 05 (the code chip) | Targets: "at least 44x44px"; "two targets' hit areas do not overlap" | The chip is hit over 42px of height at 393 and 320 (probe: 43; the row's own buttons: 45). `.chcpy::before` is `inset:-6px` from a 30px padding box; the last commit gave the row's buttons -7px for this reason and left the chip. With a one-line code block last in the reply, the chip and the row's Copy are 8px apart, and the chip takes the top of that Copy's area: 40px left (probe: 41). Two buttons both called Copy then do different things side by side. qa_chat.py measures the row's height only, over a two-line block, and never the chip's. Fix: -7px alone makes the second part worse; the two also need to stand apart, for example the chip's area growing up and not down. Add both to the check. | High: measured, and the CSS agrees |
| 2 | Medium | an edit refused (AC-3's "the reason is said and the edit stays"), phone; no step shows it | The phone's frame (what docks to the bottom dodges) and Every touched view has its states | With the box emptied and Send pressed, the toast "nothing to send" lies over the whole Editing line and over Cancel. The box then shows its plain placeholder, "Message the computer", so until the toast goes nothing on screen says an edit is still open, and Cancel cannot be pressed. The cause: `TOAST_DODGE` (index.html) lists `.chcomp` and `.chqcard`, not `.chediting`. Any other toast during an edit ("copied") lands there too. | High on what is seen; Medium as a rule break, since the toast passes |
| 3 | Medium | 03 (the Editing line), 05 (the chip) | Reuse before building: "A new variant is a change to this file first, saying why the old one would not do" | `.chediting` and `.chcpy` are new classes and ui-rules.md is not in the diff. Both are built from what is there: the chip shares the row button's rule, Cancel is `.mini`, the label is Antonio at the cap size and the words are the sans at the meta size. Only the lines in the file are missing (why not `.chqchip`, and why a button outside the `<pre>`). | High that they are missing; the look itself is in the rules |
| 4 | Nit | desk 05 | Named tells: one component with several paddings | At a mouse the row's Copy is 24px tall and the code's Copy 32px, with the same word and face, both on screen at once. The row's fine-pointer rule does not name `.chcpy`. | High on the sizes (measured), low that it matters |
| 5 | Nit | phone 02 | (overlap, worse than before) | His message's row is now four buttons, 239px wide. It shades the tops of the letters in "this week or next" of the reply under it; on main two buttons touched only the last word. The row is out of the flow on purpose, shows only after a tap, and the line can still be read. | Medium |
| 6 | Nit | 07 | (evidence) | The demo script says "19:59", the pictures "20:01". | High |

## Per AC

The checks: tests.js (11394 assertions, 0 failures) and qa_chat.py
(`edit,editdesk,copy,no1`, 61 checks, 0 failures) in the job of 20:04;
qa_chat.py (`copy,copydesk,edit,quote,quotedesk`, 71 checks, 0 failures) in
the job of 20:10; rooms_ui.py (58 of 58) in the job of 19:24. These are the
builder's runs, read from their logs and not run again here. The rooms run
is from before QA's fixes (8be7060b), which touched index.html.

| AC | result | the check | the picture |
|---|---|---|---|
| AC-1 | pass | tests.js (his own, never a reply's, one unsettled, carried or cut); a room's row; qa_chat.py's earlier conversation, read-only | 02: Edit on his message; 01: none on a reply |
| AC-2 | pass | qa_chat.py: the words in the box, focused, Cancel and Escape giving the draft back; tests.js: another thread, the files | 03: the line, the words, Cancel, Send lit. The phone's Cancel is 44px, the box 16px |
| AC-3 | pass | qa_chat.py: one correction, the bubble marked, the draft back, a double press (BUG-1); tests.js: empty, unchanged, two alike, one prefix | 04: "edited", "Correction: ...", the draft "and the chairs"; 07: the crew's longer words. The refusal's look: finding 2 |
| AC-4 | pass | rooms_ui.py against the real server: refused and Retry, a 412 read again, another device; qa_chat.py: an engineer's after a reload | 07; the room's pictures: "not corrected on your other devices: ..." with Retry under the bubble |
| AC-5 | pass | tests.js: the waiting order opened, no correction | not pictured |
| AC-6 | pass | tests.js and qa_chat.py, the text compared; each of the row's buttons 44px tall | 01, 02: Copy in both rows. Finding 1 for the one-line case |
| AC-7 | pass | qa_chat.py with a real touch: the flash, that piece alone, a scroll, a swipe and a tap copying nothing; tests.js: a link | 06: the bullet flashed, the toast "copied" clear of the box |
| AC-8 | pass on what it does, fails Targets | qa_chat.py, phone and desk | 05: the chip at the block's corner (finding 1) |
| AC-9 | pass | qa_chat.py: said, the piece selected | not pictured |
| AC-10 | pass | tests.js: the orders, no chat, nothing sent, nothing answered | not pictured (speech) |

## Phone, desk, accessibility

- The type, the faces and the black field hold: labels uppercase in
  Antonio, words in the sans, nothing under 12px, no middle dot, no glow,
  no new line round a rounded element (Cancel's edge is `.mini`'s own, as
  on the Chats list's buttons).
- Reflow at 320px: the page is no wider than the screen, the four buttons
  fit, and a long message's line by "Editing" is cut with an ellipsis beside
  a whole Cancel. At 594x368 (the builder's picture) the Editing line and
  the box leave about 110px of the thread.
- axe on the two new states: no violation on a new control. It names a
  code block wider than a phone that the keyboard cannot scroll
  (`scrollable-region-focusable`) and, at the desk, the list's rows, which
  `AXE_LEFT` allows. This change does not touch how a code block scrolls;
  main was not measured for it.
- The states: failed (with Retry), offline and a very long message were
  seen in pictures. The refused clipboard and "nothing sent yet" were not.

**Not checked on an iPhone.** The feature touches the foot, the keyboard
(Edit focuses the box) and the system's own long press and text selection,
which headless Chromium does not have. The spec's own test for keeping the
long press ("misfiring on the iPhone: it goes") is still open.

## Answers

1 (High): the chip is hit over 44px, its area growing upward alone, so the
row's Copy under a one-line block keeps its own; both measured by
qa_chat.py. 2: the toast dodges the Editing line. 3: both classes are in
ui-rules.md. 4: at a mouse the chip is the row's 24px. 5: left, the cost of
four buttons; the row is there only after a tap. 6: the script names no time.
