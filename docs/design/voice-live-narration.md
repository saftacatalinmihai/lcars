# Live narration in the chats' voice — design

Status: slices 1 to 5 built (0.291.0, 0.291.9, 0.291.10, 0.292.0, 0.292.1); slice 6 is voice-quick-answer.md; slice 7 (section 11: the first word sooner, Number One's stream under Hermes) built, live once the profile is re-seeded and Hermes restarted; design 0.289.4. Thread `realtime-chat-with-c`, the
captain's go of 2026-10-21. Torres builds slice 1 (the `[spoken]` mark and
the brief's rule); this covers what comes after it.

The captain wants a voice conversation with Number One and the crew that
feels live: hear something within a few seconds of speaking, and keep
hearing what they are doing while they look things up. Today the voice is
quiet for most of a working turn.

## 1. What happens today (read from the code)

There are two speaking paths, and they fall silent for different reasons.

**Engineers and Number One** (`chatEngSpeak`, fed by `engPoll`). The page
polls `GET /engineer/<name>?off=N` every 1.5 s (0.75 s in a conversation,
`ENG_POLL_CONV_MS`). The server reads the Claude Code transcript a whole
line at a time (`poll_forward`), and `events_of` turns each assistant
`text` block into one `{r: "them", t}` event. `chatEngSpeak` cuts each one
into sentences and adds them to one run, reopened (`sayReopen`) while it
still speaks.

So a narration line *is* spoken already, once its block is in the
transcript. Measured on the live transcripts:

- Claude Code writes a text block as its own line about a second before
  the `tool_use` that follows it (Number One, 20:52:05.384 text, 20:52:06.258
  tool). A narration line reaches the page within one poll.
- But of 296 recent turns that called a tool (40 sessions), only 119 (40%)
  wrote any text before their first tool. The other 60% go from thinking
  straight to tools, and the captain hears nothing until the report.
- A block is said only once it is whole: a 1000-character answer is heard
  only after all of it is written.

Most of today's silence is the model, not the page. Torres's slice 1 (a
short spoken answer before any tool) fixes that. The page's gaps are
smaller, and they are covered below: stale lines after a sleep, the
microphone flapping on a phone between lines, a stop that stays on too
long, and nothing shown while a tool runs.

*Since 2026-11-03 Number One runs in Hermes* (hermes-harness.md), and
this paragraph's numbers are Claude Code's: the engineers'. Under Hermes
the mirror is written from state.db, where an assistant row lands only once
its model call is whole, its tool calls included; the sentence before a
tool waited for the whole call. Section 11 has the measurements and the
fix.

**The computer, crew roles and the navigator** (`chatSayFeed`, a streamed
`/chat`). Here the page cuts sentences as the stream writes them
(`sayCut`). It says only the text after the last tool call, *on purpose*:
narration on the way to a tool is never said, and a tool call stops what
was queued and starts a fresh run. That path does stay silent through
every lookup.

**The deck's talk sheet** is `index.html` in the deck's frame (`chatSolo`),
with the deck's sound switch as Voice. Both paths are the same code there.
The deck adds only the lips (`chatDeckLips`). Nothing in this design needs
deck.html beyond that hook.

## 2. What the captain hears

One rule: **everything they write to the captain is said as it arrives,
once, in order, and nothing is said that is out of date.** Tool calls,
thinking and code are never said.

- **Engineers / Number One.** Each `them` line is said when its poll
  brings it (as now). The whole turn is one run: the run is held open
  through the tool gaps (§3.3), so lines follow each other and the deck's
  mouth and the speaking mark do not flicker.
- **Computer / roles / navigator.** Narration before a tool is said. At a
  tool part, the unfinished tail of the text before it (the sentence
  `sayCut` holds back, waiting for more words) is flushed into the run.
  The run is *not* restarted: the line already playing finishes, and the
  answer after the tool follows it. Code and tables are dropped by
  `chatSayText` as now.
- **Answers only** (the setting in §6) keeps today's behaviour for the
  streamed path: only the text after the last tool is said.

### 2.1 Never twice

- *Engineers.* `e.off` advances with every poll, so an event is handed to
  `chatEngSpeak` once. Two things can still repeat a line, and both are
  closed with a key per line. The key is `session + byte offset of the
  line + index in it`; the server adds it to each event as `k`, since it
  knows the offset. A `Set` per engineer (`e.said`, the last 200 keys)
  guards against:
  - a `/clear` or `?past` reread, which already skips `first` pages but
    not a session switch caught mid-poll;
  - two mounts of one thread (the dock and the sheet): `engPoll` is per
    thread, but the guard costs nothing.
- *Streamed.* `v.said` is the offset into the text after the last tool.
  With narration said, it becomes an offset into the *whole* spoken text
  (every text part, tools dropped), so a new tool no longer resets it to 0.
  Today the reset to 0 is safe only because the old run is thrown away.
- *Two pages.* The console in one tab and the deck in another both
  polling: only a page with the thread on screen and not
  `document.hidden` speaks (as now; hidden pages do not poll). The same
  thread open and visible on two devices speaks on both. That is
  accepted and noted, not solved.

### 2.2 Nothing stale

- *A stop is final for the turn.* After `sayStop` (the mark, Esc, Stop,
  "stop", Hold to talk pressed, words in barge mode), `sayLive` drops every
  queued line and the fetch in flight is aborted, as now. The engineer's
  `e.hush` keeps the rest of that turn quiet. It lifts only on the
  captain's next message, as now. The streamed path already stays
  stopped (`sayLive(v.run)` false).
- *A line from a page that slept.* A phone locked mid-turn, or a hidden
  tab, stops polling. When it comes back, the next poll brings everything
  written meanwhile, and today all of it is said. Each event gets `at` (the
  transcript line's timestamp), and the poll's answer gets `now` (the
  server's clock, so the phone's clock does not matter). A line with
  `now - at > SAY_STALE_S` (20 s) is shown but not said. If the lines
  skipped include the turn's last text and the turn has ended, that one
  line is said, with "Earlier:" in front of it: the report is what the
  captain came back for.
- *A turn over.* Lines that land after the run has finished and the turn
  is `idle` are still said (they are the report). A run is never reopened
  for a message from before the captain's latest one.

## 3. With the controls

### 3.1 Hush, stop, the speaking mark

No change in meaning: a stop silences the rest of the turn, and the
captain's next words lift it. One addition: a stopped turn's thread shows a
small **"voice paused — tap to hear"** line under the last bubble. A tap
lifts the hush and says the *next* line that comes, not the backlog. With
a turn stopped by mistake, the voice is back in one tap, with nothing
stale.

### 3.2 Barge-in (`convBarge`) and mute

- *barge*: as now. Words (not `SpeechStarted`) stop the run. The
  utterance is sent and becomes the next `me` event, which lifts the hush
  once the engineer takes it.
  - Narration makes barging more frequent: there is more voice to talk
    over. That is the point.
  - Echo-cancel leaks that `convWords` counts as words would now cut
    narration more often. Slice 3 measures it with `qa_chat.py` on a phone
    before anything changes.
- *mute*: nothing is sent while a line plays (as now). Between lines (a
  tool gap) the microphone is live again, so the captain can speak in the
  gaps. `convMuted` already follows `convSpeaking(true)`, which is false
  in a gap.

### 3.3 Conversation mode on a phone (speaker output)

With the speaker chosen, the capture is let go for each run (`convSay`) and
taken back `V_HOLD_SETTLE` after it ends. Narration in short lines with
tool gaps would flap the iPhone's audio session at every line:
`getUserMedia`, a route switch, and the first words of the next line lost
to `sayQuiet`. So:

- An engineer's run **lingers** while the engineer is `working`. It stays
  open (`sayReopen` succeeds) and the capture stays dropped for
  `SAY_LINGER_MS` (4 s) after its last line. Most narration comes faster
  than that.
- A gap longer than that ends the run, and the microphone comes back,
  marked "listening". The captain can talk during a long lookup.
- On the desktop and with the earpiece the microphone never drops, so
  there is nothing to tune.

### 3.4 Hold to talk

A press stops the voice, as now (the captain is about to speak). It sets
the hush, and the release sends the words, which lift it. A press with no
words sent (a tap, released at once) lifts the hush again: it was a fumble,
not "be quiet".

### 3.5 Voice off, leaving the thread, the deck's sound off

As now (`chatVoiceSet`, `chatVoiceLeave`, `sayOn`): everything stops, and
nothing is said later. Coming back to the thread does not say the lines
missed. The stale rule would refuse most of them anyway.

## 4. What shows on screen (immediate feedback)

The captain's standing rule: something visible in the same frame. Here the
screen must also say *what the silence means*.

| Moment | At once | Then |
|---|---|---|
| A line starts being fetched | talk row mark "voice…" (as now) | "speaking" |
| A line is spoken | its bubble gets a lit left bar (`.saying`), the deck's lips move (as now) | the bar moves to the next line's bubble, gone at the end |
| A tool runs (engineer `working`, no line playing) | the status line under the thread shows the tool in plain words, from `tool_line`: "reading index.html…", "searching for sayCut…", "running the tests…", with the working pulse | the next line replaces it |
| A tool runs in a conversation, and the voice has been silent 4 s | the same, plus one soft earcon (the LCARS "working" chirp, low, 150 ms), at most every 10 s | — |
| Stop / barge | the mark goes at once, the bar off the bubble; "voice paused — tap to hear" | — |
| Lines skipped as stale | shown as bubbles, with a quiet "not read aloud (earlier)" on the first | — |

- The bubble bar is the cheap, legible link between voice and text on a
  phone: the captain glancing down sees which line is being read. No
  word-level karaoke: PCM from `/say` has no word timings, and the frame
  budget would not like it.
- The tool line already exists in the transcript as `{r: "tool"}` events.
  This only words them for a person: a map `Read`→"reading",
  `Grep`/`mcp__fff__*`→"searching for", `Bash`→its description,
  `Edit`/`Write`→"editing".
- The earcon is for a phone in a pocket (conversation mode, speaker): with
  no voice and no screen, it says "still working, not lost". It never
  plays outside a conversation.

## 5. A voice order

- **"answers only" / "say everything"**: the setting in §6, in `VCMDS` and
  the palette ("chat voice: answers only"), calling `chatNarrateSet`.
- **"go on" / "keep talking"**: lifts the hush (§3.1), the same function
  as the tap. Checked against `vMatch` for collisions with "go to" and
  "keep": the longest phrase wins.
- "stop" / "quiet" stay as they are.

## 6. A setting

`lcars.chat.narrate`: `"all"` (the default once slice 4 lands) or
`"answers"` (only the text after the last tool on the streamed path, and
for engineers only lines when the turn is `idle`, the report). It is set
per device, in Config's chat section and the deck's Settings beside the
voice output, and is said by the orders above. A phone used on a walk wants
all; a desk where the captain reads along may want answers only.

## 7. Tests

- **`test/speech.py`** (the speech queue in a bare page): a run reopened
  across a 3 s gap with `SAY_LINGER_MS` keeps one `onState` "playing" (no
  flicker); `sayStop` mid-line aborts the fetch in flight and no queued
  line plays; a line added after a stop plays nothing.
- **QuickJS behaviour suite** (the page and a fake API):
  - `chatEngSpeak` with events `them, tool, them, tool, them`: three lines
    queued in order, one run.
  - The same events polled twice (same `k`): said once.
  - `at` 30 s before `now`: shown, not said; the turn's last line said
    with "Earlier:".
  - A stop, then more lines: none said; "go on": the next one said, the
    backlog not.
  - `chatSayFeed` with parts `text, tool, text`: the narration's last
    sentence flushed at the tool, the answer after it, `v.said` not reset.
  - `"answers"`: the old behaviour on both paths.
  - `.saying` on the right bubble.
- **`scripts/test_events.py`**: `events_of` gives `at` and `k`; the poll
  answer has `now`.
- **`test/ptt.py`**: conversation mode with the speaker on a faked
  iPhone: two lines 2 s apart drop the capture once and take it back
  once; a 6 s gap takes it back between them. Mute: a word in the gap is
  sent.
- **`test/deckvoice.py`**, if the deck gets the orders (§5) through its
  frame: "answers only" said on the deck sets it.
- **Live check** (`qa_chat.py`, on the phone, by the captain once): a
  real conversation with Number One; does barge cut narration by itself
  (echo)? That decides slice 3's tuning.

## 8. Slices, smallest first

1. *(Torres, under way)* `[spoken]` on dictated messages; the brief's
   rule: a short spoken answer before any tool. Fixes the 60% of turns
   that are silent today.
2. **Nothing stale, nothing twice** (engineers): `at`, `k` and `now` from
   engineer.py; `e.said`; the stale rule and "Earlier:"; tests. Small:
   about 40 lines of page and 10 of Python. A patch bump.
3. **The run lingers, and the phone does not flap**: `SAY_LINGER_MS`,
   `convSay` held across gaps, Hold to talk's fumble lifting the hush;
   `ptt.py` and `speech.py`.
4. **The streamed path says its narration**: `chatSayFeed` flushes at a
   tool and keeps its run; the setting and its two orders (§5, §6). A
   minor bump: the computer and the crew roles start talking through
   their lookups.
5. **The screen while it speaks and works**: `.saying` on the bubble, the
   tool status in plain words, "voice paused — tap to hear", and the
   conversation's earcon. `buttons.py` and `keyboard.py` at phone size;
   perf for the chat scenario (the bar repaints at most once a line).
6. **The quick-answer path** (§9): voice-quick-answer.md.
7. **The first word sooner** (§11): Number One's reply said from Hermes's
   stream (the `lcars-live` plugin, the poll's `live`), and a spoken
   message's answer polled at the conversation's pace. A patch bump.

## 9. Later: the quick-answer path

The captain said yes on 2026-10-22. Its design pass is
[voice-quick-answer.md](voice-quick-answer.md), in three tiers:

1. the page, from what it holds, in under 100 ms;
2. the computer: a tool-less Haiku call, `POST /quick`, about 4 s and
   $0.002 measured, answering in one sentence or PASS;
3. Number One.

Only for Number One's thread, in conversation mode by default. The
computer speaks in its own voice, on a COMPUTER row, and Number One is
told what it said.

## 10. Not in this design

- Streaming a Claude Code text block before it is whole (the transcript
  writes whole blocks). That would take the agent SDK's stream, a server
  change of its own. The gain is a few seconds on long blocks only, now
  that the turn's first line comes before any tool.
- Word-level highlighting. `/say` gives no word timings.

## 11. The first word sooner (slice 7, 2026-11-05)

The captain's order of 5 Nov: a spoken message was first heard 13-22 s
later when they looked in the journal, 3.5-6 s with no tool call, although
the briefs have them answer first in a sentence before any tool.

### 11.1 Measured, path by path

From the transcripts since 10-22 (28 `[spoken]` turns of the engineers'),
Number One's state.db and Hermes's agent.log, and the server's log (its
request times). "Written" is from the message reaching the agent;
"heard" from the captain's send, adding the say (~0.4 s to the agent), the
poll's wait and `/say`'s first byte (~0.3 s, ElevenLabs Flash).

| Path | First sentence written | Where it waited | Heard, before | After |
|---|---|---|---|---|
| An engineer (Claude Code) | 3.7 s median, p90 6.2 (11 turns with a tool, the sentence 1.75 s before it); 3.5 s with none (14) | nothing dropped: the text block is its own line; a poll's wait, 1.5 s apart outside a conversation | ~5.3 s | ~4.9 s: polled at 0.75 s after a spoken message |
| Number One (Hermes) | 8.5-11 s (both spoken turns of 11-03); every turn: 12.7 s median with a tool, 7.6 s with none | **held to the call's end**: Hermes writes the assistant row, text and tool calls together, after the whole call (313 tokens, 8.1 s in the 13:23:44 one) | **9.9 s** (send 13:23:44.18, Hermes 44.57, row 53.06, `/say` 53.67) | ~5.5-6.5 s, estimated: the stream's sentence at the call's start plus its own words (calls with under 60 tokens out take 2.7-5.3 s); measure on the first live turn |
| Computer, crew roles (streamed `/chat`) | 3.5-6 s (section 1; `claude -p` per message) | nothing: `chatSayFeed` says each sentence as it streams, the narration's last one flushed at a tool (slice 4) | 3.5-6 s | unchanged |
| The deck's talk sheet | the console's own code in the deck's frame (`chatSolo`) | as the path behind it | as above | as above |

So the pre-tool sentence was never dropped on any path, and only Number
One's was held: under Hermes, to the end of the model call that wrote it.

### 11.2 Number One's stream (the fix)

- **The plugin** `lcars-live` (scripts/no1_hermes_live, copied into the
  profile and enabled by no1_hermes_seed.py beside the provider): Hermes's
  `on_stream_delta` and `on_stream_end` give the text as the model
  streams it, `pre_llm_call` the turn's user message. It writes
  `STATE/hermes/live-<hash>.json` (`t` so far, `q`, `at0`, `end`) at each
  sentence's end, 0.4 s at most apart, whole or not at all. Each hook runs
  on a thread of its own, so the stream is keyed by session, turn and
  iteration under one lock; a failed attempt's retry is a stream of its own.
- **The poll** (`engineer.py`, Number One in Hermes, the current
  conversation only): `live` = {id, q, t, at} from `H.live`, none once the
  stream ended, is quiet 60 s, or has its row in state.db (an assistant
  row stamped after the stream began: the end hook may come after it).
- **The page** (`chatEngSpeak`'s `live`): the stream's finished sentences
  are said as they come, into the turn's one run. When its row lands, the
  sentences it begins with that were said are dropped from it: the rest is
  said, nothing twice. Only for the turn of the captain's own spoken words
  (`e.spoke`, the start of what he said, found in `q`): another turn's stream
  (a crew notice, the one going when he spoke) and a typed message wait
  for their rows as before. "Answers only", the hush, the thread on
  screen and Voice rule it as they rule a row. A stop in a stream's
  sentence keeps the hush when his own words land with the row after
  it (`hushQ`).
- **The poll's pace**: after a spoken message, any engineer's thread is
  polled at the conversation's 0.75 s (`engSpokeFast`: for 15 s whatever the
  status, then while they work, two minutes at most). In a conversation it
  already was.

To go live: `scripts/no1_hermes_seed.py --live` (Number One's, as after a
brief change) and a restart of Number One's Hermes, which loads plugins at
its start.

### 11.3 What is left of the wait: a warm process?

Measured 2026-11-05 on the VPS, a bare `claude -p` (no tools, no settings,
one-sentence prompt, stream-json): its init line at 0.65-0.73 s, the first
text token at 1.7 s (haiku) and 2.0 s (opus), done at 2.3-3.5 s. Under
Hermes the provider starts one such process per model call, each turn's
first included: Number One's calls with under 60 tokens out take 2.7-5.3 s
(median 4.2 s on opus, 26 calls in agent.log), on a 185k-token context
read from the cache.

So the start-up is ~0.7 s of a first word now ~5.5-6.5 s away; the rest is
the model reading a large context and writing its first sentence. A warm
`claude` per conversation (stream-json input, kept running) would save
those ~0.7 s per call, for Number One every call of a turn; the API
directly about the same, and it would leave the subscription the provider
runs on. Neither is worth its machinery before slice 7's live numbers are
in. What would move more is a shorter context: Number One at 185k
pays for it on every call (the compression point is 300k).

### 11.4 The first real streams (2026-11-05)

`lcars-live` on since 11:26 UTC. Sampled at 30 ms, the file, state.db's rows
and `H.live` on Number One's replies, at 264k-266k tokens of context:

| Call | First text after the call began | Text in | First text to the call's end | Row after that |
|---|---|---|---|---|
| Text, then a tool | 10-15 s | one burst, 170-178 chars in under 20 ms | 2.2 s and 6.5 s | 0.06-0.09 s |
| Text alone | ~7 s | one burst, 707 chars in 63 ms | 0.06 s | 0.1 s |

- `H.live` drops nothing: it answered from the moment the file had text
  until `end`. The stream is simply short: no window at all on a reply
  with no tool, seconds on one with a tool. A poll taken now and then
  mostly falls outside it. The real `engineer.py poll number-one`, run
  the moment the file had text on 12 streams: `live` in 9 polls, on 4
  streams, and the 10 without it each after their stream had ended.
- **The burst did not reproduce on a small context.** In a scratch Hermes
  home on a small context the provider's chunks reach the plugin within
  3 ms, in bursts of a second at most; a bare `claude -p` and the provider
  alone stream evenly. What makes a whole reply one burst at 266k was not
  found, and the sentence is the gain: a text alone gains nothing, as its
  row is there at once.
- **The page said nothing in that window.** `sayCut` wants words after a
  sentence, and the last sentence before a tool has none: 68 of Number
  One's last 223 pre-tool texts were that one sentence, so its stream was
  silent until the row. The poll's `live` now carries `idle`, the seconds
  since its last text; at 0.7 s (`LIVE_SETTLED_S`) after a sentence's end
  the page takes the sentence as whole. The row then drops what was said.

### 11.5 The first spoken turns timed (2026-11-05, live 0.370.3)

Two of the captain's spoken turns to Number One, 16:51 and 16:52 UTC, from
state.db, Hermes's agent.log and the server's log. Seconds from the message
reaching Number One (its user row); the send was 0.46 s and 0.42 s earlier.

| Step | "How do we test this open message?" | "You can keep Opus..." |
|---|---|---|
| Fable refused (429, its limit reached), Opus taken instead | 4.7 | 4.5 |
| The Opus call's end (199k-202k in, 646 and 837 out, xhigh) | 18.6 (13.9 long) | 16.2 (11.7 long) |
| Its row | 18.65 | 16.22 |
| First text in the live file | not on record, 18.2-18.6 inferred | not on record, 13.0-14.0 inferred |
| The poll that gave it | 19.25, the row's poll | 13.9, `live` |
| First `POST /say` (the console speaks) | **19.60**, from the row | **14.18**, from the stream, 2.0 s before the row |
| `/say` done | 20.8 (1.2 long) | 14.4 (0.2 long) |

Against 9.9 s from the send (11.1): 20.1 s and 14.6 s. Slower, and the
stream is not why: it saved 2.0 s on the second turn and, on the first
turn's third call, 0.8 s (text at 41.80, its poll, `/say` at 42.02, the row
at 42.80). The time went to the model: the 429 and fallback cost about 4.6 s
of each turn, and the call itself was 12-14 s, where 11-03's was 8.1 s
(313 tokens out; these thought more). Without the 429 these would be about
15.5 s and 10 s.

- The first text in the file is inferred: the plugin keeps one file, the
  stream of the moment, and later calls of the turn overwrote it. The bounds
  are the polls on either side of the sentence being said.
- On the first turn nothing was said from the stream. The poll before the
  row read at about 18.2 s and said nothing, so the text landed in the
  call's last 0.4 s or so: the window is as short as 11.4 found it, whatever
  the tool call's length. No fault found: the same page and plugin said the
  second turn's first call, itself after a refused attempt, 2.0 s early.
- The polls ran about 1 s apart, not 0.75 s: the page waits 0.75 s or more
  after each answer, and the answer takes 0.12 s.
