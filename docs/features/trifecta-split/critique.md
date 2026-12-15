# Critique: break the lethal trifecta (trifecta-split), round 2

**Verdict: GO**, with three conditions for the architect (below).

Round 1 (REVISE): one door of three gated, the key forgeable by a typed
`[No.1]`, the batch rule vague, the research folder ungated, and the Number
One half bundled in. All five are answered in the revision.

## Round 1's issues, checked against the code

- **Other doors**: closed. AC-7 denies `no1.py` and `crew_tool.py` whole,
  in steward_allow's spellings plus the worktree-relative ones. A deny wins
  over auto mode, which is the right tool.
- **Forged order**: closed for the typed path. `cmd_say` calls
  `turn_set(*say_turn(...))` at engineer.py:1561, and `say_turn` trusts the
  text. AC-2 keys on `LCARS_ENG_NAME` instead. The queued path is still
  open: see condition 1.
- **Batch rule**: exact. AC-3 takes the union of the rows from the captain
  and from No.1. DM, seat, ship, job and refresh rows add nothing, and a
  delivery with no person's row leaves the earlier ids standing. This
  matches `slip_turn`'s existing None cases (engineer.py:5544-5570) and
  `seat_deliver`'s `turns[-1]` (8808).
- **Caller lookup**: AC-6 covers the environment, then the worktree, then
  the research folder, and `LCARS_STEWARD_WHO` never lifts the gate.
  Correct.
- **Number One half**: dropped by source and recorded (AC-8), and the
  guard route is deferred as its own slice with round 1's conditions.
  Right.
- **Briefs**: folded in and tested by test_brief. Fine.

## Does denying no1.py and crew_tool.py break engineers' work?

No.

- No `crew/*.md`, CLAUDE.md line or engineer brief has an engineer run
  either script. They name them only as Number One's or the scheduled
  roles' (CLAUDE.md 943 and 1034 are Number One's `no1.py report`,
  `no1.py steward`). Engineers publish with `report.py`.
- The tests are unaffected. `test_no1.py`, `test_crew.py` and the Hermes
  tests import or start these scripts from inside Python, and a Bash deny
  rule matches only the command line the agent types.
- engineer.py's `import crew_tool` is untouched.
- The one cost: an engineer working on `no1.py` or `crew_tool.py` can no
  longer run its own copy by hand (`--help`, a manual drill). That is
  acceptable, because the tests are the check. The architect should say so
  in the brief's sentence.
- `no1_hermes_seed.py` and `no1_hermes_guard.py` do not match the
  `scripts/no1.py:*` prefix.

## Conditions (for the architect)

1. **Queued forged slips.** When the engineer is not in the seat,
   `cmd_say` queues through `seat_want` with sender `"No.1"` whenever the
   text starts with `[No.1]` (engineer.py ~1522). The sender comes from the
   text, so at delivery AC-3's "by the slip's sender" cannot tell a forgery
   from a real order. AC-2 requires that it can, so the say must change
   what it writes when `LCARS_ENG_NAME` names an engineer. Two options:
   - refuse the say outright, since engineers DM through their turn's end
     (`turn_route`, seat_want at 5629) and not through `say`; or
   - queue it under the caller's name.

   Pick one, and test it together with the typed case.
2. **Number One exempt by name.** `no1.py steward` runs from Number One's
   own worktree (`~/lcars-eng/number-one`, under ROOT), and its
   `LCARS_STEWARD_WHO` no longer lifts the gate. That means AC-6's
   worktree lookup would gate Number One as an engineer. Exempt the
   `number-one` name in the lookup and test it from that cwd. AC-6's
   "Number One's `get 7` passes" must run from that directory, not from a
   neutral one.
3. **One choke point in steward.py.** Do the gate inside `run()` right
   after `entry_id`, before the `get` branch. Today `get` returns before
   `who_am_i` is ever called (steward.py:227-232), and putting the gate
   after that early return would leave `get` ungated. Keep the request
   count at zero for every refused op.

## Risks (likelihood x impact, mitigation)

- **The queued slip forged (high x high, until condition 1).** It is the
  one real hole left. Mitigation: condition 1 and its test.
- **Follow-up turns refused (medium x low).** Over-grant from orders that
  mention `#N` slip or refresh marks is harmless, since it widens the
  gate and never blocks. Mitigation: the kill criteria below. The refusal
  line names the fix.
- **The state file is the engineer's to write (low x high).** A6 accepts
  this, like `env -u`. A page would need to know engineer.py's internals.
  This is a guardrail, not a sandbox, and the brief says so.
- **Phone, frame budget, Secret entries, public repo:** not touched. No
  page changes, Secret rows are already placeholders under the steward's
  login, and the fixtures are generic.

## Cost

- **Lines:** a forecast of 55-70 net production lines is credible.
  - engineer.py, about 30: the id regex, the ids on `turn_set`, the
    caller check plus condition 1, the deny helper (16 rules from a loop,
    about 8 lines), two brief sentences.
  - steward.py, about 30.
  - That is about 3x the median of 21 and within the 123 cap.
- **Vendored code:** none.
- **Tests:** test_steward (the gate table, request count zero, Number
  One's cwd), test_seat and the say tests (both paths, the batch, the DM,
  the job, the typed and queued forgeries), the settings' denies,
  test_brief.

## Kill criteria

As the brief has them. Fall back to the 10-line "no steward for engineers"
if, over 30 days, more than one order in ten that names an entry needs it
named again on a follow-up turn, or if a legitimate fix is lost because the
turn's ids were missing.

## The owner's choice (H1, 12-08)

The owner chose the fallback weighed above (round 1's "cheaper path"):
engineers lose `steward.py` altogether, denied with `no1.py` and
`crew_tool.py`; Number One keeps it. The order-id gate, and with it this
round's three conditions, are not built. No second critic round for the
narrower scope (Number One's word).
