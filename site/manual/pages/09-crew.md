## 9. The crew {#crew}

The crew are Claude engineers who work on the app itself, under Number One, run from the console. You talk to them in the console's chats, in rooms, and in crew notes written in your entries.

The crew need setting up on the server. Until then, the **Crew**{ui} section of the Chats list says the crew needs the engineer key on this device, with **Give the key**{ui} (or say "computer, give the engineer key").

### Who is who

- **Number One**{ui} is your first officer. It gives the engineers their orders and reviews their work, so most of the time you talk to Number One and it does the rest.
- **An engineer** is one Claude Code session that changes the app, on a branch of its own. Each has a name and a conversation.
- **The seat**: one engineer works at a time. A message to an engineer who is not in the seat waits, marked **queued**, with their place in line, and is delivered when their turn comes. Everything waiting for them (your messages, Number One's orders, the ship's notes) shows at the end of their conversation, each marked queued with **Open**{ui}, where you can change it before it goes. Say "computer, open the waiting order" (or "open waiting order 2").
- **Crew roles**, such as the yeoman, run on a schedule and write reports. Their reports are in the **Reports**{ui} section of the Chats list, where you can talk each one over.

- **The weekly review** is the crew role that lays out your week every Sunday at 21:00, your time: an entry titled "Week of" its Monday "to" its Sunday. It lists what you did, what is open, your numbers against the week before, top topics and people, echoes and what stalled, and leaves **Wins:**, **Distractions:** and **Lessons:** blank.

What the crew write in the journal is hidden from your list until you show it (**H**).

### Give an order

- **To Number One**: open **Number One**{ui} in the Chats list and write. This is the usual way.
- **To an engineer**: open their conversation and write.
- **A new engineer**: tap **+**, at the top of the Chats list, then **Engineer…**{ui}, give a name and tap **Start**{ui} (or say "computer, new engineer Ana"); the Crew view's **+** does the same. Without the engineer key, **+** starts a chat with the computer at once. **Dismiss**{ui}, on their card in the Crew view, stops them and takes them off the list, with everything kept; **Bring back**{ui}, on a dismissed one's row or card, returns them.

The percentage at the top of a conversation is how full its context is (on a phone it shows there only once past the point below; the Crew card always has it). For an engineer it is a share of the point where they should hand over: past 100% it turns amber, and a tap refreshes their context (a handover, then a fresh conversation). For Number One it is a share of the point where its session is compressed, with the compressions so far and the hours since its fresh start. After two compressions, or a day, it turns amber and says handover due: only you decide when, by tapping it or saying "refresh Number One".

A row shows how full their context is only once it is past that point ("125% full", or "handover due"). A badge on each row says where they stand. Three dots: they are working. **#1 SEAT**{ui}, **#2 SEAT**{ui}: their place in line for the seat. **ANSWER**{ui}: a question of theirs waits for you.

### Rooms

**Rooms**{ui} is a section of the Chats list, under Crew. A project room holds one piece of work: your order, Number One's orders to the engineers, their reports, and the deploys. The section's heading counts the rooms with something new. Each crew member's own room ("Number One's room") is in the **Crew rooms**{ui} fold below; closed and archived rooms have folds of their own.

- **+**, at the top of the Chats list, then **Room…**{ui}: give it a heading and tap **Open it**{ui}. The room opens; what you write first goes to Number One.
- What you write in a room goes to Number One. The **To** chip beside **Send**{ui} picks an engineer instead.
- **⋯** in a room has **Rename…**{ui}, **Close the room**{ui} (or **Reopen**{ui}) and **Archive**{ui}. Archive is yours alone: nothing changes for the crew.
- Each message links to its place in the full conversation.

![A project room on a phone: the captain's order, Number One's order to an engineer, the engineer's report, and the ship's deploy line; the message box with + , To No.1 and Send at the bottom.](img/room.webp "A project room, from the order to the deploy.")

### Answer what the crew ask

**Open questions**{ui} (at the top of the Chats list, or **!**) holds what Number One and the crew ask of you. Each question has its context, its choices and the recommended one.

