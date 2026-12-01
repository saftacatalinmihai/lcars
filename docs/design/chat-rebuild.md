# The chat rebuilt: an audit and a rebuild design

Status: **done** (2026-11-30: all eight stages live, the last as
0.434.1; the actuals per stage in 3.1, under the plan; the acceptance
report "The chat rebuild: before (0.427.1) and after (0.434.1), shot by
shot" in Reports). Decided 2026-11-29 (Lt. Mendez; the captain's
decisions of 11:28 ship time in section 4, "Decided": the dock removed,
the rest as recommended; the ADR is `docs/adr/0006-chat-kinds-as-data.md`).
Ordered by Number One on the captain's word of 2026-11-29 10:35: "rethink
this from scratch by completely deleting and redoing the code for chat,
... reducing the total amount of code ... keeping features? less
specialisation per chat type". The four slices of
`docs/features/chat-redesign/spec.md` are paused (chat-redesign stays at
phase h1); this note is what replaces or absorbs them.

Baseline: `docs/design/chat-refactor.md` (October, stages 1-6: one mount,
one renderer, adapters). Brief for the look: Uhura's critique
(`docs/features/chat-redesign/gemini-before.md`) and the spec's "What must
survive" and kill criteria, both kept in force here. Line numbers are
`lcars-ui/index.html` at c82b3372 unless a file is named. "Function lines"
are a function's lines from its `function` to its closing brace in column
0; code lines (growth.py's, comments out) run about 0.78 of them. The
function-by-function tables are in the engineer's research notes
(`research/mendez-c35/rebuild/`, map1, map2 and target); this note keeps
their totals, every class (c), (d) and (e) function by name, and the
branch points.

---

## 0. The answer in five lines

1. The chat is **~10,300 lines** of the page (8,000 code lines; 627
   functions, 8,340 function lines), plus 564 CSS lines. Number One's
   5,800 counted only the `chat*/eng*/dock*/talk*` names.
2. Copy-paste is rare (growth.py: **0.34%** exact clones over both
   pages). The waste is **the kind written as branches** (~220-260 sites
   testing `t.eng`, `t.nav`, `t.role`, `t.person`, `t.arch`, `NO1`) and
   **second copies of whole pieces** (Rooms, two question cards, three
   Deepgram clients, a window manager in the dock, 50 voice wrappers).
3. **The floor, every feature kept: -1,100 to -1,700 code lines** (-14 to
   -21%; -1,500 to -2,200 function lines), CSS -100 to -200, and ~1,200
   more lines leave the chat for a Crew view. Not half: ~4,800 function
   lines (voice I/O, transports, uploads, quotes, recipes, the queue's
   data) are well factored already and a rewrite of them saves nothing.
   Dropping features the captain may not use takes up to ~1,500 more (4).
   **Decided: the dock goes** (-850 against J's -350): with it the
   rebuild is about **-1,800 to -2,450 function lines, -1,400 to -1,900
   code lines** (section 3).
4. **Eight stages**, each a deploy that removes more than it adds; the
   chat is replaced in place, never two chats side by side.
5. **Recommendation: the rebuild, as this strangler, with the four
   slices' criteria riding on its stages** - not a literal delete and
   retype, and not the four slices on today's code.

---

## 1. The map

Classes: **(a)** a feature the captain uses, **(b)** plumbing (transport,
state, routing, rendering), **(c)** a patch for a device quirk, **(d)**
engineer admin that is not conversation, **(e)** dead or doubled.

### 1.1 Where the chat lives

| Block (index.html) | Lines | Code lines | Functions | Function lines |
|---|---|---|---|---|
| the computer (47163-50099) | 2,937 | 2,274 | 136 | 2,311 |
| the chat dock (50629-51405) | 777 | 651 | 57 | 642 |
| voice in the chats, speech queue, hold to talk (51406-53428) | 2,023 | 1,429 | 115 | 1,329 |
| open questions (60667-61487) | 821 | 672 | 51 | 639 |
| engineers: conversation, Queue view, researchers, Rooms (61488-64684) | 3,197 | 2,555 | 194 | 2,567 |
| crew reports (57303-57881) | 579 | 444 | 34 | 424 |
| the navigator (`crsNav*`, `nav*` in "plot a course") | - | - | 17 | 232 |
| elsewhere (`chatDeckLips`, `chatTalkTo`) | - | - | 2 | 16 |
| deck.html: crew you can talk to, engineers | 296 | - | 21 | 182 |
| **all** | **~10,600** | **~8,000** | **627** | **~8,340** |

The deck already frames the console's thread (0.172.0): its own chat code
is persona and the doors Promote, Make Number One and Relieve. One rebuild
of the console covers the deck's talk sheet; the bridge it uses
(`lcarsDeckChat`, `lcarsDeckLips`, `lcarsDeckOrder`, `lcarsDeckOpenEntry`,
`lcarsDeckFocus`) is the contract to keep, and `deckboot.js` and
`deckvoice.py` pin it.

### 1.2 Totals per class (functions / function lines)

| Block | (a) feature | (b) plumbing | (c) quirk | (d) eng admin | (e) dead/doubled |
|---|---|---|---|---|---|
| the computer | 72 / 851 | 55 / 1,290 | 2 / 48 | 0 / 0 | 7 / 122 |
| the chat dock | 26 / 265 | 28 / 349 | 0 | 3 / 28 | 0 |
| navigator | 12 / 179 | 5 / 53 | 0 | 0 | 0 |
| elsewhere | 2 / 16 | 0 | 0 | 0 | 0 |
| voice in the chats | 42 / 631 | 61 / 551 | 9 / 77 | 0 | 3 / 70 |
| crew reports | 14 / 207 | 20 / 217 | 0 | 0 | 0 |
| open questions | 24 / 330 | 26 / 305 | 1 / 4 | 0 | 0 |
| engineers: conversation and admin | 21 / 270 | 27 / 428 | 0 | 39 / 417 | 0 |
| engineers: Queue view | 0 | 1 / 5 | 0 | 40 / 441 | 0 |
| engineers: researchers | 0 | 0 | 0 | 5 / 64 | 0 |
| engineers: Rooms | 14 / 200 | 34 / 515 | 1 / 26 | 0 | 12 / 201 |
| deck: talk and engineers | 7 / 73 | 7 / 56 | 0 | 5 / 38 | 2 / 15 |
| **all** | **234 / 3,022** | **264 / 3,769** | **13 / 155** | **92 / 988** | **24 / 408** |

Read across:

- **(a) 3,022**, of which **288 are not chat** and only live in its
  blocks: Tidy dictation and the editor's ⋯ sheet (`tidy*`,
  `openEdMore`), the ops brief pin (`crewPin*`), the social watch's card
  (`soc*`). They move out; they are not rebuilt. The largest features:
  the dock 270, quoting 290, attachments 189, the navigator's prompt and
  plan revision 170, the captain's pictures 89, row swipe 61, the model and
  reasoning chips 52, Number One's quick answers ~250, the speech queue and
  hold to talk ~600.
- **(b) 3,769**, with ~95 more lines of (d) hidden inside it
  (`chatSheet`'s engineer menu ~35, `chatSheetTap` ~20, `chatChrome` ~25,
  `chatsUp`'s Add engineer foot 8, `chatPaneShow` 6).
- **(c) 155**, all earning their lines (section 2.5): `keepKbTaps` and
  `chatMsgKeepKb` (WebKit keeping the keyboard up on a tap), the iOS audio
  routing (`convRoute`, `convSay`, `convDrop`, `convTake`,
  `chatSayUnlock`, `sayQuiet`), Rooms' one keyboard fix.
- **(d) ~1,080** with the hidden part: the Queue view 441, the thread's
  gauge, ETA, inbox, pin mark, deploy, clear and refresh sheets
  (`engGaugePaint`/`Tap`, `engEtaPaint`, `engInboxPaint`/`Tap`/`Open`,
  `engPinMark`/`Sheet`, `engDeploySheet`, `engClearSheet`,
  `engDeployFollow`, eight pin, six deploy/clear and three
  refresh/dismiss functions), the researchers 64 (`engResearcher*`), New
  engineer (`engNewSlug` 95, `engAdd`), the dock's `dockPrune`,
  `dockDeployMark`, `dockTick`, the deck's `engPromote`, `engMakeNo1`,
  `engRelieve`. CSS: 47 lines (gauge, ETA, pin, inbox, researchers, Code
  button).
- **(e) 408**:
  - dead: `sayAloud` 51934 (only test/speech.py calls it), `rmNewAsk`
    64215 (no caller); `convSetMode` 52433 is called only by deck.html;
  - doubled: **two picture pipelines** - `engImgHtml/Get/Trim/Load/Fill/Open`
    (48174-48280, ~110) draw the same `.chimgs > .chimg` box as
    `chatFilesHtml` + `chatImgLoad` and differ only in the source (an
    object URL fetched with the engineer key, a 32-entry cache, lazy); three
    ways into the lightbox (`chatLightTap`, `engImgOpen`, `rmLightTap`);
    `chatMediaSend` doubles `mediaUploadSend` 8320; the deck's own
    `engKey`/`engApi` double the page's;
  - **Rooms, a second chat**: `rmLogPaint` re-implements `chatLogPaint`
    (its comment says so), `rmMsgHtml`/`rmPendHtml` the bubble and its
    sending mark, `rmFile*` the file wiring, `rmLightTap`, `rmListShell`,
    `rmRoomShell`, `rmKey`/`rmInput`/`rmSendBox` the composer; `rmSend`
    copies `engSend` line for line.

Doubled but counted in (a)/(b) (the target's second copies): **three
Deepgram stream clients** (dictation `dg*` 46187-46610, push-to-talk
`ptt*` 52067-52317 whose `PTT_WORKLET` is `DG_WORKLET` renamed, conversation
`convOpen`/`convHear`); **two question cards** (`engAskHtml`/`engCard`/
`engAskPress`/`engAskSend` against `oqQHtml`/`oqMultiHtml`/`oqOneHtml`/
`oqChoose`, the same `.oqc` chips); **two speak paths** (`chatSayFeed` 43
for the stream, `chatEngSpeak` 78 for the poll); three read-mark stores
(`engSeen`, `crewMarkRead`, `rmSeen`); four "earlier" mechanisms
(`engEarlier`, `dockMore`, `crewLogMore`, Rooms' `RM_PAGE`); five finders
for a spoken name (`engFind`, `crewFind`, `engPinKnown`, `rmSaid`,
`dockOpenSaid`/`chatTalkTo`; the "this engineer" regex copied at 64438,
64554, 64627); three badge functions for one row (`chatRowHtml`,
`engRowHtml`, `dockBadge`); two autogrows (`oqGrow`, `chatGrow`); two tool
labels (`engToolWords`, `chatToolLabel`); the dock's window manager
(`dockLayout` measures the voice HUD, the tape deck and the front door's
bar and folds windows into "+n more").

### 1.3 The CSS

492 rules in 564 lines (2096-6412): **(a) 291** (the dock 62, files 46,
voice 46, recipes 22, standing instructions 22, pictures 18, quote 15, the
question card 15, ship lines 14, the model chip 13, quick answer 10, the
context card 8); **(b) 226** (the pane's frame 86, the list 75, the log 46,
sheets 19); **(d) 47**; **(c) ~13** inside the plumbing (the Duo's
viewport segments 7, landscape `max-height:420px` 5, `dvh` 1). Kind-
specific: `.chav.k-*` (6), the deck's `.solo` (7), the navigator's
`.embedded` (4), the dock's `.dkwin` overrides of the pane (24 rules).

### 1.4 The voice orders

VCMDS has ~131 orders reaching a chat (~313 lines). **47 `…Said`
handlers** (381 lines) plus 8 order helpers (~90) belong to the chat. All
but five do the same four steps: open the view if shut, resolve the target
("this engineer", a name, a room, the first card), refuse with a toast,
call the button's function. Only `oqSaid` (a number and free text),
`rmInSaid`/`rmTellSaid` (a name and a message), `queueJobSaid` (the
possessive) and `chatTalkTo` (an engineer, else a role) are real code.

### 1.5 Where kinds specialise: the branch points

~220-260 sites (a grep of `t.eng`, `t.role`, `t.nav`, `t.person`,
`t.arch`, `=== NO1`, `chatSolo()`, `inDeck()`): the engineers block 95 (72
eng, 21 Number One), the computer 85 (`chatSend` alone 9), hold to talk
46, the dock 13, the code view 13, crew reports 6, voice 4. By what they
decide:

| Decision | Sites (examples) |
|---|---|
| Who it is: title, initials, colour, placeholder, voice | `chatTitle` 48537, `chatKind` 48535, `chatPlaceholder` 52762 (6-way), `chatWho` 52772, `chatFeatPaint` 52754, `crewChatLabel` 57642 |
| How it sends | `chatSend` 48829 (eng → `engSend`; role/person `pre` 48909; nav brief 48917 and `sid` dropped 48932; arch freeze and shot 48815, `archBody` 48924; person's deck order 48845; `instrTyped` 48851; recipes 48916), `talkHost.send` 51991 (CONV_NOTE, quick answers for eng) |
| What it takes | `chatTakesFiles` 47851 (not nav or person), `chatTakesRecipes` 50161 (computer, role) |
| How it is kept | `chatSave` 47247 (eng never), `chatComputer` 47223 and `chatNewThread` (computer only many) |
| Its model and stop | `chatChrome` 48439, `chatModelSet` 49125, `chatEffortSet` 49140, `chatStop` 49078 (abort or Esc to their screen) |
| What New does | `chatNew` 49087 (thread / reset), `engClear` 64415 |
| How it speaks | `chatSayFeed` 52864 vs `chatEngSpeak` 52935 vs nav's `ttsSpeak` 48958; hush on stop for eng only 52810 |
| Its extras | the question card (`engCard` 62729, eng only), quick answers (`quickWanted` 53210, Number One only), the inbox (`engInboxPaint` 62852), past and researcher views (48418, 63086, 63154), Code (49885, not Number One), a role's reports in the log (`crewLog` 57758) |
| Where it opens | `dockOpen` 51110, `navOpen` 57062, `crewChat` 57652 (Number One / engineer / role), `lcarsDeckChat` 35750, `rmDeckUp` 63533 |
| On the list | nav while its course exists 48571, eng from `eng.list` (`engRowsHtml` 61672: Number One first), dock `!t.nav` 50762, Number One cannot be pinned 64493 |
| Refusals | ~12 toasts "only in an engineer's thread": 62891, 62903, 63073, 63080, 63087, 64360, 64449, 64438, 64554, 64627, 53016 |
| Rooms and Number One | 63307, 63348-63351, 63476, 63752 ("no1" mapped to the main room) |

Every one becomes a field read in the kind record (2.1).

---

## 2. The target

One conversation: a **kind is a row of data**, a thread is `{kind, id,
...}`. One store, one send through one of two adapters, one renderer, one
mount (full view, split, course tab, deck frame are modes of it; the dock
box was one, and is gone: section 4, "Decided"),
one composer whose question card is a state, one list with one badge, one
picture type, the voice orders as table rows. Engineer admin leaves for a
Crew view. The server, the transports and `engineer.py` do not change.

### 2.1 The kind record: `CHAT_KINDS`

Identity: `cls`, `initials`, `title`, `section`, `empty`, `status`,
`placeholder`, `voice`, `filesWhy`, `more` (the ⋯ sheet's rows), `swipe`.
Abilities: `adapter` (stream / poll), `keep`, `many`, `context` (none /
once / every), the hooks `body`, `before`, `live`, `after`, `speaks`
(stream / poll / tts), `files`, `recipes`, `instr`, `model` (chat / eng /
none), `stop` (abort / key), `fresh` (thread / reset / clear), `question`,
`quick`, `queue`, `earlier` (server / local), `views`, `code`, `crew`,
`unread` (count / seen), `home` (chats / course / deck),
`listed`, `extra` (rows woven into the log), `senders` (many voices).

| kind | adapter | keep | many | context | files | model | stop | fresh | card/quick/queue | earlier | home | hooks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| computer | stream | yes | yes | none | yes | chat | abort | thread | -/-/- | local | chats | - |
| role | stream | yes | one per role | once | yes | chat | abort | reset | - | local | chats | `extra`: its reports |
| nav | stream | yes | one per course | every | no | chat | abort | reset | - | local | course | `body`, `after`, `speaks: tts`, `listed` |
| person | stream | yes | no | once | no | chat | abort | reset | - | local | deck | `before` (the deck's order) |
| arch | stream | yes | one | once | the shot | chat | abort | reset | - | local | deck | `before`, `body`, `live`, `after` |
| eng | poll | no | no | none | yes | eng | key | clear | yes/no/yes | server | chats | `views`, `code`, `crew` |
| no1 | poll | no | no | none | yes | eng | key | clear | yes/yes/yes | server | chats | eng's row with seven cells changed |
| room | poll (rooms source) | no | yes | none | yes | none | none | - | -/-/yes | local | chats | `senders`, the To picker |

An old `lcars.chats` record with no `kind` gets one derived from its flags
on read (nav, role, person, `arch`, else computer); nothing migrated in
storage.

### 2.2 The adapters

```
adapter = { send(c, u, opts) -> {state: delivered|queued|failed, why},
            stop(c), open(c), close(c), msgs(c), earlier(c),
            status(c), setModel(c, v), setEffort(c, v), answer(c, q, ans) }
```

- **stream** wraps, verbatim, `chatPost`, `chatEvent`, `chatWork`,
  `chatSpoken`, `chatCites`, `chatAnswered`, `chatLocalTime`, the abort.
- **poll** wraps, verbatim, `engApi`, `engPoll` (its session-changed reset
  untouched), `engFold`, `engMsgs`, `engFrom*`, `engKeyPress`,
  `engSpokeFast`, `engEarlier`'s fetch, the model, effort and answer POSTs.
  **Rooms are the same adapter** reading `rmPoll` + `rmIndex` + `rmItems`
  and sending `/say` with a `thread` (~25-40 lines of glue): no third
  adapter. The front door is a call, not a thread, and stays its own.
- The one send draws the optimistic bubble ("sending…") before calling
  the adapter, so neither adapter draws (the spec's CO-7 falls out).

### 2.3 The pieces: what each replaces, what it costs

Function lines. "Kept" is moved verbatim, not rewritten.

| Piece | Replaces | Kept verbatim | New: the floor (low-high) |
|---|---|---|---|
| A. `CHAT_KINDS` | the branches of 1.5 | - | 110-140 |
| B. store, unread, one read mark | 186 (`chatThread`…`engThread`, the three seen stores) | 11 | 110-150 |
| C. one send + adapter glue | 303 (`chatSend` 172, `engSend`, `rmSend`, `chatRetry`) | the transports | 160-230 |
| D. chrome and paint | 199 (`chatChrome`, `chatMountDraw`, `chatStatPaint`, `chatFrame`) | ~20 | 110-150 |
| E. the question card as a composer state | 142 (`engAsk*`, `engCard`, `oqQHtml`/`Multi`/`One`) | 10, `oqParse` | 70-100 |
| F. the inbox as queued bubbles | 86 (`engInbox*`) | - | 25-45 |
| G. renderer: a sender line, report rows, one `logEarlier` | 133 (`rmMsgHtml`, `rmLogPaint`, `crewLog*`, `dockMore`) | 454 (`chatMsgHtml`, `chatLogPaint`, markdown) | 40-60 |
| H. one list, one `convBadge` | 202 (`chatRows`, `engRowHtml`, `dockBadge`) | 128 | 80-120 |
| I. the mount + a `LOG_TAPS` table | 283 (`chatPaneWire` 109, `chatPaneInner`, `chatsUp`) | - | 170-220 |
| J. ~~the dock as a bounded CSS row~~ **the dock removed** (decided) | 548 (46 `dock*` functions) and its orders, CSS and doors | the live grow and tail (the full view's own) | 0 |
| K. Rooms as a kind | 338 (the Rooms page's shell) | 291 (Rooms' data) | 30-60 |
| L. one picture type `{src or fetch}`, one lightbox | 203 (`engImg*`, `rmFile*`, three lightbox doors) | 292 (uploads) | 70-100 |
| M. the voice table (`in:` guard, one `convByName`) | 423 (the `…Said` wrappers 370, finders 53) | the VCMDS lines | 135-205 |
| N. routing (`convOpen`, `kind.home`) | 169 | `pushes`, `writeState` | 80-110 |
| O. device patches | 0 | 53 | 0 |
| P. the Crew view (the Queue view grown) | 94 (gauge, ETA, pin painting, admin sheets) | 747 (Queue, researchers, admin calls) | 60-90 |
| Q. the ⋯ sheet from `kind.more` | 224 (`chatSheet`, `chatSheetTap`, the model and effort setters) | - | 120-160 |
| R. voice I/O | 13 (`chatWho`) | 1,280 | 0-5 |
| S. recipes, quotes; T. deck.html | 0 | 365 + 262; the deck's persona code | 0 |
| **all** | **3,546** | **~4,800** | **1,500-2,145** |

Net **-1,400 to -2,045 function lines**, about **-1,100 to -1,600 code
lines**, plus **-100 to -200 CSS** (`.dkwin`'s overrides, Rooms' own,
the badges). Not in the table, and built in stage 5 (voice): **one
Deepgram stream client** for dictation, push-to-talk and conversation
(`dgOpen`/`dgWire` with `{params, onFinal, onUtterance}` per use; `ptt*`'s
and `conv*`'s socket code go), **-120 to -170** more. With it, everything
with every feature kept comes to about **-1,500 to -2,200 function lines,
-1,100 to -1,700 code lines**; section 3's stages add up to the same.

**Superseded by the captain's decision (section 4): no dock; stage 1
removes it.** What J proposed, kept for the record: the dock without a
window manager: `#dock` a fixed flex row with
`overflow-x: auto`, each window a 340px item holding a mount; minimised a
class; the list panel one more item; what `dockLayout` measured (the voice
HUD, the tape deck, the front door's bar) becomes `--dock-left`, set by
those three as they show. Kept: `lcars.dock`, every dock order, B, the
poll for an unfocused window, the tail window and live grow, unread, the
Escape chain (built here: window → list → pill). Lost: the focus-ranked
fold into "+n more"; the row scrolls instead. The captain's call (4).

### 2.4 Out of the chat: the Crew view

The Queue view grows into a Crew view: a card per engineer (seat, ETA,
gauge, branch, pin, deploy, roll back, clear, refresh, dismiss,
researchers, past conversations) driven by one action table `{verb, label,
confirm, api}`, one confirm sheet, one `engApi` call, one system line in
the thread (`engLineRun`). `+ New engineer` is there. The thread keeps
only conversation: the header's name, status line and CTX, the card, the
composer, Stop. Every voice order stays, its row pointing at the same
function. The deck's Promote, Make Number One and Relieve stay the deck's
doors (they are where a person stands), calling the same table.

### 2.5 What cannot shrink

| Patch | Lines | Why |
|---|---|---|
| `keepKbTaps` | 28 | WebKit: `preventDefault` on a touch's `pointerdown` keeps the keyboard up but cancels the click; Send did nothing while typing (docs/qa/chat.md A) |
| `chatMsgKeepKb` | 20 | the same for a tap on a message while typing |
| the file picker opened synchronously in the tap | 0 | iOS opens it only inside the gesture |
| Enter as a new line on touch, `enterkeyhint` | 3 | no Shift+Enter on a phone |
| the page-wide drop guard | 15 | a dropped file otherwise replaces the app |
| `fieldFocused()`/`kbShy()` before a late focus | rule | keyboard.py |
| scroll-to-end by ResizeObserver, live grow | 50 | perf's `chat-thread` (the dock's `dock-stream` and `dock-scroll` go with it, stage 1) |
| `lcarsDeckFocus` | 8 | the deck's keys landed on the frame's body (QA 2026-10-13 #3) |
| the list mounted under the thread; replace-only in the deck | ~10 | Safari's back swipe shows a snapshot of the entry below |
| the 400ms settle on a new question; never "Always allow" | 5 | one double tap, one answer; H1 |
| the iOS audio routing | ~77 | earpiece, speaker, unlock: device behaviour, not ours |
| 16px fields, 44px targets, `dvh` | CSS | keyboard.py, targets.py, duo.py --gate |

---

## 3. The stages

A strangler in place: each stage replaces one layer of the one chat and
deletes what it replaced in the same deploy. There is never a second chat
beside the first, so "the old screen gone at the stage's end" holds at
every stage. Each is net 0 or less (the growth gate's refactor rule).
Uhura's findings ride on the stage that rebuilds their piece, so the
spec's criteria (ID-, CO-, LA-, TU-) are built once, on the new spine,
instead of on today's code.

Every stage: `make check` is not needed (no C); `run.sh` in full; the
named heavy checks as jobs; `qa_chat.py --engine webkit` on every stage
that touches the mount or the composer (the only check of `keepKbTaps`);
the manual's chat page when a label moves. tests.js names ~250 chat
internals over ~1,166 lines: every rename moves its checks in the same
commit, assertion for assertion, none dropped.

| # | Stage | Net (function lines) | Tests that move or die | Unpinned risk, and the check written first |
|---|---|---|---|---|
| 1 | **The dock removed** (decided, section 4): the window manager and everything that is only the dock go - `#dock`, `.dkwin`, `.dklist`, the dock CSS block (~80 lines), the B key (KEYS and the palette's three dock rows), `lcars.dock` (left in a device's storage, never read; no migration), the header pill's dock branch (`#bChat` opens the chats view at every size), the dock's nine voice orders (`dock*Said`: talk-to, minimise, close, restore, full, show, hide, next, into) and `dockKey`, `dockFm`/`dockHas`/`dockOpen` called from the quote, the save, the send and "next unread", perf's `dock-stream` and `dock-scroll`, buttons.py's `dock_pass` and its `#bChat` dock branch, the manual's "The chat dock, at a desk". The desk shows the chats view instead, its split at 1100+ as the tablet's two panes already do from 600 (`.chlistp` 260-340px beside the thread); nothing floats. Kept, in the full view: quick answers, the quote handle, Open questions' 10-second hold. The dock's own live paint (`dockTail`, `dockLiveCut`, the mount's `dock` mode) goes; the full view's paint and scroll are untouched. The spec's LA-4, LA-5, LA-6 and the dock's Escape-chain patch die with it | -750 to -850 (and CSS -80 to -110) | perf's two dock scenarios die (`chat-thread` holds the stream and the scroll in the full view); buttons.py's dock pass dies, its line "no `#dock` at a phone's size" becomes "none at any size"; back.py's, editor.py's, chatshots.py's and tests.js's (~84 lines) dock checks die or move to the full view, each named in the commit; rules.py's dock `until=` mark and audit.py's and changed.py's dock names go | the desk's Chats over the journal it was written beside: a tests.js line, first (5.1) - at 1280 Chats opens `.dlg.chats` with list and thread side by side, nothing floating, B doing nothing; Escape giving the page back with the focus where it was, and an answer streaming meanwhile counted unread on Chats, held by the chats view's checks today; "next unread" at a desk opens the full view (a tests.js line, first); a file dropped on the page with the chats shut is not lost (the page-wide drop guard; a tests.js line, first) |
| 2 | **Kinds and store** (A, B): `CHAT_KINDS`, `kind` on every thread, the if-chains of `chatPlaceholder`, `chatWho`, `chatFeatPaint`, `chatComputer` and the ~12 refusal toasts read the table; the dead (`sayAloud`, `rmNewAsk`, `chatMediaSend`, the deck's `engKey`/`engApi`) go | -40 to -90 | tests.js: one check per kind row; speech.py loses `sayAloud`'s; deckboot.js unchanged | old `lcars.chats` records (no `kind`, a `person` named arch): a tests.js line per old shape, first |
| 3 | **One send, two adapters** (C, F): `chatSend`/`engSend`/`rmSend` → `kind.adapter.send`; the inbox as queued bubbles; CO-7 (the sending mark), CO-8 (a failure in words), CO-9 (Retry) | -110 to -180; **revised to -30 to -75** from today's code (5.3, "Net") | tests.js's send, queued and pending checks onto the adapter; qa_chat (webkit), questions_ui, rooms_ui, architect.py --round-trip | the architect's patch before the answer ends (`live` per delta): architect.py today is outside run.sh - a tests.js line on the hook, first |
| 4 | **Mount, chrome, card, sheet** (D, E, I, Q): one mount, `LOG_TAPS`, the question card as the composer's state (CO-4: one field, one Send), the ⋯ sheet from `kind.more`; CO-1..CO-6, ID-2, ID-6, ID-7 | -200 to -300; **revised to -15 to -72** (about -13 to -65 code lines) from today's code (5.4, "Net"); **actual -4** code lines (4a -52, 4b +45, its fixes +3) | keyboard, targets, axe, duo --gate, qa_chat (webkit), perf `chat-thread`; questions_ui's card checks rewritten to the composer state | `keepKbTaps`'s selector list: qa_chat webkit only - a tests.js line asserting Send, ⋯ and the chips are in it, first |
| 5 | **List, routing, voice** (H, M, N, one Deepgram client): one list, one `convBadge`, one finder, the `…Said` wrappers become VCMDS rows; ID-1, ID-3, ID-4, ID-5, ID-8, ID-9 | -350 to -500; **revised to -125 to -255** (about -105 to -215 code lines) from today's code (3, "Re-estimate"); **5.5: -125 to -230 code lines** in four deploys; **actual -68** (5a +9, 5b with the outbox guard -40, 5c +12, 5c's fixes +11, 5d -60) | back.py, buttons.py, deckvoice.py, ptt.py, speech.py, e2e.py; tests.js's `vMatch` checks unchanged in meaning | an engineer first met counted as read (the `seen` seeding): a tests.js line on a fresh device, first |
| 6 | **Rooms as a kind** (K, G's sender line): the Rooms page folds into Chats; its route lands in the list | -250 to -330; **revised to -150 to -260** (about -130 to -220 code lines) (3, "Re-estimate"); **from the actuals: -60 to -140** ("The floor from the actuals"); **5.6: -70 to -155, plan -100**, in two deploys (6a the spine, 6b the fold) | rooms_ui.py moves to the Chats mount; back.py | "in X's conversation ›" and the misaddressed mark: rooms_ui has them - keep both lines |
| 7 | **One picture type** (L): `engImg*`, `rmFile*` and the three lightbox doors go; TU-4, TU-5, TU-6 | -100 to -140; **revised to -30 to -60** (about -25 to -50 code lines) (3, "Re-estimate"); **from the actuals: -10 to -35** | chat_media.py, recording.py, qa_chat | the end held while pictures load: chatshots' rig line (TU-6), first |
| 8 | **The Crew view** (P): admin out of the thread; LA-1, LA-2, LA-3; the 288 lines of not-chat moved home | -20 to -60; **revised to +10 to -30** (about +10 to -25 code lines; and ~1,000 lines out of the chat) (3, "Re-estimate"); **from the actuals: +25 to -10** | code_ui, buttons, targets; the voice orders unchanged | the deploy's lines in the thread (`engDeployFollow`): a tests.js line, first |
| | **all** | **-1,820 to -2,450** function lines (with the Deepgram merge in 5 and the dock removed in 1), **about -1,400 to -1,900 code lines**; CSS -170 to -290. **Revised: about -1,100 to -1,420 code lines** (stages 1-3's actual -843 and the re-estimate below) | | |

**Re-estimate** (2026-11-29, before 4a, Number One's ruling 2): rows 3
and 4 came in at about a fifth of their first ranges, because those
counted code already gone (the dock's mount mode and sheets, stage 1) and
counted new behaviour (the card as a composer state) as a saving. Rows 5
to 8 measured the same way, from today's code (`lcars-ui/index.html` at
9ccbc083, function lines by name), in the gate's code lines (about 0.85
of function lines here):

| # | Old range (code lines) | Revised (code lines) | Why |
|---|---|---|---|
| 5 | about -280 to -400 | **-105 to -215** | the list's functions are 213 lines, of which the swipe and the row tap (72) stay; the 33 chat `…Said` wrappers are 261 lines, and a VCMDS row with an `in:` guard keeps each one's refusal words (about a third goes, not most); the three Deepgram sockets (`dgOpen`, `pttDown`, `convOpen`) share their open and wire, not their buffering (-50 to -100) |
| 6 | about -200 to -265 | **-130 to -220** | the Rooms page's shell is about 440 lines today (the list, the room page, its files, its hold, `rmTap` 65); folding it in keeps a room's sender line, its five room acts as `kind.more` rows, the misaddressed mark and "in X's conversation ›" (+60 to +100) |
| 7 | about -80 to -110 | **-25 to -50** | what is left is 120 lines (`engImg*` 95, the lightbox door), with `rmFile*` going in 6; one `{src or fetch}` type keeps the authenticated fetch and the trim |
| 8 | about -15 to -50 | **+10 to -25** | the admin acts (361 lines) move, they are not deleted; one confirm sheet saves the five sheets' copies (-25 to -45), the Crew view's cards cost +30 to +60 |

**The rebuild's floor, retotalled**: stages 1-3 actual **-843**; stage 4
-13 to -65; stages 5-8 -250 to -510: **about -1,100 to -1,420 code
lines** for the whole, against the first estimate's -1,400 to -1,900.
The CSS ranges are not re-measured (rows 6 and 8 hold most of it).

**The floor from the actuals** (2026-11-29, after 5d; the gate's code
lines, `growth.py line` per commit against its parent). Stage 4 came in
at **-4** against its plan of -40, and stage 5 at **-68** against -175:
together a tenth and two fifths of their plans. Read by piece, the
pattern is plain. What only deletes or merges came in near its range
(4a -52; 5b with its guard -40 against -65 to -110; 5d -60 against -50
to -100). What he sees costs more than planned (4b +45, the top of its
+25 to +45; 5c +12 against -5 to -40 for H with ID-4's sheet, ID-9's
line and #17's pane),
and each stage that changes the screen drew a review tail of +3 to +11
the plan never had (Uhura's re-score, Number One's review). Applied to
what is left:

| # | Revised (code lines) | From the actuals | Why |
|---|---|---|---|
| 6 | -130 to -220 | **-60 to -140** | its saving is the Rooms page's shell, a deletion (kept near range, less a third for the room acts and sender line kept as rows); the fold is a screen he sees: +10 to +15 of review tail |
| 7 | -25 to -50 | **-10 to -35** | small, and half of it is the image chips he sees (#10's one bubble): a 4b-like cost against a 120-line deletion |
| 8 | +10 to -25 | **+25 to -10** | the Crew view is new screen (cards, one confirm sheet) like 4b, with its tail; the admin acts move rather than go |
| **6-8** | -145 to -295 | **-45 to -185; plan on -100** | |

So the rebuild's floor is now: stages 1-3 actual **-843**, stage 4
actual **-4**, stage 5 actual **-68**, stages 6-8 **-45 to -185**:
**about -960 to -1,100 code lines** for the whole, against the
re-estimate's -1,100 to -1,420 and the first estimate's -1,400 to
-1,900. The difference is not lost deletion: it is the screens he asked
for (the card, the strip, the empty states, the seat line) paid out of
the same gate, which the refactor rule allows per stage but which the
first estimates counted as free.

The dock's removal runs first (Number One, 2026-11-29): pure deletion,
and after it stages 2-5 no longer carry the dock's mount mode, its send
door or its orders, so their ranges above (kept as estimated) are
conservative.

Acceptance of the whole: `chatshots.py`'s after set against the before
set, and Uhura's re-score: every area at 4/5 or more. The spec's kill
criteria stay: a stage over its range twice, a new `SHORT`, `AXE_LEFT`,
`OUTLINE_OK` or `GLOW_OK`, perf over budget against main, or the captain
reading a stage as worse, stops the stages still to come; what is
deployed stands on its own at every stage. Turns (TU-1..TU-3, TU-7) are
built only if the re-score after stage 4 leaves the thread under 4.

### 3.1 The result (2026-11-30, after 8c)

From the record, not from memory: each deploy's `growth: net` line in
its deploy log (the gate's code lines, the whole production tree, the
deploy's branch against main), and the stages' versions as the deploys
numbered them. "Plan" is the row's last estimate in the table above
(function lines for 1 to 3, the gate's code lines from 4 on).

| # | Stage | Deploys (versions: net) | Plan, as last revised | Actual |
|---|---|---|---|---|
| 1 | The dock removed | 0.428.0: -811 | -750 to -850 fn lines | **-811** |
| 2 | Kinds and store | 0.428.2-0.428.3: +2 | -40 to -90 fn lines | **+2** |
| 3 | One send | 3a 0.428.4: -12; 3b 0.429.0: -22 | -30 to -75 fn lines | **-34** |
| 4 | Mount, chrome, card, sheet | 4a 0.429.1: -52; 4b 0.429.2-0.430.0: +48 | -13 to -65 | **-4** |
| 5 | List, routing, voice | 5a's guard 0.430.1: +9; 5b 0.430.2-0.430.3: -40; 5c 0.430.4-0.431.0: +12; 5c's fixes and 5d 0.431.1-0.431.2: -49; 5d's guard 0.431.3: +1 | -125 to -230 | **-67** |
| 6 | Rooms as a kind | 6a 0.431.4: -84; 6b 0.431.5-0.432.0: -226; 0.432.1: +6; 6b's fixes 0.432.2: +14 | -60 to -140 (plan -100) | **-290** |
| 7 | One picture type | 0.432.3-0.433.0: -9 | -10 to -35 | **-9** |
| 8 | The Crew view and the header | 8a 0.433.1: +28; 8b 0.434.0: -25; 8c 0.434.1: -4 | +25 to -10 (budgeted to -1) | **-1** |
| | **all** | 24 deploys of the rebuild | the floor from the actuals -960 to -1,100; the re-estimate -1,100 to -1,420; the first -1,400 to -1,900 | **-1,214** |

Checked a second way: `lcars-ui/index.html`'s code lines (growth.py's
count) went from 54,252 at the commit before stage 1 (f2228523, 0.427.3)
to 53,038 at 0.434.1, **-1,214**; `deck.html` did not change. Stage 5's
-67 is the -68 written above plus 5d's guard (+1), which landed after
that note. Of the -1,214, the CSS is -77 (4,724 to 4,647 code lines) and
the chat's script blocks below are -1,088; the other -49 are the rest of
the page (KEYS, the palette's and VCMDS' rows, the guard lists).

**The chat now, by the audit's own blocks** (1.1, counted by its method:
a block from its header to the next one's, a function from its
`function` to its closing brace in column 0; the code lines growth.py's):

| Block | Lines then / now | Code lines then / now | Functions then / now | Function lines then / now |
|---|---|---|---|---|
| the computer | 2,937 / 3,116 | 2,274 / 2,322 | 136 / 131 | 2,311 / 2,062 |
| the chat dock | 777 / 0 | 651 / 0 | 57 / 0 | 642 / 0 |
| voice in the chats | 2,024 / 2,004 | 1,429 / 1,392 | 115 / 114 | 1,329 / 1,290 |
| open questions | 821 / 820 | 672 / 671 | 51 / 51 | 639 / 637 |
| engineers (the Crew view, the rooms) | 3,197 / 2,775 | 2,555 / 2,097 | 194 / 161 | 2,567 / 1,847 |
| crew reports | 579 / 583 | 444 / 446 | 34 / 33 | 424 / 429 |
| the navigator, `chat*` elsewhere | - | 174 / 183 | 15 / 16 | 174 / 183 |
| deck.html's two | 296 / 296 | 205 / 205 | 21 / 21 | 182 / 182 |
| **all** | **10,631 / 9,594** | **8,404 / 7,316** | **623 / 527** | **8,268 / 6,630** |

The "then" column, recounted at c82b3372 by the same script, matches
1.1 block for block; its totals differ from 1.1's (~10,600, ~8,000, 627,
~8,340) only in the navigator, which 1.1 counted by hand (17 functions,
232 lines) and the script by name (`crsNav*`, `nav*`: 14, 171). So: the
chat is about **1,040 lines, 1,090 code lines and 96 functions smaller**
(-10%, -13%, -15%), and its function lines **-1,640 (-20%)**, the
computer's block grown by the kinds' table, the adapters and the mount
that absorbed the dock, the Rooms page and the second picture path.

**Uhura's scores** (`research/uhura-a1/`: chat-redesign-review.md, then
each re-score; phone / desk):

| Area | H0 (0.427.1) | Last re-score |
|---|---|---|
| The Chats list | 2.5 | 4.0 / 4.0 (5c; held in 6b, the Rooms section 4.0 / 4.5) |
| A thread | 3.0 | a normal one 4.5 / 4.5 (7, held in 8b); a room's 3.5 / 4.0 (8b, before 8c's one bubble and bars) |
| The composer | 2.5 | 3.5 / 4.0 (4b) |
| The question card | 2.0 | 4.0 / 4.0 (4b) |
| The desk dock | 2.0 | gone; the desk's chats view 2.5 at 1280 and 1440 (stage 1, the only desk-only score since) |
| The empty states | 2.0 | 4.5 / 4.0 (5c) |
| The split at 669 | 2.0 | not re-scored since; 8c's LA-1 was its finding |
| New: the room's sheets | 2.5 (the old panels) | 4.5 / 4.5 (6b) |
| New: the Crew view (the Queue view) | 3.0 | 4.5 / 4.5 (8b) |
| New: pictures (cold open, one cell, the lightbox) | 2.0 to 3.5 | 5.0 / 5.0 (7) |

Under the acceptance's 4/5 as last scored: the composer on a phone
(3.5), a room's thread on a phone (3.5, 8c aimed at it), the desk and the
split (not scored since 8c). Uhura's verdict on the after set is the
acceptance's last step. Turns (TU-1..3, TU-7) were not built: the thread
scored 4.5.

Left in TODO.md by name: the desk opening to a waiting ANSWER thread
(8c's cut, rank 9); the Computer's older threads folded (dropped, kept so
it is not re-asked); the split's list header with a long seat name; the
manual's Chats picture (before 5c); deckvoice.py's walk to deck 12; the
architect's guard's residual (the outbox's callers, `eng.list`); a
console patch cannot add a voice order; an engineer's inbox as queued
bubbles, to try on a phone; the reader's Chat on crew rows that are no
role's; and two checks outside run.sh that fail without a page change.

---

## 4. The trade

| | The four slices (spec.md) | The rebuild (section 3) |
|---|---|---|
| Lines | **+235 to +350** (identity +60/+95, composer +90, layout +85, turns +80) | **-1,100 to -1,700 code lines**, CSS -100 to -200; with the dock dropped (decided) **-1,400 to -1,900**, CSS -170 to -290 |
| Deploys | 3-4 minors | 8 (one per stage), ~3 minors and 5 patches |
| Engineer time | ~4-6 hours (a feature 30-60 minutes of build plus the heavy checks) | **~16-32 hours, 3-5 working days with the seat shared**: October did six stages of a ~1,350-line chat in one day (0.156.0-0.161.0, all 2026-10-11) and stage 6 was taken out and redone two days later (0.172.0); today's chat is ~7x larger and its tests name 250 internals, so 2-4 hours a stage |
| Leaves behind | the ~220-260 kind branches, Rooms as a second chat, two cards, three Deepgram clients, the dock's window manager, 50 wrappers: every later chat feature pays for each kind again | one kind table: a new kind is a row and, at most, a hook; one place for each of the look's rules |
| Risk | low per slice; the look built on code a rebuild would delete | per stage, the unpinned behaviours of section 3, each pinned first |

**Recommendation: the rebuild, as the eight-stage strangler.** Reasons:

1. It is the only path that shrinks the chat; the slices grow it by a
   third of a slice budget each, on code that would then be deleted.
2. The look is cheaper on the new spine: one renderer, one badge, one
   composer state take Uhura's findings once, where today they would be
   applied per kind (the bar colour alone is five places).
3. A literal "delete it all and retype" costs more than it saves: ~4,800
   function lines of organs (voice I/O, transports, uploads, quotes,
   recipes, the Queue's data) would be retyped to the same shape, the
   device patches of 2.5 relearned on an iPhone, and the chat would be two
   chats side by side for the weeks it took. The strangler reaches the
   same end with the suite green at every deploy.
4. Each stage stands alone: stopping after any stage leaves less code,
   not a half-built second chat.

Not the floor's to decide; **only the captain can**:

1. **Features to drop** (each beyond the floor):
   - the dock itself: **-850** instead of J's -350 (does he use it?);
   - Number One's quick answers: **-120** (the page's own small answers)
     or **-330** (all of it, `POST /quick` included);
   - the paragraph quote handle and its swipe: **-110 to -170** (a quote
     from a selection stays);
   - Open questions' 10-second hold before sending: **-90**, the page's
     usual Undo toast instead.
2. **The dock's shape**: a bounded CSS row, the "+n more" fold gone (J);
   or the windows kept as built (J's saving halves); or no dock (above).
3. **Rooms folded into Chats** as a section, its page gone.
4. **Engineer admin out of the thread** into the Crew view (deploy, pin,
   gauge, researchers, New engineer); the voice orders unchanged. And an
   engineer's waiting orders drawn as queued bubbles in the log, not a
   block over the box.
5. **Crew reports**: the header has one Chats button now (Reports folded
   in at the October refactor's stage 3); a role's reports stay woven
   into its thread (`extra`) - or the published-reports page alone holds
   them, which takes `crewLog*` (~64) away too.
6. **The deck**: covered by the frame; the deck's Promote, Make Number
   One and Relieve stay its own doors (proposed), or move to the Crew view
   too.

### Decided (the captain, 2026-11-29 11:28 ship time, through Number One)

His words: **"drop desktop dock. otherwise go with your recommendation"**.

1. **The dock is dropped entirely**: -850, not J's -350. Quick answers,
   the paragraph quote handle and Open questions' 10-second hold are
   **kept**.
2. **The dock's shape**: none; there is no dock. Stage 1 removes it.
3. **Rooms fold into Chats** as a section; the Rooms page goes (stage 6).
4. **Engineer admin moves out** to the Crew view; an engineer's waiting
   orders are drawn as queued bubbles in the log (stages 3 and 8).
5. **Crew reports stay woven** into the role's thread (`extra`).
6. **The deck's** Promote, Make Number One and Relieve **stay the deck's
   doors**, calling the Crew view's action table (stage 8).

No server, `engineer.py`, header, schema or `sw.js` change. The choices
that are hard to undo - the kind as data (the saved threads gain `kind`),
Rooms as a kind of conversation, and the dock's removal - are ADR 0006
(`docs/adr/0006-chat-kinds-as-data.md`).

---

## 5. The stages' briefs

5.1 and 5.2 are built (0.428.0, 0.428.2; their fix 0.428.3), 5.3 too
(0.428.4 the one send, 0.429.0 the marks), and 5.4 (0.429.1 the spine,
0.429.2 the guard, 0.430.0 the composer); 5.5 is stage 5's brief. 5.1 and 5.2 waited for the captain's tick of the
plan (ask #28625). Line numbers are `lcars-ui/index.html` at 5cb813b0
(the page unchanged since c82b3372); stage 2's move by stage 1's cut.

### 5.1 Stage 1: the dock removed

**What goes, exactly** (index.html unless named):

- **The dock block**, 50629-51405: 57 functions, ~642 function lines -
  the window manager (`dockLayout`, its fold into "+n more", the overflow
  tab and menu), `dockInit`/`dockSync`/`dockRender`, the windows
  (`.dkwin`), the list panel (`.dklist`), the tabs, `dockTail` and
  `dockLiveCut` (the dock's own live paint), `dockSave`/`dockLoad` and
  `lcars.dock` (`DOCK_KEY`; left in a device's storage, never read again,
  no migration), `DOCK_MQ`/`dockAllowed`, the acts (51103-) and
  `dockKey`/`dockKeydown`.
- **Its CSS**, "the chat dock (css)" 4129-4208 (~80 lines) and the
  `.dkwin`/`.dklist` overrides of the pane elsewhere.
- **The pill's dock branch**: `#bChat` (50098) opens `chatsList()` at every
  size; the markup's comment on it (6544). There is no other pill: the
  header's Chats has been the dock's door since it lost its own.
- **The B key**: KEYS' `B` row (69087-69089) and the palette's three dock
  rows (43037-43041). Lower-case `b`, the planner, stays.
- **The voice orders**: the nine VCMDS rows (44239-44258: talk to … in a
  window, minimise, close, restore, full view, show, hide, next, into the
  dock) and their nine `dock*Said` handlers (51319-51405); the quote
  order's `when` loses `dockFm` (69082). "talk to X" keeps its full-view
  meaning (`chatTalkTo`).
- **The dock's hooks in the chat**: the mount's `dock` mode (48368,
  48490, 49473, 49540, 49548), `const dock` (47238), `dockHas` in
  `chatSave` (47248) and the unread count (48960), `dockFm` in the quote
  (47567, 47606), `dockOpen` in "next unread" (49369: the full view, as a
  phone has it), the spring-open of a dragged file over a minimised tab
  (`chatSpring`, 49771-49790), a dock window's left draft (49890), and the
  engineers' poll kept up for an unfocused window (61554, 62975).
- **The tests that are only the dock's**: perf.py's `dock-stream` and
  `dock-scroll` (and their setup, 839-900) and changed.py's `DOCK` map;
  buttons.py's `dock_pass` and its `#bChat` dock branch (187-194);
  tests.js's "the chat dock" section (13005-13143) and the
  `dockLiveCut` lines (19859-19862); the dock's half of "the thread's
  mount: several up at once" (12944: the course tab's and the code view's
  mounts stay); back.py's desk dock walk (241-); editor.py's
  `dock_over_bar` (680-693); chatshots.py's four dock shots (206-217);
  rules.py's `.dklist`/`.dkwin` rows (324-325) and `VH_LEFT`'s dock
  entries (524).
- **The manual**: 08-chat.md's "The chat dock, at a desk" (125-127), and
  B in the keys; rebuilt (`site/manual/build.py`).
- **docs**: chat-dock.md Part 1 gets a "removed in stage 1" banner
  (Part 2, files in a message, is live and stays).

**Not weakened** (none of these is the dock's): perf's `chat-thread`
(the stream and the scroll in the full view), the page-wide drop guard,
the chats view's Escape and Back (back.py), the phone's "no `#dock`"
lines in back.py (159) and buttons.py (816), which become "none at any
size".

**What the desk shows instead**: Chats (the header's pill, "open the
chats", "talk to X", "next unread") opens the chats view, `.dlg.chats`,
at every size; from 600px wide it is already the split, the list
(`.chlistp`, 260-340px) beside the thread, so a desk at 1280 or 1920 gets
the tablet's two panes. Nothing floats over the journal. Escape gives the
page back; an answer still streaming counts as unread on Chats.

**The tests.js line written first** (it fails on today's code, where
Chats opens the dock's list, and passes after): at a desk (`TEST.desk =
true`, 1280 wide) a click on `#bChat` leaves `chatUp()` true and
`.dlg.chats` up with `.chlistp` and `.chth` both shown, no `#dock`,
`.dkwin` or `.dklist` in the document; then, the view closed, the B key
opens nothing (no dialog, no `#dock`, the focus where it was).

**Runs**: `run.sh --changed` while iterating; the full `run.sh` with perf
as a job (the markup and the shared CSS move); `buttons.py` and
`editor.py` as jobs, `back.py` bare; `live-suite --changed` once before
the deploy is asked for.

**Net**: **-750 to -850 function lines** (about -580 to -660 code lines),
CSS **-80 to -110**; the tests fall by ~400 lines. **Time**: 45-75
minutes with the heavy checks.

**The fragment**, `changelog.d/mendez-c35-dock-gone.md`:

```
minor
- **web** The desk's chat dock is gone: chats open in the chats view, the list beside the conversation as on a tablet. B no longer opens anything, and the dock's spoken orders (minimise, restore, show the dock, ...) are retired.
```

### 5.2 Stage 2: kinds and store

**Scope, exactly.** One table and the reads of it; nothing drawn changes.

1. `CHAT_KINDS`, beside `chatThread` (47198): one row per kind -
   computer, role, nav, person, arch, eng, no1, room - carrying **only the
   fields a stage-2 reader reads** (the prime directive's rule 4; later
   stages add theirs): `cls` (the `k-*` class), `sec` (the list's
   section), `title`, `placeholder`, `who`, `feat` (the feature note's
   name), `keep` (saved in `lcars.chats`), `computer` (a thread of the
   computer's own), `files`, `recipes`, `instr`, `reset` (New resets it
   rather than making a thread). A field that differs by a value the
   thread holds (a role's title, a person's name, an engineer's seat
   voice) is a function of `t` in the row.
2. `chatKindOf(t)`: `t.kind` if it names a row, else derived from the old
   flags (eng → `no1` when `t.eng.name === NO1`, else `eng`; role; nav;
   the architect's id `ARCH_ID` → arch, also when its record says
   `person`; person; else computer). `chatThread` sets `kind`, `chatSave`
   writes it; nothing is migrated in storage.
3. These read the row instead of branching: `chatKind` (48535),
   `chatTitle` (48537, its computer fallback kept), `chatPlaceholder`
   (52761), `chatWho` (52772, the engineer's seat and persona rule moved
   whole into the eng row's `who`), `chatFeatPaint` (52751),
   `chatComputer` (47222), `chatSave`'s two flag chains (47246, 47250),
   `chatTakesFiles` (47851), `chatTakesRecipes` (50161), `chatRows`'
   section pick (48574), `chatNew`'s reset test (49087), the
   instructions guard in `chatSend` (48851).
4. The twelve "an engineer's" refusals (53016, 62892, 62904, 63031,
   63073, 63080, 63088, 64362, 64450, 64604, 64628, 66030) go through one
   `engOrSay(what)` that finds the thread's engineer or toasts the
   refusal in today's words; the toasts' text is unchanged.
5. The dead go: `sayAloud` (51934; test/speech.py's check 4 with it) and
   `rmNewAsk` (64215, no caller).

**Moved out of stage 2** (section 3's row named them): `chatMediaSend` is
not dead - another route (`/chat/media`), an abort and a progress callback
`mediaUploadSend` lacks - so its merge goes to stage 7 (L, one upload);
the deck's `engKey`/`engApi` serve Promote, Make Number One and Relieve
from the deck's own window, the console's frame not always loaded, so
they go in stage 8 with the action table those doors are to call.

**Tests written first** (each passing on today's code before any edit,
then kept green through it):

- tests.js, beside the chat's checks (the `chatThread` model check,
  tests.js 13416): `chatKindOf` on every old record shape - `{nav}`,
  `{role}`, `{person}`, `{id: "arch", person: {key: "arch"}}` (0.172's
  architect), `{eng}` for a seat and for Number One, none (computer), and
  one with a `kind` already; a `lcars.chats` round trip through
  `chatSave` and `chatsRead` keeping `kind` and dropping every eng
  thread.
- tests.js, one check per kind row: `chatKind`, `chatTitle`,
  `chatPlaceholder` (touch and desk), `chatWho`, `chatTakesFiles`,
  `chatTakesRecipes` and the list's section, each against its literal
  value as today's code gives it (made-up names: "Ana Reyes", a course
  titled "Harbour loop").
- tests.js: `chatComputer` passes over a thread of every other kind, and
  makes one when only those exist; `chatNew` on a role, nav, person and
  arch thread resets it, on a computer thread makes a new one.
- tests.js: each of the twelve refusals, with no engineer's thread up,
  toasts exactly today's words and does nothing else.
- speech.py: check 4 (sayAloud) removed, its other checks unchanged.

**Runs**: `make check` not needed (no C); `run.sh --changed` while
iterating, then the full `run.sh` (shared state: the chat's store) as a
job; `deckboot.js` in it (the deck's `lcarsDeckChat` makes person and arch
threads); `speech.py` bare; `live-suite --changed` once before the deploy
is asked for (`chatTitle` reads entries for a course). No qa_chat webkit:
the mount and the composer's taps are not touched.

**Net**: **-20 to -50 function lines** (about -15 to -40 code lines): the
table and `chatKindOf` cost ~45-60, the reads, the refusal helper and the
dead give back ~65-110. Under the design's -40 to -90 by the two pieces
moved out; the gate's refactor rule (net 0 or less) holds at the low end.
A patch, unnumbered; one fragment, `changelog.d/mendez-c35-chat-kinds.md`.
**Time**: 40-70 minutes with the full run.

### 5.3 Stage 3: one send

Pieces C and F of 2.3, and CO-7, CO-8 and CO-9 of the spec. Names, not
line numbers: they are `lcars-ui/index.html` at e4b5bdc7 (0.428.3)
unless a file is named.

**1. The send doors today.** Every way a message leaves the page for a
conversation, and what it does before the transport:

- **`chatSend(text, opts)`**, the thread on screen (`chat`), in this
  order:
  1. the words (the box's or `text`) and the files (`opts.files`, a
     retry's, else the box's when `chatTakesFiles`); nothing of either
     ends it; `chatVoiceTouch`; `spoken` from `opts.spoken`/`voice` or
     `chatVoiced` (the box's mark spent);
  2. **recipes**: words alone, not a recipe's run or an auto line, the
     row's `recipes`: `recipeTyped` takes them and comes back with
     `opts.rcp`;
  3. **the architect's freeze**: `archFreeze` (in the deck) or
     `archFreezeUi`, its shot put among the files;
  4. **files**: one over `CHAT_FILE_MAX` refused by a toast, nothing
     sent; the box's chips emptied, `fileSeen`;
  5. **an engineer** (`th.eng`): spoken into Number One's box with quick
     answers on (`quickWanted`), `quickTry` may answer and send nothing,
     else `quickCheck`'s hold; the box emptied, `chatSayUnlock`, then
     `engSend` (below);
  6. **the deck's person orders**: in the deck (`chatSolo`), a person's
     thread hands the words to `lcarsDeckOrder` (deck.html's
     `crewOrderSaid`); carried out, nothing sent;
  7. **instructions**: the row's `instr` and `instrTyped`: `instrChat`
     writes the standing instruction, nothing sent;
  8. **the navigator's guard**: the course not on screen is a toast,
     nothing sent;
  9. **the stream**: the bubble (`state: "sending"`, or the auto line's
     `sys`), a role's `rep`; with files, the bubble at once and
     `chatFilesWait` (a failure on it, `chatFilesWhy`); a turn still
     answering stopped and awaited; the answer `m` (live), `busy`,
     `done`; TTS and the speech queue stopped; the body: a role's or
     person's `pre` once, a recipe's `recipeBody`, the navigator's brief
     (`crsSave` first, `crsNavBrief`…`crsNavState`, `sid` dropped), the
     architect's `archBody`; `chatPost` with the paint callback (the
     mark cleared at the first words, `archWatch` per delta, `chatPaint`,
     `chatSayFeed`); after it `navRevise`, `archAfter`; `pre` kept when
     it never reached the computer; the outcome (`u.state` cleared, or
     failed with `why` and the words back in an empty box, the answer
     dropped); unread, `chatSave`, `archNext` (a failed patch's second
     turn), and the voice's or the toast's word of the answer.
- **`engSend(t, q, note, files, spoken, hold)`**: an earlier
  conversation being read is left (`engPast`), the bubble pushed to
  `e.pending` marked sending, the spoken marks for the live narration
  (`spoke`, `spokeAt`, `spokeQ`), `chatFilesWait`, the hold awaited, one
  off duty started (`/start`, up to 2 minutes), `/say` with the note and
  the hold's line, then delivered or queued ("#2 in line for the seat,
  after …"), or failed with the words back; `engPoll`. Callers:
  `chatSend`, `quickAsk` (the chip's "Ask Number One"), `codSheetSend`
  (the Code view's Ask and Change, which reads the bubble back from
  `e.pending` for its strip).
- **`chatRetry(i)`**: a failed bubble of his taken out (of `e.pending`
  or `msgs`), the box emptied if it holds the same words, a recipe's run
  again (`recipeAgain`), the files sorted (lost ones said, failed ones
  uploaded again), then `chatSend` with the words, files and the spoken
  mark.
- **`rmSend(id, to, text, p, files)`**: the Rooms page's own pending
  list (`rm.pend`), `rmPaint`, `chatFilesWait`, `rmSayOf` (who and the
  thread), one off duty started, `/say` with `thread`, queued ("#2 in
  line, after …"), a closed project room opened again, a failure with
  the words back in `#rmbox`, `rmPoll`. Callers: `rmSendBox`,
  `rmInSaid`, `rmTellSaid`, a new room's seed, the row's Retry
  (`data-rmresend`).
- **The other callers of `chatSend`**: Send (`m.send.onclick`, which is
  Stop while busy and empty), Enter at a desk, the order "send"
  (`chatSendSaid`), Hold to talk and a conversation (`talkHost.send`:
  "end conversation", the quick answers' orders, `quickTry`,
  `quickCheck`'s hold, `CONV_NOTE`, `quick: true` so step 5 does not
  ask twice; the deck's talk sheet is the console's frame and comes
  through here), "computer, …" (`openChat`), "navigator, …" (`navAsk`),
  the architect's order and palette row (`openArchitect`, swapping
  `chat`), its error turn (`archErrTurn`, `auto`, swapping `chat`), a
  recipe's run (`recipeRun`'s `rcp`).
- **Sends that are not a conversation's and stay their own**: the front
  door's message (`fdoor`, its own headers and draft: a call, 2.2), a
  routine's draft to Number One (the routines view's button), the quick
  answer's follow-up line (`quickNote`, no bubble), Open questions' held
  answer (`oqPendTell`: `POST /answered`, an entry's answer with its own
  hold and Undo, not a `/say`), the question card's answers (stage 4,
  E), `engLineRun`'s `/clear`, deploy and the admin lines (stage 8).

**The one send keeps that order and every step.** `chatSend(text,
opts)` stays the name (callers, `UI_KEEP`, tests.js), takes `opts.t`
(the thread, default `chat`: `openArchitect`, `archErrTurn`, `quickAsk`
and `codSheetSend` stop swapping `chat` or calling `engSend`) and
returns the bubble (`codSheetSend` reads its state). What reads the row
and what stays code:

| Step | Becomes |
|---|---|
| 1 words, files, spoken | code, as today (`files` already the row's) |
| 2 recipes | code, gated by the row's `recipes` (as today) |
| 3 the architect's freeze, 6 the deck's person order | one row hook, `before(t, q, opts, files)`: arch's freezes and returns the shot, person's tries the deck's order and returns "done". A thread is one kind, so the two never meet and their order is kept |
| 4 files | code, every kind |
| 5 quick answers and the hold | code, gated by the row's `quick` (no1 only; `quickWanted` checks the same today) |
| 7 instructions | code, gated by the row's `instr` (as today) |
| 8 the navigator's guard | a row field, `guard(t)`: the refusal's words, or "" |
| the bubble, the files' wait, the words back, the box emptied | **the one send**, once (today three copies each) |
| 9 the transport and what it alone needs | `k.adapter.send` (below) |

**2. The two adapters.** `CHAT_ADAPT = { stream, poll }`, the row's
`adapter` naming one; each `send(t, u, o)` resolves `{state, why}`
(`delivered`, `queued`, `failed`, or `""` for an answered stream) and
owns only what its transport needs:

- **stream** (computer, role, nav, person, arch): `out: t => t.msgs`;
  the busy turn stopped and awaited; the answer `m`, `busy`, `done`;
  TTS and the speech queue stopped; the body (`pre`, `rcp`, the rows'
  `body` hooks: nav's brief and arch's `archBody`); `chatPost`
  unchanged, its callback calling the row's `live` (arch: `archWatch`)
  and `chatSayFeed`; the row's `after` (nav: `navRevise`; arch:
  `archAfter`, then `archNext`); `pre` kept on a miss; unread, the toast
  or the voice (`speaks: "tts"` on nav's row for `ttsSpeak`).
- **poll** (eng, no1): `out: t => t.eng.pending`; `engPast` when an
  earlier conversation is up; the spoken marks; the hold; one off duty
  started; `/say`; the seat's words; `engPoll` after. The start and the
  `/say` are one function, `engSayPost(who, title, body)` returning the
  answer, which `rmSend` calls too (3).
- **The one send owns** the optimistic bubble (pushed to `adapter.out`
  and drawn in the tap's frame), the files' wait and its failure, the
  failure's words on the bubble and the words back in an empty box,
  Retry (`chatRetry` over `adapter.out`), `chatSave`.
- **Unchanged**: `chatPost`, `chatEvent`, `engApi`, `engPoll` and its
  fold, the server, `engineer.py`, the gateway. `UI_KEEP` and the
  architect's list of protected names lose `engSend` and gain
  `engSayPost` and `CHAT_ADAPT`.

**3. `rmSend`: it waits for stage 6.** Joining it now needs a room row
with `out` (`rm.pend`), its own paint (`rmPaint`, not `chatDraw`), its
box (`#rmbox`), its Retry (`data-rmresend`) and its To: four fields
that stage 6 deletes when the Rooms page folds into Chats, roughly
+25 lines now to save ~30 then. Kept apart, it costs nothing extra.
What it shares with the poll adapter, the start-if-off and the `/say`,
it shares now through `engSayPost` (rmSend -10 to -12). Its words
("#2 in line, after …") and its marks stay as they are.

**4. What the captain sees change** (the same at a phone and a desk;
at 1100+ in the split's thread pane):

- **CO-7, the mark.** Today a message to the computer, a role, the
  navigator, a person or the architect says "sending…" until the
  answer's first words, which with tools running can be a minute (finding
  13, "stuck"). After: "sending…" until the stream opens (`chatPost`'s
  first event), then "✓ delivered" until the first words, then nothing
  (the answer is the receipt). An engineer's mark is already
  sending → delivered / queued / not sent: unchanged. The bubble is at
  full opacity today; a check pins it.
- **CO-8, a failure in words.** Today a turn that fails after it began
  shows `m.err` raw in red mono ("claude exited with 1 …", "chat failed:
  HTTP 500"). After: one sans line in the row's words, by what failed:
  "<title> stopped before answering." (no words came), "<title> stopped
  partway through." (some did), "The connection ended before the answer
  did.", "The server refused the message." (an HTTP refusal); no exit
  status, code or mono; a "not sent" bubble's reason the same words
  ("not sent: the server refused the message"). `m.err` is kept on the message for the toast
  and the log; only what is drawn changes. Engineers' failures are
  `engApi`'s words already: unchanged.
- **CO-9, Retry.** Today "not sent" carries an underlined link "Retry",
  and a failed turn has none. After: a Retry button, 44px under a finger,
  on both; on a failed turn it sends his question once more as typed
  (the failed answer and its line taken out, as `chatRetry` takes out a
  not-sent bubble today).
- **F, the inbox as queued bubbles.** Today an engineer's thread with
  orders waiting has the purple **Inbox** block over the box ("2 waiting
  · seat: Lt. Kim, next in line"), each row expandable with Open, and his
  own waiting message also as a queued bubble: shown twice. After: the
  block is gone; each waiting `crew_inbox` row is a bubble at the end of
  the log, his on the right marked "⏳ queued · next in line · 3m ago",
  Number One's and the ship's on the left as ship notices with the same
  mark, each with Open (the editor, as today) and long ones folded with
  more/less (`shipLong`). His pending bubble and its row are matched
  (the row's first line against his words) and drawn once. The Crew
  rows' "2 waiting" count and the voice orders ("open the waiting
  order", "… order 2") are unchanged.

So **3b is visible: its fragment is minor**, and Uhura re-scores the
composer (and the thread's turns, for CO-8) after it is live.

**5. Tests written first** (each passing on today's code, then green
through the change; tests.js unless named):

- **The architect's patch before the answer ends** (the `live` hook; the
  round trip is architect.py's, outside run.sh): a fake `/chat` streams
  a fenced `ui_patch`, closes the fence and holds the stream's end; while
  `chatFind(ARCH_ID).busy` is still true, the patch's state is applied
  (the console's layer has it); then the end, and nothing applied twice.
- **The order of the checks**, one line each, every kind's door: a
  recipe typed to the computer runs the recipe (no `/chat` with the raw
  words); an instruction typed to a role writes it (no `/chat`); a
  person's thread in the deck with `lcarsDeckOrder` stood in for and
  answering true sends nothing; a navigator's thread with its course shut
  toasts today's words and sends nothing; a file over the cap toasts and
  keeps its chip; Number One's box, spoken, a small question: `quickTry`
  answers and no `/say`; the architect's shot among the files sent.
- **Moved onto the adapter, assertion for assertion, none dropped**: the
  computer's "not delivered: the bubble says so with Retry, and the words
  come back"; the engineer's "a message: at once, then queued for the
  seat" (sending at once, said, queued, "#2 in line for the seat, after
  …", the mark going once the transcript has it); "a message that did not
  go says so on its bubble" and its words back; the files' "a file that
  cannot upload" (failed, the bubble says which, Retry uploads again, then
  sends); the off-duty start before the say; `codSheetSend`'s strip
  reading the returned bubble (code_ui.py has the visible half). Rooms'
  "a failure, Retry" stays as it is (rmSend keeps its shape).
- **Retry's words**: Retry on a plain not-sent message makes exactly one
  `/chat` request with his words and the spoken mark kept; on an
  engineer's, one `/say`.
- **3b's own, written with it**: CO-7's marks at each step against a
  fake `/chat` that holds its first event and then its first words
  ("sending…", "✓ delivered", none); CO-8 on a fake ending `lcars_exit`
  1 with no words, with some, a cut connection and a 500: no "exit", no
  digits of a code, the line's class the sans one (rules.py: `.cerr` not
  `--mono`); CO-9: Retry on a failed turn, one request; targets.py on a
  failed turn and a queued bubble's Open (44px); the inbox checks
  ("1 waiting", "the count follows", "none waiting: the block goes")
  rewritten as the log's queued bubbles, the Crew row's count unchanged.

**Runs**: `run.sh --changed` while iterating; the full `run.sh` as one
job before each report (the chat's shared send; perf `chat-thread` in
it); `qa_chat.py --engine webkit` (Send under the keyboard, Retry's tap:
`.chretry` is in `keepKbTaps`) as a job; `questions_ui.py`,
`rooms_ui.py`, `code_ui.py` and `ptt.py` bare; `architect.py
--round-trip` as a job; `speech.py` bare (`chatSayFeed` moves into the
adapter); `live-suite --changed` once before each deploy is asked for.
3b adds `targets.py` and `axe.py` bare and `chatshots.py`'s before and
after pictures for Uhura.

**Net, from today's code** (the dock's branches went in stage 1, so
section 3's -110 to -180 no longer holds):

| | Function lines |
|---|---|
| `chatSend` 171 + `engSend` 46 + `chatRetry` 21 → one send ~90, stream ~70, poll ~25, Retry ~15 | -35 to -45 |
| the `chat` swaps and `engSend` calls in four callers | -4 to -8 |
| `rmSend` through `engSayPost` | -10 to -12 |
| F: `engInboxPaint` 24 and `engInboxTap` 12 out, the queued rows in `engMsgs` and their mark in `chatMsgHtml` in (~+15 to +20); markup -1, CSS -10 (`.chinbox`, `.chinh`, `.chinx`, `.chino`) | -15 to -20 |
| CO-7 (+3 to +5), CO-8's words (+8 to +12), CO-9 on a failed turn (+8 to +10) | +20 to +27 |
| **all** | **-30 to -75** function lines (about -25 to -60 code lines), CSS about -10 |

Under the design's range: most of what C replaces is moved verbatim
(the stream's body and after-hooks, the poll's start and seat words),
and CO-7..9 add. The gate's refactor rule (net 0 or less) holds for the
stage.

**One deploy or two: two.**

- **3a, the merge** (C, and `rmSend` through `engSayPost`): nothing
  drawn changes, every moved check passes as it did. A patch,
  `changelog.d/mendez-c35-one-send.md`. -45 to -65 function lines.
  60-90 minutes with the runs.
- **3b, what he sees** (F, CO-7, CO-8, CO-9): a minor,
  `changelog.d/mendez-c35-send-marks.md`; then Uhura's re-score of the
  composer. +5 to -15 function lines on its own (it may grow a few: the
  stage's total is what the rule holds to). 60-90 minutes.

Why two: 3a is the chat's heart moved, and its review is "the same
behaviour, in fewer places", read against the moved checks; mixed with
new marks and words, a reviewer cannot tell a moved behaviour from a
changed one. 3b alone is small enough to read with its pictures.

### 5.4 Stage 4: mount, chrome, card, sheet

Pieces D, E, I and Q of 2.3; CO-1..CO-6, ID-2, ID-6 and ID-7 of the spec;
and Number One's rulings on Uhura's 3b re-score
(`research/uhura-a1/chat-rebuild-3b-rescore.md`, given 2026-11-29). Names,
not line numbers: `lcars-ui/index.html` at 9ccbc083 (0.429.0) unless a
file is named.

**1. The mount today, and the one stage 4 leaves.**

- **One builder already**: `chatsMount(el, conv, {mode})` fills a
  `.chth` section with `chatPaneInner()`'s markup, finds its elements by
  `CHAT_MOUNT_EL` (29 classes, no ids but the talk row's), pushes it on
  `chatMounts`, and wires it (`chatPaneWire`, 107 lines, and
  `chatFilesWire`, 45). Three callers, three modes: `chatsUp` ("full",
  the Chats view's thread pane), `crsOpen` ("nav", the course sheet's
  Navigator tab, `chatPaneHtml(true)`), `openCode` ("code", the Code
  view's thread; its ‹ rewired to `codTalk`). Mode reads: `m.mode ===
  "nav"` (no drop target, `chatFilesWire`), `"code"` (no Code button,
  `chatPaneShow`), `chatFull`/`chatNav`.
- **The paint**: `chatMountDraw` (the log, the empty line as a
  five-way ternary on the flags, a role's reports, then `chatChrome`),
  `chatStatPaint` (the status line, a six-way chain: "working…",
  "thread 1a2b3c4d", "new thread"), `chatChrome` (Send/Stop, the
  read-only box of an earlier conversation, +, the files, the model chip,
  the gauge, the ETA, the quotes, `engCard`, the voice, the context card,
  the instructions), `chatPaneShow` (a thread into a mount), `chatPaint`
  and `chatFrame` (one frame paints every dirty mount).
- **What is left of "several mounts"**: after the dock went (stage 1),
  all three modes live in `#dlg`, which holds one dialog at a time, so at
  most one mount is ever up. `chatMounts`, `chatLive`'s pruning, the
  filter in `chatMountFor`, `chatFocus` and the three capture listeners
  that move the focus between mounts, and the per-mount dirty loop are
  machinery for a case that no longer exists. tests.js's "the thread's
  mount: several up at once" is the only place two are made (a test
  mount appended to the body).
- **Stage 4 leaves**: one mount, `chatM`, replaced (never added to) by
  each `chatsMount`; `chatFm()`, `chatEl(k)` and `chatMountFor(t)` kept
  as one-line reads of it (62 callers unchanged); the modes kept as they
  are (they are layout, not kind). The paint reads the row: the empty
  line is `kind.empty(t)`, the status line `kind.status(t)` (engineers
  keep `engStatusLine` as their row's), so `chatMountDraw` and
  `chatStatPaint` lose their chains.
- **`LOG_TAPS` replaces** the log's `onclick` (about 60 lines of
  `ev.target.closest(...)` tests in `chatPaneWire`: earlier, a report's
  more, the quick ask, unhush, the yeoman, a recipe, a suggestion, a code
  ref, an entry, `data-via`, Quote, Reply, a patch, a researcher, a
  picture, an engineer's picture, a message's tap) and `chatLogTap` (a
  ship line's more/less, a tool chip, Open, Retry): one ordered table of
  `[selector, (el, ev, m) => …]`, first match wins, in today's order;
  one loop of about eight lines; the message tap (`chatMsgTap`, its 700ms
  guard) stays the table's last row. `chatLogTap` goes.

**2. The question cards as the composer's state.** Two cards today, one
element (`.chqcard` over the box), drawn by `engCard`:

- **By data** (Number One in Hermes, 0.427.0; the poll's `ask`):
  `engAskNow` picks the first question neither done nor sending
  (`e.asked`, keyed `id:qid`); `engAskHtml` draws "Number One asks, 2 of
  3", the text (an approval's command in a code block), a button per
  choice (`.oqc`, the first `.rec` "recommended" when Hermes says so,
  a multi's `aria-pressed`), a field (`textarea.oqa`, "Other: your own
  words" or "your answer") and its own Send or Done; an approval has its
  three choices (`ENG_APPROVE`, never "always", H1) and no field.
  `engAskPress` and `engAskSend` POST `/engineer/<name>/answer` with
  `{kind, id, qid, answer}` or `{kind, id, gen, choice}`.
- **By screen** (the TUI's, any engineer): a chip per numbered line of
  `engUnbox(screen)` ("Always allow" dropped), and ↑ ↓ Enter Esc;
  `engAnswer` sends `/key`.

**After, what he sees** (by data; the screen card changes only its look):

```
 ┌ log ─────────────────────────────────────────┐
 │ … the conversation …                         │
 ├ .chqcard (no field, no Send) ────────────────┤
 │ NUMBER ONE ASKS   2 OF 3                     │
 │ Which checks before the deploy?              │
 │ [☐ make check] [☑ perf] [☐ lint] [OTHER…]    │  44px chips, --panel2
 ├ .chcomp ─────────────────────────────────────┤
 │ (+) [ Your answer to Number One        ] DONE│  one field, one Send
 └──────────────────────────────────────────────┘
```

- **A single choice** sends at once, as today (the 400ms settle after a
  new question kept). Its answer folds into his bubble "Answered: main"
  marked sending, then the next question (CO-7's bubble, 3b).
- **Other…** (the last chip; an open question's only chip is
  **Answer…**) arms the composer: the box's words set aside on the
  thread (`t.aside`), the box empty and focused, its placeholder "Your
  answer to Number One", Send reading **Answer**. Send then sends the
  box's words as that question's answer; **Escape** in the box, or the
  answer sent, disarms: the placeholder back to "Message Number One",
  the draft put back in the box, the caret at its end.
- **A multi-select's choice** toggles its check (☐/☑, `aria-pressed`)
  and arms the composer the same way, Send reading **Done**; Done sends
  the picks and the box's words, if any, as one answer. Picks survive a
  poll's repaint (today's `e.asked` and the card's key).
- **An approval**: three chips, no arming; the composer stays a message
  to Number One. Never "always".
- **The draft**: never sent as an answer, never lost. Armed, it waits in
  `t.aside`; if the question goes while armed (answered on their screen,
  a 409, a new ask), the composer disarms, the typed answer stays in the
  box as an ordinary message and the draft comes back under it, with the
  toast "that question was answered: your words are back in the box".
- **The answer paths are unchanged**: by data, `engAskSend`'s one POST
  to `/answer` with the same bodies (never a key, never the outbox; a
  409 folds); by screen, `engAnswer`'s `/key`. `engineer.py`, the
  gateway and `HandleEngineer*` untouched. The voice orders ("answer 2",
  "answer perf", "send the answer", "press two") call the same functions;
  "send the answer" presses the armed Send.

Code: `engAskHtml` loses its field, Send/Done and `.oqacts` (Retry moves
onto his failed bubble, as 3b's Retry); the mount gains `m.ans` (the armed
question: `{id, qid, gen, multi}`), `chatChrome` reads it for the
placeholder and Send's word, Send's handler and `engAnswer("send")` call
one `engAskCommit(t)`. `.oqc`'s CSS is shared with Open questions
(`oqQHtml`, the Open questions view): the card's chips are scoped under
`.chqcard` so that view does not change in this stage.

**3. The ⋯ sheet from `kind.more`.** `chatSheet("more")` today is two
branches: an engineer's (Deploy, Roll back, Earlier messages, Earlier
conversations / The current conversation, Clear, Refresh context, Their
page, Read it out, Rooms, Code, Pin / Unpin, Dismiss; Number One without
Code, Pin and Dismiss) and the rest (New chat / New thread / Start over,
each in its kind's words; the architect's The console's patches; Read it
out; Archive, not the navigator; The report, a role with its report;
Rooms with the key). `chatSheetTap` dispatches `data-act` through a
15-way `else if`.

After: **one table `CHAT_MORE`**, `{act: {b, what(t), off(t), do(t)}}`,
and **`kind.more`, the row's list of acts** (computer `["new", "read",
"arch", "rooms"]`; role `["new", "read", "arch", "report", "rooms"]`;
nav `["new", "read", "rooms"]`; person and arch theirs; eng the twelve;
no1 the nine). `new`'s words come from the row (`fresh: [b, what]`). An
act shown only sometimes says so in its `off` or a `when(t)`. The asking
acts (deploy, roll back, clear, pin) keep their confirm sheets as `do`.
The sheet draws `kind.more.map(...)`; the tap is `CHAT_MORE[act].do(t)`.
The model, past, starters and confirm sheets are not `more` and stay.
Stage 8 moves the admin acts (deploy, roll back, refresh, pin, dismiss,
their page, code) to the Crew view: then they leave eng's list, nothing
else.

**4. What he sees after, each criterion** (tests.js unless named):

| | After, in one line | Proved by |
|---|---|---|
| CO-1 | The message box is a fill alone: no inset shadow, no border, no grip; a little amber-warmed while typing | rules.py [outlines] and [glow] with no new OK entry, and a line that `.chbox` resolves `box-shadow: none` and `resize: none` |
| CO-2 | Send unlit is a solid quiet fill (opacity 1, its word 4.5:1), lit orange once there is text, a file or a quote | audit.py's contrast on the unlit pair; Send's `lit` class before and after a letter, a file chip and a quote |
| CO-3 | The placeholder is "Message <name>" for every kind, no "Enter sends" | each kind's placeholder at touch and desk (stage 2's literal checks moved to the new words); targets.py: within the box at 320 |
| CO-4 | One field and one Send while a question is up; Other… arms the box, Escape or the answer gives it back | the three-question fixture: visible fields and send buttons counted at each step (1 and 1), the answer's request, the draft back; keyboard.py, targets.py, axe.py at 393x852, 1280x800, 594x368, duo.py --gate with the card up |
| CO-5 | "Recommended" is a word in its chip; every chip the same fill; no ring | the chips' classes carry no fill of their own (`.rec` only the word); rules.py [outlines], [glow] |
| CO-6 | A multi-select's chips have a check box, ticked when pressed; a single's none | both fixtures: the marks, `aria-pressed` after a press |
| ID-2 | A conversation is named by its title in the header and box; the status line never shows "thread 1a2b…" or "new thread" | at 393 and 1280, every kind: no visible text equal to a slug or matching `sid-`/`thread [0-9a-f]` |
| ID-6 | ‹ is one filled button at 393, 669 and 1280; Receptionist a fill with no line | rules.py [outlines]; ‹'s class at the three widths |
| ID-7 | A thread opened by a tap focuses its log (no ring on ‹); by the keyboard, `:focus-visible` as today | after a tap-open `document.activeElement` is `.chlog` (`tabindex="0"`, named), ‹ not; axe.py with no `scrollable-region-focusable` at the three sizes |

**Number One's rulings, placed** (one line each):

1. **Retry and Open in uppercase Antonio** (`--disp`, tracked, as SEND
   and ANSWER): stage 4's first deploy (4a), one CSS rule; a rules.py
   line ([faces]: `.chretry`, `.chopen` resolve `--disp` and uppercase)
   and the [outlines] check that their border stays transparent (it
   is: 12-failed-desk-after.png shows no line; the check keeps it so).
2. **The toast clear of the composer and the last bubble**: 4b. With
   the chats up, `#toast` sits on the composer's top edge (`--chfoot`,
   set by `chatGrow` and the composer's ResizeObserver), and while it
   shows the log's foot pads by its height, so the end (held by the
   existing scroll-to-end) is above it. Checked in targets.py's thread
   pass (Chromium) at 393x852 and 1280x800: the toast's rect meets
   neither `.chcomp`'s nor the last `.chm`'s, with "Number One is waiting
   on your answer" up and a queued bubble's Open last. +8 to +12 lines.
3. **"delivered" when the response opens**: yes, 4b. `chatPost` marks
   the message delivered once `/chat` answers 200 (`res.ok`, before the
   first event); the server has the message then, which is what
   "delivered" says. And **"working" in one place in the thread: the
   log's live mark** (under his message, where he looks); the header's
   status line stops saying "working…"/"stopping…" (Send already says
   Stop/Stopping…), and the list row's • • • is not drawn for the
   thread on screen beside it (the split). Test: a fake `/chat` that
   answers 200 and holds its first event: the mark "delivered" before
   any event, the header's status without "working", one working mark
   in `.chth`; then the first words, no mark. +3 to +5 lines.
4. **The rest of her list**:
   - **#6, reply bars in the kind's colour (ID-1)**: 4b. The mount
     carries the kind (`data-kind`, one line in `chatPaneShow`), the bar
     reads the avatar's colour from it (CSS, ~5 lines). ID-1's check
     (tests.js, each kind's bar class equal to its avatar's) comes
     forward from stage 5.
   - **#8, the header's facts**: the non-engineer status lines are 4b
     (`kind.status`, ID-2 above); the engineers' comma-joined facts into
     `factsHtml` spans and the branch fact to ⋯ stay **stage 8** (LA-3,
     with the Crew view that takes the admin facts).
   - **#18, the second ‹ in the split (LA-2)**: 4b, one width query
     (the thread's ‹ hidden while the list is beside it, the Code
     view's kept); tests.js: hidden in the split, shown at 393. LA-1
     (the two headers' height) stays stage 8.
   - **The disabled Send's contrast**: 4b, it is CO-2.
   - **The field's glow and border (#12)**: 4b, it is CO-1.

**5. Tests written first** (each passing on today's code before any
edit, then kept green; tests.js unless named):

- **`keepKbTaps` holds Send, ⋯ and the chips** (WebKit cannot run on
  this box): with the box focused, a touch `pointerdown` on `.chsend`,
  `.chmore` and a `.chqcard` chip is prevented and its `pointerup`
  presses it exactly once; and a line reading the list itself, so a
  selector dropped in the rewrite fails here, not only in qa_chat. 4b
  adds the composer in answer mode to it (Send armed).
- **The card's checks rewritten to the composer state**: they are
  tests.js's no1-questions-in-chat block (AC-2 to AC-5 and BUG-2, beside
  "the question on their screen"), not questions_ui.py, which is the
  Open questions view (`#oqrows`, `oqQHtml`): it runs unchanged as the
  neighbour. First, passing today: the request bodies of every answer
  (a single, a multi's picks with words, an open answer, the approval's
  three, a 409, Retry once) and the order of questions, written against
  the request log, not the card's markup, so they hold across the
  rewrite. Then, with 4b, the markup checks (`textarea.oqa`, the card's
  Send/Done) become the composer's: the field counted, Send's word, the
  placeholder, the draft aside and back.
- **The log's taps before `LOG_TAPS`**: one line per row of the table
  (a selector clicked, its function called once, nothing else), in
  today's order, so the table's order is pinned.
- **The ⋯ sheet's acts by kind**: each kind's rows, in order, as today's
  sheet draws them (made-up names: "Ana Reyes", a course "Harbour
  loop"), and each act's tap reaching its function; then the table
  must give the same.
- **One mount**: "several up at once" goes (no such case is left);
  in its place, a `chatsMount` into the course tab while the chats are
  up leaves one live mount, `chat` its thread, and a stream into a
  thread not on screen paints nothing and counts unread.
- **targets.py, axe.py, duo.py --gate** with the card up and armed (the
  fixtures `code_fake.QUESTION` and `APPROVAL` already drive them);
  keyboard.py's card line (`.chqcard .oqc`) and the armed box at 16px;
  **perf `chat-thread`** (the mount's paint and the log's taps are in
  its path).

**6. Net, in the gate's code lines** (growth.py counts the page's
`<script>` alone, comments out; CSS is beside it). From today's code,
in function lines first, then code lines (these functions run 0.85-0.9
code lines per function line):

| | Function lines |
|---|---|
| I: one mount (`chatMounts`, `chatLive`'s pruning, `chatFocus`, the capture listeners, the per-mount loop) | -15 to -22 |
| I: `LOG_TAPS` for the log's `onclick` and `chatLogTap` (~85 → ~40) | -30 to -45 |
| D: `kind.empty`, `kind.status` for the two chains | -5 to -10 |
| Q: `CHAT_MORE` and `kind.more` for the sheet's two branches and the 15-way tap | -15 to -25 |
| E: the card as the composer's state (arming, the aside draft, Send's word, `engAskCommit`), its field and Send out | +15 to +25 |
| the look: ID-7's focus, the toast (+8 to +12), CO-7's open and one working mark, CO-2's class, ID-1's kind, LA-2 | +15 to +25 |
| **all** | **-15 to -72** function lines |

**About -13 to -65 code lines; plan on -40.** Not the row's -200 to
-300: that counted the dock's mount mode and the dock's own sheets, gone
in stage 1, and E against `oqQHtml`, which is the Open questions view's
and stays; the card as a composer state is a cost, not a saving. CSS
about -5 to +15 (the card's field and acts out, the chips' checks, the
toast's anchor, ID-1's bars). The gate's refactor rule (net 0 or less)
holds for the stage at both ends: 4a is -55 to -90 code lines, 4b alone
grows by +25 to +45, which the stage's total pays for.

**7. Two deploys.**

- **4a, the spine** (I, D's reads with today's words, Q, `LOG_TAPS`)
  and ruling 1 (Retry and Open in `--disp`): a **patch**,
  `changelog.d/mendez-c35-chat-mount.md`; nothing else he sees changes
  and every moved check passes as it did. 60-90 minutes with the runs.
- **4b, what he sees** (E with CO-4..CO-6, CO-1..CO-3, ID-2, ID-6,
  ID-7, rulings 2-4): a **minor**, `changelog.d/mendez-c35-chat-composer.md`;
  `chatshots.py` before (on 4a, live) and after, then Uhura's re-score of
  the composer and the thread. 90-120 minutes.

Why two: as in 5.3, a moved spine is reviewed as "the same behaviour in
fewer places"; the composer's new state is reviewed with its pictures.

**8. What could hurt the captain.** The approval card is how Number One
asks him for a yes. It must never lose a question or answer the wrong
one. What holds it:

- **The answer is bound to the question it was armed for**: `m.ans`
  holds `{id, qid, gen}` from the moment Other…, Answer… or a multi's
  chip is pressed; Send posts that id and qid (an approval its `gen`),
  never "the question now drawn". If `engAskNow` no longer returns that
  question when Send is pressed, nothing is posted, the words stay
  (point 2). A tests.js line: armed on q0, a poll marks q0 done and
  draws q1, Send posts nothing and q1 is not answered.
- **The armed Send is an answer, never a message**: one `/answer`, no
  `/say`, no `/quick`, no `quickTry` (it bypasses `chatSend` whole);
  unarmed, Send is a message and no `/answer`. One tests.js line each,
  counting requests.
- **No question lost**: a failure brings the question back with its
  pick or words and Retry (today's AC-3, kept); a question the poll
  drops while armed disarms and keeps the words; `e.asked` is untouched.
- **One tap, one answer**: the 400ms settle on a new question (BUG-2's
  check, kept), and `keepKbTaps` dropping the late click.
- **Never "always"**: `ENG_APPROVE`'s three words and the screen
  card's filter, H1's checks kept as they are (AC-2, AC-5).
- **The server's own backstop, unchanged**: a stale `gen` or an answered
  question is the gateway's 409, which folds, said ("already answered").
- **Runs**: tests.js's block above, `questions_ui.py` bare (the Open
  questions view, unchanged), `qa_chat.py` (WebKit cannot run on this
  box: the keepKbTaps lines in tests.js stand in for its WebKit pass), `targets.py`, `axe.py`, `keyboard.py`, `duo.py --gate`,
  the full `run.sh` with perf as a job before each report, and
  `live-suite --changed` before each deploy is asked for (the inbox's
  queued bubbles read entries).

Out of scope, as ordered: `sw.js`, the classified and CSP blocks, the
architect's guard, the server, `engineer.py` and the gateway.

### 5.5 Stage 5: list, routing, voice

Pieces H, M and N of 2.3, the one Deepgram client of 2.3's note; ID-1,
ID-3, ID-4, ID-5, ID-8 and ID-9 of the spec, Uhura's #1-#4 and #17; and
Number One's four rulings on her 4b re-score
(`research/uhura-a1/chat-rebuild-4b-rescore.md`, given 2026-11-29).
Names, not line numbers: `lcars-ui/index.html` at 135931ba (0.430.0)
unless a file is named.

**0. First, its own patch (5a): the two marks Uhura saw in 4b.**

- **The gold line above the phone's composer** (her "stray 2px gold
  line": 02, 10, 14, 22, 26, 30) is the log's focus ring, my deviation 4
  in 4b, which Number One now takes back. `chatsShow` moves the focus to
  `m.log` whenever it was on nothing (a cold deep link, a row hidden by
  the tap); `[tabindex]:focus-visible` draws `2px solid var(--amber)`
  round the log, and on a cold load (no input yet) the browser counts a
  programmatic focus as `:focus-visible`, so the ring's top edge is the
  line over the composer and its corner the stub over the card. **After:
  under a finger (`kbShy()`), the focus is not moved into the log**
  (nothing types there; the element left focused is blurred, so the
  focus is the document's); at a mouse or a keyboard, the log as 4b
  built it, the ring kept for the keyboard. ID-7 is restated: a tap-open
  on touch leaves no ring and no focus on ‹; a desk's open focuses the
  log. Tests first (tests.js): `matchMedia` coarse, a cold route
  `chats/<id>` and a row's tap: `document.activeElement` is neither
  `.chlog` nor ‹; fine pointer: `.chlog`, as 4b's ID-7 line. Then
  chatshots' phone set shows no line (02, 10, 14, 22, 26, 30 again).
- **"sending…" beside the working mark** (30, 32): the rig is right and
  the page is wrong. chatshots' `fake.hold` keeps `/chat`'s route
  unanswered (`qa_chat.Fake.chat` appends the route to `held` and does
  not fulfil it), so the request is still waiting for its 200, and
  "sending…" is true; the answer's `.cwait` "working" (`chatMsgHtml`,
  `m.live && last`) is drawn from Send's frame, before the server has the
  message. **After, one mark at a time**: before the 200 his bubble's
  "sending…" alone (no answer bubble yet; the blinking ▮ waits); at the
  200 (`m.got`) "delivered"; from the first event (a tool, a word) the
  answer's working mark, and his mark clears. Send's Stop is unchanged
  (it is a control, not a mark). The test extends 4b's held-`/chat`
  line: held before the 200, one `.chmark` "sending…" and no `.cwait`;
  200 with its first event held, "delivered" and no `.cwait`; the first
  event, a `.cwait` and no `.chmark` under his bubble. An engineer's
  poll path already draws one mark (the pending bubble), unchanged.
- **Her "1px borders"** on the card's chips, `+`, the unlit Send and the
  toast's ANSWER: in the CSS each is `border:1px solid transparent`
  (`.oqc`, `.chqcard`, `.chplus`, the pills) or `border:0` (`.chsend`),
  and rules.py [outlines] passes with no chat entry in `OUTLINE_OK` but
  the header's rule. What she reads as a line is the fill's own edge on
  a near-black field. **No change to them**; so the question does not
  come back, 5a adds one Chromium line to targets.py's thread pass: the
  computed `border-*-color` of `.chqcard .oqc`, `.chplus`, `.chsend` (unlit)
  and `#toast .tact` has alpha 0, or a width of 0. If it finds one that
  draws, that border goes in 5a.

5a is a **patch**, `changelog.d/mendez-c35-chat-marks.md`, +4 to +10
code lines; 30-45 minutes with the runs.

**1. The list today, and the one it leaves.**

Today (function lines): `chatRows` 29 (sections computer, aboard,
reports, courses, archived; the roles with a report and no thread; the
Crew notes and Routines rows unshifted into reports; `oq`), `chatRowBtn`
5 (the one row template, shared already), `chatRowHtml` 15 (notes,
routines, a role's report with NEW, a thread with dots / count / dot),
`chatListHtml` 7 (Open questions, Computer, the Crew from
`engRowsHtml`, Aboard, Reports, Courses, Archived), `chatListPaint` 15
(also `#chfoot` shown with the key and the status line "n waiting" or
"the computer, the crew, the reports"), `chatBadge` 9 (the header's
Chats count), `engRowHtml` 21 (a seven-way badge chain: ANSWER, dots,
dot, job, #n SEAT, pinned, off; the pin mark, "n waiting", the gauge
chip), `engJobBadge` 5, `engRowsHtml` 14 (no key: a "The crew" row with
⚒; Number One first; Queue and Rooms rows; Dismissed folded),
`queueRowHtml` 15, `rmRowHtml` 5, `oqRowHtml` 9, `notesRowHtml` 6,
`rtChatRowHtml` 7, `engGaugeChip` 6, `chatRowTap` 32 (a 17-way dispatch
on `data-*`), `chatSwipe` 40, and `chatsUp`'s list markup (the `#chfoot`
field and Add engineer). About 240.

The badges are three chains for one cell (`chatRowHtml`'s, `engRowHtml`'s,
and the door rows' each their own). **`convBadge(x)`** replaces them: one
ordered table `CONV_BADGES = [[test(x), html(x)], …]`, first match wins,
in today's precedence: ANSWER (a question waits for him: an engineer
blocked, Number One's asks, Open questions' count) > the dots (working,
not on screen) > an unread count > the unread dot > NEW (a role's report)
> job > #n SEAT > pinned > off. A row is `{kind, title, when, prev, x}`
and the cell is `convBadge`; `engRowHtml` and `chatRowHtml` become one
`convRowHtml(row)` over `chatRowBtn`.

**What stage 5 leaves**: one list, `convRows(q)`, drawing
`[strip] [Open questions] Computer · Crew · Aboard · Reports · Courses ·
Archived · Dismissed` from one array of rows, one `convBadge`, the swipe
and the tap kept (the tap's door branches shrink to one `data-door` row
of a table, below). Its look (ID-3, ID-4, ID-8, ID-9, Uhura #1-#4, #17):

```
 ┌ .chhdr ───────────────────────────────────────┐
 │ ‹  CHATS                 [RECEPTIONIST]  [+]  │  no status line unless
 │    2 waiting                                  │  something waits (ID-8)
 ├ .chfindw ─────────────────────────────────────┤
 │ [ search the chats                          ] │
 ├ .chdoors (in the list's flow) ────────────────┤
 │ (≡ QUEUE 2) (# ROOMS •) (↻ ROUTINES) (@ NOTES 1)│  .pill, drawn icons, 44px
 ├ #chrows ──────────────────────────────────────┤
 │ (?) Open questions          ANSWER 2          │  stays a row: it waits
 │ COMPUTER                                      │
 │ (C) How far did I ride in May?   2m           │
 │ CREW                                          │
 │ (N1) Number One                 ANSWER        │
 │ (OK) Lt. Okafor   handover due   •            │  share only past the mark (ID-5)
 │ …                                             │
 └───────────────────────────────────────────────┘
  no key:  CREW / The crew needs the engineer key on this device. [GIVE THE KEY]
  +, key on the device:  a sheet - New computer chat / New engineer…
```

- the strip's pills keep the rows' `data-queue`, `data-rooms`, `data-rtv`
  / `data-rtnew`, `data-notes` (spec, "What must survive"), so
  `chatRowTap`, buttons.py and routines_ui.py find them where they look;
  their icons are the drawn set (`ic()`), so ≡ # ↻ @ leave the page's
  glyphs; their counts are facts beside the label ("Queue 2"), never a
  badge's colour. Queue and Rooms show with the key, Routines and Notes
  always (A4). **Open questions stays a row** (not a pill): it is the
  one door that is something waiting for him, and its ANSWER count must
  sit where the ANSWER rows are (the "badge that hides a question" of 8).
- `#chfoot` (the add-an-engineer field and its button) goes; `+` with the
  key opens a two-row sheet (`lcarsPrompt` for the name, its button
  "Start"); without the key `+` starts a computer chat at once (ID-4).
- the no-key row (⚒, "give the engineer key to talk to the engin…")
  becomes one plain line in the Crew section and a 44px **Give the key**
  (`engKeyAsk`); `GLYPHS_LEFT` loses ⚒ (ID-9). A new voice order, "give
  the engineer key", calls the same.
- the status line under CHATS is drawn only when something waits ("2
  waiting"; ID-8), whole at 320.
- #17's missing thread: a link to a thread not on this device opens the
  thread pane's empty state ("This conversation is not on this device."
  and **New chat**), not the list with a red toast (routing, below).

**2. Routing: every door into a thread, and the one finder.**

Today's doors (each its own resolve, refuse and open):

| Door | Today | Resolves by |
|---|---|---|
| a row's tap | `chatRowTap` → `chatsOpen(id)` or `engThread(name).id` | `data-id`, `data-eng` |
| a link / reload / Back | `chatsRoute(a)` → `chatsOpen` or `chatsShow` | the url's id, `chatFind` / `engThreadFor` |
| any caller | `chatsOpen(id)` (nav → `navOpen`; the list under; the desk's focus) | `chatFind` |
| `openChat(ask)` | the computer's thread, then `chatSend` | - |
| Number One | `engNo1(text)` (the key, a start if off, an order) | `NO1` |
| a crew entry | `crewChat(e)` (a role, Number One, an engineer) | `crewAuthor` |
| a toast's Open / Answer | `engAskWatch`'s Answer → `engNo1`; recipes' `chatsOpen` | - |
| "next unread" | `chatNextUnread` (the computer's threads only) | `chatUnread` |
| the deck | `lcarsDeckChat(id, o)` (person, arch, an engineer by title) | `chatFind`, `engThread` |
| a spoken name | `chatTalkTo` (engineer, then role, then a url slug), `engDeploySaid`, `engRefreshSaid`, `engDismissSaid`, `engPinKnown`, `queueSaid`/`queueJobSaid` | `engFind`, `crewFind`, two copies of the "this engineer" regex, `engDismissSaid`'s own matcher |

**After: one finder and one door.** `convFind(want, {in})` takes an id,
a slug, a title or a spoken name ("the yeoman", "chief reyes", "this
engineer", "him", "number one") and gives `{t}` or `{why}` (the refusal's
words): the thread on screen for "this engineer"; then an engineer by
`engFind`'s rule (kept: exact name, a word, every word, a part); then a
role by `crewFind`'s; then Number One. `engFind(list, want)` stays the
matcher (the queue's two orders run it on the queue's list); `crewFind`,
`engPinKnown`, the regex copies and `engDismissSaid`'s matcher go into
it. `chatGo(t, {ask, focus})` is the one door (not `convOpen`: that name is the conversation's Deepgram socket): nav → its course, the
list under on a phone, the key asked for when the kind is the crew's,
Number One started if off (what `engNo1` does), an order sent if `ask`.
`chatsOpen`, `openChat`, `engNo1`, `crewChat`, `chatTalkTo` and
`lcarsDeckChat`'s open become one-line callers of it (the deck's bridge
names kept whole: `deckboot.js` and `deckvoice.py` pin them). A finder
that finds nothing by id draws the empty state of #17. `chatNextUnread`
walks the one list in its order, so an engineer's unread or ANSWER
counts, which today it skips: a visible change, said in 5c's fragment.

**3. Voice: the chat's `…Said` wrappers as VCMDS rows.**

VCMDS rows already carry `when:` (match only if) and the `fd` field. The
stage adds **`in:`**, a guard the runner checks before `fn`: `in:
"thread"` (a chat on screen), `"eng"` (an engineer's or Number One's on
screen), `"no1"`, `"list"`, each with the row's **`off:`**, the refusal
said as today, word for word. The order's runner (where `when:` is read today) refuses with
`vRefuse(row.off)` when the guard fails, so the wrapper's first line goes
into the row. The 32 chat wrappers at 135931ba, sorted:

| Become rows (guard + call; the words kept in `off:`) | 15 |
|---|---|
| `chatStopSaid`, `chatMarkUnreadSaid`, `chatMarkReadSaid`, `chatNewSaid`, `chatGoOnSaid`, `quickAskSaid`, `crewChatSaid`, `engInboxSaid`'s guard, `engPastSaid`'s guard, `engClearSaid`, `engPinSaid`, `engRefreshSaid`, `engDeploySaid`, `engDismissSaid`, `chatTalkTo` (into `convFind` + `chatGo`) | |

| Stay, as real code | 9 |
|---|---|
| `chatSendSaid` (the code sheet's send first, files alone sendable), `chatQuoteSaid` (finds the last answer), `chatTalkSaid` and `chatOutSaid` (voice I/O, the output's two refusals), `recipeSaid`, `recipeAgainSaid`, `recipeListSaid` (a recipe by name, its plan), `engInboxSaid`'s and `engPastSaid`'s pick by number or name (the guard leaves, the pick stays) | |

| Not this stage's | 8 |
|---|---|
| `rmOpenSaid`, `rmInSaid`, `rmTellSaid`, `rmArchSaid`, `rmCloseSaid` (Rooms: stage 6 folds them with the page), `queueSaid`, `queueJobSaid`, `queueUnpairSaid` and `queueConfirmSaid` (the Queue view: stage 8's Crew view) | |

(`engInboxSaid` and `engPastSaid` are counted in both: their guard goes,
their pick stays. `oq*Said`, `soc*`, `note*`, `yeo*`, `rt*` and `cod*`
are not the chat's and are untouched.)

**The rule stands**: every console feature keeps its voice order. **The
proof that none was lost** is a tests.js block written first, on today's
code: `test/chatorders.json`, generated once from today's VCMDS, lists
every row whose `fn` reaches a chat function (~131), each `say` and
alias with the row's `say` it resolves to by `vMatch`, and for each of
the 15 guarded rows the context it is refused in and the refusal's words
(spoken with no chat open; in the computer's thread for an engineer's
order). The block asserts each phrase still resolves to the same row,
each call reaches the same function (a spy on it), and each refusal is
the same text; it runs unchanged after the rows move. The existing
`vMatch` checks (longest phrase wins, the dictation-paused whole
utterance, `KEYS` with no order) stay as they are, in meaning and in
text. deckvoice.py covers the deck's spoken orders to a thread
(`lcarsDeckVoice`), unchanged.

**4. The three Deepgram sockets.**

`dgOpen`/`dgWire` (dictation, 180 lines), `pttDown`/`pttWire` (hold to
talk, 111) and `convOpen`/`convHear` (conversation, 52) each build
`new WebSocket(url, pttProto(token))` and the same wiring: the token
fetch (`pttToken`), the url (`dgUrl` and `pttUrl` are two builders of
one url), the worklet (`PTT_WORKLET` is `DG_WORKLET` renamed),
`audioWorklet.addModule` from a blob, the open timeout, `onopen` sending
what was queued while it opened, one retry on a drop that heard
something, the `Results` / `is_final` / `UtteranceEnd` parse. **Shared,
then**: open, wire, parse, retry - one `dgStream({params, onFinal,
onInterim, onUtterance, onFail})`. **Kept apart**: the buffering and
the life of each: dictation's `KeepAlive` while paused, its wake words
and `dg.carry` across a reconnect and its back-off through `vListen`;
hold-to-talk's queue while opening, a tap that is not a hold dropped,
`CloseStream` on release and its send; conversation's byte cap on the
queue (`qbytes`), the barge-in (`convBarge`) and the iOS audio routing
(2.5, untouchable). -50 to -100 code lines.

**It is its own deploy (5d), after the list's**, not part of 5b or 5c:
it is the voice of dictation as well as the chat's, its checks are
other checks (ptt.py, e2e.py, speech.py, recording.py, deckvoice.py),
and a regression in it is felt on an iPhone, where this box cannot run
WebKit. Mixed with the list's pictures, a reviewer could not tell a
voice regression from a layout one. If Number One prefers, 5d can be a
stage of its own after stage 8; nothing in 6-8 depends on it.

**5. What he sees after, each criterion** (tests.js unless named):

| | After, in one line | Proved by |
|---|---|---|
| ID-1 | The list's avatars and the thread's bars in one colour per kind (the bars closed in 4b, #6); the strip's pills carry no kind colour | 4b's bar line kept; a line that every `.chav` on the list carries its row's `k-*` class and no pill does |
| ID-3 | Queue, Rooms, Routines and Notes are one strip of `.pill` doors under the search, drawn icons, counts as words; no door is a chat row | no `.chrow` with `data-queue`/`-rooms`/`-rtv`/`-rtnew`/`-notes`, the pills carrying them, with and without the key and a routine; targets.py 44px at 393 and 320; buttons.py each door opens its view; rules.py [icons] with ≡ # ↻ @ gone |
| ID-4 | No field or button at the list's foot; `+` with the key is a sheet (New computer chat, New engineer…), without it a chat at once | `+` both ways, the prompt from the row, no `.chfoot` in the view; targets.py on the sheet at 393 |
| ID-5 | A crew row shows no context share below the gauge's mark; at or past it "84% full" or "handover due"; the thread's header keeps CTX | a row at 40% (nothing) and one past the mark (the words) |
| ID-8 | No status line under CHATS when nothing waits; "n waiting" whole at 320 | an empty journal: `#chlstat` empty and hidden; one waiting answer: "1 waiting"; targets.py at 320, within its width |
| ID-9 | No key: one line in Crew and a 44px Give the key, no glyph; "give the engineer key" said does the same | the line and the button opening the key's prompt; `vMatch` on the new order; rules.py [icons] with `GLYPHS_LEFT` less ⚒ |
| #17 | A link to a thread not on this device opens its pane's empty state with New chat; no toast | a cold route to `chats/sid-gone`: the pane's line and button, no `#toast.on`; back.py's cold deep link |

**6. Tests written first** (each passing on today's code before any
edit; tests.js unless named):

- **The chat's orders** (`chatorders.json`, point 3): every phrase to its
  row, its function and its refusal words.
- **The doors**: each door of point 2's table opens the same thread as
  today (an id, a slug, a title, "this engineer", a role, Number One, a
  nav thread to its course, the deck's `lcarsDeckChat` for a person, the
  architect and an engineer by title), the list under it on a phone.
- **An engineer first met counted as read** (row 5's unpinned risk): a
  fresh device (`lcars.eng.seen` empty), the list fetched: no engineer
  row unread, the Chats count 0 but the ANSWER rows; one later active is
  then unread.
- **The badges' precedence**: each pair of states on one row (ANSWER with
  unread, with working, with a job, with SEAT; working with unread; job
  with pinned), the badge drawn, against today's chains; and the header's
  Chats count unchanged across the same fixtures.
- **back.py** (Back from a thread to the list, out of the chats, a cold
  deep link at a phone's size), **buttons.py** (each door from its
  button, the strip's pills by their `data-*`), **deckvoice.py** (the
  deck's orders to a thread), **ptt.py**, **speech.py** and **e2e.py**
  (5d's: hold to talk, the speech queue, voice typing) run bare on
  today's code and are kept green; ptt.py gains a line on a drop that
  heard something reopening once, so 5d's shared retry is pinned first.
- chatshots.py's list set (list, crew, empty, no key, the missing
  thread) before 5c, on what is live.

**7. Net, in the gate's code lines** (from today's code; function lines
at about 0.85 code lines):

| | Code lines |
|---|---|
| 5a: the focus under a finger, the marks one at a time, the border probe (tests aside) | +4 to +10 |
| H: `convBadge` and one `convRowHtml` for three chains; the door rows to a strip; `#chfoot` and its two handlers out; the tap's door branches to a table | -30 to -55 |
| ID-4's sheet, ID-9's line and button, ID-8, #17's empty state, the new voice order | +15 to +25 |
| N: `convFind` and `chatGo` for the finders and the doors' copies (`crewFind`, `engPinKnown`, the regex copies, `engDismissSaid`'s matcher, `chatTalkTo`'s chain) | -20 to -35 |
| M: 15 wrappers into rows with `in:`/`off:`, the runner's guard (+6) | -45 to -75 |
| **5a-5c** | **-75 to -130** |
| 5d: one Deepgram stream client | -50 to -100 |
| **stage 5 with 5d** | **-125 to -230** |

Against the re-estimate's -105 to -215, about the same; plan on -100
without 5d and -175 with it.

**As built** (the gate's code lines per deploy): 5a **+9**; 5b **-40**
with the outbox guard Number One added; 5c **+12** with its review;
the 5c fixes after Uhura's re-score (the toast over the list and the
sheet, the seat's fact under CHATS, the desk's ‹ and focus) **+11**; 5d
**-60** (`dgStream`, `pcmWire`, one worklet; the retry kept the
conversation's own, since only it reopens a drop). **Stage 5: -68**,
two fifths of the plan: H's strip and rows cost what the old door rows
did, and the wrappers' rows kept their refusal words (3, "The floor from
the actuals"). Lower than the re-estimate's middle for the
wrappers because the Rooms' five and the Queue's four are left to the
stages that remove their views (their wrappers fold with the page). CSS
about -10 to +10 (the door rows' avatar classes out, the strip in). The
refactor rule (net 0 or less) holds for each deploy but 5a (+4 to +10),
which the stage's total pays for, as 4b's did.

**Four deploys**:

- **5a, the marks** (point 0): a **patch**, first, as ordered.
- **5b, the spine** (N, M: `convFind`, `chatGo`, the rows with `in:`):
  a **patch**, `changelog.d/mendez-c35-chat-routing.md`; nothing he sees
  changes, every moved check passes as it did. 60-90 minutes.
- **5c, the list** (H, ID-3, ID-4, ID-5, ID-8, ID-9, #1-#4, #17, the
  "next unread" walk): a **minor**, `changelog.d/mendez-c35-chat-list.md`;
  chatshots before (on 5b, live) and after, then **Uhura re-scores the
  list and the empty states** (her areas "list" and "empty states", 2.0
  at the start). 90-120 minutes.
- **5d, one Deepgram client**: a **patch**,
  `changelog.d/mendez-c35-one-deepgram.md`; ptt.py, e2e.py, speech.py,
  recording.py, deckvoice.py as jobs. 60-90 minutes; "not checked on an
  iPhone" in its report.

**Uhura's top three for the thread, placed** (Number One's ruling 4):

1. **One bubble for his words, files and quote (#10)**: stage 7 (one
   picture type), where the image and file chips are rebuilt; the ▯ and
   ↓ glyphs to drawn icons there.
2. **The tool-step chip (#9)**: **stage 6**, with G (the renderer's
   sender line), since Rooms' bubbles then draw through the same
   `chatMsgHtml` and the chip is drawn once for both: ⚙ to a drawn
   gear (a new `ic()` path; there is none today), the label in `--sans`, a fold caret that stays
   when open; `GLYPHS_LEFT` loses ⚙ (the [icons] pin falls, never
   rises). About +2 to +6 code lines.
3. **The header's facts (#8)**: stage 8, with the Crew view (LA-3), as
   4b's ruling placed it.
The list's cleanup (#1-#4, #17) is this stage's own (5c, above).

**8. What could hurt the captain, and what holds it.**

- **A voice order that stops working**: `chatorders.json`'s block
  (every phrase, its row, its function, its refusal words), written
  first and unchanged across 5b; the `vMatch` checks unchanged; KEYS'
  every-key-has-an-order check; deckvoice.py for the deck's; the help
  panel built from VCMDS, so a row moved is a row still listed (its text
  compared in the block).
- **A thread that opens the wrong conversation**: the doors block (each
  door to the same thread as today, by id, slug, title and spoken name);
  `convFind` refuses rather than guesses (no part-match across two
  engineers: two hits by a part are a refusal naming both, a tests.js
  line with "Ana Reyes" and "Ana Brandt"); "this engineer" only from an
  engineer's thread on screen; back.py's cold deep link; the deck's
  bridge names pinned by deckboot.js; and an id not on the device an
  empty state, never the computer's thread.
- **A badge that hides a question waiting for him**: `CONV_BADGES` puts
  ANSWER first (the precedence block), Open questions stays a row with
  its count, the header's Chats count is the same sum
  (`chatUnreadTotal() + engAnswerCount()`, the block's fixtures), and
  `engAskWatch`'s toast ("Number One is waiting on your answer", with
  Answer) is untouched; 5c's "next unread" reaches an ANSWER row first.
- **A first visit lighting every engineer** (the `seen` seeding): its
  line first, above.
- **Runs**: tests.js's blocks above; back.py, buttons.py, deckvoice.py,
  ptt.py, speech.py, e2e.py (the heavy ones as jobs); targets.py, axe.py,
  keyboard.py, duo.py --gate on the list and its sheet; qa_chat.py (the
  keepKbTaps lines stand in for WebKit); perf's list scenarios with
  `chat-thread`; the full `run.sh` with perf before each report; and
  `live-suite --changed` before 5c's deploy is asked for (the list reads
  entries: the roles' reports, Open questions, Crew notes).

**Decisions for Number One** (recommended first):

1. Open questions stays a row in the list (it waits for him), the other
   four doors pills - or all five pills.
2. Crew notes joins the strip as a fifth door (it is not a conversation)
   - or stays a row under Reports.
3. 5d in this stage, after 5c - or a stage of its own after stage 8.

Out of scope, as ordered: `sw.js`, the classified and CSP blocks, the
architect's guard (its names kept whole: a writer moved or renamed in 5b,
`chatGo` among them if it writes the engineer key's routes, is named
in the guard again, test first), the server, `engineer.py` and the
gateway.

### 5.6 Stage 6: Rooms as a kind

Piece K of 2.3 and G's sender line; Uhura's #9 (the tool-step chip, placed
here by Number One's ruling 4 in 5.5). The Rooms page folds into Chats:
a project room is a row of the list and a thread of the chats' mount, and
`/ui/rooms` and `/ui/rooms/<id>` land in the list. Names, not line
numbers: `lcars-ui/index.html` at ff1ab6c0 (0.431.2 and the token guard)
unless a file is named. A brief, for approval: nothing is built until it
is approved.

**1. The map: the Rooms page today, and what each piece becomes.**

The Rooms block ("the Rooms page", rooms.md 6, 20, 22) is 918 code lines
in 77 functions, by the gate's count. It has two halves. The **model**,
about 400 lines, is the crew's messages. It stays. The **shell**, about
510 lines, is the page drawn around them. It goes or is reshaped:

| Piece today | Code lines | After |
|---|---|---|
| **The model**: `roomTitle`, `rmRow`, `rmIndex` (a main room's DMs folded in), `rmLand`, `rmRooms`, `rmSeen*`, `rmArchived`/`rmArchWrite`/`rmArchive`, `rmOrder`, `rmDefaultTo`, `rmToChoices`, `rmTo`, `rmSayOf`, `rmSlug`, `rmPoll`, `rmArchLand`, `rmPendSettle`, `rmConvOf`, `rmConv`, `rmRoomOp`, `rmNew`, `rmRename`, `rmClose`, `rmSaid`, `rmEngSaid`, `rmFolded` | ~400 | **stays**: the rows are the truth (`engineer.py threads_from_rows`), and the poll, the seen marks and the archive entry are the same for a row of the list as for a page |
| `openRooms` (25), `rmShow` (27), `rmListShell` (13), `rmDeckUp` (4), `rmShown` | ~70 | **go**: the chats' dialog is the only one (`chatsShow`); a room opens by `chatGo` like any thread, the deck's talk sheet's solo frame included (`chatSolo`) |
| `rmListPaint` (32), `rmKind`, `rmIni`, the list's sections and folds | ~35 | **a section of the list** (`convRows`): **Rooms**, under Crew. Its rows are `convRowHtml` rows of kind `room`: avatar `#`, `k-queue`, the last line "Kim: …", the unread dot by `rmSeen`. Closed and Archived are folds inside the section, as the chats' Archived is |
| `rmRoomShell` (20), `rmRoomPaint` (39), `rmStatus` (6), `rmTwo` | ~65 | **a `CHAT_KINDS` row**, `room`: `title`, `status` (rmStatus's words: "project room · to Number One"), `placeholder` ("your message"), `who`, `more`. The chats' mount draws its header, log and composer, so the "pick a room" pane, the room's own ‹ rule (`rmTwo`) and `.rmview`'s CSS (24 lines) go |
| `rmItems` (17), `rmShownRows`, `rmFrom`, `rmDay`, `rmClock` | ~30 | **the row's `log(t)`**: the items the mount's keyed painter draws, with Earlier and the day lines. `RM_PAGE`'s window is kept, so perf's `rooms-room` (2000 rows) is unchanged in cost |
| `rmMsgHtml` (23), `rmPendHtml` (9), `rmLogPaint` (21) | ~55 | **go into `chatMsgHtml`**, with G's sender line (below). One bubble renderer for a room's row, a pending send and a thread's message |
| `rmSend` (40), `rmSendBox` (13) | ~55 | **`CHAT_ADAPT.room`** under `chatSend` (below). `rmSendBox` goes into the composer's Send |
| `rmFileAdd`, `rmFilesPaint`, `rmFilesCan`, `rmFilesClear`, `rmLightTap`, `rmFilesWire` | ~65 | **go**: the room's files are the thread's `att`, with the mount's chips, picker, paste and drop (`chatFilesWire`). `rmFilesCan`'s line becomes the row's `files` words. Stage 7's `rmFile*` row is done here, and its range loses them |
| `rmTap` (64), `rmHoldWire` (26), `rmKey`, `rmInput`, `rmEscape`, `rmBack`, `rmUp` | ~115 | **go**: `chatRowTap` (a `data-rm` row is a thread row), the mount's keys and Escape chain, and `chatSwipe` for a row's Archive. The long press goes (decision 4) |
| the five room acts in `#rmsheet`: **Rename**, **Close the room**, **Reopen**, **Archive**, **Restore** (Unarchive) | in rmRoomPaint/rmTap | **`kind.more` rows**: `rename` (ask: `lcarsPrompt`, the heading prefilled, then `rmRename`), `close` and `reopen` (`when` by `x.closed`, project rooms only: `rmClose`), `arch` and `unarch` (the chats' own Archive row, calling `rmArchive` for a room) |
| New room (`+`, `#rmnew`: a heading and an opening message) | in the shell | **a row of the list's `+` sheet**: New computer chat / New engineer… / **New room…** (`lcarsPrompt` for the heading, then `rmNew`). The room opens with its box focused. The opening-message field goes: the first message is typed into the room's box (decision 3) |
| the To chip and its picker (`#rmto`, `#rmtopick`) | in the shell | **a chip beside Send** in the chat's `.chcomp`, drawn for kind `room` only, where it sits today. Its picker becomes a `chatSheet` list. The choices and the default are `rmToChoices`/`rmDefaultTo`, unchanged |
| `rmOpenSaid`, `rmArchSaid`, `rmCloseSaid` | 17 | **VCMDS rows** with `in:`/`off:` (5.5's runner), their refusal words kept. `rmInSaid` and `rmTellSaid` **stay** as code: they parse a room and an engineer out of one phrase |
| the strip's **Rooms** pill (`data-rooms`, with its unread count) | in `chatDoorsHtml` | **goes**: the strip is left at three (Queue, Routines, Notes). The count moves to the section's heading, "Rooms · 2 new" |

**rmSend into chatSend** (deferred from stage 3): `CHAT_ADAPT.room` is
the poll adapter's twin. It differs in three ways:

- **It is addressed.** `u.to` is the To chip's pick (`rmTo`), carried on
  the bubble. `rmSayOf` turns it into the route (`who`) and the room
  (`thread`), and `engSayPost` sends `{message, attachments, thread}`,
  starting an engineer who is off, as both adapters do now. A project
  room's bubble to someone other than Number One shows "→ Kim" (today's
  `toShown`).
- **Its answer is a row, not a transcript.** The poll adapter's answer
  is the engineer's transcript, read by `engPoll`. A room's answer is a
  `crew_msg` row filed in the room: an engineer's report reaches the
  room through its `room::` header line (rooms.md 4.2, 21). So `took`
  starts `rmPoll`, not `engPoll`. The pending bubble (`out: t =>
  rm.pend`, the `u` objects of `chatSend`, each with `room`, `to` and
  `after`) settles into its row by `rmPendSettle`, unchanged.
- **Its marks are the seat's.** `land("queued", "#2 in line, after
  Kim")`, `land("delivered")`, `land("failed", words)` with Retry
  (`chatRetry` on the thread `room-<id>`). There is no answer bubble and
  no working mark: an engineer's turn is in their own thread, and the
  room's row link "in Kim's conversation ›" leads there. A closed project
  room spoken into is shown open again (`rm.ov`), as today.

A room's thread is `{id: "room-<id>", kind: "room", room: <id>}`, made by
`chatFind` from `rmFind`. It is never saved in `lcars.chats`, since its
messages are rows: `chatSave` skips the kind, and so it needs no store
migration.

**G, the sender line**: `chatMsgHtml` learns a message's `from` (a name,
drawn above the bubble in its `shipHue` colour, as `.rmn` is today) and
`to` ("→ name"), and three marks: waiting for the seat, cancelled, and
the misaddressed mark ("addressed to deck2, which does not exist"). A
room's row becomes `{role: frm === "captain" ? "user" : frm === "ship" ?
"ship" : "asst", from, to, text, files, at, marks, conv}`. Number One's
and the engineers' own threads draw no sender line: their speaker is the
thread's. **#9, the tool-step chip**, is drawn once in the same renderer
for both: ⚙ becomes a drawn gear (a new `ic()` path), its label in
`--sans`, and a fold caret that stays when open. `GLYPHS_LEFT` loses ⚙,
so the [icons] pin falls.

**2. What must not be lost, and the test that pins each before any
edit** (each passing on today's code; tests.js unless named):

| What | Pinned today | Written first |
|---|---|---|
| A room's **sender line**: the speaker's name in their colour above the bubble, the captain's on the right, the ship's lines small | tests.js's rooms block ("crew on the left with the speaker's name", `.rmn`) | the name's `--hue` per sender (Number One's purple, an engineer's dealt colour), and the "→ name" rule: shown in a project room for anyone but Number One, never for a report to him in his own room or a project room |
| The **five room acts**: Rename, Close, Reopen, Archive, Restore | rooms_ui.py (closed and reopened), tests.js (archive) | one line each: the optimistic state in the tap's frame (the new name, the row under Closed or Archived), the body `POST /engineer/number-one/thread` gets (`{op, id, name}`) or the `rooms` settings entry's `archived`, and a refusal undone with its toast's words ("not renamed: …"). Also a crew room's refusals: "only a project room is renamed", "a crew member's own room is never closed" |
| The **misaddressed mark** | tests.js ("addressed to deck2, which does not exist", its `misrouted::` line not drawn) | kept as written: the assertions move to the mount's log, word for word |
| **"in X's conversation ›"** | tests.js ("a link to its place in Number One's conversation") | its tap: Number One's thread opens; a migrated copy's `src::` opens that earlier conversation (`engPast`); an engineer's row opens theirs; a row from someone with no conversation has no link |
| **Number One's room messages** drawn as today: in his thread, a turn whose words begin `room:: deck` or `[thread deck]`, his reply `to:: no1`, and the inbox's "(held since …)" | engFrom's checks (the tag), not the drawing | a snapshot of `chatMsgHtml`'s text and classes for each of those transcript lines, in Number One's thread and an engineer's, taken before G touches the renderer: the header line never drawn, the from label and the ship's lines as today |
| **Every room voice order** | chatorders.json: the 13 room rows' phrases and their functions | their refusals, which the file does not hold yet, added to its `guards`: "no room called X" (open, in, archive, restore, close, reopen, rename), "say what to tell them", "say what to tell <name>", "no engineer called X". Their phrases and rows stay fixed; their `fn` column changes in 6b's commit, row by row (decision 5) |
| **Every door into a room** | buttons.py's `rooms_view` (the strip's row, ‹, Escape, Back, the palette); rooms_ui.py (the door, a send, a room made, closed and reopened, Back and Escape) | one tests.js line per door, each landing on the same room as today: the Rooms pill (after: the section), a cold `/ui/rooms` (the list, the Rooms section in view) and `/ui/rooms/<id>` (that room, the list under it on a phone), a code reference's back (`codRefOpen` with `cod.rm`: the room again), the deck (⋯ Rooms in the talk sheet, solo: the page stays one pane), the front door's "open the room" (`fdoorOrderOpen` with `o.room`) and `fdoorRoom` (the project room on screen), the palette's "view · rooms", and the voice. Also **a report's room line**, read as an engineer's report filed in a room by its `room::` header: its row in that room, with no "→" (question 6) |

Back and the url: back.py gains a room (Back from it is the list, and
from the list out of the chats, at a phone's size, a cold deep link
included).

**3. What he sees after.**

```
 phone 393, the list                      phone 393, a project room
 ┌──────────────────────────────────┐     ┌──────────────────────────────────┐
 │ ‹  CHATS                    [+]  │     │ ‹ (#) Deck redesign          ⋯   │
 │ [ search the chats             ] │     │      project room · to No.1      │
 │ (≡ QUEUE 2) (↻ ROUTINES) (@ NOTES)│     ├──────────────────────────────────┤
 │ (?) Open questions     ANSWER 2  │     │        today · Sun Nov 29        │
 │ COMPUTER                         │     │ NUMBER ONE                       │
 │ (C) How far did I ride…    2m    │     │ ┌ Kim takes the lift …        ┐ │
 │ CREW                             │     │ 14:02 in Number One's conv… ›    │
 │ (N1) Number One                  │     │ KIM → NUMBER ONE …               │
 │ (OK) Lt. Okafor   handover due • │     │                 ┌ Ship it.     ┐ │
 │ ROOMS · 1 new                    │     │                  ✓ delivered     │
 │ (#) Deck redesign  Kim: done  •  │     ├──────────────────────────────────┤
 │ (#) Release notes  You: ok  3h   │     │ [+] [ your message   ] [To No.1] │
 │ ▸ Closed (2)  ▸ Archived (1)     │     │                          [Send]  │
 │ ABOARD …                         │     └──────────────────────────────────┘
 └──────────────────────────────────┘      ⋯: Rename… / Close the room / Archive
```

- **The list, phone and desk**: Rooms is a section under Crew, shown
  with the engineer key, as the pill was. Its heading carries the count
  of new rooms, as a fact. Its rows are project rooms: the unread first
  when "unread rooms" is said, then by newest message, with Closed and
  Archived as folds at its foot. With no project room it is one line,
  "No project rooms. + makes one". The strip is three pills. At a desk
  the section is the same, in the 340px list pane.
- **A room, phone**: the chats' thread pane. ‹ goes back to the list, ⋯
  opens the room's acts, the log is the mount's with sender lines, and
  the composer has +, the box, the To chip (a sheet of choices in a
  project room; in a crew room a toast saying whom it goes to, as now)
  and Send. Its look is the thread's own, so the room's own classes
  (`.rmn`, `.rmm`, `.rmto`, `.rmcomp`) go into the chat's.
- **A room, desk**: the list beside it, as any thread; no "pick a room"
  pane (the chats' own empty pane). A room's ‹ is the thread's desk rule
  (5c: none where the list is beside it).
- **The crew's own rooms** (Number One's room and each engineer's, "main
  rooms"): **not rows** (decision 1). Each would sit beside the same
  person's Crew row and tell the same story. They open from that
  person's thread, ⋯ **Their room** (Number One's: **His room**), which
  replaces today's ⋯ Rooms row in an engineer's and Number One's sheet.
  They also open by voice, "open number one's room" and "tell O'Brien
  …", as today.
- **The Rooms pill**: it goes, and the strip is left at **three**.
  Number One's lean, and mine.
- **The deck's talk sheet**: ⋯ Rooms opens the list at its Rooms
  section in the same frame (solo), and a room is one pane there, as
  today.

**4. Tests first, and the pictures, before any edit, on what is live.**

- The tests.js lines of point 2, the chatorders.json guards, and back.py's
  room, each passing on today's code.
- **chatshots.py's rooms set**. It has none today, so it is written
  first. The rig: `qa_chat.Fake` with `crew_msg` and `crew_room` rows and
  the thread route. The shots, at 393x852 (touch) and 1280x800: the rooms
  list with a new one; a project room with three senders, an addressed
  message, waiting, cancelled and misaddressed marks, a folded long
  message and its More, the conversation link; the To picker open; the ⋯
  sheet; New room; Closed and Archived open; a failed send with Retry; a
  crew room; and the deck's talk sheet's room at 393 (solo). They are
  taken on live main and published before 6a, with the untouched
  computer thread as the neighbouring view.
- Run bare and kept green: rooms_ui.py, buttons.py (`rooms_view`),
  deckvoice.py, qa_chat.py, perf.py's `rooms-room` and `chat-thread`,
  test_rooms.py's node copies (`ROOM_TITLE`, `ROOM_HEAD`: untouched).

**5. Net, and the deploys.**

| | Code lines, by count | From the actuals |
|---|---|---|
| **6a, the spine** (invisible): `CHAT_ADAPT.room` under `chatSend` (rmSend's transport, `rmSendBox`), G's sender line with a room's bubbles drawn by `chatMsgHtml` (rmMsgHtml, rmPendHtml out), the room's files through the chat's (rmFile*, rmFilesWire, rmLightTap out), the three wrappers into rows. The Rooms page's shell stays, drawing its pane through these | -55 to -75 | **-30 to -55** |
| **6b, the fold** (visible, a **minor**): the list's Rooms section, the `room` row in the mount (its `log`, the To chip, the five `kind.more` rows, New room in `+`), the routes landing, the doors rewired, the pill out; openRooms, rmShow, the shells, rmListPaint, rmRoomPaint, rmLogPaint, rmTap, rmHoldWire, the keys and Escape, `.rmview`'s CSS out; #9's chip | -120 to -170 | **-40 to -100**, its review tail included (+10 to +15) |
| **stage 6** | -175 to -245 | **-70 to -155; plan on -100** |

The count is the deletion (about 510 lines of shell) less what the kind
row, the adapter, the sender line and the list's section cost (about 260
to 330). The column from the actuals reads it as 4 and 5 came in: the
deletions near their range, and the visible half paying for its screens
and its review. My plan figure, -100, sits inside Number One's -60 to
-140. Stage 7 loses `rmFile*` to 6a, so its own range falls to about -5
to -25.

**Two deploys**, as 5b and 5c were:

- **6a, the spine**: a **patch**, `changelog.d/mendez-c35-room-adapter.md`.
  Nothing he sees changes. chatshots' rooms set after it, with no
  difference from before (the pictures compared). 60 to 90 minutes.
- **6b, the fold**: a **minor**, `changelog.d/mendez-c35-rooms-in-chats.md`.
  chatshots' rooms set after, then **Uhura re-scores** the list (with
  its new section), a room, and the thread for #9. The manual's crew page
  (`site/manual/pages/09-crew.md`: "in rooms", the Rooms page's steps)
  is rewritten and rebuilt in the same commit. `live-suite --changed`
  runs before the deploy is asked for, since the list reads `crew_msg`
  rows. 90 to 120 minutes.

**6. What could hurt the captain, and what holds it.**

- **A message sent to the wrong one, or into the wrong room**: the
  adapter's `who` and `thread` come only from `rmSayOf`, unchanged. A
  tests.js line, first, sends from each room kind (a project room to
  No.1, to Kim by the chip, Number One's room, an engineer's) and checks
  the `/say` route, `thread` and `message`, before 6a and after.
- **A room's history unread or lost**: the rows are untouched, and only
  their drawing moves. The seen marks (`lcars.rooms.seen`) keep their
  key, so a device that saw a room still has it seen. The archive entry
  is the same entry.
- **An old link**: `/ui/rooms` and `/ui/rooms/<id>` are still served (the
  server's `g_ui_pages`, untouched). The page's `rooms` route becomes a
  door into the chats, and the url is replaced with `chats/room-<id>`
  (one history step, not two). A link to a room that is gone opens the
  thread pane's empty state (#17's), never a toast over the list.
- **A voice order that stops working**: chatorders.json (its phrases,
  rows and refusals) and the help panel built from VCMDS. FDOOR_VIEWS'
  `rooms` ("rooms") is said through the same row.
- **The guard**: `rmSend`, `rmNew`, `rmRename`, `rmClose`, `rmRoomOp`,
  `rmInSaid`, `rmTellSaid` and `rmTap` are in `UI_ENG_WRITES` today. A
  writer renamed or moved (`CHAT_ADAPT.room`, the `kind.more` rows'
  callers) is named again, tests first, as in 5b. `CHAT_ADAPT`,
  `CHAT_KINDS` and `CHAT_MORE` are named already, so a new row in them is
  covered.
- **Runs**: tests.js's blocks; rooms_ui.py moved onto the mount; back.py,
  buttons.py, deckvoice.py, qa_chat.py (WebKit's `keepKbTaps` line, since
  the room's composer is the chat's); targets.py, axe.py, keyboard.py
  (the room's box and the New room prompt at 16px), duo.py --gate on the
  list's section and a room; perf's `rooms-room` (moved to the chats'
  route) and `chat-thread`; and the full `run.sh` with perf before each
  report.

**Decisions for Number One** (my recommendation first):

1. Crew rooms (Number One's and each engineer's) open from that person's
   thread (⋯ Their room) and by voice, not as rows. The alternative is a
   "Crew rooms" fold in the Rooms section.
2. Rooms as a section under Crew, the pill out and the strip at three
   (your lean). The alternative is Rooms kept as a fourth pill opening the
   list scrolled to the section, which saves nothing.
3. New room asks only for the heading, and the first message is typed
   into the room. The alternative keeps the opening-message field in a
   two-field sheet (+5 lines).
4. The rooms list's long press goes, with swipe and ⋯ for a row's
   Archive, as every chat row has them. The alternative keeps the long
   press for rooms alone (+20 lines).
5. chatorders.json: the 13 room rows keep their phrases, their rows and
   their refusals, and their `fn` column is rewritten in 6b's commit.
   The alternative leaves the functions' names in place as one-line
   callers (+10 lines).
6. "A report's room line": I read it as an engineer's report filed in a
   room through its `room::` header. If it means something else (a line
   on the Reports page, or a report entry naming a room), say which and
   it gets its own pin.
7. The Chats header count stays as it is, without the rooms' news, as
   today. Counting it would be a visible change of its own.

Out of scope, as ordered: the server (`/ui/rooms` stays served),
`engineer.py`, `rooms.py` and the gateway, the transports, `sw.js`, the
classified and CSP blocks; no new glyph icons (the gear is a drawn
`ic()` path, and ⚙ leaves `GLYPHS_LEFT`).

### 5.7 Stage 7: one picture type

Piece L of 2.3; the spec's TU-4, TU-5 and TU-6; Uhura's #10, placed here
by Number One's ruling 4 (5.5). Names, not line numbers:
`lcars-ui/index.html` at 0.432.0 unless a file is named. A brief, for
approval: nothing is built until it is approved.

**1. The map.** `rmFile*` and `rmLightTap` went in 6a. What is left:

| Piece today | Code lines | After |
|---|---|---|
| `engImgHtml`, `engImgLoad`, `engImgOpen` | ~50 | **go**. An engineer's picture is a file of the message, `{name, w, h, fetch: {eng, key}}`, drawn by `chatFilesHtml`'s cell like any other: one `.chimg` box, its aspect or 4:3, its broken state `chatImgBroken`'s |
| `engImgGet` (the fetch with the engineer key into an object URL), `ENG_IMG` and `engImgTrim` (the 32-picture LRU, let go on `engStop`), `engImgFill` (fetched as the box nears the screen) | ~45 | **stay**, renamed `chatImgFetch`, `chatImgTrim`, `chatImgFill`: the one way a `{fetch}` file gets its `src`. A `{src}` file (his own, an answer's media) never goes through them |
| three doors into the lightbox: `chatLightTap` (`data-lb`), `engImgOpen` (`data-eimg`), `chatShowPicture`'s own branch for a picture not yet fetched | ~25 | **one**: `chatLightTap`, the `data-lb` row of `LOG_TAPS`. A `{fetch}` picture not yet in is fetched first, the box pressed until it is, then `mediaLight` with the bubble's pictures. `chatMsgImgs` loses its `.eimg` branch; `chatShowPicture` calls the same tap |
| two uploads: `chatMediaSend` (XHR to `/chat/media`, abort, progress, `.http`/`.net`) and `mediaUploadSend` (XHR to `/entries/<id>/media`, `cut`, `tape`, a job's bar) | ~55 | **one** `mediaXhr(url, body, type, onprog)`: the XHR, the two headers, the progress, the JSON answer, a promise with `abort()` and the error's `.http`/`.net`. Each keeps its own few lines: the URL and its query, what counts as a good answer (`d.path`, `d.id`), the DEMO refusal |
| `mediaLight` (the lightbox), `chatFilesWire` (paste, drop, the picker), `chatFileUp`/`chatFileRt` (the upload's state), `chatImgLoad` (the end held), `mdMedia` | - | **stay** |

**2. What must not be lost, and its pin before any edit** (tests.js
unless named, each passing on 0.432.0):

| What | Pinned today | Written first |
|---|---|---|
| **The end held while pictures load** (TU-6) | `chatImgLoad`'s 60px rule, no measurement | **first of all**: chatshots.py's rig line at 393x852, a thread whose last three turns hold an engineer's picture and two of his: the newest line's offset at the first frame and after each load, at most 4px. If it passes on 0.432.0, TU-6 is recorded as met and nothing is built for it (critique 6) |
| **The authenticated fetch** | test_engineer_image.py (the route), tests.js (a box filled) | the request `chatImgFetch` makes: its URL, `X-LCARS-Engineer-Key`, `Authorization` only when a login is set; a 404, 413 and a network failure in the box's words; a failed one asked again on a tap |
| **The trim** | tests.js (32 kept) | a picture on screen and one in the lightbox never let go; one being fetched never; `engStop` letting go of all but those; a let-go one fetched again when its box is drawn |
| **A tap opens the lightbox, phone and desk** | chatshots' pictures set (the lightbox at 393) | at 393 (touch) and 1280: his picture, an answer's, an engineer's fetched and one not fetched yet; ← → through the bubble's; Escape back with the focus on the box |
| **Paste, drop and the picker** | chat_media.py, tests.js (`chatFilesWire`) | the three into a computer chat, an engineer's thread and a room, each a chip with its bar; a drop on the page with the chats shut not lost (5.1's line, kept) |
| **The room's files**, the chat's since 6a | tests.js's rooms block (6a) | kept word for word: a room's send with a file, its row's tile, the lightbox from a room's picture |
| **The uploads** | chat_media.py, recording.py (a tape, `cut`, `tape`) | tests.js, against a stand-in XHR: each caller's URL and query, the headers, progress, a refusal's `.http`, no answer's `.net`, abort; recording.py and chat_media.py run as jobs before and after |
| **Every picture voice order** | chatorders.json: "show the picture" (6 phrases), "drop the attachments" (8) | their refusals added to its `guards`: "open a chat to see its pictures", "no pictures in this conversation". The picker stays a tap only: a browser opens it from a tap alone (CLAUDE.md's exception) |

**3. The guard.** Yes, three carry the login or a token: `engImgGet`
(the engineer key and the Basic login on a fetch), `chatMediaSend` and
`mediaUploadSend` (the Basic login on an XHR, a write). None is named in
`UI_DENY` or `UI_KEEP` today: a console patch could call one and read an
engineer's picture, or upload into an entry. The stage's first commit,
test first as with the voice token: `chatImgFetch`, `mediaXhr`,
`chatMediaSend` and `mediaUploadSend` in both (the old names until they
go, so the guard never has a gap), and a tests.js line that the journal's
own patches name none. The object URLs handed to `<img src>` and
`data-light` carry no login, only the picture's bytes, and stay
unnamed; `mediaLight` stays a patch's to restyle.

**4. #10, one bubble for his words, files and quote.** It lands here:
the cell and tile it changes are this stage's. Today a message of his is
three siblings, `.chfls` (pictures, tiles), `.chbub` (words), the mark;
the tile's icon is an emoji (▯ where the font has none) and its download a
text ↓. After:

```
 phone 393                                desk, the thread pane
              ┌──────────────────────┐                 ┌──────────────────────────┐
              │ ┌──────────────────┐ │                 │ ┌──────┐┌──────┐         │
              │ │    the picture   │ │                 │ │ pic  ││ pic  │         │
              │ └──────────────────┘ │                 │ └──────┘└──────┘         │
              │ [doc] notes.pdf  [v] │                 │ [doc] notes.pdf 2 MB [v] │
              │ ▏"the quoted line"   │                 │ ▏"the quoted line"       │
              │ Can you read this?   │                 │ Can you read this?       │
              └──────────────────────┘                 └──────────────────────────┘
                          delivered                                    delivered
```

One `.chbub` holding the pictures and tiles at its top and the words
under them, the quote's segment in the words (chat-dock.md 2.5); his
words in `--txt` (TU-4); the tile's document and download drawn `ic()`
paths, no emoji and no ↓. The box sizes and the 44px targets are as
today. Honest cost: **+12 to +20** code lines (the branch +2, two `ic()`
paths +4 to +6, CSS for the pictures inside the bubble +6 to +12). It
does not put the stage into the plus.

**5. Tests first and the pictures set first, on what is live.** The
lines of point 2 and the guard's, each passing on 0.432.0; then
chatshots.py's pictures set (it exists: the lightbox, the files) and its
rig line, at 393x852 (touch) and 1280x800, taken on live main and
published before any edit, the untouched list as the neighbouring view.
Run bare and kept green: chat_media.py, recording.py, qa_chat.py (WebKit),
test_engineer_image.py, targets.py, axe.py, perf's `chat-thread`.

**6. Net, and the deploys.**

| | By count | From the actuals |
|---|---|---|
| the spine: `engImg*` into the one type, one lightbox door, one upload | -40 to -55 | -25 to -40 |
| the guard's names (+2 to +4), #10 (+12 to +20) | +14 to +24 | +15 to +25 |
| **stage 7** | **-20 to -40** | **-5 to -25; plan on -15** |

**One deploy**, a **minor** (#10 is seen): `changelog.d/mendez-c35-one-picture.md`,
the guard its own commit first. chatshots' pictures set after, Uhura
re-scores the thread for #10; `live-suite --changed` before the deploy
is asked for. 60 to 90 minutes.

**Fold into stage 8?** At -15 it sits on the line. My recommendation:
**stand alone**. Stage 8 is the deck's `engKey`/`engApi` and the Crew
view, other screens and other suites (deckvoice, deckduo); a picture
regression found inside it would be hard to place, and this stage costs
one review and one suite. If you would rather have fewer deploys, it
folds as stage 8's first commit with nothing changed but the order.

**Decisions for Number One** (my recommendation first):

1. #10 here, as one bubble; or left out (the stage then nets -20 to -40
   from the actuals, invisible, a patch) and placed with stage 8.
2. Stage 7 alone, one deploy; or folded into stage 8 (above).
3. TU-6 built only if the rig line fails on 0.432.0 (the critique's
   rule); I expect it to pass, as `chatImgLoad` holds the end today.

Out of scope, as ordered: the server (`/chat/media`, `/entries/<id>/media`,
`/engineer/<name>/image` untouched), `engineer.py`, `rooms.py`, the
gateway, the transports, `sw.js`, the classified and CSP blocks
(`img-src` unchanged: object URLs are `blob:`, already allowed); no new
glyph icons (the two are drawn `ic()` paths, and the emoji leave).

### 5.8 Stage 8: the Crew view and the header

Piece P of 2.3 and section 2.4; the spec's LA-1 and LA-3 (LA-2 is 4b's);
Uhura's #8 and her stage 7 re-score's top three
(`research/uhura-a1/chat-rebuild-7-rescore.md`); TODO.md's stage 8 items.
The last stage. Names, not line numbers: `lcars-ui/index.html` and
`deck.html` at 0.433.0 unless a file is named. A brief, for approval:
nothing is built until it is approved.

**1. The map: what is admin, where it lives today.**

| Act | Today's door(s) | Request (all through `engApi`, POST) | Code today |
|---|---|---|---|
| Deploy | ⋯ row, "deploy {*}" (opens the thread, then the sheet), "deploy this" | `/<name>/deploy`, no body | `engDeploySheet`, `engDeploy`; `engDeployFollow` writes the thread's lines |
| Roll back | ⋯ row of **any** engineer's thread, "roll back the deploy" | `/rollback`, no body: the ship's, not an engineer's | the same two |
| Clear | ⋯ row, "clear the conversation" | `/<name>/say` `{message: "/clear <name>"}` | `engClearSheet`, `engClear` (through `engLineRun`) |
| Refresh | ⋯ row (no sheet), the amber gauge (a sheet), three orders | `/<name>/refresh` `{}` | `engRefresh`, `engGaugeTap` |
| Pin, unpin | ⋯ rows (a sheet), the palette, seven orders (no sheet) | `/<name>/pin` or `/unpin` `{}` | `engPinSheet`, `engPin` (optimistic mark, Retry) |
| Dismiss, bring back | ⋯ row, the Crew row's swipe, four orders | `/<name>/dismiss` or `/recall` `{}` | `engDismiss` (optimistic move) |
| New engineer | + → "Engineer…", "new engineer {*}" | `/<slug>/start` `{title, who}` | `engAdd`, `engNewSlug` |
| The line's acts | the Queue view's rows; "move up {*}" and six more | `/queue/move`, `/remove`, `/restore`; `/<name>/job-cancel` | `queueEdit`, `queueMove`, `queueRemove`, `queueRestore`, `queueJobCancel`; two inline "are you sure?" rows (`qv.confirm`, `qv.jconfirm`) |
| Promote, Make Number One, Relieve | the deck's talk sheet only (no order) | `/<slug>/start`, `/number-one/start` `{title, who}`; `/<name>/stop`, no body | the deck's own `engKey`, `engApi`, `engDoor`, `engPromote`, `engMakeNo1`, `engRelieve`; `window.confirm` asks |
| The facts | the thread's header and status line | - | `engEtaPaint` (the ETA bar), `engPinMark` (the title's pin), `engStatusLine` (seat place, deploy state, task, branch), the list row's `engGaugeChip` |

Five confirm sheets (deploy, roll back, clear, pin/unpin, refresh's
gauge) and two inline confirms (the queue's remove, a job's cancel), each
with its own words and its own yes. The deck's three ask with
`window.confirm`.

**2. The Crew view.** The Queue view grows; its route, `Q` and "show the
queue" stay (an alias "show the crew" is added, checked against "crew
rooms" by `vMatch`). Its bands: a **card per engineer** (Number One
first, then by activity; the dismissed in a fold at the foot, with Bring
back), then Queued, Jobs and Shipped as today; the Working band goes (the
seat is on its holder's card). **+ New engineer** is the view's header
button (the list's + keeps it too: the sheet's "Engineer…" row calls the
same act).

```
 phone 393                                  desk 1280, the view's one column (860 max)
 ┌─────────────────────────────────┐        ┌─────────────────────────────────────────────────┐
 │ ‹  CREW                 ↻    +  │        │ ‹  CREW   live 0.433.0, read 14:02        ↻   + │
 │ ┌─────────────────────────────┐ │        │ ┌─────────────────────────────────────────────┐ │
 │ │(R) LT. REYES       IN SEAT  │ │        │ │(R) LT. REYES   IN SEAT   ctx 61%   pinned   │ │
 │ │ fix the rail                │ │        │ │ fix the rail                  ▓▓▓▓░░ 12 min │ │
 │ │ ▓▓▓▓▓▓░░░ 12 of 20 min      │ │        │ │ eng/reyes-a1  2 to deploy: Fix the rail     │ │
 │ │ eng/reyes-a1  2 to deploy   │ │        │ │ [DEPLOY] [CLEAR] [REFRESH] [PIN] [CODE] [⋯] │ │
 │ │ ctx 61%   pinned            │ │        │ └─────────────────────────────────────────────┘ │
 │ │ [DEPLOY] [CLEAR] [REFRESH]  │ │        │  QUEUED   JOBS   SHIPPED [ROLL BACK]   (as today)│
 │ │ [PIN]  [CODE]  [⋯ more]     │ │        └─────────────────────────────────────────────────┘
 │ └─────────────────────────────┘ │
 │  QUEUED / JOBS / SHIPPED        │   the card's name opens the conversation; ⋯ more:
 │  SHIPPED's head: [ROLL BACK]    │   Unpin, Dismiss, Their page, Earlier conversations
 └─────────────────────────────────┘
```

Tokens and classes: the card is `.qband`'s section with `.chav` (the
avatar, its kind's colour), `.facts` spans for the facts, `etaBarHtml`
as today, `.pill` buttons 44px (`.chdoors .pill`'s rule), `--panel2`, no
new colour. Roll back sits at Shipped's head: it is the ship's last
deploy, not an engineer's, which is why today any engineer's ⋯ offers it.

**One action table**, `CREW_ACTS`, a row per verb:
`{label, when(x), off(x), confirm(x) -> {title, body, ok, danger, field}
| null, api(x, said) -> {path, body, timeout}, line, before(x), ok(x, r),
fail(x, err)}`. `before`/`ok`/`fail` keep each act's own behaviour
verbatim (pin's optimistic mark and Retry, dismiss's optimistic move,
clear's fresh thread, start's thread opened at once, deploy's
`e.deploy` for `engDeployFollow`). Rows: deploy, rollback, clear,
refresh, pin, unpin, dismiss, recall, start, move, remove, restore,
jobcancel (the deck's promote, no1 and relieve are not rows: decision 3).

**One runner**, `crewAct(verb, who, {yes, said})`: the row's
`confirm` is asked unless `yes` (the sheet's own yes passes it); the
pending act is held in the runner's closure, never in a global a patch
could reach, so the engineer cannot change between the sheet and its yes;
then the line in the engineer's thread if they have one
(`engLineRun`'s shape: drawn in the tap's frame), then
`engApi(path, {method: "POST", body, timeout})`, then `ok` or
`fail`, then the poll. **One confirm sheet**, `crewConfirm`: the
`chatSheet("confirm")` markup made a function both hosts draw (the
thread's mount, the Crew view's own scrim), its yes `crewActYes`.

**What leaves the thread.** The ⋯ of eng and no1 keeps earlier,
current, past list, Clear (it is the kind's `fresh`, a new conversation:
the conversation's own), Rooms, Read it out, and gains one row, **Crew
card ›** (the view, scrolled to theirs). It loses Deploy, Roll back,
Refresh, Their page, Code, Pin, Unpin and Dismiss (they are on the card).
The header loses the ETA bar and the title's pin mark (both on the card;
"pinned" stays the status word, as now); the status line keeps the
status, who answered, the seat's place, the deploy under way and the
task, as `.facts` spans (#8), and the branch goes to the card (LA-3).
The CTX gauge stays (2.4: the thread keeps name, status line, CTX). The
list's Crew row loses its swipe's Dismiss and its gauge chip (the card
has both); its ANSWER, dots, seat and pin marks stay.

**Every voice order kept**, its row pointing at `crewAct`
(chatorders.json, written at 0.430.1 and held unchanged across 5b, is the
proof again: every phrase, its row, its function, its refusal; a moved
order's `fn` changes in the file in the same commit, its phrases never):

| Order (phrases) | Today | After |
|---|---|---|
| deploy {*} (3), deploy this (3) | the thread, then the sheet | the Crew view at their card, the sheet up; "deploy this" outside an engineer's thread refuses as today |
| roll back the deploy (3) | the sheet, in an engineer's thread only | the Crew view, the sheet up, from anywhere (decision 4) |
| clear the conversation (3) | the thread's sheet | unchanged (Clear stays in the thread) |
| refresh number one / engineer {*} / this engineer (4, 3, 3) | `engRefresh`, no sheet | `crewAct("refresh")`, no sheet, the same line |
| pin/unpin this engineer, engineer {*}, {*} (2+2+2+2+1+1) | `engPin`, no sheet | `crewAct("pin"/"unpin", .., {yes})` |
| dismiss engineer {*} (3), dismiss {*} (1), bring back engineer {*} (3) | `engDismiss` | `crewAct("dismiss"/"recall")` |
| new engineer {*} (5) | `engAdd` | `crewAct("start")`; the thread opens as today |
| move up/down, to the front, remove from the queue, put back, undo the removal, end the pair hold, cancel {*} job, confirm the removal (4+4+6+5+4+4+4+5+4) | the queue's | `crewAct` rows; "remove" and "cancel" now ask in the one sheet, and "confirm the removal" is that sheet's yes |
| show the queue (18), who is pinned (2), how long did that take (5), show the jobs/cores (11, 7) | reads | unchanged |

No order is added but the alias; none is dropped. The palette's pin row
and `KEYS` are unchanged. `deckboot.js`'s check that every deck key and
touch pill has an order is unchanged (the deck's three have none today,
and get none).

**The deck stays exactly as it is** (decision 3, Number One's): Promote,
Make Number One and Relieve stay the talk sheet's pills, asking with
`window.confirm`, through the deck's own `engDoor` and `engApi`. No
bridge, no `lcarsDeckCrewAct`, no deck rows in `CREW_ACTS`, `deck.html`
untouched, and the deck's three are not in `crewacts.json`.

**3. The guard comes first, its own patch (8a).** What decides which
engineer is acted on, or which verb runs, named in `UI_DENY` and
`UI_KEEP` (the new names before the code that defines them, so the guard
never has a gap, as in 5.7): `CREW_ACTS` (the table), `crewAct` (the
runner), `crewConfirm` and `crewActYes` (the sheet and its yes),
`crewActTap` (the card's tap: its `data-eng` and `data-verb` are who and
what), `engFind` (a spoken name
to an engineer: `engDismiss` and `engPin` resolve by it, and it is
unnamed today) and `engOrSay` (the thread's engineer). The old writers
stay named under `UI_ENG_WRITES` until they go. Not covered, said: the
deck's patches are not name-guarded (architect.md's model) and could
call the deck's `engApi` today; stage 8 leaves the deck as it is.

**Tests first, on 0.433.0 live, before any edit** (tests.js unless named):

| What | Written first |
|---|---|
| **The bytes of every act** (the hard limit) | a stand-in `fetch` under `apiNet` records each act's URL, method, headers in order (fixed login and key) and body bytes into `test/crewacts.json`, generated once on 0.433.0 as chatorders.json was: deploy, rollback, refresh, clear (with a name), pin, unpin, dismiss, recall, start, move, remove, restore, jobcancel. The login and key are made up (the file is public). Held unchanged across stage 8; a difference fails |
| **No rollback without its sheet** | for rollback: the ⋯ row, the order, (8b) the Crew button and Shipped's: no request until the yes; Cancel, Escape and a tap beside it: none ever. The same for deploy and clear |
| **The engineer acted on** | the sheet opened for A, the thread on screen changed to B, the yes: A's route; two "Ana"s by a part refuse (`convFind`'s rule) |
| **The deploy's lines in the thread** (section 3's row) | `engDeployFollow`: a deploy asked here, one started elsewhere (from the second poll), a rollback named on any thread, a failure red |
| **The guard** | each new name refused by `uiGuard` and kept from `ui.replace`; **the live copy**: the livePatch block extended - no `ui_patch` or `deck_patch` entry of the journal names any of them (run on his data by `live-suite`, before 8a's deploy is asked for) |

**4. Hard limits, and what stops the stage.** If a pin of point 3 cannot
be held - an act whose request must change, the server, an engineer
route, `engineer.py` or the gateway touched, a rollback reachable
without its sheet - the work stops there and the question
goes to Number One; a change to what an act sends or who may trigger it
is the captain's. Nothing in this brief needs one, with decision 4's
reading below.

**5. The header (LA-1, LA-3, #8; Uhura's first).**

- **#8 / LA-3**: `engStatusLine` joins its facts with " · " (`factsSet`
  already splits on it into `.facts` spans; the comma join is why it
  read as one). The branch fact leaves for the card (8b). Checked:
  tests.js at 393 and 1280, the spans; targets.py's [dots].
- **`#chlstat` clipped** ("1 waiting workin…", "working: Lt. Men…"): the
  list header takes the thread header's phone rule - `.chwho` stands aside
  and the line is a row of its own under the buttons, full width - at
  every width under 600 and in the split's list pane; at 1280 its pane is
  wide enough today. Checked: targets.py's list pass, the line's
  `scrollWidth <= clientWidth` with the longest made-up name at 393, 594
  and 1280.
- **The fallback-font chip** (qa_chat's one failure: 73px where 80 are
  wanted): with the ETA bar and the pin mark gone and the branch moved,
  the title row holds the model chip, Voice and CTX; under 600 the CTX
  gauge shows only past its mark (it is then a control, the refresh;
  below it the card and ⋯'s heading have it), which gives the name about
  50px. qa_chat's chip pass is the check, unchanged.
- **LA-1** (the two headers one height in the split): `.chhdr`'s
  min-height shared by both panes; `duo.py --gate` at 669 and 951 and
  chatshots' rig at 1280.

**6. The leftovers, each placed.**

| Item | Where | How, and its check |
|---|---|---|
| A room's rows as the one bubble (#10's shape) | 8c | `chatRoomHtml`'s captain branch draws the thread's `.chbub.fl` through one helper both share (`chatMeBub(files, words)`); tests.js: a room's row with a file is one `.chbub.fl` |
| Speaker-coloured reply bars in project rooms | 8c | the row's `--hue` (already on `.rmn`) set on the row's wrapper, the bar reading it; tests.js: two speakers, two bar colours |
| "[No.1]" stripped under a NUMBER ONE line | 8c | display only, in `chatRoomHtml`; tests.js: the row's stored text keeps it, the bubble does not show it |
| The six orange C avatars above Crew | 8c | the Computer's threads past the newest three in a fold ("Earlier chats (n)", the list's `fold`); or Crew ordered above Computer at no cost (decision 6) |
| The desk's empty pane on first load | 8c, or argued out (decision 7) | at 1100+ with nothing chosen: the conversation with ANSWER on it if one waits (opening it marks nothing read: its mark is the question's), else the newest with nothing unread; else the pane as today. Uhura's "newest" would mark an unread thread read that he never chose: the reason #18 left it out in 4b |
| Crew kinds that read as roles ("Chat with Fix") | 8c | `crewAuthor`: a `crew_fix` row is its `who::` engineer's (steward.py writes it), never a role; tests.js on a made-up fix row |
| The file tile beside a wide picture (Uhura 4) | 8c | `.chbub.fl .chftile` stretched to the bubble's width; its Download and Open 44px under `(pointer: coarse)` (32 today); targets.py's thread pass |
| A small lone picture scaled up (Uhura 4) | 8c | with `w` and `h` known, the cell's `--mh` is `min(var(--mh), h px)`: still a width from the first frame, so TU-6 holds; chatshots' rig line (0px drift) is the check |

Left out, as Number One said: the room's facts gap, "Message No.1", the
To chip's ▾, "Lt. Reyes's room" (0.432.2).

**7. Uhura's top three, placed.** (1) The headers: point 5, in 8c, with
#8 in 8b where the card takes the branch. (2) Room threads to 4.5: the
one bubble, the hue bars, "[No.1]": point 6, 8c. (3) The list and the
desk: the fold and the pane, point 6, 8c, each with its decision.

**8. Cost, in the gate's code lines (scripts and styles of both pages).**

| | Moves (kept verbatim) | Deleted | New | Net |
|---|---|---|---|---|
| 8a: the guard, `CREW_ACTS`, the runner, one confirm; the thread's, list's and orders' acts through it | `engDeployFollow`, the acts' own hooks | the five sheets' and seven acts' copies of line, call, fail (~120) | table ~50, runner ~28, hooks ~30, guard +3 | **-15 to -35** |
| 8b: the Crew view, admin out of the thread | the Queue's bands, `etaBarHtml`, the gauge | ⋯'s eight rows (-18 to -22), the ETA bar and pin mark in the thread (-18 to -24), the Working band, the two inline confirms (-15 to -25), the row's chip and swipe (-6 to -9) | cards and the view +35 to +50, CSS +12 to +20, review tail +5 to +10 | **-25 to +21** |
| 8c: the header and the leftovers | - | - | header +7 to +14 (CSS most), leftovers +14 to +30, review tail +5 to +10 | **+25 to +50** |
| **stage 8** | | | | **-35 to +36; plan on +11** (decision 3 took the deck's -8 to -12 and the bridge's +6) |

**8a as built: +25, not -15 to -35.** The "five sheets' and seven acts'
copies of line, call, fail" were mostly not copies: each act's own
behaviour (pin's mark and Retry, dismiss's move, the queue's pend, 409 and
read) is kept verbatim in its hooks and is as long as before, and the
table, runner and sheet are on top. What it deleted: the sheets'
`act`-named yes, `ask`, `queueEdit`, `queueUnpair`, three copies of the
queue's read-and-wait (`queueRead`). The table's pay-back is 8b's (the
inline confirms, ⋯'s rows), so 8c's budget is figured from both.

**Plainly: the stage cannot be promised negative.** 8a and 8b are
(plan -20 and -10); 8c is screen he sees, and screens have come in at
the top of their range every time (4b, 5c, 7's #10). **The cut that makes
it negative**, by construction rather than by hope: **8c is budgeted
from 8a and 8b's actual** (`growth.py line` after 8b's deploy): it
ships Uhura's order (the header first, then the room's bubble, bars and
"[No.1]", then the list) until the stage's sum reaches -1, and what does
not fit goes to TODO.md, named. With decision 6 at Crew-above-Computer
(0 instead of +4) and 7 argued out (0 instead of +5 to +8), 8c's plan
falls from about +35 to about +25 and the stage to about +1 before the
budget's cut, which takes it to -1 or less.

**9. The deploys.** Number One's three, with one move:

- **8a, a patch, nothing visible**: the guard (its own commit, first),
  `CREW_ACTS`, the runner, the one confirm sheet behind today's doors;
  the pins of point 3 green before and after. `live-suite --changed`
  before it is asked for. `changelog.d/mendez-c35-crew-acts.md`, patch.
- **8b, a minor**: the Crew view, admin out of the thread, the two
  inline confirms into the one sheet (decision 5: visible, so they move
  with the view, not in 8a), and **#8's facts** (they move with the
  branch to the card, so they ship where their new home does).
  code_ui, buttons.py (the view's door, Close, Escape, Back), targets,
  axe, keyboard, duo `--gate` on the view, back.py, questions_ui; chatshots after; the manual's Queue page
  becomes the Crew view's (`site/manual/pages/`, rebuilt). Uhura
  re-scores.
- **8c, a minor**: the header (`#chlstat`, the chip, LA-1) and the
  leftovers, budgeted as point 8 says. qa_chat (WebKit), targets, axe,
  duo `--gate`, rooms_ui, chat_media, chatshots' rig line; Uhura
  re-scores.

Each: the full `run.sh` with perf (the thread's header is
`chat-thread`'s), `live-suite --changed` before the deploy is asked for.
About 3 to 4 hours of seat in all.

**10. The end of the rebuild: one acceptance report.** After 8c:
chatshots' whole after set at H0's sizes (393x852 touch, 1280x800, and
the split's 669x867), each beside its H0 picture
(`research/mendez-c35/chat-redesign-before/`, the 31 pictures and two films of 2026-11-28; the
dock's four beside the desk's chats view that replaced it), Uhura's last
score per area beside her H0 one, the actual against the floor (today
**-1,213**; after stage 8 about -1,200 to -1,240 against the floor from
the actuals, -960 to -1,100; the re-estimate's -1,100 to -1,420; the
first estimate's -1,400 to -1,900, the gap being the screens he asked
for), and what is left in TODO.md (the manual's Chats picture, the
deckvoice deck 12 failure, one colour per engineer everywhere, the app's
turns' room, TU-1..3 and TU-7 unbuilt since the thread scored 4.5, and
anything 8c's budget left out). Published with `report.py`, for Number
One to take to the captain.

**Number One's decisions** (2026-11-30; GO for 8a only, 8b and 8c each
after a review):

1. Three deploys; #8 (the facts as spans, the branch to the card) in 8b.
2. 8c budgeted from 8a and 8b's actual net, cut in Uhura's order until
   the stage sums to -1 or less; what is left goes to TODO.md by name.
3. **The deck stays exactly as it is**: no bridge (`lcarsDeckCrewAct` out
   of the guard), promote, no1 and relieve out of `CREW_ACTS`, `deck.html`
   untouched, the deck's three left out of `crewacts.json`.
4. Roll back may be asked from anywhere: the head of the Crew view's
   Shipped band, and the voice order from any screen; the sheet names
   what it undoes (the last deploy's version and whose, from Shipped) or
   says plainly it cannot tell; a test proves no request leaves without
   the yes, from every door.
5. The queue's Remove and a job's Cancel ask in the one confirm sheet;
   `qv.confirm` and `qv.jconfirm` go, and "confirm the removal" is that
   sheet's yes. They are visible, so they land in 8b.
6. Crew ordered above Computer in the list; no fold.
7. The desk's empty pane: the conversation with ANSWER on it if one
   waits, otherwise as today, never the newest. Last in 8c's order, under
   the budget.

**The questions as asked** (my recommendation first):

1. Three deploys, 8a, 8b, 8c, with #8 in 8b; or #8 in 8c as you leaned.
2. 8c budgeted from 8a and 8b's actual, cut in Uhura's order; or 8c
   whole and the stage allowed to land above zero (by up to about +30, plan +5).
3. The deck's three through the console's table with the deck's own
   transport (bytes unchanged, the sheet in the frame instead of
   `window.confirm`); or the deck left exactly as it is, the table the
   console's only (decided 6 then holds in name only, and saves 8 to 12
   lines less).
4. "Roll back the deploy" from anywhere (the Crew view, the sheet first),
   where today it refuses outside an engineer's thread. Same login, same
   request, same sheet: I read it as where, not who, so yours; if you
   read it as who, it is the captain's, and until then it keeps today's
   refusal outside a thread.
5. The queue's remove and a job's cancel asking in the one sheet rather
   than in their row (the two inline confirms go).
6. The Computer's older threads folded past three (Uhura); or Crew
   ordered above Computer (no code).
7. The desk's empty pane: the ANSWER conversation, else the newest
   read one; or left as it is (4b's reason).

Out of scope, as ordered: the server, the engineer routes,
`engineer.py`, the gateway, `sw.js`, the classified and CSP blocks; no
request changes its route, method, headers or body.
