# CLAUDE.md — agent quickstart for lcars

LCARS is a Star Trek-style personal journal: one SQLite file, an HTTP API
server written in C11, and the web console (`lcars-ui/index.html`) and the 3D
deck (`lcars-ui/deck.html`) that the server serves, plus `lcars-cli`, a
terminal client of the API. Single user (the journal's owner), on a box of
their own. (The raylib desktop app was removed in 0.175.0; ARCHITECTURE.md,
"Builds", says how to bring it back.)
Code style is in @AGENTS.md; the system map, and the why behind it, in
@ARCHITECTURE.md.

## Build & verify

```sh
make check            # fastest full-warning compile of the server (nothing written)
make lcars            # debug server + ASan
make SANITIZE=0 lcars # same without AddressSanitizer
make lcars-release    # -O3 server
make lcars-cli        # terminal client + Logseq bridge (libcurl only)
make lcars-one        # the server with the CLI in it: lcars-one cli ARGS, or named lcars-cli
make ui-pack          # build/ui.pack: the shipped lcars-ui/ in one blob (scripts/ui-pack.py)
make lcars-embed      # lcars-one with that blob in it: /ui/ with no lcars-ui/ beside it
make lcars-static     # the release binary: lcars-embed, -static, musl - in Alpine/CI only
./lcars --port 8080   # serve ./lcars.db (--http-only is accepted, and ignored)
./lcars init DIR      # a data directory: lcars.env, media/, a journal (lcars --data DIR)
./lcars-cli --help    # CLI usage (a client of the HTTP API, nothing else)
```

- **After every edit, compile.** Warning flags are `-Wall -Wextra -pedantic -Wshadow`
  and the code builds clean — keep it that way. `make check` is the
  quickest full-warning check of the server; `make lcars-cli` for the CLI.
- `resources/` (ignored) holds a box's own large files, the embedder's gguf
  on the VPS. Don't delete it.
- **The C code has no unit tests**; its behaviour is covered by the
  functional tests below, each against a scratch server. CI
  (`.github/workflows/c-cpp.yml`, on `main`) builds the server and the CLI
  and asks a started server `/health`. `static.yml`, on every push to main
  (each deploy, here and in the public repo) and pull request, builds
  `lcars-static` in Alpine for x86_64 and arm64 (arm64 may fail without
  failing the run: the private clone's arm64 runners are metered) and
  runs `scripts/release/check.sh` on it, also in bare Debian and Fedora; `release.yml` does the same on a `v*` tag and
  publishes the tarballs (`scripts/release/package.sh`) - a tag is the
  captain's. `LCARS_CHECK_DYNAMIC=1 scripts/release/check.sh ./lcars-embed`
  runs the checks that need no static link here.
- **The web UI does:** `lcars-ui/test/run.sh` runs, fastest failure first,
  the QuickJS behaviour suite (the page against a DOM shim and a fake API
  over real rows, read-only from `$LCARS_TEST_DB`, default the checkout's `lcars.db`,
  else (a fresh clone) one `test/synth.py OUT.db` writes for the run: a check
  must pass on both; the kinds' mapping is that journal's `kinds` entry, or
  `$LCARS_TEST_KINDS`, a mapping file, and a check must pass on the defaults
  and on a set one: docs/design/kinds.md),
  `test/deckboot.js` (node: the deck's script against stand-ins for three.js
  and the DOM — catches wiring errors, not rendering), `test/keyboard.py`
  (`KB=0` skips it), the screens stage (`test/targets.py` and
  `test/axe.py` on every view and `test/duo.py --gate`, at once, its column walk a process of its own started once `keyboard.py` ends if `test/memroom.sh` finds 1 GB available, else after the rest; `SCREENS=0` skips it) and `test/perf.py`, the frame budget: every interaction
  must hold 60 fps at p99 (≤16.7ms of main-thread time per frame) against a
  4000-row synthetic journal in headless Chromium, and its cold load
  through `/dump` with 111 reports within 1.3x of none (`PERF=0` skips it while
  iterating; run it in full before committing a page change;
  `perf.py --profile <scenario>` names the heavy functions; a scenario
  over budget is rerun and compared with main's page, and passes if main is
  as slow - see "judging" in perf.py; one this change cannot reach, by
  `test/changed.py`, is not rerun, and main's numbers measured on this box
  are reused - the output says which, `--fresh` measures again). It also fails if
  `CHANGELOG.md`'s top and `APP_VERSION` disagree, or a fragment in
  `changelog.d/` is malformed (`test/version.py`: a numbered top equal to
  it, fragments beside it, or a retired placeholder on top with `APP_VERSION` left
  at the number below), or the user manual no longer matches the page
  (`site/manual/test/manual.py`, docs/design/manual.md: its landing build
  stale, or an order, a key or a `**label**{ui}` it names gone). The slow stages run in
  parallel (~18s with `PERF=0`, ~50s in full on the laptop); `KB_JOBS=1`
  and `perf.py --jobs 1` run one at a time.
- **`run.sh --changed`** runs only what this branch's change needs, from
  its diff against main (worktree included; `python3 test/changed.py` says
  what it would pick, and why): parse, structure and the version check
  always; `deck.html` the deck; `index.html` the audit, behaviour,
  keyboard and screens, and perf only for the scenarios whose sections moved (the map
  is in `test/changed.py`; a hunk that only bumps `APP_VERSION` does not
  count); docs, `scripts/` or C alone, none of the slow stages. It names
  the Chromium checks outside `run.sh` the touched sections call for.
  Use it while iterating. On the VPS (4 cores since 2026-10-14) the full
  run is ~2-3 minutes (perf ~1.5 of them, ~5 when three scenarios are
  compared with main) and `PERF=0` ~40s, inside one tool call's 10
  minutes (docs/ops/engineer-time.md). **The full `run.sh` is still
  required** once before you report a page change done (with perf if a
  measured view's code moved, which `--changed` tells you), whenever a
  change touches shared code (`helpers`, `state`, `load`, the markup, the
  phone CSS: `--changed` then runs everything anyway), and it is what a
  deploy runs.
- **Heavy commands go through the job line** (docs/design/job-queue.md):
  the cores take one heavy run at a time. Heavy: `run.sh` (full or
  `PERF=0`; `--changed` too when it picks the behaviour, keyboard, screens or perf
  stages), `perf.py`, `buttons.py`, `qa_chat.py`, `keyboard.py`,
  `dates.sh`, `architect.py`, `deckvoice.py`, `deckchart.py`, `editor.py`, `classified.py`,
  `deckshots.py`, `deckmem.py`, `deckduo.py`, `duo.py`, `shots.py`, `site/manual/pictures.sh`,
  `scripts/deck-models/build.sh`, and `make
  lcars-release|lcars-one|lcars-embed|lcars-static`. Light, run bare: `make
  check`, `make lcars`, `make lcars-cli`, a `--changed` run of no slow
  stage, one functional test under ~30s, every `scripts/test_*.py`. A
  seated engineer runs a heavy one as `scripts/engineer.py job <name>
  [--label T] -- <command>` (a `PreToolUse` hook refuses it bare): inline
  when nobody waits (its run detached: it outlives your turn and session,
  and a result you did not see is typed to you); "queued" means end the turn at once and edit nothing,
  and the result comes back as a `[job]` message at the head of the seat's
  line. `engineer.py jobs` shows the line, `job-cancel <name>` takes it back.
- **The suite on the captain's data**: `scripts/engineer.py live-suite
  <name> [--changed]` is a job that runs `run.sh` (PERF=0) in your worktree
  on a snapshot of the live journal, deleted when it ends
  (docs/design/live-copy-suite.md); the deploy's suite reads one too, never
  the live file. Run it once before asking for a deploy of a page change
  that reads entries.
- **One heavy run at a time, and never copies of one in parallel**: no
  `xargs -P`, no `&` fan-out, no copy of the tree per case. The VPS has 4
  cores, 8 GB and 1 GB of swap; on 2026-10-30 four `dates.sh` suites at
  once took it down (a kernel NULL-pointer panic 7 minutes in, 91 minutes
  off until the captain restarted it) - it crashed, it did not just slow.
  A run too slow for the job's limit gets a longer one (`job --timeout MIN`),
  fewer cases, or is left to the nightly QA run.
- Functional tests outside `run.sh`, each against a scratch server built
  from the `lcars-release` compile line to a temp path (never `./lcars`), an
  empty database and temp directories. Run the one matching what you touched:
  - `test/dates.sh` (6-15 min, no server): the behaviour suite as of the
    days a "today" check breaks (`LCARS_TEST_NOW`, test/gen.py) - after
    touching dates, the calendar, the rail or the day bars.
  - `test/recording.py` (~40s): `lcars_media.h`, the tape code in the page —
    fragmented MP4s, WebM, cuts, streamed tapes, `GET /media/` and its cache,
    audio and video dictation in Chromium through to playback.
    `test/e2e.py` is its browser-only half (stubbed API) for voice typing.
  - `test/demo_static.py` (~1 min, no server): the public demo -
    `demo/static.py` builds the folder (and its audit for anything of
    ours), http.server serves it under `/lcars-demo/`, and Chromium boots
    the console in demo mode, edits, reloads, resets and loads the deck,
    with every request off the folder refused and counted. After touching
    `demo/static.js`, `static.py`, `fixture.py`, or the pages' `DEMO` paths.
  - `site/landing/` (the hosted waitlist's page and Worker, its README;
    the user manual's built page at `public/manual/`, from `site/manual/`):
    `node --test site/landing/test/` (~1s, the signup route's contract)
    and `python3 site/landing/test/page.py` (~15s, the page in Chromium
    at 393x852 and 1280x800 against `preview.mjs`), `test/deploy.py`
    (~2s, `deploy.sh --dry-run`'s staged copy: the share card's absolute
    URLs). Deploying it, D1 and DNS are the captain's.
  - `test/reports.py` (~40s): hosted reports - `scripts/report.py`
    publish/list on a scratch media root, `GET /reports`, and the headers
    `/media/reports/` is served with (the CSP sandbox, nosniff, from the
    NAS and the cache), the refusals, and in Chromium that an HTML
    report's script cannot read the origin's localStorage.
  - `test/offline.py` (~30s): the outbox, `api()`, the mirror or `sw.js` —
    Chromium with the network cut.
  - `test/buttons.py` (~6 min): dialogs, the header, the phone layout or
    the page routing — every view opens from its button, gets its url and
    closes by Close, Escape and Back, every button is pressed at desktop and
    phone size, and a phone page is never wider than the screen.
  - `test/update.py` (~40s): the app's own update - `sw.js`'s
    "refresh", the check (one ranged GET of index.html, 206) and Update:
    the new shell in the worker's cache, one reload, nothing offline.
  - `test/deckopen.py` (~1 min): `sw.js`'s navigations - one click on the
    Deck pill under a fresh worker, and after its refresh, is deck.html
    (never the console at its url); a deep route offline still the console.
  - `test/back.py` (~40s): the chats, the page routing or `writeState` —
    Back from a chat thread is the list, from the list out of the chats,
    at a phone's size, a cold deep link included.
  - `test/deckvoice.py` (~2 min, no server): the deck's spoken orders
    (`DVCMDS` in deck.html, `lcarsDeckVoice` in index.html) - deck.html?demo
    in headless Chromium with a stand-in recogniser in every frame: Y opens
    the console's microphone for the deck, and each order said is checked
    against the deck's state (the room and deck, the hand, the pins, the
    sheets, the settings, a refusal's hint). `deckboot.js` (in run.sh)
    checks every deck key and touch pill has an order.
  - `test/deckchart.py` (~7 min, no server; a heavy job): stepping into
    the star chart from the deck (star-chart-3d.md, slice 5) - deck.html?demo
    in headless Chromium at a desk and a phone (touch, Engage): the demo
    charted by stars3.js in stellar cartography, the platform's hint and
    Step in pill, in by Enter, the pill and the voice, the chart alone in a
    handful of draw calls on the deck's renderer, a star picked by a click
    or a tap (title and kind, eight lines), Fly, the stick and a drag, the
    same star again opening its entry, out by a click on nothing, the
    Platform pill, the voice and leaving the room, every geometry given
    back. `--shots DIR` keeps the pictures. After touching the chart's
    room code or `starView3`.
  - `test/architect.py` (~10 min; `--no-server` ~5, `--round-trip` ~5):
    the architect (docs/design/architect.md) - deck.html?demo in headless
    Chromium, a patch handed to `lcarsDeckPatch` lifting a Ten Forward
    model: +1 draw call, kept in localStorage, replayed after a reload,
    revised, off, skipped after a hang, `?nopatch`, the sheet (I),
    `lcarsDeckSees` and `lcarsDeckShot` (`--out DIR` keeps the before and
    after pictures). Then the round trip on a scratch server with claude
    stood in for, streaming a fenced patch: the console's `arch` thread in
    the deck's frame, the context and the picture sent, the patch applied
    before the answer ends, the `deck_patch` entry written by the page,
    replayed from it on a reload, the sheet's switch kept by a guarded
    PATCH, a failing patch's automatic second turn. deckboot.js holds the
    undo and the reference (the design's section 9 and crew/architect.md).
  - `test/editor.py` (~2 min): the entry editor in Chromium at 390px and
    1280px - the phone's bar and its ⋯ sheet, nothing `hidden` shown, and
    (docs/design/editor.md) every door out of an edited entry saving
    as it leaves, a failed save on its row, the save chip; Details, the
    kind chip and the title's face; a new entry focused, never empty,
    autosaved; a tap on the reader's text; Escape letting go first.
  - `test/datechip.py` (~30s, no server): the date chip
    (docs/design/date-grammar.md) in headless Chromium at 390 (touch) and
    1280 against perf.py's fake API with `/caldav` kept - the underline
    measured on the words the field draws (the heading, scrolled, the
    capture line), a tap leaving the focus in the field, real Backspace and
    Escape after the phrase, a save and a Capture through to DUE, and the
    44px hit area; `--shots DIR` keeps the pictures. `dateGrammar`'s table
    is `test/dategrammar.js`, run in the behaviour suite. After touching the
    grammar, the chip or the heading's and capture box's fields.
  - `test/chat_media.py` (~40s): a chat's files - `POST /chat/media`
    (the store, the answer, the cap, the 403s, an unmounted root),
    `attachments` on `/chat`, `/ask` and `/engineer/<name>/say` (the path
    check, the lines in the message, the Read rule) with claude and
    engineer.py stood in for; and the server's sockets all close-on-exec
    (`/proc/<pid>/fdinfo`), the stand-ins started holding none.
  - `test/deckmem.py` (~10 min, no server; a heavy job): the deck's
    memory on a walk at an iPhone's 393x852 at 3x (graphics low by
    default, `--gfx high`) - deck 8's wings, the lift to decks 12 and 3,
    back to the concourse, three times; WebGL's textures, buffers and
    renderbuffers counted at the context, the heap, the live three.js
    objects (CDP). `--check` fails if a room taken down is still
    referenced (live objects over the boot's), anything grows from loop
    to loop, or a lost context does not come back. After touching what
    builds or takes down a room or deck (`buildRoom`, `dropCell`,
    `unloadDeck`), or anything that keeps a record of a placement.
  - `test/deckduo.py` (~6 min, no server; a heavy job): the deck on the
    iPhone Duo (docs/design/iphone-duo.md 10) - deck.html?demo in headless
    Chromium with a finger and the console in its frame on perf.py's fake
    API, the safe areas by CDP (an iPhone's, assumed), resized live through
    the five Duo sizes and the iPhone's two: on the start card, the HUD
    (walking, holding a pad, the map, the night watch) and every sheet,
    each control 44px each way, whole on the screen or scrolled to, clear
    of the safe areas, its words 11px and 4.5:1 or more; the HUD's pieces
    apart and the crosshair clear; a sheet inside the safe area, its body
    120px or scrolling, its header one row at 420 tall or less. `--turn`: 669 <-> 951 and 382 -> 669 with the PADD,
    the talk sheet and the map up, the canvas, its buffer, the camera and
    the console's frame following. `--mouse --shots DIR` the desk's
    pictures (the 3D view hidden) for a pixel compare. After touching the
    deck's HUD, its sheets or a touch rule.
  - `test/turn.py` (~20s, no server): the course map's turning
    (`crsTurnable`) in headless Chromium against perf.py's fake API - a
    faked compass turns it, every marker upright on its spot, the needle,
    a fit on a turned map, a drag, a pinch that does not turn, a two-finger
    turn about the fingers' middle, a long press's stop, shift and the
    wheel, an upright popup, a stop dragged. After touching "plot a course".
  - `test/planner.py` (~30s, no server): the planner's writes
    (docs/design/planner.md 5) in headless Chromium at 390 (touch) and
    1280 against perf.py's fake API kept as written - the sheet (a
    bottom sheet, a desk's panel), End, a Length chip and Start written
    GET first with Undo, a refused write red-edged with Retry, a tap on
    empty time named in place, + Plan, Delete and Undo, Escape; `--shots
    DIR` keeps the pictures, `--page FILE` another index.html (main's,
    for the before). After touching "the planner".
  - `test/tplsheet.py` (~20s, no server): a template's inputs
    (variables.md 7) at 390 (touch) and 1280 against perf.py's fake API -
    the picker's row opening the sheet, one 16px field per input in order,
    the number's decimal keyboard, a wrong input red-edged with Fill held,
    Escape making nothing, Fill's draft unsaved; `--shots DIR` keeps the
    pictures. After touching the templates block.
  - `test/review_ui.py` (~20s, no server): the weekly review in the
    reader at a phone and a desk against perf.py's fake API - the voice
    opening the newest, Previous and Next, a failed run passed over, the
    ends, another kind; `--shots DIR` keeps the pictures. After touching
    "the weekly review".
  - `test/instr_ui.py` (~50s, no server): a crew member's standing
    instructions (docs/design/crew-instructions.md) at a phone and a desk
    against perf.py's fake API with its writes kept - "tell the counselor
    to ...", new and appended, said twice, a 412, a refused write and
    Retry, typed to the computer, the card, Edit on an entry and on none,
    "show the counselor's instructions"; `--shots DIR` keeps the pictures.
    After touching "standing instructions".
  - `test/helpopen.py` (~20s, no server): the keyboard help (?) opened
    as a person opens it - a phone upright and on its side, a desk: the
    `? shortcuts` button, the ? key, the palette's row - in headless
    Chromium against perf.py's fake API; the box empty, the rows drawn
    under their headings, the route. After touching `openHelp` or a door to it.
  - `test/duo.py` (~100s, no server; run it as a job): the console at the
    iPhone Duo's sizes (docs/design/iphone-duo.md, perf.py's `DUO_*`) with a
    finger - targets.py's probe, every control reachable, sheets inside the
    screen or scrolling, the editor's field with a keyboard up, axe; `--turn`
    the open phone turned 669 -> 951 -> 669 with the editor, the drawer, the
    ⋯ sheet and the switch up; `--shots DIR`. `--gate` (~7.5 min) is
    ui-rules.md's "Fits 368" at 594x368, 382x580 and 385x571 (four list
    rows at 368 too), in run.sh's screens stage since slice B; 951x585 and
    `--turn` join it with slice C. `--column` (~3.5 min, in `--gate` too):
    the outer display upright (a 466x580 window showing 382, Safari's
    widened page stood in for; iphone-duo.md 12) - Back in the system's
    column, the console left of it, its box,
    its tap and the browser's Back landing alike, under the scrims, none
    with no step below or at any other size, "back" said. `shots.py --duo` frames the
    main views at the five sizes. After touching the phone's frame, a
    sheet's height, a width query or the page routing.
  - `test/targets.py` (~35s, no server; in run.sh since
    slice G, its screens stage, beside axe.py): the phone's tap targets
    (docs/design/ui-rules.md, "Targets") in headless Chromium at an
    iPhone's size with touch, against perf.py's fake API - every control
    on every view (the list, the reader, the editor, the ⋯ sheet, the
    filters drawer, the month, a new entry, Tasks, Statistics, the
    chats, the help, the palette, Reports, the graph) hit over 44px each
    way (its `::before` hit area, a checkbox's label counted), none cut
    short by a neighbour's, a few allowed less by name (`SHORT`, each
    with why); the header's pills 44px tall; the rendered rules and
    320px reflow on the same views. Run it bare after touching a
    control's size or a hit area.
  - `test/axe.py` (~30s, no server; in run.sh's screens stage too):
    axe-core (`vendor/axe-core`, WCAG
    2.2 A and AA, and its label-in-name rule) on the phone's six screens
    and the desk's views in headless Chromium against perf.py's fake API
    (ui-rules.md, "axe finds nothing"): every violation fails but
    `AXE_LEFT`'s, each with why, and one of those no longer seen. After
    touching the markup, a label, a role or an ARIA attribute.
  - `test/imgcsp.py` (~20s, no server): the page's `img-src` (the csp
    block's `CSP_IMG`) in headless Chromium against perf.py's fake API,
    every outside host stood in for by a picture: the course map's bases,
    its trails, cycling and radar overlays, the server's media, data: and
    blob:, drawn with no violation; a picture an entry links from another
    host refused and shown as its link. After touching the csp block or a
    new source of pictures (`test/check.py` holds the list to the page).
  - `test/acplace.py` (~20s, no server): where the editor's autocomplete
    popup lands (`wikiPlace`, `wikiFit`, `wikiCaretXY`) in headless
    Chromium against perf.py's fake API, measured against the browser's
    own caret (`caretPositionFromPoint` into the textarea): a desk and a
    phone, a deep line, the list narrowing, a wrapped line, focus mode,
    the field and the editor scrolled; then WebKit at a phone's size
    (`LCARS_WEBKIT=<launcher>` where Playwright's build lacks libraries;
    one that cannot start is skipped). After touching the popup.
  - `test/mcp.py` (~40s with the build; light): the MCP sidecar
    (`scripts/mcp/`, docs/design/mcp-server.md) on loopback in front of a
    scratch server with the `mcp` login, a stand-in CIMD host - the
    strict port (`LCARS_STRICT_PORT`: 401 there for `/media`, `/ui/`,
    `/metrics`, the main port's loopback rule unchanged, a bad value), the
    metadata and the 401, `/authorize`'s refusals (no S256, a wrong
    resource or redirect, a host off the allowlist), DCR's allowlist and
    cap, PKCE, a code reused and a refresh token replayed killing their
    family, `/revoke`, the lockout and `admin.py`, the five read tools and
    their caps, a Secret row in none of them, an `mcp_client` marked done
    cutting its app off, the `mcp_log` lines, the sidecar's memory. It
    needs the SDK: `$LCARS_MCP_PYTHON`, `/opt/lcars-mcp/venv`, or a scratch
    venv at `~/.cache/lcars-scratch/mcp/venv` from
    `scripts/mcp/requirements.lock` (`--require-hashes`); with none, SKIP.
  - `test/quick.py` (~30s): `POST /quick` (`HandleQuick` in
    `lcars_chat.h`, voice-quick-answer.md 4), claude stood in for - the
    argv (haiku, `--tools ""`, `--system-prompt`, no `--resume`), stdin's
    `<context>` and `<question>` (a tag in either defused), the PASS
    mapping, the caps' 400s, one at a time (429), the 8 s timeout (504,
    the child killed), a closed connection killing it, a failed run's
    502, the limited logins' 403, and a log line with no word of the
    question.
  - `test/titler.py` (~1 min): the yeoman's title on write
    (`lcars_titler.h`, docs/design/titler.md), claude stood in for - a
    proposal within seconds of an untitled entry's 25th word, its line, the
    argv, one run per entry, a reply cleaned, `POST /titler/<id>` and its
    refusals, the suggestion taken away when its entry is raised to Secret,
    no word of an entry in the log.
  - `test/publish.py` (~20s): `lcars_publish.h`, `POST /publish/<id>`
    and `POST /publish/card` with publish.py stood in for
    (`LCARS_PUBLISH_SCRIPT`) - the owner from the pages only (the
    limited logins and a missing `X-LCARS-Client` 403), the argv and the
    environment (no engineer key), the refusals before a run, the exit
    status, one at a time (429), the timeout (504, the child killed), the
    log. `python3 scripts/test_publish.py` (~2s) is publish.py itself:
    Mastodon and Bluesky on recordings, dry run, once per text, the cap,
    the card's public-hosts rule, no secret in any output.
  - `test/caldav.py` (~40s): `lcars_caldav.h`, with raw WebDAV.
  - `test/api.py` (~30s): the timestamps `POST /entries` and
    `PUT`/`PATCH /entries/<id>` take (`NormalizeStoredTimestamp` in
    `lcars_http.h`) - ISO 8601 with Z or an offset converted to UTC across
    midnight, a month, a year and a leap day; a malformed one a 400; a
    `report` entry cut to its first line in `/dump` and `report_body=0`,
    whole by id. And
    `InitDB` (`lcars_db.h`) planting no seed: a new journal, or one
    emptied by hand, stays empty.
  - `test/tags.py` (~40s): tags on entries (`lcars_tags.h`,
    docs/design/tags.md) - the column added to an older journal, the kind
    field rule (`kind, tag, tag`) and `tags` on POST and PATCH (the
    normalising, the caps' 400s, the replace), `?tag=` (repeated, with
    `kind=`, `_` and `%` literal), `GET /tags`, the login gates reading
    the kind as the handlers do (a comma carries no kind past them), and
    `lcars-cli` (`-k 'k, a, b'`, `--tags`, `list --tag`, `tags`).
  - `test/config.py` (~30s): `lcars_config.h` - the version (`lcars
    version`, the start log), `lcars.env` found by `--data`,
    `$LCARS_DATA_DIR` or the working directory, its format, the real
    environment winning, `LCARS_PORT`, the start log's `Config:` line, `GET /zone` (`LCARS_TZ`, the deck's night watch);
    `lcars init` (what it makes, a server started on it, a second run
    changing no byte, the refusals).
  - `test/onebin.py` (~60s): `make lcars-one` - serving from `--data`
    (the start log, `D/bin/lcars-cli` made and found by the chat's
    claude, the working directory untouched), `lcars-one cli`, the
    `lcars-cli` symlink and one of the user's own answering exactly as the
    separate `lcars-cli` does, the link kept, replaced or left alone, init
    and version through it; `lcars-release` refusing `cli`.
  - `test/classified.py` (~1 min; `CHROMIUM=0` the server only): Secret
    entries (docs/design/confidential-entries.md, `lcars_vault.h`, the
    page's "classified" block) - `lcars_sha256.h` against the NIST
    vectors; `GET/PUT /vault` and its token guard; a Secret row's
    envelope-only writes, the limited logins' placeholders (and the owner's
    login with `X-LCARS-Via: front-door`, as the MCP login), append, title
    and uploads refused; a raise (the plaintext in no byte of lcars.db or
    its WAL, the vector and the CalDAV row gone) and a lowering; the
    embedder with a stand-in service. Then the page in Chromium
    (`classified_ui.py`): the password set, a Secret entry written,
    raised, locked, unlocked, searched, offline, declassified, and every
    request, localStorage and IndexedDB scanned for the password and the
    entry's words; then at localhost with CDP's virtual authenticator
    (hasPrf) the page's CSP, a passkey registered, unlocking, removed, one
    without PRF refused, the recovery code's round trip and a one-wrap
    vault. After touching any of those, or a reader of entries.
  - `test/embed.py` (~15s): the embedder's too-large guard
    (`EmbedOne` in `lcars_embed.h`) against a stand-in service that
    refuses over 512 tokens in llama-server's words - a batch refused and
    asked one at a time, a dense entry cut in the refusal's proportion, one
    refused at any length cut twice then stored with no vector and logged
    once, a batch of one never sent whole twice.
  - `test/dedupe.py` (~15s): the keyless twin guard on `POST /entries`
    (`HandlePostEntryDeduped` in `lcars_http.h`) - twins in 2s one row
    and `X-LCARS-Deduped: 1`, another body, after the window, a keyed
    create, two logins, twins at once.
  - `test/strava.py` (~15s): `lcars_strava.h`, `lcars-cli strava`, against
    a stand-in Strava (`LCARS_STRAVA_API`) and a temp HOME: the grant, a
    refresh with rotation, two pages, a re-pull, a 429.
  - `test/say.py` (~40s): `POST /say`'s engines in `lcars_say.h`, against
    a stand-in ElevenLabs and Deepgram (`LCARS_ELEVENLABS_URL`,
    `LCARS_DEEPGRAM_URL`): ElevenLabs' request, Deepgram standing in for
    it (a 5xx, no connection, a slow first byte; each seat's Aura voice,
    the format kept, `X-LCARS-Say`, the log line), a quota and a 429
    remembered, a bad voice still a 502, both failing, no Deepgram key,
    `LCARS_TTS=deepgram`. No real credits spent.
  - `test/transcribe.py` (~40s): `POST /transcribe` in `lcars_say.h`,
    against a stand-in Deepgram (`LCARS_DEEPGRAM_URL`): what is sent, the
    answer's contract, the refusals, Deepgram failing, no key.
  - `test/ptt.py` (~30s, no server): the chats' push-to-talk block and
    its conversation mode, cut from `index.html` into a bare page in
    Chromium with a fake microphone and a stand-in Deepgram; `--real`
    opens the real socket with `DEEPGRAM_API_KEY` from `.env` (never printed).
  - `test/speech.py` (~10s, no server): the chats' speech queue block,
    cut from `index.html` into a bare page in Chromium with a stand-in
    `/say` - sentences cut, played in order back to back with one fetch
    ahead, a stop ending the whole run, the fallback to speechSynthesis,
    a run reopened for an engineer's next message.
  - `test/kinds.py` (~40s): `lcars_kinds.h`, kinds by role
    (docs/design/kinds.md) - `GET /kinds/roles` on a new, empty journal
    (no seed row), `PUT` (a role and its name, a list role, null back to
    the default, the `settings` entry it writes), its refusals (not a
    slug, the app's own kinds, the wrong shape, one bad role of several:
    nothing written), the entry edited by hand (a role unknown kept, a
    bad value's `error`, not JSON: a 409), the lowest id winning, and the
    logins (read, never write); then the server following the roles:
    CalDAV's task kind (`$LCARS_TASK_KIND` still winning), the logins'
    `<task>_<owner>`, the steward and the `imported` role, the computer's
    prompts (a stand-in claude); and `lcars-cli roles` (list, `--json`,
    set, reset, the refusals, a server older than the route).
  - `test/theme.py` (~40s): `lcars_theme.h`, `GET`/`PUT /theme` - a
    built-in by name, a btop file or omarchy's `colors.toml` as text/plain
    with `?name=` or as JSON, the `settings` entry titled `theme`, the
    refusals (a name, a shape, 64 KB, a control byte), a hand-edited entry
    (409), the lowest id, the logins (read, never write); `lcars-cli
    theme`; and `scripts/omarchy/lcars-theme-set` in a scratch HOME (exit
    0 at once, every failure one line on stderr).
  - `test/features.py` (~40s): `lcars_features.h`, `GET /features` - a
    bare server (every feature off but CalDAV, each naming exactly what
    it lacks), a full one with stand-ins (every feature on, no value, path
    or port in the answer), embeddings with nothing answering; the owner's
    login only (the limited logins 403), and the media root going away.
    `test/features_ui.py` (~40s) is the page's side: in Chromium against
    a bare one, each door's note in its view (`featureOff`, `featNote`),
    Config's Server section, `W` and "what is off", and a limited login
    (403) losing nothing - after touching those or a door they guard.
  - `test/rooms_ui.py` (~40s): the Rooms page (docs/design/rooms.md 6)
    at 393x852 against a scratch server, engineer.py stood in by a script
    writing the rows - the door, a send through to its row, To an
    engineer and waiting for the seat, a failure and Retry, a room made,
    closed and reopened, Back and Escape.
  - `test/routines_ui.py` (~40s, no server): the routines' console
    (docs/design/routines.md 7 and 9) at 390 (touch) and 1280 against
    perf.py's fake API with its writes kept - the view by voice, a row's
    when, next run and last result, Pause and Run now in the frame, a
    refused write red with Retry, the history and Undo on a run's
    reminder; an append to his entry read back by number and title (F);
    New routine's fields and read-back ("no model", the next
    runs), a script's host refused before the save, Approve and save
    writing the hash routines.py checks; a ```routine draft card, Review
    writing nothing, a "needs a script" draft; the judge's read-back with
    the day's spend, and Chats' Routines row with no routine yet (its tap
    New routine). `--shots DIR` keeps the pictures. After touching "routines".
  - `test/questions_ui.py` (~40s): Open questions (`openQuestions`) at a
    phone's size against a scratch server - a task_no1 written by Number
    One's login and a task_crew, the Chats button's count and row, the
    cards, a Later draft across a reload, Answer and close (the real
    PATCH with `if_modified`: the answer at the top, done 1) and Undo.
  - `test/metrics.py` (~40s): `lcars_metrics.h`, `GET /metrics` - the
    readings by the UI's rule, the text format, who may read it; the
    crew's file appended (missing, stale, over its cap, off); the
    server's request metrics (docs/ops/http-metrics.md: a request counted,
    its bucket, `other`, the 401s, a refusal, the cardinality) and the
    dashboard's queries. `python3 scripts/test_metrics_eng.py` (~1s) is the file's writer,
    `scripts/eng_metrics.py`: counters and buckets through the seat's,
    jobs' and deploys' events (docs/ops/seat-metrics.md).
  - `test/code.py` (~40s): the Code view's routes (`EngineerCode` in
    `lcars_engineer.h`, docs/design/code-pairing.md 3) - their fixed argv
    with engineer.py stood in for, every C-side refusal with the script
    never started, the exit statuses, the gate and the limited logins;
    `POST /engineer/number-one/answer` (the body on stdin, one byte over
    the cap a 413 with the script never started, exit 3 a 409); then
    the real engineer.py on a scratch worktree through the server.
    `python3 scripts/test_code.py` (~2s) is the verbs themselves: every
    refusal of the design's 3.2 and 3.3, the masks, the caps on the encoded
    answer, no read taking index.lock.
  - `test/code_ui.py` (~1 min): the Code view in Chromium at 393, 320 and
    1280 against a scratch server, the real code-* verbs on a scratch
    worktree and a stand-in for the rest: a diff and Back, a line, − +, Ask
    and Change to the say's text, a failed say's Retry, the seat's wait, a
    file in windows, a cold link, markup drawn inert, refusals, the
    connection cut, nothing kept in any store, the desk's three columns,
    keys and Escape. `--shots DIR` keeps the pictures. After touching "the
    code view". `test/code_fake.py` stands in for the routes in `targets.py`,
    `axe.py` and `keyboard.py`.
  - `test/conncap.py` (~40s): the connection cap in `lcars_http.h`
    (`HTTPSlotAcquire`) - every slot an idle keep-alive and a new
    connection answered, the longest-idle one closed; every slot
    mid-request a 503 and one rate-limited log line; the listen backlog
    (128, read by `ss`) and a 64-connection burst made while the server
    is stopped, answered in full within a second.
  - `test/framing.py` (~40s): Content-Length and the header lookup in
    `lcars_http.h` — what a malformed, huge, chunked or short body is
    answered, and pipelined requests on one connection.
  - `test/uigzip.py` (~40s): gzip for `/ui/` (`lcars_ui_files.h`) - deck.html,
    index.html, a glb and a css gzipped with Vary and their types, the cache
    (Content-Length) and the streamed form (chunked), identity without
    gzip offered, for a HEAD and an index.html Range (206), never a png or a
    webp, a 304, a saved file never stale (same size and mtime included),
    parallel gets across a save; the cache off and a small one starting over;
    the manual at `/ui/manual/` and the 301s of `/manual` to it.
    Then an embedded build (`-DLCARS_EMBED_UI`, its pack in scratch): the
    start log's `UI:` line, every shipped file byte-equal to its source, the
    same checks, a 304 by ETag, `LCARS_UI_DIR` winning. After touching
    `scripts/ui-pack.py` too.
  - `test/logins.py` (~40s): `lcars_logins.h` or the auth in `lcars_http.h`
    — what Number One's and the crew's logins may and may not write; the
    steward's create, append and title rule, `POST /entries/<id>/append`
    and `POST /entries/<id>/title`; the patch kinds (`deck_patch`,
    `ui_patch`) written only with `X-LCARS-Client`, a scratch lcars-cli's
    writes of one refused; `X-LCARS-Via: front-door` on the owner's
    login held to the MCP rule (reads an allowlist, guarded writes of his
    kinds, no upload, of the engineer routes only reads and Number One's
    say); the routines' login (`LCARS_ROUTINE_USER/_PASS`, routines.md
    4.1): the MCP door's reads with no Secret row, a new entry of his, an
    append, a guarded PATCH of title, dates, done, value and tags only -
    never content, a kind, a delete, `/title`, `/end` or PUT.
  - `test/frontdoor.py` (~30s): the front door's server side
    (`lcars_frontdoor.h`, docs/design/front-door.md) against a stand-in
    ElevenLabs (`LCARS_ELEVENLABS_URL`) - `GET /front-door/token` (no
    key, no entry, not JSON, no or a malformed `agent_id`: 503; the
    lowest entry's agent, exactly `{token, agent_id}`, no-store, the key
    in no answer or log; a refusal or junk a 502; 405, 401, the crew's
    403); and `scripts/frontdoor.py` (show, push's dry run writing
    nothing, `--apply` making the eleven client tools and the agent, then
    in line, a changed `llm` PATCHing the agent alone, no key in any
    output); `GET /front-door/call/<id>` (exactly its fields, the
    distinct models, no word of the transcript in the answer or the log,
    400, 405, the crew's 403, a tool's request with the header 403). The
    header's gate is logins.py's and classified.py's.
  - `test/frontdoor_ui.py` (~40s, no server): the front door's bar in
    headless Chromium at 393 (touch) and 1280 against perf.py's fake API -
    the vendored SDK loaded under the CSP, nothing from a CDN; a stand-in
    SDK through connecting, listening, a tool's line (its request with
    `X-LCARS-Via`), speaking, End call, the cost after it, a failure's
    Retry; the bar in the screen, 44px on the phone, the toast and a tape
    deck clear of it. `--shots DIR` keeps the pictures. After touching
    "the front door".
  - `test/db_swap.py` (~20s): `scripts/db-swap.sh`, `db-filter.sh`,
    `db-slots.sh`, with every path overridden (`LCARS_SWAP_*`): two
    scratch journals, a stand-in systemctl driving a scratch server, a
    temp deploy lock - the refusals, a rename failing part-way, a swap and
    back, /health failing; the filter (side rows, counts, .prev, refused
    with the copy live) and `fresh` from either slot.
  - `python3 scripts/test_prune.py` (~1s; `--real` ~40s, a scratch build
    and the page in Chromium): `scripts/db-prune.py`, the weekly
    `crew_inbox` prune - only done slips untouched for seven days go, with
    their side-table rows; the dry run changes no byte; the refusals; and
    the page's one full load after it, then a sync from the mirror.
  - `python3 scripts/test_db_merge_window.py` (~10s, a scratch build;
    `LCARS_TEST_BIN` skips it): `scripts/db-merge-window.py`, a swap's
    rows copied back through the API - NEW, MOVED, CONFLICT, MISSING,
    SKIPPED, a second `--apply` writing nothing, the copy's bytes unchanged.
  - `python3 scripts/test_crew.py` (~5s): `scripts/crew.py`, `crew_tool.py`,
    `crew/*.md` - the scheduled crew runner, with a stub claude and server;
    and `lcars_roles.py`, the crew's kinds by role. It, test_crew_notes.py
    and test_linker.py run on the roles' defaults, or on
    `LCARS_KINDS_FILE=<mapping>`'s kinds (run each once both ways after
    touching a role).
  - `python3 scripts/test_shares.py` (~2s): the shares role
    (`scripts/shares.py`, `crew/shares.md`) - the reddit, HN, Mastodon
    and Cloudflare adapters on saved responses (`scripts/testdata/shares/`),
    the captain's numbers line, the readings and their sums, and a run
    against a stand-in server (what is posted, a run with no shares).
  - `python3 scripts/test_social.py` (~6s): the social watch
    (`scripts/social.py`, `crew/social.md`, docs/design/social-watch.md) -
    the HN, GitHub and Cloudflare adapters on recordings
    (`scripts/testdata/social/`: deleted, dead and bots skipped, the
    captain's replies, the day's stars and traffic), the read-only guard, and runs
    against a stand-in journal: a comment written once, the notice naming
    only the new, a later reply PATCHed with `if_modified`, the daily
    readings, no token in any output, a platform failing alone and three
    failures raising one task.
  - `python3 scripts/test_linker.py` (~1s): `lcars_linker.py measure`, the
    hourly pass - start/end pairing (a mis-tapped start, an orphan end, out
    of range, creation order), the stopwatch's one-row spans counted once,
    gym sessions, ownership, and that `--dry-run` writes nothing.
  - `python3 scripts/test_steward.py` (~2s): `scripts/steward.py`, Number
    One's data fixes, against test_crew_notes' stand-in journal -
    every op (`new` too), the 412, a refused kind, the `crew_fix` record, who from
    the worktree, and no secret of `~/.env` in any output.
  - `python3 scripts/test_voices.py` (~2s): `scripts/voices.py`, the
    captain's ElevenLabs account for the engineers' voices
    (docs/design/engineer-voices.md) - `account`, `design` and `create`
    against a stand-in, the refusals before a request, the previews saved
    where they belong, and no key in any output.
  - `python3 scripts/test_crew_notes.py` (~2s; `--real` ~40s against a
    scratch build): crew notes - `scripts/crew_notes.py`, `crew.py notes
    watch` and `note`: the note rule (and the page's copy, in node), the
    watcher's mark, quiet period and once-per-hash, threads queued to
    answered, a reply mid-turn, the lock, the fences; the write path's
    CHANGES (create, append and title only), applied by the steward or refused.
  - `python3 scripts/test_housekeeping.py` (~1s): `scripts/housekeeping.py`,
    the crew's `housekeeping` role, on a scratch HOME and /tmp - the
    never-touch list (the journals, the media root, the Logseq graph, the
    checkouts) offered as candidates and none deleted, a tree holding a
    database, a symlink, a directory a process holds; the dry run; reap's
    scratch (an idle engineer's session split, its notes moved to research), the logs, Playwright's builds, npx, crash dumps by age; the
    thresholds and the note to Number One (crew.py's finish); short of
    room, the early reap before the measure (`relieve`: what it takes,
    what it keeps, the alarm only if still over).
  - `python3 scripts/test_routines.py` (~5s): `scripts/routines.py`, the
    routines' runner (docs/design/routines.md, slices B, C, E and F) on recordings
    (`scripts/testdata/routines/`) and a stand-in journal - the approval
    hash and the schedule against `lcars-ui/test/routines.json` (DST both
    ways), due, catch-up, missed, one-off, Run now, the baseline, seen over
    90 days, the sensors, the free keyword filter, the caps, three failures
    and a resume, the fetch guard (private addresses, redirects), a Secret
    row in nothing posted, an item's words defused, the writes to his
    entries (F: append, make, change, `his:` lists, with the routines'
    login alone, their Undo records, a 412, the caps, no login set up)
    and their grammar against `lcars-ui/test/routinewrites.json` in
    Python and, through the page's `rtWriteOf`, in node, and no run starting a
    model but the judge's and the pausing failure's diagnosis; the judge
    (`about "..."`) and the diagnosis on recordings of claude's answers
    (the argv, `--tools ""`, the data blocks, a malformed answer as no, the
    $0.50 and 48-call daily caps holding items, the cost line, the
    diagnosis once a pause, a Secret row in no model's input; the real
    claude never started); and the reviewed scripts (`scripts/routines_script.py`,
    `scripts/routines/`) in a scratch git repo of toy scripts - every
    refusal (a dash, an undeclared or missing argument, a type, a non-slug,
    a file uncommitted or edited, a symlink, `heavy`, an `LCARS_` env
    name), argv never a shell, the environment bare, the timeout, the
    memory and output caps in a real `systemd-run --user` scope (skipped
    with no user manager), a script's words defused as a sensor and as a
    report, three failures pausing; `price-watch.py` on a recording; the
    page's copy of the grammar (index.html's "routines, the grammar") in
    node on the same table, and `lcars-ui/routine-scripts.json` equal to
    the runnable scripts (`routines.py scripts --write` remakes it).
  - `python3 scripts/test_seat.py` (~7s): `scripts/seat.py` and the seat's
    use in `engineer.py`/`crew.py` - the crew's one Claude Code at a time.
  - `python3 scripts/test_jobs.py` (~60s): the job queue
    (docs/design/job-queue.md) - seat.py's job line (inline or queued,
    held for the turn's end, a deploy first, the result at the head with
    the cap); two at once ("As built: the jobs": the classes, two shared
    together, an exclusive head holding the line, the memory reserve, the
    limit closing and its five minutes to reopen, `LCARS_JOBS_MAX=1` as
    one at a time, `cores.lock` shared and exclusive between two direct
    runners) and engineer.py's `job`, `job-run`,
    `job-cancel` and the runner on scratch state and a stand-in journal,
    `job-run` a direct child (`LCARS_JOB_RUNNER=direct`,
    `LCARS_ENG_SPAWN=0`): the message, a huge log, a timeout, HEAD or the
    tree moved, a runner killed, dismiss; a job the block lost carried
    over (mid-run, and its result), once, never an old one; the wait for
    the cores not run time, and bounded; `heavy_command`; crew.py's
    `heavy: true`; an inline job outliving its waiter (its result typed
    to its engineer); and the watchdog (`engineer.py watch`): a dead job,
    one past its limit, an untold result, a stuck order, the seat free, a
    silent holder, each said to Number One once.
  - `python3 scripts/test_reap.py` (~5s): `engineer.py`'s `reap_scratch`,
    which deletes ended Claude sessions' scratch, never a running one's, a
    /cleared one's once known cleared (an engineer's `past`, no one's
    `session`, no job naming it, old, unheld), an idle engineer's current
    one after a day, or two hours when 200MB or more (its `scratchpad/`
    kept with a note), each split: the
    regenerable deleted, the rest moved to `research/<engineer>/scratch-<date>/`
    (`salvage`), Number One's never; and Claude Code's
    `bash-edit-diff/` after a day;
    `reap_test_tmp`, killed test runs' scratch, and `reap_test_servers`,
    their scratch servers; and that a test killed by SIGTERM takes its
    scratch and its server with it (`test/killclean.py`, run.sh's traps).
    A new test's scratch dir: make it with `killclean.mkdtemp`, named so
    `TEST_TMP_RE` in engineer.py knows it; a process it starts (a scratch
    server), give to `killclean.child`.
  - `python3 scripts/test_no1_inbox.py` (~20s): Number One's inbox
    (`no1_send`, `no1-flush`, `no1-send`: `crew_inbox` entries, against
    test_seat's stand-in server) - each note typed once, even when what
    started the flusher ends or it is stopped mid-note; one sent while the
    journal is down is written when it is back.
  - `python3 scripts/test_no1_threads.py` (~1s): Number One's threads
    as tags (docs/design/no1-threads.md, section 13) - `engineer.py
    thread` and `thread-req` (labels: new, rename, close, reopen), the
    session-era state read into labels, the flusher typing every
    thread's notes at once under their `[thread <id>]` line, a say with a
    thread, each event's thread from a transcript (a message's tag, the
    reply after it, a paragraph's override, `room_at` reading back),
    the turn's thread an order, an ask, a deploy and a refresh record,
    the poll's `th` and `thread=` filter, and the Stop hook switching
    nothing. `test_no1.py` has `no1.py thread`. Every test that imports
    engineer.py imports `scripts/testguard.py` first: no live journal.
  - `python3 scripts/test_teststate.py` (~1s): no test reaches the box's
    real engineer state (`scripts/teststate.py`, which testguard.py
    imports): every path engineer.py made when it loaded is a scratch
    one, 0.294.3's leak replayed leaves the real deploy.json alone, a real
    `LCARS_ENG_STATE` is replaced and a test's own kept, and every
    `scripts/test_*.py` that loads engineer.py guards the import first.
  - `python3 scripts/test_engineer_image.py` (~20s, a scratch build): the
    pictures in the chats - engineer.py's `img` events (`events_of`: the
    key, the size, a pasted picture or a sidechain's skipped, no path),
    `engineer.py image` (the key's session and line, the cap, the magic
    bytes, the cache), and `GET`/`HEAD /engineer/<name>/image` on a
    scratch server: the owner's bytes, type and cache header, Number One's
    session and an earlier one, the limited logins and the steward 403,
    the bad keys, the 404s, the 413.
  - `python3 scripts/test_engineer_model.py` (~40s; `LCARS_TEST_BIN`
    skips the build, `SKIP_ROUTE=1` the server): the model per engineer -
    `engineer.py model`/`model-apply` and `POST /engineer/<name>/model`;
    and the poll's earlier conversations (`?past=<session>`).
  - `python3 scripts/test_engineer_main.py` (~15s; `LCARS_TEST_BIN`
    skips the build, `SKIP_ROUTE=1` the server): `scripts/engineer_main.py`,
    the server's way into engineer.py (imported, its bytecode cached under
    `~/.cache/lcars-eng/pycache`, never a `__pycache__` in the checkout) -
    the same answers as the script, the cache read on a second run, the
    route running it by default, and the log's `idle` (a kept-alive
    connection's wait for its next request) apart from `rcv` and `proc`.
  - `python3 scripts/test_queue.py` (~1s): `engineer.py queue`, the Queue
    view's route - the seat with each one's order, the deploy history with
    versions, headlines and outcomes, seeded once from the logs' failures;
    each item's time - the activity classifier, the tasks cut from a sample
    transcript, a deploy tied to its task, the cache, the work under way;
    and the estimate (`engineer.py eta`): its revisions, its end with the
    turn, its fields in list and the queue, a shipped item's own.
  - `python3 scripts/test_release_import.py` (~10s, a scratch build;
    `LCARS_TEST_BIN` skips it): `scripts/release-import.py`, the release
    entries (docs/design/release-entries.md) - CHANGELOG's sections, the
    entry's shape, noon in the captain's zone, and the import on a scratch
    journal twice. The deploy's write is test_version_stamp.py's.
  - `python3 scripts/test_webapp.py` (~3s): `omarchy/bin/lcars-webapp`
    (`scripts/omarchy/lcars-webapp` links to it), the omarchy plugin's
    installer (docs/design/omarchy-plugin.md 2), in a scratch HOME with
    stand-ins for omarchy-webapp-install/-remove, curl, gh, systemctl and
    the release's lcars - `--local` (the release checked, unpacked,
    linked, init, the unit, /health, the env file 0600, the launcher with
    the plugin's icon) and run again ("left alone"), a newer release
    relinked and restarted, a bad checksum, `--remote` and its login,
    another env file's lines kept, `--uninstall` keeping the data,
    `--dry-run` running nothing, the file alone, the refusal off omarchy;
    the theme hook's offer (in a pty: yes, no, none without a terminal,
    found again, unlinked by `--uninstall`); the icon by path, the
    server's fetched with the login on curl's stdin, or empty.
  - `python3 scripts/test_version_stamp.py` (~2s): the version the deploy
    gives (docs/design/version-at-deploy.md) - `scripts/version-stamp.py`'s
    plan (patch, minor, the floor, an old-style number kept or renumbered,
    the refusals), `scripts/changelog-merge.py` (entries stacked on top,
    one-sided edits, a conflict's markers), and `do_deploy` on a scratch
    live checkout and two worktrees: placeholders and fragments landing in
    order (one alone, two, a fragment plus a placeholder, a fragment's
    review fix, a bad one, none left after), TODO.md's union merge, the
    old way colliding, a rolled-back floor, a conflict, a refused stamp or a
    failed suite or rebuild leaving the branch as it was (and a retry landing), the checks, the outcome's number, the
    release entries it writes (one, two, a failed write, none on a failed
    deploy); and the readers under a placeholder: `lcars-ui/test/version.py` (run.sh's
    version check), the explainer's `X.Y.Z+` and `deliver.sh`'s refusal.
  - `python3 scripts/test_deploy_suite.py` (~3s): the deploy's web suite
    (`web_suite`, `suite_scope`): a page deploy runs the full `PERF=0`
    run.sh, a deck-, test- or docs-only one `run.sh --changed` (an
    `APP_VERSION` bump is not a page change), and the log says why; and
    `classified_touches`, the deploy's "CLASSIFIED:" flag (the classified
    block, the CSP block, `sw.js`).
  - `python3 scripts/test_deploy_mcp.py` (~1s): the deploy's restart of
    the MCP sidecar (`mcp_changed`, `restart_mcp` in `land_commits`) - a
    change to `scripts/mcp/` restarts `lcars-mcp.service` with `sudo -n`,
    one elsewhere does not, a missing unit, a refused or absent sudo a
    warning in the outcome and never a failed deploy.
  - `python3 scripts/test_preflight.py` (~3s): `scripts/mcp/preflight.sh`,
    the MCP door's pre-flight (docs/design/mcp-server.md 7, "Opening the
    door", "The door's own node"), with tailscale (both nodes: debian bare,
    the door's lcars-mcp through its socket), systemctl, nft, ps,
    journalctl and admin.py stood in for and a stand-in sidecar: a ready
    box (the Funnel command for the door's node printed, only status asked
    of either tailscaled), each failure stopping with its fix (the issuer
    on the console's node, the door's node down, unfenced, not logged in
    or misnamed, no funnel attribute on it, 443 not allowed, debian's :443
    public, the door's :443 taken, the sidecar down, its Host refused, no
    egress line or a failed one, no passphrase), `after`, `close` (debian's
    old :8443, only once the new door is on) and `off`.
  - `python3 scripts/test_vps_rebuild.py` (~1s): `scripts/vps-rebuild.sh`
    in a scratch checkout with make, systemctl and curl stood in for - the
    one binary (`make lcars-one`) built and swapped in, one without the CLI
    or a failed build refused with `./lcars` untouched, another journal's
    count rolled back, and the `bin/lcars-cli` link dropped when the binary
    put back has no CLI in it.
  - `python3 scripts/test_harness_hermes.py` (~6s): Number One in
    Hermes (`scripts/harness_hermes.py`, docs/design/hermes-harness.md,
    slices 2 and 6) against a stand-in API server playing
    `scripts/testdata/hermes/api-*.json` (the placeholder key alone) - the
    client: a say one run with the pick and its `Idempotency-Key`, a
    dropped connection retried under it, `Down` for what is not usable, the
    20 runs kept and never the key; a session made, a title taken; the
    mirror from `/messages` read as Claude Code's transcript (the poll's
    offsets, a legacy `.pos`, a compaction's copies skipped, a word said
    twice kept); the ask (an approval, a clarify one question at a time,
    an older run waiting behind a newer) and the answer (its POST, its
    refusals before any request, "always" among them, a stale one; the
    poll's `ask` and `engineer.py answer`'s exit codes); a crash's run
    settled at the flusher's head and in the watch. And engineer.py on it:
    the start's `--resume` argv and the cut-over's session, a clear and its
    undo, the say and the flusher (a slip's key, a note kept on `Down`),
    the hook verb (a turn's start and end, a fallback said once, the
    compressions counted, another session's and the shadow day's left
    alone), the model and effort riding the next say, `prompt_into`'s
    seven sites, a bare relaunch, the researchers, nobody else reaching
    the API.
  - `python3 scripts/test_hermes_contract.py [--hermes ROOT] [--static]`
    (~80s and a gateway on a scratch home: run it as a job, `engineer.py
    job <name> -- ...`; `--static` ~1s, bare; a SKIP with no Hermes at
    ROOT, default ~/.hermes/hermes-agent): what of Hermes our scripts lean
    on, each check naming it - the hook names and payload keys, the shell
    hooks' shapes, the API server's routes the client uses - from the
    tree's source; then on a scratch `HERMES_HOME`
    (`~/.cache/lcars-scratch/hermes-pin/`) with a stand-in model, one
    `chat -q` turn (the hooks' real payloads, the SQL left in
    harness_hermes.py prepared against its state.db) and `hermes gateway
    run` with the API server on a free loopback port and a key of the
    test's own, never printed: no1-hermes-api's AC-1 lines a-n (a session,
    a say and its queue, the messages, an approval and a clarify, a
    restart and a crash, the key kept from the terminal, the platform's
    tools, a compaction's copies). Every process stopped, the home
    deleted. The upgrade drill's step 4 (hermes-harness.md); after
    touching a Hermes surface we read.
  - `python3 scripts/test_harness_codex.py` (~1s): a crew member in
    OpenAI's Codex CLI (`--harness codex`, `scripts/harness_codex.py`,
    docs/design/crew-harnesses.md, "Codex") - the profile layer a start
    writes (the sandbox's read, write and "none" paths, the hooks, the
    brief, valid TOML; the home folder hidden by allowlist), the argv, the
    tool gate, the engineer.py verbs its hook runs outside the sandbox
    (deploy and live-suite refused), the rollout read as the poll, the last
    words and the context gauge, the hook verb's turn plumbing, a clear;
    with codex installed, the member's profile in `codex sandbox` on a
    scratch home and CODEX_HOME (the secrets unread, the git pointers and
    the home unwritten, a commit's index written) and the build's stop gate
    run in it. Nothing launched.
  - `python3 scripts/test_harness_agy.py` (~1s): a crew member in the
    Antigravity CLI (`--harness agy`, `scripts/harness_agy.py`,
    docs/design/crew-harnesses.md) - the argv and the `--settings` deny
    rules a start builds, the worktree's hooks file, the tool gate (the
    secrets, the danger scripts, a heavy command), agy's transcript read
    as the poll, the last words and the context gauge, the hook verb's
    turn plumbing, the harness recorded and switched, a clear, and
    `no1.py crew start --harness`. Nothing launched.
  - `python3 scripts/test_no1_hermes.py` (~10s): Number One's Hermes
    profile (docs/design/hermes-harness.md) - `scripts/no1_hermes_guard.py`,
    the pre_tool_call hook, as Hermes runs it, on engineer.py's
    `no1_denies()` and the shadow rule (the danger scripts, the secrets,
    the checkouts, git's writes and no1.py's refused; the reads passing);
    `scripts/no1_hermes_seed.py` on a scratch profile home with a stand-in
    no1.py: SOUL, USER, MEMORY within their limits, the skills, the guard's
    rules, a re-seed keeping Number One's own memory entries (never
    dropped: a file over its limit unwritten with exit 1, the dry run
    alike; the backups, the last 5; the standing orders first in USER.md;
    an older seed's entries replaced), `--live`; the
    API server's `.env` lines (0600, the key made once and kept, never
    printed, `--dry-run` writing nothing), its toolset and hooks, and the
    guard refusing the key's needles (the port's URL, the runs' routes, a
    process's environment, the profile's `.env`) while `no1.py journal get
    8642` passes. No hermes config touched.
  - `python3 scripts/test_brief.py` (~1s): `engineer.py brief`, a role's
    `crew/<role>.md` for the console's chat - a slug, never a path.
  - `python3 scripts/test_events.py` (~1s): `engineer.py`'s `events_of`,
    a transcript line made into the console chat's bubbles - a
    `<pasted_content>` message (a quote reply, a line the ship types in)
    unwrapped and shown, a slash-command echo or system-reminder dropped.
  - `python3 scripts/test_ctx.py` (~1s): the context gauge -
    `engineer.py`'s `context_tokens` on a sample session file, and the
    turn-ended hook's handover line for Number One, once per crossing.
  - `python3 scripts/test_omarchy_plugin.py` (~7s, no server): the
    omarchy plugin in `omarchy/` (docs/design/omarchy-plugin.md) where no
    omarchy runs - omarchy's own validator, pinned in
    `scripts/testdata/omarchy/` (its README: the commit, the refresh; with
    no jq, the same checks in Python, said), broken plugins refused, the
    marketplace's rules, `Model.js` in node, BarWidget.qml through qmllint
    when there is one (else a said skip), and `scripts/omarchy-publish.sh`
    on scratch repos (the dry run, a push, an unbumped change refused, a
    fast-forward). After touching `omarchy/` or the publish script.
  - `python3 scripts/test_export.py` (~1s): `scripts/export-public.py`,
    the public release's export, on a fixture repo with made-up patterns:
    the exclusions (`*.local.*` included), the badge's substitution, the
    public CHANGELOG and TODO, an audit hit by file:line and rule, a rule
    narrowed by glob, the dirty tree and a bad DEST refused,
    `--audit-only`'s groups.
  - `python3 scripts/test_growth.py` (~3s): the growth gate
    (docs/design/sdlc-agents.md) - `scripts/growth.py` on a fixture repo
    (a code line in C, Python and a page, the pathspecs, function lengths,
    duplication runs, the merge-base and a kept baseline, warn-only until
    enforce and five features, the ratchet, record and the trend, the
    deploy's `line`, the history of stamped minors) and the page's script
    counted as code_rules.py counts it; the repo's hooks
    (`.claude/hooks/protect-gates.py` on every gate file and nothing else,
    failing open; `stop-gate.py` in a build only, three blocks, standing
    down under `LCARS_ENG_NAME`; settings.json's two hooks, no permissions,
    a checkout without them passing); and engineer.py's part (the env and
    the Stop timeout in `crew_settings`, a blocked turn keeping the seat
    and its end passing it, `stop_gate` failing open, `growth_line`).
  - `python3 scripts/test_no1.py` (~4s): `no1.py journal` - which
    lcars-cli it runs, with Number One's login, and that lcars-cli has no
    `--db` at all; the refresh, `engineer.py refresh <name>`
    (docs/design/context-refresh.md): Number One's (its log, the Stop
    hook's clear) and an engineer's (the turn that read the [refresh]
    ends in the clear, the handover typed back with its crew_msg row, one
    out of the seat queued, the refusals); and `launched_bare`, a session
    herdr relaunched without its hooks.
