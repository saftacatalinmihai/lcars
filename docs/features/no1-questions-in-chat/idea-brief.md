# Idea brief: Number One's questions, answered in the chat

- **Problem** (1-3 sentences): when Number One runs in the Hermes harness
  and stops on a question, the console's chat shows the question card as a
  raw scrape of Hermes's terminal prompt: box-drawing borders (a `║` at
  each line's start, a `╚═══` rule), the question and the first choices
  scrolled off the top, the key hints ("↑/↓ select · Enter confirm · 1-4
  quick pick · Esc/Ctrl+C deny", "queued (1)") as text, and only four key
  buttons (↑ ↓ Enter Esc), because the card's number chips match only
  `^\s*(❯\s*)?[1-9]\.` and a boxed line starts with `║`. Two kinds come
  out wrong: Hermes's command approval prompt (four choices about one
  command) and Number One's clarify tool (a form of 1-5 questions, each
  single-select with up to 4 choices, the first recommended, and an
  "Other" free-text row Hermes adds; multi-select; or open-ended). The
  owner can answer it today only by working Hermes's keys blind.
- **Who**: the journal's owner, on a phone (393x852) or a desk (1280x800),
  in the console's chat with Number One.
- **The job it does**: shows the question Number One is waiting on as a
  question - its words whole, each choice a labelled button, the
  recommended one marked, a text field where an answer is typed, one
  question at a time - and carries each answer back through Hermes's
  gateway, tied to that question's id, so that Number One gets exactly
  what was chosen. The approval prompt shows the command it is about and
  three choices (allow once, allow for this session, deny); "always
  allow" stays the terminal's. The same is reachable by voice ("answer 2",
  "answer allow once", "answer <a choice's words>", "send the answer").
- **Smallest version** (the critic's SIMPLER, GO at H1): the poll's
  blocked branch carries the gateway's open question as `ask`; an
  `answer` verb behind one route sends `clarify.lock` or
  `approval.respond`; the card steps through the questions; the fallback
  card strips box borders so its number chips appear.
- **Success measure** (one you can check): a recorded `session.resume`
  reply holding an approval prompt draws a card with the command whole
  and exactly three choice buttons, no "always allow"; one holding a
  clarify batch (single-select with Other, multi-select, open-ended)
  draws each question in turn, and its answers, given by taps and by
  voice, reach a stand-in gateway as exactly one `clarify.lock` per
  question with that question's ids; the boxed screen fixture, with no
  `ask`, draws a chip per numbered line. Claude Code's own questions (the
  existing behaviour-suite check, "a chip per numbered answer") pass
  unchanged.
- **Constraints**: a feature's data is journal entries (no schema
  change), and this one writes none: an answer goes to Hermes's gateway,
  never into the journal, and keys go to a pane only from the fallback
  card, as today; every action gets a voice order (VCMDS) and
  immediate feedback (the card folds into what was answered, marked
  sending, in the same frame; a failure says so on that line with Retry
  and the choices kept); nothing writes an entry without a tap or a
  confirmation; 44px targets under a finger, 16px text fields
  (ui-rules.md, "Targets"; keyboard.py); tests use recorded gateway
  replies and screens as fixtures and a stand-in gateway - no answer, no
  key and no say ever
  goes to a live pane, Number One's or an engineer's, from a test or a
  trial; screens are captured from a scratch Hermes in its own
  `HERMES_HOME` under the scratch cache, never Number One's profile nor
  the default one's data; Number One's Hermes profile, hooks and guard
  change only through `scripts/no1_hermes_seed.py`, and a change to the
  guard or the deny list is the captain's; `scripts/engineer.py` changes go
  in a commit of their own named "engineer.py:"; `index.html` hunks stay
  outside the classified and csp blocks; the same card serves every
  engineer's Claude Code questions, which must keep working; the manual's
  crew page follows the card.
- **Non-goals**: "always allow" from the console (it writes Number One's
  allowlist; the captain's H1 decision keeps it on the terminal); a key
  composer for Hermes's forms; "answer 1 and 3", "answer other <words>"
  and "1 more waiting" (deferred); a structured card for Claude Code's own `AskUserQuestion` (the
  engineers keep today's card, cleaned of box art at most); the Open
  questions view (`task_no1` entries) and its card, which are unchanged;
  the deck; changing Hermes's `approvals.mode`, the guard or the deny
  list; answering a question from Telegram or Hermes's dashboard;
  questions in an earlier, read-only conversation.
- **Assumptions**:
  - A1 The gateway lets a short-lived client settle: `hermes_gateway.py`,
    attached for one connection, may `session.resume` Number One's session
    and then `clarify.lock` / `approval.respond` on it (`may_settle`
    needs `session:respond` and an attached actor). The architect proves
    this first on a scratch Hermes in its own `HERMES_HOME`
    (design-first.md); if it is refused, the structured path is dropped
    and only the fallback's border strip ships, as a patch.
  - A2 The approval prompt's choices and command come from the gateway's
    `CanonicalPendingPrompt` (`choices`, `command`); the card offers
    three of them, allow once, allow for this session and deny (the exact
    values pinned from the recorded reply), none pre-selected or marked
    recommended; "always allow" is never sent by the card, its orders or
    the `answer` verb.
  - A3 The TUI redraws past a question another viewer settled (the source
    sends every renderer `request.cancel reason: resolved`). The architect
    checks this in the same scratch run as A1; if the TUI stays on the
    question, it is the same kill criterion.
  - A4 One question at a time: the card steps through a batch and locks
    each answer as it is given; a prompt Hermes queues behind it is
    simply the next poll's `ask`.
  - A5 The spoken order works on the current question; "send the answer"
    presses its Send or Done; a multi-select by voice is each choice in
    turn, then "send the answer".
  - A6 The change is a minor (a new way to answer); the fragment is
    `changelog.d/obrien-c33-no1-questions.md`. If the kill criterion
    fires, the border strip alone is a patch.
- **Open questions**: BLOCKING none. The critic's smallest version and
  the captain's H1 decision on "always allow" (off the card) are applied.

Examples are made up, never the owner's names or data.
