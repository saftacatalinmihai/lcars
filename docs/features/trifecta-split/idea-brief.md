# Idea brief: break the lethal trifecta (trifecta-split)

Slice 4 of docs/design/hermes-reuse.md (section 2, "The lethal trifecta"
row; section 5, item 4). The owner's tick on question 3 (a): "Yes, both
halves: engineers read your entries only by an id the order names; I read
web pages only through my researchers." Revised after the critic's REVISE
(critique.md): the engineers' half ships here, with its other doors and
its forged key closed; the Number One half is **dropped by source** in this
slice and recorded, with the route that could work proposed as a slice of
its own for the owner's tick.

- **Problem** (1-3 sentences): an engineer holds all three legs of the
  trifecta at once - the owner's private entries, untrusted web pages, and
  a way out. It has WebFetch unrestricted (`CREW_TOOLS`, engineer.py:703)
  and `steward.py get` of any entry without a prompt (`steward_allow()`,
  engineer.py:1115), so a fetched page that talks it into `steward.py get
  41` and a fetch of a URL carrying the text closes the loop. Two more
  doors read any entry the same way (`no1.py journal|api`, with Number
  One's and the owner's logins; `crew_tool.py get|list|...`, with the
  crew's), and the key to the gate - "the order names it" - can be forged
  by the engineer itself (`engineer.py say` trusts a typed `[No.1]`).
- **Who**: the journal's owner, through his engineers. No page of the
  console or the deck changes; the owner sees the effect only as a
  refusal line in an engineer's transcript (the console's chat with that
  engineer, on a phone or a desk).
- **The job it does**: an engineer reaches an entry of the owner's only
  when an order from the owner or Number One, as the delivery path knows
  them, names that entry; every other sanctioned door to the journal is
  closed to engineers.
- **Success measure** (one you can check): in `scripts/test_steward.py`,
  `steward.py get 41` from an engineer whose current order names `#41`
  answers the row, and `get 7` from the same engineer is refused with one
  line and no request reaches the stand-in journal; a `[No.1] ... #7`
  typed through `engineer.py say` from that engineer's own environment
  leaves `get 7` refused; and the engineer's session settings deny
  `no1.py` and `crew_tool.py`.
- **Constraints**: a feature's data is journal entries (no schema change,
  no migration: the ids live in the engineer's state file, beside the turn
  `turn_set` already records); no UI action is added, so no voice order;
  nothing writes an entry without the owner's word (this slice only
  refuses more); tests from fixtures only (a stand-in journal, scratch
  `LCARS_ENG_STATE` and `LCARS_ENG_ROOT`); nothing of this slice makes
  steward.py or engineer.py need Hermes; no live Hermes profile, no live
  state, no live journal touched.
- **Non-goals**: the Number One half (dropped by source, below); a sandbox
  (bubblewrap) round the crew's shell; the scheduled crew roles' `web:`
  hosts; Number One in the Claude Code harness (`NO1_TOOLS`); the
  console's chat (`lcars_chat.h`, WebFetch to the weather host only -
  untouched); lcars-cli; the crew notes' CHANGES path; the server's
  steward gate (`lcars_logins.h`); gating Number One's own steward.py.
- **The cheaper alternative, weighed**: drop `steward_allow()` from
  `crew_settings` and have steward.py refuse any caller `LCARS_ENG_NAME`
  names; data fixes then go only through `no1.py steward`. About 10 lines,
  and it closes the same leg - but it takes the engineers' fixes away
  entirely, and the owner ordered "by an id the order names". Kept as the
  fallback if the gate's refusals cost more than the kill criteria allow.
- **The other alternative, weighed**: WebFetch only in the research
  subagents, the main context without it. Rejected. Claude Code gives a
  subagent only the parent's `--tools` (tried, engineer.py:697-699), so the
  main context cannot lack WebFetch while its researchers keep it - the
  same "children never gain a tool" rule Hermes has (below). It would also
  cost the engineers' everyday reads of docs and specs, most of their
  fetches. The id gate cuts the private-data leg at its doors and leaves
  the web alone: chosen.
