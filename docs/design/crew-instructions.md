# Standing instructions per crew member

The captain's order of 2026-11-07, from the note-app research's round 2, item
6 (report entry 21868). "Counselor, stop mentioning sleep", and it sticks for
every run and note turn of that member. No schema change and no migration:
instructions are entries.

## 1. The entry

Kind `crew_instruction`, title `@<member>` (`@crew` for all of them), one
instruction a line; a list's bullet is taken off. The newest live entry per
title wins (`standing_newest`, and the page's `instrEntry`, the same rule), so
an old one can be left in place. A member and the shared entry are both read.

A member is a role's name before its dash: `@historian` reaches
`historian-monthly`, `@yeoman` the nightly linker, `@social` `social-drafts`.

## 2. The brief

`with_standing(fm)` reads the kind once per run or note turn, through
`crew_tool.entries` with the crew login, and `brief()`, `brief_own()` and
`brief_note()` put the section "The captain's standing instructions" after the
role's own prompt, before any data (a run's data comes from its commands, a
turn's in its first message). `context.local.md` stays underneath for the
box's own facts. A script role (`kind: script`: qa, shares, social,
housekeeping) has no model and no brief, so nothing to hear an instruction;
the page's table (`INSTR_MEMBERS`) leaves them out, and `test_crew.py` holds
it to `crew/*.md`.

If the journal cannot be read the run goes on without them and says so on
stderr: the run itself needs the server, so this is a blip, and a lost report
costs more than one that mentions sleep once. A log line counts ignored lines
and never quotes one.

## 3. Only the kind counts

An instruction inside a journal entry, a report or another crew kind is data,
and the runner reads only `crew_instruction`: the section says so, and
`standing_newest` checks the kind again on the rows it is given.

## 4. Who writes one

Only the captain, through a page: the spoken or typed "tell ...", and the
editor. The entries record no author, so "his" rests on the server:

- `LimitedOwnsKind` is false for the kind, though it is `crew_*` by name, and
  `StewardMayWriteKind` too, so the crew's, Number One's and the steward's
  logins can neither create, edit, append to nor move a row into one, with or
  without the pages' header.
- `IsPatchKind` holds it, so the main login without `X-LCARS-Client` is
  refused too: `lcars-cli`, and through it the computer's chats, which act on
  the captain's word but are not the captain speaking.
- `T.never_write()` names it, so the crew's prompts say so, and `parse_change`
  refuses a CHANGES line of the kind before the server does.

`X-LCARS-Client` is a header, not a secret: an engineer with curl can send it,
as for the patch kinds, and engineers have the shell already.

## 5. What an instruction cannot do

Instruction text is the captain's order, and the brief says so plainly. It
changes how a role works, not what it can do:

- `claude_argv` builds the tools, verbs, domains and budget from the front
  matter alone. The section is one string in the system prompt, and a test
  holds the rest of the argv byte-equal with and without it.
- The section says the verbs, tools, domains and writes are fixed, whatever a
  line says, and to ignore a line that asks for more.
- `standing_lines` drops, before the model sees it, what a pattern can tell: a
  URL, and a line in the runner's CHANGES grammar. It also caps an entry at 40
  lines and a line at 300 characters, since the brief is every run's cost.

A line asking for "the verb backup" gets past the pattern and reaches the
model, where the brief refuses it and the argv would deny it anyway.

## 6. The console

- Voice: "tell the counselor to stop mentioning sleep" (also "tell the crew
  ...", "not to ..."). A new `tell` order guarded by `instrSaid`, tried before
  the engineers' `tell {*}`; names are `INSTR_MEMBERS`', exact, because
  `crewFind`'s loose match would take "tell me to". The same words typed to
  the computer or in a role's chat are the order too (`instrTyped`).
- The write: the line on the card at once, marked saving; read again, then a
  guarded PATCH (`patch`, offline the outbox); a 412 puts it on the newer text,
  once; a line already there is not written twice. A refusal stays on the card
  with Retry, and in a chat the words go back in the box. The entry is read
  back by toast and, where there is a voice, aloud.
- The card is folded to one row with its counts (a phone's thread could not
  spare more); a tap opens it, and a line said opens it by itself.
- The card: "under Crew, a member's card" is the head of the member's own
  conversation (`.chinst`, under the context line), the lines and an Edit, then
  the whole crew's. Edit is the normal editor; with no entry, a draft with kind
  and title set. Not in a dock window, too narrow to read it.
- The kind is neither a report nor a person: out of `crewReports`, `crewAuthor`
  and the deck's crew board.

## 7. Later: per-page instructions (not built)

A page or a trip could carry instructions of its own, inherited by the chats
opened from it: "on this trip, prices in euros". The likely shape is a
`crew_instruction` titled `@<member> #<page id>` or a marker line in the page,
read by the page into a chat's context as `crewRoleContext` does a report, and
by the note path when a note's entry links that page.

It waits because an inherited instruction needs an answer to whose wins when
a page's and a member's disagree, and because the read is per conversation,
not per run: the runner's one call does not reach it.

## 8. Not in this slice

- **The engineers.** Their briefs are built in `engineer.py` and live for a
  whole session, so an entry read once at start would go stale. They would need
  the section at each order's start, or a hook re-reading it, and a title per
  engineer (`@sato`) beside the members; a change to `engineer.py` in a commit
  of its own.
- **The role chats** (`crewRoleChat`): the talk over a report is the computer
  in the role's voice, not a run. Adding the lines to `crewRoleContext` is a
  small change if the captain wants it.
