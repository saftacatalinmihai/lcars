## 1. Write an entry {#write}

To write something down, tap **New**{ui} (or press **n**), type, and leave: the console saves as you go.

### Write a new entry

1. Tap **New**{ui}. On a phone it is at the bottom right; at a desk, in the header.
2. Type a title in the top field, if you want one. An entry needs no title.
3. Tap the kind chip under the title (it says **Personal log** at first) to choose the kind. Type part of a name to narrow the list. A name nobody has used is the last row, **new kind**{ui}.
4. To tag the entry, tap **+ tag**{ui} under the kind chip (or press **+**, or say "computer, add a tag"). The list shows the tags you have used, with counts: first the ones you use with this entry's kind, then every other. Tap a tag to add it; the list stays open for the next. Type part of a tag to narrow the list. A word nobody has used yet is the row **new tag**{ui}. Tap **Done**{ui} when you have them all.
5. Each tag is a chip under the kind, in its own colour. Tap a tag's chip (it ends in ×) to take the tag off; the message at the bottom offers **Undo**{ui}.
6. Write in **content**{ui}.

An entry has one kind and any number of tags. Changing the kind keeps the tags. Spaces inside a tag become `_`, so `long run` is the tag `long_run`. You can still type tags straight into the kind list after a comma (`workout, running, outdoors`), if you prefer typing.

The entry saves 3 seconds after you stop typing, once it has words. The chip beside **content**{ui} says where it stands: **● Editing**{ui}, **Saving…**{ui}, **✓ Saved**{ui}, or **✕ Not saved, Retry**{ui}. Tap the chip, or press **Ctrl+S** (**⌘S** on a Mac), to save at once. Leaving the entry by any door (Back, Close, another row) saves it first.

![An entry open on a phone, being dictated into: the title, the kind chip Personal log, the Unclassified chip, the content, and Pause, Video and ⋯ at the bottom.](img/editor.webp "The editor on a phone, while dictating. The bar at the bottom shows what the microphone hears.")

### Other ways to start one

Hold **New**{ui} on a phone for its menu: **Dictate**{ui}, **Video dictation**{ui}, **Photo**{ui}, **Video**{ui}, **Voice memo**{ui}, **Task**{ui}, **File**{ui} and **From template**{ui}.

