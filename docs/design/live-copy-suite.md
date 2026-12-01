# The behaviour suite on a copy of the live journal

Status: **built** (2026-11-01, O'Brien, obrien-c33), all three slices, as
the captain approved them ("fix and deploy"); section 7 says what was built
and how it differs from the proposal. Proposed the same day, on Number
One's order.

## 1. Why

On the night of 2026-10-31 the planner's pan failed three deploys in a row,
each time on a check that only the captain's data trips. An engineer's
worktree has no journal, so their `run.sh` fills its fake API from a
`test/synth.py` journal (run.sh's fallback) or from no rows at all; the
checks pass there, and the first run against real rows is the deploy's.
Each such failure costs a full deploy cycle (the rebase, the suite, the
report, the fix, the queue again) and the seat's time for every engineer
behind it.

An engineer may not open the live journal (CLAUDE.md, "Danger zones"), and
should not: the rule is what keeps a test from ever writing to it. What
they need is the deploy's verdict before the deploy, without the file.

## 2. What the deploy does today (and a correction)

The order asked for "a fresh copy made the way the deploy makes its copy".
**The deploy makes no copy.** `web_suite` in `engineer.py` sets
`LCARS_TEST_DB` to the live `~/lcars/lcars.db` itself, and `test/gen.py`
opens it with `mode=ro&immutable=1`. That is safe from writes, but
`immutable=1` tells SQLite the file cannot change while it is open, so:

- it reads the main file only: rows still in `lcars.db-wal`, not yet
  checkpointed, are not seen (the suite can miss the last minutes' rows);
- it takes no lock: a checkpoint that runs during the read can hand gen.py
  a page half old and half new ("database disk image is malformed", or
  quietly wrong rows). gen.py reads for a few seconds only, so this is rare,
  but it is not impossible.

So the proposal below fixes the deploy's read as well (section 6, slice 3).

## 3. The proposal

A new verb, run only through the job line:

```
engineer.py live-suite <name> [--changed]
```

It queues one job (class `exclusive`, like a full `run.sh`) whose command
is fixed, not given: in the engineer's worktree, at its current HEAD,

1. **The copy.** A snapshot of the live journal through SQLite's backup
   API: `sqlite3.connect("file:<LIVE>/lcars.db?mode=ro", uri=True)` (read
   only, WAL honoured, a consistent snapshot taken under a read lock) and
   `.backup()` into `<STATE>/live-copy/<job id>/lcars.db`: a directory made
   0700, the file 0600, on disk (not `/tmp`, which is tmpfs on the VPS and
   would hold the copy in RAM). Never into a worktree, so it can never be
   committed, and never at the live path.
2. **The run.** `sh lcars-ui/test/run.sh` (or `--changed`) with `PERF=0`
   and `LCARS_TEST_DB` set to the copy. `gen.py`'s `immutable=1` is then
   right: nothing writes the copy.
3. **The end.** The copy and its directory deleted in a `finally`,
   whatever the outcome; the job's result typed back as any `[job]` is.
   A runner killed mid-run leaves the directory: `reap_test_tmp` learns
   the `live-copy/<job id>` pattern and deletes any whose job is not
   running (the same rule it has for killed tests' scratch).

## 4. What it costs

- **The cores:** the same as a `PERF=0` `run.sh` today: about 40 s on the
  VPS's 4 cores (`--changed` less), exclusive on the job line, plus the
  copy. A full run stays the deploy's.
- **The copy:** one sequential read of the journal and one write of the
  same size to the state directory. The live file's size was not measured
  for this note (reading it is refused to an engineer, rightly); the backup
  API copies pages, so it takes about as long as `cp` of the file, and the
  server's writes go on during it (WAL mode: the reader holds a snapshot,
  not a write lock). A checkpoint waits for the copy's read to end.
- **The disk:** one journal's size, for the length of one run. The job
  refuses to start below twice that free on the state directory's disk.
- **The seat:** none beyond the job's own place in the line.

## 5. What it must refuse

- **Any command but the fixed one.** No `job --live-copy -- <anything>`:
  with the copy at hand an arbitrary command could print the captain's
  journal anywhere. The verb takes `--changed` and nothing else.
- **Any write to the live file:** the source is opened `mode=ro` only, and
  the verb checks the copy's path is under `<STATE>/live-copy/` and is not
  the live file (`os.path.samefile`) before the backup starts.
- **Keeping the copy:** no `--keep`; the copy never outlives its job.
- **Being run bare:** the `PreToolUse` hook refuses `live-suite` outside
  `engineer.py job`'s runner, as it refuses `run.sh` bare.
- **A second at once:** one live copy on the box at a time, whoever asks
  (a second waits in the line).
- **Running where there is no live journal** (the laptop, a fresh clone):
  it says so and exits, rather than falling back to the synthetic journal,
  whose pass would be read as the live one's.
- **Number One's or the crew's logins** are not involved: the copy is read
  as a file by the test, as the deploy reads the live one today.

What it cannot refuse, and the captain should know: a failing check prints
what it compared, and that can be an entry's title. The job's log (in
`<STATE>/logs/`, readable by the engineer) then holds it, as the deploy's
log does today. The CLAUDE.md rule already in force ("A check on a dialog's
or a toast's text compares against the entry's own fields") keeps most
checks from quoting rows; the log is not published anywhere.

## 6. Slices, once approved

1. `live-suite` in `engineer.py`, its job class and its runner (the copy,
   the run, the delete), the hook's rule, `reap_test_tmp`'s pattern; tests
   in `scripts/test_jobs.py` on a scratch "live" journal (the copy made,
   the path checks, the delete on success, failure and a kill).
2. The brief's line telling engineers to run it once before a deploy of a
   page change that reads entries.
3. The deploy's own suite on the same copy instead of the live file
   (section 2's two hazards gone), `scripts/test_deploy_suite.py`.

## 7. As built

- **`live_copy(id)`** in `engineer.py`: the snapshot as section 3 has it,
  yielded as the copy's path and deleted in a `finally`. It refuses a bad
  id, a place inside `LIVE`, `ROOT` (the worktrees) or the journal's own
  directory (`realpath`, so a link is seen through), a copy that
  `os.path.samefile` finds is the journal (checked on the empty file
  before the backup starts), and less than twice the journal and its WAL
  free on the copy's disk. `live-copy.lock` is held for the copy's life:
  one copy on the box at a time; a second waits, and says it waits.
- **`reap_live_copies`**, called from `reap_test_tmp`: with the lock free
  no copy is live, so every directory left under `live-copy/` is a killed
  run's, and goes (whatever its age; the dry run only lists it).
- **The deploy (slice 3)**: `web_suite` runs the suite on
  `live_copy("deploy-<time>")`, inside the cores lock, and its log says the
  copy's size and time. It no longer takes `LCARS_TEST_DB` from its
  environment. Where there is no live journal it sets none, and run.sh
  makes its synthetic one (it used to point at a missing file).
- **`engineer.py live-suite <name> [--changed]` (slice 1)**: refused at once
  where there is no live journal, else `job` with the command fixed:
  `engineer.py live-suite-run <name> [--changed]`, 20 minutes, exclusive
  (any engineer.py command is). The inside runs only with the job's
  `LCARS_JOB_ID` (job_exec sets it for every job), and the hook refuses it
  bare, pointing at `live-suite`; the verb itself is light. Tests:
  `scripts/test_jobs.py`'s `LiveSuite` (a real job on a scratch "live"
  journal), `scripts/test_deploy_suite.py`'s `Suite` and `LiveCopy`.
- **The brief (slice 2)**: an engineer's says to run it once before asking
  for a deploy of a page change that reads entries, and never to open the
  live journal.

Measured on the VPS, 2026-11-01, on scratch journals only (the live one was
never opened): a 5.9 MB journal (synth.py's 4000 rows) copied in 0.02 s,
a 235 MB one in 0.44 s (0.48 s with the delete), so about 0.5 GB/s. The
copy costs nothing beside the suite's ~40 s. The state directory's disk
had 71 GB free.
