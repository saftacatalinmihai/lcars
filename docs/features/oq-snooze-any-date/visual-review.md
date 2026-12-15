# Visual and functional review: snooze a question to any date

**Verdict: FAIL**

One High: the new date-and-time field is drawn in the browser's default
face, not the page's field (finding 1). Everything else is Medium or Nit.
No Blocker: every walk and check passes.

Read: ui-rules.md, spec.md, demo-script.md's steps, the phone (390x844) and
desk (1280x800) pictures 1-6, and the phone's untouched neighbours in the
same view (1-hold, 2-inbox, 3-delivered, 4-sweep). There are no before
pictures, because main had only the three preset buttons. The references
are the neighbouring cards and the same card's own "a note (optional)"
fields. Run here: `questions_ui.py` (93 checks passed), `targets.py`
(0 failures) and `axe.py` (0 failures, 51 screens). Neither targets.py
nor axe.py walks the Open questions view, so the Later row and its field
are measured only by questions_ui.py.

| # | Severity | picture or step | the rule broken (ui-rules.md, by name) | evidence (a walk's result, a before picture, a pixel diff) | how sure |
|---|---|---|---|---|---|
| 1 | High | phone and desk 1, 4, 5 (the field) | Reuse before building | The field (`.oqdt`, `input[type=datetime-local]`) has a light grey fill, a light 1px border and square corners. The same card's note fields and every answer box in the neighbouring cards are the page's recessed field: `--panel3`, a transparent border, `--r4`, the inset shadow. The cause is in the CSS. The page's field rule (index.html:773) lists `text, search, number, date, time, password, select, textarea` but not `datetime-local`. `.oqdt` sets only the size, so the browser's default face shows. The calendar's dialog already restyles its own datetime-local (`.dlg.cdav input[type=datetime-local]`, :1881). Fix: add `input[type=datetime-local]` to the base rule at :773 and its two coarse copies (:5717, :5991), or give `.oqdt` the same declarations. | High: seen in every picture of the field, and the CSS confirms it |
| 2 | Medium | phone 5 (a past time refused) | Every touched view has its states (the error state, AC-3's "under the field on the card") | On the desk the red line "that time has passed: Mon 1 Jan 2001, 09:00" sits under the field, and the toast is below it. On the phone the toast lies over the field's lower edge and over the place where `.oqerr` should be, so the card's own message cannot be seen. questions_ui.py's AC-3 check reads the text (`inner_text`), not whether it is visible. The toast is transient, so the message shows once the toast goes, but the step's picture does not show what AC-3 asks for. Either scroll the card's foot above the toast after a refusal, or take the picture after the toast. | Medium: the picture is clear. It may be only when the picture was taken, not a layout fault. |
| 3 | Medium | phone and desk 6 (step 6, the date-ahead row) | (evidence, not a rule) | Neither picture shows the Later row or "next back Thu 17 Dec, 10:30". `questions_ui.py` calls `shot("6-later-date-row")` without scrolling to `.oqlrow`, so both pictures show the top of the list. The phone's picture is also caught mid-scroll, with the ghosted text of two other cards showing through. The check itself passes (`AC-7: the Later row says when ('next back Thu 17 Dec, 10:30')`). Fix: `scrollIntoView` the `.oqlrow` before the shot, then wait a frame. | High that the picture misses the step. The behaviour passed. |
| 4 | Medium | phone 1 and 4 (the Later row) | Words (a label beside what it names) | At 390 the row wraps after "or at". The words end the first line, at the right edge after TOMORROW 9:00, and the field starts the next line at the left, so the label is cut off from its field. On the desk they sit together. Possible fixes: keep "or at" and the field in one nowrap group so they wrap together, or put the field's line first. | Medium |
| 5 | Nit | the field's name | Label in name | The visible words next to the field are "or at", but its `aria-label` is "back at" (index.html:60982). axe's label-content-name-mismatch rule does not apply to inputs, and no walk reaches this view, so nothing fails. Voice control would still find "back at" and not the words shown. An `aria-label` of "or at: back at" (or a `<label>` around the "or at" span) would follow the rule's intent. | Low-medium: the rule is written for buttons |
| 6 | Nit | phone 2 (the snoozed toast) | (evidence) | The toast is caught mid-fade, and its text shows through the LATER 1 row under it. The desk's step 2, taken at rest, shows the toast drawn solid over the row's middle, as the toast is everywhere. That is not a fault, but the phone's picture is hard to read. | High that it is the moment of the shot, not a fault |

- **Per AC** (questions_ui.py, run here, 93 checks passed; tests.js and
  deckboot.js per the review):
  - AC-1: pass. The check: the field is datetime-local, it and Snooze are
    each reached 44px to a finger, the field is 16px, a choice and a time
    ahead each take the card out at once with the counts lowered, and the
    toast says until when. Pictures 1, 2 and 4 show the three presets, the
    field and Snooze (the field's look: finding 1).
  - AC-2: pass on its checks. They are in tests.js (voice: "next Monday",
    "two weeks", "15 January at 10", no date refused) and are not pictured.
    The palette row "snooze this question to a date" opens the field.
  - AC-3: pass on its check (the refusal under the field and in the
    toast, the question kept, nothing written, the typed value kept).
    Picture 5: on the desk, pass. On the phone, the card's line is hidden
    by the toast (finding 2).
  - AC-4: pass. The server's row has start_date = end_date = the time it
    is back, and value_int 150 = content_length 149 + 1. It is still
    snoozed after a reload, and Now clears the row.
  - AC-5: pass on its checks (tests.js for the console, deckboot.js for
    the deck, metrics.py). Not pictured.
  - AC-6: pass on its checks (tests.js). Not pictured.
  - AC-7: pass on its check ("next back Thu 17 Dec, 10:30"). Picture 3
    shows the unfolded row with "back 20:23" and Now (the same day, so
    the time alone, as specified). Picture 6 does not show the row
    (finding 3).
- **Phone and desk**: the text sizes are the page's (labels at the cap
  size, the field at 16px). The buttons are `.mini`, in Antonio,
  uppercased, at 44px, like their neighbours LATER and ANSWER AND CLOSE.
  The error line is red at the cap size in the sans. Nothing overflows:
  "no wider than the phone (390)" passed, and the long title in the
  unfolded Later row is cut with an ellipsis, as the row was before. There
  is no glow, no outline on a rounded element, no middle dot on screen,
  and no entrance motion beyond the toast. The palette row's label
  "open questions · snooze the top one until a date" uses the palette's
  own "group · row" form (as "kind · pick from a list" does), so it is not
  a meta string.
- **Accessibility** (targets.py, axe.py): both ran with 0 failures
  (axe: 55 violations in 452 nodes on 51 screens, all `AXE_LEFT`'s).
  Neither walks Open questions, so the Later row's targets are measured
  only by questions_ui.py's 44px reach check, which passes. The field's
  name: finding 5.
- Not checked on an iPhone: the feature adds a field that raises the
  keyboard (iOS's datetime-local wheel) and a toast near the screen's
  foot. Neither `keyboard.py` nor duo.py was run here, and nobody has
  tried the field on a real iPhone.

## Resolution (round 1)

- High (field style): `input[type=datetime-local]` joined the page's three field rules; the field now has the recessed panel fill, as the note boxes do.
- Medium (wrap): "or at", the field and Snooze are one group (`.oqat`) that wraps whole; the field shrinks inside it at 390.
- Medium (pictures 5 and 6): questions_ui.py scrolls the refusal line and the Later row into view before the pictures.
- Nit (label in name): the field's name is "or at, the date and time it is back".
- Left as is: the toast over the refusal line on a phone, when the line is low on the screen; both say the same words.
