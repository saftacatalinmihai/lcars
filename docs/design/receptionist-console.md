# The Receptionist as the console's voice: free speech for every feature

Status: **R1 built** (2026-11-13, La Forge; designed the same day on
Number One's order, the captain's ticks of 13 Nov ~19:19 on Q1-Q3, Q4 as
recommended behind `FDOOR_TAKEOVER`). **R2 built** (2026-11-17, La Forge,
the captain's "continue with R2 and R3"; Q6-Q11 as recommended, his tick
of 11-13). R3 not built. The agent learns each slice's tools only from
`frontdoor.py push --apply` after its deploy. It rests on the front door (docs/design/front-door.md: its
client tools, the Secret filter, the write gate, the prompt), and changes
the agent's tools and prompt only through `scripts/frontdoor.py push
--apply`, on the captain's tick (section I).

The captain's order of 13 Nov 2026 (~17:35 ship time), given through the
Receptionist, in his words:

1. "He wants the receptionist to interact with the front-end web
   application by voice, for all the features the front end already has.
   For example, when he tells the receptionist to open an entry, that entry
   should appear in the UI, and he should be able to add or edit things in
   it by speaking to the receptionist. This would sit alongside the
   existing pattern-matching voice interaction on text, and the
   receptionist would be the voice route for all existing front-end
   features."
2. "We already have voice input, that just does speech to text and matches
   on commands. I want to be able to do all those things and more if
   possible through the receptionist - so I don't have to remember
   predefined strict commands."

So: during a call, anything the console's strict spoken orders do, said in
his own words, in English or Romanian; the entry he names opens on screen,
and what he asks to add or change is put into it where he can see it, and
saved on his word.

## 0. What the captain gets, in plain words

- In a call: "open the entry about the boiler" and it opens on screen;
  "add that the fitter comes Tuesday" and the line appears in the editor,
  marked as the Receptionist's; "mark it done" and the toggle turns. The
  Receptionist reads back what it changed and asks "Save it?"; his "yes"
  (or a tap on **Save**) saves it, and **Undo** takes it back.
- "Show me the queue", "switch to the Nord theme", "start the timer",
  "what's open?": anything the console's 497 spoken orders do, said any
  way. He no longer needs the exact phrase; the bar shows the phrase it
  ran, so he learns it as he goes.
- Nothing is saved, sent or deleted without his spoken yes or his tap.
  Orders that reach the crew (answering an open question, a chat's send,
  the code view's Ask) are not the Receptionist's: they appear on the bar
  as a button for him to tap.
- A Secret entry open on screen is invisible to it: it answers as if
  nothing were open.

## 1. What is there today (main, 0.408.22)

**The strict path.** `VCMDS` (`lcars-ui/index.html` ~42042) is one table
of **497 orders under 13 heads, 1,547 aliases, 2,044 phrases** in all
(measured by evaluating the table: the "506" in the order counted another
way); 36 carry a `when` (an order that stands only in some state, such as
a template's check sheet being open). Each row is `say`, `alias`, `help`,
`fn`; `{n}` takes a number, `{*}` a run of words. `vPhrases` makes one
list, longest first; `vMatch` (43308) tries it at a word index; `voiceHeard`
(43336) splits an utterance on the wake word, types what is not an order,
chirps (`vChirp`) and notes (`vNote`) each order and calls its `fn`;
`voiceBare` (43410) takes an order without the wake word only if it
accounts for the whole utterance. The help panel is printed from the
table (`voiceHelp`). The handlers are the buttons' own functions:
`voiceOpen` (`select`), `voiceTitle`, `voiceKind`, `voiceDone` (each
`vSnap` for Undo, then `markDirty`), `voiceType` (dictation into the
field `voiceField` picks), `voiceUndo` (the `VUNDO` stack of snapshots).

**The editor saves itself.** `markDirty` arms `armAutosave`: 3 s after the
last change an existing entry saves (`runSave(true)`), a new one once it
has words. Every door out of an edited entry saves as it leaves
(`saveAway`, editor.md P2: "Leaving saves; nothing asks"). So today a
change put into the form *is* a write, three seconds later.

**The Receptionist.** Eleven client tools (`FDOOR_TOOLS`, 63539): the
journal's reads, `journal_create`/`journal_change`/`journal_undo`,
`crew_status`, `message_draft`/`message_send`, `manual_search`,
`end_call`. Each runs through `fdoorTool` (64127: the bar's line at once,
the answer cut to 4 KB), against the server with `X-LCARS-Via:
front-door` (Secret rows absent, the steward's kinds), never the page's
`st.all`. Writes pass the chain gate: `fdoor.seq` numbers each event,
`heard` his own transcript (`fdoorHeard`: never a `[ship]` text or the
SDK's echo of one), `read` an answer carrying entry text; a write goes only
when `heard > read`. A message goes only on a yes heard after its draft,
or his tap. During a call the console's microphone is held (`vHold` in
`fdoorOpen`), the chats' conversation and hold-to-talk end: the agent is
the one listener. The deck's calls are the console's, in `#cframe`.

