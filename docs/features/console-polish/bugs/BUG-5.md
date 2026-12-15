# BUG-5: on the desk a tagged row's date runs past the row's edge, and the branch's own AC-9 check fails in run.sh

Severity: Medium. The full `run.sh` is red on it (screens stage, axe.py).

## Steps

1. `lcars-ui/test/run.sh` in full (or `python3 lcars-ui/test/axe.py`).
   By hand: the console at 1280x800 with a mouse, the newest row
   (kind `personal_log`, done) given the tags
   `a-rather-long-tag-name,another-long-tag-name,and-a-third-one`.
2. Read the row's second line.

## Expected

AC-9: on a desk the tags cut with an ellipsis inside the row, the row's
date still on it.

## Actual

The tags are cut with an ellipsis, and the date beside them ends 5px
past the row's right edge, its last character under the year rail
("Fri 25 Sep, 10:0"). The line the review's round 2 added to axe.py
fails:

    FAIL AC-9: on the desk a row's tags are cut with an ellipsis inside the row, the date still on it: [True, 'ellipsis', True, False, 'Fri 25 Sep, 10:00']
    axe: 1 failures

## Evidence

The job `data-lqj-20261211-151538` (full run.sh, HEAD 70bbc41c). Measured
in headless Chromium at 1280, 1440 and 1100 wide: the row 250..623, its
`.m` line 295..644 (349px in a 318px column), `.rtags` 381..520, `.ts`
528..628. main's page lays the same row out the same way (the same
numbers), so the overflow is older than the branch; the criterion and
its check are the branch's.

## Suspected layer

The page's CSS for the desk's row: `.item .m` (flex, wrap) grows past
its grid column, `.rtags`' `max-width:40%` being 40% of that grown line
and not of the row; so the date is placed against a line wider than the
row instead of wrapping or the tags giving way further.

## Root cause and fix

The row's meta line (.item .m) had no min-width:0, so a long run of tags set the grid item's least width and the line ran past the row (on main too). Fixed in the base rule. Regression check: axe.py, "AC-9: on the desk a row's tags are cut with an ellipsis inside the row, the date still on it".
