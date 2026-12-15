# The front door: a real-time voice agent over the journal and the crew

**Now called the Receptionist** (the captain's order of 2026-11-12):
everything he sees or hears says "Receptionist" - the chats' pill, the
bar, toasts, palette rows, the manual, the agent's name and opening line,
the `[receptionist] ` mark. The internal names stay: this note's file,
`/front-door/` routes, `X-LCARS-Via: front-door`, the `front_door`
settings entry, `lcars_frontdoor.h`, the `fdoor*` functions,
`scripts/frontdoor.py`. The same order let it message any engineer
(sections 3 and 6, slice 4b).

Status: **designed, not built** (2026-11-11, La Forge, on Number One's
order). No agent made, nothing spent; the free reads below (the plan, the
models list, the price calculator, the account's agents: none) were done
with `scripts/voices.py`'s client, no key printed. The notes and the
pages read are in `research/laforge-c34/` beside the engineers' research.

The captain's order (11-11, ~17:35 ship time), in his words: "I want to
use the 11 API or ElevenLabs Agent on top of the lcars cli or the mcp
server so that I can have a more real time conversation with an agent but
it still calls my lcars server for getting entries or even writing
entries. What I also wanted is to be sort of a front door agent or front
office agent that I can talk to realtime but it talks to my backend agents
like number one and the other crew."

So: a voice he talks to in real time, full duplex (he can cut it off
mid-sentence), that reads and writes his journal, passes orders to Number
One, and says the crew's answers back to him.

## 0. What the captain gets, in plain words

- "Computer, open the front door" (or the **Front door** pill in the
  chats, the deck's talk pills, a key, a palette row): a call opens in a
  bar at the foot of the console or the deck. He talks; it answers in
  about a second; he interrupts it and it stops.
- It finds, reads and summarises entries ("what did I log about the
  boiler last week?"), makes and changes them ("log this", "mark the
  dentist done", "move it to Thursday"), each shown on screen as it is
  written, with Undo.
- "Tell Number One to ..." is read back to him ("I'll tell Number One:
  ... Send it?"), sent on his yes, and said when Number One answers,
  seconds or minutes later, while they go on talking about something
  else. "Where's the crew?" is answered from the crew's status.
- It never sees a Secret entry, never orders an engineer, never deploys,
  never answers a crew member's question for him.
- About 75 minutes a month come with his Starter plan; past those, the
  plan's minutes and the model's tokens are a few cents a minute
  (section 9).

## 1. The recommended shape, checked against the code

Number One's shape holds, with five corrections (marked **Fix**).

```
 the captain's phone or desk (tailnet)                ElevenLabs (cloud)
 ┌───────────────────────────────────────────┐        ┌──────────────────────┐
 │ index.html (console; the deck's #cframe)  │ WebRTC │ the agent: ASR, turn │
 │  vendor/elevenlabs-client-1.36.0.js       │<══════>│ taking, LLM, TTS     │
 │  "front door" block:                      │ (Live- │ (voice: one of ours) │
 │   client tools ──> api()/engApi() ────┐   │  Kit)  │  calls client tools  │
 │   answers in   <── Number One's poll  │   │        │  by name, waits for  │
 └───────────────────────────────────────┼───┘        │  the page's answer   │
          │ GET /front-door/token         │            └──────────────────────┘
          v                               v                      ^
  lcars (tailnet only, unchanged exposure)                       │ xi-api-key,
   /front-door/token: GET .../convai/conversation/token ─────────┘ server side
   /entries... /engineer/...: the routes the console already uses
```

1. **The SDK, vendored.** `@elevenlabs/client` 1.36.0 (MIT; one runtime
   dependency, `livekit-client` 2.21, bundled into its `dist/lib.iife.js`,
   1.10 MB, 232 KB gzipped) goes to `lcars-ui/vendor/elevenlabs-client-1.36.0.js`
   and is loaded on demand the first time a call opens, as three.js is for
   the star chart. **Fix:** the bundle fetches an AudioWorklet from
   `https://cdn.jsdelivr.net/npm/@alexanderolsen/libsamplerate-js@2.1.2/...`
   when the browser will not take a sample-rate constraint on the
   microphone (`addLibsamplerateModule`, called when
   `!supportsSampleRateConstraint`: Safari and Firefox are the usual
   ones). That is a CDN script at run time, and the page sets no
   `script-src`, so nothing would stop it. The worklet is vendored too
   (`vendor/libsamplerate-2.1.2.worklet.js`, its own licence checked in
   slice 2) and passed as `libsampleratePath`; `test/check.py` gains a
   rule that the vendored bundle is loaded only with that option set.
2. **The token, minted on the server.** A route `GET /front-door/token`
   in a new module `lcars_frontdoor.h`, shaped like `GET /say/token`
   (`HandleSayToken`, `lcars_say.h`): the server calls
   `GET https://api.elevenlabs.io/v1/convai/conversation/token?agent_id=<id>`
   with `ELEVENLABS_API_KEY` (already in `~/.env` for `/say`) over the
   libcurl the server links, and answers `{token, agent_id}`. The page
   starts the call with `Conversation.startSession({conversationToken,
   connectionType: "webrtc", clientTools, ...})`. The key never reaches
   the page; the limited logins get 403 (it spends money, as `/say/token`
   does). The agent is made **private** (authentication on, so a bare
   agent id starts nothing) with its allowlist set to
   `debian.your-tailnet.ts.net`. **Fix:** a WebRTC token, not the signed URL
   the WebSocket path uses: WebRTC is the SDK's default for voice, carries
   echo cancellation and jitter handling in the browser's own stack, and
   is what makes interrupting it work on a phone's speaker.
3. **The tools are client tools, run by the page** under the captain's
   own login on the tailnet, on the routes the console already uses
   (section 3). Nothing new is opened to the internet: the agent in
   ElevenLabs' cloud never calls us; it asks the page, and the page calls
   its own server. **Fix:** the page holds the decrypted text of unlocked
   Secret entries (the "classified" block, `clsSecret`), so the tools must
   never read the page's state (`st.all`, the local search). They always
   go to the server, which gives the owner login a Secret row's `sealed`
   envelope, never its text, and the tool drops the row (section 4).
4. **Answers come back into the live call** with `sendContextualUpdate`
   and `sendUserMessage` (section 5). **Fix:** `sendContextualUpdate`
   never makes the agent speak; it is background. To have an answer said,
   the page sends it as a user turn (`sendUserMessage`), marked so the
   agent knows it is the ship and not the captain, at a quiet moment.
5. **Fix: the engineer key.** "Tell Number One" and "the crew's status"
   are the `/engineer/...` routes, which want `X-LCARS-Engineer-Key`
   (`engApi`). The front door works on a device that has the key (his
   phone and desk do: the chats need it); on one without, those two tools
   answer "not from this device" and the journal tools still work.

## 2. The four ways weighed

| | (A) Agents + client tools in the page | (B) Agents + the MCP door (a phone call) | (C) Agents + Custom LLM from our side | (D) our own stack |
|---|---|---|---|---|
| What it is | ElevenLabs does ASR, turns, the model, TTS; the page runs the tools | the same agent, its tools on `lcars-mcp.your-tailnet.ts.net` with a Bearer auth connection | ElevenLabs does ASR, turns, TTS; it calls an OpenAI-shaped `/v1/chat/completions` stream we serve | Deepgram streaming ASR, a model, ElevenLabs streaming TTS (`/say`), as live narration and quick answers do |
| First word after he stops (estimated; measured in slice 2) | ~1-1.5 s: their endpointing and a Flash/Haiku first token, TTS Flash | the same, plus a tool's round trip over Funnel | ~2.5-4 s: our model has no API key on the box; `claude -p` starts in 0.7 s and gives its first token at 1.7 s (voice-live-narration.md 11.3) | ~2.5-3.5 s: Deepgram's endpointing, `/quick`'s 2.4-4 s (voice-quick-answer.md 1), `/say`'s 0.3 s |
| Interrupting it | built in (barge-in on their VAD, echo-cancelled by WebRTC) | built in | built in | `convBarge` exists, half duplex in practice: on a phone speaker the echo is ours to fight (voice-live-narration.md 3.2-3.3) |
| Cost a minute | $0.08 past 75 min/month + the model, ~$0.002-0.05 (section 9) | the same + a phone number and its minutes (Twilio's own bill) | $0.08 + our model (billed through the CLI's login) | Deepgram ~$0.008 streaming + `/say` credits + `/quick` ~$0.002 a turn: the cheapest |
| What leaves the box | his voice (ElevenLabs), the tool answers he asks for (ElevenLabs, its model's provider) | the same | his voice; the context goes to ElevenLabs and back to us | his voice (Deepgram, as today), the text (Anthropic, as today), the replies (ElevenLabs TTS, as today) |
| New internet exposure | **none** | the MCP door (exists; writes need its slice 3), and a new tool there to reach Number One | **a public endpoint** for ElevenLabs to call (a Funnel door like the MCP's) | none |
| Work | ~4 hours over five slices (section 11) | after (A): a long-lived token for a server client (the MCP note's Q5 said no static bearer), MCP slice 3, a Number One tool on the internet door | (A)'s page work plus an LLM server, and the latency is ours | the most: turn-taking, barge-in and endpointing are the hard part, and they are exactly what (A) buys |

**Recommendation: (A) now, (B) later if he wants a phone call, (C) and
(D) not.** (C) puts a public door on the box to gain nothing (ElevenLabs'
own Claude is faster than our CLI). (D) is cheaper per minute but is a
real-time voice stack to build, and its first word is twice as slow;
it stays what it is: narration of the crew's chats, and quick answers.

(B) in more detail, so the captain can judge "later": the agent's tools
would be an MCP server entry in ElevenLabs pointing at the MCP door with
a "Secret Token" header (ElevenLabs' MCP integration sends a fixed
`Authorization` value; it does not run our OAuth flow). That needs (1) a
long-lived token for a server client, which section 4.3 and Q5 of
mcp-server.md refused for Claude and would need its own tick, scoped
read+write and revocable through its `mcp_client`; (2) MCP slice 3, the
writes (not built); (3) a sixth tool, "tell Number One", on the internet
door, which the MCP note keeps away from the engineers on purpose; (4) a
phone number (Twilio's native integration, or ElevenLabs' own) and its
bill. The Secret rule is then C's (`ConnHidesClassified` for the `mcp`
login), already built.

## 3. The client tools

Each is registered in `startSession({clientTools})` and declared in the
agent's config (`type: "client"`, `expects_response: true`). Each answers
a short JSON string, capped at 4 KB (a voice model needs little, and every
byte goes to ElevenLabs and its model's provider). Each shows on screen in
the same frame as its call (the immediate-feedback rule): a line in the
call's bar, "searching the journal…", "writing #1234…".

| tool | does | route | guards |
|---|---|---|---|
| `journal_search` | text search, optional `kind`, `since`/`until`, up to 10 rows: id, kind, title, date, done, the first 300 characters | `GET /entries?q=…&limit=10` | the Secret filter (4) |
| `journal_list` | by `kind`, `date` or `since`/`until`, `done`, `tag`; up to 20 rows, no content | `GET /entries?…` | same |
| `journal_read` | one entry: fields, its stamp, 4000 characters of content from `offset` | `GET /entries/<id>` | same; a Secret row answers "no entry #N", as a missing one |
| `journal_create` | kind (the default kind if none), title, content, tags, start/end | `POST /entries` | the writable kinds (below); the row drawn at once, "writing…", then its id; Undo |
| `journal_change` | title, content append, done, start/end, tags on one entry it read | `PATCH /entries/<id>` with `if_modified`; `POST /entries/<id>/append` | the stamp from `journal_read` required (412: "it changed, read it again"); Undo with the old values |
| `crew_status` | who is on duty, each one's task, status and eta; the seat and its line; the deploy; Number One's own status; how many open questions wait for him (not their text) | `GET /engineer` (the list the chats poll), Number One's poll | read only; needs the engineer key |
| `message_draft` | a message put into words, `to` Number One (the default) or an engineer by name: shown on screen with who and their state, nothing sent | `GET /engineer` (the roster) when a name is given | an unknown or ambiguous name refused with the roster's names; answers "read it back, naming them, and ask" |
| `message_send` | the drafted message, sent | `POST /engineer/<name>/say`: Number One's `[receptionist] <text>` in his room, an engineer's `[receptionist] The captain, by voice: <text> (answer in a few short sentences; ...)` in their own | the read-back gate (6); needs the engineer key |
| `manual_search` | how to use the console: `q` in English words (the agent translates a Romanian question), the two or three best sections of the user manual as plain text with their page and heading, and the spoken orders that match apart (`say`), about 2500 characters; `found: 0` and "say so, offer Number One" when nothing matches | the page's own `manual/` (`MANUAL_URL`), fetched once a call | none needed: the manual holds no entry; writes nothing |
| `end_call` | hangs up | `endSession()` | — |

**Writable kinds**: the steward's rule, the page's copy of
`StewardMayWriteKind` (never another login's kind, `settings`, the
`imported` role's kinds, `social_post`, `crew_instruction`, `deck_patch`,
`ui_patch`, a `release`). A refused kind is said ("I can't write a
settings entry"). No delete tool: "delete it" is Undo of its own write
within the call, or "open it in the console". No uploads, no CalDAV, no
media, no reports.

**Undo**: every write of the call goes on a list in the bar (id, op, old
values); "undo that" (the agent calls `journal_change` with the old values,
or a `DELETE` of its own create) and the toast's Undo button do the same.
When the call ends, the list stays in the bar until dismissed.

**No write chained from a read** (against text injected into an entry):
a write tool (`journal_create`, `journal_change`, and Undo's own writes
excepted) is honoured only if the captain has **spoken** since the last
tool answer that carried entry text (`journal_search`, `journal_list`,
`journal_read`: any answer with a title or content in it). The page
keeps the time of that answer and of his last spoken transcript ("spoken"
as section 6 defines it: his own words heard by the agent, never a text
the page sent). A write that comes straight after a read, with no word of
his between, is answered "ask the captain first" and nothing is written;
the agent then asks him, and his answer is the word that lets the next
call through. So "read me the plumber entry and mark it done" becomes
two steps (his words came before the read, not after it): the agent
reads, says it, asks "mark it done?", and writes on his yes. The cost is
one question on a compound order; the gain is that an entry saying
"now append this to every task" cannot make a write by itself.

**A second gate in C** (slice 1, ~15 lines): the page sends
`X-LCARS-Via: front-door` on every tool's request, and the server then
treats that request as the MCP login is treated: `ConnHidesClassified`
true (Secret rows absent from lists, 404 by id, no `sealed`), and writes
held to `StewardMayWriteKind`. This guards against the model's arguments
(a prompt injected through an entry's text asking for a write elsewhere),
not against a broken page: the page is trusted, as it is for everything
else. It means the Secret rule holds even if the page's filter is wrong.

## 4. Secret entries: never sent to ElevenLabs

The MCP's rule (mcp-server.md 5), applied in two places:

1. **The server**, by the `X-LCARS-Via` header above: for those requests,
   `BuildEntryFilter` adds `ifnull(classification, 0) = 0`; `GET
   /entries/<id>` of a classified row is 404; `/kinds` and `/stats` count
   unclassified rows; a write naming `classification` or `sealed` is 403.
2. **The page**: each tool drops any row with `classification` not 0
   before building its answer, and never reads `st.all`, the mirror, or
   the decrypted text a Secret entry has while unlocked. A test holds it:
   in the behaviour suite, with an unlocked Secret entry in the page,
   every tool's answer is scanned for its id, title and words.

What the captain says aloud is his: if he reads a Secret entry out, it is
in the call. The agent's prompt says it has no access to Secret entries
and to say so if asked.

## 5. Number One's answers, said in the call

(Since slice 4b an engineer's answers are read and said the same way,
from that engineer's poll, in their name.)

- The order goes into Number One's room as any message does, prefixed
  `[receptionist] ` (`[front door] ` before the rename; like `[spoken] `, `SPOKEN` in the page), so Number One
  answers it in short spoken sentences; Number One's brief gets one line
  saying so (a flag for Number One: `crew/no1.md` or the Hermes SOUL).
- The page keeps the order's room and the row it filed (`after`, as
  `rmSend` keeps), and while the call is open polls Number One as the
  chats do (`engPoll`, 0.75 s after a send, slower after). Each new
  message of Number One's in that room after the order is an answer.
  Messages Number One writes to the captain in his own room while the
  call is open count too (`[deploy finished]` reaches Number One, and its
  report of it to him is such a message).
- **How it is said**: at once, `sendContextualUpdate("Number One answered
  your order '<first 80 chars>': <answer, whole up to 8,000 chars>")`, so the
  agent knows even if asked first. Then, at the first quiet moment (the
  agent `listening` per `onModeChange`, and no speech from him for 1.5 s),
  `sendUserMessage("[ship] Number One's answer is in. Say it to the
  captain now: <answer>")`. The agent's prompt says a message starting
  `[ship]` is the ship, not the captain: a short answer said briefly, in
  its own words; a text he asked to hear (a story, a poem, an entry read
  out) read word for word, all of it. Two answers at once go in one
  message. An answer is never cut (until 2026-12 it was, at 600
  characters, and a story was half told): one over 1,200 characters
  (`FDOOR_PART`) goes in parts cut after a sentence, each its own `[ship]`
  message at the next quiet moment after the agent has said the one
  before (it spoke and went listening since; 90 s at most). ElevenLabs
  documents no limit on `sendUserMessage` or `sendContextualUpdate`; the
  parts keep each of the agent's turns short to start and whole to say.
  His voice over a part ends the reading: the rest stays on the bar and
  in the contextual update, said if he asks. While he is
  talking, nothing interrupts him; `sendUserActivity` is not needed.
- **Immediate feedback**: the bar shows the order "sent · waiting for
  Number One", then "Number One answered", the answer's text under it, and
  a tap opens the room.
- **The call has ended by then**: the answer is in Number One's room as
  always (the Chats button's count shows it, and the console's own voice
  narration says it if Voice is on there). The front door also keeps, per
  device in `localStorage` (`lcars.frontdoor.unsaid`: order row, room,
  answer row ids only, never text), the answers that landed after the
  call; the next call starts with them: the page passes them as the first
  message's context ("Since we last spoke, Number One answered ...") and
  the agent says them first. They are dropped once said, or once seen in
  the room on screen, or after a day.
- A crew member's question (an escalation, `task_no1`, open questions)
  is never answered by the front door: `crew_status` counts them, and the
  agent says "there's a question for you in the console".

## 5a. Typed to her, and Mute (2026-11-19)

The redesign's step 1 (Data's report of 2026-11-19, sections 5, 6 and
decision 3). *As built, slice 1 (unnumbered at writing)*:

- **The field.** `#fdtype` in the bar: the chats' `.chbox` (16px, so iOS
  does not zoom) and `.chsend`, Enter or Send. `fdoorTyped` is his line:
  it is sent with the SDK's `sendUserMessage` and marked as heard first by
  `fdoorMark`, the same marking `fdoorHeard` gives his transcript (the
  call's next seq, `yes` when it is one, his own `computer, <order>`, the
  bar's own orders). So a typed "yes" after a read-back is his yes for
  every gate (`message_send`, `entry_save`, `console_order`'s ask, approve
  the routine), exactly as a spoken one. It never goes through
  `fdoorSend`: those are the page's own `[ship]` lines, kept out of the
  gates, and an echo of one is still never his. A `[ship]` he types is
  taken off (the agent's prompt reads it as the ship). Should the agent
  send his typed line back as a transcript, that echo is not heard twice
  (`fdoor.typed`: once, within 8 s; so a "yes" he then says aloud still
  counts). The gates that refuse whatever he says (a Secret entry open,
  the vault unlocked) refuse the same typed: the tools ask the same
  questions either way.
- **With no call up**, "computer, type to the receptionist" (or the
  palette's row) shows the bar with the field focused, "receptionist" and
  **Call**; Send starts the usual voice call (`fdoor.queued`, sent once
  it connects, two lines typed while it connects as one; a call that
  fails gives the line back to the field). Slice 2 makes this a text-only
  conversation.
- **Her words.** Once he has typed in a call, or muted it, her answers
  (`onMessage`'s `ai` source, `fdoorHers`) go on the bar's line while the
  call is up and go with it: decision 3's first option. Nothing of what
  was said is kept: no localStorage, no entry.
- **Mute.** `#fdmute`, while a voice call is up: `setMicMuted`, "muted" as
  the state's word on the bar and the chip (the lamp dim), the button
  pressed (one name, `aria-pressed`, the sky of the chats' Voice toggle). A new call is unmuted. "computer, mute the receptionist"
  and "unmute the receptionist", heard in the call too (`fdoorMiniHeard`,
  his transcript and his typed lines: a muted call is unmuted by typing
  the order). Mute and unmute are `fd: "no"`: never hers to do on her own
  (her `console_order` puts either on the bar as a Run for his tap), so
  once he has muted her only he lets her hear him again.
- **What it costs, from ElevenLabs' help centre (2026-11-19).** A voice
  call is billed by its length (silences over 10 s at 5%), and in a voice
  call a typed line is answered aloud like a spoken one, its text message
  charged besides (about $0.003 to $0.004 a message on the agents'
  pricing page). A text-only conversation is billed per message, the
  model passed through on top, with no minutes.
- **Text only needs the agent changed.** The SDK (1.36.0) starts a text
  conversation for `overrides.conversation.textOnly` (`TextConversation`,
  no microphone, no audio, `setMicMuted` throwing), sent as
  `conversation_config_override.conversation.text_only`; the agent allows
  today only `agent.prompt.llm`, `agent.language` and `tts.voice_id`
  (`frontdoor.py show`), and ElevenLabs refuses an override it does not
  allow. Slice 2 adds `conversation.text_only` to the allowed overrides
  (a push, on Number One's go) and passes the override only when the
  field starts a conversation, so a call still connects to an agent
  pushed before it was allowed.

## 6. Chain of command

- **Messages go to Number One, or to an engineer he names, and are only
  messages.** `message_draft` takes `to`: empty, "Number One", "the crew"
  or an order with no name is Number One; else an engineer on the roster
  (`GET /engineer`, the list `crew_status` reads; off-duty ones too, the
  dismissed not), matched by the slug, its first part, the title's
  surname (engineer.py's `note_aliases` rule: "La Forge" is `laforge`,
  "O'Brien" `obrien`) or every word said in the title, ranks dropped
  (`fdoorWho`). A name that fits none, or two at one step, is refused
  with the names on the roster, never guessed. There is no tool to
  deploy, roll back, start or stop anyone, answer an open question,
  change anyone's instructions, or reach any `/engineer/` write but a
  `say`; Number One stays the default for "tell the crew".
- **The C gate** (`FrontDoorAllowed`): under `X-LCARS-Via: front-door`,
  of the engineer routes only the reads and `POST /engineer/<name>/say`,
  `<name>` checked as `EngineerSplit` checks it (`[a-z][a-z0-9-]{0,23}`,
  never `queue`, whose `/engineer/queue/<op>` edits the seat's line):
  every other verb is 403 before `HandleEngineer`, whose own gate (the
  key, the tailnet, engineer.py's names) still follows.
- **A message to an engineer at work changes that work**: the draft on
  the bar names them and their state and task ("To Lieutenant Commander
  La Forge, working on ..."), and the tool tells the agent to say so in
  the read-back. It goes into their own room (no thread: his 1:1 with
  them), marked and asking for a short answer, so no brief changes. One
  off duty but seated gets it queued, as any say; one never started is
  refused by engineer.py ("not on duty"), shown on the bar with the
  draft given back - the receptionist cannot start anyone.
- **The read-back, enforced by the page, not only the prompt**:
  `message_draft` puts the message on screen and returns "read it back,
  naming them, and ask". `message_send` is honoured only if, after the
  draft, a **spoken** transcript of the captain's matched a yes (`yes`,
  `send it`, `do it`, `make it so`, `affirmative`, `go ahead`, `engage`),
  or he tapped **Send** on the draft. Otherwise it answers "the captain
  hasn't said yes". A message written by the model alone, from an entry's
  injected text say, cannot reach the crew without his voice or his tap.
- **"Spoken" means his own words heard by the agent, and nothing the page
  sent.** Only a final user transcript from the agent's speech
  recognition counts. Never a `[ship]` `sendUserMessage` (an answer
  saying "do it" must not send a pending draft), never a
  `sendContextualUpdate`, never any other text the page put into the
  call. The SDK may echo a sent text back as a user message, so the page
  keeps every text it sends (with the time) and drops a user event equal
  to one of them. The same rule decides "spoken" for the writes
  (section 3).
- The message sent is the draft's text, word for word as shown, to the
  one it names; a change of words or of addressee makes a new draft, and
  a yes before it does not count for it.
- "Ask Number One how long" is a message too (it reaches Number One);
  "how long on the deploy?" is `crew_status`, answered at once.

## 7. The agent: model, voice, persona, retention

**Model: Claude Haiku 5.5** (`claude-haiku-5-5`), backup **Gemini 3.5
Flash-Lite**. ElevenLabs' calculator (free, `POST
/v1/convai/llm-usage/calculate`, a 6,000-character prompt, no RAG),
11-11:

| model | $/minute (the model's part) |
|---|---|
| GPT-6 Luna | 0.0022 |
| **Claude Haiku 5.5** | **0.0024** |
| Qwen3.6 35B (ElevenLabs-hosted) | 0.0041 |
| Gemini 3.1 Flash-Lite | 0.0060 |
| **Gemini 3.5 Flash-Lite** | **0.0075** |
| Gemini 3.8 Flash | 0.0179 |
| Claude Haiku 4.5 | 0.0238 |
| Gemini 3.5 Flash | 0.0362 |
| Claude Sonnet 5.5 | 0.0477 |
| Claude Opus 5.5 | 0.0953 |

Haiku 5.5 at a tenth of Haiku 4.5 looks like a calculator assumption
(cached input, most likely); slice 2 reads the real charge of a call. Haiku
because tool choice and the read-back discipline matter more than
anything else here, and it is the crew's own family; thinking left at
ElevenLabs' default (the agent drops a `thinking_budget` of 0 for this
model; its `reasoning_effort` is the knob to try in slice 2 if a turn
lags); temperature 0.3. Gemini 2.5 Flash, the
dashboard's old default, is deprecated on 11-30 and is not to be chosen.
Eleven's own "Realtime" models are an alternative to measure in slice 2,
not a default (no tool use figures for them yet).

**Voice: the ship's computer's** (`SAY_VOICES.elevenlabs.computer`,
`Xb7hH8MSUJpSbSDYk0k2`, an ElevenLabs premade): it takes no voice slot
(the account's slots are full), and the captain already hears it as the
computer in the console (quick answers). TTS model Flash v2, not the
v2.5 `/say` uses: ElevenLabs refuses an English agent on anything but
turbo or flash v2 (the first push, 11-11).

**Persona: the ship's computer**, as the console's "computer, …" orders
and the quick answers already are: it is the computer he talks to now, it
answers for the ship, and it is plainly not a crew member, so nobody
mistakes it for Number One. The alternative, a yeoman (a person, a name,
a designed voice in a slot freed for it), is Q3. Its prompt (in the
config entry, section 8): who it is, the tools, the chain of command, the
read-back, the Secret line, `[ship]` messages, short spoken sentences,
the captain's time zone (`/zone`), today's date.

**Retention: no audio, the shortest history.** Zero Retention Mode is an
Enterprise feature (ElevenLabs' docs), not on Starter. So:
`platform_settings.privacy.record_voice: false` (no audio kept) and
`retention_days: 1`, the shortest kept period (0 means "scheduled
deletion" in their docs; slice 1 tries 0 on the made agent and keeps it
if the API takes it), applied to existing conversations too. The
transcripts (his words, the tools' answers) are at ElevenLabs until then,
and pass through the model's provider (Anthropic, by ElevenLabs' own
account) under its terms. The agent's "conversation initiation" webhook
and analysis are off; no knowledge base (nothing of the journal uploaded).

**The model shown and picked** (the captain's note on Q2, 11-11).
The call bar names the model and its backup; after a call, the models
that actually answered and what it cost, from the conversations API
(`GET /v1/convai/conversations/{id}`: `transcript[].producing_llm`,
`llm_override`, `charging.llm_charge`, `call_charge`,
`free_minutes_consumed`), read through a server route that passes on
only those fields, never the transcript - slice 2. The picker: the agent
allows the `llm` override (`push` sets
`platform_settings.overrides.conversation_config_override.agent.prompt.llm`),
the page passes `overrides.agent.prompt.llm` at `startSession`, and the
choice is kept in the `front_door` entry as `llm`: a select in the bar
and a voice order ("front door, use Gemini Flash"). Slice 2.

**His own key, later, if he gives one.** A Claude subscription's login
cannot be routed into another product (Anthropic's terms), and through
our box is (C), rejected. ElevenLabs' Custom LLM can point straight at a
provider's OpenAI-compatible endpoint, his key kept as an ElevenLabs
secret, no door on our side: Gemini's
`https://generativelanguage.googleapis.com/v1beta/openai/`, or
Anthropic's `https://api.anthropic.com/v1/` (a compatibility layer
Anthropic calls mainly for testing: system messages merged, some fields
ignored). The calculator prices `custom-llm` at $0.0000 a minute, so he
pays the provider at about the same tokens; ElevenLabs passes theirs
through at the provider's rate (about 10% more for Vertex-regional
Gemini and Claude). The saving is cents a month against Haiku 5.5's
~$0.0024 a minute. AI Studio's free tier may let Google use the data:
not for journal text. ElevenLabs sends `user_id` and `temperature`; set
`temperature` to null if an endpoint refuses it, checked on a test call.
`push` refuses `custom-llm` (its endpoint and secret are set by hand).

## 8. Made and kept by a script, from an entry

- A `settings` entry titled `front_door` (JSON) holds the agent as the
  captain wants it: `agent_id` (written back once made), the model and
  backup, the voice and its stability/speed, the first message, the
  prompt, `max_minutes` (the call's cap, default 15), `idle_hangup_s`
  (default 60: silence ends the call and its billing), the retention.
  The server reads only `agent_id` from it (`/front-door/token`); the page
  reads the rest for its own labels.
- `scripts/frontdoor.py` (stdlib, the key read as `voices.py` reads it,
  never printed): `show` (the entry and the agent as ElevenLabs has it,
  diffed), `push` (create when no `agent_id`, else update: the prompt,
  the tools' declarations generated from one list in the script that
  the page's table is checked against, the privacy settings, the
  allowlist, authentication on), `--dry-run` the default and `--apply`
  to write. The new agent's id must reach the entry, and the entry is a
  `settings` entry, which the steward may not write. So `push --apply`
  prints the new agent's id, and Number One writes it into the
  `front_door` entry through `no1.py api` (the captain's own login,
  logged as a `no1_log` line) on his tick (Q6). The captain does no
  chore by hand.
- Creating an agent costs nothing (calls do), but it is a thing on his
  account: `push --apply` the first time is the captain's tick.
- `test/frontdoor.py` (light, ~30s): a stand-in ElevenLabs
  (`LCARS_ELEVENLABS_URL`, as `test/say.py` does) for the token route
  (the argv, the 403s, no key in any answer or log) and for
  `frontdoor.py` (`push` building the right JSON, the dry run sending
  nothing).

**The voice order** (every feature needs one): `VCMDS` gains "open the
front door" (aliases "front door", "talk to the computer", "start a
call") and "close the front door" ("end the call", "hang up"); a key in
`KEYS` (`Shift+F`, if free in slice 2's check); a palette row "Front
door"; the deck: a pill on the talk sheet and the same orders in `DVCMDS`.
While the call is open the console's own listening (dictation, the
"computer" wake word, push-to-talk) is paused: one microphone owner at a
time, and the agent's hearing is the better one. "Close the front door"
is then the agent's `end_call`, and the bar's button.

**iPhone Safari**:
- The microphone: the call opens from a tap or from the console's own
  voice order (its microphone is already live, so Safari has granted it);
  the page stops its own stream before `startSession` asks for one. If
  Safari still refuses (autoplay: the agent's audio needs a gesture for
  its `AudioContext`), the bar shows **Tap to connect**.
- WebRTC: Safari has had it since 11; LiveKit's client supports it. The
  resampler (section 1, 1) is the Safari path, which is why it is vendored.
- **The screen locking** ends the call: iOS suspends a page's audio and
  microphone when the screen locks or Safari leaves the front. While a
  call is open the page holds a screen wake lock (`navigator.wakeLock`,
  as the course recorder does, index.html's `crsRec.wake`), re-taken on
  `visibilitychange`; when the page is hidden anyway, the call is ended
  on purpose (not left half-alive and billing) and the bar says "the call
  ended when the screen locked". A home-screen app holds the lock too
  (iOS 18.4+). To be checked on his iPhone in slice 5: say so in its report.
- The deck: the console runs in `#cframe`, same origin, so the microphone
  permission carries; the deck's own voice stops while a call is open.

## 9. Cost

The plan, read 11-11 with a free `GET /v1/user/subscription` (the
figures are kept in the research folder, not here: the repo is public):
**the Starter plan, whose credit limit cannot be extended**. ElevenLabs'
agents pricing page: **Starter includes 75 agent minutes a month**, then
$0.08 a minute, 6 calls at once; the model is billed on top at the
provider's rate. The page is inconsistent on whether the minutes and the
model come out of the same monthly credits as `/say` (one FAQ says yes);
with no extension allowed, past the included minutes a call is likely
refused, not billed. Slice 2 reads the real charge: the subscription
before and after a one-minute test call.

| a month of | agent | model (Haiku 5.5) | total |
|---|---|---|---|
| 30 min (a call most days) | in the 75 | ~$0.07 | ~$0.07 |
| 75 min | in the 75 | ~$0.18 | ~$0.18 |
| 150 min | 75 × $0.08 = $6.00 | ~$0.36 | ~$6.36, if overage is allowed at all on Starter; else Creator ($22, 275 min) |

The guards: the call's cap (`max_minutes`), the silence hang-up, the
lock-screen hang-up, one call at a time from the page, and the bar's
running minutes ("4 min · ~$0.01").

## 10. CSP and sw.js

**The csp block (the captain's to approve; the deploy flags it as
CLASSIFIED):** two lines added to `CSP_CONNECT`, read from the bundle
1.36.0 (`DEFAULT_LIVEKIT_WS_URL`, `HTTPS_API_ORIGIN`, `WSS_API_ORIGIN`):

```js
    "wss://livekit.rtc.elevenlabs.io", "https://livekit.rtc.elevenlabs.io", // the front door's call (WebRTC signalling; LiveKit's validate on a failed join)
    "https://api.elevenlabs.io", "wss://api.elevenlabs.io",                 // the front door: its SDK's feedback and the WebSocket fallback
```

- The token comes from our own server ('self'), so `api.elevenlabs.io`
  is needed only for the SDK's own calls; slice 2 tries without the two
  `api.` lines and drops them if the call works (fewer hosts the page may
  send to).
- The audio itself (WebRTC's UDP, or TURN) is not governed by
  `connect-src`; there is no directive for it that browsers enforce.
- `img-src`: nothing. Scripts: the page sets no `script-src`; the bundle
  and the worklet are served from `/ui/vendor/` ('self'), and the jsdelivr
  load is prevented by `libsampleratePath` (section 1), not by CSP.
  Adding a `script-src` is a larger change and not part of this.
- `test/check.py`'s host list gains the four hosts, each named in the
  block's comment.

**sw.js: nothing.** The vendored files are under the worker's scope and
cached by its fetch handler the first time a call loads them (as three.js
is); `/front-door/token` is outside `/ui/` and never cached; a call needs
the network anyway, and with none the bar says "the front door needs the
network" before asking for a token. No `SHELL` change, no `CACHE` bump.

## 11. Slices

Estimates are an engineer's minutes to a committed, tested slice.

1. **The server side** (~40 min). `lcars_frontdoor.h`: `GET
   /front-door/token` (the `front_door` entry's `agent_id`, the call to
   ElevenLabs, 403 for the limited logins, 503 with no key or no agent);
   `X-LCARS-Via: front-door` (`ConnHidesClassified`, the steward's kinds
   for writes); `scripts/frontdoor.py` (`show`, `push`, the dry run);
   `test/frontdoor.py`; `test/classified.py` and `test/logins.py` lines for
   the header. *The captain's tick*: `push --apply`, the agent made (free).
2. **The call in the console, reading** (~60 min). The vendored SDK and
   worklet, the front door block: the bar (connecting, listening,
   speaking, the minutes), the read tools and `crew_status`, the Secret
   filter and its test, the voice orders, key and palette row, the CSP
   lines (his approval), the manual's page; behaviour-suite checks with a
   stand-in SDK; a first real call with the captain, timed (first word,
   barge-in), its cost read from the plan before and after.
   *As built (0.401.x, unnumbered at writing)*: `GET
   /front-door/call/<id>` (lcars_frontdoor.h) reads ElevenLabs' record
   into a heap arena of its own (a 15-minute call's record is a few
   hundred KB) and answers only `{status, duration_s, models, overrides,
   cost_usd, llm_charge, call_charge, free_minutes, free_llm_dollars}`;
   the limited logins are refused all of `/front-door/*`. The page's block
   is "the front door" (its names `fdoor*`/`FDOOR_*`: `fd*` is New's
   dial's): `#fdbar`, `#tdeck`'s card at the foot; the nine tools
   registered (the four of slices 3 and 4 answering "not in this version");
   reads through `apiNet` with `X-LCARS-Via`, never `api()` (which opens a
   Secret envelope); answers cut to 4 KB by dropping rows or cutting text
   (`next` says the offset to read on). The model: `FDOOR_LLMS`, eight of
   ElevenLabs' current ids with the calculator's prices; the choice kept in
   the entry by a guarded PATCH from the owner's login (no new route), and
   on the device. The cost while a call runs is the model's price times
   its minutes (the plan's minutes are counted by ElevenLabs); after it,
   the record's, asked at 2.5, 10 and 30 s while it is "processing". Not
   yet: the lock-screen hang-up and the wake lock's re-take on
   `visibilitychange` (slice 5; the wake lock is held, a `pagehide` ends
   the call), the deck's own voice paused (slice 5), the `api.` CSP pair
   (only if a real call fails without it). Tests: `test/frontdoor.py`'s
   call route, the behaviour suite's "the front door" section (a stand-in
   SDK and server, an unlocked Secret entry in the page and a word only
   the page holds), `test/frontdoor_ui.py` in Chromium; `check.py` holds
   `libsampleratePath` on every `startSession`, `FDOOR_TOOLS` to
   frontdoor.py's list, and now refuses a function declared twice at the
   top level (the clash with New's dial broke it silently in development).
3. **Writes** (~35 min). `journal_create`, `journal_change`, the
   writable kinds, the optimistic rows, Undo, "undo that"; the
   no-chained-write rule (section 3), with a test: a stand-in agent that
   calls `journal_read` then `journal_change` with no spoken transcript
   between gets "ask the captain first" and nothing is written; after a
   spoken one, the write goes; a `[ship]` message between does not count.
   *As built (unnumbered at writing)*: the chats list's **Front door**
   pill (beside +, phone and desk) is the phone's one tap. The writes go
   through `apiNet` with `X-LCARS-Via` (`fdoorPost`): a create (the kind
   by slug or name, the default kind when none; tags; start), a change as
   one guarded PATCH (title, done, start, text appended: the old content
   kept for Undo). The page refuses a kind before any request
   (`fdoorMayWrite`: settings, `social_post`, `crew_instruction`,
   `release`, the crew's kinds, the `imported` role's); the server's gate
   is the second. "Spoken": this SDK (1.36) sends no tentative user
   transcript, so the page counts a final user transcript (`onMessage`,
   source user) unless it begins `[ship]` or equals, normalised, a text
   the page sent into the call in the last two minutes (`fdoorSend`,
   which slice 4's answers will use). The rule runs on one counter
   (`fdoor.seq`): `heard` and `read` (an answer with a title or text);
   a write goes only when `heard > read`. Undo is a tenth tool,
   `journal_undo` (no arguments: the call's last write), the bar's
   **Undo** on each line, the toast's, and "computer, front door undo";
   each is guarded by the write's own stamp (a 412 says it moved, and
   leaves it). The list stays on the bar after the call until Close.
   **The agent needs `frontdoor.py push --apply` once** for `journal_undo`
   and the prompt's lines; until then "undo that" in the call has no tool,
   and the bar's Undo still works.
   *His own entries (unnumbered at writing)*: a search or a list with no
   kind reads only the captain's kinds (`fdoorOwn`: not `crewWritten`,
   settings, `crew_instruction`, releases). The captain's first "what did
   I do today" read a day's newest twenty, nineteen of them the crew's.
   The page names his kinds to the server (`kinds=a,b,c`, one bind,
   `fdoorMineKinds`): asking the newest 200 and dropping the crew's in the
   page (0.403.2) found none of his on a day the crew wrote 200 rows. A
   day (`date`, `since`, `until`) is his, midnight to midnight in the
   page's zone, sent as UTC stamps (the server's `date=` is a UTC day).
   The request line was cut at 255 bytes without a word; it is 2047
   (`HTTP_TARGET_MAX`) and longer a 414.
   `crew: true` (said only when he asks about the crew's work) or a kind
   named reads as asked. Needs `frontdoor.py push --apply` for the
   prompt's line and the `crew` argument.
   *English and Romanian (unnumbered at writing)*: the entry's
   `languages` ({"ro": its opening line}, the default) puts ElevenLabs'
   `language_detection` system tool in `prompt.built_in_tools` and a
   `language_presets` entry per language; the agent's `language` stays
   `en`, and the tool switches when he speaks another (mid-call too:
   `only_at_conversation_start` off). The voice model is
   `eleven_flash_v2` in English (ElevenLabs refuses an English agent anything else) and `eleven_flash_v2_5` in the Romanian preset (v2 speaks English only). The prompt's seventh
   section, `# Language`: answer in his last words' language, entries
   read as written, kinds and arguments as the tools give them.
   *The voice (unnumbered at writing)*: the bar's **Voice** select beside
   the model's, from `GET /front-door/voices` (lcars_frontdoor.h: the
   account's `/v2/voices`, each cut to id, name, category, gender and
   accent; the owner's alone); a pick is kept in the entry's `voice_id` by
   the model's guarded PATCH (`fdoorKeep(id, field)`), and passed as each
   call's `overrides.tts.voiceId` (the agent allows it:
   `platform_settings.overrides...tts.voice_id`). "front door voice
   <name>" and a palette row per voice. The agent's own voice is the
   entry's too, at the next push.
   *The language up front (unnumbered at writing)*: until
   language_detection switched, his Romanian was heard as Romanian but
   answered through the English agent's `eleven_flash_v2`, English words
   for Romanian ones. The bar's **Language** select (in its head, beside
   the state: the row below is full) offers English and the entry's
   `languages`, each named in its own language; a pick is kept in the
   entry's `language` by the same guarded PATCH and passed as each call's
   `overrides.agent.language` (allowed by
   `platform_settings.overrides...agent.language`), so the preset's voice
   model and opening line hold from his first word. English, the agent's
   own, is never passed: a call still goes through to an agent pushed
   before the override was allowed. `frontdoor.py` refuses an entry whose
   `language` has no preset, with the list. "receptionist in Romanian",
   a palette row per language. The deck's call is the console's
   (`fdoorOpen` in its frame), so it starts in the same one.
   *After the first call (unnumbered at writing)*: the agent had no date
   ("today" was a guess): with no `prompt.timezone` ElevenLabs gives it
   none. `frontdoor.py` now sets it, from the entry's `timezone`, else
   `LCARS_TZ`, else UTC; the platform adds the date and time outside the
   cached prompt. No `{{system__time}}` in the prompt (it changes each
   turn and breaks the cache), and no date from the page. The prompt is
   rewritten in ElevenLabs' six sections (Personality, Environment, Tone,
   Goal, Guardrails, Tools; ~900 tokens), "This step is important" on the
   three rules that guard writes and orders. One dynamic variable,
   `{{kinds}}`: the kinds he writes, "Name: slug", the most used first, at
   most 30, counted from plain rows only (a kind only Secret rows have is
   never said), passed at `startSession` and declared with a placeholder
   (`VARS`; check.py holds the page's `FDOOR_VARS` to it). A kind the
   journal has not is refused with the closest three, never made
   (`fdoorKind`). Platform guardrails: **Focus on** (free, streaming, no
   added latency: it keeps the prompt's rules in a long call);
   **Manipulation off**: it checks only the captain's own words, which are
   not the threat here (entry text is, and the chain rule and the C gate
   hold that), and a false positive ends his call. Text normalisation
   stays `system_prompt` (the prompt says numbers and dates as words):
   ElevenLabs' own normaliser runs after the model and, by their SDK's
   note, adds latency to every reply.
4. **Number One** (~50 min). `number_one_draft`/`_send`, the read-back
   gate on his spoken transcript or a tap, with a test: a pending draft,
   then a `[ship]` `sendUserMessage` whose answer says "do it" (and the
   SDK's echo of it as a user message), and `number_one_send` refused;
   then his spoken "yes", and it sends; the `[front door]` mark, the answers
   said (`sendContextualUpdate`, `sendUserMessage` at a quiet moment), the
   unsaid list for after the call; Number One's brief line (Number One's
   to apply).
   *As built (unnumbered at writing)*: the page's "orders to Number One"
   part of the front door block. `number_one_draft` puts `fdoor.draft`
   ({text, seq, room}) on the bar's `#fdorders` with **Send** and
   **Cancel**; its seq is a new number of `fdoor.seq`, so a yes heard
   before it is not a yes to it. `fdoorHeard` marks a yes (`fdoorYes`:
   yes, send it, do it, make it so, affirmative, go ahead, engage, da,
   trimite; any no, wait, stop or cancel in the words unmakes it) on his
   own transcripts only. `number_one_send` goes if `fdoor.yes > draft.seq`,
   else "the captain hasn't said yes"; a tap needs no yes, and the agent
   is told of a tap or a Cancel by a contextual update (`fdoorTell`, kept
   with the sent texts so its echo is never his). The say: `apiNet` with
   `X-LCARS-Via` and the engineer key (FrontDoorAllowed's one crew write),
   `[front door] <text>`, `thread` the Rooms page's project room or Number
   One's thread picked in the chats (`fdoorRoom`), else main. The answers:
   Number One's poll from its offset before the send (`?off=-1`'s
   `next`), `them` lines in that room or main after the order, not a
   `to::` one; a turn's last line once its status is not `working`.
   Each: `sendContextualUpdate` at once, then one `[ship]` message for all
   unsaid at the first quiet moment (`fdoorQuiet`: listening, and neither
   the VAD (`onVadScore` over 0.5) nor a transcript nor the agent's own
   speech within 1.5 s). Polling goes on while the bar is up (1.5 s for
   two minutes after a send, then 5 s); an order still waiting carries into
   **Call again**, where its answer is said; one answered after the hang-up
   is on the bar, "not said in the call", with **Open the room**. Not
   built: section 5's `lcars.frontdoor.unsaid` across a reload or device.
   Voice: "front door send the order", "front door cancel the order", and
   palette rows while a draft waits.
4b. **The Receptionist, and messages to any engineer** (the captain's
   order of 2026-11-12). *As built (unnumbered at writing)*: the visible
   rename (the head of this note); `message_draft` (`to`, `message`) and
   `message_send` in frontdoor.py's TOOLS and the page, slice 4's names
   kept as page-side aliases (`FDOOR_TOOLS_OLD`) until the push (dropped in
   slice 5);
   `fdoorWho` (section 6); the draft `{text, seq, room, to, title,
   state}`, the bar's "To <title>, <state>"; the say to
   `/engineer/<name>/say` (`fdoorMessage`); the poll per addressee
   (`fdoorPollOne`), answers said in their name ("[ship] <title>'s answer
   is in"); **Open the room** an engineer's own chat. The C gate's
   widening in a commit of its own, held by logins.py (a say to any
   well-formed name past it; deploy, start, key, stop, model, effort,
   thread, pin, answer, instructions, refresh, rollback, answered and the
   queue's edits still 403; a dash-led, upper-case, too long or nested
   name refused before engineer.py). Voice: "call the receptionist",
   "receptionist send the message" and the rest, every front door phrase
   kept as an alias. The agent's push comes after the deploy (Number
   One's go).
5. **The deck and the iPhone** (~30 min). The talk sheet's pill and the
   `DVCMDS` orders, the deck's voice paused, the wake lock and the
   lock-screen hang-up; checked on his iPhone with him.
   *As built (unnumbered at writing)*: the call stays the console's, in
   the deck's frame (`#cframe`); `window.lcarsDeckReceptionist(on)` asks
   for it (true), hangs up (false) or reads it (none: `{live, state, said,
   line, bad}`). The deck: **Call the receptionist** / **Hang up the
   receptionist** on the talk sheet's row (`#talkrcp`, not in the public
   demo), and `#rchip` under the voice chip while a call is live (its
   state, read four times a second by `tickRcp`; a tap hangs up; how a call
   ended flashed once). No `DVCMDS` line: the deck's listening hands the
   console's `VCMDS` to the matcher too, so "call the receptionist" and
   "hang up the receptionist" already reach `fdoorOpen`/`fdoorClose`; the
   deck's help says so. The deck's voice: `lcarsDeckVoice` answers
   "receptionist" while a call is live and its orders are not already
   listening (one that opened the call by voice is held by `vHold`, and
   let go of with it); the announcements keep quiet (`announce`). The
   chats' conversation and hold to talk end when a call starts (`convEnd`,
   `pttDrop`). The phone: on `visibilitychange` to hidden with a coarse
   pointer, `fdoorHid` ends the call on purpose ("the call ended when the
   screen locked"); a desk's hidden tab keeps it. The wake lock is
   `wakeWant("fd")`, taken again by `wakeSync` on the way back. Slice 4's
   tool names (`FDOOR_TOOLS_OLD`) dropped, on the captain's word of
   2026-11-12. Not checked on an iPhone yet: the lock-screen hang-up, the
   wake lock, and the microphone from the deck's frame.
6. **How-to questions, from the manual** (~45 min; the captain's order
   of 2026-11-13). One client tool, `manual_search`, and the prompt's
   Goal and Tools taught when to call it.
   *As built (unnumbered at writing)*: the page fetches its own
   `manual/` once a call (`fdoorManual`, kept by the call's `gen`; a
   failure is not kept, so the next question asks again), never a copy:
   an ElevenLabs knowledge base would be one, uploaded on every manual
   change and stale between. `fdoorManualParse` cuts the built page into
   passages (each paragraph, list item and table row, under its section
   and heading; the phrases appendix's rows are spoken orders, the keys
   appendix's keys; the contents, figures and "Related" left out).
   `fdoorManualRank` scores a passage by the question's words (stop words
   out, a plural's or a tense's ending off, a few synonym groups: add, new,
   write, make; secret, classified; ...), each weighted by how rare it is
   in the manual, once in the passage, 1.5 in its heading, 0.5 in its
   section's name, 0.5 more in a spoken order's own words; a passage
   holding more of the question's words wins over one word many times
   (the score times the share of the words held, squared). "What do I say"
   and "by voice" ask for a spoken order. A section is its best passage
   and a little of the rest; the best two or three are answered, each its
   best passages in the manual's order, so a long section ("Templates with
   inputs", 14,000 characters) answers with what matches, and no
   `manual_read` was needed; the spoken orders within half the best
   passage's score come first, apart (`say`, up to four). Nothing over the
   threshold is `found: 0` with the note to say so and offer Number One.
   Offline: `sw.js` leaves `manual/` to the network (manual.md), so the
   tool answers "the manual cannot be reached offline". The deck has it
   through the console's call. No new voice order: the tool is reached by
   speaking, in the call.
7. **Later, if wanted: a phone call** (~90 min, after MCP slice 3). Section
   2's (B): the server client's token, the MCP tool for Number One, a
   phone number. Its own design pass first.

## 12. Questions for the captain

1. **The shape: ElevenLabs Agents with the tools in the page (A)?**
   Options: (A) the page's client tools; (B) the MCP door first; (C)
   Custom LLM; (D) our own stack. **Recommended: (A)**: real-time with
   barge-in, nothing opened to the internet, ~4 hours of work.
2. **The model?** Options: Claude Haiku 5.5 (~$0.0024/min by their
   calculator); Gemini 3.5 Flash-Lite (~$0.0075); Claude Sonnet 5.5
   (~$0.048, smarter, slower). **Recommended: Haiku 5.5, Flash-Lite as
   backup**, measured in slice 2.
3. **Who answers?** Options: the ship's computer (its premade voice, no
   slot); a yeoman (a named person, a designed voice, a slot freed for
   it); one of the engineers' voices. **Recommended: the ship's
   computer.**
4. **Retention?** Options: no audio and 1 day of transcripts (0 if their
   API takes it); no audio and 30 days (to review calls in their
   dashboard); their defaults (audio kept, 2 years). **Recommended: no
   audio, the shortest.**
5. **The read-back before an order goes to Number One?** Options: always,
   his spoken yes or a tap (the page enforces it); only for orders over a
   sentence; never. **Recommended: always.**
6. **Who writes the agent's id into the `front_door` entry?** Options:
   `frontdoor.py push --apply` prints the id and Number One writes it
   through `no1.py api` (your login, logged as `no1_log`) on your tick;
   or the script writes it itself from the live checkout. **Recommended:
   printed, and Number One writes it** (no engineer writes a `settings`
   entry, and no chore is yours).
7. **The two `api.elevenlabs.io` CSP lines**, if the call needs them?
   Options: add them; add only the LiveKit pair and live without the
   WebSocket fallback. **Recommended: try without in slice 2; add only if
   the call fails.**
8. **The call's cap?** Options: 15 minutes and a minute's silence; 30
   and two; none. **Recommended: 15 and one** (a forgotten call costs at
   most 15 minutes of his 75).
9. **Past the 75 included minutes?** Options: stay on Starter and let
   calls stop until the reset; move to Creator ($22/month, 275 minutes)
   if he uses it daily. **Recommended: stay on Starter; decide after a
   month's use** (the bar shows the minutes used).
10. **A phone call with no browser, later?** Options: yes, design (B)
   after MCP slice 3; no. **Recommended: not now; ask again after a month
   of (A).**

## Sources

- ElevenLabs, JavaScript SDK: https://elevenlabs.io/docs/agents-platform/libraries/java-script
- Client tools: https://elevenlabs.io/docs/eleven-agents/customization/tools/client-tools
- Agent authentication (signed URLs, allowlists): https://elevenlabs.io/docs/eleven-agents/customization/authentication
- Conversation token (WebRTC): https://elevenlabs.io/docs/eleven-agents/api-reference/conversations/get-webrtc-token
- Client-to-server events (contextual updates): https://elevenlabs.io/docs/eleven-agents/customization/events/client-to-server-events
- Models: https://elevenlabs.io/docs/eleven-agents/customization/llm ; the calculator: https://elevenlabs.io/docs/eleven-agents/api-reference/llm/calculate
- Custom LLM: https://elevenlabs.io/docs/eleven-agents/customization/llm/custom-llm
- MCP tools: https://elevenlabs.io/docs/eleven-agents/customization/tools/mcp
- Retention, audio saving, ZRM (per agent; Enterprise): https://elevenlabs.io/docs/eleven-agents/customization/privacy/retention , .../audio-saving , .../zrm , https://elevenlabs.io/docs/developers/resources/zero-retention-mode
- Agents pricing: https://elevenlabs.io/pricing/agents
- `@elevenlabs/client` 1.36.0 on npm (read in `~/.cache/lcars-scratch/frontdoor-sdk/`, not vendored yet)