- The on-screen keyboard is the browser's: nothing in the page fits the
  layout to it (iOS pans to the field, Android resizes). `test/keyboard.py`
  opens every view, palette row, the editor and the reader at a phone's size
  and focuses every visible text field; it fails if one is under 16px (iOS
  zooms into it), or a field focused while data loads loses focus when it
  lands (guard a late `.focus()` with `fieldFocused()`). A field reached only
  through a button inside a view needs a line there.
- Run `clang-format` (config in `.clang-format`, LLVM-based, 2-space) on files you edit.
- `compile_commands.json` is generated via `bear` (`make compile_commands.json`);
  `.clangd` adds the `LCARS_IMPLEMENTATION` etc. defines so clangd sees function bodies.

## The web UI

What the page looks like is ruled by `docs/design/ui-rules.md` (read it
before a visual change); every rule there names its check, and
`test/rules.py` holds most of them. How an engineer works on it (the
research of 24 Oct 2026, "Good UIs with Claude Code", in Reports):

1. **Screenshot before and after.** Before a visual change, `shots.py`
   frames (or Playwright) of the touched view at 393x852 and 1280x800, and
   again after: list the differences you see and fix the unintended ones.
2. **Plan first for anything new.** Before code, five lines and an ASCII
   wireframe naming the tokens and classes used, checked against ui-rules.md.
