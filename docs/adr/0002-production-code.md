# ADR 0002: What counts as production code

- **Status**: accepted
- **Date**: 2026-11-28, the captain
- **Context**: the growth gate counts production lines; the package's
  `src/` does not exist here.
- **Decision**: the C (`lcars*.h`, `lcars.c`, `lcars_cli.c`), the two pages
  (`lcars-ui/index.html`, `lcars-ui/deck.html`) and the scripts
  (`scripts/*.py`, `scripts/*/*.py`). Every test is out (`lcars-ui/test/`,
  `scripts/test_*.py`, `scripts/*/test_*.py`, `site/manual/test/`), and so
  are the docs, `vendor/`, `site/`, `changelog.d/` and the manual's built
  copies. A line is code once its comments are out, so a thorough comment
  costs nothing. `.sdlc/budgets.json` holds the pathspecs.
- **Alternatives considered**: the C alone (most of the growth is the
  page); every file (the tests and docs would be punished).
- **Consequences**: + one number for the whole product, measured the same
  on any branch. - The pages' script is counted line by line, as
  code_rules.py counts it, with no notion of strings.
- **Revisit when**: a new language or a new page joins the product.
