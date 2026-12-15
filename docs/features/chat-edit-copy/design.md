# Design: edit what was sent, copy what was said

Number One's H1 answers: one minor over the line budget's warning; Copy
committed first, able to ship alone; an engineer's room row left as sent,
never matched by text and time; a correction to the crew says what it
corrects ("Correction to my message of 14:05: ...").

## Reuse map

| AC | what delivers it |
|---|---|
| 1, 6 | `CHAT_ACTS` (the row Quote and Reply are in) gets Copy, and Edit when `chatCanEdit(m)`; `LOG_TAPS` rows |
| 2 | the mount's `m.edit` beside `m.ans` (the composer lent out, the draft given back); `chatEscape`; `engAskPress` ends an edit first |
| 3 | `chatSend` with no text while `m.edit`: the bubble, then `chatSend("Correction...", {aside, to})`, the one send |
| 4 | `patch()` on the `crew_msg` row; `RM_META` reads `edited::`; `rm.edit` the change until the row has it |
| 5 | `engInboxOpen`, from a room too, by the row's `value_int` (its slip) |
| 6, 7, 8 | `copyText`; `chatBlockAt`, `chatBlockText`; the whole message through `mdRender` in a template (inert: no picture is fetched) |
| 7 | `chatBlockSwipe`, the one gesture handler of the log |
| 10 | `VCMDS`; `chatLastEl`, taken out of `chatQuoteSaid` |

## The decisions

- **One handler for the finger.** The hold is in `chatBlockSwipe`, so a
  touch is a scroll, a swipe, a hold or a tap, and only one. 10px of
  movement ends the hold's wait; at 500ms (what `chatMsgKeepKb` calls no
  tap) the piece flashes; the copy is made in `touchend` itself, the
  gesture a browser allows the clipboard in, and that event's default is
  prevented, so no click follows to show the row.
- **The phone's selection.** A reply's markdown is `user-select:none` under
  a finger: the system's long press would take the touch. The piece copied
  (or left selected by a refusal) gets `.chfree`, selectable, and the hold
  passes over it.
- **The Copy chip** is one button of the mount, placed over the block's
  corner as the quote handle is: inside the `<pre>` its word would be in
  every `textContent` the quotes and copies read.
- **Where an edit lives.** The computer's kind: the message in
  `lcars.chats`. A transcript's: `lcars.chat.edits`, the event's key `k`
  (session, offset, index) to the new text, the last 200; `engFold` reads
  it. A room's: the row, with `edited:: <UTC>` after its header.
- **The key of a drawn message** counts characters, so `edited` (when) joins
  `chatMsgKey`, and the row's stamp joins `rmRow`'s.
- **One prefix.** A correction edited again keeps its own prefix, which
  still names the first message; the composer shows the words alone.

No ADR: nothing hard to undo. No refactor-before.

## Forecast

130-160 net page lines for 10 criteria (13-16 each, under the 60 allowed);
over the 123 a feature's warning, accepted at H1. Red flags: none other.
