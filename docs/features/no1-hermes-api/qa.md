# QA: Number One through Hermes's API server (no1-hermes-api)

Branch eng/obrien-c33 at 31eafee5 (after the review's round 1), worktree
~/lcars-eng/obrien-c33, 2026-12-08. No page or C change:
`run.sh --changed` picked parse, structure and version only. Nothing run
against `~/.hermes/profiles/`, the live gateway, port 8642, `~/lcars` or the
live journal; Hermes's tree was read only.

## Results

| Command | Result | Time |
|---|---|---|
| `make check` | pass (clean, no warning) | 0.4 s |
| `lcars-ui/test/run.sh --changed` (bare: parse, structure, version) | pass | 7.0 s |
| `python3 lcars-ui/test/code.py` (the answer route among the rest) | pass, 138/138 | 14.7 s |
| `python3 scripts/test_harness_hermes.py` | pass, 101 tests | 7.5 s |
| `python3 scripts/test_no1_hermes.py` | pass (guard, seed, env) | 5.0 s |
| `python3 scripts/test_no1.py` | pass, 93 tests | 5.0 s |
| `python3 scripts/test_no1_inbox.py` | pass, 9 tests | 32.4 s |
| `python3 scripts/test_no1_threads.py` | pass, 18 tests | 0.9 s |
| `python3 scripts/test_seat.py` | pass, 129 tests | 33.8 s |
| `python3 scripts/test_engineer_model.py` | pass | 12.6 s |
| `python3 scripts/test_ctx.py` | pass, 6 tests | 0.3 s |
| `python3 scripts/test_queue.py` | pass, 35 tests | 2.1 s |
| `python3 scripts/test_reap.py` | pass, 57 tests | 31.5 s |
| `python3 scripts/test_teststate.py` | pass, 6 tests | 0.4 s |
| `python3 scripts/test_jobs.py` | pass | 82.6 s |
| `python3 scripts/test_events.py` | pass, 23 tests | 0.2 s |
| `python3 scripts/test_brief.py` | pass, 7 tests | 0.3 s |
| `python3 scripts/test_code.py` | pass, 73 tests | 2.0 s |
| `python3 scripts/test_harness_agy.py` | pass, 28 tests | 0.3 s |
| `python3 scripts/test_growth.py` | pass, 28 tests | 2.8 s |
| `python3 scripts/test_deploy_suite.py` | pass, 20 tests | 6.5 s |
| `python3 scripts/test_hermes_contract.py --static` | all passed | 0.4 s |
| `engineer.py job obrien-c33 --label qa-contract -- python3 scripts/test_hermes_contract.py` (live, scratch home, Hermes 0.22.6) | all passed: lines a-n, no process left, the home deleted (job obrien-c33-20261208-092008) | 77 s |

## The ACs and their checks

| AC | Held by | Gap |
|---|---|---|
| AC-1 the contract | `test_hermes_contract.py` live part, lines (a)-(n), each a named `check` (passed in the job above); `--static` the routes | (d) answers its clarify with strings only: a multi-select's list answer not pinned (BUG-1) |
| AC-2 start, refresh, the API's id | `test_harness_hermes.py` `Start` (11: the TUI session followed, a recorded one kept, the API down, the tab failing, a clear's clash, the cut-over and its second tap), `Session`, `Argv.test_an_api_session_resumed`, `Screen` | - |
| AC-3 one run per say, the key | `Client` (the body, the key, a drop retried under the same key, a conflict), `Say` (nothing typed, a say mid-turn another run, the slip's key, the retitle), `PromptInto` (every site through one door) | a slash command said becomes a run (BUG-2); a conflicted slip's run never kept (BUG-3) |
| AC-4 the mirror, the last words | `Mirror` (12: line for line, compaction copies, a word twice, paging back, another session's answer, Down), `Hook.test_a_turn_begins_and_ends_with_the_last_words`, `test_the_last_words_wait_for_the_final_row` | - |
| AC-5 the ask and the answer | `Ask` (7), `Answer` (5), `PollAsk` (5: the exit codes 0/1/2/3), `lcars-ui/test/code.py` (the route's 400/409/500); `hermes_gateway.py` deleted (T9) | no multi-select answer (BUG-1) |
| AC-6 the model per say, the hooks' model | `Harness.test_model_and_effort_recorded_and_ride_the_next_say`, `Client.test_off_its_list_refused_with_no_request`, `Hook.test_a_fallback_turn_said_once`, contract (f), (l) | its tests carry no `AC-6` tag |
| AC-7 compressions from the hook | `Hook.test_the_gauge_counts_compressions_and_the_age`, contract (e) | its tests carry no `AC-7` tag |
| AC-8 the API unusable | `Client.test_what_is_not_usable_is_down`, `Say.test_the_api_down_is_one_line_and_nothing_typed`, `test_a_note_that_meets_down_stays_in_the_inbox`, `Mirror.test_down_leaves_the_mirror`, `PollAsk.test_a_failure_is_no_ask_and_the_screen_as_today`, `Lost` (resolve-unknown, 404 dropped), `Say.test_a_lost_run_settled_at_the_flusher_s_head_and_in_watch`, contract (i) | a run admitted under a conflicted key is never settled (BUG-3) |
| AC-9 the key | `Key` (recordings and every output), `Client.test_the_twenty_newest_kept_never_the_key`, `test_no1_hermes.py` `test_guard`, `test_env`, contract (j) | - |
| AC-10 nobody else | `Nobody.test_no_request_but_hermes_s` (Claude Code's Number One and an engineer: no connection), `PollAsk.test_claude_code_never_reads_it` | "neither import the API client": engineer.py imports `harness_hermes` (the client's module) unconditionally, as before; design.md's AC-10 row reads it as "every `H.` API call gated", which the test holds. "Hermes not installed" has no case of its own |

## Bugs

- [BUG-1](bugs/BUG-1.md) High: a multi-select clarify's answer is sent as
  a JSON list; Hermes 0.22.6 takes a string (400), so the card always
  fails.
- [BUG-2](bugs/BUG-2.md) Medium: `/compact` (any slash command but
  `/clear`) said to Number One in Hermes is a model turn, not a command.
- [BUG-3](bugs/BUG-3.md) Medium: a slip whose resend conflicts
  (`held_since` changed its body) is ticked with its run never kept: a
  crash's `unknown` on it is never resolved, its question never asked.

Explored and found holding: a double tap on the card (the second GET sees
no control: "already answered", 409; two at once, Hermes refuses the
second, `approval_not_pending`, or answers it `already_resolved`: nothing
settled twice); a 404 run passed over and dropped; an
empty new session (an empty mirror, no `.pos`); the API down for the
poll, the ask, the mirror and the flusher; a second Refresh tap during
the cut-over.

Not checked: anything live (the cut-over is the captain's and Number
One's); whether herdr shows a `--resume`d TUI "working"/"blocked" for an
API run (the review's question b), on which `ask_fields` and the
flusher's hold depend.
