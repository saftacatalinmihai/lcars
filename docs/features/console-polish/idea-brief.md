# Idea brief: the console's edges, finished like its middle

The order: "make the app feel like a well polished product; just the web
app, not the deck yet."

- **Problem**: the everyday path is finished (the October review, the
  research's slices A-G and the design pass each left rules with checks),
  and a survey of it at 393x852 and 1280x800 found little to fix. What a
  person meets *around* that path is not: a cold load is a black pane with
  "loading…" in small grey type in the header; a failed load says the same
  thing twice (the pane and a red toast) and quotes the browser ("Failed to
  fetch") or the server's raw body; a refused login opens a dialog of
  "base url", "basic auth user" and "stored in this browser's localStorage
  only" with the refusal in a toast lying over the form; an empty journal
  says "NO RECORDS FOUND" as if a search had failed, beside header chips
  reading "0 deleted" and "newest" with nothing after it; Statistics on it
  draws an empty ring with its legend and an offer to fetch "entry
  vectors"; Reports' empty line names a script's path. ui-rules.md's
  "Every touched view has its states" has no check, and these are the
  states that went missing.
- **Who**: the journal's owner, on a phone (393x852) or a desk (1280x800);
  and, with the open-source release and the public demo, a person meeting
  the console for the first time, who sees exactly these states first.
- **The job it does**: whatever the journal is doing (arriving, out of
  reach, refusing the login, empty), the list pane says one thing, in the
  console's own words, with the one action that helps.
- **Success measure**: the list's five states (loading, no link, server
  error, login refused, nothing written yet) and the two empty views
  (Statistics, Reports), pictured before and after at both sizes: each
  after-picture holds one message, no browser's or server's raw words, no
  developer's words, and its action; `tests.js` holds a check per state,
  and ui-rules.md's states rule names it.
- **Constraints**: a feature's data is journal entries (no schema change;
  this one keeps no data at all); every action gets a voice order (VCMDS)
  and immediate feedback (Retry shows the loading state in the same
  frame); nothing writes an entry without a tap or a confirmation; no new
  motion (ui-rules.md, "No entrance motion": the loading state is still);
  words by ui-rules.md's "Words" and "Buttons say what happens"; the
  "Keep" list untouched (the empty search state, the Standby pane); the
  classified and csp blocks untouched; the manual's pages 12 and 13 follow
  the labels.
- **Non-goals**: the Config dialog's redesign into sections or its title
  (the owner's open decision in TODO.md, "The design pass's top five");
  a guided first-run tour; a skeleton that shimmers; the chats, the deck;
  the everyday views' small known faults (TODO.md keeps them, each its
  own order); a page opened from a file with no server set.
- **Assumptions**:
  - A1: "polished" here is the edges, not another pass over the middle:
    the survey's twenty pictures of the everyday views showed two small
    faults, its twenty-four of the states showed the list above.
  - A2: the dialog keeps its title, "Connection", and its order; only the
    three sign-in labels, the note under them and where a refusal is said
    change.
  - A3: the loading state reuses the reader's Standby mark, still, so no
    animated rule is added.
  - A4: a journal with no entries is rare for the owner and the first
    thing a newcomer sees; it gets words and one button, not a tour.
  - A5: with rows on screen (a warm start, a reload) a failure keeps the
    rows and stays a toast and the header's chip, as now, in the new words.
- **Open questions**: none BLOCKING. Non-blocking, for the go / no-go:
  whether this slice (the edges) is the polish the owner meant, or one of
  the two others the survey could feed: the Config dialog as a real
  Settings page, or a sweep of the everyday views' small known faults.

Examples are made up, never the owner's names or data: the server in
every check is `https://journal.example`, the login `sam`.