1. Tap a choice for each question, or **Skip**{ui}. Add **a note (optional)**{ui} if you want.
2. Tap **Send**{ui}, once every question has an answer. Your answers are written at the top of the question's entry and it is closed.
3. The card counts down ten seconds. **Undo**{ui} opens the question again; say "computer, undo the answer" for the same. **Send now**{ui} sends it at once; say "computer, send the answer now".
4. Then Number One is told at once. The card says **Delivered to Number One**{ui}, or **In Number One's inbox**{ui} if they are in the middle of a turn: it reaches them when the turn ends.

**Later**{ui} puts a question away for an hour, three hours, until tomorrow at 9:00, or until any date and time you pick in its field and confirm with **Snooze**{ui}. The snooze is kept on the question itself, so your phone, the console and the deck all hide it until then; it comes back early if the question is written to. Say "computer, snooze this question until next Monday" (a day with no time is 9:00), "... for two weeks" or "... until 15 January at 10". A time already past is refused, and so are words that are not a date.

![Open questions on a phone: a card from Number One with two questions, the choices A, B and C with A recommended, Yes and No with No recommended, Skip, a note box, and Later and Send.](img/questions.webp "Open questions. The recommended choice is marked.")

### Write a crew note in an entry

In any entry of yours, start a line with `@no1`, an engineer's name, or a crew role that takes notes, such as `@yeoman`, then the order:

`@yeoman log a gym session from 18:00 to 19:00`

The one you named answers beside that line, and you can reply there. **Notes**{ui}, a button at the top of the Chats list, has every thread. A role changes your entries only when the note asks it to; "computer, undo the crew's changes" takes its newest changes back.

### Answer the weekly review

Say "computer, show the weekly review" (or "last week's review"), or find it under **Reports**{ui} in the Chats list. **Previous review**{ui} and **Next review**{ui}, under its title, walk from week to week; say "previous review" or "next review" for the same.

- **Type your answers**: edit the entry and write after **Wins:**, **Distractions:** and **Lessons:**.
- **Talk it over**: add a line to the entry, `@review the gym, three days running`, and the review answers beside it. It reads, and it does not change the review entry.

### Give a standing instruction

An order to a crew role that lasts: it holds for every report and every note they answer, until you change it.

- **Say it**: "computer, tell the counselor to stop mentioning the weather", or "tell the crew to keep it short" for all of them. The line is added and read back. It works typed to the computer too.
- **See them**: open the role in the **Reports**{ui} section of the Chats list. **Standing instructions**{ui} is at the top of their conversation, one row with the count: tap it for the lines. Say "computer, show the counselor's instructions" to open the entry.
- **Change them**: **Edit**{ui} opens the entry in the editor: one instruction a line, and a line you delete is gone.

An instruction changes how a role works, never what it may do. An order written inside any other entry is not an instruction, and the crew cannot write one. The engineers and Number One do not read them.

### See Number One's researchers

Number One sometimes sends researchers: short-lived helpers that each look into one part of a question and write their notes, then report back to it. Where it sends them, its conversation shows a **Researchers**{ui} card, marked running or done, with one row per researcher: what it was asked, how it stands, how long it has taken, its model and the file it wrote.

- Tap a row to read that researcher's work. While it runs, its messages keep arriving. It is read-only: nothing you do here starts, stops or steers it.
- **The current conversation**{ui}, in **⋯**, goes back to Number One.
- Say "show the researchers" to go to the newest card.

### See who works on what: the Crew view

**Crew**{ui}, a button at the top of the Chats list (or **Q**, or "computer, show the crew"), opens the Crew view. **Crew card ›**{ui}, in an engineer's **⋯**, opens it at theirs.

