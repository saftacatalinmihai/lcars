# Code pairing: the crew's code in the console - design

Status: slice 1 built (0.371.0), slice 2 with the tour (section 2.6, 0.372.0) and
slice 3, Follow (section 2.3, 0.373.0), slice 5, the review band (section 1.3,
0.374.0), slice 6, suggested changes, rooms and the deck (0.376.0), and slice 4, the
pair hold, built;
the captain ticked section 10 on 5 Nov. Line numbers are the tree at 0.370.3.

The captain's words, 5 Nov:

> a way to see the code as it is edited by you or the crew in this LCARS web
> UI, and to work collaboratively, like pair programming, with the crew on
> features: chat about the code, ask questions and direct changes, but still
> see and understand the code myself.

## 0. The shape, and what exists

One new view, **Code**, for one engineer at a time: what they changed against
main, updated as they work; any file of their worktree, whole, in colour; and
a tap on a line that puts a `file:line` quote into their chat. It reads, and
never writes: direction goes through the chat, where it already goes.

| Exists | Where | Used as |
|---|---|---|
| The thread, its poll every 1.5 s | `GET /engineer/<name>?off=`, `engPoll` (`ENG_POLL_MS`) | the clock of the view: the poll says when something moved, and carries the tool chips |
| `git` in every poll and in the list | `git_info`: ahead, dirty, last subject | who has anything to show, with no new request |
| The send | `POST /engineer/<name>/say`, sending and failed states (chat.md 3) | Ask and Change are says, nothing more |
| Quotes | `chatQuoteRuns`, `chatUserHtml` (`> ` lines drawn as a quote) | the code quote in the captain's bubble |
| The chat beside other work | the dock (chat-dock.md), `chatsMount` | the desk's chat beside the code, already built |
| Selection in a thread | `chatSelChange`, the desk's floating Quote | the same pattern over the code |
| Number One's review | `engineer.py diff`, `no1.py crew diff` | the CLI stays; the view shows the same thing |

Five things in the tree shape the design, found by reading it:

- **`cmd_diff` sees commits only.** `git diff main...branch` (`scripts/engineer.py:5629`)
  leaves out what is not committed, which is what "as it is edited" means;
  `dirty` is a bare status list. The live diff is `git diff --merge-base main`
  run in the worktree, and untracked files are added by hand (git diff does
  not show them).
- **A whole file cannot go through the route.** `index.html` is 2,938,080
  bytes, 57,119 lines (937 KB gzipped). `ScriptExec` keeps the first
  `ENGINEER_MAX_OUTPUT`, 384 KB, of what the script prints and cuts the rest:
  a cut JSON answer, not an error. So every verb here caps itself below that,
  and a file comes in windows of lines.
- **`run()` decodes strictly** (`text=True`, line 225): one non-UTF-8 byte in a
  diff raises. These verbs read bytes and decode with `errors="replace"`.
- **`CHAT_QUOTE_MAX` is 300 characters**, and `chatQuoteBlock` clips to it:
  about four lines of code. A code quote has its own cap (section 2.1).
- **The seat works against pairing.** The captain's message puts its engineer
  first in line but never cuts a turn, and a turn that ends with others
  queued hands the seat on (`seat.py`, top). So an answer can wait for another
  engineer's whole turn, and the answer itself can lose the seat. Section 2.5.

## 1. What the captain sees

### 1.1 The phone, 390px

A full-screen view in the chats' frame (`.chpane`), url
`/ui/code/<name>?f=<path>&l=<line>`. The path goes in the query because
`sw.js` takes a navigation ending in `.html` for a file of its own, not a page
of the console, and `parseRel` splits on `/`.

```
+--------------------------------------+
| < MENDEZ-C35   WORKING        FOLLOW |  the head: back, the status, Follow
| [ CHANGES 7 ][ FILE ][ COMMITS 3 ]   |  one segmented bar
+--------------------------------------+
| lcars-ui/index.html        +84  -12  |  a row per file, 44px+, the newest
|   edited 20 s ago                    |  touched first; dirty marked in words:
| lcars_engineer.h           +31   -0  |  "not committed"
|   not committed                      |
| scripts/engineer.py       +120   -4  |
| docs/design/code-pairing.md  new     |
| 2 files hidden                       |  a refused path's count (section 3.3)
+--------------------------------------+

 a row tapped: its diff, a step over the list

+--------------------------------------+
| < index.html             +84 -12   > |  Back; next file
+--------------------------------------+
| 53845  async function engPoll(t = c  |  unified, one column, wrapped with a
|        hat) {                        |  hanging indent: never a sideways
|+53846    const e = t.eng;            |  scroll, never wider than the screen
|-53846    const e = eng;              |
| ...  12 lines the same (tap: show)   |
|+53901    e.timer = setTimeout(...    |
+--------------------------------------+
| [ - ] 53846-53850 [ + ]              |  appears on a tap on a line:
| [ ASK ABOUT THIS ][ CHANGE THIS ]    |  the foot's bar, at the thumb
+--------------------------------------+
```