3. **The builder does not grade.** A fresh-context reviewer (a subagent,
   or the crew's critic) gets ui-rules.md, the diff and the screenshots,
   one untouched neighbouring view among them, and flags only rule breaks,
   as Blocker, High, Medium or Nit.
4. **Name tells, never "avoid the AI look".** The reviewer checks a list of
   named tells; a default that slips in is added to the list.
5. **Grade in LCARS's own words.** Criteria quote ui-rules.md: no "bold",
   "premium" or "polished". The brief's own devices (uppercase Antonio,
   the black field, the numbered section bars) are not tells.
6. **frontend-design for its process only.** Its plan, quality floor and
   copy rules apply; its greenfield aesthetics do not: the brief wins.
7. **Show the evidence.** The report links the screenshots the change was
   checked with (`scripts/report.py publish`), and says "not checked on an
   iPhone" when it touches the foot, sheets, the keyboard or safe areas.

A new rule in ui-rules.md ships with its check, or says why none can be
written ("Every rule ships with its check").

## Local rules

**`CLAUDE.local.md`, when it exists, holds this deployment's own rules (where
production is, its danger zones): read it before any work.** @CLAUDE.local.md

## Danger zones — do not touch without being asked

- `lcars.db` is **live personal data** (journal entries). Never delete, overwrite, or
  experiment on it. Use a copy in scratch space if you need a DB to test against.
  `lcars-cli` only talks to a server: point it (`--url`) at a scratch one
  when trying things out.
  `lcars_bkp.db` is a backup snapshot. Both are gitignored.
