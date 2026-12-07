# BUG-3: a long search that matches nothing makes a phone's page wider than its screen

Severity: Low. **Not this feature's: main's page (46a2c175) does the
same**, measured side by side. Filed because the walk found it on the
search row this feature touches; it belongs in TODO.md, not in this branch.

## Steps

1. The console at 382x580 with touch, perf.py's fake API, 300 rows.
2. Type in the search: `a very long search phrase that no entry holds
   anywhere in its text at all`.

## Expected

"No records found" inside the screen; the page 382 wide (ui-rules.md: a
phone page is never wider than the screen).

## Actual

`document.documentElement.scrollWidth` is 536 (the layout viewport widens
to it), `#list` 524: the empty state's `+ New "<the search>"` button is
one unbroken line as long as the phrase, and Filters, Select and the
heading are pushed off the right edge.

    main 46a2c175 [536, 536, 524, 524]
    branch        [536, 536, 524, 524]
    (scrollWidth, innerWidth, #list scrollWidth, #list clientWidth)

## Evidence

- `~/.cache/lcars-scratch/mainpage/qa/shots/long-search.png`,
  `long-branch.png`, `long-main.png`
- `~/.cache/lcars-scratch/mainpage/qa/mainlong.py`

## Suspected layer

The page's CSS for the list's `.empty` state: the New button's label
neither wraps nor is cut. buttons.py's "never wider than the screen" pass
does not type a long search.