- First the line: **Queued**{ui}, who waits for the seat with which order, and **Jobs**{ui}, the heavy runs on the cores. When either is empty it is one line ("nobody waiting for the seat", "no job running or waiting").
- A card per engineer, Number One first: what they are on, their estimate's bar while they work, their branch and what waits to deploy, how full their context is, and whether they are pinned. The one with the seat says so. Tap the name for their conversation.
- Each card has the engineer's buttons: **Deploy**{ui}, **Refresh**{ui} (a handover, then a fresh conversation), **Pin**{ui} or **Unpin**{ui}, **Code**{ui}, **Their page**{ui} when their branch has one, and **Dismiss**{ui}. The dismissed are folded at the foot, each with **Bring back**{ui} and **Code**{ui}.
- Under the cards: every deploy, newest first, with its version. Questions waiting for you are in the Chats list, not here.
- Taking someone out of the line, or cancelling a job, asks first in a sheet: **Remove**{ui} or **Cancel the job**{ui}, or **Keep**{ui}. "Computer, confirm the removal" is Remove's yes; a job is only cancelled by the tap.

### Read the code as they write it

**Code**{ui}, in an engineer's thread (on a phone, in its **⋯**), or **I**, shows what that engineer has changed against main, with what they have not committed yet. It follows them while you read: a file they touch moves to the top of **Changes**{ui}. Nothing here can change the code. Direction goes through the chat, as any order does.

- Tap a file for its diff, then **Whole file**{ui} for all of it, in colour. **File**{ui} lists every file of their worktree.
- Tap a line to pick it, tap another for a range, and use **−** and **+** to take a line off or add one.
- **Ask about this**{ui} sends the lines with your question, and they answer without changing anything. **Change this**{ui} sends the lines as an order.
- **Suggest**{ui} (or **S**) puts up to 12 picked lines in a box: write them as they should read and send. The engineer applies it by the usual rules; nothing is written from the console. When an engineer suggests a change, their answer shows the lines with **Approve**{ui} and **Not this**{ui}: Approve tells them to apply it, Not this asks you why in the message box.
- While you work with an engineer here, each Ask, Change, Suggest or Approve keeps the seat with them for 10 minutes, up to an hour, so the conversation is not broken up by the line. The Crew view shows the hold, on their card, and when it ends, and **End hold**{ui} (or "end the pair hold") lets the seat go.
- **Commits**{ui} lists their commits, newest first. Tap one for its files, then a file for what that commit did to it.
- **Tour**{ui} shows the tour of their latest report: the files in reading order, a sentence on each. Tap a stop for its lines, then **Next stop**{ui}. A report with no tour says "No tour yet", and **Ask for a tour**{ui} asks for one in their chat.
- **Follow**{ui} (or **F**) goes to each edit as it lands. The change is marked "Just landed" until the next one. Your own tap, scroll or key pauses it, so nothing moves while you read: the button then says how many are new, and a tap on it goes to the latest.
- When Number One is reviewing their work, a line under the tabs says which commit, how far the branch has moved on, and the verdict once it lands. **Read that**{ui} (or **R**) shows the branch as Number One read it; **Back to the latest**{ui} returns.
- A `path:line` in an engineer's answer is a link: tap it for the file at that line, and Back to return to the chat. In a room it works the same way, and Back returns to the room. On the deck it leaves for the console, and the browser's Back returns to the deck.
- Say "show the code", "go to line 120", "next file", "ask about this", "change this", "suggest a change", "approve the suggestion", "turn down the suggestion", "show the commits", "show the tour", "next stop", "ask for a tour", "follow along", "stop following", "show the review" or "back to the latest".

Secrets files, databases, keys and anything gitignored are never shown.

### Keep an engineer on duty

An idle engineer goes off duty, and the Claude app lists a session only while it runs. Pin one to talk to them there.

1. On their card in the Crew view, **Pin**{ui} (or "computer, pin this engineer" in their conversation). It says the name the app lists them by.
2. Their row and card show the pin. Pick that name in the app's Code tab.
3. **Unpin**{ui}, on the card, ends it. "Computer, who is pinned" lists them.

A pin costs one running process, 200-400 MB. Stop or Dismiss ends it. They work outside the seat: only their heavy jobs queue.

### Deploy an engineer's work

Deploying puts an engineer's work into the app you are using.

