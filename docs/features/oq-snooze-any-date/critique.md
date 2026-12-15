# Critique: snooze a question to any date

**Verdict: SIMPLER**

The brief bundles two features. Any date is cheap and its value is plain.
Every device is the costly half, and its only evidence is a conditional
note in TODO.md. Build the first now and leave the second until the
condition is met.

- **Is the problem real?** Partly. No order and no quoted entry are cited.
  The only evidence is TODO.md:411 (the 0.267.0 item): "Later is per
  device ... **Worth a slice if the captain answers from two devices**".
  Nothing shows that he does, so the sync half has no evidence. The "any
  date" half is a plain gap in the code: `OQ_LATER` and `oqSnoozeSaid`
  only take 1h, 3h and tomorrow (`vRefuse("snooze takes an hour, three
  hours or tomorrow morning")`). A question meant for next week has to be
  snoozed again every day, and that is real friction on one device too.
- **Build at all?** For the date: nothing already does it. No routine,
  crew role, palette row or template defers a card. For the sync, the
  existing settings-entry pattern does the job. It is in the page three
  times already, each copy written on its own (`viewsFind`/`viewsSettle`/
  `viewsWrite` around index.html:34981, `umStores`/`umDismiss` at 20686,
  the `dates` and Vars stores). A fourth hand copy breaks CLAUDE.md's rule
  of three. If sync is built, it must first extract one small store
  (find the lowest id, land its body, a guarded write, create once) and
  move views or mentions onto it in the same change.
- **The smallest version** that tests the value: one device, as Later is
  today.
  1. `oqSnoozeSaid` passes words it does not know to `dateGrammar` (a date
     with no time is 09:00) instead of refusing them.
  2. `oqSnooze(id, k)` also takes an absolute ms value.
  3. One `datetime-local` field and a Snooze button in the card's Later
     choices.
  4. A past date or unreadable words write nothing and say why.
  5. `oqUntil` shows the date for anything beyond this week.

  The deck needs no change, because the marks stay in `lcars.oqSnooze`.
  Estimate: about 40-60 page lines plus about 40 test lines in the
  existing "open questions: Later" block of tests.js.
- **The cut**:
  - AC-4, AC-5 and AC-7 (the `later` entry, sync to other devices, the
    migration): defer to a second slice, gated on the TODO's own
    condition.
  - AC-7 is waste in any slice. Today's longest snooze is "tomorrow
    9:00", so every localStorage mark is gone within about 24h. Drop the
    key; migration code would live forever to carry a day's worth of marks.
  - AC-5 and AC-6 are padding. Both say "as before" and describe behaviour
    `oqSnoozedIn`/`oqSnoozeArm` already has, so they are regression checks,
    not new behaviour. AC-6 is entirely existing behaviour. Keep them as
    lines in the test plan, not as criteria.
  - AC-8 is AC-1's toast and row text split off. Fold it into AC-1.
  - AC-3 is ambiguous. It shows the message "under the field on the card",
    but a spoken order may have no card open, so say which surface applies.
  - The States section's "a refused write: the snooze stays on this device,
    the next one tries again" creates two sources of truth. It is a second
    sync design and is untestable as worded. It goes with the deferred
    slice.

  After the cut there are 3 ACs: field plus button, words, refusal.
- **Served by what exists**: about 75%. That covers `dateGrammar` (the
  words, `test/dategrammar.js`), `oqSnooze`/`oqWake`/`oqWoke`/
  `oqSnoozeArm` (the hiding, counts, timer and wake-on-write), toast with
  Undo, the existing VCMDS rows with `{*}` (index.html:44980; the orders
  are already there and only their handler grows), the palette rows, and
  for sync the settings-entry pattern and the guarded PATCH. What is new:
  the field, a date-to-ms branch, and a longer `oqUntil`.
- **Top risks** (likelihood x impact, mitigation):
  - Technical, zones (medium x medium): the brief reads wall time in the
    captain's `/zone`, but `datetime-local` and today's presets use the
    device clock. Mixing the two gives off-by-hours snoozes when he
    travels. Mitigation: use the device clock as the presets do. The zone
    question belongs only to the sync slice.
  - Technical, the sync slice (high x medium): two devices doing a guarded
    PATCH on one JSON map get 412s that must be re-read and merged. The
    deck has its own copy of `oqSnoozed` (deck.html:738) that would have
    to parse the entry too. That makes two readers to keep in step.
    Mitigation: defer, and when it is built use the extracted store and
    give the deck one shared parse.
  - The phone (low x low): iOS draws `datetime-local` as its own wheel,
    and the field must be 16px (keyboard.py) with 44px targets.
    Mitigation: add a keyboard.py line for the field. targets.py and axe
    already walk Open questions.
  - Privacy (low): only question ids and stamps are stored, never text.
    Ask rows are not Secret. The sync entry would hold ids alone.
    Mitigation: keep it that way, with no titles in the map.
  - Frame budget (low now, medium for sync): `oqCount` runs over every row
    on each refresh (chatBadge). With sync it would also parse an entry's
    JSON. Mitigation: cache the parsed map by the row's content or stamp.
    Slice 1 changes nothing here.
  - Public repo (low): examples in tests and the manual stay generic
    ("next Monday").
  - Upkeep (low for slice 1; medium for sync, which adds a fourth store
    and a second reader in the deck).
- **Cost of ownership**: the spec as written is about 200-250 page lines.
  That counts the store, merge, migration, deck reader, field, words and
  formatting, plus about 100 test lines. growth.py history's median is +21
  and p75 is +69, so this is 3-4x p75 for a conditional need. Slice 1 is
  about 50 lines, near p75. No vendored code. Tests for slice 1: tests.js
  (the words, past and unreadable refused, the absolute ms, the label), a
  keyboard.py line, and manual.py through the manual's Later paragraph.
  The sync slice would add a two-device check and a deckboot/deck case.
- **Kill criteria**: if a month after slice 1 the field and "until <date>"
  have not been used for a snooze beyond tomorrow, remove the field and
  keep the voice phrase. The phrase costs a few lines. Build the sync
  slice only when the captain says he answers questions from two devices.
  If the snooze entry is built and a month later shows writes from one
  client alone, revert it to localStorage.
- **Required changes** (for SIMPLER):
  1. Rescope the spec to slice 1 with 3 ACs: field plus button, words
     through `dateGrammar`, refusal. Fold AC-8 into AC-1. Move AC-5 and
     AC-6 to the test plan as regressions.
  2. Drop AC-7 outright.
  3. Move AC-4, AC-5 and the sync states to a TODO.md item behind its
     condition. When built, it first extracts a shared settings-entry
     store (rule of three).
  4. Use the device clock throughout slice 1 and say so in the spec.
  5. Say where AC-3's message shows when the order is spoken with no card
     open.
