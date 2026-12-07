# BUG-1 (fixed): the column walk's growth makes `duo.py --gate` half as long again, and the screens stage failed once on a 30 s `goto`

Severity: Medium (the suite, not the page: one full `run.sh` in two failed
with no failed check). Found by QA, 2026-12-05.

## Steps

1. On the VPS (4 cores, 8 GB, 1 GB of swap, 848 MB of it in use before
   the run), at 61bf708b or later, with nothing else on the job line:
   `scripts/engineer.py job <name> -- lcars-ui/test/run.sh` (full, perf
   included).
2. Read the screens stage's verdict.
3. For the cost alone: `python3 lcars-ui/test/duo.py --gate` as a job,
   then main's copy of `lcars-ui/` (`git archive main lcars-ui
   vendor/axe-core` into scratch) the same way.

## Expected

The screens stage's three walks pass or fail on a check. The feature's
walk costs what its ACs need and no more; CLAUDE.md's own figures for it
(`--gate` ~85 s, `--column` ~2 min) are the size it was planned at.

## Actual

- The first full run (job `data-lqj-20261205-071149`, 593 s): behaviour,
  keyboard, targets and axe passed, then
  `FAIL: duo.py exited 1 with no failed check`,
  `playwright TimeoutError: Page.goto: Timeout 30000ms exceeded`,
  `navigating to "https://lcars.test/ui/", waiting until "load"`.
- The second full run, nothing changed (job `data-lqj-20261205-073753`,
  991 s with nine perf scenarios rerun): `duo: 0 findings`, RESULT: PASS.
  One in two is a flaky check. The live-copy suite after it (`PERF=0`,
  job `data-lqj-20261205-080544`) passed too, in 584 s: a `PERF=0` run
  is now as long as the gate, close to one tool call's ten minutes.
- `duo.py --gate` alone, the cores its own:

      branch (bde84ad3)  528 s  1088 ok lines, 200 of them the column's  0 findings
      main   (c6602b8b)  359 s   971 ok lines,  83 of them the column's  0 findings

  +169 s, +47%. `--column` alone on the branch: 290 s (job
  `data-lqj-20261205-070604`). With the stage's three walks at once the
  gate is now the stage's longest by far.

## Evidence

- Logs: `~/.local/state/lcars-eng/logs/job-data-lqj-20261205-071149.log`
  (the failure), `-072239.log` (the branch's gate alone), `-073136.log`
  (main's), `-073753.log` (the full run passing).
- Nothing is left open: every `app()`/`win()` in the walk is followed by
  its `pg.context.close()`, and the browser is closed at the end of
  `column_walk`. Alone, the gate never had more than 9 Chromium
  processes and the box never under 4.3 GB available. So it is not a
  leak, and not the `mobile=False` context (one context, closed).
- The load is the full run's: its four slow stages start together
  (behaviour's five sections, keyboard.py, and the screens stage's
  targets.py, axe.py and duo.py), and in the passing full run the box
  reached 51 Chromium processes at once, 1.68 GB available of 7.9 and
  143 MB of swap free. A `goto` of the 37000-line page that takes a few
  seconds alone can pass Playwright's default 30 s there.
- What the feature added to that: the column walk opens a fresh context
  and loads the page whole for each case. `app(`/`win(` call sites in
  the column's part of duo.py: 15 on main, 24 on the branch, several in
  loops (`col_new` alone loads the page nine times, `col_twin` once per
  row of `TWINS`, each split row its own set); every one is a `goto`
  with the default timeout plus a fixed `wait_for_timeout(800)`, and the
  fixed waits in the column's part went from 15.9 s to 24.1 s. More
  loads, each a chance at the 30 s limit, for three more minutes beside
  the other walks.
- run.sh prints only the last 15 lines of a crashed walk, so which
  `goto` it was (the fit walk's, the turn's or the column's) is not in
  the log: the traceback's head, with duo.py's own line, is cut.

## Suspected layer

The test (`lcars-ui/test/duo.py`, `column_walk` and `app()`), not the
page: no check failed in either run.

## Suggested fix

In this order, none loosening a check:

1. Fewer loads: one context per window, and a case that only needs the
   list back starts from `pg.reload()` or `pg.goto(APP)` in the page it
   has (the cases of `col_new` and `col_twin` each begin on the list with
   nothing written; first check what perf.py's `serve` keeps between loads). The split
   rows can share the outer walk's cases by a loop over `WINS` with one
   page per row and state.
2. `app()`'s fixed `wait_for_timeout(800)` after `!st.loading` replaced
   by the condition it stands for (the column's class settled:
   `duoCol`'s later look is 300 ms), which also takes ~20 s of pure
   sleeping out of the gate.
3. Only then, and only if a load under the stage's load is honestly
   slower than 30 s: `ctx.set_default_navigation_timeout` in `app()` and
   `page()`, said in a comment with the measure.
4. Beside it (run.sh, small): print a crashed walk's traceback from its
   `Traceback` line, not the last 15 lines, so the next one names its
   line.

CLAUDE.md's `test/duo.py` paragraph says `--gate` ~85 s and `--column`
~2 min; on this box they are 359 s on main and 528 s here: the figures
want correcting with the fix.

## Root cause

`duo.py`'s column walk opened a fresh browser context, and so a new
renderer, and loaded the page whole for every case (some 85 loads on
the branch), and `app()` slept a fixed 800 ms after each: 68 s of sleep, and
85 renderers started and thrown away beside the stage's other walks. Under
the full run's load one of those 85 `goto`s passed Playwright's 30 s.
Measured alone on this box a load is not slow: 0.9 s in a fresh context,
0.5 s in a page already there. And run.sh's `tail -n 15` of a crashed walk
showed Playwright's call log, never the walk's own line.

What the 800 ms stood for, found by taking it out: the column's later look
(`duoCol`, 300 ms after a split window's tag), the list drawn, and a deep
link's entry sliding in (a 200 ms transition, wider than the part shown
until it lands). It also hid a fault of the page: the column's click was
passed over for a second after a touch, counted from `colT = 0`, so a
click alone (a key, VoiceOver) in the page's first second did nothing;
"a click with no touch" failed once the load stopped sleeping.

## Fix

- `lcars-ui/test/duo.py`: `home(b, w)`, one page a row of `WINS` for the
  61 cases that start on the list with nothing set: between cases it
  leaves for about:blank, empties the origin's storage by CDP (the page
  keeps its filters, pinned panels and the mirror there; `perf.serve`
  keeps nothing, a write is answered and forgotten) and loads the page
  again. The 24 cases about the load itself keep `win()`/`app()` and a
  context of their own: the cold load, the deep link, the held journals,
  the histories beginning at about:blank, the remembered filters, the
  other sizes, the refused widening. `settle()` is the condition in place
  of the 800 ms (in `app()` and after a held journal's release).
- `lcars-ui/index.html`: `colT` starts at -1e4, not 0.
- `lcars-ui/test/run.sh`: a crashed walk is printed from its `Traceback`
  line (the last 15 lines when there is none).
- No navigation timeout was added: after the fix a load is 0.5 to 0.9 s
  alone, and the walk starts 27 contexts where it started 85. If a full
  run still passes 30 s on a `goto`, the traceback now names the line.

Measured, the cores its own: `--column` 290 s -> 205 s, `--gate` 528 s ->
448 s (main 359 s), 0 findings; 1088 ok lines -> 1090, the column's 200
-> 202 (the same 200 and the two of the stale touch, the review's
finding fixed in the commit after this one). What is left over main is the feature's cases: of the column's
210 s, 137 s are the cases' own fixed waits (61 s of them `go()`'s 800 ms
a step) and 60 s the loads. `go()`'s wait was left: what a step must
settle (a fetch, an animation, a timer) differs by step, and a condition
too early there would pass a check on a half-drawn page.
