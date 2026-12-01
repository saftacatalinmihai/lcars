# Spec: Number One's questions, answered in the chat

The channel is Hermes's gateway (critique.md, required change 1):
`session.resume` gives the open question as data (`prompts`: an approval
or clarify prompt with `prompt_id` and `execution_generation`;
`open_requests`: a clarify batch with its `request_id` and each
question's `qid`), and an answer goes back tied to those ids
(`clarify.lock {request_id, question_id, answer}`, `approval.respond
{prompt_id, choice}`). Keys go only to the fallback card, as today.

First, before any of these is built (design-first.md): the architect
proves on a scratch Hermes, in its own `HERMES_HOME`, that one
short-lived client attaches, reads the question and answers it in one
connection, and that the TUI then moves past the question. If not,
only AC-5 ships, as a patch.

Fixtures, for every check below, all made up and none from a live pane
or the owner's data: a recorded `session.resume` reply (shaped on the
contracts' field names) holding a clarify batch of three questions
(single-select with Other, multi-select, open-ended: "Which branch takes
the fix?", choices like "main", "a new branch") and one holding an
approval prompt (`make check`); a stand-in gateway that serves those
replies and records every request it is sent; and today's screen
fixtures plus one boxed prompt (a `║` at each line's start, a `╚═══`
rule). No check sends anything to a live pane, Number One's or an
engineer's.

## Acceptance criteria (EARS)

- AC-1: WHEN the poll finds Number One, running in Hermes, blocked and
  the gateway's `session.resume` holds an open clarify request or
  approval prompt, THE SYSTEM SHALL add `ask` to the poll's blocked
  answer: the kind, the ids that fence it, each question's text, its
  choices in order, whether it is multi-select, and an approval's command;
  IF the gateway does not answer, refuses, or returns a shape it does not
  know THEN THE SYSTEM SHALL send no `ask`, and the poll is as today.
  An engineer in Claude Code never gets an `ask`. (Checked:
  `scripts/test_harness_hermes.py` or a sibling, on the recorded replies
  and the stand-in gateway, up and down.)
- AC-2: WHEN the poll carries a clarify `ask`, THE SYSTEM SHALL show one
  question at a time ("2 of 3"), its text whole, each choice a 44px
  button labelled with the choice's words alone and the first marked
  recommended, "Other" and an open-ended question a 16px field with Send,
  a multi-select's choices toggling (pressed state shown) with one Done,
  and no box-drawing character or key-hint line in the card; WHEN the
  poll carries an approval `ask`, THE SYSTEM SHALL show its command whole
  in a code block and exactly three buttons, allow once, allow for this
  session and deny, none pre-selected or marked recommended, and no
  "always allow" (the terminal keeps it). (Checked: tests.js on the
  fixtures' polls; lines in `test/targets.py` (44px under a finger),
  `test/keyboard.py` (16px) and `test/axe.py` (nothing new) on the chat
  with the card up, at 393x852 and at 1280x800, each with no page wider
  than the screen and the message box still on screen.)
- AC-3: WHEN the owner answers a question (a choice's tap, Send, Done),
  THE SYSTEM SHALL in the same frame fold that question to "Answered:
  <the answer in words>" marked sending and show the next question, and
  SHALL send that one answer through the `answer` verb, which in one
  gateway connection resumes the session and sends `clarify.lock` with
  the question's request and question ids, or `approval.respond` with the
  prompt id; no key goes to the pane, and no journal entry is written.
  The `answer` verb SHALL refuse, before any gateway call, an approval
  choice other than once, session or deny. IF the answer is not
  delivered (the route or the gateway refuses, the question is already
  resolved, the network is down) THEN THE SYSTEM SHALL mark that line not
  sent with the reason and Retry, and bring back that question with the
  owner's choice or typed text kept; offline nothing is queued for later.
  (Checked: tests.js for the fold, the failure line, Retry and no
  `POST /entries`; a functional test of the route against the stand-in
  gateway: exactly the expected request per answer, the refusals with the
  gateway never called, an `already_resolved` answer reported, not
  resent.)
- AC-4: WHEN a structured card is shown and the owner says "answer
  <n>" or "answer <a choice's words>", THE SYSTEM SHALL do what that
  choice's tap does on the current question, and "send the answer" SHALL
  press its Send or Done; IF the words match no choice on the card ("answer
  always allow" included) THEN THE SYSTEM SHALL say so in a toast naming
  the choices and send nothing. "answer up", "down", "enter", "escape" and
  "press two" keep working on the fallback card as today. (Checked:
  tests.js through `vMatch` and the orders' functions.)
- AC-5: WHEN the blocked poll has no `ask` (Claude Code's questions, the
  folder-trust question, the gateway down, an unknown screen), THE SYSTEM
  SHALL show today's card - the screen's text, a chip per numbered line,
  ↑ ↓ Enter Esc - with a box's border characters taken off each line
  before the chips are found, so a numbered line inside a box is a chip;
  IF the screen is empty THEN the card says it is waiting on an answer on
  their screen, with the four keys. (Checked: tests.js on the boxed
  fixture; the existing "a chip per numbered answer" and "answered: the
  card folds at once" pass unchanged.)

## States

- **Empty**: no question waiting: no card. Blocked, no `ask`, an empty
  screen: AC-5's waiting card.
- **Loading**: between a tap and the gateway's answer the line is marked
  sending; the next poll's `ask` without that question clears the mark,
  and a question already answered is not drawn again (AC-3).
- **Error**: a refused or resolved answer, a down gateway: AC-3's line
  and Retry; a gateway the poll cannot read: AC-1's no `ask`, AC-5's card.
- **Offline**: a tap with the network down is AC-3's failure at once;
  the question stays answerable when the network returns.
- **The phone and the desk**: AC-2's lines at 393x852 (touch) and
  1280x800.
- **The spoken order**: AC-4; Retry and every button is reachable by an
  order, listed in the help panel from `VCMDS`.

## Deferred

- "answer 1 and 3" (a multi-select by voice is each choice, then "send
  the answer") and "answer other <words>" (dictation into the focused
  field covers it).
- "1 more waiting": the next prompt is simply the next `ask`.

## Out of scope

- "Always allow" anywhere in the console: the card, its orders and the
  `answer` verb never send it.
- A structured card for Claude Code's `AskUserQuestion`; engineers keep
  AC-5's card.
- The Open questions view and its `task_no1` cards; the deck; Telegram
  and Hermes's dashboard.
- Hermes's approvals mode, Number One's guard and deny list (the
  captain's), and the profile except through `no1_hermes_seed.py`.
- Questions in an earlier, read-only conversation.
