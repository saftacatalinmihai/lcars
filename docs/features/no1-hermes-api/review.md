# Review: Number One through Hermes's API server (no1-hermes-api) (round 1)

**Verdict: CHANGES REQUIRED**

Reviewed `git diff main...HEAD` on eng/obrien-c33 (ddf02a9a..39501e37) against
spec.md, design.md, kill.md, ADR 0008, CLAUDE.md, AGENTS.md. Run here:
`test_harness_hermes.py` (92 OK), `test_no1_hermes.py`, `test_hermes_contract.py
--static` (all passed), `test_no1`, `test_no1_threads`, `test_no1_inbox`,
`test_seat`, `test_teststate`, `test_harness_agy`, `test_ctx`, `test_events` (OK).
Hermes 0.22.6's source was read (read only) for the idempotency store, the
messages route and `resolve_resume_session_id`.

| # | Severity | file:line | the failing scenario or measured break | suggested fix (code) |
|---|---|---|---|---|
| 1 | Blocker | scripts/engineer.py:453 (`launched_bare`), with `cmd_reap` :2831 and :2890 | The cut-over cannot get past its step 2. Once the deploy lands, Number One is still in the old code's TUI, started `chat --tui --continue <title>`. `launched_bare` now says a Hermes argv without `--resume` is bare. `cmd_reap` runs every 5 minutes (lcars-eng-reap.timer). It closes the tab of a bare, idle Number One, then `no1_wake()` starts it. `hermes_start` finds no `hermes_api` and calls `H.new_session`, which raises `Down`: the listener only comes up at step 3. So the start fails with exit 3, and Number One is off and is never woken. After the deploy Number One is idle, because no say reaches it (by design), so it will be reaped within 5 minutes. Step 3 (`seed --live` and the gateway restart) is Number One's own step, and nobody is left to run it. The captain's Refresh then answers "not on duty". tasks.md T6 saw that `--continue` reads as bare, but only for `cmd_refresh`. | Count the old code's own start as not bare: it named the profile.<br>`return not ({"--resume", "--continue"} & set(argv)) or H.PROFILE not in argv`<br>Add a test: a `--continue` argv with the profile is not bare, so reap leaves the tab. |
| 2 | High | scripts/harness_hermes.py:533, with engineer.py:4373 | Hermes fingerprints the whole body under an `Idempotency-Key` (`_run_idempotency_identity`: input, session_id, model, model_options). If the key comes back with a different body, Hermes answers 409 `idempotency_key_conflict`. `say` turns every 409 into `Down("not the API's session")`. The failing case: a slip's first try is admitted but the client sees a failure (both 10 s tries time out, or the 202 is lost). The next flush resends `slip-<id>` with another body: `held_since` adds "(held since ...)" after 120 s, or the captain changed the model or effort in between. The answer is 409, so `no1_deliver` returns "wait", the flusher breaks on `rows[0]`, and every later note is held behind that slip for Hermes's 24 h retention. The error says "refresh Number One", but a refresh does not help: the new session_id is yet another body, so the slip still conflicts. | The key's run already exists, so treat the conflict as delivered (C6: one run per slip).<br>`if s == 409 and ((o or {}).get("error") or {}).get("code") == "idempotency_key_conflict":`<br>`    return None  # this key was said already: one run`<br>`if s == 409: raise Down("not the API's session")`<br>Add a Client test that plays the 409 conflict. |
| 3 | High | scripts/engineer.py:2069 (`cmd_retitle_wait`) | `brief_no1` (and so SOUL.md) tells Number One to run `engineer.py retitle number-one "..."` at each new task. `retitle-wait` now sends `/rename Number One · <task>` through `prompt_into` as a `/v1/runs` say. Hermes's runs route has no slash-command dispatch, so this is a model turn: one wasted turn per new task, with its last words delivered to the room by turn-ended. Before this change it was typed into the TUI as a command. | Keep the rename out of the API: the session's title is the API's (`new_session`).<br>`if harness_of(st) == "hermes":`<br>`    st.pop("retitle", None); save(name, st); return`<br>(placed before the `prompt_into` call), plus a test that nothing is posted. |
| 4 | Medium | scripts/harness_hermes.py:549 (`asking_run`, `ASK_LOOK` 5) | Only the 5 newest kept runs are read. Each inbox note is its own run, and the flusher keeps sending while herdr shows Number One "working" (it holds back only on "blocked"). If 6 or more crew notes queue up behind a run that waits on a clarify or an approval, the asking run falls out of the window. The poll then has no `ask`, and the captain cannot answer from the console until the queue drains, which it cannot do because the turn is waiting. | Pass over queued runs without a cap, and stop at the first run that is not queued:<br>`for r in reversed(kept_runs(sid, state)):`<br>`    ...`<br>`    if o.get("status") != "queued": break  # the running one, asking or not` |
| 5 | Medium | scripts/harness_hermes.py:392 (`sync`) | `GET /api/sessions/{id}/messages` resolves the id to its compression tip (`resolve_resume_session_id`) and returns the ancestors with it (`include_ancestors=True`). A TUI-made session in `past` that a compaction rotated (the `compaction: true` entries the old hook wrote) is synced on the next poll of that past conversation. That sync appends the tip's rows, ids above the parent's `.pos`, into the parent's mirror. The page then shows those rows twice: once in the parent and once in the tip's own mirror. AC-4 says each row once. | Take nothing from a session the answer is not:<br>`if o.get("session_id") not in (None, sid):`<br>`    return path if os.path.isfile(path) else None` |
| 6 | Medium | scripts/engineer.py:5066 and :5116 (`hermes_cut_over`) | The cut-over path skips `refresh_pending`, which the ordinary path checks (:5082). It is also taken whenever `api_session(st)` is None, and that includes a clear in progress: `hermes_clear` records a uuid placeholder. A second Refresh tap during the first refresh-go's clear therefore notes a new refresh and spawns a second refresh-go. That one waits for idle and clears again: a second new session, with the first fresh one pushed into `past`. | Hold it as the ordinary path does:<br>`with refresh_lock(NO1) as st:`<br>`    if refresh_pending(st) or st.get("refresh_go"):`<br>`        return out({"ok": True, "pending": True, "note": "a refresh is already under way"})` |
| 7 | Nit | scripts/harness_hermes.py:392, :343 | The read is the latest 500 active rows. If more than 500 rows arrive between two syncs (one long turn with no poll; the hook syncs only at the turn's end), the rows between `.pos` and the page's oldest row are never mirrored. On top of that, `compacted` turns true because the row at `.pos` is not on the page, so a repeated row (a second "yes") is skipped. The old state.db sync paged forward. | Page back with `offset` while the page is full and holds no row at or below `last`:<br>`off = 0`<br>`while True: ... data += page; if len(page) < 500 or min(ids) <= last: break; off += 500` |
| 8 | Nit | scripts/harness_hermes.py:450 | `LCARS_HERMES_API` (the tests' seam) sends the bearer to any URL it names. The brief's rule is loopback only. | `if urllib.parse.urlsplit(base).hostname not in ("127.0.0.1", "localhost", "::1"): raise Down("the API is loopback only")` |
| 9 | Nit | scripts/no1_hermes_seed.py:493 | `write()` returns before the `fchmod` when the text is unchanged. An existing profile `.env` that already holds the same lines at 0644 keeps its mode, although the docstring says "0600". | `if old == text: (mode and not dry and os.chmod(path, mode)); return`, written out as a plain `if`. |

- **Questions** (not findings): (a) The turn-ended hook's `last_words(wait=5.0)`
  calls back into the same gateway's API from inside `on_session_end`. The
  finalizer persists before it invokes the hook, and the agent runs off the
  aiohttp loop, so this looks safe. Did any live line run engineer.py's real
  hook against the API, or only the recorder? (b) When an API run waits on a
  clarify, does the TUI attached by `--resume` make herdr show "blocked"?
  `no1_deliver`'s hold and `ask_fields` both depend on it.
- **Reuse and duplication**: no copy of a header or of another view. These
  were moved, not rewritten: `question_of`, `approval_of`, `answer_ok`,
  `CHOICES`, `REC`, `ID_RE`. `prompt_into` is the single door, and test
  `PromptInto.test_every_site_goes_through_it` enforces it.
  `env_file_value(key, path)` is extended rather than copied. `H.api` sits
  beside `journal_api.api`: one is the journal's login, the other a bearer,
  so it is not a shallow copy. Duplication is 1.84%, down from a 1.85% base.
- **The rules** (AGENTS.md, code-rules.md, ui-rules.md): no C and no page
  change, so the C and UI rules do not apply. `lcars-ui/test/hermes_asks.json`
  changes its `_doc` only. Nothing in `lcars*.h`, the pages, `crew.py`,
  `routines.py`, `seat.py`, the engineer routes or the deploy scripts calls
  Hermes. Claude Code's Number One and the engineers keep herdr's path
  (`prompt_into`'s else branch), and `Nobody` checks that no request goes
  out. The changelog fragment is in shape (patch).
- **Security and privacy**: the key is read in-process from the profile's
  `.env`. It is in no argv, log, `Down` text or recording, and test `Key`
  greps the recordings and every output. `ProxyHandler({})` keeps the bearer
  off any proxy (finding 8 is the env seam). The seed writes the `.env` at
  0600 before any byte is written, logs only "kept/new", and line (j) checks
  that the key is absent from the terminal tool's environment. The new
  `HERMES_DENIES` needles are a speed bump, as the design says. They do not
  over-block: a bare 8642 or `grep os.environ` passes. They do under-block
  `cd ~/.hermes/profiles/no1 && cat .env`, which the design accepts: the
  control is the environment. Nothing of the owner's is in the diff:
  testdata is made up, and the placeholder key is the only key.
- **Tests** (every AC checked?): AC-1 by `test_hermes_contract.py`, whose
  live part was not run here (it is a job). AC-2 to AC-10 have stand-in API
  checks in `test_harness_hermes.py` (Start, Say, Mirror, Ask/Answer/PollAsk,
  Hook, Lost, Key, Nobody) and `test_no1_hermes.py`. Missing: the
  idempotency conflict (2), retitle under Hermes (3), reap across the
  cut-over (1), more than `ASK_LOOK` queued says (4) and a rotated past
  session (5). No test reads `lcars.db`.
- **Growth** (`growth.py check no1-hermes-api`): net **-140** (121520 ->
  121380), -14 per AC, duplication 1.84%, no fails, warn mode. That is above
  design's -150 mark, and tasks.md T9 says why (the additions, `asking_run`
  among them, came in over the forecast). Accepted.

## Fixes (round 1)

Each with a failing check first; then py_compile, `test_harness_hermes.py`
(101 OK), `test_no1_hermes`, `test_no1`, `test_no1_inbox`, `test_seat`,
`test_no1_threads`, `test_engineer_model`, `test_ctx`, `test_queue`,
`test_reap`, `test_teststate`, `test_hermes_contract.py --static`: all pass.
Growth: net -110 (was -140), -11 per AC, duplication 1.84%, no fails.

| # | Fix | Commit | Check |
|---|---|---|---|
| 1 | `launched_bare`: a Hermes argv is bare unless it has `--resume` or `--continue` and names the profile; the old code's `chat --tui --continue <title>` survives the reap | 0dfc4f7f (engineer.py) | `Screen.test_a_bare_relaunch_is_seen` (the old start not bare; `--continue` without the profile, and no resume, bare), `Screen.test_the_reap_leaves_the_old_code_s_tab` |
| 2 | `H.say`: a 409 `idempotency_key_conflict` is the run said already (None, nothing kept), any other 409 still Down; the slip's body was left as it is (`held_since` and the pick are what change, and the 409 handling makes a changed body harmless) | 1118b556 | `Client.test_a_key_said_again_with_another_body_is_said`, `Say.test_a_slip_whose_key_conflicts_does_not_jam_the_flusher` (two notes, both sent); fixture `api-runs.json`'s `key_conflict`, in the words of Hermes's `_replay_or_conflict` |
| 3 | `cmd_retitle_wait`: for Number One in Hermes, the wish dropped and nothing said (the session keeps the API's title; the task stays the console's label). The API's title PATCH was not added: no caller needs the session's title to follow the task | 0dfc4f7f (engineer.py) | `Say.test_a_retitle_says_nothing` |
| 4 | `asking_run`: every kept run read newest first (the record, RUNS_KEPT 20, is the bound; `ASK_LOOK` gone): queued, ended and gone runs passed over, a running one with no control ends the look | 1118b556 | `Ask.test_many_queued_behind_the_one_that_asks` (15 queued: found; 23: bounded at 20 GETs), `Ask.test_the_running_one_ends_the_look` |
| 5 | `sync` (through `rows_since`): an answer whose `session_id` is another's (a rotated session's tip) takes nothing, the mirror kept as it was | 1118b556 | `Mirror.test_an_answer_for_another_session_takes_nothing` |
| 6 | `hermes_cut_over`: `refresh_pending` or `refresh_go` (the clear's uuid placeholder) answers "a refresh is already under way" | 0dfc4f7f (engineer.py) | `Start.test_a_second_tap_on_the_cut_over_clears_once` (one refresh-go across three taps) |
| 7 | `rows_since`: paged back by `offset` while a page is full and holds no row at or below the last id taken, at most `PAGES` (10) pages; a new mirror takes the newest page alone, as before | 1118b556 | `Mirror.test_a_long_gap_paged_back` (1100 rows since: three pages, every row; a gap past 10 pages stops there) |
| 8 | `api`: `LCARS_HERMES_API` refused (Down, no request) unless its host is 127.0.0.1, localhost or ::1 | 1118b556 | `Client.test_the_api_is_loopback_only` |
| 9 | seed's `write()`: an unchanged file given a mode is chmodded to it (not on a dry run) | a17ebe2f | `test_no1_hermes.py` test_env: a 0644 .env re-seeded is 0600 |

## Round 2

**Verdict: APPROVE** (0 Blocker, 0 High, 4 Medium, 0 Nit)

Reviewed commits 1118b556, a17ebe2f and 0dfc4f7f, then `git diff main...HEAD
-- scripts/` again. Run here: `test_harness_hermes.py` (101 OK), `test_no1.py`
(OK), `test_no1_hermes.py` (all passed), `test_seat.py` (129 OK). Hermes
0.22.6's source was read only: `api_server_runs.py` (`_handle_runs`,
`_replay_or_conflict`, `_admit_run_to_authority`) and `api_server.py`
(`_handle_session_messages`).

**The round-1 fixes.** Each one is correct and has a check.
- 1, `launched_bare`: correct. `not {..} & set(argv)` parses as
  `not (..&..)`. The old start is `-p no1 ... --continue`, so it reads as not
  bare. A `--continue` with no profile still reads as bare. The reap test
  covers it.
- 2, the 409 on an Idempotency-Key: sound. Hermes forgets a key whose
  admission was refused (`_forget_run` and `store.forget`). So a conflict
  means a run was admitted under that key, and treating it as said keeps one
  run per slip. Nothing is kept for it, and `hermes_say` ignores the None.
- 3, retitle: no request goes out. See finding R2-1 for the state it saves.
- 4, `asking_run`: no longer capped at 5. See R2-3 for the cost when nothing
  is running.
- 5, `rows_since`: Hermes answers `session_id: resolved_id`, so the check is
  right. Number One's own session compacts in place, keeping its id (the
  compacted fixture), so the live mirror is not frozen.
