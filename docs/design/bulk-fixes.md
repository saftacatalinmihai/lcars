# Bulk data fixes, with the captain's consent - design

The captain's order (2026-11-15, through Number One, room bulk-fixes):
"I may want some rewrite for every entry to rename. It's kind for things
like that so I want an engineer to be able with my explicit consent to
generate a script and then give me the script to run it or tell it to run
but with my consent."

The steward (`scripts/steward.py`) makes one change to one entry per call,
each recorded as a `crew_fix` with its Undo. This is its big brother: a
plan that changes many rows at once, shown to him in full before it runs,
run only on his tick, and undone as one. **Design only; nothing here is
built.** Every kind, name and value below is made up.

## 0. What is there today

- **The steward's path** (`crew_notes.apply_change`): a fresh `GET` of the
  row, its `last_modified_at_utc` sent as the write's `if_modified` (a row
  that moved since is the server's 412, never overwritten), the captain's
  kinds only, nothing written into a row changed under `QUIET` (20 s) ago,
  no `@role` line put into his text, then a `crew_fix` entry (the crew's
  login) with the old value, the new and a `crew-changes` fence the page's
  Undo reads.
- **The gate that counts** is the server's: `StewardAllowed` and
  `StewardMayWriteKind` in `lcars_logins.h`. The steward may PATCH or
  DELETE (soft) a row of the captain's with `if_modified`, may move a row's
  kind only to a kind of his, and never touches a limited login's kinds
  (`crew_*`, `no1_*`, `task_crew`, ...), the `imported` role's frozen
  kinds, the `settings` kind, `social_post` or `crew_instruction`.
- **No bulk route**: `lcars_http.h` has none. A request body is capped at
  512 KB (`HTTP_MAX_BODY_BYTES`), a list at 1000 rows (`HTTP_MAX_LIMIT`),
  and each request has a 1 MB arena: a bulk write through the API is many
  requests, never one.
- **The one direct-SQL script**, `scripts/db-prune.py`: dry run by default
  (the file opened `mode=ro`), `--apply` in one `BEGIN IMMEDIATE` with a
  30 s busy timeout, refused when `/health` does not answer, side tables
  found in `sqlite_master` by their `entry_id` column, one JSON line per
  run in `prune.jsonl`. The server watches the file (`GET /events`), so
  open pages hear of a write made beside it.
- **Vectors follow the stamp**: the embedder re-embeds any row whose
  `last_modified_at_utc` differs from its vector's `source_modified`
  (`lcars_embed.h`, `EmbedIndexBatch`), and never a Secret row. A text
  rewrite through the API therefore re-embeds itself; nothing to invalidate.
- **Secret rows**: a limited login (the steward among them) reads a
  Secret row as its placeholder (kind, dates, done), may not append to or
  retitle it (409), and writes only an `lcs1` envelope into its text
  (confidential-entries.md, the table of writes).
- **The deny lists**: an engineer's permissions refuse any direct write
  to an SQLite file (`sqlite3`, `cp`, `mv`, a redirect) and
  `db-prune.py --apply`; Number One's guard (`no1_denies`) the same and
  more. `db-swap.sh`, `db-filter.sh` and `db-slots.sh` are the captain's
  hand only.

### The measurement (2026-11-15)

A scratch release build on the VPS (4 cores), a copy of `test/synth.py`'s
4000-row synthetic journal, the embedder off, one kept-alive connection,
moving 500 rows of one kind to another:

| path | per row | rows a minute |
|---|---|---|
| steward: GET, PATCH with `if_modified`, a `crew_fix` per row | ~150 ms | **~405** |
| steward: GET, PATCH with `if_modified`, one record at the end | ~95 ms | **~630** |
| direct SQL, one `UPDATE ... WHERE id IN (...)` in one transaction | 100 rows in 6 ms | ~1,000,000 |

A stale `if_modified` was answered 412, as the steward relies on. The live
journal has the embedder on and more rows; expect the same order: **a few
thousand rows in under ten minutes through the API**.

## 1. The two paths