- **Reading.** `--mono` at `--fs-meta`, 13px, about 44 characters beside the
  gutter. Wrapped, because this code runs past 100 columns and a sideways
  scroll on a phone loses the line's start. The added and removed marks are
  words in the gutter (+ and -) as well as a tint: colour never alone.
- **FILE** is the whole file. Opened from a diff it lands on that line; opened
  bare, a filter box over `changes` and `git ls-files` names (a list fetched
  once, section 3). A virtual list: only the lines near the screen are in the
  DOM, windows of 1000 lines fetched as the scroll nears them, so 57,000 lines
  cost what 200 cost. **Go to line** and **Find** are in the head; Find
  searches the windows loaded, and says how much of the file that is.
- **COMMITS**: subject, short hash, time, one row each, newest first; a tap is
  that commit's files, then their diffs, through the same screens.
- **States** (ui-rules, "Every touched view has its states"): loading keeps the
  last diff on screen with its status "…"; empty says "No changes against main"
  and who they are working for; failed says so in the pane with Retry; offline
  says "The code needs the connection" (nothing is kept, section 4); a binary
  or over-cap file says so and names its size; a file refused says why in
  words ("not shown: a credentials file").

### 1.2 The desk, 1280px

The same view in two columns, the chat in the dock, already there at this
width (a fine pointer, 900px and up). No third pane: `chatsMount` gives a real
thread beside the code for nothing, and the dock's window opens by itself on
the first Ask.

```
+--------------------------------------------------------------------+
| MENDEZ-C35  WORKING   [CHANGES 7][FILE][COMMITS 3]   FOLLOW  GO TO   |
+-------------------+------------------------------------------------+
| index.html +84-12 | 53845  async function engPoll(t = chat) {      |
| lcars_engineer.h  | 53846+   const e = t.eng;                      |
| engineer.py       | 53846-   const e = eng;                        |
| code-pairing.md   | 53847    ...                                   |
|                   |                       +-----------------------+
| 3 COMMITS         |                       | MENDEZ-C35          _ x|
| a1b2c3d routes    |                       | ... the dock's window  |
+-------------------+-----------------------+-----------------------+
```

`--fs-body` for the code (ui-rules, "The desk reads at the body's size"),
unwrapped with a sideways scroll in the code column alone. Split diffs are
left out: one rendering, one set of checks.

### 1.3 What Number One is reviewing

A band over CHANGES, when an open review of this engineer exists: "Number One
is reviewing a1b2c3d, 12:40" and, if the branch moved on, "2 commits newer".
A tap pins the view to that commit (the `at=` of section 3), so the captain
reads exactly what Number One reads. The verdict lands in the same row. It
reads a `no1_review` entry (section 6), which the page has already; slice 5.

