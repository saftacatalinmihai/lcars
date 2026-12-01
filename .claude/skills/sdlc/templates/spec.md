# Spec: <title>

## Acceptance criteria (EARS, 3-10)

- AC-1: WHEN <trigger> THE SYSTEM SHALL <behaviour>
- AC-2: IF <unwanted condition> THEN THE SYSTEM SHALL <response>

Each is checked by a line in lcars-ui/test/tests.js or a functional test
on a scratch server, its message carrying `AC-n`.

## States

Empty / loading / error / offline / done; the phone and the desk; the
spoken order.

## Out of scope
