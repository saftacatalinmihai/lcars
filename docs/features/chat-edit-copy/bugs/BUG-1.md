# BUG-1: a double tap on Send while editing also sends the unfinished draft

Severity: High (words not meant to be sent go out, and cannot be unsent). AC-3.

Steps (393x852 with a finger, and 1280x800 with a mouse or the keyboard):

1. In a computer thread type a draft, "half a dra"; do not send it.
2. Edit on an earlier message; change its words.
3. Tap Send twice quickly (two taps 90 ms apart; a double click; Enter twice).

Expected: one message, "Correction: ...", and the draft back in the box.

Actual: two messages: `['Correction: how do I test it?', 'half a dra']`. The
box is empty. With the double click the correction's answer is also
interrupted ("stopped") by the draft's turn.

Evidence: seen three ways in headless Chromium on qa_chat.py's rig (CDP
touches, `mouse.dblclick`, Enter pressed twice), the bodies read from its fake
`/chat`. Outside an edit a second tap finds an empty box and sends nothing.

Suspected layer: index.html, `chatEditSend`. `chatEditEnd` puts the draft back
in the same event, under the Send (or Enter) still being pressed, so the
second press is an ordinary `chatSend()` of the draft.

Check for the fix, in qa_chat.py's `edit_pass`: the steps above, then the
`/chat` log has the correction alone and the box still holds "a draft".

## Fixed

Root cause: `chatEditSend` gives the draft back in the same frame, under the
same Send and the same Enter. The fix: for 700ms after an edit goes, the
button and Enter do nothing (`chatEditJust`). It also keeps a second press
with no draft from being Stop, which would have cut the correction's answer.
Check: qa_chat.py's edit pass, phone and desk, seen failing first.
