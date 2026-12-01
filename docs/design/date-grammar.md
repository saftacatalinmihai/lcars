# Natural-language dates for tasks

Status: **slices 1 and 2 built** (2026-11-07, torres-c37), on the captain's
order of that day, from the note-app research round 1, item 1. Recurrence, a
deadline apart from the planned day and the "!" reminder are designed in
section 6 and **not built**.

## 1. What it is

A task written "Ring Bob Thursday evening" should come out due Thursday at
18:00, with those words still in its title, and with one tap to say no. The
rule taken from Todoist and Microsoft To Do: a parser that is sometimes wrong
is fine as long as being wrong costs one tap and nothing is lost.

No schema change, no migration, no C. The due lives where it did, in the
CalDAV lines kept for the row (`extra_ical`); the parser is in the page,
because only the page has a person to ask.

## 2. The one parser

`dateGrammar(text, now, opts)` in `lcars-ui/index.html`, after `cdavSpoken`,
in the editor section. It answers `{start, end, words, due, allDay, time}` or
null, and writes nothing. Its table of phrases is `test/dategrammar.js`.

| Form | Reads as |
|---|---|
| `today`, `tomorrow` | that day, all day |
| `tonight`, `this evening` | today 18:00; said after six, the next whole hour, 23:00 at most |
| `this morning`, `this afternoon` | today 09:00, 15:00 |
| `Thursday`, `Thu`, `on Thu`, `next Thursday` | the coming one, never today |
| `this Thursday` | the coming one, or today on a Thursday |
| `in 3 days`, `in 2 weeks`, `in an hour`, `in 20 minutes`, `in 3 months` | counted from now; minutes and hours are a moment, the rest a day |
| `end of month`, `end of the week` | its last day; the week ends on Sunday |
| `7 Nov`, `Nov 7`, `7th of November`, `the 7th of November`, `Nov 7, 2027` | that date, this year or the next it comes round; today's date is today |
| `7/11`, `25/12`, `12/25`, `7/11/27` | day first when both could be, the other way only when the first cannot be a day-and-month |
| `at 9`, `at 830`, `at 9.30`, `9:30`, `5 pm`, `5pm`, `5 p.m.`, `nine o'clock`, `at nine thirty`, `at nine oh five` | a time. 24-hour unless a meridiem says otherwise: "at 5" is 05:00 |
| `morning`, `noon`, `afternoon`, `evening` | 09:00, 12:00, 15:00, 18:00 |

A day and a time go in either order: `friday at 5 pm`, `at 5 pm friday`, `at
9 on Thursday`, `tomorrow evening at 7` (19:00: a part of the day after noon
says which half). A time with no day is the next time the clock says it.
`due`, `by` and `on` in front belong to the phrase. Of two phrases the longest
wins, and one with `due` beats any; `afternoon` was added to the order's
list, since without it "tomorrow afternoon" read as all day.

