# ADR 0005: No Playwright MCP; our own walks, through the job line

- **Status**: accepted
- **Date**: 2026-11-28, the captain
- **Context**: the package gives the QA tester and the visual reviewer a
  browser (the Playwright MCP server) and records a demo video. The box
  takes one heavy run at a time; four suites at once once took it down.
- **Decision**: no subagent gets a browser of its own. The qa-tester and
  the visual-reviewer run our walks (run.sh, shots.py, targets.py,
  axe.py, duo.py, deckduo.py, perf.py) through `engineer.py job`, and read
  the pictures with Read. The demo is before and after pictures at
  393x852 and 1280x800, published as a report; no video.
- **Alternatives considered**: the Playwright MCP server (a Chromium per
  subagent, outside the job line); a video (heavy, and the captain reads
  on a phone).
- **Consequences**: + every run is one the suite already trusts, on the
  job line. - A subagent cannot click around freely; exploratory checks
  are read from the code and the walks' pictures.
- **Revisit when**: the box gets the cores for a browser per session.
