# BUG-1: a refused time is wiped from the field (and the focus with it)

Severity: Medium (AC-3's "say why" leaves nothing to correct)

## Steps
1. Phone (390x844, touch), Open questions, a card's Later.
2. In the "or at" field enter 01/01/2001 09:00, tap Snooze.

## Expected
The refusal under the field and in the toast, the typed value still in
the field (to correct it), the field still focused.

## Actual
The refusal is said, but the field shows tomorrow 09:00 again: the
error is in `oqPaint`'s signature (`[...oq.err]`), so the refusal
rebuilds the card's markup, and `oqPickHtml` writes the field's value as
`oqLocal(oqLaterAt("am"))` every time. Only `[data-oqa]`/`[data-oqnote]`
keep their value and focus over a repaint. The same reset happens on any
repaint while the field is being set (a sync bringing another question,
a tap on another card's choice).

## Evidence
`lcars-ui/test/questions_ui.py` (snooze walk) prints
`info the field after the refusal holds '2026-12-09T09:00' (2001-01-01T09:00 typed)`;
picture 5-later-past-refused.png (`--shots`): the field reads
12/09/2026, 09:00 AM under the refusal.

## Suspected layer
index.html, "open questions": `oqPickHtml` / `oqPaint` (the field's value
and focus not carried over a repaint, as the drafts are).

## Resolution

Fixed: the field's value is kept in oq.dt on input and written back by oqPickHtml on a repaint; dropped once a snooze lands.
