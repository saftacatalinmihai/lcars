# Tasks: the console's edges, finished like its middle

- [x] T1 (AC-1, AC-5) files: lcars-ui/index.html (the list, load) |
  check: tests.js "the pane's states" | done when: green, `make check`
  and `run.sh --changed` pass
- [x] T2 (AC-2, AC-3, AC-4) files: lcars-ui/index.html (load, the Config
  dialog), site/manual/pages/12-settings.md, 13-trouble.md | check:
  tests.js "the pane's states"; manual.py
- [x] T3 (AC-6) files: lcars-ui/index.html (Statistics, Reports) |
  check: tests.js
- [x] T4 (AC-7) files: lcars-ui/index.html (VCMDS) | check: tests.js,
  an Undo toast refused
- [x] T5 (AC-8) files: lcars-ui/test/targets.py, axe.py | check: both
- [x] T6 (AC-9 to AC-14) the everyday criteria appended from the survey: lcars-ui/index.html (the list rows, the reader, the editor, quick capture, the drawer, the palette) | check: tests.js "the everyday flows", targets.py
- [x] T7 docs: ui-rules.md's states rule names its check; the fragment;
  TODO.md
