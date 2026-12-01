# Critique: Number One's questions, answered in the chat

**Verdict: SIMPLER**

The problem is real and worth fixing. The spec, though, builds the
expensive path: it scrapes the screen or the mirror, then works out
keystrokes for every form layout. Hermes already offers a cheaper and
safer channel, and the repo already talks to it. Hermes's gateway
publishes the open question as data, and an answer sent through it is
tied to that one question's id. So keys can never land on the wrong
question. Build on that, and cut the criteria to fit 123 lines.

- **Is the problem real?** Yes. The evidence is the order of 2026-11-28,
  with the captain's words ("looks off and unusable") and his screenshot
  of the approval card. The code shows why it happens. `engCard`
  (index.html ~62681) puts the last 3000 characters of the screen in a
  `<pre>`. It makes chips only from lines matching
  `^\s*(?:❯\s*)?([1-9])\.`, and a boxed line starts with `║`, so a
  Hermes prompt gets no chips at all. The poll (engineer.py ~2592) sends
  only `screen`. The mirror cannot help either: `tool_block`
  (harness_hermes.py ~456) keeps only `command`, `path`, `pattern`,
  `url` and `description` from a call's arguments, so it drops clarify's
  `questions` today. TODO.md has no item for this; the order is the only
  source.
- **Build at all?** No existing view does this. The Open questions view
  (`task_no1`) is for asks written as entries, not for a prompt that
  blocks the TUI. But most of the parts exist:
  - **The gateway.** `scripts/hermes_gateway.py` already attaches to
    Number One's standalone gateway and calls `session.resume` (its
    `show` op). The TUI's turns run there (hermes-harness.md, 11-05).
  - **What `session.resume` returns** (in the Hermes install on this box,
    read-only: `tui_gateway/contracts/canonical_sessions.py`):
    - `prompts`: a list of `CanonicalPendingPrompt` (`kind` approval or
      clarify, `prompt_id`, `execution_generation`, `choices`, `command`,
      `question`, `multi_select`).
    - `open_requests`: a classic-CLI viewer's clarify batch as one
      `clarify` request, holding every question's `qid`, `question`,
      `choices` and `multi_select` (`gateway/session_clarify_batch.py`).
  - **Answering.** `clarify.lock {request_id, question_id, answer}`
    answers a batch one question at a time. The lock on the last question
    settles the whole request (`lock_answer` in
    `gateway/session_server_requests.py`). `approval.respond {prompt_id,
    choice}` and `clarify.respond` exist too. All of them are tied to a
    request id or an execution generation. An answer to a question that
    has gone is `None` or `already_resolved`, never a keystroke into the
    next prompt.
  - **A1 (the row is written before the TUI waits).** The source says yes
    (`agent/session_persistence.py`: tool-call rows "were saved before
    the tools ran"). It no longer matters, because the gateway is the
    better source.
- **The smallest version** that tests the value:
  - The poll's blocked branch, for a Hermes member only, adds `ask`: the
    gateway's open clarify request or approval prompt, as data.
  - A new `answer` verb, behind one C route shaped like `thread` (JSON on
    stdin), sends `clarify.lock` per question or `approval.respond`.
  - The card shows **one question at a time** ("2 of 5"), as Hermes's own
    batch panel does. A choice is a 44px button, with the first marked
    recommended. "Other" and an open-ended question get a 16px field and
    a Send. A multi-select toggles and has one Done. Each tap locks that
    question at once and folds it to its answer, so no form-wide Send
    gating is needed, and five questions never have to fit at 393x852.
  - The approval card is the command in a code block and its four choices
    as buttons. It costs about 10 lines once `ask` exists, and it is the
    captain's screenshot, so keep it. "The clarify form alone" would
    leave out the very case that was reported.
  - The fallback for anything else, including every engineer's Claude
    Code: today's card, with the box's border characters stripped from
    each line before the chip regex runs (about 2 lines). That fixes the
    screenshot's chips even when the gateway is down.
  - Voice: extend `engAnswer` so "answer <n | a choice's words>" works on
    the current question, plus "send the answer".
- **The cut**:
  - AC-3's key sequence and its stand-in herdr recording, which the
    gateway replaces. AC-3 becomes "each tap locks its answer through the
    gateway and folds at once".
  - AC-4's "the screen no longer shows the question" check: the
    request-id fence does this for free. Keep the failure line and Retry.
  - AC-2's Send gating, and its rule that a lone single-select sends on
    tap: one question at a time makes both moot.
  - Defer AC-6's "answer 1 and 3" and "answer other <words>" (dictation
    into the focused field already covers typed text). Defer A4's
    "1 more waiting": the next prompt is simply the next `ask`.
  - AC-8 becomes lines in the existing `targets.py`, `axe.py` and
    `keyboard.py` views of the chat, not a new Chromium check.
  - **Padding:**
    - AC-5's "a tap sends that choice alone and folds as AC-3" restates
      AC-3.
    - AC-6 repeats AC-2 and AC-5 by voice.
    - AC-2's Send rule and AC-3's fold are one behaviour split in two.
  - What is left is about 5 ACs: the structured card (clarify), the
    approval card, the answer through the gateway with its failure and
    Retry, voice, and the cleaned fallback.