- 6, the cut-over held: correct for the case found. See R2-2 for a stale flag.
- 7, paging back: Hermes takes `offset` together with `order=latest`, and
  the stop rule is right. See R2-4 for overlapping pages.
- 8, loopback only, and 9, chmod: correct, and both are tested.

| # | Severity | file:line | the failing scenario | suggested fix (code) |
|---|---|---|---|---|
| R2-1 | Medium | scripts/engineer.py:2069-2074 (`cmd_retitle_wait`) | The Hermes branch saves the `st` it loaded at the top of the loop, before `agent_info`, a herdr call of up to 15 s. Hooks and the flusher write Number One's state in that window: a `refresh` noted, a session or model recorded, `compressions`. The save silently drops that write. The Claude branch below re-loads before its `pop`. | `st = load(name) or {}`<br>`if st.get("retitle") == token:`<br>`    st.pop("retitle", None); save(name, st)`<br>`return`<br>written out on its own lines. Better still, drop the wish in `cmd_retitle` and spawn no waiter for Number One in Hermes, since nothing is said. |
| R2-2 | Medium | scripts/engineer.py:5134 (`hermes_cut_over`) | `st.get("refresh_go")` has no time limit. It is set at :5316 and cleared only by `refresh_go_done`. If refresh-go is killed between the two (a reboot, an OOM kill, the box going down mid-clear), the flag stays. If `hermes_clear`'s uuid placeholder is also left in `session`, then `api_session` is None and every Refresh takes this path. Each one answers "a refresh is already under way", and no path clears the flag, so Number One cannot be refreshed back onto an API session. | Bound it as `refresh_holding` does:<br>`if refresh_pending(st) or time.time() - st.get("refresh_go", 0) < REFRESH_HOLD_SECONDS:` |
| R2-3 | Medium | scripts/harness_hermes.py:592 (`asking_run`), with engineer.py:10478 | A session's runs go first in, first out. Once the newest kept run is ended, every older run has ended too. Yet the loop breaks only on `running`. A poll while herdr shows "working" or "blocked" with no run under way therefore GETs all 20 kept runs. That happens with a line typed into the TUI, or with the turn's tail after the last run has completed. It is 20 loopback requests per poll, every poll, against the 5 before. `ask_fields`' docstring still says "one GET of the asking run". | `if o.get("status") == "running" or o.get("status") in DONE:`<br>`    break  # FIFO: nothing older is open`<br>Fix the docstring as well. |
| R2-4 | Medium | scripts/harness_hermes.py:399, with :342 (`new_rows`) | The pages are read by offset from the newest row. A turn that writes rows between page 1 and page 2 shifts the window, so page 2 starts with rows page 1 already held. This is the paged case itself: more than 500 rows since the last sync, read by the turn-ended hook while the next queued run is already writing. `new_rows` sorts but does not drop repeats, so those rows go into the mirror twice. That breaks AC-4's "each row once". | Drop repeats in `new_rows`:<br>`rows = sorted({r["id"]: r for r in rows if isinstance(r, dict) and type(r.get("id")) is int}.values(), key=lambda r: r["id"])` |

