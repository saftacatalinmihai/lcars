# The reuse catalog

What already exists, so a feature is built from it rather than beside it.
Every /sdlc subagent reads this before it writes code (CLAUDE.md, "Prime
directive: small codebase"; docs/design/sdlc-agents.md). **Update it in
the same commit as any shared piece you add or change.** The architect
proposes an extension here before a new piece is written.

Names are the code's own; search them with fff (`mcp__fff__grep`). A
line's "use instead of" is the copy it replaces: reach for the left
column before writing the right.

## The C: the headers

A unity build (ARCHITECTURE.md): `lcars.c` includes them, `lcars_http.h`
includes the route modules from inside its implementation block. Most
functions are `static` in their header; "public" here means what another
header calls.

### Foundations (both programs)

| header | what it is | call this | use instead of |
|---|---|---|---|
| `lcars_arena.h` | the request's 1 MB on-stack arena, and the asserts | `arena_alloc`, `arena_realloc`, `arena_mark`/`arena_restore`, `arena_reset`, `arena_valid` | `malloc` in a request; a fixed buffer guessed big enough |
| `lcars_base.h` | the monotonic clock | `GetTimeSeconds` | `clock_gettime` by hand |
| `lcars_json.h` | a string-aware scanner: spans into the buffer, no tree | `json_member`, `json_array_next`, `json_object_next`, `json_span_string`/`_long`/`_double`, `json_unescape`, `json_escape_byte`, `json_skip_ws` | `strstr` on a body; a parser |
| `lcars_sha256.h` | SHA-256 (FIPS 180-4) | `Sha256Init`/`Update`/`Final`, `Sha256Hex` | a crypto library |
| `lcars_curl_ca.h` | where a static libcurl finds the CA bundle | `LcarsCurlCA` | a path per distro |
| `lcars_config.h` | the version, `lcars.env`, `lcars init` | `LcarsDataDir`, `LoadEnvFile`, `RunInit` | `getenv` with a default of your own for a data path |
| `lcars_db.h` | the schema, made and migrated at start | `InitDB`, `LcarsDBPath` | a migration: there are none for features, their data is entries |

### The server's spine: `lcars_http.h`

Sockets, auth, the router and the `/entries` routes. What a route module
calls:

| for | call this | use instead of |
|---|---|---|
| a JSON answer | `SendJSON`, `SendJSONBuf` (a `JSONBuf` built up), `SendJSONError(fd, status, fmt, ...)` | `snprintf` of a whole response; a hand-written status line |
| another answer | `SendHTTPResponse`, `SendHTTPResponseEx`, `HTTPConnectionHeader` | the header lines typed again |
| a streamed answer | `HTTPStreamBegin`/`HTTPStreamWrite`/`HTTPStreamEnd` | chunked encoding by hand |
| the body | `ReadHTTPRequestBody`, `json_body_member`, `json_get_string`, `json_get_string_arena`, `json_get_int`, `json_escape_buf` | reading Content-Length yourself |
| a header | `CopyHeaderValue` | a `strcasestr` over the request |
| the database | `OpenHTTPDB` (the connection's handle, a 500 said) | `sqlite3_open` in a handler |
| a Secret row | `ConnHidesClassified`, and lcars_vault.h's checks | a classification test of your own |
| a guarded or patch-kind write | `PatchKindAllowed`, `IsPatchKind`, `QueryCutRefuse` | a kind check typed again |
| writing an entry | `HandlePostEntry`, `HandleUpdateEntry`, `HandleAppendEntry` (the routes) | an `INSERT` of your own |

### Rules the server holds

| header | what it is | call this | use instead of |
|---|---|---|---|
| `lcars_logins.h` | the limited logins: read all, write their own kinds | `LimitedAllowed`, `LimitedOwnsKind`, `LimitedRefuse` | an `if (user == ...)` in a handler |
| `lcars_kinds.h` | kinds by role (docs/design/kinds.md) | `KindFor(db, role, ...)`, `KindRoleNamed`, `KindIsAppOwn` | a kind's name typed as a literal |
| `lcars_tags.h` | an entry's tags, `kind, tag, tag` | `JsonKindField` and its normalising | splitting the kind field by hand |
| `lcars_vault.h` | Secret entries' server half | `ClassifiedEnvelopeValid`, `ClassifiedLevelKnown`, `ClassifiedCheckpoint`, `VaultTokenCheck` | touching a sealed row's fields |
| `lcars_frontdoor.h` | the front door's login rule (`X-LCARS-Via`) | `FrontDoorAllowed`, `FrontDoorRefuse` | another door's own allowlist |
| `lcars_metrics.h` | `/metrics`, and the request counters | `MetricsCountRequest`, `MetricsCountRefusal`, `MetricsCountAuthFailure` | a log line counted by grep |

### The route modules

Each owns its routes; reuse is through the spine above. One that runs a
child process has its own runner (`EngineerExec`/`ScriptExec`,
`PublishRun`, `TitlerRun`, `HandleChat`'s `claude -p`): **a fifth is the
rule of three's moment** - extend the nearest one (fixed argv, no shell,
close-on-exec, a timeout, the exit status mapped) rather than write it
again.

| header | routes and job |
|---|---|
| `lcars_caldav.h` | CalDAV task lists over the entries (`HandleCalDAVRequest`, `HandleEntryCalDAV`) |
| `lcars_chat.h` | `/chat`, `/quick` (`claude -p`, streamed); `ChatAttachmentsParse`, `ChatAttachmentLines` |
| `lcars_embed.h` | `/embeddings`, the indexer (`StartEmbedIndexer`) |
| `lcars_engineer.h` | `/engineer/...`, all through `scripts/engineer.py` (`EngineerExec`) |
| `lcars_events.h` | `/events`, the change feed (SSE) |
| `lcars_features.h` | `/features`, what this server can do (`FeatureAppend`) |
| `lcars_frontdoor.h` | `/front-door/...`, the voice agent's token and calls |
| `lcars_media.h` | `/media/...`, uploads, tapes, reports (`MediaSendOpenFile`, `MediaSendMemory`, `MediaIsReportPath`) |
| `lcars_publish.h` | `/publish/...`, scripts/publish.py with fixed argv |
| `lcars_say.h` | `/say`, `/transcribe` (ElevenLabs, Deepgram) |
| `lcars_theme.h` | `/theme` |
| `lcars_titler.h` | the yeoman's titles, `/titler/<id>` |
| `lcars_ui_files.h` | `/ui/...`, the pages, gzipped and cached, or embedded |

### lcars-cli's

| header | what it is | call this |
|---|---|---|
| `lcars_cli.h` | the client of the API | `CliCreateEntry`, `CliUpdateEntry`, `CliAppendEntry`, `CliListEntries`, `CliGetEntry`, `CliRoleKind`, `CliPrintEntries`, `CliNormalizeTimestamp`, `CliFail` |
| `lcars_logseq.h` | the Logseq bridge | `LogseqQuery`, `LogseqAppendBlock`, `LogseqFindJournal`, `LogseqDayFromISO` |
| `lcars_strava.h` | the Strava pull | `StravaPull`, `StravaEnsureFresh`, `StravaEntryContent` |

## The page: `lcars-ui/index.html`'s families

docs/design/code-rules.md holds these, each with its census in
`lcars-ui/test/code_rules.py` (`--list` prints every site). A census only
goes down: a change that lowers one lowers its pin in the same commit.

| family | call this | use instead of | census |
|---|---|---|---|
| the frame | `frame(title, body, {wide, cls, onkey, note, footer, close, back})`, then `openOv` | an `openDialog(` with its heading, footer and Close typed again | [frames] |
| the journal's revision | `journalSig()` (append a part of your own: `journalSig() + ":" + gen`) | `st.all.length` and `st.bodyGen` joined into a key | [revision] |
| the guarded change | `patch(id, fields, again)` beside `refetchInto(row)` | `if_modified:` typed into a body, the 412 handled by hand | [guarded] |
| a failed write | Retry where the result was, or the outbox (`obServe`, `obEdit`, `obMerge`) | an error's `.message` toasted alone | [failwords] |
| the doors | a line in `VCMDS` calling the button's own function; `KEYS`, `paletteRows`, `MORE_TILES` | a door with no spoken order (tests.js [doors]) | `DOORS_MISSING` (empty) |

The basics every view uses:

| for | call this | use instead of |
|---|---|---|
| a request | `api(path, opts)` (the outbox, the mirror, offline), `apiNet` (the network only) | `fetch` |
| markup from text | `esc` | string concatenation unescaped |
| a message | `toast(msg, bad, action)`, `undoToast` | an alert, a banner of your own |
| asking first | `lcarsConfirm(opts)`, `confirmDiscard` | `confirm()` |
| a kind | `kindOf(role)` | a kind's name as a literal |
| a picker | `openPicker`, `openKindPicker` | a list dialog of your own |
| a date and time control (an entry's written, start, end) | the picker family (ADR 0007): a `PICKERS` row `{col, home, blank, from, stop, end}` and its home in `PICK_HOMES` (`get`, `set`, `id`, `moved`); `pickerHTML`/`mountPicker`, `applyPicker(k, d, src)`, `shiftMinutes`, `shiftDays`, `pickClock`, `fineTo`, `syncPickers(home)`. Homes: `form` (Details), `sheet` (the time sheet, `openTimes`) | a copy of the markup and handlers (`tplPkHTML`'s is the one left, TODO.md); `$("#e_start_date")` written by hand |
| a span in words | `spanWords(s, e, ref)` ("09:10–10:00", a day only where it is not its reference's): the reader's header, Details' summary | a span formatted again |
| a date phrase | `dateGrammar` (test/dategrammar.js holds its table) | a regex for "tomorrow" |
| a feature the server lacks | `featureOff`, `featNote` | a 404 read as "off" |
| a late focus | guard it with `fieldFocused()` | `.focus()` that steals the keyboard |
| the console's own Back (a step it pushed, once in flight, pressed until it lands) | `backStep()` (paintBack shows the column's button) | `history.back()` typed again |
| a spoken order | `VCMDS`, matched by `vMatch` (the longest phrase wins) | a recogniser of your own |
| text copied out of a chat | `chatCopy(text, els)` (the toast; refused, `els` selected), `chatPlain(md)` (markdown as it reads), `chatFlash(el, ms)` | `navigator.clipboard` by hand; a markdown stripper of your own |
| the last message of the chat on screen, for a spoken order | `chatLastDo(is, fn, none)` | a walk of the log |
| a question waiting on an engineer | `engCard` (the poll's `ask` as a card, else their screen's chips), `engAnswer(k)` (a tap, "answer {*}" and "send the answer" one door: by `data-k` or a choice's words; an `ask`'s to `engAskPress`, `engAskSend` the POST) | a card or a voice order of your own for a prompt |

## The deck: `lcars-ui/deck.html`

| for | call this |
|---|---|
| the API | `deckApi` |
| a room built and taken down | `buildRoom`, `dropCell`, `unloadDeck` (test/deckmem.py holds them) |
| a spoken order | `DVCMDS` (deckboot.js checks every key and pill has one) |
| the architect's patches | `lcarsDeckPatch` |

## The scripts

| module | what it is | use instead of |
|---|---|---|
| `scripts/journal_api.py` | the API as the captain's login: `api(method, path, body)`, `journal_login`, `env_file_value` | `urllib` and `~/.env` read by hand |
| `scripts/crew_tool.py` | the crew's way to the journal | lcars-cli parsed |
| `scripts/lcars_roles.py` | kinds by role, for Python: `load`, `from_answer`, `from_mapping` | a kind's name as a literal |
| `scripts/steward.py` | the one way to fix an entry of the captain's | any other write |
| `scripts/harness_hermes.py`'s API client (no1-hermes-api, ADR 0008; hermes-harness.md, "Slice 6") | Number One's Hermes session through the profile's API server: `api` (the bearer, the key from the profile's `.env` in-process, `Down`), `new_session`, `say` (`/v1/runs`, an `Idempotency-Key`, the model and effort per say, the run kept), `sync` (the mirror from `/messages`' active rows by id, a compaction's copies skipped by `copy_key`), `run_ask` / `answer` (a run's `pending_controls`, one clarify question at a time, as the poll's `ask`; never "always"), `settle_lost` (a crash's `unknown` run resolved so the queue behind it runs) | keys typed into the TUI; state.db or agent.log read for a conversation, a model or a question; the gateway's private RPC (`scripts/hermes_gateway.py`, deleted) |
| engineer.py's `prompt_into(name, text, key=None)` (no1-hermes-api R1) | the one way words reach an agent's session: herdr's `agent prompt` (the leading-dash guard), or `H.say` for Number One in Hermes; "" or why not | `herdr("agent", "prompt", ...)` typed again |
| `scripts/report.py` | publishing a report | a file left on the box |
| `scripts/growth.py` | the growth gate's measure | counting lines by hand |
