# Design: the console's edges, finished like its middle

## Reuse map

| AC | delivered by (header function, page family, view) | extension needed |
|---|---|---|
| AC-1 | `renderMore`'s empty branch (the `.empty` family), the reader's `.stby` mark | one early branch: loading with nothing held draws the mark and "Reading the journal"; `loadAll` calls `renderMore()` when it starts with nothing held |
| AC-2 | `loadAll`'s catch, `showOffline` | `loadFailWords(e)`: one table of cause to title and sentence, used by the pane, the chip and the toast; `showOffline` takes its words; the raw cause to `console.warn` |
| AC-3 | `toast(msg, bad, action)` | the same sentence, a Retry action |
| AC-4 | `openCfg` (the frame family), `signInCap` | `loadRefused`, a module variable the catch sets and a good load clears; `openCfg` draws it as an alert above the fields; three labels and the note reworded |
| AC-5 | `renderMore`'s empty branch, `paintHeadStat` | the journal-empty arm retitled and its button renamed; `noKeys()` picks the line; the chips drawn only with a row held |
| AC-6 | `openStats` (frame), Reports' `pkempty` line | an early return on a journal with no live entry; one string |
| AC-7 | `VCMDS`, `vRefuse` | one row, `retrySaid()`, pressing `#bRetry`, `#hRetry` or a toast action labelled Retry; "sign in" an alias on `settings` |
| AC-8 | `test/targets.py`, `test/axe.py` | two walks; `overflow-wrap:anywhere` on `.empty` |
| AC-9 | `rowTags` (the list row) | the first tag and the rest in spans of their own; CSS picks by layout |
| AC-10 | `#e_head`'s rule | line-height, `text-overflow` |
| AC-11 | `paintReadMeta`, the `.kc` chip, `setTags` | the tags as chips; one arm in the meta line's click handler |
| AC-12 | `frame`'s `footer` | quick capture's three buttons moved into it; `.kbonly` on the hint |
| AC-13 | `clearFiltersAsked`, `paneCounts` | one button in `#drawerhead`, hidden with no filter on |
| AC-14 | `palDraw`, `noKeys`, `.pkh`, `statHeat` | a condition, a rule, a word, two numbers |

## Shared code changed

None new. `loadFailWords` sits beside `showOffline`, its callers the
pane, the header chip and the toast (three in one catch). No entry in
libraries.md: it is the load's own, not a family.

## Data

None read or written beyond the load itself; no schema.

## Flow

`loadAll` starts -> nothing held: `renderMore()` draws the loading state
in the same frame. It fails -> `loadFailWords(e)`: refused (401, 403),
no answer (no `e.http`) or a server error. The chip takes the title.
Nothing held: the pane (`showOffline`), and for a refusal the dialog on
top of it with the refusal inside. Rows held: a toast with Retry, or the
Sign in capsule for a refusal.

## Refactor-before

None.

## Growth forecast

About 60-80 net page lines for AC-1 to AC-8 (the catch shrinks as its
words move to the table), about 9 a criterion against a recent median
of 7; tests.js about 70. Under `maxNetLocPerFeature` (123) without the
appended everyday criteria. With AC-9 to AC-14 (about 30 more) the whole
is forecast near 70 net page lines, about 5 a criterion.

## Risks and ADRs

No ADR. No H2 red flag: no new block, header, vendored code, nor the
classified or csp block. A device with no stored user and a dead link no
longer gets the dialog over the pane (it has the pane's Settings); a
page opened from a file, with no server at all, still does.
