# BUG-1: perf's `search` scenario fails the full run.sh, one comparison of two

Severity: Medium (the full `run.sh` with perf, which CLAUDE.md asks for
before a page change is reported done, exited 1 on it; a second
comparison of the same scenario passed, so the verdict sits on perf.py's
blame line and is not settled). Found by QA, 2026-12-04, at 541f4e05, on
the VPS.

## Steps

1. `scripts/engineer.py job data-lqj --timeout 30 -- lcars-ui/test/run.sh`
   (job data-lqj-20261204-113444, 1333 s).
2. Again, the scenario alone:
   `... job data-lqj -- python3 lcars-ui/test/perf.py search --compare --fresh`
   (job data-lqj-20261204-122208).

## Expected

`search` (PHONE, 390x844: a key every 120 ms for three queries, each
cleared) in budget, or over it no more than main's page is ("not this
change").

## Actual

Run 1, the full suite: `RESULT: FAIL (search)`

    OVER search  p99 median 18.6ms of 17.2 32.6 18.6: slower than main (15.1ms of 14.9 23.8 15.1) by 23%

Run 2, alone: passes

    ok   search  p99 median 18.9ms of 16.7 20.5 18.9: over budget, as on main (18.2ms of 14.1 19.0 18.2): not this change

Every p99 measured for the branch: 21.2, 17.2, 32.6, 18.6, 20.9, 16.7,
20.5, 18.9, 18.4 (median 18.9). For main's page: 14.9, 23.8, 15.1, 14.1,
19.0, 18.2 (median 16.7). The branch reads about 2 ms higher across both
runs; perf.py blames a change at 15% and 1 ms, and the scenario is at
that line. Every other scenario over budget in run 1 was judged "over
budget, as on main: not this change".

`perf.py search --profile --once` (job data-lqj-20261204-122306): no
function of the page stands out (rowNodes 33 ms, refresh 30 ms, queryHit
28 ms over the whole scenario; 1364 ms in "(program)", the browser's own
style and layout work).

## Evidence

- `~/.local/state/lcars-eng/logs/job-data-lqj-20261204-113444.log`
- `~/.local/state/lcars-eng/logs/job-data-lqj-20261204-122208.log`
- `~/.local/state/lcars-eng/logs/job-data-lqj-20261204-122306.log`

## Suspected layer

Not proven: a guess from the diff, to be measured. The scenario types
into `#q` on a phone, which this feature changed in two ways: the first
key of each query now draws `#listhead` (51px: the list's box shrinks,
and grows again on the clear), where main's phone kept the head drawn
throughout; and the rule that does it is a `:has()` chain
(`#searchbar:has(#q:placeholder-shown)~#listhead:has(>#layown[hidden])`)
the browser re-evaluates on the field's changes. Both are layout and
style cost, which is where the profile's time is. A Performance trace of
the first keystroke on both pages would say.

## Root cause (the bug fixer, 2026-12-04)

Reproduced: `perf.py search --compare --fresh` at bc7ee604 failed again
(job data-lqj-20261204-123415): the branch 17.5 20.1 20.7 (median 20.1),
main 15.0 19.3 16.6 (16.6), "slower than main by 22%".

The guess above is not the cause. A copy of the branch's page with the
`:has()` rule taken out (the head always drawn) cost the same as the
branch (p99 26.1 17.5 17.1 against the branch's 17.9 18.2 16.8 in the
same job, data-lqj-20261204-123646), and a copy with `#listwrap` held at
main's 555px cost what main does (15.7 15.8 16.6; main 19.3 15.0 18.0).
The head's show and hide are 6 frames of ~385 and not the heavy ones;
`qHint`, `paintCount`, `soptsPlace` and `swPaint` are not in any heavy
frame.

A trace of the heaviest frames (the same job) says what is: every
keystroke's frame un-skips 26 rows on the branch and 19 on main
(`contentvisibilityautostatechange`, one a row drawn), 37% more, and its
Layout and Paint are larger by about that (Layout 183 ms against 134 over
the scenario). The list's fill did it, in shared code this feature did
not write: `listPaint` draws one screen (`screenRows()`: 13 rows at 555px,
14 at the branch's 614), queues a fill (`queueFill`) and follows the list
(`followList`), and both callbacks ran `fillList()` in the next frame, the
one the keystroke is painted in. Each adds `FILL_ROWS` (6) while the rows
end short of two and a half screens. On main the first slice (19 rows)
reaches that line and the second call draws nothing; the branch's list is
59px taller with a word typed, the line is further down, and the second
call drew six more: 14 + 6 + 6. "A slice per frame", the fill's own rule,
was two.

## Fix

`lcars-ui/index.html`, `followList`: its frame does not fill when a fill
is already queued (`!fillQueued`): the queued one has this frame's slice
or the next's. One slice a frame everywhere (a scroll too), the documented
360 rows a second; the rows a keystroke draws in its frame are 20 on the
branch, main's 19 and the one row the taller screen holds. No behaviour of
AC-1 or AC-2 changed, perf.py untouched.

The regression check: `tests.js`, "a repaint's frame fills one slice below
the screen, not two" (before the fix: got 12, want 6; job
data-lqj-20261204-124229).

## Numbers after the fix

p99 in ms, the branch then main, each `perf.py search --compare --fresh`
(three runs of each, in turn):

| run | branch | main | verdict |
|---|---|---|---|
| traced, 4 rounds (the fix as a copy) | 17.4 15.6 19.2 15.6 | 15.4 18.3 17.0 17.9 | (the unfixed branch beside them: 22.0 17.3 21.4 17.5) |
| run.sh --changed | 22.2 18.8 13.9 (18.8) | kept: 15.0 19.3 16.6 (16.6) | as on main |
| compare 1 | 15.3 15.5 16.0 (15.5) | 17.0 19.0 15.5 (17.0) | in budget |
| compare 2 | 16.9 17.4 17.6 (17.4) | 16.2 17.8 14.5 (16.2) | as on main |
| compare 3 | 18.0 16.4 17.6 (17.6) | 17.7 16.3 16.7 (16.7) | as on main |

The three compares pooled: the branch's median 16.9, main's 16.7. Under
main in one compare of three, within 1.2 ms (7%) in the other two, where
the blame line is 15% and 1 ms: par with main inside the box's noise, not
strictly under it. What is left is the feature itself: one more row on a
taller screen, and the head's 51px drawn on a query's first key. Taking
that away would mean the head staying folded while typing, which changes
AC-1 and AC-2; not done.

`run.sh --changed` (job data-lqj-20261204-124748; the job line ran it with
perf): every stage before perf passed (behaviour 11228 assertions, 0
failures; keyboard, targets, axe, duo 0). Perf failed on two other
scenarios, both passing when compared afresh on the fixed page (job
data-lqj-20261204-131011, `perf.py layout-switch stars3d-fly --compare
--fresh --jobs 1`): `stars3d-fly` in budget (11.7 of 13.2 10.8 11.7; main
13.3), its failure one run that measured nothing; `layout-switch` 20.4 of
17.0 20.4 21.6 against main's 22.6 of 24.5 22.6 21.8, where the suite had
set 23.5 against main's numbers kept from an hour before (18.7). Traced in
turn, three rounds: the fixed page 20.2 18.4 23.7, main 21.6 21.3 22.6,
the unfixed branch 26.6 23.2 22.6. The fix does not cost it; the scenario
is over budget on main and reads within its noise, and perf.py's
`layout-switch` makes one tap more on this branch (the pill), so it stays
one to watch.

Status: fixed.
