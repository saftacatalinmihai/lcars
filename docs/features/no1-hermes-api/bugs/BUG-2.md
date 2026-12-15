# BUG-2: a slash command said to Number One in Hermes becomes a model turn

**Severity**: Medium (a regression: the console's `/compact` to Number
One no longer compacts; it costs a turn and its words go to the room).
**Layer**: `scripts/engineer.py`, `cmd_say` -> `prompt_into` ->
`hermes_say` (any text starting with `/` but `/clear`).

## Steps (made-up data, the test's stand-in API)

1. Number One in Hermes on a session the API made (`hermes_api` set).
2. The captain says `/compact` to Number One (the console's chat; a
   slash command is no message: `say_msg` returns None, test_rooms.py's
   `test_a_say_to_number_one_is_the_captain_s_row`).
3. `engineer.py say number-one` with stdin `/compact`.

Repro (a scratch test on `test_harness_hermes.py`'s `Say` fixture):

```python
class Bug(T.Say):
    def test(self):
        code, o = self.say("/compact")
        print(code, o, [r["body"]["input"] for r in self.posts()])
```

## Expected

Either the command reaches Hermes as a command (before this feature it
was typed into the TUI, where `/compact` is an alias of `/compress`:
`hermes_cli/commands.py:113`), or the say is refused with one line
("slash commands are the tab's in Hermes") and nothing sent - as the
review's finding 3 did for `/rename` (`cmd_retitle_wait`).

## Actual

```
exit 0 {'ok': True}
POST /v1/runs bodies: ['/compact']
```

One `/v1/runs` run whose input is the literal "/compact". Hermes's runs
route has no slash dispatch (`gateway/platforms/api_server_runs.py`:
only a comment about `slash.exec` on demand), so the model gets the
words "/compact" as a prompt; nothing is compacted, a turn is spent, and
its last words are delivered to the room by turn-ended.

## Evidence

- `scripts/engineer.py` `cmd_say` (~1554): only `/clear` is intercepted;
  everything else reaches `prompt_into`, whose Hermes branch is `H.say`.
- Hermes 0.22.6 (read only): `hermes_cli/commands.py:113-114`
  (`compress`, alias `compact`), no slash handling in
  `api_server_runs.py`.
- No check: the `Say` tests say only plain words.

## Suggested fix (for the developer)

In `prompt_into`'s Hermes branch (or `cmd_say`), a text starting with `/`
refused before any request with one line, and a `Say` test that
`/compact` posts nothing.

## Status: fixed (79d9db98)

Root cause: in Hermes, `prompt_into` sent every text to the runs route,
which has no slash dispatch. Now a text that starts with `/` is typed into
Number One's tab by herdr, through the same prompt path as before the
feature. The tab is the TUI on the same session, and it runs the command.
If herdr refuses (the tab is down), the say fails with one line and nothing
is sent. Check: `Say.test_a_slash_command_is_typed_into_the_tab`.
