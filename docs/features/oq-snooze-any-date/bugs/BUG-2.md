# BUG-2: Later's Snooze (and its three choices) are 38px tall on a phone

Severity: High against ui-rules.md "Targets" (every control 44x44 to a finger)

## Steps
1. Phone (390x844, touch), Open questions, a card's Later.
2. Measure the Snooze button beside the date field (and 1 hour, 3 hours,
   Tomorrow 9:00).

## Expected
Each 44px tall to a finger: the control, or a `::before` hit area.

## Actual
`.mini` is `min-height:38px` in the coarse block and nothing in
`.oqpickl` raises it; there is no hit area. A point 21px above or below
Snooze's middle lands on the row, not the button. The date field itself
is 44px. The three choices predate this feature, but Snooze is new and
`targets.py` never opens a card's Later, so neither is caught.

## Evidence
`lcars-ui/test/questions_ui.py`:
`FAIL AC-1: a date and time field and Snooze under the card, each 44px to
a finger (height, reached: [44, True], [38, False])`.
Picture 4-later-date-field.png.

## Suspected layer
index.html CSS (`.oqpickl .mini` under `(pointer:coarse)`); and
`test/targets.py` not walking the questions view with Later open.

## Resolution

Fixed: `.oqpickl .mini{min-height:44px}` - the three presets and Snooze, 44px tall on a phone.
