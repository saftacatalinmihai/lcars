# BUG-1: a multi-select clarify answered from the console always fails (Hermes takes a string, the client sends a list)

**Severity**: High (AC-5: the console's card cannot answer a multi-select
question at all; Retry fails the same way, and the run waits on the
question until it is answered at the tab).
**Layer**: `scripts/harness_hermes.py`, `answer()` (the body of
`POST /v1/runs/{run_id}/clarify`); `answer_ok()` lets the list through.

## Steps (made-up data, the test's stand-in API)

1. Number One in Hermes; a kept run waits on a clarify control with
   `multi_select: true`, question "Which checks should run?", choices
   `["make check (Recommended)", "the behaviour suite", "perf"]`.
2. The poll's `ask` carries it (`multi: true`); the page's card
   (`engAskCommit`, index.html ~62780) sends
   `{"kind": "clarify", "id": "<run>", "qid": "<prompt_id>", "answer": ["make check", "perf"]}`
   - a multi-select's answer is a list.
3. `engineer.py answer number-one` with that body -> `H.answer`.

Repro (a scratch test on `test_harness_hermes.py`'s fixtures):

```python
class Bug(T.Runs):
    def test(self):
        self.keep(T.RUN)
        rec = T.api_fixture("run-clarify")
        c = dict(rec["pending_controls"][0], question="Which checks should run?",
                 choices=["make check (Recommended)", "the behaviour suite", "perf"], multi_select=True)
        self.api.play("GET", f"/v1/runs/{T.RUN}", (200, dict(rec, pending_controls=[c])))
        self.api.play("POST", f"/v1/runs/{T.RUN}/clarify",
                      (400, {"error": {"message": "invalid_params", "code": "invalid_params"}}))
        H.answer(T.AID, self.state, json.dumps({"kind": "clarify", "id": T.RUN, "qid": c["prompt_id"],
                                                 "answer": ["make check", "perf"]}))
```

## Expected

One POST whose `answer` is the string Hermes parses for a multi-select
(comma-separated labels, `tools/clarify_gateway.py`'s
`_coerce_multi_select_text`: `"make check, perf"`), the run's control
settled, exit 0.

## Actual

```
posted: [{'request_id': 'e3840a1b2c3d4e5f', 'execution_generation': 3, 'answer': ['make check', 'perf']}]
raised: Down POST /v1/runs/{run_id}/clarify answered 400
```

so `cmd_answer` exits 1, the route answers 500, and the card shows "not
sent" with Retry, which fails the same way every time.

## Evidence

- Hermes 0.22.6 (read only), `gateway/session_pending_controls.py`
  `respond()`: a clarify's response must be `{'answer': str}`
  (`not isinstance(response['answer'], str)` -> `RuntimeStoreError('invalid_params')`),
  mapped to HTTP 400 by `api_server_authority_runs.py`'s
  `_STORE_ERROR_STATUS`.
- `tools/clarify_gateway.py` `_coerce_multi_select_text`: a multi-select
  reply is text, "1,3" or "staging, prod", turned into a JSON array of
  labels Hermes-side.
- The deleted `hermes_gateway.py` sent the list to the gateway's private
  `clarify.lock`, which took it; the new route does not.
- No check covers it: `Answer` tests a single-select string only, and the
  contract's line (d) answers its three questions with strings.

## Suggested fix (for the developer)

In `H.answer`, a list answer joined as Hermes reads it
(`", ".join(b["answer"])`), and a test in `Answer` with a multi-select
control and a list body; the contract's (d) could answer one multi-select
question with a comma list to pin Hermes's side.

## Status: fixed (4bd4e057)

Root cause: `H.answer` passed the page's list straight into the POST, and
Hermes's clarify route takes a string only. The fix encodes the list the
way Hermes's own TUI does (`JSON.stringify(picked)`), in
`H.clarify_text`. `clarify_tool._clean_answer` reads that text back as
the list. The suggested comma join would have been wrong: `_clean_answer`
reads a non-JSON string as a single label, and `_coerce_multi_select_text`
runs only for a reply typed on a messaging platform. Checks:
`Answer.test_a_multi_select_is_the_json_array_hermes_s_tui_sends`. The
contract has two new lines: a static one for the route's str-only answer
and `_clean_answer`'s `json.loads`, and a live (d) one, where a
multi-select answered this way gives the tool a list of both picks (the
full run passed as a job).