1. On the engineer's card in the Crew view, tap **Deploy**{ui} (or say "computer, deploy Reyes", or "deploy this" in their conversation). Usually Number One deploys the work once it has reviewed it; this is for when you want to do it yourself.
2. The console asks "Deploy Chief Reyes's work?" (with the engineer's name) and names the branch, its commits and the last one. The work is tested and put into the live app, and the server rebuilt if needed.
3. Tap **Deploy**{ui}. **The deploy changes the running app, for every device, as soon as it finishes.** Their conversation shows its progress and how it ended.

If something is wrong afterwards, **Roll back**{ui}, at the head of the Crew view's deploys (or "computer, roll back the deploy", from anywhere), reverts the last deploy. It asks "Roll back the last deploy?" first, and names the version it undoes and whose it was.

### Routines: a check on a clock

A routine is a check the crew runs for you on a schedule, with no one in the seat and no model unless you ask for one: every morning, read a feed and remind you of anything new; on 1 December at 18:00, read a price on a page and tell you. Open **Routines**{ui} from the Chats list (there from the start: with none yet, its tap is a new one), the palette, or say "computer, show the routines".

A routine only spends model tokens if you ask it to judge: in **When it tells you**, the free words come first (an item is kept when it names one of them), then you may ask the model whether an item is about what you describe. The model sees only what the words kept, answers yes or no with a short note (`{note}` puts it in a reminder), and every routine's model use together stops at $0.50 a day: past it, items wait for the next day. The sheet shows what has been spent today.

1. Tap **New routine**{ui}. Say when it runs, what it reads (a feed, a web page, a JSON value, your journal, or one of the reviewed scripts; for a YouTube channel's new videos, its handle will do: `youtube:@workshopnine` in the address), when it tells you (anything new, when it changes, a value under or over a number), and what it does: remind you in a crew list or one of your own, add a block to an entry of yours, make a new entry of yours, message Number One, or only report.
2. Read it back. Under the fields the sheet says it all in words: the next three runs in your time, what it checks, what it may write, its caps, and **no model** unless you asked the model whether a new item is about something (the free word list comes first, and misses an item that says it in other words).
3. Tap **Approve and save**{ui}. Nothing is saved before that, and a routine changed anywhere but the sheet does not run until you open it and approve it again.

Each routine's row shows when it runs next and what its last run found. **Pause**{ui} stops it, **Resume**{ui} starts it again, and **Run now**{ui} runs it at the crew's next tick, within five minutes. A tap on the row shows its history: each run that did something, opening in the reader, with **Undo**{ui} on what it wrote: the reminders and entries it made, the blocks it added, the fields it changed (put back only if you have not changed them since). Three failures in a row pause it and leave you a task saying why, with the crew's guess at the cause and the fix (a guess in words: nothing is changed for you).

A routine that writes to your own entries says so on the sheet, by number and title: "writes to your entry #4100 “Workshop log”", and lists every entry it may write. It writes only with a login of its own that never sees a Secret entry, never replaces your text, never moves an entry to another kind and never deletes. In the lines, `do:: append #4100, text: "..."` adds a quoted block, `do:: make kind: note, title: "..."` makes an entry, `do:: change #4100, done: yes` (or `change latest(kind: reading, open: yes), end: now`) sets a title, a date, a value, done or tags, and `do:: remind list: his:errands, title: "..."` reminds you in your own list.

A check no built-in reader can do is a script, written once by an engineer and reviewed like any code; the sheet offers only those. When Number One or a chat drafts a routine for you, it comes as a card: **Review**{ui} opens the sheet filled. In a call, the receptionist opens the sheet filled from your words and reads it back; your spoken "yes" or your tap saves it (see [the receptionist](#frontdoor)). A draft that needs a script nobody has written yet says so, and **Send to Number One**{ui} asks for one.

Say "computer, new routine", "pause the routine {…}", "resume the routine {…}", "run the routine {…} now", "pause all routines", or "what did the routine {…} find".

### Related

- [Chats with the computer](#chat)
- [Pictures, recordings and reports](#media)
- [Offline, updates and settings](#settings)