- **Quick capture**{ui} (press **q**, or say "computer, capture"): one line straight into the journal, no editor and no title. Pick the kind under it (the lit chip is the kind it will get; **+ kind**{ui} opens a box to type another) and press **Capture**{ui}. Under the kinds are your most used tags: tap one to light it, and it goes with the line. **+ tag**{ui} opens a box for any other tag; type it, or take one it suggests, and press Enter. Type `/log pages 42` to record a number instead.
- **From a template** (press **N**): an entry that starts from one of your saved shapes. A template is an entry of the template kind (`template` unless you changed it in Config). Say "computer, new from template expense" to open one by its name, and "computer, write a new template" for a blank one with the syntax filled in. See [Templates with inputs](#templates) below.
- **A task** (**Task**{ui} in New's menu, or "computer, new task"): an entry that starts as a `TODO` line. See [Tasks and the calendar](#tasks).

![Quick capture on a phone: one content box, the kind field, Cancel and Capture, and a chip for each kind.](img/capture.webp "Quick capture. The kind you pick is remembered for next time.")

### Templates with inputs {#templates}

A template is copied into a new entry. `{date}`, `{time}`, `{day}`, `{week}`, `{month}` and `{year}` become today's, and `{cursor}` marks where you start writing. The lines at its top can also ask you for values and set the new entry's fields:

```
kind:: expense
input:: amount number "Amount"
input:: paid choice(card|cash) "Paid by" = card
title:: Expense {=amount}
tags:: office, {=paid}
value:: {=amount}

{date}, paid by {=paid}.
\{=days(today, deadline)} days to the deadline.
```

- `input:: name type "label"` asks for a value when you use the template. The types are `number`, `text`, `date`, `time`, `choice(a|b|c)`, `choices(a|b|c)` (any number of them, see below) and `yes/no`. `= card` after the label is the default: `= now` starts a time at the current time and `= today` a date at today. Quotes on a one-word label are optional, and `choice(card, cash)` works too.
- A template with inputs opens a sheet with one field per input. A choice of up to eight, and a yes/no, is a row of buttons with the default lit: tap one, or move along the row with the arrow keys. A longer choice is a list. A value of the wrong shape turns red and says what it wants, "a number, like 12.5"; **Fill**{ui} then waits. **Cancel**{ui} or Esc leaves without making anything.
- A date input has the editor's date picker: **−1d**{ui} and **+1d**{ui}, **today**{ui}, **−1 week**{ui} and **+1 week**{ui}, and a slider you drag to move the day back and forth. Near the middle it moves a day at a time, and at the ends up to four weeks. Drag back to the lit tick in the middle for the day you started from. A time input has the editor's time picker: tap the hour or the minutes for a wheel, drag the slider for up to an hour either side, or tap **now**{ui}, **−15m**{ui}, **+15m**{ui}, **−1h**{ui} or **+1h**{ui}. You can still type a date or a time. With the sheet open, say "a day later", "a week earlier", "today", "15 minutes later", "an hour earlier" or "make it now", and "choose run" (or "pick run") to light that option.
- `kind::`, `title::`, `tags::`, `due::`, `start::`, `end::`, `value::` and `done::` set the new entry's fields, and are not copied into it. A time alone, such as `start:: {=when}` from a time input, is that time today, even when it is already past. Any other `name:: value` line is copied, as the new entry's own variable. `kind::` may be worked out from an input too: with `input:: k choice(walk|run|swim) "Kind" = walk` and `kind:: {=k}`, one template writes all three kinds. A result that is not one word of letters, digits and _ gives the usual kind, and is said. A setter whose `{=if(...)}` gives nothing, such as `end:: {=if(which == "end", when)}` when you chose start, sets nothing. A template cannot set the day or the level.
- When you fill a template, every `{=...}` becomes plain text, worked out once with your inputs (see [Variables](#write)). Write `\{=` for a value the new entry keeps live. In the template itself the markers are shown as written.
- The filled entry opens in the editor and is not saved until you save it. From a plain template it is a plain entry, so a value from a Secret entry is never filled into it.
- A Secret template makes a Secret entry: the **▮ Secret**{ui} chip is on from the start, its values may come from Secret entries, and saving seals it. The chip stays on for that draft, since its words came from a Secret template. With classified entries locked, the template is locked too: unlock them first.

**A template that uses another.** One template can be built on another and fill in some of its inputs, so one full template does the work of several short ones. Say a template called Walk or run asks three things:

```
input:: k choice(walk|ana_walk|bo_walk) "Kind" = walk
input:: which choice(start|end) "Start or end" = start
input:: when time "When" = now
kind:: {=k}
start:: {=if(which == "start", when)}
end:: {=if(which == "end", when)}
```

A second template, called Bo's walk, needs one line:

```
use:: [[Walk or run]], k: bo_walk, which: start
```

- Using Bo's walk opens Walk or run's sheet with only **When**, with its label and default. The sheet's line under the title names both templates. When every input is given (add `when: now`), there is no sheet: the draft opens in the editor at once, still not saved.
- Name the template by `[[title]]` or by `#id`. Give each value as `name: value`: one word as it is (`k: bo_walk`), text in quotes (`note: "after lunch"`), or a formula such as `{=...}` holds, without the braces. A word that is one of this template's own inputs passes that input on.
- An `input::` line with the name of one the other template asks gives it a new label and default, and can narrow a choice: `input:: k choice(ana_walk|bo_walk) "Who" = bo_walk` asks only those two.
- This template's own `title::`, `kind::` and other lines win over the other's. If it has text of its own, it writes its own text; with none, it writes the other's.
- The other template is read each time, so changing Walk or run changes every template built on it. A rename is not followed: fix the `use::` line, or give the template its old name in `aliases::`. After `use:: [[` the suggestions are templates only.
- A mistake opens a sheet that says what is wrong, with **Edit the template**{ui}: `not found: [[Walk or run]]`, `which: one of start, end`, `Walk or run has no input whch`, `which is given twice`, or `a cycle: Bo's walk → Walk or run → Bo's walk`. Templates can use others up to 8 deep. In the template's own reader the `use::` line is a chip, turned red with the same words when it cannot be read.
- If any template in the chain is Secret, the new entry is Secret. With classified entries locked, using it shows the unlock message and opens nothing.

A template can also be a button in any entry. Write it where the button should be:

```
{=use([[Walk or run]] as "Bo's walk starts", k: bo_walk, which: start)}
```

- The reader draws a button labelled **Bo's walk starts**. With no `as "..."`, the label is the template and the values: Walk or run: bo_walk, start.
- A tap opens the template's sheet with only the inputs not given. With every input given, the new entry opens in the editor at once, not saved. The values follow the `use::` rules, and a formula is worked out in this entry. A mistake is shown in red where the button would be, in the same words.
- Say "computer, press bo's walk starts" (or "tap ..."): the start of the label, or a word from it, is enough. The palette lists the entry's buttons under "press a button in this entry". Read aloud, it is "button: Bo's walk starts".
- A button may use a Secret template. With classified entries locked, it shows only your own words for it, marked locked, and a tap shows the unlock message. In a template's own reader the button is shown as written, like every formula there.

In a template's text, the same `{=use(...)}` writes the other template's text instead. When you fill the template, the other one is filled with the values given and its own defaults, and its text goes where the formula stood. Its `kind::`, `title::` and other lines set nothing, and an `as "..."` label is ignored. For example, the text `Morning: {=use([[Walk or run]], k: bo_walk, which: start)}` writes "Morning:" and then Walk or run's text, filled with bo_walk, start and **When**'s default, the current time. If an input has no value and no default, the formula stays as written and the message says so, like `use needs when`. To put a button in the new entry instead, write `\{=use(...)}`.

**A template that changes another entry.** A template can also change entries that are already there, and make an entry of its own or none. Say a shift is logged when it starts, and its end is set on the same entry when it ends. A template called Shift end does that:

```
input:: when time "Ended" = now
make:: no
change:: latest(kind: shift, open: yes, days: 2), end: when
```

Another closes a task and records what it cost, and makes a note beside it:

```
input:: cost number "Cost"
kind:: note
title:: Paper ordered
change:: [[Order paper]], done: yes, value: cost, tags: +ordered -urgent
```

- `change:: <which entry>, <field>: <value>, ...` names one entry, then the fields to set. Write as many `change::` lines as you need.
- The entry is `latest(...)`, `[[title]]` or `#id`. `latest(kind: shift)` is the newest entry of that kind; add `open: yes` for one with a start and no end (`open: no` for one with both), and `days: 2` to look only at entries written today and yesterday. Leave `days:` out to look at every one. In a template, a word after `kind:` or `tag:` that is one of the template's inputs is that input's value, so with `input:: who choice(shift|night_shift) "Who"`, `latest(kind: who, open: yes)` finds the kind the sheet chose (in each `each::` pass, that pass's one). An input of the same name wins over the word itself; put the word in quotes, `kind: "who"`, to mean the kind called who. `q(...)` is refused: a change to every entry a query finds is a bulk edit, and **Select**{ui} does that.
- The fields are `start`, `end`, `due` (the same field as `start`), `title`, `value`, `done`, `tags` and `kind`. `value` sets the entry's value, both its whole and its decimal number; `value_int` and `value_float` set one of them alone. For `tags`, `+ordered` adds a tag, `-urgent` takes one off, and a list without signs replaces them all. A value follows the `use::` rules: one word as it is, text in quotes, a word that is one of the inputs that input, or a formula, where `it` is the entry being changed: `end: it.start + 8h`. A time alone is that time today.
- A change never replaces or cuts an entry's text, never changes its level, and never deletes it.
- `make:: no` makes no entry of its own. `make:: {=which == "start"}` makes one only when the formula is yes. Without `make::`, the template makes its entry as before. A `change::` whose entry is worked out to nothing, as in `change:: {=if(which == "end", latest(kind: shift, open: yes))}, end: when`, changes nothing.
- After **Fill**{ui} (or at once, with no inputs), a check sheet lists each write: each change with its field before and after, such as "end not set → 06:30", and each new entry with its kind and title. Each row has a tick; untick one to leave it out. Tap an entry's title to read it beside the list, or over it on a phone; **Back to the list**{ui} returns. Nothing is written until you tap **Save**{ui}, which counts the ticked rows. **Cancel**{ui}, Esc and Back write nothing. A template that makes one entry and changes none opens the editor, as before.
- If no entry matches, the row is unticked and says so, such as "nothing open since yesterday". **Pick…**{ui} lists the last five entries of that kind, so you can choose one. If several match, the newest is used and the row names the other, with **Pick…**{ui} to switch. When two lines change the same entry, it is one row, with the later value, marked "set twice".
- Saving writes the changes first, then the new entries. Each row says "saving…", then "saved" or what went wrong. If an entry was changed somewhere else after the sheet read it, its row says "changed since you opened this" with **Retry**{ui}, which reads it again and shows the new before. Offline, the sheet holds **Save**{ui} while a change is ticked, since a change needs the server; new entries alone save as usual.
- The toast says what was saved, with **Undo**{ui}. For ten minutes after, "undo the last template" in the command palette, or "computer, undo the template", undoes it too: each changed field goes back, unless the entry was changed again since (then it is left as it is, and said), and each new entry is deleted. Only the last template's writes can be undone, and a reload forgets them.
- A plain template never sees a Secret entry: `latest(...)` leaves them out, and a `[[title]]` or `#id` of one says "not found", nothing more. A Secret template changes Secret entries only. When classified entries lock, an open sheet of a Secret template closes, and Undo can no longer put back a Secret entry's title or value.
- By voice: with the sheet open, "save" (or "save them", "confirm") saves the ticked rows, and "cancel" closes it. A template opened by voice reads its sheet aloud.

**Several entries from one template.** A `choices(...)` input lets you tick any number of options, and `each::` fills the whole template once for each one ticked. Say a template takes a reading in each room you choose:

```
input:: room choices(hall|loft|den) "Rooms" = hall, den
input:: deg number "Degrees"
each:: room
kind:: reading
title:: {=room} {=each.n} of {=each.of}
value:: {=deg}
```

Another makes a review task for each project you tick, and closes the open one before it:

```
input:: proj choices(alpha|beta|gamma) "Projects"
each:: proj
kind:: task
title:: Review {=proj}
change:: latest(kind: task, open: yes, days: 7), done: yes
```

- A `choices(...)` input is a row of buttons, like a choice, but each one is lit or put out by a tap, and any number can be lit. `= hall, den` after the label lights those to start; with no default none is lit. With none lit, **Fill**{ui} waits and the row says "pick one at least".
- `each:: room` fills the template once for each ticked value, with `room` that one value: its title, its fields, its `change::` lines, `make::` and its text. The order is the input's own, not the order you tapped. `{=each.n}` is the pass's number and `{=each.of}` the count, so the title above reads "den 2 of 2". Outside `each::`, a `choices` input is a list: `{=len(room)}` counts it and `{=join(room, " and ")}` writes "hall and den".
- One template can make up to 12 this way; more ticked is refused at **Fill**{ui} and nothing is made. `each::` must name a `choices` input, or the sheet says what is wrong: `each needs a choices input: room is a choice`.
- Every pass lands in the one check sheet: a row for each new entry and each change. An entry that two passes change is one row, with the later value, marked "set twice". One **Save**{ui} writes them all, and one **Undo**{ui} undoes them all. If you tick just one and the template makes one entry and changes none, the editor opens, as before.
- A template that uses another can fix its choices: `use:: [[Room reading]], room: hall, loft` (or `room: "hall, loft"`) makes those two every time, with no buttons to tap.
- By voice: with the sheet open, "tick loft" lights that option and "untick den" puts it out.

### Write by voice

Tap **Dictate**{ui} at the bottom of an open entry. What you say is typed where the cursor is. **Video**{ui} does the same and films you; the video is attached to the entry. Say "computer, …" in the middle of dictation to give an order instead of words. See [Voice orders](#voice).

With the Deepgram engine (Config), the voice panel's language picker offers **Automatic**{ui}: the microphone works out which language you are speaking and follows a change of it, even mid-sentence. "Computer, detect my language" turns it on, "computer, speak Romanian" sets one fixed language, and "computer, which language" says which is on. The read-out shows a small mark, such as "ro", for the language last heard. The mark can lag just after you change language; the words are still written in the language you spoke. Automatic sends nothing new: the audio already went to Deepgram. The browser engine cannot detect a language, so there you pick one.

**Tidy dictation**{ui}, in the entry's ⋯ sheet, has the computer fix misheard words, spelling and punctuation. It shows the changes as a diff, and nothing changes until you accept it.

### Link, tag and shape

In **content**{ui}:

- Type `[[` to link to another page. Suggestions appear; pick one with the arrows and Enter.
- A page may go by other names: a line `aliases:: Alex, Alex Morgan, landlord` in its text makes `[[landlord]]` open it. Suggestions show the page once, with the alias you typed beside it; the link keeps your word. Or say "computer, Alex is also called landlord".
- Type `#` to tag a word in the text. Existing tags are suggested. A `#tag` in the text stays text; the entry's own tags are the chips under its kind (see step 4 above), and those are what the filters' **Tags**{ui} group lists.
- Type `/` for the date, the time, or a shape such as a task line.
- Write `((123))` to link to entry number 123.

Lines that start with `TODO`, `DOING`, `NOW`, `LATER` or `WAITING` are tasks; `DONE` or `CANCELED` closes one.

### Variables

Write `{=name}` in an entry and the reader shows the value in its place, underlined with dots; `{=price * 2}` or `{=days(today, deadline)}` works it out. Only that marker is read: your other words, and a `{word}` without the `=`, stay as written. Write `\{=` to show the marker itself.

- **An entry's own**: a line `price:: 12.5` in its text. The entry's fields are names too: `{=title}`, `{=day}`, `{=tags}`, `{=value}`.
- **A worked-out line**: `total:: {=round(price * qty * (1 + vat), 2)}`, or the same as `total:: = round(...)`. The line shows its value, and other names read it as a number. A line with other words around the marker, like `note:: about {=price} each`, stays text.
- **A choice**: `{=total > 100 ? "over budget" : "fine"}`, the same as `{=if(total > 100, "over budget", "fine")}`. Only the branch chosen is worked out, and `a ? b : c ? d : e` chains.
- **A global**, readable from every entry: a line `global.vat:: 0.19` in any entry, or `vat:: 0.19` in your Vars entry (kind `vars`). If two entries define the same name, the older entry wins, and the other line says so in red.
- **Define…**{ui} in the entry's ⋯ sheet writes one for you. Or say "computer, define vat as 0.19"; "what is vat" says its value.
- Hover over a value at a desk, or tap it on a phone, to see where it came from, with **Edit**{ui} to change its line. A name nothing defines is shown in red, with **Define**{ui}.
- Type `{=` to get suggestions of the names you can use.

A value is worked out on your device as you read. Search and the crew see the text as you wrote it. A global from a Secret entry is read only by Secret entries.

**Tables and lists from your entries.** `q(...)` finds entries, newest first, and `table` or `list` on a line of its own draws them, each row with a link to its entry:

```
## Expenses, this month
{=table(q(kind: expense, month: 0), day as "Day", title as "Item", value as "Amount")}
Spent {=sum(q(kind: expense, month: 0).value)}, the last on {=latest(expense).day}.

{=list(q(kind: task, tag: office, done: no), title)}
```

A table or a list is drawn as you read and never written into your text. A plain entry's query never finds a Secret entry, nor counts one.

The names, functions and operators you can use are listed next, in [Every name and function](#variables-reference).

### Every name and function {#variables-reference}

The built-ins, functions and operators a `{=...}` marker understands.

**Built-in names**, worked out as you read:

- `today`, `yesterday`, `tomorrow`: the day. `now`: the day and the time.
- `year`: 2026. `month`: its short name, `Nov`. `week`: the ISO week number. `weekday`: `Monday`.

**The entry's fields**:

- `id`, `kind`, `title`, `level` (Unclassified, Confidential or Secret).
- `day` or `date`: the day it was written. `time`: its hour and minute. `created`: both. `modified`: when it was last changed.
- `due` or `start`, and `end`: its dates, or nothing. `done`: yes or no. `value`: its number. `tags`: a list. `words`: how many words.
- These names are reserved: a line `title:: x` does not replace the title.

**Functions**:

- `round(x)` or `round(x, places)`: `round(2.567, 1)` is 2.6.
- `floor(2.9)` is 2. `ceil(2.1)` is 3. `abs(-3)` is 3.
- `sum([1, 2, 3])` is 6. `avg([1, 2, 3, 4])` is 2.5. `min(3, 1, 2)` is 1. `max([3, 9, 2])` is 9. Each takes a list or several values.
- `count([1, 2])` is 2. `first([4, 5])` is 4. `last([4, 5])` is 5. `sort([3, 1, 2])` is 1, 2, 3.
- `len("abc")` is 3, and `len([1, 2, 3])` is 3.
- `upper("abc")` is ABC. `lower("AbC")` is abc.
- `text(4) + 1` is 41. `number("4") + 1` is 5.
- `join(list)` or `join(list, sep)`: `join([1, 2], "-")` is 1-2. Without a separator, a comma and a space.
- `fmt(x, "0.00")`: `fmt(3.14159, "0.00")` is 3.14. It keeps as many decimals as the pattern has after its dot.
- `date(d)` or `date(d, pattern)`: `date(2026-11-08, "d MMM yyyy")` is 8 Nov 2026. The pattern's letters: `yyyy` 2026, `MMMM` November, `MMM` Nov, `MM` 11, `dd` 08, `d` 8, `dddd` Sunday, `ddd` Sun, `HH` the hour, `mm` the minute.
- `days(a, b)`: whole days from a to b. `days(2026-11-08, 2026-12-25)` is 47.
- `if(test, then)` or `if(test, then, else)`: `if(total > 100, "over budget", "fine")`. Its other spelling is `total > 100 ? "over budget" : "fine"`. Only the branch chosen is worked out.

**Queries, tables and lists**:

- `q(kind: expense, tag: office, days: 30, month: 0, since: 2026-10-01, text: "paper", done: no)`: the entries that match all of what you give, newest first. Each part is optional.
  - `kind:` one kind, with or without quotes. `tag:` one tag, with or without its `#`; a `#tag` in the text counts.
  - `days: 30`: the last 30 days, today the first of them. `month: 0`: this month, `-1` the one before, `1` to `12` that month this year, or its name (`month: march`). `since:` a date.
  - `text:` words in the title or the text. `done: yes` or `done: no`.
  - Without `kind:`, the crew's entries, settings, reports, recipes and templates are left out.
- `q(...).value` is the list of their values, so `sum(q(kind: expense, month: 0).value)` adds them up. Any field or line works: `q(...).title`, `q(...).price`.
- `count(q(kind: task, done: no))`: how many.
- `latest(expense)`: the newest entry of a kind, or nothing. `latest(expense).value` is its value. `latest(kind: expense, tag: travel)` takes a query's parts.
- `table(rows, column, column, ...)`: a table, on a line of its own. A column is a field, a line or a sum of them, headed by `as`: `value * 1.19 as "With VAT"`. With no columns, the day and the title.
- `list(items)` or `list(items, what)`: a line for each, on a line of its own. `list(q(kind: task, done: no), title)`.
- In a row, `it` is the row itself: `table([1, 2, 3], it * 2 as "Twice")`.
- At most 500 rows are drawn, then "… 120 more". A table or a list inside a sentence shows as "a table of 12 rows".

**Values**:

- Numbers: `12.5`, `-3`.
- Text in quotes: `"fine"`, or a phone's curly quotes. Write `\"` for a quote inside.
- Dates: `2026-11-09`, or with a time, `2026-11-09 09:30`.
- Durations: `30min`, `2h`, `3d`, `1w`.
- Lists: `[1, 2, 3]`.
- `yes` and `no`, or `true` and `false`. `nothing` is empty.

**Operators**:

- Arithmetic: `+ - * / % ^`. `^` is a power, and `2 ^ 3 ^ 2` is 2 ^ 9. Text `+` anything joins the two.
- Comparisons: `==` (a single `=` too), `!=`, `<`, `<=`, `>`, `>=`.
- Logic: `and`, `or`, `not`.
- Brackets group: `(1 + 2) * 3` is 9.

**Dates and durations**:

- `today + 3d` is a date. `due - today` is a duration. `2h * 3` is 6h. `2h + 30min` is 2h 30min. `2w / 1d` is 14.

**Other entries and globals**:

- `#123.price`: the `price` line or field of entry 123.
- `[[Page]].price`: the same, from the entry with that title.
- `global.x`: the global `x`, even when this entry has its own `x` line.

**Where a name is looked up**: the entry's fields first, then its own lines, then the globals, then the built-in names.

**The limits**: a name may read another name up to 32 deep. An entry's values may take 10,000 steps in all, and one marker 2,000 characters.

**The errors**, shown in red in place of the value:

- `not defined`: no field, line, global or built-in has that name.
- `not a number`, `not a date`, `not an entry`: a value of the wrong kind.
- `division by zero`, `too big`, `an empty list`.
- `a cycle: a → b → a`: names that read each other.
- `too deep`: more than 32 names deep, or brackets too deep.
- `too long`: over the step budget, or a marker over 2,000 characters.
- `not understood: ...`: the marker could not be read, and the word it stopped at.
- `no such function: x`, and `round takes 1 or 2` for a function given too few or too many values.
- `locked`: a Secret entry that is not unlocked. `not found`: no entry with that number or title.
- `q takes named values`, `q has no x`: a query's parts are written `kind: expense`.
- `not a list`: `table` or `list` given something that is not a query or a list. A cell that cannot be worked out shows its own error, and the rest of the table stands.

### A title from the yeoman

An entry needs no title, but one that passes about 25 words without one gets a suggestion within seconds, however it was written: typed, dictated or sent from a Shortcut. It shows by the title, in the reader and the editor, as **Yeoman suggests**{ui}.

- **Apply**{ui} makes it the entry's title. It is refused if the entry changed since it was read; the strip says so and you can try again. Undo in the toast takes the title off.
- **Dismiss**{ui} sets it aside for good: that entry is not offered another by itself.
- Say "computer, suggest a title" to ask for one now, even for a short entry, then "computer, apply the title" or "computer, dismiss the title".

A title you typed is never replaced, and starting to type one hides the suggestion. A Secret entry's text is never sent to a model, and a suggestion already made goes away when its entry is raised to Secret.

### Change when it happened

To tag the open entry by voice, say "computer, tag this entry with running".

Open **Details**{ui}, under the content. **Written**{ui} is when the entry happened; tap it to change the day or the time. **Scheduled**{ui} gives it a start and an end, which puts it on the calendar. **Done**{ui} marks it open or done. **Value**{ui} holds a number, such as a price.

Each of the three times has the same control: the day, the hour and minute, a fine slider for an hour either side, **now**{ui}, and steps in pairs from five minutes to a day, earlier and later (−5m, +5m up to −1d, +1d; a day keeps the clock time). An empty start's first step begins from the written time, and an empty end's from the start, so +1h on a new end makes an hour-long span.

Start and End hold at each other: a move that would carry the start past the end stops at the end, and the step that tried is marked, the same the other way. A start and end at the same minute is allowed. On Start, **clear both**{ui} takes off the start and the end together; on End, **clear**{ui} takes off the end alone.

To nudge the times without opening the editor, tap the time in the reader's header (it reads the span, such as 09:10–10:00, or "from 09:10" with no end), press **B**, or say "computer, change the times". The **Times**{ui} sheet opens on **Start**{ui} (on **Written**{ui} when there is no start), with **End**{ui} beside it, the length of the span, and the same control. Every move shows at once in the sheet and the header; there is no Save: a second or so after you stop, the change is written, "saving…" then "saved", with **Undo**{ui} in the message at the bottom. Offline it reads "waiting to send" until the server has it; a time changed on another device meanwhile is shown, and yours not written; a failed write is marked in red with **Retry**{ui}. Escape or Back closes the sheet, writing what is still pending. In the editor, **B** opens **Details**{ui} on the start instead.

To add something you remember later, open the entry before it and press **o** (or say "computer, new entry after this one"). The new entry is stamped halfway between the two.

### Keep writing in a new entry

In the entry's ⋯ sheet:

- **Continue**{ui} (**w**) starts a new entry linked back to this one, so the two read as a thread.
- **Duplicate**{ui} (**y**) starts a new entry with a copy of this one.
- **Revert**{ui} throws away your changes and goes back to what the server holds.

### Delete an entry

1. Open the entry, then its ⋯ sheet.
2. Tap **Delete**{ui}. The console asks "Delete this entry?".
3. Tap **Delete**{ui} again to confirm, or **Keep it**{ui}.

A deleted entry leaves the list, but it is not destroyed. The message at the bottom of the screen offers **Undo**{ui} for 8 seconds. After that, set **State**{ui} in the filters to **deleted only**{ui}, open the entry, and tap **Restore**{ui}.

### Related

- [Pictures, recordings and reports](#media)
- [Several entries at once](#many)
- [Classified entries](#classified)
- [Every key](#keys)
