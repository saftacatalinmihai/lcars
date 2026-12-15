# BUG-3: a slip whose key conflicts is ticked but its run never kept: a crash's `unknown` on it is never resolved, its question never asked

**Severity**: Medium (rare: it needs a first try admitted with its answer
lost, then a resend with another body; but then Number One's whole
session queue can stall behind an unresolved `unknown` run, AC-8).
**Layer**: `scripts/harness_hermes.py`, `say()` (the 409
`idempotency_key_conflict` branch returns None and keeps no run);
`engineer.py`'s `held_since` is what changes the body.

## Steps (made-up data, the test's stand-in API)

1. An inbox note for Number One, created under two minutes ago.
2. The flusher's POST `/v1/runs` (key `slip-41`) is admitted by Hermes
   as `run_lost00001`, but both tries' answers are lost (timeouts or a
   cut connection: `api(..., tries=2)` -> `Down`) -> "wait", the slip
   stays in the inbox.
3. A later flush, the note now older than 120 s: its text gains
   `(held since ... UTC, while you were off duty) ` (`held_since`), so the
   body differs under the same key; Hermes answers 409
   `idempotency_key_conflict`; `say()` returns None; the slip is ticked.
4. The gateway is killed mid-run: `run_lost00001` is `unknown`, the
   session's queue paused behind it until `resolve-unknown`.
5. The flusher's head and `watch` call `settle_lost`.

Repro (a scratch test on `test_harness_hermes.py`'s `Say` fixture):

```python
class Bug(T.Say):
    def test(self):
        self.api.drop = 2                       # the first try's answers lost
        inbox = T.Inbox(T.slip())
        self.flush(inbox)                       # {'sent': 0, 'left': 1}
        inbox.rows = [dict(T.slip(), created_at_utc="2026-12-08 08:00:00")]
        self.api.drop = 0
        self.api.play("POST", "/v1/runs", (409, self.RUNS["key_conflict"]))
        self.flush(inbox)                       # {'sent': 1, 'left': 0}
        print(H.kept_runs(T.AID, self.state))   # []
        self.api.play("GET", "/v1/runs/run_lost00001", (200, self.RUNS["unknown"]))
        print(H.settle_lost(T.AID, self.state)) # 0, no resolve-unknown posted
```

## Expected

The run the key names is in `.runs.json`, so `settle_lost` resolves it
after a crash and `asking_run` finds it when it waits on a question; or
the resend's body is the first try's (the key's run said once, C6).

## Actual

```
bodies: ['[deploy finished] 0.1.0 is live', ...] then
        ['(held since 2026-12-08 08:00 UTC, while you were off duty) [deploy finished] 0.1.0 is live']
kept runs: []
settle_lost resolved: 0
resolve-unknown posts: []
```

The run Hermes admitted is unknown to the client: after a crash nothing
resolves it and every later say queues behind it (Hermes's `_claim_next`
raises `unknown_execution` while any admission is `unknown`); if it
waits on a clarify or an approval, the poll has no `ask`.

## Evidence

- Hermes 0.22.6 (read only), `gateway/platforms/api_server_runs.py`
  `_replay_or_conflict`: the 409 carries no `run_id`; the fingerprint is
  the whole body (`_run_idempotency_identity`).
- `gateway/session_authority.py` `_claim_next`: `if any(row['status'] ==
  'unknown' ...): raise RuntimeStoreError('unknown_execution')`.
- `Say.test_a_slip_whose_key_conflicts_does_not_jam_the_flusher` checks
  that the flusher goes on, not that the conflicted run is kept or settled.
- The same holds when the pick (model, effort) or the session changes
  between the two tries.

## Suggested fix (for the developer)

Make the slip's body stable across tries (the held-since prefix computed
from the slip alone, or left off a resend), so a resend is a replay
(`replayed: true`, its `run_id` kept); and/or keep the key on a conflict
and let `settle_lost` find a run by it (Hermes's run list by key, if the
API has one). A `Say` test of the crash after a conflicted slip.

## Status: fixed (c379acda)

Root cause: a resend under the same key was built again from the slip at
the time of the resend, so the body could change (held since, the pick).
Hermes then answered 409 instead of a replay, and the 409 names no run
(`_replay_or_conflict`). Now, when a try's answer is lost (Down), `H.say`
keeps that try's body beside the mirror (`.unanswered.json`, 24 h, the 20
newest). The key's next try sends that body whatever it is given. Hermes
replays the run it admitted, and the run is kept, so `settle_lost` and the
ask see it. A key that gets an answer is let go. Check:
`Say.test_a_lost_answer_s_resend_is_the_first_body`. In that test the
held-since prefix and the model both change between the tries, the run is
kept, and `settle_lost` resolves it after a crash.