- **The final pass over the scripts diff**: no new Blocker or High. Key and
  bearer handling is unchanged since round 1. The flusher's "wait" now
  covers only a real Down. `hermes_start` and `seat_reopen` catch their
  failures, so refresh-go does not crash on a clear that fails (R2-2 needs
  the process killed).

## Fixes (round 2)

QA's three bugs and the round's four findings, each with a failing check
first (run red before its fix); then py_compile, `test_harness_hermes.py`
(106 OK), `test_no1_hermes`, `test_no1`, `test_no1_inbox`, `test_seat`,
`test_no1_threads`, `test_engineer_model`, `test_ctx`, `test_queue`,
`test_reap`, `test_teststate`, `test_hermes_contract.py --static`,
`lcars-ui/test/code.py` (138/138): all pass. `test_hermes_contract.py` in
full (a job, fix-contract): all passed, its new multi-select line included.
Growth: net -72 (was -110), -7.2 per AC, duplication 1.84%, no fails.

| # | Fix | Commit | Check |
|---|---|---|---|
| BUG-1 | `H.answer`: a multi-select's list sent as the JSON array text Hermes's own TUI sends (`JSON.stringify(picked)`; `clarify_tool._clean_answer` reads it back as the list), by `H.clarify_text`. Not the bug's comma join: `_coerce_multi_select_text` is the messaging platforms' typed reply, and `_clean_answer` reads a comma string as one label | 4bd4e057 | `Answer.test_a_multi_select_is_the_json_array_hermes_s_tui_sends`; contract: static, the route's str-only answer and `_clean_answer`'s `json.loads`; live (d), a multi-select answered with `H.clarify_text` is the tool's list of both picks |
| BUG-2 | `prompt_into`: for Number One in Hermes a text starting `/` is typed into the tab by herdr (the TUI on the same session runs it), never a run; herdr's refusal (the tab down) is one line, nothing sent | 79d9db98 (engineer.py) | `Say.test_a_slash_command_is_typed_into_the_tab` |
| BUG-3 | `H.say`: a try whose answer is lost (Down) keeps its body (`.unanswered.json` beside the mirror, 24 h, the 20 newest) and the key's next try sends that body, so Hermes replays the admitted run and it is kept; a key answered is let go. The 409 names no run (`_replay_or_conflict`), so the conflict branch stays as round 1 left it | c379acda | `Say.test_a_lost_answer_s_resend_is_the_first_body` (held since and the model changed between the tries; the run kept, settled after a crash) |
| R2-1 | `cmd_retitle` spawns no waiter for Number One in Hermes (the task set, no wish); a waiter from before a switch pops the wish from the state re-loaded | f270ce68 (engineer.py) | `Say.test_a_retitle_says_nothing` (no spawn; a write made during `agent_info` kept) |
| R2-2 | `hermes_cut_over`: `refresh_go` holds only `REFRESH_HOLD_SECONDS`, as `refresh_holding` | f270ce68 (engineer.py) | `Start.test_a_second_tap_on_the_cut_over_clears_once` (a stale flag: a tap clears again) |
| R2-3 | `asking_run`: an ended run ends the look too (FIFO); `ask_fields`' docstring says how far it reads | b4473a79, 5d3e65c8 (engineer.py) | `Ask.test_an_ended_one_ends_the_look` (one GET); `Ask.test_an_older_run_waiting_a_newer_queued` no longer has an ended run newer than the asking one, which FIFO rules out |
| R2-4 | `new_rows`: rows by id, each once | b4473a79 | `Mirror.test_a_row_on_two_pages_mirrored_once` |