None of the Receptionist's tools touch the page's screen: it can write
#123, but #123 does not open.

## A. Three readings of his words

- **(a) One generic tool, `console_order(phrase)`.** The agent picks the
  canonical phrase; the page runs it through `vMatch` exactly as a spoken
  order (the chirp, `vNote`, the same `fn`). Every order reachable at
  once, no new handler. But: the model must know the table (10k tokens in
  full, section H), a free-speech request rarely maps to one phrase
  ("add that the fitter comes Tuesday" is dictation after "edit content",
  which needs the caret at the end and a new line first), the answer is
  only "done" (the handlers report through `vNote` and toasts, which may
  carry an entry's title, section D), and a phrase that saves or deletes
  looks like any other.
- **(b) Typed tools for the console's features**: open, go to a view,
  type text, set a field, save, undo, read the screen, each with arguments
  the model fills from free speech. Reliable and checkable for what they
  cover; the 497 orders would need ~60 tools, and though ElevenLabs states
  no limit, every declaration rides on every turn and its docs warn that
  large contexts cost latency and accuracy (section H).
- **(c) Both.** Seven typed tools for the common and the risky (what is on
  screen, open an entry, put text in, set a field, save, close, go to a
  view; Undo through the existing `journal_undo`) and `console_order` as
  the long tail of the 497.

**Recommendation: (c).** The edit path needs typed tools, because saving
must be its own step with its own gate, and the long tail needs one
generic tool, because 497 handlers will not each get a tool.

**What "and more" buys beyond the strict table** (each in slice R1 or R2):

1. **Chaining**: "open the plumber entry and add that he comes Tuesday" is
   one sentence and three tools; the strict path needs three orders, each
   said exactly.
2. **An entry by what it is about**, not its id: `entry_open` searches
   (the server's search, his kinds) and opens the one hit, or asks which
   of two or three. The strict path has "open entry {n}" and "open {*}"
   for pinned titles only.
3. **Questions about the screen**: "what's open?", "is it done?", "what
   did I just add?" through `screen_read`, which the strict path cannot
   answer (it has `status`, the microphone's field).
4. **His own words**: "put the time on it", "tick it off", "pull up the
   tasks" all map; Romanian too (the agent already detects it and switches,
   front-door.md 11, slice 3), with the order's own phrase passed in
   English to `console_order`.
5. **Arguments from speech**: "set the start to Tuesday at nine" fills a
   date the strict path takes only in its grammar.

## B. His case, traced

Made-up names; the trace holds for any kind and any field the editor sets.
"Open the entry about the boiler, add a line that the fitter comes Tuesday,
and mark it done."

| step | the agent | the page, in the same frame | he sees | saved? |
|---|---|---|---|---|
| 1 | says "Opening it." and calls `entry_open({query: "boiler"})` | the bar: "opening “boiler”…", the chirp, `vNote` "receptionist · open" | the bar's line | no |
| 2 | — | `GET /entries?q=boiler` with `X-LCARS-Via` (his kinds); one hit: `select(id)`. Two or three: none opened, the answer lists them ("which one?") | the entry in the reader (desk: the right pane; phone: full screen) | no |
| 3 | `text_add({text: "The fitter comes Tuesday.", at: "end"})` | the reader switches to the editor (`setRead(false)`), a new line at the end, `vSnap` first (Undo), the text laid down; the change is **held** (C): autosave off for it, the strip "Receptionist's changes · not saved · **Save** · **Undo**" on the editor; the new line lit for 2 s | the line in the body, the strip | no |
| 4 | `field_set({field: "done", value: true})` | `voiceDone(1)`'s path: the toggle, held | the done toggle on | no |
| 5 | "I've added *The fitter comes Tuesday* and marked it done. Save it?" | — | — | no |
| 6 | he says "yes" | `fdoorHeard`: `heard`, and a yes, numbered after the changes | — | no |
| 7 | `entry_save({})` | allowed (a yes after the last held change); `save()` as the button does (its guarded PATCH); the strip goes, the toast "saved #id" with **Undo** | the editor clean, the toast | **yes, here** |

About three tool turns before the read-back, each a model turn and a page
call (section H): two to four seconds, the agent's "Opening it." covering
the first. Had he said "no" or "drop it": `journal_undo` takes the held
changes back one by one, or `entry_close` drops them all (C). Had he
tapped **Save** at step 5, step 7 runs on the tap with no yes needed.

## C. Writes and saving

**Changes to the open entry are drafts, held.** A typed tool or a
`console_order` that changes the form (text, title, kind, done, dates,
tags, value) changes the draft as the strict order does (`vSnap`, the
same setter, `markDirty`) but marks the draft
`held: "receptionist"`:

- `armAutosave` and `autoSave` skip a held draft: nothing is saved three
  seconds later.
- The editor shows the strip above the body: "Receptionist's changes · not
  saved", **Save** (saves now, his tap) and **Undo** (the last held change
  back; the list is the call's write list on the bar, section 3 of
  front-door.md, which already holds the saved writes). His standing
  shape, a hold with a "now" beside Undo, is the strip itself: there is no
  countdown, the hold lasts until his word.
- `entry_save` goes only when a yes of his was heard after the last held
  change (`fdoor.yes > held.seq`) or he tapped **Save**; else it answers
  "read the changes back and ask him; save on his yes", and nothing is
  saved. This is the chain gate made stricter for saving: an entry's text
  injected through `entry_open`'s title or `journal_read` can make a held
  change on screen, never a save.
- **Drafting does not need `heard > read`.** A held change is on screen,
  unsaved and undoable, so it is not a write; requiring a word of his
  between the open and the typing would turn every compound order into
  two questions. Saving carries the gate.
- **Leaving a held draft does not save it** (the one exception to editor
  P2): `entry_open` of another entry, `go_to`, or a `console_order` that
  would leave the editor is refused while a held draft waits ("save or
  drop the changes on #id first": the agent asks him). His own tap on a
  door out keeps the held changes as the device's draft (`saveDraft`'s
  `lcars.draft`, offered back by `offerDraft`'s **Restore**), and the
  entry as it was saved; nothing silent is written. The call ending does
  the same, the strip staying with **Save** and **Undo** until he leaves.
- **His own keystroke in a held draft takes it over**: the strip goes and
  the editor's autosave runs as always, the Receptionist's lines being in
  front of him in the text he is typing into. (Question 5.)
- **One editor, one draft.** The console has one editor; the Receptionist
  never opens a second, never a new entry while a draft is held, and
  `journal_change` on the entry open with held changes is refused ("it is
  open with unsaved changes: use the draft"). `journal_change` stays for an
  entry *not* on screen (and for the deck with its console sheet shut, G):
  the prompt says to open the entry and change it there when the console
  is in sight, since he asked to see it.
- **A new entry by voice**: `journal_create` stays (his "log this" habit:
  written at once, the row drawn, Undo); "start a new entry" is
  `console_order("new entry")`, a draft the Receptionist then fills, held
  and saved as above.
- **Undo**: a held change is undone by the editor's own `VUNDO` snapshot,
  a saved one by the write list's guarded PATCH (front-door.md slice 3).
  `journal_undo` takes the call's last of either, newest first; the strip's
  Undo the last held one; "computer, front door undo" the last saved one,
  as today.

**`console_order` and destructive phrases.** Each `VCMDS` row gains a
class, `fd`, that `console_order` obeys (an order with none is `ask`):

| `fd` | what | in a call | examples |
|---|---|---|---|
| `go` | looks, moves, shows; nothing changes but the screen | runs at once | show the queue, next entry, open the manual, theme nord |
| `edit` | changes the open draft or a field, unsaved | runs, the change held as above | mark it done, set title to, start the timer, delete last word |
| `ask` (default) | writes to the server, deletes, spends | runs only after his yes heard after the agent named it (`fdoor.yes > order.seq`) or his tap on the bar's chip | save, delete entry, archive this chat, undo the template, link every mention, start recording |
| `no` | the crew's or a chat's work, or what speaks for him | never run; a chip on the bar, "**Run**: answer question 2 yes", for his tap | answer question {n}, send the answers, send it (a chat), ask {*}, navigator {*}, note to {*}, the code view's Ask and Change, remove from the queue, clear the conversation, the architect, quick answers |

`no` keeps front-door.md 6's chain of command: the Receptionist never
answers a crew member's question for him, never sends a chat's message,
never changes the queue. "Clear the field" and "delete last {n} words" are
`edit` (the draft, held, Undo). A `when` row runs only when its own `when`
holds, as today. The classes are the table's, so the help panel can show
them (a mark on `ask` and `no` rows) and the check (I) can hold them.

## D. Secret

The page holds an unlocked Secret entry's plain text; the server never
gives it to a `front-door` request. Every new tool keeps to front-door.md
4:

- **`screen_read`** answers from the page's state, so it is the one that
  could leak. If the entry open (or the draft, `classification` set to
  Secret on the form) is Secret, it answers `entry: null` exactly as with
  nothing open, the view's name and nothing else; the field focused is
  named only when it is not that entry's. It never lists the rows on
  screen (a list may show an unlocked Secret title): "what's on the list"
  is `journal_list`, the server's.
- **`entry_open`** searches the server (Secret rows absent) and checks the
  page's row before `select` (a row whose `classification` is not 0 is "no
  such entry").
- **`text_add` and `field_set`** refuse while a Secret entry is open: "no
  entry is open". Nothing it types can then land in one.
- **`console_order`'s answer** is `{order, ran, screen}`: the canonical
  phrase it matched, whether it ran, and `screen_read()`'s answer. Never
  `vNote`'s text or a toast's (`voiceTitle` notes "title · <the title>",
  `voiceSearch` the query and a count). Orders whose `fn` reads an entry
  aloud or sends text to a model are `no` in a call: read aloud, read the
  day, read the thread, read the last message, ask, navigator. Read aloud
  would play a Secret entry through the speaker into the call's microphone.
  While a Secret entry is open, only `go` orders run (away from it).
- **What a handler would have said aloud** (the time, `status`, "which
  language") is caught while the order runs and returned as `said` for the
  agent to say (F); it is returned only when no Secret entry is unlocked
  in the page, else "shown on screen".
- **No push of the screen**: the page never tells the agent what he
  tapped (`sendContextualUpdate`); the agent asks `screen_read` when he
  says "this" or "it". Nothing about the screen leaves the page unasked.
- **The leak test** (behaviour suite, the existing "the front door"
  section's set-up): an unlocked Secret entry open in the editor, a word
  only it holds; every new tool called (each `console_order` class
  included, and "read aloud"), and every answer and every text the page
  sends into the call scanned for its id, title and word.

Nothing in the csp block or `sw.js`: every new tool is page code and the
routes the console already calls. No new route, no engineer route.

## E. The two voice paths side by side

Today during a call the console's microphone is held (`vHold`) and the
deck's voice paused (front-door.md slice 5): the call's microphone is the
only one. **Recommendation: keep one owner.**

- Mid-call, "computer, show the queue" is heard by the agent. The prompt
  says: words starting "computer" are a console order; call
  `console_order` with the words after it, as said. The page's `vMatch`
  then runs his exact phrase, so the strict orders he knows still work,
  word for word, through the call.
- Out of a call nothing changes: the wake word, dictation and the bare
  orders are the console's, as today.
- **How he switches**: a call starts by the **Receptionist** pill (the
  phone's tap), "computer, call the receptionist" (the console's
  microphone open), a key and a palette row, as now. "Hang up" (the
  agent's `end_call`) or the bar's button gives the microphone back to
  the console, held or open as it was before.
- Two listeners at once (the console's dictation alive under the call) is
  not offered: one speaker, two recognisers, and the console's typing the
  agent's own voice back (`vHushed` guards only our TTS).

## F. Immediate feedback, and what is said back

- **In the same frame as each tool's call**: the bar's line
  (`fdoorTool`'s `says`), the console's own chirp (`vChirp("ok")`) and
  `vNote` "receptionist · <the canonical phrase>": the phrase his order ran
  as, so the strict table is learned by use. The change itself on screen
  (the entry opening, the line lit, the toggle) is the optimistic result;
  a refusal says so on the bar's line in red ("not saved: ask him"), and an
  `ask` or `no` order appears as a chip with **Run**.
- **A refused `console_order`** (no match) answers the nearest orders
  (section H); the bar shows "no order for “…”", and the agent asks or
  tries the nearest.
- **What is said back is the agent's words.** The computer's own voice
  (`/say`, the quick answers) stays silent in a call: two voices on one
  speaker, and ours heard by the call's microphone. An order whose `fn`
  speaks (the time, `status`) has its words caught and returned (D) for
  the agent to say.

## G. The deck

The call is the console's, in the deck's `#cframe`; the deck asks for it
(`lcarsDeckReceptionist`). Per surface:

| | console | deck, console sheet up | deck, sheet shut |
|---|---|---|---|
| `screen_read` | the view, the open entry (computed fields: id, kind, title, done, dates, tags, held changes; never raw text or the DOM) | the same, plus `surface: "deck"` and the deck's room and sheet, computed by a new `lcarsDeckWhere()` | the deck's room and sheet only |
| `entry_open`, `text_add`, `field_set`, `entry_save`, `entry_close` | as B | as B | `entry_open` raises the console sheet first (the deck's own way of opening a cited entry); the edit tools then as B |
| `go_to` | the console's views | the console's views | the console's views, the sheet raised |
| `console_order` | `VCMDS` | `DVCMDS` and `VCMDS`, the deck's first at a tie (`vPhrases`, as `lcarsDeckVoice` does) | the same |
| `journal_change` | entries not on screen | entries not on screen | entries not on screen |

The deck's orders (walk to a room, the lift, pins, sheets, the chart)
reach `console_order` only if the console knows the deck's table: today it
does only while the deck listens (`vx.phrases`). The deck registers it at
boot (`window.lcarsDeckOrders(DVCMDS)`, kept beside `vx.phrases`), and
`console_order` matches against both whenever the console is in the deck's
frame. The deck's classes: walking and showing `go`, the architect's
patches `no`. The public demo has no Receptionist, so nothing there.

## H. The prompt and tools budget

Today (measured from `scripts/frontdoor.py`): the prompt ~6,000
characters (~1,500 tokens), the eleven tools' declarations ~3,500
characters (~900 tokens), one dynamic variable (`{{kinds}}`, at most 30
"Name: slug" pairs, ~400 characters).

The table, rendered compactly (measured):

| rendering | characters | ~tokens |
|---|---|---|
| every order's `say` and `help`, under its head | 38,800 | ~10,200 |
| every order's `say` alone, under its head | 8,150 | ~2,150 |
| the 13 heads, one line each with three examples | ~1,200 | ~300 |

What ElevenLabs' current docs say (read 2026-11-13; the notes in
`research/laforge-c34/elevenlabs-agents-facts.md`):

- **Tools**: no maximum count, description length or result size is
  stated anywhere (the tools overview, the agents API, a site search). A
  client tool's parameters are a JSON Schema (string, integer, number,
  boolean, nested objects and arrays; `enum` for strings), so `go_to`'s
  views and `text_add`'s `at` can be enums. `expects_response` blocks the
  turn until the page answers; `response_timeout_secs` 1-120 s (ours: 20).
  The client tools page recommends "high intelligence models like GPT 6
  or Claude Sonnet 5.5" for tools.
- **The prompt**: the system prompt is cached as a prefix ("if a value
  changes between turns, the prompt can't be cached, which increases cost
  and latency"); its limit is 2 MB; the prompting guide warns that
  "prompts over 2000 tokens increase latency and cost" and that large
  contexts "reduce accuracy". Ours is ~1,500 tokens: the table in full
  would put it at ~11,700, say-only at ~3,650.
- **Dynamic variables**: strings, numbers or booleans at `startSession`
  (no size stated); they change mid-call only through a tool's
  `assignments`, never from the SDK. So the screen cannot be a dynamic
  variable kept current: it is a tool's answer (`screen_read`).
- **Cost**: the LLM is passed through at the provider's rate on top of the
  plan ("at cost"; Claude and some Gemini 10% more for Vertex regions);
  the calculator (`POST /v1/convai/llm-usage/calculate`) prices a minute
  by `prompt_length`. Starter: $6 a month, **75 call minutes**, then
  $0.08 a minute from prepaid Pay As You Go credit (no overage billing);
  silence over 10 s is 95% off. Tool calls cost nothing of their own.

**Per minute, with tool turns.** Each tool call is one more model request
carrying the prompt, the tools and the history, so the model's part grows
with tool turns and with the prompt. From front-door.md 7's calculator
figure (Haiku 5.5, ~$0.0024 a minute at a 6,000-character prompt) and
scaling by the input carried (an estimate; R1 runs the free calculator at
the new length and reads a real call's `llm_charge`):

| a minute of | prompt as recommended (+600 chars, +8 tools) | every `say` in the prompt | the whole table |
|---|---|---|---|
| talk, one tool turn | ~$0.003 | ~$0.006 | ~$0.02 |
| B's case: three tool turns and the read-back | ~$0.006 | ~$0.012 | ~$0.04 |

plus the plan's minute: inside the 75, nothing more; past them, $0.08. So
on Starter the minute is the cost, the model a tenth of it; the table in
the prompt would double or treble the model's part and slow every turn.
If Haiku 5.5 fumbles B's three-tool chain in R1, Claude Sonnet 5.5 (the
docs' pick for tools; ~$0.019-0.048 a minute by the two price sources) is
one tap on the bar's model picker, already built.

**Latency per turn**: a tool turn is a model request (~0.5-1 s to the
tool call on Haiku-class models) plus the page's work (a search
~100-300 ms on the tailnet; a draft change, a frame) plus the model's
next request. B's three tools and the read-back: ~3-4 s, the agent's
first words ("Opening it.") said in the first.

**Recommendation: no table in the prompt.** The prompt gains ~600
characters: the 13 heads with a few example phrases each (so the agent
knows the breadth), the "computer …" rule (E), and when to use which tool
(on screen: open and change it there; not on screen: `journal_change`).
`console_order` itself is the lookup: an exact `vMatch` first; on a miss
it answers `{error, near}` with the five closest orders (`say` and `help`,
ranked by the question's words as `fdoorManualRank` ranks the manual,
over the live table, never a copy), and the agent tries again or asks him.
A miss costs one extra tool turn (~1 s); a hit costs none. `manual_search`
already returns matching spoken orders (`say`) for how-to questions.
Eight new tool declarations (seven typed and `console_order`: nineteen
tools in all) add ~2,500 characters (~650 tokens). The
table in full would cost ~10k tokens on every turn; say-only, ~2k on
every turn, to save one turn on a miss.

## I. Slices

Estimates are an engineer's minutes to a committed, tested slice.

- **R1's bar, minimised** (the captain's addendum of 13 Nov ~19:45: "make
  it so i can minimise the receptionist somehow so it does not consume
  space in the ui when i want to edit entries"). The bar (`#fdbar`) has two
  states, open and minimised. Minimised it is a chip in the bottom-right
  corner, the same element with its rows folded away: the lamp, the state
  word and, while a tool runs, its one line (`#fdline`, cut to one line),
  so he still sees what it is doing. A tap on the chip opens the bar; the
  open bar's minimise button (a chevron drawn by borders, ui-rules.md's
  icons) folds it again. End call stays on the chip as a small ✕ of its
  own, 44px on a phone: chosen over a long press, which nobody finds and a
  screen reader cannot reach. On a phone the chip sits over the list's foot
  and the editor's toolbar, clear of New and of the editor's Save (both
  measured by `frontdoor_ui.py`); on a desk the same corner.
- **When it folds and opens by itself.** It folds when the Receptionist
  opens an entry or puts something into one (`entry_open`, `text_add`,
  `field_set`): the entry is what he is looking at, and the held draft's
  strip carries Save and Undo, so the bar is not needed for the edit. It
  opens by itself only when something waits for his tap on it: a drafted
  message's Send and Cancel, "Call again" or Retry after a call broke off
  (R2 adds the Run chip). "saved #id" is a toast either way. His own tap
  wins over both until the next of those events.
- **Kept per device** (`lcars.fd.mini` in localStorage, as the panes'
  folds are): a screen state, not a setting, so not the `front_door`
  entry. With no tap of his yet, a phone shows the chip while an entry is
  open in the editor and the bar otherwise; a desk the bar. Spoken:
  "computer, minimise the receptionist" and "show the receptionist" (hide,
  expand, away, back), after the call too while the chip or bar is up; in
  a call the console's microphone is held, so the page reads the same two
  phrases from his own transcript (`fdoorHeard`, never a `[ship]` text)
  and does them, with no new tool. Each change morphs in a short
  transition (the motion switch and reduced motion stop it).

- **R1 as built** (what differs from the plan below): the strip lists
  the held changes and its facts are spans (rule:dots), not a dotted
  string; `entry_open` and the edits close a dialog over the editor (the
  chats a call was started from), since he asked to see it; `text_add`
  and `field_set` refuse a new, unsaved entry (`journal_create` makes new
  ones) and a kind the front door may not write, and save his own
  unsaved typing first ("try again in a moment") rather than hold it;
  `due` is a task's only, set as the date grammar's chip and written with
  the save; `tags` adds, never removes; a held draft kept by a door out
  stays `lcars.draft` until Restore (`st.heldKept`), and Restore holds it
  again (no autosave). `journal_change` on the clean open entry refreshes
  the form after it writes. The saved change's Undo is the write list's
  guarded PATCH of the columns the save sent.

- **R2 as built** (what differs from C, E, F and the plan below): the
  class is on the table's heads, each row taking its head's unless it
  names its own (`vFdOf`; of 502 rows 272 `go`, 35 `edit`, 115 `ask`, 80
  `no`), and `check.py` holds the four and 64 `no` rows by name. Orders
  whose `fn` writes at once are `ask`, though C's table names some `edit`:
  "start the timer" (`voiceWatch` saves), "due …", "clear the due date"
  and "remind me" (CalDAV), "apply the title" (`ytApply`). The
  microphone's own orders (dictation, "stand down", a language) are `no`:
  the call holds the microphone (E). "The deck" is `ask`: leaving the
  console ends the call. His own "computer, <order>" (`fdoorOwnOrder`,
  read from his transcript by `fdoorHeard`) is his word for an `ask` order
  only while it is his latest words; a `no` order stays a Run button even
  then. While a Secret entry is open a non-`go` order is refused with no
  Run button ("that order cannot run now"; an edit, "no entry is open"):
  "read aloud" on the Secret entry could otherwise be tapped into the
  call's microphone. While held changes wait, `edit` orders run and only
  the `go` and `ask` orders that keep him on the entry (`FDOOR_STAY`). An
  `edit` order's held change keeps the whole form's values for Undo (an
  order may set several fields) and its `fn`'s own `VUNDO` snapshots are
  taken out with it. Speech is caught in `ttsCatch` (`ttsSpeak` keeps the
  words; `ttsApi` answers while it catches, so a browser that cannot speak
  still gives them), and while a call is live `ttsSpeak` and the chats'
  `sayOn` say nothing. The answer is `{order, class, ran, held?, said?,
  screen}`; a miss `{error, near: [{say, does, class}]}`; a waiting order
  appears on the bar (`#fdruns`: "Waits for your yes" or "For your tap",
  **Run** and **Drop**, at most three), the bar opening for it, a tap
  telling the agent by a contextual update; spoken: "run the
  receptionist's order", "drop the receptionist's order". The prompt
  gained 594 characters (the heads, the "computer" rule, the near list,
  the yes and the tap), the tool ~670. R1's polish in the same slice: the
  strip's change list wraps under its heading (three lines at most; the
  phone's 390 px had cut it to "t…"); the desk's chip is one row and sits
  over the text's lower corner, 164 px up, clear of the media bar
  (`frontdoor_ui.py` now fails on any control on top under the chip); the
  manual's found line quotes each heading after "found in the manual".

- **R3 as built** (what differs from G and the plan below): the deck
  hands `DVCMDS` to the console at every load of its frame
  (`deckOrdersGive` on `cframe`'s load, `window.lcarsDeckOrders`, kept as
  `fdDeck` in the console and taken only inside the deck's frame);
  `console_order` matches `vPhrases([...DVCMDS, ...VCMDS])` there
  (`fdoorPhrases`, `vMatch` given the list; rebuilt when `VPHRASES` is),
  and the near list ranks the deck's rows too, under "the deck: <head>".
  `DVCMDS`' classes are on its four heads, all `go`: what walking, the
  hand and the pins write is the deck's own `space` row (where he stands,
  the hand, the pins), as every step does, never an entry of his. The
  rows that name their own: "architect", "read it" (as the console's
  "read aloud"), "start a log" and "finish the log" (the call holds the
  microphone) `no`; "leave the deck" `ask` (it ends the call).
  `deckboot.js` holds the four and the `no` and `ask` rows by name.
  `lcarsDeckWhere()` answers `{deck, room, sheet, view, console}` (the
  room by his name for it, `hereName`; the view walking, map or star
  chart; no pad, entry or title); `screen_read` adds `surface: "deck"`
  and it, and with the console out of sight answers only that. `entry_open`
  and `go_to` raise the console sheet with `lcarsDeckConsoleUp` (the
  rooms' way: the sheet showing the console as it is, the entry already
  selected) rather than `lcarsDeckOpenEntry`, which would select it a
  second time. `go_to` matches its view's phrase in `VPHRASES` alone,
  so "journal" (`close`) is never the deck's "close". The R2 rules hold
  for the deck's orders unchanged: a Secret entry open, only `go`; held
  changes waiting, only `edit` and `FDOOR_STAY` (no deck order is in it).
  No push: the tools and the prompt did not change.

- **Routines by voice as built** (the captain's order of 2026-11-18, after
  routines.md's slices A-F): a typed tool, `routine_draft(lines, name)`,
  not a `console_order` form, since the routine's lines are many and
  free and the answer is the read-back, not a phrase's outcome. The page
  keeps only the routine's lines (`name rrule at check if do by baseline`;
  anything else would be saved as the routine's notes, unseen on the
  sheet, and is dropped and counted), opens `rtSheet({text, draft, fd})`
  filled (`fdoorReveal`, `fdoorDeckUp`: in the deck the console sheet
  comes up), folds the bar to its chip, and answers the sheet's own
  read-back in words (`rtReadOf`, which `rtReadHtml` now draws, so he
  hears what the sheet shows), `rtProblems` and his lists (`his_lists`:
  the task_<list> kinds of his plain rows; a `his:` list not among them
  is a problem, never a new kind guessed). Refused with a Secret entry
  open or the vault unlocked, while held changes wait, and over his own
  sheet (`rtSheetUp() && !rt.sheet.fd`). Saving is unchanged: "approve
  the routine", an `ask` row, now with `fdAfter` (his yes, or his own
  "computer, approve the routine", counts only after the latest draft's
  seq, and a waiting approve is dropped by a new draft) and `fdAnswer`
  (`saved`, `id`, `result` in words, from `rtSave`'s returned outcome,
  `rt.saved`); the bar's Run and his taps on the sheet's Approve and
  Cancel are told to the agent. **One fix found on the way**:
  `rt.sheet` and the sheet's markup outlive a Cancel, so "approve the
  routine" said after one could save the cancelled sheet; `rtSheetUp()`
  also asks that the dialog is up. On a phone the drafted sheet has room
  under its foot (`#rtsheet.rtfd`), so the end of its scroll brings the
  read-back and Approve above the chip. The prompt gained a "# Routines"
  section (~1,050 characters: the grammar, `youtube:@handle`, the free
  words before `about "..."`, `his:` lists, never "saved" before the
  answer says so), the tool ~740. **Needs `push --apply`** after its
  deploy.

- **R1. The open entry by voice** (~45 min). Tools `screen_read`,
  `entry_open` (id or query; one hit opens, two or three listed),
  `text_add` (text, `at`: end, caret, a new line or a new bullet),
  `field_set` (title, kind, done, start, end, due, tags, value: through
  `voiceTitle`, `voiceKind`, `voiceDone`, the date grammar's setters, the
  tag chips' add), `entry_save`, `entry_close` (held changes kept as the
  device's draft), `go_to` (the console's views by name, an enum);
  `journal_undo` widened to held changes. The held draft (`st.held`,
  autosave skipping it, the strip, the leave rule). `frontdoor.py`'s
  TOOLS and the prompt's lines; the manual's Receptionist chapter.
  Tests: the behaviour suite's front door section with the stand-in SDK
  (B traced end to end: the entry opened, the line and the toggle held,
  the fake clock past autosave and no PATCH, `entry_save` refused before a
  yes and after a `[ship]` "yes", saved after his; the strip's **Save**
  tap; `entry_open` refused while held; a door out keeping `lcars.draft`;
  `journal_undo` back through a held then a saved change); D's leak test;
  `test/frontdoor_ui.py` in Chromium at 393 and 1280, B through the
  stand-in, the strip in the screen, `--shots`; `targets.py` and `axe.py`
  for the strip (the screens stage); `check.py`'s `FDOOR_TOOLS` hold.
  **Needs `push --apply`** after its deploy.
- **R2. Every order in his words** (~40 min). `console_order(phrase)`;
  the `fd` class on every `VCMDS` row (`go` and `edit` marked, `no` on the
  crew's and chats' and speaking orders, the rest `ask` by default); the
  near list on a miss; the bar's chip with **Run** for `ask` and `no`;
  speech caught while an order runs; the prompt's heads and "computer"
  rule. Tests: a stand-in agent through each class (a `go` runs, an `edit`
  held, an `ask` refused then run after his yes and not after a `[ship]`
  one, a `no` a chip only); the same `fn` reached as by `voiceHeard`; a
  miss's near list; D's leak test with every class and "read aloud";
  `check.py`: every `fd` one of the four, the `no` list held by name.
  **Needs `push --apply`** after its deploy.
- **R3. The deck** (~30 min). `lcarsDeckOrders` at boot, `DVCMDS`' `fd`
  classes, `lcarsDeckWhere` for `screen_read`, `entry_open` raising the
  console sheet. Tests: `deckboot.js` (the table registered, every
  `DVCMDS` row classed), `frontdoor_ui.py`'s deck case. No push (the
  tools do not change).

**Who pushes**: as for slices 1 to 6, the engineer who built the slice
runs `scripts/frontdoor.py push` (the dry run, shown in the report) and
then `push --apply` from the live checkout after its deploy, on Number
One's go. The captain's tick is needed once, now (question 12), since this
lets a model change his console and his entries on his voice; R1 and R2
then each push on Number One's go. Until a push, the page's new tools are
registered but the agent does not know them: nothing breaks.

## J. Questions for the captain (one ask)

1. **The shape?** (c) seven typed tools plus `console_order` for the
   rest; (a) `console_order` alone; (b) typed tools alone.
   **Recommended: (c)**: saving needs its own tool and gate, and the long
   tail one generic door.
2. **What the Receptionist puts into an entry on screen is held unsaved
   until his yes or tap?** Held (autosave off for it, a strip with Save and
   Undo); or saved at once like his own typing. **Recommended: held**:
   nothing saved without his word.
3. **A compound order's save needs one more "yes" after the read-back?**
   Yes; or his first sentence ("...and save it") counts. **Recommended:
   the read-back**: the entry's text came after his words.
4. **Leaving a held draft** (his tap out, the call ending): kept as the
   device's draft with Restore, the entry as last saved; or saved, as the
   editor's "leaving saves". **Recommended: kept, not saved.** *Unsure*:
   it is the one place the editor would act differently from today.
5. **His own keystroke in a held draft takes it over** (the strip goes,
   autosave as always); or the strip stays until Save. **Recommended:
   takes it over.** *Unsure*: he may type without noticing the strip.
6. **`console_order`'s classes** `go`, `edit`, `ask` (the default), `no`?
   Or every order but `go` asks first. **Recommended: the four.**
7. **The `no` orders** (the crew's and chats' sends, answering a
   question, the code view's Ask and Change, the queue's edits, the
   architect, ask and navigator, read aloud) as a chip for his tap; or
   refused with no chip. **Recommended: the chip.**
8. **"Computer, ..." said mid-call** run as said through
   `console_order`; or treated as any other words. **Recommended: run as
   said**: his strict phrases keep working in a call.
9. **The orders' table**: not in the prompt, a miss answering the five
   nearest; or every `say` in the prompt (~2,150 tokens a turn); or the
   whole table (~10,200). **Recommended: not in the prompt.**
10. **An order that speaks** (the time, status): its words returned to
    the agent to say, the console's own voice silent in a call; or both
    voices. **Recommended: the agent says it.**
11. **The deck's orders reachable through the call** (the deck's table
    registered at boot; the console sheet raised to open an entry); or
    the call the console's only. **Recommended: reachable.**
12. **Your tick for the agent's two pushes** (R1's and R2's tools and
    prompt, `frontdoor.py push --apply` after each deploy on Number One's
    go)? **Recommended: yes**, once, for both.

## Sources

- `lcars-ui/index.html` (main 0.408.22): `VCMDS` 42042-43215, `vTry`
  43258, `vMatch` 43308, `voiceHeard` 43336, `voiceBare` 43410,
  `voiceField` 43476, `voiceType` 43517, `voiceUndo` 43622, `voiceGo`
  43680, `voiceOpen` 43703, `voiceTitle` 43713, `voiceKind` 43731,
  `voiceDone` 43760, `voiceSearch` 43768, `markDirty` 17347,
  `armAutosave` 20705, `leaveEntry`/`saveAway` 20368/20993,
  `lcarsDeckVoice` 34363, `FDOOR_TOOLS` 63539, `fdoorOpen` 63711,
  `fdoorTool` 64127, `fdoorHeard` 64349, `fdoorMayChain` 64370.
- docs/design/front-door.md (3, 4, 6, 7, 11), editor.md (P2),
  voice-quick-answer.md, voice-live-narration.md.
- `scripts/frontdoor.py`: `PROMPT`, `TOOLS`, `tool_config`, `agent_body`,
  `cmd_push`.
- ElevenLabs (read 2026-11-13): client tools
  https://elevenlabs.io/docs/eleven-agents/customization/tools/client-tools ;
  tool schema https://elevenlabs.io/docs/eleven-agents/api-reference/tools/create ;
  dynamic variables https://elevenlabs.io/docs/eleven-agents/customization/personalization/dynamic-variables ;
  models, caching and pass-through https://elevenlabs.io/docs/eleven-agents/customization/llm ;
  the JS SDK https://elevenlabs.io/docs/eleven-agents/libraries/java-script ;
  pricing https://elevenlabs.io/pricing/agents ; Pay As You Go
  https://elevenlabs.io/docs/overview/administration/pay-as-you-go ;
  language detection https://elevenlabs.io/docs/eleven-agents/customization/tools/system-tools/language-detection
