# Demo: edit what was sent, copy what was said

For the owner, on a phone (393x852) and at a desk (1280x800). Seed:
qa_chat.py's rig (a scratch server, an empty journal, the chats and the crew
made up). Pictures: the report "chat-edit-copy demo (final)", `reports/2026/12/chat-edit-copy-demo-final-c833d76e.html`.

1. 01 (AC-6): tap a reply, or hover it: Quote, Reply, Copy.
2. 02 (AC-1): tap your own message: Edit is there too.
3. 03 (AC-2): Edit: its words in the box, under "Editing", with Cancel.
4. 04 (AC-3): a word put right, Send: the bubble corrected and marked
   "edited", "Correction: ..." sent and answered, the draft back in the box.
5. 05 (AC-8): a code block tapped or hovered: Copy at its corner.
6. 06 (AC-7, a phone): a bullet held half a second and let go: it flashes,
   "copied".
7. 07 (AC-3, AC-4): an engineer's thread: "Correction to my message of
   <time>: ...".
8. 00: the Chats list, untouched.

## Release notes

- **web** Copy in the chats: every message has Copy beside Quote and Reply (plain text, as it reads), and on a phone a long press on a paragraph, a bullet or a code block of a reply copies just that piece, which flashes; a code block also has a Copy chip at its corner (under the mouse, or after a tap). Say "computer, copy the last reply" or "copy that". The phone's own word selection in a reply is now a second long press on the same piece. Where the browser refuses the clipboard, the text is left selected.
- **web** Edit what you sent, in any chat: Edit on your message puts its words back in the box; Send corrects the bubble, marked "edited", and sends the new words on ("Correction: ..."; to the crew "Correction to my message of 14:05: ..."). Cancel or Escape gives the box back with your draft. In a room the message's own entry is corrected, so every device shows it; in an engineer's or the computer's chat the change is this device's. A message still waiting for the seat opens as the waiting order instead. Say "computer, edit my last message".
