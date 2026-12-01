# Tasks: Number One's questions, answered in the chat

The fixtures are written (design.md, the kill criterion), made up:
`scripts/testdata/hermes/resume-clarify.json`, `resume-approval.json`,
`replies.json`, and `lcars-ui/test/hermes_asks.json`. No check reaches a
live pane, Number One's gateway or the `no1` profile: the gateway is a
stand-in client (`attach` patched), engineer.py's runner a stand-in, the
page a fake poll.

- [x] T1 (refactor-before; AC-1, AC-3) **H2: engineer.py** files:
  scripts/engineer.py, scripts/harness_hermes.py | `hermes_gateway(op,
  sid, stdin=None)` out of `hermes_commit_model` (the argv, `HERMES_HOME`,
  the timeout, the last line's JSON, exit 2 as `bad`), no behaviour
  changed; `gateway_argv`'s ops `model`, `show`, `answer` | check:
  `python3 scripts/test_harness_hermes.py` (the model's checks unchanged,
  and `gateway_argv("answer", SID)` built, `("rm", SID)` None) | done
  when: green, `make check` clean. Commit "engineer.py: the gateway
  runner shared (no1-questions-in-chat)".
- [x] T2 (AC-1) files: scripts/hermes_gateway.py, scripts/test_harness_hermes.py |
  `ask_of(snap)` (the clarify batch from `open_requests`, `(Recommended)`
  taken off as `rec`, `done` from `params.answers`; else the approval
  from `prompts`, its choices `once, session, deny` of those offered;
  else None, and None for any shape it does not know); `show` says `ask`
  | check: test_harness_hermes.py on the fixtures: `ask_of(resume-*.json)`
  equals `hermes_asks.json`'s asks; a lock's `answers` marks `done`; a
  missing `qid`, a non-list `questions`, an approval with no
  `execution_generation`, an unknown method: None | done when: green.
- [x] T3 (AC-1) **H2: engineer.py** files: scripts/engineer.py,
  scripts/test_harness_hermes.py | the poll's blocked branch, for Number
  One with `harness_of(st) == "hermes"`, adds `ask` from
  `hermes_gateway("show", sid)`, kept 15 s in `STATE/no1-ask.json` (the
  session's id with it), the file taken away by a poll that is not
  blocked; any failure: no `ask` | check: test_harness_hermes.py with
  the runner and herdr stood in: blocked + the clarify fixture → `ask`;
  the gateway down, `ok: false`, junk → no `ask`, `screen` as today; an
  engineer in Claude Code and Number One in Claude Code never run it; a
  second poll within 15 s runs it once | done when: green. Commit
  "engineer.py: the poll's ask (no1-questions-in-chat)".
- [x] T4 (AC-3) files: scripts/hermes_gateway.py,
  scripts/test_harness_hermes.py | `answer SID`, its JSON on stdin,
  checked before `attach` (exit 2: a kind not clarify or approval, an id
  of the wrong shape, an approval's choice not once, session or deny -
  "always" refused by name); then one connection: `session.resume`, then
  `clarify.lock {request_id, question_id, answer}` (no `session_id`) or
  `approval.respond {session_id, execution_generation, prompt_id,
  choice}`; `expired`, `already_resolved` and `stale_generation` as
  `{ok: false, error: "already answered"}` | check: a stand-in client
  recording every call, against `replies.json`: exactly `sent`'s request
  per answer after one resume; each refusal with nothing called (attach
  never entered); the stale replies said, not resent | done when: green.
- [x] T5 (AC-3) **H2: engineer.py** files: scripts/engineer.py,
  scripts/test_harness_hermes.py | `cmd_answer(name)`: Number One in
  Hermes only (else exit 2), the body from stdin to
  `hermes_gateway("answer", sid, stdin=...)`, `bad` → exit 2, "already
  answered" → exit 3, else exit 1 with the error; the ask's keep taken
  away; `"answer": (cmd_answer, True, 0)` in `VERBS` | check:
  test_harness_hermes.py, the runner stood in: the stdin handed whole, the
  exit codes, the keep gone, an engineer refused with the runner never
  called | done when: green. Commit "engineer.py: the answer verb
  (no1-questions-in-chat)".
- [x] T6 (AC-3) **H2: lcars_engineer.h** files: lcars_engineer.h,
  lcars-ui/test/code.py | the `thread` branch a table of two (`thread` →
  `thread-req`, `answer` → `answer`): the body on stdin, capped at
  `ENGINEER_MAX_INPUT` (413), never argv; the header comment's route
  list | check: `make check`; `python3 lcars-ui/test/code.py` (~40s,
  light) with engineer.py stood in: `POST /engineer/number-one/answer`
  runs `answer number-one` with the body as its stdin, one byte over the
  cap a 413 with the script never started, the script's exit 3 a 409,
  the limited logins 403 | done when: green, `make check` clean,
  clang-format run. Its own commit.
- [x] T7 (AC-5) files: lcars-ui/index.html ("an engineer's model"),
  lcars-ui/test/tests.js, lcars-ui/test/gen.py | `engUnbox` (a `║ │ ┃`
  off each line's ends, a `╔ ╚ ╭ ╰ ┌ └` rule line dropped) before the
  chips; `[❯▸]` as the selection mark; no "Always allow" chip; an empty
  screen's "waiting on an answer on their screen" with the four keys.
  gen.py writes `var HERMES_ASKS = <hermes_asks.json>;` | check: tests.js
  on `HERMES_ASKS.screens.approval`: chips 1, 2, 4 (no "Always allow"),
  no `║` or `╔` in the card; on the clarify screen: chips 1-3; the
  existing "a chip per numbered answer" and "answered: the card folds at
  once" unchanged | done when: `run.sh --changed` green (as a job).
- [x] T8 (AC-2) files: lcars-ui/index.html ("an engineer's model"),
  lcars-ui/test/tests.js | `engCard`'s redraw keyed on the ask and the
  local answers; `ENG_APPROVE`; `engAskNow(e)` (the first question
  neither `done` nor sending nor sent, "2 of 3"; the approval as one
  question of three); `engAskHtml(e)`: the text whole (an approval's
  command in `<pre><code>`), each choice a `.oqc` button with `data-k`
  (1..n) and `data-l` (its words), the first `.rec` with `.oqrec` when
  `rec`, a multi-select's `aria-pressed`, every clarify question an
  `.oqa` field (Other, or the open answer) and `data-k="send"` labelled
  Send or (multi) Done, the approval exactly three buttons, none `.rec`
  or `.on` | check: tests.js on `HERMES_ASKS.asks`: "1 of 3", two choices
  plus the field, the first marked recommended; no box character or
  key-hint line in the card; the approval's command whole, three
  buttons, no "always" | done when: `run.sh --changed` green (as a job).
- [x] T9 (AC-3, AC-4) files: lcars-ui/index.html ("an engineer's model";
  **H2: "the commands"** for one `VCMDS` order), lcars-ui/test/tests.js |
  `engAnswer` finds the button by `data-k` or by its label, and with an
  `ask` hands it to `engAskPress` (a multi toggle redraws; Send/Done
  reads the field and the picks; Retry resends what was kept);
  `engAskSend`: the same frame "Answered: <words>" live and the next
  question, the POST through `engApi` (never the outbox), on failure the
  line "not sent: <why>", the question back with its pick or text and
  Retry in `.oqacts`/`.oqst.bad`; `{ say: "send the answer", alias:
  ["done with the answer"], fn: () => engAnswer("send") }` and the help
  of "answer {*}" naming a choice's words | check: tests.js through
  `vMatch` and taps: each tap's POST body equals `replies.json`'s
  `sent` (qid and answer; the approval's choice `deny`); the fold before
  the POST settles; "answer 2", "answer a new branch", "send the
  answer"; "answer always allow" a toast naming the three and no POST; a
  failed POST's line, the kept pick, Retry posting once more; no `POST
  /entries`; the fallback's "answer up" unchanged | done when: `run.sh
  --changed` green (as a job).
- [x] T10 (AC-2) files: lcars-ui/test/code_fake.py,
  lcars-ui/test/targets.py, lcars-ui/test/keyboard.py,
  lcars-ui/test/axe.py | a second fake engineer whose poll is blocked
  with `hermes_asks.json`'s clarify ask, and one with the approval;
  a view line each ("a question by data", "an approval by data") at
  393x852 (touch) and 1280x800 | check: targets.py (every choice 44px
  each way), keyboard.py (the field 16px), axe.py (nothing new), each
  with the page no wider than the screen and the message box on screen
  | done when: the screens stage green as a job (`engineer.py job` --
  `run.sh`, SCREENS on).
- [x] T11 (docs) files: docs/design/hermes-harness.md (a section "Questions
  as data, 11-28": the channel, the wire as proved, the fallback),
  docs/design/chat.md (the question card's rows), site/manual/pages/
  08-chat.md (a sentence: Number One's questions as buttons, "answer
  <words>", "send the answer") and `python3 site/manual/build.py`,
  CLAUDE.md (test_harness_hermes.py's line names the ask and the answer),
  TODO.md, `changelog.d/obrien-c33-no1-questions.md` (**minor**) | check:
  `site/manual/test/manual.py`, `lcars-ui/test/version.py` (in run.sh) |
  done when: the full `run.sh` green as a job (`engineer.py job` --
  `lcars-ui/test/run.sh`, perf included: the card is in no measured
  scenario, `--changed` says which), and `engineer.py live-suite`.

Before the report: screenshots before and after of Number One's chat with
the card up at 393x852 and 1280x800 (shots.py or Playwright against the
fake), reviewed by a fresh-context reviewer against ui-rules.md; "not
checked on an iPhone" said (the card sits over the keyboard's box).