**(a) Through the API, the steward's rules - the default, and slice 1's
only path.** One fresh read and one guarded PATCH per row, with the
steward login, so the server's gate is the gate: no exception for a bulk
run, no new route. A row that moved is a 412 and left alone, a row being
edited (under `QUIET`) is skipped and listed, a kind the steward may not
write is refused by the server whatever the plan says. 4000 rows take
about 7-10 minutes, which no realistic rename of his makes too slow. It
runs in chunks of 100 with a one-second pause between them, so open pages'
`/events` syncs coalesce rather than chase every row. *Reason: it is the
path every safety rule already lives on, measured fast enough.*

The record is **one batch record, not a `crew_fix` per row** (a thousand
records would double a small journal and bury the fixes he reads): a
`crew_fix` entry with `op:: bulk` (section 4), which also makes the run a
third faster.

**(b) Direct SQL in one transaction - designed, not in slice 1; built only
when a real case needs it.** It is for what (a) cannot reach: a frozen
import's kind (an `imported` role kind), a field the API refuses, or tens
of thousands of rows. Its rules, when it is built:

- **Who runs it: the captain, by hand.** The line is in the ask (section
  2); no engineer and never Number One runs it, so both deny lists stay
  exactly as they are. *Reason: the deny lists exist because a direct
  write to the journal is the one thing no session may do; his own hand is
  the only one outside them.*
- **The backup first**, by SQLite's online backup API (consistent under
  WAL, the server running), to
  `~/lcars-backups/fixes/<YYYY-MM-DD>-<slug>-<plan8>.db` on the VPS's own
  disk, refused when free space is under three times the journal's size;
  kept **14 days**, then deleted by the next fix run (housekeeping's
  never-touch list names journals, and keeps doing so). Restoring it is
  the captain's, by hand, as a swap is (the server stopped, the file put
  back, every write since lost): a last resort, never the Undo.
- **The server**: as db-prune.py - refused when `/health` does not answer
  or a deploy holds its lock; one `BEGIN IMMEDIATE`, busy timeout 30 s;
  every row touched gets a new `last_modified_at_utc`, so the pages'
  mirrors and `GET /events` see it (a row changed under an old stamp would
  never reach a mirror).
- **Side tables**: a kind-only change sets the row's
  `entry_embeddings.source_modified` to the new stamp in the same
  transaction (the text is unchanged, so 4000 rows are not re-embedded); a
  text rewrite leaves it, and the indexer re-embeds by the stale stamp. A
  kind moved off the task role's kind takes its rows out of CalDAV's
  Reminders (`caldav_tasks`): the plan must name that as a line he ticks.
  Any other table with an `entry_id` column (found as db-prune.py finds
  them) is listed in the dry run, and the plan refuses to run while one it
  does not name holds rows of the batch.
- **Secret rows**: a `WHERE ifnull(classification, 0) = 0` on every text
  rewrite; counted, never read.
- **The record**: the same one batch record as (a), written through the
  API with the crew login after the commit, so the Undo is the same for
  both paths.

## 2. The consent gate

The heart of it: **nothing is written without a tick the engineer cannot
make for him.**

1. **The dry run, always first.** `scripts/fixes/<plan>.py` with no flag
   reads the journal through the API (the steward login, read-only) and
   writes nothing. It publishes a report (`report.py publish`): the
   plan's one-line purpose; counts per kind; every id it would touch (an
   appendix); a sample of ten before/after pairs (title and the changed
   lines only, never a whole text); the rows it would skip and why (being
   edited, a kind the steward may not write); side effects (CalDAV, a
   kind's role); the time it will take; and the **plan hash**. **Secret
   rows are counted, never quoted**: no title, no text, no line of one in
   the report, a log or the record - only their ids and the count.
2. **The plan hash**: sha256 of the plan file's bytes, the sorted list of
   `(id, last_modified_at_utc, new value)` the dry run found. A changed
   plan, or a row changed since, gives another hash: the consent is void.
3. **The ask**: the engineer reports to Number One with the report's
   link; Number One writes the ask (`task_no1`, the questions.md shape)
   with a line `fix:: <plan hash> report #<id>`. Open questions draws it
   as a Fixes card (section 7).
4. **The tick is a `fix_consent` entry, written by his page.** Run on the
   card writes `{kind: fix_consent, content: plan:: <hash>, report:: #id,
   ask:: #id, how:: engineer|captain}` and answers the ask. **The gate:**
   `fix_consent` joins `IsPatchKind` in `lcars_http.h`, so it is written
   only by the owner's login with `X-LCARS-Client` (his pages), never by
   the steward, the crew or Number One. *Reason: an answer in `task_no1`
   is Number One's own kind, and a `task_crew` the crew's: either could
   forge its own consent; a patch kind is the one kind only his pages
   write.* The page's write has no other effect; it is the token.
5. **The apply** (`--apply --consent <id>`) refuses unless: the consent
   entry is a live `fix_consent`, newer than the report, under 24 hours
   old, its hash equal to the plan's recomputed now (the plan file
   byte-equal, every row still at its dry-run stamp but a few, section 5),
   and no `crew_fix` record already names it (one consent, one run).