- **steward.py's other ops**: gated the same way, every op that takes an
  id (get, title, set, replace, append, delete, restore). Why: each reads
  the row first (`apply_change`'s fresh read, the 412), and several print
  part of it back - `title` the old title, `replace` the changed lines,
  every fix its old value into a `crew_fix` record - so a write is also a
  read; and a page that cannot make an engineer read an entry should not
  make it change one either. It is the same check at the same choke point
  (`entry_id(argv[1])`, steward.py:226, before any request), so it costs
  nothing extra. `new` takes no id and reads nothing of the owner's but
  its own row: not gated.
- **The Number One half, dropped by source**: Hermes's `delegate_task`
  cannot give a child a toolset its parent lacks.
  `_resolve_child_toolsets` (~/.hermes/hermes-agent/tools/
  delegate_tool_toolsets.py:77-125) intersects a requested `toolsets` with
  the parent's (98-100), inherits the parent's otherwise, and copies the
  parent's `disabled_toolsets` into the child's (112-121). So the ordered
  route - `web` disabled on the main platforms, the researchers keeping it
  - leaves the researchers without `web_extract` too. Per the order ("if
  Hermes's delegation cannot..., the Number One half is dropped and
  said"), it is dropped and said in hermes-reuse.md's slice 4. The route
  that could work (the parent keeps `web`; Number One's `fail_closed`
  guard refuses page reads in its own sessions and the terminal in a
  researcher's, telling them apart by state.db) is new design and is
  proposed there as a slice of its own for the owner's tick, with the
  critic's conditions (spec AC-8).
- **Assumptions**:
  - A1: an order names an entry as `#<digits>` (`#41`), the form the
    briefs, crew notes and fixes already use; "entry 41" does not count.
    Number One's brief says so.
  - A2: the ids are the current turn's, as ordered. A delivery holding at
    least one row from the owner or Number One sets the ids to the union
    of the ids those rows name (none named: none), replacing the last
    turn's; the other rows in it (a DM, the seat's, the ship's, a job's,
    a refresh) add none. A delivery or a say with no row from the owner
    or Number One leaves the ids before it standing. A follow-up order
    that needs the entry again names it again; the refusal says so.
    Widening to the whole task is a later change if the record shows
    refusals on follow-ups.
  - A3: who the owner or Number One is, is established by the delivery
    path, never by the text: a say run with `LCARS_ENG_NAME` unset or
    Number One's (the console's route, `no1.py crew say`, the owner's
    terminal), and an inbox row engineer.py wrote for such a say (its
    sender field, written in-process with the crew login no engineer can
    read). A say run with `LCARS_ENG_NAME` naming an engineer records no
    ids whatever its text says, typed now or queued.
  - A4: the gated caller is the engineer named by `LCARS_ENG_NAME` (set in
    every engineer's session settings, engineer.py:1111), else the
    engineer whose worktree (`~/lcars-eng/<name>`) or research folder
    (`~/.local/state/lcars-eng/research/<name>`, outside the worktree,
    where a research subagent may `cd`) the call runs from;
    `LCARS_STEWARD_WHO` names the fix's author only and never lifts the
    gate. Number One (`no1.py steward`) and a run from none of those with
    no `LCARS_ENG_NAME` (the owner at a terminal) are not gated: Number
    One already holds the journal through no1.py, and the owner is the
    owner.
  - A5: engineers need neither `no1.py` (its verbs are Number One's; an
    engineer publishes reports with `report.py`, which CLAUDE.md names,
    never `no1.py report`) nor `crew_tool.py` (the scheduled roles' one
    command; its `post` could also write a `crew_inbox` row and so forge
    a slip). Both are denied whole, not verb by verb. Engineers run in
    auto mode, so the absence of an allow rule is not enough: a deny rule
    wins over any allow and any mode.
  - A6: a guardrail, not a sandbox, like the deny lists it joins
    (crew-harnesses.md, "What it cannot do"): it stops a page's persuasion
    at the sanctioned doors; a shell spelling set on getting round it (a
    hand edit of the state file, `env -u`, `cat ~/.env` into lcars-cli, a
    path spelled some other way, the scheduled runners `crew.py`,
    `lcars_linker.py`, `routines.py`, whose output goes to the journal)
    is the existing limit, said in the brief's own words, not fixed here.
    `report.py list` reads report entries' titles with the owner's login;
    engineers need it, and it is left open.
- **Risks** (the order of the spec's checks):
  1. **Two delivery paths** write the turn (`cmd_say` at engineer.py:1561
     and `seat_deliver` at 8808-8810, plus the DM's): an id recorded on
     one and not the other refuses a real order. Both are held by a
     check, the batch included.
  2. **The key forged**: `say_turn` and `say_msg` read `[No.1]` off the
     text, and a say with no prefix is taken as the owner's. Held by the
     caller check (A3) and its test.
  3. **Follow-up turns refused** (A2): a question and its answer ("yes,
     go ahead") make a new turn without the id. Cost: one more line from
     Number One; the refusal names the fix. Number One's brief says to
     name an id only when the owner's order does, never because an
     engineer asked.
- **Forecast**: about 55-70 net production lines, inside the cap of 123
  (`growth.py history`'s median is 21): engineer.py ~30 (the id pattern,
  the ids on `turn_set` through `say_turn` and `slip_turn`, the caller
  check on say, the denies, two brief sentences); steward.py ~30 (the
  caller lookup, the state read, the refusal). Tests: test_steward (the
  gate's table, request count zero), test_seat and the say tests (both
  paths, the batch, the DM, the job, the forged `[No.1]`), the settings'
  denies, test_brief.
- **Kill criteria**: remove the gate (fall back to the cheaper
  alternative or widen to the task, A2) if, over 30 days of transcripts,
  more than one order in ten that names an entry hits a refusal on a
  follow-up turn and needs it named again, or a legitimate fix is lost
  because the turn's ids were missing.
- **Open questions**: none blocking.

Examples are made up, never the owner's names or data.