- `vendor/` is vendored deps — don't reformat or "clean up".
- **Reports for the captain** (an HTML page, a PDF, a chart, a CSV) go
  through `scripts/report.py publish FILE --title T` (Number One:
  `no1.py report`), which puts them in the media store and prints the
  link to give the captain. Never commit one, or leave it elsewhere on the box.

## Prime directive: small codebase

Every feature should make the next one cheaper: code is the cost,
behaviour the asset. docs/design/sdlc-agents.md has the why and the gate
(`scripts/growth.py`, `.sdlc/budgets.json`, warn-only), and `/sdlc` runs
a feature through it.

1. **Search before write.** Before a new function, view, route or file,
   read `docs/architecture/libraries.md` and search with fff for the name
   and the behaviour. Reuse or extend what is there first.
2. **Deep headers.** A shared piece has a small interface hiding a lot:
   one function in an existing `lcars_*.h` (or beside its family in the
   page) over three narrow ones. A new header needs an ADR (`docs/adr/`).
3. **The rule of three.** Copy once if unsure; on the third copy,
   extract. The architect may design a shared piece up front when two
   callers are named.
4. **No speculative options.** No flag, setting or parameter without a
   caller today.
5. **Delete over add.** Dead code and obsolete paths go in every pass; a
   census that falls has its pin lowered in the same commit.
