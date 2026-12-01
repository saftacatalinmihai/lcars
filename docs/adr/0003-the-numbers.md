# ADR 0003: The growth budgets, warn-only, and no function caps

- **Status**: accepted
- **Date**: 2026-11-28, the captain (the second round of answers)
- **Context**: the package caps a feature's net lines, its lines per
  criterion, duplication, the trend, and every function's and file's
  length. Our history: the last 20 minor releases' net production lines
  had a median of 123 and a p75 of 382 (docs/design/sdlc-agents.md 6.3).
- **Decision**: `.sdlc/budgets.json`, the captain's: maxNetLocPerFeature
  **123** (the median, over the 330 proposed); maxNetLocPerCriterion
  **60**; duplication at most **2.0%** (1.87% on 2026-11-28) with a ratchet
  of **0.05** points a feature; the trend at most **1.25x** the last 3
  recorded features. All **warn-only**: `enforce: false`, and even with it
  on, the first `warnFeatures` (5) recorded features only warn. There are
  **no function caps** and no file caps: no maxFunctionLines, no pins
  file, no post-edit hook. growth.py still measures function lengths and
  names the longest, as information for `/growth`, the architect and the
  refactorer, never a gate. The numbers only tighten, and only by the
  captain's hand.
- **Alternatives considered**: per-function caps of 80 (C) and 60 (the
  pages, Python) with today's 185 longer ones pinned - dropped by the
  captain; jscpd for duplication (it needs node and reads a page as
  markup).
- **Consequences**: + the first features make the history the numbers are
  tuned on. - Half of the last 20 minors would have warned at 123.
- **Revisit when**: five features are recorded, or the captain flips
  `enforce`.
