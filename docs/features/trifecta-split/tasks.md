# Tasks: engineers lose steward.py (trifecta-split)

The design is three lists in scripts/engineer.py and a sentence; no new
function family, no new file. H2 red flag: engineer.py (own commit).

- [x] T1 (AC-1, AC-2, AC-3) files: scripts/engineer.py (`crew_settings`
  drops `steward_allow()` and denies the three scripts through one helper
  beside `steward_allow`; the engineer brief's "Data fixes" paragraph
  becomes one sentence), scripts/test_steward.py, scripts/test_no1.py |
  check: `test_settings_and_hook`, `test_engineer`, `test_briefs` | done
  when: those tests and test_jobs, test_growth pass, `make check` clean.
  Commit `engineer.py: ...`.
- [x] T2 (AC-4) files: docs/design/hermes-reuse.md, CLAUDE.md,
  changelog.d/obrien-c33-trifecta-split.md (patch) | done when: the
  docs say it, `run.sh --changed` passes.
