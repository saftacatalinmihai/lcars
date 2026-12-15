# Idea brief: snooze a question to any date

- **Problem**: Later on an open question offers only 1 hour, 3 hours or
  tomorrow at 9:00, and is kept in one browser's localStorage
  (`lcars.oqSnooze`). A question that can only be answered next week has
  to be snoozed again every day, on every device, and a snooze made on the
  phone still counts on the desk and the deck.
- **Who**: the journal's owner, on a phone (393x852) or a desk
  (1280x800), and the deck's HUD and readings.
- **The job it does**: puts a question out of sight and out of every
  count until a date and time the owner names, on every device at once.
- **Success measure**: a question snoozed "until next Monday" on one
  device is out of the counts on another after its sync, and back in the
  list on Monday at 9:00 on both; a past or unreadable date writes nothing
  and says why.
- **Constraints**: data as journal entries (no schema change); every
  action has a voice order (VCMDS) and a palette row, and immediate
  feedback; nothing written without a tap or an order; the snooze's own
  write must not wake the question (the comes-back-when-written rule);
  hunks outside the classified and CSP blocks; `sw.js` untouched.
- **Non-goals**: snoozing anything but an open question; repeating
  snoozes; reminders or notifications when one comes back; a server
  change.
- **Assumptions**:
  - A1: the snoozes live in one entry of the owner's, kind `settings`
    titled `later` (the `views`, `dates`, `mentions` pattern: lowest id
    wins), JSON `{id: {u, m}}`, not a field on the question's row: a write
    to the row would move its stamp (and wake it), touch a row Number One
    owns and guards with `if_modified`, and show in its content.
  - A2: words are read by the existing date parser (`dateGrammar`); a
    date with no time is 9:00; the wall time is read in the captain's
    zone (`/zone`, else the device's).
  - A3: "for two weeks" reads as "in two weeks"; "until"/"till"/"to" lead
    words are dropped.
  - A4: the desk's picker is the browser's own date-and-time field
    (`datetime-local`), 16px, beside the three presets.
  - A5: the old localStorage snoozes still in the future are merged into
    the entry once, on the first whole load, and the key removed after a
    successful write.
- **Open questions**: none blocking.