6. **Two ways to run, both on that one consent:**
   - *He runs it himself*: the card shows the one line,
     `python3 ~/lcars/scripts/fixes/2026-11-16-workout-training.py --apply --consent 9123`,
     for him to paste (`how:: captain`).
   - *"Run it"*: Number One sees the answered ask (`how:: engineer`) and
     orders the plan's engineer to run that line once, from the live
     checkout's copy; the engineer's report gives the record's id.
   Both are logged: Number One's `no1_log` line for the order, the batch
   record naming the consent, and one JSON line per run in
   `$LCARS_ENG_STATE/fixes.jsonl` (ids and counts, no text), as
   `prune.jsonl`.
7. **Who may run it**: any engineer, with its own worktree as the
   steward's `who` (the record names it). Number One never: its guard's
   deny list stays as it is, and its only part is the order and the ask.

## 3. Where the scripts live

**Recommended: `scripts/fixes/<YYYY-MM-DD>-<slug>.py` in the repo,
reviewed in a diff and deployed before its apply.** The dry run may run
from the worktree (it writes nothing); the apply refuses unless it is the
live checkout's file, at its HEAD, byte-equal to the hashed one. *Reason:
the consent then names reviewed code, and Number One's review is the
second pair of eyes on a write to his whole journal; the research folder
is faster but unreviewed, and a file there can change under a hash.* The
cost is a deploy (scripts only, a few minutes) before the dry run he
sees. **`scripts/fixes/` joins `export-public.py`'s `EXCLUDE`**: a plan
names his kinds and values, and the repo is public.

**A common library, `scripts/fixes.py`**, so a fix is a 20-line plan:

```python
#!/usr/bin/env python3
"""Rename the kind workout to training, every row of it."""
import fixes

PLAN = fixes.Plan(
    slug="workout-training",
    purpose="the kind workout renamed training",
    kinds=["workout"],                 # what is read; the only kinds touched
)

@PLAN.change
def change(row):
    return {"kind": "training"}        # a PATCH's fields, or None to leave it

if __name__ == "__main__":
    fixes.main(PLAN)                   # dry run | --apply --consent ID | --undo REC --consent ID
```

`fixes.py` holds the rest: the read (by kind, in pages of 1000), the
hash, the report and its publish, the consent check, the chunked apply
through `crew_notes.apply_change` (its fresh read, 412, `QUIET`, its
refusals), the batch record, the undo, the log line, and the safety rules
below. Its test, `scripts/test_fixes.py`, runs on `test/synth.py`'s
journal behind a scratch build, never on the live file.

## 4. The undo

**One record per batch, undone as one, with a per-row fallback.**

