# Review: trifecta-split, engineers lose steward.py (round 1)

**Verdict: CHANGES REQUIRED**

| # | Severity | file:line | the failing scenario or measured break | suggested fix (code) |
|---|---|---|---|---|
| 1 | High | scripts/engineer.py:1327 (`agy_refused`), 1341 (`agy_start`) | An engineer started with `--harness agy` (crew-harnesses.md; `HARNESSES` at :183) never gets `crew_settings`. Its deny rules come from `agy_denies()` and its gate needles from `agy_refused()`, and neither names `steward.py`, `no1.py` or `crew_tool.py`. agy has `read_url_content` (WebFetch), so all three legs of the trifecta are still open on that harness. It also reads the same `brief()`, which now tells it the scripts "are denied you". That is false there. No test covers it. | Add the three scripts to the agy gate. They are substring needles, so name the invocation and not the bare file (a bare `no1.py` would also refuse `test_no1.py`): `run = "reaches the captain's entries: ask Number One (hermes-reuse.md, slice 4)"` and `*((f"{i}{p}", run) for s in ("steward.py", "no1.py", "crew_tool.py") for p in (os.path.join(LIVE, "scripts", s), "scripts/" + s) for i in ("python3 ", "python ", "/usr/bin/python3 ", ""))` in `agy_refused()`'s return. Add a case to test_harness_agy that `A.gate({"args": {"CommandLine": "python3 scripts/steward.py get 1"}}, E.agy_refused())` is refused. |
| 2 | Medium | scripts/engineer.py:1136 | The paths only use `LIVE`'s absolute form. `python3 ~/lcars/scripts/steward.py get 12` and `$HOME/lcars/...` match no rule: Claude Code matches the literal command and does not expand `~`. `python` is on this box's PATH (the Hermes venv), so `python scripts/steward.py get 12` also passes. These are the spellings a fetched page would most likely write. The spec scopes out `cd` and copies, but not these. `home_forms()` (:984) already exists for this. | `live = os.path.join(os.path.relpath(LIVE, HOME), rel)` then `for p in (os.path.join(LIVE, rel), *home_forms(live), os.path.join(wt(name), rel), rel, "./" + rel):` and add `f"Bash(python {p}:*)"` beside the python3 forms. Assert one `~/` form and one `python` form in test_steward. |
| 3 | Medium | scripts/steward.py:66-75 | `who_am_i`'s worktree branch is now dead: the only caller allowed is `no1.py steward`, which sets `LCARS_STEWARD_WHO`. The branch still tells a refused caller "run it from your worktree", the old route. This is CLAUDE.md "Delete over add". | `def who_am_i(): w = (os.environ.get("LCARS_STEWARD_WHO") or "").strip()`, then `if not w: raise Refused("run it through no1.py steward: every fix names who made it")` and `return w`. Drop the worktree case from test_steward. |
| 4 | Nit | scripts/engineer.py:1120, 1137 | `steward_allow` and `journal_denies` each spell out the bare, python3 and /usr/bin/python3 forms of a path. | `def script_rules(p): return [f"Bash({i}{p}:*)" for i in ("", "python3 ", "/usr/bin/python3 ")]`, used by both. |
| 5 | Nit | scripts/test_steward.py:2-6 | The docstring still says "the engineers' data fixes" and "the engineer settings that let it run". | "Number One's data fixes ... and the engineer settings that deny it." |

- **Reuse and duplication**: `home_forms()` exists and is not reused (finding 2). The interpreter triple is spelled out twice (finding 4). `no1_denies`'s `Bash(*name*)` idiom would over-match here (`test_no1.py`, `git diff scripts/no1.py`), so the explicit forms are the right choice.
- **The rules** (AGENTS.md, code-rules.md, ui-rules.md): no C and no page. The fragment `changelog.d/obrien-c33-trifecta-split.md` is well formed (patch). CLAUDE.md's data-fixes rule is updated (AC-4).
- **Security and privacy**:
  - On the Claude Code harness the change does what it says. Deny beats allow in every permission mode, `steward_allow` is gone from `crew_settings`, the relative forms cover `cd ~/lcars && python3 scripts/...`, and `wt(name)` (`ROOT/name`, `~/lcars-eng/<name>`) is the engineer's own worktree.
  - Number One is unaffected: `no1_settings` still allows `steward_allow()`. `no1_hermes_guard.py` reads `no1_denies`/`secret_reads`, which are unchanged, and test_no1_hermes passes.
  - The agy harness is the gap (finding 1).
- **Tests** (every AC checked?):
  - AC-1: test_steward `Wiring`, which checks every spelling, and test_no1 `test_engineer`.
  - AC-2: test_steward (the no1_settings allow).
  - AC-3: test_no1 `test_briefs`.
  - AC-4: docs only, read and correct.
  - test_steward (20), test_no1 (93), test_harness_agy (27) and test_no1_hermes all pass.
  - test_growth has 1 failure at line 401, the known, accepted one: a protected gate file the captain edits.
- **Growth** (`growth.py check trifecta-split`): net +4 lines over 4 ACs, 1.0 LOC/AC, duplication 1.85% (unchanged), no fails, warn mode.
