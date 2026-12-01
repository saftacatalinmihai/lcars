# Design: <title>

## Reuse map

| AC | delivered by (header function, page family, view) | extension needed |
|---|---|---|

## Shared code changed

The header or family, the interface, its two or more named callers, why
it is deep. docs/architecture/libraries.md updated with it.

## Data

The journal entries it reads and writes (kind, marker line); no schema.

## Flow

## Refactor-before

The moves that make the feature a configuration of what exists (none is
an answer).

## Growth forecast

Net production lines, lines per AC, against `scripts/growth.py history`'s
median; why, if above. `maxNetLocPerFeature` is in .sdlc/budgets.json.

## Risks and ADRs

Links to docs/adr/NNNN-*.md. The H2 red flags this design raises, if any.
