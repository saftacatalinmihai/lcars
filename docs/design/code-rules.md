# The console's code rules

The rules the console's script (`lcars-ui/index.html`) is held to so it
does not grow back the way it did: step 5 of the semantic compression
redesign (Data's audit of 19 November 2026, "LCARS console semantic
compression redesign", section 6, in `research/data-lqj/reports/`). The
audit found one dialog frame typed 54 times, a guarded write copied by
hand, a command written in up to six tables. Compressing them is step 4,
one family at a time; these rules are what keep each family from being
copied again afterwards. They change no behaviour.

`docs/design/ui-rules.md` is the shape: each rule a heading, its `Check:`
line naming the file and the `[slug]` a failure prints, so a failure leads
here and back. Most are `lcars-ui/test/code_rules.py`'s: a static read of
index.html, no server, under a second, in run.sh's fast stage beside
`rules.py`. The door rule is the behaviour suite's (`tests.js`), because
it reads the page's functions as they evaluate.

**A census may only go down.** Each count is pinned at today's number. A
change that raises it fails, printing every site (`function:line`). A
change that lowers it fails too, until it lowers the pin in the same
commit: the ratchet keeps what was won. Raising a pin is a decision made
here, with its reason, never a way to a green run. Comments are not code:
the counts read each line with its comments taken out, from index.html
alone, the same on any branch. `python3 lcars-ui/test/code_rules.py
--list` prints every site of every census.

**A list of misses is pinned the same way** (rules.py's `DOTS_OK`): a new
miss fails, a miss that is fixed fails until its line is taken off.

## Every door has a spoken order

A key, a palette row (each `add()` in `paletteRows`) and a More tile
(`MORE_TILES`) are doors, and CLAUDE.md's rule is that each has a spoken
order. A door is reached when a function it calls by name (not a method,
not a helper like `refresh`) is one a `VCMDS` order calls, or one of
those calls in turn (one call deep). A tile with no function of its own
is the handler of the button it presses. A dropdown's or a checkbox's
rows (`fromSelect`, `chk`) are reached when an order, or a function it
calls, names the same element. A toggle whose orders say which way is
reached by its halves (`VOICE_SAME`, `DOOR_SAME`); a door that calls
nothing by name names the order's function that does the same
(`DOOR_BY`, checked to be one).

`DOORS_MISSING` held the 11 doors with no order, by name; slice 2 gave
each its order (the filters' and the search's by `filterSaid` and
`chkSaid`, one order per option and a set and a clear per checkbox) and
emptied it: it stays, empty, so a door added without an order fails. `DOORS_EXEMPT` is a door voice cannot
open (the microphone itself), each with why. The door names are read from
paletteRows' source, never from its rows, so they do not depend on the
fixture's state.

Check: `tests.js` [doors] (every key, palette row and tile reaches an
order, is pinned in `DOORS_MISSING`, or is in `DOORS_EXEMPT` with why)

## Dialog frames come from the shared frame

A dialog's heading, footer and Close are the frame, typed once in
`frame(title, body, opts)` (step 4's frame family), which fills the panel
through `openDialog` and gives back its element; the caller wires its own
buttons and calls `openOv` as before. Its options are `wide`, `cls` and
`onkey` (through to `openDialog`), `note` (a feature's `featNote` under the
heading), `footer` (the caller's own buttons, before the Close; `false` for
no row), `close` (the Close's id, since the tests read each: a `pill go`
labelled Close, on `shutOv` as every plain Close was) and `back` (the chats
pane's header: the chback, Back to the chats or Close, `.chwho` with the
heading and the status). The scroller stays in the body: eight forms of it
are not one piece. What it makes is the markup each caller typed, id for id,
class for class, in the same order; the one difference is the footer row's
inline style, which always wraps (on a row that fits it draws nothing
different; the screens stage's shots at 320, 393 and 1280 are the proof).

Counted: every `openDialog(` call outside the functions in `FRAME_FNS`
(`frame`). Pinned at **17**, the family's end, done in three deploys (the
ten plain lists, 0.423.4; the 21 with buttons of their own, 0.423.6; the
five chats panes through `back`): what is left are the sites in
`FRAME_EXEMPT`, each with why:

- Not the family's: `clsDialog` and `clsCodeShow` (the classified block,
  the captain's), `openMediaView`, `calOpen` and `openPlanner` (Data's
  views-as-layouts take them into the pane).
- A frame of their own: `openThread` (its heading shares a row with its
  meta), `openDay` (its heading between the day's arrows, its own
  `.dayfoot`), `openTrend` (its heading's overflow-wrap), `voiceHelp` (a
  10px footer gap), `openGraph` and `openStars` (a space-between footer with
  the hints), `openPicker` (the pickers' `.pkfoot`, already one function),
  `crsOpen` (the course's map layout), `rtSheet` (a section around it, its
  `.rtfoot`), `chatsUp` (the chats' two-pane shell), `openCode` (the code
  view's own header and tabs), `openRooms` (no heading row).

Check: `code_rules.py` [frames]

## The journal's revision is asked, not spelled

"Has the journal moved since I drew?" is one question, and `journalSig()`
answers it: the count, the newest id and `st.bodyGen`, as one string. A
cache keys itself on it, and a feature with a part of its own appends it
(`journalSig() + ":" + rm.gen`; statSig, varGlobals, rmIndex and
alertOverdue do). Counted: every line that joins `st.all.length` and
`st.bodyGen` into a key outside `REVISION_FNS` (`journalSig` alone).
Pinned at **0**: the audit's 9 of the full form and the 3 with a part of
their own moved to it in step 4's first family, and `varJSig`, a copy, was
deleted.

Check: `code_rules.py` [revision]

## A guarded change goes through the shared one

Read the row fresh, write it with `if_modified`, once more on a 412, read
the answer back: `patch(id, fields, again)` in index.html, beside
`refetchInto`. `fields(fresh)` builds the body from the row as read (null:
nothing to write; it may throw a check of its own), so a 412 rebuilds it;
`again` (0, 1 or 2) is the retry policy; the last 412 is thrown with the
row it was built on as `err.fresh`, and what it is called, and the row's
mark, stay the caller's. The answer is read back into the page's row for
the id when the page holds one. Offline the write goes into the outbox as
any `api()` write does (`obServe`, `obEdit`): `if_modified` is not in
`OB_FIELDS`, so the guard is dropped there and the outbox's three-way merge
(`obMerge`) stands in at the flush; `patch` returns `queued` to say so.

Counted: every `if_modified:` key typed into a request body, outside
`GUARD_FNS` (`patch`). The key is counted rather than the whole sequence
because every copy has it and it is the part the shared piece takes over;
the audit's 14 to 18 judged the sequence by eye, and scan3's 37 counted
write sites in a function holding the word (comments included). Measured
at 20 in 19 functions (20 Nov 2026); 12 move to `patch`, and 8 stay, each
for a reason the shared piece should not take on: `tplRowWrite`, `tplUndo`
and `rtSave` write from a base that is not a fresh read (the sheet's, or
the stamp the write left), `recipeAdd` is a POST to `/append`, and
`fdoorKeep`, `fdoorChange` and `fdoorUndo` (two) go through the
receptionist's own transport (`apiNet`, `fdoorPost`), which never reaches
the outbox. Pinned at **8**, the sites that stay (two groups: the plain
sites, 20 -> 13, 0.423.2; the checked ones, umLinkOne, umEdit,
archKeepOn, repUndo and ytApply, 13 -> 8).

Check: `code_rules.py` [guarded]

## A failed write offers Retry, or the outbox

CLAUDE.md: a failure says so where the optimistic result was, with Retry
and the text given back, not only in a toast. Counted: each write site
(an `api(` or `apiNet(` call whose arguments carry `method:` POST, PATCH,
PUT or DELETE, or a call of the guarded change, `patch(`; 123 today) in a
top-level function that toasts an error's `.message` and has no `Retry`
and no outbox (`ob…(` or `outbox`) anywhere in it. The function is the
unit read because the toast is usually in the catch around the write.
Pinned at **50**: 49 until the guarded change, whose `patch(` is counted so
a write moved into it does not leave the census unfixed; that showed
`oqUndo`, whose write `oqPut` had hidden from the count all along.

Check: `code_rules.py` [failwords]
