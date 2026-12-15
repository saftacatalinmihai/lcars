# Spec: edit what was sent, copy what was said

"The row" is the one a message already shows (Quote, Reply): a tap on a
phone, a hover at a desk.

## Acceptance criteria (EARS, 3-10)

- AC-1: WHEN the row of a message the owner sent is shown, in any chat
  (the computer's, a role's, an engineer's, Number One's, a room's) THE
  SYSTEM SHALL offer Edit in it; it SHALL NOT on a reply, on a message
  carried from elsewhere, on one not yet settled into its transcript or its
  row (seconds after a send), or on one the transcript's poll cut short (its
  whole text is not here to correct). One waiting for the seat is AC-5's.
- AC-2: WHEN Edit is tapped THE SYSTEM SHALL, in the same frame, put the
  message's text in the composer, focused, under a line "Editing" with the
  message's first words and a Cancel; Cancel or Escape SHALL give the
  composer back with the draft it held, the edit's words discarded, nothing
  changed and nothing sent. A question of Number One's that takes the
  composer, and another thread opened, SHALL cancel the edit first; files
  waiting above the box SHALL stay for the next message.
- AC-3: WHEN the edit is sent THE SYSTEM SHALL, in the same frame, show the
  new text in the message's bubble with a small "edited" mark, give the
  composer back with its draft, and send one new message "Correction: " and
  the new text (to the crew "Correction to my message of <time>: ", Number
  One's word at H1) to whoever the original went to (a room's to its addressee
  then, not the To chip's pick now); the computer's chats answer it as a new
  turn. An edit of the same length SHALL be redrawn too, and one of two
  messages with the same words SHALL change alone; a correction edited again
  SHALL go with one "Correction: ", never two. IF the text is empty or
  unchanged, or the chat would refuse a message now THEN nothing is changed
  or sent, the reason is said and the edit stays in the composer.
- AC-4: WHEN the edited message is a room's THE SYSTEM SHALL correct its
  `crew_msg` row by the guarded PATCH (title and text; its header lines and
  attached files kept; an `edited:: <time>` line beside them, which the mark
  is read from), so another device shows it edited; IF the write fails THEN
  the bubble SHALL say so with Retry, the correction sent regardless (one
  queued offline is not a failure). Elsewhere the change SHALL be kept on this device across a
  reload.
- AC-5: IF the message still waits for the seat THEN Edit SHALL open the
  waiting order itself in the editor, as Open does in an engineer's thread
  (a room's the same), and send no correction.
- AC-6: WHEN Copy is tapped in any message's row THE SYSTEM SHALL put the
  whole message on the clipboard as plain text: the owner's as typed, a
  reply's as read (no markdown marks, list items on their lines, code as
  its code, a folded one whole), and say "copied".
- AC-7: WHEN a paragraph, list item or code block in a reply is held for
  half a second and let go on a phone THE SYSTEM SHALL flash that piece
  once, copy it alone and say "copied"; a scroll, a swipe right (it
  quotes), a tap (the row) and a press on a link SHALL do what they did,
  and copy nothing. The piece just copied SHALL be selectable again, so a
  second hold on it is the phone's own.
- AC-8: WHEN a code block of a reply is under the mouse, or tapped on a
  phone, THE SYSTEM SHALL show a Copy chip at its corner that copies its
  code.
- AC-9: IF the clipboard is refused (a browser may, for a spoken order)
  THEN THE SYSTEM SHALL say so and leave the text selected, which shows the
  message's row with its Copy.
- AC-10: WHEN the owner says "edit my last message", "copy the last reply"
  or "copy that" in a chat THE SYSTEM SHALL do what the last such message's
  Edit or Copy does; with no chat open or no such message it says so.

## States

Empty (nothing sent or answered yet: the orders say so); sending and failed
(the correction is an ordinary message: "sending...", "not sent", Retry);
offline (the correction fails with Retry, a room's write by AC-4); an
earlier conversation is read-only (Copy works, Edit says why not); 393x852
with a finger and 1280x800 with a mouse.

## Out of scope

Unsending, an edit history, editing files or replies, rewriting a session's
transcript, any server change. After an edit in an engineer's own thread the
same message in that engineer's room reads as sent, with the correction under
it; an edit made in a room does not reach the thread.

## Kept only if used

Under three corrections sent by Edit in a month: Edit goes, Copy stays. The
long press misfiring on the iPhone: it goes, Copy in the row stays.