- **The record**: a `crew_fix` entry (the crew's kind: the steward cannot
  edit it), `op:: bulk`, `entry::` none, `value_int` the consent's id,
  holding the words (counts, the report's link, who, when) and a
  `crew-changes` fence of one JSON line per row as the steward writes
  them (`set` with `old` and `new`, `replace` with `old_text` and
  `text`), each with `after`, the row's stamp once written. A rename's
  line is ~80 bytes, so ~5000 rows fit one entry under the 512 KB body;
  past ~400 KB the record continues in parts (`part:: 2/5`, one batch id).
- **What he taps**: Undo on the batch's card (the Fixes card, and the
  `crew_fix` entry in the reader), which writes a `fix_consent` with
  `op:: undo` - a bulk undo is a bulk write, so it takes his tick too -
  and Number One orders it run (`--undo <record> --consent <id>`), or he
  runs the line himself. Each row is put back with `if_modified` = its
  `after`: a row he edited since is a 412, left as it is and listed ("12
  changed since: left as they are"), as the planner's Undo says.
- **Per row**: a batch of up to 50 rows also gets the page's existing
  per-change Undo from the fence (the crew notes' cards). Above 50, only
  the batch's: 4000 PATCHes from a phone are not a tap.
- **How long**: the record is a journal entry and stays; Undo is offered
  for **30 days** (after that rows have moved on, and a restore by hand
  from the record is an engineer's job on his word). Path (b)'s backup
  file: 14 days (section 1).

## 5. Safety rules, written into `fixes.py`

1. **Never the crew's kinds, a limited login's, the frozen imports,
   `settings`, `social_post`, `crew_instruction` or a patch kind.**
   Path (a) cannot: the server's gate refuses them. A plan that names one
   is refused at its dry run, with the reason. They become possible only
   through path (b), when it is built, each as its own line in the plan
   and the report that he ticks on the card.
2. **The task role's kind** (CalDAV's), a kind moved onto or off it: its
   own line, ticked.
3. **Not mid-deploy**: refused while a deploy holds its lock
   (`engineer.py deploy-status`) or `/health` does not answer, asked again
   before each chunk; a run stopped there says how far it got, and its
   record holds what was done (a second `--apply` on the same consent
   finishes the rest, the only reuse allowed).
4. **The set is the dry run's**: the apply touches only the ids the
   consent's hash covers. A new row that would match is reported ("3 new
   rows match since the dry run: not touched; a new plan") and never
   written. If more than **2% of the listed rows, or 5, whichever is
   more**, moved since the dry run, the whole apply is refused before its
   first write: the plan is stale, dry-run it again.
5. **`QUIET`**: no row changed in the last 20 s is written (he may be
   typing in it); a text rewrite also skips any row whose stamp is past
   the dry run's (the 412 does that by construction).
6. **Secret rows**: a kind or date change may touch them (metadata, if
   the server's envelope rule lets a kind-only PATCH through - slice 1's
   test decides, and the plan refuses them if not); a text rewrite never.
   Counted in the report, never quoted, and no text in any log line.
7. **A cap**: 20,000 rows a plan in slice 1.

## 6. The worked examples (made-up kinds)

### A kind renamed: `workout` to `training`

**The dry run** (`python3 scripts/fixes/2026-11-16-workout-training.py`),
its report:

```
FIX · workout-training · plan 3f9a21c0
The kind workout renamed training, every row of it.
Rows: 1,240 workout -> training (3 of them Secret: kind only, never read)
Skipped: 0 · Being edited: 0 · New kind: training (no rows today)
Side effects: none (not the task kind; vectors untouched: the text is not)
Time: about 3 minutes through the steward (400 rows a minute)
Sample: #4410 "Morning run" workout -> training
        #4418 "Rowing, easy" workout -> training   (8 more)
All 1,240 ids: appendix
```

**The tick**: the card in Open questions, "Fix: workout renamed training
· 1,240 rows · 3 Secret", the report's link, and **Run** (an engineer
runs it), **Run it myself** (the line shown, copy), **Reject**. A tap on
Run writes the `fix_consent` and answers the ask.

**What runs**: the apply checks the consent and the hash, then 13 chunks
of 100: for each row the fresh read, `PATCH {kind: training,
if_modified}`, 1,240 times. Then the batch record: "obrien renamed
workout training on 1,240 rows (1,238 done, 2 being edited: #4502,
#4507)".

**The undo**: Undo on the record, a tick, and each row put back to
`workout` with `if_modified` = its `after`; a row he retitled since is
listed and left as `training`.

### A text rewrite: a property line in every entry that carries it

A plan whose change is `row.content.replace("area:: garden", "area::
yard")` on the kinds `idea` and `page`, for rows whose text holds the
line. The dry run's sample shows the changed lines only:

```
#5120 "Seed order"   - area:: garden   + area:: yard
Rows: 212 (idea 150, page 62) · 4 Secret: not touched (sealed)
Vectors: 212 re-embedded by the indexer after the run (~2 minutes)
```

What runs is a `replace` per row (the steward's own, with its `@role`
check), and its record holds each row's `old_text`, so the undo puts each
whole text back where the row is still as written.

## 7. The console

Slice 2, and nothing else on the console:

- **A Fixes card in Open questions** (`openQuestions`), for an ask with a
  `fix::` line: the plan's purpose, the counts, the Secret count, the
  report's link, any line to tick (section 5's 1 and 2), and **Run /
  Run it myself / Reject**; after the run, the record's counts and
  **Undo** (30 days). Run writes the `fix_consent` and shows "consent
  given · waiting for the run" at once (the standing rule's feedback);
  the record's arrival turns it to "done · 1,238 of 1,240".
- **The dry-run report** is a report entry like any other (Reports).
- **Voice**: "show the fixes" opens the card, "reject the fix" rejects
  it; **Run takes a tap** (Q6).

## 8. Slices

Every test on `test/synth.py`'s journal behind a scratch build; never the
live file.

| slice | what | tests | estimate | his to tick |
|---|---|---|---|---|
| 1 | `fixes.py` and path (a): the dry run and its report, the hash, the consent check, the chunked apply, the batch record, the undo, `fixes.jsonl`; `fix_consent` in `IsPatchKind` (`lcars_http.h`); `scripts/fixes/` in `EXCLUDE`; a line in the engineers' brief (`engineer.py`) on how | `scripts/test_fixes.py` (~20 s: a rename and a text rewrite on synth, the 412, `QUIET`, the stale-plan refusal, a forged consent from each limited login refused by the server, a reused consent, the undo with a row edited since, no Secret text in the report or log); `test/logins.py` (the `fix_consent` gate) | 30 min | the gate, the 2%/5 rule, the 24 h and 30-day windows |
| 2 | the Fixes card, Run / Run it myself / Reject, Undo; the voice lines; the manual's page | `test/questions_ui.py` (the card at 393x852, Run's write with `X-LCARS-Client`, Reject, Undo), the behaviour suite, `run.sh` in full | 30 min | the card's wording, Q6 |
| 3 | path (b), only for a named case: the backup, the transaction, the side tables, the captain's line | a `test_fixes.py --sql` stage on scratch copies (the backup restored byte-equal, the vectors' `source_modified`, CalDAV's rows, refused mid-deploy) | 30 min | whether to build it at all |

