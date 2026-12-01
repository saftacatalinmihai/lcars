# Design comes after the kill criterion

The architect's first step, before any design or page code: prove on a
scratch Hermes, in its own `HERMES_HOME` (never Number One's profile nor
the default one's data), that one short-lived gateway client can

1. attach to the session and read the open question through
   `session.resume` (`prompts` / `open_requests`), and
2. answer it in the same connection (`clarify.lock`, `approval.respond`),
   with the TUI then redrawn past the question.

If either step is refused or the TUI does not move on, stop: ship only
the border strip in the fallback card (a patch), and build no key
composer (critique.md, risk 2).
