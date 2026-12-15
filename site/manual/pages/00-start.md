## 0. Start here: what is the console? {#start}

The console is the web app this manual covers: your journal, read and written in a browser, on a phone or at a desk.

### The three words to know

- **Entry.** An entry is one thing written down in the journal, on a day, with a kind. A note, a task, a measurement and a trip are all entries.
- **Kind.** A kind is the entry's type, named in your own words. A new journal starts with one kind, `personal_log`, shown as **Personal log**: every new entry gets it until you choose another. To add another, type a name nobody has used in the kind picker: its last row is **new kind**{ui}.
- **Day.** Every entry belongs to the day it was written. The list is grouped by day, newest first.

For example: at 10:30 on Sunday you write "Dentist moved to Friday". That is one entry, of the kind Personal log, on Sunday. Filter the list to Personal log and it is there; filter to another kind and it is not.

![The console on a phone: the header with Today, Voice, Chats and More; the view's button, the search box and Filters; the list grouped by day; the New button at the bottom.](img/list.webp "The list on a phone. Each day has a bar with its count and a Read button.")

### Where things are

- **The header**, along the top: **LCARS**{ui} (a tap clears every filter and goes back to the top), the clock, the version, and buttons. On a phone it carries up to four buttons and **More**{ui} (⋯) for the rest. **More → Header buttons** chooses which four. On a phone **Select**{ui} is under **More**{ui} too. A phone on its side with little height (the iPhone Duo's outer display) puts the header down the left edge instead, with **New**{ui} at its foot.
- **The list**, under the search box: every entry, grouped by day. A tap on a row opens it. On a phone the search box shows how many entries the list holds ("66 of 85") until you type in it; a tablet and a desk show the count on a line of its own above the list.
- **New**{ui}, at the bottom right on a phone: a tap starts a new entry. Hold it for more ways to start one.
- **Filters**{ui}: the **Filters**{ui} button beside the search box opens them as a drawer on a phone. On a desk they are the column on the left.
- **The view's button**, left of the search box on a phone held upright: it names what the list shows (**List**{ui}). A tap opens the five views; see [Find and look back](#find).
- **Back**{ui}, on the iPhone Duo's outer display held upright: it stands in the phone's own black column on the right, in its lower part, so the console loses no room to it. It is there whenever there is a step to go back to inside the console (an entry, Help, a chat, the planner), and a tap goes back one step. With the phone opened and the console in one of two windows side by side, the same column stands along that window's outer edge, left or right. The console cannot see what the phone itself draws in that column (the clock, the wifi mark), which is why Back stays out of its upper part. While the list is showing and there is nothing to go back to, the same place holds **Chat**{ui}: a tap opens the chats, as **Chats**{ui} in the header does, and Back takes its place to bring you back to the list. **New**{ui} is where it is on any phone, at the list's foot. Anywhere else, say "back" (or "go back"), "chats" (or press **A**) and "new entry".

On a desk the three parts sit side by side: filters, the list, and the open entry.

In between, on a tablet, the iPhone Duo opened, or a desk window narrower than a desk's (under 1100 pixels), the console is two panes: the list runs the full width until you open an entry, then the entry stands beside the list. ✕ closes it and gives the full list back, as **Escape** and Back do. The filters are the phone's drawer, and **New**{ui} is at the list's foot.

Held upright (taller than wide), the open entry has the page: the list folds to a narrow strip down the left edge with "Entries" written on it. Tap the strip to bring the list back and pick another entry; picking one folds the list again. **New**{ui} stays at the lower right, at the end of the entry's bar. Turn the device on its side and the list and the entry stand side by side. Either way up, the « button above the list, the **2** key, or "computer, hide the list" and "show the list" fold and unfold it, until the next turn.

On a folding phone half folded, the console can follow the fold, but only once Safari is told where the fold is. On the iPhone Duo, turn on **Device Posture API** and **Viewport Segments API** in Settings > Apps > Safari > Advanced > Feature Flags, then reload the console. Held like a book, the fold is the line between the panes: the list on the left page, the entry on the right, and a sheet opens on the right page. Stood like a laptop, you read on the upper half and tap on the lower: the list's rows and the entry's text above the fold, and the header, the search, **New**{ui}, the entry's buttons and the sheets below it. With the flags off, or opened flat, the console is the two panes above.

The deck follows the fold with the same two flags: stood like a laptop, the ship's view is on the upper half and its buttons, the PADD, the talk sheet and the console on the lower; held like a book, the view is on the left page and the rest on the right.

![The console at a desk: the filters column on the left, the list in the middle, an entry open in the editor on the right.](img/desk.webp "At a desk. 1 and 2 fold the first two columns away.")

### A button, a key or your voice

Most things in the console can be done any of these ways:

1. **A button or a tap**, as described in each section.
2. **A key**, at a desk. Press **?** for the keyboard help: every key, searchable; Enter runs the one you pick.
3. **Your voice.** Press **Voice**{ui} (or **m**) and say "computer, …" with an order. Say "computer, help" for every phrase.

When you cannot find something, press **p** (or say "computer, command palette"). The command palette lists every filter and action by name. Type a few letters and press Enter.

This manual is in the console too: **The manual**{ui} at the foot of the help opens it in a tab of its own, and so does "computer, open the manual". On your server it is also at `/manual`: the server's address with `/manual` after it.

### What is not here

- **The deck** is the 3D ship, walked in the browser. **Deck**{ui} in the header (or **D**) opens it. It has its own controls, and this manual does not cover them, but for one: its bridge keeps the clock, at night watch (the lights low) from 23:00 to 07:00 in the server's zone (`LCARS_TZ`), and its own `U` key (the deck's, not the console's), or "night watch" and "day watch", change it until the next watch; "watch by hand" stops the clock, "watch by the clock" starts it again.
- **Setting up the server** is in the project's README on GitHub: [github.com/saftacatalinmihai/lcars](https://github.com/saftacatalinmihai/lcars).
- **A feature that is off.** Some features need something on the server, such as a key or a program. When one is off, its door says so. Press **W** for the list (see [When something goes wrong](#trouble)).

### Finding this manual again

This manual is a report in your journal. Open **Reports**{ui} (in the filters, or say "computer, reports"), and pick "The console: a user manual". In the reader, **Open as a page**{ui} shows it in a tab of its own.

### Related

- [Write an entry](#write)
- [Find and look back](#find)
- [Every key](#keys)
- [Every spoken phrase](#phrases)