## 9. Questions for the captain

1. **The default path**: through the API under the steward's rules (~400
   rows a minute measured), direct SQL only for a named case, by your hand.
   *Recommended: yes - every safety rule already lives on that path.*
2. **The consent token**: a `fix_consent` entry only your pages can write
   (a one-line addition to the patch kinds), hashed to the plan, 24 hours,
   one run. *Recommended: yes - an answer in an ask could be forged by the
   login whose ask it is.*
3. **Where plans live**: in the repo under `scripts/fixes/`, reviewed and
   deployed before the apply, and kept out of the public export.
   *Recommended: yes - you then consent to reviewed code.*
4. **The record and the undo**: one record a batch, Undo as one batch
   with its own tick, per-row Undo too for up to 50 rows, offered 30 days.
   *Recommended: yes.*
5. **The stale-plan rule**: refuse the whole apply when more than 2% (or
   5) of the rows moved since the dry run; new matches never touched.
   *Recommended: yes.*
6. **Run by voice**: Reject and opening the card by voice, Run by a tap
   only. *Recommended: a tap - a misheard "run" should never rewrite a
   thousand entries.* (The console's rule is a voice order for every
   feature: this would be its named exception.)
7. **Path (b)**: designed and not built until you name a case that needs
   it (a frozen import's kind, tens of thousands of rows). *Recommended:
   wait.*
8. **Who runs on "run it"**: the plan's engineer, ordered once by Number
   One; Number One itself never. *Recommended: yes.*