As built: `.codrev` under the tabs, words and one button. `no1.py crew diff`
opens the row once per head, `no1.py review <name> <verdict> ["<notes>"]` lands
the verdict in it. The title (`Review of <name> at <sha>[: <verdict>]`) is what
the page reads, as a row in memory may not have its body yet; the body opens with
`review:: <name> <sha>`. Only the latest of theirs counts, and only while its hash
is on the branch. Pinned is `changes?at=<sha>` (added to R1 for the list, beside
R2's `at=`) and `?at=1` in the url. A `<name>:path:line` in Number One's question
is a link (2.2's long form, `codRefs` with no name of its own).

### 1.4 The doors

The Code button in an engineer's thread head and on their Queue row; a palette
row and a key opening a picker of the engineers with `ahead` or `dirty` above
nought (from `GET /engineer`, no new request). All behind `engKey()`, as Queue
is, so a console without the key, the demo and a limited login see none of it.

### 1.5 How often, how cheap

| What | When | Cost, measured here (load 0.5) |
|---|---|---|
| The thread's poll, with a new `git.rev` | every 1.5 s while the view is up: the poll an open thread already runs; 5 s behind another screen; none when hidden | `git_info` already spawns git; the rev adds a stat per dirty file |
| `changes` | only when `git.rev` differs, at most every 3 s, one in flight | ~200 ms of Python start (`engineer_main.py`, measured 208 ms) + git, 130 ms for a 20-commit branch, 8 ms for status |
| `diff` of the file on screen | when its row in `changes` moved | + 57 ms for `index.html` over 20 commits |
| `file` window | on scroll, on a tap on a line | + 60 ms to read and split 2.9 MB |

`git.rev` is a hash of HEAD, the merge base, `status --porcelain
--untracked-files=all` and each dirty file's size and mtime: it moves when
anything does, so an idle engineer costs nothing past the poll. A hard burst
of edits is 20 `changes` a minute, under 10% of one core, only while the view
is on screen. Answers over 1 KB go gzipped (`HTTPShouldGzip`), as any JSON
does. These are not heavy jobs: they do not go through the job line, and they
run at `nice 10` so a test run keeps the cores.

## 2. How he pairs

### 2.1 Select, then ask or change

**A tap on a line selects it**, in a diff or a file: the line lit, the foot's
bar up in the same frame. **− and +** beside the range take a line off or add
one; a second tap on another line makes the range. That is GitHub's click,
then shift-click, without a modifier, and it needs no native selection, which
on iOS fights the scroll. The browser's own selection still works and is read
the way `chatSelChange` reads it: on a desk a drag shows the floating buttons
over the selection, snapped to whole lines.

**Ask about this** and **Change this** open a bottom sheet (a desk: the dock's
box takes the quote, focused): the quote at the top, the box under it, the
keyboard up, one line of hint. Sent, it is an ordinary `say`:

```
> lcars-ui/index.html:53846-53850 at a1b2c3d, not committed
> const e = t.eng;
> if (!e) return;

A question: answer it, change nothing. Why is this read before the guard?
```

- The first quote line is the reference, which is what the engineer acts on:
  they have the file, so the code is for the captain's bubble and to find the
  place again if the lines moved. **12 lines or 1200 characters**, then "…";
  a longer range sends the reference alone. Built by its own helper, not
  `chatQuoteBlock` (300 characters), and drawn by `chatQuoteRuns` as it is.
- Ask adds "A question: answer it, change nothing."; Change adds "Change
  this:". Those two words are the whole protocol, in plain sight in the thread.
- No new endpoint and no new message type: sending, *queued*, *not sent, Retry*
  and the seat's waiting all work as they do, and it reaches Number One's
  view, the transcript and `crew_msg` as anything said.

### 2.2 The answer pointing back

The harness already tells engineers to write `file_path:line_number`. The
renderer turns `path:12` and `path:12-20` in an engineer's bubble into a link
(`.chcode`, mono as code is) when the path has a slash or a known extension; a
worktree's absolute path is cut to its relative one. A tap opens Code at that
line, lit, the thread kept under it (Back returns to it). In a room or Number
One's thread the message's engineer is unknown: `<name>:path:line` is the long
form, and Number One's brief gets one line asking for it. A link to a line that
has moved opens the file at that number and says so if the quoted text is not
there.

As built (slice 6): a room's bubble links as a thread's does, a plain `path:line` to
the sender's worktree when they are an engineer, the long form to anyone's, and
Back from the view is the room (`cod.rm`). Number One's own thread links the long
form, and Back is that thread, not the engineer's. In the deck's chat, a strip of a
frame too small for a file, a link and the Code button leave for the console's own
page at that line (`lcarsDeckCode`, deck.html); the browser's Back returns to the deck.

### 2.3 Following along

**Follow** (a toggle in the head, off by default, kept per device). While on:

1. A tool chip of `Edit` or `Write` in the poll names the file; `tool_line`
   gives a basename only, so it gains `p`, the path relative to the worktree.
   The view goes to that file's diff.
2. When `git.rev` moves, `diff` is fetched and compared in the page with the
   copy on screen, hunk by hunk. A new or changed hunk is marked **"just
   landed"** with a bar in the gutter, kept until the next change (no
   animation: ui-rules, "No entrance motion"), and scrolled to.
3. A scroll or a tap by the captain pauses it: the head says "Paused, 3 new",
   a tap on which jumps to the latest. Reading never moves under his thumb.

As built: one button, `#codfollow`, in the head, beside Chat:

```
| < LT. MENDEZ  WORKING  [FOLLOWING] [CHAT] |   the head, its word the state
...
| line 120  JUST LANDED  async function ... |   the hunk's header row, in words
|| 120 +   const e = t.eng;                 |   a sky bar down the hunk
```

- `p` is set for Edit, MultiEdit, Write and NotebookEdit on a file in a worktree,
  and never for a path `code_refused` names. A chip on a file `changes` does not
  name yet waits for it, which keeps Follow off what git ignores.
- A hunk is known by a hash of its + and - lines, not its numbers (an edit above
  it moves them and lands nothing there), and only the hashes are kept.
- A file first seen has no copy to compare: it opens unlit, at its top, and the
  next edit lights. What the edit changed is in the transcript, but that is
  section 2.3's "where to look", not what landed.
- The pause reads input (a pointer, the wheel, a key, an order), never a scroll
  event, which the view's own scrolling fires too, and Back counts as a move.
  While paused nothing is read: "3 new" counts each file each time it moved, and
  the jump's one read compares across the whole pause. A view opened at a place
  (a link's line, the tour, a commit) starts paused.
- Follow never takes a phone out of the thread, from under the sheet, or off a
  selection (a selection is a pause in any case).

Git is the source of truth, not the transcript. The transcript's edits do hold
patches (`structuredPatch`), but they miss a `sed` through Bash, a subagent's
edits (`isSidechain` is skipped) and the other harnesses; the chip only says
*where to look*. Live Share's follow is the model: tied to a pane, broken by
your own move, and resumed with one tap.

### 2.4 Does he edit himself? Read-only first

Recommendation: **no code editing in the console; direction through the chat.**

- The worktree has one writer. An edit landing under a session mid-turn fails
  its next `Edit` (the file moved) or, worse, is folded into a commit nobody
  described.
- The worktree's rules are the session's: compile after each edit, the suite,
  the fragment. A hand edit from a phone has none of them; "Change this" gets
  them all, and the engineer's answer explains the change in words.
- The routes stay read-only. A write route on the engineer gate turns "shows
  files" into "changes what the server will run", and is a much bigger thing to
  tick.
- The aim he gave is to *see and understand*. Typing code on a phone serves that
  least.

If he wants precise control later: **a suggested change** (slice 6), the
selected lines in an editable box, sent as a fenced block in the same `say`.
The engineer applies it through the usual rules, and there is still no write
route. That is GitHub's suggestion, without the commit button.

As built (slice 6, both ways, and still no write route): **Suggest** on the foot
(`s`) puts the lines picked, 12 at most, in a box; sent, the reference, the old
lines as a quote, the words "A suggested change: …" and a ```` ```suggestion ````
fence. The other way an engineer writes ```` ```suggestion path:lo-hi ```` in an
answer, told so in the brief; their thread draws it as a card with **Approve** and
**Not this**. Approve is a say, "Approved: apply your suggestion for path:lo-hi.",
so the worktree keeps its one writer and the tap gets the compile, the suite and
the fragment; Not this puts the words in the box for a reason. A card knows it was
approved from a later message of the captain's in the thread, so a cold load says
so and the same lines suggested again ask again. Two cards open for the same lines
are answered together, the words naming only the lines: the newest stands.

### 2.5 The seat

Pairing is a conversation; the seat is built for turns. With nobody else
queued it costs nothing: the engineer stays idle in the seat and answers. With
others queued, a question can wait for a whole turn, and each answer hands the
seat on.

- Slice 1: the truth, on the sheet and the bubble: "Waiting for the seat, 2
  ahead". `seat-relieve` exists for the captain's "now", behind a confirmation.
- Slice 4, if he wants it: **a pair hold**, `pair: {name, until}` in the
  `crew_seat` block. While it holds, a turn's end does not hand the seat on.
  Each Ask or Change renews it to 10 minutes on, an hour at most; it shows in
  Queue, and Queue can end it. Others wait longer, which is the price, and his
  to pay. Section 10, question 2.

As built (slice 4): `pair: {name, start, until}` in the block, `pair_renew`,
`pair_end` and `pair_on` in `seat.py`, and the Code view's four says renewing it
through `POST /engineer/queue/pair`. A yield is held too, or an engineer's report
would end the conversation it is part of. What it does not hold: a question left on
screen 30 minutes, a stuck holder, the captain's `seat-relieve`. A hold run out with
others waiting cannot be renewed until the seat has passed, so after the hour the
line is served whatever is asked; the engineer's next Ask queues them like anyone
and starts a new hold only when the seat comes back to them. Nobody waiting, a hold
that lapsed simply starts again: it costs no one. A second engineer's Ask during a
hold is refused, not taken over. A hold's end is seen by the next move, which with
nothing else happening is `reap`'s, every five minutes, so the line may wait up to
that long past `until`.

### 2.6 The tour (slice 2, the captain's pick, 5 Nov)

An engineer's report ends with a section under the line `Tour:`, the brief's
order: the files in reading order, one line each, `path:line - one plain
sentence on what changed and why`. The Tour tab draws the latest one; each stop
is the whole file with its lines lit, under a band with the sentence and Next
stop. It is read from the transcript by `code-tour` (R4), where the report
already is: nothing is stored twice.

- **Which tour.** The newest of the engineer's messages that has a section or
  opens with `Report:` decides: a report with none is "No tour yet", though an
  older one has one, because that one was of other work. The current
  conversation and the last three earlier ones are read, so a /clear after a
  report keeps it.
- **Its words are text from outside.** Drawn through `esc()`, masked as code is;
  a path `code_refused` names is counted as hidden and never named.
- **Ask for a tour** is an ordinary say, as Ask and Change are.

## 3. The routes

Three, all `GET`, read-only, under `EngineerGate` as every engineer route is:
`LCARS_ENGINEER=1`, a loopback peer, the tailnet login, the engineer key. The
limited logins never reach them. Each is one row for the captain's tick.

| # | Tick | Route | Answers | Caps |
|---|---|---|---|---|
| R1 | ☐ | `GET /engineer/<name>/changes?since=<rev>` | `rev`; `{same:true}` if it matches `since`; else the base, `head`, ahead, each changed file (path, status, +/-, committed or not, mtime), the count hidden, the last 50 commits ahead of main (short hash, subject, time) | 500 files, 64 KB |
| R2 | ☐ | `GET /engineer/<name>/diff?path=<p>[&commit=<sha>][&at=<sha>]` | one file's unified diff against the merge base, the worktree included; `commit=`: in that commit alone; `at=`: the branch as of that commit (slice 5). Text, never the whole branch at once | 256 KB, `truncated: true` past it |
| R3 | ☐ | `GET /engineer/<name>/file?path=<p>[&from=<n>&n=<lines>][&rev=<sha>]`, `?list=1` | a window of a file's text: from, lines, total lines, the blob's hash, `ctx` (section 3.4); `list=1`, no path: the names a picker may offer | 1000 lines, 256 KB a window, a line cut at 2000 characters, a file of 8 MB, the list 256 KB |

Slice 2 adds to these, read-only under the same gate: `changes?commit=<sha>`, one
commit's files for the Commits tab (the rows of R1, the same refusals), and **R4**,
`GET /engineer/<name>/tour`, the tour of their latest report (2.6), `{tour: {at,
hidden, stops: [{path, lo, hi, say}]}}` or `{tour: null, reported}`; 40 stops, 400
characters a sentence, the last 64 MB of a transcript.

`<name>`: an engineer with a worktree; Number One and a role have none, a 404.
Verbs fit `EngineerSplit`, which allows no `/` in a verb, so paths travel in
the query. All three go through `EngineerRun` with fixed argv, the way `poll`
does, and print one JSON object: no new send path in C, about 60 lines there.
Exit statuses are the file's: 2 a 400, 4 a 404, 5 a 413 as `image` has it.

### 3.1 The argv

```
engineer.py code-changes <name> <since|->
engineer.py code-diff    <name> <path> <commit|-> <at|->
engineer.py code-file    <name> <path|-> <from> <n> <rev|->
```

Never a shell: `posix_spawn` of python, `subprocess` with a list. Inside, every
git call is

```
git --no-optional-locks --literal-pathspecs -c core.fsmonitor=false
    diff --no-ext-diff --no-textconv --no-color --merge-base <base> -- <path>
```

- `--no-optional-locks` (or `GIT_OPTIONAL_LOCKS=0`): a status in a worktree
  otherwise refreshes the index and can hold `index.lock` just as the engineer
  commits. `git_info` has this fault today, every 1.5 s; slice 1 fixes it.
- `--no-ext-diff --no-textconv`, `core.fsmonitor=false`: a diff must never run a
  program named by config in a tree someone else writes to.
- `--literal-pathspecs` and `--`: a path is a path, `:(...)` and a leading dash
  mean nothing.
- `timeout=10`, a 504-shaped failure rather than a held connection; `nice 10`.

### 3.2 The checks on a path

In C, before argv (as `past` and the image key are checked): at most 512 bytes,
one more read to tell a longer one (as built: the server reads a request target
into 255 characters and cuts the rest silently, so a target of 255 or more is
refused first, and that is the real cap); no NUL (a `%00` in the raw query refused
before `url_decode`); no control character or backslash; not absolute, no
leading dash, no `..` segment. `commit`, `at`, `rev`: hex, 7 to 40. `since`:
hex. `from`, `n`: digits.

In `engineer.py`, the same again and then, in this order:

1. `real = os.path.realpath(join(worktree, rel))` must be under the worktree's
   own realpath plus `/`. A symlink out is refused, not followed; one inside
   is refused by step 4.
2. `rel` must be named by `git ls-files --cached --others --exclude-standard`
   (3 ms): tracked, or new and not ignored. **Anything gitignored does not
   exist here**, which removes `.env`, `lcars.db`, binaries, `resources/` and
   build output with one rule that needs no upkeep. Nothing in `.git/`.
3. Not in the refused list (3.3).
4. `os.open(real, O_RDONLY|O_NOFOLLOW|O_NONBLOCK)`, then `fstat` on that fd:
   a regular file, under the cap, read from the fd, so a swap after the check
   reads the file that was checked or fails. A NUL in the first 8 KB is
   `binary: true`, no text.

`commit`/`at`/`rev` must be an ancestor of the engineer's branch tip
(`merge-base --is-ancestor`), so the routes cannot wander the object store; for
`rev`, `ls-tree` must call the path a blob of mode 100644 or 100755, and steps
2 and 3 hold on it too. A hash a deploy's rebase replaced is a 404; a link
holding one falls back to the file as it is and says so.

### 3.3 Refused whatever git says

Applied to `changes` (counted as hidden, by number), `diff` and `file`, in one
tested function, `code_refused(rel)`, on each path segment, case-folded:

`.env`, `.env.*`, `*.env`; `*.db`, `*.db-*`, `*.sqlite*`, `*.bak`; `*.pem`,
`*.key`, `*.p12`, `*.pfx`, `id_rsa*`, `id_ed25519*`; `.netrc`, `.npmrc`,
`.pypirc`; `*credential*`, `*secret*.json`, `*secret*.env`, `*token*.json`;
`.git`, `.ssh`, `.gnupg`, `.aws`, `.claude`.

This is a net under rule 2, for a file tracked by mistake.
`scripts/testdata/shares/reddit_token.json` is caught and is only a sample: a
false refusal costs a line of "not shown", the other way costs a key. Then the
**text**: what is sent has values of the known shapes masked as `‹hidden›`
(`sk-ant-…`, `ghp_…`, `github_pat_…`, `AKIA…`, `xox.-…`, a PEM's body, and
`KEY=` lines naming `LCARS_*KEY`, `*_PASSWORD`, `*_TOKEN` with a literal
value). That is a last check for a slip, not a boundary. What stops a reader is
the gate, and the engineer behind that gate is already a shell of the captain's
own (`lcars_engineer.h`, Security): these routes add no power over the box,
they keep accidents off a phone. `*.local.*` files are shown: they are his.

### 3.4 Colour

No highlighter is in the page today. **A small line-state colouriser in the
view's own block**: comments, strings, numbers, keywords, for C, JS, Python,
shell, CSS and Markdown, and HTML with its `<style>` and `<script>` handed to
those two. About 150 lines, nothing vendored, no new file, nothing for `sw.js`.
It colours by line, carrying one word of state (in a comment, in a string, in
which language), so only lines on screen are ever coloured. A window opened in
the middle of `index.html` needs that word for its first line: R3 answers it
as `ctx`, from one regex pass over the text before the window (68 ms for
2.2 MB, measured). A wrong `ctx` is wrong colour, never wrong text. Not
highlight.js, which tokenises a whole text and so wants all 2.9 MB, nor Shiki,
with its grammars and wasm: this page holds a Secret entry's plaintext, and the
fewer vendored scripts in it the better.

Colours are tokens (ui-rules, "No colour literals outside :root"): `--syn-kw`,
`--syn-str`, `--syn-com`, `--syn-num` on the audit's contrast list at 4.5:1 on
the black field, plus `--diff-add` and `--diff-del` on the alpha ladders, and
the theme work (theming.md) maps them. Warm for structure, cool for data, as the
brief has it.

## 4. The classified block, the CSP and sw.js

**None of the three is touched.** The deploy's "CLASSIFIED:" flag should stay
silent for every slice; if one raises it, stop and ask why.

- **The classified block**: no change. The journal is not in a worktree, and
  the view reads no entry but `no1_review`.
- **The CSP** (`csp` block): no change. Everything is `connect-src 'self'` or the
  configured base; no new host, no image, nothing from a CDN.
- **`sw.js`**: no change, and none needed. `/engineer/…` is outside the worker's
  scope (`/ui/`), so its fetch handler returns at the scope test and nothing of
  it reaches the cache. Nothing is added to `SHELL`, so `CACHE` stays.
  The view's url has no extension, so it is a console route.

What the design owes them instead:

- **Code is text from outside** (ui-rules, "Text from outside"). This page holds
  a Secret entry's plaintext, and a file can hold `<img onerror=…>`. Every line
  goes through `esc()` before the colouriser's spans, and the spans are the
  only markup; the page never sets a file's text as HTML or as an attribute.
  A check: a file of such lines drawn inert.
- **Nothing is kept.** Code lives in the view's memory while it is up: no
  localStorage, no IndexedDB, no mirror, no Cache Storage. `fetch` with
  `cache: "no-store"`, because `SendJSON` sends no `Cache-Control` and the
  answer must not rest in the HTTP cache. The key goes as the usual header.
  A check: after a session of the view, storage holds none of a planted string,
  as `classified_ui.py` scans for its words.

## 5. Voice orders and feedback

Every control has a `VCMDS` line calling what the button calls, with a `KEYS`
entry and a palette row where it has a key (collisions to `vMatch` when built;
`I` and `Z` are free as global keys, and the view's keys are its own while up).

| Order (aliases when built) | Calls | Key in the view |
|---|---|---|
| "show the code", "show Mendez's changes" | `openCode(name)` (the thread's engineer, else the picker) | `I` |
| "show the changes" / "show the file" / "show the commits" / "show the tour" | `codTab` | `1` `2` `3` `4` |
| "next stop" / "previous stop" | `codStopStep` | `.` `,` |
| "ask for a tour" | `codTourAsk` | |
| "next file" / "previous file" | `codeStep` | `]` `[` |
| "next change" / "previous change" | `codeHunk` | `n` `p` |
| "go to line 120" | `codeGoto` | `g` |
| "find in file …" | `codeFind` | `/` |
| "select lines 120 to 130" | `codeSelect` | Shift+↑↓ |
| "ask about this", "ask about line 120" | `codeAsk` (the sheet, dictation on) | `a` |
| "change this", "change line 120" | `codeChange` | `c` |
| "follow along" / "stop following" | `codFollow` | `f` |
| "show the review" / "back to the latest" | `codReviewPin` | `r` |
| "suggest a change", "suggest line 120" | `codAsk("suggest")` | `s` |
| "approve the suggestion" / "turn down the suggestion" | `codSugOrder` | |
| "copy the reference" | `codeCopyRef` (the `path:line` to the clipboard) | `y` |

The order's words are said into the sheet, then "send it", as the chats do.

Feedback, on chat.md 3's table:

| Act | At once, no network | Later |
|---|---|---|
| Tap a file row | `.pressing`, the step opens with its head and any copy held, status "…" | the diff replaces it; a failure in the pane, with Retry |
| Tap a line | lit, the bar up, same frame | none needed |
| − or + | the range moves, same frame | |
| Ask / Change | the sheet up with the quote and the keyboard | |
| Send | the sheet closes to a foot strip "Sending…", the bubble in the thread | "With Mendez" / "Waiting for the seat, 2 ahead" / "Not sent, Retry" with the text back in the sheet |
| Answer lands | the strip reads "Mendez answered", a tap opens it | |
| Follow | the toggle lit, "Following" in the head | the next landed hunk |
| A link in a bubble | `.pressing`, Code up with the target's name, status "…" | the line lit |
| Go to line | the number in the head at once, the row's place held | the window lands |

A drag's tap (ui-rules, "Every drag has a button"): a native selection's is the
tap on a line and − +. New rows in that file. Tap targets: a code line is about
20px tall, so the lines are not controls: one delegated tap on the pane, listed
in `targets.py`'s `SHORT` with why, and every control after it (− + and the two
buttons) 44px. A new section in ui-rules.md, "The code view", holds the sizes
and the tokens, with its check, before the view is built. New classes are
`.cd*` in `MONO_OK`; the head and rows use `.chpane`, `.pill`, `.dlg`, `.empty`.

## 6. Where its state lives

| State | Lives in | Why |
|---|---|---|
| The code | the worktree, read when asked | never copied, journal or device |
| The conversation, quotes included | the transcript and `crew_msg`, as today | a quote is at most 12 lines of code |
| Number One's review | a `no1_review` entry (Number One's login, its own kind): `review:: <name> <sha>`, then the verdict | the captain's rule; he can read and edit it. The page has it in memory: no route |
| The pair hold | the `crew_seat` entry's JSON block | where the seat's state lives, and he can edit it there |
| Follow on or off, wrap | `lcars.code` in localStorage, a preference, never code | how this phone reads; nothing to share |
| Which file and line | the url | Back and a shared link work |

No new table, no new file. A "viewed" mark per file and notes pinned to lines
are left out: both need a reason past what the chat gives, and both are entries
if they come (`code:: <name> <path>:<line> <sha>`, section 9).

**The box.** Light reads as in 1.5: nothing here is a heavy job, none takes the
line or `cores.lock`, and a page left open costs what an open thread does.
There is no daemon, no watcher, no inotify and no websocket: a poll that already
exists, plus one Python start when something moved. Memory: one Python for
under a second, and a 256 KB buffer. A real cost sits elsewhere: **each Ask is a
turn of Claude**, and in a full line it moves the seat, which is section 2.5.

## 7. The slices

Estimates are my own working minutes to a report, by the record's scale (a fix
2 to 6, a feature 10 to 30), and exclude the waits on the job line.

| # | Slice | Gives him | Estimate |
|---|---|---|---|
| 1 | R1, R2, R3 and their tests; `git.rev` in the poll; the Code view (CHANGES, a file's diff, the whole file in colour, one engineer); tap a line, − +; **Ask about this** and **Change this**; the doors, orders, keys; the manual; `git_info`'s lock fixed | the live diff and the file, and asking about them | 45 min |
| 2 | Lines in answers tappable; COMMITS drawn (R1 has them already) | the conversation pointing at the code | 15 min |
| 3 | Follow: `p` on the tool chip, hunks compared, just landed, paused | watching it land | 20 min |
| 4 | The pair hold, if he wants it | a real back and forth in a full line | 15 min |
| 5 | Number One's review: `no1_review`, `no1.py crew diff` writing it once per head, the band, `at=` | what Number One is reading | 20 min |
| 6 | Suggested change; `<name>:path:line` in rooms; the deck's chat links out to the console | the rest | 20 min |

Slice 1 alone is useful, and each later one stands on its own. Its tests:
`scripts/test_code.py` (the verbs on a scratch repo: every refusal in 3.2 and
3.3, a symlink out, a FIFO, a renamed path, an ignored file, untracked files,
a non-UTF-8 byte, the caps, a commit off the branch, no lock taken);
`test/code.py` (the routes on a scratch server with a stand-in script: the gate,
the C checks, every status); `tests.js` (quote building, the colouriser, inert
text); `targets.py`, `axe.py`, `keyboard.py` and `buttons.py` lines for the
view; `test/back.py` for Back from a step; a `test/changed.py` section. With
index.html moved, the full `run.sh` and `live-suite` before a deploy, and the
builder does not grade: a fresh reviewer gets ui-rules.md, the diff and
screenshots at 393 and 1280. "Not checked on an iPhone" until he has.

## 8. What other tools do

GitHub's review gives the gesture and the words: click a line number, then
shift-click or drag for a range, and a suggestion block for exact text, with a
"Viewed" mark that clears itself when the file changes [1]. Copilot's inline
chat shows that a selection is the scope of the question, and that a result is
reviewed as an inline diff with Keep or Undo [2]; Cursor splits the same act in
two, a selection added to chat and an inline edit of it, which is our Ask and
Change [3]. Claude Code's extension passes a plain reference, `@app.ts#5-10`,
and has the model read the lines, and withholds selected text from gitignored
files, keeping only the path [4]: hence a reference first, and rule 3.2.2. Live
Share gives following: tied to an editor group so you can follow in one and
wander in another, with read-only sessions as a stated mode [5][6] (it is in
maintenance now, so the idea, not the tool, is what to take). What none of them
is built for: a phone, an agent with its own turn, and the seat.

1. [GitHub: reviewing proposed changes in a pull request](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/reviewing-proposed-changes-in-a-pull-request)
2. [VS Code: inline chat](https://code.visualstudio.com/docs/copilot/chat/inline-chat)
3. [Cursor: keyboard shortcuts](https://cursor.com/docs/reference/keyboard-shortcuts)
4. [Claude Code in VS Code](https://code.claude.com/docs/en/vs-code)
5. [Live Share: coedit, follow and focus](https://learn.microsoft.com/en-au/visualstudio/liveshare/use/coedit-follow-focus-visual-studio-code)
6. [Live Share: share a project and join a session](https://learn.microsoft.com/en-us/visualstudio/liveshare/use/share-project-join-session-visual-studio-code)

## 9. Left out, on purpose

Editing in the console (2.4). A split diff. Search across the tree (a fourth
route; `grep` with a user's pattern wants its own limits, and "Mendez, where is
X?" works today). Line notes and Viewed marks (section 6). A terminal or the
test output in the view. A push channel: at 1.5 s a poll is under a Claude
edit's own pace.

## 10. For the captain

1. **The three routes**: tick R1, R2, R3 (section 3)? *Recommended: all three;
   R3 is the one that matters most and the most checked.*
2. **The pair hold** (2.5): may a pairing engineer keep the seat past a turn's
   end while others wait, 10 minutes at a time, an hour at most? *Recommended:
   yes, as slice 4, once slice 1 has shown how often the seat gets in the way.*
3. **Read-only** (2.4): no code editing by hand in the console, direction
   through the chat? *Recommended: yes, with suggested changes in slice 6.*
4. **Number One's review as entries** (1.3): a `no1_review` row once per
   branch head? *Recommended: yes, so the review is yours to read.*
5. **Slice 1's scope**: include Change this beside Ask? *Recommended: yes: it is
   the same `say` with one other line, and "direct changes" is in your order.*
