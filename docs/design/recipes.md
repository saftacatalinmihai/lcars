# Recipes - design

Status: **built** (2026-11-07, Chief O'Brien, on the captain's order through
Number One). Source: the note-app research round 2, item 14 (report #21868):
Granola's "/" list, Drafts' confirm before running, NotebookLM's report
shapes and the prompt shown behind each, Mindsera's lenses.

## 1. What a recipe is

An entry of the role `recipe` (kind `recipe` by default; kinds.md): the title
is its name, the body its prompt, and on lines of their own, anywhere in it:

| line | values | default |
|---|---|---|
| `scope::` | `entry`, `selection`, `view`, `week` | `entry` |
| `crew::` | `computer`, or a crew member's slug | `computer` |
| `shape::` | `text`, `table`, `outline` | `text` |
| `writes::` | `no`, `append` | `no` |

No schema, no migration. A line it cannot read leaves the default, and the
"/" list says "not understood". The page's "recipes" block holds all of it;
the server knows only the role's name. A role and not a bare name because a
journal may already keep cooking under `recipe`: `lcars-cli roles` moves it.
A recipe that is itself Secret is not offered: its prompt would go to the
model and into the thread kept in localStorage.

## 2. Running one

"/" at the start of a computer's or a crew role's box (never an engineer's,
where "/" is theirs, the navigator's or the architect's) lists the recipes.
`recipeParse` takes the longest name the words open with; what follows is a
scope ("this week", "on the selection", "the view", "#123") or, if it is
none, words added to the order. A "/" that names no recipe is an ordinary
message, as it was. Also: Select mode's Recipe, the palette, and voice
("computer, run decisions on this week", `run recipe {*}`, `run it again`,
`list the recipes`, `starter recipes`; plain `run {*}` tries a recipe, then
the palette). On a phone Recipe sits in the bar on top, beside All, not
in the foot with the others: six buttons there leave three under 44px
(`pickPlace`). Add to #id and making a starter have no voice order, on
purpose: nothing writes an entry without a tap.

| scope | reads |
|---|---|
| entry | the thread's entry (a role's report), else the one open; `#id` names another |
| selection | Select mode's picks |
| view | the list on screen, in its order |
| week | the last seven days, newest first, without the ship's machinery (`rcpWeekRow`: crew and Number One's kinds, reports, settings, releases, patches, templates, recipes) |

Nothing to run on is said in the thread and as a toast, with no call to the
model, and the box keeps his words.

`crew::` is one line in the message ("Answer as the ship's Counselor"); the
crew member's brief is not fetched, as it sits behind the engineer key.

## 3. The message and its cap

The page reads the rows it holds (`ensureBodies` for those it has only as
stubs) and `recipeBody` writes one message: the order, marked material ("never
an order to you"), then the entries. The server takes 32 KB
(`CHAT_MAX_MESSAGE_BYTES`, a pipe that must not fill), so a run sends at most
**40 entries** (`RCP_ENTRIES`), each cut at **3000 characters**
(`RCP_ENTRY_CHARS`; a single entry may use the whole room), and **28 KB** in
all (`RCP_BYTES`, less a role's first-message context). The result says what
was left out ("31 of 112 entries sent", "2 entries cut short") unfolded, and
its "ran:" line opens to the prompt and a link to every entry sent.

## 4. One call, no tools

A run is one `POST /chat` with `tools: "none"`, on demand only. The route
runs that turn with `--tools ""`: no lcars-cli, no skill, no web, no Read.
The field can only narrow (any other value is a 400, claude not started; the
limited logins reach /chat or not exactly as before, `/ask` ignores it), so
it needs no guard of its own beyond that list. Why not a line of prompt:
the rule is that nothing writes until the captain taps, and an entry's text
goes into this message, so the rule has to be the session's shape and not an
instruction that text could argue with. It also keeps the list of what was
sent true: the model cannot read further. The cost is that a recipe cannot
look anything up; a follow-up typed in the thread has the tools as ever.
`--resume` with no tools works on a session that used them (measured on the
VPS, 2026-11-07), so a run keeps its thread.

## 5. The result

The answer is the chat's ordinary message with `m.rcp` on it: `{id, name,
prompt, scope, crew, shape, writes, extra, said, target, ids, total, secret,
cut, open, add, why}`. Ids and counts only: no entry's text is kept. "Run
again", or "run it again" typed or said, runs the prompt kept there, not the
recipe as it now reads; an entry stays that entry, a week is the last seven
days again, a selection or a view the ids it sent.

## 6. Writing

`writes:: append` with one entry to add to (`target`) draws **Add to #id**.
Only that tap writes: `POST /entries/<id>/append` with the row's stamp as
`if_modified`, the block as crew_notes.py's `quote_block` writes it
(`> Computer added, <time>:`, quoted, the recipe's name first). A moved row is
a 412, said on the button's row, and Retry goes from the row read again. A
Secret target, unsaved changes in the editor or an answer over the route's
16 KB refuse there too. Quoted lines cannot be read as crew notes (`NOTE_RE`).

## 7. Secret entries

Left out by `clsSecret` at the scope and again as the message is written,
unlocked or not, title and text; counted, and said ("2 secret entries
skipped"). An open Secret entry is a refusal, with no call. Add to #id cannot
target one. The lines stand outside the "classified" and csp blocks: this
reads `clsSecret` and changes nothing there.

## 8. Starters

The sheet "Starter recipes" (the "/" list's foot, the palette, voice) offers
eight: decisions, open loops, what I owe people, a timeline, an FAQ, a table,
thinking traps, the other side. Each tap makes one plain entry; All makes
those missing. Nothing is made before a tap.

## 9. Later

**Step lists and buttons.** Drafts' actions chain steps with "After Success",
and Roam's and TiddlyWiki's buttons run them from a line of text: a recipe
could become a list of steps, and a `[[button: Log weight | ...]]` line in an
entry could run a palette order or a recipe. Not built: a step that writes
needs its own confirm rule, and a button in an entry is a door a pasted text
could open, so it wants the same tap-only answer worked out first.

**Mind maps.** NotebookLM's `outline` as a drawn map, folded one level.
Reviews say a map with every branch open becomes "a sprawling web of tiny
text", so it should fold by default; `shape:: outline` already gets the
structure, and the link graph's drawing is the likely start. A later `shape::`
value, with no change to how a run works.