- **Served by what exists**: about 55%. That covers the gateway client
  (attach, `session.resume`), the poll's blocked branch, the
  `/engineer/<name>/<verb>` route family (`EngineerRun` with stdin, as
  `thread`), and the `engCard` fold, poll and toast path with its "answer"
  voice order.
- **Top risks** (likelihood x impact, each with a mitigation):
  1. **Keys landing on a different question** (in the spec as written:
     high x high). A queued prompt moves forward between the poll and the
     keys, arrows move the selection by one too many or too few, or typed
     text plus Enter answers the next question. Re-reading the screen
     before each key still leaves a race.
     *Mitigation:* use the gateway's request-id and generation fence.
     Never compose answers out of keys for a Hermes form; keys stay only
     in the fallback card, where they are today.
  2. **The gateway refuses a one-shot client** (medium x high).
     `may_settle` needs `session:respond`, and the actor must be attached
     to the session. Our script attaches only for the length of one call.
     It is also not yet proven that the TUI redraws after another viewer
     settles the request (the source says every renderer gets
     `request.cancel reason: resolved`).
     *Mitigation:* `answer` does `session.resume` and the lock in one
     connection. The architect proves both on a scratch Hermes in its own
     `HERMES_HOME` before any page code. If it is refused, that is a kill
     criterion for this path (see below).
  3. **A private API that keeps moving** (high x medium). `open_requests`
     and `clarify.lock` are recent internals (#140400). A Hermes upgrade
     can silently drop the structured card.
     *Mitigation:* any missing or unexpected shape gives no `ask`, and the
     page falls back to the cleaned screen card. Base `test_harness_hermes`
     fixtures on the contracts' field names. Count one Hermes upgrade per
     month in the upkeep.
  - **Privacy:** "Always allow" writes Number One's allowlist with one
    tap from a phone. The captain dropped it at H1: it is off the card
    (required change 6), the terminal's alone. Secret
    entries: Number One's login reads only placeholders, so a question
    cannot quote one. Nothing writes an entry.
  - **The public repo:** fixtures and examples must be made up, and
    nothing from the screenshot may be copied.
  - **The frame budget:** negligible. The card is drawn only on a change
    to `ask` or `screen`, and it is not in a measured scenario.
  - **The phone:** solved by the one-at-a-time card. The spec's full
    5x5 form is about 1100px against an 852px screen.
  - **engineer.py:** its own "engineer.py:" commit, as the order requires.
- **Cost of ownership**:
  - **The spec as written:** about 280-350 net lines, over 2.5x the
    123-line budget and above the 172-line median of `growth.py history`.
    That is the parsing of the mirror's arguments, the key composer for
    four layouts, the comparison of the screen, more `KEYS`, typed text
    through say, and the full form.
  - **SIMPLER:** about 120 net lines. The split is roughly
    `hermes_gateway.py` +40 (`ask`, `answer`), `engineer.py` +20 (the
    poll's `ask`, `cmd_answer`), `lcars_engineer.h` +10 (the `answer`
    verb), and `index.html` +50 (the stepped card, Done and Other, the
    failure line, voice, the border strip).
  - Any criterion over 60 lines must be split or cut: the card is the
    one at risk.
  - No vendored code.
  - **Tests:** `test_harness_hermes.py`, or a sibling, for `ask` and
    `answer` against a recorded `session.resume` reply and a stand-in
    gateway. `test/code.py`-style lines for the route's argv and its
    refusals. `tests.js` for the card, the fold, no `POST /entries`, and
    the unchanged "a chip per numbered answer". Lines in
    `targets.py`/`keyboard.py`/`axe.py` for the card's fields.
  - **The fragment:** `changelog.d/obrien-c33-no1-questions.md`, **minor**,
    since this is a new way to answer.
- **Kill criteria**:
  - On a scratch Hermes, `clarify.lock` or `approval.respond` from
    `hermes_gateway.py` is refused, or the TUI does not leave its prompt
    after the answer. Then drop the structured path and ship only the
    border strip in the fallback card (a patch). Do not build the key
    composer.
  - After shipping, the captain still answers by the ↑ ↓ Enter keys on a
    structured card within two weeks, or a Hermes upgrade breaks `ask`
    twice in a month. Then remove the structured card and keep the
    fallback.
- **Required changes** (for SIMPLER, before the architect):
  1. Name the gateway (`session.resume` with `prompts` and
     `open_requests`, `clarify.lock`, `approval.respond`) as the channel.
     Keys go only to the fallback card.
  2. Show the card one question at a time, each answer locked as it is
     given. Drop the form-wide Send.
  3. Merge AC-3, AC-4 and AC-5's fold into one criterion. Cut AC-2's Send
     gating and its lone-question rule. Defer "answer 1 and 3", "answer
     other", and "1 more waiting".
  4. Rewrite A1 and A3 to name what the architect checks first on a
     scratch Hermes: the client may settle, and the TUI redraws.
  5. The fragment is a minor.
  6. The captain's H1 decision (option b): "Always allow" is off the
     card. The approval card shows three choices (allow once, allow for
     this session, deny); the terminal keeps the fourth, and the card,
     its voice orders and the `answer` verb never send it.