6. **A feature's data is entries**, never a schema change (below).
7. **Never game the count**: no compressed lines, no test or gate
   loosened to pass. The gate's files are the captain's
   (`.claude/settings.json`'s protect-gates hook refuses the edit tools
   on them).

## Architecture in one paragraph

Unity build: `lcars.c` is the server's only translation unit; `lcars_cli.c`
is the CLI's. All code lives in single-header libraries (`lcars_*.h`):
declarations always visible, function bodies inside `#ifdef
LCARS_IMPLEMENTATION` (`LCARS_HTTP_IMPLEMENTATION` for the server's).
`lcars_http.h` is the server (sockets, auth, the router, the `/entries`
routes) and includes its route modules (`lcars_caldav.h`, `lcars_chat.h`,
`lcars_media.h`, …) from inside its implementation block; `lcars_db.h` is the
schema. Each connection is a thread with its own sqlite handle and a 1MB
on-stack arena for its request; arena OOM aborts by design. `lcars_json.h`
is the JSON scanner both programs share.

## Conventions & gotchas

- New route module = new `lcars_foo.h` following the same shape, included
  from inside `lcars_http.h`'s implementation block. Don't create new `.c`
  files.
- Functions are PascalCase (`HandleGetEntries`), the arena API is snake_case
  (`arena_alloc`). Prose TODOs go in TODO.md.
- Comments in this codebase explain *constraints and why*, and are unusually
  thorough. Match that: when you write non-obvious code, say why it must be so.
- **Every interaction gives immediate visible feedback** (the captain's
  standing rule, all UI). A tap, a key or a voice order shows *something*
  in the same frame, before any network: a pressed state, a pending or
  sending mark, the optimistic result (a sent message as a bubble marked
  "sending…", a new row saying "reporting for duty…", a model chip already
  changed). The real answer replaces it when it lands, and a failure says
  so where the optimistic result was (with Retry, the text given back),
  not only in a toast. A button that starts something slow stays visibly
  pressed or busy until it settles. Never leave a tap looking ignored.
  docs/design/chat.md §3 has the table for the chat.
- **Every web UI feature gets a voice order.** Anything a person can
  trigger in `lcars-ui/index.html` (a key, a button, a palette row) must
  also be reachable by speech: add a line to `VCMDS` (the "computer, …"
  table — the help panel is built from it) calling the same function the
  button calls, plus a key in `KEYS`/a palette row as usual. The QuickJS
  suite fails when a `KEYS` entry has no order. `run …` reaches palette rows
  by name, which is a fallback, not a substitute for a natural phrase. If
  voice truly cannot do it (a browser that only allows it from a tap: file
  pickers, the camera, the share sheet), say so in the commit and TODO.md.
  Check alias collisions with `vMatch` — longest phrase wins, and with
  dictation paused an order must match the whole utterance.
- **A check on a dialog's or a toast's text compares against the entry's
  own fields with its title taken out**, never against a bare pattern (a
  hash and digits, a spaced middle dot): the deploy's suite reads the live
  journal, whose real titles hold both (the join and bulk-delete checks
  since 0.335.0).
- **The manual follows the console.** A change to the web UI that the user
  manual describes (a label, a step, a key, a spoken order) updates its
  page in `site/manual/pages/` and rebuilds it (`python3
  site/manual/build.py`: the landing's copy and the app's,
  `lcars-ui/manual/` at `/ui/manual/`, both committed with the change); `site/manual/test/manual.py`,
  in run.sh, fails until it does (docs/design/manual.md). A new feature a
  newcomer would look for gets its lines there too.
- **Examples are generic.** An example in the manual, the docs, a comment
  or a test (a name, a value, a phrase) is made up: a price, a client, a
  deadline - never the captain's names, family, health, places or data.
  The repo is public.
- **Data fixes to the captain's journal** (a title trimmed, a field set,
  a text replaced) only on the captain's word, and only by Number One,
  through `scripts/steward.py` in the live checkout (`no1.py steward`).
  An engineer has no way to the entries (its settings deny `steward.py`,
  `no1.py` and `crew_tool.py`: hermes-reuse.md, slice 4) and asks
  Number One in its Report. The steward: `get ID --json` first, one change to one entry per
  call, `get` again to read it back (`new kind=K title=T TEXT` makes
  an entry of his, its id printed). It writes with the steward login
  (the server's gate: the captain's kinds only), refuses a row that moved
  since the read (412), and records each fix as a `crew_fix` entry naming
  who made it, the op and the old and new value. Never `~/.env` read by
  hand, never the main login, never `lcars.db`.