**A title is prose**, so a typed phrase has to be sure of itself. Left alone:
a number with no `at`, meridiem or o'clock ("3 apples"); a number word alone
after `at` ("look at two things"); bare `morning`, `evening`, `afternoon` ("good
morning") with no day or `in the`; `sat` and `sun` with no lead or time; a token
glued to something (`#friday`, `to-day`, `9%`, `24/7`); `[[links]]`, `code`,
urls. A plain number word before or after a month ("one may renew") is a day only
when spoken, a fraction (`1/2`, `3/4`) only with a lead or a time, and round
hundreds after `at` ("sell at 500") only with a day. A time alone beside
refused words is not read: "on Friday" seen and " at 9" typed after it would
otherwise be the next 09:00. What is left in doubt is what the chip is for.

`opts.skip` lists phrases not to read again, in any case; they are masked out
of the text, so a phrase that grows from refused words is not offered either.
`opts.whole` says the text is nothing but the phrase, an order's tail: a bare
"9" is a time, "evening" stands alone, a word left over is no match
(`VFILLER` excepted). `cdavSpoken` is that and nothing else; spoken and typed
share `dtgNum`, which reads what `vNum` stops short of.

The zone is the viewer's own: `new Date(y, m, d, h, mi)`, as every date in the
page and the Reminders panel's own fields. The captain's device is in the
captain's zone, and a phone abroad means the wall clock in front of it.
`/zone` is not consulted.

## 3. The highlight

`dtgField` is a field's state, the capture box's and the editor heading's;
`dtgSync` reads it, on a keystroke there or a change of kind, only for a task
kind, only its first line, and not for a Secret entry or a `/log`. An `<input>`
cannot underline part of its text, so `.dtline` is a copy of the field laid
over it (its font, padding and borders read from the field while a phrase
shows, its text transparent, only the `<u>` drawn). `test/datechip.py`
measures the underline against the field's own text, scrolled too.

The chip (`.dtchip`, ui-rules.md) says `Thu 12 Nov, 18:00`. A tap refuses;
pressed on `pointerdown` with the default prevented, so the keyboard stays up.
Escape or Backspace with the caret right after the phrase, or the one space
after it, refuses and does nothing else, as To Do's does; the next Backspace
is a Backspace. Refused, the chip offers it back (`take Thu 12 Nov`) until the
next keystroke.

**What is kept of a refusal: nothing, and it does not need to be.** The words
an entry's title holds when it opens are `seen`, read once by `dtgReset` and
never offered. So a refused phrase, once saved, stays words on every device,
and a phrase whose due was set is not offered over it. The cost: an old task
with "Friday" in its title and no due offers nothing until those words are
typed afresh; "computer, due friday" or the panel still set it.

## 4. The save is the tap

The chip never writes. The due is set by a save someone made:

| Where | How |
|---|---|
| Capture | `captureSave`, after the row, through `dtgDueOn` |
| Save, Ctrl+S, "computer, save" | `runSave(false)` → `dtgDoor` |
| Read | `setRead(true)` → `dtgDoor` |
| Every door out (list, ✕, Back, another row, a new entry) | `leaveEntry` → `dtgTake`, `dtgQueue` |

**An autosave is not one**, nor is the Escape that lets go of a field: both
write the title and leave the chip standing. The write queues on `saveChain`
behind the row's own, so a new entry's create has landed and its id is known; a
create that failed leaves the chip up for the next save. `cdavDueWrite` reads
the lines, sets `DUE` (a DATE if all day, else UTC) and `DTSTART` if the task has
none or it would come after the due, and PUTs them with their ETag, reading once
more on a 412: `cdavSave`'s route without its panel, which may be open on
something else by then. The toast says the due and carries Undo; a refusal says
so and carries Retry. With no link `/caldav` has no outbox, so the due waits
in `lcars.dtgdue` (the row's id and the date, no word of the entry) and
`dtgPendFlush` writes it when the link is back and a create has its real id.
"Open editor" from the capture box takes the text and not the chip: the text
goes to the body, which the chip does not read.

The form is refilled by more than a change of entry: a sync and a save landing
both go through `setForm`, an autosave's own write included. `dtgReset` keeps
the chip when the entry and its words are the same, a draft become a row too;
a title that arrives changed, or that came with a copy or a template, is `seen`.

## 5. Voice, and the setting

"computer, due <phrase>" and a dictated capture read through the same grammar.
The date is said in a toast first (`due Thursday 12 November, 18:00`, with Not
a date on it) and written `DTG_HOLD` (4s) later: the voice form of the
highlight. A dictated capture's words are written at once, being the only
copy, and only the date waits. "computer, not a date" drops a date held, or
refuses the chip standing; "no due" does too, and with neither, clears the due
as "clear the due date" always did, with the DTSTART that came with it. "it is a
date" takes one back. "parse dates as I type" and "stop parsing dates" are the
setting's.

The setting is an entry of kind `settings` titled `dates`, one line:
`parse_as_typed:: off`, written only when it is changed, the lowest id winning,
no entry and no line meaning on. Config's **parse dates as I type** and the
palette row write it at once. It covers typing and a dictated capture, not an
order: "due friday" is asked for by name.

## 6. Later slices: designed, not built

**Recurrence.** Grammar, read before the day phrase and consuming it:

```
every day | every weekday | every week | every month | every year
every <n> days|weeks|months           "every 3 days"
every <weekday>[, <weekday>…]         "every Monday", "every mon, thu"
every <ordinal> <weekday>             "every 2nd Monday" (of the month)
every <day> of the month              "every 15th"
```

`dateGrammar` gains `rrule`, `FREQ=WEEKLY;BYDAY=MO` and the like, with `due` the
first occurrence (`every 2nd Monday` is `FREQ=MONTHLY;BYDAY=2MO`). It is stored
where the panel's Repeat already writes it: an `RRULE` line in `extra_ical`,
through `cdavDueLines`. Reminders reads it as it stands. Open: a done task's
next occurrence is rolled by Reminders today, not by the page, so a task ticked
in LCARS only must either roll itself (`done_bool` back to 0, `DUE` forward) or
say it does not; decide before building. The panel's `custom` shows a rule it
has no field for, so nothing else there changes.

**A deadline apart from the planned day.** Todoist's split: "write report
Friday {Nov 20}". Grammar: a phrase in braces, or `deadline <phrase>`, is the
deadline, and the other phrase the day. Storage: the planned day is `DTSTART`,
the deadline `DUE`, which is what the two mean in a VTODO and what the panel
shows as Start and Due; so `cdavDueLines` learns to set them apart, the
`DTSTART`-not-after-`DUE` rule already in it. Two chips, each refused alone:
`dtgField` holds one `g` today, and would hold a list.

**The "!" reminder.** "Pay rent Friday !1h", "!30m", "!at 9". Grammar: a `!`
token and a duration, read after the date phrase, or a clock. Storage: a VALARM,
`TRIGGER;RELATED=END:-PT1H` for a duration, the absolute form `cdavAlarm` writes
for a clock. `!` alone is an alert at the due. Its own chip beside the date's.

Also left out on purpose: `next week`, `next month`, `the day after tomorrow`,
`midnight`, `weekend`. Each is one line in `dtgDay`, none was in the order, and
every word added to a typed grammar is a false match to weigh.
