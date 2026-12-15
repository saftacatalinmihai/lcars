## 8. Chats with the computer {#chat}

To ask a question about your journal, tap **Chats**{ui} (or press **A**), then **+**, and type it in **Message the computer**.

The computer is the chat that answers questions about your journal. It is Claude, run on your server, and it reads the journal to answer. It needs Claude on the server; without it, **W** says so.

### Ask a question

1. Tap **Chats**{ui}, then **+** for a new chat, or tap an old one in the list.
2. Type in the box at the bottom, and send.
3. The answer is written as it comes. An entry it names, such as `#123`, is a link: a tap opens it.

Or say "computer, ask what did I write about the garage", and the answer is spoken.

### The Chats list

The list is in sections. Each shows only when it has something in it:

- **Open questions**{ui}: what Number One and the crew ask of you (see [The crew](#crew)).
- **Computer**{ui}: your chats with the computer.
- **Crew**{ui}: Number One and each engineer, if your server runs the crew.
- **Aboard**{ui}: the people you talked to on the deck, and the deck's architect.
- **Reports**{ui}: each crew role's latest report, and your chat about it. A new one is marked **NEW**{ui}.
- **Courses**{ui}: the navigator of each course.
- **Archived**{ui}: chats you put away. It starts folded.

Tap a section's heading to fold it, and again to open it; each device remembers. A folded heading keeps its count, and shows a dot when something under it is unread, moving dots when someone there is at work, and **ANSWER**{ui} when a question waits. A search shows its results whatever is folded. Or say "computer, fold the crew section", "unfold the crew section" or "fold all sections".

**search the chats**{ui}, at the top, finds a chat by its words. Under it, four buttons open what is not a conversation: **Crew**{ui} and **Rooms**{ui} (with the crew on), **Routines**{ui} and **Notes**{ui}, the crew notes; a number beside one is how many wait there. **Open questions**{ui} stays a row at the top of the list while one waits for you. The line under **Chats** says how many wait and, with the crew on, who has the seat ("working: " and their name, "deploying", or "seat unknown" when it cannot be read); it is empty when nothing waits or runs; "computer, next unread" goes to a question waiting for you first, then to the first unread row.

![The Chats list on a phone: Open questions with one waiting; Computer; Crew, with Queue & shipped, Rooms, Number One marked ANSWER, an engineer working and another waiting for the seat.](img/chats.webp "The Chats list, with the crew on. ANSWER means a question waits for you.")

### In a chat

- **⋯** at the top: **New chat**, **Read it out** (the last answer, aloud), and **Archive**{ui}.
- While an answer is written, the line at its foot says what it is doing now (the command it runs, "Writing", "Thinking") and for how long. Above the answer, each step it took is a row: a green square once done, red if it failed, amber while it runs, with its time. Once answered, the steps fold to one line ("Ran 2 commands, read a file"); tap it to see them, or say "computer, show the steps" ("fold the steps" folds them). Under the answer: how long it worked, the model, the cost, and when it ended.
- In an engineer's chat, your messages waiting for the seat sit above the box, under **Waiting for the seat**{ui} with how many and your place in line. **Take back**{ui} takes one out of line before it is delivered and puts its words back in the box; the toast's **Undo**{ui} puts it back in line. Or say "computer, take back my message" for the newest. While the engineer has the seat it is already being delivered, and the row says so.
- While an engineer works through a plan, it is pinned above the box: **Plan**{ui}, how many of its steps are done, and the step under way. Tap it to see every step, the done ones ticked, and again to fold it; or say "computer, show the plan" or "computer, hide the plan".
- Scrolled up while more arrives, **Latest**{ui} at the foot of the chat says how many messages came; tap it, or say "computer, jump to the latest", to go there.
- The model chip chooses which Claude answers the next message: Sonnet, Haiku, Opus or Fable.
- The same chip sets how hard it thinks before it answers: under **Reasoning**{ui}, low, medium, high, x high or max (or default, the model's own). The chip shows a level once one is set, as in "Fable high". Say "computer, reasoning high" to set it, or "computer, which reasoning level" to hear it. For an engineer the level counts from when their turn ends. For Number One, model and level change in its running session, and a new model reads its whole conversation again once.
- **+** beside the box adds files to your message. You can also paste one into the box, or drop it on the thread.
- To quote part of an answer, select it and press **>**. On a phone, swipe a paragraph to the right.
- To correct a message you sent, tap it (at a desk, move the mouse over it) and choose **Edit**{ui}, or say "computer, edit my last message". Its words are back in the box, under **Editing**{ui}; **Send** corrects the message where it stands, marked **edited**{ui}, and sends the new words on as a correction, since the first may have been read. **Cancel**{ui}, **Escape** or "computer, cancel the edit" gives the box back with what you were typing. In a room the correction shows on all your devices; in a chat, on this one. A message still waiting for the seat in a room has not been read: **Edit** opens the waiting order itself, and no correction is sent. In an engineer's chat, take it back instead.
- To copy a message, tap it (at a desk, move the mouse over it) and choose **Copy**{ui}: it is copied as plain text. Or say "computer, copy the last reply", or "computer, copy that". On a phone, hold a paragraph or a code block of a reply for half a second and let go: it flashes, and only that piece is copied. Hold the same piece again to select some of its words the phone's way. At a desk a code block shows **Copy**{ui} at its corner; on a phone, after a tap on it. If the browser refuses, the text is left selected for you to copy.
- When Number One stops to ask you something in its conversation (a choice to make, or a command to allow), the question shows above the box with a button for each choice, one question at a time. A choice answers at once. For your own words tap **Other…**{ui} (an open question's **Answer…**{ui}): the message box becomes the answer's, "Your answer for Number One", and its **Answer**{ui} sends it; what you had typed waits and comes back after. Choices that may be picked together have a box each, ticked when pressed, and **Done**{ui} sends them with any words in the box. **Escape** gives the box back as it was. Allow once, Allow for this session and Deny answer a command; a standing "always allow" is given only at its terminal. Say "computer, answer a new branch" (or "answer 2") for a choice, and "computer, send the answer" for **Answer**{ui} or **Done**{ui}. An answer that does not get through says why, with **Retry**{ui}. An engineer's question shows their screen, with a button per numbered answer and ↑ ↓ Enter Esc.
- A swipe on a chat in the list marks it read or unread; **Archive**{ui} puts it away. It comes back with **Bring back**{ui}.

### Recipes

A recipe is an order you save and run again: "decisions", "open loops", "what I owe people". It is an entry of kind `recipe`: its title is its name, its text is the prompt.

1. In a chat with the computer, type **/** at the start of the box. Your recipes are listed.
2. Keep typing to narrow the list. Tap one, or press Enter on it (↑ ↓ move; Tab fills the name in, so you can add words; Esc shuts the list).
3. The answer is headed with the recipe's name. **ran:** under it opens to the prompt and every entry that was sent.

A recipe runs on the entry that is open, unless it says otherwise. To choose, add it after the name: "/decisions this week", "/decisions on the selection", "/decisions on the view", "/decisions #123". Other words are added to the order: "/decisions about the garage".

- **Run again**{ui} under a result, or "run it again" in the box, runs it again with the prompt it kept.
- In Select mode, **Recipe**{ui} runs one on the picked entries.
- Say "computer, run decisions on this week", "computer, run it again", or "computer, list the recipes". With entries picked, "computer, run a recipe on the picks" lists the recipes to run one on them.
- **Starter recipes**{ui}, at the foot of the list, offers eight to start from. Nothing is made until you tap one, and each is then a plain entry of yours to edit. Say "computer, starter recipes" to open it.

Under the prompt, a recipe can have these lines:

```
scope:: entry        entry, selection, view or week
crew:: computer      who answers: computer, counselor...
shape:: text         text, table or outline
writes:: no          no, or append
```

A run is one question to the model. It reads only what it is sent, and it cannot change the journal. A week or a list sends at most 40 entries, about 28 KB in all, and the result says how many were left out.

A recipe with `writes:: append` puts **Add to #id** under its result. Only that tap adds the answer to the entry, as a quoted block. If the entry changed in between, it says so, and **Retry**{ui} reads it again.

The text of a Secret entry is never sent, even when unlocked. The result says "2 secret entries skipped".

### Change the console itself

The architect, the chat that changes the 3D deck, changes this console too. Say "computer, architect make the header blue" (or open the architect from the palette and type it), and the change appears while it answers. It is kept, and comes back at every load.

- A change of style (colours, sizes) appears at once. A change of the console's code waits: its code is shown in the answer, and it runs only when you tap **Apply** under it (or say "computer, apply the patch").
- Under the answer, **Undo** switches it off, and **On again** brings it back.
- In the architect's **⋯**, "The console's patches" lists every change it made, each with its switch. Say "computer, console patches" to open it.
- Something went wrong? Open the console with `?nopatch` at the end of its address: it loads with none of them.

### Talk instead of typing

Tap **Voice**{ui} at the top of a chat. Replies are then spoken as they come, and two ways to talk appear under the box:

- **Hold to talk**{ui}: hold it (or Space, at a desk) and speak; let go and it is sent.
- **A conversation**: say "computer, start conversation". The microphone stays open; each thing you say is sent when you stop, and the reply is spoken. "End conversation" stops it.

Config sets what the voice says (everything, or only the answers) and when it turns itself off (after five minutes by default).

### The receptionist: a call with the computer {#frontdoor}

The receptionist is a spoken call with the computer, in real time (it was called the front door before): you talk, it answers aloud, and you can cut in while it speaks. It reads your journal and the crew's status for you: "what did I write about the boiler last week?", "read me the first one", "what is the crew doing?". It can also write for you: "make a task to renew the parking permit", "mark it done", "add a line: the parts are ordered". And it passes your messages on to Number One, or to any engineer by name. It knows today's date and time in your time zone, and the kinds you write, so "what did I write yesterday?" and "add a task" need no more from you; a kind your journal does not have, it asks about rather than making one.

1. Tap **Receptionist**{ui} at the top of the chats, press **Z**, or say "computer, call the receptionist" ("open the front door" still works). A bar opens at the foot of the screen, and your browser asks for the microphone the first time.
2. When the bar says **listening**{ui}, speak. It says **speaking**{ui} while the computer answers, and shows the minutes and what the model has cost so far.
3. Say "goodbye" or "hang up", or tap **End call**{ui}. After the call the bar says which models answered and what the call cost; **Call again**{ui} opens another, **Close**{ui} puts the bar away.

Each write shows on the bar as it happens: "writing…", then the entry's number with an **Undo**{ui} button, and a toast with **Undo**{ui} too. A new entry appears in your list at once. Say "undo that" in the call, or tap **Undo**{ui}, to take the last write back: a new entry is deleted, a change gets its old title, text, done or date back. After the call the list stays on the bar until you tap **Close**{ui}; "computer, receptionist undo" takes back its last write from the console.

The computer writes only after you have spoken. If it has just read an entry to you, it must ask before writing ("mark it done?") and wait for your answer: so a line inside an entry can never make it write by itself. It never deletes an entry, never writes a Secret one, and never writes settings or the crew's own entries.

**The entry on your screen.** Ask it to open an entry, by what it is about, and it opens in the console in front of you: "open my log about the garden shed". If two or three match, it names them and asks which one. Then say what to put in it, and it appears in the entry as you watch: "add a line that the varnish needs a second coat" puts a new line at the end of the text; "tick off the invoice task and set it due on Friday" marks the task done and gives it a due date. Its title, kind, tags, start, end and number can be set the same way. "What's open?" or "is it done?" is answered from the screen.

What it puts in is not saved yet. A strip over the text says **Receptionist's changes**{ui}, not saved, and lists them. The computer reads the changes back and asks "Save it?": your "yes" saves them, or tap **Save**{ui} on the strip. "No" or "undo that" takes the last change back, as **Undo**{ui} on the strip does, and "undo that" after a save puts the entry back as it was. Nothing saves by itself while the strip is up, not even after a pause. If you leave the entry (another entry, Read, Close) or the call ends, the changes are kept on this device and not saved: the toast's **Restore**{ui} brings them back to the strip. Start typing in the entry yourself and the changes become yours: the strip goes and the entry saves itself as you type, as always. From the console, "computer, save the receptionist's changes" and "computer, drop the receptionist's changes" do the same as the strip's buttons. It never opens a second entry while changes wait: it asks you to save or drop them first.

**Everything else the console does.** Any spoken order of the console works in a call, said your own way: "show me the queue", "switch to the Nord theme", "what time is it?", "go to the next entry". The computer finds the order it means and runs it; the console's read-out shows the order's own phrase, so you learn it as you go. Say "computer" first and it runs exactly what you said, as the console's microphone would. An order that only looks or moves runs at once; one that changes the open entry is held unsaved on the strip, like its other changes. One that writes, deletes or spends (save, delete the entry, mark all read, start recording) waits for your "yes": the computer says what it will do and asks. The crew's work and what speaks for you (answering a question, a chat's send, the code view's Ask and Change, the queue, the architect, read aloud) it never runs itself: the order appears on the bar, which opens, with **Run**{ui} for your tap and **Drop**{ui}; "computer, run the receptionist's order" and "computer, drop the receptionist's order" do the same. An order that would answer aloud (the time, a model's name) is said by the computer in the call; the console's own voice stays silent while a call is open. While a Secret entry is open, only orders that look and move run.

**Routines by voice.** Ask for a routine in your own words: "every morning at half past seven, check the Workshop Nine channel for new videos about dovetails and remind me", "on the first of December at six, read the price on this page and tell me". The computer writes its lines and opens the routine's sheet filled in, in front of you (in the deck, the console sheet comes up with it), marked "drafted by the receptionist"; then it reads it back: when it runs and the next time in your time, what it checks, when it tells you and whether that uses the model, and what it does. What the sheet would refuse it says, fixes and drafts again. A reminder in one of your own lists goes only to a list you already have; it asks about any other. Nothing is saved by the draft: the computer asks "Save it?", and only your spoken "yes" after the read-back saves it, or your tap on **Approve and save**{ui}; change a field first if you like. It says the routine is saved only once the sheet has saved it, and is told when you tap **Approve and save**{ui} or **Cancel**{ui} yourself. While a Secret entry is open, or Secret entries are unlocked, it drafts no routine.

**Out of the way.** While it opens or edits an entry, the bar folds itself into a small chip in the bottom-right corner, so the entry has the screen: the chip shows whether it is listening and what it is doing, and its ✕ ends the call. Tap the chip to open the bar again, and the arrow at the bar's top right to fold it. Say "computer, minimise the receptionist" or "show the receptionist" (in a call too). Your choice is kept on this device. The bar opens by itself when it needs your tap: a message to send, an order to **Run**{ui}, or **Call again**{ui} after a call broke off. At a desk the chip is one line, over the text's lower corner, clear of the editor's media bar. On a phone, until you choose, the chip shows whenever an entry is open in the editor.

**Typing instead of talking.** The bar has a field, **Type to the receptionist**{ui}, and **Send**{ui}: what you type is your own line, answered as if you had said it (aloud, in a call), and a typed "yes" after it reads something back counts as your yes, exactly as a spoken one. With no call up, the field starts the call and sends your line once it connects; "computer, type to the receptionist" opens the bar with the field ready. After you type, its answers show on the bar's line too, and go when the call ends: nothing of what was said is kept. **Mute**{ui} stops it hearing you while the call goes on (the button stays lit, and the bar and the chip say "muted"; type to it meanwhile); tap **Mute**{ui} again, or start a new call, to give it your voice back. Say "computer, mute the receptionist" or "unmute the receptionist".

**How to use the console.** Ask it: "how do I make an entry Secret?", "where is the planner?", "what do I say to add a task?", in English or Romanian. It looks in this manual (the bar says "looking in the manual for …", then "found in the manual" and the sections it found, each in quotes) and answers from it in a sentence or two, the spoken order first when there is one. It never makes up a button or a step: if the manual has nothing on it, it says so and offers to pass your question to Number One. The manual is read from the server, so offline it says it cannot reach it.

**Messages to the crew.** Say "tell Number One to tidy up the reports page", or name an engineer: "ask La Forge how the export is going", "tell O'Brien to stop for today". With no name, or "tell the crew", it goes to Number One. The computer puts the message into words and shows it on the bar, word for word, with who it goes to and what they are doing ("To Lieutenant Commander La Forge, working on the export"), and **Send**{ui} and **Cancel**{ui}; then it reads it back, naming them, and asks "send it?". It goes only when you say yes (or "send it", "make it so") or tap **Send**{ui}. To change a word or who it is for, say so: it drafts it again and asks again. **Cancel**{ui} drops it, and nothing is sent. A name it does not know, or one that fits two engineers, it asks about, with the names on the crew list. A message to Number One arrives marked as coming from the receptionist, in the room you have open, or its main conversation; one to an engineer arrives in your own conversation with them, asking for a short answer. An engineer who is off duty gets it when they are next in the seat; one not started yet is not reached (start them from the chats). Mind that a message to an engineer at work on something for Number One changes that work.

The bar then says "sent · waiting for Number One" (or the engineer's name). When they answer, the bar shows the answer, and the computer tells you as soon as neither of you is speaking. An answer that comes after you hang up stays on the bar, marked "not said in the call"; **Open the room**{ui} shows the whole conversation. From the console, "computer, receptionist send the message" and "computer, receptionist cancel the message" do what the bar's buttons do.

The bar's list picks the model for the next call: Claude Haiku 5.5 is the default, with a backup if it fails. Say "computer, receptionist use Gemini Flash" to change it by voice. The choice is kept in the journal, so every device uses it. Beside it, **Voice**{ui} picks the voice it speaks with, from your ElevenLabs voices (Computer, the ship's own, until you pick one); say "computer, receptionist voice Nova" (a voice's name) to change it by voice. It is kept in the journal too. At the top of the bar, **Language**{ui} picks the language the receptionist speaks from the first word of the next call (English, or Română); say "computer, receptionist in Romanian" or "receptionist in English" to change it by voice. It is kept in the journal like the voice, and in a call it still switches when you speak the other language.

It answers in English or Romanian, whichever you speak, and switches with you mid-call.

While a call is open the console's own microphone is paused, a chat's conversation or hold to talk is ended, and nothing else is read aloud. On a phone, locking the screen or leaving the browser ends the call (the phone would cut its microphone anyway), and the bar says so; while it is open the screen stays awake. In the deck, a **Call the receptionist** pill is on the sheet of anyone you talk to, and "call the receptionist" works with the deck's voice orders too; while the call runs, a chip at the top of the screen says whether it is listening or speaking, and a tap on it hangs up. In a call from the deck the deck's own orders work too, said your way: "take me to Ten Forward", "deck twelve", "map view", "hold entry 1482"; where a phrase is both the deck's and the console's ("help", "close"), it is the deck's, as when the deck listens. Walking and looking run at once. Leaving the deck waits for your yes, since it ends the call, and the architect, reading a pad aloud and a log's dictation are yours: a **Run**{ui} on the bar. The computer knows which deck and room you are in and which sheet is up; with the console sheet shut it knows only that. When it opens an entry or a view of the console for you, the console sheet comes up showing it. Secret entries are never read into a call. The receptionist needs the server's ElevenLabs key and an agent made for it (`scripts/frontdoor.py`); without them, the bar says so.

### At a desk

From 600px wide, on a tablet and at a desk alike, the chats view shows the list beside the conversation; Esc gives the page back.

### Related

- [The crew](#crew)
- [Voice orders](#voice)
- [Trips and the map](#trips)