- **State the captain or the crew should see lives in the journal**, as
  entries of a kind the writer's login owns (`crew_*` for the crew,
  `no1_*` for Number One), not in files on the box: he can read and edit
  it, and a crew member can work with it. Files only for locks (the API
  has no compare-and-swap), secrets, and what a deploy needs while the
  server is down. The seat (`crew_seat`, `crew_inbox`) is the model.
- **A feature keeps its data as journal entries wherever it can**
  (configs, reference data, reports, lists, state): a kind of its own and,
  where needed, a marker line first (`report:: <type> <rel>`). Files are
  for media (images, video, audio, PDFs, zips) and huge text only. Why:
  entries are in memory with the journal, searchable, backed up and shown
  like any entry, where the Reports page read the NAS over NFS and was
  slow. The first instance: docs/design/reports-as-entries.md.
- **`CHANGELOG.md` holds the version, and the deploy gives it**
  (docs/design/version-at-deploy.md). **Never edit CHANGELOG.md**: each
  commit that needs an entry adds one file, `changelog.d/<name>-<slug>.md`
  (`<name>` yours, as in your branch `eng/<name>`; `<slug>` a few lowercase
  words of the change, `[a-z0-9._-]`), its first line the intent, `minor`
  (a feature) or `patch` (fix, polish, internal), then the entry's text
  (`- **web** ...`) as CHANGELOG.md has it; the subject ends `(minor)` or
  `(patch)`. Two branches then never touch one file. **Leave
  `APP_VERSION` alone**: the deploy, in its rebase, numbers each fragment
  above everything deployed so far, puts it on top of CHANGELOG.md as
  `## X.Y.Z — <date>`, deletes it, and writes `APP_VERSION` in
  `lcars-ui/index.html` (the web UI shows it beside the LCARS badge, so a
  stale cached page is visible) and the subject's number. Never pick a
  number yourself; a report before the deploy says "patch, unnumbered",
  after it the number in `[deploy finished]`. Each version it numbers
  becomes a journal entry of kind `release` once the deploy has landed,
  its ids in `[deploy finished]`; a failed write is said there, and
  `scripts/release-import.py --apply` catches it up
  (docs/design/release-entries.md). A review fix edits its
  commit's own fragment. A major is the captain's, by hand. The old
  `## next minor|patch — <date>` placeholder on top of CHANGELOG.md is
  **retired**: still numbered through the transition, never written new.
  `scripts/version-stamp.py` is the deploy's: it runs only inside its rebase.
- Commit style: short imperative summary, e.g.
  `Harden the TODO macro: fprintf+newline to stderr, abort() (I2)`.
- **`TODO.md` is the living backlog** (features, bugs, refactoring ideas) — check it
  when picking a task. Keep it current as part of the task: remove items you
  finish (CHANGELOG records them), add anything new worth tracking.
  It merges with git's `union` driver (`.gitattributes`): when two
  branches add items at the same place, both are kept, with no conflict -
  but their order is not guaranteed, and an edit to one item on both sides
  keeps both versions; read the spot after a rebase, and tidy it if two
  items read wrong together.
  `REFACTORING.md` is a **closed** audit — history and rationale, not a to-do list.
